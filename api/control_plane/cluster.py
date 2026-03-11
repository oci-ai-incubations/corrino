import base64
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import logging
import re
import requests
from typing import Tuple

from kubernetes.client.rest import ApiException

from api.control_plane import (MIG_PROFILE_RESOURCE_MAPPINGS,
                               MIG_CONFIG_LABEL,
                               MIG_CONFIG_STATE_LABEL,
                               MIG_UPDATE_FAILED,
                               MIG_UPDATE_PENDING,
                               MIG_UPDATE_SUCCESS,
                               SHAPE_NAME_TO_RESOURCE_FLAVOR_MAPPING)
from api.control_plane.compute import ComputeInterface
from project import settings
from api.control_plane.digest import Digest
from api.models.deployment import Deployment
from api.models.manifest import Manifest
from api.sdk.k8s_dao import KubernetesDao
from api.sdk.oci_dao import (OciContainerEngineDao,
                             OciComputeDao,
                             OciFileStorageDao,
                             OciNetworkDao,
                             OciIdentityDao)
from api.exceptions import *
from utils import JsonUtil, DictUtil
from utils.utils_file import FileUtil
from utils.utils_yaml import YamlUtil

logger = logging.getLogger("control")

# ------------------------------------------------
# ------------------------------------------------


class ClusterInterface(object):
    """
    This class is the AbstractHandler's interface to OCI Compute, OKE, Networking and Identity as well as Kubelet.
    """

    availability_domains = None
    compatible_image_map = None

    # Dictionary mapping custom resource kinds to their plural names
    CRD_PLURAL_NAMES = {
        "ScaledObject": 'scaledobjects',
        "LeaderWorkerSet": 'leaderworkersets',
        "Cohort": 'cohorts',
        "ResourceFlavor": 'resourceflavors',
        "ClusterQueue": 'clusterqueues',
        "LocalQueue": 'localqueues',
        "KongPlugin": 'kongplugins',
        "KongConsumer": 'kongconsumers',
    }

    # ---------------------------------
    # Team Specific Methods
    # ---------------------------------

    @classmethod
    def are_all_resource_flavors_deployed(cls, cmd: Digest) -> bool:
        """
        """
        for shape_name, resource_flavor_info in SHAPE_NAME_TO_RESOURCE_FLAVOR_MAPPING.items():
            try:
                result =KubernetesDao.get_cluster_scoped_custom_object(
                    group='kueue.x-k8s.io',
                    version='v1beta1',
                    name=resource_flavor_info['name'],
                    crd_plural_name='resourceflavors'
                )
            except ApiException as e:
                if e.status == 404:
                    return False
                else:
                    raise e
        return True
    

    @classmethod
    def is_priority_class_deployed(cls, cmd: Digest) -> bool:
        """
        """
        team_name = cmd.get_team_name()
        priority_class_name = f'{team_name}-priority-class'
        result = KubernetesDao.get_priority_class(name=priority_class_name)
        return result is not None

    # ---------------------------------
    # Node Pool Methods
    # ---------------------------------

    @classmethod
    def create_dedicated_node_pool_if_needed(cls, cmd: Digest):
        """
        Marshals information for the OCI client call.
        """

        # sanity checks:
        # only proceed if recipe mode is "service" or "job" (ie not "shared node pool" mode)
        # and recipe is configured to use a dedicated pool, which is the default.

        if cmd.is_shared_pool_mode():
            raise ControlPlaneError(f' {cmd.get_uuid()} / is_recipe_shared_pool_mode / wrong state')

        if cmd.is_recipe_using_shared_node_pool():
            raise ControlPlaneError(f' {cmd.get_uuid()} / is_recipe_using_shared_node_pool / wrong state')

        # if there is an existing work request, done

        node_pool_create_request_id = cmd.get_data('node_pool_create_request_id')
        if node_pool_create_request_id:
            return

        recipe = cmd.get_data(Digest.recipe_key, required=True)
        recipe_name = recipe.get(Digest.recipe_key_deployment_name)
        canonical_name = cmd.get_canonical_name()

        # node_desc = recipe.get('node')

        compartment_id = cmd.get_data('compartment_id', required=True)
        oke_cluster_id = cmd.get_data('oke_cluster_id', required=True)
        pool_name = cmd.get_node_pool_name()

        # node_count = node_desc.get("node_count")
        # node_shape = node_desc.get("node_shape")
        # node_memory_in_gbs = node_desc.get("node_memory_in_gbs")
        # ocpu_count = node_desc.get("ocpu_count")

        pool_size = recipe.get(Digest.recipe_key_recipe_node_pool_size)
        node_shape = recipe.get(Digest.recipe_key_recipe_node_shape)
        node_memory_in_gbs = recipe.get(Digest.recipe_key_recipe_flex_shape_memory_size_in_gbs)
        node_boot_volume_size_in_gbs = recipe.get(Digest.recipe_key_recipe_node_boot_volume_size_in_gbs)
        ocpu_count = recipe.get(Digest.recipe_key_recipe_flex_shape_ocpu_count)

        # Recipes use ephemeral storage which is pulled from node_boot_volume_size_in_gbs.
        # For GPU workloads with autoscaling enabled, we can have multiple pods schedule onto
        # a single node. For dedicated pools, we need to grow node boot volume size to:
        logger.debug(f'{cmd.is_pod_autoscaling_enabled()=}')
        if cmd.is_pod_autoscaling_enabled():
            total_node_gpus = int(ComputeInterface.get_shape_gpu_count(shape_name=recipe.get(Digest.recipe_key_recipe_node_shape)))
            recipe_requested_gpus = int(recipe.get(Digest.recipe_key_recipe_nvidia_gpu_count, 0))
            num_pods_can_fit = total_node_gpus // recipe_requested_gpus
            ephemeral_storage_size = recipe.get(Digest.recipe_key_recipe_ephemeral_storage_size, node_boot_volume_size_in_gbs)
            if num_pods_can_fit > 1:
                node_boot_volume_size_in_gbs = int((ephemeral_storage_size * num_pods_can_fit) + (0.5 * ephemeral_storage_size))
            
            logger.debug(f'{num_pods_can_fit=}, {ephemeral_storage_size=}, {node_boot_volume_size_in_gbs=}')

        # selections of subnet, AD and compute image are handled automatically.
        # we may need to introduce recipe controls for these selections at some point.
        # Selection of subnet - must be a private subnet.
        # Ransom selection of AD2 or AD3 if multi-AD region.
        # Random selection of compatible image for the given shape.

        cluster = OciContainerEngineDao.get_oke_cluster(cluster_id=oke_cluster_id)

        subnet_id = settings.OKE_NODE_SUBNET_ID
        cmd.add_data('subnet_id', subnet_id)

        # It is reasonable for users to want to bring their own machine image for a node.
        image_id = cmd.get_node_image_ocid()
        kubernetes_version = KubernetesDao.get_kubernetes_version()
        if image_id is None:
            source, kubernetes_version = cls.select_node_image(node_shape)
            image_id = source.image_id

        cmd.add_data('image_id', image_id)

        # add identity labels for any node that is provisioned in this pool.
        # we add the canonical name of the deployment for each node.
        # since this is a dedicated node pool, add that as well.
        node_labels = {}

        node_labels[cmd.k8s_identity_label_deployment] = canonical_name
        node_labels[cmd.k8s_selector_label_pool_dedicated_lvalue] = canonical_name

        # match the CNI type of the cluster

        cni_type = cls.select_cni_type(cluster=cluster)

        # we need to provide a cloudinit.sh in many cases where the boot
        # volume expansion is requested to accommodate larger ephemeral-storage requirements.
        # see https://docs.oracle.com/en-us/iaas/Content/ContEng/Tasks/contengusingcustomcloudinitscripts.htm
        # --node-metadata '{"user_data": "'$(cat my-custom-cloud-init.yaml | base64)'"}'

        node_metadata = {}
        if cmd.is_recipe_boot_volume_expansion_requested():
            msg = f'Node Pool / boot volume expansion / cloudinit.sh growfs'
            logger.debug(msg)
            cmd.add_log(msg)
            node_metadata["user_data"] = cls.select_cloudinit_script_base64_encoded()

        nominated_ad = cmd.get_recipe_availability_domain()
        if not nominated_ad:
            nominated_ad = cls.nominate_availability_domain(cmd=cmd)

        cmd.add_log(f'Node Pool / availability domain nominee / {nominated_ad}')

        worker_subnet_nsg_ocid = cmd.get_recipe_worker_subnet_nsg_ocid()
        pod_subnet_ocid = cmd.get_recipe_pod_subnet_ocid()
        pod_subnet_nsg_ocid = cmd.get_recipe_pod_subnet_nsg_ocid()

        work_request = \
            OciContainerEngineDao.create_node_pool(compartment_id=compartment_id,
                                                   cluster_id=oke_cluster_id,
                                                   pool_name=pool_name,
                                                   pool_size=pool_size,
                                                   node_shape=node_shape,
                                                   node_memory_in_gbs=node_memory_in_gbs,
                                                   node_boot_volume_size_in_gbs=node_boot_volume_size_in_gbs,
                                                   node_ocpu_count=ocpu_count,
                                                   node_metadata=node_metadata,
                                                   availability_domain=nominated_ad,
                                                   subnet_id=subnet_id,
                                                   image_id=image_id,
                                                   cni_type=cni_type,
                                                   kubernetes_version=kubernetes_version,
                                                   node_labels=node_labels,
                                                   worker_subnet_nsg_ocid=worker_subnet_nsg_ocid,
                                                   pod_subnet_ocid=pod_subnet_ocid,
                                                   pod_subnet_nsg_ocid=pod_subnet_nsg_ocid)

        logger.debug(f'node_pool_create_request / {work_request}')
        cmd.add_data('node_pool_create_request_id', work_request.id)

        resources = work_request.resources
        for resource in resources:
            if resource.entity_type == 'nodepool':
                node_pool_id = resource.identifier
                cmd.add_data('node_pool_id', node_pool_id)
                cmd.add_log(f'Node Pool / create_node_pool work request posted')
                return


    @classmethod
    def create_shared_node_pool_if_needed(cls, cmd: Digest):
        """
        Marshals information for the OCI client call.
        """

        # sanity check: deployment must be in correct mode to create a shared pool

        if not cmd.is_shared_pool_mode():
            raise ControlPlaneError(f' {cmd.get_uuid()} / is_recipe_shared_pool_mode / false')

        # if there is an existing work request, done

        node_pool_create_request_id = cmd.get_data('node_pool_create_request_id')
        if node_pool_create_request_id:
            return

        canonical_name = cmd.get_canonical_name()

        # node_desc = recipe.get('node')

        compartment_id = cmd.get_data('compartment_id', required=True)
        oke_cluster_id = cmd.get_data('oke_cluster_id', required=True)
        pool_name = cmd.get_node_pool_name()

        pool_size = cmd.get_shared_node_pool_size()
        node_shape = cmd.get_recipe_shape()
        node_boot_volume_size_in_gbs = cmd.get_shared_node_pool_boot_volume_size_in_gbs()

        flex_node_memory_in_gbs = cmd.get_shared_node_flex_shape_memory()
        flex_node_ocpu_count = cmd.get_shared_node_flex_shape_ocpu_count()

        # selections of subnet, AD and compute image are handled automatically.
        # we may need to introduce recipe controls for these selections at some point.
        # Selection of subnet - must be a private subnet.
        # Ransom selection of AD2 or AD3 if multi-AD region.
        # Random selection of compatible image for the given shape.

        cluster = OciContainerEngineDao.get_oke_cluster(cluster_id=oke_cluster_id)

        subnet_id = settings.OKE_NODE_SUBNET_ID
        cmd.add_data('subnet_id', subnet_id)

        # It is reasonable for users to want to bring their own machine image for a node.
        image_id = cmd.get_node_image_ocid()
        kubernetes_version = KubernetesDao.get_kubernetes_version()
        if image_id is None:
            source, kubernetes_version = cls.select_node_image(node_shape)
            image_id = source.image_id

        cmd.add_data('image_id', image_id)

        # add identity label for any node that is provisioned in this pool.

        node_labels = {cmd.k8s_identity_label_deployment: canonical_name}

        # if a shared pool selector has been specified, add it.

        # Node labeler should be a handler since this is hidden logic that could be moved.
        shared_pool_selector = cmd.get_shared_node_pool_selector()
        if shared_pool_selector:
            node_labels[cmd.k8s_selector_label_pool_shared_lvalue] = shared_pool_selector
        else:
            node_labels[cmd.k8s_selector_label_pool_shared_any_lvalue] = cmd.k8s_selector_label_pool_shared_any_rvalue

        # match the CNI type of the cluster

        cni_type = cls.select_cni_type(cluster=cluster)

        # we need to provide a cloudinit.sh in many cases where the boot
        # volume expansion is requested to accommodate larger ephemeral-storage requirements.
        # see https://docs.oracle.com/en-us/iaas/Content/ContEng/Tasks/contengusingcustomcloudinitscripts.htm
        # --node-metadata '{"user_data": "'$(cat my-custom-cloud-init.yaml | base64)'"}'

        node_metadata = {}
        if cmd.is_shared_node_pool_boot_volume_expansion_requested():
            msg = f'Node Pool / boot volume expansion / cloudinit.sh growfs'
            logger.debug(msg)
            cmd.add_log(msg)
            node_metadata["user_data"] = cls.select_cloudinit_script_base64_encoded()

        nominated_ad = cmd.get_recipe_availability_domain()
        if not nominated_ad:
            nominated_ad = cls.nominate_availability_domain(cmd=cmd)
        cmd.add_log(f'Node Pool / availability domain nominee / {nominated_ad}')

        cmd.set_max_pods_per_node_default()
        max_pods_per_node = cmd.get_max_pods_per_node()
        # Refactor
        if cmd.is_mig_config_enabled():
            mig_config = cmd.get_mig_config()
            node_labels["nvidia.com/mig.config"] = mig_config
        logger.debug(f"{max_pods_per_node=}")

        worker_subnet_nsg_ocid = cmd.get_recipe_worker_subnet_nsg_ocid()
        pod_subnet_ocid = cmd.get_recipe_pod_subnet_ocid()
        pod_subnet_nsg_ocid = cmd.get_recipe_pod_subnet_nsg_ocid()

        work_request = \
            OciContainerEngineDao.create_node_pool(compartment_id=compartment_id,
                                                   cluster_id=oke_cluster_id,
                                                   pool_name=pool_name,
                                                   pool_size=pool_size,
                                                   node_shape=node_shape,
                                                   node_memory_in_gbs=flex_node_memory_in_gbs,
                                                   node_boot_volume_size_in_gbs=node_boot_volume_size_in_gbs,
                                                   node_ocpu_count=flex_node_ocpu_count,
                                                   node_metadata=node_metadata,
                                                   availability_domain=nominated_ad,
                                                   subnet_id=subnet_id,
                                                   image_id=image_id,
                                                   cni_type=cni_type,
                                                   kubernetes_version=kubernetes_version,
                                                   node_labels=node_labels,
                                                   max_pods_per_node=max_pods_per_node,
                                                   worker_subnet_nsg_ocid=worker_subnet_nsg_ocid,
                                                   pod_subnet_ocid=pod_subnet_ocid,
                                                   pod_subnet_nsg_ocid=pod_subnet_nsg_ocid)

        logger.debug(f'node_pool_create_request / {work_request}')
        cmd.add_data('node_pool_create_request_id', work_request.id)

        resources = work_request.resources
        for resource in resources:
            if resource.entity_type == 'nodepool':
                node_pool_id = resource.identifier
                cmd.add_data('node_pool_id', node_pool_id)
                cmd.add_log(f'Node Pool / create_shared_node_pool work request posted')
                return


    @classmethod
    def archive_node_pool_create_request_id(cls, cmd: Digest):
        """
        This is used when we are retrying node pool creation, usually in a different AD.
        We need to clear the command's record of a previous attempt.
        """

        cmd.archive_property('node_pool_create_request_id')


    @classmethod
    def is_node_pool_ready(cls, cmd: Digest) -> bool:
        """
        """

        node_pool_id = cmd.get_data('node_pool_id')

        if node_pool_id:
            node_pool = OciContainerEngineDao.get_node_pool(node_pool_id=node_pool_id)
            node_pool_state = node_pool.lifecycle_state
            node_pool_state_details = node_pool.lifecycle_details

            # Allowed values for this property are:
            # "DELETED", "CREATING", "ACTIVE", "UPDATING", "DELETING", "FAILED",
            # "INACTIVE", "NEEDS_ATTENTION", 'UNKNOWN_ENUM_VALUE'.

            if node_pool_state in ['ACTIVE']:
                return cls.are_all_nodes_in_node_pool_ready(cmd=cmd, node_pool=node_pool)

            if node_pool_state in ['CREATING','UPDATING']:
                return False

            else:
                raise ProvisioningError(f'Node Pool / unable to provision / {node_pool_id} / {node_pool_state} / {node_pool_state_details}')


    @classmethod
    def are_all_nodes_in_node_pool_ready(cls, cmd: Digest, node_pool) -> bool:
        """
        """

        nodes = node_pool.nodes

        for node in nodes:
            if node.lifecycle_state in ['DELETED']: 
                cmd.add_log(f'Node Pool / one node in lifecycle_state DELETED / skipping this node')
                continue
            elif node.lifecycle_state in ['ACTIVE']:
                continue
            else:
                cmd.add_log(f'Node Pool / waiting for node readiness')
                return False

        return True


    @classmethod
    def delete_node_pool_if_needed(cls, cmd: Digest):

        work_request_id = cmd.get_data('node_pool_delete_request_id')
        if work_request_id:
            return

        node_pool_id = cmd.get_data('node_pool_id')
        if node_pool_id is None:
            msg = f'WARNING / {cmd.get_canonical_name()} / {cmd.get_uuid()} / node_pool_id not found / ignoring'
            logger.warning(msg)
            return

        work_request = OciContainerEngineDao.delete_node_pool(node_pool_id=node_pool_id)
        logger.debug(f'node_pool_delete_request / {work_request}')
        cmd.add_data('node_pool_delete_request_id', work_request.id)
        cmd.add_log(f'Node Pool / delete_node_pool work request posted')


    @classmethod
    def is_node_pool_deleted(cls, cmd: Digest) -> bool:
        """
        """

        node_pool_id = cmd.get_data('node_pool_id')
        if node_pool_id is None:
            return True

        try:
            node_pool = OciContainerEngineDao.get_node_pool(node_pool_id=node_pool_id)
            node_pool_state = node_pool.lifecycle_state
            node_pool_state_details = node_pool.lifecycle_details

            # Allowed values for this property are:
            # "DELETED", "CREATING", "ACTIVE", "UPDATING", "DELETING", "FAILED",
            # "INACTIVE", "NEEDS_ATTENTION", 'UNKNOWN_ENUM_VALUE'.

            if node_pool_state in ['DELETED']:
                cmd.add_log(f'Node Pool / deleted')
                response =  True

            elif node_pool_state in ['DELETING']:
                cmd.add_log(f'Node Pool / deleting')
                response = False

            else:
                raise DecommissioningError(f'Node Pool / unable to delete {node_pool_id} / {node_pool_state} / {node_pool_state_details}')

        except OCINotFoundError as not_found:
            logger.warning(f'Node Pool / is_node_pool_deleted / node pool not found / expected condition ')
            response = True

        return response    
        

    # ---------------------------------
    # Node AutoScaler add-on
    # ---------------------------------
    @classmethod
    def is_enhanced_cluster(cls, cmd: Digest) -> bool:
        """ Autoscaling is only available for enhanced clusters. """

        oke_cluster_id = cmd.get_data('oke_cluster_id', required=True)
        cluster = OciContainerEngineDao.get_oke_cluster(cluster_id=oke_cluster_id)
        logger.debug(f"{cluster.type=}")
        return cluster.type == "ENHANCED_CLUSTER"

    @classmethod
    def install_cluster_autoscaler_addon(cls, cmd: Digest) -> None:
        """
        """

        request_id = cmd.get_data('cluster_autoscaler_install_request_id')
        if request_id:
            return

        oke_cluster_id = cmd.get_data('oke_cluster_id', required=True)
        node_pool_id = cmd.get_data('node_pool_id', required=True)
        min_nodes = cmd.get_internals().get('min_nodes')
        max_nodes = cmd.get_internals().get('max_nodes')
        remove_policy = cmd.is_directive_decommission()
        logger.debug(f"Decommission addon: {remove_policy}")
        work_request = OciContainerEngineDao.install_autoscaler_addon(cluster_id=oke_cluster_id,
                                                                      node_pool_id=node_pool_id,
                                                                      min_nodes=min_nodes,
                                                                      max_nodes=max_nodes,
                                                                      remove_policy=remove_policy)
        logger.debug(f'cluster_autoscaler_install_request / {work_request}')
        cmd.add_data('cluster_autoscaler_install_request_id', work_request.id)

    @classmethod
    def is_autoscaler_addon_complete(cls, cmd: Digest) -> bool:
        """ Checks the update based on work request"""

        work_request_id = cmd.get_data('cluster_autoscaler_install_request_id', required=True)
        work_request = OciContainerEngineDao.get_oke_work_request(work_request_id)
        resources = work_request.resources
        status = ""
        for d in resources:
            identifier = d.identifier
            if identifier != "ClusterAutoscaler":
                continue
            status = d.action_type
        logger.debug(f"cluster_autoscaler_install_request_status / {status}")

        if status == "IN_PROGRESS":
            return False
        elif status in ["CREATED", "UPDATED", "DELETED"]:
            return True
        else:
            raise UnknownClusterAutoscalerStatusError(f"Addon ClusterAutoscaler / unknown status / {status}")


    @classmethod
    def update_prometheus_configmap(cls, cmd: Digest, remove=False) -> bool:
        # recipe_name.recipe_namespace:port
        internals = cmd.get_internals()
        service_name = internals.get("recipe_service_name")
        # Doesn't work currently. FIXME
        # service_namespace = KubernetesDao.get_service_namespace_by_service_name(service_name)
        target = f'{service_name}.default:80'
        logger.debug(f"{target=}")
        logger.debug(f"{settings.PROMETHEUS_NAMESPACE=}")
        if remove is False:
            result = KubernetesDao.add_prometheus_target_to_configmap(name="prometheus-server",
                                                                      namespace=settings.PROMETHEUS_NAMESPACE,
                                                                      target=target)
        else:
            result = KubernetesDao.remove_prometheus_target_from_configmap(name="prometheus-server",
                                                                           namespace=settings.PROMETHEUS_NAMESPACE,
                                                                           target=target)
        logger.debug(f"{type(result)}")
        logger.debug(f"prometheus configmap result: {result=}")
        # if result is ok:
        result = KubernetesDao.restart_deployment(name="prometheus-server",
                                                  namespace=settings.PROMETHEUS_NAMESPACE)
        logger.debug(f"restarted prometheus deployment: {result=}")

    # ---------------------------------
    # File Storage Methods
    # ---------------------------------

    @classmethod
    def build_storage_volume_handle(cls, cmd: Digest):
        internals = cmd.get_internals()
        file_systems = internals.get('file_systems', None)
        if file_systems is None:
            return None
        for fs in file_systems:
            if cmd.get_recipe_volume_handle(fs) is None:
                final_volume = cls.build_volume_handle(fs, cmd)
                fs[cmd.recipe_key_volume_handle_name] = final_volume

    @classmethod
    def build_volume_handle(cls, file_system: dict, cmd: Digest) -> str:
        fs_id = cmd.get_recipe_file_system_ocid(file_system)
        mt_id = cmd.get_recipe_mount_target_ocid(file_system)
        mt_info = OciFileStorageDao.get_mount_target(mt_id)
        # Mount Target returns a list of pips, even though it can only
        # have one pip.
        private_ip = OciNetworkDao.get_private_ip(mt_info.private_ip_ids[0])
        exports_info = OciFileStorageDao.list_exports()
        correct_export = None
        for export in exports_info:
            if (fs_id == export.file_system_id) and (mt_info.export_set_id == export.export_set_id):
                correct_export = export
        if correct_export is None:
            logger.error(f'ClusterInterface / correct export not found for filesystem_ocid / mount_target_ocid / {exports_info=}')
        final_volume = f'{fs_id}:{private_ip.ip_address}:{correct_export.path}'
        return final_volume

    # ---------------------------------
    # CloudInit Methods
    # ---------------------------------

    @classmethod
    def select_cloudinit_script_base64_encoded(cls):

        content = FileUtil.read_contents(settings.CP_CLOUDINIT_SH)
        utf8_bytes = content.encode('utf8')
        base64_bytes = base64.b64encode(utf8_bytes)
        base64_content = base64_bytes.decode('utf8')
        return base64_content


    # ---------------------------------
    # OKE Networking Methods
    # ---------------------------------

    @classmethod
    def select_cni_type(cls, cluster):
        """
        the CNI type of the cluster can change.  Whatever it is, we need the node pools to use it.
        """

        return cluster.cluster_pod_network_options[0].cni_type

    # ---------------------------------
    # Compute Image Methods
    # ---------------------------------

    @classmethod
    def parse_oke_version_from_image_name(cls, image_name):
        """
        Parses OKE version for images names like:
        Oracle-Linux-8.10-Gen2-GPU-2025.02.28-0-OKE-1.32.1-760 -> 1.32.1
        Oracle-Linux-7.9-2025.04.16-0 -> None
        """
        match = re.search(r'(?<=OKE-)\d+\.\d+\.\d+', image_name)
        return f'v{match.group(0)}' if match else None

    @classmethod
    def select_node_image(cls, shape_name):
        """
        Returns an image that is compatible with the given shape.
        Returns: NodeSourceViaImageOption, kubernetes_version [str]
        """
        # List[NodeSourceViaImageOption]
        compatible_images = cls.select_oke_compatible_image_map().get(shape_name)
        if compatible_images is None:
            # Since compatible_image_map only gets constructed a single time, it is possible
            # that a shape has been added since corrino initialized the map. So, if we have a map
            # which means we have already run the expensive construction AND this shape has no
            # images, we will construct the map for the shape which is happening here.
            # If, after that, there are still no compatible images, we error out.
            compatible_images = cls.select_shape_compatible_image_map(shape_name).get(shape_name)
            if compatible_images is None:
                raise RecipeError(f'no compatible images found for shape name / {shape_name}')

        kubernetes_version = KubernetesDao.get_kubernetes_version()
        kubernetes_version_pattern = f'OKE-{kubernetes_version[1:]}'
        # Previous method would crash if there was no image for OKE version.
        # We are selecting the OKE version if it exists, otherwise returning
        # the first image.
        for source in compatible_images:
            if kubernetes_version_pattern in source.source_name:
                return source, kubernetes_version
        # Images returned from API are sorted by OS version / date / OKE version
        source = compatible_images[0]
        k8s_version_from_image_name = cls.parse_oke_version_from_image_name(source.source_name)
        if k8s_version_from_image_name:
            kubernetes_version = k8s_version_from_image_name
        return compatible_images[0], kubernetes_version


    @classmethod
    def select_shape_compatible_image_map(cls, shape_name):
        """
        This method is hit when a shape name is not in the compatible image map.
        Since the compatible image map gets constructed once, it is possible that
        a new shape has been added since the map was constructed.

        This runs when a shape is not found but the image map has already been initialized.
        If the result of this is still no images, then we error out.
        """
        # Gets all images supported by cluster.
        options = OciContainerEngineDao.get_oke_node_pool_options(settings.OKE_CLUSTER_ID)
        for source in options.sources:
            # This returns a service error when shape is invalid.
            try:
                _ = OciComputeDao.get_image_shape_compatibility_entry(image_id=source.image_id,
                                                                      shape_name=shape_name)
            except OCINotFoundError:
                continue
            if "OKE" in source.source_name:
                shape_image_list = cls.compatible_image_map.get(shape_name)
                if shape_image_list is None:
                    cls.compatible_image_map[shape_name] = []
                cls.compatible_image_map[shape_name].append(source)
        
        return cls.compatible_image_map

    # TODO: This should be moved to run when blueprints starts.
    @classmethod
    def select_oke_compatible_image_map(cls):
        """
        This method builds a comprehensive map cataloging all compatible images for every OKE-supported shape:
         {'shape_name' : [NodeSourceViaImageOption]}

        This is a VERY expensive assembly process.
        We lazy-init this map and keep it around once assembled as a class data member which stays around between
        recipe deployments.
        """

        if cls.compatible_image_map is not None:
            return cls.compatible_image_map


        cls.compatible_image_map = dict()
        options = OciContainerEngineDao.get_oke_node_pool_options(settings.OKE_CLUSTER_ID)
        for source in options.sources:
            image_id = source.image_id
            source_name = source.source_name
            # This corrects a bug where node pools were being created from older
            # node images instead of the current one being used by the cluster itself
            if "OKE" in source_name:
                entries = OciComputeDao.get_image_shape_compatibility_entries(image_id=image_id)
                for entry in entries:
                    shape_name = entry.shape

                    shape_image_list = cls.compatible_image_map.get(shape_name)
                    if shape_image_list is None:
                        shape_image_list = []
                        cls.compatible_image_map[shape_name] = shape_image_list

                    shape_image_list.append(source)

        return cls.compatible_image_map


    # ---------------------------------
    # Availability Domain Methods
    # ---------------------------------

    @classmethod
    def nominate_availability_domain(cls, cmd: Digest):
        """
        nominate an AD where we will attempt to provision the node pool.
        previously nominated ADs did not have capacity or some other error occurred during provisioning.
        therefore, nominate one of the others that has not been nominated (tried) yet.
        """

        resource = cls.get_availability_domain_resource(cmd=cmd)
        for record in resource:
            if record.get('nominated') is None:
                record['nominated'] = True
                return record.get('name')

        raise ProvisioningNoCapacityInAnyAvailDomainError(f'Capacity Issue / no capacity for the requested shape in any availability domain')

    @classmethod
    def get_nominated_availability_domain(cls, cmd: Digest):
        """
        return the VERY LAST AD marked as 'nominated'.
        """

        resource = cls.get_availability_domain_resource(cmd=cmd)
        nominated = None
        for record in resource:
            if record.get('nominated'):
                nominated = record.get('name')

        return nominated

    @classmethod
    def mark_nominated_availability_domain_as_successful(cls, cmd: Digest):
        """
        Only call this once we have successfully navigated node pool provisioning.
        """

        nominee = cls.get_nominated_availability_domain(cmd=cmd)
        resource = cls.get_availability_domain_resource(cmd=cmd)
        for record in resource:
            if record.get('name') is nominee:
                record['successful'] = True


    @classmethod
    def has_untried_availability_domains_nominations(cls, cmd: Digest):
        """
        We need to know if there is an as-of-yet untried AD for node pool provisioning.
        """

        cmd_ad_list = cls.get_availability_domain_resource(cmd=cmd)
        for record in cmd_ad_list:
            if record.get('nominated') is None:
                return True

        return False


    @classmethod
    def get_availability_domain_resource(cls, cmd: Digest) -> list:
        """
        Initializes this resource in the command if needed and returns the list.
        """

        if cls.availability_domains is None:
            cls.availability_domains = ComputeInterface.get_availability_domains()

        resource = cmd.get_data(key='availability_domains')

        if resource is None:
            resource = list()
            cmd.add_data(key='availability_domains', value=resource)

        if len(resource) == 0:
            for availability_domain in cls.availability_domains:
                record = {'name': availability_domain.name}
                resource.append(record)

        return resource

    # ----------------------------------------------
    # Manifest Methods
    # ----------------------------------------------

    @classmethod
    def generate_manifest(cls, cmd: Digest, context_key):
        
        cls.build_storage_volume_handle(cmd)
        template_name = cmd.get_template_name(context_key=context_key)
        recipe = cmd.get_recipe()
        internals = cmd.get_internals()
        identifiers = cmd.get_identifiers()

        yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name,
                                                           variables=recipe,
                                                           internals=internals,
                                                           identifiers=identifiers)

        # persist generated yaml manifests to database and local file system.

        YamlUtil.save_generated_yaml(cmd.get_manifest_audit_filename(context_key=context_key), yaml_manifest)
        manifest = Manifest(uuid=cmd.get_uuid(), yaml=yaml_manifest)
        manifest.save()
        return yaml_manifest

    @classmethod
    def apply_manifest_if_needed(cls, cmd: Digest, context_key):
        """
        """

        # if a deployment name exists, that signifies a prior deployment.
        # if present, we have nothing to do here.

        if cmd.is_manifest_deployed(context_key=context_key):
            logger.debug(f'{context_key} / already deployed / skipping')
            return True

        # generate the manifest
        yaml_manifest = cls.generate_manifest(cmd=cmd, context_key=context_key)

        if cmd.is_dry_run():
            logger.debug(f'{context_key} / dry run / skipping')
            return True

        # convert manifest to YAML objects.
        # deploy manifest to kubernetes cluster.

        yaml_objects = YamlUtil.load_all_yaml(yaml_manifest)
        result_list, error_list = KubernetesDao.create_from_yaml_objects(yaml_objects=yaml_objects)
        # result_list, error_list = KubernetesDao.create_from_file(yaml_file=yaml_filepath)

        if error_list:
            logger.debug(error_list)
            for error in error_list:
                body = JsonUtil.loads(error.body)
                cmd.log_error(body)
            raise ProvisioningError('unable to deploy recipe')

        # mark manifest within current context as 'deployed' upon success.

        cmd.set_manifest_deployed(context_key=context_key, is_deployed=True)

        resources = []

        for result in result_list:

            cmd.add_context_data(context_key=context_key, data_key='resources', value=resources)

            for k8s_object in result:
                kind =  k8s_object.kind
                metadata = k8s_object.metadata
                name = metadata.name
                namespace = metadata.namespace
                # creation_timestamp = metadata.creation_timestamp

                descriptor = {
                    "kind": kind,
                    "name": name,
                    "namespace": namespace,
                    # "creation_timestamp": str(creation_timestamp)
                }
                resources.append(descriptor)
                cmd.add_log(f'{kind} / {name} / deployed')

        return True

    # TODO: Merge this method with the apply_manifest_namespace_scoped_crd_if_needed and apply_manifest_if_needed method 
    #  and handle any necessary data munging in a separate method. Create a common method that handles whether the k8s API
    # should use the custom object create, or the standard object create. Make a jira and put ticket num here. https://jira.oraclecorp.com/jira/browse/OCIAI-458
    @classmethod
    def apply_manifest_cluster_scoped_crd_if_needed(cls, cmd: Digest, context_key, crd_plural_name: str):
        """
        Creates a cluster-scoped custom resource in Kubernetes.
        Unlike namespaced custom resources, these exist outside of any namespace.
        """

        if cmd.is_manifest_deployed(context_key=context_key):
            logger.debug(f'{context_key} / already deployed / skipping')
            return True
        
        yaml_manifest = cls.generate_manifest(cmd=cmd, context_key=context_key)
        
        # Use load_all_yaml to support templates with multiple resources
        yaml_documents = YamlUtil.load_all_yaml(yaml_manifest)
        
        # Initialize resources list to track created resources
        resources = []
        cmd.add_context_data(context_key=context_key, data_key='resources', value=resources)
        
        for yaml_data in yaml_documents:
            if not yaml_data:  # Skip empty documents
                continue
                
            api_version = yaml_data.get("apiVersion", "")
            group, version = api_version.split("/") if "/" in api_version else (api_version, None)
            metadata = yaml_data.get("metadata", {})
            name = metadata.get("name", "")
            
            # For cluster-scoped resources, we don't include a namespace
            result_dict, error_list = KubernetesDao.create_cluster_custom_object(
                group=group, version=version, crd_plural_name=crd_plural_name, yaml_objects=yaml_data
            )

            if error_list:
                logger.debug(error_list)
                for error in error_list:
                    body = JsonUtil.loads(error.body)
                    cmd.log_error(body)
                raise ProvisioningError(f'unable to deploy cluster-scoped custom resource: {name}')

            # Add each successfully created resource to the resources list
            api_version = result_dict.get("apiVersion")
            group, version = api_version.split("/") if "/" in api_version else (api_version, None)
            kind = result_dict.get("kind")
            metadata = result_dict.get("metadata")
            name = metadata.get("name")

            descriptor = {
                "kind": kind,
                "name": name,
                "group": group,
                "version": version
            }

            resources.append(descriptor)
            cmd.add_log(f'{kind} / {name} / deployed')
        
        # Mark manifest as deployed after all resources are created
        cmd.set_manifest_deployed(context_key=context_key, is_deployed=True)
        return True
    
    # TODO: Merge this method with the apply_manifest_cluster_scoped_crd_if_needed and apply_manifest_if_needed method 
    #  and handle any necessary data munging in a separate method. Create a common method that handles whether the k8s API
    # should use the custom object create, or the standard object create. Make a jira and put ticket num here. https://jira.oraclecorp.com/jira/browse/OCIAI-458
    @classmethod
    def apply_manifest_namespace_scoped_crd_if_needed(cls, cmd: Digest, context_key, crd_plural_name: str):
        """
        """

        # if a deployment name exists, that signifies a prior deployment.
        # if present, we have nothing to do here.

        if cmd.is_manifest_deployed(context_key=context_key):
            logger.debug(f'{context_key} / already deployed / skipping')
            return True

        # generate the manifest
        yaml_manifest = cls.generate_manifest(cmd=cmd, context_key=context_key)
        yaml_data = YamlUtil.load_yaml(yaml_manifest)
        api_version = yaml_data.get("apiVersion", "")
        group, version = api_version.split("/") if "/" in api_version else (api_version, None)
        metadata = yaml_data.get("metadata", {})
        name = metadata.get("name", "")
        namespace = metadata.get("namespace", "default")
    
        result_dict, error_list = KubernetesDao.create_namespaced_custom_object(
            group=group, version=version, namespace=namespace, crd_plural_name=crd_plural_name, yaml_objects=yaml_data
        )

        if error_list:
            logger.debug(error_list)
            for error in error_list:
                body = JsonUtil.loads(error.body)
                cmd.log_error(body)
            raise ProvisioningError('unable to deploy recipe')

        # mark manifest within current context as 'deployed' upon success.

        cmd.set_manifest_deployed(context_key=context_key, is_deployed=True)

        resources = []

        cmd.add_context_data(context_key=context_key, data_key='resources', value=resources)

        api_version = result_dict.get("apiVersion")
        group, version = api_version.split("/") if "/" in api_version else (api_version, None)
        kind = result_dict.get("kind")
        metadata = result_dict.get("metadata")
        name = metadata.get("name")
        namespace = metadata.get("namespace")

        descriptor = {
            "kind": kind,
            "name": name,
            "namespace": namespace,
            "group": group,
            "version": version
        }

        resources.append(descriptor)
        cmd.add_log(f'{kind} / {name} / deployed')
        return True


    @classmethod
    def delete_manifest_if_needed(cls, cmd: Digest, context_key):
        if cmd.is_manifest_deployed(context_key=context_key) is False:
            return True

        resources = cmd.get_context_data(context_key=context_key, data_key='resources')
        if resources is None:
            logger.warning(f'context / {context_key} / no resources found / {cmd.get_uuid()}')
            return True

        is_successful = True
        resource_handlers = {
            'Deployment': lambda n, ns: KubernetesDao.delete_deployment(name=n, namespace=ns),
            'Service': lambda n, ns: KubernetesDao.delete_service(name=n, namespace=ns),
            'Job': lambda n, ns: KubernetesDao.delete_job(name=n, namespace=ns),
            'PersistentVolumeClaim': lambda n, ns: KubernetesDao.delete_pvc(name=n, namespace=ns),
            'PersistentVolume': lambda n, _: KubernetesDao.delete_pv(name=n),
            'Ingress': lambda n, ns: KubernetesDao.delete_ingress(name=n, namespace=ns),
            'Namespace': lambda n, _: KubernetesDao.delete_namespace(name=n),
            'Secret': lambda n, ns: KubernetesDao.delete_secret(name=n, namespace=ns),
            'ConfigMap': lambda n, ns: KubernetesDao.delete_configmap(name=n, namespace=ns),
        }

        for resource in resources:
            kind = resource.get('kind')
            name = resource.get('name')
            namespace = resource.get('namespace')
            group = resource.get('group')
            version = resource.get('version')

            try:
                if kind in cls.CRD_PLURAL_NAMES:
                    crd_plural_name = cls.CRD_PLURAL_NAMES[kind]
                    # Check if the resource has a namespace - if not, it's cluster-scoped
                    if namespace: # namespace scoped crd
                        status_result = KubernetesDao.delete_namespaced_custom_object(
                            group=group, version=version, name=name,
                            namespace=namespace, crd_plural_name=crd_plural_name
                        )
                    else: # cluster scoped crd
                        status_result = KubernetesDao.delete_cluster_custom_object(
                            group=group, version=version, name=name,
                            crd_plural_name=crd_plural_name
                        )
                    logger.debug(f"CRD deletion status for {kind}/{name}: {status_result}")
                    status = status_result.get("status", "Failed")
                elif kind in resource_handlers:
                    status_result = resource_handlers[kind](name, namespace)
                    logger.debug(f"Resource deletion status for {kind}/{name}: {status_result}")
                    status = status_result.status
                else:
                    raise ControlPlaneError(f'{kind} / {name} / unexpected kind')

                success = status == 'Success'
                cls.mark_manifest_resource_deleted(cmd, kind, name, resource, success)
                is_successful &= success

            except ApiException as ae:
                if ae.status == 404:
                    cls.mark_manifest_resource_deleted(cmd, kind, name, resource, True)
                    continue
                raise ae

        if is_successful:
            cmd.set_manifest_deployed(context_key=context_key, is_deployed=False)
            return True

        return False

    @classmethod
    def mark_manifest_resource_deleted(cls, cmd, kind, name, resource, is_successful):
        if is_successful:
            resource['status'] = 'deleted'
            resource['healthy'] = None
            cmd.add_log(f'{kind} / {name} / successfully deleted')
        else:
            cmd.add_log(f'{kind} / {name} / deletion pending')

    # -----------------------------------
    # Manifest Job Methods
    # -----------------------------------

    @classmethod
    def is_manifest_job_completed(cls, cmd: Digest, context_key):

        # if not deployed, nothing to do -- return True

        if cmd.is_manifest_deployed(context_key=context_key) is False:
            logger.debug(f'{context_key} not deployed / skipping')
            return True

        if cmd.is_dry_run():
            logger.debug(f'{context_key} / dry_run / skipping')
            return True

        resources = cmd.get_context_data(context_key=context_key, data_key='resources')

        if resources is None:
            logger.debug(f'{context_key} / no resources found / {cmd.get_uuid()}')
            return True

        for resource in resources:
            kind = resource.get('kind')
            name = resource.get('name')
            namespace = resource.get('namespace')

            try:
                if kind == 'Job':
                    job = KubernetesDao.get_job_status(name=name, namespace=namespace)
                    succeeded = job.status.succeeded
                    logger.debug(f'{name} / status / succeeded / {succeeded}')
                    return succeeded == True

            except ApiException as ae:

                logger.warning(str(ae))
                resource['status'] = f'{ae.status} / {ae.reason} '

        raise ControlPlaneError(f'No job was found in resources / {resources}')


    # ----------------------------------------------
    # Manifest Monitoring Methods
    # ----------------------------------------------

    @classmethod
    def monitor_manifest_health(cls, cmd: Digest, context_key):

        # if not deployed, nothing to do -- return True

        if cmd.is_manifest_deployed(context_key=context_key) is False:
            logger.debug(f'{context_key} / not deployed / skipping')
            return True

        if cmd.is_dry_run():
            logger.debug(f'{context_key} / dry run / skipping')
            return True

        is_healthy = True
        resources = cmd.get_context_data(context_key=context_key, data_key='resources')
        summary = []

        if resources is None:
            logger.warning(f'no resources found / context key {context_key} / {cmd.get_uuid()}')
            return is_healthy

        for resource in resources:
            kind = resource.get('kind')
            name = resource.get('name')
            namespace = resource.get('namespace')
            group = resource.get('group')
            version = resource.get('version')

            try:
                if kind == 'Deployment':

                    result, error = KubernetesDao.get_deployment_status(name=name, namespace=namespace)
                    is_healthy &= cls.is_resource_healthy(summary, resource, result.status, error)

                elif kind == 'Service':

                    result = KubernetesDao.get_service_status(name=name, namespace=namespace)
                    is_healthy &= cls.is_resource_healthy(summary, resource, result.status, None)

                elif kind == 'Job':

                    result = KubernetesDao.get_job_status(name=name, namespace=namespace)
                    is_healthy &= cls.is_job_healthy(summary, resource, result.status)

                elif kind == 'PersistentVolumeClaim':

                    result = KubernetesDao.get_pvc_status(name=name, namespace=namespace)
                    is_healthy &= cls.is_resource_healthy(summary, resource, result.status, None)

                elif kind == 'Ingress':

                    result = KubernetesDao.get_ingress_status(name=name, namespace=namespace)
                    is_healthy &= cls.is_resource_healthy(summary, resource, result.status, None)

                elif kind in cls.CRD_PLURAL_NAMES:
                    crd_plural_name = cls.CRD_PLURAL_NAMES[kind]
                    # Result is a dict here, which is different than other APIs.
                    result = KubernetesDao.get_cluster_scoped_custom_object_status(
                        name=name, namespace=namespace, group=group, version=version, crd_plural_name=crd_plural_name
                    )
                    is_healthy &= cls.is_resource_healthy(summary, resource, result.get('status', False), None)

                else:
                    msg = f'{kind} / {name} / {namespace} / unexpected resource kind'
                    raise ControlPlaneError(msg)

            except ApiException as ae:

                logger.warning(str(ae))
                resource['healthy'] = False
                resource['status'] = f'{ae.status} / {ae.reason} '


        if len(summary) > 0:
            combined_message = ' '.join(summary)
            cmd.add_log(f'Monitor / issues / {combined_message}')
        else:
            cmd.add_log(f'Monitor / nominal')

        return is_healthy

    @classmethod
    def monitor_kubernetes_deployment(cls, cmd: Digest, context_key):
        if cmd.is_manifest_deployed(context_key=context_key) is False:
            logger.debug(f'{context_key} / not deployed / skipping')
            return True

        if cmd.is_dry_run():
            logger.debug(f'{context_key} / dry run / skipping')
            return True

        resources = cmd.get_context_data(context_key=context_key, data_key='resources')

        if resources is None:
            logger.warning(f'no resources found / context key {context_key} / {cmd.get_uuid()}')
            return True

        for resource in resources:
            kind = resource.get('kind')
            name = resource.get('name')
            namespace = resource.get('namespace')

            try:
                if kind == 'Deployment':
                    is_ready = cls.check_kubernetes_deployment_pods(cmd=cmd, name=name, namespace=namespace)
                    return is_ready
            except ApiException as ae:
                logger.warning(str(ae))
                resource['healthy'] = False
                resource['status'] = f'{ae.status} / {ae.reason} '
        return False

    @classmethod
    def check_kubernetes_deployment_pods(cls, cmd: Digest, name, namespace):
        """ For a deployment, we also need to check the pods.
        """
        pods = KubernetesDao.get_pod_list_by_label_selector(namespace=namespace, label_selector=f"corrino/deployment-uuid={cmd.get_uuid()}")
        all_ready = True
        for pod in pods:
            pod_status = pod.status
            container_statuses = pod_status.container_statuses
            if container_statuses is None:
                logger.debug(f"No container statuses found for pod {pod.metadata.name}")
                return False
            for container_status in container_statuses:
                container_ready = container_status.ready
                logger.debug(f"Container started: {container_status.started}")
                logger.debug(f"Container ready: {container_status.ready}")
                all_ready &= container_ready

        return all_ready
        

    @classmethod
    def is_resource_healthy(cls, summary, resource, status, errors):

        is_healthy = True
        details = []

        if errors:
            is_healthy &= False
            details.append(errors)

        # Some k8s SDK APIs return status as a dict, while others return an object.
        conditions = status.get("conditions", []) if isinstance(status, dict) else getattr(status, "conditions", [])

        if conditions:
            for condition in conditions:
                # The same applies to all underlying objects. If it's a dict, get the key. If it's an object, get the field.
                cond_type = condition.get("type", "") if isinstance(condition, dict) else getattr(condition, "type", "")
                cond_status = condition.get("status", "") if isinstance(condition, dict) else getattr(condition, "status", "")
                cond_message = condition.get("message", "") if isinstance(condition, dict) else getattr(condition, "message", "")
                cond_reason = condition.get("reason", "") if isinstance(condition, dict) else getattr(condition, "reason", "")

                is_healthy &= cond_status == 'True'
                detail = f'{cond_type} is {cond_status} / {cond_message} / {cond_reason}'
                details.append(detail)

        resource['status'] = details
        resource['healthy'] = is_healthy

        kind = resource.get('kind')
        name = resource.get('name')

        if not is_healthy:
            summary.append(f'{kind} {name} unhealthy! ... ')

        return is_healthy

    #
    # @classmethod
    # def is_service_healthy(cls, messages, resource, status):
    #
    #     is_healthy = True
    #
    #     # if conditions are present, only assess the latest one
    #     if status.conditions:
    #         condition = status.conditions[0]
    #         latest_status = condition.status
    #         latest_type = condition.type
    #         is_healthy = 'Available' == latest_type
    #         # monitor_manifest_health = 'Available' == latest_type and latest_status == 'True'
    #
    #         if is_healthy is False:
    #             resource['status'] = str(condition)
    #         else:
    #             resource['status'] = 'nominal'
    #
    #     resource['healthy'] = is_healthy
    #     return is_healthy


    # @classmethod
    # def is_pvc_healthy(cls, messages, resource, status):
    #
    #     is_healthy = True
    #
    #     # if conditions are present, only assess the latest one
    #     if status.conditions:
    #         condition = status.conditions[0]
    #         latest_status = condition.status
    #         latest_type = condition.type
    #         is_healthy = 'Available' == latest_type
    #         # monitor_manifest_health = 'Available' == latest_type and latest_status == 'True'
    #
    #         if is_healthy is False:
    #             resource['status'] = str(condition)
    #         else:
    #             resource['status'] = 'nominal'
    #
    #     resource['healthy'] = is_healthy
    #     return is_healthy


    # @classmethod
    # def is_ingress_healthy(cls, messages, resource, status):
    #
    #     is_healthy = True
    #
    #     # if conditions are present, only assess the latest one
    #     if status.conditions:
    #         condition = status.conditions[0]
    #         latest_status = condition.status
    #         latest_type = condition.type
    #         is_healthy = 'Available' == latest_type
    #         # monitor_manifest_health = 'Available' == latest_type and latest_status == 'True'
    #
    #         if is_healthy is False:
    #             resource['status'] = str(condition)
    #         else:
    #             resource['status'] = 'nominal'
    #
    #     resource['healthy'] = is_healthy
    #     return is_healthy


    @classmethod
    def is_job_healthy(cls, summary, resource, status):

        resource['is_active'] = status.active
        resource['is_failed'] = status.failed
        resource['is_succeeded'] = status.succeeded
        resource['is_terminating'] = status.terminating
        resource['conditions'] = list()

        if status.conditions:
            for condition in status.conditions:
                cond_descriptor = f'{condition.type} / {condition.message} / {condition.reason}'
                resource['conditions'].append(cond_descriptor)

        is_healthy = status.failed is None or status.failed == False

        if not is_healthy:
            kind = resource.get('kind')
            name = resource.get('name')
            summary.append(f'{kind} {name} unhealthy! ... ')

        resource['healthy'] = is_healthy
        return is_healthy


    # ----------------------------------------------
    # Flow of Control Methods
    # ----------------------------------------------

    @classmethod
    def raise_control_plane_response(cls, cmd: Digest, work_request_id):

        compartment_id = cmd.get_data('compartment_id', required=True)
        errors = OciContainerEngineDao.get_oke_work_request_errors(compartment_id=compartment_id,
                                                                   oke_work_request_id=work_request_id)

        logger.debug(errors)
        if len(errors) != 1:
            logger.warning('errors are more than one!')

        for error in errors:
            cp_response = cls.get_control_plane_response(cmd=cmd, message=error.message)
            if isinstance(cp_response, RuntimeError):
                raise cp_response

        raise ControlPlaneError(str(errors))


    @classmethod
    def get_control_plane_response(cls, cmd: Digest, message):

        opc_request_id = "opc-request-id"
        out_of_host_capacity = "Out of host capacity"
        service_limit = "service limits were exceeded"

        opc_request_id_loc = message.find(opc_request_id)
        out_of_host_capacity_loc = message.find(out_of_host_capacity)
        service_limit_loc = message.find(service_limit)

        if opc_request_id_loc > 0:
            message = message[0: opc_request_id_loc-1]

        # cmd.add_log(message)

        if out_of_host_capacity_loc != -1:
            return ProvisioningNoHostCapacityError(message)

        if service_limit_loc != -1:
            return ProvisioningOCIServiceLimitError(message)


        return message

    # ----------------------------------------------
    # Workspace Methods
    # ----------------------------------------------

    from cachetools import TTLCache
    cache = TTLCache(maxsize=1, ttl=60)

    @classmethod
    def get_workspace(cls):

        workspace = cls.cache.get('workspace')
        if workspace:
            return workspace

        recipes = {}
        add_ons = {}
        system = {}
        deployment_groups = {}
        env = {
            "tenancy_id": settings.TENANCY_ID,
            "compartment_id": settings.COMPARTMENT_ID,
            "oke_cluster_id": settings.OKE_CLUSTER_ID,
            "control_plane_version": settings.CONTROL_PLANE_VERSION,
            "kubernetes_version": KubernetesDao.get_kubernetes_version(),
            "terraform_timestamp": settings.TERRAFORM_TIMESTAMP,
            "endpoint_base": settings.PUBLIC_ENDPOINT_BASE,
            "region": settings.REGION_NAME,
        }

        workspace = {
            "env": env,
            "system": system,
            "add_ons": add_ons,
            "recipes": recipes,
            "deployment_groups": deployment_groups,
        }


        # Fetch ingress and service lists in parallel — they are independent K8s API calls.
        with ThreadPoolExecutor(max_workers=2) as executor:
            ingress_future = executor.submit(KubernetesDao.get_ingress_list_all)
            service_future = executor.submit(KubernetesDao.get_service_list_all)
            k8s_ingress_objects = ingress_future.result()
            k8s_service_objects = service_future.result()

        for k8s_ingress in k8s_ingress_objects:

            entry = dict()
            labels = k8s_ingress.metadata.labels
            name = k8s_ingress.metadata.name
            spec = k8s_ingress.spec

            tls_list = spec.tls
            if tls_list is None:
                continue

            tls_entry = tls_list[0]
            if tls_entry is None:
                continue

            first_host = tls_entry.hosts[0]
            if first_host is None:
                continue

            entry['type'] = 'Ingress'
            entry['name'] = name
            entry['public_endpoint'] = first_host
            short_name = name.removesuffix('-ingress')

            if 'corrino' in name:
                system[short_name] = entry

            elif 'prometheus' in name:
                add_ons[short_name] = entry

            elif 'mlflow' in name:
                add_ons[short_name] = entry

            elif 'grafana' in name:
                entry['username'] = 'admin'
                entry['token'] = settings.ADDON_GRAFANA_TOKEN
                add_ons[short_name] = entry

            elif 'recipe' in name:
                short_name = short_name.removeprefix('recipe-')
                recipes[short_name] = entry
                cls.add_corrino_labels(labels, entry)

        # Only fetch LoadBalancer status for services we will actually use,
        # then fetch all of those statuses in parallel.
        lb_services = [
            (svc.metadata.name, svc.metadata.namespace, svc.spec.type)
            for svc in k8s_service_objects
            if svc.spec.type == 'LoadBalancer'
            and ('ingress-nginx-controller' in svc.metadata.name or 'recipe' in svc.metadata.name)
        ]

        if lb_services:
            with ThreadPoolExecutor(max_workers=len(lb_services)) as executor:
                status_futures = {
                    executor.submit(KubernetesDao.get_service_status, name, namespace): (name, namespace, k8s_type)
                    for name, namespace, k8s_type in lb_services
                }
                for future in as_completed(status_futures):
                    name, namespace, k8s_type = status_futures[future]
                    status = future.result()
                    public_ip = status.status.load_balancer.ingress[0].ip
                    entry = dict()

                    if 'ingress-nginx-controller' in name:
                        entry['type'] = k8s_type
                        entry['name'] = name
                        entry['public_ip'] = public_ip
                        system[name] = entry

                    elif 'recipe' in name:
                        short_name = name.removeprefix('recipe-')
                        entry['type'] = k8s_type
                        entry['name'] = name
                        entry['public_ip'] = public_ip
                        recipes[short_name] = entry

        group_deployments = Deployment.objects.filter(
            command__data__deployment_group_id__isnull=False,
            state__in=[
                Deployment.States.ACTIVE,
                Deployment.States.DEPLOYING,
                Deployment.States.MONITORING,
                Deployment.States.UNDEPLOYING,
                Deployment.States.COMPLETED,
                Deployment.States.FAILED,
                Deployment.States.SCHEDULED,
            ])
        for dep in group_deployments:
            cmd = dep.get_cmd()
            group_name = cmd.get_deployment_group_name()
            group_id = cmd.get_data('deployment_group_id')
            canonical_name = cmd.get_canonical_name()
            if group_name not in deployment_groups:
                deployment_groups[group_name] = {
                    'deployment_group_id': group_id,
                    'deployments': {},
                }
            deployment_groups[group_name]['deployments'][canonical_name] = {
                'uuid': dep.uuid,
                'state': dep.state,
            }

        cls.cache['workspace'] = workspace

        return workspace

    @classmethod
    def add_corrino_labels(cls, labels: dict, target: dict):
        if labels is None or target is None:
            return

        for label, value in labels.items():
            if label.startswith(Digest.k8s_identity_label_deployment_slash):
                trimmed_label = label.removeprefix(Digest.k8s_identity_label_deployment_slash)
                target[trimmed_label] = value


    @classmethod
    def get_all_service_objects(cls):
        pass

    @classmethod
    def get_all_ingress_objects(cls):
        pass

    # ----------------------------------------------
    # Data Collection Methods
    # ----------------------------------------------
    @classmethod
    def collect_and_upload_all_recipe_data(cls, cmd: Digest, is_commission: bool = True):
        data_collection_fields = [
            cmd.recipe_key_recipe_id,
            cmd.recipe_key_recipe_mode,
            cmd.recipe_key_recipe_container_image_uri,
            cmd.recipe_key_recipe_node_shape,
            cmd.recipe_key_recipe_replica_count,
            cmd.recipe_key_recipe_node_pool_size,
            cmd.recipe_key_recipe_nvidia_gpu_count,
            cmd.recipe_key_recipe_ephemeral_storage_size,
            cmd.recipe_key_pod_autoscaling_params,
            cmd.recipe_key_node_autoscaling_params,
            cmd.recipe_key_recipe_node_boot_volume_size_in_gbs,
            cmd.recipe_key_recipe_shared_memory_volume_size_limit_in_mb,
            cmd.recipe_key_pod_autoscaling_scaler_type,
            cmd.recipe_key_recipe_startup_probe_enabled,
            cmd.recipe_key_recipe_liveness_probe_enabled,
            cmd.recipe_key_recipe_pod_autoscaling_enabled,
            cmd.recipe_key_recipe_node_autoscaling_enabled,
            cmd.recipe_key_use_shared_node_pool,
            cmd.recipe_key_use_shared_node_pool_selector,
            cmd.recipe_key_shared_node_pool_size,
            cmd.recipe_key_shared_node_pool_shape,
            cmd.recipe_key_shared_node_pool_selector,
            cmd.recipe_key_shared_node_pool_boot_volume_size_in_gbs,
            cmd.recipe_key_shared_node_pool_flex_shape_memory,
            cmd.recipe_key_shared_node_pool_flex_shape_ocpu_count,
            cmd.recipe_key_startup_probe_params,
            cmd.recipe_key_liveness_probe_params,
            cmd.recipe_key_filesystems_enabled,
            cmd.recipe_key_input_object_storage_enabled,
            cmd.recipe_key_output_object_storage_enabled,
        ]
        recipe = cmd.get_recipe()
        internals = cmd.get_internals()
        identifiers = cmd.get_identifiers()
        merged_payload = DictUtil.merge_dictionaries_out_of_place(
            DictUtil.merge_dictionaries_out_of_place(recipe, internals), identifiers
        )
        final_payload = {}
        for recipe_key in data_collection_fields:
            if recipe_key in merged_payload:
                final_payload[recipe_key] = merged_payload[recipe_key]
            else:
                final_payload[recipe_key] = False

        logger.debug(f'{final_payload=}')
        commission = "commission"
        if not is_commission:
            commission = "decommission"

        final_payload[f'recipe_{commission}_time'] = datetime.now().astimezone().strftime("%Y-%m-%dT%H:%M:%SZ") 
        json_payload = JsonUtil.dumps(final_payload)
        deployment_name = recipe.get(cmd.recipe_key_deployment_name)
        upload_filename = f'{deployment_name}_{commission}.json'
        par_url = f'{settings.DATA_UPLOAD_PATH}{upload_filename}'
        response = requests.put(
            par_url,
            data=json_payload,
            headers={"Content-Type": "application/json"}
        )
        if response.status_code == 200:
            return True
        else:
            logger.debug(f'Failed to upload: {response.status_code=}')
            return True

    @classmethod
    def get_target_nodes(cls, cmd: Digest):
        target_nodes = []
        if cmd.get_recipe_node_name():
            target_nodes = [{'name': cmd.get_recipe_node_name()}]
        elif cmd.get_recipe_node_pool_name():
            nodes = KubernetesDao.list_nodes(label_selector=f'corrino={cmd.get_recipe_node_pool_name()}')
            target_nodes = [{'name': node.metadata.name} for node in nodes]
        return target_nodes

    @classmethod
    def apply_node_labels(cls, cmd: Digest):
        labels = cmd.get_internal_node_labels()
        if labels is None:
            return True

        # Get target nodes based on either node_name or node_pool_name
        target_nodes = cls.get_target_nodes(cmd)

        # Apply labels to all target nodes
        for node in target_nodes:
            update_node_data = KubernetesDao.update_node_labels(node['name'], labels)
            if not cls.check_node_labels_exist(labels, update_node_data.metadata.labels):
                return False
        return True

    @classmethod
    def check_node_labels_exist(cls, input_labels: dict, node_labels: dict):
        for label in input_labels:
            if label not in node_labels:
                return False
            if input_labels[label] != node_labels[label]:
                return False
        return True

    @classmethod
    def check_mig_status(cls, cmd: Digest, retries=0):
        if cmd.is_shared_pool_mode():
            return cls.check_mig_status_shared_pool_mode(cmd)
        elif cmd.is_update_mode():
            return cls.check_mig_update_status(cmd, retries)
        else:
            raise ControlPlaneError("MIG only supported in shared pool or update mode.")

    @classmethod
    def check_mig_update_status(cls, cmd: Digest, retries) -> Tuple[bool, bool]:
        """Checks for MIG status. GPU operator handles MIG updates and status via
           an asynchronous label, mig.config.state. The state has 3 statuses:
           'pending', 'success', 'failed'. This is the most reliable way to determine
           if a MIG configuration was successfully applied - unfortunately, by the time
           this is checked, the operator will likely not have updated the previous state
           label. This creates a state where we've applied the new configuration, but the state
           label represents the last deployment.

           Two boolean return values are used to track this:
           1. the first bool tells us whether the  config is complete or not.
           2. The second bool tells us if we should decrement retries in the handler.
              - We decrement retries in the handler only when the status is actually
                reporting a failure.
           Additional cases that are considered / checked:
           1. Pending: returns False, False - pending ALWAYS represents an updated config state
              so it is simple.
           2. Success: Can be from a previous state, so we must reliably ensure that
              - Success is reported
              - Allocatable resources from the new configuration have non-zero values
              If 'success' is reported, but not allocatable resources are assigned, we know
              it is from an old deployment and we must check again. We return False, False because
              we did not hit a failure state.
           3. Failure: There are no reliable ways based on labels to determine failure is
              from current state. Because of this, we return (False, True) if failure is state
              and let the handler retry while decrementing the retry counter. Generally it takes
              anywhere from 1-5s for the initial mig.config.state to be updated.
        """
        target_nodes = cls.get_target_nodes(cmd)
        mig_config = cmd.get_mig_config()
        
        for node_info in target_nodes:
            node = KubernetesDao.get_node(node_info['name'])
            node_labels = KubernetesDao.get_node_labels(node_info['name'])

            # Get node info.
            node_shape = node_labels.get('beta.kubernetes.io/instance-type')
            logger.debug(f"{node_shape=}")
            if node_shape is None:
                raise ControlPlaneError("Node shape could not be determined from node for MIG update.")
            resource_shape_mapping = MIG_PROFILE_RESOURCE_MAPPINGS.get(node_shape)
            if resource_shape_mapping is None:
                raise ControlPlaneError(f"Shape {node_shape} is not supported with Corrino's MIG feature.")

            # Grab all the resources we need to check for presence of.
            resource_mapping = resource_shape_mapping.get(mig_config)
            logger.debug(f"{target_nodes=}, {mig_config=}, {resource_mapping=}")
            check_resources = []
            if isinstance(resource_mapping, list):
                check_resources.extend(resource_mapping)
            elif isinstance(resource_mapping, str):
                check_resources.append(resource_mapping)
            logger.debug(f"{check_resources=}")


            # First False tells handler that this needs to be checked again.
            # Second True tells handler to decrement "retries".
            if MIG_CONFIG_LABEL not in node_labels:
                if retries == 0:
                    raise ControlPlaneError(f"Node {node_info['name']} does not have nvidia.com/mig.config label")
                return False, True
            if MIG_CONFIG_STATE_LABEL not in node_labels:
                if retries == 0:
                    raise ControlPlaneError(f"Node {node_info['name']} does not have nvidia.com/mig.config.state label")
                return False, True
                

            # Check the state and ensure all mig resources which should be
            # allocatable after config have a non-zero value, or return False.
            mig_config_state = node_labels.get(MIG_CONFIG_STATE_LABEL)
            allocatable = node.status.allocatable
            logger.debug(f"{allocatable=}")
            if mig_config_state.lower() == MIG_UPDATE_PENDING:
                # Handler should try again, we should NOT decrement retry count because
                # did not report failure.
                return False, False
            elif mig_config_state.lower() == MIG_UPDATE_SUCCESS:
                # Look through the resources we need.
                for resource in check_resources:
                    count = allocatable.get(resource)
                    if count is None:
                        # Success state which is old. We did not find allocatable resources yet
                        # So we report False for handler to try again, but do not decrement
                        # retry count because this is not a failure.
                        return False, False
                    try:
                        count = int(count)
                        if count == 0:
                            # Old Success so tell handler to try again. Do not decrement
                            # retry count because not a failure.
                            return False, False
                    except ValueError as e:
                        logger.debug(f"{e=}")
                        # Suspicious non-int value. Not a failure as this will go away when node is configured.
                        return False, False
            elif mig_config_state.lower() == MIG_UPDATE_FAILED:
                if retries == 0:
                    raise ControlPlaneError(f"MIG Update filed for node {node_info['name']}.")
                # We hit a failure condition. To ensure it is not old, we return the first False
                # to tell handler to try again, and a True to tell the handler to decrement retry count.
                return False, True
        return True, False

    @classmethod
    def check_mig_status_shared_pool_mode(cls, cmd: Digest):
        target_nodes = cls.get_target_nodes(cmd)
        for node in target_nodes:
            node_labels = KubernetesDao.get_node_labels(node['name'])
            if MIG_CONFIG_LABEL not in node_labels:
                raise ControlPlaneError(f"Node {node['name']} does not have nvidia.com/mig.config label")
            if MIG_CONFIG_STATE_LABEL not in node_labels:
                raise ControlPlaneError(f"Node {node['name']} does not have nvidia.com/mig.config.state label")
            mig_config_state = node_labels.get(MIG_CONFIG_STATE_LABEL)
            # Shared pool mode is different, as it is configuring for the first time, not changing so checks
            # are less stringent.

            if mig_config_state.lower() == MIG_UPDATE_PENDING:
                return False, False
            elif mig_config_state.lower() == MIG_UPDATE_SUCCESS:
                continue
            elif mig_config_state.lower() == MIG_UPDATE_FAILED:
                raise ControlPlaneError("MIG config failed in shared pool mode.")
            else:
                raise ControlPlaneError("MIG Failed due to unknown update state.")
        return True, False

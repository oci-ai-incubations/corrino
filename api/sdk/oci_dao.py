from api.control_plane.sentinel import control_plane_sentinel
from api.sdk.k8s_dao import KubernetesDao
from api.sdk.oci_client import *
import oci
from django.conf import settings
import logging
from typing import List

logger = logging.getLogger("sdk")

class OciIdentityDao(object):

    @classmethod
    def get_compartment_id(cls):
        return settings.COMPARTMENT_ID

    @classmethod
    @control_plane_sentinel(label='get_compartments')
    def get_compartments(cls):
        response = get_identity_client().list_compartments(compartment_id=cls.get_compartment_id())
        return response.data

    @classmethod
    def get_tenancy_id(cls):
        return settings.TENANCY_ID

    @classmethod
    @control_plane_sentinel(label='get_tenancy')
    def get_tenancy(cls):
        response = get_identity_client().get_tenancy(tenancy_id=cls.get_tenancy_id())
        return response.data

    @classmethod
    @control_plane_sentinel(label='get_regions')
    def get_regions(cls):
        response = get_identity_client().list_regions()
        return response.data

    @classmethod
    @control_plane_sentinel(label='get_region_subscriptions')
    def get_region_subscriptions(cls):
        response = get_identity_client().list_region_subscriptions(tenancy_id=cls.get_tenancy_id())
        return response.data

    @classmethod
    @control_plane_sentinel(label='get_availability_domains')
    def get_availability_domains(cls):
        response = get_identity_client().list_availability_domains(compartment_id=OciIdentityDao.get_compartment_id())
        return response.data


class OciComputeDao(object):


    @classmethod
    @control_plane_sentinel(label='get_compute_shapes')
    def get_compute_shapes(cls):

        #         func = get_limits_client().list_limit_values
        #         response = oci.pagination.list_call_get_all_results(list_func_ref=func,
        #                                                             service_name=service_name,
        #                                                             compartment_id=OciIdentityDao.get_tenancy_id())

        func = get_compute_client().list_shapes
        response =  oci.pagination.list_call_get_all_results(list_func_ref=func,
                                                             compartment_id=OciIdentityDao.get_compartment_id())
        return response.data

    @classmethod
    @control_plane_sentinel(label='get_compute_images')
    def get_compute_images(cls):
        response = get_compute_client().list_images(compartment_id=OciIdentityDao.get_compartment_id())
        return response.data

    @classmethod
    @control_plane_sentinel(label='get_image_shape_compatibility_entries')
    def get_image_shape_compatibility_entries(cls, image_id):
        response = get_compute_client().list_image_shape_compatibility_entries(image_id=image_id)
        return response.data

    @classmethod
    @control_plane_sentinel(label='get_image_shape_compatibility_entry')
    def get_image_shape_compatibility_entry(cls, image_id, shape_name):
        response = get_compute_client().get_image_shape_compatibility_entry(image_id=image_id, shape_name=shape_name)
        return response.data


    @classmethod
    @control_plane_sentinel(label='get_capacity_report')
    def get_capacity_report(cls, shape_name, ocpus, memory_in_gbs, availability_domain):

        shape_config = oci.core.models.CapacityReportInstanceShapeConfig()
        shape_config.memory_in_gbs = memory_in_gbs
        shape_config.ocpus = ocpus

        shape_details = oci.core.models.CreateCapacityReportShapeAvailabilityDetails()
        shape_details.instance_shape = shape_name
        shape_details.instance_shape_config = shape_config

        details = oci.core.models.CreateComputeCapacityReportDetails()
        details.compartment_id = OciIdentityDao.get_compartment_id()
        details.availability_domain = availability_domain
        details.shape_availabilities = [shape_details]

        response = get_compute_client().create_compute_capacity_report(create_compute_capacity_report_details=details)
        return response.data


class OciNetworkDao(object):

    @classmethod
    @control_plane_sentinel(label='get_subnets')
    def get_subnets(cls, vcn_id):
        response = get_network_client().list_subnets(compartment_id=OciIdentityDao.get_compartment_id())

        selection = []
        for subnet in response.data:
            if subnet.vcn_id == vcn_id:
                selection.append(subnet)

        return selection
    
    @classmethod
    @control_plane_sentinel(label="get_private_ip")
    def get_private_ip(cls, private_ip_ocid):
        response = get_network_client().get_private_ip(private_ip_ocid)
        return response.data


class OciContainerEngineDao(object):

    # any node will support at least 31 pods.  Some shapes will support more.  Max per Kubernetes is 110 pods.
    # see https://docs.public.oneportal.content.oci.oraclecloud.com/en-us/iaas/Content/ContEng/Concepts/contengpodnetworking_topic-OCI_CNI_plugin.htm

    DEFAULT_MAX_PODS_PER_NODE = 31

    compatible_image_map = None

    @classmethod
    @control_plane_sentinel(label='get_node_pool')
    def get_node_pool(cls, node_pool_id):
        response = get_ce_client().get_node_pool(node_pool_id=node_pool_id)
        return response.data


    @classmethod
    @control_plane_sentinel(label='create_node_pool')
    def create_node_pool(cls, compartment_id, cluster_id, pool_name, pool_size,
                         node_shape, node_memory_in_gbs, node_ocpu_count,
                         image_id, node_boot_volume_size_in_gbs, subnet_id,
                         availability_domain, cni_type,
                         max_pods_per_node=None, node_metadata=None,
                         node_labels=None):

        """
        """

        # -------------------------------
        # CreateNodePoolDetails
        # -------------------------------

        details = oci.container_engine.models.CreateNodePoolDetails()
        details.name = pool_name
        details.compartment_id = compartment_id
        details.cluster_id = cluster_id
        details.node_shape = node_shape
        details.node_metadata = node_metadata
        details.kubernetes_version = KubernetesDao.get_kubernetes_version()

        if node_labels:
            details.initial_node_labels = []
            for k,v in node_labels.items():
                details.initial_node_labels.append(oci.container_engine.models.KeyValue(key=k,value=v))

        # -------------------------------
        # NodeSourceViaImageDetails
        # -------------------------------

        node_source_details = oci.container_engine.models.NodeSourceViaImageDetails()

        if node_boot_volume_size_in_gbs:
            node_source_details.boot_volume_size_in_gbs = node_boot_volume_size_in_gbs

        node_source_details.image_id = image_id

        # -------------------------------
        # CreateNodeShapeConfigDetails
        # -------------------------------

        node_shape_config_details = oci.container_engine.models.CreateNodeShapeConfigDetails()

        if node_memory_in_gbs:
            node_shape_config_details.memory_in_gbs = float(node_memory_in_gbs)

        if node_ocpu_count:
            node_shape_config_details.ocpus = float(node_ocpu_count)

        # -------------------------------
        # CreateNodePoolNodeConfigDetails
        # -------------------------------

        node_config_details = oci.container_engine.models.CreateNodePoolNodeConfigDetails()

        if not pool_size:
            pool_size = 1

        # If no request of max pods, set to a sufficiently large value

        if max_pods_per_node is None:
            max_pods_per_node = cls.DEFAULT_MAX_PODS_PER_NODE

        node_config_details.size = int(pool_size)
        node_pool_pod_network_option_details = oci.container_engine.models.OciVcnIpNativeNodePoolPodNetworkOptionDetails()
        node_pool_pod_network_option_details.cni_type = cni_type
        node_pool_pod_network_option_details.pod_subnet_ids = [subnet_id]
        node_pool_pod_network_option_details.max_pods_per_node = max_pods_per_node

        placement_config_details = oci.container_engine.models.NodePoolPlacementConfigDetails()
        placement_config_details.availability_domain = availability_domain
        placement_config_details.subnet_id = subnet_id

        details.node_config_details = node_config_details
        details.node_shape_config = node_shape_config_details
        details.node_source_details = node_source_details
        node_config_details.placement_configs = [placement_config_details]
        node_config_details.node_pool_pod_network_option_details = node_pool_pod_network_option_details

        response = get_ce_client().create_node_pool(create_node_pool_details=details)
        oke_work_request_id = response.headers.get('opc-work-request-id')
        return cls.get_oke_work_request(oke_work_request_id=oke_work_request_id)

    #---------------------
    # Autoscaling stuff
    #---------------------
    @classmethod
    @control_plane_sentinel(label='get_cluster_addon')
    def get_addon(cls, cluster_id, addon_name):
        """ Generic addon getter """
        try:
            response = get_ce_client().get_addon(
                cluster_id=cluster_id,
                addon_name=addon_name
            ).data
        except oci.exceptions.ServiceError:
            response = []
        return response


    @classmethod
    @control_plane_sentinel(label='install_named_cluster_addon')
    def install_addon(cls, cluster_id, addon_name, configurations, is_override_existing=False):
        """ Generic addon installer """

        response = get_ce_client().install_addon(
            cluster_id=cluster_id,
            install_addon_details=oci.container_engine.models.InstallAddonDetails(
                addon_name=addon_name,
                configurations=configurations,
                is_override_existing=is_override_existing
            )
        )
        oke_work_request_id = response.headers.get('opc-work-request-id')
        return cls.get_oke_work_request(oke_work_request_id=oke_work_request_id)


    @classmethod
    @control_plane_sentinel(label='delete_named_cluster_addon')
    def disable_addon(cls, cluster_id, addon_name, is_remove_existing_add_on=False):
        """ Generic addon disabler """

        response = get_ce_client().disable_addon(
            cluster_id=cluster_id,
            addon_name=addon_name,
            is_remove_existing_add_on=is_remove_existing_add_on
        )
        oke_work_request_id = response.headers.get('opc-work-request-id')
        return cls.get_oke_work_request(oke_work_request_id=oke_work_request_id)


    @classmethod
    @control_plane_sentinel(label='install_or_disable_autoscaler_addon')
    def install_autoscaler_addon(cls, cluster_id, node_pool_id, min_nodes, max_nodes, remove_policy=False):
        """ Autoscaling specific addon installer """

        logger.debug(f"{remove_policy=}")
        new_policy = f'{min_nodes}:{max_nodes}:{node_pool_id}'
        existing_addon = cls.get_addon(cluster_id=cluster_id, addon_name="ClusterAutoscaler")
        existing_configurations = []
        is_override_existing = False
        # An addon existed for ClusterAutoscaler. Override.
        if existing_addon:
            existing_configurations = existing_addon.configurations
            is_override_existing = True
        logger.debug(f"{existing_addon=}")
        # Addons are at the cluster level. Specifically looking for the ClusterAutoscaler
        # Addon, which can have multiple policies. Filtering down policies in the addon
        # to the "nodes" policy, which looks like:
        # { "key": "nodes", "value": "1:5:ocid1.nodepool...,2:6:ocid1.nodepool..."}
        existing_policies = [
            config.value for config in existing_configurations if config.key == "nodes"
        ]
        combined_policies = ""

        # "nodes" is a single policy that can have multiple, comma separated entries.
        # Update them with new entry if they exist, otherwise create a new one.
        if existing_policies:
            # "1:5:ocid1.nodepool...,2:6:ocid1.nodepool..." bomes:
            # ["1:5:ocid1.nodepool...", "2:6:ocid1.nodepool..."]
            all_policies = existing_policies[0].split(',')
            logger.debug(f'{all_policies=}')
            # Check if node pool already exists in policy
            existing_policy_index = None
            for i, policy in enumerate(all_policies):
                policy_pool_id = policy.split(':')[-1]
                if node_pool_id == policy_pool_id:
                    existing_policy_index = i
                    break
            
            # All policy updates are done via install (even deletes).
            # If a we are removing during decommmission, we delete the item.
            # elif a policy was found, update it.
            # Else, append the new policy if not found.
            logger.debug(f"{existing_policy_index=}")
            if existing_policy_index is not None and remove_policy:
                del all_policies[existing_policy_index]
                logger.debug(f"Deleted existing policy. {all_policies=}")
                # We cannot install a policy with no configurations, so disable it.
                if len(all_policies) == 0:
                    return cls.disable_addon(cluster_id=cluster_id,
                                             addon_name="ClusterAutoscaler",
                                             is_remove_existing_add_on=remove_policy)
            elif existing_policy_index is not None:
                all_policies[existing_policy_index] = new_policy
            else:
                all_policies.append(new_policy)
            # Join the updated policies back into a single string
            combined_policies = ','.join(all_policies)
        else:
            # No existing policies
            combined_policies = new_policy
        logger.debug(f"{combined_policies=}")
        configurations = [
            oci.container_engine.models.AddonConfiguration(
                key="nodes",
                value=combined_policies
            )
        ]
        return cls.install_addon(cluster_id=cluster_id,
                                 addon_name="ClusterAutoscaler",
                                 configurations=configurations,
                                 is_override_existing=is_override_existing)
    
    #---------------------
    # End Autoscaling Stuff
    #---------------------

    @classmethod
    @control_plane_sentinel(label='get_oke_work_request')
    def get_oke_work_request(cls, oke_work_request_id):

        response = get_ce_client().get_work_request(work_request_id=oke_work_request_id)
        return response.data

    # @classmethod
    # def get_oke_work_request(cls, oke_work_request_id):
    #
    #     try:
    #         response = get_ce_client().get_work_request(work_request_id=oke_work_request_id)
    #         return response.data
    #
    #     except Exception as e:
    #         logger.exception(e)
    #         raise ControlPlaneError(f'error / get_oke_work_request / {e}')

    @classmethod
    @control_plane_sentinel(label='get_oke_work_request_errors')
    def get_oke_work_request_errors(cls, compartment_id, oke_work_request_id):
        response = get_ce_client().list_work_request_errors(compartment_id=compartment_id,
                                                            work_request_id=oke_work_request_id)
        return response.data

    # @classmethod
    # def get_oke_work_request_errors(cls, compartment_id, oke_work_request_id):
    #     try:
    #         response = get_ce_client().list_work_request_errors(compartment_id=compartment_id,
    #                                                             work_request_id=oke_work_request_id)
    #         return response.data
    #
    #     except Exception as e:
    #         logger.exception(e)
    #         raise ControlPlaneError(f'error / get_oke_work_request_errors / {e}')

    @classmethod
    @control_plane_sentinel(label='list_oke_work_requests')
    def list_oke_work_requests(cls):
        response = get_ce_client().list_work_requests(compartment_id=OciIdentityDao.get_compartment_id())
        return response.data

    @classmethod
    @control_plane_sentinel(label='list_oke_work_requests')
    def delete_node_pool(cls, node_pool_id):

        response = get_ce_client().delete_node_pool(node_pool_id=node_pool_id)
        oke_work_request_id = response.headers.get('opc-work-request-id')
        work_request = cls.get_oke_work_request(oke_work_request_id=oke_work_request_id)
        return work_request

    # @classmethod
    # def delete_node_pool(cls, node_pool_id):
    #
    #     try:
    #         response = get_ce_client().delete_node_pool(node_pool_id=node_pool_id)
    #         oke_work_request_id = response.headers.get('opc-work-request-id')
    #         work_request = cls.get_oke_work_request(oke_work_request_id=oke_work_request_id)
    #         return work_request
    #
    #     except Exception as e:
    #         logger.exception(e)
    #         raise ControlPlaneError(f'error / delete_node_pool / {e}')

    @classmethod
    @control_plane_sentinel(label='get_oke_cluster')
    def get_oke_cluster(cls, cluster_id):

        response = get_ce_client().get_cluster(cluster_id=cluster_id)
        return response.data


    @classmethod
    @control_plane_sentinel(label='get_oke_node_pool_options')
    def get_oke_node_pool_options(cls, oke_cluster_id):

        response = get_ce_client().get_node_pool_options(oke_cluster_id)
        return response.data



class OciWorkRequestDao(object):

    @classmethod
    @control_plane_sentinel(label='get_work_request')
    def get_request(cls, work_request_id):
        response = get_work_request_client().get_work_request(work_request_id=work_request_id)
        return response.data

    @classmethod
    @control_plane_sentinel(label='list_work_requests')
    def list_work_requests(cls):
        response = get_work_request_client().list_work_requests(compartment_id=OciIdentityDao.get_compartment_id())
        return response.data


class OciLimitsDao(object):

    @classmethod
    @control_plane_sentinel(label='get_resource_availability')
    def get_resource_availability(cls, service_name, limit_name):
        response = get_limits_client().get_resource_availability(service_name=service_name,
                                                                 limit_name=limit_name,
                                                                 compartment_id=OciIdentityDao.get_tenancy_id())
        return response.data

    @classmethod
    # @control_plane_sentinel(label='get_compute_resource_availability')
    def get_compute_resource_availability(cls, limit_name, availability_domain):
        response = get_limits_client().get_resource_availability(service_name='compute',
                                                                 limit_name=limit_name,
                                                                 availability_domain=availability_domain,
                                                                 compartment_id=OciIdentityDao.get_tenancy_id())
        return response.data

    @classmethod
    # @control_plane_sentinel(label='list_limit_values')
    def list_limit_values(cls, service_name):

        func = get_limits_client().list_limit_values
        response = oci.pagination.list_call_get_all_results(list_func_ref=func,
                                                            service_name=service_name,
                                                            compartment_id=OciIdentityDao.get_tenancy_id())
        return response.data

    @classmethod
    # @control_plane_sentinel(label='list_compute_limit_values')
    def list_compute_limit_values(cls):

        func = get_limits_client().list_limit_values
        response = oci.pagination.list_call_get_all_results(list_func_ref=func,
                                                            service_name="compute",
                                                            compartment_id=OciIdentityDao.get_tenancy_id())
        return response.data

    @classmethod
    # @control_plane_sentinel(label='list_compute_limit_values_for_region')
    def list_compute_limit_values_for_region(cls, region_name):
        response = get_limits_client_for_region(region_name=region_name).list_limit_values(service_name="compute",
                                                                                           compartment_id=OciIdentityDao.get_tenancy_id(),
                                                                                           limit=None)
        return response.data

    @classmethod
    # @control_plane_sentinel(label='list_limit_definitions')
    def list_limit_definitions(cls):
        response = get_limits_client().list_limit_definitions(compartment_id=OciIdentityDao.get_tenancy_id())
        return response.data

    @classmethod
    # @control_plane_sentinel(label='list_compute_limit_definitions')
    def list_compute_limit_definitions(cls):

        response = oci.pagination.list_call_get_all_results(get_limits_client().list_limit_definitions,
                                                            compartment_id=OciIdentityDao.get_tenancy_id(),
                                                            service_name='compute')
        size1 = len(response.data)

        response = get_limits_client().list_limit_definitions(compartment_id=OciIdentityDao.get_tenancy_id(),
                                                              service_name='compute')
        size2 = len(response.data)

        return response.data

    @classmethod
    # @control_plane_sentinel(label='list_services')
    def list_services(cls):
        response = get_limits_client().list_services(compartment_id=OciIdentityDao.get_tenancy_id())
        return response.data


class OciObjectStorageDao(object):

    @classmethod
    @control_plane_sentinel(label='get_bucket_list')
    def get_bucket_list(cls):

        func = get_object_storage_client().list_buckets
        response = oci.pagination.list_call_get_all_results(list_func_ref=func,
                                                            namespace_name=settings.TENANCY_NAMESPACE,
                                                            compartment_id=OciIdentityDao.get_compartment_id())
        return response.data

    @classmethod
    @control_plane_sentinel(label='get_object_list')
    def get_object_list(cls, bucket_name):

        func = get_object_storage_client().list_objects
        response = oci.pagination.list_call_get_all_results(list_func_ref=func,
                                                            bucket_name=bucket_name)
        return response.data

    @classmethod
    @control_plane_sentinel(label='get_bucket_info')
    def get_bucket_info(cls, bucket_name):
        """
        Returns the bucket object if accessible, otherwise None
        """

        try:
            response = get_object_storage_client().get_bucket(namespace_name=settings.TENANCY_NAMESPACE,
                                                              bucket_name=bucket_name)
            return response.data
        except oci.exceptions.ServiceError as error:
            logger.warning(f'unable to fetch bucket information / {bucket_name} / {error.code}')

        return None


    @classmethod
    @control_plane_sentinel(label='create_bucket')
    def create_bucket(cls, bucket_name):

        details = oci.object_storage.models.CreateBucketDetails()
        response = get_object_storage_client().create_bucket(namespace_name=settings.TENANCY_NAMESPACE,
                                                             create_bucket_details=details)
        return response.data


    @classmethod
    @control_plane_sentinel(label='is_bucket_accessible')
    def is_bucket_accessible(cls, bucket_name):

        try:
            response = cls.get_bucket_info(bucket_name=bucket_name)
            return response.data

        except Exception as e:
            return False


class OciFileStorageDao(object):

    @classmethod
    @control_plane_sentinel(label="get_file_system")
    def get_file_system(cls, file_system_ocid):
        try:
            response = get_file_storage_client().get_file_system(file_system_id=file_system_ocid)
            return response.data
        except oci.exceptions.ServiceError as error:
            logger.warning(f'unable to fetch file system information for ocid / {file_system_ocid} / {error.code}')
        return None
    
    @classmethod
    @control_plane_sentinel(label="get_mount_target")
    def get_mount_target(cls, mount_target_ocid):
        try:
            response = get_file_storage_client().get_mount_target(mount_target_id=mount_target_ocid)
            return response.data
        except oci.exceptions.ServiceError as error:
            logger.warning(f'unable to fetch mount target information for ocid / {mount_target_ocid} / {error.code}')
        return None
    
    @classmethod
    @control_plane_sentinel(label="list_exports")
    def list_exports(cls):
        list_func = get_file_storage_client().list_exports
        response = oci.pagination.list_call_get_all_results(list_func_ref=list_func,
                                                            compartment_id=OciIdentityDao.get_compartment_id())
        return response.data

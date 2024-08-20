import base64

import utils.utils_file
from api.cmd import CorrinoCmd
from api.exceptions import CommissioningError, DecommissioningError, RecipeError, \
    ProvisioningNoCapacityInAvailDomainError, ControlPlaneError
from api.handlers.abstract_handler import AbstractHandler
from api.sdk.oci_dao import OciContainerEngineDao, OciIdentityDao, OciNetworkDao, OciComputeDao
from django.conf import settings

import logging

logger = logging.getLogger("corrino")

class NodePoolHandler(AbstractHandler):
    """
    If no node pool ID exists, attempt to provision the pool.  If errors occur, report and terminate.
    Ephemeral error examples are no shape instance available, a dependency is not available yet etc.
    Recoverable error examples include permissions / not authorized.  Fatal error examples are logic issues.

    If node pool ID exists, evaluate pool to be certain it meets recipe requirements and is ready for service.
    Confirm readiness of pool and nodes.  If errors or issues are detected, take corrective action if needed
    and report issues if present.
    """

    availability_domains = None
    compatible_image_map = None

    @classmethod
    def get_display_name(cls):
        return 'Node Pool'

    @classmethod
    def handle_step(cls, cmd: CorrinoCmd):
        """
       CP entry point.
        """

        if cmd.is_recipe_bypassing_node_pool_provisioning():
            return True

        cls.create_node_pool_if_needed(cmd)
        return cls.is_work_request_completed(cmd) and \
               cls.is_node_pool_ready(cmd)


    @classmethod
    def is_node_pool_ready(cls, cmd: CorrinoCmd) -> bool:
        """
        """

        node_pool_id = cmd.get_data('node_pool_id')

        if node_pool_id:
            node_pool = OciContainerEngineDao.get_node_pool(node_pool_id=node_pool_id)
            node_pool_state = node_pool.lifecycle_state
            node_pool_state_details = node_pool.lifecycle_details

            if node_pool_state == 'ACTIVE':
                return True
            else:
                cmd.add_log(f'Node Pool / lifecycle state / {node_pool_state} /details / {node_pool_state_details}')

        return False


    @classmethod
    def is_work_request_completed(cls, cmd: CorrinoCmd) -> bool:
        """
        """

        work_request_id = cmd.get_data('node_pool_create_request_id')
        if work_request_id:

            work_request = OciContainerEngineDao.get_oke_work_request(oke_work_request_id=work_request_id)
            status = work_request.status
    
            if status == 'SUCCEEDED':
                # this is too chatty
                # cmd.add_log(f'Node Pool / node pool successfully created')
                return True
    
            elif status in ["ERROR", "FAILED"]:
                cmd.add_log(f'Node Pool / node pool creation failed')
                cls.log_work_request_errors(cmd=cmd, work_request_id=work_request_id)
                raise CommissioningError(f'error during steps to provision node pool')

            else:
                # the work request is still processing ... need to wait
                cmd.add_log(f'Node Pool / provisioning state / {status}')

        return False
    

    @classmethod
    def log_work_request_errors(cls, cmd: CorrinoCmd, work_request_id):
        compartment_id = cmd.get_data('compartment_id', required=True)
        errors = OciContainerEngineDao.get_oke_work_request_errors(compartment_id=compartment_id,
                                                                   oke_work_request_id=work_request_id)

        logger.debug(errors)
        for error in errors:
            message = error.message
            cmd.log_error(message)


    @classmethod
    def create_node_pool_if_needed(cls, cmd: CorrinoCmd):
        """
        Marshals information for the OCI client call.
        """

        # if there is an existing work request, done

        node_pool_create_request_id = cmd.get_data('node_pool_create_request_id')
        if node_pool_create_request_id:
            return

        recipe = cmd.get_data(CorrinoCmd.recipe_key, required=True)
        recipe_name = recipe.get(CorrinoCmd.recipe_key_deployment_name)
        canonical_name = cmd.get_canonical_name()

        # node_desc = recipe.get('node')

        compartment_id = cmd.get_data('compartment_id', required=True)
        oke_cluster_id = cmd.get_data('oke_cluster_id', required=True)
        pool_name = cls.assign_pool_name(recipe_name)

        # node_count = node_desc.get("node_count")
        # node_shape = node_desc.get("node_shape")
        # node_memory_in_gbs = node_desc.get("node_memory_in_gbs")
        # ocpu_count = node_desc.get("ocpu_count")

        pool_size = recipe.get(CorrinoCmd.recipe_key_recipe_node_pool_size)
        node_shape = recipe.get(CorrinoCmd.recipe_key_recipe_node_shape)
        node_memory_in_gbs = recipe.get(CorrinoCmd.recipe_key_recipe_flex_shape_memory_size_in_gbs)
        node_boot_volume_size_in_gbs = recipe.get(CorrinoCmd.recipe_key_recipe_node_boot_volume_size_in_gbs)
        ocpu_count = recipe.get(CorrinoCmd.recipe_key_recipe_flex_shape_ocpu_count)

        # selections of subnet, AD and compute image are handled automatically.
        # we may need to introduce recipe controls for these selections at some point.
        # Selection of subnet - must be a private subnet.
        # Ransom selection of AD2 or AD3 if multi-AD region.
        # Random selection of compatible image for the given shape.

        cluster = OciContainerEngineDao.get_oke_cluster(cluster_id=oke_cluster_id)

        subnet_id = cls.select_subnet(cluster=cluster).id
        cmd.add_data('subnet_id', subnet_id)

        image_id = cls.select_node_image(node_shape).image_id
        cmd.add_data('image_id', image_id)

        # add init labels for any node that is provisioned in this pool.
        # we add the canonical name of the recipe for each node and use this
        # for selectors match.

        node_labels = {cmd.node_selector_pool_key: canonical_name}

        # match the CNI type of the cluster

        cni_type = cls.get_cni_type(cluster=cluster)

        # we need to provide a cloudinit.sh in many cases where the boot
        # volume expansion is requested to accommodate larger ephemeral-storage requirements.
        # see https://docs.oracle.com/en-us/iaas/Content/ContEng/Tasks/contengusingcustomcloudinitscripts.htm
        # --node-metadata '{"user_data": "'$(cat my-custom-cloud-init.yaml | base64)'"}'

        node_metadata = {}
        if cmd.is_recipe_boot_volume_expansion_requested():
            msg = f'{cmd.get_canonical_name()} / boot volume expansion requested / using cloudinit.sh growfs'
            logger.debug(msg)
            cmd.add_log(msg)
            node_metadata["user_data"] = cls.get_cloudinit_script_base64_encoded()

        # this logic tries all availability domains in order, expecting that a given shape
        # may only be available on one of them

        availability_domains = OciIdentityDao.get_availability_domains()
        for availability_domain in availability_domains:
            try:
                cmd.add_data('availability_domain', availability_domain.name)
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
                                                           availability_domain=availability_domain.name,
                                                           subnet_id=subnet_id,
                                                           image_id=image_id,
                                                           cni_type=cni_type,
                                                           node_labels=node_labels)

                logger.debug(f'node_pool_create_request / {work_request}')
                cmd.add_data('node_pool_create_request_id', work_request.id)

                resources = work_request.resources
                for resource in resources:
                    if resource.entity_type == 'nodepool':
                        node_pool_id = resource.identifier
                        cmd.add_data('node_pool_id', node_pool_id)
                        cmd.add_log(f'Node Pool / create_node_pool work request posted')
                        return

            except ProvisioningNoCapacityInAvailDomainError as e:
                msg = f'no {node_shape} capacity in availability domain {availability_domain.name}'
                logger.warning(msg)
                cmd.add_log(msg)

        raise ProvisioningNoCapacityInAvailDomainError(f'no {node_shape} capacity in any availability domain')


    @classmethod
    def assign_pool_name(cls, recipe_name):
        return recipe_name.lower().replace(' ', '-')

    # @classmethod
    # def select_availability_domain(cls):
    #     """
    #     Selection Convention:
    #
    #     The node pool needs to have a target availability domain.
    #     Get a list for the region.  If single-AD region, done.
    #     """
    #
    #     if cls.availability_domains is None:
    #         cls.availability_domains = OciIdentityDao.get_availability_domains()
    #
    #     if len(cls.availability_domains) == 1:
    #         return cls.availability_domains[0]
    #
    #     # If multi-AD region, randomly select between AD2 an AD3, avoiding AD1 as a rule.
    #     selection = randrange(1,3)
    #     return cls.availability_domains[selection]


    @classmethod
    def get_cloudinit_script_base64_encoded(cls):

        content = utils.utils_file.FileUtil.read_contents(settings.CP_CLOUDINIT_SH)
        utf8_bytes = content.encode('utf8')
        base64_bytes = base64.b64encode(utf8_bytes)
        base64_content = base64_bytes.decode('utf8')
        return base64_content


    @classmethod
    def select_subnet(cls, cluster):
        """
        Selection Convention:

        The nodes in the pool need to attach to one of the subnets of attached VCN.
        We are expecting that one subnet will be private as signified by these properties:

            "prohibit-internet-ingress": true,
            "prohibit-public-ip-on-vnic": true,
        """

        vcn_id = cluster.vcn_id
        subnets = OciNetworkDao.get_subnets(vcn_id=vcn_id)

        for subnet in subnets:
            if subnet.prohibit_internet_ingress and subnet.prohibit_public_ip_on_vnic:
                return subnet

        raise CommissioningError(f'unable to locate suitable private subnet for vcn / {vcn_id}')


    @classmethod
    def get_cni_type(cls, cluster):
        """
        the CNI type of the cluster can change.  Whatever it is, we need the node pools to use it.
        """

        return cluster.cluster_pod_network_options[0].cni_type


    @classmethod
    def select_node_image(cls, shape_name):
        """
        Returns an image that is compatible with the given shape.
        """

        compatible_images = cls.get_oke_compatible_image_map().get(shape_name)
        if compatible_images is None:
            raise RecipeError(f'no compatible images found for shape name / {shape_name}')

        # We are just returning the first one in the list.
        # TODO: if the recipe includes an Oracle Linux Version etc, we can further filter down.

        return compatible_images[0]


    @classmethod
    def get_oke_compatible_image_map(cls):
        """
        This method builds a comprehensive map cataloging all compatible images for every OKE-supported shape:
         {'shape_name' : [NodeSourceViaImageOption]}

        This is a VERY expensive assembly process.
        We lazy-init this map and keep it around once assembled as a class data member.
        """

        if cls.compatible_image_map is not None:
            return cls.compatible_image_map

        cls.compatible_image_map = dict()
        options = OciContainerEngineDao.get_oke_node_pool_options()

        for source in options.sources:
            image_id = source.image_id

            entries = OciComputeDao.get_image_shape_compatibility_entries(image_id=image_id)

            for entry in entries:
                shape_name = entry.shape

                shape_image_list = cls.compatible_image_map.get(shape_name)
                if shape_image_list is None:
                    shape_image_list = []
                    cls.compatible_image_map[shape_name] = shape_image_list

                shape_image_list.append(source)

        return cls.compatible_image_map


class NodePoolDecommissionHandler(AbstractHandler):
    """
    If a record of a node pool ID exists in the command, attempt to discard the pool. If errors occur,
    report and mark as fatal error.
    """

    @classmethod
    def get_display_name(cls):
        return 'node pool decommission'

    @classmethod
    def handle_step(cls, cmd: CorrinoCmd):
        """
       CP entry point.
        """

        if cmd.is_recipe_bypassing_node_pool_provisioning():
            return True

        try:
            cls.delete_node_pool_if_needed(cmd)
            return cls.is_delete_node_pool_request_completed(cmd)

        except Exception as ex:
            cmd.log_error(str(ex))
            raise ex


    @classmethod
    def delete_node_pool_if_needed(cls, cmd: CorrinoCmd):

        work_request_id = cmd.get_data('node_pool_delete_request_id')
        if work_request_id:
            return

        node_pool_id = cmd.get_data('node_pool_id')
        if node_pool_id is None:
            raise DecommissioningError('node_pool_id not found')

        work_request = OciContainerEngineDao.delete_node_pool(node_pool_id=node_pool_id)
        logger.debug(f'node_pool_delete_request / {work_request}')
        cmd.add_data('node_pool_delete_request_id', work_request.id)
        cmd.add_log(f'Node Pool / delete_node_pool work request posted')


    @classmethod
    def is_delete_node_pool_request_completed(cls, cmd: CorrinoCmd) -> bool:

        work_request_id = cmd.get_data('node_pool_delete_request_id')
        if work_request_id is None:
            return False

        work_request = OciContainerEngineDao.get_oke_work_request(oke_work_request_id=work_request_id)
        status = work_request.status

        if status == 'SUCCEEDED':
            cmd.del_data('node_pool_id')
            cmd.add_log(f'Node Pool / successfully deleted')
            return True

        elif status == "ERROR":
            raise DecommissioningError(f'Node Pool / unable to delete node pool')

        else:
            # the work request is still processing ... need to wait
            cmd.add_log(f'Node Pool / delete state / {status}')
            return False



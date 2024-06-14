from api.sdk.oci_dao import OciContainerEngineDao, OciIdentityDao, OciNetworkDao, OciComputeDao
from api.handlers.handler_exceptions import RecipeError, CommissioningError, DecommissioningError
from utils import Cmd
from random import randrange

import logging

logger = logging.getLogger("app")


class NodePoolStep(object):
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
    def handle_step(cls, cmd: Cmd):
        """
       CP entry point.
        """

        try:
            cls.issue_create_node_pool_request_if_needed(cmd)
            return cls.evaluate_is_work_request_completed(cmd) and cls.evaluate_is_node_pool_ready(cmd)

        except Exception as ex:
            cmd.log_error(str(ex))
            raise ex


    @classmethod
    def evaluate_is_node_pool_ready(cls, cmd: Cmd) -> bool:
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
                cmd.add_log(f'node pool lifecycle state / {node_pool_state} /details / {node_pool_state_details}')

        return False


    @classmethod
    def evaluate_is_work_request_completed(cls, cmd: Cmd) -> bool:
        """
        """

        work_request_id = cmd.get_data('node_pool_create_request_id')
        if work_request_id:

            work_request = OciContainerEngineDao.get_oke_work_request(oke_work_request_id=work_request_id)
            status = work_request.status
    
            if status == 'SUCCEEDED':
                cmd.add_log(f'{cls.__name__} / node pool successfully created')
                return True
    
            elif status == "ERROR":
                raise CommissioningError(f'{cls.__name__} / unable to provision node pool')
    
            else:
                # the work request is still processing ... need to wait
                cmd.add_log(f'{cls.__name__} / node pool provisioning state / {status}')

        return False
    

    @classmethod
    def issue_create_node_pool_request_if_needed(cls, cmd: Cmd):
        """
        Marshals information for the OCI client call.
        """

        # if there is an existing work request, done

        node_pool_create_request_id = cmd.get_data('node_pool_create_request_id')
        if node_pool_create_request_id:
            return

        recipe = cmd.get_data('recipe', required=True)
        recipe_name = recipe.get('name')
        node_desc = recipe.get('node')

        if node_desc is None:
            raise RecipeError(f'node descriptor / not found')

        compartment_id = cmd.get_data('compartment_id', required=True)
        oke_cluster_id = cmd.get_data('oke_cluster_id', required=True)
        pool_name = cls.assign_pool_name(recipe_name)
        node_count = node_desc.get("node_count")
        node_shape = node_desc.get("node_shape")
        node_memory_in_gbs = node_desc.get("node_memory_in_gbs")
        ocpu_count = node_desc.get("ocpu_count")

        # https://docs.oracle.com/en-us/iaas/tools/oci-cli/3.43.1/oci_cli_docs/cmdref/compute/image-shape-compatibility-entry/list.html

        subnet_id = cls.select_subnet(oke_cluster_id=oke_cluster_id).id
        cmd.add_data('subnet_id', subnet_id)

        availability_domain = cls.select_availability_domain().name
        cmd.add_data('availability_domain', availability_domain)

        image_id = OciContainerEngineDao.select_node_image(node_shape).image_id
        cmd.add_data('image_id', image_id)

        cmd.add_log(f'{cls.__name__} / create_node_pool')
        work_request = OciContainerEngineDao.create_node_pool(compartment_id=compartment_id,
                                                                  cluster_id=oke_cluster_id,
                                                                  pool_name=pool_name,
                                                                  pool_size=node_count,
                                                                  node_shape=node_shape,
                                                                  node_memory_in_gbs=node_memory_in_gbs,
                                                                  node_ocpu_count=ocpu_count,
                                                                  availability_domain=availability_domain,
                                                                  subnet_id=subnet_id,
                                                                  image_id=image_id)

        logger.debug(f'node_pool_create_request / {work_request}')
        cmd.add_data('node_pool_create_request_id', work_request.id)

        resources = work_request.resources
        for resource in resources:
            if resource.entity_type == 'nodepool':
                node_pool_id = resource.identifier
                cmd.add_data('node_pool_id', node_pool_id)
                cmd.add_log(f'{cls.__name__} / node pool id / {node_pool_id}')
                break


    @classmethod
    def assign_pool_name(cls, recipe_name):
        return recipe_name.lower().replace(' ', '-')

    @classmethod
    def select_availability_domain(cls):
        """
        Selection Convention:

        The node pool needs to have a target availability domain.
        Get a list for the region.  If single-AD region, done.
        """

        if cls.availability_domains is None:
            cls.availability_domains = OciIdentityDao.get_availability_domains()

        if len(cls.availability_domains) == 1:
            return cls.availability_domains[0]

        # If multi-AD region, randomly select between AD2 an AD3, avoiding AD1 as a rule.
        selection = randrange(1,2)
        return cls.availability_domains[selection]


    @classmethod
    def select_subnet(cls, oke_cluster_id):
        """
        Selection Convention:

        The nodes in the pool need to attach to one of the subnets of attached VCN.
        We are expecting that one subnet will be private as signified by these properties:

            "prohibit-internet-ingress": true,
            "prohibit-public-ip-on-vnic": true,
        """

        cluster = OciContainerEngineDao.get_oke_cluster(cluster_id=oke_cluster_id)
        vcn_id = cluster.vcn_id
        subnets = OciNetworkDao.get_subnets(vcn_id=vcn_id)

        for subnet in subnets:
            if subnet.prohibit_internet_ingress and subnet.prohibit_public_ip_on_vnic:
                return subnet

        raise CommissioningError(f'unable to locate suitable private subnet for vcn / {vcn_id}')

    #
    # @classmethod
    # def confirm_shape_is_oke_compatible(cls, shape_name):
    #
    #     options = OciContainerEngineDao.get_oke_node_pool_options()
    #     for supported_shape_name in options.shapes:
    #         if supported_shape_name == shape_name:
    #             return True
    #
    #     raise CommissioningError(f'unsupported shape_name / {shape_name}')

    # @classmethod
    # def select_compatible_image(cls, shape_name):
    #     """
    #     Selection Convention
    #
    #     # Get the list of images available for the region.
    #     # for each image, what the compatible shapes are.
    #     # the image-shape-compatibility-entry() method has to be called with each image ID.
    #     # given the shape selected, reverse-filter to list of images that can be used.
    #     # select the latest image.
    #
    #     """
    #     compatible_images = []
    #     images = OciComputeDao.get_compute_images()
    #     for image in images:
    #         image_id = image.id
    #         try:
    #             entry = OciComputeDao.get_image_shape_compatibility_entries(image_id=image_id)
    #             compatible_images.append(entry)
    #
    #         except Exception as ex:
    #             logger.warn((str(ex)))
    #
    #     if len(compatible_images) > 1:
    #         return compatible_images[0]
    #
    #     raise CommissioningError(f'unable to find compatible image for shape / {shape_name}')


    # @classmethod
    # def select_compatible_image(cls, shape_name):
    #     """
    #     Selection Convention
    #
    #     # Get the list of images available for the region.
    #     # for each image, what the compatible shapes are.
    #     # the image-shape-compatibility-entry() method has to be called with each image ID.
    #     # given the shape selected, reverse-filter to list of images that can be used.
    #     # select the latest image.
    #
    #     """
    #     compatible_images = []
    #     images = OciComputeDao.get_compute_images()
    #     for image in images:
    #         image_id = image.id
    #         try:
    #             entry = OciComputeDao.get_image_shape_compatibility_entry(image_id=image_id, shape_name=shape_name)
    #             if entry:
    #                 compatible_images.append(entry)
    #
    #         except Exception as ex:
    #             logger.warn((str(ex)))
    #
    #     if len(compatible_images) > 1:
    #         return compatible_images[0]
    #
    #     raise CommissioningError(f'unable to find compatible image for shape / {shape_name}')
    #


class NodePoolDecommissionStep(object):
    """
    If a record of a node pool ID exists in the command, attempt to discard the pool. If errors occur,
    report and mark as fatal error.
    """

    @classmethod
    def handle_step(cls, cmd: Cmd):
        """
       CP entry point.
        """

        try:
            cls.issue_delete_node_pool_request_if_needed(cmd)
            return cls.evaluate_is_delete_node_pool_request_completed(cmd)

        except Exception as ex:
            cmd.log_error(str(ex))
            raise ex


    @classmethod
    def evaluate_is_delete_node_pool_request_completed(cls, cmd: Cmd) -> bool:

        work_request_id = cmd.get_data('node_pool_delete_request_id')
        if work_request_id is None:
            return False

        work_request = OciContainerEngineDao.get_oke_work_request(oke_work_request_id=work_request_id)
        status = work_request.status

        if status == 'SUCCEEDED':
            cmd.add_log(f'{cls.__name__} / node pool successfully deleted')
            return True

        elif status == "ERROR":
            raise DecommissioningError(f'{cls.__name__} / unable to delete node pool')

        else:
            # the work request is still processing ... need to wait
            cmd.add_log(f'{cls.__name__} / node pool delete state / {status}')
            return False


    @classmethod
    def issue_delete_node_pool_request_if_needed(cls, cmd: Cmd):

        work_request_id = cmd.get_data('node_pool_delete_request_id')
        if work_request_id:
            return

        node_pool_id = cmd.get_data('node_pool_id')
        if node_pool_id is None:
            raise DecommissioningError('node_pool_id not found')

        cmd.add_log(f'{cls.__name__} / delete_node_pool')
        work_request = OciContainerEngineDao.delete_node_pool(node_pool_id=node_pool_id)
        logger.debug(f'node_pool_delete_request / {work_request}')
        cmd.add_data('node_pool_delete_request_id', work_request.id)



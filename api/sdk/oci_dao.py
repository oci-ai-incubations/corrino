from api.sdk.oci_clients import get_identity_client, get_compute_client, get_ce_client, get_work_request_client, \
    get_network_client
import oci
from django.conf import settings
import logging

from api.handlers.handler_exceptions import ControlPlaneError, RecipeError

logger = logging.getLogger("app")

class OciIdentityDao(object):

    @classmethod
    def get_compartment_id(cls):
        return settings.COMPARTMENT_ID

    @classmethod
    def get_compartments(cls):
        response = get_identity_client().list_compartments(compartment_id=cls.get_compartment_id())
        return response.data

    @classmethod
    def get_tenancy_id(cls):
        return settings.TENANCY_ID

    @classmethod
    def get_tenancy(cls):
        response = get_identity_client().get_tenancy(tenancy_id=cls.get_tenancy_id())
        return response.data

    @classmethod
    def get_regions(cls):
        response = get_identity_client().list_regions()
        return response.data

    @classmethod
    def get_region_subscriptions(cls):
        response = get_identity_client().list_region_subscriptions(tenancy_id=cls.get_tenancy_id())
        return response.data

    @classmethod
    def get_availability_domains(cls):
        response = get_identity_client().list_availability_domains(compartment_id=OciIdentityDao.get_compartment_id())
        return response.data


class OciComputeDao(object):

    @classmethod
    def get_compute_shapes(cls):
        response = get_compute_client().list_shapes(compartment_id=OciIdentityDao.get_compartment_id())
        return response.data

    @classmethod
    def get_compute_images(cls):
        response = get_compute_client().list_images(compartment_id=OciIdentityDao.get_compartment_id())
        return response.data

    @classmethod
    def get_image_shape_compatibility_entries(cls, image_id):
        response = get_compute_client().list_image_shape_compatibility_entries(image_id=image_id)
        return response.data

    @classmethod
    def get_image_shape_compatibility_entry(cls, image_id, shape_name):
        response = get_compute_client().get_image_shape_compatibility_entry(image_id=image_id, shape_name=shape_name)
        return response.data



class OciNetworkDao(object):

    @classmethod
    def get_subnets(cls, vcn_id):
        response = get_network_client().list_subnets(compartment_id=OciIdentityDao.get_compartment_id())

        selection = []
        for subnet in response.data:
            if subnet.vcn_id == vcn_id:
                selection.append(subnet)

        return selection


class OciContainerEngineDao(object):

    compatible_image_map = None

    @classmethod
    def get_node_pool(cls, node_pool_id):
        response = get_ce_client().get_node_pool(node_pool_id=node_pool_id)
        return response.data


    @classmethod
    def create_node_pool(cls, compartment_id, cluster_id, pool_name, pool_size,
                         node_shape, node_memory_in_gbs, node_ocpu_count,
                         image_id, subnet_id, availability_domain, cni_type='OCI_VCN_IP_NATIVE',
                         max_pods_per_node=1):

        """
        """

        details = oci.container_engine.models.CreateNodePoolDetails()
        details.name =pool_name
        details.compartment_id = compartment_id
        details.cluster_id = cluster_id
        details.node_shape = node_shape

        node_source_details = oci.container_engine.models.NodeSourceViaImageDetails()
        node_source_details.image_id = image_id

        node_shape_config_details = oci.container_engine.models.CreateNodeShapeConfigDetails()
        node_shape_config_details.memory_in_gbs = float(node_memory_in_gbs)
        node_shape_config_details.ocpus = float(node_ocpu_count)

        node_config_details = oci.container_engine.models.CreateNodePoolNodeConfigDetails()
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


    @classmethod
    def get_oke_work_request(cls, oke_work_request_id):

        try:
            response = get_ce_client().get_work_request(work_request_id=oke_work_request_id)
            return response.data

        except Exception as e:
            logger.exception(e)
            raise ControlPlaneError(f'error / get_oke_work_request / {e}')


    @classmethod
    def list_oke_work_requests(cls):
        response = get_ce_client().list_work_requests(compartment_id=OciIdentityDao.get_compartment_id())
        return response.data


    @classmethod
    def delete_node_pool(cls, node_pool_id):

        try:
            response = get_ce_client().delete_node_pool(node_pool_id=node_pool_id)
            oke_work_request_id = response.headers.get('opc-work-request-id')
            work_request = cls.get_oke_work_request(oke_work_request_id=oke_work_request_id)
            return work_request

        except Exception as e:
            logger.exception(e)
            raise ControlPlaneError(f'error / delete_node_pool / {e}')


    @classmethod
    def get_oke_cluster(cls, cluster_id):

        response = get_ce_client().get_cluster(cluster_id=cluster_id)
        return response.data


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
    def get_oke_node_pool_options(cls):

        response = get_ce_client().get_node_pool_options('all')
        return response.data


    @classmethod
    def get_oke_compatible_image_map(cls):
        """
        This method builds a comprehensive map cataloging all compatible images for every OKE-supported shape:
         {'shape_name' : [NodeSourceViaImageDetail]}

        This is a VERY expensive assembly process.
        We lazy-init this map and keep it around once assembled.
        """

        if cls.compatible_image_map is not None:
            return cls.compatible_image_map

        cls.compatible_image_map = dict()
        options = cls.get_oke_node_pool_options()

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


class OciWorkRequestDao(object):

    @classmethod
    def get_request(cls, work_request_id):
        response = get_work_request_client().get_work_request(work_request_id=work_request_id)
        return response.data

    @classmethod
    def list_work_requests(cls):
        response = get_work_request_client().list_work_requests(compartment_id=OciIdentityDao.get_compartment_id())
        return response.data



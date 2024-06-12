import time

from api.clients.oci_clients import get_identity_client, get_compute_client, get_ce_client, get_work_request_client
import oci
from django.conf import settings
import logging

from api.control_plane.handlers.handler_exceptions import ControlPlaneError

logger = logging.getLogger("app")

class OciIdentityDao(object):

    @classmethod
    def get_compartments(cls):
        response = get_identity_client().list_compartments(compartment_id=cls.get_tenancy_id())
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


class OciComputeDao(object):

    @classmethod
    def get_compute_shapes(cls):
        response = get_compute_client().list_shapes(compartment_id=OciIdentityDao.get_tenancy_id())
        return response.data


class OciContainerEngineDao(object):

    @classmethod
    def get_node_pool(cls, node_pool_id):
        response = get_ce_client().get_node_pool(node_pool_id=node_pool_id)
        return response.data


    @classmethod
    def create_node_pool(cls, compartment_id, cluster_id, pool_name, pool_size, node_shape, node_memory_in_gbs, node_ocpu_count):

        """
        """

        details = oci.container_engine.models.CreateNodePoolDetails()
        details.name =pool_name
        details.compartment_id = compartment_id
        details.cluster_id = cluster_id
        details.node_shape = node_shape

        #  FIXME -- these hard-coded values need to be sorted and passed in by the caller
        image_name = "Oracle-Linux-8.9-2024.04.19-0-OKE-1.29.1-693"
        image_id = 'ocid1.image.oc1.iad.aaaaaaaapfa4lupwlpioa4xpq2hlf76veajj6jrhrrx2cjaizb7eagscggda'
        availability_domain = 'IMtu:US-ASHBURN-AD-3'
        subnet_id = 'ocid1.subnet.oc1.iad.aaaaaaaaurf2zxv5qekxqsxkdm5o6av3qc42a2gh2to5avkwrwtc23smrh4a'
        cni_type = 'OCI_VCN_IP_NATIVE'
        max_pods_per_node = 1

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

        # only supported for GET :-/
        # wait_response = oci.wait_until(get_ce_client(), response, 'lifecycle_state', 'AVAILABLE')
        # logger.debug(wait_response.data)
        # return wait_response.data

        oke_work_request_id = response.headers.get('opc-work-request-id')

        try:
            work_request = cls.get_oke_work_request(oke_work_request_id=oke_work_request_id)
            return work_request

        except Exception as e:
            logger.exception(e)
            raise ControlPlaneError(f'error / create_node_pool / {e}')


    @classmethod
    def get_oke_work_request(cls, oke_work_request_id):
        response = get_ce_client().get_work_request(work_request_id=oke_work_request_id)
        return response.data


    @classmethod
    def list_oke_work_requests(cls):
        response = get_ce_client().list_work_requests(compartment_id=settings.COMPARTMENT_ID)
        return response.data


    # @classmethod
    # def update_node_pool(cls, node_pool_id, **kwargs):
    #
    #     kwargs_example = {
    #         'name': 'str',
    #         'kubernetes_version': 'str',
    #         'initial_node_labels': 'list[KeyValue]',
    #         'quantity_per_subnet': 'int',
    #         'subnet_ids': 'list[str]',
    #         'node_config_details': 'UpdateNodePoolNodeConfigDetails',
    #         'node_metadata': 'dict(str, str)',
    #         'node_source_details': 'NodeSourceDetails',
    #         'ssh_public_key': 'str',
    #         'node_shape': 'str',
    #         'node_shape_config': 'UpdateNodeShapeConfigDetails',
    #         'freeform_tags': 'dict(str, str)',
    #         'defined_tags': 'dict(str, dict(str, object))',
    #         'node_eviction_node_pool_settings': 'NodeEvictionNodePoolSettings',
    #         'node_pool_cycling_details': 'NodePoolCyclingDetails'
    #     }
    #
    #     details = oci.container_engine.models.UpdateNodePoolDetails(**kwargs)
    #     response = get_ce_client().update_node_pool(node_pool_id=node_pool_id, update_node_pool_details=details)
    #     return response.data
    #

    @classmethod
    def delete_node_pool(cls, node_pool_id):

        response = get_ce_client().delete_node_pool(node_pool_id=node_pool_id)
        oke_work_request_id = response.headers.get('opc-work-request-id')

        try:
            work_request = cls.get_oke_work_request(oke_work_request_id=oke_work_request_id)
            return work_request

        except Exception as e:
            logger.exception(e)
            raise ControlPlaneError(f'error / delete_node_pool / {e}')


class OciWorkRequestDao(object):

    @classmethod
    def get_request(cls, work_request_id):
        response = get_work_request_client().get_work_request(work_request_id=work_request_id)
        return response.data

    @classmethod
    def list_work_requests(cls):
        response = get_work_request_client().list_work_requests(compartment_id=settings.COMPARTMENT_ID)
        return response.data



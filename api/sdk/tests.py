import logging
from unittest import skip

from django.test import TestCase

from api.sdk.k8s_client import *
from api.sdk.oci_dao import *

logger = logging.getLogger("test")


# @skip('skip / KubernetesClientTest')
class KubernetesClientTest(TestCase):

    # def test_static_yaml(self):
    #     """
    #     This applies the manifest.  Be sure to delete whatever is created.
    #     """
    #     logger.info(self._testMethodName)
    #     yaml_file = 'k8s_echo4.yaml'
    #     result = apply_from_file()

    def test_list_pods(self):
        logger.info(self._testMethodName)
        items = get_pod_list_all()
        for item in items:
            metadata = item.metadata
            logger.info(f'{metadata.name} / {metadata.namespace} ')


    def test_list_services(self):
        logger.info(self._testMethodName)
        items = get_service_list_all()
        for item in items:
            metadata = item.metadata
            logger.info(f'{metadata.name} / {metadata.namespace} ')


    def test_list_config_map(self):
        logger.info(self._testMethodName)
        items = get_config_map_list(namespace="default")
        for item in items:
            metadata = item.metadata
            logger.info(f'{metadata.name} / {metadata.namespace} ')


# @skip('skip / ContainerEngineDaoTest')
class ContainerEngineDaoTest(TestCase):

    # @skip('skip / test_ce_work_request_lists')
    def test_ce_work_request_lists(self):

        logger.info(self._testMethodName)
        response = OciContainerEngineDao.list_oke_work_requests()
        logger.info(response)


    @skip('skip / test_ce_work_request_retrieval')
    def test_ce_work_request_retrieval(self):

        logger.info(self._testMethodName)
        request_id = 'ocid1.clustersworkrequest.oc1....'
        response = OciContainerEngineDao.get_oke_work_request(oke_work_request_id=request_id)
        logger.info(response)


    # @skip('skip / test_select_compatible_image')
    def test_oke_node_pool_options(self):
        logger.info(self._testMethodName)
        options = OciContainerEngineDao.get_oke_node_pool_options()
        print(options)


# @skip('skip / WorkRequestDaoTest')
class WorkRequestDaoTest(TestCase):

    # @skip('skip / test_work_request_retrieval')
    def test_work_request_lists(self):

        logger.info(self._testMethodName)
        response = OciWorkRequestDao.list_work_requests()
        logger.info(response)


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

    @skip('skip / test_select_compatible_image')
    def test_select_compatible_image(self):
        logger.info(self._testMethodName)
        shape_names = [
            "BM.DenseIO.E4.128",
            "BM.DenseIO2.52",
            "BM.GPU.A10.4",
            "BM.GPU2.2",
            "BM.GPU3.8",
            "BM.GPU4.8",
            "BM.HPC2.36",
            "BM.Optimized3.36",
            "BM.Standard.A1.160",
            "BM.Standard.B1.44",
            "BM.Standard.E2.64",
            "BM.Standard.E3.128",
            "BM.Standard.E4.128",
            "BM.Standard.E5.192",
            "BM.Standard1.36",
            "BM.Standard2.52",
            "BM.Standard3.64",
            "VM.DenseIO.E4.Flex",
            "VM.DenseIO2.16",
            "VM.DenseIO2.24",
            "VM.DenseIO2.8",
            "VM.GPU.A10.1",
            "VM.GPU.A10.2",
            "VM.GPU2.1",
            "VM.GPU3.1",
            "VM.GPU3.2",
            "VM.GPU3.4",
            "VM.Optimized3.Flex",
            "VM.Standard.A1.Flex",
            "VM.Standard.B1.1",
            "VM.Standard.B1.16",
            "VM.Standard.B1.2",
            "VM.Standard.B1.4",
            "VM.Standard.B1.8",
            "VM.Standard.E2.1",
            "VM.Standard.E2.2",
            "VM.Standard.E2.4",
            "VM.Standard.E2.8",
            "VM.Standard.E3.Flex",
            "VM.Standard.E4.Flex",
            "VM.Standard.E5.Flex",
            "VM.Standard1.1",
            "VM.Standard1.16",
            "VM.Standard1.2",
            "VM.Standard1.4",
            "VM.Standard1.8",
            "VM.Standard2.1",
            "VM.Standard2.16",
            "VM.Standard2.2",
            "VM.Standard2.24",
            "VM.Standard2.4",
            "VM.Standard2.8",
            "VM.Standard3.Flex"
        ]

        for name in shape_names:
            selection = OciContainerEngineDao.select_node_image(name)
            logger.info(f'{name} ------------------------\n {selection}')


# @skip('skip / WorkRequestDaoTest')
class WorkRequestDaoTest(TestCase):

    # @skip('skip / test_work_request_retrieval')
    def test_work_request_lists(self):

        logger.info(self._testMethodName)
        response = OciWorkRequestDao.list_work_requests()
        logger.info(response)


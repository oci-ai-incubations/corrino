import logging
from django.test import TestCase

from api.clients.k8s_client import *

logger = logging.getLogger("test")


class K8sAPITest(TestCase):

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

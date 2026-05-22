# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging
from unittest import skip

from django.conf import settings
from django.test import TestCase

from api.sdk.k8s_client import get_k8s_client, restart_k8s_client
from api.sdk.k8s_dao import KubernetesDao
from api.sdk.oci_client import get_identity_client, restart_oci_client
from api.sdk.oci_dao import OciContainerEngineDao, OciIdentityDao, OciObjectStorageDao, OciWorkRequestDao

logger = logging.getLogger("sdk")

if settings.TEST_ENABLE_INTEGRATION_TESTS:

    @skip("skip / KubernetesClientMutatorTest")
    class KubernetesClientMutatorTest(TestCase):
        def test_create_from_yaml_file_and_delete(self):
            """
            This applies the manifest.  Be sure to delete whatever is created.
            """

            logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
            yaml_file = "test_data/k8s_test1.yaml"
            apply_result = KubernetesDao.create_from_file(yaml_file)
            logging.info(apply_result)

            for object_list in apply_result:
                for item in object_list:
                    kind = item.kind
                    meta = item.metadata

                    if kind == "Service":
                        delete_result = KubernetesDao.delete_service(meta.name, meta.namespace)
                        logging.info(delete_result)

                    elif kind == "Pod":
                        delete_result = KubernetesDao.delete_pod(meta.name, meta.namespace)
                        logging.info(delete_result)

                    elif kind == "Deployment":
                        delete_result, error = KubernetesDao.delete_deployment(meta.name, meta.namespace)
                        logging.info(delete_result)

                    else:
                        raise RuntimeError(f"unexpected object type {item.kind}")

    # @skip('skip / KubernetesClientListTest')
    class KubernetesListObjectsTest(TestCase):
        def test_list_pods(self):
            logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
            items = KubernetesDao.get_pod_list_all()
            for item in items:
                metadata = item.metadata
                # logger.debug(f'{metadata.name} / {metadata.namespace} ')

        def test_list_services(self):
            logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
            items = KubernetesDao.get_service_list_all()
            for item in items:
                metadata = item.metadata
                # logger.debug(f'{metadata.name} / {metadata.namespace} ')

        def test_list_config_map(self):
            logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
            items = KubernetesDao.get_config_map_list(namespace="default")
            for item in items:
                metadata = item.metadata
                # logger.debug(f'{metadata.name} / {metadata.namespace} ')

    # @skip('skip / ContainerEngineDaoTest')
    class ContainerEngineDaoTest(TestCase):
        # @skip('skip / test_ce_work_request_lists')
        def test_ce_work_request_lists(self):
            logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
            response = OciContainerEngineDao.list_oke_work_requests()
            # logger.debug(response)

        @skip("skip / test_ce_work_request_retrieval")
        def test_ce_work_request_retrieval(self):
            logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
            request_id = "ocid1.clustersworkrequest.oc1...."
            response = OciContainerEngineDao.get_oke_work_request(oke_work_request_id=request_id)
            # logger.debug(response)

        # @skip('skip / test_select_compatible_image')
        def test_oke_node_pool_options(self):
            logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
            options = OciContainerEngineDao.get_oke_node_pool_options()
            # logger.debug(options)

    # @skip('skip / WorkRequestDaoTest')
    class WorkRequestDaoTest(TestCase):
        # @skip('skip / test_work_request_retrieval')
        def test_work_request_lists(self):
            logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
            response = OciWorkRequestDao.list_work_requests()
            # logger.debug(response)

    # @skip('skip / RestartK8sClientTest')
    class RestartK8sClientTest(TestCase):
        def test_k8s_client_reset(self):
            logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

            results = KubernetesDao.get_config_map_list(namespace="default")

            client = get_k8s_client()
            restart_k8s_client()
            client2 = get_k8s_client()

            results2 = KubernetesDao.get_config_map_list(namespace="default")

            self.assertNotEqual(client, client2)
            self.assertEqual(results, results2)

    class RestartOCIClientTest(TestCase):
        # @skip('skip / test_oci_client_reset')
        def test_oci_client_reset(self):
            logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

            results = OciIdentityDao.get_tenancy()

            client = get_identity_client()
            restart_oci_client()
            client2 = get_identity_client()

            results2 = OciIdentityDao.get_tenancy()

            self.assertNotEqual(client, client2)
            self.assertEqual(results, results2)

    @skip("skip / ObjectStorageClientTest")
    class ObjectStorageClientTest(TestCase):
        def test_bucket_inaccessible(self):
            logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

            bucket_name = "foo"

            is_accessible = OciObjectStorageDao.is_bucket_accessible(bucket_name=bucket_name)
            info = OciObjectStorageDao.get_bucket_info(bucket_name=bucket_name)
            self.assertIsNone(info)

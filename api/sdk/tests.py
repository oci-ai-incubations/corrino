# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging
import unittest
from unittest import skip
from unittest.mock import MagicMock, Mock, patch

import oci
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


# ============================================================================
# Unit tests (no integration gating) — mock all OCI / k8s client calls.
# ============================================================================


def _service_error(code="OtherCode", status=500, message="boom"):
    """Construct an oci.exceptions.ServiceError without hitting the network."""
    return oci.exceptions.ServiceError(
        status=status,
        code=code,
        headers={},
        message=message,
        target_service="svc",
        operation_name="op",
    )


# ----------------------------------------------------------------------------
# oci_client.py
# ----------------------------------------------------------------------------


class OciClientFactoryTests(unittest.TestCase):
    """Exercise both DEVELOPER_MODE branches of each factory function."""

    def setUp(self):
        # Always reset singletons before each test so we re-enter the
        # `if X is None:` branch.
        from api.sdk import oci_client as oc

        oc.restart_oci_client()
        self.oc = oc

    def tearDown(self):
        self.oc.restart_oci_client()

    @patch("api.sdk.oci_client.IdentityClient")
    @patch("api.sdk.oci_client.settings")
    def test_get_identity_client_developer_mode(self, mock_settings, mock_cls):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_settings.DEVELOPER_MODE = True
        mock_settings.REGION_NAME = "us-frankfurt-1"
        mock_settings.OCI_CLI_PROFILE = "DEFAULT"
        with patch("api.sdk.oci_client.from_file", return_value={"region": "us-frankfurt-1"}):
            client = self.oc.get_identity_client()
        mock_cls.assert_called_once()
        self.assertIs(client, mock_cls.return_value)
        # Second call should hit cache, NOT construct again.
        client2 = self.oc.get_identity_client()
        self.assertIs(client2, client)
        self.assertEqual(mock_cls.call_count, 1)

    @patch("api.sdk.oci_client.get_signer")
    @patch("api.sdk.oci_client.IdentityClient")
    @patch("api.sdk.oci_client.settings")
    def test_get_identity_client_instance_principals(self, mock_settings, mock_cls, mock_signer):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_settings.DEVELOPER_MODE = False
        mock_settings.REGION_NAME = "us-frankfurt-1"
        mock_signer.return_value = Mock()
        self.oc.get_identity_client()
        mock_cls.assert_called_once()
        kwargs = mock_cls.call_args.kwargs
        self.assertIs(kwargs.get("signer"), mock_signer.return_value)

    @patch("api.sdk.oci_client.ComputeClient")
    @patch("api.sdk.oci_client.settings")
    def test_get_compute_client_developer_mode(self, mock_settings, mock_cls):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_settings.DEVELOPER_MODE = True
        mock_settings.REGION_NAME = "us-frankfurt-1"
        with patch("api.sdk.oci_client.from_file", return_value={}):
            self.oc.get_compute_client()
        mock_cls.assert_called_once()

    @patch("api.sdk.oci_client.get_signer")
    @patch("api.sdk.oci_client.ComputeClient")
    @patch("api.sdk.oci_client.settings")
    def test_get_compute_client_production(self, mock_settings, mock_cls, mock_signer):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_settings.DEVELOPER_MODE = False
        mock_settings.REGION_NAME = "us-frankfurt-1"
        self.oc.get_compute_client()
        mock_cls.assert_called_once()

    @patch("api.sdk.oci_client.ComputeManagementClient")
    @patch("api.sdk.oci_client.settings")
    def test_get_cm_client_developer_mode(self, mock_settings, mock_cls):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_settings.DEVELOPER_MODE = True
        mock_settings.REGION_NAME = "us-frankfurt-1"
        with patch("api.sdk.oci_client.from_file", return_value={}):
            self.oc.get_cm_client()
        mock_cls.assert_called_once()

    @patch("api.sdk.oci_client.get_signer")
    @patch("api.sdk.oci_client.ComputeManagementClient")
    @patch("api.sdk.oci_client.settings")
    def test_get_cm_client_production(self, mock_settings, mock_cls, mock_signer):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_settings.DEVELOPER_MODE = False
        mock_settings.REGION_NAME = "us-frankfurt-1"
        self.oc.get_cm_client()
        mock_cls.assert_called_once()

    @patch("api.sdk.oci_client.ContainerEngineClient")
    @patch("api.sdk.oci_client.settings")
    def test_get_ce_client_developer_mode(self, mock_settings, mock_cls):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_settings.DEVELOPER_MODE = True
        mock_settings.REGION_NAME = "us-frankfurt-1"
        with patch("api.sdk.oci_client.from_file", return_value={}):
            self.oc.get_ce_client()
        mock_cls.assert_called_once()

    @patch("api.sdk.oci_client.get_signer")
    @patch("api.sdk.oci_client.ContainerEngineClient")
    @patch("api.sdk.oci_client.settings")
    def test_get_ce_client_production(self, mock_settings, mock_cls, mock_signer):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_settings.DEVELOPER_MODE = False
        mock_settings.REGION_NAME = "us-frankfurt-1"
        self.oc.get_ce_client()
        mock_cls.assert_called_once()

    @patch("api.sdk.oci_client.VirtualNetworkClient")
    @patch("api.sdk.oci_client.settings")
    def test_get_network_client_developer_mode(self, mock_settings, mock_cls):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_settings.DEVELOPER_MODE = True
        mock_settings.REGION_NAME = "us-frankfurt-1"
        with patch("api.sdk.oci_client.from_file", return_value={}):
            self.oc.get_network_client()
        mock_cls.assert_called_once()

    @patch("api.sdk.oci_client.get_signer")
    @patch("api.sdk.oci_client.VirtualNetworkClient")
    @patch("api.sdk.oci_client.settings")
    def test_get_network_client_production(self, mock_settings, mock_cls, mock_signer):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_settings.DEVELOPER_MODE = False
        mock_settings.REGION_NAME = "us-frankfurt-1"
        self.oc.get_network_client()
        mock_cls.assert_called_once()

    @patch("api.sdk.oci_client.ObjectStorageClient")
    @patch("api.sdk.oci_client.settings")
    def test_get_object_storage_client_developer_mode(self, mock_settings, mock_cls):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_settings.DEVELOPER_MODE = True
        mock_settings.REGION_NAME = "us-frankfurt-1"
        mock_settings.TENANCY_NAMESPACE = "ns"
        with patch("api.sdk.oci_client.from_file", return_value={}):
            self.oc.get_object_storage_client()
        mock_cls.assert_called_once()

    @patch("api.sdk.oci_client.get_signer")
    @patch("api.sdk.oci_client.ObjectStorageClient")
    @patch("api.sdk.oci_client.settings")
    def test_get_object_storage_client_production(self, mock_settings, mock_cls, mock_signer):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_settings.DEVELOPER_MODE = False
        mock_settings.REGION_NAME = "us-frankfurt-1"
        mock_settings.TENANCY_NAMESPACE = "ns"
        self.oc.get_object_storage_client()
        mock_cls.assert_called_once()

    @patch("api.sdk.oci_client.FileStorageClient")
    @patch("api.sdk.oci_client.settings")
    def test_get_file_storage_client_developer_mode(self, mock_settings, mock_cls):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_settings.DEVELOPER_MODE = True
        mock_settings.REGION_NAME = "us-frankfurt-1"
        with patch("api.sdk.oci_client.from_file", return_value={}):
            self.oc.get_file_storage_client()
        mock_cls.assert_called_once()

    @patch("api.sdk.oci_client.get_signer")
    @patch("api.sdk.oci_client.FileStorageClient")
    @patch("api.sdk.oci_client.settings")
    def test_get_file_storage_client_production(self, mock_settings, mock_cls, mock_signer):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_settings.DEVELOPER_MODE = False
        mock_settings.REGION_NAME = "us-frankfurt-1"
        self.oc.get_file_storage_client()
        mock_cls.assert_called_once()

    @patch("api.sdk.oci_client.WorkRequestClient")
    @patch("api.sdk.oci_client.settings")
    def test_get_work_request_client_developer_mode(self, mock_settings, mock_cls):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_settings.DEVELOPER_MODE = True
        with patch("api.sdk.oci_client.from_file", return_value={}):
            self.oc.get_work_request_client()
        mock_cls.assert_called_once()

    @patch("api.sdk.oci_client.get_signer")
    @patch("api.sdk.oci_client.WorkRequestClient")
    @patch("api.sdk.oci_client.settings")
    def test_get_work_request_client_production(self, mock_settings, mock_cls, mock_signer):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_settings.DEVELOPER_MODE = False
        self.oc.get_work_request_client()
        mock_cls.assert_called_once()

    @patch("api.sdk.oci_client.LimitsClient")
    @patch("api.sdk.oci_client.settings")
    def test_get_limits_client_developer_mode(self, mock_settings, mock_cls):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_settings.DEVELOPER_MODE = True
        with patch("api.sdk.oci_client.from_file", return_value={}):
            self.oc.get_limits_client()
        mock_cls.assert_called_once()

    @patch("api.sdk.oci_client.get_signer")
    @patch("api.sdk.oci_client.LimitsClient")
    @patch("api.sdk.oci_client.settings")
    def test_get_limits_client_production(self, mock_settings, mock_cls, mock_signer):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_settings.DEVELOPER_MODE = False
        self.oc.get_limits_client()
        mock_cls.assert_called_once()

    @patch("api.sdk.oci_client.LimitsClient")
    @patch("api.sdk.oci_client.settings")
    def test_get_limits_client_for_region_developer_mode(self, mock_settings, mock_cls):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_settings.DEVELOPER_MODE = True
        with patch("api.sdk.oci_client.from_file", return_value={}):
            self.oc.get_limits_client_for_region("us-frankfurt-1")
        mock_cls.assert_called_once()

    @patch("api.sdk.oci_client.get_signer")
    @patch("api.sdk.oci_client.LimitsClient")
    @patch("api.sdk.oci_client.settings")
    def test_get_limits_client_for_region_production(self, mock_settings, mock_cls, mock_signer):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_settings.DEVELOPER_MODE = False
        self.oc.get_limits_client_for_region("us-frankfurt-1")
        mock_cls.assert_called_once()

    @patch("api.sdk.oci_client.QuotasClient")
    @patch("api.sdk.oci_client.settings")
    def test_get_quotas_client_developer_mode(self, mock_settings, mock_cls):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_settings.DEVELOPER_MODE = True
        with patch("api.sdk.oci_client.from_file", return_value={}):
            self.oc.get_quotas_client()
        mock_cls.assert_called_once()

    @patch("api.sdk.oci_client.get_signer")
    @patch("api.sdk.oci_client.QuotasClient")
    @patch("api.sdk.oci_client.settings")
    def test_get_quotas_client_production(self, mock_settings, mock_cls, mock_signer):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_settings.DEVELOPER_MODE = False
        self.oc.get_quotas_client()
        mock_cls.assert_called_once()

    def test_restart_resets_all_singletons(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        # Seed singletons with sentinel values, then ensure restart clears.
        self.oc.ce_client = "x"
        self.oc.identity_client = "x"
        self.oc.compute_client = "x"
        self.oc.compute_management_client = "x"
        self.oc.network_client = "x"
        self.oc.object_storage_client = "x"
        self.oc.file_storage_client = "x"
        self.oc.work_request_client = "x"
        self.oc.limits_client = "x"
        self.oc.quotas_client = "x"
        self.oc.restart_oci_client()
        self.assertIsNone(self.oc.ce_client)
        self.assertIsNone(self.oc.identity_client)
        self.assertIsNone(self.oc.compute_client)
        self.assertIsNone(self.oc.compute_management_client)
        self.assertIsNone(self.oc.network_client)
        self.assertIsNone(self.oc.object_storage_client)
        self.assertIsNone(self.oc.file_storage_client)
        self.assertIsNone(self.oc.work_request_client)
        self.assertIsNone(self.oc.limits_client)
        self.assertIsNone(self.oc.quotas_client)


# ----------------------------------------------------------------------------
# oci_dao.py — OciIdentityDao
# ----------------------------------------------------------------------------


class OciIdentityDaoUnitTests(unittest.TestCase):
    @patch("api.sdk.oci_dao.get_identity_client")
    def test_get_compartments(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.list_compartments.return_value = Mock(data=[Mock(id="c1")])
        result = OciIdentityDao.get_compartments()
        self.assertEqual(len(result), 1)
        mock_client.return_value.list_compartments.assert_called_once()

    @patch("api.sdk.oci_dao.get_identity_client")
    def test_get_tenancy(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.get_tenancy.return_value = Mock(data=Mock(id="t1"))
        result = OciIdentityDao.get_tenancy()
        self.assertEqual(result.id, "t1")

    @patch("api.sdk.oci_dao.get_identity_client")
    def test_get_regions(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.list_regions.return_value = Mock(data=[Mock(key="FRA")])
        result = OciIdentityDao.get_regions()
        self.assertEqual(len(result), 1)

    @patch("api.sdk.oci_dao.get_identity_client")
    def test_get_region_subscriptions(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.list_region_subscriptions.return_value = Mock(data=[Mock()])
        result = OciIdentityDao.get_region_subscriptions()
        self.assertEqual(len(result), 1)

    @patch("api.sdk.oci_dao.get_identity_client")
    def test_get_availability_domains(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.list_availability_domains.return_value = Mock(data=[Mock(name="AD-1")])
        result = OciIdentityDao.get_availability_domains()
        self.assertEqual(len(result), 1)


# ----------------------------------------------------------------------------
# oci_dao.py — OciComputeDao
# ----------------------------------------------------------------------------


class OciComputeDaoUnitTests(unittest.TestCase):
    @patch("api.sdk.oci_dao.oci.pagination.list_call_get_all_results")
    @patch("api.sdk.oci_dao.get_compute_client")
    def test_get_compute_shapes(self, mock_client, mock_pag):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_pag.return_value = Mock(data=[Mock(shape="VM.Standard")])
        from api.sdk.oci_dao import OciComputeDao

        result = OciComputeDao.get_compute_shapes()
        self.assertEqual(len(result), 1)

    @patch("api.sdk.oci_dao.get_compute_client")
    def test_get_compute_images(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.list_images.return_value = Mock(data=[Mock(id="img1")])
        from api.sdk.oci_dao import OciComputeDao

        result = OciComputeDao.get_compute_images()
        self.assertEqual(len(result), 1)

    @patch("api.sdk.oci_dao.get_compute_client")
    def test_get_image_shape_compatibility_entries(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.list_image_shape_compatibility_entries.return_value = Mock(data=[Mock()])
        from api.sdk.oci_dao import OciComputeDao

        result = OciComputeDao.get_image_shape_compatibility_entries(image_id="img1")
        self.assertEqual(len(result), 1)

    @patch("api.sdk.oci_dao.get_compute_client")
    def test_get_image_shape_compatibility_entry(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.get_image_shape_compatibility_entry.return_value = Mock(data=Mock(image_id="img1"))
        from api.sdk.oci_dao import OciComputeDao

        result = OciComputeDao.get_image_shape_compatibility_entry(image_id="img1", shape_name="VM.Standard")
        self.assertEqual(result.image_id, "img1")

    @patch("api.sdk.oci_dao.get_compute_client")
    def test_get_capacity_report(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.create_compute_capacity_report.return_value = Mock(data=Mock())
        from api.sdk.oci_dao import OciComputeDao

        result = OciComputeDao.get_capacity_report(
            shape_name="VM.Standard.E3", ocpus=2, memory_in_gbs=8, availability_domain="AD-1"
        )
        self.assertIsNotNone(result)
        # Confirm we built the details with the right shape
        call_kwargs = mock_client.return_value.create_compute_capacity_report.call_args.kwargs
        details = call_kwargs["create_compute_capacity_report_details"]
        self.assertEqual(details.shape_availabilities[0].instance_shape, "VM.Standard.E3")


# ----------------------------------------------------------------------------
# oci_dao.py — OciComputeManagementDao
# ----------------------------------------------------------------------------


class OciComputeManagementDaoUnitTests(unittest.TestCase):
    @patch("api.sdk.oci_dao.get_work_request_client")
    def test_get_work_request(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        wr = Mock()
        mock_client.return_value.get_work_request.return_value = Mock(data=wr)
        from api.sdk.oci_dao import OciComputeManagementDao

        result = OciComputeManagementDao.get_work_request(work_request_id="wr1")
        mock_client.return_value.get_work_request.assert_called_once_with(work_request_id="wr1")
        self.assertIs(result, wr)

    @patch("api.sdk.oci_dao.get_cm_client")
    def test_create_instance_configuration_with_ssh(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.create_instance_configuration.return_value = Mock(data=Mock(id="ic1"))
        from api.sdk.oci_dao import OciComputeManagementDao

        result = OciComputeManagementDao.create_instance_configuration(
            availability_domain="AD-1",
            compartment_id="c1",
            boot_volume_size_in_gbs=100,
            display_name="pool1",
            shape="BM.GPU4.8",
            image_id="img1",
            encoded_cloud_init="b64",
            agent_config=[],
            ssh_key="ssh-rsa AAAA",
            is_ai_enterprise_enabled=True,
        )
        self.assertEqual(result.id, "ic1")
        # verify metadata included ssh
        details = mock_client.return_value.create_instance_configuration.call_args.kwargs[
            "create_instance_configuration"
        ]
        self.assertIn("ssh_authorized_keys", details.instance_details.launch_details.metadata)

    @patch("api.sdk.oci_dao.get_cm_client")
    def test_create_instance_configuration_no_ssh(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.create_instance_configuration.return_value = Mock(data=Mock(id="ic2"))
        from api.sdk.oci_dao import OciComputeManagementDao

        OciComputeManagementDao.create_instance_configuration(
            availability_domain="AD-1",
            compartment_id="c1",
            boot_volume_size_in_gbs=100,
            display_name="pool1",
            shape="BM.GPU4.8",
            image_id="img1",
            encoded_cloud_init="b64",
            agent_config=[],
            ssh_key=None,
        )
        details = mock_client.return_value.create_instance_configuration.call_args.kwargs[
            "create_instance_configuration"
        ]
        self.assertNotIn("ssh_authorized_keys", details.instance_details.launch_details.metadata)

    @patch("api.sdk.oci_dao.get_cm_client")
    def test_create_instance_pool_and_delete(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.create_instance_configuration.return_value = Mock(data=Mock(id="ic1"))
        mock_client.return_value.create_instance_pool.return_value = Mock(data=Mock(id="ip1"))
        mock_client.return_value.terminate_instance_pool.return_value = Mock(data=None)
        mock_client.return_value.get_instance_pool.return_value = Mock(data=Mock(lifecycle_state="RUNNING"))
        mock_client.return_value.list_instance_pool_instances.return_value = Mock(data=[Mock()])
        from api.sdk.oci_dao import OciComputeManagementDao

        pool_data, ic_id = OciComputeManagementDao.create_instance_pool(
            agent_config=[],
            b64_cloud_init="b64",
            node_pool_name="pool1",
            compartment_id="c1",
            node_shape="BM.GPU4.8",
            image_id="img1",
            availability_domain="AD-1",
            subnet_id="sub1",
            node_pool_size=2,
            boot_volume_size_in_gbs=100,
            ssh_key="ssh-rsa AAAA",
        )
        self.assertEqual(pool_data.id, "ip1")
        self.assertEqual(ic_id, "ic1")

        pool = OciComputeManagementDao.get_instance_pool(instance_pool_id="ip1")
        self.assertEqual(pool.lifecycle_state, "RUNNING")
        instances = OciComputeManagementDao.list_instances_in_pool(compartment_id="c1", instance_pool_id="ip1")
        self.assertEqual(len(instances), 1)
        OciComputeManagementDao.delete_instance_pool(instance_pool_id="ip1")
        OciComputeManagementDao.delete_instance_configuration(instance_configuration_id="ic1")

    @patch("api.sdk.oci_dao.get_cm_client")
    def test_create_and_delete_cluster_network(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.create_instance_configuration.return_value = Mock(data=Mock(id="ic1"))
        mock_client.return_value.create_cluster_network.return_value = Mock(data=Mock(id="cn1"))
        mock_client.return_value.get_cluster_network.return_value = Mock(data=Mock(lifecycle_state="RUNNING"))
        mock_client.return_value.terminate_cluster_network.return_value = Mock(data=None)
        from api.sdk.oci_dao import OciComputeManagementDao

        cn_data, ic_id = OciComputeManagementDao.create_cluster_network(
            agent_config=[],
            b64_cloud_init="b64",
            node_pool_name="cn1",
            compartment_id="c1",
            node_shape="BM.GPU4.8",
            image_id="img1",
            availability_domain="AD-1",
            subnet_id="sub1",
            node_pool_size=2,
            boot_volume_size_in_gbs=100,
        )
        self.assertEqual(cn_data.id, "cn1")
        self.assertEqual(ic_id, "ic1")
        cn = OciComputeManagementDao.get_cluster_network(cluster_network_id="cn1")
        self.assertEqual(cn.lifecycle_state, "RUNNING")
        OciComputeManagementDao.delete_cluster_network(cluster_network_id="cn1")


# ----------------------------------------------------------------------------
# oci_dao.py — OciNetworkDao
# ----------------------------------------------------------------------------


class OciNetworkDaoUnitTests(unittest.TestCase):
    @patch("api.sdk.oci_dao.get_network_client")
    def test_get_subnets_filters_by_vcn(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        s_a = Mock(vcn_id="vcn1")
        s_b = Mock(vcn_id="vcn2")
        mock_client.return_value.list_subnets.return_value = Mock(data=[s_a, s_b])
        from api.sdk.oci_dao import OciNetworkDao

        result = OciNetworkDao.get_subnets(vcn_id="vcn1")
        self.assertEqual(result, [s_a])

    @patch("api.sdk.oci_dao.get_network_client")
    def test_get_subnet(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.get_subnet.return_value = Mock(data=Mock(id="sub1"))
        from api.sdk.oci_dao import OciNetworkDao

        result = OciNetworkDao.get_subnet(subnet_id="sub1")
        # NOTE: production code returns full response, not response.data
        self.assertIsNotNone(result)

    @patch("api.sdk.oci_dao.get_network_client")
    def test_get_private_ip(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.get_private_ip.return_value = Mock(data=Mock(ip_address="10.0.0.1"))
        from api.sdk.oci_dao import OciNetworkDao

        result = OciNetworkDao.get_private_ip(private_ip_ocid="pip1")
        self.assertEqual(result.ip_address, "10.0.0.1")


# ----------------------------------------------------------------------------
# oci_dao.py — OciContainerEngineDao + autoscaling logic (the biggest gap)
# ----------------------------------------------------------------------------


class OciContainerEngineDaoUnitTests(unittest.TestCase):
    @patch("api.sdk.oci_dao.get_ce_client")
    def test_get_node_pool(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.get_node_pool.return_value = Mock(data=Mock(id="np1"))
        result = OciContainerEngineDao.get_node_pool(node_pool_id="np1")
        self.assertEqual(result.id, "np1")

    @patch("api.sdk.oci_dao.get_ce_client")
    def test_create_node_pool_full(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.create_node_pool.return_value = Mock(
            headers={"opc-work-request-id": "wr1"},
            data=Mock(id="np1"),
        )
        mock_client.return_value.get_work_request.return_value = Mock(data=Mock(id="wr1"))
        result = OciContainerEngineDao.create_node_pool(
            compartment_id="c1",
            cluster_id="cl1",
            pool_name="np1",
            pool_size=2,
            node_shape="BM.GPU4.8",
            node_memory_in_gbs=128,
            node_ocpu_count=8,
            image_id="img1",
            node_boot_volume_size_in_gbs=100,
            subnet_id="sub1",
            availability_domain="AD-1",
            cni_type="OCI_VCN_IP_NATIVE",
            kubernetes_version="v1.30.0",
            max_pods_per_node=42,
            node_metadata={"key": "v"},
            node_labels={"role": "gpu"},
            worker_subnet_nsg_ocid="nsg1",
            pod_subnet_ocid="podsub1",
            pod_subnet_nsg_ocid="nsg2",
        )
        self.assertEqual(result.id, "wr1")

    @patch("api.sdk.oci_dao.get_ce_client")
    def test_create_node_pool_defaults_branches(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        # Hit the branches: pool_size=None -> 1; max_pods=None -> DEFAULT;
        # pod_subnet_ocid=None -> subnet_id used; nsg/labels None
        mock_client.return_value.create_node_pool.return_value = Mock(
            headers={"opc-work-request-id": "wr2"}, data=Mock()
        )
        mock_client.return_value.get_work_request.return_value = Mock(data=Mock(id="wr2"))
        OciContainerEngineDao.create_node_pool(
            compartment_id="c1",
            cluster_id="cl1",
            pool_name="np2",
            pool_size=None,
            node_shape="BM.GPU4.8",
            node_memory_in_gbs=None,
            node_ocpu_count=None,
            image_id="img1",
            node_boot_volume_size_in_gbs=None,
            subnet_id="sub1",
            availability_domain="AD-1",
            cni_type="OCI_VCN_IP_NATIVE",
            kubernetes_version="v1.30.0",
        )
        details = mock_client.return_value.create_node_pool.call_args.kwargs["create_node_pool_details"]
        self.assertEqual(details.node_config_details.size, 1)

    @patch("api.sdk.oci_dao.get_ce_client")
    def test_create_kubeconfig(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        kubeconfig_resp = Mock()
        kubeconfig_resp.data = "kubeconfig-text"
        mock_client.return_value.create_kubeconfig.return_value = kubeconfig_resp
        result = OciContainerEngineDao.create_kubeconfig(cluster_id="cl1")
        self.assertEqual(result, "kubeconfig-text")

    @patch("api.sdk.oci_dao.get_ce_client")
    def test_get_addon_success(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.get_addon.return_value = Mock(data=Mock(addon_name="ClusterAutoscaler"))
        result = OciContainerEngineDao.get_addon(cluster_id="cl1", addon_name="ClusterAutoscaler")
        self.assertEqual(result.addon_name, "ClusterAutoscaler")

    @patch("api.sdk.oci_dao.get_ce_client")
    def test_get_addon_service_error(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.get_addon.side_effect = _service_error(code="NotFound", status=404)
        result = OciContainerEngineDao.get_addon(cluster_id="cl1", addon_name="ClusterAutoscaler")
        self.assertEqual(result, [])

    @patch("api.sdk.oci_dao.get_ce_client")
    def test_install_addon(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.install_addon.return_value = Mock(headers={"opc-work-request-id": "wr3"}, data=Mock())
        mock_client.return_value.get_work_request.return_value = Mock(data=Mock(id="wr3"))
        wr = OciContainerEngineDao.install_addon(cluster_id="cl1", addon_name="X", configurations=[])
        self.assertEqual(wr.id, "wr3")

    @patch("api.sdk.oci_dao.get_ce_client")
    def test_disable_addon(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.disable_addon.return_value = Mock(headers={"opc-work-request-id": "wr4"}, data=Mock())
        mock_client.return_value.get_work_request.return_value = Mock(data=Mock(id="wr4"))
        wr = OciContainerEngineDao.disable_addon(cluster_id="cl1", addon_name="X", is_remove_existing_add_on=True)
        self.assertEqual(wr.id, "wr4")

    # ---- install_autoscaler_addon branches ----

    @patch.object(OciContainerEngineDao, "install_addon")
    @patch.object(OciContainerEngineDao, "get_addon")
    def test_install_autoscaler_no_existing_addon(self, mock_get_addon, mock_install):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_get_addon.return_value = []
        mock_install.return_value = Mock(id="wr-install")
        result = OciContainerEngineDao.install_autoscaler_addon(
            cluster_id="cl1", node_pool_id="np1", min_nodes=1, max_nodes=5
        )
        self.assertIsNotNone(result)
        # Check is_override_existing was False since no existing
        kwargs = mock_install.call_args.kwargs
        self.assertFalse(kwargs["is_override_existing"])
        configs = kwargs["configurations"]
        self.assertEqual(configs[0].value, "1:5:np1")

    @patch.object(OciContainerEngineDao, "install_addon")
    @patch.object(OciContainerEngineDao, "get_addon")
    def test_install_autoscaler_updates_existing_policy(self, mock_get_addon, mock_install):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        # existing policy has node_pool_id we're updating
        existing_cfg = Mock(key="nodes", value="1:5:np1,2:6:np2")
        mock_get_addon.return_value = Mock(configurations=[existing_cfg])
        mock_install.return_value = Mock()
        OciContainerEngineDao.install_autoscaler_addon(cluster_id="cl1", node_pool_id="np1", min_nodes=3, max_nodes=10)
        kwargs = mock_install.call_args.kwargs
        self.assertTrue(kwargs["is_override_existing"])
        configs = kwargs["configurations"]
        # The updated entry for np1 + the existing np2
        self.assertIn("3:10:np1", configs[0].value)
        self.assertIn("2:6:np2", configs[0].value)

    @patch.object(OciContainerEngineDao, "install_addon")
    @patch.object(OciContainerEngineDao, "get_addon")
    def test_install_autoscaler_appends_new_policy(self, mock_get_addon, mock_install):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        existing_cfg = Mock(key="nodes", value="1:5:np2")
        mock_get_addon.return_value = Mock(configurations=[existing_cfg])
        mock_install.return_value = Mock()
        OciContainerEngineDao.install_autoscaler_addon(cluster_id="cl1", node_pool_id="np3", min_nodes=3, max_nodes=8)
        kwargs = mock_install.call_args.kwargs
        configs = kwargs["configurations"]
        self.assertIn("3:8:np3", configs[0].value)
        self.assertIn("1:5:np2", configs[0].value)

    @patch.object(OciContainerEngineDao, "install_addon")
    @patch.object(OciContainerEngineDao, "disable_addon")
    @patch.object(OciContainerEngineDao, "get_addon")
    def test_install_autoscaler_removes_last_policy_disables(self, mock_get_addon, mock_disable, mock_install):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        existing_cfg = Mock(key="nodes", value="1:5:np1")
        mock_get_addon.return_value = Mock(configurations=[existing_cfg])
        mock_disable.return_value = Mock(id="wr-disable")
        result = OciContainerEngineDao.install_autoscaler_addon(
            cluster_id="cl1", node_pool_id="np1", min_nodes=1, max_nodes=5, remove_policy=True
        )
        mock_disable.assert_called_once()
        mock_install.assert_not_called()
        self.assertEqual(result.id, "wr-disable")

    @patch.object(OciContainerEngineDao, "install_addon")
    @patch.object(OciContainerEngineDao, "get_addon")
    def test_install_autoscaler_removes_policy_keeps_others(self, mock_get_addon, mock_install):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        existing_cfg = Mock(key="nodes", value="1:5:np1,2:6:np2")
        mock_get_addon.return_value = Mock(configurations=[existing_cfg])
        mock_install.return_value = Mock()
        OciContainerEngineDao.install_autoscaler_addon(
            cluster_id="cl1", node_pool_id="np1", min_nodes=1, max_nodes=5, remove_policy=True
        )
        kwargs = mock_install.call_args.kwargs
        configs = kwargs["configurations"]
        # Should remove np1, keep np2 only
        self.assertEqual(configs[0].value, "2:6:np2")

    @patch("api.sdk.oci_dao.get_ce_client")
    def test_get_oke_work_request(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.get_work_request.return_value = Mock(data=Mock(id="wr1"))
        result = OciContainerEngineDao.get_oke_work_request(oke_work_request_id="wr1")
        self.assertEqual(result.id, "wr1")

    @patch("api.sdk.oci_dao.get_ce_client")
    def test_get_oke_work_request_errors(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.list_work_request_errors.return_value = Mock(data=[Mock()])
        result = OciContainerEngineDao.get_oke_work_request_errors(compartment_id="c1", oke_work_request_id="wr1")
        self.assertEqual(len(result), 1)

    @patch("api.sdk.oci_dao.get_ce_client")
    def test_list_oke_work_requests(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.list_work_requests.return_value = Mock(data=[Mock()])
        result = OciContainerEngineDao.list_oke_work_requests()
        self.assertEqual(len(result), 1)

    @patch("api.sdk.oci_dao.get_ce_client")
    def test_delete_node_pool(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.delete_node_pool.return_value = Mock(
            headers={"opc-work-request-id": "wr1"}, data=Mock()
        )
        mock_client.return_value.get_work_request.return_value = Mock(data=Mock(id="wr1"))
        result = OciContainerEngineDao.delete_node_pool(node_pool_id="np1")
        self.assertEqual(result.id, "wr1")

    @patch("api.sdk.oci_dao.get_ce_client")
    def test_get_oke_cluster(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.get_cluster.return_value = Mock(data=Mock(id="cl1"))
        result = OciContainerEngineDao.get_oke_cluster(cluster_id="cl1")
        self.assertEqual(result.id, "cl1")

    @patch("api.sdk.oci_dao.get_ce_client")
    def test_get_oke_node_pool_options(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.get_node_pool_options.return_value = Mock(data=Mock())
        result = OciContainerEngineDao.get_oke_node_pool_options(oke_cluster_id="cl1")
        self.assertIsNotNone(result)


# ----------------------------------------------------------------------------
# oci_dao.py — OciWorkRequestDao
# ----------------------------------------------------------------------------


class OciWorkRequestDaoUnitTests(unittest.TestCase):
    @patch("api.sdk.oci_dao.get_work_request_client")
    def test_get_request(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.get_work_request.return_value = Mock(data=Mock(id="wr1"))
        result = OciWorkRequestDao.get_request(work_request_id="wr1")
        self.assertEqual(result.id, "wr1")

    @patch("api.sdk.oci_dao.get_work_request_client")
    def test_list_work_requests(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.list_work_requests.return_value = Mock(data=[Mock()])
        result = OciWorkRequestDao.list_work_requests()
        self.assertEqual(len(result), 1)


# ----------------------------------------------------------------------------
# oci_dao.py — OciLimitsDao
# ----------------------------------------------------------------------------


class OciLimitsDaoUnitTests(unittest.TestCase):
    @patch("api.sdk.oci_dao.get_limits_client")
    def test_get_resource_availability(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.get_resource_availability.return_value = Mock(data=Mock(available=5))
        from api.sdk.oci_dao import OciLimitsDao

        result = OciLimitsDao.get_resource_availability(service_name="compute", limit_name="x-count")
        self.assertEqual(result.available, 5)

    @patch("api.sdk.oci_dao.get_limits_client")
    def test_get_compute_resource_availability(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.get_resource_availability.return_value = Mock(data=Mock(available=10))
        from api.sdk.oci_dao import OciLimitsDao

        result = OciLimitsDao.get_compute_resource_availability(limit_name="x-count", availability_domain="AD-1")
        self.assertEqual(result.available, 10)

    @patch("api.sdk.oci_dao.oci.pagination.list_call_get_all_results")
    @patch("api.sdk.oci_dao.get_limits_client")
    def test_list_limit_values(self, mock_client, mock_pag):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_pag.return_value = Mock(data=[Mock()])
        from api.sdk.oci_dao import OciLimitsDao

        result = OciLimitsDao.list_limit_values(service_name="compute")
        self.assertEqual(len(result), 1)

    @patch("api.sdk.oci_dao.oci.pagination.list_call_get_all_results")
    @patch("api.sdk.oci_dao.get_limits_client")
    def test_list_compute_limit_values(self, mock_client, mock_pag):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_pag.return_value = Mock(data=[Mock()])
        from api.sdk.oci_dao import OciLimitsDao

        result = OciLimitsDao.list_compute_limit_values()
        self.assertEqual(len(result), 1)

    @patch("api.sdk.oci_dao.get_limits_client_for_region")
    def test_list_compute_limit_values_for_region(self, mock_factory):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_factory.return_value.list_limit_values.return_value = Mock(data=[Mock()])
        from api.sdk.oci_dao import OciLimitsDao

        result = OciLimitsDao.list_compute_limit_values_for_region(region_name="us-frankfurt-1")
        self.assertEqual(len(result), 1)

    @patch("api.sdk.oci_dao.get_limits_client")
    def test_list_limit_definitions(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.list_limit_definitions.return_value = Mock(data=[Mock()])
        from api.sdk.oci_dao import OciLimitsDao

        result = OciLimitsDao.list_limit_definitions()
        self.assertEqual(len(result), 1)

    @patch("api.sdk.oci_dao.oci.pagination.list_call_get_all_results")
    @patch("api.sdk.oci_dao.get_limits_client")
    def test_list_compute_limit_definitions(self, mock_client, mock_pag):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_pag.return_value = Mock(data=[Mock()])
        mock_client.return_value.list_limit_definitions.return_value = Mock(data=[Mock()])
        from api.sdk.oci_dao import OciLimitsDao

        result = OciLimitsDao.list_compute_limit_definitions()
        self.assertEqual(len(result), 1)

    @patch("api.sdk.oci_dao.get_limits_client")
    def test_list_services(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.list_services.return_value = Mock(data=[Mock()])
        from api.sdk.oci_dao import OciLimitsDao

        result = OciLimitsDao.list_services()
        self.assertEqual(len(result), 1)

    @patch("api.sdk.oci_dao.OciIdentityDao.get_availability_domains")
    @patch("api.sdk.oci_dao.get_limits_client_for_region")
    @patch("api.sdk.oci_dao.OciIdentityDao.get_tenancy")
    @patch("api.sdk.oci_dao.oci.pagination.list_call_get_all_results")
    def test_get_all_limit_values_for_individual_limit_happy(self, mock_pag, mock_ten, mock_factory, mock_ads):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_ten.return_value = Mock(id="t1", home_region_key="FRA")
        mock_factory.return_value.list_limit_values = Mock()
        # First call (REGION) and second call (per-AD) — return alternating
        mock_pag.side_effect = [
            Mock(data=[Mock(name="x", scope_type="REGION")]),  # REGION
            Mock(data=[Mock(name="x", scope_type="AD", availability_domain="AD-1")]),  # AD-1
        ]
        mock_ads.return_value = [Mock(name="AD-1")]
        from api.sdk.oci_dao import OciLimitsDao

        result = OciLimitsDao.get_all_limit_values_for_individual_limit(
            region_name="us-frankfurt-1", limit_name="x-count"
        )
        self.assertEqual(len(result), 2)

    @patch("api.sdk.oci_dao.OciIdentityDao.get_availability_domains")
    @patch("api.sdk.oci_dao.get_limits_client_for_region")
    @patch("api.sdk.oci_dao.OciIdentityDao.get_tenancy")
    @patch("api.sdk.oci_dao.oci.pagination.list_call_get_all_results")
    def test_get_all_limit_values_region_error_branch(self, mock_pag, mock_ten, mock_factory, mock_ads):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_ten.return_value = Mock(id="t1")
        mock_ads.return_value = []
        # REGION call raises, AD list is empty so we never get to AD calls
        mock_pag.side_effect = RuntimeError("boom")
        from api.sdk.oci_dao import OciLimitsDao

        result = OciLimitsDao.get_all_limit_values_for_individual_limit(
            region_name="us-frankfurt-1", limit_name="x-count"
        )
        self.assertEqual(result, [])

    @patch("api.sdk.oci_dao.get_limits_client_for_region")
    @patch("api.sdk.oci_dao.OciIdentityDao.get_tenancy_id", return_value="t1")
    def test_get_resource_availabilities_for_shape_region(self, _ten, mock_factory):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client = mock_factory.return_value
        mock_client.get_resource_availability.return_value = Mock(
            data=Mock(effective_quota_value=None, fractional_availability=10, fractional_usage=2)
        )
        from api.sdk.oci_dao import OciLimitsDao

        limit = Mock(scope_type="REGION", name="x-count")
        result = OciLimitsDao.get_resource_availabilities_for_shape(limit_values=[limit], region_name="us-frankfurt-1")
        self.assertEqual(len(result), 1)
        self.assertIn("region_availability", result[0])

    @patch("api.sdk.oci_dao.get_limits_client_for_region")
    @patch("api.sdk.oci_dao.OciIdentityDao.get_tenancy_id", return_value="t1")
    def test_get_resource_availabilities_for_shape_ad(self, _ten, mock_factory):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client = mock_factory.return_value
        mock_client.get_resource_availability.return_value = Mock(
            data=Mock(effective_quota_value=99, fractional_availability=5, fractional_usage=1)
        )
        from api.sdk.oci_dao import OciLimitsDao

        limit = Mock(scope_type="AD", name="x-count", availability_domain="AD-1")
        result = OciLimitsDao.get_resource_availabilities_for_shape(limit_values=[limit], region_name="us-frankfurt-1")
        self.assertEqual(len(result), 1)
        self.assertIn("ad_availabilities", result[0])

    @patch("api.sdk.oci_dao.get_limits_client_for_region")
    @patch("api.sdk.oci_dao.OciIdentityDao.get_tenancy_id", return_value="t1")
    def test_get_resource_availabilities_for_shape_ad_invalid_parameter(self, _ten, mock_factory):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client = mock_factory.return_value
        # Make get_resource_availability raise 400/InvalidParameter so the
        # AD-loop hits the "continue" branch.
        mock_client.get_resource_availability.side_effect = _service_error(
            code="InvalidParameter", status=400, message="bad"
        )
        from api.sdk.oci_dao import OciLimitsDao

        limit = Mock(scope_type="AD", availability_domain="AD-1")
        limit.name = "x-count"
        result = OciLimitsDao.get_resource_availabilities_for_shape(limit_values=[limit], region_name="us-frankfurt-1")
        # The continue skips this limit entirely → empty results
        self.assertEqual(result, [])

    @patch("api.sdk.oci_dao.get_limits_client_for_region")
    @patch("api.sdk.oci_dao.OciIdentityDao.get_tenancy_id", return_value="t1")
    def test_get_resource_availabilities_for_shape_ad_other_error_reraises(self, _ten, mock_factory):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client = mock_factory.return_value
        mock_client.get_resource_availability.side_effect = _service_error(code="OtherCode", status=500, message="bad")
        from api.sdk.oci_dao import OciLimitsDao

        limit = Mock(scope_type="AD", name="x-count", availability_domain="AD-1")
        with self.assertRaises(oci.exceptions.ServiceError):
            OciLimitsDao.get_resource_availabilities_for_shape(limit_values=[limit], region_name="us-frankfurt-1")

    @patch("api.sdk.oci_dao.get_limits_client_for_region")
    @patch("api.sdk.oci_dao.OciIdentityDao.get_tenancy_id", return_value="t1")
    def test_get_resource_availabilities_for_shape_unknown_scope_raises(self, _ten, mock_factory):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.sdk.oci_dao import OciLimitsDao

        limit = Mock(scope_type="STRANGE", name="x-count")
        with self.assertRaises(ValueError):
            OciLimitsDao.get_resource_availabilities_for_shape(limit_values=[limit], region_name="us-frankfurt-1")


# ----------------------------------------------------------------------------
# oci_dao.py — OciObjectStorageDao + OciFileStorageDao
# ----------------------------------------------------------------------------


class OciObjectStorageDaoUnitTests(unittest.TestCase):
    @patch("api.sdk.oci_dao.oci.pagination.list_call_get_all_results")
    @patch("api.sdk.oci_dao.get_object_storage_client")
    def test_get_bucket_list(self, mock_client, mock_pag):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_pag.return_value = Mock(data=[Mock()])
        result = OciObjectStorageDao.get_bucket_list()
        self.assertEqual(len(result), 1)

    @patch("api.sdk.oci_dao.oci.pagination.list_call_get_all_results")
    @patch("api.sdk.oci_dao.get_object_storage_client")
    def test_get_object_list(self, mock_client, mock_pag):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_pag.return_value = Mock(data=[Mock()])
        result = OciObjectStorageDao.get_object_list(bucket_name="foo")
        self.assertEqual(len(result), 1)

    @patch("api.sdk.oci_dao.get_object_storage_client")
    def test_get_bucket_info_ok(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        bucket = Mock()
        bucket.name = "foo"
        mock_client.return_value.get_bucket.return_value = Mock(data=bucket)
        result = OciObjectStorageDao.get_bucket_info(bucket_name="foo")
        self.assertEqual(result.name, "foo")

    @patch("api.sdk.oci_dao.get_object_storage_client")
    def test_get_bucket_info_service_error_returns_none(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.get_bucket.side_effect = _service_error(code="NotFound", status=404)
        result = OciObjectStorageDao.get_bucket_info(bucket_name="foo")
        self.assertIsNone(result)

    @patch("api.sdk.oci_dao.get_object_storage_client")
    def test_create_bucket(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        bucket = Mock()
        bucket.name = "foo"
        mock_client.return_value.create_bucket.return_value = Mock(data=bucket)
        result = OciObjectStorageDao.create_bucket(bucket_name="foo")
        self.assertEqual(result.name, "foo")

    @patch.object(OciObjectStorageDao, "get_bucket_info")
    def test_is_bucket_accessible_true_when_call_succeeds(self, mock_get_info):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_get_info.return_value = Mock()  # call succeeds — bucket exists
        self.assertTrue(OciObjectStorageDao.is_bucket_accessible(bucket_name="foo"))

    @patch.object(OciObjectStorageDao, "get_bucket_info")
    def test_is_bucket_accessible_false_on_exception(self, mock_get_info):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_get_info.side_effect = oci.exceptions.ServiceError(404, "BucketNotFound", {}, "")
        self.assertFalse(OciObjectStorageDao.is_bucket_accessible(bucket_name="foo"))


class OciFileStorageDaoUnitTests(unittest.TestCase):
    @patch("api.sdk.oci_dao.get_file_storage_client")
    def test_get_file_system_ok(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.get_file_system.return_value = Mock(data=Mock(id="fs1"))
        from api.sdk.oci_dao import OciFileStorageDao

        result = OciFileStorageDao.get_file_system(file_system_ocid="fs1")
        self.assertEqual(result.id, "fs1")

    @patch("api.sdk.oci_dao.get_file_storage_client")
    def test_get_file_system_service_error_returns_none(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.get_file_system.side_effect = _service_error(code="NotFound", status=404)
        from api.sdk.oci_dao import OciFileStorageDao

        result = OciFileStorageDao.get_file_system(file_system_ocid="fs1")
        self.assertIsNone(result)

    @patch("api.sdk.oci_dao.get_file_storage_client")
    def test_get_mount_target_ok(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.get_mount_target.return_value = Mock(data=Mock(id="mt1"))
        from api.sdk.oci_dao import OciFileStorageDao

        result = OciFileStorageDao.get_mount_target(mount_target_ocid="mt1")
        self.assertEqual(result.id, "mt1")

    @patch("api.sdk.oci_dao.get_file_storage_client")
    def test_get_mount_target_service_error_returns_none(self, mock_client):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_client.return_value.get_mount_target.side_effect = _service_error(code="NotFound", status=404)
        from api.sdk.oci_dao import OciFileStorageDao

        result = OciFileStorageDao.get_mount_target(mount_target_ocid="mt1")
        self.assertIsNone(result)

    @patch("api.sdk.oci_dao.oci.pagination.list_call_get_all_results")
    @patch("api.sdk.oci_dao.get_file_storage_client")
    def test_list_exports(self, mock_client, mock_pag):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_pag.return_value = Mock(data=[Mock()])
        from api.sdk.oci_dao import OciFileStorageDao

        result = OciFileStorageDao.list_exports()
        self.assertEqual(len(result), 1)


# ----------------------------------------------------------------------------
# k8s_client.py
# ----------------------------------------------------------------------------


class K8sClientFactoryTests(unittest.TestCase):
    def setUp(self):
        from api.sdk import k8s_client as kc

        kc.restart_k8s_client()
        self.kc = kc

    def tearDown(self):
        self.kc.restart_k8s_client()

    @patch("api.sdk.k8s_client.client.ApiClient")
    def test_get_k8s_client_lazy(self, mock_cls):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_cls.return_value = Mock()
        c1 = self.kc.get_k8s_client()
        c2 = self.kc.get_k8s_client()
        self.assertIs(c1, c2)
        self.assertEqual(mock_cls.call_count, 1)

    @patch("api.sdk.k8s_client.client.CoreV1Api")
    @patch("api.sdk.k8s_client.client.ApiClient")
    def test_get_k8s_core_api(self, _api, mock_cls):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.kc.get_k8s_core_api()
        # Cached
        self.kc.get_k8s_core_api()
        self.assertEqual(mock_cls.call_count, 1)

    @patch("api.sdk.k8s_client.client.AppsV1Api")
    @patch("api.sdk.k8s_client.client.ApiClient")
    def test_get_k8s_apps_api(self, _api, mock_cls):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.kc.get_k8s_apps_api()
        self.kc.get_k8s_apps_api()
        self.assertEqual(mock_cls.call_count, 1)

    @patch("api.sdk.k8s_client.client.BatchV1Api")
    @patch("api.sdk.k8s_client.client.ApiClient")
    def test_get_k8s_batch_api(self, _api, mock_cls):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.kc.get_k8s_batch_api()
        self.kc.get_k8s_batch_api()
        self.assertEqual(mock_cls.call_count, 1)

    @patch("api.sdk.k8s_client.client.NetworkingV1Api")
    @patch("api.sdk.k8s_client.client.ApiClient")
    def test_get_k8s_networking_api(self, _api, mock_cls):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.kc.get_k8s_networking_api()
        self.kc.get_k8s_networking_api()
        self.assertEqual(mock_cls.call_count, 1)

    @patch("api.sdk.k8s_client.client.VersionApi")
    @patch("api.sdk.k8s_client.client.ApiClient")
    def test_get_k8s_version_api(self, _api, mock_cls):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.kc.get_k8s_version_api()
        self.kc.get_k8s_version_api()
        self.assertEqual(mock_cls.call_count, 1)

    @patch("api.sdk.k8s_client.client.CustomObjectsApi")
    def test_get_k8s_custom_object_api(self, mock_cls):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.kc.get_k8s_custom_object_api()
        self.kc.get_k8s_custom_object_api()
        self.assertEqual(mock_cls.call_count, 1)

    @patch("api.sdk.k8s_client.client.SchedulingV1Api")
    @patch("api.sdk.k8s_client.client.ApiClient")
    def test_get_k8s_scheduling_api(self, _api, mock_cls):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.kc.get_k8s_scheduling_api()
        self.kc.get_k8s_scheduling_api()
        self.assertEqual(mock_cls.call_count, 1)

    def test_restart_resets_all_singletons(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.kc.k8s_client = "x"
        self.kc.k8s_core_api = "x"
        self.kc.k8s_apps_api = "x"
        self.kc.k8s_batch_api = "x"
        self.kc.k8s_networking_api = "x"
        self.kc.k8s_version_api = "x"
        self.kc.k8s_custom_object_api = "x"
        self.kc.k8s_scheduling_api = "x"
        self.kc.restart_k8s_client()
        self.assertIsNone(self.kc.k8s_client)
        self.assertIsNone(self.kc.k8s_core_api)
        self.assertIsNone(self.kc.k8s_apps_api)
        self.assertIsNone(self.kc.k8s_batch_api)
        self.assertIsNone(self.kc.k8s_networking_api)
        self.assertIsNone(self.kc.k8s_version_api)
        self.assertIsNone(self.kc.k8s_custom_object_api)
        self.assertIsNone(self.kc.k8s_scheduling_api)


# ----------------------------------------------------------------------------
# k8s_dao.py
# ----------------------------------------------------------------------------


class KubernetesDaoUnitTests(unittest.TestCase):
    def setUp(self):
        # Reset cached version so each test re-exercises the lazy branch.
        KubernetesDao.kubernetes_version = None

    @patch("api.sdk.k8s_dao.get_k8s_version_api")
    def test_get_kubernetes_version_caches(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.get_code.return_value = Mock(git_version="v1.30.0")
        self.assertEqual(KubernetesDao.get_kubernetes_version(), "v1.30.0")
        # Second call must not re-query
        self.assertEqual(KubernetesDao.get_kubernetes_version(), "v1.30.0")
        self.assertEqual(mock_api.call_count, 1)

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_list_namespaces(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.list_namespace.return_value = Mock(items=[Mock()])
        self.assertEqual(len(KubernetesDao.list_namespaces()), 1)

    @patch("api.sdk.k8s_dao.get_k8s_apps_api")
    def test_get_deployment(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        meta = Mock()
        meta.name = "d"
        mock_api.return_value.read_namespaced_deployment.return_value = Mock(metadata=meta)
        result = KubernetesDao.get_deployment(name="d", namespace="ns")
        self.assertEqual(result.metadata.name, "d")

    @patch("api.sdk.k8s_dao.get_k8s_apps_api")
    def test_get_deployment_status_ok(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.read_namespaced_deployment_status.return_value = Mock()
        result, error = KubernetesDao.get_deployment_status(name="d", namespace="ns")
        self.assertIsNone(error)
        self.assertIsNotNone(result)

    @patch("api.sdk.k8s_dao.get_k8s_apps_api")
    def test_get_deployment_status_failure(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from kubernetes.utils import FailToCreateError

        err = FailToCreateError(api_exceptions=["err1"])
        mock_api.return_value.read_namespaced_deployment_status.side_effect = err
        result, error = KubernetesDao.get_deployment_status(name="d", namespace="ns")
        self.assertIsNone(result)
        self.assertEqual(error, ["err1"])

    @patch("api.sdk.k8s_dao.get_k8s_apps_api")
    def test_restart_deployment(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        deployment = Mock()
        # spec.template.metadata.annotations attribute should be settable
        deployment.spec.template.metadata.annotations = {}
        mock_api.return_value.read_namespaced_deployment.return_value = deployment
        mock_api.return_value.replace_namespaced_deployment.return_value = Mock()
        KubernetesDao.restart_deployment(name="d", namespace="ns")
        annotations = deployment.spec.template.metadata.annotations
        self.assertIn("kubectl.kubernetes.io/restartedAt", annotations)

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_get_service_list_all(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.list_service_for_all_namespaces.return_value = Mock(items=[Mock()])
        self.assertEqual(len(KubernetesDao.get_service_list_all()), 1)

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_get_service(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        svc = Mock(spec=["metadata", "spec", "status"])
        mock_api.return_value.read_namespaced_service.return_value = svc
        result = KubernetesDao.get_service(name="s", namespace="ns")
        self.assertIs(result, svc)

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_get_service_status(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.read_namespaced_service_status.return_value = Mock()
        KubernetesDao.get_service_status(name="s", namespace="ns")

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_get_service_namespace_by_service_name_found(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        svc = Mock()
        svc.metadata.name = "matches"
        svc.metadata.namespace = "ns1"
        mock_api.return_value.list_service_for_all_namespaces.return_value = Mock(items=[svc])
        self.assertEqual(KubernetesDao.get_service_namespace_by_service_name("matches"), "ns1")

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_get_service_namespace_by_service_name_not_found(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        svc = Mock()
        svc.metadata.name = "other"
        mock_api.return_value.list_service_for_all_namespaces.return_value = Mock(items=[svc])
        self.assertIsNone(KubernetesDao.get_service_namespace_by_service_name("matches"))

    @patch("api.sdk.k8s_dao.get_k8s_batch_api")
    def test_get_job_status(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.read_namespaced_job_status.return_value = Mock()
        KubernetesDao.get_job_status(name="j", namespace="ns")

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_get_config_map_list_all(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.list_config_map_for_all_namespaces.return_value = Mock(items=[Mock()])
        self.assertEqual(len(KubernetesDao.get_config_map_list_all()), 1)

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_get_config_map_list(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.list_namespaced_config_map.return_value = Mock(items=[Mock()])
        self.assertEqual(len(KubernetesDao.get_config_map_list(namespace="ns")), 1)

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_get_node(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        meta = Mock()
        meta.name = "n"
        mock_api.return_value.read_node.return_value = Mock(metadata=meta)
        result = KubernetesDao.get_node(name="n")
        self.assertEqual(result.metadata.name, "n")

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_list_nodes(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.list_node.return_value = Mock(items=[Mock(), Mock()])
        self.assertEqual(len(KubernetesDao.list_nodes(label_selector="role=gpu")), 2)

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_get_node_status(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.read_node_status.return_value = Mock()
        KubernetesDao.get_node_status(name="n")

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_get_node_labels(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.read_node.return_value = Mock(metadata=Mock(labels={"a": "b"}))
        self.assertEqual(KubernetesDao.get_node_labels(name="n"), {"a": "b"})

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_get_pod_list_all(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.list_pod_for_all_namespaces.return_value = Mock(items=[Mock()])
        self.assertEqual(len(KubernetesDao.get_pod_list_all()), 1)

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_get_pod_list_namespaced(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.list_namespaced_pod.return_value = Mock(items=[Mock()])
        self.assertEqual(len(KubernetesDao.get_pod_list_namespaced(namespace="ns")), 1)

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_get_pod_list_by_label_selector(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.list_namespaced_pod.return_value = Mock(items=[Mock()])
        result = KubernetesDao.get_pod_list_by_label_selector(namespace="ns", label_selector="app=foo")
        self.assertEqual(len(result), 1)

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_get_pod_and_labels(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        pod = Mock()
        pod.metadata.labels = {"k": "v"}
        mock_api.return_value.read_namespaced_pod.return_value = pod
        self.assertEqual(KubernetesDao.get_pod_labels(name="p", namespace="ns"), {"k": "v"})

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_get_pod_log_with_container(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.read_namespaced_pod_log.return_value = "log-text"
        result = KubernetesDao.get_pod_log(name="p", namespace="ns", container="c")
        self.assertEqual(result, "log-text")

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_get_pod_log_without_container(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.read_namespaced_pod_log.return_value = "log-text"
        result = KubernetesDao.get_pod_log(name="p", namespace="ns")
        self.assertEqual(result, "log-text")

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_get_pod_status(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.read_namespaced_pod_status.return_value = Mock()
        KubernetesDao.get_pod_status(name="p", namespace="ns")

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_get_pod_events(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.list_namespaced_event.return_value = Mock(items=[Mock()])
        result = KubernetesDao.get_pod_events(pod_name="p", namespace="ns")
        self.assertEqual(len(result.items), 1)

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_describe_pod(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        pod = Mock()
        pod.metadata.uid = "uid1"
        mock_api.return_value.read_namespaced_pod.return_value = pod
        mock_api.return_value.list_namespaced_event.return_value = Mock(items=[Mock()])
        ret_pod, events = KubernetesDao.describe_pod(pod_name="p", namespace="ns")
        self.assertIs(ret_pod, pod)
        self.assertEqual(len(events.items), 1)

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_get_pvc_and_status(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        meta = Mock()
        meta.name = "pvc"
        mock_api.return_value.read_namespaced_persistent_volume_claim.return_value = Mock(metadata=meta)
        mock_api.return_value.read_namespaced_persistent_volume_claim_status.return_value = Mock()
        self.assertEqual(KubernetesDao.get_pvc(name="pvc", namespace="ns").metadata.name, "pvc")
        KubernetesDao.get_pvc_status(name="pvc", namespace="ns")

    @patch("api.sdk.k8s_dao.get_k8s_networking_api")
    def test_ingress_methods(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.read_namespaced_ingress.return_value = Mock()
        mock_api.return_value.read_namespaced_ingress_status.return_value = Mock()
        mock_api.return_value.list_ingress_for_all_namespaces.return_value = Mock(items=[Mock()])
        KubernetesDao.get_ingress(name="i", namespace="ns")
        KubernetesDao.get_ingress_status(name="i", namespace="ns")
        result = KubernetesDao.get_ingress_list_all()
        self.assertEqual(len(result), 1)

    @patch("api.sdk.k8s_dao.utils.create_from_yaml")
    @patch("api.sdk.k8s_dao.get_k8s_client")
    def test_create_from_yaml_objects_ok(self, _client, mock_create):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_create.return_value = [["obj"]]
        result, err = KubernetesDao.create_from_yaml_objects(yaml_objects={})
        self.assertIsNone(err)
        self.assertIsNotNone(result)

    @patch("api.sdk.k8s_dao.utils.create_from_yaml")
    @patch("api.sdk.k8s_dao.get_k8s_client")
    def test_create_from_yaml_objects_fail(self, _client, mock_create):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from kubernetes.utils import FailToCreateError

        mock_create.side_effect = FailToCreateError(api_exceptions=["e"])
        result, err = KubernetesDao.create_from_yaml_objects(yaml_objects={})
        self.assertIsNone(result)
        self.assertEqual(err, ["e"])

    @patch("api.sdk.k8s_dao.utils.create_from_yaml")
    @patch("api.sdk.k8s_dao.get_k8s_client")
    def test_create_from_file_ok(self, _client, mock_create):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_create.return_value = [["obj"]]
        result, err = KubernetesDao.create_from_file(yaml_file="x.yaml")
        self.assertIsNone(err)

    @patch("api.sdk.k8s_dao.utils.create_from_yaml")
    @patch("api.sdk.k8s_dao.get_k8s_client")
    def test_create_from_file_fail(self, _client, mock_create):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from kubernetes.utils import FailToCreateError

        mock_create.side_effect = FailToCreateError(api_exceptions=["e"])
        result, err = KubernetesDao.create_from_file(yaml_file="x.yaml")
        self.assertIsNone(result)

    @patch("api.sdk.k8s_dao.utils.create_from_directory")
    @patch("api.sdk.k8s_dao.get_k8s_client")
    def test_create_from_directory(self, _client, mock_create):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_create.return_value = "ok"
        self.assertEqual(KubernetesDao.create_from_directory(yaml_dir="dir"), "ok")

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_create_node_and_namespace(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.create_node.return_value = Mock()
        mock_api.return_value.create_namespace.return_value = Mock()
        KubernetesDao.create_node(body={})
        KubernetesDao.create_namespace(body={})

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_delete_methods(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.delete_namespaced_service.return_value = Mock()
        mock_api.return_value.delete_persistent_volume.return_value = Mock()
        mock_api.return_value.delete_namespaced_pod.return_value = Mock()
        mock_api.return_value.delete_namespace.return_value = Mock()
        mock_api.return_value.delete_namespaced_config_map.return_value = Mock()
        KubernetesDao.delete_service(name="s", namespace="ns")
        KubernetesDao.delete_pv(name="pv")
        KubernetesDao.delete_pod(name="p", namespace="ns")
        KubernetesDao.delete_namespace(name="ns")
        KubernetesDao.delete_configmap(name="c", namespace="ns")

    @patch("api.sdk.k8s_dao.get_k8s_batch_api")
    def test_delete_job(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.delete_namespaced_job.return_value = Mock()
        KubernetesDao.delete_job(name="j", namespace="ns")

    @patch("api.sdk.k8s_dao.get_k8s_apps_api")
    def test_delete_deployment(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.delete_namespaced_deployment.return_value = Mock()
        KubernetesDao.delete_deployment(name="d", namespace="ns")

    @patch("api.sdk.k8s_dao.get_k8s_networking_api")
    def test_delete_ingress(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.delete_namespaced_ingress.return_value = Mock()
        KubernetesDao.delete_ingress(name="i", namespace="ns")

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_delete_pvc_with_finalizers(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        # First read returns pvc WITH the pvc-protection finalizer; second read
        # returns the same pvc with finalizers removed.
        pvc1 = Mock()
        pvc1.metadata.finalizers = ["kubernetes.io/pvc-protection"]
        pvc2 = Mock()
        pvc2.metadata.finalizers = []
        mock_api.return_value.read_namespaced_persistent_volume_claim.side_effect = [pvc1, pvc2]
        mock_api.return_value.delete_namespaced_persistent_volume_claim.return_value = Mock()
        KubernetesDao.delete_pvc(name="pvc", namespace="ns")
        mock_api.return_value.patch_namespaced_persistent_volume_claim.assert_called_once()

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_delete_pvc_no_finalizers(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        pvc = Mock()
        pvc.metadata.finalizers = []
        mock_api.return_value.read_namespaced_persistent_volume_claim.return_value = pvc
        mock_api.return_value.delete_namespaced_persistent_volume_claim.return_value = Mock()
        KubernetesDao.delete_pvc(name="pvc", namespace="ns")
        mock_api.return_value.patch_namespaced_persistent_volume_claim.assert_not_called()

    @patch("api.sdk.k8s_dao.get_k8s_custom_object_api")
    def test_delete_namespaced_custom_object(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.delete_namespaced_custom_object.return_value = {"status": "Success"}
        result = KubernetesDao.delete_namespaced_custom_object(
            group="g", version="v", name="n", namespace="ns", crd_plural_name="plural"
        )
        self.assertEqual(result["status"], "Success")

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_update_node_labels(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        node = Mock()
        node.metadata.labels = {"a": "1"}
        mock_api.return_value.read_node.return_value = node
        mock_api.return_value.patch_node.return_value = node
        KubernetesDao.update_node_labels(node_name="n", labels={"b": "2"})
        self.assertEqual(node.metadata.labels["b"], "2")

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_add_prometheus_target_yml(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cfg = Mock()
        cfg.data = {
            "prometheus.yml": (
                "scrape_configs:\n  - job_name: x\n    static_configs:\n      - targets: ['existing:9090']\n"
            )
        }
        mock_api.return_value.read_namespaced_config_map.return_value = cfg
        mock_api.return_value.replace_namespaced_config_map.return_value = Mock()
        KubernetesDao.add_prometheus_target_to_configmap(name="cm", namespace="ns", target="new:9090")
        self.assertIn("new:9090", cfg.data["prometheus.yml"])

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_add_prometheus_target_yaml_fallback(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cfg = Mock()
        cfg.data = {
            "prometheus.yaml": (
                "scrape_configs:\n  - job_name: x\n    static_configs:\n      - targets: ['existing:9090']\n"
            )
        }
        mock_api.return_value.read_namespaced_config_map.return_value = cfg
        mock_api.return_value.replace_namespaced_config_map.return_value = Mock()
        KubernetesDao.add_prometheus_target_to_configmap(name="cm", namespace="ns", target="new:9090")
        self.assertIn("new:9090", cfg.data["prometheus.yaml"])

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_add_prometheus_target_already_present(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cfg = Mock()
        cfg.data = {
            "prometheus.yml": (
                "scrape_configs:\n  - job_name: x\n    static_configs:\n      - targets: ['existing:9090']\n"
            )
        }
        mock_api.return_value.read_namespaced_config_map.return_value = cfg
        mock_api.return_value.replace_namespaced_config_map.return_value = Mock()
        # Adding a target that already exists; it should NOT be duplicated
        KubernetesDao.add_prometheus_target_to_configmap(name="cm", namespace="ns", target="existing:9090")
        self.assertEqual(cfg.data["prometheus.yml"].count("existing:9090"), 1)

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_remove_prometheus_target_present(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cfg = Mock()
        cfg.data = {
            "prometheus.yml": ("scrape_configs:\n  - job_name: x\n    static_configs:\n      - targets: ['x:9090']\n")
        }
        mock_api.return_value.read_namespaced_config_map.return_value = cfg
        mock_api.return_value.replace_namespaced_config_map.return_value = Mock()
        result = KubernetesDao.remove_prometheus_target_from_configmap(name="cm", namespace="ns", target="x:9090")
        self.assertIsNotNone(result)

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_remove_prometheus_target_yaml_fallback(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cfg = Mock()
        cfg.data = {
            "prometheus.yaml": ("scrape_configs:\n  - job_name: x\n    static_configs:\n      - targets: ['x:9090']\n")
        }
        mock_api.return_value.read_namespaced_config_map.return_value = cfg
        mock_api.return_value.replace_namespaced_config_map.return_value = Mock()
        KubernetesDao.remove_prometheus_target_from_configmap(name="cm", namespace="ns", target="x:9090")

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_remove_prometheus_target_absent_returns_none(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cfg = Mock()
        cfg.data = {"prometheus.yml": "scrape_configs:\n  - job_name: y\n    static_configs: []\n"}
        mock_api.return_value.read_namespaced_config_map.return_value = cfg
        result = KubernetesDao.remove_prometheus_target_from_configmap(name="cm", namespace="ns", target="nope:9090")
        self.assertIsNone(result)

    @patch("api.sdk.k8s_dao.get_k8s_custom_object_api")
    def test_create_cluster_custom_object_ok(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.create_cluster_custom_object.return_value = {"ok": True}
        result, err = KubernetesDao.create_cluster_custom_object(
            group="g", version="v", crd_plural_name="p", yaml_objects={}
        )
        self.assertIsNone(err)
        self.assertEqual(result, {"ok": True})

    @patch("api.sdk.k8s_dao.get_k8s_custom_object_api")
    def test_create_cluster_custom_object_fail(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from kubernetes.utils import FailToCreateError

        mock_api.return_value.create_cluster_custom_object.side_effect = FailToCreateError(api_exceptions=["e"])
        result, err = KubernetesDao.create_cluster_custom_object(
            group="g", version="v", crd_plural_name="p", yaml_objects={}
        )
        self.assertIsNone(result)

    @patch("api.sdk.k8s_dao.get_k8s_custom_object_api")
    def test_create_namespaced_custom_object_ok(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.create_namespaced_custom_object.return_value = {"ok": True}
        result, err = KubernetesDao.create_namespaced_custom_object(
            group="g", version="v", namespace="ns", crd_plural_name="p", yaml_objects={}
        )
        self.assertIsNone(err)

    @patch("api.sdk.k8s_dao.get_k8s_custom_object_api")
    def test_create_namespaced_custom_object_fail(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from kubernetes.utils import FailToCreateError

        mock_api.return_value.create_namespaced_custom_object.side_effect = FailToCreateError(api_exceptions=["e"])
        result, err = KubernetesDao.create_namespaced_custom_object(
            group="g", version="v", namespace="ns", crd_plural_name="p", yaml_objects={}
        )
        self.assertIsNone(result)

    @patch("api.sdk.k8s_dao.get_k8s_custom_object_api")
    def test_list_namespaced_custom_object(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.list_namespaced_custom_object.return_value = {"items": [{"a": 1}]}
        result = KubernetesDao.list_namespaced_custom_object(
            group="g", version="v", namespace="ns", crd_plural_name="p"
        )
        self.assertEqual(result, [{"a": 1}])

    @patch("api.sdk.k8s_dao.get_k8s_custom_object_api")
    def test_get_namespaced_scoped_custom_object_status(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.get_namespaced_custom_object_status.return_value = {"status": "ok"}
        KubernetesDao.get_namespaced_scoped_custom_object_status(
            name="n", namespace="ns", group="g", version="v", crd_plural_name="p"
        )

    @patch("api.sdk.k8s_dao.get_k8s_custom_object_api")
    def test_get_cluster_scoped_custom_object_status(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.get_cluster_custom_object_status.return_value = {"status": "ok"}
        KubernetesDao.get_cluster_scoped_custom_object_status(name="n", group="g", version="v", crd_plural_name="p")

    @patch("api.sdk.k8s_dao.get_k8s_custom_object_api")
    def test_get_cluster_scoped_custom_object(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.get_cluster_custom_object.return_value = {"a": 1}
        KubernetesDao.get_cluster_scoped_custom_object(group="g", version="v", name="n", crd_plural_name="p")

    @patch("api.sdk.k8s_dao.get_k8s_custom_object_api")
    def test_get_namespaced_scoped_custom_object(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.get_namespaced_custom_object.return_value = {"a": 1}
        KubernetesDao.get_namespaced_scoped_custom_object(
            group="g", version="v", namespace="ns", name="n", crd_plural_name="p"
        )

    @patch("api.sdk.k8s_dao.get_k8s_custom_object_api")
    def test_delete_cluster_custom_object(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_api.return_value.delete_cluster_custom_object.return_value = {"ok": True}
        KubernetesDao.delete_cluster_custom_object(group="g", version="v", name="n", crd_plural_name="p")

    @patch("api.sdk.k8s_dao.get_k8s_scheduling_api")
    def test_get_priority_class_found(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        pc = Mock()
        pc.metadata.name = "high"
        mock_api.return_value.list_priority_class.return_value = Mock(items=[pc])
        result = KubernetesDao.get_priority_class(name="high")
        self.assertEqual(result.metadata.name, "high")

    @patch("api.sdk.k8s_dao.get_k8s_scheduling_api")
    def test_get_priority_class_not_found(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        pc = Mock()
        pc.metadata.name = "low"
        mock_api.return_value.list_priority_class.return_value = Mock(items=[pc])
        self.assertIsNone(KubernetesDao.get_priority_class(name="high"))

    @patch("api.sdk.k8s_dao.get_k8s_core_api")
    def test_secret_methods(self, mock_api):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        meta = Mock()
        meta.name = "s"
        mock_api.return_value.list_namespaced_secret.return_value = Mock(items=[Mock()])
        mock_api.return_value.read_namespaced_secret.return_value = Mock(metadata=meta)
        mock_api.return_value.create_namespaced_secret.return_value = Mock()
        mock_api.return_value.replace_namespaced_secret.return_value = Mock()
        mock_api.return_value.delete_namespaced_secret.return_value = Mock()

        self.assertEqual(len(KubernetesDao.list_secrets(namespace="ns")), 1)
        self.assertEqual(KubernetesDao.get_secret(name="s", namespace="ns").metadata.name, "s")
        KubernetesDao.create_secret(secret_body={}, namespace="ns")
        KubernetesDao.update_secret(name="s", namespace="ns", secret_body={})
        KubernetesDao.delete_secret(name="s", namespace="ns")


# ----------------------------------------------------------------------------
# rest_dao.py
# ----------------------------------------------------------------------------


class RestDaoTests(unittest.TestCase):
    def setUp(self):
        # Reset the singleton adapter so the lazy path is exercised
        from api.sdk import rest_dao as rd

        rd.requests_adapter = None
        self.rd = rd

    def test_get_adapter_caches(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        a1 = self.rd.get_adapter()
        a2 = self.rd.get_adapter()
        self.assertIs(a1, a2)

    def test_get_session_mounts_https(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        session = self.rd.get_session()
        try:
            self.assertIn("https://", session.adapters)
        finally:
            session.close()

    @patch("api.sdk.rest_dao.get_session")
    def test_is_bucket_usable_accessible_non_empty(self, mock_session):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.sdk.rest_dao import ObjectStorageParRestAPIDao

        mock_resp = Mock(status_code=200, text='{"objects": [{"name": "a"}]}')
        mock_session.return_value.get.return_value = mock_resp
        accessible, empty = ObjectStorageParRestAPIDao.is_bucket_usable(par_url="https://par")
        self.assertTrue(accessible)
        self.assertFalse(empty)

    @patch("api.sdk.rest_dao.get_session")
    def test_is_bucket_usable_accessible_empty(self, mock_session):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.sdk.rest_dao import ObjectStorageParRestAPIDao

        mock_resp = Mock(status_code=200, text='{"objects": []}')
        mock_session.return_value.get.return_value = mock_resp
        accessible, empty = ObjectStorageParRestAPIDao.is_bucket_usable(par_url="https://par")
        self.assertTrue(accessible)
        self.assertTrue(empty)

    @patch("api.sdk.rest_dao.get_session")
    def test_is_bucket_usable_inaccessible(self, mock_session):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.sdk.rest_dao import ObjectStorageParRestAPIDao

        mock_session.return_value.get.side_effect = RuntimeError("boom")
        accessible, empty = ObjectStorageParRestAPIDao.is_bucket_usable(par_url="https://par")
        self.assertFalse(accessible)
        self.assertIsNone(empty)

    @patch("api.sdk.rest_dao.get_session")
    def test_get_object_list_bad_status(self, mock_session):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.sdk.rest_dao import ObjectStorageParRestAPIDao

        mock_resp = Mock(status_code=500, text="err")
        mock_session.return_value.get.return_value = mock_resp
        with self.assertRaises(RuntimeError):
            ObjectStorageParRestAPIDao.get_object_list(par_url="https://par")

    @patch("api.sdk.rest_dao.JsonUtil.loads_if_json")
    @patch("api.sdk.rest_dao.get_session")
    def test_get_object_list_none_returns(self, mock_session, mock_loader):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.sdk.rest_dao import ObjectStorageParRestAPIDao

        mock_session.return_value.get.return_value = Mock(status_code=200, text="not-json")
        mock_loader.return_value = None
        result = ObjectStorageParRestAPIDao.get_object_list(par_url="https://par")
        self.assertIsNone(result)

    @patch("api.sdk.rest_dao.get_session")
    def test_download_object_to_dest_dir(self, mock_session):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.sdk.rest_dao import ObjectStorageParRestAPIDao

        # session.get when used as context manager
        ctx = MagicMock()
        ctx.__enter__.return_value.iter_content.return_value = [b"chunk1", b"chunk2"]
        ctx.__enter__.return_value.raise_for_status = Mock()
        mock_session.return_value.get.return_value = ctx
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            ObjectStorageParRestAPIDao.download_object_to_dest_dir(
                par_url="https://par/", object_name="foo.bin", dest_dir=tmp
            )

    @patch("api.sdk.rest_dao.ObjectStorageParRestAPIDao.download_object")
    @patch("api.sdk.rest_dao.ObjectStorageParRestAPIDao.get_object_list")
    @patch("api.sdk.rest_dao.get_session")
    def test_download_objects_to_dest_dir(self, mock_session, mock_list, mock_dl):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.sdk.rest_dao import ObjectStorageParRestAPIDao

        mock_list.return_value = [{"name": "a"}, {"name": "b"}]
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            ObjectStorageParRestAPIDao.download_objects_to_dest_dir(par_url="https://par/", dest_dir=tmp)
        self.assertEqual(mock_dl.call_count, 2)

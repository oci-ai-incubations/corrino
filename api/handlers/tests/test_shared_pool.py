# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
"""Unit tests for `api.handlers.shared_pool`.

Exercises every branch of the SharedNodePool commission, monitor, and
decommission handlers: bypass / mode / RDMA / instance-pool / shape-not-
supported short-circuits, ready vs. not-ready, no-capacity retry, and
OCINotFound on decommission.
"""

import logging
from unittest.mock import Mock, patch

from django.test import TestCase

from api.control_plane.digest import Digest
from api.exceptions import OCINotFoundError, ProvisioningNoHostCapacityError
from api.handlers.shared_pool import (
    SharedNodePoolDecommissionHandler,
    SharedNodePoolHandler,
    SharedNodePoolMonitoringHandler,
)
from api.models.deployment import Deployment

logger = logging.getLogger("test")


class SharedNodePoolHandlerTests(TestCase):
    def setUp(self):
        self.cmd = Mock(spec=Digest)

    def test_get_display_name(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(SharedNodePoolHandler.get_display_name(), "Shared Node Pool")

    def test_get_nominal_deployment_state(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(
            SharedNodePoolHandler.get_nominal_deployment_state(self.cmd),
            Deployment.States.DEPLOYING,
        )

    def test_handle_step_bypass_returns_true(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = True
        self.assertTrue(SharedNodePoolHandler.handle_step(self.cmd))

    def test_handle_step_not_shared_pool_mode(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.cmd.is_shared_pool_mode.return_value = False
        self.assertTrue(SharedNodePoolHandler.handle_step(self.cmd))

    def test_handle_step_rdma_enabled_short_circuits(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = True
        self.assertTrue(SharedNodePoolHandler.handle_step(self.cmd))

    def test_handle_step_instance_pool_short_circuits(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = False
        self.cmd.is_using_instance_pool.return_value = True
        self.assertTrue(SharedNodePoolHandler.handle_step(self.cmd))

    def test_handle_step_no_oke_support_shape(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = False
        self.cmd.is_using_instance_pool.return_value = False
        self.cmd.get_recipe_shape.return_value = "BM.GPU.B200.8"  # in NO_OKE_SUPPORT_SHAPES
        self.assertTrue(SharedNodePoolHandler.handle_step(self.cmd))

    @patch("api.handlers.shared_pool.AvailabilityDomainCoordinator.mark_nominated_availability_domain_as_successful")
    @patch("api.handlers.shared_pool.ClusterInterface.is_node_pool_ready", return_value=True)
    @patch("api.handlers.shared_pool.ClusterInterface.create_shared_node_pool_if_needed")
    def test_handle_step_ready(self, mock_create, mock_ready, mock_mark):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = False
        self.cmd.is_using_instance_pool.return_value = False
        self.cmd.get_recipe_shape.return_value = "BM.GPU.H100.8"

        self.assertTrue(SharedNodePoolHandler.handle_step(self.cmd))
        mock_create.assert_called_once()
        mock_mark.assert_called_once()

    @patch("api.handlers.shared_pool.ClusterInterface.is_node_pool_ready", return_value=False)
    @patch("api.handlers.shared_pool.ClusterInterface.create_shared_node_pool_if_needed")
    def test_handle_step_not_ready_returns_false(self, mock_create, mock_ready):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = False
        self.cmd.is_using_instance_pool.return_value = False
        self.cmd.get_recipe_shape.return_value = "BM.GPU.H100.8"
        self.assertFalse(SharedNodePoolHandler.handle_step(self.cmd))

    @patch("api.handlers.shared_pool.ClusterInterface.archive_node_pool_create_request_id")
    @patch(
        "api.handlers.shared_pool.AvailabilityDomainCoordinator.get_nominated_availability_domain", return_value="AD-1"
    )
    @patch(
        "api.handlers.shared_pool.AvailabilityDomainCoordinator.has_untried_availability_domains_nominations",
        return_value=True,
    )
    def test_handle_no_host_capacity_retries(self, mock_has, mock_get, mock_archive):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        exc = ProvisioningNoHostCapacityError("no capacity")
        result = SharedNodePoolHandler.handle_no_host_capacity(self.cmd, exc)
        self.assertTrue(result)
        mock_archive.assert_called_once()

    @patch(
        "api.handlers.shared_pool.AvailabilityDomainCoordinator.has_untried_availability_domains_nominations",
        return_value=False,
    )
    def test_handle_no_host_capacity_reraises_when_exhausted(self, mock_has):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        exc = ProvisioningNoHostCapacityError("no capacity")
        with self.assertRaises(ProvisioningNoHostCapacityError):
            SharedNodePoolHandler.handle_no_host_capacity(self.cmd, exc)


class SharedNodePoolMonitoringHandlerTests(TestCase):
    def setUp(self):
        self.cmd = Mock(spec=Digest)

    def test_get_display_name(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(SharedNodePoolMonitoringHandler.get_display_name(), "Shared Node Pool Monitoring")

    def test_get_nominal_deployment_state(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(
            SharedNodePoolMonitoringHandler.get_nominal_deployment_state(self.cmd),
            Deployment.States.MONITORING,
        )

    def test_handle_step_skips_when_not_shared_pool(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = False
        self.assertTrue(SharedNodePoolMonitoringHandler.handle_step(self.cmd))

    def test_handle_step_skips_when_rdma(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = True
        self.assertTrue(SharedNodePoolMonitoringHandler.handle_step(self.cmd))

    def test_handle_step_polls_when_active(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = False
        self.assertFalse(SharedNodePoolMonitoringHandler.handle_step(self.cmd))


class SharedNodePoolDecommissionHandlerTests(TestCase):
    def setUp(self):
        self.cmd = Mock(spec=Digest)

    def test_get_display_name(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(SharedNodePoolDecommissionHandler.get_display_name(), "Shared Node Pool Decommission")

    def test_get_nominal_deployment_state(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(
            SharedNodePoolDecommissionHandler.get_nominal_deployment_state(self.cmd),
            Deployment.States.UNDEPLOYING,
        )

    def test_handle_step_skips_when_not_shared_pool(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = False
        self.assertTrue(SharedNodePoolDecommissionHandler.handle_step(self.cmd))

    def test_handle_step_skips_when_rdma(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = True
        self.assertTrue(SharedNodePoolDecommissionHandler.handle_step(self.cmd))

    def test_handle_step_skips_when_no_oke_support(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = False
        self.cmd.get_recipe_shape.return_value = "BM.GPU.B200.8"
        self.assertTrue(SharedNodePoolDecommissionHandler.handle_step(self.cmd))

    def test_handle_step_bypass(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = False
        self.cmd.get_recipe_shape.return_value = "BM.GPU.H100.8"
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = True
        self.assertTrue(SharedNodePoolDecommissionHandler.handle_step(self.cmd))
        # archived properties always cleaned up on success
        self.assertEqual(self.cmd.archive_property.call_count, 3)

    @patch("api.handlers.shared_pool.ClusterInterface.is_node_pool_deleted", return_value=True)
    @patch("api.handlers.shared_pool.ClusterInterface.delete_node_pool_if_needed")
    def test_handle_step_deletes_and_archives(self, mock_delete, mock_is_deleted):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = False
        self.cmd.get_recipe_shape.return_value = "BM.GPU.H100.8"
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.assertTrue(SharedNodePoolDecommissionHandler.handle_step(self.cmd))
        mock_delete.assert_called_once()
        self.assertEqual(self.cmd.archive_property.call_count, 3)

    @patch("api.handlers.shared_pool.ClusterInterface.is_node_pool_deleted", return_value=False)
    @patch("api.handlers.shared_pool.ClusterInterface.delete_node_pool_if_needed")
    def test_handle_step_pool_not_yet_deleted(self, mock_delete, mock_is_deleted):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = False
        self.cmd.get_recipe_shape.return_value = "BM.GPU.H100.8"
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.assertFalse(SharedNodePoolDecommissionHandler.handle_step(self.cmd))
        self.cmd.archive_property.assert_not_called()

    @patch("api.handlers.shared_pool.ClusterInterface.delete_node_pool_if_needed", side_effect=OCINotFoundError("nope"))
    def test_handle_step_handles_oci_not_found(self, mock_delete):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = False
        self.cmd.get_recipe_shape.return_value = "BM.GPU.H100.8"
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        # OCINotFound is treated as success and properties are archived
        self.assertTrue(SharedNodePoolDecommissionHandler.handle_step(self.cmd))
        self.assertEqual(self.cmd.archive_property.call_count, 3)

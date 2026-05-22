# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
"""Unit tests for `api.handlers.cluster_network`.

Exercises every branch of the ClusterNetwork commission, monitor, and
decommission handlers: bypass / mode / RDMA short-circuits, ready vs.
not-ready, bypass-decommission, normal-decommission, and OCINotFound on
delete.
"""

import logging
from unittest.mock import Mock, patch

from django.test import TestCase

from api.control_plane.digest import Digest
from api.exceptions import OCINotFoundError
from api.handlers.cluster_network import (
    ClusterNetworkCommissionHandler,
    ClusterNetworkDecommissionHandler,
    ClusterNetworkMonitoringHandler,
)
from api.models.deployment import Deployment

logger = logging.getLogger("test")


class ClusterNetworkCommissionHandlerTests(TestCase):
    def setUp(self):
        self.cmd = Mock(spec=Digest)

    def test_get_display_name(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(ClusterNetworkCommissionHandler.get_display_name(), "Shared Node Pool Cluster Network")

    def test_get_nominal_deployment_state(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(
            ClusterNetworkCommissionHandler.get_nominal_deployment_state(self.cmd),
            Deployment.States.DEPLOYING,
        )

    def test_handle_step_bypass(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = True
        self.assertTrue(ClusterNetworkCommissionHandler.handle_step(self.cmd))

    def test_handle_step_not_shared_pool(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.cmd.is_shared_pool_mode.return_value = False
        self.assertTrue(ClusterNetworkCommissionHandler.handle_step(self.cmd))

    def test_handle_step_not_rdma(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = False
        self.assertTrue(ClusterNetworkCommissionHandler.handle_step(self.cmd))

    @patch("api.handlers.cluster_network.ClusterNetwork.is_cluster_network_ready", return_value=True)
    @patch("api.handlers.cluster_network.ClusterNetwork.create_cluster_network_if_needed")
    def test_handle_step_ready(self, mock_create, mock_ready):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = True
        self.assertTrue(ClusterNetworkCommissionHandler.handle_step(self.cmd))
        mock_create.assert_called_once()
        self.cmd.add_log.assert_called()

    @patch("api.handlers.cluster_network.ClusterNetwork.is_cluster_network_ready", return_value=False)
    @patch("api.handlers.cluster_network.ClusterNetwork.create_cluster_network_if_needed")
    def test_handle_step_not_ready(self, mock_create, mock_ready):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = True
        self.assertFalse(ClusterNetworkCommissionHandler.handle_step(self.cmd))
        mock_create.assert_called_once()


class ClusterNetworkMonitoringHandlerTests(TestCase):
    def setUp(self):
        self.cmd = Mock(spec=Digest)

    def test_get_display_name(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(ClusterNetworkMonitoringHandler.get_display_name(), "Cluster Network Monitoring")

    def test_get_nominal_deployment_state(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(
            ClusterNetworkMonitoringHandler.get_nominal_deployment_state(self.cmd),
            Deployment.States.MONITORING,
        )

    def test_handle_step_skips_when_not_shared_pool(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = False
        self.assertTrue(ClusterNetworkMonitoringHandler.handle_step(self.cmd))

    def test_handle_step_skips_when_not_rdma(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = False
        self.assertTrue(ClusterNetworkMonitoringHandler.handle_step(self.cmd))

    def test_handle_step_polls_when_active(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = True
        self.assertFalse(ClusterNetworkMonitoringHandler.handle_step(self.cmd))


class ClusterNetworkDecommissionHandlerTests(TestCase):
    def setUp(self):
        self.cmd = Mock(spec=Digest)

    def test_get_display_name(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(ClusterNetworkDecommissionHandler.get_display_name(), "Cluster Network Decommission")

    def test_get_nominal_deployment_state(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(
            ClusterNetworkDecommissionHandler.get_nominal_deployment_state(self.cmd),
            Deployment.States.UNDEPLOYING,
        )

    def test_handle_step_skips_when_not_shared_pool(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = False
        self.assertTrue(ClusterNetworkDecommissionHandler.handle_step(self.cmd))

    def test_handle_step_skips_when_not_rdma(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = False
        self.assertTrue(ClusterNetworkDecommissionHandler.handle_step(self.cmd))

    @patch("api.handlers.cluster_network.InstanceResources.delete_instance_configuration_if_needed")
    def test_handle_step_bypass(self, mock_delete_ic):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = True
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = True
        self.assertTrue(ClusterNetworkDecommissionHandler.handle_step(self.cmd))
        mock_delete_ic.assert_called_once()
        # archives both
        self.assertEqual(self.cmd.archive_property.call_count, 2)

    @patch("api.handlers.cluster_network.InstanceResources.delete_instance_configuration_if_needed")
    @patch("api.handlers.cluster_network.ClusterNetwork.is_cluster_network_deleted", return_value=True)
    @patch("api.handlers.cluster_network.ClusterNetwork.delete_cluster_network_if_needed")
    def test_handle_step_deletes_and_archives(self, mock_delete, mock_is_deleted, mock_delete_ic):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = True
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.assertTrue(ClusterNetworkDecommissionHandler.handle_step(self.cmd))
        mock_delete.assert_called_once()
        mock_delete_ic.assert_called_once()
        self.assertEqual(self.cmd.archive_property.call_count, 2)

    @patch("api.handlers.cluster_network.ClusterNetwork.is_cluster_network_deleted", return_value=False)
    @patch("api.handlers.cluster_network.ClusterNetwork.delete_cluster_network_if_needed")
    def test_handle_step_network_not_yet_deleted(self, mock_delete, mock_is_deleted):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = True
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.assertFalse(ClusterNetworkDecommissionHandler.handle_step(self.cmd))
        self.cmd.archive_property.assert_not_called()

    @patch("api.handlers.cluster_network.InstanceResources.delete_instance_configuration_if_needed")
    @patch(
        "api.handlers.cluster_network.ClusterNetwork.delete_cluster_network_if_needed",
        side_effect=OCINotFoundError("gone"),
    )
    def test_handle_step_oci_not_found_is_success(self, mock_delete, mock_delete_ic):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = True
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.assertTrue(ClusterNetworkDecommissionHandler.handle_step(self.cmd))
        mock_delete_ic.assert_called_once()
        self.assertEqual(self.cmd.archive_property.call_count, 2)

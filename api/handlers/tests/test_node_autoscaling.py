# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
"""Unit tests for `api.handlers.node_autoscaling`.

Exercises the autoscaling-disabled skip, basic-cluster raise, shared-pool
short-circuit, ready/not-ready completion paths for both commission and
decommission handlers.
"""

import logging
from unittest.mock import Mock, patch

from django.test import TestCase

from api.control_plane.digest import Digest
from api.exceptions import RequiresEnhancedClusterError
from api.handlers.node_autoscaling import (
    NodePoolAutoScalingCommissionHandler,
    NodePoolAutoScalingDecommissionHandler,
)
from api.models.deployment import Deployment

logger = logging.getLogger("test")


class NodePoolAutoScalingCommissionHandlerTests(TestCase):
    def setUp(self):
        self.cmd = Mock(spec=Digest)

    def test_get_display_name(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(NodePoolAutoScalingCommissionHandler.get_display_name(), "Cluster Autoscaler Addon")

    def test_get_nominal_deployment_state(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(
            NodePoolAutoScalingCommissionHandler.get_nominal_deployment_state(self.cmd),
            Deployment.States.DEPLOYING,
        )

    def test_handle_step_skipped_when_autoscaling_disabled(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_node_autoscaling_enabled.return_value = False
        self.assertTrue(NodePoolAutoScalingCommissionHandler.handle_step(self.cmd))

    @patch("api.handlers.node_autoscaling.ClusterAutoscalerAddon.is_enhanced_cluster", return_value=False)
    def test_handle_step_raises_when_basic_cluster(self, mock_enhanced):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_node_autoscaling_enabled.return_value = True
        with self.assertRaises(RequiresEnhancedClusterError):
            NodePoolAutoScalingCommissionHandler.handle_step(self.cmd)

    @patch("api.handlers.node_autoscaling.ClusterAutoscalerAddon.is_enhanced_cluster", return_value=True)
    def test_handle_step_skipped_using_shared_pool_recipe(self, mock_enhanced):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_node_autoscaling_enabled.return_value = True
        self.cmd.is_shared_pool_mode.return_value = False
        self.cmd.is_recipe_using_shared_node_pool.return_value = True
        self.assertTrue(NodePoolAutoScalingCommissionHandler.handle_step(self.cmd))

    @patch("api.handlers.node_autoscaling.ClusterAutoscalerAddon.is_autoscaler_addon_complete", return_value=True)
    @patch("api.handlers.node_autoscaling.ClusterAutoscalerAddon.install_cluster_autoscaler_addon")
    @patch("api.handlers.node_autoscaling.ClusterAutoscalerAddon.is_enhanced_cluster", return_value=True)
    def test_handle_step_ready(self, mock_enhanced, mock_install, mock_complete):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_node_autoscaling_enabled.return_value = True
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_recipe_using_shared_node_pool.return_value = False
        self.assertTrue(NodePoolAutoScalingCommissionHandler.handle_step(self.cmd))
        mock_install.assert_called_once()
        self.cmd.archive_property.assert_called_once()

    @patch("api.handlers.node_autoscaling.ClusterAutoscalerAddon.is_autoscaler_addon_complete", return_value=False)
    @patch("api.handlers.node_autoscaling.ClusterAutoscalerAddon.install_cluster_autoscaler_addon")
    @patch("api.handlers.node_autoscaling.ClusterAutoscalerAddon.is_enhanced_cluster", return_value=True)
    def test_handle_step_not_ready(self, mock_enhanced, mock_install, mock_complete):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_node_autoscaling_enabled.return_value = True
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_recipe_using_shared_node_pool.return_value = False
        self.assertFalse(NodePoolAutoScalingCommissionHandler.handle_step(self.cmd))
        mock_install.assert_called_once()


class NodePoolAutoScalingDecommissionHandlerTests(TestCase):
    def setUp(self):
        self.cmd = Mock(spec=Digest)

    def test_get_display_name(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(NodePoolAutoScalingDecommissionHandler.get_display_name(), "Cluster Autoscaler Addon")

    def test_get_nominal_deployment_state(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(
            NodePoolAutoScalingDecommissionHandler.get_nominal_deployment_state(self.cmd),
            Deployment.States.UNDEPLOYING,
        )

    def test_handle_step_skipped_when_autoscaling_disabled(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_node_autoscaling_enabled.return_value = False
        self.assertTrue(NodePoolAutoScalingDecommissionHandler.handle_step(self.cmd))

    def test_handle_step_skipped_when_using_shared_pool(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_node_autoscaling_enabled.return_value = True
        self.cmd.is_shared_pool_mode.return_value = False
        self.cmd.is_recipe_using_shared_node_pool.return_value = True
        self.assertTrue(NodePoolAutoScalingDecommissionHandler.handle_step(self.cmd))

    @patch("api.handlers.node_autoscaling.ClusterAutoscalerAddon.is_autoscaler_addon_complete", return_value=True)
    @patch("api.handlers.node_autoscaling.ClusterAutoscalerAddon.install_cluster_autoscaler_addon")
    def test_handle_step_ready(self, mock_install, mock_complete):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_node_autoscaling_enabled.return_value = True
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_recipe_using_shared_node_pool.return_value = False
        self.assertTrue(NodePoolAutoScalingDecommissionHandler.handle_step(self.cmd))
        mock_install.assert_called_once()
        self.cmd.archive_property.assert_called_once()

    @patch("api.handlers.node_autoscaling.ClusterAutoscalerAddon.is_autoscaler_addon_complete", return_value=False)
    @patch("api.handlers.node_autoscaling.ClusterAutoscalerAddon.install_cluster_autoscaler_addon")
    def test_handle_step_not_ready(self, mock_install, mock_complete):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_node_autoscaling_enabled.return_value = True
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_recipe_using_shared_node_pool.return_value = False
        self.assertFalse(NodePoolAutoScalingDecommissionHandler.handle_step(self.cmd))
        mock_install.assert_called_once()
        self.cmd.archive_property.assert_not_called()

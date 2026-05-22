# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
"""Unit tests for `api.handlers.instance_pool`.

Covers commission / monitor / decommission handlers, including short-
circuit branches (bypass / mode / RDMA / not-instance-pool), the success
and not-ready paths, and the OCINotFound branch on decommission.
"""

import logging
from unittest.mock import Mock, patch

from django.test import TestCase

from api.control_plane.digest import Digest
from api.exceptions import OCINotFoundError
from api.handlers.instance_pool import (
    InstancePoolCommissionHandler,
    InstancePoolDecommissionHandler,
    InstancePoolMonitoringHandler,
)
from api.models.deployment import Deployment

logger = logging.getLogger("test")


class InstancePoolCommissionHandlerTests(TestCase):
    def setUp(self):
        self.cmd = Mock(spec=Digest)

    def test_get_display_name(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(InstancePoolCommissionHandler.get_display_name(), "Instance Pool")

    def test_get_nominal_deployment_state(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(
            InstancePoolCommissionHandler.get_nominal_deployment_state(self.cmd),
            Deployment.States.DEPLOYING,
        )

    def test_handle_step_bypass(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = True
        self.assertTrue(InstancePoolCommissionHandler.handle_step(self.cmd))

    def test_handle_step_not_shared_pool_mode(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.cmd.is_shared_pool_mode.return_value = False
        self.assertTrue(InstancePoolCommissionHandler.handle_step(self.cmd))

    def test_handle_step_rdma_enabled(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = True
        self.assertTrue(InstancePoolCommissionHandler.handle_step(self.cmd))

    def test_handle_step_not_using_instance_pool(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = False
        self.cmd.is_using_instance_pool.return_value = False
        self.assertTrue(InstancePoolCommissionHandler.handle_step(self.cmd))

    @patch("api.handlers.instance_pool.InstancePools.is_instance_pool_ready", return_value=True)
    @patch("api.handlers.instance_pool.InstancePools.create_instance_pool_if_needed")
    def test_handle_step_ready(self, mock_create, mock_ready):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = False
        self.cmd.is_using_instance_pool.return_value = True
        self.assertTrue(InstancePoolCommissionHandler.handle_step(self.cmd))
        mock_create.assert_called_once()

    @patch("api.handlers.instance_pool.InstancePools.is_instance_pool_ready", return_value=False)
    @patch("api.handlers.instance_pool.InstancePools.create_instance_pool_if_needed")
    def test_handle_step_not_ready(self, mock_create, mock_ready):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = False
        self.cmd.is_using_instance_pool.return_value = True
        self.assertFalse(InstancePoolCommissionHandler.handle_step(self.cmd))


class InstancePoolMonitoringHandlerTests(TestCase):
    def setUp(self):
        self.cmd = Mock(spec=Digest)

    def test_get_display_name(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(InstancePoolMonitoringHandler.get_display_name(), "Instance Pool Monitoring")

    def test_get_nominal_deployment_state(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(
            InstancePoolMonitoringHandler.get_nominal_deployment_state(self.cmd),
            Deployment.States.MONITORING,
        )

    def test_handle_step_not_shared_pool_mode(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = False
        self.assertTrue(InstancePoolMonitoringHandler.handle_step(self.cmd))

    def test_handle_step_rdma(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = True
        self.assertTrue(InstancePoolMonitoringHandler.handle_step(self.cmd))

    def test_handle_step_not_instance_pool(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = False
        self.cmd.is_using_instance_pool.return_value = False
        self.assertTrue(InstancePoolMonitoringHandler.handle_step(self.cmd))

    def test_handle_step_active_returns_false(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_rdma_enabled.return_value = False
        self.cmd.is_using_instance_pool.return_value = True
        self.assertFalse(InstancePoolMonitoringHandler.handle_step(self.cmd))


class InstancePoolDecommissionHandlerTests(TestCase):
    def setUp(self):
        self.cmd = Mock(spec=Digest)

    def test_get_display_name(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(InstancePoolDecommissionHandler.get_display_name(), "Instance Pool Decommission")

    def test_get_nominal_deployment_state(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(
            InstancePoolDecommissionHandler.get_nominal_deployment_state(self.cmd),
            Deployment.States.UNDEPLOYING,
        )

    def test_handle_step_not_shared_pool(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = False
        self.assertTrue(InstancePoolDecommissionHandler.handle_step(self.cmd))

    def test_handle_step_not_using_instance_pool(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_using_instance_pool.return_value = False
        self.assertTrue(InstancePoolDecommissionHandler.handle_step(self.cmd))

    def test_handle_step_rdma(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_using_instance_pool.return_value = True
        self.cmd.is_rdma_enabled.return_value = True
        self.assertTrue(InstancePoolDecommissionHandler.handle_step(self.cmd))

    @patch("api.handlers.instance_pool.InstanceResources.delete_instance_configuration_if_needed")
    def test_handle_step_bypass(self, mock_del_cfg):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_using_instance_pool.return_value = True
        self.cmd.is_rdma_enabled.return_value = False
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = True
        self.assertTrue(InstancePoolDecommissionHandler.handle_step(self.cmd))
        mock_del_cfg.assert_called_once()
        self.assertEqual(self.cmd.archive_property.call_count, 2)

    @patch("api.handlers.instance_pool.InstanceResources.delete_instance_configuration_if_needed")
    @patch("api.handlers.instance_pool.InstancePools.is_instance_pool_deleted", return_value=True)
    @patch("api.handlers.instance_pool.InstancePools.delete_instance_pool_if_needed")
    def test_handle_step_delete_path_success(self, mock_del, mock_is_del, mock_del_cfg):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_using_instance_pool.return_value = True
        self.cmd.is_rdma_enabled.return_value = False
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.assertTrue(InstancePoolDecommissionHandler.handle_step(self.cmd))
        mock_del.assert_called_once()
        mock_del_cfg.assert_called_once()

    @patch("api.handlers.instance_pool.InstancePools.is_instance_pool_deleted", return_value=False)
    @patch("api.handlers.instance_pool.InstancePools.delete_instance_pool_if_needed")
    def test_handle_step_pool_not_yet_deleted(self, mock_del, mock_is_del):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_using_instance_pool.return_value = True
        self.cmd.is_rdma_enabled.return_value = False
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.assertFalse(InstancePoolDecommissionHandler.handle_step(self.cmd))
        self.cmd.archive_property.assert_not_called()

    @patch("api.handlers.instance_pool.InstanceResources.delete_instance_configuration_if_needed")
    @patch(
        "api.handlers.instance_pool.InstancePools.delete_instance_pool_if_needed",
        side_effect=OCINotFoundError("nope"),
    )
    def test_handle_step_oci_not_found(self, mock_del, mock_del_cfg):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_shared_pool_mode.return_value = True
        self.cmd.is_using_instance_pool.return_value = True
        self.cmd.is_rdma_enabled.return_value = False
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.assertTrue(InstancePoolDecommissionHandler.handle_step(self.cmd))
        mock_del_cfg.assert_called_once()
        self.assertEqual(self.cmd.archive_property.call_count, 2)

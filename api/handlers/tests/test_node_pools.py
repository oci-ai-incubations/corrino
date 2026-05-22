# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
"""Unit tests for `api.handlers.node_pools`.

Covers commission and decommission for dedicated node pools, including
all short-circuit guards, the ready/not-ready path, no-host-capacity
retry, exhaustion re-raise, and OCINotFound on decommission.
"""

import logging
from unittest.mock import Mock, patch

from django.test import TestCase

from api.control_plane.digest import Digest
from api.exceptions import OCINotFoundError, ProvisioningNoHostCapacityError
from api.handlers.node_pools import NodePoolDecommissionHandler, NodePoolHandler
from api.models.deployment import Deployment

logger = logging.getLogger("test")


class NodePoolHandlerTests(TestCase):
    def setUp(self):
        self.cmd = Mock(spec=Digest)

    def test_get_display_name(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(NodePoolHandler.get_display_name(), "Node Pool")

    def test_get_nominal_deployment_state(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(
            NodePoolHandler.get_nominal_deployment_state(self.cmd),
            Deployment.States.DEPLOYING,
        )

    def test_handle_step_bypass(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = True
        self.assertTrue(NodePoolHandler.handle_step(self.cmd))

    def test_handle_step_not_using_dedicated_pool(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.cmd.is_recipe_using_dedicated_node_pool.return_value = False
        self.assertTrue(NodePoolHandler.handle_step(self.cmd))

    @patch("api.handlers.node_pools.AvailabilityDomainCoordinator.mark_nominated_availability_domain_as_successful")
    @patch("api.handlers.node_pools.ClusterInterface.is_node_pool_ready", return_value=True)
    @patch("api.handlers.node_pools.ClusterInterface.create_dedicated_node_pool_if_needed")
    def test_handle_step_ready(self, mock_create, mock_ready, mock_mark):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.cmd.is_recipe_using_dedicated_node_pool.return_value = True
        self.assertTrue(NodePoolHandler.handle_step(self.cmd))
        mock_create.assert_called_once()
        mock_mark.assert_called_once()

    @patch("api.handlers.node_pools.ClusterInterface.is_node_pool_ready", return_value=False)
    @patch("api.handlers.node_pools.ClusterInterface.create_dedicated_node_pool_if_needed")
    def test_handle_step_not_ready_returns_false(self, mock_create, mock_ready):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.cmd.is_recipe_using_dedicated_node_pool.return_value = True
        self.assertFalse(NodePoolHandler.handle_step(self.cmd))

    @patch("api.handlers.node_pools.ClusterInterface.archive_node_pool_create_request_id")
    @patch(
        "api.handlers.node_pools.AvailabilityDomainCoordinator.get_nominated_availability_domain", return_value="AD1"
    )
    @patch(
        "api.handlers.node_pools.AvailabilityDomainCoordinator.has_untried_availability_domains_nominations",
        return_value=True,
    )
    def test_handle_no_host_capacity_retries(self, mock_has, mock_get, mock_archive):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        exc = ProvisioningNoHostCapacityError("no cap")
        self.assertTrue(NodePoolHandler.handle_no_host_capacity(self.cmd, exc))
        mock_archive.assert_called_once()

    @patch(
        "api.handlers.node_pools.AvailabilityDomainCoordinator.has_untried_availability_domains_nominations",
        return_value=False,
    )
    def test_handle_no_host_capacity_exhausts_reraises(self, mock_has):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        exc = ProvisioningNoHostCapacityError("no cap")
        with self.assertRaises(ProvisioningNoHostCapacityError):
            NodePoolHandler.handle_no_host_capacity(self.cmd, exc)


class NodePoolDecommissionHandlerTests(TestCase):
    def setUp(self):
        self.cmd = Mock(spec=Digest)

    def test_get_display_name(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(NodePoolDecommissionHandler.get_display_name(), "node pool decommission")

    def test_get_nominal_deployment_state(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(
            NodePoolDecommissionHandler.get_nominal_deployment_state(self.cmd),
            Deployment.States.UNDEPLOYING,
        )

    def test_handle_step_skips_when_not_dedicated(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_recipe_using_dedicated_node_pool.return_value = False
        self.assertTrue(NodePoolDecommissionHandler.handle_step(self.cmd))

    def test_handle_step_bypass_archives(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_recipe_using_dedicated_node_pool.return_value = True
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = True
        self.assertTrue(NodePoolDecommissionHandler.handle_step(self.cmd))
        # 3 archive calls: node_pool_id, node_pool_create_request_id, node_pool_delete_request_id
        self.assertEqual(self.cmd.archive_property.call_count, 3)

    @patch("api.handlers.node_pools.ClusterInterface.is_node_pool_deleted", return_value=True)
    @patch("api.handlers.node_pools.ClusterInterface.delete_node_pool_if_needed")
    def test_handle_step_delete_path(self, mock_del, mock_is_del):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_recipe_using_dedicated_node_pool.return_value = True
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.assertTrue(NodePoolDecommissionHandler.handle_step(self.cmd))
        mock_del.assert_called_once()
        self.assertEqual(self.cmd.archive_property.call_count, 3)

    @patch("api.handlers.node_pools.ClusterInterface.is_node_pool_deleted", return_value=False)
    @patch("api.handlers.node_pools.ClusterInterface.delete_node_pool_if_needed")
    def test_handle_step_not_yet_deleted(self, mock_del, mock_is_del):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_recipe_using_dedicated_node_pool.return_value = True
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.assertFalse(NodePoolDecommissionHandler.handle_step(self.cmd))
        self.cmd.archive_property.assert_not_called()

    @patch("api.handlers.node_pools.ClusterInterface.delete_node_pool_if_needed", side_effect=OCINotFoundError("nope"))
    def test_handle_step_oci_not_found(self, mock_del):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.is_recipe_using_dedicated_node_pool.return_value = True
        self.cmd.is_recipe_bypassing_node_pool_provisioning.return_value = False
        self.assertTrue(NodePoolDecommissionHandler.handle_step(self.cmd))
        self.assertEqual(self.cmd.archive_property.call_count, 3)

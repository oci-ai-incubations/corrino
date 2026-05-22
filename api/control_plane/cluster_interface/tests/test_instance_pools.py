# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
"""Unit tests for `api.control_plane.cluster_interface.instance_pools`."""

import logging
import unittest
from unittest.mock import Mock, patch

from api.control_plane.cluster_interface.instance_pools import InstancePools
from api.control_plane.digest import Digest
from api.exceptions import ControlPlaneError, DecommissioningError, OCINotFoundError

logger = logging.getLogger("test")


class InstancePoolsConfigureAgentTests(unittest.TestCase):
    def test_configure_instance_agent_returns_plugins(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cfg = InstancePools.configure_instance_agent()
        self.assertIsNotNone(cfg)
        self.assertTrue(hasattr(cfg, "plugins_config"))


class InstancePoolsCreateTests(unittest.TestCase):
    def setUp(self):
        self.cmd = Mock(spec=Digest)
        self.cmd.get_uuid.return_value = "uuid-1"
        self.cmd.get_node_pool_name.return_value = "pool1"
        self.cmd.get_shared_node_pool_size.return_value = 2
        self.cmd.get_recipe_shape.return_value = "BM.GPU4.8"
        self.cmd.get_shared_node_pool_boot_volume_size_in_gbs.return_value = 100
        self.cmd.get_node_image_ocid.return_value = "img1"
        self.cmd.get_recipe_availability_domain.return_value = "AD-1"
        self.cmd.get_clean_recipe_ssh_key.return_value = "ssh-rsa AAAA"
        self.cmd.is_recipe_nvaie_enabled.return_value = False
        self.cmd.get_data.side_effect = lambda key, required=False: {"compartment_id": "c1"}.get(key)

    def test_create_short_circuits_when_id_present(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_data.side_effect = lambda key, required=False: {"instance_pool_id": "ip1"}.get(key)
        InstancePools.create_instance_pool_if_needed(self.cmd)
        self.cmd.add_data.assert_not_called()

    def test_create_raises_without_image(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_node_image_ocid.return_value = None
        with self.assertRaises(ControlPlaneError):
            InstancePools.create_instance_pool_if_needed(self.cmd)

    def test_create_raises_without_ad(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_recipe_availability_domain.return_value = None
        with self.assertRaises(ControlPlaneError):
            InstancePools.create_instance_pool_if_needed(self.cmd)

    @patch("api.control_plane.cluster_interface.instance_pools.OciComputeManagementDao.create_instance_pool")
    @patch("api.control_plane.cluster_interface.instance_pools.InstanceResources.build_userdata")
    def test_create_happy_path(self, mock_userdata, mock_create):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_userdata.return_value = "b64"
        mock_create.return_value = (Mock(id="ip1"), "ic1")
        InstancePools.create_instance_pool_if_needed(self.cmd)
        calls = {c.args[0]: c.args[1] for c in self.cmd.add_data.call_args_list}
        self.assertEqual(calls.get("instance_pool_id"), "ip1")
        self.assertEqual(calls.get("instance_config_id"), "ic1")


class InstancePoolsListInstancesTests(unittest.TestCase):
    def setUp(self):
        self.cmd = Mock(spec=Digest)

    def test_list_instances_noop_when_no_id(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_data.return_value = None
        InstancePools.list_instances_in_pool(self.cmd)

    @patch("api.control_plane.cluster_interface.instance_pools.OciComputeManagementDao.list_instances_in_pool")
    def test_list_instances_calls_dao(self, mock_list):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_data.return_value = "ip1"
        self.cmd.get_recipe_compartment_id.return_value = "c1"
        mock_list.return_value = [Mock()]
        InstancePools.list_instances_in_pool(self.cmd)
        mock_list.assert_called_once()


class InstancePoolsReadyTests(unittest.TestCase):
    def setUp(self):
        self.cmd = Mock(spec=Digest)
        self.cmd.get_uuid.return_value = "uuid-1"

    def test_returns_false_when_no_id(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_data.return_value = None
        self.assertFalse(InstancePools.is_instance_pool_ready(self.cmd))

    @patch("api.control_plane.cluster_interface.instance_pools.OciComputeManagementDao.get_instance_pool")
    def test_returns_true_when_running(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_data.return_value = "ip1"
        mock_get.return_value = Mock(lifecycle_state="RUNNING")
        self.assertTrue(InstancePools.is_instance_pool_ready(self.cmd))

    @patch("api.control_plane.cluster_interface.instance_pools.OciComputeManagementDao.get_instance_pool")
    def test_raises_when_terminated(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_data.return_value = "ip1"
        mock_get.return_value = Mock(lifecycle_state="TERMINATING")
        with self.assertRaises(ControlPlaneError):
            InstancePools.is_instance_pool_ready(self.cmd)

    @patch("api.control_plane.cluster_interface.instance_pools.OciComputeManagementDao.get_instance_pool")
    def test_returns_false_when_provisioning(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_data.return_value = "ip1"
        mock_get.return_value = Mock(lifecycle_state="PROVISIONING")
        self.assertFalse(InstancePools.is_instance_pool_ready(self.cmd))


class InstancePoolsDeleteTests(unittest.TestCase):
    def setUp(self):
        self.cmd = Mock(spec=Digest)
        self.cmd.get_uuid.return_value = "uuid-1"
        self.cmd.get_canonical_name.return_value = "name-1"

    @patch("api.control_plane.cluster_interface.instance_pools.OciComputeManagementDao.delete_instance_pool")
    def test_delete_noop_when_no_id(self, mock_delete):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_data.return_value = None
        InstancePools.delete_instance_pool_if_needed(self.cmd)
        mock_delete.assert_not_called()

    @patch("api.control_plane.cluster_interface.instance_pools.OciComputeManagementDao.delete_instance_pool")
    def test_delete_calls_dao_when_id_present(self, mock_delete):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_data.return_value = "ip1"
        InstancePools.delete_instance_pool_if_needed(self.cmd)
        mock_delete.assert_called_once()

    def test_is_deleted_returns_true_when_no_id(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_data.return_value = None
        self.assertTrue(InstancePools.is_instance_pool_deleted(self.cmd))

    @patch("api.control_plane.cluster_interface.instance_pools.OciComputeManagementDao.get_instance_pool")
    def test_is_deleted_terminated(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_data.return_value = "ip1"
        mock_get.return_value = Mock(lifecycle_state="TERMINATED")
        self.assertTrue(InstancePools.is_instance_pool_deleted(self.cmd))

    @patch("api.control_plane.cluster_interface.instance_pools.OciComputeManagementDao.get_instance_pool")
    def test_is_deleted_terminating(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_data.return_value = "ip1"
        mock_get.return_value = Mock(lifecycle_state="TERMINATING")
        self.assertFalse(InstancePools.is_instance_pool_deleted(self.cmd))

    @patch("api.control_plane.cluster_interface.instance_pools.OciComputeManagementDao.get_instance_pool")
    def test_is_deleted_unexpected_raises(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_data.return_value = "ip1"
        mock_get.return_value = Mock(lifecycle_state="RUNNING")
        with self.assertRaises(DecommissioningError):
            InstancePools.is_instance_pool_deleted(self.cmd)

    @patch("api.control_plane.cluster_interface.instance_pools.OciComputeManagementDao.get_instance_pool")
    def test_is_deleted_not_found_returns_true(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_data.return_value = "ip1"
        mock_get.side_effect = OCINotFoundError("gone")
        self.assertTrue(InstancePools.is_instance_pool_deleted(self.cmd))

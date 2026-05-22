# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
"""Unit tests for `api.control_plane.cluster_interface.cluster_networks`."""

import logging
import unittest
from unittest.mock import Mock, patch

from api.control_plane.cluster_interface.cluster_networks import ClusterNetwork
from api.control_plane.digest import Digest
from api.exceptions import ControlPlaneError, DecommissioningError, OCINotFoundError

logger = logging.getLogger("test")


class ClusterNetworkConfigureAgentTests(unittest.TestCase):
    def test_configure_instance_agent_returns_plugins(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cfg = ClusterNetwork.configure_instance_agent()
        self.assertIsNotNone(cfg)
        # configure_instance_agent returns a built object with plugins config
        self.assertTrue(hasattr(cfg, "plugins_config"))


class ClusterNetworkCreateTests(unittest.TestCase):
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
        # get_data returns None by default for cluster_network_id; compartment_id required
        self.cmd.get_data.side_effect = lambda key, required=False: {"compartment_id": "c1"}.get(key)

    def test_create_short_circuits_if_already_set(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_data.side_effect = lambda key, required=False: {"cluster_network_id": "cn1"}.get(key)
        ClusterNetwork.create_cluster_network_if_needed(self.cmd)
        # No DAO call made — verified by no exception and add_data not called for new id
        self.cmd.add_data.assert_not_called()

    def test_create_raises_without_image(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_node_image_ocid.return_value = None
        with self.assertRaises(ControlPlaneError):
            ClusterNetwork.create_cluster_network_if_needed(self.cmd)

    def test_create_raises_without_ad(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_recipe_availability_domain.return_value = None
        with self.assertRaises(ControlPlaneError):
            ClusterNetwork.create_cluster_network_if_needed(self.cmd)

    @patch("api.control_plane.cluster_interface.cluster_networks.OciComputeManagementDao.create_cluster_network")
    @patch("api.control_plane.cluster_interface.cluster_networks.InstanceResources.build_userdata")
    def test_create_happy_path(self, mock_userdata, mock_create):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_userdata.return_value = "b64-encoded"
        mock_create.return_value = (Mock(id="cn1"), "ic1")
        ClusterNetwork.create_cluster_network_if_needed(self.cmd)
        # add_data should record cluster_network_id, instance_config_id, subnet_id, image_id
        calls = {c.args[0]: c.args[1] for c in self.cmd.add_data.call_args_list}
        self.assertEqual(calls.get("cluster_network_id"), "cn1")
        self.assertEqual(calls.get("instance_config_id"), "ic1")
        self.assertIn("image_id", calls)
        self.assertIn("subnet_id", calls)


class ClusterNetworkReadyTests(unittest.TestCase):
    def setUp(self):
        self.cmd = Mock(spec=Digest)
        self.cmd.get_uuid.return_value = "uuid-1"

    def test_returns_false_when_no_id(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_data.return_value = None
        self.assertFalse(ClusterNetwork.is_cluster_network_ready(self.cmd))

    @patch("api.control_plane.cluster_interface.cluster_networks.OciComputeManagementDao.get_cluster_network")
    def test_returns_true_when_running(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_data.return_value = "cn1"
        mock_get.return_value = Mock(lifecycle_state="RUNNING")
        self.assertTrue(ClusterNetwork.is_cluster_network_ready(self.cmd))

    @patch("api.control_plane.cluster_interface.cluster_networks.OciComputeManagementDao.get_cluster_network")
    def test_raises_when_terminated(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_data.return_value = "cn1"
        mock_get.return_value = Mock(lifecycle_state="TERMINATED")
        with self.assertRaises(ControlPlaneError):
            ClusterNetwork.is_cluster_network_ready(self.cmd)

    @patch("api.control_plane.cluster_interface.cluster_networks.OciComputeManagementDao.get_cluster_network")
    def test_returns_false_when_provisioning(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_data.return_value = "cn1"
        mock_get.return_value = Mock(lifecycle_state="PROVISIONING")
        self.assertFalse(ClusterNetwork.is_cluster_network_ready(self.cmd))


class ClusterNetworkDeleteTests(unittest.TestCase):
    def setUp(self):
        self.cmd = Mock(spec=Digest)
        self.cmd.get_uuid.return_value = "uuid-1"
        self.cmd.get_canonical_name.return_value = "name-1"

    @patch("api.control_plane.cluster_interface.cluster_networks.OciComputeManagementDao.delete_cluster_network")
    def test_delete_noop_when_no_id(self, mock_delete):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_data.return_value = None
        ClusterNetwork.delete_cluster_network_if_needed(self.cmd)
        mock_delete.assert_not_called()

    @patch("api.control_plane.cluster_interface.cluster_networks.OciComputeManagementDao.delete_cluster_network")
    def test_delete_calls_dao_when_id_present(self, mock_delete):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_data.return_value = "cn1"
        ClusterNetwork.delete_cluster_network_if_needed(self.cmd)
        mock_delete.assert_called_once()

    def test_is_deleted_returns_true_when_no_id(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_data.return_value = None
        self.assertTrue(ClusterNetwork.is_cluster_network_deleted(self.cmd))

    @patch("api.control_plane.cluster_interface.cluster_networks.OciComputeManagementDao.get_cluster_network")
    def test_is_deleted_terminated(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_data.return_value = "cn1"
        mock_get.return_value = Mock(lifecycle_state="TERMINATED")
        self.assertTrue(ClusterNetwork.is_cluster_network_deleted(self.cmd))

    @patch("api.control_plane.cluster_interface.cluster_networks.OciComputeManagementDao.get_cluster_network")
    def test_is_deleted_terminating(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_data.return_value = "cn1"
        mock_get.return_value = Mock(lifecycle_state="TERMINATING")
        self.assertFalse(ClusterNetwork.is_cluster_network_deleted(self.cmd))

    @patch("api.control_plane.cluster_interface.cluster_networks.OciComputeManagementDao.get_cluster_network")
    def test_is_deleted_unexpected_state_raises(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_data.return_value = "cn1"
        mock_get.return_value = Mock(lifecycle_state="RUNNING")
        with self.assertRaises(DecommissioningError):
            ClusterNetwork.is_cluster_network_deleted(self.cmd)

    @patch("api.control_plane.cluster_interface.cluster_networks.OciComputeManagementDao.get_cluster_network")
    def test_is_deleted_not_found_returns_true(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_data.return_value = "cn1"
        mock_get.side_effect = OCINotFoundError("gone")
        self.assertTrue(ClusterNetwork.is_cluster_network_deleted(self.cmd))

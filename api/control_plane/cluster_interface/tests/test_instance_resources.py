# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
"""Unit tests for `api.control_plane.cluster_interface.instance_resources`."""

import base64
import logging
import unittest
from unittest.mock import Mock, patch

from api.control_plane.cluster_interface.instance_resources import InstanceResources
from api.control_plane.digest import Digest
from api.exceptions import ControlPlaneError

logger = logging.getLogger("test")


def _kubeconfig_text(server="https://10.0.0.5:6443", ca_b64=None):
    ca_b64 = ca_b64 or base64.b64encode(b"PEM-DATA").decode()
    return f"""
apiVersion: v1
clusters:
- cluster:
    certificate-authority-data: {ca_b64}
    server: {server}
  name: x
contexts: []
kind: Config
users: []
""".lstrip()


class FetchKubeConfigYamlTests(unittest.TestCase):
    @patch("api.control_plane.cluster_interface.instance_resources.OciContainerEngineDao.create_kubeconfig")
    def test_returns_yaml(self, mock_kc):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        cmd.get_uuid.return_value = "uuid-1"
        mock_kc.return_value = Mock(text=_kubeconfig_text())
        result = InstanceResources.fetch_kube_config_yaml(cmd)
        self.assertIn("clusters", result)

    @patch("api.control_plane.cluster_interface.instance_resources.OciContainerEngineDao.create_kubeconfig")
    def test_raises_on_failure(self, mock_kc):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        cmd.get_uuid.return_value = "uuid-1"
        mock_kc.side_effect = RuntimeError("boom")
        with self.assertRaises(ControlPlaneError):
            InstanceResources.fetch_kube_config_yaml(cmd)


class BuildUserdataTests(unittest.TestCase):
    def _mk_cmd(self, **overrides):
        cmd = Mock(spec=Digest)
        cmd.get_uuid.return_value = "uuid-1"
        cmd.get_canonical_name.return_value = "canon-1"
        # Real string values for label keys; consult digest to confirm naming
        cmd.k8s_identity_label_deployment = "corrino/deployment"
        cmd.k8s_selector_label_pool_shared_rdma = "corrino/pool-rdma"
        cmd.k8s_selector_label_pool_shared_lvalue = "corrino/pool-shared"
        cmd.k8s_selector_label_pool_shared_any_lvalue = "corrino/pool-any"
        cmd.k8s_selector_label_pool_shared_any_rvalue = "true"
        cmd.get_shared_node_pool_selector.return_value = overrides.get("selector")
        cmd.get_recipe_node_labels.return_value = overrides.get("labels")
        return cmd

    @patch("api.control_plane.cluster_interface.instance_resources.KubernetesDao.get_kubernetes_version")
    @patch("api.control_plane.cluster_interface.instance_resources.OciContainerEngineDao.create_kubeconfig")
    def test_build_userdata_happy_with_selector_and_labels(self, mock_kc, mock_ver):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_kc.return_value = Mock(text=_kubeconfig_text())
        mock_ver.return_value = "v1.30.0"
        cmd = self._mk_cmd(selector="my-selector", labels={"extra": "label"})
        result = InstanceResources.build_userdata(cmd)
        decoded = base64.b64decode(result).decode("utf-8")
        self.assertIn("kubernetes_version=v1.30.0", decoded)
        self.assertIn("--label", decoded)
        self.assertIn("extra=label", decoded)

    @patch("api.control_plane.cluster_interface.instance_resources.KubernetesDao.get_kubernetes_version")
    @patch("api.control_plane.cluster_interface.instance_resources.OciContainerEngineDao.create_kubeconfig")
    def test_build_userdata_without_selector_uses_any_branch(self, mock_kc, mock_ver):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_kc.return_value = Mock(text=_kubeconfig_text())
        mock_ver.return_value = "v1.30.0"
        cmd = self._mk_cmd(selector=None, labels=None)
        result = InstanceResources.build_userdata(cmd)
        decoded = base64.b64decode(result).decode("utf-8")
        self.assertIn("corrino/pool-any=true", decoded)

    @patch("api.control_plane.cluster_interface.instance_resources.OciContainerEngineDao.create_kubeconfig")
    def test_build_userdata_missing_clusters_raises(self, mock_kc):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_kc.return_value = Mock(text="kind: Config\nclusters: []\n")
        cmd = self._mk_cmd()
        with self.assertRaises(ControlPlaneError):
            InstanceResources.build_userdata(cmd)

    @patch("api.control_plane.cluster_interface.instance_resources.OciContainerEngineDao.create_kubeconfig")
    def test_build_userdata_missing_cluster_block_raises(self, mock_kc):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_kc.return_value = Mock(text="kind: Config\nclusters:\n- name: x\n")
        cmd = self._mk_cmd()
        with self.assertRaises(ControlPlaneError):
            InstanceResources.build_userdata(cmd)

    @patch("api.control_plane.cluster_interface.instance_resources.OciContainerEngineDao.create_kubeconfig")
    def test_build_userdata_missing_ca_raises(self, mock_kc):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        text = "kind: Config\nclusters:\n- name: x\n  cluster:\n    server: https://10.0.0.5:6443\n"
        mock_kc.return_value = Mock(text=text)
        cmd = self._mk_cmd()
        with self.assertRaises(ControlPlaneError):
            InstanceResources.build_userdata(cmd)

    @patch("api.control_plane.cluster_interface.instance_resources.OciContainerEngineDao.create_kubeconfig")
    def test_build_userdata_missing_server_raises(self, mock_kc):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        ca = base64.b64encode(b"ca").decode()
        text = f"kind: Config\nclusters:\n- name: x\n  cluster:\n    certificate-authority-data: {ca}\n"
        mock_kc.return_value = Mock(text=text)
        cmd = self._mk_cmd()
        with self.assertRaises(ControlPlaneError):
            InstanceResources.build_userdata(cmd)

    @patch("api.control_plane.cluster_interface.instance_resources.KubernetesDao.get_kubernetes_version")
    @patch("api.control_plane.cluster_interface.instance_resources.OciContainerEngineDao.create_kubeconfig")
    def test_build_userdata_invalid_kube_version_raises(self, mock_kc, mock_ver):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_kc.return_value = Mock(text=_kubeconfig_text())
        mock_ver.return_value = "not-a-version"
        cmd = self._mk_cmd()
        with self.assertRaises(ControlPlaneError):
            InstanceResources.build_userdata(cmd)

    @patch("api.control_plane.cluster_interface.instance_resources.KubernetesDao.get_kubernetes_version")
    @patch("api.control_plane.cluster_interface.instance_resources.OciContainerEngineDao.create_kubeconfig")
    def test_build_userdata_empty_kube_version_raises(self, mock_kc, mock_ver):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_kc.return_value = Mock(text=_kubeconfig_text())
        mock_ver.return_value = None
        cmd = self._mk_cmd()
        with self.assertRaises(ControlPlaneError):
            InstanceResources.build_userdata(cmd)


class DeleteInstanceConfigurationTests(unittest.TestCase):
    @patch(
        "api.control_plane.cluster_interface.instance_resources.OciComputeManagementDao.delete_instance_configuration"
    )
    def test_noop_when_no_id(self, mock_delete):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        cmd.get_canonical_name.return_value = "name-1"
        cmd.get_uuid.return_value = "uuid-1"
        cmd.get_data.return_value = None
        InstanceResources.delete_instance_configuration_if_needed(cmd)
        mock_delete.assert_not_called()

    @patch(
        "api.control_plane.cluster_interface.instance_resources.OciComputeManagementDao.delete_instance_configuration"
    )
    def test_calls_dao_when_id_present(self, mock_delete):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Mock(spec=Digest)
        cmd.get_data.return_value = "ic1"
        InstanceResources.delete_instance_configuration_if_needed(cmd)
        mock_delete.assert_called_once()

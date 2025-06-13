import logging
from unittest.mock import patch, MagicMock
from django.test import TestCase

from api.control_plane.digest import Digest
from api.control_plane.cluster_interface.cluster_networks import ClusterNetwork
from api.exceptions import ControlPlaneError
from tests.utils.base import BaseAPITestCase

logger = logging.getLogger("control")


class ClusterNetworkTests(BaseAPITestCase):

    def test_fetch_kube_config_yaml_success(self):
        """Test successful kubeconfig fetch and YAML parsing"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        cmd.add_data('uuid', "test-uuid-12345")
        
        # Mock the YAML response
        mock_yaml_content = """
apiVersion: v1
kind: Config
clusters:
- cluster:
    certificate-authority-data: dGVzdC1jZXJ0LWRhdGE=
    server: https://10.0.0.1:6443
  name: test-cluster
"""
        
        mock_response = MagicMock()
        mock_response.text = mock_yaml_content
        
        # Mock the OCI DAO and YAML utility
        with patch('api.control_plane.cluster_interface.cluster_networks.OciContainerEngineDao') as mock_dao, \
             patch('api.control_plane.cluster_interface.cluster_networks.YamlUtil') as mock_yaml:
            
            mock_dao.create_kubeconfig.return_value = mock_response
            mock_yaml.load_yaml.return_value = {
                'apiVersion': 'v1',
                'kind': 'Config',
                'clusters': [
                    {
                        'cluster': {
                            'certificate-authority-data': 'dGVzdC1jZXJ0LWRhdGE=',
                            'server': 'https://10.0.0.1:6443'
                        },
                        'name': 'test-cluster'
                    }
                ]
            }
            
            # Call the method
            result = ClusterNetwork.fetch_kube_config_yaml(cmd)
            
            # Verify the result
            self.assertIsNotNone(result)
            self.assertEqual(result['apiVersion'], 'v1')
            self.assertEqual(result['kind'], 'Config')
            self.assertIn('clusters', result)
            
            # Verify mocks were called correctly
            mock_dao.create_kubeconfig.assert_called_once()
            mock_yaml.load_yaml.assert_called_once_with(mock_yaml_content)

    def test_fetch_kube_config_yaml_exception_handling(self):
        """Test exception handling in kubeconfig fetch"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        cmd.add_data('uuid', "test-uuid-error")
        
        # Mock the OCI DAO to raise an exception
        with patch('api.control_plane.cluster_interface.cluster_networks.OciContainerEngineDao') as mock_dao:
            mock_dao.create_kubeconfig.side_effect = Exception("Connection failed")
            
            # Verify that ControlPlaneError is raised
            with self.assertRaises(ControlPlaneError) as context:
                ClusterNetwork.fetch_kube_config_yaml(cmd)
            
            # Check error message contains expected information
            error_message = str(context.exception)
            self.assertIn("test-uuid-error", error_message)
            self.assertIn("Cluster Network", error_message)
            self.assertIn("failed to fetch config", error_message)
            self.assertIn("Connection failed", error_message)

    def test_build_userdata_missing_clusters(self):
        """Test build_userdata when no clusters are found in kubeconfig"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        cmd.add_data('uuid', "test-uuid-no-clusters")
        
        # Mock fetch_kube_config_yaml to return config without clusters
        with patch.object(ClusterNetwork, 'fetch_kube_config_yaml') as mock_fetch:
            mock_fetch.return_value = {'apiVersion': 'v1', 'kind': 'Config'}
            
            # Verify that ControlPlaneError is raised
            with self.assertRaises(ControlPlaneError) as context:
                ClusterNetwork.build_userdata(cmd)
            
            # Check error message
            error_message = str(context.exception)
            self.assertIn("test-uuid-no-clusters", error_message)
            self.assertIn("no clusters found in kubeconfig", error_message)

    def test_build_userdata_empty_clusters(self):
        """Test build_userdata when clusters list is empty"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        cmd.add_data('uuid', "test-uuid-empty-clusters")
        
        # Mock fetch_kube_config_yaml to return config with empty clusters
        with patch.object(ClusterNetwork, 'fetch_kube_config_yaml') as mock_fetch:
            mock_fetch.return_value = {'apiVersion': 'v1', 'kind': 'Config', 'clusters': []}
            
            # Verify that ControlPlaneError is raised
            with self.assertRaises(ControlPlaneError) as context:
                ClusterNetwork.build_userdata(cmd)
            
            # Check error message
            error_message = str(context.exception)
            self.assertIn("test-uuid-empty-clusters", error_message)
            self.assertIn("no clusters found in kubeconfig", error_message)

    def test_build_userdata_missing_cluster_info(self):
        """Test build_userdata when cluster information is missing"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        cmd = Digest()
        cmd.add_data('uuid', "test-uuid-no-cluster-info")
        
        # Mock fetch_kube_config_yaml to return config with clusters but no cluster info
        with patch.object(ClusterNetwork, 'fetch_kube_config_yaml') as mock_fetch:
            mock_fetch.return_value = {
                'apiVersion': 'v1',
                'kind': 'Config',
                'clusters': [{'name': 'test-cluster'}]  # Missing 'cluster' key
            }
            
            # Verify that ControlPlaneError is raised
            with self.assertRaises(ControlPlaneError) as context:
                ClusterNetwork.build_userdata(cmd)
            
            # Check error message
            error_message = str(context.exception)
            self.assertIn("test-uuid-no-cluster-info", error_message)
            self.assertIn("no cluster information found in kubeconfig", error_message) 
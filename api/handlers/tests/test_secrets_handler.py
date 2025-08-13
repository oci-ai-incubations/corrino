import logging
from unittest.mock import Mock, patch
from django.test import TestCase

from api.control_plane.digest import Digest
from api.handlers.secrets_handler import SecretsCommissionHandler, SecretsDecommissionHandler
from api.models.deployment import Deployment

logger = logging.getLogger("test")


class SecretsCommissionHandlerTests(TestCase):
    """Test cases for SecretsCommissionHandler"""

    def setUp(self):
        """Set up test fixtures"""
        self.cmd = Mock(spec=Digest)

    def test_get_display_name(self):
        """Test that get_display_name returns correct value"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        result = SecretsCommissionHandler.get_display_name()
        self.assertEqual(result, "secrets")

    def test_get_nominal_deployment_state(self):
        """Test that get_nominal_deployment_state returns DEPLOYING"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        result = SecretsCommissionHandler.get_nominal_deployment_state(self.cmd)
        self.assertEqual(result, Deployment.States.DEPLOYING)

    def test_handle_step_secrets_disabled(self):
        """Test handle_step when generic secrets are disabled"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks
        self.cmd.is_inference_gateway_api_key_enabled.return_value = False
        
        result = SecretsCommissionHandler.handle_step(self.cmd)
        
        self.assertTrue(result)
        self.cmd.is_inference_gateway_api_key_enabled.assert_called_once()

    @patch('api.handlers.secrets_handler.ClusterInterface.apply_manifest_if_needed')
    def test_handle_step_secrets_enabled(self, mock_apply):
        """Test handle_step when generic secrets are enabled"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks
        self.cmd.is_inference_gateway_api_key_enabled.return_value = True
        self.cmd.set_manifest_type = Mock()
        self.cmd.set_template_name = Mock()
        mock_apply.return_value = True
        
        result = SecretsCommissionHandler.handle_step(self.cmd)
        
        self.assertTrue(result)
        self.cmd.is_inference_gateway_api_key_enabled.assert_called_once()
        self.cmd.set_manifest_type.assert_called_once_with(context_key='secrets', manifest_type='secret')
        self.cmd.set_template_name.assert_called_once_with(context_key='secrets', name='generic_secret_template.yaml')
        mock_apply.assert_called_once_with(cmd=self.cmd, context_key='secrets')

    @patch('api.handlers.secrets_handler.ClusterInterface.apply_manifest_if_needed')
    def test_handle_step_cluster_interface_returns_false(self, mock_apply):
        """Test handle_step when ClusterInterface returns False"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks
        self.cmd.is_inference_gateway_api_key_enabled.return_value = True
        self.cmd.set_manifest_type = Mock()
        self.cmd.set_template_name = Mock()
        mock_apply.return_value = False
        
        result = SecretsCommissionHandler.handle_step(self.cmd)
        
        self.assertFalse(result)
        self.cmd.is_inference_gateway_api_key_enabled.assert_called_once()
        self.cmd.set_manifest_type.assert_called_once_with(context_key='secrets', manifest_type='secret')
        self.cmd.set_template_name.assert_called_once_with(context_key='secrets', name='generic_secret_template.yaml')
        mock_apply.assert_called_once_with(cmd=self.cmd, context_key='secrets')


class SecretsDecommissionHandlerTests(TestCase):
    """Test cases for SecretsDecommissionHandler"""

    def setUp(self):
        """Set up test fixtures"""
        self.cmd = Mock(spec=Digest)

    def test_get_display_name(self):
        """Test that get_display_name returns correct value"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        result = SecretsDecommissionHandler.get_display_name()
        self.assertEqual(result, "secrets")

    def test_get_nominal_deployment_state(self):
        """Test that get_nominal_deployment_state returns UNDEPLOYING"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        result = SecretsDecommissionHandler.get_nominal_deployment_state(self.cmd)
        self.assertEqual(result, Deployment.States.UNDEPLOYING)

    def test_handle_step_secrets_disabled(self):
        """Test handle_step when generic secrets are disabled"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks
        self.cmd.is_inference_gateway_api_key_enabled.return_value = False
        
        result = SecretsDecommissionHandler.handle_step(self.cmd)
        
        self.assertTrue(result)
        self.cmd.is_inference_gateway_api_key_enabled.assert_called_once()

    @patch('api.handlers.secrets_handler.ClusterInterface.delete_manifest_if_needed')
    def test_handle_step_secrets_enabled(self, mock_delete):
        """Test handle_step when generic secrets are enabled"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks
        self.cmd.is_inference_gateway_api_key_enabled.return_value = True
        self.cmd.set_manifest_type = Mock()
        self.cmd.set_template_name = Mock()
        mock_delete.return_value = True
        
        result = SecretsDecommissionHandler.handle_step(self.cmd)
        
        self.assertTrue(result)
        self.cmd.is_inference_gateway_api_key_enabled.assert_called_once()
        self.cmd.set_manifest_type.assert_called_once_with(context_key='secrets', manifest_type='secret')
        self.cmd.set_template_name.assert_called_once_with(context_key='secrets', name='generic_secret_template.yaml')
        mock_delete.assert_called_once_with(cmd=self.cmd, context_key='secrets')

    @patch('api.handlers.secrets_handler.ClusterInterface.delete_manifest_if_needed')
    def test_handle_step_cluster_interface_returns_false(self, mock_delete):
        """Test handle_step when ClusterInterface returns False"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks
        self.cmd.is_inference_gateway_api_key_enabled.return_value = True
        self.cmd.set_manifest_type = Mock()
        self.cmd.set_template_name = Mock()
        mock_delete.return_value = False
        
        result = SecretsDecommissionHandler.handle_step(self.cmd)
        
        self.assertFalse(result)
        self.cmd.is_inference_gateway_api_key_enabled.assert_called_once()
        self.cmd.set_manifest_type.assert_called_once_with(context_key='secrets', manifest_type='secret')
        self.cmd.set_template_name.assert_called_once_with(context_key='secrets', name='generic_secret_template.yaml')
        mock_delete.assert_called_once_with(cmd=self.cmd, context_key='secrets')
import logging
from unittest.mock import Mock, patch
from django.test import TestCase

from api.control_plane.digest import Digest
from api.handlers.inference_gateway_handlers.kong_consumer_handler import (
    KongConsumerCommissionHandler, 
    KongConsumerDecommissionHandler
)
from api.handlers.inference_gateway_handlers.kong_ingress_handler import (
    KongIngressCommissionHandler, 
    KongIngressDecommissionHandler
)
from api.handlers.inference_gateway_handlers.kong_plugin_key_auth_handler import (
    KongPluginKeyAuthCommissionHandler, 
    KongPluginKeyAuthDecommissionHandler
)
from api.models import Deployment

logger = logging.getLogger("test")


class KongConsumerHandlerTests(TestCase):
    """Test cases for Kong Consumer handlers"""

    def setUp(self):
        """Set up test fixtures"""
        self.cmd = Mock(spec=Digest)

    def test_commission_handler_get_display_name(self):
        """Test that commission handler get_display_name returns correct value"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        result = KongConsumerCommissionHandler.get_display_name()
        self.assertEqual(result, "kong_consumer")

    def test_commission_handler_get_nominal_deployment_state(self):
        """Test that commission handler get_nominal_deployment_state returns DEPLOYING"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        result = KongConsumerCommissionHandler.get_nominal_deployment_state(self.cmd)
        self.assertEqual(result, Deployment.States.DEPLOYING)

    @patch('api.handlers.inference_gateway_handlers.kong_consumer_handler.ClusterInterface.apply_manifest_namespace_scoped_crd_if_needed')
    def test_commission_handler_secrets_enabled(self, mock_apply):
        """Test commission handler when generic secrets are enabled"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks
        self.cmd.is_generic_secrets_enabled.return_value = True
        self.cmd.set_manifest_type = Mock()
        self.cmd.set_template_name = Mock()
        mock_apply.return_value = True
        
        result = KongConsumerCommissionHandler.handle_step(self.cmd)
        
        self.assertTrue(result)
        self.cmd.is_generic_secrets_enabled.assert_called_once()
        self.cmd.set_manifest_type.assert_called_once_with(context_key='kong_consumer', manifest_type='deployment')
        self.cmd.set_template_name.assert_called_once_with(context_key='kong_consumer', name='kong_consumer_template.yaml')
        mock_apply.assert_called_once_with(cmd=self.cmd, context_key='kong_consumer', crd_plural_name='kongconsumers')

    def test_commission_handler_secrets_disabled(self):
        """Test commission handler when generic secrets are disabled"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks
        self.cmd.is_generic_secrets_enabled.return_value = False
        
        result = KongConsumerCommissionHandler.handle_step(self.cmd)
        
        self.assertTrue(result)
        self.cmd.is_generic_secrets_enabled.assert_called_once()

    def test_decommission_handler_get_display_name(self):
        """Test that decommission handler get_display_name returns correct value"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        result = KongConsumerDecommissionHandler.get_display_name()
        self.assertEqual(result, "kong_consumer")

    def test_decommission_handler_get_nominal_deployment_state(self):
        """Test that decommission handler get_nominal_deployment_state returns UNDEPLOYING"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        result = KongConsumerDecommissionHandler.get_nominal_deployment_state(self.cmd)
        self.assertEqual(result, Deployment.States.UNDEPLOYING)

    @patch('api.handlers.inference_gateway_handlers.kong_consumer_handler.ClusterInterface.delete_manifest_if_needed')
    def test_decommission_handler_secrets_enabled(self, mock_delete):
        """Test decommission handler when generic secrets are enabled"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks
        self.cmd.is_generic_secrets_enabled.return_value = True
        self.cmd.set_manifest_type = Mock()
        self.cmd.set_template_name = Mock()
        mock_delete.return_value = True
        
        result = KongConsumerDecommissionHandler.handle_step(self.cmd)
        
        self.assertTrue(result)
        self.cmd.is_generic_secrets_enabled.assert_called_once()
        self.cmd.set_manifest_type.assert_called_once_with(context_key='kong_consumer', manifest_type='deployment')
        self.cmd.set_template_name.assert_called_once_with(context_key='kong_consumer', name='kong_consumer_template.yaml')
        mock_delete.assert_called_once_with(cmd=self.cmd, context_key='kong_consumer')

    def test_decommission_handler_secrets_disabled(self):
        """Test decommission handler when generic secrets are disabled"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks
        self.cmd.is_generic_secrets_enabled.return_value = False
        
        result = KongConsumerDecommissionHandler.handle_step(self.cmd)
        
        self.assertTrue(result)
        self.cmd.is_generic_secrets_enabled.assert_called_once()


class KongIngressHandlerTests(TestCase):
    """Test cases for Kong Ingress handlers"""

    def setUp(self):
        """Set up test fixtures"""
        self.cmd = Mock(spec=Digest)

    def test_commission_handler_get_display_name(self):
        """Test that commission handler get_display_name returns correct value"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        result = KongIngressCommissionHandler.get_display_name()
        self.assertEqual(result, "kong_ingress")

    def test_commission_handler_get_nominal_deployment_state(self):
        """Test that commission handler get_nominal_deployment_state returns DEPLOYING"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        result = KongIngressCommissionHandler.get_nominal_deployment_state(self.cmd)
        self.assertEqual(result, Deployment.States.DEPLOYING)

    @patch('api.handlers.inference_gateway_handlers.kong_ingress_handler.ClusterInterface.apply_manifest_if_needed')
    def test_commission_handler_handle_step(self, mock_apply):
        """Test commission handler handle_step"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks
        self.cmd.set_manifest_type = Mock()
        self.cmd.set_template_name = Mock()
        mock_apply.return_value = True
        
        result = KongIngressCommissionHandler.handle_step(self.cmd)
        
        self.assertTrue(result)
        self.cmd.set_manifest_type.assert_called_once_with(context_key='kong_ingress', manifest_type='deployment')
        self.cmd.set_template_name.assert_called_once_with(context_key='kong_ingress', name='kong_ingress_template.yaml')
        mock_apply.assert_called_once_with(cmd=self.cmd, context_key='kong_ingress')

    def test_decommission_handler_get_display_name(self):
        """Test that decommission handler get_display_name returns correct value"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        result = KongIngressDecommissionHandler.get_display_name()
        self.assertEqual(result, "kong_ingress")

    def test_decommission_handler_get_nominal_deployment_state(self):
        """Test that decommission handler get_nominal_deployment_state returns UNDEPLOYING"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        result = KongIngressDecommissionHandler.get_nominal_deployment_state(self.cmd)
        self.assertEqual(result, Deployment.States.UNDEPLOYING)

    @patch('api.handlers.inference_gateway_handlers.kong_ingress_handler.ClusterInterface.delete_manifest_if_needed')
    def test_decommission_handler_handle_step(self, mock_delete):
        """Test decommission handler handle_step"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks
        self.cmd.set_manifest_type = Mock()
        self.cmd.set_template_name = Mock()
        mock_delete.return_value = True
        
        result = KongIngressDecommissionHandler.handle_step(self.cmd)
        
        self.assertTrue(result)
        self.cmd.set_manifest_type.assert_called_once_with(context_key='kong_ingress', manifest_type='deployment')
        self.cmd.set_template_name.assert_called_once_with(context_key='kong_ingress', name='kong_ingress_template.yaml')
        mock_delete.assert_called_once_with(cmd=self.cmd, context_key='kong_ingress')


class KongPluginKeyAuthHandlerTests(TestCase):
    """Test cases for Kong Plugin Key Auth handlers"""

    def setUp(self):
        """Set up test fixtures"""
        self.cmd = Mock(spec=Digest)

    def test_commission_handler_get_display_name(self):
        """Test that commission handler get_display_name returns correct value"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        result = KongPluginKeyAuthCommissionHandler.get_display_name()
        self.assertEqual(result, "kong_plugin_key_auth")

    def test_commission_handler_get_nominal_deployment_state(self):
        """Test that commission handler get_nominal_deployment_state returns DEPLOYING"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        result = KongPluginKeyAuthCommissionHandler.get_nominal_deployment_state(self.cmd)
        self.assertEqual(result, Deployment.States.DEPLOYING)

    @patch('api.handlers.inference_gateway_handlers.kong_plugin_key_auth_handler.ClusterInterface.apply_manifest_namespace_scoped_crd_if_needed')
    def test_commission_handler_secrets_enabled(self, mock_apply):
        """Test commission handler when generic secrets are enabled"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks
        self.cmd.is_generic_secrets_enabled.return_value = True
        self.cmd.set_manifest_type = Mock()
        self.cmd.set_template_name = Mock()
        mock_apply.return_value = True
        
        result = KongPluginKeyAuthCommissionHandler.handle_step(self.cmd)
        
        self.assertTrue(result)
        self.cmd.is_generic_secrets_enabled.assert_called_once()
        self.cmd.set_manifest_type.assert_called_once_with(context_key='kong_plugin_key_auth', manifest_type='deployment')
        self.cmd.set_template_name.assert_called_once_with(context_key='kong_plugin_key_auth', name='kong_plugin_key_auth_template.yaml')
        mock_apply.assert_called_once_with(cmd=self.cmd, context_key='kong_plugin_key_auth', crd_plural_name='kongplugins')

    def test_commission_handler_secrets_disabled(self):
        """Test commission handler when generic secrets are disabled"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks
        self.cmd.is_generic_secrets_enabled.return_value = False
        
        result = KongPluginKeyAuthCommissionHandler.handle_step(self.cmd)
        
        self.assertTrue(result)
        self.cmd.is_generic_secrets_enabled.assert_called_once()

    def test_decommission_handler_get_display_name(self):
        """Test that decommission handler get_display_name returns correct value"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        result = KongPluginKeyAuthDecommissionHandler.get_display_name()
        self.assertEqual(result, "kong_plugin_key_auth")

    def test_decommission_handler_get_nominal_deployment_state(self):
        """Test that decommission handler get_nominal_deployment_state returns UNDEPLOYING"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        result = KongPluginKeyAuthDecommissionHandler.get_nominal_deployment_state(self.cmd)
        self.assertEqual(result, Deployment.States.UNDEPLOYING)

    @patch('api.handlers.inference_gateway_handlers.kong_plugin_key_auth_handler.ClusterInterface.delete_manifest_if_needed')
    def test_decommission_handler_secrets_enabled(self, mock_delete):
        """Test decommission handler when generic secrets are enabled"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks
        self.cmd.is_generic_secrets_enabled.return_value = True
        self.cmd.set_manifest_type = Mock()
        self.cmd.set_template_name = Mock()
        mock_delete.return_value = True
        
        result = KongPluginKeyAuthDecommissionHandler.handle_step(self.cmd)
        
        self.assertTrue(result)
        self.cmd.is_generic_secrets_enabled.assert_called_once()
        self.cmd.set_manifest_type.assert_called_once_with(context_key='kong_plugin_key_auth', manifest_type='deployment')
        self.cmd.set_template_name.assert_called_once_with(context_key='kong_plugin_key_auth', name='kong_plugin_key_auth_template.yaml')
        mock_delete.assert_called_once_with(cmd=self.cmd, context_key='kong_plugin_key_auth')

    def test_decommission_handler_secrets_disabled(self):
        """Test decommission handler when generic secrets are disabled"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks
        self.cmd.is_generic_secrets_enabled.return_value = False
        
        result = KongPluginKeyAuthDecommissionHandler.handle_step(self.cmd)
        
        self.assertTrue(result)
        self.cmd.is_generic_secrets_enabled.assert_called_once()
import logging
from unittest.mock import Mock, patch, MagicMock
from django.test import TestCase

from api.control_plane.digest import Digest
from api.handlers.inference_gateway_handler import InferenceGatewayCommissionHandler, InferenceGatewayDecommissionHandler
from api.models import Deployment

logger = logging.getLogger("test")


class InferenceGatewayCommissionHandlerTests(TestCase):
    """Test cases for InferenceGatewayCommissionHandler"""

    def setUp(self):
        """Set up test fixtures"""
        self.cmd = Mock(spec=Digest)
        self.cmd.add_log = Mock()

    def test_get_display_name(self):
        """Test that get_display_name returns correct value"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        result = InferenceGatewayCommissionHandler.get_display_name()
        self.assertEqual(result, "inference_gateway")

    def test_get_nominal_deployment_state(self):
        """Test that get_nominal_deployment_state returns DEPLOYING"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        result = InferenceGatewayCommissionHandler.get_nominal_deployment_state(self.cmd)
        self.assertEqual(result, Deployment.States.DEPLOYING)

    def test_handle_step_inference_gateway_disabled(self):
        """Test handle_step when inference gateway is disabled"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mock for disabled inference gateway
        self.cmd.is_using_inference_gateway.return_value = False
        
        result = InferenceGatewayCommissionHandler.handle_step(self.cmd)
        
        self.assertTrue(result)
        self.cmd.add_log.assert_called_with("Inference gateway / disabled / skipping")
        self.cmd.is_using_inference_gateway.assert_called_once()

    @patch('api.handlers.inference_gateway_handler.SecretsCommissionHandler.handle_step')
    @patch('api.handlers.inference_gateway_handler.KongConsumerCommissionHandler.handle_step')
    @patch('api.handlers.inference_gateway_handler.KongPluginKeyAuthCommissionHandler.handle_step')
    @patch('api.handlers.inference_gateway_handler.KongIngressCommissionHandler.handle_step')
    def test_handle_step_all_handlers_success(self, mock_ingress, mock_plugin, mock_consumer, mock_secrets):
        """Test handle_step when all subhandlers succeed"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks
        self.cmd.is_using_inference_gateway.return_value = True
        mock_secrets.return_value = True
        mock_consumer.return_value = True
        mock_plugin.return_value = True
        mock_ingress.return_value = True
        
        result = InferenceGatewayCommissionHandler.handle_step(self.cmd)
        
        self.assertTrue(result)
        
        # Verify all handlers were called
        mock_secrets.assert_called_once_with(self.cmd)
        mock_consumer.assert_called_once_with(self.cmd)
        mock_plugin.assert_called_once_with(self.cmd)
        mock_ingress.assert_called_once_with(self.cmd)
        
        # Verify log messages
        expected_calls = [
            ("Inference gateway / commissioning Secrets",),
            ("Inference gateway / Secrets / completed",),
            ("Inference gateway / commissioning Kong Consumer",),
            ("Inference gateway / Kong Consumer / completed",),
            ("Inference gateway / commissioning Kong Plugin Key Auth",),
            ("Inference gateway / Kong Plugin Key Auth / completed",),
            ("Inference gateway / commissioning Kong Ingress",),
            ("Inference gateway / Kong Ingress / completed",),
            ("Inference gateway / all components deployed successfully",)
        ]
        
        actual_calls = [call.args for call in self.cmd.add_log.call_args_list]
        self.assertEqual(actual_calls, expected_calls)

    @patch('api.handlers.inference_gateway_handler.SecretsCommissionHandler.handle_step')
    def test_handle_step_secrets_handler_fails(self, mock_secrets):
        """Test handle_step when secrets handler fails"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks
        self.cmd.is_using_inference_gateway.return_value = True
        mock_secrets.return_value = False
        
        result = InferenceGatewayCommissionHandler.handle_step(self.cmd)
        
        self.assertFalse(result)
        mock_secrets.assert_called_once_with(self.cmd)
        
        # Verify log messages
        expected_calls = [
            ("Inference gateway / commissioning Secrets",),
            ("Inference gateway / Secrets / still in progress",)
        ]
        
        actual_calls = [call.args for call in self.cmd.add_log.call_args_list]
        self.assertEqual(actual_calls, expected_calls)

    @patch('api.handlers.inference_gateway_handler.SecretsCommissionHandler.handle_step')
    @patch('api.handlers.inference_gateway_handler.KongConsumerCommissionHandler.handle_step')
    def test_handle_step_consumer_handler_fails(self, mock_consumer, mock_secrets):
        """Test handle_step when consumer handler fails"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks
        self.cmd.is_using_inference_gateway.return_value = True
        mock_secrets.return_value = True
        mock_consumer.return_value = False
        
        result = InferenceGatewayCommissionHandler.handle_step(self.cmd)
        
        self.assertFalse(result)
        mock_secrets.assert_called_once_with(self.cmd)
        mock_consumer.assert_called_once_with(self.cmd)
        
        # Verify log messages
        expected_calls = [
            ("Inference gateway / commissioning Secrets",),
            ("Inference gateway / Secrets / completed",),
            ("Inference gateway / commissioning Kong Consumer",),
            ("Inference gateway / Kong Consumer / still in progress",)
        ]
        
        actual_calls = [call.args for call in self.cmd.add_log.call_args_list]
        self.assertEqual(actual_calls, expected_calls)

    @patch('api.handlers.inference_gateway_handler.SecretsCommissionHandler.handle_step')
    @patch('api.handlers.inference_gateway_handler.KongConsumerCommissionHandler.handle_step')
    @patch('api.handlers.inference_gateway_handler.KongPluginKeyAuthCommissionHandler.handle_step')
    def test_handle_step_plugin_handler_fails(self, mock_plugin, mock_consumer, mock_secrets):
        """Test handle_step when plugin handler fails"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks
        self.cmd.is_using_inference_gateway.return_value = True
        mock_secrets.return_value = True
        mock_consumer.return_value = True
        mock_plugin.return_value = False
        
        result = InferenceGatewayCommissionHandler.handle_step(self.cmd)
        
        self.assertFalse(result)
        mock_secrets.assert_called_once_with(self.cmd)
        mock_consumer.assert_called_once_with(self.cmd)
        mock_plugin.assert_called_once_with(self.cmd)
        
        # Verify log messages
        expected_calls = [
            ("Inference gateway / commissioning Secrets",),
            ("Inference gateway / Secrets / completed",),
            ("Inference gateway / commissioning Kong Consumer",),
            ("Inference gateway / Kong Consumer / completed",),
            ("Inference gateway / commissioning Kong Plugin Key Auth",),
            ("Inference gateway / Kong Plugin Key Auth / still in progress",)
        ]
        
        actual_calls = [call.args for call in self.cmd.add_log.call_args_list]
        self.assertEqual(actual_calls, expected_calls)

    @patch('api.handlers.inference_gateway_handler.SecretsCommissionHandler.handle_step')
    @patch('api.handlers.inference_gateway_handler.KongConsumerCommissionHandler.handle_step')
    @patch('api.handlers.inference_gateway_handler.KongPluginKeyAuthCommissionHandler.handle_step')
    @patch('api.handlers.inference_gateway_handler.KongIngressCommissionHandler.handle_step')
    def test_handle_step_ingress_handler_fails(self, mock_ingress, mock_plugin, mock_consumer, mock_secrets):
        """Test handle_step when ingress handler fails"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks
        self.cmd.is_using_inference_gateway.return_value = True
        mock_secrets.return_value = True
        mock_consumer.return_value = True
        mock_plugin.return_value = True
        mock_ingress.return_value = False
        
        result = InferenceGatewayCommissionHandler.handle_step(self.cmd)
        
        self.assertFalse(result)
        mock_secrets.assert_called_once_with(self.cmd)
        mock_consumer.assert_called_once_with(self.cmd)
        mock_plugin.assert_called_once_with(self.cmd)
        mock_ingress.assert_called_once_with(self.cmd)
        
        # Verify log messages
        expected_calls = [
            ("Inference gateway / commissioning Secrets",),
            ("Inference gateway / Secrets / completed",),
            ("Inference gateway / commissioning Kong Consumer",),
            ("Inference gateway / Kong Consumer / completed",),
            ("Inference gateway / commissioning Kong Plugin Key Auth",),
            ("Inference gateway / Kong Plugin Key Auth / completed",),
            ("Inference gateway / commissioning Kong Ingress",),
            ("Inference gateway / Kong Ingress / still in progress",)
        ]
        
        actual_calls = [call.args for call in self.cmd.add_log.call_args_list]
        self.assertEqual(actual_calls, expected_calls)

    @patch('api.handlers.inference_gateway_handler.SecretsCommissionHandler.handle_step')
    @patch('api.handlers.inference_gateway_handler.logger')
    def test_handle_step_exception_handling(self, mock_logger, mock_secrets):
        """Test handle_step exception handling"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks
        self.cmd.is_using_inference_gateway.return_value = True
        mock_secrets.side_effect = Exception("Test exception")
        
        result = InferenceGatewayCommissionHandler.handle_step(self.cmd)
        
        self.assertFalse(result)
        mock_secrets.assert_called_once_with(self.cmd)
        
        # Verify error logging
        self.cmd.add_log.assert_any_call("Inference gateway / error during deployment: Test exception")
        mock_logger.exception.assert_called_once()


class InferenceGatewayDecommissionHandlerTests(TestCase):
    """Test cases for InferenceGatewayDecommissionHandler"""

    def setUp(self):
        """Set up test fixtures"""
        self.cmd = Mock(spec=Digest)
        self.cmd.add_log = Mock()

    def test_get_display_name(self):
        """Test that get_display_name returns correct value"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        result = InferenceGatewayDecommissionHandler.get_display_name()
        self.assertEqual(result, "inference_gateway")

    def test_get_nominal_deployment_state(self):
        """Test that get_nominal_deployment_state returns UNDEPLOYING"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        result = InferenceGatewayDecommissionHandler.get_nominal_deployment_state(self.cmd)
        self.assertEqual(result, Deployment.States.UNDEPLOYING)

    def test_handle_step_inference_gateway_disabled(self):
        """Test handle_step when inference gateway was disabled"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mock for disabled inference gateway
        self.cmd.is_using_inference_gateway.return_value = False
        
        result = InferenceGatewayDecommissionHandler.handle_step(self.cmd)
        
        self.assertTrue(result)
        self.cmd.add_log.assert_called_with("Inference gateway / was disabled / skipping decommission")
        self.cmd.is_using_inference_gateway.assert_called_once()

    @patch('api.handlers.inference_gateway_handler.SecretsDecommissionHandler.handle_step')
    @patch('api.handlers.inference_gateway_handler.KongIngressDecommissionHandler.handle_step')
    @patch('api.handlers.inference_gateway_handler.KongPluginKeyAuthDecommissionHandler.handle_step')
    @patch('api.handlers.inference_gateway_handler.KongConsumerDecommissionHandler.handle_step')
    def test_handle_step_all_handlers_success(self, mock_consumer, mock_plugin, mock_ingress, mock_secrets):
        """Test handle_step when all decommission handlers succeed"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks
        self.cmd.is_using_inference_gateway.return_value = True
        mock_secrets.return_value = True
        mock_ingress.return_value = True
        mock_plugin.return_value = True
        mock_consumer.return_value = True
        
        result = InferenceGatewayDecommissionHandler.handle_step(self.cmd)
        
        self.assertTrue(result)
        
        # Verify all handlers were called in correct order (reverse of commission)
        mock_secrets.assert_called_once_with(self.cmd)
        mock_ingress.assert_called_once_with(self.cmd)
        mock_plugin.assert_called_once_with(self.cmd)
        mock_consumer.assert_called_once_with(self.cmd)
        
        # Verify log messages
        expected_calls = [
            ("Inference gateway / decommissioning Secrets",),
            ("Inference gateway / Secrets / decommissioned",),
            ("Inference gateway / decommissioning Kong Ingress",),
            ("Inference gateway / Kong Ingress / decommissioned",),
            ("Inference gateway / decommissioning Kong Plugin Key Auth",),
            ("Inference gateway / Kong Plugin Key Auth / decommissioned",),
            ("Inference gateway / decommissioning Kong Consumer",),
            ("Inference gateway / Kong Consumer / decommissioned",),
            ("Inference gateway / all components decommissioned successfully",)
        ]
        
        actual_calls = [call.args for call in self.cmd.add_log.call_args_list]
        self.assertEqual(actual_calls, expected_calls)

    @patch('api.handlers.inference_gateway_handler.SecretsDecommissionHandler.handle_step')
    def test_handle_step_secrets_decommission_fails(self, mock_secrets):
        """Test handle_step when secrets decommission fails"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks
        self.cmd.is_using_inference_gateway.return_value = True
        mock_secrets.return_value = False
        
        result = InferenceGatewayDecommissionHandler.handle_step(self.cmd)
        
        self.assertFalse(result)
        mock_secrets.assert_called_once_with(self.cmd)
        
        # Verify log messages
        expected_calls = [
            ("Inference gateway / decommissioning Secrets",),
            ("Inference gateway / Secrets decommission / still in progress",)
        ]
        
        actual_calls = [call.args for call in self.cmd.add_log.call_args_list]
        self.assertEqual(actual_calls, expected_calls)

    @patch('api.handlers.inference_gateway_handler.SecretsDecommissionHandler.handle_step')
    @patch('api.handlers.inference_gateway_handler.KongIngressDecommissionHandler.handle_step')
    def test_handle_step_ingress_decommission_fails(self, mock_ingress, mock_secrets):
        """Test handle_step when ingress decommission fails"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks
        self.cmd.is_using_inference_gateway.return_value = True
        mock_secrets.return_value = True
        mock_ingress.return_value = False
        
        result = InferenceGatewayDecommissionHandler.handle_step(self.cmd)
        
        self.assertFalse(result)
        mock_secrets.assert_called_once_with(self.cmd)
        mock_ingress.assert_called_once_with(self.cmd)
        
        # Verify log messages
        expected_calls = [
            ("Inference gateway / decommissioning Secrets",),
            ("Inference gateway / Secrets / decommissioned",),
            ("Inference gateway / decommissioning Kong Ingress",),
            ("Inference gateway / Kong Ingress decommission / still in progress",)
        ]
        
        actual_calls = [call.args for call in self.cmd.add_log.call_args_list]
        self.assertEqual(actual_calls, expected_calls)

    @patch('api.handlers.inference_gateway_handler.SecretsDecommissionHandler.handle_step')
    @patch('api.handlers.inference_gateway_handler.logger')
    def test_handle_step_exception_handling(self, mock_logger, mock_secrets):
        """Test handle_step exception handling during decommission"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks
        self.cmd.is_using_inference_gateway.return_value = True
        mock_secrets.side_effect = Exception("Test decommission exception")
        
        result = InferenceGatewayDecommissionHandler.handle_step(self.cmd)
        
        self.assertFalse(result)
        mock_secrets.assert_called_once_with(self.cmd)
        
        # Verify error logging
        self.cmd.add_log.assert_any_call("Inference gateway / error during decommission: Test decommission exception")
        mock_logger.exception.assert_called_once()
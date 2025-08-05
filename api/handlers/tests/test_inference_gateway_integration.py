import logging
from unittest.mock import Mock, patch, MagicMock
from django.test import TestCase

from api.control_plane.digest import Digest
from api.handlers.inference_gateway_handler import InferenceGatewayCommissionHandler, InferenceGatewayDecommissionHandler
from api.models import Deployment

logger = logging.getLogger("test")


class InferenceGatewayIntegrationTests(TestCase):
    """Integration test cases for the full inference gateway flow"""

    def setUp(self):
        """Set up test fixtures"""
        self.cmd = Mock(spec=Digest)
        self.cmd.add_log = Mock()

    def test_constants_and_context_keys(self):
        """Test that all constants and context keys are properly defined"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Import the handlers to verify constants exist
        from api.handlers.inference_gateway_handlers.kong_consumer_handler import context as consumer_context
        from api.handlers.inference_gateway_handlers.kong_ingress_handler import context as ingress_context
        from api.handlers.inference_gateway_handlers.kong_plugin_key_auth_handler import context as plugin_context
        from api.handlers.secrets_handler import context as secrets_context
        
        # Verify context keys are unique and properly defined
        self.assertEqual(consumer_context, "kong_consumer")
        self.assertEqual(ingress_context, "kong_ingress")
        self.assertEqual(plugin_context, "kong_plugin_key_auth")
        self.assertEqual(secrets_context, "secrets")
        
        # Verify all contexts are different
        contexts = [consumer_context, ingress_context, plugin_context, secrets_context]
        self.assertEqual(len(contexts), len(set(contexts)), "All context keys should be unique")

    def test_template_names_consistency(self):
        """Test that template names are consistently defined"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Import template names
        from api.handlers.inference_gateway_handlers.kong_consumer_handler import template_name as consumer_template
        from api.handlers.inference_gateway_handlers.kong_ingress_handler import template_name as ingress_template
        from api.handlers.inference_gateway_handlers.kong_plugin_key_auth_handler import template_name as plugin_template
        from api.handlers.secrets_handler import template_name as secrets_template
        
        # Verify template names follow expected pattern
        self.assertEqual(consumer_template, "kong_consumer_template.yaml")
        self.assertEqual(ingress_template, "kong_ingress_template.yaml")
        self.assertEqual(plugin_template, "kong_plugin_key_auth_template.yaml")
        self.assertEqual(secrets_template, "generic_secret_template.yaml")

    def test_manifest_types_consistency(self):
        """Test that manifest types are consistently defined"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Import manifest types
        from api.handlers.inference_gateway_handlers.kong_consumer_handler import manifest_type as consumer_manifest
        from api.handlers.inference_gateway_handlers.kong_ingress_handler import manifest_type as ingress_manifest
        from api.handlers.inference_gateway_handlers.kong_plugin_key_auth_handler import manifest_type as plugin_manifest
        from api.handlers.secrets_handler import manifest_type as secrets_manifest
        
        # Verify manifest types
        self.assertEqual(consumer_manifest, "deployment")
        self.assertEqual(ingress_manifest, "deployment")
        self.assertEqual(plugin_manifest, "deployment")
        self.assertEqual(secrets_manifest, "secret")

    @patch('api.handlers.inference_gateway_handler.SecretsCommissionHandler.handle_step')
    @patch('api.handlers.inference_gateway_handler.KongConsumerCommissionHandler.handle_step')
    @patch('api.handlers.inference_gateway_handler.KongPluginKeyAuthCommissionHandler.handle_step')
    @patch('api.handlers.inference_gateway_handler.KongIngressCommissionHandler.handle_step')
    def test_commission_handler_order_and_flow(self, mock_ingress, mock_plugin, mock_consumer, mock_secrets):
        """Test that commission handlers are called in the correct order"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks to track call order
        call_order = []
        
        def track_secrets_call(*args, **kwargs):
            call_order.append('secrets')
            return True
        
        def track_consumer_call(*args, **kwargs):
            call_order.append('consumer')
            return True
            
        def track_plugin_call(*args, **kwargs):
            call_order.append('plugin')
            return True
            
        def track_ingress_call(*args, **kwargs):
            call_order.append('ingress')
            return True
        
        mock_secrets.side_effect = track_secrets_call
        mock_consumer.side_effect = track_consumer_call
        mock_plugin.side_effect = track_plugin_call
        mock_ingress.side_effect = track_ingress_call
        
        # Setup digest
        self.cmd.is_using_inference_gateway.return_value = True
        
        result = InferenceGatewayCommissionHandler.handle_step(self.cmd)
        
        self.assertTrue(result)
        
        # Verify correct order: secrets -> consumer -> plugin -> ingress
        expected_order = ['secrets', 'consumer', 'plugin', 'ingress']
        self.assertEqual(call_order, expected_order)

    @patch('api.handlers.inference_gateway_handler.SecretsDecommissionHandler.handle_step')
    @patch('api.handlers.inference_gateway_handler.KongIngressDecommissionHandler.handle_step')
    @patch('api.handlers.inference_gateway_handler.KongPluginKeyAuthDecommissionHandler.handle_step')
    @patch('api.handlers.inference_gateway_handler.KongConsumerDecommissionHandler.handle_step')
    def test_decommission_handler_order_and_flow(self, mock_consumer, mock_plugin, mock_ingress, mock_secrets):
        """Test that decommission handlers are called in the correct reverse order"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks to track call order
        call_order = []
        
        def track_secrets_call(*args, **kwargs):
            call_order.append('secrets')
            return True
        
        def track_ingress_call(*args, **kwargs):
            call_order.append('ingress')
            return True
            
        def track_plugin_call(*args, **kwargs):
            call_order.append('plugin')
            return True
            
        def track_consumer_call(*args, **kwargs):
            call_order.append('consumer')
            return True
        
        mock_secrets.side_effect = track_secrets_call
        mock_ingress.side_effect = track_ingress_call
        mock_plugin.side_effect = track_plugin_call
        mock_consumer.side_effect = track_consumer_call
        
        # Setup digest
        self.cmd.is_using_inference_gateway.return_value = True
        
        result = InferenceGatewayDecommissionHandler.handle_step(self.cmd)
        
        self.assertTrue(result)
        
        # Verify correct reverse order: secrets -> ingress -> plugin -> consumer
        expected_order = ['secrets', 'ingress', 'plugin', 'consumer']
        self.assertEqual(call_order, expected_order)

    @patch('api.handlers.inference_gateway_handler.SecretsCommissionHandler.handle_step')
    @patch('api.handlers.inference_gateway_handler.KongConsumerCommissionHandler.handle_step')
    @patch('api.handlers.inference_gateway_handler.KongPluginKeyAuthCommissionHandler.handle_step')
    @patch('api.handlers.inference_gateway_handler.KongIngressCommissionHandler.handle_step')
    def test_commission_early_failure_stops_flow(self, mock_ingress, mock_plugin, mock_consumer, mock_secrets):
        """Test that early failure in commission flow stops subsequent handlers"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks - consumer fails, so plugin and ingress should not be called
        self.cmd.is_using_inference_gateway.return_value = True
        mock_secrets.return_value = True
        mock_consumer.return_value = False  # Fail here
        mock_plugin.return_value = True
        mock_ingress.return_value = True
        
        result = InferenceGatewayCommissionHandler.handle_step(self.cmd)
        
        self.assertFalse(result)
        
        # Verify only secrets and consumer were called
        mock_secrets.assert_called_once()
        mock_consumer.assert_called_once()
        mock_plugin.assert_not_called()
        mock_ingress.assert_not_called()

    @patch('api.handlers.inference_gateway_handler.SecretsDecommissionHandler.handle_step')
    @patch('api.handlers.inference_gateway_handler.KongIngressDecommissionHandler.handle_step')
    @patch('api.handlers.inference_gateway_handler.KongPluginKeyAuthDecommissionHandler.handle_step')
    @patch('api.handlers.inference_gateway_handler.KongConsumerDecommissionHandler.handle_step')
    def test_decommission_early_failure_stops_flow(self, mock_consumer, mock_plugin, mock_ingress, mock_secrets):
        """Test that early failure in decommission flow stops subsequent handlers"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Setup mocks - ingress fails, so plugin and consumer should not be called
        self.cmd.is_using_inference_gateway.return_value = True
        mock_secrets.return_value = True
        mock_ingress.return_value = False  # Fail here
        mock_plugin.return_value = True
        mock_consumer.return_value = True
        
        result = InferenceGatewayDecommissionHandler.handle_step(self.cmd)
        
        self.assertFalse(result)
        
        # Verify only secrets and ingress were called
        mock_secrets.assert_called_once()
        mock_ingress.assert_called_once()
        mock_plugin.assert_not_called()
        mock_consumer.assert_not_called()

    def test_commission_and_decommission_handler_state_consistency(self):
        """Test that commission and decommission handlers have consistent state behavior"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Test commission handler states
        commission_state = InferenceGatewayCommissionHandler.get_nominal_deployment_state(self.cmd)
        self.assertEqual(commission_state, Deployment.States.DEPLOYING)
        
        # Test decommission handler states
        decommission_state = InferenceGatewayDecommissionHandler.get_nominal_deployment_state(self.cmd)
        self.assertEqual(decommission_state, Deployment.States.UNDEPLOYING)
        
        # Test display names are consistent
        commission_name = InferenceGatewayCommissionHandler.get_display_name()
        decommission_name = InferenceGatewayDecommissionHandler.get_display_name()
        self.assertEqual(commission_name, decommission_name)
        self.assertEqual(commission_name, "inference_gateway")

    def test_digest_integration_with_handlers(self):
        """Test integration between Digest methods and handlers"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Create a real Digest instance for testing
        digest = Digest()
        
        # Test when inference gateway is not enabled
        with patch.object(digest, 'get_internals', return_value={}):
            self.assertFalse(digest.is_using_inference_gateway())
            self.assertFalse(digest.is_generic_secrets_enabled())
            self.assertFalse(digest.is_inference_gateway_external_endpoint_enabled())
        
        # Test when inference gateway is enabled with API key
        internals = {}
        params = {
            digest.inference_gateway_api_key: "test-key",
            digest.inference_gateway_model_name: "test-model"
        }
        digest.build_inference_gateway_internals(internals, params)
        
        with patch.object(digest, 'get_internals', return_value=internals):
            # Should be enabled since we built the internals but didn't set the enabled flag
            # The build method doesn't set the enabled flag, that's done elsewhere
            self.assertFalse(digest.is_using_inference_gateway())
            self.assertTrue(digest.is_generic_secrets_enabled())  # API key enables secrets
        
        # Test with full inference gateway setup
        internals[digest.inference_gateway_enabled] = True
        with patch.object(digest, 'get_internals', return_value=internals):
            self.assertTrue(digest.is_using_inference_gateway())
            self.assertTrue(digest.is_generic_secrets_enabled())

    def test_error_propagation_through_handlers(self):
        """Test that errors properly propagate through the handler chain"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Test exception in commission handler
        with patch('api.handlers.inference_gateway_handler.SecretsCommissionHandler.handle_step') as mock_secrets:
            mock_secrets.side_effect = Exception("Commission error")
            self.cmd.is_using_inference_gateway.return_value = True
            
            result = InferenceGatewayCommissionHandler.handle_step(self.cmd)
            
            self.assertFalse(result)
            # Verify error was logged
            self.cmd.add_log.assert_any_call("Inference gateway / error during deployment: Commission error")
        
        # Test exception in decommission handler
        with patch('api.handlers.inference_gateway_handler.SecretsDecommissionHandler.handle_step') as mock_secrets:
            mock_secrets.side_effect = Exception("Decommission error")
            self.cmd.is_using_inference_gateway.return_value = True
            
            result = InferenceGatewayDecommissionHandler.handle_step(self.cmd)
            
            self.assertFalse(result)
            # Verify error was logged
            self.cmd.add_log.assert_any_call("Inference gateway / error during decommission: Decommission error")

    def test_recipe_to_handler_commission_flow_with_api_key(self):
        """Test complete flow from recipe with API key through handler execution"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Create a recipe with inference gateway and API key
        recipe = {
            "recipe_mode": "service",
            "deployment_name": "test-inference-service",
            "recipe_image_uri": "test:latest",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.GPU.A10.1",
            "recipe_node_pool_size": 1,
            "recipe_inference_gateway": {
                "api_key": "test-secret-key",
                "url_path": "/api/models",
                "model_name": "test-model",
                "external_ingress_endpoint_enabled": True
            }
        }
        
        # Process the recipe to create digest
        from api.control_plane.digest import Digest
        digest = Digest()
        result = digest.accept_contract_recipe(recipe)
        
        self.assertEqual(len(result), 1)
        cmd = result[0]
        
        # Verify recipe processing worked correctly
        self.assertTrue(cmd.is_using_inference_gateway())
        self.assertTrue(cmd.is_generic_secrets_enabled())
        self.assertTrue(cmd.is_inference_gateway_external_endpoint_enabled())
        
        # Mock the individual handlers to track their calls
        with patch('api.handlers.inference_gateway_handler.SecretsCommissionHandler.handle_step') as mock_secrets, \
             patch('api.handlers.inference_gateway_handler.KongConsumerCommissionHandler.handle_step') as mock_consumer, \
             patch('api.handlers.inference_gateway_handler.KongPluginKeyAuthCommissionHandler.handle_step') as mock_plugin, \
             patch('api.handlers.inference_gateway_handler.KongIngressCommissionHandler.handle_step') as mock_ingress:
            
            # Configure mocks to return success
            mock_secrets.return_value = True
            mock_consumer.return_value = True
            mock_plugin.return_value = True
            mock_ingress.return_value = True
            
            # Execute the inference gateway commission handler
            result = InferenceGatewayCommissionHandler.handle_step(cmd)
            
            # Verify the commission completed successfully
            self.assertTrue(result)
            
            # Verify all handlers were called
            mock_secrets.assert_called_once_with(cmd)
            mock_consumer.assert_called_once_with(cmd)
            mock_plugin.assert_called_once_with(cmd)
            mock_ingress.assert_called_once_with(cmd)

    def test_recipe_to_handler_commission_flow_without_api_key(self):
        """Test complete flow from recipe without API key through handler execution"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Create a recipe with inference gateway but no API key
        recipe = {
            "recipe_mode": "service",
            "deployment_name": "test-inference-no-key",
            "recipe_image_uri": "test:latest",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.Standard2.1",
            "recipe_node_pool_size": 1,
            "recipe_inference_gateway": {
                "url_path": "/models",
                "model_name": "no-key-model"
            }
        }
        
        # Process the recipe to create digest
        from api.control_plane.digest import Digest
        digest = Digest()
        result = digest.accept_contract_recipe(recipe)
        
        self.assertEqual(len(result), 1)
        cmd = result[0]
        
        # Verify recipe processing worked correctly
        self.assertTrue(cmd.is_using_inference_gateway())
        self.assertFalse(cmd.is_generic_secrets_enabled())  # No API key
        self.assertFalse(cmd.is_inference_gateway_external_endpoint_enabled())
        
        # Mock the handlers - only ingress should be called since no API key
        with patch('api.handlers.inference_gateway_handler.SecretsCommissionHandler.handle_step') as mock_secrets, \
             patch('api.handlers.inference_gateway_handler.KongConsumerCommissionHandler.handle_step') as mock_consumer, \
             patch('api.handlers.inference_gateway_handler.KongPluginKeyAuthCommissionHandler.handle_step') as mock_plugin, \
             patch('api.handlers.inference_gateway_handler.KongIngressCommissionHandler.handle_step') as mock_ingress:
            
            # Configure mocks to return success (but secrets handler will not be called due to no API key)
            mock_secrets.return_value = True
            mock_consumer.return_value = True
            mock_plugin.return_value = True
            mock_ingress.return_value = True
            
            # Execute the inference gateway commission handler
            result = InferenceGatewayCommissionHandler.handle_step(cmd)
            
            # Verify the commission completed successfully
            self.assertTrue(result)
            
            # Verify all handlers were called (they handle their own internal logic for skipping)
            mock_secrets.assert_called_once_with(cmd)    # Called but returns True immediately (no API key)
            mock_consumer.assert_called_once_with(cmd)   # Called but returns True immediately (no API key)
            mock_plugin.assert_called_once_with(cmd)     # Called but returns True immediately (no API key)
            mock_ingress.assert_called_once_with(cmd)    # Called and processes ingress

    def test_recipe_to_handler_decommission_flow(self):
        """Test complete decommission flow from recipe through handler execution"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Create a recipe with full inference gateway configuration
        recipe = {
            "recipe_mode": "service",
            "deployment_name": "test-decommission-service",
            "recipe_image_uri": "test:latest",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.GPU.A10.1",
            "recipe_node_pool_size": 1,
            "recipe_inference_gateway": {
                "api_key": "decommission-key",
                "url_path": "/api/models",
                "model_name": "decommission-model"
            }
        }
        
        # Process the recipe to create digest
        from api.control_plane.digest import Digest
        digest = Digest()
        result = digest.accept_contract_recipe(recipe)
        
        self.assertEqual(len(result), 1)
        cmd = result[0]
        
        # Verify recipe processing worked correctly
        self.assertTrue(cmd.is_using_inference_gateway())
        self.assertTrue(cmd.is_generic_secrets_enabled())
        
        # Mock the decommission handlers to track their calls
        with patch('api.handlers.inference_gateway_handler.SecretsDecommissionHandler.handle_step') as mock_secrets, \
             patch('api.handlers.inference_gateway_handler.KongConsumerDecommissionHandler.handle_step') as mock_consumer, \
             patch('api.handlers.inference_gateway_handler.KongPluginKeyAuthDecommissionHandler.handle_step') as mock_plugin, \
             patch('api.handlers.inference_gateway_handler.KongIngressDecommissionHandler.handle_step') as mock_ingress:
            
            # Configure mocks to return success
            mock_secrets.return_value = True
            mock_consumer.return_value = True
            mock_plugin.return_value = True
            mock_ingress.return_value = True
            
            # Execute the inference gateway decommission handler
            result = InferenceGatewayDecommissionHandler.handle_step(cmd)
            
            # Verify the decommission completed successfully
            self.assertTrue(result)
            
            # Verify all handlers were called in correct reverse order
            mock_secrets.assert_called_once_with(cmd)
            mock_ingress.assert_called_once_with(cmd)
            mock_plugin.assert_called_once_with(cmd)
            mock_consumer.assert_called_once_with(cmd)

    def test_recipe_without_inference_gateway_handler_path(self):
        """Test handler path when recipe has no inference gateway configuration"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Create a regular recipe without inference gateway
        recipe = {
            "recipe_mode": "service",
            "deployment_name": "regular-service",
            "recipe_image_uri": "test:latest",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.Standard2.1",
            "recipe_node_pool_size": 1
        }
        
        # Process the recipe to create digest
        from api.control_plane.digest import Digest
        digest = Digest()
        result = digest.accept_contract_recipe(recipe)
        
        self.assertEqual(len(result), 1)
        cmd = result[0]
        
        # Verify no inference gateway configuration
        self.assertFalse(cmd.is_using_inference_gateway())
        self.assertFalse(cmd.is_generic_secrets_enabled())
        
        # Execute the inference gateway handlers - should skip all processing
        commission_result = InferenceGatewayCommissionHandler.handle_step(cmd)
        decommission_result = InferenceGatewayDecommissionHandler.handle_step(cmd)
        
        # Both should return True (success) but skip processing
        self.assertTrue(commission_result)
        self.assertTrue(decommission_result)

    def test_deployment_group_recipe_to_handler_flow(self):
        """Test complete flow from deployment group recipe through handler execution"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Create a deployment group with mixed inference gateway configurations
        contract = {
            "deployment_group": {
                "name": "mixed-inference-group",
                "deployments": [
                    {
                        "name": "database",
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "postgres-db",
                            "recipe_image_uri": "postgres:13",
                            "recipe_container_port": "5432",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.Standard2.1",
                            "recipe_node_pool_size": 1
                            # No inference gateway
                        }
                    },
                    {
                        "name": "inference_service",
                        "depends_on": ["database"],
                        "recipe": {
                            "recipe_mode": "service",
                            "deployment_name": "inference-api",
                            "recipe_image_uri": "inference:latest",
                            "recipe_container_port": "8000",
                            "recipe_replica_count": 1,
                            "recipe_node_shape": "VM.GPU.A10.1",
                            "recipe_node_pool_size": 1,
                            "recipe_inference_gateway": {
                                "api_key": "group-inference-key",
                                "url_path": "/group/models",
                                "model_name": "group-model"
                            }
                        }
                    }
                ]
            }
        }
        
        # Process the deployment group to create digests
        from api.control_plane.digest import Digest
        digest = Digest()
        result = digest.accept_contract_recipe(contract)
        
        self.assertEqual(len(result), 2)
        
        db_cmd = result[0]
        inference_cmd = result[1]
        
        # Verify database has no inference gateway
        self.assertFalse(db_cmd.is_using_inference_gateway())
        self.assertFalse(db_cmd.is_generic_secrets_enabled())
        
        # Verify inference service has inference gateway
        self.assertTrue(inference_cmd.is_using_inference_gateway())
        self.assertTrue(inference_cmd.is_generic_secrets_enabled())
        
        # Test handler execution for database (should skip)
        db_commission_result = InferenceGatewayCommissionHandler.handle_step(db_cmd)
        self.assertTrue(db_commission_result)  # Should skip and return True
        
        # Test handler execution for inference service (should process)
        with patch('api.handlers.inference_gateway_handler.SecretsCommissionHandler.handle_step') as mock_secrets, \
             patch('api.handlers.inference_gateway_handler.KongConsumerCommissionHandler.handle_step') as mock_consumer, \
             patch('api.handlers.inference_gateway_handler.KongPluginKeyAuthCommissionHandler.handle_step') as mock_plugin, \
             patch('api.handlers.inference_gateway_handler.KongIngressCommissionHandler.handle_step') as mock_ingress:
            
            # Configure mocks to return success
            mock_secrets.return_value = True
            mock_consumer.return_value = True
            mock_plugin.return_value = True
            mock_ingress.return_value = True
            
            # Execute the inference gateway commission handler
            inference_commission_result = InferenceGatewayCommissionHandler.handle_step(inference_cmd)
            
            # Verify the commission completed successfully
            self.assertTrue(inference_commission_result)
            
            # Verify all handlers were called for inference service
            mock_secrets.assert_called_once_with(inference_cmd)
            mock_consumer.assert_called_once_with(inference_cmd)
            mock_plugin.assert_called_once_with(inference_cmd)
            mock_ingress.assert_called_once_with(inference_cmd)

    def test_recipe_to_handler_partial_failure_recovery(self):
        """Test handler behavior when some ClusterInterface operations fail"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Create a recipe with inference gateway
        recipe = {
            "recipe_mode": "service",
            "deployment_name": "failure-test-service",
            "recipe_image_uri": "test:latest",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.GPU.A10.1",
            "recipe_node_pool_size": 1,
            "recipe_inference_gateway": {
                "api_key": "failure-test-key",
                "model_name": "failure-test-model"
            }
        }
        
        # Process the recipe to create digest
        from api.control_plane.digest import Digest
        digest = Digest()
        result = digest.accept_contract_recipe(recipe)
        
        self.assertEqual(len(result), 1)
        cmd = result[0]
        
        # Test scenario where secrets handler fails
        with patch('api.handlers.inference_gateway_handler.SecretsCommissionHandler.handle_step') as mock_secrets:
            mock_secrets.return_value = False  # Simulate failure
            
            result = InferenceGatewayCommissionHandler.handle_step(cmd)
            
            # Should return False and stop at secrets
            self.assertFalse(result)
            mock_secrets.assert_called_once_with(cmd)
        
        # Test scenario where consumer handler fails
        with patch('api.handlers.inference_gateway_handler.SecretsCommissionHandler.handle_step') as mock_secrets, \
             patch('api.handlers.inference_gateway_handler.KongConsumerCommissionHandler.handle_step') as mock_consumer:
            
            mock_secrets.return_value = True  # Success
            mock_consumer.return_value = False  # Failure
            
            result = InferenceGatewayCommissionHandler.handle_step(cmd)
            
            # Should return False and stop at consumer
            self.assertFalse(result)
            mock_secrets.assert_called_once_with(cmd)
            mock_consumer.assert_called_once_with(cmd)

    def test_recipe_with_complex_configuration_handler_flow(self):
        """Test handler flow with complex recipe configuration including other features"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Create a complex recipe with inference gateway and other features
        recipe = {
            "recipe_mode": "service",
            "deployment_name": "complex-inference-service",
            "recipe_image_uri": "complex:latest",
            "recipe_container_port": "8000",
            "recipe_replica_count": 1,
            "recipe_node_shape": "VM.GPU.A10.1",
            "recipe_node_pool_size": 1,
            "recipe_inference_gateway": {
                "api_key": "complex-service-key",
                "url_path": "/complex/models",
                "model_name": "complex-model",
                "external_ingress_endpoint_enabled": True
            },
            "recipe_pod_autoscaling_params": {
                "min_replicas": 1,
                "max_replicas": 5,
                "target_cpu_utilization_percentage": 80
            },
            "recipe_container_env": [
                {"key": "MODEL_PATH", "value": "/models"},
                {"key": "API_TIMEOUT", "value": "30"}
            ],
            "recipe_node_labels": {
                "workload": "inference",
                "tier": "production"
            }
        }
        
        # Process the recipe to create digest
        from api.control_plane.digest import Digest
        digest = Digest()
        result = digest.accept_contract_recipe(recipe)
        
        self.assertEqual(len(result), 1)
        cmd = result[0]
        
        # Verify all features were processed correctly
        self.assertTrue(cmd.is_using_inference_gateway())
        self.assertTrue(cmd.is_generic_secrets_enabled())
        self.assertTrue(cmd.is_inference_gateway_external_endpoint_enabled())
        
        # Verify other features are also enabled
        internals = cmd.get_internals()
        self.assertTrue(internals.get('recipe_pod_autoscaling_enabled', False))
        self.assertIn('recipe_node_labels', internals)
        
        # Test that inference gateway handlers work alongside other features
        with patch('api.handlers.inference_gateway_handler.SecretsCommissionHandler.handle_step') as mock_secrets, \
             patch('api.handlers.inference_gateway_handler.KongConsumerCommissionHandler.handle_step') as mock_consumer, \
             patch('api.handlers.inference_gateway_handler.KongPluginKeyAuthCommissionHandler.handle_step') as mock_plugin, \
             patch('api.handlers.inference_gateway_handler.KongIngressCommissionHandler.handle_step') as mock_ingress:
            
            # Configure mocks to return success
            mock_secrets.return_value = True
            mock_consumer.return_value = True
            mock_plugin.return_value = True
            mock_ingress.return_value = True
            
            # Execute the inference gateway commission handler
            result = InferenceGatewayCommissionHandler.handle_step(cmd)
            
            # Verify successful execution
            self.assertTrue(result)
            
            # Verify all inference gateway handlers were called
            mock_secrets.assert_called_once_with(cmd)
            mock_consumer.assert_called_once_with(cmd)
            mock_plugin.assert_called_once_with(cmd)
            mock_ingress.assert_called_once_with(cmd)
            
            # Verify inference gateway internals are correctly accessible
            gateway_config = internals[cmd.inference_gateway]
            self.assertEqual(gateway_config[cmd.inference_gateway_api_key], "complex-service-key")
            self.assertEqual(gateway_config[cmd.inference_gateway_url_path], "/complex/models")
            self.assertEqual(gateway_config[cmd.inference_gateway_model_name], "complex-model")
            self.assertTrue(gateway_config[cmd.inference_gateway_external_endpoint_enabled])
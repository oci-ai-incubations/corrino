import logging
import os
from unittest import TestCase
from unittest.mock import Mock, patch, MagicMock

from api.control_plane.exporter.abstract_exporter import AbstractExporter
from api.control_plane.exporter.internal_dns_name import InternalDnsNameExporter
from api.control_plane.exporter.service_url import ServiceUrlExporter
from api.control_plane.exporter.export_collector import ExportCollector
from api.exceptions import ExportingVariableError, ExportHandlerNotFoundError

logger = logging.getLogger("test")


class AbstractExporterTests(TestCase):
    """Test the AbstractExporter base class"""

    def test_cannot_instantiate_abstract_exporter(self):
        """Test that AbstractExporter cannot be instantiated directly"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        with self.assertRaises(TypeError):
            AbstractExporter()

    def test_abstract_methods_are_defined(self):
        """Test that all required abstract methods are defined"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Check that the abstract methods exist
        self.assertTrue(hasattr(AbstractExporter, 'extract'))
        self.assertTrue(hasattr(AbstractExporter, 'get_export_type'))
        
        # Check they are marked as abstract
        self.assertTrue(getattr(AbstractExporter.extract, '__isabstractmethod__', False))
        self.assertTrue(getattr(AbstractExporter.get_export_type, '__isabstractmethod__', False))

    def test_concrete_implementation_must_implement_abstract_methods(self):
        """Test that concrete implementations must implement all abstract methods"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Test class missing extract method
        class IncompleteExporter1(AbstractExporter):
            @classmethod
            def get_export_type(cls) -> str:
                return "test"
        
        with self.assertRaises(TypeError):
            IncompleteExporter1()
        
        # Test class missing get_export_type method
        class IncompleteExporter2(AbstractExporter):
            @classmethod
            def extract(cls, completed_command) -> str:
                return "test"
        
        with self.assertRaises(TypeError):
            IncompleteExporter2()


class InternalDnsNameExporterTests(TestCase):
    """Test the InternalDnsNameExporter class"""

    def setUp(self):
        """Set up test fixtures"""
        self.mock_command = Mock()
        self.mock_command.get_canonical_name.return_value = "test-deployment"
        self.mock_command.get_sub_deployment_name.return_value = "test-service"

    def test_get_export_type(self):
        """Test that get_export_type returns correct value"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        export_type = InternalDnsNameExporter.get_export_type()
        self.assertEqual(export_type, "internal_dns_name")

    @patch('api.control_plane.exporter.internal_dns_name.ExportCollector.get_deployed_resources')
    @patch('api.control_plane.exporter.internal_dns_name.KubernetesDao.get_service_status')
    def test_extract_valid_service(self, mock_get_service, mock_get_resources):
        """Test extracting DNS name from valid service"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock service resource
        mock_get_resources.return_value = [
            {'name': 'test-service', 'namespace': 'default', 'kind': 'Service'}
        ]
        
        # Mock Kubernetes service
        mock_service = Mock()
        mock_service.spec.type = 'ClusterIP'
        mock_get_service.return_value = mock_service
        
        result = InternalDnsNameExporter.extract(self.mock_command)
        
        expected = "test-service.default.svc.cluster.local"
        self.assertEqual(result, expected)
        mock_get_service.assert_called_once_with(name='test-service', namespace='default')

    @patch('api.control_plane.exporter.internal_dns_name.ExportCollector.get_deployed_resources')
    @patch('api.control_plane.exporter.internal_dns_name.KubernetesDao.get_service_status')
    def test_extract_valid_service_custom_namespace(self, mock_get_service, mock_get_resources):
        """Test extracting DNS name from service in custom namespace"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock service resource with custom namespace
        mock_get_resources.return_value = [
            {'name': 'api-service', 'namespace': 'production', 'kind': 'Service'}
        ]
        
        # Mock Kubernetes service
        mock_service = Mock()
        mock_service.spec.type = 'NodePort'
        mock_get_service.return_value = mock_service
        
        result = InternalDnsNameExporter.extract(self.mock_command)
        
        expected = "api-service.production.svc.cluster.local"
        self.assertEqual(result, expected)

    @patch('api.control_plane.exporter.internal_dns_name.ExportCollector.get_deployed_resources')
    @patch('api.control_plane.exporter.internal_dns_name.KubernetesDao.get_service_status')
    @patch.dict(os.environ, {'CLUSTER_DOMAIN': 'custom.local'})
    def test_extract_custom_cluster_domain(self, mock_get_service, mock_get_resources):
        """Test extracting DNS name with custom cluster domain"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        mock_get_resources.return_value = [
            {'name': 'test-service', 'namespace': 'default', 'kind': 'Service'}
        ]
        
        mock_service = Mock()
        mock_service.spec.type = 'LoadBalancer'
        mock_get_service.return_value = mock_service
        
        result = InternalDnsNameExporter.extract(self.mock_command)
        
        expected = "test-service.default.svc.custom.local"
        self.assertEqual(result, expected)

    @patch('api.control_plane.exporter.internal_dns_name.ExportCollector.get_deployed_resources')
    def test_extract_no_service_resources(self, mock_get_resources):
        """Test extract with no service resources found"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        mock_get_resources.return_value = []
        
        with self.assertRaises(ExportingVariableError) as context:
            InternalDnsNameExporter.extract(self.mock_command)
        
        self.assertIn("No internal DNS name found", str(context.exception))

    @patch('api.control_plane.exporter.internal_dns_name.ExportCollector.get_deployed_resources')
    @patch('api.control_plane.exporter.internal_dns_name.KubernetesDao.get_service_status')
    def test_extract_service_not_found_in_kubernetes(self, mock_get_service, mock_get_resources):
        """Test extract when service is not found in Kubernetes"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        mock_get_resources.return_value = [
            {'name': 'missing-service', 'namespace': 'default', 'kind': 'Service'}
        ]
        
        mock_get_service.side_effect = Exception("Service not found")
        
        with self.assertRaises(ExportingVariableError) as context:
            InternalDnsNameExporter.extract(self.mock_command)
        
        self.assertIn("Error extracting internal DNS name", str(context.exception))

    @patch('api.control_plane.exporter.internal_dns_name.ExportCollector.get_deployed_resources')
    @patch('api.control_plane.exporter.internal_dns_name.KubernetesDao.get_service_status')
    def test_extract_invalid_service_type(self, mock_get_service, mock_get_resources):
        """Test extract with invalid service type"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        mock_get_resources.return_value = [
            {'name': 'test-service', 'namespace': 'default', 'kind': 'Service'}
        ]
        
        # Mock service with unsupported type
        mock_service = Mock()
        mock_service.spec.type = 'ExternalName'  # Not supported
        mock_get_service.return_value = mock_service
        
        with self.assertRaises(ExportingVariableError) as context:
            InternalDnsNameExporter.extract(self.mock_command)
        
        self.assertIn("No internal DNS name found", str(context.exception))

    @patch('api.control_plane.exporter.internal_dns_name.ExportCollector.get_deployed_resources')
    @patch('api.control_plane.exporter.internal_dns_name.KubernetesDao.get_service_status')
    def test_extract_service_without_spec(self, mock_get_service, mock_get_resources):
        """Test extract with service that has no spec"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        mock_get_resources.return_value = [
            {'name': 'test-service', 'namespace': 'default', 'kind': 'Service'}
        ]
        
        # Mock service without spec
        mock_service = Mock()
        mock_service.spec = None
        mock_get_service.return_value = mock_service
        
        with self.assertRaises(ExportingVariableError) as context:
            InternalDnsNameExporter.extract(self.mock_command)
        
        self.assertIn("No internal DNS name found", str(context.exception))


class ServiceUrlExporterTests(TestCase):
    """Test the ServiceUrlExporter class"""

    def setUp(self):
        """Set up test fixtures"""
        self.mock_command = Mock()
        self.mock_command.get_canonical_name.return_value = "test-deployment"
        self.mock_command.get_sub_deployment_name.return_value = "test-service"
        self.mock_command.get_service_endpoint.return_value = None

    def test_get_export_type(self):
        """Test that get_export_type returns correct value"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        export_type = ServiceUrlExporter.get_export_type()
        self.assertEqual(export_type, "service_url")

    @patch('api.control_plane.exporter.service_url.ExportCollector.get_deployed_resources')
    @patch('api.control_plane.exporter.service_url.KubernetesDao.get_ingress')
    def test_extract_from_ingress(self, mock_get_ingress, mock_get_resources):
        """Test extracting service URL from Ingress"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock ingress resource
        mock_get_resources.side_effect = [
            [{'name': 'test-ingress', 'namespace': 'default', 'kind': 'Ingress'}],  # ingress context
            []  # service context
        ]
        
        # Mock Kubernetes ingress
        mock_ingress = Mock()
        mock_ingress.spec.rules = [Mock()]
        mock_ingress.spec.rules[0].host = "api.example.com"
        mock_get_ingress.return_value = mock_ingress
        
        result = ServiceUrlExporter.extract(self.mock_command)
        
        expected = "http://api.example.com"
        self.assertEqual(result, expected)

    @patch('api.control_plane.exporter.service_url.ExportCollector.get_deployed_resources')
    @patch('api.control_plane.exporter.service_url.KubernetesDao.get_service_status')
    def test_extract_from_load_balancer_service(self, mock_get_service, mock_get_resources):
        """Test extracting service URL from LoadBalancer service"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock service resource (no ingress)
        mock_get_resources.side_effect = [
            [],  # ingress context
            [{'name': 'test-service', 'namespace': 'default', 'kind': 'Service'}]  # service context
        ]
        
        # Mock LoadBalancer service
        mock_service = Mock()
        mock_service.spec.type = 'LoadBalancer'
        mock_service.spec.ports = [Mock()]
        mock_service.spec.ports[0].port = 8080
        mock_service.status.load_balancer.ingress = [Mock()]
        mock_service.status.load_balancer.ingress[0].ip = "203.0.113.1"
        mock_get_service.return_value = mock_service
        
        result = ServiceUrlExporter.extract(self.mock_command)
        
        expected = "http://203.0.113.1:8080"
        self.assertEqual(result, expected)

    @patch('api.control_plane.exporter.service_url.ExportCollector.get_deployed_resources')
    def test_extract_from_service_endpoint_fallback(self, mock_get_resources):
        """Test extracting service URL from service endpoint fallback"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # No ingress or load balancer services
        mock_get_resources.return_value = []
        
        # Mock service endpoint fallback
        self.mock_command.get_service_endpoint.return_value = "internal-service:8000"
        
        result = ServiceUrlExporter.extract(self.mock_command)
        
        expected = "http://internal-service:8000"
        self.assertEqual(result, expected)

    @patch('api.control_plane.exporter.service_url.ExportCollector.get_deployed_resources')
    def test_extract_no_service_url_found(self, mock_get_resources):
        """Test extract when no service URL can be found"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # No resources found
        mock_get_resources.return_value = []
        
        # No service endpoint either
        self.mock_command.get_service_endpoint.return_value = None
        
        with self.assertRaises(ExportingVariableError) as context:
            ServiceUrlExporter.extract(self.mock_command)
        
        self.assertIn("No service URL found", str(context.exception))

    @patch('api.control_plane.exporter.service_url.ExportCollector.get_deployed_resources')
    @patch('api.control_plane.exporter.service_url.KubernetesDao.get_ingress')
    def test_extract_ingress_without_host(self, mock_get_ingress, mock_get_resources):
        """Test extract from ingress without host"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        mock_get_resources.side_effect = [
            [{'name': 'test-ingress', 'namespace': 'default', 'kind': 'Ingress'}],
            []
        ]
        
        # Mock ingress without host
        mock_ingress = Mock()
        mock_ingress.spec.rules = [Mock()]
        mock_ingress.spec.rules[0].host = None
        mock_get_ingress.return_value = mock_ingress
        
        self.mock_command.get_service_endpoint.return_value = None
        
        with self.assertRaises(ExportingVariableError) as context:
            ServiceUrlExporter.extract(self.mock_command)
        
        self.assertIn("No service URL found", str(context.exception))

    @patch('api.control_plane.exporter.service_url.ExportCollector.get_deployed_resources')
    @patch('api.control_plane.exporter.service_url.KubernetesDao.get_service_status')
    def test_extract_load_balancer_without_external_ip(self, mock_get_service, mock_get_resources):
        """Test extract from LoadBalancer without external IP"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        mock_get_resources.side_effect = [
            [],  # no ingress
            [{'name': 'test-service', 'namespace': 'default', 'kind': 'Service'}]
        ]
        
        # Mock LoadBalancer service without external IP
        mock_service = Mock()
        mock_service.spec.type = 'LoadBalancer'
        mock_service.status.load_balancer.ingress = [Mock()]
        mock_service.status.load_balancer.ingress[0].ip = None
        mock_get_service.return_value = mock_service
        
        self.mock_command.get_service_endpoint.return_value = None
        
        with self.assertRaises(ExportingVariableError) as context:
            ServiceUrlExporter.extract(self.mock_command)
        
        self.assertIn("No service URL found", str(context.exception))

    @patch('api.control_plane.exporter.service_url.ExportCollector.get_deployed_resources')
    @patch('api.control_plane.exporter.service_url.KubernetesDao.get_ingress')
    def test_extract_ingress_exception_handling(self, mock_get_ingress, mock_get_resources):
        """Test extract handles ingress exceptions gracefully"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        mock_get_resources.side_effect = [
            [{'name': 'test-ingress', 'namespace': 'default', 'kind': 'Ingress'}],
            []
        ]
        
        # Mock ingress exception
        mock_get_ingress.side_effect = Exception("Ingress error")
        
        self.mock_command.get_service_endpoint.return_value = None
        
        with self.assertRaises(ExportingVariableError) as context:
            ServiceUrlExporter.extract(self.mock_command)
        
        self.assertIn("No service URL found", str(context.exception))


class ExportCollectorTests(TestCase):
    """Test the ExportCollector class"""

    def setUp(self):
        """Set up test fixtures"""
        # Clear any existing handlers
        ExportCollector._handlers = {}
        
        self.mock_command = Mock()
        self.mock_command.get_sub_deployment_name.return_value = "test-service"
        self.mock_command.get_key.return_value = "test-deployment-key"

    def tearDown(self):
        """Clean up after tests"""
        # Reset handlers to original state
        ExportCollector._handlers = {}
        from api.control_plane.exporter import ServiceUrlExporter, InternalDnsNameExporter
        ExportCollector.register_exporter(ServiceUrlExporter)
        ExportCollector.register_exporter(InternalDnsNameExporter)

    def test_register_exporter(self):
        """Test registering an exporter class"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        class TestExporter(AbstractExporter):
            @classmethod
            def get_export_type(cls) -> str:
                return "test_export"
            
            @classmethod
            def extract(cls, completed_command) -> str:
                return "test_value"
        
        ExportCollector.register_exporter(TestExporter)
        
        self.assertIn("test_export", ExportCollector._handlers)
        self.assertEqual(ExportCollector._handlers["test_export"], TestExporter)

    @patch('api.control_plane.exporter.export_collector.Deployment.objects.get')
    def test_collect_deployment_exports_success(self, mock_get_deployment):
        """Test successful collection of deployment exports"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock deployment
        mock_deployment = Mock()
        mock_deployment.is_ready_for_dependents.return_value = True
        mock_get_deployment.return_value = mock_deployment
        
        # Mock exporter
        class MockExporter(AbstractExporter):
            @classmethod
            def get_export_type(cls) -> str:
                return "mock_export"
            
            @classmethod
            def extract(cls, completed_command) -> str:
                return "mock_value"
        
        ExportCollector.register_exporter(MockExporter)
        
        # Mock command with exports
        self.mock_command.get_sub_deployment_exports.return_value = ["mock_export"]
        
        result = ExportCollector.collect_deployment_exports(self.mock_command)
        
        expected = {"mock_export": "mock_value"}
        self.assertEqual(result, expected)

    def test_collect_deployment_exports_no_exports_declared(self):
        """Test collection when no exports are declared"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        self.mock_command.get_sub_deployment_exports.return_value = None
        
        result = ExportCollector.collect_deployment_exports(self.mock_command)
        
        self.assertEqual(result, {})

    def test_collect_deployment_exports_empty_exports(self):
        """Test collection with empty exports list"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        self.mock_command.get_sub_deployment_exports.return_value = []
        
        result = ExportCollector.collect_deployment_exports(self.mock_command)
        
        self.assertEqual(result, {})

    @patch('api.control_plane.exporter.export_collector.Deployment.objects.get')
    def test_collect_deployment_exports_missing_handler(self, mock_get_deployment):
        """Test collection with missing export handler"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock deployment
        mock_deployment = Mock()
        mock_deployment.is_ready_for_dependents.return_value = True
        mock_get_deployment.return_value = mock_deployment
        
        self.mock_command.get_sub_deployment_exports.return_value = ["nonexistent_export"]
        
        with self.assertRaises(ExportHandlerNotFoundError) as context:
            ExportCollector.collect_deployment_exports(self.mock_command)
        
        self.assertIn("No handler registered for export type: nonexistent_export", str(context.exception))

    @patch('api.control_plane.exporter.export_collector.Deployment.objects.get')
    def test_collect_deployment_exports_handler_exception(self, mock_get_deployment):
        """Test collection when handler raises exception"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock deployment
        mock_deployment = Mock()
        mock_deployment.is_ready_for_dependents.return_value = True
        mock_get_deployment.return_value = mock_deployment
        
        class FailingExporter(AbstractExporter):
            @classmethod
            def get_export_type(cls) -> str:
                return "failing_export"
            
            @classmethod
            def extract(cls, completed_command) -> str:
                raise Exception("Extraction failed")
        
        ExportCollector.register_exporter(FailingExporter)
        self.mock_command.get_sub_deployment_exports.return_value = ["failing_export"]
        
        with self.assertRaises(ExportingVariableError) as context:
            ExportCollector.collect_deployment_exports(self.mock_command)
        
        self.assertIn("Error extracting failing_export", str(context.exception))

    @patch('api.control_plane.exporter.export_collector.Deployment.objects.get')
    def test_collect_deployment_exports_empty_value(self, mock_get_deployment):
        """Test collection when exporter returns empty value"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock deployment
        mock_deployment = Mock()
        mock_deployment.is_ready_for_dependents.return_value = True
        mock_get_deployment.return_value = mock_deployment
        
        class EmptyExporter(AbstractExporter):
            @classmethod
            def get_export_type(cls) -> str:
                return "empty_export"
            
            @classmethod
            def extract(cls, completed_command) -> str:
                return ""
        
        ExportCollector.register_exporter(EmptyExporter)
        self.mock_command.get_sub_deployment_exports.return_value = ["empty_export"]
        
        with self.assertRaises(ExportingVariableError) as context:
            ExportCollector.collect_deployment_exports(self.mock_command)
        
        self.assertIn("Export empty_export declared but could not extract value", str(context.exception))

    @patch('api.control_plane.exporter.export_collector.Deployment.objects.get')
    def test_collect_deployment_exports_multiple_exports(self, mock_get_deployment):
        """Test collection with multiple exports"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock deployment
        mock_deployment = Mock()
        mock_deployment.is_ready_for_dependents.return_value = True
        mock_get_deployment.return_value = mock_deployment
        
        class Exporter1(AbstractExporter):
            @classmethod
            def get_export_type(cls) -> str:
                return "export1"
            
            @classmethod
            def extract(cls, completed_command) -> str:
                return "value1"
        
        class Exporter2(AbstractExporter):
            @classmethod
            def get_export_type(cls) -> str:
                return "export2"
            
            @classmethod
            def extract(cls, completed_command) -> str:
                return "value2"
        
        ExportCollector.register_exporter(Exporter1)
        ExportCollector.register_exporter(Exporter2)
        self.mock_command.get_sub_deployment_exports.return_value = ["export1", "export2"]
        
        result = ExportCollector.collect_deployment_exports(self.mock_command)
        
        expected = {"export1": "value1", "export2": "value2"}
        self.assertEqual(result, expected)

    def test_get_deployed_resources_success(self):
        """Test successful retrieval of deployed resources"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        mock_resources = [
            {'name': 'service1', 'kind': 'Service'},
            {'name': 'deployment1', 'kind': 'Deployment'},
            {'name': 'service2', 'kind': 'Service'}
        ]
        
        mock_command = Mock()
        mock_command.get_context_data.return_value = mock_resources
        
        result = ExportCollector.get_deployed_resources(mock_command, "test_context")
        
        self.assertEqual(result, mock_resources)
        mock_command.get_context_data.assert_called_once_with(context_key="test_context", data_key='resources')

    def test_get_deployed_resources_with_kind_filter(self):
        """Test retrieval of deployed resources with kind filter"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        mock_resources = [
            {'name': 'service1', 'kind': 'Service'},
            {'name': 'deployment1', 'kind': 'Deployment'},
            {'name': 'service2', 'kind': 'Service'}
        ]
        
        mock_command = Mock()
        mock_command.get_context_data.return_value = mock_resources
        
        result = ExportCollector.get_deployed_resources(mock_command, "test_context", "Service")
        
        expected = [
            {'name': 'service1', 'kind': 'Service'},
            {'name': 'service2', 'kind': 'Service'}
        ]
        self.assertEqual(result, expected)

    def test_get_deployed_resources_no_resources(self):
        """Test retrieval when no resources are found"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        mock_command = Mock()
        mock_command.get_context_data.return_value = None
        
        result = ExportCollector.get_deployed_resources(mock_command, "test_context")
        
        self.assertEqual(result, [])

    def test_get_deployed_resources_empty_list(self):
        """Test retrieval when empty resources list is returned"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        mock_command = Mock()
        mock_command.get_context_data.return_value = []
        
        result = ExportCollector.get_deployed_resources(mock_command, "test_context")
        
        self.assertEqual(result, [])

    def test_get_deployed_resources_exception(self):
        """Test retrieval when get_context_data raises exception"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        mock_command = Mock()
        mock_command.get_context_data.side_effect = Exception("Context error")
        
        result = ExportCollector.get_deployed_resources(mock_command, "test_context")
        
        # Should return empty list and log debug message
        self.assertEqual(result, [])


class ExportErrorHandlingTests(TestCase):
    """Comprehensive tests for error handling in the export system"""

    def setUp(self):
        """Set up test fixtures"""
        # Clear any existing handlers
        ExportCollector._handlers = {}
        
        self.mock_command = Mock()
        self.mock_command.get_sub_deployment_name.return_value = "error-test-service"
        self.mock_command.get_key.return_value = "error-test-key"

    def tearDown(self):
        """Clean up after tests"""
        # Reset handlers to original state
        ExportCollector._handlers = {}
        from api.control_plane.exporter import ServiceUrlExporter, InternalDnsNameExporter
        ExportCollector.register_exporter(ServiceUrlExporter)
        ExportCollector.register_exporter(InternalDnsNameExporter)

    # --- ExportHandlerNotFoundError Tests ---

    @patch('api.control_plane.exporter.export_collector.Deployment.objects.get')
    def test_multiple_missing_handlers(self, mock_get_deployment):
        """Test collection with multiple missing export handlers"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock deployment
        mock_deployment = Mock()
        mock_deployment.is_ready_for_dependents.return_value = True
        mock_get_deployment.return_value = mock_deployment
        
        # First missing handler should raise error immediately
        self.mock_command.get_sub_deployment_exports.return_value = ["missing_export1", "missing_export2"]
        
        with self.assertRaises(ExportHandlerNotFoundError) as context:
            ExportCollector.collect_deployment_exports(self.mock_command)
        
        self.assertIn("No handler registered for export type: missing_export1", str(context.exception))

    @patch('api.control_plane.exporter.export_collector.Deployment.objects.get')
    def test_mixed_valid_invalid_handlers(self, mock_get_deployment):
        """Test collection with mix of valid and invalid export handlers"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock deployment
        mock_deployment = Mock()
        mock_deployment.is_ready_for_dependents.return_value = True
        mock_get_deployment.return_value = mock_deployment
        
        # Register one valid handler
        class ValidExporter(AbstractExporter):
            @classmethod
            def get_export_type(cls) -> str:
                return "valid_export"
            
            @classmethod
            def extract(cls, completed_command) -> str:
                return "valid_value"
        
        ExportCollector.register_exporter(ValidExporter)
        
        # Request valid export first, then invalid - should fail on invalid
        self.mock_command.get_sub_deployment_exports.return_value = ["valid_export", "invalid_export"]
        
        with self.assertRaises(ExportHandlerNotFoundError) as context:
            ExportCollector.collect_deployment_exports(self.mock_command)
        
        self.assertIn("No handler registered for export type: invalid_export", str(context.exception))

    def test_handler_registry_state_consistency(self):
        """Test that handler registry maintains consistency across operations"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Start with empty registry
        self.assertEqual(len(ExportCollector._handlers), 0)
        
        # Register a handler
        class TestExporter(AbstractExporter):
            @classmethod
            def get_export_type(cls) -> str:
                return "test_export"
            
            @classmethod
            def extract(cls, completed_command) -> str:
                return "test_value"
        
        ExportCollector.register_exporter(TestExporter)
        self.assertEqual(len(ExportCollector._handlers), 1)
        self.assertIn("test_export", ExportCollector._handlers)
        
        # Verify handler is callable
        self.assertEqual(ExportCollector._handlers["test_export"], TestExporter)

    # --- ExportingVariableError Tests ---

    @patch('api.control_plane.exporter.export_collector.Deployment.objects.get')
    def test_deployment_not_found_error(self, mock_get_deployment):
        """Test collection when deployment is not found"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        from api.models.deployment import Deployment
        mock_get_deployment.side_effect = Deployment.DoesNotExist("Deployment not found")
        
        self.mock_command.get_sub_deployment_exports.return_value = ["test_export"]
        
        result = ExportCollector.collect_deployment_exports(self.mock_command)
        
        # Should return empty dict when deployment not found
        self.assertEqual(result, {})

    @patch('api.control_plane.exporter.export_collector.Deployment.objects.get')
    def test_deployment_not_ready_for_dependents(self, mock_get_deployment):
        """Test collection when deployment is not ready for dependents"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock deployment that's not ready
        mock_deployment = Mock()
        mock_deployment.is_ready_for_dependents.return_value = False
        mock_deployment.state = "ACTIVE"
        mock_get_deployment.return_value = mock_deployment
        
        self.mock_command.get_sub_deployment_exports.return_value = ["test_export"]
        
        result = ExportCollector.collect_deployment_exports(self.mock_command)
        
        # Should return empty dict when deployment not ready
        self.assertEqual(result, {})

    @patch('api.control_plane.exporter.export_collector.Deployment.objects.get')
    def test_handler_extraction_generic_error(self, mock_get_deployment):
        """Test collection when handler extraction fails with generic error"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock deployment
        mock_deployment = Mock()
        mock_deployment.is_ready_for_dependents.return_value = True
        mock_get_deployment.return_value = mock_deployment
        
        class GenericErrorExporter(AbstractExporter):
            @classmethod
            def get_export_type(cls) -> str:
                return "generic_error_export"
            
            @classmethod
            def extract(cls, completed_command) -> str:
                raise RuntimeError("Generic extraction failure")
        
        ExportCollector.register_exporter(GenericErrorExporter)
        self.mock_command.get_sub_deployment_exports.return_value = ["generic_error_export"]
        
        with self.assertRaises(ExportingVariableError) as context:
            ExportCollector.collect_deployment_exports(self.mock_command)
        
        self.assertIn("Error extracting generic_error_export", str(context.exception))
        self.assertIn("Generic extraction failure", str(context.exception))

    @patch('api.control_plane.exporter.export_collector.Deployment.objects.get')
    def test_handler_extraction_kubernetes_error(self, mock_get_deployment):
        """Test collection when handler extraction fails with Kubernetes error"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock deployment
        mock_deployment = Mock()
        mock_deployment.is_ready_for_dependents.return_value = True
        mock_get_deployment.return_value = mock_deployment
        
        class KubernetesErrorExporter(AbstractExporter):
            @classmethod
            def get_export_type(cls) -> str:
                return "k8s_error_export"
            
            @classmethod
            def extract(cls, completed_command) -> str:
                from kubernetes.client.rest import ApiException
                raise ApiException(status=404, reason="Not Found")
        
        ExportCollector.register_exporter(KubernetesErrorExporter)
        self.mock_command.get_sub_deployment_exports.return_value = ["k8s_error_export"]
        
        with self.assertRaises(ExportingVariableError) as context:
            ExportCollector.collect_deployment_exports(self.mock_command)
        
        self.assertIn("Error extracting k8s_error_export", str(context.exception))

    @patch('api.control_plane.exporter.export_collector.Deployment.objects.get')
    def test_handler_extraction_none_value(self, mock_get_deployment):
        """Test collection when handler extraction returns None"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock deployment
        mock_deployment = Mock()
        mock_deployment.is_ready_for_dependents.return_value = True
        mock_get_deployment.return_value = mock_deployment
        
        class NoneValueExporter(AbstractExporter):
            @classmethod
            def get_export_type(cls) -> str:
                return "none_value_export"
            
            @classmethod
            def extract(cls, completed_command) -> str:
                return None
        
        ExportCollector.register_exporter(NoneValueExporter)
        self.mock_command.get_sub_deployment_exports.return_value = ["none_value_export"]
        
        with self.assertRaises(ExportingVariableError) as context:
            ExportCollector.collect_deployment_exports(self.mock_command)
        
        self.assertIn("Export none_value_export declared but could not extract value", str(context.exception))

    @patch('api.control_plane.exporter.export_collector.Deployment.objects.get')
    def test_handler_extraction_empty_string(self, mock_get_deployment):
        """Test collection when handler extraction returns empty string"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock deployment
        mock_deployment = Mock()
        mock_deployment.is_ready_for_dependents.return_value = True
        mock_get_deployment.return_value = mock_deployment
        
        class EmptyStringExporter(AbstractExporter):
            @classmethod
            def get_export_type(cls) -> str:
                return "empty_string_export"
            
            @classmethod
            def extract(cls, completed_command) -> str:
                return ""
        
        ExportCollector.register_exporter(EmptyStringExporter)
        self.mock_command.get_sub_deployment_exports.return_value = ["empty_string_export"]
        
        with self.assertRaises(ExportingVariableError) as context:
            ExportCollector.collect_deployment_exports(self.mock_command)
        
        self.assertIn("Export empty_string_export declared but could not extract value", str(context.exception))

    @patch('api.control_plane.exporter.export_collector.Deployment.objects.get')
    def test_handler_extraction_whitespace_only(self, mock_get_deployment):
        """Test collection when handler extraction returns whitespace-only string"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock deployment
        mock_deployment = Mock()
        mock_deployment.is_ready_for_dependents.return_value = True
        mock_get_deployment.return_value = mock_deployment
        
        class WhitespaceExporter(AbstractExporter):
            @classmethod
            def get_export_type(cls) -> str:
                return "whitespace_export"
            
            @classmethod
            def extract(cls, completed_command) -> str:
                return "   \n\t  "
        
        ExportCollector.register_exporter(WhitespaceExporter)
        self.mock_command.get_sub_deployment_exports.return_value = ["whitespace_export"]
        
        # Whitespace-only should be treated as valid (truthy)
        result = ExportCollector.collect_deployment_exports(self.mock_command)
        
        expected = {"whitespace_export": "   \n\t  "}
        self.assertEqual(result, expected)

    # --- Mixed Error Scenarios ---

    @patch('api.control_plane.exporter.export_collector.Deployment.objects.get')
    def test_partial_success_with_errors(self, mock_get_deployment):
        """Test collection with some successful and some failed exports"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock deployment
        mock_deployment = Mock()
        mock_deployment.is_ready_for_dependents.return_value = True
        mock_get_deployment.return_value = mock_deployment
        
        # Register one successful and one failing exporter
        class SuccessfulExporter(AbstractExporter):
            @classmethod
            def get_export_type(cls) -> str:
                return "successful_export"
            
            @classmethod
            def extract(cls, completed_command) -> str:
                return "success_value"
        
        class FailingExporter(AbstractExporter):
            @classmethod
            def get_export_type(cls) -> str:
                return "failing_export"
            
            @classmethod
            def extract(cls, completed_command) -> str:
                raise RuntimeError("Extraction failed")
        
        ExportCollector.register_exporter(SuccessfulExporter)
        ExportCollector.register_exporter(FailingExporter)
        
        # Request successful export first, then failing - should fail on failing
        self.mock_command.get_sub_deployment_exports.return_value = ["successful_export", "failing_export"]
        
        with self.assertRaises(ExportingVariableError) as context:
            ExportCollector.collect_deployment_exports(self.mock_command)
        
        self.assertIn("Error extracting failing_export", str(context.exception))

    @patch('api.control_plane.exporter.export_collector.Deployment.objects.get')
    def test_chained_exception_preservation(self, mock_get_deployment):
        """Test that original exception details are preserved in ExportingVariableError"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock deployment
        mock_deployment = Mock()
        mock_deployment.is_ready_for_dependents.return_value = True
        mock_get_deployment.return_value = mock_deployment
        
        class ChainedExceptionExporter(AbstractExporter):
            @classmethod
            def get_export_type(cls) -> str:
                return "chained_exception_export"
            
            @classmethod
            def extract(cls, completed_command) -> str:
                try:
                    raise ValueError("Original specific error")
                except ValueError as e:
                    raise RuntimeError("Wrapped error") from e
        
        ExportCollector.register_exporter(ChainedExceptionExporter)
        self.mock_command.get_sub_deployment_exports.return_value = ["chained_exception_export"]
        
        with self.assertRaises(ExportingVariableError) as context:
            ExportCollector.collect_deployment_exports(self.mock_command)
        
        error_message = str(context.exception)
        self.assertIn("Error extracting chained_exception_export", error_message)
        self.assertIn("Wrapped error", error_message)


class ExporterIntegrationTests(TestCase):
    """Integration tests for the complete exporter system"""

    def setUp(self):
        """Set up test fixtures"""
        self.mock_command = Mock()
        self.mock_command.get_sub_deployment_name.return_value = "integration-test"
        self.mock_command.get_canonical_name.return_value = "integration-test"

    def test_real_exporters_are_registered(self):
        """Test that real exporters are properly registered"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Check that built-in exporters are registered
        self.assertIn("internal_dns_name", ExportCollector._handlers)
        self.assertIn("service_url", ExportCollector._handlers)
        
        # Check that they are the correct classes
        self.assertEqual(ExportCollector._handlers["internal_dns_name"], InternalDnsNameExporter)
        self.assertEqual(ExportCollector._handlers["service_url"], ServiceUrlExporter)

    @patch('api.control_plane.exporter.export_collector.Deployment.objects.get')
    @patch('api.control_plane.exporter.internal_dns_name.ExportCollector.get_deployed_resources')
    @patch('api.control_plane.exporter.internal_dns_name.KubernetesDao.get_service_status')
    @patch('api.control_plane.exporter.service_url.ExportCollector.get_deployed_resources')
    @patch('api.control_plane.exporter.service_url.KubernetesDao.get_ingress')
    def test_collect_multiple_export_types(self, mock_get_ingress, mock_get_svc_resources, 
                                         mock_get_service, mock_get_dns_resources, mock_get_deployment):
        """Test collecting multiple different export types"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Mock deployment
        mock_deployment = Mock()
        mock_deployment.is_ready_for_dependents.return_value = True
        mock_get_deployment.return_value = mock_deployment
        
        # Setup for internal_dns_name
        mock_get_dns_resources.return_value = [
            {'name': 'test-service', 'namespace': 'default', 'kind': 'Service'}
        ]
        mock_service = Mock()
        mock_service.spec.type = 'ClusterIP'
        mock_get_service.return_value = mock_service
        
        # Setup for service_url
        mock_get_svc_resources.side_effect = [
            [{'name': 'test-ingress', 'namespace': 'default', 'kind': 'Ingress'}],  # ingress context
            []  # service context
        ]
        mock_ingress = Mock()
        mock_ingress.spec.rules = [Mock()]
        mock_ingress.spec.rules[0].host = "test.example.com"
        mock_get_ingress.return_value = mock_ingress
        
        # Mock command requesting both exports
        self.mock_command.get_sub_deployment_exports.return_value = ["internal_dns_name", "service_url"]
        
        result = ExportCollector.collect_deployment_exports(self.mock_command)
        
        expected = {
            "internal_dns_name": "test-service.default.svc.cluster.local",
            "service_url": "http://test.example.com"
        }
        self.assertEqual(result, expected)

    def test_export_type_naming_consistency(self):
        """Test that export type names are consistent and predictable"""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Test naming conventions
        self.assertEqual(InternalDnsNameExporter.get_export_type(), "internal_dns_name")
        self.assertEqual(ServiceUrlExporter.get_export_type(), "service_url")
        
        # Test that they are registered in the registry
        self.assertIn(InternalDnsNameExporter.get_export_type(), ExportCollector._handlers)
        self.assertIn(ServiceUrlExporter.get_export_type(), ExportCollector._handlers)
        
        # Test that the registered handlers are the correct classes
        self.assertEqual(ExportCollector._handlers[InternalDnsNameExporter.get_export_type()], InternalDnsNameExporter)
        self.assertEqual(ExportCollector._handlers[ServiceUrlExporter.get_export_type()], ServiceUrlExporter)

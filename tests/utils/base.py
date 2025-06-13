"""
Base test classes for the API app.

This module provides base test classes with common setup for mocking external dependencies.
All test classes should inherit from these base classes to ensure consistent mocking.
"""

import os
from django.test import TestCase
from unittest.mock import patch, MagicMock

class BaseAPITestCase(TestCase):
    """
    Base test case that sets up mocking for external services.
    
    This class provides comprehensive mocking for:
    - Kubernetes API clients and operations
    - OCI (Oracle Cloud Infrastructure) services  
    - Oracle Database connections
    - File system operations
    
    All external API calls are mocked to prevent network requests during testing.
    """
    
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        
        # Ensure we're in test mode
        os.environ['DJANGO_TESTING'] = 'true'
        
        # Apply comprehensive patches for OCI services
        # These patches override any remaining real implementations
        cls._setup_oci_patches()
        cls._setup_kubernetes_patches()
        
    @classmethod
    def _setup_oci_patches(cls):
        """Set up OCI service patches"""
        # Import and apply patches from test mocks
        from tests.settings.patching import apply_enhanced_patches
        from tests.settings.oci import MockOciObjectStorageDao
        apply_enhanced_patches()
        
        # Additional direct patches if needed
        try:
            import api.sdk.oci_dao
            api.sdk.oci_dao.OciObjectStorageDao = MockOciObjectStorageDao
        except ImportError:
            pass
            
        # Patch the validator module as well
        try:
            import api.control_plane.validator.object_storage_validator
            api.control_plane.validator.object_storage_validator.OciObjectStorageDao = MockOciObjectStorageDao
        except ImportError:
            pass
    
    @classmethod 
    def _setup_kubernetes_patches(cls):
        """Set up Kubernetes service patches"""
        # Kubernetes is already mocked at the module level via test_settings
        # but we can add additional specific patches here if needed
        pass
    
    def setUp(self):
        super().setUp()
        
        # Additional per-test setup if needed
        # This runs before each individual test method
        pass
        
    def tearDown(self):
        super().tearDown()
        
        # Clean up after each test if needed
        pass


class BaseValidatorTestCase(BaseAPITestCase):
    """
    Base test case specifically for validator tests.
    
    Provides additional setup for testing validation logic.
    """
    
    def setUp(self):
        super().setUp()
        
        # Any validator-specific setup goes here
        pass


class BaseDAOTestCase(BaseAPITestCase):
    """
    Base test case specifically for DAO (Data Access Object) tests.
    
    Provides additional setup for testing data access patterns.
    """
    
    def setUp(self):
        super().setUp()
        
        # Any DAO-specific setup goes here  
        pass


class MockedExternalServicesTestCase(TestCase):
    """
    Base test case that mocks external services like Kubernetes, OCI, etc.
    
    This provides a clean way to test Django functionality without requiring
    external service connections.
    """

    @classmethod
    def setUpClass(cls):
        """Set up mocks for the entire test class"""
        super().setUpClass()
        
        # Start Kubernetes mocks
        cls.k8s_config_patch = patch('kubernetes.config.load_kube_config')
        cls.k8s_incluster_patch = patch('kubernetes.config.load_incluster_config')
        cls.k8s_client_patch = patch('kubernetes.client')
        
        cls.k8s_config_mock = cls.k8s_config_patch.start()
        cls.k8s_incluster_mock = cls.k8s_incluster_patch.start()
        cls.k8s_client_mock = cls.k8s_client_patch.start()
        
        # Start OCI mocks
        cls.oci_patch = patch('oci.identity.IdentityClient')
        cls.oci_mock = cls.oci_patch.start()
        
        # Start Oracle DB mocks
        cls.oracledb_patch = patch('oracledb.connect')
        cls.oracledb_mock = cls.oracledb_patch.start()

    @classmethod
    def tearDownClass(cls):
        """Clean up mocks"""
        super().tearDownClass()
        
        # Stop all patches
        cls.k8s_config_patch.stop()
        cls.k8s_incluster_patch.stop()
        cls.k8s_client_patch.stop()
        cls.oci_patch.stop()
        cls.oracledb_patch.stop()


class BaseApiTestCase(MockedExternalServicesTestCase):
    """
    Base test case for API tests with common setup.
    """
    
    def setUp(self):
        """Set up test data"""
        super().setUp()
        # Add any common test setup here
        pass


class IntegrationTestCase(TestCase):
    """
    Base test case for integration tests that DO connect to external services.
    Only use this when you specifically need to test real external connections.
    """
    
    def setUp(self):
        """Set up integration test"""
        super().setUp()
        # Skip if integration tests are disabled
        from django.conf import settings
        if not getattr(settings, 'TEST_ENABLE_INTEGRATION_TESTS', False):
            self.skipTest("Integration tests are disabled")


# Convenience functions for manual mocking
def mock_k8s_client():
    """Create a mock Kubernetes client"""
    mock = MagicMock()
    mock.ApiClient.return_value = MagicMock()
    mock.CoreV1Api.return_value = MagicMock()
    mock.AppsV1Api.return_value = MagicMock()
    return mock


def mock_oci_client():
    """Create a mock OCI client"""
    mock = MagicMock()
    return mock 
"""
Test settings for Django project.

This settings file is designed for running tests without external dependencies
like OCI, Kubernetes, etc. It uses organized mock modules instead of inline
mocking and loads from the main settings.
"""

import os
import sys
from unittest.mock import patch, MagicMock

# Set up mocking before importing anything that might use external services
from .kubernetes import setup_kubernetes_mocks
from .oci import setup_oci_mocks
from .oracle import setup_oracledb_mocks
from .database import setup_test_database
from .patching import apply_enhanced_patches

# Set up all mocks before Django imports
setup_kubernetes_mocks()
setup_oci_mocks()
setup_oracledb_mocks()

# Now safely import main settings
from project.settings import *

# Override settings for testing
TESTING = True
DEVELOPER_MODE = True
LOCAL_MODE = True

# Configure test database (PostgreSQL with SQLite fallback)
DATABASES, SUPPORTS_JSON_FIELD_OPERATIONS = setup_test_database()

# Disable external services that might cause issues during testing
CP_BACKGROUND_PROCESSING_ENABLED = False

# Mock external service configurations
OCI_CLI_PROFILE = 'test-profile'
TENANCY_ID = 'test-tenancy-id'
TENANCY_NAMESPACE = 'test-namespace'
COMPARTMENT_ID = 'test-compartment-id'
OKE_CLUSTER_ID = 'test-cluster-id'
OKE_NODE_SUBNET_ID = 'test-subnet-id'
REGION_NAME = 'test-region'
PUBLIC_ENDPOINT_BASE = 'http://test.example.com'

# Set required environment variables that might be missing
SECRET_KEY = 'test-secret-key-for-coverage-testing-only'
ALLOWED_HOSTS = ['*']
CSRF_TRUSTED_ORIGINS = ['http://localhost', 'http://127.0.0.1']

# Image registry settings for testing
IMAGE_PULL_SECRETS_NAME = "test-secret"
IMAGE_REGISTRY_BASE_URI = "test.registry.io/test"

# Data collection settings
DATA_SHARING_ENABLED = False
DATA_UPLOAD_PATH = 'test-upload-path'
DEPLOYMENT_UUID = 'test-deployment-uuid'

# Addon settings
ADDON_GRAFANA_USER = "test-admin"
ADDON_GRAFANA_TOKEN = "test-token"

# Disable integration tests by default
TEST_ENABLE_INTEGRATION_TESTS = False

# Use console logging for tests
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
    },
    'root': {
        'handlers': ['console'],
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': 'WARNING',
            'propagate': False,
        },
        'api': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'utils': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}

# Django test runner settings
TEST_RUNNER = 'django.test.runner.DiscoverRunner'

# Apply enhanced patches when settings are loaded (but don't call automatically)
# This will be called by the base test class when needed 
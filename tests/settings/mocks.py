"""
Test mocks package for Django project.

This package contains organized mock classes and utilities for testing
without external dependencies like OCI, Kubernetes, Oracle DB, etc.
"""

from .database import can_connect_to_postgres, setup_test_database
from .kubernetes import setup_kubernetes_mocks
from .oci import setup_oci_mocks, MockOciObjectStorageDao, MockBucket, MockBucketList
from .oracle import setup_oracledb_mocks  
from .compute import MockComputeInterface, MockShape
from .validators import MockDedicatedNodePoolValidator, MockDigest
from .patching import apply_enhanced_patches

__all__ = [
    # Database utilities
    'can_connect_to_postgres',
    'setup_test_database',
    
    # Mock setup functions
    'setup_kubernetes_mocks',
    'setup_oci_mocks', 
    'setup_oracledb_mocks',
    
    # Mock classes
    'MockOciObjectStorageDao',
    'MockBucket',
    'MockBucketList',
    'MockComputeInterface', 
    'MockShape',
    'MockDedicatedNodePoolValidator',
    'MockDigest',
    
    # Patching utilities
    'apply_enhanced_patches',
] 
"""
Patching utilities for test mocking.

Contains functions to apply patches to Django modules for testing.
"""

from .oci import MockOciObjectStorageDao
from .compute import MockComputeInterface
from .validators import MockDedicatedNodePoolValidator


def apply_enhanced_patches():
    """Apply additional patches after Django has loaded"""
    
    # Patch OCI DAO classes
    try:
        import api.sdk.oci_dao
        api.sdk.oci_dao.OciObjectStorageDao = MockOciObjectStorageDao
    except ImportError:
        pass
        
    # Patch ComputeInterface
    try:
        import api.control_plane.compute
        api.control_plane.compute.ComputeInterface = MockComputeInterface
    except ImportError:
        pass
        
    # Patch validator modules
    try:
        import api.control_plane.validator.object_storage_validator
        api.control_plane.validator.object_storage_validator.OciObjectStorageDao = MockOciObjectStorageDao
    except ImportError:
        pass
        
    # Patch shape validator
    try:
        import api.control_plane.validator.shape_validator
        api.control_plane.validator.shape_validator.ComputeInterface = MockComputeInterface
    except ImportError:
        pass
        
    # Patch dedicated node pool validator
    try:
        import api.control_plane.validator.dedicated_node_pool_validator
        api.control_plane.validator.dedicated_node_pool_validator.ComputeInterface = MockComputeInterface
        api.control_plane.validator.dedicated_node_pool_validator.DedicatedNodePoolValidator = MockDedicatedNodePoolValidator
    except ImportError:
        pass
        
    # Patch api contract validator that imports DedicatedNodePoolValidator
    try:
        import api.control_plane.validator.api_contract_validator
        api.control_plane.validator.api_contract_validator.DedicatedNodePoolValidator = MockDedicatedNodePoolValidator
    except ImportError:
        pass
        
    # Patch test modules
    try:
        import api.control_plane.tests
        if hasattr(api.control_plane.tests, 'OciObjectStorageDao'):
            api.control_plane.tests.OciObjectStorageDao = MockOciObjectStorageDao
        if hasattr(api.control_plane.tests, 'ComputeInterface'):
            api.control_plane.tests.ComputeInterface = MockComputeInterface
    except ImportError:
        pass 
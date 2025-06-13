"""
OCI (Oracle Cloud Infrastructure) mocking utilities.

Contains mock classes and setup functions for OCI services like Object Storage,
Identity, Compute, etc.
"""

import sys
from unittest.mock import MagicMock


class MockBucket:
    """Mock bucket object with realistic attributes"""
    def __init__(self, name="test-bucket", approximate_size=100):
        self.name = name
        self.approximate_size = approximate_size
        self.namespace = "test-namespace"
        self.compartment_id = "test-compartment"


class MockBucketList:
    """Mock bucket list response"""
    def __init__(self):
        self.data = [
            MockBucket("test-bucket-1", 50),
            MockBucket("test-bucket-2", 100),
            MockBucket("test-bucket-3", 200)
        ]


class MockOciObjectStorageDao:
    """Enhanced mock for OCI Object Storage DAO with realistic responses"""
    
    @classmethod
    def get_bucket_list(cls):
        return MockBucketList()
    
    @classmethod
    def get_bucket_info(cls, bucket_name):
        # Return None for non-existent buckets to simulate real behavior
        if bucket_name in ["this_bucket_does_not_exist", "not-found-1", "not-found-2"]:
            return None
        # Return a realistic bucket object for other requests
        return MockBucket(name=bucket_name, approximate_size=50)
    
    @classmethod
    def is_bucket_accessible(cls, bucket_name):
        return bucket_name not in ["this_bucket_does_not_exist", "not-found-1", "not-found-2"]


def setup_oci_mocks():
    """Set up comprehensive OCI mocking"""
    
    # Mock main OCI SDK
    oci_mock = MagicMock()
    
    # Mock identity module and classes
    identity_mock = MagicMock()
    identity_mock.IdentityClient = MagicMock
    oci_mock.identity = identity_mock
    
    # Mock core module and classes
    core_mock = MagicMock()
    core_mock.ComputeClient = MagicMock
    core_mock.ComputeManagementClient = MagicMock
    core_mock.VirtualNetworkClient = MagicMock
    # Mock core.models with all the model classes
    core_models_mock = MagicMock()
    core_models_mock.InstanceConfigurationLaunchInstanceAgentConfigDetails = MagicMock
    core_models_mock.InstanceConfigurationAvailabilityConfig = MagicMock
    core_models_mock.InstanceConfigurationCreateVnicDetails = MagicMock
    core_models_mock.InstanceConfigurationLaunchInstanceAgentConfigDetails = MagicMock
    core_models_mock.InstanceConfigurationLaunchInstanceDetails = MagicMock
    core_models_mock.InstanceConfigurationLaunchInstancePlatformConfig = MagicMock
    core_models_mock.InstanceConfigurationLaunchInstanceShapeConfigDetails = MagicMock
    core_models_mock.InstanceConfigurationInstanceSourceViaImageDetails = MagicMock
    core_models_mock.InstanceConfigurationIscsiAttachVolumeDetails = MagicMock
    core_models_mock.InstanceConfigurationParavirtualizedAttachVolumeDetails = MagicMock
    core_models_mock.InstanceConfiguration = MagicMock
    core_mock.models = core_models_mock
    oci_mock.core = core_mock
    
    # Mock compute module
    compute_mock = MagicMock()
    compute_mock.ComputeClient = MagicMock
    oci_mock.compute = compute_mock
    
    # Mock limits module and classes
    limits_mock = MagicMock()
    limits_mock.LimitsClient = MagicMock
    limits_mock.QuotasClient = MagicMock
    oci_mock.limits = limits_mock
    
    # Mock object_storage module
    object_storage_mock = MagicMock()
    object_storage_mock.ObjectStorageClient = MagicMock
    oci_mock.object_storage = object_storage_mock
    
    # Mock file_storage module
    file_storage_mock = MagicMock()
    file_storage_mock.FileStorageClient = MagicMock
    oci_mock.file_storage = file_storage_mock
    
    # Mock container_engine module
    container_engine_mock = MagicMock()
    container_engine_mock.ContainerEngineClient = MagicMock
    oci_mock.container_engine = container_engine_mock
    
    # Mock work_requests module
    work_requests_mock = MagicMock()
    work_requests_mock.WorkRequestClient = MagicMock
    oci_mock.work_requests = work_requests_mock
    
    # Mock auth module
    auth_mock = MagicMock()
    auth_mock.signers = MagicMock()
    oci_mock.auth = auth_mock
    
    # Mock config module
    config_mock = MagicMock()
    config_mock.from_file = MagicMock()
    oci_mock.config = config_mock
    
    # Add all OCI modules to sys.modules
    sys.modules['oci'] = oci_mock
    sys.modules['oci.identity'] = identity_mock
    sys.modules['oci.core'] = core_mock
    sys.modules['oci.core.models'] = core_models_mock
    sys.modules['oci.compute'] = compute_mock
    sys.modules['oci.limits'] = limits_mock
    sys.modules['oci.object_storage'] = object_storage_mock
    sys.modules['oci.file_storage'] = file_storage_mock
    sys.modules['oci.container_engine'] = container_engine_mock
    sys.modules['oci.work_requests'] = work_requests_mock
    sys.modules['oci.auth'] = auth_mock
    sys.modules['oci.config'] = config_mock
    
    return oci_mock 
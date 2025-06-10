"""
Compute interface mocking utilities.

Contains mock classes for OCI compute shapes and interface operations.
"""

from unittest.mock import MagicMock


class MockShape:
    """Mock shape object with realistic attributes"""
    def __init__(self, shape_name, gpus=0, ocpus=1, memory_in_gbs=4, is_flexible=False):
        self.shape = shape_name
        self.gpus = gpus
        self.ocpus = ocpus
        self.memory_in_gbs = memory_in_gbs
        self.is_flexible = is_flexible
        self.name = shape_name


class MockComputeInterface:
    """Mock ComputeInterface for testing"""
    
    # Define common shapes used in tests
    MOCK_SHAPES = {
        'VM.GPU.A10.1': MockShape('VM.GPU.A10.1', gpus=1, ocpus=15, memory_in_gbs=240),
        'VM.GPU.A10.2': MockShape('VM.GPU.A10.2', gpus=2, ocpus=30, memory_in_gbs=480),
        'VM.Standard.E4.Flex': MockShape('VM.Standard.E4.Flex', gpus=0, ocpus=4, memory_in_gbs=64, is_flexible=True),
    }
    
    @classmethod
    def get_shape_for_name(cls, shape_name):
        """Return mock shape for testing"""
        if shape_name is None:
            return None
        return cls.MOCK_SHAPES.get(shape_name)
    
    @classmethod
    def get_shape_gpu_count(cls, shape_name):
        """Return GPU count for mock shapes"""
        if shape_name is None:
            return 0
        shape = cls.get_shape_for_name(shape_name)
        return shape.gpus if shape else 0
    
    @classmethod
    def is_shape_reporting_gpus(cls, shape_name):
        """Check if shape has GPUs"""
        if shape_name is None:
            return False
        return cls.get_shape_gpu_count(shape_name) > 0
    
    @classmethod
    def get_shape_availability_report(cls, shape_name):
        """Return mock availability report"""
        if shape_name is None:
            return {
                'shape': None,
                'total': 0,
                'where': []
            }
        return {
            'shape': shape_name,
            'total': 10,  # Always report some availability for testing
            'where': [
                {
                    'availability_domain': 'test-ad-1',
                    'availability_status': 'AVAILABLE',
                    'count': 5,
                    'error_message': 'None'
                },
                {
                    'availability_domain': 'test-ad-2', 
                    'availability_status': 'AVAILABLE',
                    'count': 5,
                    'error_message': 'None'
                }
            ]
        }
    
    @classmethod
    def get_compute_shapes_map(cls):
        """Return mock shapes map"""
        return cls.MOCK_SHAPES.copy()
    
    @classmethod
    def get_compute_shapes(cls):
        """Return list of mock shapes"""
        return list(cls.MOCK_SHAPES.values())
    
    @classmethod
    def get_availability_domains(cls):
        """Return mock availability domains"""
        ad1 = MagicMock()
        ad1.name = 'test-ad-1'
        ad2 = MagicMock()
        ad2.name = 'test-ad-2'
        return [ad1, ad2] 
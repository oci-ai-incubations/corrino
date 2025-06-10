"""
Kubernetes mocking utilities.

Contains comprehensive mocking for Kubernetes API clients and operations.
"""

import sys
from unittest.mock import MagicMock


def setup_kubernetes_mocks():
    """Set up comprehensive Kubernetes mocking"""
    
    # Create a comprehensive mock for kubernetes
    kubernetes_mock = MagicMock()
    
    # Mock config module and functions
    config_mock = MagicMock()
    config_mock.load_kube_config = MagicMock()
    config_mock.load_incluster_config = MagicMock()
    kubernetes_mock.config = config_mock
    
    # Mock client module with all classes
    client_mock = MagicMock()
    client_mock.ApiClient = MagicMock
    client_mock.CoreV1Api = MagicMock
    client_mock.AppsV1Api = MagicMock
    client_mock.BatchV1Api = MagicMock
    client_mock.NetworkingV1Api = MagicMock
    client_mock.VersionApi = MagicMock
    client_mock.CustomObjectsApi = MagicMock
    client_mock.SchedulingV1Api = MagicMock
    
    # Mock client.rest module with exception classes
    rest_mock = MagicMock()
    rest_mock.ApiException = Exception  # Use Python's built-in Exception
    client_mock.rest = rest_mock
    
    # Mock client.exceptions module
    exceptions_mock = MagicMock()
    exceptions_mock.ApiException = Exception  # Use Python's built-in Exception
    client_mock.exceptions = exceptions_mock
    
    # Mock client.models with all the model classes that might be imported
    models_mock = MagicMock()
    models_mock.V1Pod = MagicMock
    models_mock.CoreV1EventList = MagicMock
    models_mock.V1PriorityClass = MagicMock
    models_mock.V1Deployment = MagicMock
    models_mock.V1Service = MagicMock
    models_mock.V1ConfigMap = MagicMock
    models_mock.V1Secret = MagicMock
    models_mock.V1Namespace = MagicMock
    models_mock.V1Node = MagicMock
    models_mock.V1PersistentVolume = MagicMock
    models_mock.V1PersistentVolumeClaim = MagicMock
    models_mock.V1Job = MagicMock
    models_mock.V1CronJob = MagicMock
    models_mock.V1DaemonSet = MagicMock
    models_mock.V1StatefulSet = MagicMock
    models_mock.V1ReplicaSet = MagicMock
    models_mock.V1Ingress = MagicMock
    models_mock.V1NetworkPolicy = MagicMock
    # Add any other model classes that might be used
    client_mock.models = models_mock
    
    kubernetes_mock.client = client_mock
    
    # Mock utils module
    utils_mock = MagicMock()
    kubernetes_mock.utils = utils_mock
    
    # Add all kubernetes modules to sys.modules
    sys.modules['kubernetes'] = kubernetes_mock
    sys.modules['kubernetes.client'] = client_mock
    sys.modules['kubernetes.client.models'] = models_mock
    sys.modules['kubernetes.client.rest'] = rest_mock
    sys.modules['kubernetes.client.exceptions'] = exceptions_mock
    sys.modules['kubernetes.config'] = config_mock
    sys.modules['kubernetes.utils'] = utils_mock
    
    return kubernetes_mock 
import json
import logging
import re

from rest_framework import serializers

from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from api.control_plane.compute import ComputeInterface
from api.sdk.oci_dao import OciComputeDao
from api.sdk.k8s_dao import KubernetesDao
from utils.utils_json import JsonUtil
from utils.utils_json_encoder import CustomJSONEncoder
from utils import performance
import kubernetes

from drf_spectacular.utils import (
    extend_schema,
    extend_schema_serializer,
    inline_serializer,
    OpenApiParameter,
    OpenApiTypes,
    OpenApiExample,
    OpenApiResponse,
    OpenApiRequest,
)

logger = logging.getLogger("drf")


def process_k8s_exceptions(result, exceptions, custom_messages=None):
    """
    Process exceptions and prepare a standardized response.
    
    Args:
        result: Dictionary containing the operation result data and success state
        exceptions: Dictionary with exception categories
        custom_messages: Optional custom error messages for different exception types
        
    Returns:
        Tuple of (response_data, http_status) for constructing a Response
    """
    # Default error messages
    default_messages = {
        "not_found": "Pod not found in the specified namespace",
        "pod_exceptions": "Error accessing Kubernetes resources",
        "general_exceptions": "An unexpected error occurred",
        "unknown": "An unknown error occurred",
        "container_exceptions": "Error retrieving container data"
    }
    
    # Use custom messages if provided
    messages = default_messages.copy()
    if custom_messages:
        messages.update(custom_messages)
    
    # Handle container exceptions specially - format a user-friendly message
    if exceptions.get("container_exceptions", []) and result.get("success", False):
        container_errors = []
        for exc in exceptions["container_exceptions"]:
            container_errors.append(f"Container: {exc['container']} in Pod: {exc['pod']}")
        
        result["warning"] = f"Error retrieving logs for {', '.join(container_errors)}"
        return result, status.HTTP_200_OK
    
    # Process other exceptions in order of specificity
    if exceptions.get("not_found", False):
        return {"error": messages["not_found"]}, status.HTTP_404_NOT_FOUND
    elif exceptions.get("pod_exceptions", []):
        return {"error": messages["pod_exceptions"]}, status.HTTP_500_INTERNAL_SERVER_ERROR
    elif exceptions.get("general_exceptions", []):
        return {"error": messages["general_exceptions"]}, status.HTTP_500_INTERNAL_SERVER_ERROR
    elif not result.get("success", True):
        return {"error": messages["unknown"]}, status.HTTP_500_INTERNAL_SERVER_ERROR
    
    # No exceptions case
    return None, None

# ----------------------------------------------------------------------------------------
# ----------------------------------------------------------------------------------------

class PodEventsSerializer(serializers.Serializer):

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass

# ----------------------------------------------------------------------------------------
# ----------------------------------------------------------------------------------------
class PodLogsRecord:
  
    def __init__(self, container=None, logs=None, namespace=None, name=None, status=None):
        self.container = container
        self.logs = logs
        self.namespace = namespace
        self.name = name
        self.status = status
        
class PodLogsContainerSerializer(serializers.Serializer):

    container = serializers.CharField()
    logs = serializers.ListField()

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass

class PodLogsNamespaceSerializer(serializers.Serializer):

    containers = PodLogsContainerSerializer(many=True)

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass

class PodLogsUUIDSerializer(serializers.Serializer):

    namespace = serializers.CharField()
    name = serializers.CharField()
    status = serializers.CharField()

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass


# ----------------------------------------------------------------------------------------
# ----------------------------------------------------------------------------------------
STANDARD_DATE_FORMAT = "%Y-%m-%d %I:%M %p %Z"

class PodsNameSpaceRecord:
  
    def __init__(self, name:str, status:list, created):
        self.name = name
        self.status = status
        self.created = created
       
class PodsNameSerializer(serializers.Serializer):

    name = serializers.CharField()
    status = serializers.CharField()
    created = serializers.CharField()

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass

class PodsNameSpaceSerializer(serializers.Serializer):

    #namespace=serializers.DictField(child=serializers.ListField(child=PodsNameSerializer()))
    def to_internal_value(self, data):
        result = {}
        for key, value in data.items():
            if not isinstance(value, list):
                raise serializers.ValidationError({key: "Must be a list."})
            # Validate each list of records for this namespace
            inner = PodsNameSerializer(many=True, data=value)
            inner.is_valid(raise_exception=True)
            result[key] = inner.validated_data
        return result

    def to_representation(self, instance):
        result = {}
        for key, value in instance.items():
            result[key] = PodsNameSerializer(value, many=True).data
        return result

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass

# ----------------------------------------------------------------------------------------
# ----------------------------------------------------------------------------------------

class DescribePodSerializer(serializers.Serializer):

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass

# ----------------------------------------------------------------------------------------
# ----------------------------------------------------------------------------------------

POD_DESCRIBE_EXAMPLE = OpenApiExample(
    "Successful pod details retrieval",
    summary="Pod details successful retrieval example",
    value=[
        {
           
        "metadata": {
            "name": "recipe-my-echo-service-3-584dfdd5bf-8r2rx",
            "namespace": "default",
            "uid": "760e7070-c37e-49ac-9e7e-678cabd7baae",
            "labels": {
            "app": "recipe-my-echo-service-3",
            "corrino/deployment-uuid": "4a3d4e2b612970f18c82db1c6e1c8edc",
            "pod-template-hash": "584dfdd5bf"
            },
            "annotations": {},
            "creation_timestamp": "2025-08-05T22:23:12+00:00"
        },
        "spec": {
            "node_name": "10.0.79.122",
            "priority": 0,
            "service_account": "default",
            "node_selector": {
            "corrino/pool-dedicated": "my-echo-service-3"
            },
            "tolerations": [
            {
                "key": "node.kubernetes.io/not-ready",
                "operator": "Exists",
                "effect": "NoExecute",
                "toleration_seconds": 300
            },
            {
                "key": "node.kubernetes.io/unreachable",
                "operator": "Exists",
                "effect": "NoExecute",
                "toleration_seconds": 300
            }
            ]
        },
        "status": {
            "phase": "Running",
            "pod_ip": "10.244.3.2",
            "pod_ips": [
            "10.244.3.2"
            ],
            "start_time": "2025-08-05T22:24:28+00:00",
            "qos_class": "BestEffort",
            "conditions": [
            {
                "type": "PodReadyToStartContainers",
                "status": "True",
                "last_transition_time": "2025-08-05T22:25:05+00:00",
                "reason": None,
                "message": None
            },
            {
                "type": "Initialized",
                "status": "True",
                "last_transition_time": "2025-08-05T22:24:28+00:00",
                "reason": None,
                "message": None
            },
            {
                "type": "Ready",
                "status": "True",
                "last_transition_time": "2025-08-05T22:25:05+00:00",
                "reason": None,
                "message": None
            },
            {
                "type": "ContainersReady",
                "status": "True",
                "last_transition_time": "2025-08-05T22:25:05+00:00",
                "reason": None,
                "message": None
            },
            {
                "type": "PodScheduled",
                "status": "True",
                "last_transition_time": "2025-08-05T22:24:28+00:00",
                "reason": None,
                "message": None
            }
            ]
        },
        "owner_references": [
            {
            "kind": "ReplicaSet",
            "name": "recipe-my-echo-service-3-584dfdd5bf"
            }
        ],
        "containers": [
            {
            "name": "recipe-my-echo-service-3",
            "image": "hashicorp/http-echo",
            "image_pull_policy": "Always",
            "command": [],
            "args": [
                "-text=hello world"
            ],
            "ports": [
                {
                "container_port": 5678,
                "protocol": "TCP",
                "name": None
                }
            ],
            "env": [],
            "env_from": [],
            "resources": {
                "claims": None,
                "limits": None,
                "requests": None
            },
            "volume_mounts": [
                {
                "name": "kube-api-access-qpg7j",
                "mount_path": "/var/run/secrets/kubernetes.io/serviceaccount",
                "read_only": True
                }
            ],
            "liveness_probe": None,
            "readiness_probe": None
            }
        ],
        "volumes": [
            {
            "name": "kube-api-access-qpg7j",
            "type": "aws_elastic_block_store"
            }
        ],
        "events": [],
        "container_statuses": [
            {
            "name": "recipe-my-echo-service-3",
            "ready": True,
            "restart_count": 0,
            "state": {
                "state": "running",
                "started_at": "2025-08-05T22:25:05+00:00"
            }
            }
        ]
        
        }
    ],
    response_only=True
)

# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

POD_LOGS_UUID_EXAMPLE = OpenApiExample(
    "Successful pod logs retrieval",
    summary="deployment UUID's pod logs successful retrieval example",
    value=[
        {
        "pods": [
            {
            "namespace": "default",
            "name": "recipe-postgres-db-llama-stack-25e1be3b-5dcbdfb9db-chmcs",
            "status": "Running"
            }
        ]
        }
    ],
    response_only=True
)

POD_LOGS_NAMESPACE_EXAMPLE = OpenApiExample(
    "Successful pod logs retrieval",
    summary="Pod logs successful retrieval example, based on namespace and pod name",
    value={
        "containers": [
            {
            "container": "corrino-cp",
            "logs": [
                "[[2025-08-11 17:26:41 +0000]] [7] INFO    gunicorn.error   glogging                  Starting gunicorn 22.0.0",
                "[[2025-08-11 17:26:41 +0000]] [7] INFO    gunicorn.error   glogging                  Listening at: http://0.0.0.0:5000 (7)",
                "[[2025-08-11 17:26:41 +0000]] [7] INFO    gunicorn.error   glogging                  Using worker: sync",
                "[[2025-08-11 17:26:41 +0000]] [8] INFO    gunicorn.error   glogging                  Booting worker with pid: 8",
            ]
            }
        ]
    },
    response_only=True
)

# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

PODS_NAMESPACE_EXAMPLE = OpenApiExample(
    "Successful pod details retrieval for all namespaces",
    summary="Namespace and pod details successful retrieval example",
    value={
        "cluster-tools": [
        {
        "name": "cert-manager-5f58985b79-t4lcq",
        "status": "Running",
        "created": "2025-07-17T23:17:35+00:00"
        },
        {
        "name": "cert-manager-cainjector-5cdbcddbc8-vmxpb",
        "status": "Running",
        "created": "2025-07-17T23:17:35+00:00"
        }
        ],
        "default": [
        {
        "name": "corrino-cp-75d74d7f75-7jlhp",
        "status": "Running",
        "created": "2025-08-11T17:26:39+00:00"
        },
        {
        "name": "corrino-cp-background-796955b85-tdmbq",
        "status": "Running",
        "created": "2025-08-11T17:26:08+00:00"
        }
        ]
    },
    response_only=True      
)

# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------


class PodLogsViewSet(viewsets.ViewSet):
    """
    API for retrieving pod logs.
    """

    permission_classes = [IsAuthenticated]


    def _clean_log_line(self, line):
        """
        Strip ANSI color codes and other formatting from log lines.
        Also removes Ray's repetition annotations and replaces tabs with spaces.
        """
        # Pattern for ANSI escape sequences
        ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
        
        # Clean ANSI escape sequences
        clean_line = ansi_escape.sub('', line)
        
        # Remove Ray's "[repeated Nx across cluster]" annotations
        clean_line = re.sub(r'\s*\[repeated \d+x across cluster\]\s*', '', clean_line)
        
        # Replace tab characters with spaces
        clean_line = clean_line.replace('\t', ' ')
        
        return clean_line.strip()
    
    @extend_schema(
        operation_id="pod_logs_namespace_retrieve",
        summary="Retrieve pod logs",
        description="""**List of all pod logs for the given pod.**""",
        parameters=[
            OpenApiParameter(
                name="namespace",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.PATH,
                description="Pod's namespace, e.g. default"
            ),
            OpenApiParameter(
                name="pod_name",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.PATH,
                description="Pod's name, e.g. recipe-my-echo-service-3-584dfdd5bf-8r2rx"
            )
        ],
        responses={
            200: OpenApiResponse(response=PodLogsNamespaceSerializer, description="Pod logs retrieved successfully", examples=[POD_LOGS_NAMESPACE_EXAMPLE]),
            404: OpenApiResponse(description="Pod not found"),
            500: OpenApiResponse(description="Internal server error")
        },
        tags=["pod_logs"]
    )
    @performance(label='PodLogsViewSet', log_info=True, emit_metric=True)
    def retrieve(self, request, namespace, pod_name):
        """
        Retrieve logs for a specific pod in a namespace
        """
        # Prepare result container
        result = {
            "success": True
        }
        
        # Final response to return
        response_data = None
        http_status = status.HTTP_200_OK
        
        # Track exceptions by category for better error handling
        exceptions = {
            "not_found": False,
            "container_exceptions": [],
            "pod_exceptions": [],
            "general_exceptions": []
        }

        try:
            # First get the pod to determine its containers
            pod = KubernetesDao.get_pod(name=pod_name, namespace=namespace)
            container_names = [container.name for container in pod.spec.containers]
            
            # If container name is specified in query params, use only that container
            container_param = request.query_params.get('container', None)
            if container_param and container_param in container_names:
                container_names = [container_param]
            
            # Get logs for each container
            responses = {"containers": []}
            for container_name in container_names:
                try:
                    log_text = KubernetesDao.get_pod_log(
                        name=pod_name, 
                        namespace=namespace, 
                        container=container_name
                    )
                    
                    # Split the log by newlines and create a JSON structure
                    log_lines = log_text.splitlines() if log_text else []
                    
                    # Clean the log lines
                    cleaned_log_lines = [self._clean_log_line(line) for line in log_lines]
                    
                    # Filter out empty lines after cleaning
                    cleaned_log_lines = [line for line in cleaned_log_lines if line]
                    
                    record = PodLogsRecord(container=container_name,
                                           logs=cleaned_log_lines)
                    responses["containers"].append(record)
                
                except Exception as e:
                    # Log the actual exception details but don't expose them to the client
                    logger.warning(f"Error getting logs for container {container_name} in pod {pod_name}: {str(e)}")
                    
                    # Add a sanitized exception entry
                    exceptions["container_exceptions"].append({
                        "container": container_name,
                        "pod": pod_name
                    })
                    
                    # Still add an entry to the container logs, but without the raw error
                    record = PodLogsRecord(container=container_name,
                                           logs=[])
                    responses["containers"].append(record)

            
            logger.info(f"Retrieved logs for pod {pod_name} in namespace {namespace} with {len(container_names)} containers")
            
        except kubernetes.client.exceptions.ApiException as api_exc:
            # Check if it's a 404 not found error
            if api_exc.status == 404:
                logger.warning(f"Pod {pod_name} not found in namespace {namespace}")
                exceptions["not_found"] = True
            else:
                # Handle other API exceptions
                logger.error(f"Kubernetes API error for pod {pod_name}: {str(api_exc)}")
                exceptions["pod_exceptions"].append({
                    "pod": pod_name, 
                    "namespace": namespace,
                    "status_code": api_exc.status
                })
            result["success"] = False
            
        except Exception as e:
            # Log the full exception but don't expose details
            logger.exception(f"Error retrieving logs for pod {pod_name}: {str(e)}")
            exceptions["general_exceptions"].append({"pod": pod_name, "namespace": namespace})
            result["success"] = False
        
        # Process exceptions using our utility function with custom messages
        custom_messages = {
            "pod_exceptions": "Error accessing the specified pod in Kubernetes",
            "general_exceptions": "An unexpected error occurred while retrieving pod logs"
        }
        
        response_data, http_status = process_k8s_exceptions(result, exceptions, custom_messages) 
        
        # If no exceptions were found and we have successful data
        if response_data is None:
            serializer = PodLogsNamespaceSerializer(instance=responses)
            data=serializer.data
        else:
            data=response_data
            # If we have container exceptions, include the container structure from responses
            if exceptions.get("container_exceptions"):
                serializer = PodLogsNamespaceSerializer(instance=responses)
                data["containers"] = serializer.data.get("containers", [])
        
        # Single return point
        return Response(data=data, status=http_status or status.HTTP_200_OK)

    @extend_schema(
            operation_id="pod_logs_UUID_retrieve",
            summary="Retrieve the names of deployment specific pods",
            description="""**List of all pods that are associated with the deployment UUID.**""",
            parameters=[
                OpenApiParameter(
                    name="deployment_uuid",
                    type=OpenApiTypes.STR,
                    location=OpenApiParameter.PATH,
                    description="Deployment UUID"
                )
            ],
            responses={
                200: OpenApiResponse(response=PodLogsUUIDSerializer, description="Pod names retrieved successfully", examples=[POD_LOGS_UUID_EXAMPLE]),
                404: OpenApiResponse(description=" Deployment not found"),
                500: OpenApiResponse(description="Internal server error")
            },
            tags=["pod_logs"]
        )
    @performance(label='PodLogsViewSet.list_deployment_pods', log_info=True, emit_metric=True)
    def list_deployment_pods(self, request, deployment_uuid):
        """
        Get all pods with a label matching the deployment UUID.
        Returns a list of pod names with the label 'corrino/deployment-uuid=<deployment_uuid>'
        """
        # Get all namespaces
        namespaces = KubernetesDao.list_namespaces()
        
        result = []
        label_selector = f"corrino/deployment-uuid={deployment_uuid}"
        
        # For each namespace, check for pods with the label
        responses=[]
        for namespace in namespaces:
            namespace_name = namespace.metadata.name
            try:
                # List pods in the namespace with the specific label
                pods = KubernetesDao.get_pod_list_by_label_selector(
                    namespace=namespace_name,
                    label_selector=label_selector
                )
                # Add pod names to the result
                for pod in pods:
                    record = PodLogsRecord(namespace=namespace_name,
                                           name=pod.metadata.name,
                                           status=pod.status.phase)
                    responses.append(record)

            except Exception as e:
                logger.warning(f"Error getting pods in namespace {namespace_name}: {str(e)}")
                continue
        serializer = PodLogsUUIDSerializer(responses, many=True)
        
        logger.info(f"Found {len(responses)} pods with deployment UUID {deployment_uuid}")
        return Response(data={"pods": serializer.data})


class PodsByNamespaceViewSet(viewsets.ViewSet):
    """
    API for retrieving all pod and namespace details.
    """
    
    permission_classes = [IsAuthenticated]
    serializer_class = PodsNameSerializer
    
    @extend_schema(
        operation_id="pods_by_namespace_retrieve",
        summary="Retrieve the details of namespaces and pods associated with a cluster",
        description="""**List of all pods for all namespaces in the cluster.**""",
        responses={
            200: OpenApiResponse(response=PodsNameSerializer, description="Namespace and pod details retrieved successfully", examples=[PODS_NAMESPACE_EXAMPLE]),
            500: OpenApiResponse(description="Internal server error")
        },
        tags=["pods_by_namespace"]
    )
    @performance(label='PodsByNamespaceViewSet', log_info=True, emit_metric=True)
    def list(self, request):
        """
        Get all namespaces in the cluster, then list all pods under each namespace.
        Returns a JSON structure of namespaces containing their pods.
        """
        # Get all namespaces
        namespaces = KubernetesDao.list_namespaces()
        
        #result = {}
        responses={}
        # For each namespace, get all pods
        for namespace in namespaces:
            namespace_name = namespace.metadata.name
            pods = KubernetesDao.get_pod_list_namespaced(namespace=namespace_name)
            
            # Extract pod information
            pod_list = []
            for pod in pods:
                record = PodsNameSpaceRecord(name=pod.metadata.name,
                                             status=pod.status.phase,
                                             created=pod.metadata.creation_timestamp.isoformat() if pod.metadata.creation_timestamp else None)
                pod_list.append(record)
            
            responses[namespace_name] = pod_list

        serializer = PodsNameSpaceSerializer(responses)
        return Response(data=serializer.data)


class PodEventsViewSet(viewsets.ViewSet):
    """
    ViewSet for retrieving events for a specific pod in a namespace.
    """
    
    permission_classes = [IsAuthenticated]
    serializer_class = PodEventsSerializer

    @extend_schema(
        operation_id="pod_events_retrieve",
        summary="Retrieve pod events",
        description="""**List of all pod events for the given pod.**""",
        parameters=[
            OpenApiParameter(
                name="namespace",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.PATH,
                description="Pod's namespace, e.g. default"
            ),
            OpenApiParameter(
                name="pod_name",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.PATH,
                description="Pod's name, e.g. recipe-my-echo-service-3-584dfdd5bf-8r2rx"
            )
        ],
        responses={
            200: OpenApiResponse(description="Event logs for pod retrieved successfully"),
            404: OpenApiResponse(description="Pod not found"),
            500: OpenApiResponse(description="Internal server error")
        },
        tags=["pod_events"]
    )
    @performance(label='PodEventsViewSet', log_info=True, emit_metric=True)
    def retrieve(self, request, namespace, pod_name):
        """
        Retrieve events for a specific pod in a namespace.
        """
        # Prepare result container
        result = {
            "events": [],
            "success": True
        }
        
        # Final response to return
        response_data = None
        http_status = status.HTTP_200_OK
        
        # Track exceptions by category
        exceptions = {
            "not_found": False,
            "pod_exceptions": [],
            "general_exceptions": []
        }
        
        try:
            events = KubernetesDao.get_pod_events(pod_name=pod_name, namespace=namespace)
            logger.info(f"Retrieved events for pod {pod_name} in namespace {namespace}")
            
            # Format the events
            for event in events.items:
                event_info = {
                    "type": event.type,
                    "reason": event.reason,
                    "message": event.message,
                    "count": event.count,
                    "first_timestamp": event.first_timestamp.isoformat() if event.first_timestamp else None,
                    "last_timestamp": event.last_timestamp.isoformat() if event.last_timestamp else None,
                    "source": event.source.component if event.source else None,
                }
                result["events"].append(event_info)
            
        except kubernetes.client.exceptions.ApiException as api_exc:
            # Check if it's a 404 not found error
            if api_exc.status == 404:
                logger.warning(f"Pod {pod_name} not found in namespace {namespace}")
                exceptions["not_found"] = True
            else:
                # Handle other API exceptions
                logger.error(f"Kubernetes API error for pod {pod_name}: {str(api_exc)}")
                exceptions["pod_exceptions"].append({
                    "pod": pod_name,
                    "namespace": namespace,
                    "status_code": api_exc.status
                })
            result["success"] = False
            
        except Exception as e:
            # Log the full exception but don't expose details
            logger.exception(f"Error retrieving events for pod {pod_name}: {str(e)}")
            exceptions["general_exceptions"].append({"pod": pod_name, "namespace": namespace})
            result["success"] = False
        
        # Process exceptions using our utility function with custom messages
        custom_messages = {
            "pod_exceptions": "Error accessing pod events in Kubernetes",
            "general_exceptions": "An unexpected error occurred while retrieving pod events"
        }
        
        response_data, http_status = process_k8s_exceptions(result, exceptions, custom_messages)
        
        # If no exceptions were found and we have successful data
        if response_data is None:
            response_data = {"events": result["events"]}
        
        # Single return point
        return Response(data=response_data, status=http_status or status.HTTP_200_OK)


class DescribePodViewSet(viewsets.ViewSet):
    """
    API for getting the pod details.
    """
    
    permission_classes = [IsAuthenticated]
    serializer_class = DescribePodSerializer

    @extend_schema(
        operation_id="describe_pod_retrieve",
        summary="Pod details, given the namespace and pod name",
        description="""**Retrieve pod details including the containers, status, metadata etc.**""",
        parameters=[
            OpenApiParameter(
                name="namespace",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.PATH,
                description="Pod's namespace, e.g. default"
            ),
            OpenApiParameter(
                name="pod_name",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.PATH,
                description="Pod's name, e.g. recipe-my-echo-service-3-584dfdd5bf-8r2rx"
            )
        ],
        responses={
            200: OpenApiResponse(response=DescribePodSerializer, description="Pod details retrieved successfully", examples=[POD_DESCRIBE_EXAMPLE]),
            404: OpenApiResponse(description="Pod not found, please check the pod name and the namespace"),
            500: OpenApiResponse(description="Internal server error")
        },
        tags=["describe_pod"]
    )
    @performance(label='DescribePodViewSet', log_info=True, emit_metric=True)
    def retrieve(self, request, namespace, pod_name):
        """
        Get detailed information about a specific pod in a namespace.
        """
        # Prepare result container
        result = {
            "pod_info": {},
            "success": True
        }
        
        # Final response to return
        response_data = None
        http_status = status.HTTP_200_OK
        
        # Track exceptions by category
        exceptions = {
            "not_found": False,
            "pod_exceptions": [],
            "general_exceptions": []
        }
        
        try:
            pod, events = KubernetesDao.describe_pod(pod_name=pod_name, namespace=namespace)
            logger.info(f"Retrieved detailed description for pod {pod_name} in namespace {namespace}")
            
            # Format the pod description in a kubectl-like structure
            pod_info = {
                "metadata": {
                    "name": pod.metadata.name,
                    "namespace": pod.metadata.namespace,
                    "uid": pod.metadata.uid,
                    "labels": pod.metadata.labels or {},
                    "annotations": pod.metadata.annotations or {},
                    "creation_timestamp": pod.metadata.creation_timestamp.isoformat() if pod.metadata.creation_timestamp else None,
                },
                "spec": {
                    "node_name": pod.spec.node_name,
                    "priority": pod.spec.priority,
                    "service_account": pod.spec.service_account_name,
                    "node_selector": pod.spec.node_selector or {},
                    "tolerations": [
                        {
                            "key": t.key,
                            "operator": t.operator,
                            "effect": t.effect,
                            "toleration_seconds": t.toleration_seconds
                        } for t in (pod.spec.tolerations or [])
                    ],
                },
                "status": {
                    "phase": pod.status.phase,
                    "pod_ip": pod.status.pod_ip,
                    "pod_ips": [ip.ip for ip in (pod.status.pod_ips or [])] if hasattr(pod.status, "pod_ips") else [pod.status.pod_ip] if pod.status.pod_ip else [],
                    "start_time": pod.status.start_time.isoformat() if pod.status.start_time else None,
                    "qos_class": pod.status.qos_class,
                    "conditions": [
                        {
                            "type": cond.type,
                            "status": cond.status,
                            "last_transition_time": cond.last_transition_time.isoformat() if cond.last_transition_time else None,
                            "reason": cond.reason,
                            "message": cond.message
                        } for cond in (pod.status.conditions or [])
                    ],
                },
                "owner_references": [
                    {
                        "kind": owner.kind,
                        "name": owner.name
                    } for owner in (pod.metadata.owner_references or [])
                ],
                "containers": [],
                "volumes": [
                    {
                        "name": vol.name,
                        "type": next((k for k in vol.to_dict().keys() if k != "name"), "Unknown")
                    } for vol in (pod.spec.volumes or [])
                ],
                "events": [
                    {
                        "type": event.type,
                        "reason": event.reason,
                        "message": event.message,
                        "count": event.count,
                        "first_timestamp": event.first_timestamp.isoformat() if event.first_timestamp else None,
                        "last_timestamp": event.last_timestamp.isoformat() if event.last_timestamp else None,
                        "source": event.source.component if event.source else None,
                    } for event in events.items
                ]
            }
            
            # Add container details
            for container in pod.spec.containers:
                container_info = {
                    "name": container.name,
                    "image": container.image,
                    "image_pull_policy": container.image_pull_policy,
                    "command": container.command or [],
                    "args": container.args or [],
                    "ports": [
                        {
                            "container_port": port.container_port,
                            "protocol": port.protocol,
                            "name": port.name
                        } for port in (container.ports or [])
                    ],
                    "env": [
                        {
                            "name": env.name,
                            "value": env.value,
                            "value_from": env.value_from.to_dict() if env.value_from else None
                        } for env in (container.env or [])
                    ],
                    "env_from": [
                        {
                            "config_map_ref": env_from.config_map_ref.to_dict() if env_from.config_map_ref else None,
                            "secret_ref": env_from.secret_ref.to_dict() if env_from.secret_ref else None
                        } for env_from in (container.env_from or [])
                    ],
                    "resources": container.resources.to_dict() if container.resources else {},
                    "volume_mounts": [
                        {
                            "name": vm.name,
                            "mount_path": vm.mount_path,
                            "read_only": vm.read_only
                        } for vm in (container.volume_mounts or [])
                    ],
                    "liveness_probe": container.liveness_probe.to_dict() if container.liveness_probe else None,
                    "readiness_probe": container.readiness_probe.to_dict() if container.readiness_probe else None,
                }
                pod_info["containers"].append(container_info)
            
            # Add container statuses
            pod_info["container_statuses"] = []
            for status_obj in (pod.status.container_statuses or []):
                state_info = {}
                if status_obj.state:
                    if status_obj.state.running:
                        state_info = {
                            "state": "running",
                            "started_at": status_obj.state.running.started_at.isoformat() if status_obj.state.running.started_at else None
                        }
                    elif status_obj.state.waiting:
                        state_info = {
                            "state": "waiting",
                            "reason": status_obj.state.waiting.reason,
                            "message": status_obj.state.waiting.message
                        }
                    elif status_obj.state.terminated:
                        state_info = {
                            "state": "terminated",
                            "exit_code": status_obj.state.terminated.exit_code,
                            "reason": status_obj.state.terminated.reason,
                            "message": status_obj.state.terminated.message,
                            "started_at": status_obj.state.terminated.started_at.isoformat() if status_obj.state.terminated.started_at else None,
                            "finished_at": status_obj.state.terminated.finished_at.isoformat() if status_obj.state.terminated.finished_at else None
                        }
                
                container_status = {
                    "name": status_obj.name,
                    "ready": status_obj.ready,
                    "restart_count": status_obj.restart_count,
                    "container_id": status_obj.container_id,
                    "image": status_obj.image,
                    "image_id": status_obj.image_id,
                    "state": state_info
                }
                pod_info["container_statuses"].append(container_status)
            
            # Store the pod info in the result
            result["pod_info"] = pod_info
            
        except kubernetes.client.exceptions.ApiException as api_exc:
            # Check if it's a 404 not found error
            if api_exc.status == 404:
                logger.warning(f"Pod {pod_name} not found in namespace {namespace}")
                exceptions["not_found"] = True
            else:
                # Handle other API exceptions
                logger.error(f"Kubernetes API error for pod {pod_name}: {str(api_exc)}")
                exceptions["pod_exceptions"].append({
                    "pod": pod_name,
                    "namespace": namespace,
                    "status_code": api_exc.status
                })
            result["success"] = False
            
        except Exception as e:
            # Log the full exception but don't expose details
            logger.exception(f"Error retrieving pod description for {pod_name}: {str(e)}")
            exceptions["general_exceptions"].append({"pod": pod_name, "namespace": namespace})
            result["success"] = False
        
        # Process exceptions using our utility function with custom messages
        custom_messages = {
            "pod_exceptions": "Error accessing pod information in Kubernetes",
            "general_exceptions": "An unexpected error occurred while retrieving pod details"
        }
        
        response_data, http_status = process_k8s_exceptions(result, exceptions, custom_messages)
        
        # If no exceptions were found and we have successful data
        if response_data is None:
            response_data = result["pod_info"]
        
        # Single return point
        return Response(data=response_data, status=http_status or status.HTTP_200_OK)
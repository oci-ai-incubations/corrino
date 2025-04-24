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


class PodLogsViewSet(viewsets.ViewSet):
    """
    A simple ViewSet for retrieving pod logs.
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

    @performance(label='PodLogsViewSet', log_info=True, emit_metric=True)
    def retrieve(self, request, namespace, pod_name):
        """
        Retrieve logs for a specific pod in a namespace
        """
        # Prepare result container
        result = {
            "containers": [],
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
                    
                    result["containers"].append({
                        "container": container_name,
                        "logs": cleaned_log_lines
                    })
                except Exception as e:
                    # Log the actual exception details but don't expose them to the client
                    logger.warning(f"Error getting logs for container {container_name} in pod {pod_name}: {str(e)}")
                    
                    # Add a sanitized exception entry
                    exceptions["container_exceptions"].append({
                        "container": container_name,
                        "pod": pod_name
                    })
                    
                    # Still add an entry to the container logs, but without the raw error
                    result["containers"].append({
                        "container": container_name,
                        "logs": []
                    })
            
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
            response_data = {"containers": result["containers"]}
        
        # Single return point
        return Response(data=response_data, status=http_status or status.HTTP_200_OK)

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
                    result.append({
                        "namespace": namespace_name,
                        "name": pod.metadata.name,
                        "status": pod.status.phase
                    })
            except Exception as e:
                logger.warning(f"Error getting pods in namespace {namespace_name}: {str(e)}")
                continue
        
        logger.info(f"Found {len(result)} pods with deployment UUID {deployment_uuid}")
        return Response(data={"pods": result})


class PodsByNamespaceViewSet(viewsets.ViewSet):
    """
    ViewSet for listing pods grouped by namespace across the cluster.
    """
    
    permission_classes = [IsAuthenticated]
    
    @performance(label='PodsByNamespaceViewSet', log_info=True, emit_metric=True)
    def list(self, request):
        """
        Get all namespaces in the cluster, then list all pods under each namespace.
        Returns a JSON structure of namespaces containing their pods.
        """
        # Get all namespaces
        namespaces = KubernetesDao.list_namespaces()
        
        result = {}
        
        # For each namespace, get all pods
        for namespace in namespaces:
            namespace_name = namespace.metadata.name
            pods = KubernetesDao.get_pod_list_namespaced(namespace=namespace_name)
            
            # Extract pod information
            pod_list = []
            for pod in pods:
                pod_info = {
                    "name": pod.metadata.name,
                    "status": pod.status.phase,
                    "created": pod.metadata.creation_timestamp.isoformat() if pod.metadata.creation_timestamp else None,
                }
                pod_list.append(pod_info)
            
            result[namespace_name] = pod_list
            
        return Response(data=result)


class PodEventsViewSet(viewsets.ViewSet):
    """
    ViewSet for retrieving events for a specific pod in a namespace.
    """
    
    permission_classes = [IsAuthenticated]
    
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
    ViewSet for providing detailed information about a pod, similar to kubectl describe pod.
    """
    
    permission_classes = [IsAuthenticated]
    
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

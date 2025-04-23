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
        try:
            # First get the pod to determine its containers
            pod = KubernetesDao.get_pod(name=pod_name, namespace=namespace)
            container_names = [container.name for container in pod.spec.containers]
            
            # If container name is specified in query params, use only that container
            container_param = request.query_params.get('container', None)
            if container_param and container_param in container_names:
                container_names = [container_param]
            
            container_logs = []
            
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
                    
                    container_logs.append({
                        "container": container_name,
                        "logs": cleaned_log_lines
                    })
                except Exception as e:
                    logger.warning(f"Error getting logs for container {container_name} in pod {pod_name}: {str(e)}")
                    container_logs.append({
                        "container": container_name,
                        "logs": [],
                        "error": str(e)
                    })
            
            logger.info(f"Retrieved logs for pod {pod_name} in namespace {namespace} with {len(container_names)} containers")
            return Response(data={"containers": container_logs})
            
        except kubernetes.client.exceptions.ApiException as api_exc:
            # Check if it's a 404 not found error
            if api_exc.status == 404:
                logger.warning(f"Pod {pod_name} not found in namespace {namespace}")
                return Response(
                    {"error": f"Pod '{pod_name}' not found in namespace '{namespace}'"},
                    status=status.HTTP_404_NOT_FOUND
                )
            # Handle other API exceptions
            logger.error(f"Kubernetes API error for pod {pod_name}: {str(api_exc)}")
            return Response(
                {"error": f"Kubernetes API error: {str(api_exc)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        except Exception as e:
            logger.exception(f"Error retrieving logs for pod {pod_name}: {str(e)}")
            return Response(
                {"error": str(e)}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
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
        try:
            events = KubernetesDao.get_pod_events(pod_name=pod_name, namespace=namespace)
            logger.info(f"Retrieved events for pod {pod_name} in namespace {namespace}")
            
            # Format the events
            formatted_events = []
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
                formatted_events.append(event_info)
            
            return Response(data={"events": formatted_events})
            
        except kubernetes.client.exceptions.ApiException as api_exc:
            # Check if it's a 404 not found error
            if api_exc.status == 404:
                logger.warning(f"Pod {pod_name} not found in namespace {namespace}")
                return Response(
                    {"error": f"Pod '{pod_name}' not found in namespace '{namespace}'"},
                    status=status.HTTP_404_NOT_FOUND
                )
            # Handle other API exceptions
            logger.error(f"Kubernetes API error for pod {pod_name}: {str(api_exc)}")
            return Response(
                {"error": f"Kubernetes API error: {str(api_exc)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        except Exception as e:
            logger.exception(f"Error retrieving events for pod {pod_name}: {str(e)}")
            return Response(
                {"error": str(e)}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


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
            for status in (pod.status.container_statuses or []):
                state_info = {}
                if status.state:
                    if status.state.running:
                        state_info = {
                            "state": "running",
                            "started_at": status.state.running.started_at.isoformat() if status.state.running.started_at else None
                        }
                    elif status.state.waiting:
                        state_info = {
                            "state": "waiting",
                            "reason": status.state.waiting.reason,
                            "message": status.state.waiting.message
                        }
                    elif status.state.terminated:
                        state_info = {
                            "state": "terminated",
                            "exit_code": status.state.terminated.exit_code,
                            "reason": status.state.terminated.reason,
                            "message": status.state.terminated.message,
                            "started_at": status.state.terminated.started_at.isoformat() if status.state.terminated.started_at else None,
                            "finished_at": status.state.terminated.finished_at.isoformat() if status.state.terminated.finished_at else None
                        }
                
                container_status = {
                    "name": status.name,
                    "ready": status.ready,
                    "restart_count": status.restart_count,
                    "container_id": status.container_id,
                    "image": status.image,
                    "image_id": status.image_id,
                    "state": state_info
                }
                pod_info["container_statuses"].append(container_status)
                
            return Response(data=pod_info)
        
        except kubernetes.client.exceptions.ApiException as api_exc:
            # Check if it's a 404 not found error
            if api_exc.status == 404:
                logger.warning(f"Pod {pod_name} not found in namespace {namespace}")
                return Response(
                    {"error": f"Pod '{pod_name}' not found in namespace '{namespace}'"},
                    status=status.HTTP_404_NOT_FOUND
                )
            # Handle other API exceptions
            logger.error(f"Kubernetes API error for pod {pod_name}: {str(api_exc)}")
            return Response(
                {"error": f"Kubernetes API error: {str(api_exc)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        except Exception as e:
            logger.exception(f"Error retrieving pod description for {pod_name}: {str(e)}")
            return Response(
                {"error": str(e)}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

import json
import logging
import re

from rest_framework import serializers

from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from api.control_plane.compute import ComputeInterface
from api.sdk.oci_dao import OciComputeDao
from api.sdk.k8s_dao import KubernetesDao
from api.sdk.k8s_client import get_k8s_core_api
from utils.utils_json import JsonUtil
from utils.utils_json_encoder import CustomJSONEncoder
from utils import performance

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
        log_text = KubernetesDao.get_pod_log(name=pod_name, namespace=namespace)
        logger.info(f"Retrieved logs for pod {pod_name} in namespace {namespace}")

        # Split the log by newlines and create a JSON structure
        log_lines = log_text.splitlines()
        
        # Clean the log lines
        cleaned_log_lines = [self._clean_log_line(line) for line in log_lines]
        
        # Filter out empty lines after cleaning
        cleaned_log_lines = [line for line in cleaned_log_lines if line]
        
        log_data = {"logs": cleaned_log_lines}

        return Response(data=log_data)

    @performance(label='PodLogsViewSet.list_deployment_pods', log_info=True, emit_metric=True)
    def list_deployment_pods(self, request, deployment_uuid):
        """
        Get all pods with a label matching the deployment UUID.
        Returns a list of pod names with the label 'corrino/deployment-uuid=<deployment_uuid>'
        """
        # Get all namespaces
        namespaces = get_k8s_core_api().list_namespace().items
        
        result = []
        label_selector = f"corrino/deployment-uuid={deployment_uuid}"
        
        # For each namespace, check for pods with the label
        for namespace in namespaces:
            namespace_name = namespace.metadata.name
            try:
                # List pods in the namespace with the specific label
                pods = get_k8s_core_api().list_namespaced_pod(
                    namespace=namespace_name,
                    label_selector=label_selector
                ).items
                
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
        namespaces = get_k8s_core_api().list_namespace().items
        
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

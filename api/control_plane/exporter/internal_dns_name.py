"""
Internal DNS name export functionality.

This module handles extracting internal Kubernetes DNS names for services,
which can be used by other containers to connect within the cluster.
"""

import logging
import os
from api.sdk.k8s_dao import KubernetesDao
from .export_collector import ExportCollector
from .abstract_exporter import AbstractExporter
from api.exceptions import ExportingVariableError

logger = logging.getLogger("control")


class InternalDnsNameExporter(AbstractExporter):
    """
    Exporter for extracting internal DNS names from deployed Kubernetes Service resources.
    """

    @classmethod
    def get_export_type(cls) -> str:
        return "internal_dns_name"

    @classmethod
    def extract(cls, completed_command) -> str:
        """
        Extract internal_dns_name from deployed Kubernetes Service resources
        
        Args:
            completed_command: The completed Digest command object
            
        Returns:
            The internal DNS name if found
            
        Raises:
            ExportingVariableError: If no internal DNS name is found
        """
        # Look for service resources in deployed contexts
        for context_key in ['recipe_service']:  # Add more contexts as needed
            service_resources = ExportCollector.get_deployed_resources(
                completed_command, context_key, 'Service'
            )
            
            for resource in service_resources:
                name = resource.get('name')
                namespace = resource.get('namespace', 'default')
                
                try:
                    # Read the actual Service from Kubernetes to verify it exists
                    service = KubernetesDao.get_service_status(name=name, namespace=namespace)
                    
                    # Check if it's a ClusterIP service (the most common internal service type)
                    if service.spec and service.spec.type in ['ClusterIP', 'NodePort', 'LoadBalancer']:
                        # Build the internal DNS name using Kubernetes DNS pattern
                        cluster_domain = os.getenv("CLUSTER_DOMAIN", "cluster.local")
                        internal_dns_name = f"{name}.{namespace}.svc.{cluster_domain}"
                        
                        logger.debug(f"Built internal DNS name: {internal_dns_name} for service {name}")
                        return internal_dns_name
                
                except Exception as e:
                    raise ExportingVariableError(f'Error extracting internal DNS name from service {name} in {namespace}: {e}')
        
        raise ExportingVariableError(f'No internal DNS name found for {completed_command.get_canonical_name()} in {completed_command.get_sub_deployment_name()}')
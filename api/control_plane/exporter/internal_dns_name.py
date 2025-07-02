"""
Internal DNS name export functionality.

This module handles extracting internal Kubernetes DNS names for services,
which can be used by other containers to connect within the cluster.
"""

import logging
import os
from .main import ExportCollector

logger = logging.getLogger("control")


def extract_internal_dns_name(completed_command) -> str:
    """
    Extract internal_dns_name from deployed Kubernetes Service resources
    
    Args:
        completed_command: The completed Digest command object
        
    Returns:
        The internal DNS name if found, None otherwise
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
                from api.sdk.k8s_dao import KubernetesDao
                service = KubernetesDao.get_service_status(name=name, namespace=namespace)
                
                # Check if it's a ClusterIP service (the most common internal service type)
                if service.spec and service.spec.type in ['ClusterIP', 'NodePort', 'LoadBalancer']:
                    # Build the internal DNS name using Kubernetes DNS pattern
                    cluster_domain = os.getenv("CLUSTER_DOMAIN", "cluster.local")
                    internal_dns_name = f"{name}.{namespace}.svc.{cluster_domain}"
                    
                    logger.debug(f"Built internal DNS name: {internal_dns_name} for service {name}")
                    return internal_dns_name
                        
            except Exception as e:
                logger.debug(f"Could not extract internal DNS name from service {name} in {namespace}: {e}")
                continue
    
    # Fallback: if no service found, try to construct from deployment name
    deployment_name = completed_command.get_canonical_name()
    if deployment_name:
        # Use default namespace and cluster domain
        namespace = 'default'  # This could be made configurable
        cluster_domain = os.getenv("CLUSTER_DOMAIN", "cluster.local")
        fallback_dns_name = f"recipe-{deployment_name}.{namespace}.svc.{cluster_domain}"
        
        logger.debug(f"Using fallback internal DNS name: {fallback_dns_name}")
        return fallback_dns_name
    
    return None


# Register the internal_dns_name handler
ExportCollector.register_handler('internal_dns_name', extract_internal_dns_name) 
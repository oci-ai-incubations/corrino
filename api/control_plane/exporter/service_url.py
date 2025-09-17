"""
Service URL export functionality.

This module handles extracting service URLs from deployed Kubernetes resources
such as Ingress and LoadBalancer services.
"""

import logging
from .export_collector import ExportCollector
from .abstract_exporter import AbstractExporter
from api.exceptions import ExportingVariableError
from api.sdk.k8s_dao import KubernetesDao

logger = logging.getLogger("control")


class ServiceUrlExporter(AbstractExporter):
    """
    Exporter for extracting service URLs from deployed Kubernetes resources.
    """

    _service_cache = {}

    @classmethod
    def get_export_type(cls) -> str:
        return "service_url"

    @classmethod
    def extract(cls, completed_command) -> str:
        """
        Extract service_url from deployed Kubernetes resources
        
        Args:
            completed_command: The completed Digest command object
            
        Returns:
            The service URL if found
            
        Raises:
            ExportingVariableError: If no service URL is found
        """
        # First try to get from Ingress (preferred for public endpoints)
        service_url = cls._extract_from_ingress(completed_command)
        if service_url:
            return service_url
        
        # Fallback to LoadBalancer Service
        service_url = cls._extract_from_load_balancer_service(completed_command)
        if service_url:
            return service_url
        
        # Final fallback - use the original reconstruction logic
        service_endpoint = completed_command.get_service_endpoint()
        if service_endpoint:
            return f"http://{service_endpoint}"
        
        raise ExportingVariableError(f'No service URL found for {completed_command.get_canonical_name()} in {completed_command.get_sub_deployment_name()}')

    @classmethod
    def _extract_from_ingress(cls, completed_command) -> str:
        """Extract service_url from Ingress resources"""
        # Look for ingress resources in deployed contexts
        for context_key in ['recipe_ingress']:  # Add more contexts as needed
            ingress_resources = ExportCollector.get_deployed_resources(
                completed_command, context_key, 'Ingress'
            )
            
            for resource in ingress_resources:
                name = resource.get('name')
                namespace = resource.get('namespace', 'default')
                
                try:
                    # Read the actual Ingress from Kubernetes
                    ingress = KubernetesDao.get_ingress(name=name, namespace=namespace)
                    
                    # Extract host from spec.rules
                    if ingress.spec and ingress.spec.rules:
                        host = ingress.spec.rules[0].host
                        if host:
                            return f"http://{host}"
                            
                except Exception as e:
                    logger.error(f'Error extracting from ingress {name} in {namespace}: {e}')
        
        return None

    @classmethod
    def _extract_from_load_balancer_service(cls, completed_command) -> str:
        """Extract service_url from LoadBalancer Service resources"""
        # Look for service resources in deployed contexts  
        for context_key in ['recipe_service']:  # Add more contexts as needed
            service_resources = ExportCollector.get_deployed_resources(
                completed_command, context_key, 'Service'
            )
            
            for resource in service_resources:
                name = resource.get('name')
                namespace = resource.get('namespace', 'default')
                
                try:
                    # Use cached service status if it exists, otherwise fetch from Kubernetes
                    service = cls._get_cached_service_status(name=name, namespace=namespace)
                    
                    # Check if it's a LoadBalancer with external IP
                    if (service.spec and service.spec.type == 'LoadBalancer' and 
                        service.status and service.status.load_balancer and 
                        service.status.load_balancer.ingress):
                        
                        external_ip = service.status.load_balancer.ingress[0].ip
                        port = service.spec.ports[0].port if service.spec.ports else 80
                        if external_ip:
                            return f"http://{external_ip}:{port}"
                            
                except Exception as e:
                    logger.error(f'Error extracting from service {name} in {namespace}: {e}')
        
        return None

    @classmethod
    def _get_cached_service_status(cls, name: str, namespace: str):
        """
        Get service status with caching to avoid repeated k8s API calls.
        
        Args:
          name: The name of the service
          namespace: The namespace of the service
        
        Returns:
          Kubernetes service object
        """
        cache_key = (name, namespace)

        if cache_key not in cls._service_cache:
            logger.debug(f"Fetching service status for {name} in {namespace}")
            cls._service_cache[cache_key] = KubernetesDao.get_service_status(name=name, namespace=namespace)
        return cls._service_cache[cache_key]
"""
Service name export functionality.

This module handles extracting service names from deployed Kubernetes resources
such as Services.
"""

import logging
from .export_collector import ExportCollector
from .abstract_exporter import AbstractExporter
from api.exceptions import ExportingVariableError

logger = logging.getLogger("control")


class ServiceNameExporter(AbstractExporter):
    """
    Exporter for extracting service names from deployed Kubernetes resources.
    """

    @classmethod
    def get_export_type(cls) -> str:
        return "service_name"

    @classmethod
    def extract(cls, completed_command) -> str:
        """
        Extract service_name from deployed Kubernetes resources
        
        Args:
            completed_command: The completed Digest command object
            
        Returns:
            The service name if found
            
        Raises:
            ExportingVariableError: If no service name is found
        """
        # Look for service resources in deployed contexts
        for context_key in ['recipe_service']:  # Add more contexts as needed
            logger.debug(f"Getting service resources for context {context_key}")
            service_resources = ExportCollector.get_deployed_resources(
                completed_command, context_key, 'Service'
            )
            
            for resource in service_resources:
                logger.debug(f"Resource: {resource}")
                name = resource.get('name')
                if name:
                    logger.debug(f"Found service name: '{name}' from context {context_key}")
                    return name
        
        raise ExportingVariableError(f'No service name found for {completed_command.get_canonical_name()} in {completed_command.get_sub_deployment_name()}')

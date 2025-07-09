"""
Export functionality for deployment groups.

This module provides the common scaffolding and orchestration logic for
extracting export values from completed deployments.
"""

import logging
from typing import Dict

from api.exceptions import ExportingVariableError, ExportHandlerNotFoundError
from api.models import Deployment

logger = logging.getLogger("control")


class ExportCollector:
    """Main class for collecting exports from completed deployments"""
    
    # Registry of export handlers
    _handlers = {}
    
    @classmethod
    def register_exporter(cls, exporter_class):
        """
        Register an AbstractExporter class using its auto-generated export type.
        
        Args:
            exporter_class: A class that inherits from AbstractExporter
        """
        export_type = exporter_class.get_export_type()
        cls._handlers[export_type] = exporter_class
        logger.debug(f"Registered export handler for: {export_type}")
    
    @classmethod
    def collect_deployment_exports(cls, completed_command) -> Dict[str, str]:
        """
        Collect export values from a completed deployment by reading from Kubernetes objects
        
        Args:
            completed_command: The completed Digest command object
            
        Returns:
            Dictionary of export_type -> export_value
        """
        exports = {}
        sub_deployment_name = completed_command.get_sub_deployment_name()
        declared_exports = completed_command.get_sub_deployment_exports()
        
        if not declared_exports:
            logger.debug(f"No exports declared for {sub_deployment_name}")
            return exports
        
        logger.info(f"Collecting exports for {sub_deployment_name}: {declared_exports}")

        # Check if the deployment is ready for dependents
        try:
            deployment = Deployment.objects.get(pk=completed_command.get_key())
            if not deployment.is_ready_for_dependents():
                logger.info(f"Deployment {sub_deployment_name} is not ready for dependents (state: {deployment.state}), skipping export collection")
                return exports
        except Deployment.DoesNotExist:
            logger.warning(f"Deployment not found for {sub_deployment_name}, skipping export collection")
            return exports
        
        for export_type in declared_exports:
            if export_type in cls._handlers:
                try:
                    exporter_class = cls._handlers[export_type]
                    export_value = exporter_class.extract(completed_command)
                    
                    if export_value:
                        exports[export_type] = export_value
                        logger.info(f"Collected export {export_type}={export_value} from {sub_deployment_name}")
                    else:
                        logger.warning(f"Export {export_type} declared but could not extract value for {sub_deployment_name}")
                except Exception as e:
                    raise ExportingVariableError(f'Error extracting {export_type} from {sub_deployment_name}: {e}')
            else:
                raise ExportHandlerNotFoundError(f"No handler registered for export type: {export_type}")
        
        return exports
    
    @classmethod
    def get_deployed_resources(cls, completed_command, context_key: str, resource_kind: str = None):
        """
        Helper method to get deployed resources from a specific context
        
        Args:
            completed_command: The completed Digest command object
            context_key: The context key to look for resources in
            resource_kind: Optional filter by Kubernetes resource kind
            
        Returns:
            List of matching resources
        """
        try:
            resources = completed_command.get_context_data(context_key=context_key, data_key='resources')
            if not resources:
                return []
            
            if resource_kind:
                return [r for r in resources if r.get('kind') == resource_kind]
            return resources
            
        except Exception as e:
            logger.debug(f"Could not get resources from context {context_key}: {e}")
            return []

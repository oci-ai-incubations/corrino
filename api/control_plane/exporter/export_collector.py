"""
Export functionality for deployment groups.

This module provides the common scaffolding and orchestration logic for
extracting export values from completed deployments.
"""

import logging
from typing import Dict

from api.exceptions import ExportingVariableError, ExportHandlerNotFoundError
from api.models.deployment import Deployment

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
        sub_deployment_name = completed_command.get_sub_deployment_name()
        declared_exports = completed_command.get_sub_deployment_exports()
        
        if not declared_exports:
            logger.debug(f"No exports declared for {sub_deployment_name}")
            return {}
        
        logger.debug(f"Collecting exports for {sub_deployment_name}: {declared_exports}")

        if not cls._is_deployment_ready_for_exports(completed_command, sub_deployment_name):
            return {}
        
        return cls._collect_exports_from_handlers(completed_command, declared_exports, sub_deployment_name)
    
    @classmethod
    def _is_deployment_ready_for_exports(cls, completed_command, sub_deployment_name: str) -> bool:
        """
        Check if the deployment is ready for dependent exports
        
        Args:
            completed_command: The completed Digest command object
            sub_deployment_name: Name of the sub-deployment
            
        Returns:
            True if deployment is ready, False otherwise
        """
        try:
            deployment = Deployment.objects.get(pk=completed_command.get_key())
            if not deployment.is_ready_for_dependents():
                logger.debug(f"Deployment {sub_deployment_name} is not ready for dependents (state: {deployment.state}), skipping export collection")
                return False
            return True
        except Deployment.DoesNotExist:
            logger.warning(f"Deployment not found for {sub_deployment_name}, skipping export collection")
            return False
    
    @classmethod
    def _collect_exports_from_handlers(cls, completed_command, declared_exports, sub_deployment_name: str) -> Dict[str, str]:
        """
        Collect exports using registered handlers
        
        Args:
            completed_command: The completed Digest command object
            declared_exports: List of export types to collect
            sub_deployment_name: Name of the sub-deployment
            
        Returns:
            Dictionary of export_type -> export_value
        """
        exports = {}
        
        for export_type in declared_exports:
            cls._validate_export_handler_exists(export_type)
            export_value = cls._extract_single_export(completed_command, export_type, sub_deployment_name)
            exports[export_type] = export_value
            logger.debug(f"Collected export {export_type}={export_value} from {sub_deployment_name}")
        
        return exports
    
    @classmethod
    def _validate_export_handler_exists(cls, export_type: str) -> None:
        """
        Validate that a handler exists for the given export type
        
        Args:
            export_type: The export type to validate
            
        Raises:
            ExportHandlerNotFoundError: If no handler is registered for the export type
        """
        if export_type not in cls._handlers:
            raise ExportHandlerNotFoundError(f"No handler registered for export type: {export_type}")
    
    @classmethod
    def _extract_single_export(cls, completed_command, export_type: str, sub_deployment_name: str) -> str:
        """
        Extract a single export value using its registered handler
        
        Args:
            completed_command: The completed Digest command object
            export_type: The type of export to extract
            sub_deployment_name: Name of the sub-deployment
            
        Returns:
            The extracted export value
            
        Raises:
            ExportingVariableError: If extraction fails or returns empty value
        """
        try:
            exporter_class = cls._handlers[export_type]
            export_value = exporter_class.extract(completed_command)
            
            if not export_value:
                raise ExportingVariableError(f"Export {export_type} declared but could not extract value for {sub_deployment_name}")
            
            return export_value
        except Exception as e:
            raise ExportingVariableError(f'Error extracting {export_type} from {sub_deployment_name}: {e}')
    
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

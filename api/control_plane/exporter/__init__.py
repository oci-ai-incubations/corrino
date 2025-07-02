"""
Export functionality for deployment groups.

This package provides export collection capabilities for multi-container deployments.
"""

from .export_collector import ExportCollector
from .service_url import extract_service_url
from .internal_dns_name import extract_internal_dns_name

# Register the handlers
ExportCollector.register_handler('service_url', extract_service_url)
ExportCollector.register_handler('internal_dns_name', extract_internal_dns_name)

__all__ = ['ExportCollector'] 
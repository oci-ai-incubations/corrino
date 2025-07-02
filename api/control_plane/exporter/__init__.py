"""
Export functionality for deployment groups.

This package provides export collection capabilities for multi-container deployments.
"""

from .main import ExportCollector

# Import all handlers to register them
from . import service_url
from . import internal_dns_name

__all__ = ['ExportCollector'] 
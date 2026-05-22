# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
"""
Export functionality for deployment groups.

This package provides export collection capabilities for multi-container deployments.
"""

from .export_collector import ExportCollector
from .internal_dns_name import InternalDnsNameExporter
from .service_name import ServiceNameExporter
from .service_url import ServiceUrlExporter

# Register the class-based exporters
ExportCollector.register_exporter(ServiceUrlExporter)
ExportCollector.register_exporter(InternalDnsNameExporter)
ExportCollector.register_exporter(ServiceNameExporter)

__all__ = ["ExportCollector", "ServiceUrlExporter", "InternalDnsNameExporter", "ServiceNameExporter"]

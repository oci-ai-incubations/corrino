# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
"""
Internal DNS name export functionality.

This module handles extracting internal Kubernetes DNS names for services,
which can be used by other containers to connect within the cluster.
"""

import logging
import os

from api.exceptions import ExportingVariableError
from api.sdk.k8s_dao import KubernetesDao

from .abstract_exporter import AbstractExporter
from .export_collector import ExportCollector

logger = logging.getLogger("control")


class InternalDnsNameExporter(AbstractExporter):
    """
    Exporter for extracting internal DNS names from deployed Kubernetes Service resources.
    """

    _service_cache = {}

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
        for context_key in ["recipe_service"]:  # Add more contexts as needed
            service_resources = ExportCollector.get_deployed_resources(completed_command, context_key, "Service")

            for resource in service_resources:
                name = resource.get("name")
                namespace = resource.get("namespace", "default")

                try:
                    # Use cached service status if it exists, otherwise fetch from Kubernetes
                    service = cls._get_cached_service_status(name=name, namespace=namespace)

                    # Check if it's a ClusterIP service (the most common internal service type)
                    if service.spec and service.spec.type in ["ClusterIP", "NodePort", "LoadBalancer"]:
                        # Build the internal DNS name using Kubernetes DNS pattern
                        cluster_domain = os.getenv("CLUSTER_DOMAIN", "cluster.local")
                        internal_dns_name = f"{name}.{namespace}.svc.{cluster_domain}"

                        logger.debug(f"Built internal DNS name: {internal_dns_name} for service {name}")
                        return internal_dns_name

                except Exception as e:
                    raise ExportingVariableError(
                        f"Error extracting internal DNS name from service {name} in {namespace}: {e}"
                    ) from e

        raise ExportingVariableError(
            f"No internal DNS name found for {completed_command.get_canonical_name()} "
            f"in {completed_command.get_sub_deployment_name()}"
        )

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

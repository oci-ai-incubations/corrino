# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from django.http import HttpResponse
from django.views import View
from prometheus_client import CONTENT_TYPE_LATEST, Gauge, generate_latest
from rest_framework import status
from rest_framework.permissions import AllowAny

from api.drf.deployment import Digest, DigestRecord
from api.models.deployment import Deployment
from utils import performance

logger = logging.getLogger("drf")


class MetricsViewSet(View):
    permission_classes = [AllowAny]

    LABEL_METRIC = Gauge(
        "corrino_info",
        "Expose labels for Prometheus lookup",
        [
            "cluster_ocid",
            "nodepool_ocid",
            "experiment_name",
            "canonical_name",
            "recipe_mode",
            "is_shared_node_pool",
            "shared_node_pool_selector",
            "recipe_status",
        ],
    )

    @performance(label="MetricsViewSet.get", log_info=True, emit_metric=True)
    def get(self, request):
        try:
            items = Deployment.get_eligible_entries()
            self.LABEL_METRIC.clear()
            for deployment in items:
                record = DigestRecord(deployment.command)
                digest = Digest(record.digest)
                if digest.get_recipe_mode() == "service" or digest.get_recipe_mode() == "job":
                    metrics_data = {}
                    metrics_data.setdefault("experiment_name", digest.get_deployment_name())
                    metrics_data.setdefault("canonical_name", digest.get_canonical_name())
                    metrics_data.setdefault("nodepool_ocid", digest.get_data("node_pool_id"))
                    metrics_data.setdefault("cluster_ocid", digest.get_data("oke_cluster_id"))
                    metrics_data.setdefault("recipe_mode", digest.get_recipe_mode())
                    metrics_data.setdefault("is_shared_node_pool", digest.is_recipe_using_shared_node_pool())
                    metrics_data.setdefault(
                        "shared_node_pool_selector", digest.get_recipe_using_shared_node_pool_selector()
                    )
                    metrics_data.setdefault("recipe_status", deployment.state)
                    # Set the labels for each deployment in the Prometheus gauge
                    self.LABEL_METRIC.labels(**metrics_data).set(1)

            # Generate the latest metrics in Prometheus format
            metrics_output = generate_latest()

            return HttpResponse(metrics_output, content_type=CONTENT_TYPE_LATEST, status=status.HTTP_200_OK)

        except Exception as e:
            logger.exception(e)
            return HttpResponse(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

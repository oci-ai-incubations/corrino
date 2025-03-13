from prometheus_client import generate_latest, CONTENT_TYPE_LATEST, Gauge
import logging
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from utils import performance

from api.drf.deployment import DigestRecord
from api.models import Deployment

logger = logging.getLogger("drf")
# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

LABEL_METRIC = Gauge(
    "corrino_info", "Expose labels for Prometheus lookup", ["cluster_ocid", "nodepool_ocid", "experiment_name"]
)

class MetricsViewSet(ViewSet):

    permission_classes = [IsAuthenticated]

    @performance(label='MetricsViewSet.list', log_info=True, emit_metric=True)
    def list(self, request):

        try:
            items = Deployment.get_eligible_entries()

            for deployment in items:
                metrics_data={}
                record = DigestRecord(deployment.command)
                metrics_data.setdefault("experiment_name", record.digest.get('data')["recipe"]["deployment_name"])
                metrics_data.setdefault("nodepool_ocid", record.digest.get('data')["node_pool_id"])
                metrics_data.setdefault("cluster_ocid", record.digest.get('data')["oke_cluster_id"])
                # Set the labels for each deployment in the Prometheus gauge
                LABEL_METRIC.labels(**metrics_data).set(1)
            # Generate the latest metrics in Prometheus format
            metrics_output = generate_latest()

            return Response(metrics_output, content_type=CONTENT_TYPE_LATEST, status=status.HTTP_200_OK)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)
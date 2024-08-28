import logging

from django import db
from rest_framework import serializers
from rest_framework import status
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet
from rest_framework.permissions import IsAuthenticated

from api.cmd import CorrinoCmd
from api.control_plane.manager import ControlPlaneManager
from api.exceptions import RecipeSchemaValidationError
from api.models import Deployment
from utils import performance, JsonUtil
from django.conf import settings

from rest_framework import serializers

from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from api.sdk.k8s_client import KubernetesDao
from utils import performance


logger = logging.getLogger("corrino")


class WorkspaceSerializer(serializers.Serializer):

    def create(self, validated_data):
        pass

    def update(self, instance, validated_data):
        pass


class WorkspaceViewSet(ViewSet):

    permission_classes = [IsAuthenticated]

    @performance(label='WorkspaceViewSet', log_info=True, emit_metric=True)
    def list(self, request):

        data = {
          "system": {
            "tenancy_id": settings.TENANCY_ID,
            "compartment_id": settings.COMPARTMENT_ID,
            "oke_cluster_id": settings.OKE_CLUSTER_ID,
            "region": settings.REGION_NAME,
            "public_ip": None,
            "public_domain": None,
            "service_url": None
          },
          "mlflow": {
            "public_domain": None,
            "service_url": None
          },
          "grafana": {
            "public_domain": None,
            "service_url": None
          },
          "prometheus": {
            "public_domain": None,
            "service_url": None
          },
          "open_telemetry": {
            "public_domain": None,
            "service_url": None
          }
        }

        schema = JsonUtil.get_json_schema_file_contents("workspace.schema.json")
        JsonUtil.validate_json_schema(instance=data, schema=schema)

        return Response(data=data)


class WorkspacePodViewSet(viewsets.ViewSet):
    """
    A simple ViewSet for listing or retrieving data.
    """

    permission_classes = [IsAuthenticated]

    @performance(label='WorkspacePodViewSet', log_info=True, emit_metric=True)
    def list(self, request):

        items = KubernetesDao.get_pod_list_all()

        response = []
        for item in items:
            metadata = item.metadata
            response.append({"name": metadata.name, "namespace": metadata.namespace, "labels": metadata.labels})

        return Response(data=response)


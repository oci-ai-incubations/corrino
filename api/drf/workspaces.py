import logging

from rest_framework.viewsets import ViewSet

from api.control_plane.cluster import ClusterInterface
from utils import JsonUtil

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

        workspace = ClusterInterface.get_workspace()
        schema = JsonUtil.get_json_schema_file_contents("workspace.schema.json")
        JsonUtil.validate_json_schema(instance=workspace, schema=schema)
        return Response(data=workspace)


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


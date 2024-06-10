import json
import logging

from rest_framework import serializers

from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from api.clients.k8s_client import get_pod_list_all
from api.clients.oci_dao import OciComputeDao
from utils.utils_json import JsonUtil
from utils.utils_json_encoder import CustomJSONEncoder
from utils.utils_performance import performance

logger = logging.getLogger("app")

class K8sSerializer(serializers.Serializer):
    """
    https://stackoverflow.com/questions/45532965/django-rest-framework-serializer-without-a-model
    """

    data = serializers.JSONField()

    def create(self, validated_data):
        pass

    def update(self, instance, validated_data):
        pass


class K8sPodViewSet(viewsets.ViewSet):
    """
    A simple ViewSet for listing or retrieving data.
    """

    permission_classes = [IsAuthenticated]

    @performance(label='K8sPodViewSet', log_info=True, emit_metric=True)
    def list(self, request):

        items = get_pod_list_all()

        response = []
        for item in items:
            metadata = item.metadata
            response.append({"name": metadata.name, "namespace": metadata.namespace})

        return Response(data=response)


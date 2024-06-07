import json
import logging

from rest_framework import serializers

from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from api.clients.oci_dao import OciComputeDao
from utils.utils_json import JsonUtil
from utils.utils_json_encoder import CustomJSONEncoder
from utils.utils_performance import performance

logger = logging.getLogger("app")

class ShapeSerializer(serializers.Serializer):
    """
    https://stackoverflow.com/questions/45532965/django-rest-framework-serializer-without-a-model
    """

    data = serializers.JSONField()

    def create(self, validated_data):
        pass

    def update(self, instance, validated_data):
        pass


class ShapeViewSet(viewsets.ViewSet):
    """
    A simple ViewSet for listing or retrieving data.
    """

    permission_classes = [IsAuthenticated]

    @performance(label='ShapeViewSet', log_info=True, emit_metric=True)
    def list(self, request):

        data = OciComputeDao.get_compute_shapes()
        # marshalled_json = json.loads(str(data))
        # return Response(data=marshalled_json)
        return Response(data=JsonUtil.normalize_oci_response(data))


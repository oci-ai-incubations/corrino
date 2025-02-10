import json
import logging

from rest_framework import serializers

from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from api.control_plane.compute import ComputeInterface
from api.sdk.oci_dao import OciComputeDao
from utils.utils_json import JsonUtil
from utils.utils_json_encoder import CustomJSONEncoder
from utils import performance

logger = logging.getLogger("drf")

class LimitsSerializer(serializers.Serializer):
    """
    https://stackoverflow.com/questions/45532965/django-rest-framework-serializer-without-a-model
    """

    data = serializers.JSONField()

    def create(self, validated_data):
        pass

    def update(self, instance, validated_data):
        pass


class ComputeLimitViewSet(viewsets.ViewSet):
    """
    A simple ViewSet for listing or retrieving data.
    """

    permission_classes = [IsAuthenticated]

    @performance(label='ComputeLimitViewSet', log_info=True, emit_metric=True)
    def list(self, request):

        data = ComputeInterface.get_compute_limits()
        return Response(data=JsonUtil.normalize_oci_response(data))

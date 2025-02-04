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

        data = ComputeInterface.get_compute_shapes()
        return Response(data=JsonUtil.normalize_oci_response(data))



class GpuShapeAvailabilityViewSet(viewsets.ViewSet):
    """
    A simple ViewSet for listing or retrieving data.
    """

    permission_classes = [IsAuthenticated]

    @performance(label='GpuShapeAvailabilityViewSet', log_info=True, emit_metric=True)
    def list(self, request):

        data = ComputeInterface.get_gpu_shape_availability_report()
        return Response(data=data)
    
    
class GpuQuotaCapacityViewSet(viewsets.ViewSet):
    """
    Returns raw ResourceAvailability data for each quota_name of each shape.
    Essentially calls ComputeInterface.get_raw_resource_availabilities_for_shapes().
    """

    permission_classes = [IsAuthenticated]

    @performance(label='GpuQuotaCapacityViewSet', log_info=True, emit_metric=True)
    def list(self, request):
        data = ComputeInterface.get_quota_and_capacity_for_gpu_shapes()
        return Response(data=data)

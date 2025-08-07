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

from drf_spectacular.utils import (
    extend_schema,
    extend_schema_serializer,
    inline_serializer,
    OpenApiParameter,
    OpenApiTypes,
    OpenApiExample,
    OpenApiResponse,
    OpenApiRequest,
)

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

# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

class GpuShapeAvailabilitySerializer(serializers.Serializer):
    """
    https://stackoverflow.com/questions/45532965/django-rest-framework-serializer-without-a-model
    """
    availability_domain = serializers.CharField()
    availability_status = serializers.CharField()
    count = serializers.CharField()
    error_message = serializers.CharField()

    def create(self, validated_data):
        pass

    def update(self, instance, validated_data):
        pass

class GpuShapeAvailabilityOuterSerializer(serializers.Serializer):
    """
    https://stackoverflow.com/questions/45532965/django-rest-framework-serializer-without-a-model
    """
    shape = serializers.CharField()
    total = serializers.CharField()
    where = serializers.ListField(child=serializers.ListField(child=GpuShapeAvailabilitySerializer()))
    
    def create(self, validated_data):
        pass

    def update(self, instance, validated_data):
        pass

# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

class GpuQuotaCapacityLocationSerializer(serializers.Serializer):
    """
    https://stackoverflow.com/questions/45532965/django-rest-framework-serializer-without-a-model
    """

    availability_domain = serializers.CharField()
    availability_status = serializers.CharField()
    count = serializers.IntegerField()
    error_message = serializers.CharField()

    def create(self, validated_data):
        pass

    def update(self, instance, validated_data):
        pass

class GpuQuotaCapacityQuotaAvailabilitySerializer(serializers.Serializer):
    """
    https://stackoverflow.com/questions/45532965/django-rest-framework-serializer-without-a-model
    """

    availability_domain = serializers.CharField()
    quota_policy_in_effect = serializers.CharField()
    remaining_quota = serializers.IntegerField()
    quota_used = serializers.IntegerField()

    def create(self, validated_data):
        pass

    def update(self, instance, validated_data):
        pass

class GpuQuotaCapacityQuotaSerializer(serializers.Serializer):
    """
    https://stackoverflow.com/questions/45532965/django-rest-framework-serializer-without-a-model
    """

    limit_name = serializers.CharField()
    limit_scope = serializers.CharField()
    ad_availabilities = serializers.ListField(child=GpuQuotaCapacityQuotaAvailabilitySerializer())

    def create(self, validated_data):
        pass

    def update(self, instance, validated_data):
        pass

class GpuQuotaCapacitySerializer(serializers.Serializer):
    """
    https://stackoverflow.com/questions/45532965/django-rest-framework-serializer-without-a-model
    """

    shape = serializers.CharField()
    region = serializers.CharField()
    capacity = serializers.ListField(child=GpuQuotaCapacityLocationSerializer())
    quota = serializers.ListField(child=GpuQuotaCapacityQuotaSerializer())

    def create(self, validated_data):
        pass

    def update(self, instance, validated_data):
        pass

# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

GPU_CAPACITY_EXAMPLE = OpenApiExample(
    "Successful oci gpu capacity details retrieval",
    summary="GPU capacity list successful retrieval example",
    value=[
        {
            "shape": "VM.GPU.A10.1",
            "total": 131,
            "where": [
            {
                "availability_domain": "TrcQ:EU-FRANKFURT-1-AD-1",
                "availability_status": "AVAILABLE",
                "count": 37,
                "error_message": "None"
            },
            {
                "availability_domain": "TrcQ:EU-FRANKFURT-1-AD-2",
                "availability_status": "AVAILABLE",
                "count": 59,
                "error_message": "None"
            },
            {
                "availability_domain": "TrcQ:EU-FRANKFURT-1-AD-3",
                "availability_status": "AVAILABLE",
                "count": 35,
                "error_message": "None"
            }
            ]
        },
        {
            "shape": "VM.GPU.A10.2",
            "total": 58,
            "where": [
            {
                "availability_domain": "TrcQ:EU-FRANKFURT-1-AD-1",
                "availability_status": "AVAILABLE",
                "count": 17,
                "error_message": "None"
            },
            {
                "availability_domain": "TrcQ:EU-FRANKFURT-1-AD-2",
                "availability_status": "AVAILABLE",
                "count": 26,
                "error_message": "None"
            },
            {
                "availability_domain": "TrcQ:EU-FRANKFURT-1-AD-3",
                "availability_status": "AVAILABLE",
                "count": 15,
                "error_message": "None"
            }
            ]
        }
    ],
    response_only=True
)

# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

GPU_QUOTA_CAPACITY_EXAMPLE = OpenApiExample(
    "Successful oci gpu quota retrieval",
    summary="GPU quota list successful retrieval example",
    value=[
        {
            "shape": "VM.GPU.A10.1",
            "region": "eu-frankfurt-1",
            "capacity": {
            "shape": "VM.GPU.A10.1",
            "total": 130,
            "where": [
                {
                "availability_domain": "TrcQ:EU-FRANKFURT-1-AD-1",
                "availability_status": "AVAILABLE",
                "count": 37,
                "error_message": "None"
                },
                {
                "availability_domain": "TrcQ:EU-FRANKFURT-1-AD-2",
                "availability_status": "AVAILABLE",
                "count": 57,
                "error_message": "None"
                }
                ]
            }
        }
    ],
    response_only=True 
)  


# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

class ShapeViewSet(viewsets.ViewSet):
    """
    API for getting the gpu shape details.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = ShapeSerializer

    @extend_schema(
        operation_id="oci_shapes_list",
        summary="List of oci shapes",
        description="""**Retrieve details about OCI shapes**""",
        responses={
            200: OpenApiResponse(description="OCI shapes retrieved successfully"),
            500: OpenApiResponse(description="Internal server error")
        },
        tags=["oci_shapes"]
    )
    @performance(label='ShapeViewSet', log_info=True, emit_metric=True)
    def list(self, request):

        data = ComputeInterface.get_compute_shapes()
        return Response(data=JsonUtil.normalize_oci_response(data))



class GpuShapeAvailabilityViewSet(viewsets.ViewSet):
    """
    API for getting the gpu shape availability details.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = GpuShapeAvailabilityOuterSerializer

    @extend_schema(
        operation_id="oci_gpu_capacity_retrieve",
        summary="List of oci gpu capacities",
        description="""**Retrieve all gpu capacities information and their availability domain**""",
        responses={
            200: OpenApiResponse(response=GpuShapeAvailabilityOuterSerializer, description="OCI gpu capacities retrieved successfully", examples=[GPU_CAPACITY_EXAMPLE]),
            500: OpenApiResponse(description="Internal server error")
        },
        tags=["oci_gpu_capacity"]
    )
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
    serializer_class = GpuQuotaCapacitySerializer

    @extend_schema(
        operation_id="oci_gpu_quota_capacity_retrieve",
        summary="List of gpu quotas",
        description="""**Retrieve all the gpu shapes information along with their quota availability**""",
        responses={
            200: OpenApiResponse(response=GpuQuotaCapacitySerializer, description="OCI gpu quotas retrieved successfully", examples=[GPU_QUOTA_CAPACITY_EXAMPLE]),
            500: OpenApiResponse(description="Internal server error")
        },
        tags=["oci_gpu_quota_capacity"]
    )
    @performance(label='GpuQuotaCapacityViewSet', log_info=True, emit_metric=True)
    def list(self, request):
        data = ComputeInterface.get_quota_and_capacity_for_gpu_shapes()
        return Response(data=data)

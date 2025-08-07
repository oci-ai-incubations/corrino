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

class LimitsRecord:
    def __init__(self, availability_domain, name, scope_type, value):
        self.availability_domain = availability_domain
        self.name = name
        self.scope_type = scope_type
        self.value = value

class LimitsSerializer(serializers.Serializer):
    """
    https://stackoverflow.com/questions/45532965/django-rest-framework-serializer-without-a-model
    """

    availability_domain = serializers.CharField()
    name = serializers.CharField()
    scope_type = serializers.CharField()
    value = serializers.CharField()

    def create(self, validated_data):
        pass

    def update(self, instance, validated_data):
        pass

LIMITS_RETRIEVAL_EXAMPLE = OpenApiExample(
    "Successful oci compute limits retrieval",
    summary="Compute limits successful retrieval example",
    value=[
        {
            "availability_domain": "TrcQ:EU-FRANKFURT-1-AD-1",
            "name": "bigdata-e5t-core-count",
            "scope_type": "AD",
            "value": 0
        },
        {
            "availability_domain": "TrcQ:EU-FRANKFURT-1-AD-2",
            "name": "bigdata-e5t-core-count",
            "scope_type": "AD",
            "value": 0
        }
    ],
    response_only=True
)


class ComputeLimitViewSet(viewsets.ViewSet):
    """
    API for getting the oci compute limits.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = LimitsSerializer

    @extend_schema(
            operation_id="oci_compute_limits_list",
            summary="List of oci compute limits",
            description="""**Retrieve information about OCI compute limit**""",
            responses={
                200: OpenApiResponse(response=LimitsSerializer, description="OCI compute limits retrieved successfully", examples=[LIMITS_RETRIEVAL_EXAMPLE]),
                500: OpenApiResponse(description="Internal server error")
            },
            tags=["oci_compute_limits"]
        )
    @performance(label='ComputeLimitViewSet', log_info=True, emit_metric=True)
    def list(self, request):

        data = ComputeInterface.get_compute_limits()
        return Response(data=JsonUtil.normalize_oci_response(data))

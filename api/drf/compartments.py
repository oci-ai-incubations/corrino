import json
import logging

from rest_framework import serializers
from rest_framework import status
from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from django.conf import settings

from api.sdk.oci_dao import OciIdentityDao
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

class CompartmentSerializer(serializers.Serializer):
    """
    https://stackoverflow.com/questions/45532965/django-rest-framework-serializer-without-a-model
    """

    data = serializers.JSONField()

    def create(self, validated_data):
        pass

    def update(self, instance, validated_data):
        pass


class TenancyInternalReservedSerializer(serializers.Serializer):
    """
    https://stackoverflow.com/questions/45532965/django-rest-framework-serializer-without-a-model
    """

    CostCenter = serializers.CharField()
    OwnerEmail = serializers.CharField()
    ServiceType = serializers.CharField()
    UsageType = serializers.CharField()

    def create(self, validated_data):
        pass

    def update(self, instance, validated_data):
        pass


class TenancySerializer(serializers.Serializer):
    """
    https://stackoverflow.com/questions/45532965/django-rest-framework-serializer-without-a-model
    """

    defined_tags = TenancyInternalReservedSerializer()
    description = serializers.CharField()
    freeform_tags = serializers.DictField()
    home_region_key = serializers.CharField()
    id = serializers.CharField()
    name = serializers.CharField()
    upi_idcs_compatibility_layer_endpoint = serializers.CharField()

    def create(self, validated_data):
        pass

    def update(self, instance, validated_data):
        pass

# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------
TENANCY_EXAMPLE = OpenApiExample(
    "Successful oci tenancy details retrieval",
    summary="Tenancy successful retrieval example",
    value=[
       {
        "defined_tags": {
            "OracleInternalReserved": {
            "CostCenter": "...",
            "OwnerEmail": "...",
            "ServiceType": "IaaS",
            "UsageType": "development-qa-test"
            }
        },
        "description": "...",
        "freeform_tags": {},
        "home_region_key": "IAD",
        "id": "...",
        "name": "...",
        "upi_idcs_compatibility_layer_endpoint": None
        }
    ],
    response_only=True
)
# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

class CompartmentViewSet(viewsets.ViewSet):
    """
    API for getting OCI Compartment details.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = CompartmentSerializer

    @extend_schema(
        operation_id="oci_compartments_retrieve",
        summary="List of oci compartment details",
        description="""**Retrieve information about oci compartment**""",
        responses={
            200: OpenApiResponse(response=CompartmentSerializer, description="OCI compartment details retrieved successfully"),
            500: OpenApiResponse(description="Internal server error")
        },
        tags=["oci_compartments"]
    )
    @performance(label='CompartmentViewSet', log_info=True, emit_metric=True)
    def list(self, request):

        data = OciIdentityDao.get_compartments()
        marshalled_json = json.loads(str(data))
        return Response(data=marshalled_json)


class TenancyViewSet(viewsets.ViewSet):
    """
    API for getting OCI tenancy details.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = TenancySerializer

    @extend_schema(
            operation_id="oci_tenancy_retrieve",
            summary="OCI Tenany details",
            description="""**Retrieve details about your OCI tenancy including the id, home region key etc.**""",
            responses={
                200: OpenApiResponse(response=TenancySerializer, description="OCI tenancy details retrieved successfully", examples=[TENANCY_EXAMPLE]),
                500: OpenApiResponse(description="Internal server error")
            },
            tags=["oci_tenancy"]
    )
    @performance(label='TenancyViewSet', log_info=True, emit_metric=True)
    def list(self, request):

        data = OciIdentityDao.get_tenancy()
        return Response(data=JsonUtil.normalize_oci_response(data))
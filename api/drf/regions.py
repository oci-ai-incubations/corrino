import json
import logging

from rest_framework import serializers

from rest_framework import status
from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated

from api.sdk.oci_dao import OciIdentityDao
from utils.utils_json import JsonUtil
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

class RegionSerializer(serializers.Serializer):
    """
    https://stackoverflow.com/questions/45532965/django-rest-framework-serializer-without-a-model
    """

    key = serializers.CharField()
    name = serializers.CharField()

    def create(self, validated_data):
        pass

    def update(self, instance, validated_data):
        pass

class RegionSubscriptionSerializer(serializers.Serializer):
    """
    https://stackoverflow.com/questions/45532965/django-rest-framework-serializer-without-a-model
    """

    is_home_region = serializers.BooleanField()
    region_key = serializers.CharField()
    region_name = serializers.CharField()
    status = serializers.CharField()

    def create(self, validated_data):
        pass

    def update(self, instance, validated_data):
        pass

# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

REGION_EXAMPLE = OpenApiExample(
    "Successful oci regions details retrieval",
    summary="Regions list successful retrieval example",
    value=[
        {
            "key": "ABL",
            "name": "us-abilene-1"
        },
        {
            "key": "AGA",
            "name": "us-saltlake-2"
        }
    ],
    response_only=True
)
# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

REGION_SUBSCRIPTIONS_EXAMPLE = OpenApiExample(
    "Successful oci region subscription details retrieval",
    summary="Regions subscription list successful retrieval example",
    value=[
       {
            "is_home_region": False,
            "region_key": "AMS",
            "region_name": "eu-amsterdam-1",
            "status": "READY"
        },
        {
            "is_home_region": False,
            "region_key": "BMC",
            "region_name": "us-saltlake-1",
            "status": "READY"
        }
    ],
    response_only=True
)
# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

class RegionViewSet(viewsets.ViewSet):
    """
    API for getting the oci regions.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = RegionSerializer

    @extend_schema(
        operation_id="oci_regions_list",
        summary="List of oci regions",
        description="""**Retrieve a list of all the oci regions**""",
        responses={
            200: OpenApiResponse(response=RegionSerializer, description="OCI regions retrieved successfully", examples=[REGION_EXAMPLE]),
            500: OpenApiResponse(description="Internal server error")
        },
        tags=["oci_regions"]
    )
    @performance(label='RegionViewSet', log_info=True, emit_metric=True)
    def list(self, request):

        data = OciIdentityDao.get_regions()
        return Response(data=JsonUtil.normalize_oci_response(data))
    

class RegionSubscriptionViewSet(viewsets.ViewSet):
    """
    API for getting the oci region subscriptions.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = RegionSubscriptionSerializer

    @extend_schema(
        operation_id="oci_region_subscriptions_list",
        summary="List of oci region subscriptions",
        description="""**Retrieve the details of all the oci region subscriptions**""",
        responses={
            200: OpenApiResponse(response=RegionSubscriptionSerializer, description="OCI region subscriptions retrieved successfully", examples=[REGION_SUBSCRIPTIONS_EXAMPLE]),
            500: OpenApiResponse(description="Internal server error")
        },
        tags=["oci_region_subscriptions"]
    )
    @performance(label='RegionSubscriptionViewSet', log_info=True, emit_metric=True)
    def list(self, request):

        data = OciIdentityDao.get_region_subscriptions()
        return Response(data=JsonUtil.normalize_oci_response(data))



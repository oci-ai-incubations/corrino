# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiResponse,
    extend_schema,
)
from rest_framework import serializers, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from api.sdk.oci_dao import OciIdentityDao
from utils import performance
from utils.utils_json import JsonUtil

logger = logging.getLogger("drf")


class RegionSerializer(serializers.Serializer):
    key = serializers.CharField()
    name = serializers.CharField()

    def create(self, validated_data):
        pass

    def update(self, instance, validated_data):
        pass


class RegionSubscriptionSerializer(serializers.Serializer):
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
    value=[{"key": "ABL", "name": "us-abilene-1"}, {"key": "AGA", "name": "us-saltlake-2"}],
    response_only=True,
)
# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

REGION_SUBSCRIPTIONS_EXAMPLE = OpenApiExample(
    "Successful oci region subscription details retrieval",
    summary="Regions subscription list successful retrieval example",
    value=[
        {"is_home_region": False, "region_key": "AMS", "region_name": "eu-amsterdam-1", "status": "READY"},
        {"is_home_region": False, "region_key": "BMC", "region_name": "us-saltlake-1", "status": "READY"},
    ],
    response_only=True,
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
            200: OpenApiResponse(
                response=RegionSerializer, description="OCI regions retrieved successfully", examples=[REGION_EXAMPLE]
            ),
            500: OpenApiResponse(description="Internal server error"),
        },
        tags=["oci_regions"],
    )
    @performance(label="RegionViewSet", log_info=True, emit_metric=True)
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
            200: OpenApiResponse(
                response=RegionSubscriptionSerializer,
                description="OCI region subscriptions retrieved successfully",
                examples=[REGION_SUBSCRIPTIONS_EXAMPLE],
            ),
            500: OpenApiResponse(description="Internal server error"),
        },
        tags=["oci_region_subscriptions"],
    )
    @performance(label="RegionSubscriptionViewSet", log_info=True, emit_metric=True)
    def list(self, request):
        data = OciIdentityDao.get_region_subscriptions()
        return Response(data=JsonUtil.normalize_oci_response(data))

import json
import logging

from rest_framework import serializers

from rest_framework import status
from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated

from api.oci_clients import get_identity_client
from api.oci_dao import OciIdentityDao
from utils.utils_json import JsonUtil
from utils.utils_performance import performance

logger = logging.getLogger("app")

class RegionSerializer(serializers.Serializer):
    """
    https://stackoverflow.com/questions/45532965/django-rest-framework-serializer-without-a-model
    """

    data = serializers.JSONField()

    def create(self, validated_data):
        pass

    def update(self, instance, validated_data):
        pass


class RegionViewSet(viewsets.ViewSet):
    """
    A simple ViewSet for listing or retrieving data.
    """

    permission_classes = [IsAuthenticated]

    @performance(label='RegionViewSet', log_info=True, emit_metric=True)
    def list(self, request):

        data = OciIdentityDao.get_regions()
        return Response(data=JsonUtil.normalize_oci_response(data))


class RegionSubscriptionSerializer(serializers.Serializer):
    """
    https://stackoverflow.com/questions/45532965/django-rest-framework-serializer-without-a-model
    """

    data = serializers.JSONField()

    def create(self, validated_data):
        pass

    def update(self, instance, validated_data):
        pass


class RegionSubscriptionViewSet(viewsets.ViewSet):
    """
    A simple ViewSet for listing or retrieving data.
    """

    permission_classes = [IsAuthenticated]

    @performance(label='RegionSubscriptionViewSet', log_info=True, emit_metric=True)
    def list(self, request):

        data = OciIdentityDao.get_region_subscriptions()
        return Response(data=JsonUtil.normalize_oci_response(data))



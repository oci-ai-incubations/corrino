import json
import logging

from rest_framework import serializers
from rest_framework import status
from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from django.conf import settings
from api.oci_clients import get_identity_client
from api.oci_dao import OciIdentityDao
from utils.utils_json import JsonUtil
from utils.utils_json_encoder import CustomJSONEncoder
from utils.utils_performance import performance

logger = logging.getLogger("app")

class CompartmentSerializer(serializers.Serializer):
    """
    https://stackoverflow.com/questions/45532965/django-rest-framework-serializer-without-a-model
    """

    data = serializers.JSONField()

    def create(self, validated_data):
        pass

    def update(self, instance, validated_data):
        pass

class CompartmentViewSet(viewsets.ViewSet):
    """
    A simple ViewSet for listing or retrieving data.
    """

    permission_classes = [IsAuthenticated]

    @performance(label='CompartmentViewSet', log_info=True, emit_metric=True)
    def list(self, request):

        data = OciIdentityDao.get_compartments()
        marshalled_json = json.loads(str(data))
        return Response(data=marshalled_json)


class TenancySerializer(serializers.Serializer):
    """
    https://stackoverflow.com/questions/45532965/django-rest-framework-serializer-without-a-model
    """

    data = serializers.JSONField()

    def create(self, validated_data):
        pass

    def update(self, instance, validated_data):
        pass


class TenancyViewSet(viewsets.ViewSet):
    """
    A simple ViewSet for listing or retrieving data.
    """

    permission_classes = [IsAuthenticated]

    @performance(label='TenancyViewSet', log_info=True, emit_metric=True)
    def list(self, request):

        data = OciIdentityDao.get_tenancy()
        return Response(data=JsonUtil.normalize_oci_response(data))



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
from utils.utils_performance import performance

logger = logging.getLogger("app")

class CompartmentSerializer(serializers.Serializer):
    """
    https://stackoverflow.com/questions/45532965/django-rest-framework-serializer-without-a-model
    """

    id = serializers.CharField()
    name = serializers.CharField()
    description = serializers.CharField()
    compartment_id = serializers.CharField()
    lifecycle_state = serializers.CharField()
    time_created = serializers.CharField()
    defined_tags = serializers.JSONField()
    freeform_tags = serializers.JSONField()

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
        serializer = CompartmentSerializer(data, many=True)
        return Response(serializer.data)


class TenancySerializer(serializers.Serializer):
    """
    https://stackoverflow.com/questions/45532965/django-rest-framework-serializer-without-a-model
    """

    id = serializers.CharField()
    name = serializers.CharField()
    description = serializers.CharField()
    home_region_key = serializers.CharField()
    defined_tags = serializers.JSONField()
    freeform_tags = serializers.JSONField()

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
        serializer = TenancySerializer(data, many=False)
        return Response(serializer.data)


# class TenancyView(APIView):
#
#     @performance(label='RecipeView', log_info=True, emit_metric=True)
#     def get(self, request, format=None):
#         data = OciIdentityDao.get_tenancy()
#         serializer = TenancySerializer(data)
#         return Response(serializer.data, status=status.HTTP_200_OK)



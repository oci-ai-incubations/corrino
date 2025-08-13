import logging
import base64
import json
import pathlib

from django import db
from rest_framework import serializers
from rest_framework import status
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet
from rest_framework.permissions import IsAuthenticated

from api.control_plane.digest import Digest
from api.control_plane.manager import ControlPlaneManager
from api.control_plane.validator import ApiContractValidator
from api.exceptions import RecipeSchemaValidationError
from api.models.deployment import Deployment
from utils import performance, JsonUtil, CmdUtil

# drf-spectacular imports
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

# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

class UuidRecord:

    def __init__(self, deployment_uuid):
        self.deployment_uuid = deployment_uuid

    @classmethod
    def get_uuid(cls, validated_data: dict):
        return validated_data.get('deployment_uuid')


class UuidSerializer(serializers.Serializer):

    deployment_uuid = serializers.CharField()

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass

# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------


class ArchiveViewSet(ViewSet):

    permission_classes = [IsAuthenticated]

    def list(self, request):

        return Response(status=status.HTTP_400_BAD_REQUEST)

    @performance(label='ArchiveViewSet.create', log_info=True, emit_metric=True)
    def create(self, request):

        try:
            serializer = UuidSerializer(data=request.data)

            # if recipe deployment created, show the list

            if serializer.is_valid():
                data = serializer.data
                return self.update(request=request, pk=UuidRecord.get_uuid(data))

            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @performance(label='ArchiveViewSet.retrieve', log_info=True, emit_metric=True)
    def retrieve(self, request, pk=None):
        return self.update(request=request, pk=pk)

    @performance(label='ArchiveViewSet.partial_update', log_info=True, emit_metric=True)
    def partial_update(self, request, pk=None):
        return self.update(request=request, pk=pk)

    @performance(label='ArchiveViewSet.update', log_info=True, emit_metric=True)
    def update(self, request, pk=None):

        try:
            ControlPlaneManager.archive_deployment(uuid=pk)
            return Response(status=status.HTTP_200_OK)

        except Deployment.DoesNotExist as dne:
            logger.warning(dne)
            return Response(status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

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
from api.drf.deployment import UuidRecord, UuidSerializer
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

class ArchiveViewSet(ViewSet):
    """
    API for archiving an AI Blueprint deployment. 
    """

    permission_classes = [IsAuthenticated]
    serializer_class = UuidSerializer

    @extend_schema(
            operation_id="archive_create",
            summary="Archive a deployment",
            description="Archive a deployment and all of its associated resources.",
            responses={
                200: OpenApiResponse(description="Deployment archived successfully"),
                404: OpenApiResponse(description="Deployment not found"),
                500: OpenApiResponse(description="Internal server error")
            },
            tags=["archive"]
        )
    @performance(label='ArchiveViewSet.create', log_info=True, emit_metric=True)
    def create(self, request):
        try:
            serializer = UuidSerializer(data=request.data)

            # if recipe deployment created, show the list

            if serializer.is_valid():
                data = serializer.data
                try:
                    ControlPlaneManager.archive_deployment(uuid=UuidRecord.get_uuid(data))
                    return Response(status=status.HTTP_200_OK)

                except Deployment.DoesNotExist as dne:
                    logger.warning(dne)
                    return Response(status=status.HTTP_404_NOT_FOUND)

                except Exception as e:
                    logger.exception(e)
                    return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

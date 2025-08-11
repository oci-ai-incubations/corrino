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
from api.drf.deployment import DeploymentSerializer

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

class DeployViewSet(ViewSet):
    """
    API for redeploying an AI Blueprint deployment after it is decommissioned.

    Supports creating a redeployment and updating one. 
    """

    permission_classes = [IsAuthenticated]
    serializer_class = DeploymentSerializer

    @extend_schema(
        operation_id="deploy_create",
        summary="Create a redeployment",
        description="""**Create a redployment for a taken down deployment. All deployments are validated against the JSON schema before creation.**""",

        responses={
            200: OpenApiResponse(description="Deployment created succesfully"),
            400: OpenApiResponse(description="Invalid request, please check the schema"),
            404: OpenApiResponse(description="Invalid deployment, please check if the deployment exists"),
            500: OpenApiResponse(description="Internal server error")
        },
        tags=["deploy"]
    )
    @performance(label='DeployViewSet.create', log_info=True, emit_metric=True)
    def create(self, request):

        try:
            serializer = DeploymentSerializer(data=request.data)

            # if recipe deployment created, show the list

            if serializer.is_valid():
                data = serializer.data
                return self.update(request=request, pk=UuidRecord.get_uuid(data))

            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    # def retrieve(self, request, pk=None):
    #     return self.update(request=request, pk=pk)

    # def partial_update(self, request, pk=None):
    #     return self.update(request=request, pk=pk)
    @extend_schema(
        operation_id="deploy_update",
        summary="Update a deployment",
        description="""**Update any parameters of a particular deployment.**""",
        parameters=[
            OpenApiParameter(
                name="id",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.PATH,
                description="Deployment UUID"
            )
        ],
        responses={
            200: OpenApiResponse(description="Deployment updated succesfully"),
            404: OpenApiResponse(description="Invalid deployment, please check if the deployment exists"),
            500: OpenApiResponse(description="Internal server error")
        },
        tags=["deploy"]
    )
    @performance(label='DeployViewSet.update', log_info=True, emit_metric=True)
    def update(self, request, pk=None):

        try:
            ControlPlaneManager.commission_deployment(uuid=pk)
            return Response(status=status.HTTP_200_OK)

        except Deployment.DoesNotExist as dne:
            logger.warning(dne)
            return Response(status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    # def destroy(self, request, pk=None):
    #     pass

# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

# drf-spectacular imports
from drf_spectacular.utils import (
    OpenApiParameter,
    OpenApiResponse,
    OpenApiTypes,
    extend_schema,
)
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet

from api.control_plane.manager import ControlPlaneManager
from api.drf.deployment import DeploymentSerializer, UuidRecord
from api.models.deployment import Deployment
from utils import performance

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
        description=(
            "**Create a redployment for a taken down deployment. "
            "All deployments are validated against the JSON schema before creation.**"
        ),
        responses={
            200: OpenApiResponse(description="Deployment created succesfully"),
            400: OpenApiResponse(description="Invalid request, please check the schema"),
            404: OpenApiResponse(description="Invalid deployment, please check if the deployment exists"),
            500: OpenApiResponse(description="Internal server error"),
        },
        tags=["deploy"],
    )
    @performance(label="DeployViewSet.create", log_info=True, emit_metric=True)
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
                name="id", type=OpenApiTypes.STR, location=OpenApiParameter.PATH, description="Deployment UUID"
            )
        ],
        responses={
            200: OpenApiResponse(description="Deployment updated succesfully"),
            404: OpenApiResponse(description="Invalid deployment, please check if the deployment exists"),
            500: OpenApiResponse(description="Internal server error"),
        },
        tags=["deploy"],
    )
    @performance(label="DeployViewSet.update", log_info=True, emit_metric=True)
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

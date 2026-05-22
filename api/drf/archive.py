# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

# drf-spectacular imports
from drf_spectacular.utils import (
    OpenApiResponse,
    extend_schema,
)
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet

from api.control_plane.manager import ControlPlaneManager
from api.drf.deployment import UuidRecord, UuidSerializer
from api.models.deployment import Deployment
from utils import performance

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
            500: OpenApiResponse(description="Internal server error"),
        },
        tags=["archive"],
    )
    @performance(label="ArchiveViewSet.create", log_info=True, emit_metric=True)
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

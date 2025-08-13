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
from api.drf.deployment import DEPLOYMENT_REQUEST, SERVICE_EXAMPLE, JOB_EXAMPLE, SHARED_POOL_EXAMPLE, DEPLOYMENT_GROUP_EXAMPLE, VALIDATION_ERROR_EXAMPLE, RecipeSerializer, DeploymentValidationErrorSerializer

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

class ValidateRecipeViewSet(ViewSet):
    """
    API for validating deployment configurations before actual deployment.
    
    Use this endpoint to validate your deployment recipe against the schema
    and business rules without actually creating the deployment. This helps
    catch configuration errors early in the development process.
    """

    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="validate_deployment_list",
        summary="Validation endpoint does not support GET",
        description="This endpoint only supports POST requests for validation.",
        responses={400: OpenApiResponse(description="Method not allowed")},
        tags=["Deployment Validation"]
    )
    @performance(label='ValidateRecipeViewSet.list', log_info=True, emit_metric=True)
    def list(self, request):
        return Response(status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        operation_id="validate_deployment",
        summary="Validate deployment configuration",
        description="""
        Validate a deployment configuration against the schema and business rules
        without actually creating the deployment.
        
        This endpoint performs the same validation as the deployment creation endpoint
        but does not create any resources. Use this to:
        - Validate configuration before deployment
        - Check for warnings or errors in your recipe
        - Test different configuration options
        
        Response status codes:
        - 200: Configuration is valid with no warnings
        - 202: Configuration is valid but has warnings
        - 400: Configuration has validation errors
        """,
        request=DEPLOYMENT_REQUEST,
        examples=[
            SERVICE_EXAMPLE,
            JOB_EXAMPLE,
            SHARED_POOL_EXAMPLE,
            DEPLOYMENT_GROUP_EXAMPLE
        ],
        responses={
            200: OpenApiResponse(description="Validation successful - no warnings"),
            202: OpenApiResponse(description="Validation successful - has warnings"),
            400: OpenApiResponse(
                response=DeploymentValidationErrorSerializer,
                description="Validation failed - configuration errors found",
                examples=[VALIDATION_ERROR_EXAMPLE]
            ),
            500: OpenApiResponse(description="Internal server error")
        },
        tags=["Deployment Validation"]
    )
    @performance(label='ValidateRecipeViewSet.create', log_info=True, emit_metric=True)
    def create(self, request):

        try:
            serializer = RecipeSerializer(data=request.data)

            if serializer.is_valid():

                v = ApiContractValidator()
                cmd = v.validate_recipe(serializer.validated_data)
                results = cmd.get_validation_data()

                if cmd.is_validation_errors_detected():
                    return Response(status=status.HTTP_400_BAD_REQUEST, data=results)

                elif cmd.is_validation_warnings_detected():
                    return Response(status=status.HTTP_202_ACCEPTED, data=results)

                return Response(status=status.HTTP_200_OK, data=results)

            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        # except RecipeSchemaValidationError as schema_error:
        #     logger.warning(schema_error)
        #     return Response(status=status.HTTP_400_BAD_REQUEST, data=str(schema_error))

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)
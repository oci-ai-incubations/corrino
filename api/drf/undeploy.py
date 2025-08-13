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

class UndeploySerializer(serializers.Serializer):
    """
    Serializer for undeploy requests - accepts either deployment_uuid or deployment_group_id
    """
    deployment_uuid = serializers.CharField(required=False)
    deployment_group_id = serializers.CharField(required=False)

    def validate(self, attrs):
        deployment_uuid = attrs.get('deployment_uuid')
        deployment_group_id = attrs.get('deployment_group_id')
        
        # Exactly one of deployment_uuid or deployment_group_id must be provided
        if not deployment_uuid and not deployment_group_id:
            raise serializers.ValidationError("Either 'deployment_uuid' or 'deployment_group_id' must be provided")
        
        if deployment_uuid and deployment_group_id:
            raise serializers.ValidationError("Cannot provide both 'deployment_uuid' and 'deployment_group_id'")
        
        return attrs

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass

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

class UndeployViewSet(ViewSet):

    permission_classes = [IsAuthenticated]

    def list(self, request):

        return Response(status=status.HTTP_400_BAD_REQUEST)

    @performance(label='UndeployViewSet.create', log_info=True, emit_metric=True)
    def create(self, request):

        try:
            # Try new serializer first (supports both deployment_uuid and deployment_group_id)
            undeploy_serializer = UndeploySerializer(data=request.data)
            
            if undeploy_serializer.is_valid():
                data = undeploy_serializer.validated_data
                deployment_uuid = data.get('deployment_uuid')
                deployment_group_id = data.get('deployment_group_id')
                
                if deployment_uuid:
                    # Handle individual deployment (existing functionality)
                    return self.update(request=request, pk=deployment_uuid)
                
                elif deployment_group_id:
                    # Handle deployment group
                    return self._undeploy_deployment_group(deployment_group_id)
                    
            # Fallback to old serializer for backward compatibility
            uuid_serializer = UuidSerializer(data=request.data)
            if uuid_serializer.is_valid():
                data = uuid_serializer.validated_data
                return self.update(request=request, pk=UuidRecord.get_uuid(data))

            # Return validation errors
            if undeploy_serializer.errors:
                return Response(undeploy_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            else:
                return Response(uuid_serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @performance(label='UndeployViewSet.retrieve', log_info=True, emit_metric=True)
    def retrieve(self, request, pk=None):
        return self.update(request=request, pk=pk)

    @performance(label='UndeployViewSet.partial_update', log_info=True, emit_metric=True)
    def partial_update(self, request, pk=None):
        return self.update(request=request, pk=pk)

    @performance(label='UndeployViewSet.update', log_info=True, emit_metric=True)
    def update(self, request, pk=None):

        try:
            ControlPlaneManager.decommission_deployment(uuid=pk)
            return Response(status=status.HTTP_200_OK)

        except Deployment.DoesNotExist as dne:
            logger.warning(dne)
            return Response(status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def _undeploy_deployment_group(self, deployment_group_id):
        """
        Undeploy all deployments in a deployment group in reverse order (dependents first).
        """
        try:
            # Find all deployments in the deployment group
            all_deployments = Deployment.get_all_current_entries()
            group_deployments = []
            
            for deployment in all_deployments:
                cmd = Digest(deployment.command)
                if cmd.get_data('deployment_group_id') == deployment_group_id:
                    group_deployments.append(deployment)
            
            if not group_deployments:
                return Response(
                    {"error": f"No deployments found for deployment_group_id: {deployment_group_id}"}, 
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Sort deployments in reverse creation order (newest first)
            # This ensures dependents are undeployed before their dependencies
            group_deployments.sort(key=lambda d: d.created_at, reverse=True)
            
            undeployed_count = 0
            failed_deployments = []
            
            # Undeploy each deployment in the group
            for deployment in group_deployments:
                try:
                    ControlPlaneManager.decommission_deployment(uuid=deployment.uuid)
                    undeployed_count += 1
                    logger.info(f"Initiated undeploy for deployment: {deployment.uuid} in group: {deployment_group_id}")
                except Exception as e:
                    logger.error(f"Failed to undeploy deployment {deployment.uuid}: {e}")
                    failed_deployments.append({
                        'deployment_uuid': deployment.uuid,
                        'error': str(e)
                    })
            
            response_data = {
                'deployment_group_id': deployment_group_id,
                'total_deployments': len(group_deployments),
                'undeployed_count': undeployed_count,
                'failed_count': len(failed_deployments)
            }
            
            if failed_deployments:
                response_data['failed_deployments'] = failed_deployments
                return Response(response_data, status=status.HTTP_207_MULTI_STATUS)
            
            return Response(response_data, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.exception(f"Error undeploying deployment group {deployment_group_id}")
            return Response(
                {"error": f"Failed to undeploy deployment group: {str(e)}"}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

import logging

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
from api.models import Deployment
from utils import performance, JsonUtil, CmdUtil

logger = logging.getLogger("drf")

# ----------------------------------------------------------------------------------------
# ----------------------------------------------------------------------------------------

# class RecipeRecord:
#
#     def __init__(self, recipe):
#         self.recipe = recipe
#
#     @classmethod
#     def get_recipe(cls, validated_data: dict):
#         return validated_data.get('recipe')


class RecipeSerializer(serializers.Serializer):

    # recipe = serializers.JSONField()

    def validate(self, attrs):
        # schema = JsonUtil.get_payload_schema_from_combined_schema()
        # JsonUtil.validate_json_schema(instance=self.initial_data, schema=schema)
        return self.initial_data

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass


# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

STANDARD_DATE_FORMAT = "%Y-%m-%d %I:%M %p %Z"

class StatusRecord:

    def __init__(self, mode, recipe_id, deployment_uuid, deployment_name, deployment_status, deployment_directive, creation_date):
        self.mode = mode
        self.recipe_id = recipe_id
        self.creation_date = creation_date.strftime(STANDARD_DATE_FORMAT)
        self.deployment_uuid = deployment_uuid
        self.deployment_name = deployment_name
        self.deployment_status = deployment_status
        self.deployment_directive = deployment_directive

    @classmethod
    def get_uuid(cls, validated_data: dict):
        return validated_data.get('deployment_uuid')

class StatusSerializer(serializers.Serializer):

    mode = serializers.CharField()
    recipe_id = serializers.CharField()
    creation_date = serializers.CharField()
    deployment_uuid = serializers.CharField()
    deployment_name = serializers.CharField()
    deployment_status = serializers.CharField()
    deployment_directive = serializers.CharField()

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass


# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

class DeploymentRecord:

    def __init__(self, mode, recipe_id, deployment_uuid, deployment_name, deployment_status, deployment_directive, creation_date):
        self.mode = mode
        self.recipe_id = recipe_id
        self.creation_date = creation_date.strftime(STANDARD_DATE_FORMAT)
        self.deployment_uuid = deployment_uuid
        self.deployment_name = deployment_name
        self.deployment_status = deployment_status
        self.deployment_directive = deployment_directive

    @classmethod
    def get_uuid(cls, validated_data: dict):
        return validated_data.get('deployment_uuid')

class DeploymentSerializer(serializers.Serializer):

    mode = serializers.CharField()
    recipe_id = serializers.CharField()
    deployment_uuid = serializers.CharField()
    deployment_name = serializers.CharField()
    deployment_status = serializers.CharField()
    deployment_directive = serializers.CharField()
    creation_date = serializers.CharField()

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

class LogRecord:

    def __init__(self, uuid:str, logs: list):
        self.uuid = uuid
        self.logs = logs

class LogSerializer(serializers.Serializer):

    uuid = serializers.CharField()
    logs = serializers.ListField()

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass


# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

class DigestRecord:

    def __init__(self, cmd: dict):

        self.digest = cmd


class DigestSerializer(serializers.Serializer):

    digest = serializers.JSONField()

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass


# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------


from rest_framework import viewsets


class DeploymentDBModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Deployment
        fields = ['id', 'state', 'uuid', 'command', 'created_at']


class DeploymentDBModelViewSet(viewsets.ReadOnlyModelViewSet):
    """
    This viewset automatically provides `list` and `retrieve` actions.
    """
    queryset = Deployment.objects.all()
    serializer_class = DeploymentDBModelSerializer

# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

class DeploymentDigestViewSet(ViewSet):

    permission_classes = [IsAuthenticated]

    @performance(label='DeploymentDigestViewSet.list', log_info=True, emit_metric=True)
    def list(self, request):

        try:
            items = Deployment.get_all_current_entries()

            responses = []
            for deployment in items:
                record = DigestRecord(deployment.command)
                responses.append(record)

            serializer = DigestSerializer(responses, many=True, context={'request': request})
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)


    @performance(label='DeploymentDigestViewSet.retrieve', log_info=True, emit_metric=True)
    def retrieve(self, request, pk=None):

        try:
            deployment = Deployment.objects.get(uuid=pk)
            record = DigestRecord(deployment.command)
            serializer = DigestSerializer(record, context={'request': request})

            return Response(serializer.data, status=status.HTTP_200_OK)

        except Deployment.DoesNotExist as dne:
            logger.warning(dne)
            return Response(status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------


class DeployViewSet(ViewSet):

    permission_classes = [IsAuthenticated]

    def list(self, request):
        return Response(status=status.HTTP_400_BAD_REQUEST)

    @performance(label='DeployViewSet.create', log_info=True, emit_metric=True)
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

    # def retrieve(self, request, pk=None):
    #     return self.update(request=request, pk=pk)

    # def partial_update(self, request, pk=None):
    #     return self.update(request=request, pk=pk)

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

# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

class DeploymentViewSet(ViewSet):

    permission_classes = [IsAuthenticated]

    @performance(label='DeploymentViewSet.list', log_info=True, emit_metric=True)
    def list(self, request):

        try:
            items = Deployment.get_all_current_entries()

            responses = []
            for deployment in items:

                cmd = Digest(deployment.command)
                mode = cmd.get_recipe_mode()
                recipe_id = cmd.get_recipe_id()
                name = cmd.get_deployment_name()
                directive = cmd.get_directive()
                record = StatusRecord(mode=mode,
                                      recipe_id=recipe_id,
                                      deployment_uuid=deployment.uuid,
                                      deployment_name=name,
                                      deployment_status=str(deployment.state),
                                      deployment_directive=directive,
                                      creation_date=deployment.created_at)
                responses.append(record)

            serializer = StatusSerializer(responses, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)


    @performance(label='DeploymentViewSet.retrieve', log_info=True, emit_metric=True)
    def retrieve(self, request, pk=None):

        try:
            deployment = Deployment.objects.get(uuid=pk)
            cmd = Digest(deployment.command)
            mode = cmd.get_recipe_mode()
            recipe_id = cmd.get_recipe_id()
            name =  cmd.get_deployment_name()
            directive = cmd.get_directive()
            record = DeploymentRecord(mode=mode,
                                      recipe_id=recipe_id,
                                      deployment_uuid=pk,
                                      deployment_name=name,
                                      deployment_status=str(deployment.state),
                                      deployment_directive=directive,
                                      creation_date=deployment.created_at)

            serializer = DeploymentSerializer(record)
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Deployment.DoesNotExist as dne:
            logger.warning(dne)
            return Response(status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @performance(label='DeploymentViewSet.create', log_info=True, emit_metric=True)
    def create(self, request):

        try:
            serializer = RecipeSerializer(data=request.data)

            # if recipe deployment created, show the list

            if serializer.is_valid():

                v = ApiContractValidator()
                cmd = v.validate_recipe(serializer.validated_data)
                results = cmd.get_validation_data()

                if cmd.is_validation_errors_detected():
                    return Response(status=status.HTTP_400_BAD_REQUEST, data=results)

                ControlPlaneManager.create_deployment(serializer.validated_data)
                return self.list(request)

            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        except RecipeSchemaValidationError as schema_error:
            logger.warning(schema_error)
            return Response(status=status.HTTP_400_BAD_REQUEST, data=str(schema_error))

        except db.utils.IntegrityError as ie:
            logger.warning(ie)
            return Response(status=status.HTTP_400_BAD_REQUEST, data=str(ie))

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    # def update(self, request, pk=None):
    #
    #     return Response(status=status.HTTP_400_BAD_REQUEST)
    #
    # def partial_update(self, request, pk=None):
    #
    #     return Response(status=status.HTTP_400_BAD_REQUEST)

    @performance(label='DeploymentViewSet.destroy', log_info=True, emit_metric=True)
    def destroy(self, request, pk=None):

        try:
            ControlPlaneManager.delete_deployment(uuid=pk)
            return Response(status=status.HTTP_200_OK)

        except Deployment.DoesNotExist as dne:
            logger.warning(dne)
            return Response(status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

class DeploymentLogsViewSet(ViewSet):
    """

    """

    permission_classes = [IsAuthenticated]

    @performance(label='DeploymentLogsViewSet.list', log_info=True, emit_metric=True)
    def list(self, request):

        try:
            items = Deployment.get_all_current_entries()

            responses = []
            for deployment in items:
                record = self.build_log_record(deployment=deployment)
                responses.append(record)

            serializer = LogSerializer(responses, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @performance(label='DeploymentLogsViewSet.retrieve', log_info=True, emit_metric=True)
    def retrieve(self, request, pk=None):

        try:
            deployment = Deployment.objects.get(uuid=pk)
            serializer = LogSerializer(self.build_log_record(deployment))
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Deployment.DoesNotExist as dne:
            logger.warning(dne)
            return Response(status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def build_log_record(self, deployment):
        logs = deployment.command.get('log')
        return LogRecord(uuid=deployment.uuid, logs=logs)


# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

class DeploymentGroupRecord:

    def __init__(self, deployment_group_id, deployment_group_name, creation_date, deployments):
        self.deployment_group_id = deployment_group_id
        self.deployment_group_name = deployment_group_name
        self.creation_date = creation_date
        self.deployments = deployments

class DeploymentGroupSerializer(serializers.Serializer):

    deployment_group_id = serializers.CharField()
    deployment_group_name = serializers.CharField()
    creation_date = serializers.CharField()
    deployments = serializers.ListField()

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass

class DeploymentGroupsViewSet(ViewSet):

    permission_classes = [IsAuthenticated]

    @performance(label='DeploymentGroupsViewSet.list', log_info=True, emit_metric=True)
    def list(self, request):
        """
        List all deployment groups with their detailed deployment information.
        """
        try:
            # Get all deployments that are part of deployment groups
            all_deployments = Deployment.get_all_current_entries()
            deployment_groups = {}

            for deployment in all_deployments:
                cmd = Digest(deployment.command)
                deployment_group_id = cmd.get_data('deployment_group_id')
                
                if deployment_group_id:
                    # This deployment is part of a deployment group
                    if deployment_group_id not in deployment_groups:
                        deployment_groups[deployment_group_id] = {
                            'deployment_group_name': cmd.get_deployment_group_name(),
                            'deployments': [],
                            'creation_dates': []
                        }
                    
                    # Create detailed deployment info
                    deployment_info = {
                        'mode': cmd.get_recipe_mode(),
                        'recipe_id': cmd.get_recipe_id(),
                        'creation_date': deployment.created_at.strftime(STANDARD_DATE_FORMAT),
                        'deployment_uuid': deployment.uuid,
                        'deployment_name': cmd.get_deployment_name(),
                        'sub_deployment_name': cmd.get_sub_deployment_name(),
                        'deployment_status': str(deployment.state),
                        'deployment_directive': cmd.get_directive()
                    }
                    
                    deployment_groups[deployment_group_id]['deployments'].append(deployment_info)
                    deployment_groups[deployment_group_id]['creation_dates'].append(deployment.created_at)

            # Create response records
            responses = []
            for group_id, group_data in deployment_groups.items():
                # Sort deployments by creation_date for consistency
                deployments = sorted(group_data['deployments'], key=lambda x: x['creation_date'])
                
                # Find the earliest creation_date for the deployment group
                earliest_date = min(group_data['creation_dates'])
                group_creation_date = earliest_date.strftime(STANDARD_DATE_FORMAT)
                
                record = DeploymentGroupRecord(
                    deployment_group_id=group_id,
                    deployment_group_name=group_data['deployment_group_name'],
                    creation_date=group_creation_date,
                    deployments=deployments
                )
                record._earliest_date = earliest_date  # Store for sorting
                responses.append(record)

            # Sort deployment groups by creation_date descending (youngest to oldest)
            responses.sort(key=lambda x: x._earliest_date, reverse=True)

            serializer = DeploymentGroupSerializer(responses, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @performance(label='DeploymentGroupsViewSet.retrieve', log_info=True, emit_metric=True)
    def retrieve(self, request, pk=None):
        """
        Get details for a specific deployment group.
        """
        try:
            # Get all deployments in the specified deployment group
            all_deployments = Deployment.get_all_current_entries()
            group_deployments = []
            deployment_group_name = None
            creation_dates = []

            for deployment in all_deployments:
                cmd = Digest(deployment.command)
                deployment_group_id = cmd.get_data('deployment_group_id')
                
                if deployment_group_id == pk:
                    if deployment_group_name is None:
                        deployment_group_name = cmd.get_deployment_group_name()
                    
                    # Create detailed deployment info
                    deployment_info = {
                        'mode': cmd.get_recipe_mode(),
                        'recipe_id': cmd.get_recipe_id(),
                        'creation_date': deployment.created_at.strftime(STANDARD_DATE_FORMAT),
                        'deployment_uuid': deployment.uuid,
                        'deployment_name': cmd.get_deployment_name(),
                        'sub_deployment_name': cmd.get_sub_deployment_name(),
                        'deployment_status': str(deployment.state),
                        'deployment_directive': cmd.get_directive()
                    }
                    
                    group_deployments.append(deployment_info)
                    creation_dates.append(deployment.created_at)

            if not group_deployments:
                return Response(status=status.HTTP_404_NOT_FOUND)

            # Sort deployments by creation_date for consistency
            group_deployments.sort(key=lambda x: x['creation_date'])
            
            # Find the earliest creation_date for the deployment group
            earliest_date = min(creation_dates)
            group_creation_date = earliest_date.strftime(STANDARD_DATE_FORMAT)
            
            record = DeploymentGroupRecord(
                deployment_group_id=pk,
                deployment_group_name=deployment_group_name,
                creation_date=group_creation_date,
                deployments=group_deployments
            )
            
            serializer = DeploymentGroupSerializer(record)
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

class ValidateRecipeViewSet(ViewSet):

    permission_classes = [IsAuthenticated]

    @performance(label='ValidateRecipeViewSet.list', log_info=True, emit_metric=True)
    def list(self, request):

        return Response(status=status.HTTP_400_BAD_REQUEST)

    @performance(label='ValidateRecipeViewSet.create', log_info=True, emit_metric=True)
    def create(self, request):

        try:
            serializer = RecipeSerializer(data=request.data)

            # if recipe deployment created, show the list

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


# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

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

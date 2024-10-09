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

logger = logging.getLogger("corrino")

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
        # schema = JsonUtil.get_json_schema_file_contents("payload.schema.json")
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
            serializer = UuidSerializer(data=request.data)

            # if recipe deployment created, show the list

            if serializer.is_valid():
                data = serializer.data
                return self.update(request=request, pk=UuidRecord.get_uuid(data))

            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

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




import logging

from django import db
from rest_framework import serializers
from rest_framework import status
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet
from rest_framework.permissions import IsAuthenticated

from api.cmd import CorrinoCmd
from api.control_plane.manager import ControlPlaneManager
from api.exceptions import RecipeSchemaValidationError
from api.models import Deployment
from utils import performance, JsonUtil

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
        schema = JsonUtil.get_json_schema_file_contents("payload.schema.json")
        JsonUtil.validate_json_schema(instance=self.initial_data, schema=schema)
        return self.initial_data

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass


# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

class StatusRecord:

    def __init__(self, recipe_id, deployment_uuid, deployment_name, deployment_status):
        self.recipe_id = recipe_id
        self.deployment_uuid = deployment_uuid
        self.deployment_name = deployment_name
        self.deployment_status = deployment_status

    @classmethod
    def get_uuid(cls, validated_data: dict):
        return validated_data.get('deployment_uuid')

class StatusSerializer(serializers.Serializer):

    recipe_id = serializers.CharField()
    deployment_uuid = serializers.CharField()
    deployment_name = serializers.CharField()
    deployment_status = serializers.CharField()

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass


# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

class DeploymentRecord:

    def __init__(self, recipe_id, deployment_uuid, deployment_name, deployment_status, inference_endpoint):
        self.recipe_id = recipe_id
        self.deployment_uuid = deployment_uuid
        self.deployment_name = deployment_name
        self.deployment_status = deployment_status
        self.inference_endpoint = inference_endpoint

    @classmethod
    def get_uuid(cls, validated_data: dict):
        return validated_data.get('deployment_uuid')

class DeploymentSerializer(serializers.Serializer):

    recipe_id = serializers.CharField()
    deployment_uuid = serializers.CharField()
    deployment_name = serializers.CharField()
    deployment_status = serializers.CharField()
    inference_endpoint = serializers.CharField()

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

class CorrinoCmdRecord:

    def __init__(self, cmd: dict):

        self.cmd = cmd


class CorrinoCmdSerializer(serializers.Serializer):

    cmd = serializers.JSONField()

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

class CorrinoCmdViewSet(ViewSet):

    permission_classes = [IsAuthenticated]

    @performance(label='CorrinoCmdViewSet.list', log_info=True, emit_metric=True)
    def list(self, request):

        try:
            items = Deployment.get_all_entries()

            responses = []
            for deployment in items:
                record = CorrinoCmdRecord(deployment.command)
                responses.append(record)

            serializer = CorrinoCmdSerializer(responses, many=True, context={'request': request})
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)


    @performance(label='CorrinoCmdViewSet.retrieve', log_info=True, emit_metric=True)
    def retrieve(self, request, pk=None):

        try:
            deployment = Deployment.objects.get(uuid=pk)
            record = CorrinoCmdRecord(deployment.command)
            serializer = CorrinoCmdSerializer(record, context={'request': request})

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
            ControlPlaneManager.commission_recipe(uuid=pk)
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
            ControlPlaneManager.decommission_recipe(uuid=pk)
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
            items = Deployment.get_all_entries()

            responses = []
            for deployment in items:
                data = deployment.command.get('data')
                recipe = data.get(CorrinoCmd.recipe_key) if data else None
                name = recipe.get(CorrinoCmd.recipe_key_deployment_name) if recipe else None
                recipe_id = recipe.get(CorrinoCmd.recipe_key_recipe_id) if recipe else None
                record = StatusRecord(recipe_id=recipe_id,
                                      deployment_uuid=deployment.uuid,
                                      deployment_name=name,
                                      deployment_status=str(deployment.state))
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
            data = deployment.command.get('data')

            recipe = data.get(CorrinoCmd.recipe_key) if data else None
            name = recipe.get(CorrinoCmd.recipe_key_deployment_name) if recipe else None
            recipe_id = recipe.get(CorrinoCmd.recipe_key_recipe_id) if recipe else None
            record = DeploymentRecord(recipe_id=recipe_id,
                                      deployment_uuid=pk,
                                      deployment_name=name,
                                      deployment_status=deployment.state,
                                      inference_endpoint=None)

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
            items = Deployment.get_all_entries()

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
                schema = JsonUtil.get_json_schema_file_contents("payload.schema.json")
                JsonUtil.validate_json_schema(instance=serializer.validated_data, schema=schema)
                return Response(status=status.HTTP_200_OK)

            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        except RecipeSchemaValidationError as schema_error:
            logger.warning(schema_error)
            return Response(status=status.HTTP_400_BAD_REQUEST, data=str(schema_error))

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)




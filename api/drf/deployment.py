
from django.http import Http404

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework import serializers
from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet
from django import db

import json
import logging
from datetime import datetime

from rest_framework import serializers
from rest_framework import status
from rest_framework.views import APIView

from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from api.control_plane.manager import ControlPlaneManager
from api.models import Deployment
from utils import CmdUtil

logger = logging.getLogger("app")

nominal_response = {"response": 200}

# ----------------------------------------------------------------------------------------
# deployment / POST
# accepts a JSON payload with a "recipe" key.
# No updates or fetches
# {
#   "recipe_mode": "service",
#   "deployment_name": "Ampere A1 Test",
#   "recipe_image_uri": "ghcr.io/amperecomputingai/llama.cpp:1.2.0",
#   "recipe_replica_count": 1,
#   "recipe_node_shape": "VM.Standard.A1.Flex",
#   "isFlexibleShape": true,
#   "recipe_flex_shape_ocpu_count": 1,
#   "recipe_flex_shape_memory_size_in_gbs": 100,
#   "input_block_volume_mount_location": "/input/models",
#   "input_object_storage_bucket_namespace": "nmobsa",
#   "input_object_storage_bucket": "corrino-input-bucket",
#   "input_block_volume_size_in_gbs": 500,
#   "output_block_volume_size_in_gbs": 500,
#   "output_block_volume_mount_location": "/output/models",
#   "output_object_storage_bucket_namespace": "nmobsa",
#   "output_volume_object_storage_bucket": "corrino-output-bucket",
#   "recipe_container_command": [
#     "pwd; ls -al; ./server -m /input/models/llama-2-7b-chat.Q4_K_M.gguf -c 512 --host 0.0.0.0 --port 8084"
#   ],
#   "ml_flow_endpoint": null,
#   "recipe_container_port": "8084"
# }
# ----------------------------------------------------------------------------------------

class RecipeRecord:

    def __init__(self, recipe):
        self.recipe = recipe

class RecipeSerializer(serializers.Serializer):

    recipe = serializers.JSONField()

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass



# ----------------------------------------------------------------------------------------
# deployment / GET
# Returns a list of status objects:
# [
#   {
#     "deployment_uuid": "d3d01f22-5864-45d6-a8fe-cf1def38cece",
#     "deployment_name": "myDeployment1",
#     "deployment_status": "deployed"
#   },
#   {
#     "deployment_uuid": "87bb5edb-2a30-45a8-93d2-ca6ba9de426f",
#     "deployment_name": "myDeployment2",
#     "deployment_status": "undeploying"
#   },
#   {
#     "deployment_uuid": "d1cb9755-0a25-41ba-b75b-fdea33dd2dcb",
#     "deployment_name": "myDeployment3",
#     "deployment_status": "error"
#   }
# ]
# ----------------------------------------------------------------------------------------

class StatusRecord:

    def __init__(self, deployment_uuid, deployment_name, deployment_status):
        self.deployment_uuid = deployment_uuid
        self.deployment_name = deployment_name
        self.deployment_status = deployment_status

class StatusSerializer(serializers.Serializer):

    deployment_uuid = serializers.CharField()
    deployment_name = serializers.CharField()
    deployment_status = serializers.CharField()

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass


# class ListDeploymentsViewSet(ViewSet):

    # def list(self, request):
    #
    #     logger.debug(self.__class__.__name__)
    #     items = Deployment.get_all_entries()
    #
    #     responses = []
    #     for deployment in items:
    #         data = deployment.command.get('data')
    #         recipe = data.get('recipe') if data else None
    #         name = recipe.get('deployment_name') if recipe else None
    #         record = StatusRecord(deployment_uuid=deployment.uuid,
    #                               deployment_name=name,
    #                               deployment_status=str(deployment.state))
    #         responses.append(record)
    #
    #     serializer = StatusSerializer(responses, many=True)
    #     return Response(serializer.data, status=status.HTTP_200_OK)

    # def retrieve(self, request, pk=None):
    #     pass
    #
    # def create(self, request):
    #     pass
    #
    # def update(self, request, pk=None):
    #     pass
    #
    # def partial_update(self, request, pk=None):
    #     pass
    #
    # def destroy(self, request, pk=None):
    #     pass

# ----------------------------------------------------------------------------------------

# deployment/<uuid> GET
# {
#   "deployment_uuid": "41571aee-9ef4-4cae-a72b-71e596536995",
#   "deployment_name": "Ampere A1 Test",
#   "deployment_status": "attempting_deployment",

#   "ml_flow_endpoint": "",
#   "inference_endpoint": "",
#   "recipe_node_shape": "VM.Standard.A1.Flex",
#   "isFlexibleShape": true,
#   "recipe_flex_shape_ocpu_count": 1,
#   "recipe_flex_shape_memory_size_in_gbs": 100
# }
# ----------------------------------------------------------------------------------------

class DeploymentRecord:

    def __init__(self, deployment_uuid, deployment_name, deployment_status, inference_endpoint):
        self.deployment_uuid = deployment_uuid
        self.deployment_name = deployment_name
        self.deployment_status = deployment_status
        self.inference_endpoint = inference_endpoint


class DeploymentSerializer(serializers.Serializer):

    deployment_uuid = serializers.CharField()
    deployment_name = serializers.CharField()
    deployment_status = serializers.CharField()
    inference_endpoint = serializers.CharField()

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass

# class GetDeploymentViewSet(ViewSet):
#
#     # def list(self, request):
#     #     pass
#     #
#
#     def retrieve(self, request, pk=None):
#
#         try:
#             logger.debug(self.__class__.__name__)
#             deployment = Deployment.objects.get(uuid=pk)
#             data = deployment.command.get('data')
#
#             recipe = data.get('recipe') if data else None
#             name = recipe.get('deployment_name') if recipe else None
#             record = DeploymentRecord(deployment_uuid=pk,
#                                       deployment_name=name,
#                                       deployment_status=deployment.state,
#                                       inference_endpoint=None)
#
#             serializer = DeploymentSerializer(record)
#             return Response(serializer.data, status=status.HTTP_200_OK)
#
#         except Deployment.DoesNotExist as dne:
#             logger.warning(dne)
#             return Response(status=status.HTTP_404_NOT_FOUND)

    # def create(self, request):
    #     pass
    #
    # def update(self, request, pk=None):
    #     pass
    #
    # def partial_update(self, request, pk=None):
    #     pass
    #
    # def destroy(self, request, pk=None):
    #     pass


# ----------------------------------------------------------------------------------------

# deployment/<uuid> DELETE
# {
#   "deployment_uuid": "d3d01f22-5864-45d6-a8fe-cf1def38cece",
# }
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


# class DeleteDeploymentViewSet(ViewSet):

    # def list(self, request):
    #     pass
    #
    #
    # def retrieve(self, request, pk=None):
    #     pass
    #
    # def create(self, request):
    #     pass
    #
    # def update(self, request, pk=None):
    #     pass
    #
    # def partial_update(self, request, pk=None):
    #     pass
    #
    # def destroy(self, request, pk=None):
    #     logger.debug(self.__class__.__name__)
    #     ControlPlaneManager.delete_deployment(uuid=pk)
    #     return Response(status=status.HTTP_200_OK)
    #

# ----------------------------------------------------------------------------------------
# deploy/<uuid>  POST
# {
#   "deployment_uuid": "41571aee-9ef4-4cae-a72b-71e596536995"
# }
# ----------------------------------------------------------------------------------------


class DeployViewSet(ViewSet):

    def list(self, request):
        return Response(status=status.HTTP_400_BAD_REQUEST)

    def create(self, request):

        try:
            logger.debug(self.__class__.__name__)
            serializer = UuidSerializer(data=request.data)

            # if recipe deployment created, show the list

            if serializer.is_valid():
                data = serializer.data
                return self.update(request=request, pk=UuidRecord.get_uuid(data))

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    # def retrieve(self, request, pk=None):
    #     return self.update(request=request, pk=pk)

    # def partial_update(self, request, pk=None):
    #     return self.update(request=request, pk=pk)

    def update(self, request, pk=None):

        try:
            logger.debug(self.__class__.__name__)
            ControlPlaneManager.commission_recipe(uuid=pk)
            return Response(status=status.HTTP_200_OK, data=nominal_response)

        except Deployment.DoesNotExist as dne:
            logger.warning(dne)
            return Response(status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    # def destroy(self, request, pk=None):
    #     pass

# ----------------------------------------------------------------------------------------
# updeploy/<uuid> POST
# {
#   "deployment_uuid": "41571aee-9ef4-4cae-a72b-71e596536995"
# }
# ----------------------------------------------------------------------------------------

class UndeployViewSet(ViewSet):

    def list(self, request):

        logger.debug(self.__class__.__name__)
        return Response(status=status.HTTP_400_BAD_REQUEST)

    def create(self, request):

        try:
            logger.debug(self.__class__.__name__)
            serializer = UuidSerializer(data=request.data)

            # if recipe deployment created, show the list

            if serializer.is_valid():
                data = serializer.data
                return self.update(request=request, pk=UuidRecord.get_uuid(data))

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def retrieve(self, request, pk=None):
        return self.update(request=request, pk=pk)

    def partial_update(self, request, pk=None):
        return self.update(request=request, pk=pk)

    def update(self, request, pk=None):

        try:
            logger.debug(self.__class__.__name__)
            ControlPlaneManager.decommission_recipe(uuid=pk)
            return Response(status=status.HTTP_200_OK, data=nominal_response)

        except Deployment.DoesNotExist as dne:
            logger.warning(dne)
            return Response(status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ----------------------------------------------------------------------------------------
# deployment_logs GET
# returns a list of logs
# ["[INFO] Starting.... ", "[INFO] Starting.... "]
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




class DeploymentViewSet(ViewSet):

    # queryset = Deployment.objects.all()

    def list(self, request):

        try:
            logger.debug(self.__class__.__name__)
            items = Deployment.get_all_entries()

            responses = []
            for deployment in items:
                data = deployment.command.get('data')
                recipe = data.get('recipe') if data else None
                name = recipe.get('deployment_name') if recipe else None
                record = StatusRecord(deployment_uuid=deployment.uuid,
                                      deployment_name=name,
                                      deployment_status=str(deployment.state))
                responses.append(record)

            serializer = StatusSerializer(responses, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)


    def retrieve(self, request, pk=None):

        try:
            logger.debug(self.__class__.__name__)
            deployment = Deployment.objects.get(uuid=pk)
            data = deployment.command.get('data')

            recipe = data.get('recipe') if data else None
            name = recipe.get('deployment_name') if recipe else None
            record = DeploymentRecord(deployment_uuid=pk,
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

    def create(self, request):

        try:
            logger.debug(self.__class__.__name__)
            serializer = RecipeSerializer(data=request.data)

            # if recipe deployment created, show the list

            if serializer.is_valid():
                ControlPlaneManager.create_deployment(serializer.validated_data['recipe'])
                return self.list(request)

            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        except db.utils.IntegrityError as ie:
            logger.warning(ie)
            return Response(status=status.HTTP_400_BAD_REQUEST, data=str(ie))

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    # def update(self, request, pk=None):
    #
    #     logger.debug(self.__class__.__name__)
    #     return Response(status=status.HTTP_400_BAD_REQUEST)
    #
    # def partial_update(self, request, pk=None):
    #
    #     logger.debug(self.__class__.__name__)
    #     return Response(status=status.HTTP_400_BAD_REQUEST)

    def destroy(self, request, pk=None):

        try:
            logger.debug(self.__class__.__name__)
            ControlPlaneManager.delete_deployment(uuid=pk)
            return Response(status=status.HTTP_200_OK)

        except Deployment.DoesNotExist as dne:
            logger.warning(dne)
            return Response(status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class DeploymentLogsViewSet(ViewSet):
    """

    """
    # USEFUL PATTERN - Shows up in REST View UI without any way to perform any actions
    # def list(self, request):
    #     logger.debug(self.__class__.__name__)
    #     return Response(status=status.HTTP_400_BAD_REQUEST)

    def list(self, request):

        try:
            logger.debug(self.__class__.__name__)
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

    def retrieve(self, request, pk=None):

        try:
            logger.debug(self.__class__.__name__)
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
        logger.debug(self.__class__.__name__)
        logs = deployment.command.get('log')
        return LogRecord(uuid=deployment.uuid, logs=logs)



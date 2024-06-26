# import json
# import logging
# from datetime import datetime
#
# from rest_framework import serializers
# from rest_framework import status
# from rest_framework.views import APIView
#
# from rest_framework import viewsets
# from rest_framework.response import Response
# from rest_framework.permissions import IsAuthenticated
#
# from api.control_plane.manager import ControlPlaneManager
# from api.models import Deployment
# # from utils.utils_performance import performance
# from utils import CmdUtil
#
# logger = logging.getLogger("app")
#
# # -------------------------------------------
# # -------------------------------------------
# # -------------------------------------------
# # -------------------------------------------
#
# class DeploySerializer(serializers.ModelSerializer):
#     class Meta:
#         model = Deployment
#         fields = ['id', 'uuid', 'state', 'command', 'created_at']
#
#
#
# class DeployViewSet(viewsets.ModelViewSet):
#     """
#     API endpoint that allows users to be viewed or edited.
#     """
#     queryset = Deployment.objects.all().order_by('-created_at')
#     serializer_class = DeploySerializer
#     permission_classes = [IsAuthenticated]
#
#
#
# # -------------------------------------------
# # -------------------------------------------
# # -------------------------------------------
# # -------------------------------------------
# # -------------------------------------------
# # -------------------------------------------
# # -------------------------------------------
# # -------------------------------------------
# # -------------------------------------------
#
#
# class Snip:
#     def __init__(self, deployment_uuid, deployment_name, deployment_status):
#         self.deployment_uuid = deployment_uuid
#         self.deployment_name = deployment_name
#         self.deployment_status = deployment_status
#
# class SnipSerializer(serializers.Serializer):
#     deployment_uuid = serializers.CharField()
#     deployment_name = serializers.CharField()
#     deployment_status = serializers.CharField()
#
# class SnipViewSet(viewsets.ViewSet):
#     """
#     A simple ViewSet for listing or retrieving data.
#     """
#
#     permission_classes = [IsAuthenticated]
#
#     def list_works(self, request):
#
#         items = Deployment.get_all_entries()
#
#         responses = []
#         for deployment in items:
#             snip = Snip(deployment_uuid=deployment.uuid,deployment_name='bubba', deployment_status=str(deployment.state))
#             responses.append(SnipSerializer(snip).data)
#
#         return Response(data=responses)
#
#
#     def list_works2(self, request):
#
#         items = Deployment.get_all_entries()
#
#         responses = []
#         for d in items:
#             cmd = d.get_cmd()
#             recipe = cmd.get_data('recipe')
#             name = recipe.get('deployment_name')
#             snip = Snip(deployment_uuid=d.uuid,deployment_name=name, deployment_status=str(d.state))
#             responses.append(snip)
#
#         serializer = SnipSerializer(responses, many=True)
#         return Response(serializer.data, status=status.HTTP_200_OK)
#
#
#     def list(self, request):
#
#         items = Deployment.get_all_entries()
#
#         responses = []
#         for d in items:
#             data = d.command.get('data')
#             recipe = data.get('recipe') if data else None
#             name = recipe.get('deployment_name') if recipe else None
#             snip = Snip(deployment_uuid=d.uuid,deployment_name=name, deployment_status=str(d.state))
#             responses.append(snip)
#
#         serializer = SnipSerializer(responses, many=True)
#         return Response(serializer.data, status=status.HTTP_200_OK)
#
#
#     def create(self, request):
#         pass
#
#
# # -------------------------------------------
# # -------------------------------------------
# # -------------------------------------------
# # -------------------------------------------
# # -------------------------------------------
#
# # class Comment:
# #     def __init__(self, email, content, created=None):
# #         self.email = email
# #         self.content = content
# #         self.created = created or datetime.now()
# #
# # comment = Comment(email='leila@example.com', content='foo bar')
# #
# #
# # class CommentSerializer(serializers.Serializer):
# #     email = serializers.EmailField()
# #     content = serializers.CharField(max_length=200)
# #     created = serializers.DateTimeField()
#
#
# # -------------------------------------------
# # -------------------------------------------
# # -------------------------------------------
# # -------------------------------------------
# # -------------------------------------------
#
# class DeploymentView(APIView):
#     permission_classes = [IsAuthenticated]
#
#     def get(self, request, format=None):
#
#         uuid = request.data.get("uuid")
#         cmd = ControlPlaneManager.get_recipe(uuid=uuid)
#         serializer = DeploymentSerializer(cmd)
#         return Response(serializer.data, status=status.HTTP_200_OK)
#
#
#     def post(self, request, format=None):
#
#         serializer = DeploymentSerializer(data=request.data)
#         if serializer.is_valid():
#             return Response(serializer.data, status=status.HTTP_201_CREATED)
#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
#
#
# class DeploymentViewSet(viewsets.ViewSet):
#     """
#     A simple ViewSet for listing or retrieving data.
#     """
#
#     permission_classes = [IsAuthenticated]
#
#     def list(self, request):
#
#         items = Deployment.get_all_entries()
#         # return Response(data=items.all())
#
#         responses = []
#         for deployment in items:
#             # responses.append(CmdUtil.to_json(deployment))
#             # metadata = item.metadata
#             # response.append({"name": metadata.name, "namespace": metadata.namespace})
#             responses.append(deployment.get_cmd().get_dict())
#         return Response(data=responses)
#
#
#     def create(self, request):
#         """
#         """
#
#         serializer = DeploymentSerializer(data=request.data)
#
#         if serializer.is_valid():
#
#             data = serializer.validated_data
#             recipe = data.get('recipe')
#             cmd = ControlPlaneManager.create_deployment(recipe=recipe)
#             return Response(serializer.data, status=status.HTTP_201_CREATED)
#
#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
#
#
#
# class DeploymentSerializer(serializers.Serializer):
#     """
#     https://stackoverflow.com/questions/45532965/django-rest-framework-serializer-without-a-model
#     """
#
#     recipe = serializers.JSONField()
#     # comments = serializers.IntegerField()
#     # likes = serializers.IntegerField()
#
#     def create(self, validated_data):
#
#         logger.info(f'create method')
#         cmd = ControlPlaneManager.create_recipe(recipe_string=validated_data)
#         return cmd
#
#
#     def update(self, instance, validated_data):
#
#         directive = "not-configured"
#         uuid = "not-configured"
#         cmd = ControlPlaneManager.get_recipe(uuid=uuid)
#         ControlPlaneManager.update_command_directive(cmd, directive=directive)
#         return cmd
#

# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
#
# from django.http import Http404
# from rest_framework.views import APIView
# from rest_framework.response import Response
# from rest_framework import status
# from rest_framework import serializers
# from django.shortcuts import get_object_or_404
# from rest_framework.response import Response
# from rest_framework.viewsets import ViewSet
#
#
# from api.models import Deployment
#
#
# # class Snippet:
# #
# #     def __init__(self, deployment_uuid, deployment_name, deployment_status):
# #         self.deployment_uuid = deployment_uuid
# #         self.deployment_name = deployment_name
# #         self.deployment_status = deployment_status
# #
# # class SnippetSerializer(serializers.Serializer):
# #
# #     deployment_uuid = serializers.CharField()
# #     deployment_name = serializers.CharField()
# #     deployment_status = serializers.CharField()
# #
# #     def update(self, instance, validated_data):
# #         pass
# #
# #     def create(self, validated_data):
# #         pass
#
#
# class SnippetSerializer(serializers.ModelSerializer):
#     class Meta:
#         model = Deployment
#         fields = ['id', 'uuid', 'state', 'command', 'created_at']
#
#     def create(self, validated_data):
#         pass
#
#
#     def update(self, instance, validated_data):
#         pass
#
#
# class SnippetViewSet(ViewSet):
#
#     queryset = Deployment.objects.all()
#
#     def list(self, request):
#         serializer = SnippetSerializer(self.queryset, many=True)
#         return Response(serializer.data)
#
#     def retrieve(self, request, pk=None):
#         item = get_object_or_404(self.queryset, pk=pk)
#         serializer = SnippetSerializer(item)
#         return Response(serializer.data)
#
#     # def list(self, request):
#     #     pass
#
#     def create(self, request):
#         pass
#
#     # def retrieve(self, request, pk=None):
#     #     pass
#
#     def update(self, request, pk=None):
#         pass
#
#     def partial_update(self, request, pk=None):
#         pass
#
#     def destroy(self, request, pk=None):
#         pass
#
#
# class SnippetList(APIView):
#     """
#     List all snippets, or create a new snippet.
#     """
#     def get(self, request, format=None):
#
#         deployments = Deployment.objects.all()
#         serializer = SnippetSerializer(deployments, many=True)
#         # snippets = Snippet.objects.all()
#         # serializer = SnippetSerializer(snippets, many=True)
#         return Response(serializer.data)
#
#     def post(self, request, format=None):
#
#         serializer = SnippetSerializer(data=request.data)
#         if serializer.is_valid():
#             serializer.save()
#             return Response(serializer.data, status=status.HTTP_201_CREATED)
#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
#
#
#
# class SnippetDetail(APIView):
#     """
#     Retrieve, update or delete a snippet instance.
#     """
#     def get_object(self, pk):
#         try:
#             return Deployment.objects.get(pk=pk)
#         except Deployment.DoesNotExist:
#             raise Http404
#
#     def get(self, request, pk, format=None):
#         snippet = self.get_object(pk)
#         serializer = SnippetSerializer(snippet)
#         return Response(serializer.data)
#
#     def put(self, request, pk, format=None):
#         snippet = self.get_object(pk)
#         serializer = SnippetSerializer(snippet, data=request.data)
#         if serializer.is_valid():
#             serializer.save()
#             return Response(serializer.data)
#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
#
#     def delete(self, request, pk, format=None):
#         snippet = self.get_object(pk)
#         snippet.delete()
#         return Response(status=status.HTTP_204_NO_CONTENT)

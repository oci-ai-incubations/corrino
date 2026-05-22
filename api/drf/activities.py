# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
# import logging
#
# from rest_framework import serializers
#
# from rest_framework import status
# from rest_framework import viewsets
# from rest_framework.response import Response
# from rest_framework.views import APIView
# from rest_framework.permissions import IsAuthenticated
#
# from utils import performance
#
# logger = logging.getLogger("corrino")
#
# class ActivitySerializer(serializers.Serializer):
#     """
#     https://stackoverflow.com/questions/45532965/django-rest-framework-serializer-without-a-model
#     """
#
#     submission = serializers.JSONField()
#
#     def create(self, validated_data):
#         pass
#
#     def update(self, instance, validated_data):
#         pass
#
#
# class ActivityView(APIView):
#     permission_classes = [IsAuthenticated]
#
#     @performance(label='ActivityView', log_info=True, emit_metric=True)
#     def get(self, request, format=None):
#         # Here I just return an example dictionary, replace it with your data
#         data = {
#             'submission': 'Example data'
#         }
#         serializer = ActivitySerializer(data)
#         return Response(serializer.data, status=status.HTTP_200_OK)
#
#
#     @performance(label='ActivityView', log_info=True, emit_metric=True)
#     def post(self, request, format=None):
#         serializer = ActivitySerializer(data=request.data)
#         if serializer.is_valid():
#             # Process the data
#             return Response(serializer.data, status=status.HTTP_201_CREATED)
#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
#
#
#
# class ActivityViewSet(viewsets.ViewSet):
#     """
#     A simple ViewSet for listing or retrieving data.
#     """
#
#     permission_classes = [IsAuthenticated]
#
#     @performance(label='ActivityViewSet', log_info=True, emit_metric=True)
#     def list(self, request):
#         # Replace these lines with your actual data
#         data = [
#             {'submission': 'data', 'field2': 8945},
#             {'submission': 'data', 'field2': 7877},
#             {'submission': 'data', 'field2': 7567},
#             {'submission': 'data', 'field2': 7745},
#             {'submission': 'data', 'field2': 75567},
#             {'submission': 'data', 'field2': 5677},
#         ]
#         serializer = ActivitySerializer(data, many=True)
#         return Response(serializer.data)
#
#
#     @performance(label='ActivityViewSet', log_info=True, emit_metric=True)
#     def create(self, request):
#         serializer = ActivitySerializer(data=request.data)
#
#         if serializer.is_valid():
#             # cmd = DriverCmd(kind='rest/api')
#             data = serializer.validated_data
#             # cmd.data.update(data)
#             # DriverManager.accept_recipe_directive(cmd)
#
#             return Response(serializer.data, status=status.HTTP_201_CREATED)
#
#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

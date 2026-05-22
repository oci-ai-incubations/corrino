# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
# from rest_framework import serializers
#
# from logic.drivers import DriverManager
# from logic.drivers_cmd import DriverCmd
# from rest_framework import status
# from rest_framework import viewsets
# from rest_framework.response import Response
# from rest_framework.views import APIView
#
#
# """
# Driver REST API Example input:
#
# {
#   "run": "claire_file_ingest_driver_v1.json"
# }
#
# """
#
# class DriverSerializer(serializers.Serializer):
#
#     run = serializers.JSONField()
#
#     def create(self, validated_data):
#         pass
#
#     def update(self, instance, validated_data):
#         pass
#
#
#
# class DriverView(APIView):
#
#
#     def get(self, request):
#         # Here I just return an example dictionary, replace it with your data
#         # todo change to Journal object query of this type of command
#         data = {
#         }
#         serializer = DriverSerializer(data)
#         return Response(serializer.data, status=status.HTTP_200_OK)
#
#
#     def post(self, request):
#         serializer = DriverSerializer(data=request.data)
#         if serializer.is_valid():
#
#             # Process the data
#
#             return Response(serializer.data, status=status.HTTP_201_CREATED)
#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
#
#
#
# class DriverViewSet(viewsets.ViewSet):
#
#     """
#     A simple ViewSet for listing or retrieving data.
#     """
#
#     def list(self, request):
#         """
#         """
#
#         # Replace these lines with your actual data
#
#         # todo change to Journal list query of this type of command
#         data = [
#         ]
#
#         serializer = DriverSerializer(data, many=True)
#         return Response(serializer.data)
#
#
#     def create(self, request):
#         """
#         """
#
#         serializer = DriverSerializer(data=request.data)
#
#         if serializer.is_valid():
#
#             data = serializer.validated_data
#             driver_filename = data.get('run')
#
#             if not driver_filename:
#                 return Response(f'unable to locate driver file to run: {driver_filename}', status=status.HTTP_404_NOT_FOUND)  # noqa: E501
#
#             cmd = DriverCmd()
#             cmd.set_driver_config(config_file=driver_filename)
#             DriverManager.handle_request_in_background(cmd=cmd)
#
#             return Response(serializer.data, status=status.HTTP_201_CREATED)
#
#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from rest_framework import serializers, status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from utils import performance

logger = logging.getLogger("drf")


class NotImplementedSerializer(serializers.Serializer):
    """
    https://stackoverflow.com/questions/45532965/django-rest-framework-serializer-without-a-model
    """

    message = serializers.CharField()

    def create(self, validated_data):
        pass

    def update(self, instance, validated_data):
        pass


class NotImplementedView(APIView):
    permission_classes = [IsAuthenticated]

    @performance(label="NotImplementedView", log_info=True, emit_metric=True)
    def get(self, request, format=None):
        # Here I just return an example dictionary, replace it with your data
        data = {"message": "not implemented"}
        serializer = NotImplementedSerializer(data)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @performance(label="NotImplementedView", log_info=True, emit_metric=True)
    def post(self, request, format=None):
        serializer = NotImplementedSerializer(data=request.data)
        if serializer.is_valid():
            # Process the data
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class NotImplementedViewSet(viewsets.ViewSet):
    """
    A simple ViewSet for listing or retrieving data.
    """

    permission_classes = [IsAuthenticated]

    @performance(label="NotImplementedViewSet", log_info=True, emit_metric=True)
    def list(self, request):
        # Replace these lines with your actual data
        data = [{"message": "not implemented"}]
        serializer = NotImplementedSerializer(data, many=True)
        return Response(serializer.data)

    @performance(label="NotImplementedViewSet", log_info=True, emit_metric=True)
    def create(self, request):
        serializer = NotImplementedSerializer(data=request.data)

        if serializer.is_valid():
            return Response(serializer.data, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

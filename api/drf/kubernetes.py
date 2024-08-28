# import json
# import logging
#
# from rest_framework import serializers
#
# from rest_framework import viewsets
# from rest_framework.response import Response
# from rest_framework.permissions import IsAuthenticated
#
# from api.sdk.k8s_client import KubernetesDao
# from utils import performance

# logger = logging.getLogger("corrino")

# class K8sSerializer(serializers.Serializer):
#     """
#     https://stackoverflow.com/questions/45532965/django-rest-framework-serializer-without-a-model
#     """
#
#     data = serializers.JSONField()
#
#     def create(self, validated_data):
#         pass
#
#     def update(self, instance, validated_data):
#         pass



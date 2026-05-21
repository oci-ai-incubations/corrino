import logging

from rest_framework import serializers
from rest_framework import status
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.contrib.auth import authenticate, login
from rest_framework.authtoken.models import Token

from utils import performance

from drf_spectacular.utils import (
    extend_schema,
    extend_schema_serializer,
    inline_serializer,
    OpenApiParameter,
    OpenApiTypes,
    OpenApiExample,
    OpenApiResponse,
    OpenApiRequest,
)

logger = logging.getLogger("drf")

# ----------------------------------------------------------------------------------------
# ----------------------------------------------------------------------------------------


class AuthenticationRecord:
    def __init__(self, username, password, login_user=False):
        self.username = username
        self.password = password
        self.login_user = login_user

    @classmethod
    def get_username(cls, validated_data: dict):
        return validated_data.get("username")

    @classmethod
    def get_password(cls, validated_data: dict):
        return validated_data.get("password")

    @classmethod
    def login_user(cls, validated_data: dict):
        return validated_data.get("login_user")


class AuthenticationSerializer(serializers.Serializer):
    username = serializers.CharField(write_only=True)
    password = serializers.CharField(write_only=True)
    login_user = serializers.BooleanField(required=False, write_only=True)
    token = serializers.CharField(read_only=True)
    is_new = serializers.BooleanField(read_only=True)

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass


# ----------------------------------------------------------------------------------------
# ----------------------------------------------------------------------------------------

"""
Usage:

URL:  {protocol}{host}:{port}/login/

POST JSON in this form to get DRF Token returned

    {"username":"whatever", "password":"whatever"}

POST JSON in this form to get DRF Token returned AND have user logged in to the backend.

    {"username":"whatever", "password":"whatever", "login_user": true}

"""


class AuthenticationViewSet(ViewSet):
    permission_classes = [AllowAny]
    serializer_class = AuthenticationSerializer

    @extend_schema(
        operation_id="login_create",
        summary="Login the user",
        description="""**Obtain the DRF token and log the user in the backend**""",
        responses={
            200: OpenApiResponse(response=AuthenticationSerializer, description="Login done succesfully"),
            401: OpenApiResponse(description="Not authorized"),
            500: OpenApiResponse(description="Internal server error"),
        },
        tags=["login"],
    )
    @performance(label="AuthenticationViewSet.create", log_info=True, emit_metric=True)
    def create(self, request):
        try:
            serializer = AuthenticationSerializer(data=request.data)

            if serializer.is_valid():
                data = serializer.validated_data
                username = AuthenticationRecord.get_username(data)
                password = AuthenticationRecord.get_password(data)
                login_user = AuthenticationRecord.login_user(data)
                user = authenticate(username=username, password=password)

                if user is not None:
                    token, is_new = Token.objects.get_or_create(user=user)

                    if login_user:
                        login(request=request, user=user)

                    return Response(status=status.HTTP_200_OK, data={"token": token.key, "is_new": is_new})

                return Response(status=status.HTTP_401_UNAUTHORIZED)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

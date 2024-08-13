import logging

from rest_framework import serializers
from rest_framework import status
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.contrib.auth import authenticate, login
from rest_framework.authtoken.models import Token

from utils import performance

logger = logging.getLogger("corrino")

# ----------------------------------------------------------------------------------------
# ----------------------------------------------------------------------------------------

class AuthenticationRecord:

    def __init__(self, username, password, login_user=False):
        self.username = username
        self.password = password
        self.login_user = login_user

    @classmethod
    def get_username(cls, validated_data: dict):
        return validated_data.get('username')

    @classmethod
    def get_password(cls, validated_data: dict):
        return validated_data.get('password')

    @classmethod
    def login_user(cls, validated_data: dict):
        return validated_data.get('login_user')


class AuthenticationSerializer(serializers.Serializer):

    username = serializers.CharField()
    password = serializers.CharField()
    login_user = serializers.BooleanField(required=False)

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass


# ----------------------------------------------------------------------------------------
# ----------------------------------------------------------------------------------------


class AuthenticationViewSet(ViewSet):
    """
    Usage:

    URL:  {protocol}{host}:{port}/login/

    POST JSON in this form to get DRF Token returned

        {"username":"whatever", "password":"whatever"}

    POST JSON in this form to get DRF Token returned AND have user logged in to the backend.

        {"username":"whatever", "password":"whatever", "login_user": true}

    """

    permission_classes = [AllowAny]

    @performance(label='AuthenticationViewSet.create', log_info=True, emit_metric=True)
    def create(self, request):

        try:
            serializer = AuthenticationSerializer(data=request.data)


            if serializer.is_valid():
                data = serializer.data
                username = AuthenticationRecord.get_username(data)
                password = AuthenticationRecord.get_password(data)
                login_user = AuthenticationRecord.login_user(data)
                user = authenticate(username=username, password=password)

                if user is not None:
                    token, is_new = Token.objects.get_or_create(user=user)

                    if login_user:
                        login(request=request, user=user)

                    return Response(status=status.HTTP_200_OK, data={"token":token.key, "is_new": is_new})

                return Response(status=status.HTTP_401_UNAUTHORIZED)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

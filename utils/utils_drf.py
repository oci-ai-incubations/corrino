from rest_framework.authtoken.models import Token


def generate_auth_token(user):
    token = Token.objects.create(user=user)
    return token

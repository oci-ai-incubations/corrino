# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
from rest_framework.authtoken.models import Token


def generate_auth_token(user):
    token = Token.objects.create(user=user)
    return token

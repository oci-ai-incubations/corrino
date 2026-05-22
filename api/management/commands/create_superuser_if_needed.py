# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

# expected env variables in ConfigMap
# DJANGO_SUPERUSER_USERNAME
# DJANGO_SUPERUSER_PASSWORD
# DJANGO_SUPERUSER_EMAIL


class Command(BaseCommand):
    help = "Creates an admin user non-interactively if it doesn't exist"

    def add_arguments(self, parser):
        pass

    def handle(self, *args, **options):
        User = get_user_model()  # noqa: N806 — class binding follows Django docs idiom

        options["username"] = os.environ["DJANGO_SUPERUSER_USERNAME"]
        options["email"] = os.environ["DJANGO_SUPERUSER_EMAIL"]
        options["password"] = os.environ["DJANGO_SUPERUSER_PASSWORD"]

        if not User.objects.filter(username=options["username"]).exists():
            User.objects.create_superuser(
                username=options["username"], email=options["email"], password=options["password"]
            )
            print("new superuser / created")
        else:
            print("existing superuser / no action taken")

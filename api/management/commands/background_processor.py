# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from django.core.management.base import BaseCommand, CommandError

from api.control_plane.manager import ControlPlaneBackgroundProcessor
from api.exceptions import ControlPlaneError

logger = logging.getLogger("django-command")


class Command(BaseCommand):
    def add_arguments(self, parser):
        # Named (optional) arguments
        # parser.add_argument(
        #     "--brilliant",
        #     action="store_true",
        #     help="do some brilliant shit",
        # )
        pass

    def handle(self, *args, **options):
        try:
            daemon_thread = ControlPlaneBackgroundProcessor.start_thread()
            daemon_thread.join()
            raise ControlPlaneError("background processor command / daemon thread / abnormal completion")

        except Exception as e:
            message = str(e)
            logger.exception(f"background processor command / {message}")
            raise CommandError(message) from e

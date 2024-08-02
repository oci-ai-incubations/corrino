from time import sleep

from django.core.management.base import BaseCommand, CommandError
from api.control_plane.manager import ControlPlaneBackgroundProcessor


class Command(BaseCommand):
    what_is_this = "Corrino Background Process"

    def add_arguments(self, parser):

        # Named (optional) arguments
        parser.add_argument(
            "--brilliant",
            action="store_true",
            help="do some brilliant shit",
        )

    def handle(self, *args, **options):
        try:
            ControlPlaneBackgroundProcessor.init()
            while True:
                sleep(1000)

        except Exception as e:
            raise CommandError(f'{e}')
import logging

from .abstract_validator import AbstractValidator
from api.control_plane.digest import Digest
from api.control_plane.manager import ControlPlaneManager
from api.models import Deployment

logger = logging.getLogger("control")

class TeamValidator(AbstractValidator):

    prefix = "Team Validator"

    @classmethod
    def validate(cls, cmd : Digest):
        if not cmd.is_team_mode():
            return

        cls.check_team_name_format(cmd=cmd)
        cls.check_team_name_uniqueness(cmd=cmd)

    @classmethod
    def check_team_name_format(cls, cmd:Digest):
        pass

    @classmethod
    def check_team_name_uniqueness(cls, cmd:Digest):
        pass
import logging

from .abstract_validator import AbstractValidator
from api.control_plane.digest import Digest

logger = logging.getLogger("control")

class DeploymentGroupsValidator(AbstractValidator):

    prefix = "Deployment Groups"

    @classmethod
    def validate(cls, cmd : Digest):
        if not cmd.is_deployment_groups():
            return

        cls.check_deployment_groups_compatibility(cmd=cmd)
        cls.check_deployment_group_name_uniqueness(cmd=cmd)


    @classmethod
    def check_deployment_groups_compatibility(cls, cmd:Digest):
        pass

    @classmethod
    def check_deployment_group_name_uniqueness(cls, cmd:Digest):
        pass

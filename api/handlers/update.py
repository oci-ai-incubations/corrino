from api.control_plane.digest import Digest
from api.handlers.abstract_handler import AbstractHandler
from api.models.deployment import Deployment


class UpdateDecommissionHandler(AbstractHandler):
    """
    Generic update decommission handler that does nothing.
    """

    @classmethod
    def get_display_name(cls):
        return "Update"

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.UNDEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        return True

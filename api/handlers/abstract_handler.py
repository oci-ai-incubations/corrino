from api.control_plane.digest import Digest
from api.models.deployment import Deployment


class AbstractHandler(object):
    """
    """

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
       return Deployment.States.ACTIVE

    @classmethod
    def get_display_name(cls) -> str:
       return cls.__name__

    @classmethod
    def handle_step(cls, cmd: Digest):
       pass


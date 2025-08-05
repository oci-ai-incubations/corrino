from api.control_plane.digest import Digest
from api.handlers.abstract_handler import AbstractHandler
from api.models.deployment import Deployment


class MonitoringHandler(AbstractHandler):
    """
    """

    @classmethod
    def get_display_name(cls):
        return 'recipe monitoring'

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.MONITORING

    @classmethod
    def handle_step(cls, cmd: Digest):
        pass

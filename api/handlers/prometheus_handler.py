from api.control_plane.cluster import ClusterInterface
from api.control_plane.digest import Digest
import logging

from api.handlers.abstract_handler import AbstractHandler
from api.models import Deployment

logger = logging.getLogger("corrino")


class PrometheusCommissionHandler(AbstractHandler):
    """
    """

    @classmethod
    def get_display_name(cls):
        return 'Prometheus Configmap Update'

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.DEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):

        if not cmd.is_service_mode():
            return True
        
        return ClusterInterface.update_prometheus_configmap(cmd)


class PodAutoScalingDecommissionHandler(AbstractHandler):
    """
    """


    @classmethod
    def get_display_name(cls):
        return 'Prometheus Configmap Update'

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.UNDEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):

        if not cmd.is_service_mode():
            return True
        
        ClusterInterface.update_prometheus_configmap(cmd, remove=True)

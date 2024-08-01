from api.control_plane.kubernetes import KubernetesInterface
from api.control_plane.cmd import CorrinoCmd
import logging

logger = logging.getLogger("corrino")


# ------------------------------------------------
# ------------------------------------------------


class RecipeServiceDeployHandler(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: CorrinoCmd):

        cmd.add_log(f'{cls.__name__}')
        KubernetesInterface.deploy_if_needed(cmd=cmd)
        return KubernetesInterface.is_ready(cmd=cmd)

# ------------------------------------------------
# ------------------------------------------------


class RecipeServiceDecommissionHandler(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: CorrinoCmd):

        cmd.add_log(f'{cls.__name__}')
        return KubernetesInterface.delete_deployment_if_needed(cmd=cmd)


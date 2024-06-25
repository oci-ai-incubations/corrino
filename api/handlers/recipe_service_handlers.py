from api.control_plane.manifest import CorrinoCmd, K8sManifestInterface
import logging

logger = logging.getLogger("app")


# ------------------------------------------------
# ------------------------------------------------


class RecipeServiceDeployHandler(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: CorrinoCmd):

        cmd.add_log(f'{cls.__name__}')
        K8sManifestInterface.deploy_if_needed(cmd=cmd)
        return K8sManifestInterface.is_ready(cmd=cmd)

# ------------------------------------------------
# ------------------------------------------------


class RecipeServiceDecommissionHandler(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: CorrinoCmd):

        cmd.add_log(f'{cls.__name__}')
        return K8sManifestInterface.delete_deployment_if_needed(cmd=cmd)


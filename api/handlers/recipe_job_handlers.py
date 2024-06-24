from api.control_plane.manifest import CorrinoCmd, K8sManifestInterface
from api.control_plane.recipe import RecipeUtil
from api.handlers.handler_exceptions import ControlPlaneError
from api.sdk.k8s_client import KubernetesDao
from utils import Cmd
from utils.utils_yaml import YamlUtil
import logging

logger = logging.getLogger("app")


# ------------------------------------------------
# ------------------------------------------------

class RecipeJobDeployHandler(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: CorrinoCmd):
        cmd.add_log(f'{cls.__name__}')

        """
        CP entry point.
        """

        try:
            K8sManifestInterface.deploy_if_needed(cmd=cmd)
            return K8sManifestInterface.is_ready(cmd=cmd)

        except Exception as ex:
            cmd.log_error(str(ex))
            raise ex



class RecipeJobWaitForCompletionHandler(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: CorrinoCmd):

        """
       CP entry point.
        """

        cmd.add_log(f'{cls.__name__}')
        return K8sManifestInterface.is_completed(cmd=cmd)



class RecipeJobReclamationHandler(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: CorrinoCmd):

        """
       CP entry point.
        """

        cmd.add_log(f'{cls.__name__}')

        K8sManifestInterface.deploy_if_needed(cmd=cmd)
        return K8sManifestInterface.is_completed(cmd=cmd)


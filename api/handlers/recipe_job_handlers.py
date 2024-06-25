from api.control_plane.manifest import CorrinoCmd, K8sManifestInterface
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
        K8sManifestInterface.deploy_if_needed(cmd=cmd)
        return K8sManifestInterface.is_ready(cmd=cmd)



# ------------------------------------------------
# ------------------------------------------------



class RecipeJobWaitForCompletionHandler(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: CorrinoCmd):

        cmd.add_log(f'{cls.__name__}')
        return K8sManifestInterface.is_completed(cmd=cmd)


class RecipeJobDecommissionHandler(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: CorrinoCmd):

        cmd.add_log(f'{cls.__name__}')
        return K8sManifestInterface.delete_deployment_if_needed(cmd=cmd)


# ------------------------------------------------
# ------------------------------------------------


class RecipeCleanupJobHandler(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: CorrinoCmd):

        cmd.add_log(f'{cls.__name__}')
        K8sManifestInterface.deploy_if_needed(cmd=cmd)
        return K8sManifestInterface.is_completed(cmd=cmd)



# ------------------------------------------------
# ------------------------------------------------


class RecipeCleanupJobDecommissionHandler(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: CorrinoCmd):

        cmd.add_log(f'{cls.__name__}')
        return K8sManifestInterface.delete_deployment_if_needed(cmd=cmd)



# ------------------------------------------------
# ------------------------------------------------


class RecipeDeploymentDeletionHandler(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: CorrinoCmd):

        cmd.add_log(f'{cls.__name__}')
        return K8sManifestInterface.delete_deployment_if_needed(cmd=cmd)



from api.control_plane.cluster import ClusterInterface
from api.control_plane.digest import Digest
import logging

from api.handlers.abstract_handler import AbstractHandler
from api.models import Deployment

logger = logging.getLogger("corrino")

context = 'recipe_service'
manifest_type = 'deployment'
template_name = 'recipe_service_template.yaml'

# ------------------------------------------------
# ------------------------------------------------



class RecipeServiceDeployHandler(AbstractHandler):
    """
    """

    @classmethod
    def get_display_name(cls):
        return context

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
       return Deployment.States.DEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):

        # logger.debug(f'{cls.__name__}')
        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        return ClusterInterface.apply_manifest_if_needed(cmd=cmd, context_key=context)



class RecipeServiceMonitoringHandler(AbstractHandler):
    """
    """

    @classmethod
    def get_display_name(cls):
        return context

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
       return Deployment.States.MONITORING

    @classmethod
    def handle_step(cls, cmd: Digest):
        """
        Monitoring runs forever -- return False to stay at this step
        """

        # logger.debug(f'{cls.__name__}')
        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        ClusterInterface.monitor_manifest_health(cmd=cmd, context_key=context)
        return False


class RecipeServiceDecommissionHandler(AbstractHandler):
    """
    """


    @classmethod
    def get_display_name(cls):
        return context

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
       return Deployment.States.UNDEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):

        # logger.debug(f'{cls.__name__}')
        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        return ClusterInterface.delete_manifest_if_needed(cmd=cmd, context_key=context)


# class RecipeServiceDeploymentDeletionHandler(AbstractHandler):
#     """
#     """
#
#     @classmethod
#     def get_display_name(cls):
#         return context
#
#
#     @classmethod
#     def handle_step(cls, cmd: Digest):
#
#         logger.debug(f'{cls.__name__}')
#         cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
#         cmd.set_template_name(context_key=context, name=template_name)
#         return ClusterInterface.delete_manifest_if_needed(cmd=cmd, context_key=context)


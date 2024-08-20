from api.control_plane.kubernetes import KubernetesInterface
from api.cmd import CorrinoCmd
import logging

from api.handlers.abstract_handler import AbstractHandler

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
    def handle_step(cls, cmd: CorrinoCmd):

        logger.debug(f'{cls.__name__}')
        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        return KubernetesInterface.deploy_if_needed(cmd=cmd, context_key=context)



class RecipeServiceMonitoringHandler(AbstractHandler):
    """
    """

    @classmethod
    def get_display_name(cls):
        return context

    @classmethod
    def handle_step(cls, cmd: CorrinoCmd):
        """
        Monitoring runs forever -- return False to stay at this step
        """

        logger.debug(f'{cls.__name__}')
        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        KubernetesInterface.monitor_deployment_health(cmd=cmd, context_key=context)
        return False


class RecipeServiceDecommissionHandler(AbstractHandler):
    """
    """


    @classmethod
    def get_display_name(cls):
        return context


    @classmethod
    def handle_step(cls, cmd: CorrinoCmd):

        logger.debug(f'{cls.__name__}')
        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        return KubernetesInterface.delete_deployment_if_needed(cmd=cmd, context_key=context)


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
#     def handle_step(cls, cmd: CorrinoCmd):
#
#         logger.debug(f'{cls.__name__}')
#         cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
#         cmd.set_template_name(context_key=context, name=template_name)
#         return KubernetesInterface.delete_deployment_if_needed(cmd=cmd, context_key=context)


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

        logger.debug(f'Context / {context}')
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

        logger.debug(f'Context / {context}')
        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        is_healthy = KubernetesInterface.is_healthy(cmd=cmd, context_key=context)
        # return KubernetesInterface.is_ready(cmd=cmd, context_key=context)

        # Always return false to maintain monitoring
        return False


class RecipeServiceDecommissionHandler(AbstractHandler):
    """
    """


    @classmethod
    def get_display_name(cls):
        return context


    @classmethod
    def handle_step(cls, cmd: CorrinoCmd):

        logger.debug(f'Context / {context}')
        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        return KubernetesInterface.delete_deployment_if_needed(cmd=cmd, context_key=context)


class RecipeServiceDeploymentDeletionHandler(AbstractHandler):
    """
    """

    @classmethod
    def get_display_name(cls):
        return context


    @classmethod
    def handle_step(cls, cmd: CorrinoCmd):

        logger.debug(f'Context / {context}')
        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        return KubernetesInterface.delete_deployment_if_needed(cmd=cmd, context_key=context)


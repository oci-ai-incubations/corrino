from api.control_plane.kubernetes import KubernetesInterface
from api.cmd import CorrinoCmd
import logging

from api.handlers.abstract_handler import AbstractHandler

logger = logging.getLogger("corrino")


context = 'recipe_cleanup'
manifest_type = 'job'
template_name = 'cleanup_job_template.yaml'


# ------------------------------------------------
# ------------------------------------------------


class RecipeCleanupJobHandler(AbstractHandler):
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


# ------------------------------------------------
# ------------------------------------------------


class RecipeCleanupJobMonitoringHandler(AbstractHandler):
    """
    """

    @classmethod
    def get_display_name(cls):
        return context

    @classmethod
    def handle_step(cls, cmd: CorrinoCmd):

        # Monitor this deployment until cleanup job completes
        # stay at this step until cleanup job completes

        logger.debug(f'{cls.__name__}')
        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        KubernetesInterface.monitor_deployment_health(cmd=cmd, context_key=context)
        return KubernetesInterface.is_job_completed(cmd=cmd, context_key=context)


# ------------------------------------------------
# ------------------------------------------------


class RecipeCleanupJobDecommissionHandler(AbstractHandler):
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


# ------------------------------------------------
# ------------------------------------------------


# class RecipeCleanupJobDeploymentDeletionHandler(AbstractHandler):
#     """
#     """
#
#     @classmethod
#     def get_display_name(cls):
#         return context
#
#     @classmethod
#     def handle_step(cls, cmd: CorrinoCmd):
#
#         logger.debug(f'{cls.__name__}')
#         cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
#         cmd.set_template_name(context_key=context, name=template_name)
#         return KubernetesInterface.delete_deployment_if_needed(cmd=cmd, context_key=context)
#
#

from api.control_plane.kubernetes import KubernetesInterface
from api.cmd import CorrinoCmd
import logging

from api.handlers.abstract_handler import AbstractHandler

logger = logging.getLogger("corrino")


job_context = 'recipe_job'
manifest_type = 'job'
template_name = 'recipe_job_template.yaml'

# ------------------------------------------------
# ------------------------------------------------



class RecipeJobDeployHandler(AbstractHandler):
    """
    """

    @classmethod
    def get_display_name(cls):
        return job_context

    @classmethod
    def handle_step(cls, cmd: CorrinoCmd):
        """
        Deploy recipe in job (batch) mode
        """

        logger.debug(f'{cls.__name__}')
        cmd.set_manifest_type(context_key=job_context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=job_context, name=template_name)
        return KubernetesInterface.deploy_if_needed(cmd=cmd, context_key=job_context)


# ------------------------------------------------
# ------------------------------------------------


class RecipeJobMonitoringHandler(AbstractHandler):
    """
    """

    @classmethod
    def get_display_name(cls):
        return job_context

    @classmethod
    def handle_step(cls, cmd: CorrinoCmd):
        """
        Remain on this step until job is completed
        Monitor the deployment while we are waiting.
        """

        logger.debug(f'{cls.__name__}')
        cmd.set_manifest_type(context_key=job_context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=job_context, name=template_name)
        KubernetesInterface.monitor_deployment_health(cmd=cmd, context_key=job_context)
        return KubernetesInterface.is_job_completed(cmd=cmd, context_key=job_context)



# ------------------------------------------------
# ------------------------------------------------


class RecipeJobDecommissionHandler(AbstractHandler):
    """
    Delete the job deployment
    """

    @classmethod
    def get_display_name(cls):
        return job_context

    @classmethod
    def handle_step(cls, cmd: CorrinoCmd):

        logger.debug(f'{cls.__name__}')
        cmd.set_manifest_type(context_key=job_context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=job_context, name=template_name)
        return KubernetesInterface.delete_deployment_if_needed(cmd=cmd, context_key=job_context)


# ------------------------------------------------
# ------------------------------------------------


# class RecipeJobDeploymentDeletionHandler(AbstractHandler):
#     """
#     """
#
#     @classmethod
#     def get_display_name(cls):
#         return job_context
#
#     @classmethod
#     def handle_step(cls, cmd: CorrinoCmd):
#
#         logger.debug(f'{cls.__name__}')
#         cmd.set_manifest_type(context_key=job_context, manifest_type=manifest_type)
#         cmd.set_template_name(context_key=job_context, name=template_name)
#         return KubernetesInterface.delete_deployment_if_needed(cmd=cmd, context_key=job_context)
#
#

from api.control_plane.cluster import ClusterInterface
from api.control_plane.digest import Digest
import logging

from api.handlers.abstract_handler import AbstractHandler
from api.models import Deployment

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
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
       return Deployment.States.DEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        """
        Deploy recipe in job (batch) mode
        """

        # logger.debug(f'Handler / {cls.__name__}')
        cmd.set_manifest_type(context_key=job_context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=job_context, name=template_name)
        return ClusterInterface.apply_manifest_if_needed(cmd=cmd, context_key=job_context)


# ------------------------------------------------
# ------------------------------------------------


class RecipeJobMonitoringHandler(AbstractHandler):
    """
    """

    @classmethod
    def get_display_name(cls):
        return job_context

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
       return Deployment.States.MONITORING

    @classmethod
    def handle_step(cls, cmd: Digest):
        """
        Remain on this step until job is completed
        Monitor the deployment while we are waiting.
        """

        # logger.debug(f'Handler / {cls.__name__}')
        cmd.set_manifest_type(context_key=job_context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=job_context, name=template_name)
        ClusterInterface.monitor_manifest_health(cmd=cmd, context_key=job_context)
        return ClusterInterface.is_manifest_job_completed(cmd=cmd, context_key=job_context)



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
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
       return Deployment.States.UNDEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):

        # logger.debug(f'Handler / {cls.__name__}')
        cmd.set_manifest_type(context_key=job_context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=job_context, name=template_name)
        return ClusterInterface.delete_manifest_if_needed(cmd=cmd, context_key=job_context)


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
#     def handle_step(cls, cmd: Digest):
#
#         logger.debug(f'{cls.__name__}')
#         cmd.set_manifest_type(context_key=job_context, manifest_type=manifest_type)
#         cmd.set_template_name(context_key=job_context, name=template_name)
#         return ClusterInterface.delete_manifest_if_needed(cmd=cmd, context_key=job_context)
#
#

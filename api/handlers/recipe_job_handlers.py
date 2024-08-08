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

        cmd.add_log(f'context / {job_context}')
        cmd.set_manifest_type(context_key=job_context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=job_context, name=template_name)
        KubernetesInterface.deploy_if_needed(cmd=cmd, context_key=job_context)
        return KubernetesInterface.is_healthy(cmd=cmd, context_key=job_context)


# ------------------------------------------------
# ------------------------------------------------


class RecipeJobWaitForCompletionHandler(AbstractHandler):
    """
    """

    @classmethod
    def get_display_name(cls):
        return job_context

    @classmethod
    def handle_step(cls, cmd: CorrinoCmd):

        cmd.add_log(f'context / {job_context}')
        cmd.set_manifest_type(context_key=job_context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=job_context, name=template_name)
        return KubernetesInterface.is_job_completed(cmd=cmd, context_key=job_context)


class RecipeJobDecommissionHandler(AbstractHandler):
    """
    """

    @classmethod
    def get_display_name(cls):
        return job_context

    @classmethod
    def handle_step(cls, cmd: CorrinoCmd):

        cmd.add_log(f'context / {job_context}')
        cmd.set_manifest_type(context_key=job_context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=job_context, name=template_name)
        return KubernetesInterface.delete_deployment_if_needed(cmd=cmd, context_key=job_context)


# ------------------------------------------------
# ------------------------------------------------


class RecipeJobDeploymentDeletionHandler(AbstractHandler):
    """
    """

    @classmethod
    def get_display_name(cls):
        return job_context

    @classmethod
    def handle_step(cls, cmd: CorrinoCmd):

        cmd.add_log(f'context / {job_context}')
        cmd.set_manifest_type(context_key=job_context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=job_context, name=template_name)
        return KubernetesInterface.delete_deployment_if_needed(cmd=cmd, context_key=job_context)



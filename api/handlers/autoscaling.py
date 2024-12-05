from api.control_plane.cluster import ClusterInterface
from api.control_plane.digest import Digest
import logging

from api.handlers.abstract_handler import AbstractHandler
from api.models import Deployment

logger = logging.getLogger("corrino")

context = 'recipe_autoscaling'
manifest_type = 'deployment'
template_name = 'recipe_autoscaling_template.yaml'

class AutoScalingCommissionHandler(AbstractHandler):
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

        if cmd.is_autoscaling_enabled():
            # 1. Add OCI ClusterAutoscaler AddOn If it doesn't exist.
            # 2. Create or update policy for new node pool.
            internals = cmd.get_internals()
            print(f"{internals=}")
            return True

        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        return ClusterInterface.apply_manifest_if_needed(cmd=cmd, context_key=context)


class AutoScalingDecommissionHandler(AbstractHandler):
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

        return True

        # logger.debug(f'{cls.__name__}')
        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        return ClusterInterface.delete_manifest_if_needed(cmd=cmd, context_key=context)


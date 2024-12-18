from api.control_plane.cluster import ClusterInterface
from api.control_plane.digest import Digest
import logging

from api.handlers.abstract_handler import AbstractHandler
from api.models import Deployment

logger = logging.getLogger("corrino")

context = 'recipe_autoscaling'
manifest_type = 'deployment'
template_name = 'recipe_autoscaling_template.yaml'

class NodePoolAutoScalingCommissionHandler(AbstractHandler):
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

        if not cmd.is_autoscaling_enabled():
            return True

        if not ClusterInterface.is_enhanced_cluster(cmd):
            cmd.add_log("WARN: Autoscaling not enabled. Cluster is not enhanced cluster.")
            return True

        while True:
            try:
                ClusterInterface.install_cluster_autoscaler_addon(cmd)
                is_addon_ready = ClusterInterface.is_autoscaler_addon_create_or_update_complete(cmd)

                if is_addon_ready:
                    cmd.add_log('Autoscaler Add on / ready')
                    return True
                
                cmd.add_log('Autoscaler Add on / not ready / waiting')
                return False
            
            except TimeoutError as timeout:
                # Pickup here.
                pass
            
        # 1. Add OCI ClusterAutoscaler AddOn If it doesn't exist.
        # 2. Create or update policy for new node pool.
        internals = cmd.get_internals()
        print(f"{internals=}")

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


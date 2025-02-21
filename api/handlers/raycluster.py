from api.control_plane.cluster import ClusterInterface
from api.control_plane.digest import Digest
from api.exceptions import NodePoolNotLabeledProperlyError, RecipeError
import logging

from api.handlers.abstract_handler import AbstractHandler
from api.models import Deployment

logger = logging.getLogger("corrino")

context = 'recipe_raycluster'
manifest_type = 'deployment'
template_name = 'recipe_raycluster_template.yaml'

class RayClusterComissionHandler(AbstractHandler):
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

        logger.debug(f"{cmd.does_recipe_have_raycluster_params()=} {cmd.is_raycluster_mode()=}")
        if not cmd.is_raycluster_mode():
            return True
        
        if not cmd.does_recipe_have_raycluster_params():
            raise RecipeError("RayCluster Error / Recipe is in raycluster mode but doesn't have raycluster params in the recipe")
        
        is_node_pool_ready = ClusterInterface.is_node_pool_ready(cmd)
        if not is_node_pool_ready: 
            #TODO: add error message here that is bubbled up to user that nodes aren't ready yet for ray cluster (but doesn't halt the flow)
            # we must return False here so that the CP suspends any further processing until the node pool is ready
            return False        
        are_nodes_labeled_properly = ClusterInterface.are_all_nodes_properly_labeled_for_raycluster(cmd)
        if not are_nodes_labeled_properly:
            # Something went wrong if the nodes are in active state but not labeled properly
            raise NodePoolNotLabeledProperlyError("RayCluster Error / requires nodes in node pool to be labeled with ray-node = enabled")
        
        logger.debug("Running raycluster setup...")
        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        return ClusterInterface.apply_manifest_crd_if_needed(cmd=cmd, context_key=context, crd_plural_name='rayclusters')


class RayClusterDecomissionHandler(AbstractHandler):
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
        logger.debug(f"{cmd.is_raycluster_mode()=}")
        if not cmd.is_raycluster_mode():
            return True
        
        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        return ClusterInterface.delete_manifest_if_needed(cmd=cmd, context_key=context)

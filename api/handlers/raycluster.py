from api.control_plane.cluster import ClusterInterface
from api.control_plane.digest import Digest
from api.exceptions import NodePoolNotLabeledProperlyError, RecipeError, NodePoolIdNotFoundError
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

        if not cmd.is_raycluster_mode():
            return True
        
        is_node_pool_ready = ClusterInterface.is_node_pool_ready(cmd)
        if not is_node_pool_ready:
            cmd.add_log(f'RayCluster / node pool is not ready yet / waiting to deploy raycluster')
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


class RayClusterSharedNodePoolComissionHandler(AbstractHandler):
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

        if not cmd.is_raycluster_mode():
            return True

        if not cmd.is_recipe_using_shared_node_pool():
            return True


        if cmd.get_data('node_pool_id') is None: 
            shared_pool_selector = cmd.get_recipe_using_shared_node_pool_selector()
            node_pool_id = ClusterInterface.get_node_pool_id_from_shared_node_pool_selector(cmd=cmd, shared_pool_selector=shared_pool_selector)
            if node_pool_id:
                cmd.add_data('node_pool_id', node_pool_id)
                cmd.add_log(f'Using shared node pool / added node pool id to digest / {node_pool_id=}')
            else:
                raise NodePoolIdNotFoundError(f'RayCluster / cannot find node pool id for shared node pool with selector')

        if cmd.get_data('node_pool_id') is None:
            raise NodePoolIdNotFoundError(f'RayCluster / cannot find node pool id for recipe and no shared node pool selector provided / {cmd.get_canonical_name()} / {cmd.get_uuid()}')

        node_pool_name = ClusterInterface.get_node_pool_name_from_node_pool_id(node_pool_id=cmd.get_data('node_pool_id'))
        cmd.add_data(cmd.recipe_key_recipe_node_pool_name, node_pool_name)
        node_labels = cmd.get_internal_node_labels()
        if node_labels is None:
            node_labels = {}
        node_labels["ray-node"] = "enabled"
        cmd.add_data(cmd.recipe_key_recipe_node_labels, node_labels)
        return ClusterInterface.apply_node_labels_to_pool(cmd=cmd, labels=node_labels, node_pool_name=node_pool_name)


class RayClusterSharedNodePoolDecomissionHandler(AbstractHandler):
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
        
        if not cmd.is_recipe_using_shared_node_pool():
            return True

        # remove ray-node label from all nodes in the node pool
        node_pool_name = cmd.get_data(cmd.recipe_key_recipe_node_pool_name)
        node_labels = cmd.get_internal_node_labels()
        node_labels["ray-node"] = "disabled"
        cmd.add_data(cmd.recipe_key_recipe_node_labels, node_labels)
        return ClusterInterface.apply_node_labels_to_pool(cmd=cmd, labels=node_labels, node_pool_name=node_pool_name)

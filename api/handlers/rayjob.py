from api.control_plane.cluster import ClusterInterface
from api.control_plane.digest import Digest
from api.exceptions import NodePoolNotLabeledProperlyError, RecipeError
import logging

from api.handlers.abstract_handler import AbstractHandler
from api.models import Deployment

logger = logging.getLogger("corrino")

context = 'recipe_rayjob'
manifest_type = 'deployment'
template_name = 'recipe_rayjob_template.yaml'

class RayJobComissionHandler(AbstractHandler):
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
            raise RecipeError("RayJob Error / Recipe is in raycluster mode but doesn't have raycluster params in the recipe")
        
        are_all_raynodes_available = ClusterInterface.are_all_raynodes_available(raycluster_name=cmd.get_raycluster_name(), cmd=cmd)
        if not are_all_raynodes_available: 
            cmd.add_log(f'RayJob / ray nodes still initailizing / waiting to submit ray job')
            logger.debug("Ray nodes are not in ready state...")
            # we must return False here so that the CP suspends any further processing until the head node is ready
            return False
        
        logger.debug("Running rayjob setup...")
        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        ## NOTE: we are not using RayJob CRD, we are using Job CRD as of now
        return ClusterInterface.apply_manifest_if_needed(cmd=cmd, context_key=context)


class RayJobDecomissionHandler(AbstractHandler):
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

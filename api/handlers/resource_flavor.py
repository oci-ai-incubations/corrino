from requests.exceptions import ConnectionError

from api.control_plane.cluster import ClusterInterface
from api.control_plane.digest import Digest
from django.conf import settings
import logging

from api.handlers.abstract_handler import AbstractHandler
from api.models.deployment import Deployment

logger = logging.getLogger("corrino")

context = 'resource_flavor'
manifest_type = 'deployment'
template_name = 'team_resource_flavor_template.yaml'

class ResourceFlavorCommissionHandler(AbstractHandler):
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
        logger.debug(f"{cmd.is_team_mode()=}")
        if not cmd.is_team_mode(): # only teams can create namespaces for now
            return True
        
        if ClusterInterface.are_all_resource_flavors_deployed(cmd):
            cmd.add_log(f'ResourceFlavors / all resource flavors already deployed')
            return True
        
        cmd.add_log(f'ResourceFlavors / deploying resource flavors')
        
        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        return ClusterInterface.apply_manifest_cluster_scoped_crd_if_needed(cmd=cmd, context_key=context, crd_plural_name='resourceflavors')


class ResourceFlavorDecommissionHandler(AbstractHandler):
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
        if not cmd.is_team_mode(): # only teams can delete resource flavors for now
            return True
        
        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        return ClusterInterface.delete_manifest_if_needed(cmd=cmd, context_key=context)

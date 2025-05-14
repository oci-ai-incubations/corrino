from requests.exceptions import ConnectionError

from api.control_plane.cluster import ClusterInterface
from api.control_plane.digest import Digest
from django.conf import settings
import logging

from api.handlers.abstract_handler import AbstractHandler
from api.models import Deployment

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
        logger.info(f"Resource Flavor Commission Handler")
        pass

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
        logger.info(f"Resource Flavor Decommission Handler")
        pass

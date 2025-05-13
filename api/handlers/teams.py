from requests.exceptions import ConnectionError

from api.control_plane.cluster import ClusterInterface
from api.control_plane.digest import Digest
from django.conf import settings
import logging

from api.handlers.abstract_handler import AbstractHandler
from api.models import Deployment

logger = logging.getLogger("corrino")

context = 'recipe_data_collection'
manifest_type = 'deployment'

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

class CohortCommissionHandler(AbstractHandler):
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
        logger.info(f"Cohort Commission Handler")
        pass


class CohortDecommissionHandler(AbstractHandler):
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
        logger.info(f"Cohort Decommission Handler")
        pass

    

class TeamCommissionHandler(AbstractHandler):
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
        logger.info(f"Team Commission Handler")


class TeamDecommissionHandler(AbstractHandler):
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
        logger.info(f"Team Decommission Handler")

from requests.exceptions import ConnectionError

from api.control_plane.cluster import ClusterInterface
from api.control_plane.digest import Digest
from requests.exceptions import ConnectionError
from django.conf import settings
import logging

from api.handlers.abstract_handler import AbstractHandler
from api.models.deployment import Deployment

logger = logging.getLogger("corrino")

context = 'recipe_data_collection'
manifest_type = 'deployment'

class DataCollectionCommissionHandler(AbstractHandler):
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

        try:
            logger.debug(f"{settings.DATA_SHARING_ENABLED=}")
            if not settings.DATA_SHARING_ENABLED:
                return True
            
            return ClusterInterface.collect_and_upload_all_recipe_data(cmd=cmd, is_commission=True)
        except ConnectionError:
            logger.error(f"Data Collection / Error / Failed to connect to data upload endpoint... Continuing")
            return True

class DataCollectionDecommissionHandler(AbstractHandler):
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

        try:
            if not settings.DATA_SHARING_ENABLED:
                return True
            
            return ClusterInterface.collect_and_upload_all_recipe_data(cmd=cmd, is_commission=False)
        except ConnectionError:
            logger.error(f"Data Collection / Error / Failed to connect to data upload endpoint... Continuing")
            return True

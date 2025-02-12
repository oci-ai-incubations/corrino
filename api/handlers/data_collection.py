from api.control_plane.cluster import ClusterInterface
from api.control_plane.digest import Digest
from django.conf import settings
import logging

from api.handlers.abstract_handler import AbstractHandler
from api.models import Deployment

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

        logger.debug(f"{settings.DATA_SHARING_ENABLED=}")
        if not settings.DATA_SHARING_ENABLED:
            return True
        
        return ClusterInterface.collect_and_upload_all_recipe_data(cmd=cmd, is_commission=True)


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

        if not settings.DATA_SHARING_ENABLED:
            return True
        
        return ClusterInterface.collect_and_upload_all_recipe_data(cmd=cmd, is_commission=False)
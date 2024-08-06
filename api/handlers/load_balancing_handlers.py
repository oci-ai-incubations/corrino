from api.handlers.abstract_handler import AbstractHandler
from utils import Cmd


class LoadBalancingHandler(AbstractHandler):
    """
    """

    @classmethod
    def get_display_name(cls):
        return 'cross-recipe load balancing'

    @classmethod
    def handle_step(cls, cmd: Cmd):
        pass


class LoadBalancingDecommissionHandler(AbstractHandler):
    """
    """

    @classmethod
    def get_display_name(cls):
        return 'cross-recipe load balancing'

    @classmethod
    def handle_step(cls, cmd: Cmd):
        pass

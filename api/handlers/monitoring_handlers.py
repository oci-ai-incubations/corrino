from api.handlers.abstract_handler import AbstractHandler
from utils import Cmd



class MonitoringHandler(AbstractHandler):
    """
    """

    @classmethod
    def get_display_name(cls):
        return 'recipe monitoring'

    @classmethod
    def handle_step(cls, cmd: Cmd):
        pass

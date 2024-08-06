from api.handlers.abstract_handler import AbstractHandler
from utils import Cmd


class AddonHandler(AbstractHandler):
    """
    """

    @classmethod
    def get_display_name(cls):
        return 'recipe addon'

    @classmethod
    def handle_step(cls, cmd: Cmd):
        pass



class AddonDecommissionHandler(AbstractHandler):
    """
    """

    @classmethod
    def get_display_name(cls):
        return 'recipe addon'

    @classmethod
    def handle_step(cls, cmd: Cmd):
        pass


# class NginxAddonInterface(object):
#     pass
#
#
# class NvidiaAddonInterface(object):
#     pass
#
#
# class PrometheusStackAddonInterface(object):
#     pass
#
#
# class MLFlowAddonInterface(object):
#     pass


#
# class RecipeAddonInterface(object):
#     """
#     Interfaces to companion classes that handle installation of Addon services.
#     """
#
#
#     @classmethod
#     def confirm_addons_ready(cls):
#         pass
#
#     @classmethod
#     def get_addon_service_url(cls):
#         pass
#


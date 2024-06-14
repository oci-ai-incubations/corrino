from utils import Cmd


class AddonHandler(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: Cmd):
        cmd.add_log(f'{cls.__name__} /')



class AddonDecommissionHandler(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: Cmd):
        cmd.add_log(f'{cls.__name__} /')


class NginxAddonInterface(object):
    pass


class NvidiaAddonInterface(object):
    pass


class PrometheusStackAddonInterface(object):
    pass


class MLFlowAddonInterface(object):
    pass



class RecipeAddonInterface(object):
    """
    Interfaces to companion classes that handle installation of Addon services.
    """


    @classmethod
    def confirm_addons_ready(cls):
        pass

    @classmethod
    def get_addon_service_url(cls):
        pass



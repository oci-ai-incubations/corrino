from utils import Cmd


class AddonStep(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: Cmd):
        cmd.add_log(f'{cls.__name__} /')



class AddonDecommissionStep(object):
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





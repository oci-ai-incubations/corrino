from utils import Cmd


class NodeStep(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: Cmd):
        current_step = cmd.get_data('current_step')
        cmd.add_log(f'{cls.__name__} / {current_step}')
        return True


class NodeDecomStep(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: Cmd):
        current_step = cmd.get_data('current_step')
        cmd.add_log(f'{cls.__name__} / {current_step}')
        return True

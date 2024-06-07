from utils import Cmd


class NodeStep(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: Cmd):
        cmd.add_log(f'{cls.__name__} / success')
        return 'done'


class NodeDecomStep(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: Cmd):
        cmd.add_log(f'{cls.__name__} / success')
        return 'done'
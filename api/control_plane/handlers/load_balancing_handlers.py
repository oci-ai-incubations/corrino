from utils import Cmd


class LoadBalancingStep(object):
    """
    """
    @classmethod
    def handle_step(cls, cmd: Cmd):
        cmd.add_log(f'{cls.__name__} / success')
        return 'done'


class LoadBalancingDecomStep(object):
    """
    """
    @classmethod
    def handle_step(cls, cmd: Cmd):
        cmd.add_log(f'{cls.__name__} / success')
        return 'done'

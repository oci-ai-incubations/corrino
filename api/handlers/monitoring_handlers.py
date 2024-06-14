from utils import Cmd

class MonitoringHandler(object):
    """
    """
    @classmethod
    def handle_step(cls, cmd: Cmd):
        cmd.add_log(f'{cls.__name__} /')

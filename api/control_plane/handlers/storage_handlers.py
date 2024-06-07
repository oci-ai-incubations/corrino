from utils import Cmd


class OutputStorageStep(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: Cmd):
        current_step = cmd.get_data('current_step')
        cmd.add_log(f'{cls.__name__} / {current_step}')
        return True


class OutputStorageDecomStep(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: Cmd):
        current_step = cmd.get_data('current_step')
        cmd.add_log(f'{cls.__name__} / {current_step}')
        return True

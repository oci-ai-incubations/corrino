from utils import Cmd


class RecipeStep(object):
    """
    """
    @classmethod
    def handle_step(cls, cmd: Cmd):
        current_step = cmd.get_data('current_step')
        cmd.add_log(f'{cls.__name__} / {current_step}')
        return True


class RecipeJobStep(object):
    """
    """
    @classmethod
    def handle_step(cls, cmd: Cmd):
        current_step = cmd.get_data('current_step')
        cmd.add_log(f'{cls.__name__} / {current_step}')
        return True


class RecipeJobWaitForCompletionStep(object):
    """
    """
    @classmethod
    def handle_step(cls, cmd: Cmd):
        current_step = cmd.get_data('current_step')
        cmd.add_log(f'{cls.__name__} / {current_step}')
        return True


class RecipeDecomStep(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: Cmd):
        current_step = cmd.get_data('current_step')
        cmd.add_log(f'{cls.__name__} / {current_step}')
        return True


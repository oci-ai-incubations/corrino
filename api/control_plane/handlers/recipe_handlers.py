from utils import Cmd


class RecipeStep(object):
    """
    """
    @classmethod
    def handle_step(cls, cmd: Cmd):
        cmd.add_log(f'{cls.__name__} / success')
        return 'done'


class RecipeJobStep(object):
    """
    """
    @classmethod
    def handle_step(cls, cmd: Cmd):
        cmd.add_log(f'{cls.__name__} / success')
        return 'done'


class RecipeJobWaitForCompletionStep(object):
    """
    """
    @classmethod
    def handle_step(cls, cmd: Cmd):
        cmd.add_log(f'{cls.__name__} / success')
        return 'done'


class RecipeDecomStep(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: Cmd):
        cmd.add_log(f'{cls.__name__} / success')
        return 'done'


from utils import Cmd


class RecipeStep(object):
    """
    """
    @classmethod
    def handle_step(cls, cmd: Cmd):
        cmd.add_log(f'{cls.__name__} /')


class RecipeJobStep(object):
    """
    """
    @classmethod
    def handle_step(cls, cmd: Cmd):
        cmd.add_log(f'{cls.__name__} /')


class RecipeJobWaitForCompletionStep(object):
    """
    """
    @classmethod
    def handle_step(cls, cmd: Cmd):
        cmd.add_log(f'{cls.__name__} /')


class RecipeDecomStep(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: Cmd):
        cmd.add_log(f'{cls.__name__} /')


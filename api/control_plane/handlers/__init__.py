from utils import Cmd

class AbsStepHandler(object):

    @classmethod
    def handle_step(cls, cmd: Cmd):
        return 'ok'


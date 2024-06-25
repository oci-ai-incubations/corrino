from api.control_plane.manifest import CorrinoCmd


class AbstractHandler(object):
    """
    """

    @classmethod
    def get_name(cls) -> str:
       pass

    @classmethod
    def handle_step(cls, cmd: CorrinoCmd):
       pass


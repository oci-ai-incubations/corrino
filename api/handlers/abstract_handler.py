from api.control_plane.digest import Digest


class AbstractHandler(object):
    """
    """

    @classmethod
    def get_display_name(cls) -> str:
       return cls.__name__

    @classmethod
    def handle_step(cls, cmd: Digest):
       pass


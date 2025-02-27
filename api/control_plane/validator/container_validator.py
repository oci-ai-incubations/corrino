import logging
from api.control_plane.digest import Digest

logger = logging.getLogger("control")

class ContainerValidator(object):

    prefix = "Container Validator"

    @classmethod
    def validate(cls, cmd: Digest):

        cls.check_container_image_availability(cmd=cmd)

    @classmethod
    def check_container_image_availability(cls, cmd: Digest):
        """
        TODO: look at this:
        https://docker-py.readthedocs.io/en/stable/images.html
        """
        pass

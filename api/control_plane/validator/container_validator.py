# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from api.control_plane.digest import Digest

logger = logging.getLogger("control")


class ContainerValidator:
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

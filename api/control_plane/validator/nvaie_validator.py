# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from api.control_plane import NVAIE_SUPPORT_SHAPES
from api.control_plane.digest import Digest

logger = logging.getLogger("control")


class NVAIEValidator:
    prefix = "NVAIE Validator"

    @classmethod
    def validate(cls, cmd: Digest):
        if not cmd.is_recipe_nvaie_enabled():
            return

        cls.check_is_using_instance_pool(cmd=cmd)
        cls.check_nvaie_support_shapes(cmd=cmd)

    @classmethod
    def check_is_using_instance_pool(cls, cmd: Digest):
        if not cmd.is_using_instance_pool():
            cmd.log_validation_error(
                f"{cls.prefix} / NVAIE is only supported through instance pools. "
                f"Set 'shared_pool_use_instance_pool' to 'true' to use instance pools."
            )

    @classmethod
    def check_nvaie_support_shapes(cls, cmd: Digest):
        shape = cmd.get_recipe_shape()
        if shape not in NVAIE_SUPPORT_SHAPES:
            cmd.log_validation_error(
                f"{cls.prefix} / NVAIE is not supported for shape: {shape}. Supported shapes: {NVAIE_SUPPORT_SHAPES}"
            )

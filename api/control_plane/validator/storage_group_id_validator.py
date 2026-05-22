# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from api.control_plane.digest import Digest

from .abstract_validator import AbstractValidator

logger = logging.getLogger("control")


class StorageGroupValidator(AbstractValidator):
    """Validates fsGroup (recipe_storage_group_id) configuration"""

    prefix = "Storage Group Validator"

    @classmethod
    def validate(cls, cmd: Digest):
        """Runs all storage group validation checks"""
        storage_group_id = cmd.get_recipe_storage_group_id()

        if storage_group_id is None:
            return

        cls.check_storage_group_id_range(cmd, storage_group_id)

    @classmethod
    def check_storage_group_id_range(cls, cmd: Digest, storage_group_id: int):
        """Ensure storage_group_id is within valid Linux GID range"""
        if storage_group_id < 0:
            cmd.log_validation_error(
                f"{cls.prefix} / recipe_storage_group_id must be non-negative. Got: {storage_group_id}"
            )

        if storage_group_id > 65535:
            cmd.log_validation_warning(
                f"{cls.prefix} / recipe_storage_group_id {storage_group_id} exceeds standard GID range (0-65535). "
                "This may cause issues on some systems."
            )

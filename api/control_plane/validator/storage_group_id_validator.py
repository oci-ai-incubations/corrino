import logging

from .abstract_validator import AbstractValidator
from api.control_plane.digest import Digest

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
        cls.check_storage_group_id_with_storage(cmd, storage_group_id)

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

    @classmethod
    def check_storage_group_id_with_storage(cls, cmd: Digest, storage_group_id: int):
        """Warn if fsGroup is set without any persistent storage"""
        has_pvcs = len(cmd.get_recipe_pvcs_list()) > 0
        has_output_storage = len(cmd.get_recipe_output_object_storage_list()) > 0
        has_file_systems = len(cmd.get_recipe_file_system_list()) > 0
        
        if not (has_pvcs or has_output_storage or has_file_systems):
            cmd.log_validation_warning(
                f"{cls.prefix} / recipe_storage_group_id is set but no persistent storage is declared. "
                "fsGroup is only useful when using PVCs, output storage, or file systems."
            )


import logging

from .abstract_validator import AbstractValidator
from api.control_plane.digest import Digest

logger = logging.getLogger("control")


class PVCValidator(AbstractValidator):
    """Validates PVC configuration for stateful workloads"""

    prefix = "PVC Validator"

    @classmethod
    def validate(cls, cmd: Digest):
        """Runs all PVC validation checks"""
        pvcs_object = cmd.get_recipe_pvcs_object()
        if not pvcs_object:
            return
        
        volumes = cmd.get_recipe_pvcs_list()
        if not volumes:
            return
        
        cls.check_volumes_not_empty(cmd, volumes)
        cls.check_unique_pvc_names(cmd, volumes)
        cls.check_unique_mount_locations(cmd, volumes)
        cls.check_volume_sizes(cmd, volumes)
        cls.check_mount_location_format(cmd, volumes)
        cls.recommend_fsgroup_when_using_pvcs(cmd)

    @classmethod
    def check_volumes_not_empty(cls, cmd: Digest, volumes: list):
        """Ensure volumes array is not empty"""
        if not volumes or len(volumes) == 0:
            cmd.log_validation_error(
                f"{cls.prefix} / pvcs object declared but volumes array is empty"
            )

    @classmethod
    def check_unique_pvc_names(cls, cmd: Digest, volumes: list):
        """Ensure all PVC names are unique within this deployment"""
        names = [v.get(cmd.recipe_key_pvc_name) for v in volumes]
        duplicates = [name for name in names if names.count(name) > 1]
        
        if duplicates:
            unique_duplicates = list(set(duplicates))
            cmd.log_validation_error(
                f"{cls.prefix} / Duplicate PVC names found: {unique_duplicates}. Each PVC must have a unique name."
            )

    @classmethod
    def check_unique_mount_locations(cls, cmd: Digest, volumes: list):
        """Ensure all mount locations are unique within this deployment"""
        mount_locations = [v.get(cmd.recipe_key_pvc_mount_location) for v in volumes]
        duplicates = [loc for loc in mount_locations if mount_locations.count(loc) > 1]
        
        if duplicates:
            unique_duplicates = list(set(duplicates))
            cmd.log_validation_error(
                f"{cls.prefix} / Duplicate mount locations found: {unique_duplicates}. Each PVC must mount to a unique location."
            )

    @classmethod
    def check_volume_sizes(cls, cmd: Digest, volumes: list):
        """Ensure volume sizes are within reasonable limits"""
        for volume in volumes:
            name = volume.get(cmd.recipe_key_pvc_name)
            size = volume.get(cmd.recipe_key_pvc_volume_size)
            
            if size is None:
                cmd.log_validation_error(
                    f"{cls.prefix} / PVC '{name}' is missing volume_size_in_gbs"
                )
                continue
            
            if size <= 0:
                cmd.log_validation_error(
                    f"{cls.prefix} / PVC '{name}' has invalid size: {size}GB. Size must be greater than 0."
                )
            
            if size > 32000:  # OCI Block Volume max is 32TB
                cmd.log_validation_warning(
                    f"{cls.prefix} / PVC '{name}' has size {size}GB. Maximum OCI Block Volume size is 32TB (32000GB)."
                )

    @classmethod
    def check_mount_location_format(cls, cmd: Digest, volumes: list):
        """Ensure mount locations are absolute paths"""
        for volume in volumes:
            name = volume.get(cmd.recipe_key_pvc_name)
            mount_location = volume.get(cmd.recipe_key_pvc_mount_location)
            
            if not mount_location:
                cmd.log_validation_error(
                    f"{cls.prefix} / PVC '{name}' is missing mount_location"
                )
                continue
            
            if not mount_location.startswith('/'):
                cmd.log_validation_error(
                    f"{cls.prefix} / PVC '{name}' mount_location must be an absolute path (starting with /). Got: {mount_location}"
                )

    @classmethod
    def recommend_fsgroup_when_using_pvcs(cls, cmd: Digest):
        """Recommend setting fsGroup when using PVCs to avoid permission issues"""
        storage_group_id = cmd.get_recipe_storage_group_id()
        
        if storage_group_id is None:
            cmd.log_validation_warning(
                f"{cls.prefix} / PVCs declared without recipe_storage_group_id. "
                "Consider setting recipe_storage_group_id (typically 1000) to avoid permission issues."
            )

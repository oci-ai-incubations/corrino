# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from api.control_plane.digest import Digest

from .abstract_validator import AbstractValidator

logger = logging.getLogger("control")


class ConfigMapValidator(AbstractValidator):
    """Validates ConfigMap configuration for recipe deployments"""

    prefix = "ConfigMap Validator"

    @classmethod
    def validate(cls, cmd: Digest):
        """Runs all ConfigMap validation checks"""
        configmaps = cmd.get_recipe_configmaps_list()
        if not configmaps:
            return

        cls.check_configmaps_not_empty(cmd, configmaps)
        cls.check_unique_configmap_names(cmd, configmaps)
        cls.check_unique_mount_locations(cmd, configmaps)
        cls.check_mount_location_format(cmd, configmaps)
        cls.check_data_not_empty(cmd, configmaps)
        cls.check_default_mode_format(cmd, configmaps)

    @classmethod
    def check_configmaps_not_empty(cls, cmd: Digest, configmaps: list):
        """Ensure configmaps array is not empty when declared"""
        if not configmaps or len(configmaps) == 0:
            cmd.log_validation_error(f"{cls.prefix} / recipe_configmaps declared but array is empty")

    @classmethod
    def check_unique_configmap_names(cls, cmd: Digest, configmaps: list):
        """Ensure all ConfigMap names are unique within this deployment"""
        names = [cm.get("name") for cm in configmaps]
        duplicates = [name for name in names if names.count(name) > 1]

        if duplicates:
            unique_duplicates = list(set(duplicates))
            cmd.log_validation_error(
                f"{cls.prefix} / Duplicate ConfigMap names found: {unique_duplicates}. "
                f"Each ConfigMap must have a unique name."
            )

    @classmethod
    def check_unique_mount_locations(cls, cmd: Digest, configmaps: list):
        """Ensure all mount locations are unique within this deployment"""
        mount_locations = [cm.get("mount_location") for cm in configmaps]
        duplicates = [loc for loc in mount_locations if mount_locations.count(loc) > 1]

        if duplicates:
            unique_duplicates = list(set(duplicates))
            cmd.log_validation_error(
                f"{cls.prefix} / Duplicate mount locations found: {unique_duplicates}. "
                f"Each ConfigMap must mount to a unique location."
            )

    @classmethod
    def check_mount_location_format(cls, cmd: Digest, configmaps: list):
        """Ensure mount locations are absolute paths"""
        for configmap in configmaps:
            name = configmap.get("name")
            mount_location = configmap.get("mount_location")

            if not mount_location:
                cmd.log_validation_error(f"{cls.prefix} / ConfigMap '{name}' is missing mount_location")
                continue

            if not mount_location.startswith("/"):
                cmd.log_validation_error(
                    f"{cls.prefix} / ConfigMap '{name}' mount_location must be an absolute path "
                    f"(starting with /). Got: {mount_location}"
                )

    @classmethod
    def check_data_not_empty(cls, cmd: Digest, configmaps: list):
        """Ensure each ConfigMap has data defined"""
        for configmap in configmaps:
            name = configmap.get("name")
            data = configmap.get("data")

            if not data:
                cmd.log_validation_error(f"{cls.prefix} / ConfigMap '{name}' is missing data")
                continue

            if not isinstance(data, dict):
                cmd.log_validation_error(
                    f"{cls.prefix} / ConfigMap '{name}' data must be an object with key-value pairs"
                )
                continue

            if len(data) == 0:
                cmd.log_validation_error(
                    f"{cls.prefix} / ConfigMap '{name}' data is empty. Must contain at least one key-value pair."
                )

    @classmethod
    def check_default_mode_format(cls, cmd: Digest, configmaps: list):
        """Ensure default_mode is a valid permission value if provided"""
        for configmap in configmaps:
            name = configmap.get("name")
            default_mode = configmap.get("default_mode")

            if default_mode is None:
                continue  # Optional field

            if not isinstance(default_mode, int):
                cmd.log_validation_error(
                    f"{cls.prefix} / ConfigMap '{name}' default_mode must be an integer. "
                    f"Got: {type(default_mode).__name__}"
                )
                continue

            # Valid octal permission range: 0 to 0777 (511 in decimal)
            if default_mode < 0 or default_mode > 511:
                cmd.log_validation_error(
                    f"{cls.prefix} / ConfigMap '{name}' default_mode {default_mode} is out of range. "
                    f"Must be between 0 and 511 (0777 in octal)."
                )

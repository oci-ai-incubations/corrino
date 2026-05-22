# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from api.control_plane import SHAPE_NAME_TO_RESOURCE_FLAVOR_MAPPING
from api.control_plane.digest import Digest

from .abstract_validator import AbstractValidator

logger = logging.getLogger("control")


class TeamValidator(AbstractValidator):
    prefix = "Team Validator"

    @classmethod
    def validate(cls, cmd: Digest):
        # Skip validation if neither team mode nor team info is present
        if not cmd.is_team_mode() and not cmd.is_team_info_present():
            return

        if cmd.is_team_info_present():
            cls.check_team_info(cmd=cmd, team_info_object=cmd.get_recipe().get(cmd.recipe_key_team_info_object_key))
        elif cmd.is_team_object_present():
            cls.check_team_object(cmd=cmd, team_object=cmd.get_recipe().get(cmd.recipe_key_team_object_key))
        else:
            cmd.log_validation_error(f"{cls.prefix} / team_info or team_object is not present in the recipe")

    @classmethod
    def check_team_info(cls, cmd: Digest, team_info_object: dict):
        if team_info_object.get("team_name") is None:
            cmd.log_validation_error(f"{cls.prefix} / team_name is not present in the recipe")
            return

        # Check if recipe is in job mode when using team_info
        if not cmd.is_job_mode():
            cmd.log_validation_error(f"{cls.prefix} / only job mode recipes can use team_info")
            return

        # Check for required resource specifications when using team_info
        recipe = cmd.get_recipe()
        if recipe.get(cmd.recipe_key_recipe_container_cpu_count) is None:
            cmd.log_validation_error(
                f"{cls.prefix} / recipe_container_cpu_count must be specified when using team_info"
            )

        if recipe.get(cmd.recipe_key_recipe_container_memory_size) is None:
            cmd.log_validation_error(
                f"{cls.prefix} / recipe_container_memory_size must be specified when using team_info"
            )

        if recipe.get(cmd.recipe_key_recipe_nvidia_gpu_count) is None:
            cmd.log_validation_error(f"{cls.prefix} / recipe_nvidia_gpu_count must be specified when using team_info")

        # Check if the requested shape is supported
        cls.validate_shape_for_team(cmd)

    @classmethod
    def validate_shape_for_team(cls, cmd: Digest):
        """
        Validate that the shape requested in the recipe is in the supported shapes
        for team scheduling.
        """
        shape = cmd.get_recipe_shape()
        if shape not in SHAPE_NAME_TO_RESOURCE_FLAVOR_MAPPING:
            cmd.log_validation_error(f"{cls.prefix} / shape {shape} is not supported for team scheduling")

    @classmethod
    def check_team_object(cls, cmd: Digest, team_object: dict):
        required_fields = ["team_name", "priority_threshold", "quotas"]

        for field in required_fields:
            if team_object.get(field) is None:
                cmd.log_validation_error(f"{cls.prefix} / {field} is not present in the recipe")
                return

        # Process quotas if we get here (all required fields exist)
        for quota in team_object.get("quotas"):
            cls.check_quota(cmd=cmd, quota=quota)

    @classmethod
    def check_quota(cls, cmd: Digest, quota: dict):
        required_fields = [
            "shape_name",
            "cpu_nominal_quota",
            "cpu_borrowing_limit",
            "cpu_lending_limit",
            "mem_nominal_quota",
            "mem_borrowing_limit",
            "mem_lending_limit",
            "gpu_nominal_quota",
            "gpu_borrowing_limit",
            "gpu_lending_limit",
        ]

        for field in required_fields:
            if quota.get(field) is None:
                cmd.log_validation_error(f"{cls.prefix} / {field} is not present in the recipe")
                return

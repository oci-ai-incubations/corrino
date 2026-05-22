# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from django.conf import settings

from api.control_plane.compute import ComputeInterface
from api.control_plane.digest import Digest

logger = logging.getLogger("control")


class DedicatedNodePoolValidator:
    prefix = "Dedicated Node Pool Validator"

    @classmethod
    def validate(cls, cmd: Digest):
        if not settings.RECIPE_VALIDATION_OCI_LOOKUPS_ENABLED:
            return
        if cmd.is_shared_pool_mode() is True:
            return
        if cmd.is_update_mode() is True:
            return
        if cmd.is_recipe_using_shared_node_pool() is True:
            return
        shape_name = cmd.get_recipe_shape()
        shape = ComputeInterface.get_shape_for_name(shape_name=shape_name)

        if shape is None:
            cmd.log_validation_error(
                f"{cls.prefix} / {shape_name} is incorrectly specified or is otherwise unavailable in your tenancy"
            )

        if cls.is_gpu_shape(cmd=cmd, shape_name=shape_name):
            cls.check_gpu_count(cmd=cmd, shape_name=shape_name)
            cls.check_gpu_ephemeral_storage(cmd=cmd, shape_name=shape_name)
            cls.check_shm_shared_memory_volume(cmd=cmd, shape_name=shape_name)
            cls.check_boot_volume_size(cmd=cmd, shape_name=shape_name)

    @classmethod
    def check_boot_volume_size(cls, cmd: Digest, shape_name):
        boot_vol_size = cmd.get_recipe_boot_volume_size_in_gbs()
        if boot_vol_size is None:
            cmd.log_validation_error(
                f"{cls.prefix} / {shape_name} node pools require expanded boot volumes "
                f"to accommodate recipe ephemeral storage"
            )

    @classmethod
    def is_gpu_shape(cls, cmd: Digest, shape_name):
        return ComputeInterface.is_shape_reporting_gpus(shape_name)

    @classmethod
    def check_gpu_count(cls, cmd: Digest, shape_name):
        requested_gpu_count = cmd.get_recipe_nvidia_gpu_count()
        if requested_gpu_count is None:
            requested_gpu_count = 0

        shape_gpu_count = ComputeInterface.get_shape_gpu_count(shape_name)
        if shape_gpu_count is None:
            shape_gpu_count = 0

        if requested_gpu_count == 0:
            cmd.log_validation_error(f"{cls.prefix} / Recipe Nvidia GPU request required for {shape_name}")

        if requested_gpu_count > shape_gpu_count:
            cmd.log_validation_error(
                f"{cls.prefix} / Recipe Nvidia GPU request ({requested_gpu_count}) is greater than "
                f"GPU count ({shape_gpu_count}) for {shape_name}"
            )

    @classmethod
    def check_gpu_ephemeral_storage(cls, cmd: Digest, shape_name):
        ephemeral_decl = cmd.get_recipe_ephemeral_storage()
        boot_vol_size_decl = cmd.get_recipe_boot_volume_size_in_gbs()

        if ephemeral_decl is None:
            cmd.log_validation_error(
                f"{cls.prefix} / Recipe shape {shape_name} requires declaration of ephemeral storage resource request."
            )

        if boot_vol_size_decl is None:
            cmd.log_validation_error(
                f"{cls.prefix} / Recipe shape {shape_name} requires declaration of expanded "
                f"boot volume size to accommodate ephemeral storage resource requests."
            )

        if ephemeral_decl and boot_vol_size_decl:
            ephemeral_value = float(ephemeral_decl)
            boot_vol_size_value = float(boot_vol_size_decl)

            if ephemeral_value > boot_vol_size_value:
                cmd.log_validation_warning(
                    f"{cls.prefix} / Ephemeral memory ({ephemeral_value}) resource "
                    f"request is less than boot volume size ({boot_vol_size_value})."
                )

    @classmethod
    def check_shm_shared_memory_volume(cls, cmd: Digest, shape_name):
        shm_volume_size_decl = cmd.get_recipe_shared_memory_volume_size()
        if shm_volume_size_decl is None:
            cmd.log_validation_warning(
                f"{cls.prefix} / shared memory (shm) volume size was not declared. "
                f"This may be an issue if your recipe used shm to communicate across multiple GPUs "
                f"within the same node."
            )

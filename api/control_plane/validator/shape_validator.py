# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from django.conf import settings

from api.control_plane.compute import ComputeInterface
from api.control_plane.digest import Digest

logger = logging.getLogger("control")


class ShapeValidator:
    prefix = "Shape Validator"

    @classmethod
    def validate(cls, cmd: Digest):
        if not settings.RECIPE_VALIDATION_OCI_LOOKUPS_ENABLED:
            return
        if cmd.is_recipe_skipping_quota_validation() or cmd.is_recipe_skipping_capacity_validation():
            return
        if cmd.is_update_mode():
            return
        if cmd.is_shared_pool_mode():
            shape_name = cmd.get_recipe_shape()
            logger.debug(f"{shape_name=}")
        else:
            shape_name = cmd.get_recipe_shape()

        shape = ComputeInterface.get_shape_for_name(shape_name=shape_name)
        if shape is None:
            cmd.log_validation_error(f"{cls.prefix} / {shape_name} / is not available in this region")
            return

        cls.check_shape_availability(cmd=cmd)
        cls.check_flex_shape_compatibility(cmd=cmd, shape=shape)
        # cls.check_arm64_shape_compatibility(cmd=cmd, shape=shape)

    @classmethod
    def check_shape_availability(cls, cmd: Digest):
        if settings.RECIPE_VALIDATION_SHAPE_AVAILABILITY_ENABLED is False:
            cmd.log_validation_warning(f"{cls.prefix} / shape availability checks have been disabled")
            return

        if cmd.is_recipe_using_shared_node_pool():
            cmd.log_validation_warning(
                f"{cls.prefix} / recipe is using shared node pool / skipping shape availability checks"
            )
            return

        if cmd.is_shared_pool_mode():
            shape_name = cmd.get_recipe_shape()
            pool_size = cmd.get_shared_node_pool_size()
        else:
            shape_name = cmd.get_recipe_shape()
            pool_size = cmd.get_recipe_node_pool_size()

        if shape_name is None:
            cmd.log_validation_error(f"{cls.prefix} / Shape is required")
            return

        if pool_size is None:
            cmd.log_validation_error(f"{cls.prefix} / Pool size is required")
            return

        report = ComputeInterface.get_shape_availability_report(shape_name)
        total = report.get("total")

        if total == 0:
            cmd.log_validation_error(f"{cls.prefix} / no capacity is available / {shape_name} / {settings.REGION_NAME}")
            return

        ad_with_enough = False
        where = report.get("where")
        for ad in where:
            count = ad["count"]
            if count >= pool_size:
                ad_with_enough = True
                break

        if ad_with_enough is False:
            cmd.log_validation_error(
                f"{cls.prefix} / None of the availability domains have enough capacity to "
                f"accommodate pool size / {shape_name} / {pool_size}"
            )

    @classmethod
    def check_flex_shape_compatibility(cls, cmd: Digest, shape):
        if shape is None:
            return

        if shape.is_flexible is False:
            return

        if cmd.is_recipe_using_shared_node_pool():
            return

        if cmd.is_shared_pool_mode():
            flex_ocpus = cmd.get_shared_node_flex_shape_ocpu_count()
            flex_memory = cmd.get_shared_node_flex_shape_memory()
        else:
            flex_ocpus = cmd.get_recipe_flex_shape_ocpu_count()
            flex_memory = cmd.get_recipe_flex_shape_memory_size_in_gbs()

        if flex_memory is None or flex_ocpus is None:
            cmd.log_validation_error(f"{cls.prefix} / Flex memory and OCPU request must be specified for {shape.shape}")
            return

        memory_options = shape.memory_options
        ocpu_options = shape.ocpu_options

        if flex_ocpus > ocpu_options.max:
            cmd.log_validation_error(
                f"{cls.prefix} / Flex OCPU request ({flex_ocpus}) > max ({ocpu_options.max}) / {shape.name}"
            )

        if flex_ocpus < ocpu_options.min:
            cmd.log_validation_error(
                f"{cls.prefix} / Flex OCPU request ({flex_ocpus}) < min ({ocpu_options.min}) / {shape.name}"
            )

        if flex_memory > memory_options.max_in_g_bs:
            cmd.log_validation_error(
                f"{cls.prefix} / Flex memory request ({flex_memory}) > max "
                f"({memory_options.max_in_g_bs}) / {shape.name}"
            )

        if flex_memory < memory_options.min_in_g_bs:
            cmd.log_validation_error(
                f"{cls.prefix} / Flex memory request ({flex_memory}) < min "
                f"({memory_options.min_in_g_bs}) / {shape.name}"
            )

        ratio = flex_memory / flex_ocpus

        if ratio > memory_options.max_per_ocpu_in_gbs:
            cmd.log_validation_error(
                f"{cls.prefix} / Flex ratio of memory to OCPUs ({ratio}) is too large / {shape.name}"
            )

        if ratio < memory_options.min_per_ocpu_in_gbs:
            cmd.log_validation_error(
                f"{cls.prefix} / Flex ratio of memory to OCPUs ({ratio}) is too small / {shape.name}"
            )

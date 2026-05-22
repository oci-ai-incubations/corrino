# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from api.control_plane import NO_OKE_SUPPORT_SHAPES
from api.control_plane.digest import Digest

logger = logging.getLogger("control")


class SharedNodePoolValidator:
    prefix = "Shared Node Pool Validator"

    @classmethod
    def validate(cls, cmd: Digest):
        if cmd.is_shared_pool_mode() is False:
            return

        if cmd.is_using_instance_pool():
            return

        shape_name = cmd.get_recipe_shape()
        cls.check_no_oke_support_shapes(cmd=cmd, shape_name=shape_name)
        cls.check_shared_pool_boot_volume_size(cmd=cmd, shape_name=shape_name)
        cls.check_ad_and_image_ocid_non_rdma(cmd=cmd)

    @classmethod
    def check_no_oke_support_shapes(cls, cmd: Digest, shape_name):
        rdma_enabled = cmd.is_rdma_enabled()
        if shape_name in NO_OKE_SUPPORT_SHAPES and rdma_enabled is False:
            cmd.log_validation_error(
                f"{cls.prefix} / {shape_name} is only supported via instance pools. "
                f"Deploy with 'shared_pool_use_instance_pool: true' to use shape."
                " Additionally, provide the custom image ocid and availability domain for the node. "
                "For more information, visit: "
                " https://github.com/oracle-quickstart/oci-ai-blueprints/tree/main/docs/sample_blueprints/other/using_rdma_enabled_node_pools#import-a-custom-image"  # noqa: E501
            )

    @classmethod
    def check_shared_pool_boot_volume_size(cls, cmd: Digest, shape_name):
        boot_vol_size = cmd.get_shared_node_pool_boot_volume_size_in_gbs()

        if boot_vol_size is None:
            cmd.log_validation_error(
                f"{cls.prefix} / {shape_name} shared node pools require expanded boot volumes "
                f"to accommodate ephemeral storage"
            )

    @classmethod
    def check_shared_pool_nvaie_support(cls, cmd: Digest):
        if cmd.is_recipe_nvaie_enabled():
            cmd.log_validation_error(
                f"{cls.prefix} / NVAIE is supported for instance pools and clusters. "
                f"Set 'shared_pool_use_instance_pool' to true to enable NVAIE."
            )
        return

    @classmethod
    def check_ad_and_image_ocid_non_rdma(cls, cmd: Digest):
        """Intent here is to warn user if availability domain and image ocid are provided but RDMA is off,
        as these fields are required for RDMA, but not shared pools without RDMA. It is possible that if a
        user included these parameters,
        they meant to also enable RDMA, but they will not get it without the explicit enable_rdma flag.
        """
        if not cmd.is_rdma_enabled():
            image_id = cmd.get_node_image_ocid()
            availability_domain = cmd.get_recipe_availability_domain()
            if image_id and availability_domain:
                logger.debug("Here in validation warning for shared node pool!")
                cmd.log_validation_warning(
                    f"{cls.prefix} / RDMA is not enabled, but both availability domain and node image OCID "
                    f"are specified. "
                    f"This message is to notify that this is not currently an RDMA enabled pool."
                )

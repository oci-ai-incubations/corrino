import logging

from api.control_plane.digest import Digest
from api.control_plane.configurations import RDMA_SHAPES

logger = logging.getLogger("control")

class SharedNodePoolValidator(object):
    prefix = "Shared Node Pool Validator"

    @classmethod
    def validate(cls, cmd: Digest):

        if cmd.is_shared_pool_mode() is False:
            return

        shape_name = cmd.get_shared_node_pool_shape()
        cls.check_shared_pool_boot_volume_size(cmd=cmd, shape_name=shape_name)
        cls.check_ad_and_image_ocid_non_rdma(cmd=cmd)


    @classmethod
    def check_shared_pool_boot_volume_size(cls, cmd: Digest, shape_name):

        boot_vol_size = cmd.get_shared_node_pool_boot_volume_size_in_gbs()

        if boot_vol_size is None:
            cmd.log_validation_error(f"{cls.prefix} / {shape_name} shared node pools require expanded boot volumes to accommodate ephemeral storage")        

    @classmethod
    def check_ad_and_image_ocid_non_rdma(cls, cmd: Digest):
        """ Intent here is to warn user if availability domain and image ocid are provided but RDMA is off,
            as these fields are required for RDMA, but not shared pools without RDMA. It is possible that if a user included these parameters,
            they meant to also enable RDMA, but they will not get it without the explicit enable_rdma flag.
        """
        if not cmd.is_rdma_enabled():
            image_id = cmd.get_node_image_ocid()
            availability_domain = cmd.get_recipe_availability_domain()
            if image_id and availability_domain:
                logger.debug("Here in validation warning for shared node pool!")
                cmd.log_validation_warning(f"{cls.prefix} / RDMA is not enabled, but both availability domain and node image OCID are specified. "
                                           f"This message is to notify that this is not currently an RDMA enabled pool.")

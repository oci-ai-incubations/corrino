import logging

from api.control_plane.digest import Digest

logger = logging.getLogger("control")

class SharedNodePoolValidator(object):
    prefix = "Shared Node Pool Validator"

    @classmethod
    def validate(cls, cmd: Digest):

        if cmd.is_shared_pool_mode() is False:
            return

        shape_name = cmd.get_shared_node_pool_shape()
        cls.check_shared_pool_boot_volume_size(cmd=cmd, shape_name=shape_name)


    @classmethod
    def check_shared_pool_boot_volume_size(cls, cmd: Digest, shape_name):

        boot_vol_size = cmd.get_shared_node_pool_boot_volume_size_in_gbs()

        if boot_vol_size is None:
            cmd.log_validation_error(f"{cls.prefix} / {shape_name} shared node pools require expanded boot volumes to accommodate ephemeral storage")

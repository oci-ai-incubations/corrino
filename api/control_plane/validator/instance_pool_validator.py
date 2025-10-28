import logging

from api.control_plane.digest import Digest
from api.control_plane.configurations import RDMA_SHAPES
from api.control_plane import NO_OKE_SUPPORT_SHAPES

logger = logging.getLogger("control")

class InstancePoolValidator(object):
    prefix = "Instance Pool Validator"

    @classmethod
    def validate(cls, cmd: Digest):

        if cmd.is_shared_pool_mode() is False:
            return

        if not cmd.is_using_instance_pool():
            return

        cls.check_ad_and_image_ocid(cmd=cmd)

    @classmethod
    def check_ad_and_image_ocid(cls, cmd: Digest):
        image_id = cmd.get_node_image_ocid()
        availability_domain = cmd.get_recipe_availability_domain()
        if not image_id:
            cmd.log_validation_error(f"{cls.prefix} / Image OCID is required for instance pools. Check "
                                      "https://github.com/oracle-quickstart/oci-ai-blueprints/tree/main/docs/sample_blueprints/other/using_rdma_enabled_node_pools#import-a-custom-image"
                                      " for instructions on how to import a custom image.")
        if not availability_domain:
            cmd.log_validation_error(f"{cls.prefix} / Availability domain of the shape is required for instance pools.")

        
        

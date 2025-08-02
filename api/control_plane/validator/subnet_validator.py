import logging

from api.control_plane.digest import Digest
from api.sdk.oci_dao import OciNetworkDao
from django.conf import settings
from api.exceptions import OCINotFoundError


logger = logging.getLogger("control")

class SubnetValidator(object):

    prefix = "Subnet Validator"

    @classmethod
    def validate(cls, cmd: Digest):
        cls.check_subnet(cmd=cmd)

    @classmethod
    def check_subnet(cls, cmd: Digest):
        subnet_id = cmd.get_recipe_pod_subnet_ocid()

        if subnet_id is None:
            cmd.log_validation_error(f"{cls.prefix} / subnet ID('recipe_pod_subnet_ocid') is missing")
            return

        try:
            OciNetworkDao.get_subnet(subnet_id=subnet_id)
            logger.debug(f"{cls.prefix} / Found Subet  ID('recipe_pod_subnet_ocid'): '{subnet_id}' ")
        
        except OCINotFoundError as e:
            if "404" in str(e):
                cmd.log_validation_error(f"{cls.prefix} / subnet ID('recipe_pod_subnet_ocid') is invalid")

    

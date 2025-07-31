import logging

from api.control_plane.digest import Digest
from api.sdk.oci_dao import *
from django.conf import settings


logger = logging.getLogger("control")

class SubnetValidator(object):

    prefix = "Subnet Validator"

    @classmethod
    def validate(cls, cmd: Digest):

        cls.check_subnet(cmd=cmd)

    @classmethod
    def check_subnet(cls, cmd: Digest):

        try:
            get_network_client().get_subnet(subnet_id=settings.OKE_NODE_SUBNET_ID)
        
        except:
            cmd.log_validation_error(f"{cls.prefix} / subnet id is invalid")

    

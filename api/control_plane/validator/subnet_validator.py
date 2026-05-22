# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from django.conf import settings

from api.control_plane.digest import Digest
from api.exceptions import OCINotFoundError
from api.sdk.oci_dao import OciNetworkDao

logger = logging.getLogger("control")


class SubnetValidator:
    prefix = "Subnet Validator"

    @classmethod
    def validate(cls, cmd: Digest):
        if not settings.RECIPE_VALIDATION_OCI_LOOKUPS_ENABLED:
            return
        cls.check_subnet(cmd=cmd)

    @classmethod
    def check_subnet(cls, cmd: Digest):
        subnet_id = cmd.get_recipe_pod_subnet_ocid()
        if subnet_id is None:
            subnet_id = settings.OKE_NODE_SUBNET_ID

        try:
            OciNetworkDao.get_subnet(subnet_id=subnet_id)
            logger.debug(f"{cls.prefix} / Found Subet  ID('recipe_pod_subnet_ocid'): '{subnet_id}' ")

        except OCINotFoundError as e:
            if "404" in str(e):
                cmd.log_validation_error(f"{cls.prefix} / subnet ID('recipe_pod_subnet_ocid') is invalid")

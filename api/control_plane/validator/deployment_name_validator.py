# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from api.control_plane.digest import Digest
from api.control_plane.manager import ControlPlaneManager
from api.models.deployment import Deployment

from .abstract_validator import AbstractValidator

logger = logging.getLogger("control")


class DeploymentNameValidator(AbstractValidator):
    prefix = "Deployment Name Validator"

    @classmethod
    def validate(cls, cmd: Digest):
        if not cmd.is_service_mode() and not cmd.is_job_mode():
            return

        cls.check_deployment_name_format(cmd=cmd)
        cls.check_deployment_name_uniqueness(cmd=cmd)

    @classmethod
    def check_deployment_name_format(cls, cmd: Digest):
        pass

    @classmethod
    def check_deployment_name_uniqueness(cls, cmd: Digest):
        # Get the deployment name from the recipe
        deployment_name = cmd.get_deployment_name()
        uuid = ControlPlaneManager.get_recipe_md5_hash(deployment_name)

        if Deployment.get_entry_by_uuid(uuid):
            cmd.log_validation_error(f"{cls.prefix} / Deployment name '{deployment_name}' already exists")
            return

# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging
import traceback

from django.conf import settings

from api.control_plane.digest import Digest
from api.exceptions import RecipeSchemaValidationError

from .configmap_validator import ConfigMapValidator
from .container_validator import ContainerValidator
from .dedicated_node_pool_validator import DedicatedNodePoolValidator
from .deployment_group_validator import DeploymentGroupValidator
from .deployment_name_validator import DeploymentNameValidator
from .filesystem_validator import FileSystemValidator
from .inference_gateway_validator import InferenceGatewayValidator
from .instance_pool_validator import InstancePoolValidator
from .job_mode_validator import JobModeValidator
from .mig_validator import MigResourceValidator, MigUpdateValidator, SharedPoolModeMigValidator
from .object_storage_validator import ObjectStorageValidator
from .pvc_validator import PVCValidator
from .rdma_validator import RdmaValidator
from .schema_validator import SchemaValidator
from .secrets_validator import SecretsValidator
from .service_mode_validator import ServiceModeValidator
from .shape_validator import ShapeValidator
from .shared_node_pool_validator import SharedNodePoolValidator
from .storage_group_id_validator import StorageGroupValidator
from .subnet_validator import SubnetValidator
from .team_validator import TeamValidator

validators = [
    SchemaValidator,
    JobModeValidator,
    ServiceModeValidator,
    ShapeValidator,
    DedicatedNodePoolValidator,
    SharedNodePoolValidator,
    ContainerValidator,
    ObjectStorageValidator,
    FileSystemValidator,
    PVCValidator,
    ConfigMapValidator,
    StorageGroupValidator,
    SecretsValidator,
    SharedPoolModeMigValidator,
    MigResourceValidator,
    MigUpdateValidator,
    RdmaValidator,
    DeploymentNameValidator,
    TeamValidator,
    SubnetValidator,
    InferenceGatewayValidator,
    InstancePoolValidator,
]

logger = logging.getLogger("control")


class ApiContractValidator:
    @classmethod
    def validate_recipe(cls, recipe: dict):
        cmd = Digest()
        cmd.set_recipe(contract_recipe=recipe)
        logger.debug(f"{recipe=}")

        # Check if this is a deployment group
        if cmd.is_deployment_group():
            return DeploymentGroupValidator.validate(cmd=cmd)
        else:
            # Regular single deployment validation
            cls.validate_digest(cmd=cmd)
            return cmd

    @classmethod
    def validate_digest(cls, cmd: Digest):
        """
        Iterates through the registered validators (bottom of module)
        reporting all errors and warnings possible.
        This method validates individual deployments only.
        """

        if settings.RECIPE_VALIDATION_ENABLED is False:
            cmd.log_validation_warning("ALL validation checks have been disabled")
            return cmd

        if cmd.is_team_mode():
            logger.info("Only using Team Validator, bypassing other validators")
            TeamValidator.validate(cmd=cmd)
            return cmd

        for v in validators:
            try:
                v.validate(cmd=cmd)

            except RecipeSchemaValidationError as schema_issue:
                cmd.log_validation_error(f"{schema_issue}")
                break

            except Exception as transgression:
                logger.debug(f"{traceback.print_exc()}")
                cmd.log_validation_error(f"Validator logic error / {transgression}")

        return cmd

import logging
import traceback

from .abstract_validator import AbstractValidator
from api.control_plane.digest import Digest
from api.exceptions import RecipeSchemaValidationError
from django.conf import settings

logger = logging.getLogger("control")

class DeploymentGroupsValidator(AbstractValidator):

    prefix = "Deployment Groups"

    @classmethod
    def validate(cls, cmd: Digest):
        logger.info(f"Validating deployment group")
        if not cmd.is_deployment_group():
            return

        cls.check_deployment_group_compatibility(cmd=cmd)
        cls.check_deployment_name_uniqueness(cmd=cmd)
        cls.validate_sub_deployments(cmd=cmd)

    @classmethod
    def check_deployment_group_compatibility(cls, cmd: Digest):
        pass

    @classmethod
    def check_deployment_name_uniqueness(cls, cmd: Digest):
        # Get the deployment group from the recipe
        recipe = cmd.get_recipe()
        deployment_group = recipe.get(cmd.recipe_key_deployment_group, {})
        deployments = deployment_group.get('deployments', [])
        
        # Check for duplicate deployment names within the group
        names = []
        for deployment in deployments:
            name = deployment.get('name')
            if name in names:
                cmd.log_validation_error(f"{cls.prefix} / Duplicate deployment name: {name}")
            names.append(name)

    @classmethod
    def validate_sub_deployments(cls, cmd: Digest):
        """
        Parse and validate each individual sub-deployment in the deployment group.
        """
        try:
            # Parse the deployment group into individual digests
            sub_deployment_digests = cmd.accept_contract_recipe(cmd.get_recipe())
            
            # Import here to avoid circular imports
            from .api_contract_validator import ApiContractValidator
            
            # Validate each sub-deployment individually
            for sub_digest in sub_deployment_digests:
                # Skip the deployment group validator for sub-deployments to avoid recursion
                cls.validate_single_sub_deployment(cmd=cmd, sub_digest=sub_digest)
                
        except Exception as e:
            cmd.log_validation_error(f"{cls.prefix} / Error parsing deployment group: {e}")

    @classmethod
    def validate_single_sub_deployment(cls, cmd: Digest, sub_digest: Digest):
        """
        Validate a single sub-deployment using all validators except DeploymentGroupsValidator.
        """
        # Import validators here to avoid circular imports
        from .job_mode_validator import JobModeValidator
        from .service_mode_validator import ServiceModeValidator
        from .shape_validator import ShapeValidator
        from .dedicated_node_pool_validator import DedicatedNodePoolValidator
        from .shared_node_pool_validator import SharedNodePoolValidator
        from .container_validator import ContainerValidator
        from .object_storage_validator import ObjectStorageValidator
        from .filesystem_validator import FileSystemValidator
        from .mig_validator import SharedPoolModeMigValidator, MigResourceValidator, MigUpdateValidator
        from .rdma_validator import RdmaValidator
        from .deployment_name_validator import DeploymentNameValidator
        from .team_validator import TeamValidator
        
        # List of validators to run on sub-deployments (excluding schema and deployment groups)
        sub_deployment_validators = [
            JobModeValidator,
            ServiceModeValidator,
            ShapeValidator,
            DedicatedNodePoolValidator,
            SharedNodePoolValidator,
            ContainerValidator,
            ObjectStorageValidator,
            FileSystemValidator,
            SharedPoolModeMigValidator,
            MigResourceValidator,
            MigUpdateValidator,
            RdmaValidator,
            DeploymentNameValidator,
            TeamValidator,
        ]
        
        if settings.RECIPE_VALIDATION_ENABLED is False:
            cmd.log_validation_warning(f"ALL validation checks have been disabled")
            return
        
        if sub_digest.is_team_mode():
            logger.info(f"Only using Team Validator for sub-deployment, bypassing other validators")
            TeamValidator.validate(cmd=sub_digest)
            # Aggregate errors/warnings back to main cmd
            cls.aggregate_validation_results(cmd, sub_digest)
            return

        for validator in sub_deployment_validators:
            try:
                validator.validate(cmd=sub_digest)
            except RecipeSchemaValidationError as schema_issue:
                cmd.log_validation_error(f'{cls.prefix} / Sub-deployment validation: {schema_issue}')
                break
            except Exception as transgression:
                logger.debug(f'{traceback.format_exc()}')
                cmd.log_validation_error(f'{cls.prefix} / Sub-deployment validator error: {transgression}')
        
        # Aggregate validation results from sub-deployment back to main command
        cls.aggregate_validation_results(cmd, sub_digest)

    @classmethod
    def aggregate_validation_results(cls, main_cmd: Digest, sub_cmd: Digest):
        """
        Aggregate validation errors and warnings from sub-deployment to main command.
        """
        sub_deployment_name = sub_cmd.get_sub_deployment_name() or sub_cmd.get_deployment_name()
        
        if sub_cmd.is_validation_errors_detected():
            for error in sub_cmd.get_validation_errors():
                main_cmd.log_validation_error(f"[{sub_deployment_name}] {error}")
        
        if sub_cmd.is_validation_warnings_detected():
            for warning in sub_cmd.get_validation_warnings():
                main_cmd.log_validation_warning(f"[{sub_deployment_name}] {warning}")

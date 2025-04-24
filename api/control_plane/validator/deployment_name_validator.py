import logging

from .abstract_validator import AbstractValidator
from api.control_plane.digest import Digest
from api.models import Deployment

logger = logging.getLogger("control")

class DeploymentNameValidator(AbstractValidator):

    prefix = "Deployment Name Validator"

    @classmethod
    def validate(cls, cmd : Digest):
        if not cmd.is_service_mode():
            return

        cls.check_deployment_name_format(cmd=cmd)
        cls.check_deployment_name_uniqueness(cmd=cmd)

    @classmethod
    def check_deployment_name_format(cls, cmd:Digest):
        
        pass

    @classmethod
    def check_deployment_name_uniqueness(cls, cmd:Digest):
        # Get the deployment name from the recipe
        deployment_name = cmd.get_deployment_name()
        
        if not deployment_name:
            cmd.log_validation_error(f"{cls.prefix} / Deployment name is required")
            return
        
        # Get all existing deployments from the database
        existing_deployments = Deployment.get_all_entries()
        
        # Check if the deployment name already exists
        for deployment in existing_deployments:
            existing_cmd = Digest(deployment.command)
            existing_name = existing_cmd.get_deployment_name()
            
            if existing_name and existing_name == deployment_name:
                cmd.log_validation_error(f"{cls.prefix} / Deployment name '{deployment_name}' already exists")
                return
    
    
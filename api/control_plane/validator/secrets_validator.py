import logging

from .abstract_validator import AbstractValidator
from api.control_plane.digest import Digest
from api.sdk.k8s_dao import KubernetesDao
from kubernetes.client.exceptions import ApiException

logger = logging.getLogger("control")


class SecretsValidator(AbstractValidator):

    prefix = "Secrets Validator"

    @classmethod
    def validate(cls, cmd: Digest):
        """
        Validate that all secrets referenced in the recipe exist in the target namespace
        and contain the required keys.
        """
        if cmd.is_shared_pool_mode() or cmd.is_team_mode() or cmd.is_update_mode():
            return

        target_namespace = cls._get_target_namespace(cmd)       
        cls._validate_container_secret(cmd, target_namespace)        
        cls._validate_environment_secrets(cmd, target_namespace)
        cls._validate_secret_mounts(cmd, target_namespace)

    @classmethod
    def _get_target_namespace(cls, cmd: Digest) -> str:
        """
        Determine the target namespace where the deployment will be created.
        Team-based recipes deploy to team namespaces, others to 'default'.
        """
        recipe = cmd.get_recipe()
        
        # Check if this recipe uses a team
        if cmd.recipe_key_team_info_object_key in recipe:
            team_info = recipe.get(cmd.recipe_key_team_info_object_key)
            team_name = team_info.get('team_name', 'undefined-team-name')
            return f'{team_name}-namespace'
        
        return 'default'

    @classmethod
    def _validate_container_secret(cls, cmd: Digest, namespace: str):
        """
        Validate that the container secret exists in the target namespace.
        """
        recipe = cmd.get_recipe()
        container_secret_name = recipe.get(cmd.recipe_key_container_secret)
        
        # No container secret specified, nothing to validate
        if not container_secret_name:
            return
        
        try:
            KubernetesDao.get_secret(name=container_secret_name, namespace=namespace)
            logger.debug(f"{cls.prefix} / Container secret '{container_secret_name}' found in namespace '{namespace}'")
        except ApiException as e:
            if e.status == 404:
                cmd.log_validation_error(
                    f"{cls.prefix} / Container secret '{container_secret_name}' not found in namespace '{namespace}'"
                )
            else:
                cmd.log_validation_error(
                    f"{cls.prefix} / Error checking container secret '{container_secret_name}' in namespace '{namespace}': {e.reason}"
                )
        except Exception as e:
            cmd.log_validation_error(
                f"{cls.prefix} / Unexpected error checking container secret '{container_secret_name}': {str(e)}"
            )

    @classmethod
    def _validate_environment_secrets(cls, cmd: Digest, namespace: str):
        """
        Validate that all environment secrets exist in the target namespace
        and contain the required keys.
        """
        recipe = cmd.get_recipe()
        environment_secrets = recipe.get(cmd.recipe_key_environment_secrets, [])
        
        # No environment secrets specified, nothing to validate
        if not environment_secrets:
            return
        
        for secret_config in environment_secrets:
            envvar_name = secret_config.get('envvar_name')
            secret_name = secret_config.get('secret_name')
            secret_key = secret_config.get('secret_key')
            
            try:
                secret = KubernetesDao.get_secret(name=secret_name, namespace=namespace)
                
                if secret.data and secret_key in secret.data:
                    logger.debug(
                        f"{cls.prefix} / Environment secret '{secret_name}' with key '{secret_key}' "
                        f"found in namespace '{namespace}' for variable '{envvar_name}'"
                    )
                elif secret.string_data and secret_key in secret.string_data:
                    logger.debug(
                        f"{cls.prefix} / Environment secret '{secret_name}' with key '{secret_key}' "
                        f"found in namespace '{namespace}' for variable '{envvar_name}'"
                    )
                else:
                    cmd.log_validation_error(
                        f"{cls.prefix} / Environment secret '{secret_name}' exists in namespace '{namespace}' "
                        f"but does not contain key '{secret_key}' for variable '{envvar_name}'"
                    )
                    
            except ApiException as e:
                if e.status == 404:
                    cmd.log_validation_error(
                        f"{cls.prefix} / Environment secret '{secret_name}' not found in namespace '{namespace}' "
                        f"for variable '{envvar_name}'"
                    )
                else:
                    cmd.log_validation_error(
                        f"{cls.prefix} / Error checking environment secret '{secret_name}' in namespace '{namespace}' "
                        f"for variable '{envvar_name}': {e.reason}"
                    )
            except Exception as e:
                cmd.log_validation_error(
                    f"{cls.prefix} / Unexpected error checking environment secret '{secret_name}' "
                    f"for variable '{envvar_name}': {str(e)}"
                )
    
    @classmethod
    def _validate_secret_mounts(cls, cmd: Digest, namespace: str):
        """
        Validate that all secret mounts exist in the target namespace.
        """
        recipe = cmd.get_recipe()
        secret_mounts = recipe.get(cmd.recipe_key_secret_mounts, [])
        
        # No secret mounts specified, nothing to validate
        if not secret_mounts:
            return
        
        for secret_mount in secret_mounts:
            secret_name = secret_mount.get('name', '')
            try:
                KubernetesDao.get_secret(name=secret_name, namespace=namespace)
                logger.debug(f"{cls.prefix} / Secret mount '{secret_name}' found in namespace '{namespace}'")
            except ApiException as e:
                if e.status == 404:
                    cmd.log_validation_error(
                        f"{cls.prefix} / Secret mount '{secret_name}' not found in namespace '{namespace}'"
                    )
                else:
                    cmd.log_validation_error(
                        f"{cls.prefix} / Error checking secret mount '{secret_name}' in namespace '{namespace}': {e.reason}"
                    )
import logging

from api.control_plane import MIG_PROFILES, MIG_RESOURCE_REQUESTS
from api.control_plane.cluster import ClusterInterface
from api.control_plane.digest import Digest
from api.sdk.k8s_dao import KubernetesDao

from kubernetes.client.exceptions import ApiException

logger = logging.getLogger("control")


class SharedPoolModeMigValidator(object):
    prefix = "Shared Pool Mode MIG Configuration Validator"

    @classmethod
    def validate(cls, cmd: Digest):
        """Runs all shared pool mode validation checks"""
        if not cmd.is_shared_pool_mode():
            return
        
        if not cmd.is_mig_config_enabled():
            return
        
        cls.validate_mig_support(cmd)
        cls.validate_mig_config(cmd)

    @classmethod
    def validate_mig_support(cls, cmd: Digest):
        """Ensure the node shape supports MIG"""
        shape_name = cmd.get_shared_node_pool_shape()
        if shape_name not in MIG_PROFILES:
            cmd.log_validation_error(
                f"{cls.prefix} / MIG is not supported for {shape_name}. Current support: {MIG_PROFILES}"
            )

    @classmethod
    def validate_mig_config(cls, cmd: Digest):
        """Ensure a valid MIG configuration is provided"""
        shape_name = cmd.get_shared_node_pool_shape()
        mig_config = cmd.get_mig_config()
        
        if mig_config not in MIG_PROFILES.get(shape_name, []):
            cmd.log_validation_error(
                f"{cls.prefix} / Invalid MIG config for {shape_name}. Available configs: {MIG_PROFILES[shape_name]}"
            )


class MigResourceValidator(object):
    """Validates MIG resource request when using a shared pool"""

    prefix = "MIG Resource Validator"

    @classmethod
    def validate(cls, cmd: Digest):
        """Runs all shared pool usage validation checks"""
        if not cmd.is_recipe_using_shared_node_pool():
            return
        if cmd.get_mig_resource_request() is None:
            return

        cls.validate_mig_support(cmd)
        cls.validate_mig_resource_request(cmd)
        cls.validate_tensor_parallel_is_one(cmd)
        cls.validate_mig_config_deployed_to_node(cmd)

    @classmethod
    def validate_mig_support(cls, cmd: Digest):
        """Ensure the recipe shape supports MIG"""
        shape_name = cmd.get_recipe_shape()
        if shape_name not in MIG_RESOURCE_REQUESTS:
            cmd.log_validation_error(
                f"{cls.prefix} / MIG not supported for {shape_name}. Current support: {MIG_RESOURCE_REQUESTS}"
            )

    @classmethod
    def validate_mig_resource_request(cls, cmd: Digest):
        """Ensure a valid MIG resource request is provided"""
        shape_name = cmd.get_recipe_shape()
        mig_resource = cmd.get_mig_resource_request()
        logger.debug(f"{mig_resource=}")
        if mig_resource not in MIG_RESOURCE_REQUESTS.get(shape_name, []):
            cmd.log_validation_error(
                f"{cls.prefix} / Invalid MIG resource for {shape_name}. Available resources: {MIG_RESOURCE_REQUESTS[shape_name]}"
            )
    
    @classmethod
    def validate_tensor_parallel_is_one(cls, cmd: Digest):
        """MIG does not support Tensor Parallel, so let's put up some guardrails."""
        tp_from_env = cmd.get_tensor_parallel_size_from_env()
        tp_from_args = cmd.get_tensor_parallel_size_from_args()
        if tp_from_args is not None and tp_from_args != 1:
            cmd.log_validation_error(
                f"{cls.prefix} / MIG does not support tensor-parallelism because NCCL does not support tensor-parallelism. Set value: {tp_from_args}. Set to 1 or leave off."
            )
        if tp_from_env is not None and tp_from_env != 1:
            cmd.log_validation_error(
                f"{cls.prefix} / MIG does not support tensor-parallelism because NCCL does not support tensor-parallelism. Set value: {tp_from_env}. Set to 1 or leave off."
            )

    @classmethod
    def validate_mig_config_deployed_to_node(cls, cmd: Digest):
        """Ensures the specified mig configuration has been deployed to at least one node."""
        shape_name = cmd.get_recipe_shape()
        mig_resource = cmd.get_mig_resource_request()
        # User passes in a bad node name.
        node_list = KubernetesDao.list_nodes()
        for node in node_list:
            labels = node.metadata.labels
            for label in labels:
                if mig_resource in label and labels['beta.kubernetes.io/instance-type'] == shape_name:
                    logger.debug(f"Node with mig resource label: '{mig_resource}' found")
                    return
        cmd.log_validation_error(
            f"{cls.prefix} / No nodes available with specified resource '{mig_resource}'."
            " They can be reconfigured by 'update' mode if desired (see MIG docs)"
        )


class MigUpdateValidator(object):
    """ Validate that required fields are present for mig update. """
    prefix = "MIG Config Update Validator"

    @classmethod
    def validate(cls, cmd: Digest):
        """Runs all Mig Update validation checks"""
        if not cmd.get_recipe_mode() == "update":
            return
        if not cmd.is_mig_config_enabled():
            return
        cls.check_node_name_or_node_pool_name_exists(cmd)
        cls.check_node_shape(cmd)
        cls.validate_mig_config(cmd)
        
    
    @classmethod
    def check_node_name_or_node_pool_name_exists(cls, cmd: Digest):
        """Ensures that either node_name or node_pool_name is set."""
        node_name = cmd.get_recipe_node_name()
        node_pool_name = cmd.get_recipe_node_pool_name()
        if not node_name and not node_pool_name:
            cmd.log_validation_error(
                f"{cls.prefix} / Either node_name or node_pool_name must be set for mig update."
            )
        if node_name is not None and node_pool_name is not None:
            cmd.log_validation_error(
                f"{cls.prefix} / Specify either node_name or node_pool_name, not both."
            )
    
    @classmethod
    def check_node_shape(cls, cmd: Digest):
        """Ensures node name or pool uses shape with MIG Profile."""
        target_nodes = ClusterInterface.get_target_nodes(cmd)
        if not target_nodes:
            shape = cmd.get_recipe_node_pool_name()
            name = cmd.get_recipe_node_name()
            shape_or_name = name if name else shape
            cmd.log_validation_error(
                f"{cls.prefix} / No nodes exist for {shape_or_name}"
            )
            return
        # Node pools are uniform so we only need to check one.
        for node_info in target_nodes:
            node_name = node_info['name']
            if not node_name:
                return
            try:
                node = KubernetesDao.get_node(node_name)
            except ApiException:
                cmd.log_validation_error(f"{cls.prefix} / Failed to get node: '{node_name}' - Does not Exist.")
                return
            shape_name = node.metadata.labels['beta.kubernetes.io/instance-type']
            if shape_name not in MIG_PROFILES:
                cmd.log_validation_error(
                    f"{cls.prefix} / node_shape must be one of {MIG_PROFILES} for mig update."
                )
                return
            break

    
    @classmethod
    def validate_mig_config(cls, cmd: Digest):
        """Ensure a valid MIG configuration is provided"""
        mig_config = cmd.get_mig_config()
        
        any_found = False
        for _, configs in MIG_PROFILES.items():
            if mig_config in configs:
                any_found = True
                break
        if not any_found:
            cmd.log_validation_error(
                f"{cls.prefix} / Invalid MIG config. Available configs: {MIG_PROFILES}"
            )


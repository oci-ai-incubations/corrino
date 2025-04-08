import logging
import os

from api.control_plane.digest import Digest
from api.control_plane.cluster import ClusterInterface
logger = logging.getLogger("control")

class RayClusterValidator(object):

    prefix = "RayCluster Validator"

    @classmethod
    def validate(cls, cmd: Digest):
        if not cmd.is_raycluster_mode() and not cmd.does_recipe_have_raycluster_params():
            return
        cls.check_basic_required_params(cmd=cmd)
        raycluster_params_object = cmd.get_recipe_raycluster_params_object()
        cls.check_head_and_worker_nodes(cmd=cmd, raycluster_params=raycluster_params_object)
        cls.check_model_path_in_container(cmd=cmd, raycluster_params=raycluster_params_object)
        cls.check_shared_node_pool_properties(cmd=cmd, raycluster_params=raycluster_params_object)

    @classmethod
    def check_basic_required_params(cls, cmd:Digest):
        if not cmd.is_raycluster_mode() and cmd.does_recipe_have_raycluster_params():
            cmd.log_validation_error(f"{cls.prefix} / {cmd.is_raycluster_mode()=} but {cmd.does_recipe_have_raycluster_params()=}")

        if cmd.is_raycluster_mode() and not cmd.does_recipe_have_raycluster_params():
            cmd.log_validation_error(f"{cls.prefix} / {cmd.does_recipe_have_raycluster_params()=} but {cmd.is_raycluster_mode()=}")

        if cmd.get_recipe().get(cmd.recipe_key_recipe_container_port) is None:
            cmd.log_validation_error(f"{cls.prefix} / {cmd.recipe_key_recipe_container_port} is required")
        

    @classmethod
    def check_model_path_in_container(cls, cmd:Digest, raycluster_params:dict):
        # only check here is for object storage for storing model weights as only OS has been tested with RayCluster Corrino feature
        model_path_in_container = raycluster_params.get(cmd.recipe_key_raycluster_model_path_in_container)

        inputs = cmd.get_recipe_input_object_storage_list()
        for declaration in inputs:
            mount_location = cmd.get_recipe_object_storage_mount_location(object_storage_decl=declaration)
            norm_mount = os.path.normpath(mount_location)
            norm_model_dir = os.path.normpath(os.path.dirname(model_path_in_container))
            if not (norm_model_dir == norm_mount or norm_model_dir.startswith(norm_mount + os.sep)):
                cmd.log_validation_error(f"{cls.prefix} / mount_location for input_object_storage must be the directory for {cmd.recipe_key_raycluster_model_path_in_container}")

    @classmethod
    def check_head_and_worker_nodes(cls, cmd:Digest, raycluster_params:dict):
        head_node_num_cpus = raycluster_params.get(cmd.recipe_key_raycluster_head_node_num_cpus)
        head_node_num_gpus = raycluster_params.get(cmd.recipe_key_raycluster_head_node_num_gpus)
        worker_node_num_cpus = raycluster_params.get(cmd.recipe_key_raycluster_worker_node_num_cpus)
        worker_node_num_gpus = raycluster_params.get(cmd.recipe_key_raycluster_worker_node_num_gpus)
        head_node_cpu_mem_in_gbs = raycluster_params.get(cmd.recipe_key_raycluster_head_node_cpu_mem_in_gbs)
        worker_node_cpu_mem_in_gbs = raycluster_params.get(cmd.recipe_key_raycluster_worker_node_cpu_mem_in_gbs)
        num_worker_nodes = raycluster_params.get(cmd.recipe_key_raycluster_num_worker_nodes)
        recipe_node_pool_size = cmd.get_recipe_node_pool_size()
        if head_node_num_cpus != worker_node_num_cpus:
            cmd.log_validation_error(f"{cls.prefix} / head node and worker node must have the same number of CPUs")
        
        if head_node_num_gpus != worker_node_num_gpus:
            cmd.log_validation_error(f"{cls.prefix} / head node and worker node must have the same number of GPUs")

        if head_node_cpu_mem_in_gbs != worker_node_cpu_mem_in_gbs:
            cmd.log_validation_error(f"{cls.prefix} / head node and worker node must have same cpu memory")

        if (num_worker_nodes + 1 != recipe_node_pool_size):
            cmd.log_validation_error(f"{cls.prefix} / {cmd.recipe_key_recipe_node_pool_size} must be 1 + {cmd.recipe_key_raycluster_num_worker_nodes}")

    @classmethod
    def check_shared_node_pool_properties(cls, cmd:Digest, raycluster_params:dict):
        # check if num worker nodes plus 1 (head node) is equal to size of shared pool
        if cmd.is_recipe_using_shared_node_pool():
            num_worker_nodes = raycluster_params.get(cmd.recipe_key_raycluster_num_worker_nodes)
            shared_pool_selector = cmd.get_recipe_using_shared_node_pool_selector()
            num_nodes_in_shared_pool = ClusterInterface.check_number_of_nodes_in_shared_node_pool(cmd=cmd, shared_pool_selector=shared_pool_selector)
            if (num_worker_nodes + 1 != num_nodes_in_shared_pool):
                cmd.log_validation_error(f"{cls.prefix} / shared pool selected / {shared_pool_selector} / {cmd.recipe_key_raycluster_num_worker_nodes} + 1 must be equal to size of shared node pool (which is: {num_nodes_in_shared_pool})")

import logging

from api.control_plane.digest import Digest
from api.control_plane.configurations import RDMA_SHAPES
from api.sdk.k8s_dao import KubernetesDao
from project.settings import CORRINO_DEFAULT_LABEL, CORRINO_RDMA_LABEL

logger = logging.getLogger("control")

class RdmaValidator(object):

    prefix = "RDMA validator"

    @classmethod
    def validate(cls, cmd: Digest):

        if not cmd.is_rdma_enabled():
            return
        
        if cmd.is_shared_pool_mode():
            shape_name = cmd.get_shared_node_pool_shape()
        else:
            shape_name = cmd.get_recipe_shape()

        cls.check_is_recipe_using_shared_pool(cmd)
        cls.check_is_valid_rdma_shape(cmd, shape_name)
        cls.check_rdma_required_params(cmd)
        cls.check_rdma_shape_supported(cmd, shape_name)
        cls.check_is_multinode(cmd)
        cls.check_node_pool_has_sufficient_nodes(cmd)

    @classmethod
    def check_is_recipe_using_shared_pool(cls, cmd: Digest):
        if not cmd.is_recipe_using_shared_node_pool() and not cmd.is_shared_pool_mode():
            cmd.log_validation_error(f"{cls.prefix} / RDMA is only supported for shared pools.")

    @classmethod
    def check_is_valid_rdma_shape(cls, cmd: Digest, shape_name):
        if shape_name not in RDMA_SHAPES:
            cmd.log_validation_error(f"{cls.prefix} / RDMA not yet supported for shape: {shape_name}.")


    @classmethod
    def check_rdma_required_params(cls, cmd: Digest):
        if not cmd.is_shared_pool_mode():
            return
        image_id = cmd.get_node_image_ocid()
        if image_id is None:
            cmd.log_validation_error(f"{cls.prefix} / Custom image OCID required for RDMA enabled shared pools.")
        
        availability_domain = cmd.get_recipe_availability_domain()
        if availability_domain is None:
            cmd.log_validation_error(f"{cls.prefix} / Availability domain is required for RDMA enabled shared pools.")
    
    @classmethod
    def check_rdma_shape_supported(cls, cmd: Digest, shape):
        if shape not in RDMA_SHAPES:
            cmd.log_validation_error(f"{cls.prefix} / RDMA not currently supported for {shape} by control plane. Please reach out to team.")

    @classmethod
    def check_is_multinode(cls, cmd: Digest):
        """ It doesn't make sense to have one RDMA node. """
        if cmd.is_shared_pool_mode():
            num_nodes = cmd.get_shared_node_pool_size()
            if num_nodes <= 1:
                cmd.log_validation_error(f"{cls.prefix} / Set 'shared_node_pool_size' > 1 if RDMA is enabled.")
            return
        if cmd.is_recipe_multinode() is False:
            cmd.log_validation_error(f"{cls.prefix} / Set 'multinode_num_nodes_to_use_from_shared_pool' greater than 1 if RDMA is enabled.")

    @classmethod
    def check_node_pool_has_sufficient_nodes(cls, cmd: Digest):
        if cmd.is_shared_pool_mode():
            return
        shape_name = cmd.get_recipe_shape()
        node_list = KubernetesDao.list_nodes(label_selector=f"beta.kubernetes.io/instance-type={shape_name}")
        logger.debug(f"{cls.prefix} / {shape_name=}")
        total_available_node_count = len(node_list)
        # Reasons not to use a node:
        # 1. Node is marked unschedulable
        # 2. Node does not have corrino/rdma label
        # 3. Node is not labeled a corrino node.
        # If all criteria are met, use the node.
        for i, node in enumerate(node_list):
            if node.spec.unschedulable is True:
                logger.debug(f"{cls.prefix} / Node: {node.metadata.name} marked as unschedulable. Removing from pool.")
                total_available_node_count -= 1
                continue
            if CORRINO_RDMA_LABEL not in node.metadata.labels:
                total_available_node_count -= 1
                continue
            if CORRINO_DEFAULT_LABEL not in node.metadata.labels:
                total_available_node_count -= 1
                continue

        if total_available_node_count <= 1:
            cmd.log_validation_error(
                f"{cls.prefix} / Insufficient nodes available for RMDA. Node must be schedulable, have corrino/rdma=true label and corrino=<name> label."
            )
            return
        
        requested_node_count = cmd.get_recipe_multinode_num_nodes_requested_from_pool()
        if total_available_node_count < requested_node_count:
            cmd.log_validation_error(
                f"{cls.prefix} / Insufficient nodes available for RDMA. Available: {total_available_node_count}, Requested: {requested_node_count}."
                " Nodes must be schedulable (uncordoned), labeled with 'corrino/rdma=true', 'corrino=<some pool name>', and 'corrino/pool-shared-any=true' to use."
            )

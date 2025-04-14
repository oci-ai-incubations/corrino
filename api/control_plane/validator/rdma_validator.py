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
        
        cls.check_is_recipe_using_shared_pool(cmd)
        cls.check_is_valid_rdma_shape(cmd)
        cls.check_is_multinode(cmd)
        cls.check_node_pool_has_sufficient_nodes(cmd)

    @classmethod
    def check_is_recipe_using_shared_pool(cls, cmd: Digest):
        if not cmd.is_recipe_using_shared_node_pool():
            cmd.log_validation_error(f"{cls.prefix} / RDMA is only supported in shared pool mode in an HPC cluster. GA RDMA support not yet available.")

    @classmethod
    def check_is_valid_rdma_shape(cls, cmd: Digest):
        shape_name = cmd.get_recipe_shape()
        if shape_name not in RDMA_SHAPES:
            cmd.log_validation_error(f"{cls.prefix} / RDMA not yet supported for shape: {shape_name}.")

    @classmethod
    def check_is_multinode(cls, cmd: Digest):
        """ It doesn't make sense to have one RDMA node. """
        if cmd.is_recipe_multinode() is False:
            cmd.log_validation_error(f"{cls.prefix} / Set 'multinode_num_nodes_to_use_from_shared_pool' greater than 1 if RDMA is enabled.")

    @classmethod
    def check_node_pool_has_sufficient_nodes(cls, cmd: Digest):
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

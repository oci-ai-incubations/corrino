# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
from .abstract_node_details import AbstractRdmaNodeDetails


class MI300xRdmaNodeDetails(AbstractRdmaNodeDetails):
    @classmethod
    def get_shape(cls) -> str:
        return "BM.GPU.MI300X.8"

    @classmethod
    def get_rdma_environment(cls) -> list[dict[str, str]]:
        return [
            {"key": "NCCL_P2P_LEVEL", "value": "NVL"},
            {"key": "NCCL_DEBUG", "value": "WARN"},
            {"key": "NCCL_CROSS_NIC", "value": "2"},
            {"key": "NCCL_SOCKET_NTHREADS", "value": "16"},
            {"key": "NCCL_CUMEM_ENABLE", "value": "0"},
            {"key": "NCCL_IB_SPLIT_DATA_ON_QPS", "value": "0"},
            {"key": "NCCL_IB_QPS_PER_CONNECTION", "value": "1"},
            {"key": "NCCL_IB_GID_INDEX", "value": "3"},
            {"key": "NCCL_IB_HCA", "value": "=mlx5_0,mlx5_2,mlx5_3,mlx5_4,mlx5_5,mlx5_7,mlx5_8,mlx5_9"},
            {"key": "NCCL_PXN_DISABLE", "value": "0"},
            {"key": "NCCL_NET_PLUGIN", "value": "none"},
            {"key": "NCCL_IB_TC", "value": "41"},
            {"key": "NCCL_IB_SL", "value": "0"},
            {"key": "NCCL_IB_TIMEOUT", "value": "22"},
            {"key": "NCCL_SOCKET_IFNAME", "value": "eth0"},
            {"key": "GLOO_SOCKET_IFNAME", "value": "eth0"},
            {"key": "NCCL_IGNORE_CPU_AFFINITY", "value": "1"},
        ]

    @classmethod
    def get_rdma_volume_mount(cls) -> list[dict[str, str]]:
        return [{"volume_name": "devinf", "mount_location": "/dev/infiniband"}]

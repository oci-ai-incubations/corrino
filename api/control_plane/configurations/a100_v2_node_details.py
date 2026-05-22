# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
from .abstract_node_details import AbstractRdmaNodeDetails


class A100V2RdmaNodeDetails(AbstractRdmaNodeDetails):
    @classmethod
    def get_shape(cls) -> str:
        return "BM.GPU.A100-v2.8"

    @classmethod
    def get_rdma_environment(cls) -> list[dict[str, str]]:
        return [
            {"key": "NCCL_P2P_LEVEL", "value": "NVL"},
            {"key": "NCCL_IB_SPLIT_DATA_ON_QPS", "value": "0"},
            {"key": "NCCL_IB_QPS_PER_CONNECTION", "value": "4"},
            {"key": "NCCL_IB_GID_INDEX", "value": "3"},
            {
                "key": "NCCL_IB_HCA",
                "value": (
                    "=mlx5_1,mlx5_2,mlx5_3,mlx5_4,mlx5_5,mlx5_6,mlx5_7,mlx5_8,"
                    "mlx5_14,mlx5_15,mlx5_16,mlx5_17,mlx5_9,mlx5_10,mlx5_11,mlx5_12"
                ),
            },
            {"key": "NCCL_IB_TC", "value": "41"},
            {"key": "NCCL_IB_SL", "value": "0"},
            {"key": "NCCL_IB_TIMEOUT", "value": "22"},
            {"key": "NCCL_SOCKET_IFNAME", "value": "eth0"},
            {"key": "GLOO_SOCKET_IFNAME", "value": "eth0"},
            {"key": "HCOLL_ENABLE_MCAST_ALL", "value": "0"},
            {"key": "UCX_TLS", "value": "tcp"},
            {"key": "UCX_NET_DEVICES", "value": "eth0"},
        ]

    @classmethod
    def get_rdma_volume_mount(cls) -> list[dict[str, str]]:
        return [{"volume_name": "devinf", "mount_location": "/dev/infiniband"}]

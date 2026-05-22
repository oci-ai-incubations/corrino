# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
NO_OKE_SUPPORT_SHAPES = [
    "BM.GPU.B200.8",
    "BM.GPU.MI300X.8",
]

NVAIE_SUPPORT_SHAPES = [
    "BM.GPU.A100-v2.8",
    "BM.GPU4.8",
    "BM.GPU.H100.8",
    "BM.GPU.H200.8",
    "BM.GPU.A10.4",
    "BM.GPU.L40S.4",
    "BM.GPU.GB200.4",
    "BM.GPU.B200.8",
]

# For MIG Profile information, visit https://docs.nvidia.com/datacenter/tesla/mig-user-guide/
MIG_PROFILES = {
    "BM.GPU.H100.8": [
        "all-1g.10gb",  # 1/8 memory, 1/7 SMs, 1/8 cache, 7 total instances
        "all-1g.20gb",  # 1/4 memory, 1/7 SMs, 1/8 cache, 4 total instances
        "all-2g.20gb",  # 2/8 memory, 2/7 SMs, 2/8 cache, 3 total instances
        "all-3g.40gb",  # 4/8 memory, 3/7 SMs, 4/8 cache, 2 total instances
        "all-4g.40gb",  # 4/8 memory, 4/7 SMs, 4/8 cache, 1 total instance
        "all-7g.80gb",  # 8/8 memory, 7/7 SMs, 8/8 cache, 1 total instance (full GPU)
        "all-balanced",  # 2 1g.10gb, 1 2g.20gb, 1 3g.40gb
        "all-disabled",  # turn MIG off for node
    ],
    "BM.GPU.H200.8": [
        "all-1g.18gb",  # 1/8 memory, 1/7 SMs, 1/8 cache, 7 total instances
        "all-1g.35gb",  # 1/4 memory, 1/7 SMs, 1/8 cache, 4 total instances
        "all-2g.35gb",  # 2/8 memory, 2/7 SMs, 2/8 cache, 3 total instances
        "all-3g.71gb",  # 4/8 memory, 3/7 SMs, 4/8 cache, 2 total instances
        "all-4g.71gb",  # 4/8 memory, 4/7 SMs, 4/8 cache, 1 total instance
        "all-7g.141gb",  # 8/8 memory, 7/7 SMs, 8/8 cache, 1 total instance (full GPU)
        "all-balanced",  # 2 1g.18gb, 1 2g.35gb, 1 3g.71gb
        "all-disabled",  # turn MIG off for node
    ],
    "BM.GPU.B200.8": [
        "all-1g.23gb",  # 1/8 memory, 1/7 SMs, 1/8 cache, 7 total instances
        "all-1g.45gb",  # 1/4 memory, 1/7 SMs, 1/8 cache, 4 total instances
        "all-2g.45gb",  # 2/8 memory, 2/7 SMs, 2/8 cache, 3 total instances
        "all-3g.90gb",  # 4/8 memory, 3/7 SMs, 4/8 cache, 2 total instances
        "all-4g.90gb",  # 4/8 memory, 4/7 SMs, 4/8 cache, 1 total instance
        "all-7g.180gb",  # 8/8 memory, 7/7 SMs, 8/8 cache, 1 total instance (full GPU)
        "all-balanced",  # 2 1g.23gb, 1 2g.45gb, 1 3g.90gb
        "all-disabled",  # turn MIG off for node
    ],
}

MIG_RESOURCE_REQUESTS = {
    "BM.GPU.H100.8": [
        "1g.10gb",  # Use 1g.10gb resource
        "1g.20gb",  # Use 1g.20gb resource
        "2g.20gb",  # Use 2g.20gb resource
        "3g.40gb",  # use 3g.40gb resource
        "4g.40gb",  # use 4g.40gb resource
        "7g.80gb",  # use 7g.80gb resource
    ],
    "BM.GPU.H200.8": [
        "1g.18gb",  # Use 1g.18gb resource
        "1g.35gb",  # Use 1g.35gb resource
        "2g.35gb",  # Use 2g.35gb resource
        "3g.71gb",  # use 3g.71gb resource
        "4g.71gb",  # use 4g.71gb resource
        "7g.141gb",  # use 7g.141gb resource
    ],
    "BM.GPU.B200.8": [
        "1g.23gb",  # Use 1g.23gb resource
        "1g.45gb",  # Use 1g.45gb resource
        "2g.45gb",  # Use 2g.45gb resource
        "3g.90gb",  # use 3g.90gb resource
        "4g.90gb",  # use 4g.90gb resource
        "7g.180gb",  # use 7g.180gb resource
    ],
}

MIG_PROFILE_RESOURCE_MAPPINGS = {
    "BM.GPU.H100.8": {
        "all-1g.10gb": "nvidia.com/mig-1g.10gb",
        "all-1g.20gb": "nvidia.com/mig-1g.20gb",
        "all-2g.20gb": "nvidia.com/mig-2g.20gb",
        "all-3g.40gb": "nvidia.com/mig-3g.40gb",
        "all-4g.40gb": "nvidia.com/mig-4g.40gb",
        "all-7g.80gb": "nvidia.com/mig-7g.80gb",
        "all-balanced": ["nvidia.com/mig-1g.10gb", "nvidia.com/mig-2g.20gb", "nvidia.com/mig-3g.40gb"],
        "all-disabled": "nvidia.com/gpu",
    },
    "BM.GPU.H200.8": {
        "all-1g.18gb": "nvidia.com/mig-1g.18gb",
        "all-1g.35gb": "nvidia.com/mig-1g.35gb",
        "all-2g.35gb": "nvidia.com/mig-2g.35gb",
        "all-3g.71gb": "nvidia.com/mig-3g.71gb",
        "all-4g.71gb": "nvidia.com/mig-4g.71gb",
        "all-7g.141gb": "nvidia.com/mig-7g.141gb",
        "all-balanced": ["nvidia.com/mig-1g.18gb", "nvidia.com/mig-2g.35gb", "nvidia.com/mig-3g.71gb"],
        "all-disabled": "nvidia.com/gpu",
    },
    "BM.GPU.B200.8": {
        "all-1g.23gb": "nvidia.com/mig-1g.23gb",
        "all-1g.45gb": "nvidia.com/mig-1g.45gb",
        "all-2g.45gb": "nvidia.com/mig-2g.45gb",
        "all-3g.90gb": "nvidia.com/mig-3g.90gb",
        "all-4g.90gb": "nvidia.com/mig-4g.90gb",
        "all-7g.180gb": "nvidia.com/mig-7g.180gb",
        "all-balanced": ["nvidia.com/mig-1g.23gb", "nvidia.com/mig-2g.45gb", "nvidia.com/mig-3g.90gb"],
        "all-disabled": "nvidia.com/gpu",
    },
}

MIG_MAX_PODS_PER_NODE = 90
MIG_CONFIG_LABEL = "nvidia.com/mig.config"
MIG_CONFIG_STATE_LABEL = "nvidia.com/mig.config.state"
MIG_UPDATE_PENDING = "pending"
MIG_UPDATE_SUCCESS = "success"
MIG_UPDATE_FAILED = "failed"


## TEAM MODE

SHAPE_NAME_TO_RESOURCE_FLAVOR_MAPPING = {
    "BM.GPU.B200.8": {
        "name": "bm.gpu.b200.8",
        "instance_type": "BM.GPU.B200.8",
        "covered_resources": ["cpu", "memory", "nvidia.com/gpu"],
    },
    "BM.GPU.H200.8": {
        "name": "bm.gpu.h200.8",
        "instance_type": "BM.GPU.H200.8",
        "covered_resources": ["cpu", "memory", "nvidia.com/gpu"],
    },
    "BM.GPU.L40S.4": {
        "name": "bm.gpu.l40s.4",
        "instance_type": "BM.GPU.L40S.4",
        "covered_resources": ["cpu", "memory", "nvidia.com/gpu"],
    },
    "BM.GPU.H100.8": {
        "name": "bm.gpu.h100.8",
        "instance_type": "BM.GPU.H100.8",
        "covered_resources": ["cpu", "memory", "nvidia.com/gpu"],
    },
    "BM.GPU.A100-v2.8": {
        "name": "bm.gpu.a100-v2.8",
        "instance_type": "BM.GPU.A100-v2.8",
        "covered_resources": ["cpu", "memory", "nvidia.com/gpu"],
    },
    "BM.GPU.A10.4": {
        "name": "bm.gpu.a10.4",
        "instance_type": "BM.GPU.A10.4",
        "covered_resources": ["cpu", "memory", "nvidia.com/gpu"],
    },
    "BM.GPU4.8": {
        "name": "bm.gpu4.8",
        "instance_type": "BM.GPU4.8",
        "covered_resources": ["cpu", "memory", "nvidia.com/gpu"],
    },
    "BM.GPU3.8": {
        "name": "bm.gpu3.8",
        "instance_type": "BM.GPU3.8",
        "covered_resources": ["cpu", "memory", "nvidia.com/gpu"],
    },
    "BM.GPU2.2": {
        "name": "bm.gpu2.2",
        "instance_type": "BM.GPU2.2",
        "covered_resources": ["cpu", "memory", "nvidia.com/gpu"],
    },
    "VM.GPU2.1": {
        "name": "vm.gpu2.1",
        "instance_type": "VM.GPU2.1",
        "covered_resources": ["cpu", "memory", "nvidia.com/gpu"],
    },
    "VM.GPU.A10.1": {
        "name": "vm.gpu.a10.1",
        "instance_type": "VM.GPU.A10.1",
        "covered_resources": ["cpu", "memory", "nvidia.com/gpu"],
    },
    "VM.GPU.A10.2": {
        "name": "vm.gpu.a10.2",
        "instance_type": "VM.GPU.A10.2",
        "covered_resources": ["cpu", "memory", "nvidia.com/gpu"],
    },
}

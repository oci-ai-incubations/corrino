# For MIG Profile information, visit https://docs.nvidia.com/datacenter/tesla/mig-user-guide/
MIG_PROFILES = {
    "BM.GPU.H100.8": [
        "all-1g.10gb", # 1/8 memory, 1/7 SMs, 1/8 cache, 7 total instances
        "all-1g.20gb", # 1/4 memory, 1/7 SMs, 1/8 cache, 4 total instances
        "all-2g.20gb", # 2/8 memory, 2/7 SMs, 2/8 cache, 3 total instances
        "all-3g.40gb", # 4/8 memory, 3/7 SMs, 4/8 cache, 2 total instances
        "all-4g.40gb", # 4/8 memory, 4/7 SMs, 4/8 cache, 1 total instance
        "all-7g.80gb", # 8/8 memory, 7/7 SMs, 8/8 cache, 1 total instance (full GPU)
        "all-balanced", # 2 1g.10gb, 1 2g.20gb, 1 3g.40gb
        "all-disabled", # turn MIG off for node
    ],
}

MIG_RESOURCE_REQUESTS = {
    "BM.GPU.H100.8": [
        "1g.10gb", # Use 1g.10gb resource
        "1g.20gb", # Use 1g.20gb resource
        "2g.20gb", # Use 2g.20gb resource
        "3g.40gb", # use 3g.40gb resource
        "4g.40gb", # use 4g.40gb resource
        "7g.80gb", # use 7g.80gb resource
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
        "all-balanced": [
            "nvidia.com/mig-1g.10gb",
            "nvidia.com/mig-2g.20gb",
            "nvidia.com/mig-3g.40gb"
        ],
        "all-disabled": "nvidia.com/gpu",
    }
}

MIG_MAX_PODS_PER_NODE = 90
MIG_CONFIG_LABEL = 'nvidia.com/mig.config'
MIG_CONFIG_STATE_LABEL = 'nvidia.com/mig.config.state'
MIG_UPDATE_PENDING = "pending"
MIG_UPDATE_SUCCESS = "success"
MIG_UPDATE_FAILED = "failed"

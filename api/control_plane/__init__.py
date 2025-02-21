# For MIG Profile information, visit https://docs.nvidia.com/datacenter/tesla/mig-user-guide/
MIG_PROFILES = {
    "BM.GPU.H100.8": [
        "1g.10gb", # 1/8 memory, 1/7 SMs, 1/8 cache, 7 total instances
        "1g.20gb", # 1/4 memory, 1/7 SMs, 1/8 cache, 4 total instances
        "2g.20gb", # 2/8 memory, 2/7 SMs, 2/8 cache, 3 total instances
        "3g.40gb", # 4/8 memory, 3/7 SMs, 4/8 cache, 2 total instances
        "4g.40gb", # 4/8 memory, 4/7 SMs, 4/8 cache, 1 total instance
        "7g.80gb", # 8/8 memory, 7/7 SMs, 8/8 cache, 1 total instance (full GPU)
    ],
}
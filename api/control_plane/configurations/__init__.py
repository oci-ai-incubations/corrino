# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
from .a100_b4_node_details import A100B4RdmaNodeDetails
from .a100_gpu4_node_details import A100Gpu4RdmaNodeDetails
from .a100_v2_node_details import A100V2RdmaNodeDetails
from .b200_node_details import B200RdmaNodeDetails
from .h100_node_details import H100RdmaNodeDetails
from .h200_node_details import H200RdmaNodeDetails
from .mi300x_node_details import MI300xRdmaNodeDetails

RDMA_SHAPES = {
    "BM.GPU.H100.8": H100RdmaNodeDetails,
    "BM.GPU.H200.8": H200RdmaNodeDetails,
    "BM.GPU.B4.8": A100B4RdmaNodeDetails,
    "BM.GPU.B200.8": B200RdmaNodeDetails,
    "BM.GPU4.8": A100Gpu4RdmaNodeDetails,
    "BM.GPU.MI300X.8": MI300xRdmaNodeDetails,
    "BM.GPU.A100-v2.8": A100V2RdmaNodeDetails,
}

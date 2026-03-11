from .h100_node_details import H100RdmaNodeDetails
from .h200_node_details import H200RdmaNodeDetails
from .a100_b4_node_details import A100B4RdmaNodeDetails
from .b200_node_details import B200RdmaNodeDetails
from .a100_gpu4_node_details import A100Gpu4RdmaNodeDetails
from .mi300x_node_details import MI300xRdmaNodeDetails
from .a100_v2_node_details import A100V2RdmaNodeDetails

RDMA_SHAPES = {
    "BM.GPU.H100.8": H100RdmaNodeDetails,
    "BM.GPU.H200.8": H200RdmaNodeDetails,
    "BM.GPU.B4.8": A100B4RdmaNodeDetails,
    "BM.GPU.B200.8": B200RdmaNodeDetails,
    "BM.GPU4.8": A100Gpu4RdmaNodeDetails,
    "BM.GPU.MI300X.8": MI300xRdmaNodeDetails,
    "BM.GPU.A100-v2.8": A100V2RdmaNodeDetails,
}

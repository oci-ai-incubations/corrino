from .h100_node_details import H100RdmaNodeDetails
from .h200_node_details import H200RdmaNodeDetails

RDMA_SHAPES = {
    "BM.GPU.H100.8": H100RdmaNodeDetails,
    "BM.GPU.H200.8": H200RdmaNodeDetails,
}

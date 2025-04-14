from abc import ABC, abstractmethod
from typing import Dict, List

class AbstractRdmaNodeDetails(ABC):
    """ Abstract node details. """
    @classmethod
    @abstractmethod
    def get_rdma_environment(cls) -> List[Dict[str, str]]:
        pass

    @classmethod
    @abstractmethod
    def get_shape(cls) -> str:
        pass

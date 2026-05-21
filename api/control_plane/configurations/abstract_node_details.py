from abc import ABC, abstractmethod


class AbstractRdmaNodeDetails(ABC):
    """Abstract node details."""

    @classmethod
    @abstractmethod
    def get_rdma_environment(cls) -> list[dict[str, str]]:
        pass

    @classmethod
    @abstractmethod
    def get_shape(cls) -> str:
        pass

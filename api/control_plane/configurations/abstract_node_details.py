# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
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

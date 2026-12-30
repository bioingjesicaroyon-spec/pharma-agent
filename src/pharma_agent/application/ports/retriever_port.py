from abc import ABC, abstractmethod
from typing import List

from pharma_agent.domain.models import DocumentChunk


class RetrieverPort(ABC):
    @abstractmethod
    def buscar_hibrido(self, query: str, k: int = 4) -> List[DocumentChunk]:
        raise NotImplementedError

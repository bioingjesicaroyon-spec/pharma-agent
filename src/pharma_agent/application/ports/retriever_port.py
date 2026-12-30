from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Sequence

from pharma_agent.domain.models import DocumentChunk


class RetrieverPort(ABC):
    """Puerto de salida para recuperación documental (RAG / híbrido)."""

    @abstractmethod
    def retrieve(self, query: str, k: int | None = None) -> Sequence[DocumentChunk]:
        """Recupera fragmentos relevantes para una consulta."""
        raise NotImplementedError

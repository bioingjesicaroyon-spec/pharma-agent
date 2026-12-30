from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class DrugRepositoryPort(ABC):
    """Puerto de salida para persistencia y consulta de medicamentos."""

    @abstractmethod
    def get_by_name(self, name: str) -> Any:
        """Busca un medicamento por nombre."""
        raise NotImplementedError

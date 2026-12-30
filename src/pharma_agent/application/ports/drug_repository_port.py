from abc import ABC, abstractmethod
from typing import List, Optional

from pharma_agent.domain.models import DrugRecord


class DrugRepositoryPort(ABC):
    @abstractmethod
    def buscar_por_nombre(self, nombre: str) -> List[DrugRecord]:
        raise NotImplementedError

    @abstractmethod
    def buscar_por_analisis(self, nro_analisis: str) -> Optional[DrugRecord]:
        raise NotImplementedError

    @abstractmethod
    def buscar_por_vencimiento(self, fecha_o_mes: str) -> List[DrugRecord]:
        raise NotImplementedError

    @abstractmethod
    def buscar_por_deposito(self, droga: str, deposito: Optional[str] = None) -> List[DrugRecord]:
        raise NotImplementedError

    @abstractmethod
    def registrar_nota_auditoria(self, nro_analisis: str, nota: str, usuario: str = "qa_hitl") -> bool:
        raise NotImplementedError

from dataclasses import dataclass
from typing import Optional

@dataclass(frozen=True)
class DrugRecord:
    droga: str
    deposito: str
    solicitud_analisis: str
    estado_solicitud: str
    vencimiento: str
    stock: str
    proveedor: str
    lote: Optional[str] = None

    def esta_apta(self) -> bool:
        txt = self.estado_solicitud.upper()
        return any(k in txt for k in ("APROB", "APTO", "LIBERAD"))

@dataclass(frozen=True)
class DocumentChunk:
    contenido: str
    documento: str
    pagina: int
    score: float = 0.0

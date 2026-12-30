from dataclasses import dataclass
from typing import Optional

@dataclass(frozen=True)
class DrugRecord:
    nombre_droga: str
    numero_analisis: str
    vencimiento: str
    estado_aprobacion: str
    deposito: str = "N/D"
    stock: str = "N/D"
    proveedor: str = "N/D"
    observaciones: Optional[str] = None

    def esta_aprobada(self) -> bool:
        """Indica si el lote figura en estado APROBADO o similar."""
        txt = self.estado_aprobacion.upper()
        return any(k in txt for k in ("APROB", "APTO", "LIBERAD"))

    def esta_apta(self) -> bool:
        """Indica si la droga figura en estado APTO (retrocompatibilidad)."""
        return self.esta_aprobada()

@dataclass(frozen=True)
class DocumentChunk:
    contenido: str
    documento: str
    pagina: int
    score: float = 0.0

from typing import Optional
from pharma_agent.config import get_repository, get_retriever

try:
    from mcp.server.fastmcp import FastMCP
except ImportError:
    FastMCP = None

def build_mcp_server():
    if FastMCP is None:
        raise RuntimeError("Instalá 'mcp' para ejecutar el servidor MCP.")
    mcp = FastMCP("pharma-qa-mcp")
    repo = get_repository()
    retriever = get_retriever()

    @mcp.tool()
    def consultar_droga_en_deposito(droga: str, deposito: Optional[str] = None) -> list[dict]:
        return [r.__dict__ for r in repo.consultar_droga_en_deposito(droga, deposito)]

    @mcp.tool()
    def buscar_anexo1(query: str, k: int = 4) -> list[dict]:
        return [c.__dict__ for c in retriever.buscar_hibrido(query, k=k)]

    @mcp.tool()
    def registrar_nota_auditoria(solicitud_analisis: str, nota: str, confirmado_por_humano: bool = False) -> dict:
        if not confirmado_por_humano:
            return {"guardado": False, "requiere_confirmacion_humana": True}
        return {"guardado": repo.registrar_nota_auditoria(solicitud_analisis, nota), "solicitud_analisis": solicitud_analisis}

    return mcp

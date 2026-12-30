from typing import Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from pharma_agent.config import get_agent, get_repository

app = FastAPI(title="Pharma TFI Agent API", version="0.1.0")

class ChatRequest(BaseModel):
    pregunta: str = Field(..., min_length=1)
    thread_id: str = "default"
    confirmar_escritura: bool = False
    solicitud_nota: Optional[str] = None
    nota_auditoria: Optional[str] = None
    usuario_qa: str = "QA"

class ConfirmarNotaRequest(BaseModel):
    solicitud_analisis: str = Field(..., min_length=1)
    nota: str = Field(..., min_length=1)
    usuario_qa: str = "QA"
    confirmar: bool

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/chat")
def chat(req: ChatRequest):
    try:
        agente = get_agent()
        estado = agente.invoke(
            {
                "pregunta": req.pregunta,
                "confirmar_escritura": req.confirmar_escritura,
                "solicitud_nota": req.solicitud_nota,
                "nota_auditoria": req.nota_auditoria,
                "usuario_qa": req.usuario_qa,
                "traza": [],
            },
            config={"configurable": {"thread_id": req.thread_id}},
        )
        return {
            "intent": estado.get("intent"),
            "respuesta": estado.get("respuesta"),
            "pendiente_confirmacion": bool(estado.get("pendiente_confirmacion", False)),
            "latencia_s": estado.get("latencia_s"),
            "tokens_estimados": estado.get("tokens_estimados"),
            "costo_usd_estimado": estado.get("costo_usd_estimado"),
            "traza": estado.get("traza", []),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/auditoria/confirmar")
def confirmar_nota(req: ConfirmarNotaRequest):
    if not req.confirmar:
        return {"guardado": False, "motivo": "Cancelado por confirmación humana."}
    ok = get_repository().registrar_nota_auditoria(req.solicitud_analisis, req.nota, req.usuario_qa)
    return {"guardado": ok, "solicitud_analisis": req.solicitud_analisis}

import time
from typing import TypedDict, List, Literal, Optional
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from pharma_agent.application.ports.retriever_port import RetrieverPort
from pharma_agent.application.ports.repository_port import DrugRepositoryPort
from pharma_agent.application.security import detectar_prompt_injection, enmascarar_pii

class ConsultaInventarioInput(BaseModel):
    droga: str = Field(default="", description="Nombre o parte del nombre de la droga")
    deposito: Optional[str] = Field(default=None, description="Depósito, almacén o código de ubicación")
    solicitud_analisis: Optional[str] = Field(default=None, description="Número de SA / solicitud de análisis")
    vencimiento: Optional[str] = Field(default=None, description="Año o fecha de vencimiento")

class AgentState(TypedDict):
    pregunta: str
    intent: str
    respuesta: str
    pendiente_confirmacion: bool
    confirmar_escritura: bool
    solicitud_nota: Optional[str]
    nota_auditoria: Optional[str]
    usuario_qa: str
    latencia_s: float
    tokens_estimados: int
    costo_usd_estimado: float
    traza: List[str]

def crear_grafo(retriever: RetrieverPort, repo: DrugRepositoryPort):
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

    def _registrar_uso(state: AgentState, texto_in: str, texto_out: str, t0: float):
        tokens = max(1, (len(texto_in) + len(texto_out)) // 4)
        # Estimación orientativa para gpt-4o-mini (ajustar según tarifa vigente en README)
        costo = round(tokens * 0.0000003, 6)
        return {
            "latencia_s": round(time.perf_counter() - t0, 3),
            "tokens_estimados": state.get("tokens_estimados", 0) + tokens,
            "costo_usd_estimado": round(state.get("costo_usd_estimado", 0.0) + costo, 6),
        }

    def nodo_seguridad(state: AgentState):
        raw = state["pregunta"]
        if detectar_prompt_injection(raw):
            return {
                "intent": "bloqueado",
                "respuesta": "Solicitud bloqueada por política de seguridad (prompt injection).",
                "pendiente_confirmacion": False,
                "traza": state.get("traza", []) + ["seguridad: BLOQUEADO"],
            }
        limpia = enmascarar_pii(raw)
        return {
            "pregunta": limpia,
            "traza": state.get("traza", []) + ["seguridad: OK (PII enmascarado)"],
        }

    def nodo_clasificador(state: AgentState):
        if state.get("intent") == "bloqueado":
            return state
        q = state["pregunta"].lower()
        if any(k in q for k in ("registrar nota", "guardar nota", "nota de auditoría", "nota de auditoria")):
            intent = "escribir_nota"
        elif any(k in q for k in ("droga", "depósito", "deposito", "stock", "vencimiento", "solicitud", "proveedor", "lote", "sa ")):
            intent = "consultar_relevamiento"
        else:
            intent = "consultar_anexo1"
        return {"intent": intent, "traza": state.get("traza", []) + [f"clasificador: {intent}"]}

    def nodo_rag_anexo1(state: AgentState):
        t0 = time.perf_counter()
        chunks = retriever.buscar_hibrido(state["pregunta"], k=4)
        contexto = "\n\n".join(
            [f"[{c.documento} | Pág. {c.pagina} | score={c.score}]\n{c.contenido}" for c in chunks]
        )
        msgs = [
            SystemMessage(content=(
                "Respondé únicamente con el contexto del Anexo 1. Citá documento y página en cada afirmación. "
                "Si no figura en el contexto, respondé exactamente: 'No cuento con esa información en el Anexo 1'."
            )),
            HumanMessage(content=f"Contexto:\n{contexto}\n\nPregunta: {state['pregunta']}"),
        ]
        res = llm.invoke(msgs)
        uso = _registrar_uso(state, state["pregunta"] + contexto, res.content, t0)
        return {
            **uso,
            "respuesta": res.content,
            "pendiente_confirmacion": False,
            "traza": state.get("traza", []) + [f"rag_anexo1: {len(chunks)} chunks"],
        }

    def nodo_tool_relevamiento(state: AgentState):
        t0 = time.perf_counter()
        extractor = llm.with_structured_output(ConsultaInventarioInput)
        params = extractor.invoke(state["pregunta"])

        if params.solicitud_analisis:
            reg = repo.consultar_por_solicitud(params.solicitud_analisis)
            registros = [reg] if reg else []
        elif params.vencimiento:
            registros = repo.consultar_vencimientos(params.vencimiento, params.deposito)
        else:
            registros = repo.consultar_droga_en_deposito(params.droga or state["pregunta"], params.deposito)

        if not registros:
            txt = "No se encontraron registros en el relevamiento de drogas para esa consulta."
        else:
            lineas = [
                f"- {r.droga} | Depósito: {r.deposito} | SA: {r.solicitud_analisis} | "
                f"Estado SA: {r.estado_solicitud} | Vto: {r.vencimiento} | Stock: {r.stock} | Proveedor: {r.proveedor}"
                for r in registros
            ]
            txt = "Resultados del relevamiento:\n" + "\n".join(lineas)

        uso = _registrar_uso(state, state["pregunta"], txt, t0)
        return {
            **uso,
            "respuesta": txt,
            "pendiente_confirmacion": False,
            "traza": state.get("traza", []) + [f"tool_relevamiento: {len(registros)} registros"],
        }

    def nodo_hitl_solicitar(state: AgentState):
        return {
            "pendiente_confirmacion": True,
            "respuesta": "Escritura detenida: se requiere confirmación humana explícita para registrar la nota en SQLite.",
            "traza": state.get("traza", []) + ["hitl: esperando_confirmacion"],
        }

    def nodo_hitl_ejecutar(state: AgentState):
        sa = (state.get("solicitud_nota") or "").strip()
        nota = (state.get("nota_auditoria") or "").strip()
        if not sa or not nota:
            return {
                "pendiente_confirmacion": False,
                "respuesta": "Falta solicitud_nota o nota_auditoria para registrar.",
                "traza": state.get("traza", []) + ["hitl: datos_incompletos"],
            }
        ok = repo.registrar_nota_auditoria(sa, nota, state.get("usuario_qa", "QA"))
        return {
            "pendiente_confirmacion": False,
            "respuesta": f"Nota registrada en SQLite para SA {sa}." if ok else "Error al registrar nota.",
            "traza": state.get("traza", []) + [f"hitl: guardado={ok}"],
        }

    def ruta_seguridad(state: AgentState) -> Literal["end", "clasificador"]:
        return "end" if state.get("intent") == "bloqueado" else "clasificador"

    def ruta_intent(state: AgentState) -> Literal["rag", "relevamiento", "hitl_espera", "hitl_ejecuta"]:
        intent = state["intent"]
        if intent == "consultar_relevamiento":
            return "relevamiento"
        if intent == "escribir_nota":
            return "hitl_ejecuta" if state.get("confirmar_escritura") else "hitl_espera"
        return "rag"

    g = StateGraph(AgentState)
    g.add_node("seguridad", nodo_seguridad)
    g.add_node("clasificador", nodo_clasificador)
    g.add_node("rag", nodo_rag_anexo1)
    g.add_node("relevamiento", nodo_tool_relevamiento)
    g.add_node("hitl_espera", nodo_hitl_solicitar)
    g.add_node("hitl_ejecuta", nodo_hitl_ejecutar)

    g.set_entry_point("seguridad")
    g.add_conditional_edges("seguridad", ruta_seguridad, {"end": END, "clasificador": "clasificador"})
    g.add_conditional_edges("clasificador", ruta_intent, {
        "rag": "rag",
        "relevamiento": "relevamiento",
        "hitl_espera": "hitl_espera",
        "hitl_ejecuta": "hitl_ejecuta",
    })
    for n in ("rag", "relevamiento", "hitl_espera", "hitl_ejecuta"):
        g.add_edge(n, END)
    return g.compile(checkpointer=MemorySaver())

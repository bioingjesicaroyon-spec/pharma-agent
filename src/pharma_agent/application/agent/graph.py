import time
from typing import Literal, TypedDict

from langchain_core.messages import HumanMessage, SystemMessage

try:
    from langchain_openai import ChatOpenAI
except ImportError:  # pragma: no cover
    ChatOpenAI = None  # type: ignore[assignment,misc]
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph
from pydantic import BaseModel, Field

from pharma_agent.application.ports import DrugRepositoryPort, RetrieverPort
from pharma_agent.application.security import detectar_prompt_injection, enmascarar_pii


class ConsultaDrogaInput(BaseModel):
    criterio: Literal["nombre", "analisis", "vencimiento", "deposito"] = Field(description="Tipo de búsqueda")
    valor: str = Field(description="Valor a buscar")

class AgentState(TypedDict):
    pregunta: str
    intent: str
    contexto: str
    respuesta: str
    pendiente_confirmacion: bool
    confirmar_escritura: bool
    nro_analisis_nota: str | None
    nota_auditoria: str | None
    solicitud_nota: str | None
    usuario_qa: str | None
    tokens_estimados: int
    costo_usd_estimado: float
    latencia_s: float
    traza: list[str]

def crear_grafo(retriever: RetrieverPort, repo: DrugRepositoryPort):
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

    def _uso(state: AgentState, texto_in: str, texto_out: str, t0: float):
        tok = max(1, (len(texto_in) + len(texto_out)) // 4)
        return {
            "tokens_estimados": state.get("tokens_estimados", 0) + tok,
            "costo_usd_estimado": round(state.get("costo_usd_estimado", 0.0) + tok * 0.0000003, 6),
            "latencia_s": round(time.perf_counter() - t0, 3),
        }

    def nodo_seguridad(state: AgentState):
        q = state["pregunta"]
        if detectar_prompt_injection(q):
            return {
                "intent": "bloqueado",
                "respuesta": "Solicitud bloqueada por política de seguridad (posible prompt injection).",
                "pendiente_confirmacion": False,
                "traza": state.get("traza", []) + ["seguridad: BLOQUEADO"],
            }
        return {
            "pregunta": enmascarar_pii(q),
            "traza": state.get("traza", []) + ["seguridad: OK (PII enmascarado)"],
        }

    def nodo_clasificador(state: AgentState):
        if state.get("intent") == "bloqueado":
            return state
        q = state["pregunta"].lower()
        if any(w in q for w in ("registrar nota", "agregar nota", "anotar")):
            intent = "escribir_nota"
        elif any(w in q for w in ("droga", "analisis", "análisis", "vencimiento", "aprobada", "aprobado", "stock", "depósito", "deposito", "proveedor")):
            intent = "consultar_droga"
        else:
            intent = "consultar_anexo1"
        return {"intent": intent, "traza": state.get("traza", []) + [f"clasificador: {intent}"]}

    def nodo_rag_anexo1(state: AgentState):
        t0 = time.perf_counter()
        chunks = retriever.buscar_hibrido(state["pregunta"], k=4)
        contexto = "\n\n".join([f"[{c.documento} | Pág. {c.pagina} | score={c.score}]\n{c.contenido}" for c in chunks])
        res = llm.invoke([
            SystemMessage(content=(
                "Respondé únicamente con el contexto del Anexo 1. Citá documento y página. "
                "Si no está en el contexto, respondé: 'No cuento con esa información en el Anexo 1'."
            )),
            HumanMessage(content=f"Contexto:\n{contexto}\n\nPregunta: {state['pregunta']}"),
        ])
        return {
            **_uso(state, state["pregunta"] + contexto, res.content, t0),
            "contexto": contexto,
            "respuesta": res.content,
            "pendiente_confirmacion": False,
            "traza": state.get("traza", []) + [f"rag_anexo1: {len(chunks)} chunks"],
        }

    def nodo_herramienta_droga(state: AgentState):
        t0 = time.perf_counter()
        extractor = llm.with_structured_output(ConsultaDrogaInput)
        params = extractor.invoke(f"Extraé criterio y valor: {state['pregunta']}")
        if params.criterio == "analisis":
            reg = repo.buscar_por_analisis(params.valor)
            registros = [reg] if reg else []
        elif params.criterio == "vencimiento":
            registros = repo.buscar_por_vencimiento(params.valor)
        elif params.criterio == "deposito":
            registros = repo.buscar_por_deposito(droga="", deposito=params.valor)
        else:
            registros = repo.buscar_por_nombre(params.valor)

        if not registros:
            txt = f"No se encontraron drogas para {params.criterio}='{params.valor}'."
        else:
            lineas = [
                f"- {r.nombre_droga} | SA: {r.numero_analisis} | Estado: {r.estado_aprobacion} | "
                f"Vto: {r.vencimiento} | Stock: {r.stock} | Depósito/Acta: {r.deposito} | Proveedor: {r.proveedor}"
                for r in registros
            ]
            txt = "Resultados del relevamiento de drogas:\n" + "\n".join(lineas)

        return {
            **_uso(state, state["pregunta"], txt, t0),
            "respuesta": txt,
            "pendiente_confirmacion": False,
            "traza": state.get("traza", []) + [f"tool_droga({params.criterio}={params.valor}): {len(registros)}"],
        }

    def nodo_solicitar_confirmacion(state: AgentState):
        return {
            "pendiente_confirmacion": True,
            "respuesta": "Acción de escritura detectada. Confirmá con confirmar_escritura=True para guardar la nota en SQLite.",
            "traza": state.get("traza", []) + ["hitl: esperando_confirmacion"],
        }

    def nodo_ejecutar_escritura(state: AgentState):
        nro = (state.get("nro_analisis_nota") or state.get("solicitud_nota") or "").strip()
        nota = (state.get("nota_auditoria") or "").strip()
        usuario = (state.get("usuario_qa") or "qa_hitl").strip()
        if not nro or not nota:
            return {"pendiente_confirmacion": False, "respuesta": "Falta nro_analisis_nota o nota_auditoria.", "traza": state.get("traza", []) + ["hitl: incompleto"]}
        ok = repo.registrar_nota_auditoria(nro, nota, usuario=usuario)
        return {"pendiente_confirmacion": False, "respuesta": f"Nota registrada en SQLite para SA {nro}." if ok else "Error al guardar.", "traza": state.get("traza", []) + [f"hitl: guardado={ok}"]}

    grafo = StateGraph(AgentState)
    grafo.add_node("seguridad", nodo_seguridad)
    grafo.add_node("clasificador", nodo_clasificador)
    grafo.add_node("rag_anexo1", nodo_rag_anexo1)
    grafo.add_node("tool_droga", nodo_herramienta_droga)
    grafo.add_node("hitl_espera", nodo_solicitar_confirmacion)
    grafo.add_node("hitl_ejecuta", nodo_ejecutar_escritura)

    grafo.set_entry_point("seguridad")
    grafo.add_conditional_edges("seguridad", lambda s: END if s.get("intent") == "bloqueado" else "clasificador")
    grafo.add_conditional_edges("clasificador", lambda s: "tool_droga" if s["intent"] == "consultar_droga" else ("hitl_ejecuta" if s["intent"] == "escribir_nota" and s.get("confirmar_escritura") else ("hitl_espera" if s["intent"] == "escribir_nota" else "rag_anexo1")))
    for n in ("rag_anexo1", "tool_droga", "hitl_espera", "hitl_ejecuta"):
        grafo.add_edge(n, END)
    return grafo.compile(checkpointer=MemorySaver())

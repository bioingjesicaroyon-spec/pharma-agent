# Pharma QA Agent (ANMAT Anexo 1 + Relevamiento de Drogas)

## 1. Problema y alcance
Asistente para personal de Control de Calidad y Garantía de Calidad que responde sobre Anexo 1 y consulta el relevamiento de drogas (solicitud de análisis, estado, vencimiento, stock, depósito/acta y proveedor).
- Casos de uso: (1) consulta normativa con cita; (2) verificación de droga/SA/vencimiento/stock/proveedor; (3) registro de nota de auditoría con HITL.
- Fuera de alcance: liberación oficial de lotes, firma del DT y normativa no cargada en `data/documentos/`.

## 2. Arquitectura hexagonal
El dominio (`domain/`) no importa frameworks externos.

| Puerto | Adaptador | Responsabilidad |
| :--- | :--- | :--- |
| `RetrieverPort` | `FaissBm25Retriever` | Búsqueda híbrida FAISS + BM25 con RRF |
| `DrugRepositoryPort` | `SQLiteDrugRepository` | Consultas y notas de auditoría en SQLite |
| Entrada HTTP / MCP | `FastAPI` / `mcp_server.py` | Exposición de chat, HITL y herramientas |

- ADR principal: `docs/decisiones/0001-arquitectura-hexagonal-rag-hibrido.md`.

## 3. RAG y evidencia
- Parámetros: `chunk_size=800`, `chunk_overlap=150`, `k=4`.
- Comparativa densa vs. híbrida: Consulta `"REEMPLAZAR_POR_TU_CONSULTA"`: Densa recuperó `[doc_dense.pdf | Pág. X]` vs. Híbrida (RRF) recuperó `[doc_hybrid.pdf | Pág. Y]` (mejor coincidencia exacta/contextual).
- Ejemplo de respuesta con cita: `[documento.pdf | Pág. Y]` — RESUMEN_BREVE_DE_LA_RESPUESTA_REAL.
- Fuera de corpus: responde `"No cuento con esa información en el Anexo 1"`.

## 4. Herramientas, grafo y HITL
- Tools (MCP y grafo): consultar por nombre, consultar por análisis, buscar en Anexo 1 y registrar nota de auditoría (con confirmación humana).
- Grafo: `seguridad -> clasificador -> (rag_anexo1 | tool_droga | hitl_espera | hitl_ejecuta)` con `MemorySaver`.

## 5. Calidad, trazas y seguridad
- Tests sin API key: `PYTHONPATH=src pytest tests/unit tests/integration -v`
- Golden set (10 casos): `PYTHONPATH=src python tests/eval/run_eval.py`
- Seguridad: bloqueo de prompt injection + enmascarado de PII (`[EMAIL_OCULTO]`, `[TELEFONO_OCULTO]`, `[CUIL_OCULTO]`).
- Docker: `cp .env.example .env && docker compose up --build`

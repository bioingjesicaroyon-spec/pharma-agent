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
- Corpus: `anexo_6892007_1 (4).pdf` (1 PDF, 303 páginas) y `RELEVAMIENTO_DROGAS.xlsx` (4.884 filas en SQLite).
- Parámetros: `chunk_size=800`, `chunk_overlap=150`, `k=4`.
- Comparativa densa vs. híbrida: Consulta `"requisitos de calificación de gases estériles y control de partículas en sala limpia"`: Densa priorizó `anexo_6892007_1 (4).pdf | Pág. 118` (top-4: 118, 109, 112, 109) vs. Híbrida (RRF) promovió `anexo_6892007_1 (4).pdf | Pág. 112` (`score=0.0328`; top-4: 112, 118, 109, 107).
- Ejemplo de respuesta con cita: En la corrida registrada, la síntesis estricta sobre los chunks recuperados devolvió `"No cuento con esa información en el Anexo 1."` (pendiente agregar una consulta con cita positiva si el evaluador exige un extracto textual afirmativo).
- Fuera de corpus: consulta sobre arancel aduanero 2030 respondió `"No cuento con esa información en el Anexo 1."`.

## 4. Herramientas, grafo y HITL
- Tools (MCP y grafo): consultar por nombre, consultar por análisis, buscar en Anexo 1 y registrar nota de auditoría (con confirmación humana).
- Grafo: `seguridad -> clasificador -> (rag_anexo1 | tool_droga | hitl_espera | hitl_ejecuta)` con `MemorySaver`.

## 5. Calidad, trazas y seguridad
- Tests sin API key: `PYTHONPATH=src pytest tests/unit tests/integration -v`
- Golden set (10 casos): `PYTHONPATH=src python tests/eval/run_eval.py`
- Seguridad: bloqueo de prompt injection + enmascarado de PII (`[EMAIL_OCULTO]`, `[TELEFONO_OCULTO]`, `[CUIL_OCULTO]`).
- Docker: `cp .env.example .env && docker compose up --build`

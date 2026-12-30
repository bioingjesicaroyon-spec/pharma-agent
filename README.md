# Pharma QA Agent (ANMAT Anexo 1 + Relevamiento de Drogas)

## 1. Problema y alcance
**Enunciado:** Un asistente para personal de Control de Calidad y Garantía de Calidad que responde sobre Anexo 1 y consulta el relevamiento de drogas (solicitud de análisis, estado, vencimiento, stock, depósito/acta y proveedor)[cite: 10, 11, 16].
- Casos de uso: (1) consulta normativa con cita; (2) verificación de droga/SA/vencimiento/stock/proveedor; (3) registro de nota de auditoría con HITL.
- Fuera de alcance: liberación oficial de lotes, firma del DT y normativa no cargada en `data/documentos/`[cite: 11, 15, 16].

## 2. Arquitectura hexagonal
El dominio (`domain/`) no importa frameworks externos[cite: 13, 14].

| Puerto | Adaptador | Responsabilidad |
| :--- | :--- | :--- |
| `RetrieverPort` | `FaissBm25Retriever` | Búsqueda híbrida FAISS + BM25 con RRF |
| `DrugRepositoryPort` | `SQLiteDrugRepository` | Consultas y notas de auditoría en SQLite |
| Entrada HTTP / MCP | `FastAPI` / `mcp_server.py` | Exposición de chat, HITL y herramientas |

- ADR principal: `docs/decisiones/0001-arquitectura-hexagonal-rag-hibrido.md`[cite: 15, 16].

## 3. RAG y evidencia
- Parámetros: `chunk_size=800`, `chunk_overlap=150`, `k=4` (preserva tablas y códigos GMP)[cite: 16].
- Comparativa densa vs. híbrida: documentá un caso con sigla/norma (ej. `ISO 14644-1` o `SA 185/26`) mostrando el ranking de BM25+RRF frente a FAISS solo[cite: 15, 16].
- Fuera de corpus: responde `"No cuento con esa información en el Anexo 1"`[cite: 15, 16].

## 4. Herramientas, grafo y HITL
- Tools (MCP y grafo): `consultar_droga_por_nombre`, `consultar_droga_por_analisis`, `buscar_anexo1`, `registrar_nota_auditoria` (con confirmación humana)[cite: 11, 15, 16].
- Grafo: `seguridad -> clasificador -> (rag_anexo1 | tool_droga | hitl_espera | hitl_ejecuta)` con `MemorySaver`[cite: 11, 16].

## 5. Calidad, trazas y seguridad
- Tests sin API key: `PYTHONPATH=src pytest tests/unit tests/integration -v`[cite: 13, 15, 16].
- Golden set (10 casos): ejecutá `PYTHONPATH=src python tests/eval/run_eval.py` y pegá métricas de recuperación/respuesta[cite: 15, 16].
- Seguridad: bloqueo de prompt injection + enmascarado de PII (`[EMAIL_OCULTO]`, `[TELEFONO_OCULTO]`, `[CUIL_OCULTO]`)[cite: 15, 16].
- Trazas y costos: registrá `latencia_s`, `tokens_estimados` y `costo_usd_estimado` por consulta, más una mejora concreta[cite: 11, 15, 16].
- Docker: `cp .env.example .env && docker compose up --build`[cite: 15, 16].

# Pharma QA Agent (ANMAT Anexo 1 + Relevamiento de Drogas)

## 1. Problema y alcance
Asistente para personal de Control de Calidad y Garantía de Calidad farmacéutica que responde sobre la norma Anexo 1 y consulta el relevamiento de drogas por depósito (solicitud de análisis, estado, vencimiento, stock y proveedor)[cite: 10, 11].
- Fuera de alcance: liberación oficial de lotes sin firma del Director Técnico y normativa no cargada en `data/documentos/`.

## 2. Arquitectura
Dominio puro en `src/pharma_agent/domain/`, puertos en `application/ports/`, composition root en `config.py`, adaptadores en `adapters/`.

## 3. RAG
Chunking `800/150`, `k=4`, búsqueda híbrida FAISS + BM25 con RRF y cita de documento/página.

## 4. Herramientas y agente
LangGraph con `MemorySaver`, ruteo condicional, confirmación humana (HITL) antes de escribir en `notas_auditoria` y servidor MCP en `mcp_server.py`.

## 5. Calidad, trazas y seguridad
- Tests sin API key: `PYTHONPATH=src pytest tests/unit tests/integration -v`
- Evaluación: `PYTHONPATH=src python tests/eval/run_eval.py`
- Docker: `cp .env.example .env && docker compose up --build`

# ADR-0001: Arquitectura Hexagonal y RAG Híbrido
- Decisión: separar dominio puro, puertos y adaptadores; usar FAISS + BM25 con RRF para códigos GMP y SQLite para relevamiento de drogas.
- Alternativa descartada: RAG puramente vectorial (pierde coincidencia exacta de SA/códigos) y SQL directo dentro de LangGraph.

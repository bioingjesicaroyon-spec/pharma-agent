import os
from functools import lru_cache

from pharma_agent.adapters.outbound.faiss_bm25_retriever import FaissBm25Retriever
from pharma_agent.adapters.outbound.sqlite_repository import SQLiteDrugRepository
from pharma_agent.application.agent.graph import crear_grafo

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DOCS_DIR = os.getenv("DOCS_DIR", os.path.join(BASE_DIR, "data/documentos"))
DB_PATH = os.getenv("DB_PATH", os.path.join(BASE_DIR, "data/datos.db"))

@lru_cache(maxsize=1)
def get_repository() -> SQLiteDrugRepository:
    return SQLiteDrugRepository(DB_PATH)

@lru_cache(maxsize=1)
def get_retriever() -> FaissBm25Retriever:
    return FaissBm25Retriever(DOCS_DIR)

@lru_cache(maxsize=1)
def get_agent():
    return crear_grafo(get_retriever(), get_repository())

import glob
import os

import glob
import os

try:
    from langchain_community.document_loaders import PyPDFLoader
    from langchain_community.retrievers import BM25Retriever
    from langchain_community.vectorstores import FAISS
    from langchain_openai import OpenAIEmbeddings
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:  # pragma: no cover
    PyPDFLoader = None
    BM25Retriever = None
    FAISS = None
    OpenAIEmbeddings = None
    RecursiveCharacterTextSplitter = None

from pharma_agent.application.ports.retriever_port import RetrieverPort

from pharma_agent.domain.models import DocumentChunk
from pharma_agent.application.ports.retriever_port import RetrieverPort

from pharma_agent.domain.models import DocumentChunk


class FaissBm25Retriever(RetrieverPort):
    def __init__(self, docs_dir: str, chunk_size: int = 800, chunk_overlap: int = 150, k: int = 4):
        self.docs_dir = docs_dir
        self.k = k
        pdf_files = sorted(glob.glob(os.path.join(docs_dir, "*.pdf")))
        docs = []
        for path in pdf_files:
            loader = PyPDFLoader(path)
            for d in loader.load():
                d.metadata["source_name"] = os.path.basename(path)
                docs.append(d)

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", " "],
        )
        self.chunks = splitter.split_documents(docs)
        embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
        self.vs = FAISS.from_documents(self.chunks, embeddings)
        self.dense = self.vs.as_retriever(search_kwargs={"k": k})
        self.bm25 = BM25Retriever.from_documents(self.chunks)
        self.bm25.k = k

    def buscar_dense_solo(self, query: str, k: int = 4) -> list[DocumentChunk]:
        docs = self.vs.similarity_search(query, k=k)
        return [
            DocumentChunk(
                contenido=d.page_content,
                documento=d.metadata.get("source_name", "anexo1.pdf"),
                pagina=int(d.metadata.get("page", 0)) + 1,
                score=1.0,
            )
            for d in docs
        ]

    def buscar_hibrido(self, query: str, k: int = 4) -> list[DocumentChunk]:
        dense_docs = self.dense.invoke(query)
        bm25_docs = self.bm25.invoke(query)
        scores, doc_map = {}, {}
        for rank, d in enumerate(dense_docs):
            key = (d.metadata.get("source_name"), d.metadata.get("page"), d.page_content[:120])
            doc_map[key] = d
            scores[key] = scores.get(key, 0.0) + 1.0 / (rank + 60)
        for rank, d in enumerate(bm25_docs):
            key = (d.metadata.get("source_name"), d.metadata.get("page"), d.page_content[:120])
            doc_map[key] = d
            scores[key] = scores.get(key, 0.0) + 1.0 / (rank + 60)
        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:k]
        return [
            DocumentChunk(
                contenido=doc_map[key].page_content,
                documento=doc_map[key].metadata.get("source_name", "anexo1.pdf"),
                pagina=int(doc_map[key].metadata.get("page", 0)) + 1,
                score=round(score, 4),
            )
            for key, score in ranked
        ]

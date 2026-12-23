FROM python:3.11-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app/src
COPY pyproject.toml .
RUN pip install --no-cache-dir fastapi uvicorn pydantic langchain langchain-openai langchain-community langgraph faiss-cpu rank_bm25 pypdf openpyxl mcp
COPY scripts ./scripts
COPY src ./src
COPY data ./data
RUN python scripts/indexar.py || true
EXPOSE 8000
CMD ["uvicorn", "pharma_agent.adapters.inbound.api.main:app", "--host", "0.0.0.0", "--port", "8000"]

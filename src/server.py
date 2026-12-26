"""Backend FastAPI para expor o pipeline RAG do MachadoAI via HTTP.

Endpoints:
  POST /chat   - recebe pergunta + opcoes, retorna resposta da IA + fontes
  GET  /variants - lista variantes de busca disponiveis
  GET  /health   - verifica se banco e indice existem
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

# Garante que src/ esteja no path para importar rag/search/llm
SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from rag import answer, DEFAULT_VARIANT  # noqa: E402
from search import VARIANTS  # noqa: E402

app = FastAPI(title="MachadoAI RAG API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    question: str
    variant: str | None = None
    limit: int | None = 10
    summarize: bool | None = False


class SourceOut(BaseModel):
    id: str
    work: str
    chapter: int
    chapter_title: str | None = None
    position_start: int | None = None
    position_end: int | None = None
    text: str | None = None


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceOut]
    cited: list[str]
    variant_used: str


class VariantOut(BaseModel):
    code: str
    label: str


@app.get("/health")
def health() -> dict[str, Any]:
    db_path = Path("data/processed/machado.db")
    return {
        "status": "ok",
        "db_exists": db_path.exists(),
        "default_variant": DEFAULT_VARIANT,
    }


@app.get("/variants", response_model=list[VariantOut])
def list_variants() -> list[VariantOut]:
    return [
        VariantOut(code=k, label=v.get("label", k)) for k, v in VARIANTS.items()
    ]


@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(req: ChatRequest) -> ChatResponse:
    if not req.question or not req.question.strip():
        raise HTTPException(status_code=400, detail="question nao pode ser vazia")

    limit = req.limit if req.limit is not None else 5
    variant = req.variant if req.variant else DEFAULT_VARIANT

    result = answer(
        question=req.question.strip(),
        limit=limit,
        variant=variant,
        summarize=bool(req.summarize),
    )

    sources: list[SourceOut] = []
    for r in result.get("rows", []):
        sources.append(
            SourceOut(
                id=r["id"],
                work=r["work"],
                chapter=r["chapter"],
                chapter_title=r.get("chapter_title"),
                position_start=r.get("first_position"),
                position_end=r.get("last_position"),
                text=r.get("text"),
            )
        )

    return ChatResponse(
        answer=result.get("answer", ""),
        sources=sources,
        cited=result.get("cited", []),
        variant_used=variant,
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)

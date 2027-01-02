"""Backend FastAPI para expor o pipeline RAG do MachadoAI via HTTP.

Endpoints:
  POST /chat   - recebe pergunta + opcoes, retorna resposta da IA + fontes
  GET  /variants - lista variantes de busca disponiveis
  GET  /health   - verifica se banco e indice existem
"""

from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path
from typing import Any, Literal

# Garante que src/ esteja no path para importar rag/search/llm
SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from rag import CitationValidationError, answer, DEFAULT_VARIANT  # noqa: E402
from search import VARIANTS  # noqa: E402
from work_filter import WorkSelection  # noqa: E402

DB_PATH = Path("data/processed/machado.db")

app = FastAPI(title="MachadoAI RAG API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


class ChatRequest(BaseModel):
    question: str
    variant: str | None = None
    limit: int | None = 10
    summarize: bool | None = False
    mode: Literal["mono", "multi"] | None = None
    work: str | None = None
    works: list[str] | None = None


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
    return {
        "status": "ok",
        "db_exists": DB_PATH.exists(),
        "default_variant": DEFAULT_VARIANT,
    }


@app.get("/works", response_model=list[str])
def list_works() -> list[str]:
    if not DB_PATH.exists():
        raise HTTPException(status_code=503, detail="banco do corpus não encontrado")
    con = None
    try:
        con = sqlite3.connect(DB_PATH)
        rows = con.execute(
            "SELECT DISTINCT work FROM paragraphs ORDER BY work COLLATE NOCASE"
        ).fetchall()
    except sqlite3.Error as exc:
        raise HTTPException(
            status_code=503, detail="não foi possível listar as obras do corpus"
        ) from exc
    finally:
        if con is not None:
            con.close()
    return [row[0] for row in rows]


def _canonical_work(requested: str, works_by_name: dict[str, str]) -> str:
    requested_work = requested.strip()
    if not requested_work:
        raise HTTPException(status_code=400, detail="obra nao pode ser vazia")
    work = works_by_name.get(requested_work.casefold())
    if work is None:
        raise HTTPException(status_code=400, detail="obra nao encontrada no corpus")
    return work


@app.get("/variants", response_model=list[VariantOut])
def list_variants() -> list[VariantOut]:
    return [
        VariantOut(code=k, label=v.get("label", k)) for k, v in VARIANTS.items()
    ]


@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(req: ChatRequest) -> ChatResponse:
    if not req.question or not req.question.strip():
        raise HTTPException(status_code=400, detail="question nao pode ser vazia")

    limit = req.limit if req.limit is not None else 10
    variant = req.variant if req.variant else DEFAULT_VARIANT
    summarize = bool(req.summarize)

    # Lógica de modo: mono vs multi-obra
    work: WorkSelection = None
    if req.mode == 'mono':
        if req.work is None or req.works is not None:
            raise HTTPException(status_code=400, detail="obra necessaria para modo mono")
        works_by_name = {name.casefold(): name for name in list_works()}
        work = _canonical_work(req.work, works_by_name)
    elif req.mode == 'multi':
        if req.work is not None or not req.works:
            raise HTTPException(
                status_code=400, detail="selecione ao menos uma obra para modo multi"
            )
        works_by_name = {name.casefold(): name for name in list_works()}
        selected_works = [
            _canonical_work(name, works_by_name) for name in req.works
        ]
        work = list(dict.fromkeys(selected_works))
        if len(work) < 2:
            raise HTTPException(
                status_code=400, detail="selecione ao menos duas obras para modo multi"
            )
    else:
        if req.works is not None:
            raise HTTPException(
                status_code=400, detail="works requer modo multi"
            )
        if req.work is not None:
            works_by_name = {name.casefold(): name for name in list_works()}
            work = _canonical_work(req.work, works_by_name)

    try:
        result = answer(
            question=req.question.strip(),
            limit=limit,
            variant=variant,
            summarize=bool(req.summarize),
            work=work,
        )
    except CitationValidationError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    cited = result.get("cited", [])
    cited_set = set(cited)
    sources: list[SourceOut] = []
    for r in result.get("rows", []):
        if r["id"] not in cited_set:
            continue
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
        cited=cited,
        variant_used=variant,
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)

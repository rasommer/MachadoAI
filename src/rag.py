"""Pipeline de RAG: busca no corpus -> contexto com IDs -> LLM configurável -> resposta citada.

A pipeline é fixa (busca, depois envio ao LLM), sem tool calling, para funcionar
com qualquer modelo, inclusive locais/pequenos.
"""

from __future__ import annotations

import re

from llm import LLMProvider, get_llm
from search import DEFAULT_VARIANT, search
from work_filter import WorkSelection

DB_PATH = "data/processed/machado.db"

SYSTEM_PROMPT = (
    "Você é um assistente especializado nas obras de Machado de Assis. "
    "Responda em português, de forma direta, usando somente os trechos fornecidos "
    "como evidência. Sempre cite as fontes pelo ID exibido em cada trecho, "
    "entre colchetes. Se os trechos não responderem à pergunta, "
    "diga isso claramente."
)

CITATION_RE = re.compile(r"\[([A-Z][A-Z0-9]{1,7}-\d{3}-p\d{2}(?:\.\.p\d{2})?)\]")

SUMMARY_SYSTEM_PROMPT = (
    "Você é um assistente especializado nas obras de Machado de Assis. "
    "Responda em português, de forma direta e coesa, usando somente os trechos fornecidos como evidência. "
    "Quando a pergunta for ampla ou temática, faça um resumo que una os trechos em uma única resposta. "
    "Sempre cite as fontes pelo ID exibido em cada trecho, entre colchetes. "
    "Se os trechos não responderem à pergunta, diga isso claramente."
)


def build_context(rows) -> str:
    blocks = []
    for r in rows:
        title = r["chapter_title"] or ""
        work = r["work"]
        blocks.append(
            f"[{r['id']}] {work} — Capítulo {r['chapter']} — {title}\n{r['text']}"
        )
    return "\n\n".join(blocks)


def build_messages(question: str, rows, system_prompt: str = SYSTEM_PROMPT) -> list[dict]:
    context = build_context(rows)
    return [
        {"role": "system", "content": system_prompt},
        {
            "role": "user",
            "content": f"Trechos:\n\n{context}\n\n---\n\nPergunta: {question}",
        },
    ]


def cited_ids(text: str) -> list[str]:
    return list(dict.fromkeys(CITATION_RE.findall(text)))


class CitationValidationError(ValueError):
    def __init__(self, invalid_ids: list[str]):
        self.invalid_ids = invalid_ids
        super().__init__(
            "o modelo citou IDs que não foram recuperados: " + ", ".join(invalid_ids)
        )


def _validated_citations(text: str, rows) -> list[str]:
    citations = cited_ids(text)
    retrieved_ids = {row["id"] for row in rows}
    invalid_ids = [citation for citation in citations if citation not in retrieved_ids]
    if invalid_ids:
        raise CitationValidationError(invalid_ids)
    return citations


def answer(
    question: str,
    *,
    limit: int = 5,
    variant: str | None = None,
    summarize: bool = False,
    work: WorkSelection = None,
    llm: LLMProvider | None = None,
    db_path: str = DB_PATH,
) -> dict:
    """Busca trechos relevantes e gera resposta citada com o LLM escolhido.

    Quando summarize=True, busca mais trechos e pede uma síntese (modo amplo).
    """
    variant = (variant or DEFAULT_VARIANT).upper()
    if summarize:
        limit = max(limit, 10)
    rows = search(
        question, limit=limit, variant=variant, db_path=db_path, work=work
    )
    if not rows:
        return {
            "answer": "Não encontrei trechos relevantes no corpus.",
            "sources": [],
            "cited": [],
            "rows": [],
        }

    provider = llm or get_llm()
    system_prompt = SUMMARY_SYSTEM_PROMPT if summarize else SYSTEM_PROMPT
    text = provider.chat(build_messages(question, rows, system_prompt=system_prompt))
    citations = _validated_citations(text, rows)
    cited_set = set(citations)
    sources = [
        {
            "id": r["id"],
            "work": r["work"],
            "chapter": r["chapter"],
            "chapter_title": r["chapter_title"],
        }
        for r in rows
        if r["id"] in cited_set
    ]
    return {
        "answer": text,
        "sources": sources,
        "cited": citations,
        "rows": rows,
    }

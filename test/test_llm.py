import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from llm import LLMConfig, LLMError, StubProvider, get_llm  # noqa: E402
import rag  # noqa: E402
from rag import CitationValidationError, answer, build_messages, cited_ids  # noqa: E402

DB = Path("data/processed/machado.db")


def test_config_from_env():
    cfg = LLMConfig.from_env(
        {
            "MACHADO_LLM_PROVIDER": "Ollama",
            "MACHADO_LLM_MODEL": "llama3.2",
            "MACHADO_LLM_TEMPERATURE": "0.1",
        }
    )
    assert cfg.provider == "ollama"
    assert cfg.model == "llama3.2"
    assert cfg.temperature == 0.1


def test_get_llm_unknown_provider():
    with pytest.raises(LLMError):
        get_llm(provider="nope", config=LLMConfig())


def test_stub_provider_echoes_citations():
    llm = StubProvider(LLMConfig())
    out = llm.chat(
        [{"role": "user", "content": "veja [DC-123-p01] e [DC-032-p15]"}]
    )
    assert "[DC-123-p01]" in out
    assert "[DC-032-p15]" in out


def test_build_messages_includes_question_and_context():
    rows = [
        {
            "id": "DC-001-p01",
            "work": "Dom Casmurro",
            "chapter": 1,
            "chapter_title": "DO TÍTULO",
            "text": "texto de exemplo",
        }
    ]
    msgs = build_messages("Qual é o título?", rows)
    assert msgs[0]["role"] == "system"
    assert "Qual é o título?" in msgs[1]["content"]
    assert "Dom Casmurro" in msgs[1]["content"]
    assert "[DC-001-p01]" in msgs[1]["content"]


def test_cited_ids_are_unique_and_ordered():
    assert cited_ids(
        "a [DC-123-p01] b [QB-032-p15..p16] c [DC-123-p01]"
    ) == [
        "DC-123-p01",
        "QB-032-p15..p16",
    ]


def test_answer_accepts_only_citations_from_retrieved_rows(monkeypatch):
    rows = [
        {
            "id": "DC-001-p01",
            "work": "Dom Casmurro",
            "chapter": 1,
            "chapter_title": "DO TÍTULO",
            "text": "texto de exemplo",
        }
    ]

    class CitationProvider:
        def chat(self, messages):
            return "Resposta baseada no trecho [DC-001-p01]."

    monkeypatch.setattr(rag, "search", lambda *args, **kwargs: rows)

    result = answer("pergunta", llm=CitationProvider())

    assert result["cited"] == ["DC-001-p01"]


def test_answer_lists_only_passages_actually_cited(monkeypatch):
    rows = [
        {
            "id": "DC-001-p01",
            "work": "Dom Casmurro",
            "chapter": 1,
            "chapter_title": "DO TÍTULO",
            "text": "trecho citado",
        },
        {
            "id": "DC-002-p01",
            "work": "Dom Casmurro",
            "chapter": 2,
            "chapter_title": "DOIS",
            "text": "trecho não citado",
        },
    ]

    class CitationProvider:
        def chat(self, messages):
            return "Resposta baseada no trecho [DC-001-p01]."

    monkeypatch.setattr(rag, "search", lambda *args, **kwargs: rows)

    result = answer("pergunta", llm=CitationProvider())

    assert [source["id"] for source in result["sources"]] == ["DC-001-p01"]
    assert len(result["rows"]) == 2


def test_answer_rejects_citations_not_in_retrieved_rows(monkeypatch):
    rows = [
        {
            "id": "DC-001-p01",
            "work": "Dom Casmurro",
            "chapter": 1,
            "chapter_title": "DO TÍTULO",
            "text": "texto de exemplo",
        }
    ]

    class CitationProvider:
        def chat(self, messages):
            return "Resposta [DC-001-p01], mas também [QB-999-p01]."

    monkeypatch.setattr(rag, "search", lambda *args, **kwargs: rows)

    with pytest.raises(CitationValidationError) as exc:
        answer("pergunta", llm=CitationProvider())

    assert exc.value.invalid_ids == ["QB-999-p01"]


@pytest.mark.skipif(not DB.exists(), reason="rode python src/db.py primeiro")
def test_answer_with_stub_has_sources():
    llm = StubProvider(LLMConfig())
    res = answer("olhos de ressaca", limit=3, llm=llm, db_path=str(DB))
    assert res["answer"]
    assert len(res["sources"]) == 3
    assert all(
        "id" in s and "work" in s and "chapter" in s for s in res["sources"]
    )
    assert res["cited"]

import sqlite3
import sys
from pathlib import Path

import pytest
from fastapi import HTTPException

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import server  # noqa: E402
from rag import CitationValidationError  # noqa: E402


def test_variant_catalog_exposes_the_default_hybrid_variant():
    variants = server.list_variants()

    assert server.health()["default_variant"] == "L"
    assert any(variant.code == "L" for variant in variants)


def _create_corpus_db(db_path):
    con = sqlite3.connect(db_path)
    con.execute("CREATE TABLE paragraphs (work TEXT NOT NULL)")
    con.executemany(
        "INSERT INTO paragraphs (work) VALUES (?)",
        [
            ("Dom Casmurro",),
            ("Quincas Borba",),
            ("Dom Casmurro",),
        ],
    )
    con.commit()
    con.close()


def test_list_works_returns_unique_names_in_stable_order(tmp_path, monkeypatch):
    db_path = tmp_path / "machado.db"
    _create_corpus_db(db_path)
    monkeypatch.setattr(server, "DB_PATH", db_path)

    assert server.list_works() == ["Dom Casmurro", "Quincas Borba"]


def test_chat_endpoint_validates_work_and_passes_canonical_name(
    tmp_path, monkeypatch
):
    db_path = tmp_path / "machado.db"
    _create_corpus_db(db_path)
    monkeypatch.setattr(server, "DB_PATH", db_path)
    received = {}

    def fake_answer(**kwargs):
        received.update(kwargs)
        return {"answer": "resposta", "rows": [], "cited": []}

    monkeypatch.setattr(server, "answer", fake_answer)
    result = server.chat_endpoint(
        server.ChatRequest(question="  pergunta  ", work="  quincas borba ")
    )

    assert received["question"] == "pergunta"
    assert received["work"] == "Quincas Borba"
    assert result.answer == "resposta"


def test_chat_endpoint_validates_and_passes_selected_works(
    tmp_path, monkeypatch
):
    db_path = tmp_path / "machado.db"
    _create_corpus_db(db_path)
    monkeypatch.setattr(server, "DB_PATH", db_path)
    received = {}

    def fake_answer(**kwargs):
        received.update(kwargs)
        return {"answer": "resposta", "rows": [], "cited": []}

    monkeypatch.setattr(server, "answer", fake_answer)
    server.chat_endpoint(
        server.ChatRequest(
            question="pergunta",
            mode="multi",
            works=[" quincas borba ", "DOM CASMURRO", "Quincas Borba"],
        )
    )

    assert received["work"] == ["Quincas Borba", "Dom Casmurro"]


def test_chat_endpoint_requires_a_selection_for_each_mode(tmp_path, monkeypatch):
    db_path = tmp_path / "machado.db"
    _create_corpus_db(db_path)
    monkeypatch.setattr(server, "DB_PATH", db_path)

    requests = [
        server.ChatRequest(question="pergunta", mode="mono"),
        server.ChatRequest(question="pergunta", mode="multi", works=[]),
        server.ChatRequest(
            question="pergunta",
            mode="multi",
            works=["Dom Casmurro", "Dom Casmurro"],
        ),
        server.ChatRequest(
            question="pergunta",
            mode="mono",
            work="Dom Casmurro",
            works=["Quincas Borba"],
        ),
    ]
    for request in requests:
        with pytest.raises(HTTPException) as exc:
            server.chat_endpoint(request)
        assert exc.value.status_code == 400


def test_chat_endpoint_rejects_unknown_work(tmp_path, monkeypatch):
    db_path = tmp_path / "machado.db"
    _create_corpus_db(db_path)
    monkeypatch.setattr(server, "DB_PATH", db_path)

    with pytest.raises(HTTPException) as exc:
        server.chat_endpoint(
            server.ChatRequest(question="pergunta", work="obra inexistente")
        )

    assert exc.value.status_code == 400


def test_chat_endpoint_surfaces_invalid_citation_as_gateway_error(monkeypatch):
    def invalid_answer(**kwargs):
        raise CitationValidationError(["QB-999-p01"])

    monkeypatch.setattr(server, "answer", invalid_answer)

    with pytest.raises(HTTPException) as exc:
        server.chat_endpoint(server.ChatRequest(question="pergunta"))

    assert exc.value.status_code == 502
    assert "QB-999-p01" in exc.value.detail


def test_chat_endpoint_returns_only_cited_sources(monkeypatch):
    rows = [
        {
            "id": "DC-001-p01",
            "work": "Dom Casmurro",
            "chapter": 1,
            "chapter_title": "UM",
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
    monkeypatch.setattr(
        server,
        "answer",
        lambda **kwargs: {
            "answer": "resposta [DC-001-p01]",
            "cited": ["DC-001-p01"],
            "rows": rows,
        },
    )

    result = server.chat_endpoint(server.ChatRequest(question="pergunta"))

    assert [source.id for source in result.sources] == ["DC-001-p01"]


def test_cors_allows_only_local_frontend_origins():
    middleware = next(
        item
        for item in server.app.user_middleware
        if item.cls.__name__ == "CORSMiddleware"
    )

    assert middleware.kwargs["allow_origins"] == [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]
    assert "*" not in middleware.kwargs["allow_origins"]

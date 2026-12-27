import sqlite3
import sys
from pathlib import Path

import pytest
from fastapi import HTTPException

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import server  # noqa: E402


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


def test_chat_endpoint_rejects_unknown_work(tmp_path, monkeypatch):
    db_path = tmp_path / "machado.db"
    _create_corpus_db(db_path)
    monkeypatch.setattr(server, "DB_PATH", db_path)

    with pytest.raises(HTTPException) as exc:
        server.chat_endpoint(
            server.ChatRequest(question="pergunta", work="obra inexistente")
        )

    assert exc.value.status_code == 400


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

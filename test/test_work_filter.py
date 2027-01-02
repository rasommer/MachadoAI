import json
import sqlite3
import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import embeddings  # noqa: E402
import search as search_module  # noqa: E402
from db import build_database  # noqa: E402


@pytest.fixture
def multi_work_db(tmp_path):
    paragraphs = [
        {
            "id": "DC-001-p01",
            "work": "Dom Casmurro",
            "chapter": 1,
            "chapter_title": "DO TÍTULO",
            "position": 1,
            "text": "Capitu tinha olhos de ressaca e Bentinho a observava.",
        },
        {
            "id": "QB-001-p01",
            "work": "Quincas Borba",
            "chapter": 1,
            "chapter_title": "O COMEÇO",
            "position": 1,
            "text": "Capitu tinha olhos de ressaca e Bentinho a observava.",
        },
    ]
    paragraphs_path = tmp_path / "paragraphs.json"
    paragraphs_path.write_text(json.dumps(paragraphs), encoding="utf-8")
    db_path = tmp_path / "machado.db"
    build_database(paragraphs_path, db_path)
    return db_path


@pytest.mark.parametrize("variant", ["A", "B", "C", "D", "E", "F", "G"])
def test_lexical_search_can_be_filtered_to_one_work(multi_work_db, variant):
    rows = search_module.search(
        "olhos de ressaca",
        limit=10,
        variant=variant,
        db_path=str(multi_work_db),
        work="Quincas Borba",
    )

    assert rows
    assert {row["work"] for row in rows} == {"Quincas Borba"}


def test_search_without_work_filter_keeps_all_works(multi_work_db):
    rows = search_module.search(
        "olhos de ressaca",
        limit=10,
        variant="C",
        db_path=str(multi_work_db),
    )

    assert {row["work"] for row in rows} == {"Dom Casmurro", "Quincas Borba"}


@pytest.mark.parametrize("variant", ["A", "B", "C", "D", "E", "F", "G"])
def test_lexical_search_can_be_filtered_to_multiple_works(multi_work_db, variant):
    rows = search_module.search(
        "olhos de ressaca",
        limit=10,
        variant=variant,
        db_path=str(multi_work_db),
        work=["Dom Casmurro", "Quincas Borba"],
    )

    assert {row["work"] for row in rows} == {"Dom Casmurro", "Quincas Borba"}


@pytest.mark.parametrize("variant", ["J", "L"])
def test_hybrid_search_passes_work_filter_to_vector_search(
    multi_work_db, monkeypatch, variant
):
    def connect(db_path, needs_vec):
        con = sqlite3.connect(db_path)
        con.row_factory = sqlite3.Row
        return con

    def vector_search(con, question, limit, work=None):
        assert work == "Quincas Borba"
        return [
            {
                "id": "QB-001-p01",
                "work": "Quincas Borba",
                "chapter": 1,
                "chapter_title": "O COMEÇO",
                "text": "Capitu tinha olhos de ressaca e Bentinho a observava.",
                "score": 1.0,
            }
        ]

    monkeypatch.setattr(search_module, "_connect", connect)
    monkeypatch.setattr(search_module, "_vector_search", vector_search)

    rows = search_module.search(
        "olhos de ressaca",
        limit=5,
        variant=variant,
        db_path=str(multi_work_db),
        work="Quincas Borba",
    )

    assert rows
    assert {row["work"] for row in rows} == {"Quincas Borba"}


@pytest.mark.parametrize("variant", ["J", "L"])
def test_hybrid_search_passes_multiple_work_filters_to_vector_search(
    multi_work_db, monkeypatch, variant
):
    def connect(db_path, needs_vec):
        con = sqlite3.connect(db_path)
        con.row_factory = sqlite3.Row
        return con

    def vector_search(con, question, limit, work=None):
        assert work == ["Dom Casmurro", "Quincas Borba"]
        return [
            {
                "id": "DC-001-p01",
                "work": "Dom Casmurro",
                "chapter": 1,
                "chapter_title": "DO TÍTULO",
                "text": "Capitu tinha olhos de ressaca e Bentinho a observava.",
                "score": 1.0,
            },
            {
                "id": "QB-001-p01",
                "work": "Quincas Borba",
                "chapter": 1,
                "chapter_title": "O COMEÇO",
                "text": "Capitu tinha olhos de ressaca e Bentinho a observava.",
                "score": 0.9,
            },
        ]

    monkeypatch.setattr(search_module, "_connect", connect)
    monkeypatch.setattr(search_module, "_vector_search", vector_search)

    rows = search_module.search(
        "olhos de ressaca",
        limit=5,
        variant=variant,
        db_path=str(multi_work_db),
        work=["Dom Casmurro", "Quincas Borba"],
    )

    assert {row["work"] for row in rows} == {"Dom Casmurro", "Quincas Borba"}


def test_vector_search_filters_before_applying_result_limit(monkeypatch):
    sqlite_vec = pytest.importorskip("sqlite_vec")
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    con.enable_load_extension(True)
    sqlite_vec.load(con)
    con.enable_load_extension(False)
    con.executescript(
        """
        CREATE TABLE passages (
            id TEXT PRIMARY KEY, work TEXT, chapter INTEGER,
            chapter_title TEXT, text TEXT
        );
        CREATE TABLE embeddings_meta (
            id INTEGER PRIMARY KEY, model TEXT, dim INTEGER, count INTEGER
        );
        INSERT INTO embeddings_meta VALUES (1, 'test-model', 2, 3);
        CREATE VIRTUAL TABLE passages_vec USING vec0(
            id TEXT PRIMARY KEY, embedding FLOAT[2] distance_metric=cosine
        );
        """
    )
    con.executemany(
        "INSERT INTO passages VALUES (?, ?, 1, 'capítulo', ?)",
        [
            ("DC-001-p01", "Dom Casmurro", "texto de Dom Casmurro"),
            ("QB-001-p01", "Quincas Borba", "texto de Quincas Borba"),
            ("MPBC-001-p01", "Memórias póstumas", "texto de Memórias póstumas"),
        ],
    )
    con.executemany(
        "INSERT INTO passages_vec (id, embedding) VALUES (?, ?)",
        [
            ("DC-001-p01", sqlite_vec.serialize_float32([1.0, 0.0])),
            ("QB-001-p01", sqlite_vec.serialize_float32([0.8, 0.2])),
            ("MPBC-001-p01", sqlite_vec.serialize_float32([0.7, 0.3])),
        ],
    )
    monkeypatch.setattr(embeddings, "embed_texts", lambda *args, **kwargs: [[1, 0]])

    try:
        rows = embeddings.vector_search(
            con,
            "pergunta",
            limit=1,
            work=["Quincas Borba", "Memórias póstumas"],
        )
    finally:
        con.close()

    assert [row["id"] for row in rows] == ["QB-001-p01"]

import sqlite3
import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from embeddings import EmbeddingsUnavailable, connect_vec, index_info  # noqa: E402
from search import (  # noqa: E402
    VariantUnavailable,
    limit_per_chapter,
    rrf_fuse,
    score_fuse,
    search,
)

DB = Path("data/processed/machado.db")


def _row(rid, chapter, score):
    return {
        "id": rid,
        "work": "Dom Casmurro",
        "chapter": chapter,
        "chapter_title": f"cap {chapter}",
        "text": f"texto {rid}",
        "score": score,
    }


def test_rrf_fuse_combines_ranks():
    bm25 = [_row("a", 1, -10.0), _row("b", 2, -5.0)]
    vec = [_row("b", 2, 0.9), _row("c", 3, 0.8)]
    out = rrf_fuse([bm25, vec], limit=3, k=60)
    assert [r["id"] for r in out] == ["b", "a", "c"]
    assert out[0]["score"] == pytest.approx(1 / 61 + 1 / 62)
    assert set(out[0]) == {
        "id",
        "work",
        "chapter",
        "chapter_title",
        "text",
        "score",
    }


def test_score_fuse_normalizes_both_lists():
    # BM25: scores negativos (menor é melhor) -> "a" vira 1.0, "b" vira 0.0
    bm25 = [_row("a", 1, -10.0), _row("b", 2, -2.0)]
    vec = [_row("c", 3, 0.91), _row("d", 4, 0.90)]
    out = score_fuse(bm25, vec, limit=4, w_bm25=2.0, w_vector=1.0)
    scores = {r["id"]: r["score"] for r in out}
    assert scores["a"] == pytest.approx(2.0)
    assert scores["c"] == pytest.approx(1.0)
    assert scores["b"] == pytest.approx(0.0)
    assert scores["d"] == pytest.approx(0.0)
    assert [r["id"] for r in out][:2] == ["a", "c"]


def test_score_fuse_handles_empty_side():
    bm25 = [_row("a", 1, -3.0), _row("b", 2, -1.0)]
    out = score_fuse(bm25, [], limit=5)
    assert [r["id"] for r in out] == ["a", "b"]
    assert score_fuse([], [], limit=5) == []


def test_limit_per_chapter_keeps_same_numbers_from_different_works():
    rows = [
        _row("DC-001-p01", 1, -3.0),
        _row("QB-001-p01", 1, -2.0),
        _row("DC-001-p02", 1, -1.0),
    ]
    rows[1]["work"] = "Quincas Borba"

    out = limit_per_chapter(rows, limit=3, max_per_chapter=1)

    assert [r["id"] for r in out] == ["DC-001-p01", "QB-001-p01"]


def test_vector_variant_unavailable_without_index(tmp_path):
    db = tmp_path / "vazio.db"
    sqlite3.connect(db).close()
    with pytest.raises(VariantUnavailable):
        search("qualquer pergunta", limit=3, variant="H", db_path=str(db))


def _has_vector_index():
    if not DB.exists():
        return False
    try:
        con = connect_vec(str(DB))
    except EmbeddingsUnavailable:
        return False
    try:
        return index_info(con) is not None
    finally:
        con.close()


needs_index = pytest.mark.skipif(
    not _has_vector_index(),
    reason="rode python src/embeddings.py primeiro",
)


@needs_index
@pytest.mark.parametrize("variant", ["H", "I", "J", "L"])
def test_vector_and_hybrid_return_passages(variant):
    rows = search("olhos de ressaca", limit=5, variant=variant, db_path=str(DB))
    assert rows
    for r in rows:
        assert {"id", "work", "chapter", "chapter_title", "text"} <= set(r.keys())

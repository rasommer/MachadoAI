"""Índice vetorial (sqlite-vec + fastembed) para busca semântica/híbrida.

O banco continua sendo um único arquivo SQLite (data/processed/machado.db).
O modelo de embeddings é fixo por índice e fica registrado em embeddings_meta;
o provedor de chat (src/llm.py) é escolhido à parte e não interfere no índice.

Variáveis de ambiente:
  MACHADO_EMBED_MODEL   modelo fastembed (padrão: paráfrase multilíngue MiniLM)
  MACHADO_EMBED_CACHE   pasta de cache do modelo (padrão: data/processed/embed_cache)

Uso:
  python src/embeddings.py                 # gera/recria o índice com o modelo padrão
  python src/embeddings.py --model NOME    # reindexa com outro modelo
"""

from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path

from work_filter import WorkSelection, work_filter_expression

DEFAULT_DB = "data/processed/machado.db"
DEFAULT_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
DEFAULT_CACHE = "data/processed/embed_cache"

_MODELS: dict[tuple[str, str], object] = {}


class EmbeddingsUnavailable(Exception):
    """Dependência/modelo ausente ou índice vetorial não construído."""


def _require_fastembed():
    try:
        import fastembed
    except ImportError as exc:
        raise EmbeddingsUnavailable(
            "fastembed não instalado; pip install fastembed"
        ) from exc
    return fastembed


def _require_sqlite_vec():
    try:
        import sqlite_vec
    except ImportError as exc:
        raise EmbeddingsUnavailable(
            "sqlite-vec não instalado; pip install sqlite-vec"
        ) from exc
    return sqlite_vec


def get_model(model_name: str | None = None, cache_dir: str | None = None):
    model_name = model_name or os.environ.get("MACHADO_EMBED_MODEL", DEFAULT_MODEL)
    cache_dir = cache_dir or os.environ.get("MACHADO_EMBED_CACHE", DEFAULT_CACHE)
    key = (model_name, cache_dir)
    if key not in _MODELS:
        fastembed = _require_fastembed()
        Path(cache_dir).mkdir(parents=True, exist_ok=True)
        _MODELS[key] = fastembed.TextEmbedding(
            model_name=model_name, cache_dir=cache_dir
        )
    return _MODELS[key]


def embed_texts(
    texts: list[str],
    model_name: str | None = None,
    cache_dir: str | None = None,
) -> list[list[float]]:
    model = get_model(model_name=model_name, cache_dir=cache_dir)
    return [[float(x) for x in vec] for vec in model.embed(list(texts))]


def connect_vec(db_path: str = DEFAULT_DB) -> sqlite3.Connection:
    """Conecta ao SQLite com a extensão sqlite-vec carregada."""
    sqlite_vec = _require_sqlite_vec()
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    con.enable_load_extension(True)
    try:
        sqlite_vec.load(con)
    finally:
        con.enable_load_extension(False)
    return con


def index_info(con: sqlite3.Connection) -> dict | None:
    """Metadados do índice vetorial (modelo/dim/total) ou None se não existir."""
    try:
        row = con.execute(
            "SELECT model, dim, count FROM embeddings_meta WHERE id = 1"
        ).fetchone()
    except sqlite3.OperationalError:
        return None
    return dict(row) if row else None


def build_index(
    db_path: str = DEFAULT_DB,
    model_name: str | None = None,
    cache_dir: str | None = None,
) -> int:
    """Recria passages_vec e embeddings_meta a partir das passagens do banco."""
    model_name = model_name or os.environ.get("MACHADO_EMBED_MODEL", DEFAULT_MODEL)
    cache_dir = cache_dir or os.environ.get("MACHADO_EMBED_CACHE", DEFAULT_CACHE)
    if not Path(db_path).exists():
        raise EmbeddingsUnavailable(
            f"banco não encontrado: {db_path} (rode python src/db.py)"
        )
    sqlite_vec = _require_sqlite_vec()

    con = connect_vec(db_path)
    try:
        rows = con.execute(
            "SELECT id, work, chapter_title, text FROM passages ORDER BY rowid"
        ).fetchall()
        if not rows:
            raise EmbeddingsUnavailable("tabela passages vazia (rode python src/db.py)")

        inputs = [
            f"{r['work']}\n{r['chapter_title'] or ''}\n{r['text']}" for r in rows
        ]
        vectors = embed_texts(inputs, model_name=model_name, cache_dir=cache_dir)
        dim = len(vectors[0])

        con.execute("DROP TABLE IF EXISTS passages_vec")
        con.execute(
            f"CREATE VIRTUAL TABLE passages_vec USING vec0("
            f"id TEXT PRIMARY KEY, embedding FLOAT[{dim}] distance_metric=cosine)"
        )
        con.executemany(
            "INSERT INTO passages_vec(id, embedding) VALUES (?, ?)",
            [
                (r["id"], sqlite_vec.serialize_float32(v))
                for r, v in zip(rows, vectors)
            ],
        )
        con.execute(
            "CREATE TABLE IF NOT EXISTS embeddings_meta ("
            "id INTEGER PRIMARY KEY CHECK (id = 1), "
            "model TEXT NOT NULL, dim INTEGER NOT NULL, count INTEGER NOT NULL)"
        )
        con.execute(
            "INSERT OR REPLACE INTO embeddings_meta (id, model, dim, count) "
            "VALUES (1, ?, ?, ?)",
            (model_name, dim, len(rows)),
        )
        con.commit()
        return len(rows)
    finally:
        con.close()


def vector_search(
    con: sqlite3.Connection,
    query: str,
    limit: int,
    work: WorkSelection = None,
) -> list[dict]:
    """KNN por similaridade de cosseno no índice vetorial; devolve linhas já com score."""
    sqlite_vec = _require_sqlite_vec()
    meta = index_info(con)
    if not meta:
        raise EmbeddingsUnavailable(
            "índice vetorial vazio (rode python src/embeddings.py)"
        )
    cache_dir = os.environ.get("MACHADO_EMBED_CACHE", DEFAULT_CACHE)
    qvec = embed_texts([query], model_name=meta["model"], cache_dir=cache_dir)[0]
    qblob = sqlite_vec.serialize_float32(qvec)
    knn_limit = limit
    work_expression, work_params = work_filter_expression(work)
    work_filter = f"WHERE {work_expression}" if work_expression else ""
    params = (qblob, knn_limit, *work_params, limit)
    if work is not None:
        knn_limit = con.execute("SELECT COUNT(*) FROM passages_vec").fetchone()[0]
        if not knn_limit:
            return []
        params = (qblob, knn_limit, *work_params, limit)
    rows = con.execute(
        f"""
        SELECT p.id, p.work, p.chapter, p.chapter_title, p.text, v.distance
        FROM (
            SELECT id, distance FROM passages_vec
            WHERE embedding MATCH ? AND k = ?
        ) v
        JOIN passages p ON p.id = v.id
        {work_filter}
        ORDER BY v.distance
        LIMIT ?
        """,
        params,
    ).fetchall()
    return [
        {
            "id": r["id"],
            "work": r["work"],
            "chapter": r["chapter"],
            "chapter_title": r["chapter_title"],
            "text": r["text"],
            "distance": float(r["distance"]),
            "score": 1.0 - float(r["distance"]),
        }
        for r in rows
    ]


if __name__ == "__main__":
    args = sys.argv[1:]
    model = None
    db = DEFAULT_DB
    it = iter(args)
    for arg in it:
        if arg == "--model":
            model = next(it, None)
        elif arg == "--db":
            db = next(it, DEFAULT_DB)
    n = build_index(db_path=db, model_name=model)
    info = index_info(connect_vec(db))
    print(f"{n} passagens indexadas | modelo: {info['model']} | dim: {info['dim']}")

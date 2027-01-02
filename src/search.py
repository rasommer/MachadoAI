import sqlite3
import sys

from textnorm import build_match_query, build_stem_query, normalize
from work_filter import WorkSelection, work_filter_expression

DB_PATH = "data/processed/machado.db"
DEFAULT_VARIANT = "L"  # hibrida com radicais/frases + vetor: melhor resultado geral

# Variantes isolam componentes; L combina sinais lexicais com embeddings.
VARIANTS = {
    "A": dict(label="parágrafos (baseline)", index="paragraphs"),
    "B": dict(label="passagens (sem título)", index="passages_fts", title_weight=None),
    "C": dict(label="+ título do capítulo", index="passages_fts", title_weight=3.0),
    "D": dict(
        label="+ radicais (stemming)",
        index="passages_stem_fts",
        title_weight=3.0,
        stem=True,
    ),
    "E": dict(
        label="+ frases exatas",
        index="passages_stem_fts",
        title_weight=3.0,
        stem=True,
        phrases=True,
    ),
    "F": dict(
        label="C + máx. 2 por capítulo",
        index="passages_fts",
        title_weight=3.0,
        max_per_chapter=2,
    ),
    "G": dict(
        label="E + máx. 2 por capítulo",
        index="passages_stem_fts",
        title_weight=3.0,
        stem=True,
        phrases=True,
        max_per_chapter=2,
    ),
    "H": dict(label="vetor (embeddings)", index="vector"),
    "I": dict(
        label="híbrida (BM25 + vetor, RRF)",
        index="hybrid",
        title_weight=3.0,
        fusion="rrf",
        rrf_k=60,
    ),
    "J": dict(
        label="híbrida (BM25 + vetor, score)",
        index="hybrid",
        title_weight=3.0,
        fusion="score",
        bm25_weight=2.0,
        vector_weight=1.0,
    ),
    "K": dict(
        label="busca ampla (relaxada / ruído)",
        index="relaxed_hybrid",
        title_weight=1.0,
        bm25_weight=1.0,
        vector_weight=1.0,
        candidates=50,
    ),
    "L": dict(
        label="híbrida (radicais + frases + vetor)",
        index="hybrid",
        lexical_index="passages_stem_fts",
        title_weight=3.0,
        stem=True,
        phrases=True,
        fusion="score",
        bm25_weight=2.0,
        vector_weight=1.0,
    ),
}

SQL_PARAGRAPHS = """
SELECT p.id, p.work, p.chapter, p.chapter_title, p.original_text AS text,
       bm25(paragraphs_fts) AS score
FROM paragraphs_fts
JOIN paragraphs p ON p.id = paragraphs_fts.id
WHERE paragraphs_fts MATCH ?
{work_filter}
ORDER BY score
LIMIT ?
"""

SQL_PASSAGES = """
SELECT p.id, p.work, p.chapter, p.chapter_title, p.text AS text,
       bm25({table}, 0.0, {w_title}, 1.0) AS score
FROM {table}
JOIN passages p ON p.id = {table}.id
WHERE {table} MATCH ?
{work_filter}
ORDER BY score
LIMIT ?
"""


class VariantUnavailable(Exception):
    pass


def limit_per_chapter(rows, limit: int, max_per_chapter: int):
    """Mantém a ordem do ranking, mas aceita no máximo N passagens do mesmo capítulo."""
    counts: dict[tuple[str, int], int] = {}
    kept = []
    for r in rows:
        key = (r["work"], r["chapter"])
        if counts.get(key, 0) >= max_per_chapter:
            continue
        counts[key] = counts.get(key, 0) + 1
        kept.append(r)
        if len(kept) == limit:
            break
    return kept


def build_relaxed_match_query(question: str) -> str:
    """Inclui todas as palavras (mesmo curtas e stopwords) com OR para busca ampla (mais ruído/falsos positivos)."""
    terms = [t for t in normalize(question).split() if len(t) > 0]
    return " OR ".join(f'"{t}"' for t in terms)


def rrf_fuse(ranked_lists, limit: int, k: int = 60):
    """Reciprocal Rank Fusion: soma 1/(k+rank) de cada lista; maior score primeiro."""
    scores: dict[str, float] = {}
    by_id: dict[str, dict] = {}
    for rows in ranked_lists:
        for rank, r in enumerate(rows, 1):
            rid = r["id"]
            if rid not in by_id:
                by_id[rid] = {
                    "id": rid,
                    "work": r["work"],
                    "chapter": r["chapter"],
                    "chapter_title": r["chapter_title"],
                    "text": r["text"],
                }
            scores[rid] = scores.get(rid, 0.0) + 1.0 / (k + rank)
    ordered = sorted(scores, key=lambda rid: scores[rid], reverse=True)[:limit]
    out = []
    for rid in ordered:
        row = dict(by_id[rid])
        row["score"] = scores[rid]
        out.append(row)
    return out


def _minmax(values: list[float]) -> list[float]:
    lo, hi = min(values), max(values)
    span = (hi - lo) or 1.0
    return [(v - lo) / span for v in values]


def score_fuse(
    bm25_rows,
    vector_rows,
    limit: int,
    w_bm25: float = 2.0,
    w_vector: float = 1.0,
):
    """Funde as listas normalizando cada score para [0, 1] e somando com pesos.

    BM25 na avaliação não tem significado absoluto (varia com o tamanho da consulta
    e do corpus); normalizar por min-max dentro da lista pequena de candidatos
    permite comparar com a similaridade de cosseno do vetor.
    """
    fused: dict[str, dict] = {}
    scores: dict[str, float] = {}
    if bm25_rows:
        # bm25() do FTS5 retorna scores negativos: quanto menor, melhor
        for r, s in zip(bm25_rows, _minmax([-r["score"] for r in bm25_rows])):
            fused.setdefault(r["id"], r)
            scores[r["id"]] = scores.get(r["id"], 0.0) + w_bm25 * s
    if vector_rows:
        for r, s in zip(vector_rows, _minmax([r["score"] for r in vector_rows])):
            fused.setdefault(r["id"], r)
            scores[r["id"]] = scores.get(r["id"], 0.0) + w_vector * s
    ranked = sorted(scores, key=lambda rid: scores[rid], reverse=True)[:limit]
    out = []
    for rid in ranked:
        row = dict(fused[rid])
        row["score"] = scores[rid]
        out.append(row)
    return out


def _connect(db_path: str, needs_vec: bool):
    if needs_vec:
        from embeddings import EmbeddingsUnavailable, connect_vec

        try:
            return connect_vec(db_path)
        except EmbeddingsUnavailable as exc:
            raise VariantUnavailable(str(exc)) from exc
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    return con


def _paragraphs_search(
    con, question: str, limit: int, work: WorkSelection = None
):
    match = build_match_query(question)
    if not match:
        return []
    work_expression, work_params = work_filter_expression(work)
    work_filter = f"AND {work_expression}" if work_expression else ""
    sql = SQL_PARAGRAPHS.format(work_filter=work_filter)
    params = (match, *work_params, limit)
    return con.execute(sql, params).fetchall()


def _bm25_passages(
    con,
    question: str,
    limit: int,
    table: str = "passages_fts",
    title_weight: float = 3.0,
    work: WorkSelection = None,
):
    expr = build_match_query(question)
    if not expr:
        return []
    work_expression, work_params = work_filter_expression(work)
    work_filter = f"AND {work_expression}" if work_expression else ""
    sql = SQL_PASSAGES.format(
        table=table, w_title=float(title_weight), work_filter=work_filter
    )
    params = (expr, *work_params, limit)
    return con.execute(sql, params).fetchall()


def _vector_search(
    con, question: str, limit: int, work: WorkSelection = None
):
    from embeddings import EmbeddingsUnavailable, vector_search

    try:
        return vector_search(con, question, limit, work=work)
    except EmbeddingsUnavailable as exc:
        raise VariantUnavailable(str(exc)) from exc


def _lexical_passages_search(
    con, question: str, limit: int, cfg: dict, work: WorkSelection = None
):
    table = cfg.get("lexical_index", cfg["index"])
    if cfg.get("stem"):
        try:
            expr = build_stem_query(question, cfg.get("phrases", False))
        except ImportError:
            raise VariantUnavailable("snowballstemmer não instalado") from None
        if con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] == 0:
            raise VariantUnavailable(
                "índice de radicais vazio (rode src/db.py de novo)"
            )
    else:
        expr = build_match_query(question)
    w_title = cfg["title_weight"]
    if w_title is None:  # variante B: o título não participa da busca
        match = f"body : ({expr})" if expr else ""
        w_title = 0.0
    else:
        match = expr
    if not match:
        return []
    work_expression, work_params = work_filter_expression(work)
    work_filter = f"AND {work_expression}" if work_expression else ""
    sql = SQL_PASSAGES.format(
        table=table, w_title=float(w_title), work_filter=work_filter
    )
    cap = cfg.get("max_per_chapter")
    fetch = limit * 6 if cap else limit  # busca mais, para poder descartar repetidos
    params = (match, *work_params, fetch)
    rows = con.execute(sql, params).fetchall()
    return limit_per_chapter(rows, limit, cap) if cap else rows


def search(
    question: str,
    limit: int = 5,
    variant: str = DEFAULT_VARIANT,
    db_path: str = DB_PATH,
    work: WorkSelection = None,
):
    cfg = VARIANTS[variant]
    index = cfg["index"]
    con = _connect(
        db_path,
        needs_vec=index in {"vector", "hybrid", "relaxed_hybrid"},
    )
    try:
        if index == "paragraphs":
            return _paragraphs_search(con, question, limit, work)
        if index == "vector":
            return _vector_search(con, question, limit, work)
        if index in {"hybrid", "relaxed_hybrid"}:
            candidates = cfg.get("candidates") or max(limit, 10)
            if cfg.get("stem"):
                bm25 = _lexical_passages_search(
                    con, question, candidates, cfg, work
                )
            elif index == "relaxed_hybrid":
                expr = build_relaxed_match_query(question)
                work_expression, work_params = work_filter_expression(work)
                sql = SQL_PASSAGES.format(
                    table="passages_fts",
                    w_title=float(cfg.get("title_weight", 1.0)),
                    work_filter=f"AND {work_expression}"
                    if work_expression
                    else "",
                )
                params = (expr, *work_params, candidates)
                bm25 = con.execute(sql, params).fetchall() if expr else []
            else:
                bm25 = _bm25_passages(
                    con,
                    question,
                    candidates,
                    "passages_fts",
                    cfg.get("title_weight", 3.0),
                    work,
                )
            vect = _vector_search(con, question, candidates, work)
            if cfg.get("fusion") == "score" or index == "relaxed_hybrid":
                return score_fuse(
                    bm25,
                    vect,
                    limit,
                    cfg.get("bm25_weight", 1.0),
                    cfg.get("vector_weight", 1.0),
                )
            return rrf_fuse([bm25, vect], limit, k=cfg.get("rrf_k", 60))
        return _lexical_passages_search(con, question, limit, cfg, work)
    finally:
        con.close()


if __name__ == "__main__":
    args = sys.argv[1:]
    variant = DEFAULT_VARIANT
    if len(args) >= 2 and args[0] == "--variant":
        variant, args = args[1].upper(), args[2:]
    question = " ".join(args)
    try:
        results = search(question, variant=variant)
    except VariantUnavailable as e:
        print(f"Variante {variant} indisponível: {e}.")
        sys.exit(1)
    for r in results:
        print(
            f"[{r['id']}] cap. {r['chapter']} ({r['chapter_title']}) score={r['score']:.2f}"
        )
        print("   ", r["text"][:220].replace("\n", " "))

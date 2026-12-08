import sqlite3
import sys

from textnorm import build_match_query, build_stem_query

DB_PATH = "data/processed/machado.db"
DEFAULT_VARIANT = "C"  # a de melhor MRR na avaliação; troque se os números mudarem

# Cada variante acrescenta UMA ideia à anterior, para podermos medir o efeito de cada uma.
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
}

SQL_PARAGRAPHS = """
SELECT p.id, p.chapter, p.chapter_title, p.original_text AS text,
       bm25(paragraphs_fts) AS score
FROM paragraphs_fts
JOIN paragraphs p ON p.id = paragraphs_fts.id
WHERE paragraphs_fts MATCH ?
ORDER BY score
LIMIT ?
"""

SQL_PASSAGES = """
SELECT p.id, p.chapter, p.chapter_title, p.text AS text,
       bm25({table}, 0.0, {w_title}, 1.0) AS score
FROM {table}
JOIN passages p ON p.id = {table}.id
WHERE {table} MATCH ?
ORDER BY score
LIMIT ?
"""


class VariantUnavailable(Exception):
    pass


def limit_per_chapter(rows, limit: int, max_per_chapter: int):
    """Mantém a ordem do ranking, mas aceita no máximo N passagens do mesmo capítulo."""
    counts: dict[int, int] = {}
    kept = []
    for r in rows:
        if counts.get(r["chapter"], 0) >= max_per_chapter:
            continue
        counts[r["chapter"]] = counts.get(r["chapter"], 0) + 1
        kept.append(r)
        if len(kept) == limit:
            break
    return kept


def search(
    question: str,
    limit: int = 5,
    variant: str = DEFAULT_VARIANT,
    db_path: str = DB_PATH,
):
    cfg = VARIANTS[variant]
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    try:
        if cfg["index"] == "paragraphs":
            match = build_match_query(question)
            sql = SQL_PARAGRAPHS
        else:
            table = cfg["index"]
            if cfg.get("stem"):
                try:
                    expr = build_stem_query(question, cfg.get("phrases", False))
                except ImportError:
                    raise VariantUnavailable("snowballstemmer não instalado")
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
            sql = SQL_PASSAGES.format(table=table, w_title=float(w_title))
        if not match:
            return []
        cap = cfg.get("max_per_chapter")
        fetch = (
            limit * 6 if cap else limit
        )  # busca mais, para poder descartar repetidos
        rows = con.execute(sql, (match, fetch)).fetchall()
        return limit_per_chapter(rows, limit, cap) if cap else rows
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

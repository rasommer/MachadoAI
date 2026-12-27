import json
import sqlite3
import sys
from pathlib import Path

from textnorm import normalize, stem_text

PASSAGE_MAX_CHARS = (
    900  # tamanho-alvo de uma passagem (parágrafos vizinhos do mesmo capítulo)
)

SCHEMA = """
CREATE TABLE paragraphs (
    id TEXT PRIMARY KEY,
    work TEXT NOT NULL,
    chapter INTEGER NOT NULL,
    chapter_title TEXT,
    position INTEGER NOT NULL,
    original_text TEXT NOT NULL,
    normalized_text TEXT NOT NULL
);

CREATE VIRTUAL TABLE paragraphs_fts USING fts5(
    id UNINDEXED,
    normalized_text,
    tokenize = "unicode61 remove_diacritics 2"
);

CREATE TABLE passages (
    id TEXT PRIMARY KEY,           -- ex.: DC-045-p03..p05
    work TEXT NOT NULL,
    chapter INTEGER NOT NULL,
    chapter_title TEXT,
    first_position INTEGER NOT NULL,
    last_position INTEGER NOT NULL,
    paragraph_ids TEXT NOT NULL,   -- lista JSON dos parágrafos (unidade de citação)
    text TEXT NOT NULL
);

CREATE VIRTUAL TABLE passages_fts USING fts5(
    id UNINDEXED, title, body,
    tokenize = "unicode61 remove_diacritics 2"
);

CREATE VIRTUAL TABLE passages_stem_fts USING fts5(
    id UNINDEXED, title, body,
    tokenize = "unicode61 remove_diacritics 2"
);
"""


def build_passages(
    paragraphs: list[dict], max_chars: int = PASSAGE_MAX_CHARS
) -> list[dict]:
    """Agrupa parágrafos consecutivos do mesmo capítulo em passagens de ~max_chars caracteres."""
    passages: list[dict] = []
    current: list[dict] = []
    size = 0

    def flush():
        nonlocal current, size
        if not current:
            return
        first, last = current[0], current[-1]
        pid = (
            first["id"] if first is last else f"{first['id']}..p{last['position']:02d}"
        )
        passages.append(
            {
                "id": pid,
                "work": first["work"],
                "chapter": first["chapter"],
                "chapter_title": first["chapter_title"],
                "first_position": first["position"],
                "last_position": last["position"],
                "paragraph_ids": [p["id"] for p in current],
                "text": "\n\n".join(p["text"] for p in current),
            }
        )
        current, size = [], 0

    for p in paragraphs:
        if current and (
            p["work"] != current[0]["work"]
            or p["chapter"] != current[0]["chapter"]
            or size + len(p["text"]) > max_chars
        ):
            flush()
        current.append(p)
        size += len(p["text"]) + 2
    flush()
    return passages


def build_database(json_path: Path, db_path: Path) -> tuple[int, int, bool]:
    paragraphs = json.loads(json_path.read_text(encoding="utf-8"))
    passages = build_passages(paragraphs)
    if db_path.exists():
        db_path.unlink()  # recria do zero: o banco é derivado do JSON

    con = sqlite3.connect(db_path)
    con.executescript(SCHEMA)

    for p in paragraphs:
        norm = normalize(p["text"])
        con.execute(
            "INSERT INTO paragraphs VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                p["id"],
                p["work"],
                p["chapter"],
                p.get("chapter_title"),
                p["position"],
                p["text"],
                norm,
            ),
        )
        con.execute(
            "INSERT INTO paragraphs_fts (id, normalized_text) VALUES (?, ?)",
            (p["id"], norm),
        )

    try:
        stem_text("teste")
        with_stems = True
    except ImportError:
        with_stems = False

    for ps in passages:
        title = " ".join(filter(None, (ps["work"], ps["chapter_title"])))
        con.execute(
            "INSERT INTO passages VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                ps["id"],
                ps["work"],
                ps["chapter"],
                ps["chapter_title"],
                ps["first_position"],
                ps["last_position"],
                json.dumps(ps["paragraph_ids"]),
                ps["text"],
            ),
        )
        con.execute(
            "INSERT INTO passages_fts (id, title, body) VALUES (?, ?, ?)",
            (ps["id"], normalize(title), normalize(ps["text"])),
        )
        if with_stems:
            con.execute(
                "INSERT INTO passages_stem_fts (id, title, body) VALUES (?, ?, ?)",
                (ps["id"], stem_text(title), stem_text(ps["text"])),
            )
    con.commit()
    con.close()
    return len(paragraphs), len(passages), with_stems


if __name__ == "__main__":
    # uso: python src/db.py [caminho_do_json]
    json_path = Path(
        sys.argv[1] if len(sys.argv) > 1 else "data/processed/paragraphs.json"
    )
    n_par, n_pas, with_stems = build_database(
        json_path, Path("data/processed/machado.db")
    )
    print(f"{n_par} parágrafos e {n_pas} passagens carregados")
    if not with_stems:
        print(
            "AVISO: snowballstemmer não está instalado; as variantes D e E ficam indisponíveis."
        )
        print(
            "       Instale com:  pip install snowballstemmer   e rode este script de novo."
        )

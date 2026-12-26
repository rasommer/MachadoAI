"""Ingere um PDF local de uma obra de Machado de Assis no corpus.

Coloque o PDF em data/raw/<work-id>/ e informe o mesmo código na opção --work-id:
  python src/ingest_local.py data/raw/QB/quincas_borba.pdf --work-id QB --title "Quincas Borba"

A extração usa os títulos de capítulo do PDF. Edições sem capítulos reconhecidos
precisam de tratamento específico antes de serem adicionadas ao corpus.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from extract import extract_pdf

ROOT = Path(__file__).resolve().parents[1]
PARAGRAPHS_PATH = ROOT / "data/processed/paragraphs.json"
WORK_ID_RE = re.compile(r"^[A-Z][A-Z0-9]{1,7}$")


def load_paragraphs(path: Path = PARAGRAPHS_PATH) -> list[dict]:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def save_paragraphs(paragraphs: list[dict], path: Path = PARAGRAPHS_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(paragraphs, ensure_ascii=False, indent=1), encoding="utf-8"
    )


def ingest_pdf(
    pdf_path: Path,
    *,
    work_id: str,
    title: str,
    paragraphs_path: Path = PARAGRAPHS_PATH,
    rebuild_db: bool = False,
    rebuild_embeddings: bool = False,
) -> int:
    if not WORK_ID_RE.fullmatch(work_id):
        raise ValueError("work-id deve ter de 2 a 8 letras/números maiúsculos")
    if not title.strip():
        raise ValueError("o título da obra não pode ser vazio")
    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError(f"arquivo não é PDF: {pdf_path}")
    if not pdf_path.is_file():
        raise FileNotFoundError(f"PDF não encontrado: {pdf_path}")

    paragraphs, report, *_ = extract_pdf(
        pdf_path, work_id=work_id, work_title=title.strip()
    )
    if not report["chapter_numbers"]:
        raise ValueError(
            f"nenhum capítulo reconhecido em {pdf_path.name}; "
            "esta edição precisa de um extrator específico"
        )
    if not paragraphs:
        raise ValueError(f"nenhum parágrafo extraído de {pdf_path.name}")

    existing = load_paragraphs(paragraphs_path)
    prefix = f"{work_id}-"
    retained = [p for p in existing if not p["id"].startswith(prefix)]
    ids = {p["id"] for p in retained}
    new_ids = [p["id"] for p in paragraphs]
    if len(new_ids) != len(set(new_ids)) or ids.intersection(new_ids):
        raise ValueError(f"IDs de parágrafo duplicados para a obra {work_id}")

    save_paragraphs([*retained, *paragraphs], paragraphs_path)
    print(
        f"[salvo] {title}: {len(paragraphs)} parágrafos; "
        f"{len(report['chapter_numbers'])} capítulos reconhecidos"
    )

    if rebuild_db or rebuild_embeddings:
        subprocess.run([sys.executable, "src/db.py"], cwd=ROOT, check=True)
    if rebuild_embeddings:
        subprocess.run([sys.executable, "src/embeddings.py"], cwd=ROOT, check=True)
    return len(paragraphs)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path, help="PDF local da obra")
    parser.add_argument("--work-id", required=True, help="código único, ex.: QB")
    parser.add_argument("--title", required=True, help="título da obra")
    parser.add_argument("--rebuild-db", action="store_true")
    parser.add_argument("--rebuild-embeddings", action="store_true")
    args = parser.parse_args()

    count = ingest_pdf(
        args.pdf,
        work_id=args.work_id,
        title=args.title,
        rebuild_db=args.rebuild_db,
        rebuild_embeddings=args.rebuild_embeddings,
    )
    print(f"concluído: {count} parágrafos adicionados")


if __name__ == "__main__":
    main()

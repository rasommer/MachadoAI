import json
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import ingest_local  # noqa: E402
from extract import build_paragraphs  # noqa: E402


def test_build_paragraphs_uses_work_metadata():
    paragraphs, _ = build_paragraphs(
        [["CAPÍTULO I", "TÍTULO", "Texto do capítulo."]],
        work_id="QB",
        work_title="Quincas Borba",
    )
    assert paragraphs == [
        {
            "id": "QB-001-p01",
            "work": "Quincas Borba",
            "chapter": 1,
            "chapter_title": "TÍTULO",
            "position": 1,
            "text": "Texto do capítulo.",
        }
    ]


def test_ingest_pdf_replaces_same_work_and_preserves_others(tmp_path, monkeypatch):
    pdf = tmp_path / "quincas_borba.pdf"
    pdf.write_bytes(b"%PDF")
    paragraphs_path = tmp_path / "paragraphs.json"
    paragraphs_path.write_text(
        json.dumps(
            [
                {"id": "DC-001-p01", "text": "Dom Casmurro"},
                {"id": "QB-001-p01", "text": "Old version"},
            ]
        ),
        encoding="utf-8",
    )
    extracted = [
        {
            "id": "QB-001-p01",
            "work": "Quincas Borba",
            "chapter": 1,
            "chapter_title": "O começo",
            "position": 1,
            "text": "Nova versão",
        }
    ]
    monkeypatch.setattr(
        ingest_local,
        "extract_pdf",
        Mock(
            return_value=(
                extracted,
                {"chapter_numbers": [1]},
                [],
                {},
                [],
                {},
            )
        ),
    )

    count = ingest_local.ingest_pdf(
        pdf,
        work_id="QB",
        title="Quincas Borba",
        paragraphs_path=paragraphs_path,
    )

    saved = json.loads(paragraphs_path.read_text(encoding="utf-8"))
    assert count == 1
    assert [p["id"] for p in saved] == ["DC-001-p01", "QB-001-p01"]
    assert saved[-1]["text"] == "Nova versão"


def test_ingest_pdf_rejects_pdf_without_recognized_chapters(tmp_path, monkeypatch):
    pdf = tmp_path / "no-chapters.pdf"
    pdf.write_bytes(b"%PDF")
    monkeypatch.setattr(
        ingest_local,
        "extract_pdf",
        Mock(return_value=([], {"chapter_numbers": []}, [], {}, [], {})),
    )

    with pytest.raises(ValueError, match="nenhum capítulo reconhecido"):
        ingest_local.ingest_pdf(
            pdf,
            work_id="QB",
            title="Quincas Borba",
            paragraphs_path=tmp_path / "paragraphs.json",
        )

import json
import sys
import zipfile
from collections import Counter
from pathlib import Path
from unittest.mock import Mock

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import extract  # noqa: E402
import ingest_local  # noqa: E402
from extract import build_paragraphs, print_report  # noqa: E402
from extract_epub import extract_epub  # noqa: E402
from db import build_passages  # noqa: E402


def write_epub(path):
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(
            "META-INF/container.xml",
            """<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
              <rootfiles><rootfile full-path="OEBPS/book.opf"/></rootfiles>
            </container>""",
        )
        archive.writestr(
            "OEBPS/book.opf",
            """<package xmlns="http://www.idpf.org/2007/opf">
              <manifest>
                <item id="one" href="one.xhtml" media-type="application/xhtml+xml"/>
                <item id="two" href="two.xhtml" media-type="application/xhtml+xml"/>
              </manifest>
              <spine><itemref idref="one"/><itemref idref="two"/></spine>
            </package>""",
        )
        archive.writestr(
            "OEBPS/one.xhtml",
            """<html xmlns="http://www.w3.org/1999/xhtml"><body>
              <h2>CAPÍTULO I</h2><p>Texto do primeiro capítulo.</p>
              <p>Segundo parágrafo.</p></body></html>""",
        )
        archive.writestr(
            "OEBPS/two.xhtml",
            """<html xmlns="http://www.w3.org/1999/xhtml"><body>
              <h2>CAPÍTULO II</h2><p>Texto do segundo capítulo.</p>
            </body></html>""",
        )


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


def test_extract_epub_reads_spine_chapters_and_paragraphs(tmp_path):
    epub = tmp_path / "book.epub"
    write_epub(epub)

    paragraphs, report = extract_epub(
        epub, work_id="QB", work_title="Quincas Borba"
    )

    assert report["chapter_numbers"] == [1, 2]
    assert [(p["id"], p["chapter"], p["text"]) for p in paragraphs] == [
        ("QB-001-p01", 1, "Texto do primeiro capítulo."),
        ("QB-001-p02", 1, "Segundo parágrafo."),
        ("QB-002-p01", 2, "Texto do segundo capítulo."),
    ]


def test_passages_do_not_cross_work_boundaries():
    paragraphs = [
        {
            "id": "DC-001-p01",
            "work": "Dom Casmurro",
            "chapter": 1,
            "chapter_title": "DO TÍTULO",
            "position": 1,
            "text": "Texto de Dom Casmurro.",
        },
        {
            "id": "QB-001-p01",
            "work": "Quincas Borba",
            "chapter": 1,
            "chapter_title": None,
            "position": 1,
            "text": "Texto de Quincas Borba.",
        },
    ]

    passages = build_passages(paragraphs)

    assert len(passages) == 2
    assert [passage["work"] for passage in passages] == [
        "Dom Casmurro",
        "Quincas Borba",
    ]


def test_ingest_epub_replaces_same_work_and_preserves_others(tmp_path):
    epub = tmp_path / "book.epub"
    write_epub(epub)
    paragraphs_path = tmp_path / "paragraphs.json"
    paragraphs_path.write_text(
        json.dumps(
            [
                {"id": "DC-001-p01", "text": "Dom Casmurro"},
                {"id": "QB-001-p01", "text": "Versão anterior"},
            ]
        ),
        encoding="utf-8",
    )

    count = ingest_local.ingest_epub(
        epub,
        work_id="QB",
        title="Quincas Borba",
        paragraphs_path=paragraphs_path,
    )

    saved = json.loads(paragraphs_path.read_text(encoding="utf-8"))
    assert count == 3
    assert [paragraph["id"] for paragraph in saved] == [
        "DC-001-p01",
        "QB-001-p01",
        "QB-001-p02",
        "QB-002-p01",
    ]
    assert saved[1]["text"] == "Texto do primeiro capítulo."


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
        Mock(return_value=([], {"chapter_numbers": []})),
    )

    with pytest.raises(ValueError, match="nenhum capítulo reconhecido"):
        ingest_local.ingest_pdf(
            pdf,
            work_id="QB",
            title="Quincas Borba",
            paragraphs_path=tmp_path / "paragraphs.json",
        )


def test_generic_pdf_extractor_returns_the_common_contract(monkeypatch, tmp_path):
    paragraphs = [{"id": "QB-001-p01", "text": "Texto."}]
    report = {"chapter_numbers": [1]}
    details = (paragraphs, report, [], Counter(), [], {})
    monkeypatch.setattr(
        extract, "extract_pdf_with_details", lambda *args, **kwargs: details
    )

    assert extract.extract_pdf(
        tmp_path / "book.pdf", work_id="QB", work_title="Quincas Borba"
    ) == (paragraphs, report)


def test_pdf_audit_does_not_assume_an_expected_chapter_count(capsys):
    report = {
        "front_matter": [],
        "merged_lowercase": 0,
        "merged_page_break": 0,
        "chapter_numbers": [1, 3],
        "tail": [],
    }
    info = {"pitch": 10, "gap_histogram": [], "x0_top": []}

    print_report(1, Counter(), report, [], [], info)

    output = capsys.readouterr().out
    assert "capítulos encontrados: 2" in output
    assert "faltando:" not in output


def test_pdf_audit_checks_gaps_when_expected_count_is_known(capsys):
    report = {
        "front_matter": [],
        "merged_lowercase": 0,
        "merged_page_break": 0,
        "chapter_numbers": [1, 3],
        "tail": [],
    }
    info = {"pitch": 10, "gap_histogram": [], "x0_top": []}

    print_report(1, Counter(), report, [], [], info, expected_chapters=3)

    assert "faltando: [2]" in capsys.readouterr().out

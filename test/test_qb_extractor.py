import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from works import qb  # noqa: E402


def test_qb_pdf_extractor_repairs_numbering_and_splits_indented_paragraphs(
    monkeypatch,
):
    lines = [(270, 0, "CAPÍTULO I")]
    lines.extend(
        [
            (85, 10, "RUBIÃO fitava a enseada."),
            (85, 20, "Continuação do primeiro parágrafo."),
            (121, 30, "Segundo parágrafo."),
            (85, 40, "Continuação do segundo parágrafo."),
        ]
    )
    for chapter in range(2, qb.CHAPTER_COUNT + 1):
        number = "CLXX IV" if chapter == 174 else qb._to_roman(chapter)
        lines.append((270, len(lines) * 10, f"CAPÍTULO {number}"))
        lines.append((85, len(lines) * 10, f"Texto do capítulo {chapter}."))

    monkeypatch.setattr(qb, "read_lines", lambda _: [lines])
    monkeypatch.setattr(qb, "estimate_pitch", lambda _: (10, []))

    paragraphs, report = qb.extract_pdf(
        Path("edicao.pdf"), work_id="QB", work_title="Quincas Borba"
    )

    assert report["chapter_numbers"] == list(range(1, 202))
    assert [paragraph["id"] for paragraph in paragraphs if paragraph["chapter"] == 1] == [
        "QB-001-p01",
        "QB-001-p02",
    ]
    assert paragraphs[0]["text"] == (
        "RUBIÃO fitava a enseada. Continuação do primeiro parágrafo."
    )
    assert paragraphs[1]["text"] == (
        "Segundo parágrafo. Continuação do segundo parágrafo."
    )
    chapter_174 = next(p for p in paragraphs if p["chapter"] == 174)
    assert chapter_174["chapter_title"] is None
    assert chapter_174["text"] == "Texto do capítulo 174."

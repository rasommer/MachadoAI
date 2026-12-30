import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from works import mpbc  # noqa: E402


def test_mpbc_pdf_extractor_handles_wrapped_titles_and_all_chapters(monkeypatch):
    lines = [(0, 0, "CAPÍTULO VIII citado na apresentação"), (0, 1, "1. Bibliografia")]
    for chapter in range(1, mpbc.CHAPTER_COUNT + 1):
        if chapter == 52:
            lines.extend(
                [
                    (0, len(lines) * 10, "52. O EMBRULHO"),
                    (0, len(lines) * 10, "MISTERIOSO"),
                ]
            )
        elif chapter == 53:
            lines.append((0, len(lines) * 10, "53. . . . . ."))
        elif chapter in (83, 110):
            lines.append((0, len(lines) * 10, f"{chapter}. 13"))
        else:
            lines.append((0, len(lines) * 10, f"{chapter}. CAPÍTULO {chapter}"))
        lines.append((0, len(lines) * 10, f"Texto do capítulo {chapter}."))
    lines.extend(
        [
            (0, len(lines) * 10, "FIM"),
            (0, len(lines) * 10, "Texto editorial que não deve ser ingerido."),
        ]
    )

    monkeypatch.setattr(mpbc, "read_lines", lambda _, sort=True: [lines])
    monkeypatch.setattr(mpbc, "estimate_pitch", lambda _: (10, []))

    paragraphs, report = mpbc.extract_pdf(
        Path("edicao.pdf"),
        work_id="MPBC",
        work_title="Memórias Póstumas de Brás Cubas",
    )

    assert report["chapter_numbers"] == list(range(1, 161))
    chapter_52 = [p for p in paragraphs if p["chapter"] == 52]
    assert chapter_52[0]["chapter_title"] == "O EMBRULHO MISTERIOSO"
    chapter_160 = [p for p in paragraphs if p["chapter"] == 160]
    assert "Texto editorial" not in " ".join(p["text"] for p in chapter_160)


def test_mpbc_pdf_extractor_rejects_incomplete_chapter_sequence(monkeypatch):
    lines = [
        (0, 0, "1. O TÍTULO"),
        (0, 10, "Texto."),
        (0, 20, "160. DAS NEGATIVAS"),
        (0, 30, "Texto final."),
        (0, 40, "FIM"),
    ]
    monkeypatch.setattr(mpbc, "read_lines", lambda _, sort=True: [lines])
    monkeypatch.setattr(mpbc, "estimate_pitch", lambda _: (10, []))

    with pytest.raises(ValueError, match="sequência esperada"):
        mpbc.extract_pdf(
            Path("edicao.pdf"),
            work_id="MPBC",
            work_title="Memórias Póstumas de Brás Cubas",
        )

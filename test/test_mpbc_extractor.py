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


def test_mpbc_pdf_extractor_handles_roman_headings_and_indented_paragraphs(
    monkeypatch,
):
    lines = []
    for chapter in range(1, mpbc.CHAPTER_COUNT + 1):
        roman = mpbc._to_roman(chapter)
        if chapter == 69:
            roman = "LIX"
        elif chapter == 131:
            roman = "CXI"
        lines.append((85, len(lines) * 10, f"CAPÍTULO {roman}"))
        title = {
            1: "ÓBITO DO AUTOR",
            6: "Chimène, qui l'eût dit? Rodrigue, qui l'eût cru?",
            10: "Naquele Dia...",
            37: "Enfim!",
            69: "UM GRÃO DE SANDKE",
            131: "DE UMA CALÚNIA",
        }.get(chapter, f"TÍTULO {chapter}")
        if chapter == 6:
            lines.append((500, len(lines) * 10, "6"))
        if chapter not in (83, 110):
            lines.append((85, len(lines) * 10, title))
        if chapter == 1:
            lines.extend(
                [
                    (85, len(lines) * 10, "Algum tempo hesitei."),
                    (121, len(lines) * 10, "Segundo parágrafo."),
                    (85, len(lines) * 10, "Continuação do segundo parágrafo."),
                ]
            )
        else:
            body_x = 121 if chapter in (83, 110) else 85
            lines.append((body_x, len(lines) * 10, f"Texto do capítulo {chapter}."))
    lines.extend(
        [
            (250, len(lines) * 10, "FIM"),
            (85, len(lines) * 10, "Texto editorial que não deve ser ingerido."),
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
    chapter_1 = [p for p in paragraphs if p["chapter"] == 1]
    assert chapter_1[0]["chapter_title"] == "ÓBITO DO AUTOR"
    assert chapter_1[0]["text"] == "Algum tempo hesitei."
    assert chapter_1[1]["text"] == (
        "Segundo parágrafo. Continuação do segundo parágrafo."
    )
    titles = {p["chapter"]: p["chapter_title"] for p in paragraphs}
    assert titles[6] == "Chimène, qui l'eût dit? Rodrigue, qui l'eût cru?"
    assert titles[10] == "Naquele Dia..."
    assert titles[37] == "Enfim!"
    assert titles[69] == "UM GRÃO DE SANDKE"
    assert titles[83] is None
    assert titles[110] is None
    assert titles[131] == "DE UMA CALÚNIA"
    assert "Texto editorial" not in " ".join(p["text"] for p in paragraphs)

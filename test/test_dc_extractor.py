import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from works import dc  # noqa: E402


def test_dc_pdf_extractor_repairs_numbering_and_unmarked_chapters(monkeypatch):
    lines = []
    for chapter in range(1, dc.CHAPTER_COUNT + 1):
        if chapter == 89:
            text = "Minha Mãe ficou perplexa quando lhe pedi para ir ao enterro."
            lines.append((0, len(lines) * 10, text))
            continue
        if chapter == 112:
            text = "Tal não faria Ezequiel. Não comporia bolas envenenadas."
            lines.append((0, len(lines) * 10, text))
            continue

        roman = dc._to_roman(chapter)
        if chapter == 16:
            roman = "VI"
        elif chapter == 33:
            roman = "XIXI"
        elif chapter == 72:
            roman = "LX"
        elif chapter == 101:
            roman = "CII"
        title = {
            16: "O ADMINISTRADOR INTERINO",
            33: "O PENTEADO",
            101: "NO CÉU",
        }.get(chapter, f"TÍTULO {chapter}")
        lines.append((0, len(lines) * 10, f"CAPÍTULO {roman} / {title}"))
        lines.append((0, len(lines) * 10, f"Texto do capítulo {chapter}."))

    monkeypatch.setattr(dc, "read_lines", lambda _: [lines])
    monkeypatch.setattr(dc, "estimate_pitch", lambda _: (10, []))

    paragraphs, report = dc.extract_pdf(
        Path("edicao.pdf"), work_id="DC", work_title="Dom Casmurro"
    )

    assert report["chapter_numbers"] == list(range(1, 149))
    assert [paragraph["id"] for paragraph in paragraphs] == [
        f"DC-{chapter:03d}-p01" for chapter in range(1, 149)
    ]
    titles = {paragraph["chapter"]: paragraph["chapter_title"] for paragraph in paragraphs}
    assert titles[16] == "O ADMINISTRADOR INTERINO"
    assert titles[33] == "O PENTEADO"
    assert titles[89] == "A RECUSA"
    assert titles[101] == "NO CÉU"
    assert titles[112] == "AS IMITAÇÕES DE EZEQUIEL"

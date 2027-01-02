import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from works import hel  # noqa: E402


ROMAN_CHAPTERS = [
    "I",
    "II",
    "III",
    "IV",
    "V",
    "VI",
    "VII",
    "VIII",
    "IX",
    "X",
    "XI",
    "XII",
    "XIII",
    "XIV",
    "XV",
    "XVI",
    "XVII",
    "XVIII",
    "XIX",
    "XX",
    "XXI",
    "XXII",
    "XXIII",
    "XXIV",
    "XXV",
    "XXVI",
    "XXVII",
    "XXVIII",
]


def test_helena_extractor_keeps_opening_text_and_filters_page_numbers(monkeypatch):
    pages = [
        [
            (0, 0, f"CAPÍTULO {roman}"),
            (0, 10, f"Opening {chapter} without punctuation"),
            (0, 30, f"continues chapter {chapter}."),
            (500, 40, str(chapter)),
        ]
        for chapter, roman in enumerate(ROMAN_CHAPTERS, start=1)
    ]
    monkeypatch.setattr(hel, "read_lines", lambda _: pages)
    monkeypatch.setattr(hel, "estimate_pitch", lambda _: (10, []))

    paragraphs, report = hel.extract_pdf(
        Path("helena.pdf"), work_id="HEL", work_title="Helena"
    )

    assert report["chapter_numbers"] == list(range(1, 29))
    assert len(paragraphs) == 28
    assert paragraphs[0]["chapter_title"] is None
    assert paragraphs[0]["text"] == (
        "Opening 1 without punctuation continues chapter 1."
    )


def test_helena_extractor_rejects_incomplete_chapter_sequence(monkeypatch):
    pages = [[(0, 0, "CAPÍTULO I"), (0, 10, "Texto.")]]
    monkeypatch.setattr(hel, "read_lines", lambda _: pages)
    monkeypatch.setattr(hel, "estimate_pitch", lambda _: (10, []))

    with pytest.raises(ValueError, match="esperados 28 capítulos em sequência"):
        hel.extract_pdf(Path("helena.pdf"), work_id="HEL", work_title="Helena")

"""PDF extractor for the selected Esaú e Jacó edition."""

from __future__ import annotations

from pathlib import Path

from extract import extract_pdf as extract_generic_pdf
from schemas import ExtractionReport, Paragraph

CHAPTER_COUNT = 121


def extract_pdf(
    source_path: Path, *, work_id: str, work_title: str
) -> tuple[list[Paragraph], ExtractionReport]:
    paragraphs, report = extract_generic_pdf(
        source_path, work_id=work_id, work_title=work_title
    )

    expected = list(range(1, CHAPTER_COUNT + 1))
    if report["chapter_numbers"] != expected:
        raise ValueError(
            f"esperados {CHAPTER_COUNT} capítulos em sequência; "
            f"encontrados {report['chapter_numbers']}"
        )

    for paragraph in paragraphs:
        title = paragraph["chapter_title"]
        if title is not None:
            paragraph["chapter_title"] = title.removeprefix("/").strip() or None

    return paragraphs, report

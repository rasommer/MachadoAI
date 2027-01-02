"""PDF extractor for the NEAD/UNAMA edition of Helena."""

from __future__ import annotations

from pathlib import Path

from extract import (
    PAGE_NUMBER_RE,
    build_paragraphs,
    estimate_pitch,
    group_page,
    read_lines,
    remove_headers_footers,
)
from schemas import ExtractionReport, Paragraph

CHAPTER_COUNT = 28


def extract_pdf(
    source_path: Path, *, work_id: str, work_title: str
) -> tuple[list[Paragraph], ExtractionReport]:
    source_pages = read_lines(source_path)
    # Footer numbers can merge with the last body line before block grouping.
    source_pages = [
        [line for line in page if not PAGE_NUMBER_RE.fullmatch(line[2])]
        for page in source_pages
    ]
    pitch, _ = estimate_pitch(source_pages)
    pages = [
        group_page(lines, pitch, infer_title_after_heading=False)
        for lines in source_pages
    ]
    pages, _ = remove_headers_footers(pages)
    paragraphs, report = build_paragraphs(
        pages,
        work_id=work_id,
        work_title=work_title,
        infer_missing_chapter_titles=False,
    )

    expected = list(range(1, CHAPTER_COUNT + 1))
    if report["chapter_numbers"] != expected:
        raise ValueError(
            f"esperados {CHAPTER_COUNT} capítulos em sequência; "
            f"encontrados {report['chapter_numbers']}"
        )
    chapters_with_text = {paragraph["chapter"] for paragraph in paragraphs}
    if chapters_with_text != set(expected):
        missing = sorted(set(expected) - chapters_with_text)
        raise ValueError(f"capítulos sem texto extraído: {missing}")

    return paragraphs, report

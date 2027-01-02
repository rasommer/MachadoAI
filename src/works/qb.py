"""PDF extractor for the current Quincas Borba edition."""

from __future__ import annotations

import re
from pathlib import Path

from extract import (
    CHAPTER_RE,
    build_paragraphs,
    estimate_pitch,
    group_page,
    read_lines,
    remove_headers_footers,
)
from schemas import ExtractionReport, Paragraph

CHAPTER_COUNT = 201
INDENT_OFFSET = 18
ROMAN_NUMERALS = (
    (100, "C"),
    (90, "XC"),
    (50, "L"),
    (40, "XL"),
    (10, "X"),
    (9, "IX"),
    (5, "V"),
    (4, "IV"),
    (1, "I"),
)
ROMAN_SUFFIX_RE = re.compile(r"^[IVXLCDM]+$", re.IGNORECASE)


def _to_roman(number: int) -> str:
    result = []
    for value, numeral in ROMAN_NUMERALS:
        count, number = divmod(number, value)
        result.extend([numeral] * count)
    return "".join(result)


def _mark_chapter_headings(
    pages: list[list[tuple[float, float, str]]],
) -> list[list[tuple[float, float, str]]]:
    marked_pages = []
    chapter_number = 0

    for lines in pages:
        marked_lines = []
        for x0, y0, text in lines:
            match = CHAPTER_RE.match(text) if len(text) <= 100 else None
            if match is None:
                marked_lines.append((x0, y0, text))
                continue

            chapter_number += 1
            title = match.group(2).strip()
            if ROMAN_SUFFIX_RE.fullmatch(title):
                title = ""
            heading = f"CAPÍTULO {_to_roman(chapter_number)} {title}".rstrip()
            marked_lines.append((x0, y0, heading))
        marked_pages.append(marked_lines)

    if chapter_number != CHAPTER_COUNT:
        raise ValueError(
            f"esperados {CHAPTER_COUNT} cabeçalhos de capítulo; "
            f"encontrados {chapter_number}"
        )
    return marked_pages


def extract_pdf(
    source_path: Path, *, work_id: str, work_title: str
) -> tuple[list[Paragraph], ExtractionReport]:
    source_pages = read_lines(source_path)
    pitch, _ = estimate_pitch(source_pages)
    source_pages = _mark_chapter_headings(source_pages)
    pages = [
        group_page(
            lines,
            pitch,
            indent_start_threshold=INDENT_OFFSET,
            infer_title_after_heading=False,
        )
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
            "capítulos reconhecidos fora da sequência esperada "
            f"({CHAPTER_COUNT}): {report['chapter_numbers']}"
        )
    return paragraphs, report

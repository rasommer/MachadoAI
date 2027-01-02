"""PDF extractor for the current Dom Casmurro edition."""

from __future__ import annotations

import unicodedata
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

CHAPTER_COUNT = 148
UNMARKED_CHAPTERS = (
    ("minha mae ficou perplexa quando lhe pedi para ir ao enterro", "A RECUSA"),
    ("tal nao faria ezequiel", "AS IMITAÇÕES DE EZEQUIEL"),
)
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


def _normalize(text: str) -> str:
    return "".join(
        char
        for char in unicodedata.normalize("NFD", text).casefold()
        if unicodedata.category(char) != "Mn"
    )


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
    unmarked_chapters = dict(UNMARKED_CHAPTERS)

    for lines in pages:
        marked_lines = []
        for x0, y0, text in lines:
            normalized = _normalize(text)
            missing_title = next(
                (
                    (start, title)
                    for start, title in unmarked_chapters.items()
                    if normalized.startswith(start)
                ),
                None,
            )
            if missing_title is not None:
                start, title = missing_title
                chapter_number += 1
                marked_lines.append(
                    (x0, y0, f"CAPÍTULO {_to_roman(chapter_number)} {title}")
                )
                del unmarked_chapters[start]
                marked_lines.append((x0, y0, text))
                continue

            match = CHAPTER_RE.match(text) if len(text) <= 100 else None
            if match is not None:
                chapter_number += 1
                title = match.group(2).strip().lstrip("/ ").strip()
                heading = f"CAPÍTULO {_to_roman(chapter_number)} {title}".rstrip()
                marked_lines.append((x0, y0, heading))
            else:
                marked_lines.append((x0, y0, text))
        marked_pages.append(marked_lines)

    if unmarked_chapters:
        raise ValueError(
            "inícios de capítulos sem cabeçalho não encontrados: "
            f"{sorted(unmarked_chapters)}"
        )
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
    pages = [group_page(lines, pitch) for lines in source_pages]
    pages, _ = remove_headers_footers(pages)
    paragraphs, report = build_paragraphs(
        pages, work_id=work_id, work_title=work_title
    )

    expected = list(range(1, CHAPTER_COUNT + 1))
    if report["chapter_numbers"] != expected:
        raise ValueError(
            "capítulos reconhecidos fora da sequência esperada "
            f"({CHAPTER_COUNT}): {report['chapter_numbers']}"
        )
    return paragraphs, report

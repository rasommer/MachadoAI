"""Extractor for the numbered-chapter PDF edition of Memórias Póstumas."""

from __future__ import annotations

import re
from pathlib import Path

from extract import (
    CHAPTER_RE,
    PAGE_NUMBER_RE,
    build_paragraphs,
    estimate_pitch,
    group_page,
    read_lines,
    remove_headers_footers,
)
from schemas import ExtractionReport, Paragraph

CHAPTER_COUNT = 160
TITLE_ALIGNMENT_TOLERANCE = 5
NUMBERED_HEADING_RE = re.compile(r"^\s*(\d{1,3})\.\s*(.*?)\s*$")
FINAL_CHAPTER_RE = re.compile(r"^CAP[ÍI]TULO\s+CLX\b", re.IGNORECASE)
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


def _is_chapter_heading(text: str) -> bool:
    match = NUMBERED_HEADING_RE.fullmatch(text)
    if match is None or not 1 <= int(match.group(1)) <= CHAPTER_COUNT:
        return False
    title = match.group(2).strip()
    return (
        title.isupper()
        or title.isdecimal()
        or bool(title) and set(title.replace(" ", "")) == {"."}
    )


def _to_roman(number: int) -> str:
    result = []
    for value, numeral in ROMAN_NUMERALS:
        count, number = divmod(number, value)
        result.extend([numeral] * count)
    return "".join(result)


def _mark_chapter_headings(lines: list[tuple]) -> list[tuple]:
    marked = []
    index = 0
    while index < len(lines):
        x0, y0, text = lines[index]
        match = NUMBERED_HEADING_RE.fullmatch(text)
        if match is None or not _is_chapter_heading(text):
            if len(text) <= 100 and CHAPTER_RE.match(text):
                marked.append((x0, y0, f"Referência: {text}"))
            else:
                marked.append(lines[index])
            index += 1
            continue

        number = int(match.group(1))
        title = match.group(2).strip()
        index += 1
        if index < len(lines):
            continuation = lines[index][2].strip()
            if len(continuation) > 1 and continuation.isupper():
                title = f"{title} {continuation}".strip()
                index += 1
        marked.append((x0, y0, f"CAPÍTULO {_to_roman(number)} {title}".rstrip()))
    return marked


def _mark_roman_chapter_headings(pages: list[list[tuple]]) -> list[list[tuple]]:
    marked_pages = []
    chapter_number = 0
    for lines in pages:
        marked = []
        line_index = 0
        while line_index < len(lines):
            x0, y0, text = lines[line_index]
            match = CHAPTER_RE.match(text) if len(text) <= 100 else None
            if match is None:
                marked.append(lines[line_index])
                line_index += 1
                continue

            chapter_number += 1
            title = match.group(2).strip()
            if title and set(title.upper()) <= set("IVXLCDM"):
                title = ""

            if not title:
                title_index = line_index + 1
                while (
                    title_index < len(lines)
                    and PAGE_NUMBER_RE.fullmatch(lines[title_index][2].strip())
                ):
                    title_index += 1
                if title_index < len(lines):
                    title_x, _, candidate = lines[title_index]
                    if (
                        abs(title_x - x0) < TITLE_ALIGNMENT_TOLERANCE
                        and not CHAPTER_RE.match(candidate)
                        and candidate.strip().upper() != "FIM"
                    ):
                        title = candidate.strip()
                        line_index = title_index + 1
                    else:
                        line_index = title_index
                else:
                    line_index = title_index
            else:
                line_index += 1

            marked.append(
                (x0, y0, f"CAPÍTULO {_to_roman(chapter_number)} {title}".rstrip())
            )
        marked_pages.append(marked)

    if chapter_number != CHAPTER_COUNT:
        raise ValueError(
            f"esperados {CHAPTER_COUNT} cabeçalhos de capítulo; "
            f"encontrados {chapter_number}"
        )
    return marked_pages


def _trim_after_final_marker(pages: list[list[tuple]]) -> list[list[tuple]]:
    final_chapter_seen = False
    for page_index, lines in enumerate(pages):
        for line_index, (_, _, text) in enumerate(lines):
            final_chapter_seen |= bool(FINAL_CHAPTER_RE.match(text))
            if final_chapter_seen and text.strip().upper() == "FIM":
                return [*pages[:page_index], lines[:line_index]]
    raise ValueError("marcador FIM não encontrado após o capítulo 160")


def extract_pdf(
    source_path: Path, *, work_id: str, work_title: str
) -> tuple[list[Paragraph], ExtractionReport]:
    source_pages = read_lines(source_path, sort=False)
    pitch, _ = estimate_pitch(source_pages)
    roman_heading_count = sum(
        1
        for lines in source_pages
        for _, _, text in lines
        if len(text) <= 100 and CHAPTER_RE.match(text)
    )
    roman_edition = roman_heading_count == CHAPTER_COUNT
    if roman_edition:
        source_pages = _mark_roman_chapter_headings(source_pages)
    else:
        source_pages = [_mark_chapter_headings(lines) for lines in source_pages]
    source_pages = _trim_after_final_marker(source_pages)
    pages = [
        group_page(
            lines,
            pitch,
            indent_start_threshold=18,
        )
        if roman_edition
        else group_page(lines, pitch)
        for lines in source_pages
    ]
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

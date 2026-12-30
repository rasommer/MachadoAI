from typing import TypedDict


class Paragraph(TypedDict):
    id: str
    work: str
    chapter: int
    chapter_title: str | None
    position: int
    text: str


class ExtractionReport(TypedDict):
    front_matter: list[str]
    merged_lowercase: int
    merged_page_break: int
    chapter_numbers: list[int]
    tail: list[str]


class PdfReadInfo(TypedDict):
    pitch: float
    gap_histogram: list[tuple[float, int]]
    x0_top: list[tuple[int, int]]

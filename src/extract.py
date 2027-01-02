"""Extrai os parágrafos de um PDF e gera data/processed/paragraphs.json.

Uso:  python src/extract.py "data/raw/DC/Dom Casmurro.pdf"
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path

from schemas import ExtractionReport, Paragraph, PdfReadInfo

WORK_ID = "DC"
WORK_TITLE = "Dom Casmurro"
EXPECTED_CHAPTERS = 148
GAP_FACTOR = 1.35  # espaço entre linhas > pitch * GAP_FACTOR => novo parágrafo

# "CAPÍTULO PRIMEIRO", "CAPÍTULO II", ... (com ou sem o título na mesma linha)
CHAPTER_RE = re.compile(
    r"^CAP[ÍI]TULO\s+(PRIMEIRO|[IVXLCDM]+)\b\s*(.*)$", re.IGNORECASE
)
PAGE_NUMBER_RE = re.compile(r"^[-–—\s]*\d{1,4}[-–—\s]*$")
TERMINAL = tuple('.!?…:;"”»’)—–')
ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}


def roman_to_int(s: str) -> int:
    s = s.upper()
    total = 0
    for i, ch in enumerate(s):
        value = ROMAN[ch]
        if i + 1 < len(s) and ROMAN[s[i + 1]] > value:
            total -= value
        else:
            total += value
    return total


def join_lines(text: str, hyphen_examples: list | None = None) -> str:
    """Junta as linhas de um bloco num parágrafo único.

    Linha terminando em hífen + próxima começando em minúscula: junta SEM espaço e
    MANTÉM o hífen ("cumprimentou-" + "me" -> "cumprimentou-me").
    """
    out = ""
    for line in text.split("\n"):
        line = line.strip()
        if not line:
            continue
        if out.endswith("-") and line[:1].islower():
            if hyphen_examples is not None:
                hyphen_examples.append(out[-15:] + line[:10])
            out += line
        else:
            out += (" " if out else "") + line
    return " ".join(out.split())


def read_lines(pdf_path: Path, *, sort: bool = True) -> list[list[tuple]]:
    """Cada página vira uma lista de linhas (x0, y0, texto), na ordem de leitura."""
    import pymupdf  # importado aqui para o resto do módulo poder ser testado sem PDF

    pages = []
    with pymupdf.open(pdf_path) as doc:
        for page in doc:
            lines = []
            for block in page.get_text("dict", sort=sort)["blocks"]:
                if block["type"] != 0:  # 0 = texto; ignora imagens
                    continue
                for line in block["lines"]:
                    text = "".join(span["text"] for span in line["spans"]).strip()
                    if text:
                        x0, y0 = line["bbox"][0], line["bbox"][1]
                        lines.append((x0, y0, text))
            pages.append(lines)
    return pages


def estimate_pitch(pages_lines: list[list[tuple]]) -> tuple[float, list]:
    """Distância vertical mais comum entre linhas consecutivas (= linhas do mesmo parágrafo)."""
    counts: Counter = Counter()
    for lines in pages_lines:
        for (_, y_a, _), (_, y_b, _) in zip(lines, lines[1:]):
            d = y_b - y_a
            if 0 < d < 60:
                counts[round(d * 2) / 2] += 1
    if not counts:
        return 14.0, []
    return counts.most_common(1)[0][0], counts.most_common(6)


def is_heading(text: str) -> bool:
    return len(text) <= 100 and bool(CHAPTER_RE.match(text))


def group_page(
    lines: list[tuple],
    pitch: float,
    hyphen_examples: list | None = None,
    *,
    indent_start_threshold: float | None = None,
    infer_title_after_heading: bool = True,
) -> list[str]:
    """Agrupa as linhas de uma página em parágrafos pelo espaço vertical entre elas.

    Títulos de capítulo e, opcionalmente, recuos de primeira linha formam blocos.
    """
    body_left = (
        min((x0 for x0, _, _ in lines if x0 < 160), default=None)
        if indent_start_threshold is not None
        else None
    )
    blocks: list[list[str]] = []
    current: list[str] = []
    prev_y = None
    force_break = False
    after_heading = False

    for x0, y0, text in lines:
        heading = is_heading(text)
        big_gap = prev_y is not None and (y0 - prev_y) > pitch * GAP_FACTOR
        indented_start = (
            indent_start_threshold is not None
            and body_left is not None
            and x0 >= body_left + indent_start_threshold
        )
        if current and (heading or force_break or big_gap or indented_start):
            blocks.append(current)
            current = []
        current.append(text)
        inline_title = heading and bool(CHAPTER_RE.match(text).group(2).strip())
        title_line = (
            infer_title_after_heading and after_heading and looks_like_title(text)
        )
        force_break = heading or title_line
        after_heading = heading and not inline_title
        prev_y = y0
    if current:
        blocks.append(current)
    return [join_lines("\n".join(b), hyphen_examples) for b in blocks]


def read_pages(
    pdf_path: Path, hyphen_examples: list | None = None
) -> tuple[list[list[str]], PdfReadInfo]:
    pages_lines = read_lines(pdf_path)
    pitch, gap_histogram = estimate_pitch(pages_lines)
    pages = [group_page(lines, pitch, hyphen_examples) for lines in pages_lines]
    x0_counts = Counter(round(x0) for lines in pages_lines for x0, _, _ in lines)
    info = {
        "pitch": pitch,
        "gap_histogram": gap_histogram,
        "x0_top": x0_counts.most_common(5),
    }
    return pages, info


def remove_headers_footers(pages: list[list[str]]) -> tuple[list[list[str]], Counter]:
    """Remove números de página e blocos curtos que se repetem em muitas páginas."""
    page_counts: Counter = Counter()
    for texts in pages:
        for t in {" ".join(t.lower().split()) for t in texts}:
            page_counts[t] += 1
    threshold = max(3, int(0.25 * len(pages)))

    removed: Counter = Counter()
    cleaned = []
    for texts in pages:
        kept = []
        for t in texts:
            key = " ".join(t.lower().split())
            is_number = bool(PAGE_NUMBER_RE.match(t))
            is_repeated = len(t) <= 80 and page_counts[key] >= threshold
            if is_number:
                removed["(número de página)"] += 1
            elif is_repeated:
                removed[t] += 1
            else:
                kept.append(t)
        cleaned.append(kept)
    return cleaned, removed


def looks_like_title(text: str) -> bool:
    return len(text) <= 80 and (text.isupper() or not text.endswith(TERMINAL))


def build_paragraphs(
    pages: list[list[str]],
    work_id: str = WORK_ID,
    work_title: str = WORK_TITLE,
    *,
    infer_missing_chapter_titles: bool = True,
) -> tuple[list[Paragraph], ExtractionReport]:
    report: ExtractionReport = {
        "front_matter": [],
        "merged_lowercase": 0,
        "merged_page_break": 0,
        "chapter_numbers": [],
        "tail": [],
    }
    paragraphs: list[Paragraph] = []
    chapter = None
    title = None
    awaiting_title = False
    chapter_paras: list[str] = []

    def close_chapter():
        for pos, text in enumerate(chapter_paras, start=1):
            paragraphs.append(
                Paragraph(
                    id=f"{work_id}-{chapter:03d}-p{pos:02d}",
                    work=work_title,
                    chapter=chapter,
                    chapter_title=title,
                    position=pos,
                    text=text,
                )
            )

    for page in pages:
        for i, text in enumerate(page):
            m = CHAPTER_RE.match(text) if len(text) <= 100 else None
            if m:
                if chapter is not None:
                    close_chapter()
                word = m.group(1).upper()
                chapter = 1 if word == "PRIMEIRO" else roman_to_int(word)
                report["chapter_numbers"].append(chapter)
                title = m.group(2).strip() or None
                awaiting_title = infer_missing_chapter_titles and title is None
                chapter_paras = []
                continue

            if chapter is None:
                report["front_matter"].append(text)
                continue

            if awaiting_title:
                awaiting_title = False
                if looks_like_title(text):
                    title = text
                    continue

            if chapter_paras:
                prev = chapter_paras[-1]
                lower_start = text[:1].islower()
                page_start_continues = i == 0 and not prev.endswith(TERMINAL)
                if lower_start or page_start_continues:
                    sep = "" if prev.endswith("-") and lower_start else " "
                    chapter_paras[-1] = prev + sep + text
                    report["merged_page_break" if i == 0 else "merged_lowercase"] += 1
                    continue
            chapter_paras.append(text)

    if chapter is not None:
        if chapter_paras and chapter_paras[-1].strip().upper() == "FIM":
            chapter_paras.pop()  # marca de fim do livro, não faz parte do capítulo
        close_chapter()
    report["tail"] = [p["text"][:100] for p in paragraphs[-3:]]
    return paragraphs, report


def extract_pdf_with_details(
    pdf_path: Path,
    work_id: str = WORK_ID,
    work_title: str = WORK_TITLE,
) -> tuple[
    list[Paragraph],
    ExtractionReport,
    list[list[str]],
    Counter,
    list[str],
    PdfReadInfo,
]:
    hyphen_examples: list = []
    pages, info = read_pages(pdf_path, hyphen_examples)
    pages_clean, removed = remove_headers_footers(pages)
    paragraphs, report = build_paragraphs(
        pages_clean, work_id=work_id, work_title=work_title
    )
    return paragraphs, report, pages_clean, removed, hyphen_examples, info


def extract_pdf(
    pdf_path: Path,
    work_id: str = WORK_ID,
    work_title: str = WORK_TITLE,
) -> tuple[list[Paragraph], ExtractionReport]:
    paragraphs, report, *_ = extract_pdf_with_details(
        pdf_path, work_id=work_id, work_title=work_title
    )
    return paragraphs, report


def print_report(
    n_pages: int,
    removed: Counter[str],
    report: ExtractionReport,
    paragraphs: list[Paragraph],
    hyphen_examples: list[str],
    info: PdfReadInfo,
    expected_chapters: int | None = None,
):
    nums = report["chapter_numbers"]
    lengths = sorted(len(p["text"]) for p in paragraphs)
    per_chapter = Counter(p["chapter"] for p in paragraphs)
    print(f"\npáginas: {n_pages}")
    print(
        f"\nespaçamento típico entre linhas: {info['pitch']} pt "
        f"(novo parágrafo se > {info['pitch'] * GAP_FACTOR:.1f} pt)"
    )
    print("   distâncias mais comuns (pt → nº de linhas):", info["gap_histogram"])
    print("   posições x0 mais comuns (pt → nº de linhas):", info["x0_top"])
    print("\nremovidos como cabeçalho/rodapé (texto → ocorrências):")
    for text, n in removed.most_common(8):
        print(f"   {n:4d}  {text[:70]!r}")
    print(f"\nblocos antes do 1º capítulo (descartados): {len(report['front_matter'])}")
    for t in report["front_matter"][:4]:
        print("   ", t[:110])
    if expected_chapters is None:
        print(f"\ncapítulos encontrados: {len(nums)}")
    else:
        print(
            f"\ncapítulos encontrados: {len(nums)} (esperado {expected_chapters})"
        )
        missing = sorted(set(range(1, expected_chapters + 1)) - set(nums))
        print("   faltando:", missing or "nenhum")
    print(
        "   repetidos:",
        sorted(n for n, c in Counter(nums).items() if c > 1) or "nenhum",
    )
    print(
        "   fora de ordem:",
        [(a, b) for a, b in zip(nums, nums[1:]) if b != a + 1][:5] or "nenhum",
    )
    print(f"\nparágrafos: {len(paragraphs)}")
    if lengths:
        print(
            f"   tamanho (caracteres): mínimo {lengths[0]}, mediana {lengths[len(lengths) // 2]}, "
            f"máximo {lengths[-1]}"
        )
    print(
        f"   parágrafos com mais de 2000 caracteres: {sum(1 for n in lengths if n > 2000)}"
    )
    print(
        f"   capítulos com um único parágrafo: {sum(1 for c in per_chapter.values() if c == 1)}"
    )
    print(f"   juntados por quebra de página:      {report['merged_page_break']}")
    print(
        f"   juntados por minúscula NO MEIO da página (suspeito): {report['merged_lowercase']}"
    )
    print(
        f"   junções por hífen no fim da linha: {len(hyphen_examples)} → ex.: {hyphen_examples[:6]}"
    )
    print("\nprimeiros parágrafos:")
    for p in paragraphs[:4]:
        print(f"   [{p['id']}] ({p['chapter_title']}) {p['text'][:90]}")
    print("\núltimos parágrafos:")
    for t in report["tail"]:
        print("   ", t)


def main():
    pdf_path = Path(sys.argv[1])
    from works import get_extractor

    work_extractor = get_extractor(WORK_ID, "pdf")
    if work_extractor is None:
        paragraphs, report, pages_clean, removed, hyphen_examples, info = (
            extract_pdf_with_details(pdf_path)
        )
        print_report(
            len(pages_clean),
            removed,
            report,
            paragraphs,
            hyphen_examples,
            info,
            expected_chapters=EXPECTED_CHAPTERS,
        )
    else:
        paragraphs, report = work_extractor(
            pdf_path, work_id=WORK_ID, work_title=WORK_TITLE
        )
        print(
            f"\ncapítulos encontrados: {len(report['chapter_numbers'])} "
            f"(esperado {EXPECTED_CHAPTERS})"
        )
        print(f"\nparágrafos: {len(paragraphs)}")

    out = Path("data/processed/paragraphs.json")
    out.write_text(
        json.dumps(paragraphs, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print(f"\nsalvo em {out}")


if __name__ == "__main__":
    main()

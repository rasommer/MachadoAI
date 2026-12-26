"""Compara um texto extraído por outra ferramenta (ex.: MarkItDown) com o paragraphs.json.

Uso:  python src/compare_extraction.py data/processed/domCasmurro.markitdown.md

Mostra: capítulos encontrados no outro texto, diferença de vocabulário (palavras que só um
dos lados tem) e quantos "cortes" suspeitos de página existem no outro texto.
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path

from extract import CHAPTER_RE, EXPECTED_CHAPTERS, roman_to_int
from textnorm import normalize

PARAGRAPHS = Path("data/processed/paragraphs.json")


def word_counts(text: str) -> Counter:
    return Counter(normalize(text).split())


def main():
    other = Path(sys.argv[1]).read_text(encoding="utf-8")
    paragraphs = json.loads(PARAGRAPHS.read_text(encoding="utf-8"))

    # 1) capítulos no outro texto
    numbers = []
    for line in other.splitlines():
        m = CHAPTER_RE.match(line.strip())
        if m and len(line.strip()) <= 100:
            word = m.group(1).upper()
            numbers.append(1 if word == "PRIMEIRO" else roman_to_int(word))
    missing = sorted(set(range(1, EXPECTED_CHAPTERS + 1)) - set(numbers))
    print(
        f"capítulos no outro texto: {len(numbers)} (esperado {EXPECTED_CHAPTERS}); faltando: {missing or 'nenhum'}"
    )

    # 2) vocabulário: só do capítulo 1 em diante, para ignorar capa e créditos
    first = re.search(
        r"^\s*CAP[ÍI]TULO\s+PRIMEIRO", other, re.MULTILINE | re.IGNORECASE
    )
    body = other[first.start() :] if first else other
    body = re.sub(r"\bFIM\s*$", "", body.strip())
    # tira só "CAPÍTULO <número>" dos títulos de capítulo (nosso lado não tem essas palavras)
    body = re.sub(
        r"^\s*CAP[ÍI]TULO\s+(PRIMEIRO|[IVXLCDM]+)\b",
        "",
        body,
        flags=re.MULTILINE | re.IGNORECASE,
    )
    a = word_counts(body)
    b = word_counts(" ".join(p["text"] for p in paragraphs))
    # os títulos dos capítulos estão no outro texto; inclui os nossos (um por capítulo:
    # há títulos repetidos, como "OLHOS DE RESSACA" nos capítulos 32 e 123)
    titles = {p["chapter"]: p["chapter_title"] or "" for p in paragraphs}
    b.update(word_counts(" ".join(titles.values())))
    print(
        f"\npalavras: outro texto = {sum(a.values())}, paragraphs.json (com títulos) = {sum(b.values())}"
    )
    only_other = a - b
    only_ours = b - a
    print(
        f"diferença: {sum(only_other.values())} ocorrências só no outro texto, "
        f"{sum(only_ours.values())} só no nosso"
    )
    print("  só no outro texto:", only_other.most_common(15))
    print("  só no nosso:      ", only_ours.most_common(15))

    # 3) cortes de página no outro texto
    blocks = [b_.strip() for b_ in re.split(r"\n\s*\n", body) if b_.strip()]
    lowercase_starts = sum(1 for b_ in blocks if b_[:1].islower())
    triple = len(re.findall(r"\n[ \t]*\n[ \t]*\n", body))
    print(
        f"\nblocos separados por linha em branco: {len(blocks)} (nossos parágrafos: {len(paragraphs)})"
    )
    print(
        f"blocos que começam em minúscula (parágrafo cortado por quebra de página): {lowercase_starts}"
    )
    print(f"ocorrências de 2+ linhas em branco seguidas: {triple}")


if __name__ == "__main__":
    main()

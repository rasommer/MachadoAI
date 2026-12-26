"""Registra em data/errata.json erros de digitação conhecidos da FONTE do texto.

O paragraphs.json NUNCA é alterado: a errata fica ao lado, para a citação continuar fiel à fonte
e a correção poder ser aplicada (ou não) depois.

Uso:
  python src/make_errata.py          # procura os trechos de KNOWN e atualiza data/errata.json
  python src/make_errata.py --scan   # lista candidatos a novos erros (só mostra, não grava)
"""

import hashlib
import json
import re
import sys
from pathlib import Path

PARAGRAPHS = Path("data/processed/paragraphs.json")
ERRATA = Path("data/errata.json")

# (trecho exatamente como está na fonte, correção sugerida)
KNOWN = [
    ("vencê-1as", "vencê-las"),
    ("senti-me me cansado", "senti-me cansado"),
    ("se possa acha obra", "se possa achar obra"),
    ("as maneira da filha", "as maneiras da filha"),
]

HYPHENS = "-\u2010\u2011\u2012\u2013"


def flexible_pattern(snippet: str) -> re.Pattern:
    """Tolera variações de espaço, de tipo de hífen e de caixa na busca."""
    parts = []
    for ch in snippet:
        if ch.isspace():
            parts.append(r"\s+")
        elif ch in HYPHENS:
            parts.append(f"[{HYPHENS}]")
        else:
            parts.append(re.escape(ch))
    return re.compile("".join(parts), re.IGNORECASE)


def context(text: str, start: int, end: int, width: int = 40) -> str:
    left = "…" if start > width else ""
    right = "…" if end + width < len(text) else ""
    return f"{left}{text[max(0, start - width) : end + width]}{right}"


def find_known(paragraphs, snippet: str, fix: str) -> list[dict]:
    found = []
    pattern = flexible_pattern(snippet)
    for p in paragraphs:
        m = pattern.search(p["text"])
        if m:
            found.append(
                {
                    "id": p["id"],
                    "texto_original": m.group(0),
                    "correcao_sugerida": fix,
                }
            )
    return found


def update_errata(paragraphs) -> None:
    raw_errata = ERRATA.read_text(encoding="utf-8") if ERRATA.exists() else ""
    existing = json.loads(raw_errata) if raw_errata.strip() else []
    keys = {(e["id"], e["texto_original"]) for e in existing}
    added = 0
    for snippet, fix in KNOWN:
        records = find_known(paragraphs, snippet, fix)
        if not records:
            print(f"NÃO ENCONTRADO: {snippet!r}")
            continue
        for rec in records:
            if (rec["id"], rec["texto_original"]) in keys:
                print(f"já registrado:  {rec['id']}  {rec['texto_original']!r}")
                continue
            existing.append(rec)
            keys.add((rec["id"], rec["texto_original"]))
            added += 1
            print(
                f"registrado:     {rec['id']}  {rec['texto_original']!r} -> {rec['correcao_sugerida']!r}"
            )
    ERRATA.write_text(
        json.dumps(existing, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"\n{added} novo(s); {len(existing)} no total em {ERRATA}")


WORD_WITH_DIGIT = re.compile(
    r"\b(?=\w*[^\W\d_])(?=\w*\d)\w+\b"
)  # letras e dígitos na mesma palavra
REPEATED_WORD = re.compile(r"\b(\w+)\s+\1\b", re.IGNORECASE)  # "me me", "de de"


def scan(paragraphs) -> None:
    print("Candidatos a erro (confira no texto antes de registrar):\n")
    n = 0
    for p in paragraphs:
        for label, rx in (
            ("dígito no meio da palavra", WORD_WITH_DIGIT),
            ("palavra repetida", REPEATED_WORD),
        ):
            for m in rx.finditer(p["text"]):
                n += 1
                print(
                    f"[{p['id']}] {label}: {m.group(0)!r}\n    {context(p['text'], m.start(), m.end())}"
                )
    print(f"\n{n} candidato(s).")


def main():
    raw = PARAGRAPHS.read_bytes()
    paragraphs = json.loads(raw.decode("utf-8"))
    if "--scan" in sys.argv[1:]:
        scan(paragraphs)
    else:
        update_errata(paragraphs)
    # garantia: este script não escreve no paragraphs.json
    assert (
        hashlib.sha256(PARAGRAPHS.read_bytes()).digest() == hashlib.sha256(raw).digest()
    )


if __name__ == "__main__":
    main()

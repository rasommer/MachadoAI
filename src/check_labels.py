"""Confere o gabarito de eval/questions.json contra o texto real do livro.

Para cada pergunta com "keywords", mostra:
  - cada capítulo do gabarito, com o título e se contém alguma palavra-chave ("ok" ou "SUSPEITO");
  - capítulos que contêm as palavras-chave mas NÃO estão no gabarito (candidatos que faltam).
Isso não prova que o gabarito está certo, mas pega números de capítulo errados.

Uso:  python src/check_labels.py
"""

import json
from collections import defaultdict
from pathlib import Path

from textnorm import normalize

PARAGRAPHS = Path("data/processed/paragraphs.json")
QUESTIONS = Path("eval/questions.json")
DEFAULT_WORK = "Dom Casmurro"


def main():
    paragraphs = json.loads(PARAGRAPHS.read_text(encoding="utf-8"))
    titles, texts = {}, defaultdict(str)
    for p in paragraphs:
        key = (p["work"], p["chapter"])
        titles[key] = p["chapter_title"]
        texts[key] += " " + normalize(p["text"])
    texts = {key: f"{normalize(titles[key] or '')} {text}" for key, text in texts.items()}

    suspects = 0
    for q in json.loads(QUESTIONS.read_text(encoding="utf-8")):
        work = q.get("work", DEFAULT_WORK)
        labeled = q.get("relevant_chapters") or []
        keywords = [normalize(k) for k in q.get("keywords", [])]
        print(f"\n{q['question']}")
        if not labeled:
            print("   (sem gabarito)")
            continue
        for ch in labeled:
            key = (work, ch)
            if key not in texts:
                print(f"   cap. {ch}: NÃO EXISTE no livro extraído")
                suspects += 1
                continue
            hits = [k for k in keywords if k in texts[key]]
            status = "ok" if hits or not keywords else "SUSPEITO"
            suspects += status == "SUSPEITO"
            print(f"   cap. {ch:3d} ({titles[key]}): {status} {hits if hits else ''}")
        if keywords:
            missing = [
                chapter
                for (candidate_work, chapter), text in sorted(texts.items())
                if candidate_work == work
                and chapter not in labeled
                and any(k in text for k in keywords)
            ]
            if missing:
                shown = missing[:20]
                more = f" (+{len(missing) - 20})" if len(missing) > 20 else ""
                print(
                    f"   contêm a palavra-chave mas não estão no gabarito: {shown}{more}"
                )
    print(f"\nTotal de capítulos suspeitos: {suspects}")


if __name__ == "__main__":
    main()

"""Compara as variantes de busca no nível do capítulo (Hit@5, Hit@10, MRR e Recall@10).

Uso:  python src/evaluate.py              # tabela comparando todas as variantes
      python src/evaluate.py --detail E   # mostra também, por pergunta, o que a variante E retornou
Lê eval/questions.json:
  [{"question": "...", "relevant_chapters": [32, 43], "note": "opcional"}, ...]
Perguntas com "relevant_chapters" vazio são ignoradas.
O campo opcional "work" identifica a obra; por padrão, usa "Dom Casmurro".
"""

import json
import sys
from pathlib import Path

from search import VARIANTS, VariantUnavailable, search

QUESTIONS_PATH = Path("eval/questions.json")
DEFAULT_WORK = "Dom Casmurro"
K = 10


def run_variant(questions, variant):
    """Devolve (ranks, recalls, linhas): rank do 1º capítulo relevante (ou None) por pergunta."""
    ranks, recalls, detail = [], [], []
    for q in questions:
        rows = search(q["question"], limit=K, variant=variant)
        relevant = {
            (q.get("work", DEFAULT_WORK), chapter)
            for chapter in q["relevant_chapters"]
        }
        rank = next(
            (
                i
                for i, r in enumerate(rows, 1)
                if (r["work"], r["chapter"]) in relevant
            ),
            None,
        )
        ranks.append(rank)
        returned = {(r["work"], r["chapter"]) for r in rows}
        recalls.append(len(returned & relevant) / len(relevant))
        detail.append([r["chapter"] for r in rows])
    return ranks, recalls, detail


def metrics(ranks, recalls):
    n = len(ranks)
    return {
        "Hit@5": sum(1 for r in ranks if r and r <= 5) / n,
        "Hit@10": sum(1 for r in ranks if r) / n,
        "MRR": sum(1 / r for r in ranks if r) / n,
        "Recall@10": sum(recalls) / n,
    }


def main():
    args = sys.argv[1:]
    detail_variant = (
        args[1].upper() if len(args) >= 2 and args[0] == "--detail" else None
    )

    items = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    labeled = [q for q in items if q.get("relevant_chapters")]
    if not labeled:
        print("Nenhuma pergunta com relevant_chapters preenchido.")
        return

    results, details = {}, {}
    for key in VARIANTS:
        try:
            ranks, recalls, det = run_variant(labeled, key)
        except VariantUnavailable as e:
            print(f"(variante {key} ignorada: {e})")
            continue
        results[key] = (ranks, metrics(ranks, recalls))
        details[key] = det

    keys = list(results)
    print(
        "\nPosição do 1º capítulo relevante por pergunta ('-' = não apareceu nos 10 primeiros):"
    )
    print("  #  " + "  ".join(f"{k:>2}" for k in keys) + "   pergunta")
    for i, q in enumerate(labeled):
        cells = "  ".join(f"{(results[k][0][i] or '-')!s:>2}" for k in keys)
        print(f"{i + 1:3d}  {cells}   {q['question'][:62]}")

    print(f"\n{'variante':38s} {'Hit@5':>6} {'Hit@10':>7} {'MRR':>6} {'Recall@10':>10}")
    for k in keys:
        m = results[k][1]
        print(
            f"{k + ' ' + VARIANTS[k]['label']:38s} {m['Hit@5']:6.2f} {m['Hit@10']:7.2f} "
            f"{m['MRR']:6.2f} {m['Recall@10']:10.2f}"
        )
    print(
        f"\n({len(labeled)} perguntas avaliadas, {len(items) - len(labeled)} sem gabarito)"
    )

    if detail_variant in details:
        print(
            f"\nDetalhe da variante {detail_variant} (capítulos retornados, em ordem):"
        )
        for q, chapters in zip(labeled, details[detail_variant]):
            print(f"  {q['question'][:60]:60s} -> {chapters}")


if __name__ == "__main__":
    main()

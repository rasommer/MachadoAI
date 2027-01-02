"""Compara as variantes de busca no nível do capítulo (Hit@5, Hit@10, MRR e Recall@10).

Uso:  python src/evaluate.py              # tabela comparando todas as variantes
      python src/evaluate.py --detail E   # mostra também, por pergunta, o que a variante E retornou
      python src/evaluate.py --work "Quincas Borba"  # avalia só essa obra
Lê eval/questions.json:
  [{"question": "...", "relevant_chapters": [32, 43], "note": "opcional"}, ...]
Perguntas com "relevant_chapters" vazio são ignoradas.
O campo opcional "work" identifica a obra; por padrão, usa "Dom Casmurro".
"""

import argparse
import json
from pathlib import Path

from search import VARIANTS, VariantUnavailable, search

QUESTIONS_PATH = Path("eval/questions.json")
DEFAULT_WORK = "Dom Casmurro"
K = 10


def run_variant(questions, variant):
    """Devolve (ranks, recalls, linhas): rank do 1º capítulo relevante (ou None) por pergunta."""
    ranks, recalls, detail = [], [], []
    for q in questions:
        rows = search(
            q["question"],
            limit=K,
            variant=variant,
            work=q.get("work", DEFAULT_WORK),
        )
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


def filter_labeled_questions(items, work: str | None = None) -> list[dict]:
    labeled = [q for q in items if q.get("relevant_chapters")]
    if work is None:
        return labeled
    normalized_work = work.casefold()
    return [
        q
        for q in labeled
        if q.get("work", DEFAULT_WORK).casefold() == normalized_work
    ]


def main(argv: list[str] | None = None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--detail", type=str.upper, choices=VARIANTS, help="mostrar os capítulos retornados"
    )
    parser.add_argument(
        "--work", help="avaliar apenas uma obra, pelo nome, por exemplo 'Quincas Borba'"
    )
    args = parser.parse_args(argv)

    items = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    labeled = filter_labeled_questions(items, args.work)
    if not labeled:
        if args.work:
            raise SystemExit(f"Nenhuma pergunta rotulada para a obra {args.work!r}.")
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
    if args.work:
        print(f"\nObra avaliada: {args.work}")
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
    unlabeled_count = sum(not q.get("relevant_chapters") for q in items)
    print(
        f"\n({len(labeled)} perguntas avaliadas; "
        f"{unlabeled_count} sem gabarito no conjunto)"
    )

    if args.detail in details:
        print(
            f"\nDetalhe da variante {args.detail} (capítulos retornados, em ordem):"
        )
        for q, chapters in zip(labeled, details[args.detail]):
            print(f"  {q['question'][:60]:60s} -> {chapters}")


if __name__ == "__main__":
    main()

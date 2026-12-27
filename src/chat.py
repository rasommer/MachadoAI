"""Chat de linha de comando sobre o corpus com o LLM escolhido por configuração.

Uso:
  python src/chat.py                        # modo interativo
  python src/chat.py "ciúme de Bentinho"    # pergunta única
  python src/chat.py --variant C --limit 5
  python src/chat.py --summarize "como surge o ciúme de Bentinho?"
"""

from __future__ import annotations

import sys

from llm import LLMError, get_llm
from rag import CitationValidationError, answer
from search import VariantUnavailable
from summarize import is_broad_question


def show_answer(result: dict) -> None:
    print("\n" + result["answer"] + "\n")
    if result["sources"]:
        print("Fontes:")
        for s in result["sources"]:
            print(
                f"  [{s['id']}] {s.get('work', '')}, "
                f"cap. {s['chapter']} ({s['chapter_title']})"
            )
    print()


def repl(variant: str | None, limit: int, summarize: bool = False) -> None:
    llm = get_llm()
    print(f"LLM: {llm.describe()} | busca: variante {variant or 'padrão'}, top {limit}")
    if summarize:
        print("Modo: resumo automático para perguntas amplas")
    print("Digite 'sair' para encerrar.\n")
    while True:
        try:
            question = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not question or question.lower() in {"sair", "exit", "quit"}:
            break
        try:
            show_answer(
                answer(
                    question,
                    limit=limit,
                    variant=variant,
                    summarize=summarize or is_broad_question(question),
                    llm=llm,
                )
            )
        except (CitationValidationError, LLMError, VariantUnavailable) as exc:
            print(f"[erro] {exc}")


def main(argv: list[str] | None = None) -> None:
    argv = list(sys.argv[1:] if argv is None else argv)
    variant, limit, rest = None, 10, []
    summarize = False
    it = iter(argv)
    for arg in it:
        if arg == "--variant":
            variant = next(it, None)
        elif arg == "--limit":
            limit = int(next(it, "5"))
        elif arg == "--summarize":
            summarize = True
        else:
            rest.append(arg)

    if not rest:
        repl(variant, limit, summarize=summarize)
        return

    if not summarize:
        summarize = is_broad_question(" ".join(rest))
    try:
        llm = get_llm()
        show_answer(
            answer(
                " ".join(rest),
                limit=limit,
                variant=variant,
                summarize=summarize,
                llm=llm,
            )
        )
    except (CitationValidationError, LLMError, VariantUnavailable) as exc:
        print(f"[erro] {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()

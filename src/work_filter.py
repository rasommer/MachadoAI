from collections.abc import Sequence
from typing import TypeAlias

WorkSelection: TypeAlias = str | Sequence[str] | None


def work_filter_expression(
    selection: WorkSelection, column: str = "p.work"
) -> tuple[str | None, tuple[str, ...]]:
    if selection is None:
        return None, ()

    if isinstance(selection, str):
        works = (selection.strip(),)
    elif isinstance(selection, Sequence):
        if any(not isinstance(name, str) for name in selection):
            raise TypeError("work names must be strings")
        works = tuple(dict.fromkeys(name.strip() for name in selection))
    else:
        raise TypeError("work selection must be a string or a sequence of strings")

    if not works or any(not work for work in works):
        raise ValueError("work selection must contain at least one non-empty name")

    if len(works) == 1:
        return f"{column} = ?", works

    placeholders = ", ".join("?" for _ in works)
    return f"{column} IN ({placeholders})", works

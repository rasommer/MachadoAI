"""Optional work-specific ingestion overrides."""

from __future__ import annotations

from collections.abc import Callable
from importlib import import_module

from schemas import ExtractionReport, Paragraph

Extractor = Callable[..., tuple[list[Paragraph], ExtractionReport]]


def get_extractor(work_id: str, file_type: str) -> Extractor | None:
    """Return an optional ``src/works/<work_id_lower>.py`` format extractor."""
    module_name = f"{__name__}.{work_id.lower()}"
    try:
        module = import_module(module_name)
    except ModuleNotFoundError as exc:
        if exc.name == module_name:
            return None
        raise

    extractor = getattr(module, f"extract_{file_type}", None)
    if extractor is not None and not callable(extractor):
        raise TypeError(f"{module_name}.extract_{file_type} must be callable")
    return extractor

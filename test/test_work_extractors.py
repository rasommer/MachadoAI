import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import works  # noqa: E402


def test_missing_work_module_uses_generic_extractor(monkeypatch):
    def import_missing(module_name):
        raise ModuleNotFoundError(name=module_name)

    monkeypatch.setattr(works, "import_module", import_missing)

    assert works.get_extractor("QB", "pdf") is None


def test_work_module_can_override_pdf_format(monkeypatch):
    custom_extractor = lambda **kwargs: ([], {})
    module = type("WorkModule", (), {"extract_pdf": custom_extractor})
    monkeypatch.setattr(works, "import_module", lambda module_name: module)

    assert works.get_extractor("QB", "pdf") is custom_extractor
    assert works.get_extractor("QB", "txt") is None


def test_dom_casmurro_pdf_uses_work_specific_extractor():
    from works import dc

    assert works.get_extractor("DC", "pdf") is dc.extract_pdf


def test_quincas_borba_pdf_uses_work_specific_extractor():
    from works import qb

    assert works.get_extractor("QB", "pdf") is qb.extract_pdf


def test_esau_e_jaco_pdf_uses_work_specific_extractor():
    from works import ej

    assert works.get_extractor("EJ", "pdf") is ej.extract_pdf


def test_helena_pdf_uses_work_specific_extractor():
    from works import hel

    assert works.get_extractor("HEL", "pdf") is hel.extract_pdf


def test_esau_e_jaco_extractor_cleans_heading_separator(monkeypatch, tmp_path):
    from works import ej

    paragraphs = [
        {
            "id": "EJ-001-p01",
            "work": "Esaú e Jacó",
            "chapter": 1,
            "chapter_title": "/ COUSAS FUTURAS!",
            "position": 1,
            "text": "Texto.",
        },
        {
            "id": "EJ-121-p01",
            "work": "Esaú e Jacó",
            "chapter": 121,
            "chapter_title": "/ ÚLTIMO",
            "position": 1,
            "text": "Fim.",
        },
    ]
    report = {"chapter_numbers": list(range(1, ej.CHAPTER_COUNT + 1))}
    monkeypatch.setattr(
        ej, "extract_generic_pdf", lambda *args, **kwargs: (paragraphs, report)
    )

    extracted, actual_report = ej.extract_pdf(
        tmp_path / "book.pdf", work_id="EJ", work_title="Esaú e Jacó"
    )

    assert [p["chapter_title"] for p in extracted] == ["COUSAS FUTURAS!", "ÚLTIMO"]
    assert actual_report is report


def test_esau_e_jaco_extractor_rejects_incomplete_chapter_sequence(
    monkeypatch, tmp_path
):
    from works import ej

    report = {"chapter_numbers": [1, 2, 4]}
    monkeypatch.setattr(ej, "extract_generic_pdf", lambda *args, **kwargs: ([], report))

    with pytest.raises(ValueError, match="esperados 121 capítulos em sequência"):
        ej.extract_pdf(tmp_path / "book.pdf", work_id="EJ", work_title="Esaú e Jacó")


def test_work_module_import_errors_are_not_hidden(monkeypatch):
    def import_with_missing_dependency(module_name):
        raise ModuleNotFoundError(name="some_dependency")

    monkeypatch.setattr(works, "import_module", import_with_missing_dependency)

    with pytest.raises(ModuleNotFoundError) as error:
        works.get_extractor("QB", "pdf")
    assert error.value.name == "some_dependency"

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


def test_work_module_import_errors_are_not_hidden(monkeypatch):
    def import_with_missing_dependency(module_name):
        raise ModuleNotFoundError(name="some_dependency")

    monkeypatch.setattr(works, "import_module", import_with_missing_dependency)

    with pytest.raises(ModuleNotFoundError) as error:
        works.get_extractor("QB", "pdf")
    assert error.value.name == "some_dependency"

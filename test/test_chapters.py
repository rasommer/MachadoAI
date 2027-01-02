import json
from pathlib import Path

import pytest

PARAGRAPHS = Path("data/processed/paragraphs.json")
pytestmark = pytest.mark.skipif(
    not PARAGRAPHS.exists(),
    reason='rode primeiro: python src/extract.py "data/raw/DC/Dom Casmurro.pdf"',
)


def load():
    return json.loads(PARAGRAPHS.read_text(encoding="utf-8"))


def test_dom_casmurro_tem_148_capitulos():
    chapters = sorted(
        {p["chapter"] for p in load() if p["work"] == "Dom Casmurro"}
    )
    assert chapters == list(range(1, 149))


def test_ids_sao_unicos():
    ids = [p["id"] for p in load()]
    assert len(ids) == len(set(ids))


def test_nenhum_paragrafo_vazio_ou_cabecalho():
    for p in load():
        assert p["text"].strip()
        assert p["text"].strip().lower() != "dom casmurro"


def test_paragrafos_foram_separados():
    # limite de sanidade: com 148 capítulos, bem mais que 3 parágrafos por capítulo em média
    assert len(load()) > 3 * 148


def test_marca_fim_nao_virou_paragrafo():
    assert all(p["text"].strip().upper() != "FIM" for p in load())

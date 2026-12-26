import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from llm import LLMConfig, StubProvider  # noqa: E402
from rag import answer  # noqa: E402
from summarize import is_broad_question  # noqa: E402

DB = Path("data/processed/machado.db")


@pytest.mark.parametrize(
    "question,expected",
    [
        ("Quem narra Dom Casmurro?", False),
        ("Qual é o apelido do narrador?", False),
        ("Como surge e como se desenvolve o ciúme de Bentinho ao longo do romance?", True),
        ("Qual é a relação de Bentinho com Capitu?", True),
        ("Qual é a teoria da ópera apresentada por Marcolini?", True),
        ("Onde fica a casa de Mata-cavalos?", False),
        ("Qual é o papel de José Dias na casa de Bentinho?", True),
        ("Como é retratada D. Glória e por que insiste no seminário?", True),
        ("Quem é Escobar?", False),
        ("O que aconteceu no velório de Escobar?", False),
    ],
)
def test_is_broad_question(question, expected):
    assert is_broad_question(question) is expected


@pytest.mark.skipif(not DB.exists(), reason="rode python src/db.py primeiro")
def test_summarize_broad_question_with_stub():
    llm = StubProvider(LLMConfig())
    res = answer(
        "Como surge e como se desenvolve o ciúme de Bentinho ao longo do romance?",
        limit=10,
        variant="C",
        summarize=True,
        llm=llm,
        db_path=str(DB),
    )
    assert res["answer"]
    assert res["cited"]
    assert len(res["sources"]) <= 10

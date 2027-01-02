import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from evaluate import filter_labeled_questions, main, metrics, run_variant  # noqa: E402
from textnorm import normalize  # noqa: E402

QUESTIONS = Path("eval/questions.json")
PARAGRAPH_PATH = Path("data/processed/paragraphs.json")


def test_metrics_represent_complete_top_ten():
    result = metrics([1, None, 5], [1.0, 0.0, 0.5])
    assert result["Hit@5"] == pytest.approx(2 / 3)
    assert result["Hit@10"] == pytest.approx(2 / 3)
    assert result["MRR"] == pytest.approx(0.4)
    assert result["Recall@10"] == pytest.approx(0.5)


def test_filter_labeled_questions_selects_work_case_insensitively():
    items = [
        {"question": "DC", "relevant_chapters": [1]},
        {"question": "QB", "work": "Quincas Borba", "relevant_chapters": [1]},
        {"question": "unlabeled", "work": "Quincas Borba", "relevant_chapters": []},
    ]

    assert [
        question["question"]
        for question in filter_labeled_questions(items, "QUINCAS BORBA")
    ] == ["QB"]


def test_work_filter_reports_only_questions_without_labels(tmp_path, monkeypatch, capsys):
    questions = [
        {"question": "DC", "relevant_chapters": [1]},
        {"question": "QB", "work": "Quincas Borba", "relevant_chapters": [1]},
        {"question": "sem rótulo", "relevant_chapters": []},
    ]
    questions_path = tmp_path / "questions.json"
    questions_path.write_text(json.dumps(questions), encoding="utf-8")
    monkeypatch.setattr("evaluate.QUESTIONS_PATH", questions_path)
    monkeypatch.setattr("evaluate.VARIANTS", {"L": {"label": "teste"}})
    monkeypatch.setattr(
        "evaluate.search",
        lambda question, **kwargs: [{"work": kwargs["work"], "chapter": 1}],
    )

    main(["--work", "Dom Casmurro"])

    output = capsys.readouterr().out
    assert "(1 perguntas avaliadas; 1 sem gabarito no conjunto)" in output


def test_evaluation_matches_chapters_within_the_labeled_work(monkeypatch):
    rows = [
        {"work": "Quincas Borba", "chapter": 1},
        {"work": "Dom Casmurro", "chapter": 1},
    ]
    calls = []

    def fake_search(*args, **kwargs):
        calls.append(kwargs["work"])
        return rows

    monkeypatch.setattr("evaluate.search", fake_search)

    ranks, recalls, _ = run_variant(
        [{"question": "Quem?", "relevant_chapters": [1]}], "J"
    )

    assert ranks == [2]
    assert recalls == [1.0]
    assert calls == ["Dom Casmurro"]


def test_evaluation_search_uses_explicit_work_filter(monkeypatch):
    calls = []

    def fake_search(*args, **kwargs):
        calls.append(kwargs["work"])
        return [{"work": "Quincas Borba", "chapter": 1}]

    monkeypatch.setattr("evaluate.search", fake_search)

    ranks, recalls, _ = run_variant(
        [
            {
                "question": "Quem?",
                "work": "Quincas Borba",
                "relevant_chapters": [1],
            }
        ],
        "J",
    )

    assert ranks == [1]
    assert recalls == [1.0]
    assert calls == ["Quincas Borba"]


def test_evaluation_labels_are_unique_and_chapters_exist():
    questions = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    paragraphs = json.loads(PARAGRAPH_PATH.read_text(encoding="utf-8"))
    existing_by_work = {}
    for paragraph in paragraphs:
        existing_by_work.setdefault(paragraph["work"], set()).add(paragraph["chapter"])

    labeled = [q for q in questions if q.get("relevant_chapters")]
    assert labeled
    assert len({q["question"] for q in labeled}) == len(labeled)

    for question in labeled:
        chapters = question["relevant_chapters"]
        work = question.get("work", "Dom Casmurro")
        assert len(chapters) == len(set(chapters)), question["question"]
        assert set(chapters) <= existing_by_work.get(work, set()), (
            question["question"],
            sorted(set(chapters) - existing_by_work.get(work, set())),
        )


def test_labeled_chapters_have_at_least_one_declared_keyword():
    questions = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    paragraphs = json.loads(PARAGRAPH_PATH.read_text(encoding="utf-8"))

    text_by_chapter = {}
    title_by_chapter = {}
    for paragraph in paragraphs:
        key = (paragraph["work"], paragraph["chapter"])
        title_by_chapter[key] = paragraph.get("chapter_title") or ""
        text_by_chapter[key] = (
            text_by_chapter.get(key, "") + " " + paragraph["text"]
        )

    for question in questions:
        if not question.get("relevant_chapters"):
            continue
        work = question.get("work", "Dom Casmurro")
        keywords = [normalize(keyword) for keyword in question.get("keywords", [])]
        for chapter in question["relevant_chapters"]:
            key = (work, chapter)
            chapter_text = normalize(
                title_by_chapter[key] + " " + text_by_chapter[key]
            )
            assert not keywords or any(keyword in chapter_text for keyword in keywords), (
                question["question"],
                chapter,
            )


def test_detail_mode_runs_with_windows_legacy_console_encoding():
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "cp1252"
    script = SRC / "evaluate.py"

    result = subprocess.run(
        [sys.executable, str(script), "--detail", "J"],
        capture_output=True,
        text=True,
        encoding="cp1252",
        env=env,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert "Detalhe da variante J" in result.stdout
    assert " -> " in result.stdout

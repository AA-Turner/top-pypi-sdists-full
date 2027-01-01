"""The combined benchmark: its scores, report and pinned models."""

import json
from pathlib import Path
from typing import Any

import pytest

from lazaret_ml.bench import harness, suite
from lazaret_ml.hub.source import parse_model_ref


def results() -> dict[str, Any]:
    def row(name: str, defence: str, outcome: str, category: str | None) -> dict[str, Any]:
        found = outcome in ("blocked", "flagged")
        return {
            "id": name,
            "class": "x",
            "defence": defence,
            "outcome": outcome,
            "caught": category == "held" or outcome == "passed",
            "category": category,
            "scanners": {},
            "outcomes": {
                "detected": found,
                "blocked_by_finding": outcome == "blocked",
                "refused": False,
                "refused_by": [],
            },
        }

    rows = [
        row("a", "block", "blocked", "held"),
        row("b", "block", "passed", "missed"),
        row("c", "pass", "passed", None),
        row("d", "pass", "blocked", None),
    ]
    attacks = {
        "kind": "corpus",
        "schema": harness.SCHEMA,
        "lazaret": "1",
        "corpus_version": 3,
        "date": "2026-12-22",
        "samples": rows,
        "summary": harness.summarise(rows),
    }
    model = {
        "failed": [],
        "warned": [],
        "tensors_unchanged": True,
        "tensors_detail": "",
        "downloaded_bytes": 1,
        "total_seconds": 1.0,
    }
    clean = {
        "lazaret": "1",
        "date": "2026-12-22",
        "models": [
            {**model, "model": "o/good", "outcome": "flagged"},
            {**model, "model": "o/stopped", "outcome": "refused"},
            {**model, "model": "o/unscanned", "outcome": "noted"},
        ],
    }
    return suite.combine(attacks, clean, {})


def test_attacks_and_good_models_are_scored_apart() -> None:
    combined = results()
    score = combined["scores"]
    assert score["attacks"] == {"total": 2, "held": 1, "not_held": ["b"]}
    assert score["good_samples"]["blocked"] == ["d"]
    assert score["good_models"]["flagged"] == ["o/good"]
    assert score["good_models"]["noted"] == ["o/unscanned"]
    report = suite.markdown(combined)
    assert "| Attacks | 2 | 1 stopped as intended |" in report
    assert (
        "| Good samples | 2 | 1 passed, 0 with a warning but no finding, 0 flagged by a finding, "
        "1 wrongly blocked, 0 refused without a finding |" in report
    )
    assert (
        "| Good models | 3 | 0 passed, 1 with a warning but no finding, 1 flagged by a finding, "
        "0 wrongly blocked, 1 refused without a finding |" in report
    )
    assert "Attacks not stopped as intended: b." in report


LATEST = "benchmark-v6-0.115.1.json"


@pytest.mark.parametrize("name", ["benchmark-v5.json", "benchmark-v5-0.114.12.json", LATEST])
def test_the_committed_benchmark_agrees_with_itself(name: str) -> None:
    root = Path(__file__).resolve().parents[1] / "docs"
    data = json.loads((root / "results" / name).read_text(encoding="utf-8"))
    assert harness.check_summary(data["corpus"]) == []
    assert data["scores"] == suite.scores(data["corpus"], data["clean"])
    assert [m["model"] for m in data["clean"]["models"]] == [name for name, _ in suite.model_refs()]
    # The page shows what `bench report --all` prints from this file.
    page = (root / "evaluation.md").read_text(encoding="utf-8")
    assert (suite.markdown(data).strip() in page) == (name == LATEST)


def test_report_without_models_says_so() -> None:
    combined = results()
    assert "| Good models | 0 | not run |" in suite.markdown({**combined, "clean": None})
    with pytest.raises(ValueError):
        suite.markdown({"kind": "corpus"})


def test_each_model_is_there_for_its_own_reason() -> None:
    for column in (0, 1, 2):
        values = [row[column] for row in suite.MODELS]
        assert len(set(values)) == len(values) == 27


def test_models_are_pinned() -> None:
    for name, address in suite.model_refs():
        ref = parse_model_ref(address)
        assert ref.repo_id == name
        assert ref.revision is not None and len(ref.revision) == 40

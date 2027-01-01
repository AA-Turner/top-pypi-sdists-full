import json
from pathlib import Path
from typing import Any

import pytest

from lazaret_ml.bench.comparison import compare


def sample(
    name: str,
    verdict: str,
    *,
    family: str = "headers",
    clean: bool = False,
    detected: bool = False,
    causes: tuple[str, ...] = (),
) -> dict[str, Any]:
    return {
        "id": name,
        "class": family,
        "defence": "pass" if clean else "block",
        "caught": clean and not detected and not causes,
        "scanners": {"scanner": verdict},
        "seconds": 0.5,
        "outcomes": {
            "detected": detected,
            "setup_failure": "setup" in causes,
            "scanner_error": "scanner-error" in causes,
            "refused_by": list(causes),
            "refused": bool(causes),
        },
    }


def corpus(*samples: dict[str, Any]) -> dict[str, Any]:
    return {"schema": 3, "kind": "corpus", "samples": list(samples)}


def test_comparison_keeps_scope_and_mixed_results_visible() -> None:
    saved = corpus(
        sample("one", "blocked+error", detected=True, causes=("scanner-error",)),
        sample("two", "flagged+error", clean=True, detected=True, causes=("error",)),
        sample("three", "skipped", causes=("coverage",)),
        sample("four", "skipped", clean=True, causes=("coverage",)),
        sample("five", "error", causes=("setup",)),
        sample("six", "not run", causes=("not-run",)),
        sample("seven", "n/a", causes=("policy",)),
        sample("eight", "passed", clean=True),
    )
    result = compare({**saved, "split": "challenge"})
    assert result["elapsed_seconds"] == 4
    assert result["split"] == "challenge"
    methods = result["methods"]
    for name in ("lazaret", "scanner"):
        stats = methods[name]["overall"]
        assert stats == methods[name]["families"]["headers"]
        assert stats["tp"] == stats["fp"] == stats["tn"] == stats["fn"] == 1
        assert stats["finding_with_error"] == stats["skipped"] == 2
        assert stats["unsupported"] == stats["error"] == 1
        assert stats["not-run"] == 2
        assert stats["scored"] == 4
    baseline = methods["promote-all"]["overall"]
    assert baseline["fn"] == 5 and baseline["tn"] == 3 and baseline["scored"] == 8
    assert baseline["precision"]["rate"] is None


def test_gate_detection_is_independent_of_defence() -> None:
    warning = sample("warning", "flagged", detected=True)
    neutralised = {**sample("cleaned", "passed"), "caught": True, "defence": "neutralise"}
    saved = corpus(warning, neutralised, sample("clean", "passed", clean=True))
    stats = compare(saved)["methods"]["lazaret"]["overall"]
    assert stats["tp"] == 1 and stats["fn"] == 1
    assert stats["defence_total"] == 2 and stats["defence_met"] == 1
    assert compare(corpus(warning))["methods"]["lazaret"]["overall"]["defence_met"] == 0


def test_worst_recall_only_includes_families_with_scored_positives() -> None:
    saved = corpus(
        sample("b", "passed", family="b"),
        sample("a", "passed", family="a"),
        sample("c", "blocked", family="c"),
        sample("d", "error", family="d"),
        sample("e", "passed", family="e", clean=True),
        {**sample("f", "passed", family="f"), "scanners": {}, "seconds": None},
    )
    result = compare(saved)
    assert result["elapsed_seconds"] is None
    scanner = result["methods"]["scanner"]
    assert scanner["worst_recall"] == {"rate": 0.0, "families": ["a", "b"]}
    assert scanner["families"]["f"]["not-run"] == 1
    unscored = compare(corpus(sample("none", "n/a")))
    assert unscored["methods"]["scanner"]["worst_recall"] is None


def test_existing_corpus_scores_from_samples() -> None:
    path = Path(__file__).parents[1] / "docs/results/corpus.json"
    saved = json.loads(path.read_text(encoding="utf-8"))
    result = compare(saved)
    assert result["split"] == saved.get("split", "development")
    overall = result["methods"]["lazaret"]["overall"]
    assert overall["defence_met"] == saved["summary"]["lazaret_caught"]
    assert overall["tp"] == saved["summary"]["detected"]
    assert overall["total"] == len(saved["samples"])
    assert json.loads(json.dumps(result, allow_nan=False)) == result


def test_bad_input_is_not_silently_counted() -> None:
    row = sample("a", "passed")
    with pytest.raises(ValueError, match="split"):
        compare(corpus(row, {**sample("b", "passed"), "split": "test"}))
    with pytest.raises(ValueError, match="verdict"):
        compare(corpus(sample("a", "unknown")))
    with pytest.raises(ValueError, match="duration"):
        compare(corpus({**row, "seconds": -1}))
    with pytest.raises(ValueError, match="duplicate"):
        compare(corpus(row, row))
    with pytest.raises(ValueError, match="schema"):
        compare({**corpus(row), "schema": 2})


def test_format_policy_uses_actual_inventory_only() -> None:
    from lazaret_ml.bench.harness import weight_formats

    clean = weight_formats(["config.json", "model.safetensors"])
    mixed = weight_formats(["model.safetensors", "pytorch_model.bin"])
    assert clean == ["safetensors"]
    assert "onnx" in weight_formats(["model.onnx"])
    saved = corpus(
        {**sample("a", "passed", clean=True), "weight_formats": clean},
        {**sample("b", "passed"), "weight_formats": mixed},
        {**sample("c", "blocked"), "weight_formats": clean},
        sample("legacy", "passed"),
    )
    stats = compare(saved)["methods"]["safetensors-only"]["overall"]
    assert (stats["tn"], stats["tp"], stats["fn"], stats["not-run"]) == (1, 1, 1, 1)

import json
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from lazaret_ml.bench.catalog import catalog, select
from lazaret_ml.cli import app
from lazaret_ml.hub.source import parse_model_ref


def invoke(*args: str, code: int = 0) -> Any:
    result = CliRunner().invoke(app, ["bench", *args])
    assert result.exit_code == code, result.output
    return json.loads(result.stdout)


def test_pinned_catalog_and_filters() -> None:
    models = catalog()
    assert len(models) >= 50
    assert len({row["family"] for row in models.values()}) >= 12
    for name, row in models.items():
        ref = parse_model_ref(row["url"])
        assert (ref.repo_id, ref.revision) == (name, row["revision"])
        assert row["bytes"] > 0
    small = invoke("catalog", "--family", "encoder", "--max-mib", "30")
    assert small and all(
        row["family"] == "encoder" and row["bytes"] <= 30 * 1024**2 for row in small
    )
    first = small[0]["repo"]
    assert select([first], 30) == [small[0]]
    for names in [[first], [first, first], ["unknown/model"], []]:
        with pytest.raises(ValueError):
            select(names, 1)


def test_catalog_guide_matches_the_catalog() -> None:
    models = catalog()
    guide = (Path(__file__).parents[1] / "docs/benchmark.md").read_text(encoding="utf-8")
    groups = len({row["family"] for row in models.values()})
    assert f"The catalog contains {len(models)} public revisions in {groups} groups." in guide
    # The GLM sample is a dense layout the architecture check covers; the two small
    # Kimi and MiniMax components stand in for families with no small language model.
    assert models["zai-org/GLM-4-9B-0414"]["family"] == "decoder"
    for name in ("moonshotai/MoonViT-SO-400M", "MiniMaxAI/VTP-Small-f16d64"):
        assert models[name]["family"] == "vision"
        assert f"`{name}`" in guide


def test_comparison_checks_saved_summary(tmp_path: Path) -> None:
    path = Path(__file__).parents[1] / "docs/results/corpus.json"
    result = invoke("compare", str(path))
    assert result["methods"]["lazaret"]["overall"]["defence_total"] == 19
    copy = json.loads(path.read_text(encoding="utf-8"))
    copy["summary"]["attacks"] += 1
    edited = tmp_path / "edited.json"
    edited.write_text(json.dumps(copy), encoding="utf-8")
    assert "error" in invoke("compare", str(edited), code=2)


def test_analysis_reads_paired_observations(tmp_path: Path) -> None:
    path = tmp_path / "pairs.json"
    path.write_text(
        json.dumps(
            [
                dict(
                    id="one",
                    split="test",
                    family="bert",
                    condition="spacing",
                    control_correct=True,
                    variant_correct=False,
                )
            ]
        ),
        encoding="utf-8",
    )
    assert invoke("behaviour", str(path))["splits"]["test"]["overall"]["regressed"] == 1


def test_calibration_and_manifest_cli(tmp_path: Path) -> None:
    path = tmp_path / "scores.json"
    path.write_text(
        json.dumps(
            [
                dict(
                    id="one",
                    split="development",
                    family="encoder",
                    expected="accept",
                    candidate_sha256="a" * 64,
                    median_cosine=0.97,
                )
            ]
        ),
        encoding="utf-8",
    )
    assert invoke("calibrate", str(path), "--target-fpr", "0.05")["threshold"] == 0.97
    assert len(invoke("matrix", "--split", "test", "--manifest-only")["rows"]) == 500
    assert "error" in invoke("matrix", "--split", "bad", code=2)


def test_bench_pin_command(tmp_path: Path) -> None:
    import benchsamples

    benchsamples.write(tmp_path)
    corpus = tmp_path / "corpus.json"
    ids = [s["id"] for s in json.loads(corpus.read_text(encoding="utf-8"))["samples"]]
    corpus.write_text(json.dumps({"version": 1, "samples": ids}), encoding="utf-8")
    result = CliRunner().invoke(app, ["bench", "pin", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert f"Pinned {len(ids)} sample(s)" in result.output
    pinned = json.loads(corpus.read_text(encoding="utf-8"))["samples"]
    assert [s["id"] for s in pinned] == ids and all("sha256" in s for s in pinned)

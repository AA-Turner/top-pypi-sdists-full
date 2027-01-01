"""An ONNX model with external data, rebuilt and promoted: its manifest, provenance and
rescan. Ported from the independent review's cases (tests/test_review_independent.py)."""

import json
from pathlib import Path

import pytest

import test_onnx_steps as onnx
import test_promote as promotion
from fakes import FakeSandbox
from lazaret_ml.config import Config
from lazaret_ml.runs import Status
from lazaret_ml.steps.rebuild import run_rebuild
from lazaret_ml.trust import provenance
from lazaret_ml.trust.rescan import rescan_promoted
from lazaret_ml.trust.verify import FileReader
from test_promote import key
from test_verify import location, public

__all__ = ["key"]  # the fixture, used by name


@pytest.fixture
def promoted_onnx(tmp_path: Path, key: Path) -> tuple[Path, Config]:
    run, folder = onnx.place(tmp_path, external=True)
    assert onnx.scan_check(run, folder)[0] is Status.PASSED
    run_rebuild(run, FakeSandbox(), folder)
    assert run.step("rebuild").status is Status.PASSED
    for step in run.steps:
        if step.status is Status.PENDING and step.id != "promote":
            step.status = Status.PASSED
    cfg = promotion.config_for(tmp_path, key)
    cfg = cfg.model_copy(update={"policy": onnx.ONNX_CONFIG.policy})
    promotion.promote(tmp_path, run, cfg)
    assert run.promoted is not None, promotion.checks(run)
    assert run.source.commit is not None
    return tmp_path / "bucket" / run.source.repo_id / run.source.commit, cfg


def test_every_component_has_its_own_ref(promoted_onnx: tuple[Path, Config]) -> None:
    target, _ = promoted_onnx
    bom = json.loads((target / "model" / "lazaret.cdx.json").read_text(encoding="utf-8"))
    refs = [c["bom-ref"] for c in bom["components"]]
    assert len(refs) == len(set(refs)), refs
    # The original external data file is an input of the rebuilt model, by its own ref.
    assert "source:onnx/model.onnx_data" in refs
    rebuilt = [d for d in bom["dependencies"] if "source:onnx/model.onnx_data" in d["dependsOn"]]
    assert rebuilt
    assert all("source:onnx/model.onnx" in d["dependsOn"] for d in rebuilt)


def test_the_source_external_data_is_in_the_provenance(
    promoted_onnx: tuple[Path, Config],
) -> None:
    target, _ = promoted_onnx
    statement = json.loads((target / "model" / provenance.FILE_NAME).read_text(encoding="utf-8"))
    deps = statement["predicate"]["buildDefinition"]["resolvedDependencies"]
    names = [d["name"] for d in deps]
    assert "onnx/model.onnx_data" in names
    assert "onnx/model.onnx" in names


def test_a_rescan_checks_the_onnx_structure(
    tmp_path: Path, key: Path, promoted_onnx: tuple[Path, Config]
) -> None:
    target, cfg = promoted_onnx
    sandbox = FakeSandbox()
    work = tmp_path / "work"
    work.mkdir()
    result = rescan_promoted(location(target), FileReader(target), public(key), work, cfg, sandbox)
    assert result.verification.verified
    assert "onnx" in [job["task"] for job in sandbox.jobs]

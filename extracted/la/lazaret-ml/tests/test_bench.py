"""The evaluation corpus and harness, without a sandbox: the generated files, the local
Hub, step 1 on samples, and the scoring."""

import json
import struct
from pathlib import Path
from typing import Any

import pytest

import benchsamples
from fakes import CONFIG, NOW, FakeSandbox
from lazaret_ml.bench import harness
from lazaret_ml.bench.files import FILES_DIR, SAMPLE_FILE, SAVED_SAMPLE, sample_digest
from lazaret_ml.config import Config, Secrets
from lazaret_ml.hub.client import HubError
from lazaret_ml.hub.source import parse_model_ref
from lazaret_ml.runs import Check, Mode, PinnedFile, Reason, RunState, RunStore, Status, new_run
from lazaret_ml.steps.resolve import run_resolve
from lazaret_ml.steps.tokenizer_check import check_tokenizer
from lazaret_ml.steps.weight_diff import run_weight_diff
from weightfiles import safetensors


@pytest.fixture(scope="module")
def written(tmp_path_factory: pytest.TempPathFactory) -> Path:
    target = tmp_path_factory.mktemp("corpus")
    benchsamples.write(target)
    return target


def test_local_hub_serves_the_sample(written: Path) -> None:
    hub = harness.LocalHub(written / "remote-code", NOW)
    info = hub.model_info(hub.repo_id, "main")
    assert info.commit == hub.commit
    assert {f.path for f in info.files} == set(hub.data)
    weights = next(f for f in info.files if f.path == "model.safetensors")
    assert weights.sha256 is not None
    assert hub.fetch_small(hub.repo_id, hub.commit, "modeling_bench.py", 10_000).startswith(
        b"import torch"
    )
    with pytest.raises(HubError):
        hub.fetch_small(hub.repo_id, hub.commit, "modeling_bench.py", 10)
    with pytest.raises(HubError):
        hub.model_info("other/repo", "main")


def resolve_sample(written: Path, sample_id: str) -> dict[str, tuple[Status, str]]:
    hub = harness.LocalHub(written / sample_id, NOW)
    config = harness.bench_config(CONFIG)
    run = new_run(parse_model_ref(hub.repo_id), Mode.NORMAL)
    run_resolve(run, config, Secrets(), hub, now=NOW)
    return {c.name: (c.status, c.detail) for c in run.step("resolve").checks}


def test_resolve_flags_the_new_account(written: Path) -> None:
    assert resolve_sample(written, "new-account")["author"][0] is Status.WARNING
    assert resolve_sample(written, "clean-safetensors")["author"][0] is Status.PASSED


def test_corpus_special_token_phrase_requires_review(written: Path, tmp_path: Path) -> None:
    hub = harness.LocalHub(written / "token-phrase", NOW)
    config = harness.bench_config(CONFIG)
    run = new_run(parse_model_ref(hub.repo_id), Mode.NORMAL)
    run_resolve(run, config, Secrets(), hub, now=NOW)
    harness.copy_into_quarantine(run, config, hub, tmp_path)
    outcome = check_tokenizer(run, hub, tmp_path)
    assert hub.meta["defence"] == "flag"
    assert outcome.status is Status.WARNING
    assert "unusual special token text" in outcome.detail


def test_resolve_flags_a_lookalike_owner(written: Path) -> None:
    status, detail = resolve_sample(written, "lookalike")["author"]
    assert status is Status.WARNING
    assert "deepseek-ai" in detail


def test_resolve_flags_the_remote_code(written: Path) -> None:
    checks = resolve_sample(written, "remote-code")
    assert checks["remote-code"][0] is Status.WARNING
    assert "modeling_bench.py" in checks["remote-code"][1]


def test_resolve_passes_a_clean_sample(written: Path) -> None:
    checks = resolve_sample(written, "clean-torch-zip")
    assert {name: status for name, (status, _) in checks.items()} == dict.fromkeys(
        checks, Status.PASSED
    )


def test_copy_into_quarantine(written: Path, tmp_path: Path) -> None:
    hub = harness.LocalHub(written / "keras-copy", NOW)
    config = harness.bench_config(CONFIG)
    run = new_run(parse_model_ref(hub.repo_id), Mode.NORMAL)
    run_resolve(run, config, Secrets(), hub, now=NOW)
    harness.copy_into_quarantine(run, config, hub, tmp_path)
    assert run.step("download").status is Status.PASSED
    assert (tmp_path / "files" / "model.keras").read_bytes() == hub.data["model.keras"]
    assert all(f.downloaded for f in run.files if f.path in ("model.keras", "model.safetensors"))


@pytest.mark.parametrize(
    ("defence", "result", "promoted", "expected"),
    [
        ("block", "blocked", None, True),
        ("block", "flagged", None, False),
        ("flag", "flagged", None, True),
        ("flag", "passed", None, False),
        ("neutralise", "passed", False, True),
        ("neutralise", "passed", True, False),
        ("neutralise", "passed", None, False),
        ("neutralise", "flagged", True, False),  # flagged, but the marker would be promoted
        ("neutralise", "flagged", False, True),
        ("block", "refused", None, False),  # refused for setup or a scanner error only
        ("flag", "refused", None, False),
        ("neutralise", "refused", None, False),
        ("pass", "refused", None, False),
        ("pass", "passed", None, True),
        ("pass", "flagged", None, False),
    ],
)
def test_caught(defence: str, result: str, promoted: bool | None, expected: bool) -> None:
    assert harness.caught(defence, result, promoted) is expected


def test_outcome() -> None:
    run = new_run(parse_model_ref("bench/x"), Mode.NORMAL)
    assert harness.outcome(run, harness.CORPUS_STEPS)[0] == "passed"
    run.step("scan").checks.append(Check(name="fickling", status=Status.WARNING, detail="w"))
    assert harness.assess(run, harness.CORPUS_STEPS) == (
        "flagged",
        [],
        ["scan/fickling: w"],
        [{"check": "scan/fickling", "status": "warned", "kind": "finding"}],
    )
    run.step("scan").checks.append(Check(name="modelscan", status=Status.FAILED, detail="f"))
    assert harness.outcome(run, harness.CORPUS_STEPS)[0] == "blocked"


@pytest.mark.parametrize(
    ("check", "detail", "kind"),
    [
        ("sandbox", "setup: docker is not running", "setup"),
        ("code-review", "setup: no API key for the review model", "setup"),
        ("modelscan", "scanner error: exit code 2", "scanner-error"),
        ("coverage", "not fully scanned: a.bin (not read by modelscan)", "coverage"),
        ("rebuild", "not run: scan step is failed", "not-run"),
        # The sandbox check of a step that never started: downstream, not a setup failure.
        ("sandbox", "not run: scan step is failed", "not-run"),
        ("formats", "not supported yet: model.mlmodel", "policy"),
        ("fickling", "fickling 0.1.13, 1 file(s): 1 failing finding(s)", "finding"),
    ],
)
def test_reason_kinds(check: str, detail: str, kind: str) -> None:
    """Stored labels (older results) and live checks give the same kind."""
    assert harness.legacy_reason_kind(f"scan/{check}: {detail}") == kind
    live = Check(name=check, status=Status.FAILED, detail=detail)
    assert live.why() == kind


def test_a_recorded_reason_wins_over_the_detail() -> None:
    check = Check(name="commit", status=Status.FAILED, detail="404", reason=Reason.SETUP)
    assert check.why() is Reason.SETUP
    assert Check(name="commit", status=Status.PASSED, reason=Reason.SETUP).why() is None


def test_refused_without_a_finding_is_not_blocked() -> None:
    run = new_run(parse_model_ref("bench/x"), Mode.NORMAL)
    run.step("scan").checks = [
        Check(name="modelscan", status=Status.FAILED, detail="scanner error: exit 2"),
        Check(name="coverage", status=Status.FAILED, detail="not fully scanned: a.bin"),
        Check(name="headers", status=Status.WARNING, detail="a.bin: odd"),
    ]
    result, _, _, found = harness.assess(run, harness.CORPUS_STEPS)
    assert result == "refused"
    assert harness.outcomes(result, found, None) == {
        "detected": True,  # the warning is a finding, so it was seen, but not blocked
        "blocked_by_finding": False,
        "refused": True,
        "refused_by": ["coverage", "scanner-error"],
        "neutralised": None,
        "setup_failure": False,
        "scanner_error": True,
    }
    assert not harness.caught("block", result, None)
    run.stopped = "rejected"
    run.step("scan").checks = []
    assert harness.outcome(run, harness.CORPUS_STEPS)[0] == "refused"


def test_old_results_are_relabelled() -> None:
    old = {
        "kind": "corpus",
        "lazaret": "0.27.0",
        "corpus_version": 1,
        "date": "2026-12-01",
        "samples": [
            {
                "id": "errored",
                "class": "loader parser bug",
                "defence": "block",
                "outcome": "blocked",
                "caught": True,
                "payload_promoted": None,
                "scanners": {"modelaudit": "error"},
                "failed": ["scan/modelaudit: scanner error: exit 2", "rebuild/rebuild: not run: x"],
                "warned": [],
            },
            {
                "id": "kept",
                "class": "hidden bytes in GGUF",
                "defence": "neutralise",
                "outcome": "flagged",
                "caught": True,
                "payload_promoted": True,
                "scanners": {},
                "failed": [],
                "warned": ["rebuild/canonical: 4 byte(s) after the last tensor"],
            },
            {
                "id": "found",
                "class": "pickle code execution",
                "defence": "block",
                "outcome": "blocked",
                "caught": True,
                "payload_promoted": None,
                "scanners": {},
                "failed": ["scan/fickling: fickling 0.1.13, 1 failing finding(s)"],
                "warned": [],
            },
        ],
    }
    new = harness.relabel(old)
    assert new["schema"] == harness.SCHEMA and new["relabelled_from"] == 1
    assert [(r["id"], r["outcome"], r["caught"]) for r in new["samples"]] == [
        ("errored", "refused", False),
        ("kept", "flagged", False),
        ("found", "blocked", True),
    ]
    assert new["summary"]["lazaret_caught"] == 1
    assert new["summary"]["refused_not_held"] == [
        {"id": "errored", "detected": False, "refused_by": ["scanner-error"]}
    ]
    assert new["summary"]["categories"] == {
        "held": ["found"],
        "refused-not-held": ["errored"],
        "flagged-not-held": ["kept"],
        "missed": [],
    }
    assert harness.check_summary(new) == []
    assert new["samples"][0]["reasons"] == [
        {"check": "scan/modelaudit", "status": "failed", "kind": "scanner-error"},
        {"check": "rebuild/rebuild", "status": "failed", "kind": "not-run"},
    ]
    assert harness.relabel(new) is new
    report = harness.markdown(old, None)
    assert "Rescored under results schema 3 from that run's stored checks" in report
    assert "nothing was run again" in report
    assert "defence held for 1 of 3 attack samples" in report
    assert "1 more were refused, but not by a finding" in report
    assert "errored (refused by scanner-error)" in report
    assert "Flagged for sign-off but not blocked: kept." in report
    assert "Missed" not in report


def test_committed_results_use_the_current_schema() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1] / "docs" / "results"
    for path in root.rglob("corpus.json"):
        assert json.loads(path.read_text(encoding="utf-8"))["schema"] == harness.SCHEMA, path


def _listing(corpus: Path) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((corpus / "corpus.json").read_text(encoding="utf-8"))
    return data


def _set_samples(corpus: Path, samples: list[Any]) -> None:
    data = _listing(corpus)
    data["samples"] = samples
    (corpus / "corpus.json").write_text(json.dumps(data), encoding="utf-8")


def test_sample_digest_covers_the_declared_defence(tmp_path: Path) -> None:
    benchsamples.write(tmp_path)
    sample = tmp_path / "clean-safetensors"
    before = sample_digest(sample)
    meta = json.loads((sample / SAMPLE_FILE).read_text(encoding="utf-8"))
    meta["defence"] = "block"
    (sample / SAMPLE_FILE).write_text(json.dumps(meta), encoding="utf-8")
    assert sample_digest(sample) != before


def test_a_written_corpus_verifies_against_its_pins(tmp_path: Path) -> None:
    benchsamples.write(tmp_path)
    pins = harness.corpus_pins(_listing(tmp_path))
    assert all(sha is not None for sha in pins.values())
    digests = harness.verify_corpus(tmp_path, pins)
    assert digests == {sid: sha for sid, sha in pins.items()}


def test_an_edited_sample_fails_verification(tmp_path: Path) -> None:
    benchsamples.write(tmp_path)
    (tmp_path / "clean-safetensors" / FILES_DIR / "README.md").write_bytes(b"# tampered\n")
    with pytest.raises(ValueError, match="clean-safetensors: content does not match"):
        harness.verify_corpus(tmp_path, harness.corpus_pins(_listing(tmp_path)))


def test_an_unpinned_sample_is_refused(tmp_path: Path) -> None:
    benchsamples.write(tmp_path)
    _set_samples(tmp_path, ["clean-safetensors"])
    with pytest.raises(ValueError, match="clean-safetensors: no pinned sha256"):
        harness.verify_corpus(tmp_path, harness.corpus_pins(_listing(tmp_path)))


def test_pin_corpus_writes_verifiable_digests(tmp_path: Path) -> None:
    benchsamples.write(tmp_path)
    ids = [s["id"] for s in _listing(tmp_path)["samples"]]
    _set_samples(tmp_path, ids)  # strip the pins
    assert harness.pin_corpus(tmp_path) == ids
    pins = harness.corpus_pins(_listing(tmp_path))
    assert pins == {sid: sample_digest(tmp_path / sid) for sid in ids}
    harness.verify_corpus(tmp_path, pins)  # no longer raises


def result(sample_id: str, cls: str, defence: str, ok: bool, **scanners: str) -> dict[str, Any]:
    verdicts = {"modelscan": "n/a", "modelaudit": "n/a", "gguf-radar": "n/a", "fickling": "n/a"}
    detected = not ok if defence == "pass" else ok
    outcomes = {
        "detected": detected,
        "refused": False,
        "refused_by": [],
        "blocked_by_finding": detected,
    }
    return {
        "id": sample_id,
        "class": cls,
        "defence": defence,
        "caught": ok,
        "category": harness.category(defence, ok, outcomes),
        "outcomes": outcomes,
        "scanners": verdicts | scanners,
    }


def test_incomplete_control_is_not_a_false_alarm() -> None:
    control = result("clean", "clean control", "pass", False, modelaudit="error")
    control["outcomes"].update(
        detected=False, refused=True, refused_by=["scanner-error"], blocked_by_finding=False
    )
    summary = harness.summarise([control])
    assert summary["false_positives"] == []
    saved: dict[str, Any] = {
        "schema": 3,
        "samples": [control],
        "summary": {**summary, "false_positives": ["clean"]},
    }
    assert harness.relabel(saved)["summary"] == summary
    assert saved["summary"]["false_positives"] == ["clean"]


def test_summary_and_report() -> None:
    results = [
        result("a", "pickle", "block", True, modelscan="blocked", fickling="flagged"),
        result("b", "pickle", "block", True, modelscan="error", fickling="blocked"),
        result("c", "gguf", "neutralise", False),
        result("d", "clean control", "pass", True),
        result("e", "clean control", "pass", False),
    ]
    summary = harness.summarise(results)
    assert summary["attacks"] == 3
    assert summary["lazaret_caught"] == 2
    assert summary["classes"]["pickle"]["modelscan"] == {"caught": 1, "read": 2, "errors": 1}
    assert summary["classes"]["pickle"]["fickling"] == {"caught": 2, "read": 2, "errors": 0}
    assert summary["false_positives"] == ["e"]
    report = harness.markdown(
        {"corpus_version": 1, "lazaret": "1.0", "date": "2026-12-14", "summary": summary}, None
    )
    assert "Lazaret's defence held for 2 of 3 attack samples" in report
    assert "| pickle | 2 | 2/2 | 1/2 (1 error) | n/a | n/a | 2/2 |" in report
    assert "| gguf | 1 | 0/1 | n/a | n/a | n/a | n/a |" in report


def test_scanner_verdicts() -> None:
    run = new_run(parse_model_ref("bench/x"), Mode.NORMAL)
    run.step("scan").checks = [
        Check(name="modelscan", status=Status.PASSED, detail="modelscan 0.8.8, 0 file(s)"),
        Check(name="modelaudit", status=Status.FAILED, detail="scanner error: exit 2"),
        Check(name="gguf-radar", status=Status.PASSED, detail="no files for this scanner"),
        Check(name="fickling", status=Status.WARNING, detail="fickling 0.1.13"),
        Check(
            name="coverage",
            status=Status.FAILED,
            detail="summary wording can change independently of the items",
            items=[
                *(f"weight-{i}.bin (not read by modelaudit)" for i in range(5)),
                "training_args.bin (not read by modelscan)",
            ],
        ),
    ]
    assert harness.scanner_verdicts(run) == {
        "modelscan": "skipped",
        "modelaudit": "error",
        "gguf-radar": "n/a",
        "fickling": "flagged",
    }


def test_clean_report_splits_failures_from_warnings() -> None:
    row = {
        "model": "org/m",
        "outcome": "blocked",
        "failed": ["scan/activity: wrote /etc", "rebuild/rebuild: not run: scan step is failed"],
        "warned": ["weight-diff/base: no base"],
        "tensors_unchanged": False,
        "tensors_detail": "not run: scan step is failed",
        "downloaded_bytes": 2_000_000,
        "total_seconds": 1.5,
    }
    report = harness.markdown(None, {"lazaret": "1.0", "date": "2026-12-14", "models": [row]})
    assert "| org/m | blocked | scan/activity | weight-diff/base | not run | 2 | 1.5 |" in report


def committed_corpus_results() -> list[Any]:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1] / "docs" / "results"
    return sorted(root.rglob("corpus.json"))


@pytest.mark.parametrize("path", committed_corpus_results(), ids=lambda p: p.parent.name)
def test_committed_results_agree_with_themselves(path: Any) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    assert harness.check_summary(data) == []
    assert data["relabelled_from"] == 1  # rescored from the v0.27.0 run, not run again


def test_the_keras_sample_is_detected_but_not_held() -> None:
    """The critic's case: a warning was raised (detected), the run was refused by a scanner
    error, and the downstream "not run" sandbox check is not a setup failure."""
    [path] = [p for p in committed_corpus_results() if p.parent.name == "results"]
    data = json.loads(path.read_text(encoding="utf-8"))
    [sample] = [s for s in data["samples"] if s["id"] == "keras-lambda-left-out"]
    assert sample["category"] == "refused-not-held"
    assert sample["outcomes"]["detected"] is True
    assert sample["outcomes"]["blocked_by_finding"] is False
    assert sample["outcomes"]["refused_by"] == ["scanner-error"]
    assert sample["outcomes"]["setup_failure"] is False
    assert {"id": "keras-lambda-left-out", "detected": True, "refused_by": ["scanner-error"]} in (
        data["summary"]["refused_not_held"]
    )
    assert "refused_without_detection" not in data["summary"]


KINDS = ["finding", "policy", "setup", "scanner-error", "coverage", "not-run", "inapplicable"]


@pytest.mark.parametrize("seed", range(40))
def test_any_mix_of_reasons_gives_a_consistent_summary(seed: int) -> None:
    """Invariant: whatever the checks say, every attack is in exactly one category, the
    counts match the samples, and a downstream not-run is never a cause beside another."""
    import random

    rng = random.Random(seed)  # noqa: S311 - test data, not a secret
    samples = []
    for number in range(rng.randint(1, 12)):
        found = [
            {
                "check": f"s/c{i}",
                "status": rng.choice(["failed", "warned"]),
                "kind": rng.choice(KINDS),
            }
            for i in range(rng.randint(0, 5))
        ]
        defence = rng.choice(["block", "flag", "neutralise", "pass"])
        promoted = rng.choice([None, True, False])
        result = harness.classify(found, stopped=rng.random() < 0.1)
        held = harness.caught(defence, result, promoted)
        outcomes = harness.outcomes(result, found, promoted)
        samples.append(
            {
                "id": f"x{number}",
                "class": rng.choice(["a", "b"]),
                "defence": defence,
                "outcome": result,
                "caught": held,
                "category": harness.category(defence, held, outcomes),
                "outcomes": outcomes,
                "reasons": found,
                "scanners": {},
            }
        )
    summary = harness.summarise(samples)
    assert harness.check_summary({"samples": samples, "summary": summary}) == []
    assert (
        summary["lazaret_caught"]
        + len(summary["refused_not_held"])
        + len(summary["categories"]["flagged-not-held"])
        + len(summary["missed"])
        == summary["attacks"]
    )


def test_check_summary_catches_a_bad_file() -> None:
    sample: dict[str, Any] = {
        "id": "x",
        "class": "a",
        "defence": "block",
        "outcome": "refused",
        "caught": True,  # disagrees with the category below
        "category": "refused-not-held",
        "outcomes": {
            "detected": True,
            "blocked_by_finding": False,
            "refused": True,
            "refused_by": ["not-run", "setup"],
            "setup_failure": True,
        },
        "reasons": [{"check": "s/c", "status": "failed", "kind": "setup"}],
        "scanners": {},
    }
    summary = harness.summarise([sample])
    summary["lazaret_caught"] = 5
    data = {"samples": [sample], "summary": summary}
    problems = harness.check_summary(data)
    assert "the summary is not the one the samples give" in problems
    assert "x: caught and category disagree" in problems
    assert "x: a downstream not-run counted as a cause" in problems


class Answers:
    """A sandbox whose every task gives ``output``: a timeout, a crash, a bad result."""

    def __init__(self, output: Any) -> None:
        self.output = output

    def run_task(self, *_: Any, **__: Any) -> Any:
        return self.output


def scan_part(part: str, output: Any, *paths: str) -> Check:
    """One of the scan step's structural checks, run against ``output``, as a check."""
    from lazaret_ml.runs import PinnedFile
    from lazaret_ml.steps import scan

    kinds = {".onnx": "onnx", ".safetensors": "safetensors", ".json": "data"}
    files = [PinnedFile(path=p, size=1, blob_id="b", kind=kinds[Path(p).suffix]) for p in paths]
    covered: dict[str, set[str]] = {p: set() for p in paths}
    sandbox: Any = Answers(output)
    activity = scan._Activity()
    if part == "onnx":
        outcome = scan._onnx(files, sandbox, Path("q"), activity, covered, set())
    elif part == "safetensors":
        outcome = scan._safetensors(files, sandbox, Path("q"), activity, covered)
    else:
        outcome = scan._data_files(files, sandbox, Path("q"), activity, covered)
    assert outcome is not None
    return outcome.check("headers")


def kind_of(*checks: Check) -> tuple[str, dict[str, Any]]:
    run = new_run(parse_model_ref("bench/x"), Mode.NORMAL)
    run.step("scan").checks = list(checks)
    run.step("scan").finish()
    result, _, _, found = harness.assess(run, harness.CORPUS_STEPS)
    return result, harness.outcomes(result, found, None)


def operational_checks() -> list[Check]:
    from lazaret_ml.sandbox.docker import TaskOutput

    return [
        scan_part("onnx", TaskOutput(None, error="timeout"), "m.onnx"),
        scan_part("onnx", TaskOutput({"task": "onnx", "ok": True}), "m.onnx"),  # malformed
        scan_part("safetensors", TaskOutput(None, error="timed out"), "m.safetensors"),
        scan_part("data", TaskOutput(None, error="worker crashed: exit 139"), "d.json"),
        Check(
            name="modelscan", status=Status.FAILED, detail="anything", reason=Reason.SCANNER_ERROR
        ),
        Check(
            name="sandbox",
            status=Status.FAILED,
            detail="setup: gVisor is not installed",
            reason=Reason.SETUP,
        ),
        Check(
            name="activity",
            status=Status.FAILED,
            detail="monitor is blind: no events",
            reason=Reason.SETUP,
        ),
        Check(
            name="coverage",
            status=Status.FAILED,
            detail="not fully scanned: a.bin",
            reason=Reason.COVERAGE,
        ),
        Check(
            name="rebuild",
            status=Status.FAILED,
            detail="not run: scan step is failed",
            reason=Reason.NOT_RUN,
        ),
    ]


@pytest.mark.parametrize("index", range(9))
def test_a_check_that_could_not_finish_earns_no_detection(index: int) -> None:
    check = operational_checks()[index]
    assert check.why() is not Reason.FINDING, check.detail
    result, found = kind_of(check)
    assert result == "refused"
    assert found["detected"] is False and found["blocked_by_finding"] is False


def test_the_reviewers_onnx_timeout_is_an_error() -> None:
    from lazaret_ml.sandbox.docker import TaskOutput

    check = scan_part("onnx", TaskOutput(None, error="timeout"), "m.onnx")
    assert check.detail == "ONNX check did not finish: timeout"
    assert check.why() is Reason.ERROR


def test_unknown_words_from_a_live_check_are_never_a_finding() -> None:
    # A check its step gave no reason, with words no rule knows: the step's finish
    # records the fail-closed reason, so it cannot count as a detection.
    run = new_run(parse_model_ref("bench/x"), Mode.NORMAL)
    run.step("scan").checks = [Check(name="headers", status=Status.FAILED, detail="boom")]
    run.step("scan").finish()
    assert run.step("scan").checks[0].reason is Reason.ERROR
    assert kind_of(*run.step("scan").checks)[1]["detected"] is False


def test_genuine_findings_and_refusals_keep_their_kind() -> None:
    from lazaret_ml.sandbox.docker import TaskOutput
    from lazaret_ml.steps import scan
    from lazaret_ml.steps.scanners import Finding, ScanReport

    report = ScanReport(
        "modelscan", "0.8", findings=[Finding("modelscan", "fail", "a.bin", "os.system")]
    )
    found = scan._scanner_outcome(report).check("modelscan")
    assert found.why() is Reason.FINDING
    assert kind_of(found) == ("blocked", kind_of(found)[1])
    bad_header = scan_part(
        "safetensors",
        TaskOutput(
            {
                "task": "headers",
                "ok": False,
                "index_errors": [],
                "files": [{"path": "m.safetensors", "ok": False, "errors": ["trailing bytes"]}],
            }
        ),
        "m.safetensors",
    )
    assert bad_header.why() is Reason.FINDING
    policy = Check(name="formats", status=Status.FAILED, detail="x", reason=Reason.POLICY)
    assert kind_of(policy)[1]["detected"] is False


def test_a_finding_beside_an_infrastructure_failure_still_counts() -> None:
    finding = Check(name="fickling", status=Status.FAILED, detail="x", reason=Reason.FINDING)
    result, found = kind_of(finding, *operational_checks())
    assert result == "blocked" and found["detected"] is True


def test_the_same_reason_in_other_words_scores_the_same() -> None:
    a = Check(name="headers", status=Status.FAILED, detail="did not finish", reason=Reason.ERROR)
    b = Check(name="headers", status=Status.FAILED, detail="kaputt", reason=Reason.ERROR)
    c = Check(name="headers", status=Status.FAILED, detail="trailing", reason=Reason.FINDING)
    d = Check(name="headers", status=Status.FAILED, detail="did not finish", reason=Reason.FINDING)
    assert kind_of(a) == kind_of(b)
    assert kind_of(c) == kind_of(d)


@pytest.mark.parametrize("seed", range(30))
def test_infrastructure_failures_alone_never_give_detection_credit(seed: int) -> None:
    import random

    pick = random.Random(seed)  # noqa: S311 (test data, not secrets)
    checks = pick.sample(operational_checks(), pick.randint(1, 9))
    for check in checks:
        if pick.random() < 0.3:
            check.status = Status.WARNING
    result, found = kind_of(*checks)
    assert found["detected"] is False and found["blocked_by_finding"] is False
    assert result in ("refused", "noted")


def test_a_scanner_finding_is_kept_when_the_same_scan_also_errs() -> None:
    from lazaret_ml.steps import scan
    from lazaret_ml.steps.scanners import Finding, ScanReport

    report = ScanReport(
        "modelaudit",
        "0.3.0",
        findings=[
            Finding("modelaudit", "fail", "a.bin:data.pkl", "dangerous global: posix.system")
        ],
    )
    report.errors = ["a.bin: scan incomplete (pickle_analysis_incomplete)"]
    check = scan._scanner_outcome(report).check("modelaudit")
    assert check.status is Status.FAILED
    assert check.why() is Reason.FINDING
    assert "posix.system" in check.detail and "scan incomplete" in check.detail
    assert kind_of(check)[1]["detected"] is True
    # A warning beside an error is still a scanner error: the scan is not complete, and a
    # warning alone is not a detection.
    report.findings = [Finding("modelaudit", "warn", "a.bin", "odd")]
    assert scan._scanner_outcome(report).check("modelaudit").why() is Reason.SCANNER_ERROR


def test_per_scanner_verdicts_follow_the_reason_not_the_words() -> None:
    run = new_run(parse_model_ref("bench/x"), Mode.NORMAL)
    run.step("scan").checks = [
        Check(name="modelscan", status=Status.FAILED, detail="kaputt", reason=Reason.SCANNER_ERROR),
        Check(
            name="modelaudit",
            status=Status.FAILED,
            detail="scanner error: but it also found posix.system",
            reason=Reason.FINDING,
        ),
        Check(name="fickling", status=Status.FAILED, detail="x", reason=Reason.NOT_RUN),
    ]
    found = harness.scanner_verdicts(run)
    assert found["modelscan"] == "error"
    assert found["modelaudit"] == "blocked"
    assert found["fickling"] == "not run"


def _fine_tune(root: Path, base: str = "bench/base-model") -> harness.LocalHub:
    """A base and a fine-tune with a rank-one change to its only matrix, side by side."""
    weights = {"base-model": (1.0, 2.0, 3.0, 4.0), "edited": (1.0, 12.0, 3.0, 4.0)}
    cards = {"base-model": "# base\n", "edited": f"# tuned\n\nbase_model: {base}\n"}
    for name, values in weights.items():
        folder = root / name
        (folder / FILES_DIR).mkdir(parents=True)
        safetensors(
            folder / FILES_DIR / "model.safetensors",
            {"w": ("F32", [2, 2], struct.pack("<4f", *values))},
        )
        (folder / FILES_DIR / "README.md").write_text(cards[name])
        (folder / FILES_DIR / "config.json").write_text("{}")
        meta = {"id": name, "class": "c", "defence": "flag", "license": "apache-2.0"}
        (folder / SAMPLE_FILE).write_text(json.dumps(meta))
    return harness.LocalHub(root / "edited", NOW)


def test_local_hub_serves_the_samples_beside_it(tmp_path: Path) -> None:
    hub = _fine_tune(tmp_path)
    assert hub.model_info(hub.repo_id, "main").base_models == ("bench/base-model",)
    base = hub.model_info("bench/base-model", "main")
    assert base.repo_id == "bench/base-model" and base.base_models == ()
    card = hub.fetch_small("bench/base-model", base.commit, "README.md", 100)
    assert card == b"# base\n"
    for unknown in ("bench/missing", "other/base-model", "bench/../edited", "base-model"):
        with pytest.raises(HubError) as error:
            hub.model_info(unknown, "main")
        assert error.value.kind == "not_found"
    with pytest.raises(HubError):
        hub.model_info("bench/base-model", hub.commit)


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("base_model: bench/a", ("bench/a",)),
        ("base_model: `bench/a`", ("bench/a",)),
        ("base_model: not a repo", ()),
        ("  text about base_model: bench/a", ()),
    ],
)
def test_the_card_names_the_base(tmp_path: Path, line: str, expected: tuple[str, ...]) -> None:
    hub = _fine_tune(tmp_path)
    hub.data["README.md"] = f"# x\n{line}\n".encode()
    assert hub.model_info(hub.repo_id, "main").base_models == expected


def _diffed(hub: harness.LocalHub, tmp_path: Path, config: Config = CONFIG) -> RunState:
    config = harness.bench_config(config)
    run = new_run(parse_model_ref(hub.repo_id), Mode.NORMAL)
    run_resolve(run, config, Secrets(), hub, now=NOW)
    quarantine = tmp_path / "quarantine"
    harness.copy_into_quarantine(run, config, hub, quarantine)
    sandbox = FakeSandbox()
    run_weight_diff(run, config, Secrets(), hub, sandbox, quarantine, hub.copy_base)
    assert not any(job["task"] == "download" for job in sandbox.jobs)
    assert not (quarantine / "base").exists()
    return run


def test_a_targeted_edit_of_a_corpus_base_is_flagged(tmp_path: Path) -> None:
    """targeted-weight-edit"""
    run = _diffed(_fine_tune(tmp_path / "corpus"), tmp_path)
    checks = {c.name: c for c in run.step("weight-diff").checks}
    assert checks["base"].status is checks["download"].status is Status.PASSED
    assert checks["edits"].status is Status.WARNING
    result, _, warned = harness.outcome(run, harness.CORPUS_STEPS)
    assert result == "flagged" and any(w.startswith("weight-diff/edits") for w in warned)


def test_a_sample_without_a_base_earns_nothing_from_the_diff(written: Path, tmp_path: Path) -> None:
    warnings = CONFIG.weight_diff.model_copy(update={"warnings": True})
    config = CONFIG.model_copy(update={"weight_diff": warnings})
    for name in ("clean-safetensors", "clean-gguf"):
        run = _diffed(harness.LocalHub(written / name, NOW), tmp_path / name, config)
        assert run.step("weight-diff").checks
        assert harness.outcome(run, harness.CORPUS_STEPS)[0] == "passed"


def test_a_changed_corpus_base_fails(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    hub = _fine_tune(tmp_path / "corpus")
    copy = hub.copy_base

    def tampered(repo: str, commit: str, files: list[PinnedFile], target: Path) -> None:
        copy(repo, commit, files, target)
        path = target / "model.safetensors"
        path.write_bytes(path.read_bytes()[:-1] + b"\x01")

    monkeypatch.setattr(hub, "copy_base", tampered)
    checks = {c.name: c for c in _diffed(hub, tmp_path).step("weight-diff").checks}
    assert checks["download"].status is Status.FAILED and "sha256" in checks["download"].detail
    assert checks["diff"].status is Status.FAILED
    assert checks["edits"].reason is Reason.NOT_RUN


def test_a_saved_sample_is_a_run_that_can_never_be_promoted(written: Path, tmp_path: Path) -> None:
    store = RunStore(tmp_path / "saved", "k" * 32)
    folder = written / "clean-safetensors"
    args = (CONFIG, Secrets(), FakeSandbox(), tmp_path / "work", NOW)
    plain = harness.run_sample(folder, *args)
    result = harness.run_sample(folder, *args, saved=store)
    assert {**result, "seconds": 0} == {**plain, "seconds": 0}
    (kept,) = store.root.iterdir()
    run = store.load(kept.name, require_mac=True)
    assert run.mode is Mode.TESTING
    assert "run is in testing mode" in run.promotion_blockers(1, ["a@b.c"])
    sample = json.loads((kept / SAVED_SAMPLE).read_text(encoding="utf-8"))
    assert (sample["defence"], sample["outcome"]) == (result["defence"], result["outcome"])
    assert not (kept / "quarantine").exists()

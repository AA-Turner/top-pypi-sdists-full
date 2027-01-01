"""Step 3: static scans of the downloaded files, inside the sandbox.

Every scanner runs as its own container's program on the monitored gVisor runtime, with
no network and quarantine mounted read-only. Checks:

- ``sandbox``: the self-test passes with a read-only quarantine and no network, and the
  monitor sees its probes.
- ``tensor-anomalies``: check floating-point and quantized GGUF values without a base model
- ``architecture``: check dense model dimensions against the config and tokenizer
  in the read-only worker. Unsupported model families are inapplicable.
- ``promoted-data``: unexpected text in what is promoted as it is: safetensors metadata no
  exporter writes, JSON files nothing in the model refers to, and tool descriptions that
  ask for credentials or shell commands (see :mod:`lazaret_ml.steps.promoted_data`). Only
  ever a warning that needs sign-off.
- ``redundant-pickle``: a PyTorch pickle left out as a copy of the kept safetensors really
  holds the same tensors. The two shard indexes (``pytorch_model.bin.index.json`` and
  ``model.safetensors.index.json``, plain JSON) are compared by tensor name; a pickle that
  lists tensors the safetensors does not hold is not a plain copy and is a warning that needs
  sign-off. Single-file weights carry no index and cannot be verified this way.
- ``headers``: Lazaret's own strict format checks: GGUF and safetensors headers (and shard index),
  ONNX models with their external data (see :mod:`lazaret_ml.formats.onnx_file`), and
  the data files promoted as they are: JSON, text and SentencePiece models (see
  :mod:`lazaret_ml.formats.data_files`). Contrib ops, initializers nothing reads,
  external bytes no tensor uses, external data files no model reads, and control
  characters in a text file are warnings.
- ``modelscan``, ``modelaudit``, ``gguf-radar``, ``fickling``: each scanner's findings. A threat fails
  the run, a suspicious result is a warning that needs sign-off. A scanner that errors,
  times out or prints something unreadable fails.
- ``coverage``: every kept weight file was read by the checks its format needs: pickle
  by ModelScan, ModelAudit and fickling, safetensors and ONNX by the header check and
  ModelAudit, ONNX external data by the header check, kept GGUF by headers, gguf-radar and ModelAudit,
  and every kept data file by the header check. A gap fails. A file a scanner could only
  read in part is not counted as read; for a kept file that fails the scanner's check. Left-out files (other runtimes' copies) need
  ModelAudit, or for a PyTorch pickle ModelScan and fickling; one that was not scanned is a warning, and a finding in one fails the run
  like any other. ``training_args.bin`` is left out too, but needs every pickle scanner
  like a kept pickle, except that ModelAudit need not finish it: ModelScan and fickling
  must. It is never promoted, so a scanner's warning on it (the Trainer pickles its own
  classes) is a note; a threat in it still fails the run.
- ``activity``: what gVisor saw in each container. A scanner may run only the programs
  its adapter lists; anything else, any connection, or a write outside quarantine and
  /tmp fails (an unnamed temporary file opened on /tmp itself is allowed). A blind monitor fails.
- ``detonation`` (with ``scan.detonate_pickles``, remote sandbox only): attempt bounded
  loads of recognized pickle streams, one container per file. Anything
  gVisor or the audit hook saw it do fails, as does a load that never reported back. A
  pickle that could not be loaded to the end, with nothing seen, is a warning.

Runs only if the download step passed or warned.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Collection, Mapping
from dataclasses import dataclass, field, replace
from itertools import chain
from pathlib import Path, PurePosixPath
from typing import Any

from lazaret_ml import findings as identities
from lazaret_ml import run_log
from lazaret_ml.config import Config
from lazaret_ml.notes import note
from lazaret_ml.runs import Fact, PinnedFile, Reason, RunState, Status, TensorCoverage
from lazaret_ml.sandbox.docker import Sandbox, SandboxSetupError
from lazaret_ml.sandbox.monitor import MonitorReport, Programs, blind_reason, findings, summary
from lazaret_ml.steps.download import _monitor_sees, _Outcome, _selftest_outcome, listed
from lazaret_ml.steps.promoted_data import UnreadableError, json_findings, metadata_findings
from lazaret_ml.steps.resolve import (
    ONNX_DATA_KIND,
    ONNX_KIND,
    TRAINING_ARGS_KIND,
    TRAINING_LOG_KIND,
)
from lazaret_ml.steps.scanners import MAX_FINDINGS, SCANNERS, Finding, Level, Scanner, ScanReport
from lazaret_ml.tensor_findings import TensorFinding
from lazaret_ml.trust import provenance

HEADERS = "headers"
TENSOR_ANOMALIES = "tensor-anomalies"
REDUNDANT = "redundant-pickle"
PROMOTED_DATA = "promoted-data"
DATA_KIND = "data"
MAX_INDEX_BYTES = 50 * 1024 * 1024
CHECKS = (
    "sandbox",
    HEADERS,
    "architecture",
    TENSOR_ANOMALIES,
    PROMOTED_DATA,
    REDUNDANT,
    *(s.name for s in SCANNERS),
    "coverage",
    "activity",
)
# What each kept weight format must be read by.
REQUIRED = {
    "pytorch-pickle": ("modelscan", "modelaudit", "fickling"),
    "safetensors": (HEADERS, "modelaudit"),
    "gguf": (HEADERS, "gguf-radar", "modelaudit"),
    ONNX_KIND: (HEADERS, "modelaudit"),
    ONNX_DATA_KIND: (HEADERS,),
    TRAINING_ARGS_KIND: ("modelscan", "fickling"),
    DATA_KIND: (HEADERS,),
}
LEFT_OUT_REQUIRED = ("modelaudit",)
# A left-out PyTorch pickle also counts as read when both dedicated pickle scanners
# finished it, the same bar as TRAINING_ARGS_KIND. ModelAudit often stops part way through
# a large one.
LEFT_OUT_PICKLE = ("modelscan", "fickling")
SHOWN = 5
DETONATION = "detonation"
PICKLE_SUFFIXES = (".bin", ".pt", ".pth", ".pkl", ".pickle", ".joblib", ".ckpt")


@dataclass
class _Activity:
    lines: list[str] = field(default_factory=list)
    blind: list[str] = field(default_factory=list)
    seen: list[str] = field(default_factory=list)

    def add(
        self,
        label: str,
        report: MonitorReport | None,
        container_id: str,
        programs: Programs = frozenset(),
        may_fork: bool = False,
    ) -> None:
        report = report or MonitorReport()
        events = report.for_container(container_id) if container_id else []
        blind = blind_reason(report, events)
        if blind is not None:
            self.blind.append(f"{label}: {blind}")
            return
        self.lines.extend(
            f"{label}: {line}" for line in findings(events, frozenset(), programs, may_fork)
        )
        self.seen.append(f"{label} ({summary(events)})")

    def outcome(self) -> _Outcome:
        if self.blind:
            return _Outcome(
                Status.FAILED, "monitor is blind: " + "; ".join(self.blind), reason=Reason.SETUP
            )
        if self.lines:
            more = f" (+{len(self.lines) - SHOWN} more)" if len(self.lines) > SHOWN else ""
            return _Outcome(
                Status.FAILED, "; ".join(self.lines[:SHOWN]) + more, reason=Reason.FINDING
            )
        if not self.seen:
            return _Outcome(Status.PASSED, "nothing ran in the sandbox", reason=Reason.INAPPLICABLE)
        return _Outcome(Status.PASSED, "nothing unexpected: " + "; ".join(self.seen))


def prove_read_only_sandbox(sandbox: Sandbox, quarantine: Path) -> _Outcome:
    """Self-test a sandbox with no network and quarantine read-only. Raises
    SandboxSetupError if it cannot start."""
    return prove_sandbox(sandbox, quarantine, read_only=True)


def prove_sandbox(
    sandbox: Sandbox, quarantine: Path, read_only: bool, writable: str | None = None
) -> _Outcome:
    """Self-test a sandbox with no network, and quarantine read-only or writable as the
    task will have it (``writable``: the one folder a read-only task may write). Raises
    SandboxSetupError if it cannot start."""
    description = sandbox.describe()
    job: dict[str, Any] = {"task": "selftest", "read_only": read_only}
    if writable is not None:
        job["writable"] = writable
    selftest = sandbox.run_task(
        job, quarantine, egress=False, read_only=read_only, writable=writable
    )
    outcome = _selftest_outcome(description, selftest.result, selftest.error)
    if outcome.status is Status.PASSED:
        outcome = _monitor_sees(selftest, outcome)
    return outcome


def _index_tensor_names(quarantine: Path, index_rel: str) -> set[str] | None:
    """The tensor names a sharded-model index lists, or None if it is missing, too large or
    not a readable ``weight_map``. Only the small JSON index is parsed, never any weights."""
    path = quarantine / "files" / index_rel
    try:
        if path.stat().st_size > MAX_INDEX_BYTES:
            return None
        data = json.loads(path.read_bytes())
    except (OSError, ValueError, RecursionError):
        return None
    weight_map = data.get("weight_map") if isinstance(data, dict) else None
    if not isinstance(weight_map, dict):
        return None
    return {name for name in weight_map if isinstance(name, str)}


def _redundant_pickles(files: list[PinnedFile], quarantine: Path) -> _Outcome:
    """Check that each left-out PyTorch pickle really duplicates the kept safetensors, by the
    tensor names the two index files list. A pickle that declares tensors the safetensors does
    not hold is not a plain copy: a warning that needs sign-off, since those weights would be
    neither rebuilt nor promoted yet ship alongside the model. Single-file weights carry no
    index to compare, so they cannot be verified this way and are left as resolved."""
    pickles = [f for f in files if f.left_out and f.kind == "pytorch-pickle"]
    if not pickles:
        return _Outcome(Status.PASSED, "no left-out PyTorch pickle to verify")
    warns: list[str] = []
    notes: list[str] = []
    for folder in sorted({PurePosixPath(f.path).parent.as_posix() for f in pickles}):
        prefix = "" if folder in {"", "."} else f"{folder}/"
        where = prefix or "the model"
        pickle_names = _index_tensor_names(quarantine, f"{prefix}pytorch_model.bin.index.json")
        safe_names = _index_tensor_names(quarantine, f"{prefix}model.safetensors.index.json")
        if pickle_names is None or safe_names is None:
            notes.append(
                f"{where}: single-file weights, pickle not verified against the safetensors"
            )
            continue
        extra = sorted(pickle_names - safe_names)
        if extra:
            more = f", +{len(extra) - SHOWN} more" if len(extra) > SHOWN else ""
            warns.append(
                f"{prefix}pytorch_model.bin declares {len(extra)} tensor(s) the safetensors does "
                f"not hold, so it is not a plain copy: {', '.join(extra[:SHOWN])}{more}"
            )
        else:
            notes.append(
                f"{where}: pickle duplicates the safetensors ({len(pickle_names)} tensors)"
            )
    if warns:
        return _Outcome(
            Status.WARNING, "; ".join(warns + notes)[:1500], items=warns, reason=Reason.FINDING
        )
    return _Outcome(Status.PASSED, "; ".join(notes)[:1500] or "nothing to verify")


def run_scan(
    run: RunState,
    config: Config,
    sandbox: Sandbox,
    quarantine: Path,
    sources: Mapping[str, identities.Source] | None = None,
) -> None:
    """Scan the downloaded files. ``sources`` says which pinned file each scanned path
    stands for, for finding identities; by default each file stands for itself."""
    step = run.step("scan")
    if step.status is Status.SKIPPED or run.stopped is not None:
        return
    step.status = Status.RUNNING
    step.checks = []
    results: dict[str, _Outcome] = {}

    def record(name: str, outcome: _Outcome) -> None:
        results[name] = outcome
        step.checks.append(outcome.check(name))

    names = (*CHECKS, DETONATION) if config.scan.detonate_pickles else CHECKS

    def not_run(reason: str) -> None:
        for name in names:
            if name not in results:
                record(name, _Outcome(Status.FAILED, f"not run: {reason}", reason=Reason.NOT_RUN))
        step.finish()

    download = run.step("download").status
    if download not in {Status.PASSED, Status.WARNING}:
        not_run(f"download step is {download.value}")
        return
    files = [f for f in run.files if f.downloaded]
    for file in files:
        file.scanned_by = []

    # 1. The sandbox, as the scanners will get it: no network, quarantine read-only.
    try:
        outcome = prove_read_only_sandbox(sandbox, quarantine)
    except SandboxSetupError as exc:
        record("sandbox", _Outcome(Status.FAILED, f"setup: {exc}", reason=Reason.SETUP))
        not_run("no sandbox")
        return
    record("sandbox", outcome)
    if outcome.status is Status.FAILED:
        not_run("sandbox self-test failed")
        return

    activity = _Activity()
    covered: dict[str, set[str]] = {f.path: set() for f in files}
    runtime_ops: set[str] = set()  # ONNX models using ops only onnxruntime defines
    external_data: set[str] = set()  # ONNX models with weights in another file
    quiet = {f.path for f in files if f.kind == TRAINING_ARGS_KIND}
    try:
        # 2. Derive expected value coverage independently in the header worker: tensors to
        # check, tensors to skip, and how many of the skipped are block scales.
        note("file headers")
        expected: dict[str, tuple[int, int, int]] = {}
        metadata: dict[str, object] = {}
        record(
            HEADERS,
            _headers(
                files,
                sandbox,
                quarantine,
                activity,
                covered,
                runtime_ops,
                config.scan.modelopt,
                expected,
                metadata,
                external_data,
            ),
        )
        record(
            "architecture",
            _architecture(
                files, sandbox, quarantine, activity, results[HEADERS], config.scan.modelopt
            ),
        )
        note("weight values")
        record(
            TENSOR_ANOMALIES,
            _anomalies(
                files,
                sandbox,
                quarantine,
                activity,
                results[HEADERS],
                expected,
                config.scan.modelopt,
            ),
        )
        record(PROMOTED_DATA, _promoted_data(files, quarantine, results[HEADERS], metadata))
        record(REDUNDANT, _redundant_pickles(files, quarantine))
        # 3. The scanners, one container each.
        timeout = max(60, config.sandbox.timeout_minutes * 60 - 60)
        if config.scan.detonate_pickles:
            record(DETONATION, _detonate(files, sandbox, quarantine, config.scan.detonate_seconds))
        for number, scanner in enumerate(SCANNERS, 1):
            note(f"{scanner.name}, scanner {number} of {len(SCANNERS)}")
            report = _run_scanner(scanner, files, sandbox, quarantine, timeout, activity)
            if report is None:
                record(
                    scanner.name,
                    _Outcome(
                        Status.PASSED, "no files for this scanner", reason=Reason.INAPPLICABLE
                    ),
                )
                continue
            run.scanners[scanner.name] = report.version
            # Only a kept file's partial scan is an error: a left-out file is never
            # promoted, and coverage lists it as not scanned.
            left_out = {f.path for f in files if f.left_out}
            _accept_onnx_gaps(report, left_out, runtime_ops, external_data)
            _accept_text_gaps(report, files, quarantine)
            _accept_msgpack(report, files, sandbox, quarantine, activity)
            _accept_weights(report, files, sandbox, quarantine, activity)
            report.errors += [
                f"{path}: scan incomplete ({reasons})"
                for path, reasons in report.partial.items()
                if path not in left_out
            ]
            for path in report.scanned:
                if path in covered:
                    covered[path].add(scanner.name)
            record(scanner.name, _scanner_outcome(report, quiet))
    except SandboxSetupError as exc:
        record("sandbox", _Outcome(Status.FAILED, f"setup: {exc}", reason=Reason.SETUP))
        not_run("no sandbox")
        return

    for file in files:
        file.scanned_by = sorted(covered[file.path])
    record("coverage", _coverage(run, files, covered))
    record("activity", activity.outcome())
    if sources is None:
        sources = identities.intake_sources(run, quarantine)
    policy = identities.policy_digest(config)
    identities.assign(run, "scan", step.checks, sources, policy)
    inputs = {path: source.sha256 for path, source in sources.items()}
    provenance.record_sandbox_execution(
        run, "scan", config.sandbox.provider, dict(run.scanners), inputs, policy
    )
    step.finish()


def _headers(
    files: list[PinnedFile],
    sandbox: Sandbox,
    quarantine: Path,
    activity: _Activity,
    covered: dict[str, set[str]],
    runtime_ops: set[str],
    modelopt: str | None = None,
    expected: dict[str, tuple[int, int, int]] | None = None,
    metadata: dict[str, object] | None = None,
    external_data: set[str] | None = None,
) -> _Outcome:
    """Lazaret's own format checks: safetensors, GGUF, ONNX models and data files."""
    parts = [
        _safetensors(files, sandbox, quarantine, activity, covered, modelopt, expected, metadata),
        _gguf_headers(files, sandbox, quarantine, activity, covered, expected),
        _onnx(files, sandbox, quarantine, activity, covered, runtime_ops, expected, external_data),
        _data_files(files, sandbox, quarantine, activity, covered),
    ]
    found = [p for p in parts if p is not None]
    if not found:
        # Passed with nothing to check: the reason says so, for whoever must tell that
        # apart from a check that did its work (rescan records leave it out).
        return _Outcome(
            Status.PASSED, "no safetensors, GGUF, ONNX or data files", reason=Reason.INAPPLICABLE
        )
    for status in (Status.FAILED, Status.WARNING):
        bad = [p for p in found if p.status is status]
        if bad:
            items = [item for p in bad for item in p.items]
            # A finding in any part makes it a finding; otherwise the first part's reason.
            reasons = [p.reason for p in bad]
            reason = Reason.FINDING if Reason.FINDING in reasons else reasons[0]
            return _Outcome(status, "; ".join(p.detail for p in bad), items=items, reason=reason)
    return _Outcome(Status.PASSED, "; ".join(p.detail for p in found))


def _gguf_headers(
    files: list[PinnedFile],
    sandbox: Sandbox,
    quarantine: Path,
    activity: _Activity,
    covered: dict[str, set[str]],
    expected: dict[str, tuple[int, int, int]] | None,
) -> _Outcome | None:
    paths = sorted(f.path for f in files if not f.left_out and f.kind == "gguf")
    if not paths:
        return None
    task = "gguf-headers"
    output = sandbox.run_task(
        {"task": task, "files": paths}, quarantine, egress=False, read_only=True
    )
    activity.add(task, output.monitor, output.container_id)
    result = output.result if isinstance(output.result, dict) else {}
    if output.error or result.get("task") != task:
        return _Outcome(
            Status.FAILED, output.error or "missing GGUF header result", reason=Reason.ERROR
        )
    if result.get("ok") is False and isinstance(result.get("error"), str):
        return _Outcome(Status.FAILED, result["error"][:350], reason=Reason.FINDING)
    counts = result.get("coverage")
    if result.get("ok") is not True or not isinstance(counts, dict) or set(counts) != set(paths):
        return _Outcome(Status.FAILED, "incomplete GGUF header coverage", reason=Reason.COVERAGE)
    total = 0
    for path, pair in counts.items():
        if not _valid_counts(pair):
            return _Outcome(Status.FAILED, "invalid GGUF tensor counts", reason=Reason.ERROR)
        if expected is not None:
            expected[path] = (pair[0], pair[1], 0)
        covered[path].add(HEADERS)
        total += sum(pair)
    return _Outcome(Status.PASSED, f"{len(paths)} GGUF file(s), {total} tensors, all valid")


def _valid_counts(pair: object) -> bool:
    return (
        isinstance(pair, list)
        and len(pair) == 2
        and all(type(n) is int and 0 <= n <= 2**63 - 1 for n in pair)
    )


def _anomalies(
    files: list[PinnedFile],
    sandbox: Sandbox,
    quarantine: Path,
    activity: _Activity,
    headers: _Outcome,
    expected: dict[str, tuple[int, int, int]],
    modelopt: str | None = None,
) -> _Outcome:
    paths = sorted(
        f.path for f in files if not f.left_out and f.kind in {"safetensors", "gguf", ONNX_KIND}
    )
    external = sorted(f.path for f in files if not f.left_out and f.kind == ONNX_DATA_KIND)
    if not paths:
        return _Outcome(
            Status.PASSED, "no kept safetensors, GGUF or ONNX models", reason=Reason.INAPPLICABLE
        )
    if headers.status is Status.FAILED:
        return _Outcome(Status.FAILED, "header checks failed", reason=Reason.NOT_RUN)
    output = sandbox.run_task(
        {
            "task": TENSOR_ANOMALIES,
            "files": paths,
            "external": external,
            **({"modelopt": modelopt} if modelopt else {}),
        },
        quarantine,
        egress=False,
        read_only=True,
    )
    activity.add(TENSOR_ANOMALIES, output.monitor, output.container_id)
    result = output.result if isinstance(output.result, dict) else {}
    if output.error or result.get("task") != TENSOR_ANOMALIES or result.get("ok") is not True:
        error = output.error or result.get("error") or "missing or invalid result"
        return _Outcome(
            Status.FAILED, f"tensor scan failed: {str(error)[:300]}", reason=Reason.ERROR
        )
    coverage = result.get("coverage")
    if not isinstance(coverage, dict) or set(coverage) != set(paths):
        return _Outcome(Status.FAILED, "incomplete tensor scan", reason=Reason.COVERAGE)
    skips = result.get("skip_reasons", {})
    if not isinstance(skips, dict) or not skips.keys() <= coverage.keys():
        return _Outcome(Status.FAILED, "invalid tensor skip report", reason=Reason.COVERAGE)
    totals: dict[str, TensorCoverage] = {}
    formats = {f.path: f.kind for f in files if not f.left_out}
    checked = skipped = 0
    for path, pair in coverage.items():
        if not _valid_counts(pair):
            return _Outcome(Status.FAILED, "invalid tensor counts", reason=Reason.ERROR)
        reasons = skips.get(path, {})
        scales = reasons.get("block_scale", 0) if isinstance(reasons, dict) else 0
        if expected.get(path) != (pair[0], pair[1], scales):
            return _Outcome(
                Status.FAILED, f"{path}: tensor counts disagree with header", reason=Reason.COVERAGE
            )
        kind = formats[path]
        allowed = {"empty", "unsupported_dtype", "block_scale"}
        if (
            not isinstance(reasons, dict)
            or not reasons.keys() <= allowed
            or any(type(n) is not int or not 0 < n <= pair[1] for n in reasons.values())
            or sum(reasons.values()) != pair[1]
        ):
            return _Outcome(
                Status.FAILED, f"{path}: incomplete tensor skip reasons", reason=Reason.COVERAGE
            )
        row = totals.setdefault(kind, TensorCoverage())
        row.files += 1
        row.checked += pair[0]
        row.skipped += pair[1]
        row.empty += reasons.get("empty", 0)
        row.unsupported_dtype += reasons.get("unsupported_dtype", 0)
        row.block_scale += reasons.get("block_scale", 0)
        checked += pair[0]
        skipped += pair[1]
    problems, warnings = result.get("problems"), result.get("warnings")
    raw = result.get("tensor_findings", [])
    if (
        not isinstance(problems, list)
        or not isinstance(warnings, list)
        or not isinstance(raw, list)
        or len(raw) != len(problems) + len(warnings)
        or len(problems) + len(warnings) > MAX_FINDINGS
        or any(
            not isinstance(s, str) or not s.strip() or len(s) > 4096 for s in problems + warnings
        )
    ):
        return _Outcome(Status.FAILED, "invalid tensor findings", reason=Reason.ERROR)
    try:
        evidence = [TensorFinding.model_validate(row) for row in raw]
    except ValueError:
        return _Outcome(Status.FAILED, "invalid tensor evidence", reason=Reason.ERROR)
    if (
        any(
            not coverage.get(f.path, [0])[0] or (f.peer and not coverage.get(f.peer.path, [0])[0])
            for f in evidence
        )
        or [f.message() for f in evidence if f.severity == "failed"] != problems
        or [f.message() for f in evidence if f.severity == "warning"] != warnings
        or [f.message() for f in evidence] != problems + warnings
    ):
        return _Outcome(Status.FAILED, "inconsistent tensor evidence", reason=Reason.ERROR)
    detail = f"{checked} tensor(s) checked, {skipped} skipped"
    items = problems + warnings
    if items:
        status = Status.FAILED if problems else Status.WARNING
        return _Outcome(
            status,
            f"{detail}, {listed(items)}",
            items=items,
            reason=Reason.FINDING,
            tensor_findings=evidence,
            tensor_coverage=totals,
        )
    return _Outcome(
        Status.PASSED,
        detail,
        reason=None if checked else Reason.INAPPLICABLE,
        tensor_coverage=totals,
    )


def _architecture(
    files: list[PinnedFile],
    sandbox: Sandbox,
    quarantine: Path,
    activity: _Activity,
    header_check: _Outcome,
    modelopt: str | None,
) -> _Outcome:
    kept = {f.path for f in files if not f.left_out}
    paths = sorted(
        p
        for p in kept
        if "/" not in p and p.endswith(".safetensors") and p != "adapter_model.safetensors"
    )
    if "config.json" not in kept or not paths or modelopt:
        return _Outcome(
            Status.PASSED,
            "no applicable dense root safetensors and config pair",
            reason=Reason.INAPPLICABLE,
        )
    if header_check.status is Status.FAILED:
        return _Outcome(Status.FAILED, "not run: header checks failed", reason=Reason.NOT_RUN)
    output = sandbox.run_task(
        {"task": "architecture", "files": paths, "tokenizer": "tokenizer.json" in kept},
        quarantine,
        egress=False,
        read_only=True,
    )
    activity.add("architecture", output.monitor, output.container_id)
    result = output.result
    if output.error or not isinstance(result, dict) or result.get("task") != "architecture":
        return _Outcome(
            Status.FAILED, "architecture validation did not finish", reason=Reason.ERROR
        )
    status, detail = result.get("status"), result.get("detail")
    if not isinstance(detail, str) or not detail.strip() or len(detail) > 1024:
        return _Outcome(Status.FAILED, "invalid architecture result", reason=Reason.ERROR)
    if status == "checked":
        return _Outcome(Status.PASSED, detail)
    if status == "unsupported":
        return _Outcome(Status.PASSED, detail, reason=Reason.INAPPLICABLE)
    if status == "uncovered":
        return _Outcome(Status.PASSED, f"{detail}; layout not checked", reason=Reason.INAPPLICABLE)
    if status == "review":
        return _Outcome(Status.WARNING, detail, items=[detail], reason=Reason.FINDING)
    if status == "invalid":
        return _Outcome(Status.FAILED, detail, reason=Reason.FINDING)
    return _Outcome(Status.FAILED, "invalid or incomplete architecture result", reason=Reason.ERROR)


def _safetensors(
    files: list[PinnedFile],
    sandbox: Sandbox,
    quarantine: Path,
    activity: _Activity,
    covered: dict[str, set[str]],
    modelopt: str | None = None,
    expected: dict[str, tuple[int, int, int]] | None = None,
    metadata: dict[str, object] | None = None,
) -> _Outcome | None:
    paths = [f.path for f in files if f.path.endswith((".safetensors", ".safetensors.index.json"))]
    kept = [f.path for f in files if not f.left_out and f.kind == "safetensors"]
    job: dict[str, Any] = {"task": HEADERS, "files": paths, "weights": kept}
    if modelopt:
        if not kept:
            return _Outcome(
                Status.FAILED, "modelopt requires kept safetensors", reason=Reason.COVERAGE
            )
        job.update(modelopt=modelopt)
    if not any(p.endswith(".safetensors") for p in paths):
        return None
    output = sandbox.run_task(job, quarantine, egress=False, read_only=True)
    activity.add(HEADERS, output.monitor, output.container_id)
    result = output.result
    if output.error or not isinstance(result, dict) or not isinstance(result.get("files"), list):
        return _Outcome(
            Status.FAILED, f"did not finish: {output.error or 'no result'}", reason=Reason.ERROR
        )
    problems: list[str] = []
    tensors = 0
    quantized = 0
    kept_paths = set(kept)
    remaining = {p for p in paths if p.endswith(".safetensors")}
    for item in result["files"]:
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("path"), str)
            or item["path"] not in remaining
        ):
            return _Outcome(Status.FAILED, "result is malformed", reason=Reason.ERROR)
        path = item["path"]
        remaining.remove(path)
        covered[path].add(HEADERS)
        if metadata is not None:
            metadata[path] = item.get("metadata")
        if item.get("ok") is not True:
            errors = item.get("errors") or ["not ok"]
            problems.append(f"{item['path']}: {'; '.join(str(e) for e in errors[:2])}")
            continue
        count = item.get("tensors")
        if type(count) is not int or not 0 <= count <= 2**63 - 1:
            return _Outcome(Status.FAILED, "invalid header tensor count", reason=Reason.ERROR)
        tensors += count
        floats = item.get("nonempty_floats")
        if modelopt and result.get("ok") is True:
            extra = item.get("modelopt_weights")
            if (
                type(extra) is not int
                or type(floats) is not int
                or floats < 0
                or not 0 <= extra <= count - floats
                or (extra and path not in kept_paths)
            ):
                return _Outcome(Status.FAILED, "invalid ModelOpt counts", reason=Reason.COVERAGE)
            quantized += extra
        packed, scales = item.get("quantized_values"), item.get("block_scales")
        if (
            expected is not None
            and type(floats) is int
            and type(packed) is int
            and type(scales) is int
            and min(floats, packed, scales) >= 0
            and floats + packed + scales <= count
        ):
            expected[path] = (floats + packed, count - floats - packed, scales)
    if remaining:
        return _Outcome(Status.FAILED, "missing safetensors header results", reason=Reason.COVERAGE)
    problems.extend(str(e) for e in result.get("index_errors", []))
    if problems or result.get("ok") is not True:
        return _Outcome(
            Status.FAILED,
            "; ".join(problems[:SHOWN] or ["not ok"]),
            reason=Reason.FINDING if problems else Reason.ERROR,
        )
    count = sum(p.endswith(".safetensors") for p in paths)
    note = ""
    if modelopt:
        layers = result.get("layers")
        if (
            result.get("modelopt") != modelopt
            or type(layers) is not int
            or layers < 1
            or layers != quantized
        ):
            return _Outcome(Status.FAILED, "missing ModelOpt validation", reason=Reason.COVERAGE)
        note = f", {layers} ModelOpt {modelopt} linear weights validated"
    return _Outcome(
        Status.PASSED, f"{count} safetensors file(s), {tensors} tensors, all valid{note}"
    )


def _onnx(
    files: list[PinnedFile],
    sandbox: Sandbox,
    quarantine: Path,
    activity: _Activity,
    covered: dict[str, set[str]],
    runtime_ops: set[str],
    expected: dict[str, tuple[int, int, int]] | None = None,
    external_data: set[str] | None = None,
) -> _Outcome | None:
    """Strict ONNX checks of kept models and their external data. Only kept files are
    sent, so external data can only point at a kept data file. Valid models that use ops
    only onnxruntime defines are added to ``runtime_ops``, and valid models that keep
    weights in another file to ``external_data``."""
    paths = [f.path for f in files if not f.left_out and f.kind in {ONNX_KIND, ONNX_DATA_KIND}]
    if not paths:
        return None
    output = sandbox.run_task(
        {"task": "onnx", "files": paths}, quarantine, egress=False, read_only=True
    )
    activity.add("onnx", output.monitor, output.container_id)
    result = output.result
    if (
        output.error
        or not isinstance(result, dict)
        or not isinstance(result.get("files"), list)
        or not isinstance(result.get("unused_data"), list)
    ):
        reason = output.error or (result or {}).get("error") or "no result"
        return _Outcome(
            Status.FAILED, f"ONNX check did not finish: {str(reason)[:300]}", reason=Reason.ERROR
        )
    models = {p for p in paths if p.endswith(".onnx")}
    data = set(paths) - models
    problems: list[str] = []
    warnings: list[str] = []
    tensors = 0
    seen: set[str] = set()
    for item in result["files"]:
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("path"), str)
            or item["path"] not in models
            or item["path"] in seen
        ):
            return _Outcome(Status.FAILED, "ONNX check result is malformed", reason=Reason.ERROR)
        path = str(item["path"])
        external = item.get("external", [])
        if not isinstance(external, list) or any(
            not isinstance(p, str) or p not in data for p in external
        ):
            return _Outcome(Status.FAILED, "ONNX check result is malformed", reason=Reason.ERROR)
        seen.add(path)
        covered[path].add(HEADERS)
        for name in external:
            covered[name].add(HEADERS)
        if item.get("ok") is not True:
            errors = item.get("errors") or ["not ok"]
            problems.append(f"{path}: {'; '.join(str(e) for e in errors[:2])}")
            continue
        count = item.get("tensors")
        if type(count) is not int or not 0 <= count <= 2**63 - 1:
            return _Outcome(Status.FAILED, "invalid ONNX tensor count", reason=Reason.ERROR)
        tensors += count
        floats = item.get("nonempty_floats")
        if expected is not None and type(floats) is int and 0 <= floats <= count:
            expected[path] = (floats, count - floats, 0)
        if item.get("runtime_ops"):
            runtime_ops.add(path)
        if external and external_data is not None:
            external_data.add(path)
        warnings.extend(f"{path}: {w}" for w in item.get("warnings", []))
    if seen != models:
        return _Outcome(Status.FAILED, "ONNX check skipped a model", reason=Reason.ERROR)
    unused = [str(p) for p in result["unused_data"] if p in data]
    for name in unused:
        covered[name].add(HEADERS)  # read and found to be used by no model; never promoted
    warnings.extend(f"{name}: external data no model reads, dropped" for name in unused)
    if problems or result.get("ok") is not True:
        return _Outcome(
            Status.FAILED,
            "; ".join(problems[:SHOWN] or ["ONNX check not ok"]),
            reason=Reason.FINDING if problems else Reason.ERROR,
        )
    head = f"{len(models)} ONNX model(s), {tensors} tensors, valid"
    if warnings:
        return _Outcome(
            Status.WARNING, f"{head}; {listed(warnings)}", items=warnings, reason=Reason.FINDING
        )
    return _Outcome(Status.PASSED, head)


def _data_files(
    files: list[PinnedFile],
    sandbox: Sandbox,
    quarantine: Path,
    activity: _Activity,
    covered: dict[str, set[str]],
) -> _Outcome | None:
    """Strict checks of the kept data files, which are promoted as they are."""
    paths = [f.path for f in files if not f.left_out and f.kind == DATA_KIND]
    if not paths:
        return None
    output = sandbox.run_task(
        {"task": "data-files", "files": paths}, quarantine, egress=False, read_only=True
    )
    activity.add("data-files", output.monitor, output.container_id)
    result = output.result
    if output.error or not isinstance(result, dict) or not isinstance(result.get("files"), list):
        return _Outcome(
            Status.FAILED,
            f"data file check did not finish: {output.error or 'no result'}",
            reason=Reason.ERROR,
        )
    problems: list[str] = []
    warnings: list[str] = []
    seen: set[str] = set()
    for item in result["files"]:
        if not isinstance(item, dict) or item.get("path") not in paths:
            return _Outcome(
                Status.FAILED, "data file check result is malformed", reason=Reason.ERROR
            )
        path = str(item["path"])
        seen.add(path)
        covered[path].add(HEADERS)
        if item.get("ok") is not True:
            errors = item.get("errors") or ["not ok"]
            problems.append(f"{path}: {'; '.join(str(e) for e in errors[:2])}")
        warnings.extend(f"{path}: {w}" for w in item.get("warnings", []))
    if seen != set(paths):
        return _Outcome(Status.FAILED, "data file check skipped a file", reason=Reason.ERROR)
    if problems or result.get("ok") is not True:
        return _Outcome(
            Status.FAILED,
            "; ".join(problems[:SHOWN] or ["data file check not ok"]),
            reason=Reason.FINDING if problems else Reason.ERROR,
        )
    head = f"{len(paths)} data file(s) strictly valid"
    if warnings:
        return _Outcome(
            Status.WARNING, f"{head}; {listed(warnings)}", items=warnings, reason=Reason.FINDING
        )
    return _Outcome(Status.PASSED, head)


def _promoted_data(
    files: list[PinnedFile], quarantine: Path, headers: _Outcome, metadata: dict[str, object]
) -> _Outcome:
    """Text that would ride to the trusted bucket in files nothing rewrites."""
    kept = [f for f in files if not f.left_out]
    if headers.status is Status.FAILED:
        return _Outcome(Status.FAILED, "header checks failed", reason=Reason.NOT_RUN)
    weights = sorted(f.path for f in kept if f.path.endswith(".safetensors"))
    data = [f.path for f in kept if f.kind == DATA_KIND]
    if not weights and not data:
        return _Outcome(Status.PASSED, "no safetensors or data files", reason=Reason.INAPPLICABLE)
    try:
        found = [line for p in weights for line in metadata_findings(p, metadata.get(p))]
        found += json_findings(quarantine / "files", data)
    except UnreadableError as exc:
        return _Outcome(Status.FAILED, f"did not finish: {exc}", reason=Reason.ERROR)
    head = f"{len(weights)} safetensors metadata map(s) and {len(data)} data file(s) inspected"
    if found:
        return _Outcome(
            Status.WARNING, f"{head}; {listed(found)}", items=found, reason=Reason.FINDING
        )
    return _Outcome(Status.PASSED, head)


def _run_scanner(
    scanner: Scanner,
    files: list[PinnedFile],
    sandbox: Sandbox,
    quarantine: Path,
    timeout: int,
    activity: _Activity,
) -> ScanReport | None:
    paths = [f.path for f in files if scanner.wanted(f.path, f.kind)]
    if not paths:
        return None
    output = sandbox.run_program(scanner.command(paths, timeout), quarantine, env=dict(scanner.env))
    activity.add(
        scanner.name,
        output.monitor,
        output.container_id,
        scanner.allowed_programs,
        scanner.may_fork,
    )
    report = scanner.parse(output, paths)
    run_log.emit(
        f"scanner {scanner.name} version={report.version!r} exit={output.exit_code} "
        f"selected={len(paths)} scanned={len(report.scanned)} partial={len(report.partial)}",
        debug=True,
    )
    run_log.debug_events(
        f"scanner {scanner.name}",
        chain(
            (
                f"{finding.level} file={finding.path!r} detail={finding.message!r}"
                for finding in report.findings
            ),
            (f"partial file={path!r} reason={reason!r}" for path, reason in report.partial.items()),
            (f"error={error!r}" for error in report.errors),
            (f"scanned file={path!r}" for path in sorted(report.scanned)),
        ),
        limit=2048,
    )
    return report


def _detonate(
    files: list[PinnedFile], sandbox: Sandbox, quarantine: Path, seconds: int
) -> _Outcome:
    """Attempt bounded loads of recognized pickle streams and judge what was seen."""
    paths = [
        f.path for f in files if f.kind == "pytorch-pickle" or f.path.endswith(PICKLE_SUFFIXES)
    ]
    if not paths:
        return _Outcome(Status.PASSED, "no pickle files", reason=Reason.INAPPLICABLE)
    bad: list[str] = []
    silent: list[str] = []  # no answer: not a finding, still a failure
    unfinished: list[str] = []
    loaded = 0
    for path in paths:
        output = sandbox.run_task(
            {"task": "detonate", "file": path, "seconds": seconds},
            quarantine,
            egress=False,
            read_only=True,
        )
        # gVisor's view comes first: a payload cannot reach it.
        report = output.monitor or MonitorReport()
        events = report.for_container(output.container_id) if output.container_id else []
        blind = blind_reason(report, events)
        if blind is not None:
            silent.append(f"{path}: monitor is blind: {blind}")
        else:
            observed = findings(events)
            bad.extend(f"{path}: {line}" for line in observed)
            run_log.debug_events(
                "pickle monitor", (f"file={path!r} {line}" for line in observed), limit=256
            )
        result = output.result
        if output.error or not isinstance(result, dict) or result.get("ok") is not True:
            reason = output.error or (result or {}).get("error") or "no result"
            silent.append(f"{path}: did not report back: {str(reason)[:200]}")
            run_log.emit(f"pickle file={path!r} status=no-result", debug=True)
            continue
        for event in result.get("events", []):
            if isinstance(event, dict):
                bad.append(f"{path}: {event.get('event')} {event.get('detail', '')}"[:300])
        run_log.debug_events(
            "pickle audit",
            (
                f"file={path!r} event={event.get('event')!r}"
                for event in result.get("events", [])
                if isinstance(event, dict)
            ),
            limit=256,
        )
        for item in result.get("pickles", []):
            if not isinstance(item, dict):
                continue
            loaded += 1
            run_log.emit(
                f"pickle file={path!r} member={item.get('name')!r} loaded={item.get('loaded')!r} "
                f"status={'unfinished' if item.get('error') else 'reported'}",
                debug=True,
            )
            _log_pickle_opcodes(path, item)
            if item.get("error"):
                unfinished.append(f"{path} ({item.get('name')}): {item['error']}")
    if bad:
        # Code ran while loading: a finding, whatever else happened.
        lines = bad + silent
        more = f" (+{len(lines) - SHOWN} more)" if len(lines) > SHOWN else ""
        detail = "loading ran code: " + "; ".join(lines[:SHOWN]) + more
        return _Outcome(Status.FAILED, detail, reason=Reason.FINDING)
    if silent:
        # A worker that never reported back proves nothing either way: it still blocks.
        more = f" (+{len(silent) - SHOWN} more)" if len(silent) > SHOWN else ""
        detail = "loading did not finish: " + "; ".join(silent[:SHOWN]) + more
        return _Outcome(Status.FAILED, detail, reason=Reason.ERROR)
    head = f"{loaded} pickle(s) in {len(paths)} file(s) loaded for real"
    if unfinished:
        shown = "; ".join(unfinished[:SHOWN])
        return _Outcome(
            Status.WARNING,
            f"{head}; nothing seen, but not loaded to the end: {shown}",
            reason=Reason.ERROR,
        )
    return _Outcome(Status.PASSED, f"{head}; nothing seen")


def _log_pickle_opcodes(path: str, item: dict[str, Any]) -> None:
    opcodes = item.get("opcodes")
    if isinstance(opcodes, list):
        run_log.debug_events(
            "pickle opcode",
            (
                f"file={path!r} member={item.get('name')!r} offset={row[0]} opcode={row[1]}"
                for row in opcodes
                if isinstance(row, list)
                and len(row) == 2
                and type(row[0]) is int
                and isinstance(row[1], str)
                and re.fullmatch(r"[A-Z][A-Z0-9_]{0,31}", row[1])
            ),
            limit=256,
        )
        if item.get("opcodes_partial") is True:
            run_log.emit(f"pickle opcode file={path!r} static listing incomplete", debug=True)


def _accept_onnx_gaps(
    report: ScanReport,
    left_out: set[str],
    runtime_ops: set[str],
    external_data: Collection[str] = (),
) -> None:
    """Accept ModelAudit's known gaps on kept ONNX models, as warnings that need sign-off
    or, for external data alone, as a note.

    ModelAudit cannot finish three kinds of real ONNX model: one over its whole-file read
    limit (``size``), one the onnx checker refuses because it uses an op only onnxruntime
    defines (``schema``), and one with external data, on which it never runs that checker
    (``external``). The last two are accepted only where Lazaret's own parser found such an
    op, or external data, in that model; any other gap, or any finding, still fails.
    Lazaret's parser has read every such model in full (the headers check).

    ModelAudit skips the checker on every model with external data, so a warning there would
    say nothing about the model. Lazaret's parser has checked the ops, tensors and external
    ranges, and step 7 loads the rebuilt model in onnxruntime.
    """
    for path, gaps in report.gaps.items():
        if (
            path in left_out
            or path not in report.partial
            or not (gaps <= {"size", "schema", "external"})
        ):
            continue
        if "schema" in gaps and path not in runtime_ops:
            continue
        if "external" in gaps and path not in external_data:
            continue
        why = []
        if "size" in gaps:
            why.append("over its whole-file read limit, so no byte or string detectors")
        if "schema" in gaps:
            why.append("the onnx checker refuses ops only onnxruntime defines")
        if "external" in gaps:
            why.append("it does not run the onnx checker on a model with external data")
        del report.partial[path]
        report.scanned.add(path)
        level: Level = "info" if gaps == {"external"} else "warn"
        report.findings.append(
            Finding(report.scanner, level, path, "scan incomplete: " + "; ".join(why))
        )


MAX_TEXT_BYTES = 1024 * 1024


def _plain_text(path: Path) -> bool:
    """True for a small file that is strict UTF-8 with no control bytes but tab and
    newlines: no msgpack, pickle or other binary can pass for it."""
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_TEXT_BYTES:
            return False
        text = path.read_bytes().decode("utf-8", errors="strict")
    except (OSError, UnicodeDecodeError):
        return False
    return not any((ord(ch) < 32 and ch not in "\t\n\r") or ord(ch) == 127 for ch in text)


def _accept_text_gaps(report: ScanReport, files: list[PinnedFile], quarantine: Path) -> None:
    """Accept ModelAudit's Flax routing gap on a documentation file that Lazaret has read
    itself as plain text. It stays a note; any other gap or file still fails."""
    docs = {f.path for f in files if f.kind == "docs" and not f.left_out}
    for path, gaps in report.gaps.items():
        if gaps != {"text"} or path not in report.partial or path not in docs:
            continue
        if not _plain_text(quarantine / "files" / path):
            continue
        del report.partial[path]
        report.scanned.add(path)
        report.findings.append(
            Finding(
                report.scanner,
                "info",
                path,
                "Flax routing could not finish on this file; Lazaret read it as plain text",
            )
        )


def _accept_msgpack(
    report: ScanReport,
    files: list[PinnedFile],
    sandbox: Sandbox,
    quarantine: Path,
    activity: _Activity,
) -> None:
    """Turn ModelAudit's findings on a left-out Flax file it took for a pickle into notes.

    Only for a file whose failing findings all come from reading its first byte as a pickle
    extension, which Python itself refuses to load, and only once the worker has shown that the whole file is one msgpack map.
    The file still does not count as scanned, so coverage lists it."""
    flax = {f.path for f in files if f.left_out and f.kind == "flax"}
    paths = sorted(report.misread.keys() & flax)
    if not paths:
        return
    output = sandbox.run_task(
        {"task": "msgpack", "files": paths}, quarantine, egress=False, read_only=True
    )
    activity.add("msgpack", output.monitor, output.container_id)
    result = output.result
    checked = result.get("files") if isinstance(result, dict) and not output.error else None
    if not isinstance(checked, dict):
        return  # the findings stand
    good = {path for path in paths if checked.get(path) == ""}
    for path in sorted(good):
        reasons, misread = report.misread[path]
        report.findings = [replace(f, level="info") if f in misread else f for f in report.findings]
        report.scanned.discard(path)
        report.partial[path] = reasons
        report.findings.append(
            Finding(
                report.scanner,
                "info",
                path,
                "read as a pickle by mistake; Lazaret read it as one msgpack map to the end",
            )
        )


def _accept_weights(
    report: ScanReport,
    files: list[PinnedFile],
    sandbox: Sandbox,
    quarantine: Path,
    activity: _Activity,
) -> None:
    """Turn ModelAudit's findings on weights it took for a pickle into notes.

    Only in a left-out PyTorch file, which is never promoted, and only for an entry the
    worker has explained (see :mod:`lazaret_ml.formats.torch_storage`). Any other finding,
    in the same entry or elsewhere in the file, stands."""
    archives = [f.path for f in files if f.left_out and f.kind == "pytorch-pickle"]
    inside: dict[Finding, tuple[str, str]] = {}
    job: dict[str, dict[str, list[int]]] = {}
    for finding, starts in report.misread_weights.items():
        path = next((p for p in archives if finding.path.startswith(p + ":")), None)
        if path is None:
            continue
        member = finding.path[len(path) + 1 :]
        inside[finding] = (path, member)
        known = job.setdefault(path, {}).setdefault(member, [])
        known += sorted(starts - set(known))
    if not job:
        return
    output = sandbox.run_task(
        {"task": "torch-storages", "files": job}, quarantine, egress=False, read_only=True
    )
    activity.add("torch-storages", output.monitor, output.container_id)
    result = output.result
    checked = result.get("files") if isinstance(result, dict) and not output.error else None
    if not isinstance(checked, dict):
        return  # the findings stand
    good = {
        (path, member)
        for path, members in job.items()
        for member in members
        if isinstance(checked.get(path), dict) and checked[path].get(member) == ""
    }
    excused = {finding for finding, place in inside.items() if place in good}
    report.findings = [replace(f, level="info") if f in excused else f for f in report.findings]
    report.findings += [
        Finding(
            report.scanner,
            "info",
            f"{path}:{member}",
            "weights read as a pickle by mistake; Lazaret checked that they are only numbers",
        )
        for path, member in sorted(good)
    ]


def _scanner_outcome(report: ScanReport, quiet: set[str] | None = None) -> _Outcome:
    """The check for one scanner. Warnings on ``quiet`` files (never promoted) are notes.

    A scan can find something and also fail to finish. Both are kept: an error always
    fails the check, and the findings stay beside it as their own fact at their own
    severity, so a warning is still a detection but never becomes a blocking finding, and
    a failing finding still counts as one without hiding the error."""
    by_level: dict[str, list[Finding]] = {"fail": [], "warn": [], "info": []}
    for finding in report.findings:
        level = finding.level
        if level == "warn" and finding.path.split(":", 1)[0] in (quiet or set()):
            level = "info"
        by_level[level].append(finding)
    head = f"{report.scanner} {report.version}, {len(report.scanned)} file(s) scanned"
    found_level, found_status = next(
        (
            (lv, st)
            for lv, st in (("fail", Status.FAILED), ("warn", Status.WARNING))
            if by_level[lv]
        ),
        (None, None),
    )
    lines: list[str] = []
    summary = ""
    if found_level is not None:
        # Decided over every finding; only the lines kept are capped. What is cut is
        # summed up in a last line with a digest, so the identities still tell a
        # different set of findings apart.
        lines = list(dict.fromkeys(f"{f.path}: {f.message}" for f in by_level[found_level]))
        if len(lines) > MAX_FINDINGS:
            cut = lines[MAX_FINDINGS:]
            digest = hashlib.sha256("\n".join(cut).encode()).hexdigest()[:16]
            lines = [*lines[:MAX_FINDINGS], f"{len(cut)} more finding(s), digest {digest}"]
        noun = "failing" if found_level == "fail" else "warning"
        summary = f"{len(by_level[found_level])} {noun} finding(s): {listed(lines)}"
    if report.errors:
        errors = "scanner error: " + "; ".join(report.errors[:3])
        if found_status is Status.FAILED:
            return _Outcome(
                Status.FAILED,
                f"{head}; {summary}; also {errors}",
                items=lines,
                reason=Reason.FINDING,
                facts=[Fact(reason=Reason.SCANNER_ERROR, status=Status.FAILED)],
            )
        if found_status is Status.WARNING:
            return _Outcome(
                Status.FAILED,
                f"{errors}; also {summary}",
                items=lines,
                reason=Reason.SCANNER_ERROR,
                facts=[Fact(reason=Reason.FINDING, status=Status.WARNING)],
            )
        return _Outcome(Status.FAILED, errors, reason=Reason.SCANNER_ERROR)
    if found_status is not None:
        return _Outcome(found_status, f"{head}; {summary}", items=lines, reason=Reason.FINDING)
    info = f"; {len(by_level['info'])} note(s)" if by_level["info"] else ""
    return _Outcome(Status.PASSED, f"{head}, nothing found{info}")


def _coverage(run: RunState, files: list[PinnedFile], covered: dict[str, set[str]]) -> _Outcome:
    gaps: list[str] = []
    not_scanned: list[str] = []
    for file in files:
        if file.left_out and file.kind != TRAINING_ARGS_KIND:
            done = covered[file.path]
            read = set(LEFT_OUT_REQUIRED) <= done or (
                file.kind == "pytorch-pickle" and set(LEFT_OUT_PICKLE) <= done
            )
            if not read:
                not_scanned.append(file.path)
            continue
        missing = [name for name in REQUIRED.get(file.kind, ()) if name not in covered[file.path]]
        if missing:
            gaps.append(f"{file.path} (not read by {', '.join(missing)})")
    downloaded = {f.path for f in files}
    not_scanned += [
        f.path
        for f in run.files
        if f.left_out and f.kind != TRAINING_LOG_KIND and f.path not in downloaded
    ]
    weights = sum(
        1
        for f in files
        if f.kind in REQUIRED and f.kind not in {TRAINING_ARGS_KIND, ONNX_DATA_KIND, DATA_KIND}
    )
    if gaps:
        return _Outcome(
            Status.FAILED,
            "not fully scanned: " + listed(gaps),
            items=gaps,
            reason=Reason.COVERAGE,
        )
    detail = f"{weights} weight file(s) fully scanned"
    if not_scanned:
        return _Outcome(
            Status.WARNING,
            f"{detail}; left-out file(s) not scanned: {listed(not_scanned, ', ')}",
            items=not_scanned,
            routine=True,
            reason=Reason.INAPPLICABLE,
        )
    return _Outcome(Status.PASSED, detail)

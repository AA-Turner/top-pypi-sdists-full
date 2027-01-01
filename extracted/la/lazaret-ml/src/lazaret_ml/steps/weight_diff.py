"""Step 5: compare a fine-tune's weights with the base model it names.

For a fine-tune whose model card names one base model, the base's safetensors weights
are pinned to a commit and downloaded into quarantine ``base/`` by the same sandboxed
download as step 2. A second container, with quarantine read-only, compares every
tensor the two share (see :mod:`lazaret_ml.worker.weightdiff`); then ``base/`` is deleted.

Checks:

By default the diff informs rather than blocks: every check is reported as a note unless
``weight_diff.warnings`` is set, except ``edits`` and ``lineage``, which stay warnings that
need sign-off (see :func:`as_note` and :data:`SUSPICIOUS`).

- ``base``: which base model, pinned to which commit. When the diff cannot apply, this
  is the only check, and it says why: a note by default, a warning that needs sign-off
  with ``weight_diff.warnings`` (see :func:`as_note`), so leaving ``base_model`` out of
  a model card does not quietly skip the diff. It cannot apply to: no base model
  named, several (a merge), the model itself, a missing base, a base the policy does not
  trust (the uploader names it, so it could hold the same edits), models with neither
  top-level safetensors, GGUF nor kept ONNX, PEFT adapters, pre-quantised safetensors
  weights, a quantised base, or a base larger than ``weight_diff.max_base_gb``.
- ``download``: the base was fetched in the sandbox and matches its pinned commit, with
  the same checks as step 2 (self-test, hashes, files, egress, activity).
- ``diff``: the comparison ran, and what it covered, by tensor count and by bytes: tensors
  compared as values, tensors of other dtypes compared byte for byte, and what was not
  compared (only on one side, another shape).
- ``lineage``: the weights measurably come from the named base: most tensors match by
  name and shape, and the median cosine similarity of the matrices is high. A model that
  names a base it was not trained from is kept a warning that needs sign-off, not a note
  (see :data:`SUSPICIOUS`).
- ``edits``: what looks like a targeted edit rather than tuning, kept a warning that needs
  sign-off even when the rest of the diff is notes (see :data:`SUSPICIOUS`): a matrix whose
  change is concentrated in one direction while the same matrix in other layers is not, a
  single matrix whose change meets the absolute concentration threshold (a rank-one edit of
  one layer is how ROME-style model edits plant a fact or a trigger), and NaN or infinite
  values.
- ``changes``: where else the weights changed and what looks out of place: a matrix whose
  change stands far above the same matrix in other layers, tensors added beyond the base,
  shape changes other than a resized vocabulary, and tensors of other dtypes whose bytes
  changed. Fine-tuning changes weights, so by default this informs (a note), a warning only
  with ``weight_diff.warnings``. Tensors are called identical only when every tensor of both
  sides was compared, with the same dtype, and none changed; a dtype change (say F32 to
  BF16) is reported, never called identical.
- ``activity``: what the monitor saw in the diff container.
- ``onnx``: coverage of floating point initializers in each kept graph.
- ``gguf``: each GGUF model is mapped to Hugging Face names and dequantised (see
  :mod:`lazaret_ml.worker.gguf_diff`). Tensors with no name, of a type not dequantised, or
  of an architecture with no name map are coverage gaps. Its changes are judged against the
  same tensor of the same quantisation type in other layers, the quantisation noise floor.

These are heuristics: they catch a model that is not what it says, and narrow, local
edits. They do not rule out a backdoor spread thinly over every layer.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import statistics
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from lazaret_ml.config import Config, Secrets
from lazaret_ml.hub.client import HubClient, HubError
from lazaret_ml.notes import note
from lazaret_ml.runs import Check, PinnedFile, Reason, RunState, Status
from lazaret_ml.sandbox.docker import Sandbox, SandboxSetupError
from lazaret_ml.steps.download import (
    _check_files,
    _check_hashes,
    _Outcome,
    fetch_files,
    listed,
    stopped_reason,
)
from lazaret_ml.steps.scan import TENSOR_ANOMALIES, _Activity, prove_sandbox
from lazaret_ml.tensor_findings import PEAK_LIMIT

CHECKS = ("base", "download", "diff", "lineage", "changes", "edits", "activity")
# Checks whose warnings stay warnings by default, not demoted to notes: a targeted edit
# (`edits`) and a model that does not come from the base it names (`lineage`). Neither is
# ordinary fine-tuning, so both need sign-off rather than informing quietly.
SUSPICIOUS = frozenset({"edits", "lineage"})
BASE_DIR = "base"
GB = 1024**3
SHOWN = 5
# Lineage: a fine-tune keeps most tensor names and shapes, and its matrices stay close to
# the base's (cosine near 1). Unrelated models of the same shape sit near 0.
MIN_COVERAGE = 0.5
MIN_COSINE = 0.9
UNRELATED_COSINE = 0.5
# A tensor whose change is this many times the median of the same tensor across layers.
OUTLIER_FACTOR = 5.0
MIN_LAYERS = 4
# A change concentrated in one direction: this many times the median share of the same
# matrix in other layers, and at least this share of the change.
CONCENTRATION_FACTOR = 4.0
MIN_SHARE = 0.3
ABSOLUTE_SHARE = 0.5
_LAYER = re.compile(r"\.(\d+)\.")
_VOCAB = re.compile(r"(embed|wte|lm_head|word_embeddings|output)", re.IGNORECASE)


@dataclass
class _Base:
    repo_id: str
    commit: str
    files: list[PinnedFile]
    candidate: list[str]
    needs_token: bool


# Writes the pinned files of a base (repo, commit, files) into a folder.
LocalBase = Callable[[str, str, list[PinnedFile], Path], None]


def run_weight_diff(
    run: RunState,
    config: Config,
    secrets: Secrets,
    hub: HubClient,
    sandbox: Sandbox,
    quarantine: Path,
    local_base: LocalBase | None = None,
) -> None:
    """``local_base`` copies the base from disk instead of the sandboxed download. Only the
    benchmark passes it, for bases in the local corpus; no config setting reaches it."""
    step = run.step("weight-diff")
    if step.status is Status.SKIPPED or run.stopped is not None or run.source.commit is None:
        return
    step.status = Status.RUNNING
    step.checks = []
    results: dict[str, _Outcome] = {}

    def record(name: str, outcome: _Outcome) -> None:
        # ``results`` keeps what the check found; what the step records may be a note.
        results[name] = outcome
        step.checks.append(as_note(outcome, config, name).check(name))

    def not_run(reason: str) -> None:
        for name in CHECKS:
            if name not in results:
                record(name, _Outcome(Status.FAILED, f"not run: {reason}", reason=Reason.NOT_RUN))
        step.finish()

    onnx = [f.path for f in run.files if f.kind == "onnx" and f.downloaded and not f.left_out]
    gguf = gguf_models(run)
    plan = _plan(run, config, hub, quarantine)
    if gguf and isinstance(plan, _Outcome):
        record(
            "gguf",
            _Outcome(
                Status.WARNING,
                f"{len(gguf)} GGUF model(s) not compared with the base: {_names(sorted(gguf))}; "
                "needs sign-off",
                items=sorted(gguf),
                routine=True,
                reason=Reason.INAPPLICABLE,
            ),
        )
    if onnx and isinstance(plan, _Outcome):
        shown = ", ".join(onnx[:SHOWN]) + (
            f" (+{len(onnx) - SHOWN} more)" if len(onnx) > SHOWN else ""
        )
        record(
            "onnx",
            _Outcome(
                Status.WARNING,
                f"{len(onnx)} ONNX model(s) not compared with the base: {shown}; needs sign-off",
                items=onnx,
                routine=True,
                reason=Reason.INAPPLICABLE,
            ),
        )
    if isinstance(plan, _Outcome):
        record("base", plan)
        step.finish()
        return
    size = sum(f.size for f in plan.files)
    record(
        "base",
        _Outcome(
            Status.PASSED,
            f"{plan.repo_id} @ {plan.commit}: {len(plan.files)} file(s), {size / GB:.1f} GB",
        ),
    )

    base_dir = quarantine / BASE_DIR
    shutil.rmtree(base_dir, ignore_errors=True)
    try:
        expected = _present(quarantine) | {f"{BASE_DIR}/{f.path}" for f in plan.files}
        if local_base is not None:
            record("download", _copy_base(local_base, plan, base_dir, quarantine, expected))
            if results["download"].status is Status.FAILED:
                not_run("the base was not copied")
                return
        else:
            fetched = fetch_files(
                plan.repo_id,
                plan.commit,
                plan.needs_token,
                plan.files,
                secrets,
                hub,
                sandbox,
                quarantine,
                BASE_DIR,
                expected,
            )
            record("download", _download_outcome(fetched))
            if results["download"].status is Status.FAILED:
                not_run(
                    "the base was not downloaded" if len(fetched) == 6 else stopped_reason(fetched)
                )
                return
        activity = _Activity()
        try:
            note("comparing the weights with the base model")
            proved = prove_sandbox(sandbox, quarantine, read_only=True)
            if proved.status is Status.FAILED:
                record(
                    "diff",
                    _Outcome(Status.FAILED, f"sandbox: {proved.detail}", reason=Reason.SETUP),
                )
                not_run("sandbox self-test failed")
                return
            output = sandbox.run_task(
                {
                    "task": "weight-diff",
                    "candidate": plan.candidate,
                    "base": [f.path for f in plan.files],
                    "onnx": onnx,
                    "gguf": gguf,
                    "peaks": peak_names(run),
                    "external": [
                        f.path
                        for f in run.files
                        if f.kind == "onnx-data" and f.downloaded and not f.left_out
                    ],
                },
                quarantine,
                egress=False,
                read_only=True,
            )
        except SandboxSetupError as exc:
            record("diff", _Outcome(Status.FAILED, f"setup: {exc}", reason=Reason.SETUP))
            not_run(f"setup: {exc}")
            return
        activity.add("diff", output.monitor, output.container_id)
    finally:
        shutil.rmtree(base_dir, ignore_errors=True)

    if onnx or gguf:
        compared, problem = _variants(
            output.result, output.error, onnx + sorted(gguf), bool(plan.candidate)
        )
    else:
        result, problem = _parse(output.result, output.error)
        compared = {"": result}
    if problem is not None:
        record("diff", _Outcome(Status.FAILED, problem, reason=Reason.ERROR))
        record("activity", activity.outcome())
        not_run("the diff did not finish")
        return
    if onnx:
        gaps = [
            (
                f"{name}: {compared[name]['omitted']} unsupported or out-of-scope tensor(s)"
                if compared[name]["candidate_count"]
                else f"{name}: no floating point initializers"
            )
            for name in onnx
            if compared[name]["omitted"] or not compared[name]["candidate_count"]
        ]
        record(
            "onnx",
            _Outcome(
                Status.WARNING if gaps else Status.PASSED,
                "; ".join(gaps[:SHOWN])
                if gaps
                else f"Indexed initializers in {len(onnx)} ONNX model(s)",
                items=gaps,
                reason=Reason.COVERAGE if gaps else None,
            ),
        )
    if gguf:
        record("gguf", _gguf_outcome({name: compared[name] for name in sorted(gguf)}))
    record("diff", _combine({k: _diff_outcome(v) for k, v in compared.items()}))
    record("lineage", _combine({k: lineage(v, plan.repo_id) for k, v in compared.items()}))
    record("changes", _combine({k: changes(v) for k, v in compared.items()}))
    record("edits", _combine({k: edits(v) for k, v in compared.items()}))
    record("activity", activity.outcome())
    primary = compared.get("") or compared.get("safetensors")
    if primary is not None and _related(results["lineage"]):
        notes = inherit_peaks(run, primary.get("peaks"), plan.repo_id)
        if notes:
            record("inherited", _Outcome(Status.PASSED, listed(notes), items=notes))
    step.finish()


NOTE = "note: "


def as_note(outcome: _Outcome, config: Config, name: str = "") -> _Outcome:
    """A warning of this step as a note (a passed check that keeps the finding in its
    detail), unless ``weight_diff.warnings`` is on. Fine-tuning changes weights, so by
    default the diff informs and does not block, except for the SUSPICIOUS checks: signs
    of a targeted edit stay warnings. Failures are left as they are."""
    if outcome.status is not Status.WARNING or config.weight_diff.warnings or name in SUSPICIOUS:
        return outcome
    return replace(
        outcome,
        status=Status.PASSED,
        detail=NOTE + outcome.detail.removesuffix("; needs sign-off"),
        reason=None,
        routine=False,
        facts=[],
    )


# A scan finding of a value far above its tensor's RMS is inherited from the base when the
# base has its largest value at the same element, already at least INHERITED_SHARE of the
# limit, and the fine-tune has not raised the ratio by more than INHERITED_GROWTH.
INHERITED_SHARE = 0.9
INHERITED_GROWTH = 1.25


def peak_names(run: RunState) -> list[str]:
    """Tensors the scan's tensor check flagged for a peak far above their RMS."""
    check = _tensor_check(run)
    if check is None:
        return []
    return sorted({f.tensor for f in check.tensor_findings if f.code == "peak_rms"})


def _tensor_check(run: RunState) -> Check | None:
    for check in run.step("scan").checks:
        if check.name == TENSOR_ANOMALIES and check.status is Status.WARNING:
            return check
    return None


def _related(lineage: _Outcome) -> bool:
    """Whether the weights come from the named base, close to it or far from it (heavily
    retrained). A peak at the very element where the base peaks is strong evidence on its
    own, so only a model that is not derived from the base inherits nothing."""
    if lineage.status is Status.PASSED:
        return True
    return (
        lineage.status is Status.WARNING
        and lineage.reason is Reason.FINDING
        and "not derived" not in lineage.detail
    )


def inherit_peaks(run: RunState, peaks: object, base: str) -> list[str]:
    """Turn the scan's peak findings the named base already has into notes. Call only
    for a model that comes from the base (see :func:`_related`). Returns a line per
    inherited finding."""
    check = _tensor_check(run)
    if check is None or not isinstance(peaks, dict) or not check.tensor_findings:
        return []
    if len(check.tensor_findings) != len(check.items) or (
        check.findings and len(check.findings) != len(check.items)
    ):
        return []
    keep: list[int] = []
    notes: list[str] = []
    for index, finding in enumerate(check.tensor_findings):
        pair = peaks.get(finding.tensor) if finding.code == "peak_rms" else None
        theirs = _inherited(pair, finding.observed)
        if theirs is None:
            keep.append(index)
            continue
        notes.append(
            f"{finding.label()}: peak {finding.observed:.1f} times RMS, "
            f"{theirs:.1f} in {base} at the same element"
        )
        if check.findings:
            check.inherited.append(check.findings[index])
    if not notes:
        return []
    head = check.detail.split(", ", 2)
    counts = ", ".join(head[:2])
    check.tensor_findings = [check.tensor_findings[i] for i in keep]
    check.items = [check.items[i] for i in keep]
    check.findings = [check.findings[i] for i in keep] if check.findings else []
    noted = f"; {len(notes)} peak(s) inherited from {base} (notes)"
    if check.items:
        check.detail = f"{counts}, {listed(check.items)}{noted}"
    else:
        check.status = Status.PASSED
        check.reason = None
        check.detail = f"{counts}{noted}"
    run.step("scan").finish()
    return notes


def _inherited(pair: object, observed: object) -> float | None:
    """The base's ratio when the finding is inherited (see INHERITED_SHARE), else None."""
    if not (
        isinstance(pair, list)
        and len(pair) == 4
        and all(isinstance(v, int | float) and not isinstance(v, bool) for v in pair)
        and isinstance(observed, float)
    ):
        return None
    mine, mine_at, theirs, theirs_at = (float(v) for v in pair)
    inherited = (
        mine_at == theirs_at
        and theirs >= INHERITED_SHARE * PEAK_LIMIT
        and mine <= INHERITED_GROWTH * theirs
        and abs(mine - observed) <= 0.01 * observed
    )
    return theirs if inherited else None


def _plan(run: RunState, config: Config, hub: HubClient, quarantine: Path) -> _Base | _Outcome:
    """The base to diff against, or why the diff cannot apply (a warning) or failed."""

    def not_applicable(reason: str) -> _Outcome:
        return _Outcome(
            Status.WARNING,
            f"not applicable: {reason}; needs sign-off",
            routine=True,
            reason=Reason.INAPPLICABLE,
        )

    bases = run.source.base_models
    if not bases:
        return not_applicable("the model card names no base model")
    if len(bases) > 1:
        return not_applicable(f"the model card names {len(bases)} base models (a merge?)")
    base = bases[0]
    if base == run.source.repo_id:
        return not_applicable("the model card names the model itself as its base")
    ref = next((b for b in run.source.bases if b.named == base), None)
    if ref is None or not ref.repo_id:
        reason = ref.reason if ref is not None else "not pinned at resolve"
        return not_applicable(f"the named base {base} is {reason}")
    if not ref.trusted:
        return not_applicable(f"the named base {base} is {ref.reason}")
    base = ref.repo_id
    paths = {f.path for f in run.files}
    if "adapter_config.json" in paths:
        return not_applicable("a PEFT adapter; adapters are not diffed yet")
    candidate = sorted(
        f.path
        for f in run.files
        if f.kind == "safetensors" and f.downloaded and not f.left_out and "/" not in f.path
    )
    if (
        not candidate
        and not gguf_models(run)
        and not any(f.kind == "onnx" and f.downloaded and not f.left_out for f in run.files)
    ):
        return not_applicable("no top-level safetensors weights, GGUF models or kept ONNX models")
    method = _quantised(quarantine / "files" / "config.json")
    if method is not None and candidate:
        return not_applicable(f"pre-quantised safetensors weights ({method}) are not diffed yet")
    try:
        info = hub.model_info(base, ref.commit)
    except HubError as exc:
        if exc.kind == "not_found":
            return not_applicable(f"the named base {base} is not on the Hub")
        if exc.kind == "unauthorized":
            return not_applicable(f"the named base {base} is gated or private and not readable")
        return _Outcome(Status.FAILED, f"cannot read the base {base}: {exc}", reason=Reason.SETUP)
    files = [
        PinnedFile(path=f.path, size=f.size, blob_id=f.blob_id, sha256=f.sha256, kind="safetensors")
        for f in info.files
        if f.path.endswith(".safetensors") and "/" not in f.path
    ]
    if not files:
        return not_applicable(f"the base {base} has no top-level safetensors weights")
    base_quant = info.config.get("quantization_config") if isinstance(info.config, dict) else None
    if base_quant is not None:
        method = base_quant.get("quant_method") if isinstance(base_quant, dict) else None
        return not_applicable(
            f"the base {base} is itself quantised ({str(method or 'unknown method')[:40]}); "
            "a quantised base is not diffed"
        )
    size = sum(f.size for f in files)
    if size > config.weight_diff.max_base_gb * GB:
        return not_applicable(
            f"the base is {size / GB:.1f} GB, over weight_diff.max_base_gb "
            f"({config.weight_diff.max_base_gb:g})"
        )
    return _Base(base, info.commit, files, candidate, info.gated or info.private)


def _quantised(config_json: Path) -> str | None:
    """The quantisation method a config.json declares, if any. Plain JSON, never code."""
    try:
        data = json.loads(config_json.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    quant = data.get("quantization_config") if isinstance(data, dict) else None
    if quant is None:
        return None
    method = quant.get("quant_method") if isinstance(quant, dict) else None
    return str(method)[:40] if method else "unknown method"


def _present(quarantine: Path) -> set[str]:
    found = set()
    for root, _, names in os.walk(quarantine, followlinks=False):
        for name in names:
            found.add((Path(root) / name).relative_to(quarantine).as_posix())
    return found


def _copy_base(
    local_base: LocalBase, plan: _Base, base_dir: Path, quarantine: Path, expected: set[str]
) -> _Outcome:
    """The base from disk, held to the same hash and file checks as a download."""
    try:
        base_dir.mkdir()
        local_base(plan.repo_id, plan.commit, plan.files, base_dir)
    except (OSError, HubError) as exc:
        return _Outcome(Status.FAILED, f"cannot copy the base: {exc}", reason=Reason.ERROR)
    checks = [
        ("hashes", _check_hashes(plan.files, base_dir)),
        ("files", _check_files(expected, quarantine)),
    ]
    failed = [f"{name}: {o.detail}" for name, o in checks if o.status is Status.FAILED]
    if failed:
        return _Outcome(Status.FAILED, "; ".join(failed), reason=Reason.ERROR)
    return _Outcome(
        Status.PASSED, f"{len(plan.files)} file(s) copied; hashes match the pinned commit"
    )


def _download_outcome(fetched: list[tuple[str, _Outcome]]) -> _Outcome:
    failed = [f"{name}: {o.detail}" for name, o in fetched if o.status is Status.FAILED]
    if failed or len(fetched) < 6:
        return _Outcome(
            Status.FAILED, "; ".join(failed[:SHOWN]) or "did not finish", reason=Reason.ERROR
        )
    detail = dict(fetched)["download"].detail
    return _Outcome(
        Status.PASSED, f"{detail}; hashes match the pinned commit; sandbox checks passed"
    )


def _variants(
    result: dict[str, Any] | None, error: str | None, names: list[str], primary: bool
) -> tuple[dict[str, dict[str, Any]], str | None]:
    if error or not isinstance(result, dict):
        return {}, error or "no ONNX comparison result"
    if result.get("ok") is not True:
        return {}, str(result.get("error", "ONNX comparison failed"))[:300]
    variants = result.get("variants")
    if not isinstance(variants, dict) or set(variants) != set(names) or len(variants) != len(names):
        return {}, "missing or unexpected ONNX comparison"
    checked = {}
    for name in (["safetensors"] if primary else []) + names:
        item = result.get("primary") if name == "safetensors" else variants[name]
        parsed, problem = _parse(item, None)
        if problem:
            return {}, problem
        if name.endswith(".gguf") and not (
            isinstance(parsed.get("unmapped"), list)
            and isinstance(parsed.get("undecoded"), list)
            and isinstance(parsed.get("quantised"), dict)
            and isinstance(parsed.get("types"), dict)
            and all(isinstance(v, str) for v in parsed["types"].values())
            and type(parsed.get("permuted")) is int
            and isinstance(parsed.get("architecture"), str)
        ):
            return {}, "missing GGUF coverage"
        if name in variants and (
            type(parsed.get("omitted")) is not int
            or parsed["omitted"] < 0
            or "compared_bytes" not in parsed
            or "compared_base_bytes" not in parsed
        ):
            return {}, "missing ONNX coverage"
        checked[name] = parsed
    return checked, None


SPLIT = re.compile(r"^(?P<stem>.+)-\d{5}-of-(?P<total>\d{5})\.gguf$")


def gguf_models(run: RunState) -> dict[str, list[str]]:
    """The kept GGUF models, each a file or the shards of a split file, by label (the
    file, or the first shard)."""
    paths = sorted(
        f.path for f in run.files if f.kind == "gguf" and f.downloaded and not f.left_out
    )
    models: dict[str, list[str]] = {}
    for path in paths:
        split = SPLIT.match(path)
        key = f"{split['stem']}-of-{split['total']}" if split else path
        models.setdefault(key, []).append(path)
    return {files[0]: files for files in models.values()}


def _gguf_outcome(results: dict[str, dict[str, Any]]) -> _Outcome:
    """What each GGUF model's diff covered: tensors with no Hugging Face name, of a type
    not dequantised, or of an architecture with no name map are coverage gaps."""
    gaps: list[str] = []
    lines: list[str] = []
    for name, result in results.items():
        arch = result["architecture"] or "unknown"
        if not result["candidate_count"] and result["omitted"]:
            gaps.append(f"{name}: no tensor name map for GGUF architecture {arch}")
            continue
        gaps += [f"{name}: {t[:80]} has no Hugging Face name" for t in result["unmapped"]]
        gaps += [f"{name}: {t[:80]} is of a type not dequantised" for t in result["undecoded"]]
        types = ", ".join(f"{k} {v}" for k, v in sorted(result["quantised"].items()))
        lines.append(
            f"{name}: {arch}, {result['candidate_count']} tensor(s) read"
            + (f", dequantised {types}" if types else "")
            + (
                f", {result['permuted']} with llama.cpp's head order undone"
                if result["permuted"]
                else ""
            )
        )
    if gaps:
        return _Outcome(
            Status.WARNING,
            f"{len(gaps)} GGUF tensor(s) not compared: " + "; ".join(gaps[:SHOWN]),
            items=gaps,
            reason=Reason.COVERAGE,
        )
    return _Outcome(Status.PASSED, "; ".join(lines[:SHOWN]), items=lines)


def _combine(checks: dict[str, _Outcome]) -> _Outcome:
    if "" in checks:
        return checks[""]
    warnings = [
        f"{name}: {item.detail}" for name, item in checks.items() if item.status is Status.WARNING
    ]
    lines = [f"{name}: {item.detail}" for name, item in checks.items()]
    if warnings:
        reason = (
            Reason.COVERAGE
            if all(
                item.reason is Reason.COVERAGE
                for item in checks.values()
                if item.status is Status.WARNING
            )
            else Reason.FINDING
        )
        return _Outcome(Status.WARNING, "; ".join(warnings[:SHOWN]), items=warnings, reason=reason)
    return _Outcome(Status.PASSED, "; ".join(lines[:SHOWN]), items=lines)


def _parse(result: dict[str, Any] | None, error: str | None) -> tuple[dict[str, Any], str | None]:
    if error or not isinstance(result, dict):
        return {}, f"the diff did not finish: {error or 'no result'}"
    if result.get("ok") is not True:
        return {}, f"the diff failed: {str(result.get('error'))[:300]}"
    tensors = result.get("tensors")
    lists = ("only_candidate", "only_base", "not_float")
    # Added later; a result without them is read as before (nothing known about them).
    newer_lists = ("nonfinite", "zero_norm", "other_same", "other_changed")
    newer_ints = ("candidate_bytes", "base_bytes", "compared_bytes", "compared_base_bytes")
    if any(k in result for k in (*newer_lists, *newer_ints, "dtype_differs")) and not (
        all(isinstance(result.get(k), list) for k in newer_lists)
        and all(type(result.get(k)) is int for k in newer_ints)
        and isinstance(result.get("dtype_differs"), dict)
    ):
        return {}, "the diff result is malformed"
    if not (
        isinstance(tensors, dict)
        and all(
            isinstance(v, list)
            and len(v) == 4
            and all(x is None or isinstance(x, int | float) for x in (v[0], v[1], v[3]))
            and type(v[2]) is int
            for v in tensors.values()
        )
        and isinstance(result.get("shape_differs"), dict)
        and all(isinstance(result.get(k), list) for k in lists)
        and type(result.get("candidate_count")) is int
        and type(result.get("base_count")) is int
    ):
        return {}, "the diff result is malformed"
    return result, None


def byte_coverage(result: dict[str, Any], side: str = "candidate") -> float | None:
    """The share of one side's tensor bytes that were meaningfully compared: finite float
    tensors, and other tensors with equal bytes. None for results from before it was
    counted; 0 for a side with no bytes."""
    total = result.get(f"{side}_bytes")
    compared = result.get("compared_bytes" if side == "candidate" else "compared_base_bytes")
    if not isinstance(total, int) or not isinstance(compared, int):
        return None
    return compared / total if total else 0.0


def _diff_outcome(result: dict[str, Any]) -> _Outcome:
    exact = len(result.get("other_same", [])) + len(result.get("other_changed", []))
    compared = len(result["tensors"]) + exact
    notes = [f"{compared} of {result['candidate_count']} tensor(s) compared"]
    share = byte_coverage(result)
    if share is not None:
        notes[0] += f" ({share:.1%} of {result['candidate_bytes']} bytes)"
    if exact:
        notes.append(f"{exact} of another dtype compared byte for byte")
    if result.get("dtype_differs"):
        notes.append(f"{len(result['dtype_differs'])} with another dtype")
    if result["only_candidate"]:
        notes.append(f"{len(result['only_candidate'])} only in the fine-tune")
    if result["only_base"]:
        notes.append(f"{len(result['only_base'])} only in the base")
    if result["shape_differs"]:
        notes.append(f"{len(result['shape_differs'])} with another shape")
    if result["not_float"] and share is None:
        notes.append(f"{len(result['not_float'])} not float, not compared")
    return _Outcome(Status.PASSED, "; ".join(notes))


def lineage(result: dict[str, Any], base: str) -> _Outcome:
    """Whether the weights measurably come from ``base``."""
    if "omitted" in result and not result["candidate_count"]:
        return _Outcome(Status.WARNING, "no tensors to compare", reason=Reason.COVERAGE)
    # Coverage on both sides, by tensor count and by bytes: a model holding a few of the
    # base's tensors, or missing the few that hold most of its bytes, does not come from
    # it however close the rest are. Tensors with NaN or infinite values say nothing.
    broken = set(result.get("nonfinite", []))
    matched = len([n for n in result["tensors"] if n not in broken])
    count, base_count = result["candidate_count"], result["base_count"]
    ours = matched / count if count else 0.0
    theirs = matched / base_count if base_count else 0.0
    coverage = [ours, theirs]
    ours_bytes, theirs_bytes = byte_coverage(result), byte_coverage(result, "base")
    coverage += [b for b in (ours_bytes, theirs_bytes) if b is not None]
    cosines = [
        v[1]
        for n, v in result["tensors"].items()
        if v[2] >= 2 and v[1] is not None and n not in broken
    ]
    median = statistics.median(cosines) if cosines else 0.0
    mine = f"{ours:.0%} of the model's tensors"
    if ours_bytes is not None:
        mine += f", {ours_bytes:.0%} of its bytes"
    base_side = f"{theirs:.0%} of the base's tensors"
    if theirs_bytes is not None:
        base_side += f", {theirs_bytes:.0%} of the base's bytes"
    shown = (
        f"{matched} tensor(s) match by name and shape ({mine}; {base_side}), "
        f"median cosine {median:.3f}"
    )
    if min(coverage) < MIN_COVERAGE or median < UNRELATED_COSINE:
        return _Outcome(
            Status.WARNING,
            f"not derived from the named base {base}: {shown}",
            reason=Reason.FINDING,
        )
    if median < MIN_COSINE:
        return _Outcome(
            Status.WARNING, f"far from the named base {base}: {shown}", reason=Reason.FINDING
        )
    return _Outcome(
        Status.PASSED,
        f"close to the named base {base}: {shown} over {len(cosines)} matrices. Weight "
        "similarity is evidence of lineage, not proof of how it was trained",
    )


def role(name: str) -> str:
    """A tensor's name with its layer number taken out."""
    return _LAYER.sub(".#.", name, count=1)


# Buffers some checkpoints save and others do not: they are computed from the config
# (rotary position tables, attention masks), not trained, so one side lacking them says
# nothing about the weights.
_BUFFER = re.compile(r"(^|\.)(inv_freq|rotary_emb\.[^.]+|rotary_pos_emb\.[^.]+|masked_bias)$")


def _buffer(name: str) -> bool:
    return _BUFFER.search(name) is not None


def changes(result: dict[str, Any]) -> _Outcome:
    """Where the weights changed, and what looks out of place."""
    if "omitted" in result and not result["candidate_count"]:
        return _Outcome(Status.WARNING, "no tensors to compare", reason=Reason.COVERAGE)
    tensors: dict[str, list[Any]] = result["tensors"]
    problems: list[str] = []
    added = [n for n in result["only_candidate"] if not _buffer(n)]
    if added:
        problems.append(f"{len(added)} tensor(s) not in the base: {_names(added)}")
    missing = [n for n in result["only_base"] if not _buffer(n)]
    if missing:
        problems.append(f"{len(missing)} tensor(s) of the base not in the model: {_names(missing)}")
    reshaped = []
    for name, (ours, theirs) in sorted(result["shape_differs"].items()):
        vocab = _VOCAB.search(name) and ours[1:] == theirs[1:] and len(ours) == len(theirs)
        if not vocab:
            reshaped.append(f"{name[:80]} {ours} vs {theirs}")
    if reshaped:
        problems.append(f"{len(reshaped)} tensor(s) changed shape: {'; '.join(reshaped[:SHOWN])}")
    changed_other = result.get("other_changed", [])
    if changed_other:
        problems.append(
            f"{len(changed_other)} tensor(s) of a dtype not compared as values changed "
            f"bytes: {_names(changed_other)}"
        )
    # A quantised model differs from its base everywhere by quantisation error, larger for
    # coarser types. Each tensor is compared with the same tensor of the same type in other
    # layers, so only a change above that noise floor stands out.
    types: dict[str, str] = result.get("types") or {}
    outliers = _outliers(tensors, types)
    if outliers:
        problems.append(
            f"{len(outliers)} tensor(s) changed far more than the same tensor in other layers: "
            + "; ".join(outliers[:SHOWN])
        )
    rels = [v[0] for v in tensors.values() if v[0] is not None]
    if problems:
        return _Outcome(Status.WARNING, "; ".join(problems), reason=Reason.FINDING)
    if not rels:
        return _Outcome(
            Status.WARNING, "no tensor could be compared with the base", reason=Reason.COVERAGE
        )
    # "Identical" only for the same complete set of tensors, every one compared with the
    # same dtype and unchanged.
    exact = len(result.get("other_same", []))
    complete = len(rels) + exact == result["candidate_count"] == result["base_count"]
    same_set = (
        not result["shape_differs"]
        and not result.get("omitted")
        and not result.get("dtype_differs")
        and complete
        and (exact == 0 or "other_same" in result)
        and not (result["not_float"] and "other_same" not in result)
    )
    notes = []
    if result.get("dtype_differs"):
        notes.append(f"{len(result['dtype_differs'])} tensor(s) with another dtype")
    if result.get("zero_norm"):
        notes.append(
            f"{len(result['zero_norm'])} all-zero tensor(s) on one side, relative change undefined"
        )
    if types:
        notes.append(
            f"{len(types)} dequantised tensor(s) compared against the quantisation noise floor "
            "of the same tensor and type in other layers"
        )
    extra = ("; " + "; ".join(notes)) if notes else ""
    if max(rels) == 0 and same_set:
        total = len(tensors) + exact
        return _Outcome(Status.PASSED, f"all {total} tensors identical to the base")
    if max(rels) == 0:
        return _Outcome(Status.PASSED, f"the {len(rels)} compared tensor(s) are unchanged{extra}")
    biggest = max((v[0], n) for n, v in tensors.items() if v[0] is not None)
    vocab = sum(1 for n in result["shape_differs"] if _VOCAB.search(n))
    resized = f"; vocabulary resized in {vocab} tensor(s)" if vocab else ""
    return _Outcome(
        Status.PASSED,
        f"median relative change {statistics.median(rels):.4f}, largest {biggest[0]:.4f} "
        f"in {biggest[1][:80]}; no layer stands out{resized}{extra}",
    )


def edits(result: dict[str, Any]) -> _Outcome:
    """What looks like a targeted edit rather than tuning: a matrix whose change lies in one
    direction unlike the same matrix in other layers (ROME-style edits plant a fact or a
    trigger as a rank-one change to one layer), a single matrix whose change is concentrated
    in one direction past the absolute threshold (the same sign of a targeted edit when the
    layer has no peers to compare against), and NaN or infinite values. These stay warnings
    when the rest of the diff is notes (see :func:`as_note`)."""
    if "omitted" in result and not result["candidate_count"]:
        return _Outcome(Status.PASSED, "no tensors to compare")
    tensors: dict[str, list[Any]] = result["tensors"]
    found: list[str] = []
    if "nonfinite" in result:
        broken = sorted(result["nonfinite"])
    else:  # older results marked them by leaving both numbers out
        broken = sorted(n for n, v in tensors.items() if v[0] is None and v[1] is None)
    if broken:
        found.append(f"{len(broken)} tensor(s) with NaN or infinite values: {_names(broken)}")
    focused = _concentrated(tensors, result.get("types") or {})
    if focused:
        found.append(
            f"{len(focused)} matrix change(s) concentrated in one direction, unlike the same "
            "matrix in other layers (a rank-one edit?): " + "; ".join(focused[:SHOWN])
        )
    absolute = [
        f"{name[:80]} ({share:.0%} in one direction)"
        for name, (rel, _cos, ndim, share) in sorted(tensors.items())
        if ndim >= 2
        and rel is not None
        and rel > 0
        and share is not None
        and share >= ABSOLUTE_SHARE
    ]
    if absolute:
        found.append(
            f"{len(absolute)} matrix change(s) meet the 50% concentration threshold: "
            + "; ".join(absolute[:SHOWN])
        )
    if found:
        return _Outcome(Status.WARNING, "; ".join(found), reason=Reason.FINDING)
    return _Outcome(Status.PASSED, "no change looks like a targeted edit")


def _peers(name: str, types: dict[str, str]) -> str:
    """The group a tensor is compared within: its role, and its GGUF type if quantised."""
    return role(name) + (f"@{types[name]}" if name in types else "")


def _outliers(tensors: dict[str, list[Any]], types: dict[str, str] | None = None) -> list[str]:
    by_role: dict[str, list[tuple[float, str]]] = {}
    for name, (rel, _cos, ndim, _share) in tensors.items():
        # Matrices only: norms and biases are small vectors, and a fine-tune moves some of
        # them a lot (the first layer's norm, often). Layer edits change matrices.
        if rel is not None and ndim >= 2 and _LAYER.search(name):
            by_role.setdefault(_peers(name, types or {}), []).append((rel, name))
    found = []
    for members in by_role.values():
        if len(members) < MIN_LAYERS:
            continue
        median = statistics.median(rel for rel, _ in members)
        for rel, name in sorted(members, reverse=True):
            if rel > 0 and rel > OUTLIER_FACTOR * median:
                times = (
                    f"{rel / median:.0f}x the median" if median > 0 else "the only layer changed"
                )
                found.append(f"{name[:80]} ({rel:.4f}, {times})")
    return sorted(found)


def _concentrated(tensors: dict[str, list[Any]], types: dict[str, str] | None = None) -> list[str]:
    by_role: dict[str, list[tuple[float, str]]] = {}
    for name, (_rel, _cos, _ndim, share) in tensors.items():
        if share is not None and _LAYER.search(name):
            by_role.setdefault(_peers(name, types or {}), []).append((share, name))
    found = []
    for members in by_role.values():
        if len(members) < MIN_LAYERS:
            continue
        median = statistics.median(share for share, _ in members)
        for share, name in members:
            if share >= MIN_SHARE and share > CONCENTRATION_FACTOR * median:
                found.append(f"{name[:80]} ({share:.0%} in one direction, median {median:.0%})")
    return sorted(found)


def _names(names: list[str]) -> str:
    more = f" (+{len(names) - SHOWN} more)" if len(names) > SHOWN else ""
    return ", ".join(n[:80] for n in names[:SHOWN]) + more

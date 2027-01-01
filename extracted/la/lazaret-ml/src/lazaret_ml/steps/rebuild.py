"""Step 7: rebuild the weights in canonical form, with tensor hashes checked before and after.

Every kept weight file is written again by Lazaret, under quarantine ``rebuilt/``:

- PyTorch pickle checkpoints become safetensors, written fresh from the parsed tensors.
  ``pytorch_model.bin`` becomes ``model.safetensors`` (shards keep their numbering), and a
  ``pytorch_model.bin.index.json`` is replaced by a ``model.safetensors.index.json``.
  Where a folder already has safetensors weights, its pickle files are dropped instead:
  the safetensors copy is the one promoted.
- Safetensors files are written again, sorted and packed.
- GGUF files are written in canonical form (see :mod:`lazaret_ml.formats.gguf_file`).
- ONNX models are written again with doc strings dropped. A model that keeps its data
  outside the file gets one new external data file, ``<model>.onnx_data`` next to it,
  with every tensor packed in order and nothing else. The original data files are
  dropped (see :mod:`lazaret_ml.formats.onnx_file`).

Three containers, so the one that writes the rebuilt files never vouches for them. The
first, with quarantine read-only, hashes the source tensors as they should be written.
The second rebuilds, with every folder of quarantine read-only except ``rebuilt/``, so it
cannot change the sources. The third, read-only again, parses the rebuilt files strictly
and hashes them. The first and third must agree, and the rebuild must report the same
hashes as the first. Checks:

- ``sandbox``: the self-test of the sandbox.
- ``rebuild``: every weight file was rebuilt, and ``rebuilt/`` holds nothing else.
- ``tensors``: every tensor has the same name, dtype, shape and hash before (hashed on its
  own) and after, and the rebuild reported those hashes too. A GGUF tensor is hashed in
  canonical form on both sides, so for GGUF this means the same values, not the same
  bytes: what canonical form clears is reported by ``canonical``.
- ``canonical``: the rebuilt files are canonical. Hidden bytes found in the source (data
  under a zero scale, in padding, or after the last tensor) are a warning: they are
  cleared, but someone put them there. So is unknown metadata, unless it is only short,
  readable notes in a safetensors file. Those, and training state left out of a PyTorch
  checkpoint, are listed as a note.
- ``load``: every rebuilt ONNX model loads in onnxruntime, in a third container with
  quarantine read-only. Each is also run once with inputs of zeros; a run that fails is a
  warning that needs sign-off. Passed when there are no ONNX models.
- ``activity``: what the monitor saw in every container.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

from lazaret_ml.notes import note
from lazaret_ml.runs import Reason, RebuiltFile, RunState, Status
from lazaret_ml.sandbox.docker import Sandbox, SandboxSetupError
from lazaret_ml.steps.download import _Outcome
from lazaret_ml.steps.scan import _Activity, prove_sandbox
from lazaret_ml.trust import provenance

CHECKS = ("sandbox", "rebuild", "tensors", "canonical", "load", "activity")
# Kept in step with lazaret_ml.worker.rebuild, which runs in the worker and needs numpy.
KINDS = ("safetensors", "gguf", "pytorch-pickle", "onnx")
# Kept files the rebuild writes again as part of another file: never promoted as they are.
REPLACED_KINDS = ("onnx-data",)
ONNX_DATA = "external data, written again by the rebuild of the model that reads it"
REBUILT_DIR = "rebuilt"
SHOWN = 5
SHA256 = re.compile(r"[0-9a-f]{64}")
PICKLE_INDEX = "pytorch_model.bin.index.json"
SAFETENSORS_INDEX = "model.safetensors.index.json"
NEXT_TO_SAFETENSORS = "pickle file in a folder with safetensors weights; only those are promoted"
_SHARD = re.compile(r"pytorch_model-(\d+-of-\d+)\.bin")
CHUNK = 1024 * 1024


@dataclass
class Plan:
    jobs: list[dict[str, Any]] = field(default_factory=list)
    dropped: dict[str, str] = field(default_factory=dict)
    indexes: dict[str, str] = field(default_factory=dict)  # new index -> folder
    problems: list[str] = field(default_factory=list)


def target_name(path: str, kind: str) -> str:
    """Where a rebuilt file goes, relative to ``rebuilt/``."""
    if kind != "pytorch-pickle":
        return path
    pure = PurePosixPath(path)
    shard = _SHARD.fullmatch(pure.name)
    if pure.name == "pytorch_model.bin":
        name = "model.safetensors"
    elif shard:
        name = f"model-{shard.group(1)}.safetensors"
    else:
        name = f"{pure.stem}.safetensors"
    return str(pure.with_name(name))


def _folder(path: str) -> str:
    return PurePosixPath(path).parent.as_posix()


def make_plan(run: RunState) -> Plan:
    plan = Plan()
    kept = [f for f in run.files if f.downloaded and not f.left_out]
    weights = [f for f in kept if f.kind in KINDS]
    onnx_data = sorted(f.path for f in kept if f.kind in REPLACED_KINDS)
    with_safetensors = {_folder(f.path) for f in weights if f.kind == "safetensors"}
    converted: set[str] = set()
    targets: dict[str, str] = {}
    for file in sorted(weights, key=lambda f: f.path):
        if file.kind == "pytorch-pickle" and _folder(file.path) in with_safetensors:
            plan.dropped[file.path] = NEXT_TO_SAFETENSORS
            continue
        target = target_name(file.path, file.kind)
        if target in targets:
            plan.problems.append(f"{file.path} and {targets[target]} would both become {target}")
            continue
        targets[target] = file.path
        if file.kind == "pytorch-pickle":
            converted.add(_folder(file.path))
        job: dict[str, Any] = {"kind": file.kind, "source": file.path, "target": target}
        if file.kind == "onnx":
            data = f"{target}_data"
            if data in targets:
                plan.problems.append(f"{file.path} and {targets[data]} would both write {data}")
                continue
            targets[data] = file.path
            job["data"] = data
            job["external"] = onnx_data
        plan.jobs.append(job)
    for file in kept:
        if file.kind in REPLACED_KINDS:
            plan.dropped[file.path] = ONNX_DATA
    for file in kept:
        if PurePosixPath(file.path).name != PICKLE_INDEX:
            continue
        folder = _folder(file.path)
        if folder in converted:
            index = str(PurePosixPath(folder) / SAFETENSORS_INDEX)
            if index in {f.path for f in kept}:
                plan.problems.append(f"{index} already exists")
                continue
            plan.indexes[index] = folder
            plan.dropped[file.path] = f"replaced by {index}"
        else:
            plan.dropped[file.path] = NEXT_TO_SAFETENSORS
    return plan


def run_rebuild(
    run: RunState, sandbox: Sandbox, quarantine: Path, sandbox_provider: str = ""
) -> None:
    step = run.step("rebuild")
    if step.status is Status.SKIPPED or run.stopped is not None:
        return
    step.status = Status.RUNNING
    step.checks = []
    run.rebuilt = []
    run.dropped = {}
    results: dict[str, _Outcome] = {}

    def record(name: str, outcome: _Outcome) -> None:
        results[name] = outcome
        step.checks.append(outcome.check(name))

    def finish_all(status: Status, detail: str) -> None:
        for name in CHECKS:
            if name not in results:
                record(name, _Outcome(status, detail))
        step.finish()

    scan = run.step("scan").status
    if scan not in {Status.PASSED, Status.WARNING}:
        finish_all(Status.FAILED, f"not run: scan step is {scan.value}")
        return
    plan = make_plan(run)
    if plan.problems:
        record("rebuild", _Outcome(Status.FAILED, _listed(plan.problems), reason=Reason.POLICY))
        finish_all(Status.FAILED, "not run: the rebuild could not be planned")
        return
    if not plan.jobs:
        finish_all(Status.FAILED, "no weight files to rebuild")
        return

    out = quarantine / REBUILT_DIR
    shutil.rmtree(out, ignore_errors=True)
    activity = _Activity()
    try:
        outcome = prove_sandbox(sandbox, quarantine, read_only=True, writable=REBUILT_DIR)
        record("sandbox", outcome)
        if outcome.status is Status.FAILED:
            finish_all(Status.FAILED, "not run: sandbox self-test failed")
            return
        note("hashing the original tensors")
        hashed = sandbox.run_task(
            {"task": "hash-sources", "jobs": plan.jobs}, quarantine, egress=False, read_only=True
        )
        activity.add("hash", hashed.monitor, hashed.container_id)
        sources, problem = _parse(hashed.result, hashed.error, plan.jobs, "hash-sources")
        if problem is None:
            failed = [f"{r['source']}: {r['error']}" for r in sources.values() if not r["ok"]]
            problem = _listed(failed) if failed else None
        if problem is not None:
            record("rebuild", _Outcome(Status.FAILED, problem, reason=Reason.ERROR))
            record("activity", activity.outcome())
            finish_all(Status.FAILED, "not run: the source tensors could not be hashed")
            return
        note("rewriting the weight files")
        built = sandbox.run_task(
            {"task": "rebuild", "jobs": plan.jobs},
            quarantine,
            egress=False,
            read_only=True,
            writable=REBUILT_DIR,
        )
        activity.add("rebuild", built.monitor, built.container_id)
        before, problem = _parse(built.result, built.error, plan.jobs, "rebuild")
        if problem is not None:
            record("rebuild", _Outcome(Status.FAILED, problem, reason=Reason.ERROR))
            record("activity", activity.outcome())
            finish_all(Status.FAILED, "not run: the rebuild did not finish")
            return
        note("comparing the rebuilt tensors with the originals")
        checked = sandbox.run_task(
            {"task": "verify-rebuilt", "jobs": plan.jobs}, quarantine, egress=False, read_only=True
        )
        activity.add("verify", checked.monitor, checked.container_id)
    except SandboxSetupError as exc:
        if "sandbox" not in results:
            record("sandbox", _Outcome(Status.FAILED, f"setup: {exc}", reason=Reason.SETUP))
        finish_all(Status.FAILED, f"not run: setup: {exc}")
        return

    after, problem = _parse(checked.result, checked.error, plan.jobs, "verify")
    written = {job["target"] for job in plan.jobs} | {
        job["data"] for job in plan.jobs if before.get(job["target"], {}).get("data_written")
    }
    extra = _unexpected(out, written)
    errors = [f"{r['source']}: {r['error']}" for r in before.values() if not r["ok"]]
    if extra:
        errors.append(f"rebuilt/ holds files nobody planned: {', '.join(extra[:SHOWN])}")
    if problem is not None:
        errors.append(problem)
    if errors:
        record("rebuild", _Outcome(Status.FAILED, _listed(errors), reason=Reason.ERROR))
        record("activity", activity.outcome())
        finish_all(Status.FAILED, "not run: the rebuild failed")
        return
    load = _load(plan, sandbox, quarantine, activity)
    record("rebuild", _rebuild_outcome(plan))
    record("tensors", _tensors_outcome(sources, after, before))
    record("canonical", _canonical_outcome(before, after))
    record("load", load)
    record("activity", activity.outcome())
    if results["tensors"].status is not Status.FAILED:
        _record_files(run, plan, before, out)
    run.dropped = dict(plan.dropped)
    pinned = {f.path: f.sha256 or f"git:{f.blob_id}" for f in run.files}
    inputs = {job["source"]: pinned.get(job["source"], "") for job in plan.jobs}
    provenance.record_sandbox_execution(run, "rebuild", sandbox_provider, {}, inputs)
    step.finish()


def _load(plan: Plan, sandbox: Sandbox, quarantine: Path, activity: _Activity) -> _Outcome:
    """Load every rebuilt ONNX model in onnxruntime, in the sandbox, read-only."""
    targets = [job["target"] for job in plan.jobs if job["kind"] == "onnx"]
    if not targets:
        return _Outcome(Status.PASSED, "no ONNX models")
    # Each rebuilt model is run next to the original it came from, on the same inputs.
    sources = {job["target"]: job["source"] for job in plan.jobs if job["kind"] == "onnx"}
    try:
        output = sandbox.run_task(
            {"task": "onnx-load", "files": targets, "sources": sources},
            quarantine,
            egress=False,
            read_only=True,
        )
    except SandboxSetupError as exc:
        return _Outcome(Status.FAILED, f"setup: {exc}", reason=Reason.SETUP)
    activity.add("load", output.monitor, output.container_id)
    return _load_outcome(output.result, output.error, targets)


def _load_outcome(result: dict[str, Any] | None, error: str | None, targets: list[str]) -> _Outcome:
    if error or not isinstance(result, dict):
        return _Outcome(
            Status.FAILED, f"load test did not finish: {error or 'no result'}", reason=Reason.ERROR
        )
    files = result.get("files")
    if result.get("error") or not isinstance(files, list):
        return _Outcome(
            Status.FAILED,
            f"load test did not finish: {result.get('error')}"[:400],
            reason=Reason.ERROR,
        )
    if [f.get("path") if isinstance(f, dict) else None for f in files] != targets:
        return _Outcome(Status.FAILED, "load test result is malformed", reason=Reason.ERROR)
    runtime = f"onnxruntime {str(result.get('version', '?'))[:20]}"
    failed = [
        f"{f['path']}: {f.get('error') or 'not loaded'}"
        for f in files
        if f.get("loaded") is not True
    ]
    if failed or result.get("ok") is not True:
        return _Outcome(
            Status.FAILED,
            f"{len(failed)} model(s) did not load in {runtime}: " + _listed(failed),
            reason=Reason.FINDING,
        )
    differ = [
        f"{f['path']}: {f.get('difference') or 'differs'}"
        for f in files
        if f.get("matches") is False
    ]
    if differ:
        return _Outcome(
            Status.FAILED,
            "the rebuilt model computes something else than the original: " + _listed(differ),
            reason=Reason.FINDING,
        )
    crashed = [
        f"{f['path']}: {f.get('run_error') or 'not run'}"
        for f in files
        if f.get("ran") is not True and not f.get("unsupported")
    ]
    if crashed:
        # A model that loads but fails on well-formed inputs is a finding, not routine.
        return _Outcome(
            Status.WARNING,
            f"{len(files)} model(s) loaded in {runtime}, but a run with inputs of zeros failed: "
            f"{_listed(crashed)}; needs sign-off",
            items=crashed,
            reason=Reason.FINDING,
        )
    unsupported = [
        f"{f['path']}: {f.get('run_error') or 'inputs not made up'}"
        for f in files
        if f.get("unsupported")
    ]
    if unsupported:
        return _Outcome(
            Status.WARNING,
            f"{len(files)} model(s) loaded in {runtime}; not run, as their inputs cannot be "
            f"made up: {_listed(unsupported)}; needs sign-off",
            items=unsupported,
            routine=True,
            reason=Reason.INAPPLICABLE,
        )
    compared = sum(1 for f in files if f.get("matches") is True)
    same = f"; outputs equal to the original's for {compared}" if compared else ""
    return _Outcome(Status.PASSED, f"{len(files)} model(s) loaded and ran once in {runtime}{same}")


def _parse(
    result: dict[str, Any] | None, error: str | None, jobs: list[dict[str, Any]], what: str
) -> tuple[dict[str, dict[str, Any]], str | None]:
    """Results by target, checked for shape. Returns a problem if malformed."""
    if error or not isinstance(result, dict):
        return {}, f"{what} did not finish: {error or 'no result'}"
    files = result.get("files")
    if not isinstance(files, list) or len(files) != len(jobs):
        return {}, f"{what} result is malformed"
    by_target: dict[str, dict[str, Any]] = {}
    for item, job in zip(files, jobs, strict=True):
        if not (
            isinstance(item, dict)
            and item.get("target") == job["target"]
            and isinstance(item.get("ok"), bool)
        ):
            return {}, f"{what} result is malformed"
        if item["ok"] and not _valid_hashes(item.get("tensors")):
            return {}, f"{what} result for {job['target']} has malformed tensor hashes"
        item.setdefault("source", job["source"])
        item.setdefault("error", "")
        by_target[job["target"]] = item
    return by_target, None


def _valid_hashes(table: object) -> bool:
    if not isinstance(table, dict):
        return False
    for name, entry in table.items():
        if not (isinstance(name, str) and isinstance(entry, list) and len(entry) == 3):
            return False
        dtype, shape, digest = entry
        if not (
            isinstance(dtype, str)
            and isinstance(shape, list)
            and all(type(d) is int and d >= 0 for d in shape)
            and isinstance(digest, str)
            and SHA256.fullmatch(digest)
        ):
            return False
    return True


def _unexpected(out: Path, targets: set[str]) -> list[str]:
    if not out.is_dir():
        return []
    found = {p.relative_to(out).as_posix() for p in out.rglob("*") if not p.is_dir()}
    return sorted(found - targets)


def _rebuild_outcome(plan: Plan) -> _Outcome:
    counts: dict[str, int] = {}
    for job in plan.jobs:
        counts[job["kind"]] = counts.get(job["kind"], 0) + 1
    labels = {
        "pytorch-pickle": "pickle to safetensors",
        "safetensors": "safetensors",
        "gguf": "GGUF",
        "onnx": "ONNX",
    }
    detail = ", ".join(f"{n} {labels[k]}" for k, n in sorted(counts.items()))
    notes = [f"{len(plan.jobs)} file(s) rebuilt: {detail}"]
    if plan.indexes:
        notes.append(f"wrote {', '.join(sorted(plan.indexes))}")
    if plan.dropped:
        notes.append(f"dropped {len(plan.dropped)}: {', '.join(sorted(plan.dropped)[:SHOWN])}")
    return _Outcome(Status.PASSED, "; ".join(notes))


def _tensors_outcome(
    before: dict[str, dict[str, Any]],
    after: dict[str, dict[str, Any]],
    reported: dict[str, dict[str, Any]],
) -> _Outcome:
    """``before`` are the source hashes from their own container, ``after`` the rebuilt
    files' hashes, ``reported`` what the rebuilding container said it wrote."""
    problems: list[str] = []
    total = 0
    for target, said in reported.items():
        if said.get("tensors") != before[target]["tensors"]:
            problems.append(f"{target}: the rebuild reported other tensor hashes than the sources")
    for target, first in before.items():
        second = after[target]
        if not second["ok"] and "tensors" not in second:
            problems.append(f"{target}: cannot be read back: {second['error']}")
            continue
        old, new = first["tensors"], second["tensors"]
        total += len(old)
        missing = sorted(set(old) - set(new))
        added = sorted(set(new) - set(old))
        changed = sorted(n for n in set(old) & set(new) if old[n] != new[n])
        if missing:
            problems.append(f"{target}: lost {len(missing)} tensor(s), e.g. {missing[0][:100]}")
        if added:
            problems.append(f"{target}: gained {len(added)} tensor(s), e.g. {added[0][:100]}")
        if changed:
            problems.append(f"{target}: {len(changed)} tensor(s) changed, e.g. {changed[0][:100]}")
        if target.lower().endswith(".onnx"):
            # The graph itself: nodes, attributes, inputs, outputs, opsets, tensor names,
            # types and shapes, from the source's own container and from the read-back.
            graphs = {first.get("structure"), second.get("structure")}
            graphs.add(reported.get(target, {}).get("structure"))
            if None in graphs or len(graphs) != 1:
                problems.append(
                    f"{target}: the graph differs from the source's, or was not compared"
                )
    if problems:
        return _Outcome(Status.FAILED, _listed(problems), reason=Reason.FINDING)
    digest = _digest(t for r in before.values() for t in r["tensors"].items())
    gguf = sum(1 for target in before if target.lower().endswith(".gguf"))
    # A GGUF tensor is hashed in canonical form on both sides: bytes the format never
    # reads (quants under a zero scale, NaN payloads) are cleared first, so "the same
    # hash" there means the same values, not the same bytes as the source.
    canonical = (
        f"; the {gguf} GGUF file(s) compared in canonical form (hidden bytes cleared, see "
        "canonical), not byte for byte"
        if gguf
        else ""
    )
    return _Outcome(
        Status.PASSED,
        f"{total} tensor(s) in {len(before)} file(s) unchanged (digest {digest[:12]}){canonical}",
    )


def _canonical_outcome(
    before: dict[str, dict[str, Any]], after: dict[str, dict[str, Any]]
) -> _Outcome:
    fails = [
        f"{target}: {'; '.join(map(str, r.get('problems') or [r.get('error')]))}"
        for target, r in after.items()
        if not r["ok"]
    ]
    if fails:
        return _Outcome(Status.FAILED, _listed(fails), reason=Reason.FINDING)
    warns, notes = [], []
    for target, result in before.items():
        cleanup = result.get("cleanup")
        if not isinstance(cleanup, dict):
            continue
        hidden = []
        if cleanup.get("hidden_blocks"):
            hidden.append(f"{cleanup['hidden_blocks']} block(s) held data under a zero scale")
        if cleanup.get("nan_payloads"):
            hidden.append(f"{cleanup['nan_payloads']} NaN value(s) carried a payload")
        if cleanup.get("hidden_padding"):
            hidden.append(f"{cleanup['hidden_padding']} non-zero byte(s) in padding")
        if cleanup.get("trailing_nonzero"):
            hidden.append(f"{cleanup['trailing']} byte(s) after the last tensor")
        if cleanup.get("hidden_bytes"):
            hidden.append(f"{cleanup['hidden_bytes']} external data byte(s) no tensor used")
        if cleanup.get("doc_strings"):
            notes.append(f"{target}: {cleanup['doc_strings']} doc string(s) dropped")
        dropped = cleanup.get("dropped_metadata")
        if isinstance(dropped, dict) and dropped.get("count"):
            warns.append(
                f"{target}: {dropped['count']} unknown metadata key(s) dropped: {_keys(dropped)}"
            )
        short = cleanup.get("dropped_notes")
        if isinstance(short, dict) and short.get("count"):
            notes.append(f"{target}: {short['count']} metadata note(s) dropped: {_keys(short)}")
        training = cleanup.get("training_state")
        if isinstance(training, dict) and training.get("count"):
            line = f"{target}: training state left out: {_keys(training)}"
            if training.get("tensors"):
                line += f", with {training['tensors']} tensor(s)"
            if training.get("long_text") is not False:
                warns.append(f"{line}; it held a lot of text")
            else:
                notes.append(line)
        if hidden:
            warns.append(f"{target}: {', '.join(hidden)}, cleared")
        if cleanup.get("stale_subblocks"):
            notes.append(
                f"{target}: {cleanup['stale_subblocks']} block(s) had leftover quants under a "
                "zero sub-scale, cleared"
            )
        if cleanup.get("negative_zero"):
            notes.append(f"{target}: {cleanup['negative_zero']} negative-zero scale(s) set to +0")
        if cleanup.get("trailing") and not cleanup.get("trailing_nonzero"):
            notes.append(
                f"{target}: {cleanup['trailing']} zero byte(s) after the last tensor dropped"
            )
    if warns:
        return _Outcome(
            Status.WARNING, _listed(warns + notes), items=warns + notes, reason=Reason.FINDING
        )
    head = f"{len(after)} rebuilt file(s) are canonical"
    return _Outcome(Status.PASSED, _listed([head, *notes]))


def _keys(dropped: dict[str, Any]) -> str:
    shown = [str(k) for k in dropped.get("keys", [])]
    more = dropped["count"] - len(shown)
    return ", ".join(shown) + (f" (+{more} more)" if more > 0 else "")


def _digest(items: Iterable[tuple[str, list[Any]]]) -> str:
    digest = hashlib.sha256()
    for name, (dtype, shape, value) in sorted(items):
        digest.update(f"{name}\0{dtype}\0{','.join(map(str, shape))}\0{value}\n".encode())
    return digest.hexdigest()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def _record_files(run: RunState, plan: Plan, before: dict[str, dict[str, Any]], out: Path) -> None:
    for job in plan.jobs:
        path = out / job["target"]
        hashes = before[job["target"]]["tensors"]
        inputs = [job["source"], *job.get("external", [])]
        run.rebuilt.append(
            RebuiltFile(
                path=job["target"],
                source=job["source"],
                inputs=inputs,
                format=job["kind"] if job["kind"] in {"gguf", "onnx"} else "safetensors",
                size=path.stat().st_size,
                sha256=_sha256(path),
                tensors=len(hashes),
                tensor_digest=_digest(hashes.items()),
            )
        )
        if before[job["target"]].get("data_written"):
            data = out / job["data"]
            run.rebuilt.append(
                RebuiltFile(
                    path=job["data"],
                    source="",
                    inputs=inputs,
                    format="onnx-data",
                    size=data.stat().st_size,
                    sha256=_sha256(data),
                )
            )
    for index, folder in sorted(plan.indexes.items()):
        weight_map, total = {}, 0
        for job in plan.jobs:
            if job["kind"] != "pytorch-pickle" or _folder(job["target"]) != folder:
                continue
            for name, (dtype, shape, _) in before[job["target"]]["tensors"].items():
                weight_map[name] = PurePosixPath(job["target"]).name
                total += _nbytes(dtype, shape)
        data = {"metadata": {"total_size": total}, "weight_map": dict(sorted(weight_map.items()))}
        path = out / index
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        run.rebuilt.append(
            RebuiltFile(
                path=index, source="", format="json", size=path.stat().st_size, sha256=_sha256(path)
            )
        )


_ITEM_BYTES = {"F64": 8, "I64": 8, "F32": 4, "I32": 4, "F16": 2, "BF16": 2, "I16": 2}  # else 1


def _nbytes(dtype: str, shape: list[int]) -> int:
    count = 1
    for dim in shape:
        count *= dim
    return count * _ITEM_BYTES.get(dtype, 1)


def _listed(lines: list[str]) -> str:
    more = f" (+{len(lines) - SHOWN} more)" if len(lines) > SHOWN else ""
    return "; ".join(lines[:SHOWN]) + more

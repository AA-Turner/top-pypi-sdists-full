"""SLSA v1 provenance for a promoted model, as an in-toto v1 Statement.

The statement says which files Lazaret produced (the subjects, with their SHA-256),
from what (the Hub repo at the pinned commit, every source file with its hash, pinned
adapter bases, the GPU test's serving image), how (the run mode, the checks and their
results, the approvals), and by which Lazaret version. It is written into the model
folder next to the CycloneDX manifest, so the model signature covers it: it is not a
separate DSSE envelope, and needs no second key. Never any secret.

Every claim about how the model was checked comes from what each step recorded when it
ran (``run.executions``): the sandbox it ran in, its images and tools, the policy it ran
under, the reviewer that answered. Nothing is read back from the config at promotion,
which may have changed since; a setting alone is never reported as something done. Two
Lazaret versions are named: the one that took the run in, and the one promoting it.
Evidence recorded under another scan policy than the current one is refused at
promotion (:func:`stale_evidence`), so the policy in the statement is the one in force.
"""

from __future__ import annotations

from datetime import UTC, datetime
from importlib import metadata
from typing import Any

from lazaret_ml import __version__
from lazaret_ml.config import Config
from lazaret_ml.runs import ExecutedImage, Execution, RunState, Status
from lazaret_ml.sandbox.docker import IMAGE_IN_DESCRIPTION
from lazaret_ml.trust.manifest import PromotedFile

FILE_NAME = "lazaret.intoto.json"
STATEMENT_TYPE = "https://in-toto.io/Statement/v1"
PREDICATE_TYPE = "https://slsa.dev/provenance/v1"
BUILD_TYPE = "https://github.com/SartajBhuvaji/lazaret/blob/main/README.md#provenance"
BUILDER_ID = "https://github.com/SartajBhuvaji/lazaret"
HUB = "https://huggingface.co"


def worker_images(run: RunState) -> list[dict[str, str]]:
    """The worker images the run's sandboxed steps ran, by name and image id, from what
    each step's sandbox check recorded."""
    seen: dict[str, str] = {}
    for step in run.steps:
        for check in step.checks:
            if check.name == "sandbox":
                for name, image_id in IMAGE_IN_DESCRIPTION.findall(check.detail):
                    seen.setdefault(image_id, name)
    return [{"image": name, "id": image_id} for image_id, name in sorted(seen.items())]


def record_sandbox_execution(
    run: RunState,
    step_id: str,
    sandbox_provider: str,
    tools: dict[str, str],
    inputs: dict[str, str],
    policy: str = "",
) -> None:
    """Record what a sandboxed step ran: the sandbox provider, the worker images its
    sandbox check saw, its tools and the files it read."""
    images = []
    for check in run.step(step_id).checks:  # type: ignore[arg-type]
        if check.name == "sandbox":
            for name, image_id in IMAGE_IN_DESCRIPTION.findall(check.detail):
                images.append(ExecutedImage(role="worker", ref=name, digest=image_id[7:]))
    run.executions[step_id] = Execution(
        step=step_id,
        status="executed",
        at=datetime.now(UTC),
        sandbox=sandbox_provider,
        images=images,
        tools=dict(sorted(tools.items())),
        policy=policy,
        inputs=dict(sorted(inputs.items())),
    )


def stale_evidence(run: RunState, policy: str) -> list[str]:
    """Steps whose result was reached under another scan policy than ``policy`` (the
    digest of the scan and policy config now). Their evidence no longer says what the
    current policy would decide, so the run has to be checked again.

    Only the scan and policy settings invalidate evidence: they decide what a check
    reports. Where a step ran (sandbox, GPU machine, serving engine) and which model gave
    the advisory review are facts of the run, recorded as such, and changing them later
    changes nothing that was checked."""
    return [
        f"{step}: checked under another scan policy ({record.policy[:12]}, now "
        f"{policy[:12]}); request the model again"
        for step, record in sorted(run.executions.items())
        if record.status == "executed" and record.policy and record.policy != policy
    ]


def _tool_version(package: str) -> str:
    try:
        return metadata.version(package)
    except metadata.PackageNotFoundError:
        return "not installed"


def _repo_uri(repo_id: str, commit: str) -> str:
    return f"git+{HUB}/{repo_id}@{commit}"


def build(
    run: RunState,
    files: list[PromotedFile],
    config: Config,
    manifest_sha256: str,
    now: datetime | None = None,
) -> dict[str, Any]:
    """The statement for ``files``. ``config`` is not read: everything about how the run
    was checked comes from its execution records (the module docstring says why)."""
    del config
    now = now or datetime.now(UTC)
    source = run.source
    commit = source.commit or ""
    subjects = [
        {"name": f.path, "digest": {"sha256": f.sha256}}
        for f in sorted(files, key=lambda f: f.path)
    ]

    dependencies: list[dict[str, Any]] = [
        {
            "name": "source",
            "uri": _repo_uri(source.repo_id, commit),
            "digest": {"gitCommit": commit},
        }
    ]
    # Every pinned file a promoted file was made from: an unchanged file is its own
    # source; a rebuilt one lists all of its inputs (an ONNX model and its old data).
    used = {path for f in files for path in (f.inputs or (f.source,))}
    for pinned in sorted(run.files, key=lambda f: f.path):
        if pinned.path not in used:
            continue
        digest = {"sha256": pinned.sha256} if pinned.sha256 else {"gitBlob": pinned.blob_id}
        dependencies.append(
            {
                "name": pinned.path,
                "uri": f"{HUB}/{source.repo_id}/resolve/{commit}/{pinned.path}",
                "digest": digest,
            }
        )
    for base in source.adapter_bases:
        dependencies.append(
            {
                "name": f"adapter base ({base.config})",
                "uri": _repo_uri(base.repo_id, base.commit),
                "digest": {"gitCommit": base.commit},
            }
        )
    # The serving image the GPU test ran, as recorded when it ran: never the config at
    # promote time, which may name another engine since. Nothing is claimed for a test
    # that did not apply, or that ran before executions were recorded.
    gpu = run.executions.get("gpu-test")
    gpu_passed = run.step("gpu-test").status in (Status.PASSED, Status.WARNING)
    if gpu is not None and gpu.status == "executed" and gpu_passed:
        for image in gpu.images:
            entry: dict[str, Any] = {
                "name": f"gpu-test {image.role} image",
                "uri": f"docker://{image.ref}",
            }
            if image.digest:
                entry["digest"] = {"sha256": image.digest}
            dependencies.append(entry)

    checks = {
        f"{step.id}/{check.name}": f"{check.status.value}: {check.detail}"
        for step in run.steps
        if step.id != "promote"
        for check in step.checks
    }
    return {
        "_type": STATEMENT_TYPE,
        "subject": subjects,
        "predicateType": PREDICATE_TYPE,
        "predicate": {
            "buildDefinition": {
                "buildType": BUILD_TYPE,
                "externalParameters": {
                    "repo": source.repo_id,
                    "requestedRevision": source.requested_revision,
                    "mode": run.mode.value,
                },
                "internalParameters": {
                    "commit": commit,
                    "steps": {s.id: s.status.value for s in run.steps if s.id != "promote"},
                    "checks": checks,
                    "warningsDigest": run.warnings_digest(),
                    "approvals": [
                        {
                            "by": a.by,
                            "at": a.at.isoformat(),
                            "warningsDigest": a.warnings_digest,
                            "checks": a.checks,
                            "reason": a.reason,
                        }
                        for a in run.approvals
                    ],
                    "scanners": dict(sorted(run.scanners.items())),
                    # Where sandboxed steps ran, as each recorded it: not the config now.
                    "sandboxProviders": sorted(
                        {e.sandbox for e in run.executions.values() if e.sandbox}
                    ),
                    "workerImages": worker_images(run),
                    "executions": _executions(run),
                    "policyDigests": sorted(
                        {e.policy for e in run.executions.values() if e.policy}
                    ),
                },
                "resolvedDependencies": dependencies,
            },
            "runDetails": {
                "builder": {
                    "id": BUILDER_ID,
                    # The version that took the run in (and ran its checks), and the
                    # one that built this statement and signs the model.
                    "version": {
                        "lazaret-ml (intake)": run.lazaret_version,
                        "lazaret-ml (promotion)": __version__,
                        "model-signing": _tool_version("model-signing"),
                    },
                },
                "metadata": {
                    "invocationId": run.run_id,
                    "startedOn": run.created_at.isoformat(timespec="seconds"),
                    "finishedOn": now.isoformat(timespec="seconds"),
                },
                "byproducts": [{"name": "lazaret.cdx.json", "digest": {"sha256": manifest_sha256}}],
            },
        },
    }


# Steps that record what they ran.
RECORDED_STEPS = ("scan", "rebuild", "gpu-test", "code-review")


def _executions(run: RunState) -> dict[str, Any]:
    """Each step's execution record; ``unrecorded`` for a step that finished before
    records were kept (so nothing about how it ran is claimed)."""
    found: dict[str, Any] = {}
    for step in run.steps:
        if step.id not in RECORDED_STEPS and step.id not in run.executions:
            continue
        record = run.executions.get(step.id)
        if record is None:
            if step.status in (Status.PASSED, Status.WARNING):
                found[step.id] = {"status": "unrecorded"}
            continue
        found[step.id] = record.model_dump(mode="json", exclude={"step"})
    # Records that are not a step of their own (the code review, inside resolve).
    for name, record in sorted(run.executions.items()):
        if name not in found:
            found[name] = record.model_dump(mode="json", exclude={"step"})
    return found


def check(statement: Any, repo_id: str, commit: str, files: dict[str, str]) -> list[str]:  # noqa: ANN401
    """Problems with a promoted folder's provenance. ``files``: model folder path -> sha256."""
    try:
        subjects = {s["name"]: s["digest"]["sha256"] for s in statement["subject"]}
        predicate = statement["predicate"]
        build_def = predicate["buildDefinition"]
        source = build_def["resolvedDependencies"][0]
        external = build_def["externalParameters"]
        manifest = predicate["runDetails"]["byproducts"][0]["digest"]["sha256"]
    except (KeyError, TypeError, IndexError):
        return [f"{FILE_NAME} is not a Lazaret provenance statement"]
    problems: list[str] = []
    if statement.get("_type") != STATEMENT_TYPE:
        problems.append(f"statement type is {statement.get('_type')}")
    if statement.get("predicateType") != PREDICATE_TYPE:
        problems.append(f"predicate type is {statement.get('predicateType')}")
    if build_def.get("buildType") != BUILD_TYPE:
        problems.append(f"build type is {build_def.get('buildType')}")
    if source.get("uri") != _repo_uri(repo_id, commit) or source.get("digest") != {
        "gitCommit": commit
    }:
        problems.append(f"source is {source.get('uri')}, not {repo_id}@{commit}")
    if external.get("mode") != "normal":
        problems.append(f"run mode is {external.get('mode')}, not normal")
    produced = {k: v for k, v in files.items() if k not in (FILE_NAME, "lazaret.cdx.json")}
    problems += [f"subject missing: {k}" for k in sorted(set(subjects) - set(produced))]
    problems += [f"not a subject: {k}" for k in sorted(set(produced) - set(subjects))]
    problems += [
        f"hash differs from the provenance: {k}"
        for k in sorted(set(subjects) & set(produced))
        if subjects[k] != produced[k]
    ]
    if "lazaret.cdx.json" in files and manifest != files["lazaret.cdx.json"]:
        problems.append("the manifest's hash differs from the provenance")
    internal = build_def.get("internalParameters", {})
    executions = internal.get("executions", {}) if isinstance(internal, dict) else {}
    gpu = executions.get("gpu-test") if isinstance(executions, dict) else None
    if isinstance(gpu, dict) and gpu.get("status") == "executed":
        skipped = gpu.get("not_covered", {})
        if not isinstance(skipped, dict):
            return [*problems, "the GPU test lists invalid coverage exclusions"]
        loaded = {k: v for k, v in subjects.items() if k not in skipped}
        if gpu.get("inputs") != loaded or not set(skipped) <= set(subjects):
            problems.append("the GPU test's files differ from the subjects")
    return problems

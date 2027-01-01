"""The promotion manifest: a CycloneDX 1.6 ML-BOM, signed along with the model.

It records the source repo and pinned commit, every promoted file with its SHA-256 (and,
for rebuilt weights, the original file and its hash), the files left out or dropped and
whether they were scanned, the scanners and their versions, every check's result, the
template verdicts, every warning with the approvals that cleared it, and the Lazaret
version. Never any secret: only run state goes in, and run state holds none.
"""

from __future__ import annotations

import base64
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from lazaret_ml import __version__, approver_keys, findings
from lazaret_ml.runs import PinnedFile, RunState

FILE_NAME = "lazaret.cdx.json"
SPEC_VERSION = "1.6"


@dataclass(frozen=True)
class PromotedFile:
    path: str
    sha256: str
    size: int
    source: str  # the file in the pinned commit it came from
    source_sha256: str | None = None  # for rebuilt weights: the original file's sha256
    rebuilt: bool = False
    tensor_digest: str = ""
    kind: str = ""  # the file's role: a weight format, onnx-data, data, docs, ...
    # Every pinned file it was made from, for a rebuilt file (many to many: an ONNX model
    # and the data file written beside it both come from the model and all its old data).
    inputs: tuple[str, ...] = ()


def _prop(name: str, value: object) -> dict[str, str]:
    return {"name": f"lazaret:{name}", "value": str(value)}


def build(
    run: RunState,
    files: list[PromotedFile],
    now: datetime | None = None,
    approval_keys: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """The CycloneDX ML-BOM for a promotion. ``approval_keys`` (team mode) decides which
    approvals are recorded as signed; consumers can require that (trust.consumer)."""
    now = now or datetime.now(UTC)
    source = run.source
    commit = source.commit or ""
    purl = f"pkg:huggingface/{source.repo_id}@{commit}"
    model: dict[str, Any] = {
        "type": "machine-learning-model",
        "bom-ref": purl,
        "name": source.repo_id,
        "version": commit,
        "purl": purl,
        "externalReferences": [
            {
                "type": "distribution",
                "url": f"https://huggingface.co/{source.repo_id}/tree/{commit}",
            }
        ],
        "properties": [
            _prop("requested_revision", source.requested_revision),
            _prop("gated", str(source.gated).lower()),
            *[_prop("base_model", base) for base in source.base_models],
            *[
                _prop(
                    "base_model_pinned",
                    f"{b.repo_id or b.named}@{b.commit or '-'} "
                    f"({'trusted' if b.trusted else 'not trusted'}: {b.reason})",
                )
                for b in source.bases
            ],
            *[
                _prop(
                    "adapter_base",
                    f"{b.repo_id}@{b.commit} ({b.config}; "
                    f"{'trusted' if b.trusted else 'not trusted'})",
                )
                for b in source.adapter_bases
            ],
        ],
    }
    tools = [{"type": "application", "name": "lazaret-ml", "version": __version__}]
    tools += [
        {"type": "application", "name": name, "version": version}
        for name, version in sorted(run.scanners.items())
    ]

    components: list[dict[str, Any]] = []
    for file in sorted(files, key=lambda f: f.path):
        props = [_prop("promoted", "true"), _prop("source", file.source)]
        if file.kind:
            props.append(_prop("kind", file.kind))
        if file.rebuilt:
            props.append(_prop("rebuilt", "true"))
            if file.source_sha256:
                props.append(_prop("source_sha256", file.source_sha256))
            if file.tensor_digest:
                props.append(_prop("tensor_digest", file.tensor_digest))
        components.append(
            {
                "type": "file",
                "bom-ref": f"file:{file.path}",
                "name": file.path,
                "hashes": [{"alg": "SHA-256", "content": file.sha256}],
                "properties": [_prop("size", file.size), *props],
            }
        )
    # Pinned files that are not promoted as they are: left out, dropped, or an input of a
    # rebuilt file. Each appears once, as ``source:<path>``, so a path can be both a
    # promoted output (``file:``) and an input without two components sharing a ref.
    pinned = {f.path: f for f in run.files}
    promoted_as_is = {f.path for f in files if not f.rebuilt}
    sources: dict[str, dict[str, Any]] = {}

    def input_component(path: str) -> dict[str, Any]:
        if path not in sources:
            sources[path] = _source(path, pinned.get(path))
        return sources[path]

    for path in run.excluded_files:
        entry = pinned.get(path)
        scanned = ", ".join(entry.scanned_by) if entry and entry.scanned_by else "not scanned"
        props = input_component(path)["properties"]
        props += [_prop("reason", "left out"), _prop("scanned_by", scanned)]
    for path, reason in sorted(run.dropped.items()):
        input_component(path)["properties"].append(_prop("reason", reason))
    dependencies = []
    for file in sorted(files, key=lambda f: f.path):
        if not file.rebuilt:
            continue
        inputs = [i for i in (file.inputs or (file.source,)) if i in pinned]
        refs = []
        for path in inputs:
            if path in promoted_as_is:
                refs.append(f"file:{path}")
            else:
                input_component(path)["properties"].append(_prop("input_of", file.path))
                refs.append(f"source:{path}")
        dependencies.append({"ref": f"file:{file.path}", "dependsOn": sorted(set(refs))})
    components += [sources[path] for path in sorted(sources)]

    properties = [
        _prop("run_id", run.run_id),
        _prop("mode", run.mode.value),
        _prop("created_at", run.created_at.isoformat()),
    ]
    for step in run.steps:
        if step.id == "promote":
            continue
        properties.append(_prop(f"step:{step.id}", step.status.value))
        for check in step.checks:
            properties.append(
                _prop(f"check:{step.id}/{check.name}", f"{check.status.value}: {check.detail}")
            )
    for step_id, check in run.warnings():
        kind = "routine" if check.routine else "finding"
        properties.append(_prop(f"warning:{step_id}/{check.name}", f"{kind}: {check.detail}"))
        for number, item in enumerate(check.items, 1):
            properties.append(_prop(f"warning:{step_id}/{check.name}:{number}", item))
        for finding, line in zip(check.findings, check.items or [check.detail], strict=False):
            properties.append(_prop(f"finding:{finding}", f"{step_id}/{check.name}: {line}"))
    properties.append(_prop("warnings_digest", run.warnings_digest()))
    properties.append(_prop("finding_schema", findings.SCHEMA))
    properties.append(_prop("approvals_mode", "team" if approval_keys else "single-operator"))
    digest = run.warnings_digest()
    for number, approval in enumerate(run.approvals, 1):
        # Structured, for consumer policies: who, which current warnings it covers, and
        # whether it carries a signature that checked against the approver's key.
        current = [
            check.label(step_id)
            for step_id, check in run.warnings()
            if approval.covers_check(check.key(step_id), digest)
        ]
        properties.append(_prop(f"approval:{number}:by", approval.by.strip().lower()))
        properties.append(_prop(f"approval:{number}:covers", " ".join(current)))
        signed = bool(approval_keys) and run.approval_counts(approval, approval_keys)
        properties.append(_prop(f"approval:{number}:signed", str(signed).lower()))
        if approval.signature:
            # What the approver signed and their signature, so a consumer can check it
            # with the approver's key itself instead of taking ``signed`` on trust.
            statement = approver_keys.statement(run, approval)
            properties.append(
                _prop(f"approval:{number}:statement", base64.b64encode(statement).decode())
            )
            properties.append(_prop(f"approval:{number}:signature", approval.signature))
        # Only findings the approval saw: its warning is unchanged (the key binds the
        # identities) and the identity is among those the approval recorded.
        seen = set(approval.findings)
        covered = sorted(
            {
                finding
                for step_id, check in run.warnings()
                if approval.covers_check(check.key(step_id), digest)
                for finding in check.findings
                if finding in seen
            }
        )
        if covered:
            properties.append(_prop(f"approval:{number}:findings", " ".join(covered)))
        properties.append(
            _prop(
                f"approval:{number}",
                f"{approval.by} at {approval.at.isoformat()} for "
                + (
                    ", ".join(approval.checks)
                    if approval.checks
                    else f"warnings {approval.warnings_digest[:12] or 'unknown'}"
                )
                + f": {approval.reason}",
            )
        )
    # Findings the weight diff showed the named base already has: notes at the gate, and
    # covered like a sign-off when a rescan raises them again without the base.
    inherited = sorted(
        {finding for step in run.steps for check in step.checks for finding in check.inherited}
    )
    if inherited:
        properties.append(_prop("inherited:findings", " ".join(inherited)))
    for template in run.templates:
        properties.append(
            _prop(
                f"template:{template.name}",
                f"{template.verdict} {template.sha256} ({template.detail})",
            )
        )

    return {
        "bomFormat": "CycloneDX",
        "specVersion": SPEC_VERSION,
        "serialNumber": f"urn:uuid:{uuid.uuid4()}",
        "version": 1,
        "metadata": {
            "timestamp": now.isoformat(timespec="seconds"),
            "tools": {"components": tools},
            "component": model,
        },
        "components": components,
        "dependencies": dependencies,
        "properties": properties,
    }


def _source(path: str, entry: PinnedFile | None) -> dict[str, Any]:
    component: dict[str, Any] = {
        "type": "file",
        "bom-ref": f"source:{path}",
        "name": path,
        "properties": [_prop("promoted", "false")],
    }
    if entry is not None and entry.sha256:
        component["hashes"] = [{"alg": "SHA-256", "content": entry.sha256}]
    elif entry is not None:
        component["properties"].append(_prop("git_blob", entry.blob_id))
    return component

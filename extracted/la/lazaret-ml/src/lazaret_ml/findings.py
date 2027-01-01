"""Finding identities: what a sign-off is about, so a later scan can tell if it is the same.

Every warning a check raises is made of findings: one per line of its ``items``, or the
detail when it has none. Each finding gets an identity, a SHA-256 over:

- the identity schema version (``SCHEMA``);
- the step, the check and its status;
- the location: the file in the pinned commit the line is about, and that file's SHA-256.
  A rebuilt weight file is identified by the original it was rebuilt from, so a promoted
  ``model.safetensors`` and the file the intake scan read have the same location;
- the evidence: exact structured measurements for tensor findings, otherwise the rest
  of the line;
- the tool that judged it and its version (a scanner, or Lazaret itself for its own checks);
- a digest of the policy the check ran under (the ``scan`` and ``policy`` config).

If any of these differ the finding is a different one: an approval of the old finding does
not cover it, and ``lazaret rescan`` sends it back for review. A finding with no file in
the line (a detail-only warning) has an empty location, so it can only match the exact
same text from the same tool and policy.

The promotion manifest lists every warning's finding identities and, for each approval,
the identities it covered, so the record a rescan compares against is signed.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from lazaret_ml import __version__

if TYPE_CHECKING:
    from lazaret_ml.config import Config
    from lazaret_ml.runs import Check, RunState
    from lazaret_ml.tensor_findings import TensorFinding

SCHEMA = 1


@dataclass(frozen=True)
class Source:
    """The file in the pinned commit that a scanned path stands for, and its SHA-256."""

    path: str
    sha256: str


def policy_digest(config: Config) -> str:
    """The part of the config that decides what a scan check reports."""
    data = {
        "scan": config.scan.model_dump(mode="json"),
        "policy": config.policy.model_dump(mode="json"),
    }
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def tool_for(check_name: str, scanners: Mapping[str, str]) -> str:
    """The tool behind a check: a scanner with its version, or this Lazaret."""
    if check_name in scanners:
        return f"{check_name} {scanners[check_name]}"
    return f"lazaret-ml {__version__}"


def _tensor_evidence(
    finding: TensorFinding,
    sources: Mapping[str, Source],
) -> tuple[str, str, dict[str, object]]:
    """Resolve both sides of a duplicate to their original files."""
    source = sources.get(finding.path, Source(finding.path, ""))
    evidence = finding.model_dump(mode="json", exclude={"path", "peer"})
    if finding.peer is not None:
        peer = finding.peer
        reference = sources.get(peer.path, Source(peer.path, ""))
        evidence["peer"] = [reference.path, reference.sha256, peer.tensor]
    return source.path, source.sha256, evidence


def _text_evidence(line: str, sources: Mapping[str, Source]) -> tuple[str, str, str]:
    location, digest, evidence = "", "", line
    head, sep, rest = line.partition(": ")
    if sep:
        # A scanner line names the file, sometimes with a part inside it ("a.bin:data.pkl").
        path, inner_sep, inner = head.partition(":")
        source = sources.get(path)
        if source is not None:
            location = source.path + (inner_sep + inner if inner_sep else "")
            digest = source.sha256
            evidence = rest
    return location, digest, evidence


def finding_ids(
    step_id: str,
    check: Check,
    sources: Mapping[str, Source],
    tool: str,
    policy: str,
) -> list[str]:
    """The identity of each finding of ``check``, in the order of its lines."""
    lines = check.items or [check.detail]
    if check.tensor_findings and len(check.tensor_findings) != len(lines):
        return []  # Partial evidence cannot carry a sign-off into a rescan.
    ids = []
    for index, line in enumerate(lines):
        # Keep the original string representation for other checks. Structured
        # evidence cannot match an older ID based only on rounded text.
        location, digest, evidence = (
            _tensor_evidence(check.tensor_findings[index], sources)
            if check.tensor_findings
            else _text_evidence(line, sources)
        )
        data = [SCHEMA, step_id, check.name, check.status.value]
        data += [location, digest, evidence, tool, policy]
        encoded = json.dumps(data, sort_keys=True, allow_nan=False, ensure_ascii=False).encode()
        ids.append(hashlib.sha256(encoded).hexdigest())
    return ids


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def intake_sources(run: RunState, quarantine: Path) -> dict[str, Source]:
    """Each downloaded file stands for itself; its SHA-256 is the Hub's for LFS files and
    is computed from the quarantine copy for the rest."""
    sources = {}
    for file in run.files:
        if not file.downloaded:
            continue
        sha256 = file.sha256
        if sha256 is None:
            local = quarantine / "files" / file.path
            if not local.is_file():
                continue
            sha256 = sha256_file(local)
        sources[file.path] = Source(file.path, sha256)
    return sources


def assign_all(run: RunState, quarantine: Path, config: Config) -> None:
    """Give every warning of the run its identities, as soon as its step has finished and
    before anyone can sign it off: an approval is tied to them (Check.key)."""
    sources = intake_sources(run, quarantine)
    policy = policy_digest(config)
    for step in run.steps:
        assign(run, step.id, step.checks, sources, policy)


def assign(
    run: RunState,
    step_id: str,
    checks: Iterable[Check],
    sources: Mapping[str, Source],
    policy: str,
) -> None:
    """Set ``findings`` on every warning in ``checks`` that has none yet."""
    from lazaret_ml.runs import Status

    for check in checks:
        if check.status is Status.WARNING and not check.findings:
            tool = tool_for(check.name, run.scanners)
            check.findings = finding_ids(step_id, check, sources, tool, policy)

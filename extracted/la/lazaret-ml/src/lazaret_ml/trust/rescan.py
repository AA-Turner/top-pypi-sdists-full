"""`lazaret rescan`: run today's scanners again over a promoted model.

Scanners learn about new attacks, so a model promoted last month was judged by last
month's scanners. A rescan downloads the promoted folder and checks it like
``lazaret verify``. Only if it verifies are the promoted files put in a fresh quarantine
and run through the scan step again, in the sandbox: header checks, every scanner,
coverage and sandbox activity.

The result:

- ``failed``: the folder did not verify, or a scan check failed. Stop using the model.
- ``warning``: a scan check raised a finding that no approval covered when the model was
  promoted. Findings are compared by identity (lazaret_ml.findings): the same file, the
  same evidence, the same tool version and policy. The signed manifest lists the
  identities each approval covered. A model promoted before identities were recorded has
  none, so any warning goes back for review. Someone should look at it.
- ``passed``: every check passed, or warned only with findings an approval covered.

The files are scanned in the roles the signed manifest gives them (ONNX models, ONNX
external data, ...), read with the intake's own classifier; a file whose signed role
and name disagree, or that the manifest does not list, fails the ``roles`` check.

Nothing in the bucket changes: promoted files are written once and never replaced.
Taking a model out of use is up to whoever runs the bucket.
"""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from lazaret_ml import findings as identities
from lazaret_ml.config import Config
from lazaret_ml.hub.source import parse_model_ref
from lazaret_ml.runs import Check, Mode, PinnedFile, Reason, Status, new_run
from lazaret_ml.sandbox.docker import Sandbox
from lazaret_ml.steps.resolve import file_role
from lazaret_ml.steps.scan import run_scan
from lazaret_ml.trust import provenance
from lazaret_ml.trust.verify import (
    MANIFEST,
    MODEL_DIR,
    Reader,
    Signer,
    Verification,
    verify_promoted,
)

APPROVAL_PREFIX = "lazaret:approval:"
INHERITED = "lazaret:inherited:findings"


@dataclass
class Rescan:
    verification: Verification
    checks: list[Check] = field(default_factory=list)
    # The version of each scanner that ran (one with no files for it is absent).
    scanners: dict[str, str] = field(default_factory=dict)
    # The verified files each scanner read, by scanner name.
    scanned_by: dict[str, list[str]] = field(default_factory=dict)
    # Finding identities an approval covered when the model was promoted (signed manifest).
    signed_off: set[str] = field(default_factory=set)

    def new_warnings(self) -> list[Check]:
        """Warnings with any finding no approval covered at promotion. A warning whose
        findings cannot be compared (no identities) always counts as new."""
        return [
            c
            for c in self.checks
            if c.status is Status.WARNING
            and not (c.findings and set(c.findings) <= self.signed_off)
        ]

    @property
    def status(self) -> Status:
        statuses = {c.status for c in self.checks}
        if not self.verification.verified or not self.checks:
            return Status.FAILED
        if statuses - {Status.PASSED, Status.WARNING}:
            return Status.FAILED
        return Status.WARNING if self.new_warnings() else Status.PASSED


@dataclass(frozen=True)
class SignedFile:
    """A promoted file as the signed manifest lists it."""

    path: str
    sha256: str
    source: str
    source_sha256: str
    kind: str  # empty in manifests from before file roles were recorded


def _props(item: object) -> dict[str, str]:
    if not isinstance(item, dict):
        return {}
    found = {}
    for prop in item.get("properties", []):
        if isinstance(prop, dict) and isinstance(prop.get("name"), str):
            found[prop["name"]] = str(prop.get("value", ""))
    return found


def signed_off_findings(manifest: Path) -> set[str]:
    """Finding identities an approval covered, as the promotion's signed manifest lists
    them. Manifests from before finding identities have none, so every warning a rescan
    raises on such a model goes back for review."""
    data = json.loads(manifest.read_text(encoding="utf-8"))
    props = _props(data)
    # In team mode an approval counted at the gate only with a valid signature; one that
    # did not is no sign-off here either.
    team = props.get("lazaret:approvals_mode") == "team"
    # Findings the weight diff showed the base already has were notes at promotion.
    found: set[str] = set(props.get(INHERITED, "").split())
    for name, value in props.items():
        if name.startswith(APPROVAL_PREFIX) and name.endswith(":findings"):
            base = name.removesuffix(":findings")
            if team and props.get(f"{base}:signed") != "true":
                continue
            found.update(value.split())
    return found


def signed_files(manifest: Path) -> dict[str, SignedFile]:
    data = json.loads(manifest.read_text(encoding="utf-8"))
    files = {}
    for component in data.get("components", []):
        props = _props(component)
        if not isinstance(component, dict) or props.get("lazaret:promoted") != "true":
            continue
        name = str(component.get("name", ""))
        hashes = component.get("hashes") or [{}]
        sha256 = str(hashes[0].get("content", "")) if isinstance(hashes[0], dict) else ""
        source = props.get("lazaret:source", name)
        files[name] = SignedFile(
            path=name,
            sha256=sha256,
            source=source if source != "written by lazaret" else name,
            source_sha256=props.get("lazaret:source_sha256", sha256),
            kind=props.get("lazaret:kind", ""),
        )
    return files


def _role(path: str, signed: SignedFile | None, config: Config) -> tuple[str, str | None]:
    """The kind to scan ``path`` as, and a problem if the signed role and the file
    disagree. The classifier is the intake's own; any ONNX name counts as a kept model,
    since the promotion already decided which ones it kept."""
    kind, left_out = file_role(path, True, ["*"])
    if left_out:
        return kind, f"{path}: a left-out format, never promoted"
    if signed is None:
        return kind, f"{path}: not in the signed manifest"
    if signed.kind and signed.kind != kind:
        return kind, f"{path}: signed as {signed.kind}, reads as {kind}"
    return kind, None


def rescan_promoted(
    location: str,
    reader: Reader,
    signer: Signer | None,
    work: Path,
    config: Config,
    sandbox: Sandbox,
) -> Rescan:
    """Verify the promoted folder at ``location``, then scan its files again.

    ``work`` must be an empty folder; the files are downloaded there.
    """
    fetched = work / "fetched"
    result = Rescan(verify_promoted(location, reader, signer, fetched))
    verification = result.verification
    if not verification.verified:
        result.checks.append(
            Check(
                name="scan",
                status=Status.FAILED,
                detail="not run: the promoted folder did not verify",
                reason=Reason.NOT_RUN,
            )
        )
        return result

    model_dir = fetched / MODEL_DIR
    result.signed_off = signed_off_findings(model_dir / MANIFEST)
    signed = signed_files(model_dir / MANIFEST)
    quarantine = work / "quarantine"
    files: list[PinnedFile] = []
    sources: dict[str, identities.Source] = {}
    problems: list[str] = []
    for path in sorted(p for p in model_dir.rglob("*") if p.is_file()):
        relative = path.relative_to(model_dir).as_posix()
        if relative in {MANIFEST, provenance.FILE_NAME}:
            continue
        target = quarantine / "files" / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(path, target)
        entry = signed.get(relative)
        kind, problem = _role(relative, entry, config)
        if problem:
            problems.append(problem)
        if entry is not None:
            sources[relative] = identities.Source(entry.source, entry.source_sha256)
        files.append(
            PinnedFile(
                path=relative,
                size=target.stat().st_size,
                blob_id="",
                kind=kind,
                downloaded=True,
            )
        )
    roles = Check(name="roles", status=Status.PASSED, detail=f"{len(files)} file(s) as signed")
    if problems:
        roles = Check(
            name="roles",
            status=Status.FAILED,
            detail="; ".join(problems[:5]),
            items=problems,
            reason=Reason.FINDING,
        )

    run = new_run(parse_model_ref(verification.repo_id), Mode.NORMAL)
    run.source.commit = verification.commit
    run.files = files
    run.step("download").status = Status.PASSED
    run_scan(run, config, sandbox, quarantine, sources=sources)
    result.checks = [roles, *run.step("scan").checks]
    result.scanners = dict(run.scanners)
    for file in run.files:
        for name in file.scanned_by:
            result.scanned_by.setdefault(name, []).append(file.path)
    return result

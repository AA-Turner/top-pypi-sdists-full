"""Run state: one folder per run, at ``<runs_dir>/<run_id>/``.

Run state never holds secrets. It records the mode and every skipped step, so a run
in testing mode, or with anything skipped, can always be told apart from one that can
be promoted.

Two files hold it, written by different people at different times:

- ``run.json``: what the pipeline found. It carries a ``revision`` that goes up by one
  on every save, and its MAC in the same file, so the state and what vouches for it are
  written in one atomic replace and can never disagree. A save names the revision it
  read: if another process saved since, the save is refused (:class:`StaleRunError`)
  rather than overwriting that work.
- ``decisions.jsonl``: what people decided, as an append-only log. Each entry names the
  hash of the one before it and carries its own MAC, and ``decisions.head`` records the
  last one, so an entry cannot be changed, dropped or reordered without the next read
  failing. Approvals, the rejection and the publication reservation live here only, so
  a pipeline process holding an old copy of the run can never erase a decision.

Every write takes the run's lock (``.lock``) for the few milliseconds of its
read-check-write, never for a long job. The publication reservation is the one point
where decisions stop: from then on a rejection or approval is refused, and promotion
re-checks the decisions it reserved against (see :meth:`RunStore.reserve_publication`).

Check results:

- ``passed``: fine.
- ``warning``: suspicious but not necessarily wrong. Shown in yellow. The run carries
  on, but it can only be promoted once enough approvers have signed off.
- ``failed``: a threat, or a check that could not run. Never promotable.
- ``skipped``: turned off in testing mode. Never promotable.
"""

from __future__ import annotations

import contextlib
import hashlib
import hmac
import json
import os
import re
import secrets
import sys
import tempfile
import threading
import time
import uuid
from collections.abc import Callable, Iterator, Mapping, Sequence
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, PrivateAttr, ValidationError

from lazaret_ml import __version__
from lazaret_ml.hub.source import ModelRef
from lazaret_ml.tensor_findings import TensorFinding

SCHEMA_VERSION = 1
RUN_FILE = "run.json"
DECISIONS_FILE = "decisions.jsonl"
HEAD_FILE = "decisions.head"
LOCK_FILE = ".lock"
LOCK_TIMEOUT = 30.0  # seconds; a lock is only ever held for one read-check-write

StepId = Literal[
    "resolve",
    "download",
    "scan",
    "template",
    "weight-diff",
    "gpu-test",
    "rebuild",
    "promote",
]
STEP_IDS: tuple[StepId, ...] = (
    "resolve",
    "download",
    "scan",
    "template",
    "weight-diff",
    "gpu-test",
    "rebuild",
    "promote",
)
# Steps that can be turned off in testing mode. Resolve pins the commit everything
# else depends on, and promote is the step that refuses skipped runs.
SKIPPABLE: frozenset[StepId] = frozenset(STEP_IDS) - {"resolve", "promote"}

_RUN_ID = re.compile(r"\d{8}T\d{6}Z-[0-9a-f]{8}")


class Mode(StrEnum):
    NORMAL = "normal"
    TESTING = "testing"


class Status(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    WARNING = "warning"


class RunStateError(Exception):
    """A run id is invalid, or its state is missing or unreadable."""


class StaleRunError(RunStateError):
    """Another process saved the run after this copy was read; the save was refused."""


class DecisionRefused(RunStateError):
    """A decision the run can no longer take: it is rejected, promoted, or publishing."""


class Reason(StrEnum):
    """Why a check failed or warned. Only ``finding`` and ``policy`` say something about
    the model; the others say a check could not give an answer, and still block."""

    FINDING = "finding"  # the check found something wrong or suspicious in the model
    POLICY = "policy"  # refused by a rule, not a finding: an unsupported format, say
    SETUP = "setup"  # it could not run here: a missing key, no sandbox, a dead service
    SCANNER_ERROR = "scanner-error"  # a scanner crashed or could not read a file
    COVERAGE = "coverage"  # a file that no scanner read
    ERROR = "error"  # the check did not finish: a timeout, a crash, a malformed result
    NOT_RUN = "not-run"  # an earlier failure stopped it; the cause is on another check
    INAPPLICABLE = "inapplicable"  # a routine warning: the check could not apply


# The prefixes steps give a check's detail for each reason. A step can also set the
# reason itself; these are for the checks built from a detail alone.
_REASON_PREFIXES: tuple[tuple[str, Reason], ...] = (
    ("not run", Reason.NOT_RUN),
    ("setup", Reason.SETUP),
    ("scanner error", Reason.SCANNER_ERROR),
    ("not fully scanned", Reason.COVERAGE),
    ("not supported yet", Reason.POLICY),
    ("no supported model weights", Reason.POLICY),
)


def reason_for(name: str, status: Status, detail: str, routine: bool = False) -> Reason | None:
    """The reason of a failed or warned check whose step did not record one (None for any
    other status). A downstream "not run" is always ``not-run``, whichever check it is on:
    the sandbox check of a step that never started did not fail for setup.

    Fails closed: anything it cannot place is ``error``, never ``finding``. A finding is
    only ever what the step that raised it says it is (``Check.reason``), so a check that
    could not finish, in words no rule here knows, earns no detection credit."""
    if status not in (Status.FAILED, Status.WARNING):
        return None
    for prefix, reason in _REASON_PREFIXES:
        if detail.startswith(prefix):
            return reason
    if name == "coverage":
        return Reason.COVERAGE
    if status is Status.WARNING and routine:
        return Reason.INAPPLICABLE
    return Reason.ERROR


# Words that mark a check that could not finish, in the details stored by versions that
# recorded no reasons. Only for reading those (legacy_reason_for).
_LEGACY_ERRORS = (
    "did not finish",
    "did not report back",
    "result is malformed",
    "check result is malformed",
    "skipped a",
    "timed out",
    "timeout",
    "monitor is blind",
    "cannot read",
    "cannot get",
    "cannot check",
    "cannot date",
)


def legacy_reason_for(
    name: str, status: Status, detail: str, routine: bool = False
) -> Reason | None:
    """The reason of a check stored before reasons were recorded, from its words alone.
    Only for old run states and results files: what they meant cannot be asked any more.
    Words that say the check did not finish are ``error``; anything else that failed or
    warned is taken as a finding, as those versions counted it."""
    found = reason_for(name, status, detail, routine)
    if found is not Reason.ERROR:
        return found
    words = detail.lower()
    if any(marker in words for marker in _LEGACY_ERRORS):
        return Reason.ERROR
    return Reason.FINDING


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True)


class TensorCoverage(_Model):
    """Standalone checks for one format, aggregated after per-file validation."""

    files: int = 0
    checked: int = 0
    skipped: int = 0
    empty: int = 0
    unsupported_dtype: int = 0
    block_scale: int = 0


class Fact(_Model):
    """One more thing a check found, beside its own reason, with its own severity. A
    scanner that found something and also could not finish its scan has both: the
    finding (failing or a warning) and the error are each kept, and neither hides the
    other. The check's status is still the one gate decision."""

    reason: Reason
    status: Status  # FAILED or WARNING: how this fact would rate on its own


class Check(_Model):
    name: str
    status: Status = Status.PENDING
    detail: str = ""
    # Every line, when the detail shows only the first few.
    items: list[str] = Field(default_factory=list)
    tensor_findings: list[TensorFinding] = Field(default_factory=list)
    # A warning that a check could not apply to this model ("not applicable"), as opposed
    # to something suspicious it found. Routine warnings can be signed off together.
    routine: bool = False
    # The identity of each finding of a warning (lazaret_ml.findings), set by the step
    # that raised it. Approvals and the manifest record them; rescan compares them.
    findings: list[str] = Field(default_factory=list)
    # Why it failed or warned, set by the step when it builds the check. None on checks
    # built before reasons were recorded, or built from a bare detail: see why().
    reason: Reason | None = None
    # Further independent facts, each with its own reason and severity (see Fact).
    facts: list[Fact] = Field(default_factory=list)
    tensor_coverage: dict[str, TensorCoverage] = Field(default_factory=dict)
    # Identities of findings this check raised that the weight diff showed the named base
    # already has (steps.weight_diff.inherit_peaks). They are notes now, not warnings;
    # the manifest lists them so a rescan, which has no base, does not raise them again.
    inherited: list[str] = Field(default_factory=list)

    def why(self) -> Reason | None:
        """The check's reason: the one recorded, else from its status and detail."""
        if self.status not in (Status.FAILED, Status.WARNING):
            return None
        if self.reason is not None:
            return self.reason
        # A check stored before reasons were recorded; new checks always carry one.
        return legacy_reason_for(self.name, self.status, self.detail, self.routine)

    def reasons(self) -> list[tuple[Reason, Status]]:
        """Every reason the check holds, each with its own severity: its own reason at the
        check's status first, then its facts. Empty for a check that passed."""
        own = self.why()
        if own is None:
            return []
        return [(own, self.status), *((f.reason, f.status) for f in self.facts)]

    def label(self, step_id: str) -> str:
        return f"{step_id}/{self.name}"

    def identities(self) -> list[str]:
        """Its finding identities as a set: sorted, each once, so order does not matter."""
        return sorted(set(self.findings))

    def key(self, step_id: str) -> str:
        """What an approval of this check is tied to: if any of it changes, it is new.
        That includes its finding identities, so the same text with a different finding
        (another file, tool version or policy) is a new warning. A check without
        identities (runs from before them) keeps the key it always had."""
        data: list[Any] = [step_id, self.name, self.status.value, self.detail, self.items]
        data.append(self.routine)
        if self.tensor_findings:
            data.append([f.model_dump() for f in self.tensor_findings])
        if self.findings:
            data.append(self.identities())
        return hashlib.sha256(json.dumps(data).encode()).hexdigest()


class Step(_Model):
    id: StepId
    status: Status = Status.PENDING
    checks: list[Check] = Field(default_factory=list)

    def finish(self) -> Status:
        """Set the step's status from its checks: failed > skipped > warning > passed.
        A failed or warned check its step gave no reason gets one now (reason_for), so
        every check a step finishes with has one and none is read from words later."""
        for check in self.checks:
            if check.reason is None:
                check.reason = reason_for(check.name, check.status, check.detail, check.routine)
        statuses = {check.status for check in self.checks}
        for status in (Status.FAILED, Status.SKIPPED, Status.WARNING):
            if status in statuses:
                self.status = status
                break
        else:
            unfinished = statuses - {Status.PASSED}
            self.status = Status.RUNNING if unfinished else Status.PASSED
        return self.status


class Approval(_Model):
    by: str
    at: datetime
    reason: str
    # The warnings this approval covers, by Check.key, and their step/check labels. A
    # warning that changes gets a new key, which no earlier approval covers.
    covers: list[str] = Field(default_factory=list)
    checks: list[str] = Field(default_factory=list)
    # RunState.warnings_digest when it was given. An approval from before per-warning
    # sign-off has no ``covers`` and counts for every warning while this still matches.
    warnings_digest: str = ""
    # The finding identities of the warnings it covers, when they had any.
    findings: list[str] = Field(default_factory=list)
    # In team mode (approvals.keys), the approver's Ed25519 signature over
    # approver_keys.statement(). Without it, or if it does not verify, the approval does
    # not count there.
    signature: str = ""

    def covers_check(self, key: str, digest: str) -> bool:
        if self.covers:
            return key in self.covers
        return bool(self.warnings_digest) and self.warnings_digest == digest


class Rejection(_Model):
    """A person's decision that this run is never promoted. It cannot be undone."""

    by: str
    at: datetime
    reason: str
    revision: int | None = None
    findings_digest: str = ""
    signature: str = ""


class BaseRef(_Model):
    """A base model the model card names, pinned at resolve time and judged by policy.
    Only a trusted base is ever used as a reference."""

    named: str  # as the model card names it
    repo_id: str = ""  # as the Hub returned it (after any redirect); empty if not found
    commit: str = ""
    trusted: bool = False
    reason: str = ""  # why it is trusted, or why not


class AdapterBase(_Model):
    """The base model a PEFT adapter names, pinned to a commit at resolve time."""

    config: str  # the adapter_config.json that names it
    repo_id: str
    revision: str  # what the adapter (or the model card) asked for
    commit: str
    trusted: bool = False  # by policy; only a trusted base is compared with


class Source(_Model):
    repo_id: str
    requested_revision: str
    url: str
    commit: str | None = None
    gated: bool = False
    private: bool = False
    base_models: list[str] = Field(default_factory=list)
    adapter_bases: list[AdapterBase] = Field(default_factory=list)
    bases: list[BaseRef] = Field(default_factory=list)

    def trusted_bases(self) -> list[tuple[str, str]]:
        """(repo, commit) of every trusted base, pinned adapter bases first, no repeats
        and never the model itself."""
        found = [(b.repo_id, b.commit) for b in self.adapter_bases if b.trusted]
        found += [(b.repo_id, b.commit) for b in self.bases if b.trusted]
        seen: set[str] = set()
        out = []
        for repo, commit in found:
            if not repo or not commit or repo.lower() in seen:
                continue
            if repo.lower() == self.repo_id.lower():
                continue
            seen.add(repo.lower())
            out.append((repo, commit))
        return out


class PinnedFile(_Model):
    """A file in the pinned commit, as the Hub listed it at resolve time."""

    path: str
    size: int
    blob_id: str
    sha256: str | None = None  # LFS files only; others are checked by blob_id
    kind: str  # a weight format, data, docs, code, or the runtime of a left-out file
    left_out: bool = False
    downloaded: bool = False
    scanned_by: list[str] = Field(default_factory=list)  # checks that covered the file


class TemplateRecord(_Model):
    """A chat template the model holds, and how the template step judged it."""

    name: str
    sources: list[str]  # file#name, or gguf-file#name
    sha256: str
    verdict: str  # base, family, allowlist, new, or failed
    detail: str = ""


class RebuiltFile(_Model):
    """A weight file Lazaret wrote in the rebuild step, under quarantine ``rebuilt/``."""

    path: str
    source: str  # the original file; empty for a shard index Lazaret wrote
    format: str  # safetensors or gguf
    size: int
    sha256: str
    tensors: int = 0
    tensor_digest: str = ""  # sha256 over every tensor's name, dtype, shape and hash
    # Every pinned file it was made from: an ONNX model and its external data both come
    # from the model and all of its old external data. Empty in older runs: ``source``.
    inputs: list[str] = Field(default_factory=list)


class ExecutedImage(_Model):
    role: str  # worker, serving, harness (beside a GGUF model container)
    ref: str  # as configured, with its digest when pinned
    digest: str = ""  # sha256 hex, when the reference pins one


def image_digest(ref: str) -> str:
    """The sha256 hex an image reference pins (``name@sha256:...``), else empty."""
    found = re.search(r"@sha256:([0-9a-f]{64})$", ref)
    return found.group(1) if found else ""


class Execution(_Model):
    """What a step actually ran, recorded when it ran, so provenance never has to read it
    back from the config at promote time (which may have changed since).

    ``status``: ``executed`` (it ran to the end), ``failed`` (it was attempted and did not
    finish: a setup problem, a service error), ``inapplicable`` (it could not apply to this
    model, and ran nothing), or ``not-run`` (it was not attempted: an earlier problem, or
    a rule, stopped it). A setting in the config is never an execution. Never the GPU
    rental provider: ``machine`` says only ``local`` or ``rented``."""

    step: str
    status: Literal["executed", "failed", "inapplicable", "not-run"]
    at: datetime
    machine: str = ""
    sandbox: str = ""  # the sandbox provider, for sandboxed steps
    images: list[ExecutedImage] = Field(default_factory=list)
    tools: dict[str, str] = Field(default_factory=dict)  # name -> version or setting
    policy: str = ""  # lazaret_ml.findings.policy_digest
    inputs: dict[str, str] = Field(default_factory=dict)  # path -> sha256 it ran on
    # Files of the promoted set it did not read, and why (a GGUF beside safetensors).
    not_covered: dict[str, str] = Field(default_factory=dict)
    detail: str = ""


class Reservation(_Model):
    """The right to publish this run, taken at one moment against one revision and one
    set of decisions. From then on no approval or rejection is accepted."""

    id: str
    at: datetime
    revision: int
    decisions: int  # how many decisions the log held when it was taken
    approvals: list[str] = Field(default_factory=list)  # Approval ids it relied on


class Promotion(_Model):
    """Where the run was promoted, and the hashes of what vouches for it."""

    location: str
    at: datetime
    manifest_sha256: str
    signature_sha256: str
    files: int


class PublicationPlan(_Model):
    """What promotion uploads, fixed before its first write: every object's key and
    SHA-256 and the order they go up in. It lives in run state, so the run's MAC covers
    it, and the files it names stay in the run's ``promote`` folder. A retry uploads
    exactly these, so an interrupted promotion can always be finished."""

    objects: dict[str, str]  # key under <repo>/<commit>/ -> sha256
    order: list[str]
    files: int
    created_at: datetime


class AbandonedPublication(_Model):
    """An attempt the operator gave up on (``promote --new-attempt``) because signed files
    it had not uploaded were lost. Its objects already in the bucket were kept and reused;
    nothing of it was rebuilt and presented as the original."""

    plan: PublicationPlan
    at: datetime
    lost: list[str]
    kept: list[str]


class RunState(_Model):
    schema_version: int = SCHEMA_VERSION
    run_id: str
    created_at: datetime
    updated_at: datetime
    lazaret_version: str
    mode: Mode
    skipped: list[StepId] = Field(default_factory=list)
    source: Source
    steps: list[Step]
    approvals: list[Approval] = Field(default_factory=list)
    rejected: Rejection | None = None
    stopped: str | None = None
    # Other runtimes' copies of the weights: never promoted. Downloaded only to be
    # scanned, when the scan settings allow it.
    excluded_files: list[str] = Field(default_factory=list)
    files: list[PinnedFile] = Field(default_factory=list)
    scanners: dict[str, str] = Field(default_factory=dict)  # name -> version used
    templates: list[TemplateRecord] = Field(default_factory=list)
    rebuilt: list[RebuiltFile] = Field(default_factory=list)
    executions: dict[str, Execution] = Field(default_factory=dict)  # step id -> record
    publication: PublicationPlan | None = None
    abandoned_publications: list[AbandonedPublication] = Field(default_factory=list)
    # Downloaded files the rebuild replaced or made redundant: never promoted.
    dropped: dict[str, str] = Field(default_factory=dict)  # path -> reason
    promoted: Promotion | None = None
    # Read from the decision log, never saved with the state.
    reservation: Reservation | None = Field(default=None, exclude=True)
    _revision: int | None = PrivateAttr(default=None)

    @property
    def revision(self) -> int | None:
        """The revision of run.json this copy was read at or last saved as."""
        return self._revision

    def step(self, step_id: StepId) -> Step:
        for step in self.steps:
            if step.id == step_id:
                return step
        raise KeyError(step_id)

    def warnings(self) -> list[tuple[StepId, Check]]:
        return [
            (step.id, check)
            for step in self.steps
            for check in step.checks
            if check.status is Status.WARNING
        ]

    def warnings_digest(self) -> str:
        """A digest of every warning (step, check and detail), for the manifest. Approvals
        from before per-warning sign-off are tied to it."""
        items = sorted(
            [step_id, check.name, check.detail] + ([check.identities()] if check.findings else [])
            for step_id, check in self.warnings()
        )
        return hashlib.sha256(json.dumps(items).encode()).hexdigest()

    def sign_off(
        self,
        by: str,
        reason: str,
        now: datetime | None = None,
        *,
        warnings: Sequence[tuple[StepId, Check]] | None = None,
    ) -> Approval:
        """Record an approval of these warnings (all of them by default) as they are now."""
        chosen = self.warnings() if warnings is None else list(warnings)
        approval = Approval(
            by=by,
            at=now or datetime.now(UTC),
            reason=reason,
            covers=[check.key(step_id) for step_id, check in chosen],
            checks=[check.label(step_id) for step_id, check in chosen],
            warnings_digest=self.warnings_digest(),
            findings=sorted({f for _, check in chosen for f in check.findings}),
        )
        self.approvals.append(approval)
        return approval

    def approval_counts(self, approval: Approval, keys: Mapping[str, str] | None) -> bool:
        """Whether an approval is genuine for the mode: always without keys (single
        operator); with keys, only with a valid signature by the approver's own key."""
        if not keys:
            return True
        from lazaret_ml.approver_keys import verify

        public = {k.strip().lower(): v for k, v in keys.items()}.get(approval.by.strip().lower())
        return public is not None and verify(self, approval, public)

    def approvers_of(
        self,
        step_id: StepId,
        check: Check,
        approvers: Sequence[str],
        keys: Mapping[str, str] | None = None,
    ) -> list[str]:
        """The distinct listed people whose approval covers this warning as it is now. With
        ``keys`` (team mode), only approvals signed by the approver's own key count."""
        allowed = {a.strip().lower() for a in approvers}
        key, digest = check.key(step_id), self.warnings_digest()
        counted: list[str] = []
        for approval in self.approvals:
            who = approval.by.strip().lower()
            if (
                who in allowed
                and who not in counted
                and approval.covers_check(key, digest)
                and self.approval_counts(approval, keys)
            ):
                counted.append(who)
        return counted

    def counted_approvers(
        self, approvers: Sequence[str], keys: Mapping[str, str] | None = None
    ) -> list[str]:
        """The distinct listed people who have signed off every current warning. Not the
        gate's rule, which counts each warning on its own (:meth:`unsigned`)."""
        warnings = self.warnings()
        if not warnings:
            return []
        sets = [
            set(self.approvers_of(step_id, check, approvers, keys)) for step_id, check in warnings
        ]
        everyone = set.intersection(*sets)
        return [a.strip().lower() for a in approvers if a.strip().lower() in everyone]

    def unsigned(
        self,
        required_approvals: int,
        approvers: Sequence[str],
        keys: Mapping[str, str] | None = None,
    ) -> list[tuple[StepId, Check, int]]:
        """Warnings with fewer than ``required_approvals`` approvers, with their count."""
        short = []
        for step_id, check in self.warnings():
            count = len(self.approvers_of(step_id, check, approvers, keys))
            if count < required_approvals:
                short.append((step_id, check, count))
        return short

    def review_progress(
        self,
        required_approvals: int,
        approvers: Sequence[str],
        keys: Mapping[str, str] | None = None,
    ) -> dict[str, Any]:
        """How far sign-off is, by the same rule the gate uses (:meth:`unsigned`): each
        warning needs ``required_approvals`` listed people, not necessarily the same ones
        for every warning. Shown by the UI and ``status --json`` so neither works it out
        another way."""
        warnings = self.warnings()
        short = self.unsigned(required_approvals, approvers, keys)
        return {
            "mode": "team" if keys else "single-operator",
            "required": required_approvals,
            "warnings": len(warnings),
            "signed_off": len(warnings) - len(short),
            "complete": bool(warnings) and not short,
            "short": [
                {"label": check.label(step_id), "approvals": count}
                for step_id, check, count in short
            ],
        }

    def promotion_blockers(
        self,
        required_approvals: int = 1,
        approvers: Sequence[str] = (),
        keys: Mapping[str, str] | None = None,
    ) -> list[str]:
        """Reasons this run cannot be promoted. Empty means nothing blocks it.

        Testing mode and skipped steps or checks always block, whatever else passed.
        Each warning blocks until ``required_approvals`` distinct people from ``approvers``
        have signed it off as it is now.
        """
        ok = {Status.PASSED, Status.WARNING}
        blockers: list[str] = []
        if self.mode is Mode.TESTING:
            blockers.append("run is in testing mode")
        if self.rejected is not None:
            blockers.append(f"rejected by {self.rejected.by}: {self.rejected.reason}")
        if self.stopped is not None:
            blockers.append(f"run stopped: {self.stopped}")
        if self.source.commit is None:
            blockers.append("no pinned commit")
        for step in self.steps:
            if step.id == "promote":
                continue
            if step.status not in ok:
                blockers.append(f"step {step.id} is {step.status.value}")
            for check in step.checks:
                if check.status not in ok:
                    blockers.append(f"check {step.id}/{check.name} is {check.status.value}")
        short = self.unsigned(required_approvals, approvers, keys)
        if short:
            listed = ", ".join(
                f"{check.label(step_id)} ({count}/{required_approvals})"
                for step_id, check, count in short
            )
            note = "; no approvers are configured" if not approvers else ""
            blockers.append(f"{len(short)} warning(s) need sign-off: {listed}" + note)
        return blockers

    def only_waiting(self) -> bool:
        """True when nothing has gone wrong: every step and check before promote passed,
        warned or is still pending. Then a blocked promotion means "not yet", not "no".
        """
        if self.mode is Mode.TESTING or self.rejected is not None or self.stopped is not None:
            return False
        if self.source.commit is None:
            return False
        fine = {Status.PASSED, Status.WARNING, Status.PENDING}
        return all(
            step.status in fine and all(check.status in fine for check in step.checks)
            for step in self.steps
            if step.id != "promote"
        )


def new_run(
    ref: ModelRef,
    mode: Mode = Mode.NORMAL,
    skip: list[StepId] | None = None,
    now: datetime | None = None,
) -> RunState:
    skip = list(dict.fromkeys(skip or []))
    if skip and mode is not Mode.TESTING:
        raise RunStateError("steps can only be skipped in testing mode")
    for step_id in skip:
        if step_id not in SKIPPABLE:
            raise RunStateError(f"step {step_id} cannot be skipped")

    now = now or datetime.now(UTC)
    return RunState(
        run_id=_new_run_id(now),
        created_at=now,
        updated_at=now,
        lazaret_version=__version__,
        mode=mode,
        skipped=skip,
        source=Source(repo_id=ref.repo_id, requested_revision=ref.revision, url=ref.url),
        steps=[
            Step(id=step_id, status=Status.SKIPPED if step_id in skip else Status.PENDING)
            for step_id in STEP_IDS
        ],
    )


# Run state is signed with an HMAC when a key is set, so that promotion can tell a run.json
# written by Lazaret from one changed afterwards.
MAC_FILE = "run.json.hmac"
STATE_KEY_NAME = "LAZARET_STATE_KEY"
MIN_STATE_KEY = 32


def decision_id(kind: str, data: dict[str, Any]) -> str:
    """A stable id for a decision: the hash of what it says."""
    return hashlib.sha256(_canonical({"kind": kind, "data": data})).hexdigest()


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


class RunStore:
    def __init__(self, root: Path, key: str | None = None) -> None:
        self.root = root
        self._key = key.encode() if key else None

    @property
    def keyed(self) -> bool:
        return self._key is not None

    def _mac(self, data: bytes) -> str:
        if self._key is None:
            raise RunStateError("no state key")
        return hmac.new(self._key, data, hashlib.sha256).hexdigest()

    def path(self, run_id: str) -> Path:
        if not _RUN_ID.fullmatch(run_id):
            raise RunStateError(f"not a valid run id: {run_id!r}")
        return self.root / run_id / RUN_FILE

    # Locking

    @contextlib.contextmanager
    def lock(self, run_id: str) -> Iterator[None]:
        """Hold the run's lock: only for one read-check-write, never for a long job.

        Every read and write of a run's files happens under it, so a reader always sees
        the state, the decision log and its head as one writer left them. It is not
        reentrant: code that holds it calls the ``_locked`` readers, never :meth:`load`."""
        folder = self.path(run_id).parent
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / LOCK_FILE
        held = _held_locks()
        key = str(path.resolve())
        if key in held:
            raise RunStateError(f"internal error: the lock of run {run_id} is already held")
        held.add(key)
        try:
            with _FileLock(path):
                yield
        finally:
            held.discard(key)

    # Pipeline state

    def save(self, run: RunState) -> Path:
        """Write the pipeline state atomically, with its MAC in the same file.

        Refused with :class:`StaleRunError` if another process saved since this copy was
        read. Decisions this copy made in memory (approvals, a rejection) are added to
        the decision log first; decisions it does not know about are kept, never undone.
        """
        path = self.path(run.run_id)
        with self.lock(run.run_id):
            current = self._read_revision(path)
            if run.revision != current:
                raise StaleRunError(
                    f"run {run.run_id} was saved by another process (revision {current}, "
                    f"this copy has {run.revision}); its results were not written"
                )
            log = self._read_log(run.run_id, require_mac=False)
            self._append_new_decisions(run, log)
            run.updated_at = datetime.now(UTC)
            revision = (current or 0) + 1
            state = json.loads(
                run.model_dump_json(exclude={"approvals", "rejected", "reservation"})
            )
            state["revision"] = revision
            state["mac"] = self._mac(_canonical(state)) if self._key is not None else None
            _write_atomic(path, (json.dumps(state, indent=2) + "\n").encode())
            (path.parent / MAC_FILE).unlink(missing_ok=True)  # the old, separate MAC
            run._revision = revision
            self._apply_log(run, self._read_log(run.run_id, require_mac=False), legacy=None)
        return path

    def _read_revision(self, path: Path) -> int | None:
        try:
            data = json.loads(path.read_bytes())
        except FileNotFoundError:
            return None
        except ValueError as exc:
            raise RunStateError(f"run state in {path} is not JSON: {exc}") from None
        if not isinstance(data, dict):
            raise RunStateError(f"run state in {path} is not an object")
        revision = data.get("revision")
        return revision if isinstance(revision, int) else 0  # 0: saved before revisions

    def load(self, run_id: str, require_mac: bool = False) -> RunState:
        """Read a run and its decisions, under the run's lock. With a key, a MAC that does
        not match is an error; with ``require_mac``, so is a missing key or MAC."""
        self.path(run_id)  # a bad run id is refused before any folder is made
        if not self.path(run_id).is_file():
            raise RunStateError(f"no run {run_id} in {self.root}")
        with self.lock(run_id):
            return self._load_locked(run_id, require_mac)

    def _load_locked(
        self, run_id: str, require_mac: bool, log: list[dict[str, Any]] | None = None
    ) -> RunState:
        """:meth:`load` for a caller that holds the lock, with the log it already read."""
        path = self.path(run_id)
        try:
            raw = path.read_bytes()
        except FileNotFoundError:
            raise RunStateError(f"no run {run_id} in {self.root}") from None
        try:
            data = json.loads(raw)
        except ValueError:
            data = None
        if isinstance(data, dict) and "revision" in data:
            state, revision = self._check_envelope(run_id, data, require_mac)
        else:  # saved before revisions: run.json plus a separate run.json.hmac
            self._check_legacy_mac(run_id, path, raw, require_mac)
            state, revision = data, 0
        try:
            run = RunState.model_validate(state)
        except ValidationError as exc:
            raise RunStateError(
                f"run state for {run_id} is invalid: {exc.error_count()} errors"
            ) from None
        if run.run_id != run_id:
            raise RunStateError(f"run state in {path} belongs to {run.run_id}")
        run._revision = revision
        legacy = (list(run.approvals), run.rejected)
        if log is None:
            log = self._read_log(run_id, require_mac)
        self._apply_log(run, log, legacy=legacy)
        return run

    def _check_envelope(
        self, run_id: str, data: dict[str, Any], require_mac: bool
    ) -> tuple[dict[str, Any], int]:
        mac = data.pop("mac", None)
        revision = data.pop("revision")
        if not isinstance(revision, int) or revision < 1:
            raise RunStateError(f"run state for {run_id} has no valid revision")
        if self._key is None:
            if require_mac:
                raise RunStateError(
                    f"setup: {STATE_KEY_NAME} is not set, so run state cannot be checked"
                )
        elif not isinstance(mac, str):
            if require_mac:
                raise RunStateError(
                    f"run state for {run_id} has no MAC; it was saved without {STATE_KEY_NAME}"
                )
        else:
            signed = dict(data, revision=revision)
            if not hmac.compare_digest(mac, self._mac(_canonical(signed))):
                raise RunStateError(
                    f"run state for {run_id} was changed outside Lazaret (MAC does not match)"
                )
        return data, revision

    def _check_legacy_mac(self, run_id: str, path: Path, data: bytes, require_mac: bool) -> None:
        if self._key is None:
            if require_mac:
                raise RunStateError(
                    f"setup: {STATE_KEY_NAME} is not set, so run state cannot be checked"
                )
            return
        try:
            stored = (path.parent / MAC_FILE).read_text(encoding="utf-8").strip()
        except FileNotFoundError:
            if require_mac:
                raise RunStateError(
                    f"run state for {run_id} has no MAC; it was saved without {STATE_KEY_NAME}"
                ) from None
            return
        if not hmac.compare_digest(stored, self._mac(data)):
            raise RunStateError(
                f"run state for {run_id} was changed outside Lazaret (MAC does not match)"
            )

    # Decisions

    def _read_log(self, run_id: str, require_mac: bool) -> list[dict[str, Any]]:
        """Every decision entry, checked: the hash chain, each MAC, and the head. The
        caller holds the lock. The head is read before the log: the log is written first,
        so it can only be ahead of the head (a crash between the two), never behind."""
        folder = self.path(run_id).parent
        try:
            head_raw: bytes | None = (folder / HEAD_FILE).read_bytes()
        except FileNotFoundError:
            head_raw = None
        try:
            lines = (folder / DECISIONS_FILE).read_bytes().splitlines()
        except FileNotFoundError:
            lines = []
        entries: list[dict[str, Any]] = []
        prev = ""
        for number, line in enumerate(lines, 1):
            if not line.strip():
                continue
            try:
                entry = json.loads(line)
            except ValueError:
                if number == len(lines):
                    break  # a crash cut the last line short before its head was written
                raise RunStateError(
                    f"decision log of {run_id} is damaged at line {number}"
                ) from None
            if not isinstance(entry, dict) or entry.get("prev") != prev:
                raise RunStateError(f"decision log of {run_id} was changed at line {number}")
            if entry.get("seq") != len(entries) + 1:
                raise RunStateError(f"decision log of {run_id} is out of order at line {number}")
            self._check_entry_mac(run_id, entry, number, require_mac)
            entries.append(entry)
            prev = hashlib.sha256(line).hexdigest()
        self._check_head(run_id, head_raw, entries, lines, require_mac)
        return entries

    def _check_entry_mac(
        self, run_id: str, entry: dict[str, Any], number: int, require_mac: bool
    ) -> None:
        mac = entry.get("mac")
        if self._key is None:
            if require_mac:
                raise RunStateError(
                    f"setup: {STATE_KEY_NAME} is not set, so decisions cannot be checked"
                )
            return
        if not isinstance(mac, str):
            if require_mac:
                raise RunStateError(f"decision {number} of {run_id} has no MAC")
            return
        body = {k: v for k, v in entry.items() if k != "mac"}
        if not hmac.compare_digest(mac, self._mac(_canonical(body))):
            raise RunStateError(f"decision {number} of {run_id} was changed outside Lazaret")

    def _check_head(
        self,
        run_id: str,
        head_raw: bytes | None,
        entries: list[dict[str, Any]],
        lines: list[bytes],
        require_mac: bool,
    ) -> None:
        """The head is written (at 0) before the first entry, so a log with entries and no
        head was cut down or had its head removed: an error, never "no decisions"."""
        if head_raw is None:
            if entries and self._key is not None and require_mac:
                raise RunStateError(f"decision log of {run_id} has no head")
            return
        try:
            head = json.loads(head_raw)
        except ValueError:
            raise RunStateError(f"decision head of {run_id} is damaged") from None
        seq = head.get("seq") if isinstance(head, dict) else None
        if not isinstance(seq, int) or seq < 0:
            raise RunStateError(f"decision head of {run_id} is damaged")
        if self._key is not None and isinstance(head.get("mac"), str):
            body = {"seq": seq, "hash": head.get("hash")}
            if not hmac.compare_digest(head["mac"], self._mac(_canonical(body))):
                raise RunStateError(f"decision head of {run_id} was changed outside Lazaret")
        elif self._key is not None and require_mac:
            raise RunStateError(f"decision head of {run_id} has no MAC")
        if seq > len(entries):
            raise RunStateError(
                f"decision log of {run_id} lost entries: the head names {seq}, "
                f"the log holds {len(entries)}"
            )
        if seq < len(entries) - 1:
            raise RunStateError(f"decision head of {run_id} is more than one entry behind the log")
        if seq:
            line = [ln for ln in lines if ln.strip()][seq - 1]
            if head.get("hash") != hashlib.sha256(line).hexdigest():
                raise RunStateError(f"decision log of {run_id} was changed before its head")

    def _append(
        self, run_id: str, log: list[dict[str, Any]], kind: str, data: dict[str, Any]
    ) -> dict[str, Any]:
        """Add one entry to the log and move the head. The caller holds the lock.

        Order, for crash safety: the head at 0 before the very first entry; the entry,
        flushed to disk; then the head moved onto it. A crash leaves the log at most one
        entry ahead of the head, which reads as that entry having been made."""
        folder = self.path(run_id).parent
        log_path = folder / DECISIONS_FILE
        head_path = folder / HEAD_FILE
        if not log and not head_path.exists():
            self._write_head(head_path, 0, "")
        prev = ""
        if log:
            raw = [ln for ln in log_path.read_bytes().splitlines() if ln.strip()]
            prev = hashlib.sha256(raw[len(log) - 1]).hexdigest()
            if len(raw) > len(log):  # a torn last line from a crash: drop it
                _write_atomic(log_path, b"".join(ln + b"\n" for ln in raw[: len(log)]))
        entry: dict[str, Any] = {
            "seq": len(log) + 1,
            "prev": prev,
            "kind": kind,
            "id": decision_id(kind, data),
            "data": data,
        }
        entry["mac"] = self._mac(_canonical(entry)) if self._key is not None else None
        line = json.dumps(entry, sort_keys=True, separators=(",", ":")).encode()
        with log_path.open("ab") as handle:
            handle.write(line + b"\n")
            handle.flush()
            os.fsync(handle.fileno())
        self._write_head(head_path, entry["seq"], hashlib.sha256(line).hexdigest())
        log.append(entry)
        return entry

    def _write_head(self, path: Path, seq: int, digest: str) -> None:
        head: dict[str, Any] = {"seq": seq, "hash": digest}
        head["mac"] = self._mac(_canonical(head)) if self._key is not None else None
        _write_atomic(path, (json.dumps(head) + "\n").encode())

    @staticmethod
    def _decisions(
        log: list[dict[str, Any]],
    ) -> tuple[list[Approval], Rejection | None, Reservation | None, bool]:
        approvals: list[Approval] = []
        rejected: Rejection | None = None
        reservation: Reservation | None = None
        published = False
        for entry in log:
            kind, data = entry.get("kind"), entry.get("data")
            if not isinstance(data, dict):
                continue
            if kind == "approval":
                approvals.append(Approval.model_validate(data))
            elif kind == "rejection" and rejected is None:
                rejected = Rejection.model_validate(data)
            elif kind == "reserve":
                reservation = Reservation.model_validate(data)
            elif kind == "release":
                reservation = None
            elif kind == "published":
                published = True
        return approvals, rejected, reservation, published

    def _apply_log(
        self,
        run: RunState,
        log: list[dict[str, Any]],
        legacy: tuple[list[Approval], Rejection | None] | None,
    ) -> None:
        """Set the run's decisions from the log. Decisions saved in run.json before the
        log existed are kept until the next save moves them into it."""
        approvals, rejected, reservation, _ = self._decisions(log)
        if legacy is not None:
            known = {decision_id("approval", a.model_dump(mode="json")) for a in approvals}
            old_approvals, old_rejected = legacy
            approvals = [
                a
                for a in old_approvals
                if decision_id("approval", a.model_dump(mode="json")) not in known
            ] + approvals
            rejected = rejected or old_rejected
        run.approvals = approvals
        run.rejected = rejected
        run.reservation = reservation

    def _append_new_decisions(self, run: RunState, log: list[dict[str, Any]]) -> None:
        """Log the decisions this copy holds that the log does not, so a decision made in
        memory is kept. Refused once publication is reserved or the run is rejected."""
        _, rejected, _, _ = self._decisions(log)
        known = {e.get("id") for e in log}
        new = [
            ("approval", a.model_dump(mode="json"))
            for a in run.approvals
            if decision_id("approval", a.model_dump(mode="json")) not in known
        ]
        if run.rejected is not None and rejected is None:
            new.append(("rejection", run.rejected.model_dump(mode="json")))
        if not new:
            return
        self._refuse_if_closed(run.run_id, log, run.promoted is not None)
        for kind, data in new:
            self._append(run.run_id, log, kind, data)

    def _refuse_if_closed(self, run_id: str, log: list[dict[str, Any]], promoted: bool) -> None:
        _, rejected, reservation, published = self._decisions(log)
        if promoted or published:
            raise DecisionRefused("this run is already promoted")
        if rejected is not None:
            raise DecisionRefused(f"this run was rejected by {rejected.by}")
        if reservation is not None:
            raise DecisionRefused(
                f"publication of this run started at {reservation.at:%Y-%m-%d %H:%M:%S} UTC; "
                "it can no longer be approved or rejected"
            )

    def decide(
        self,
        run_id: str,
        kind: Literal["approval", "rejection"],
        make: Callable[[RunState], dict[str, Any]],
    ) -> RunState:
        """Record one decision in a single critical section: read the run and its log,
        refuse a run that is promoted, rejected or publishing, build the decision from
        that same snapshot (``make`` may refuse by raising), append it, read back."""
        with self.lock(run_id):
            log = self._read_log(run_id, require_mac=True)
            run = self._load_locked(run_id, require_mac=True, log=list(log))
            self._refuse_if_closed(run_id, log, run.promoted is not None)
            # Older snapshots can contain a rejection outside the decision log.
            if run.rejected is not None:
                raise DecisionRefused(f"this run was rejected by {run.rejected.by}")
            data = make(run)
            self._append(run_id, log, kind, data)
            return self._load_locked(run_id, require_mac=True, log=list(log))

    # Publication

    def reserve_publication(
        self,
        run: RunState,
        required: int,
        approvers: Sequence[str],
        now: datetime | None = None,
        keys: Mapping[str, str] | None = None,
    ) -> tuple[Reservation | None, list[str]]:
        """Take the right to publish, or say why not. Under the lock: the run's decisions
        are read again, the saved state must be the revision this copy holds, and nothing
        may block promotion. A reservation already taken (an earlier attempt that did not
        finish) is reused. From the moment it is logged, decisions are refused."""
        with self.lock(run.run_id):
            current = self._read_revision(self.path(run.run_id))
            if run.revision != current:
                raise StaleRunError(
                    f"run {run.run_id} was saved by another process (revision {current}, "
                    f"this copy has {run.revision}); read it again before promoting"
                )
            log = self._read_log(run.run_id, require_mac=True)
            self._apply_log(run, log, legacy=(list(run.approvals), run.rejected))
            if run.reservation is not None:
                return run.reservation, []
            blockers = run.promotion_blockers(required, approvers, keys)
            if blockers:
                return None, blockers
            counted = {
                a for sid, c in run.warnings() for a in run.approvers_of(sid, c, approvers, keys)
            }
            data = Reservation(
                id=uuid.uuid4().hex,
                at=now or datetime.now(UTC),
                revision=current or 0,
                decisions=len(log),
                approvals=[
                    decision_id("approval", a.model_dump(mode="json"))
                    for a in run.approvals
                    if a.by.strip().lower() in counted
                ],
            ).model_dump(mode="json")
            self._append(run.run_id, log, "reserve", data)
            run.reservation = Reservation.model_validate(data)
            return run.reservation, []

    def release_publication(self, run: RunState, reason: str) -> None:
        """Give the reservation back after an attempt that wrote nothing, so the run can
        be decided on again."""
        with self.lock(run.run_id):
            log = self._read_log(run.run_id, require_mac=True)
            _, _, reservation, published = self._decisions(log)
            if reservation is None or published:
                return
            self._append(run.run_id, log, "release", {"id": reservation.id, "reason": reason})
            run.reservation = None

    def mark_published(self, run: RunState) -> None:
        with self.lock(run.run_id):
            log = self._read_log(run.run_id, require_mac=True)
            _, _, reservation, published = self._decisions(log)
            if not published:
                self._append(
                    run.run_id, log, "published", {"id": reservation.id if reservation else ""}
                )

    def list_ids(self) -> list[str]:
        if not self.root.is_dir():
            return []
        return sorted(
            p.name
            for p in self.root.iterdir()
            if _RUN_ID.fullmatch(p.name) and (p / RUN_FILE).is_file()
        )


_HELD = threading.local()


def _held_locks() -> set[str]:
    """The run locks this thread holds, to refuse taking one twice (that would wait on
    itself until the timeout)."""
    held: set[str] | None = getattr(_HELD, "paths", None)
    if held is None:
        held = _HELD.paths = set()
    return held


class _FileLock:
    """An exclusive lock between processes on one file, for a short critical section."""

    def __init__(self, path: Path, timeout: float = LOCK_TIMEOUT) -> None:
        self.path = path
        self.timeout = timeout
        self._fd: int | None = None

    def __enter__(self) -> None:
        fd = os.open(self.path, os.O_RDWR | os.O_CREAT, 0o600)
        deadline = time.monotonic() + self.timeout
        while True:
            try:
                _lock_fd(fd)
                break
            except OSError:
                if time.monotonic() > deadline:
                    os.close(fd)
                    raise RunStateError(f"run is locked by another process: {self.path}") from None
                time.sleep(0.01)
        self._fd = fd

    def __exit__(self, *exc: object) -> None:
        fd, self._fd = self._fd, None
        if fd is not None:
            try:
                _unlock_fd(fd)
            finally:
                os.close(fd)


if sys.platform == "win32":
    import msvcrt

    def _lock_fd(fd: int) -> None:
        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)

    def _unlock_fd(fd: int) -> None:
        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)

else:
    import fcntl

    def _lock_fd(fd: int) -> None:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def _unlock_fd(fd: int) -> None:
        fcntl.flock(fd, fcntl.LOCK_UN)


def _write_atomic(path: Path, data: bytes) -> None:
    """Write a file atomically, so a crash never leaves half a file."""
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".run-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def _new_run_id(now: datetime) -> str:
    return f"{now.astimezone(UTC):%Y%m%dT%H%M%SZ}-{secrets.token_hex(4)}"

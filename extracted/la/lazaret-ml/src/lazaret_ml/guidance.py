"""What to do next with a run, and how to name one: shared by the CLI and the web UI.

Nothing here decides anything. It reads the same state as the gate and turns it into
the commands a person would run, so both front ends give the same advice."""

from __future__ import annotations

import importlib.util
import re
import shlex
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from lazaret_ml import cancel, decisions, run_log
from lazaret_ml.config import Config, Settings
from lazaret_ml.runs import (
    STATE_KEY_NAME,
    Check,
    Mode,
    Reason,
    RunState,
    RunStateError,
    RunStore,
    Status,
)

LATEST = "latest"
# Where a run can stand: what it is doing now, else its decision.
STATES = ("running", "interrupted", *decisions.DECISIONS, "unreadable")
_PART = re.compile(r"[0-9a-fTZ-]{4,}")
_FULL = re.compile(r"\d{8}T\d{6}Z-[0-9a-f]{8}")

NO_STATE_KEY = (
    f"{STATE_KEY_NAME} is not set, so this run can never be approved, rejected or promoted. "
    "Set it (32 or more random characters) before starting a run you want to keep."
)


@dataclass(frozen=True)
class NextStep:
    text: str
    command: str = ""


def short_id(run_id: str) -> str:
    """The random end of a run id, which every command accepts in place of the whole id."""
    return run_id.rsplit("-", 1)[-1]


def find_run(store: RunStore, text: str, *, allow_latest: bool = False) -> str:
    """The run id that ``text`` names: a whole id, or the start or end of just one.

    ``latest`` is only for commands that read: a run started by someone else in the
    meantime must never become the one that is approved, rejected or promoted."""
    if _FULL.fullmatch(text):
        return text
    if text == LATEST:
        if not allow_latest:
            raise RunStateError("name the run: `latest` only works with commands that read a run")
        ids = store.list_ids()
        if not ids:
            raise RunStateError(f"no runs in {store.root}; start one with `lazaret request`")
        return ids[-1]
    if not _PART.fullmatch(text):
        raise RunStateError(f"not a valid run id: {text!r}; `lazaret runs` lists them")
    found = [i for i in store.list_ids() if i.startswith(text) or i.endswith(text)]
    if not found:
        raise RunStateError(f"no run matches {text!r}; `lazaret runs` lists them")
    if len(found) > 1:
        shown = ", ".join(found[:4]) + (", ..." if len(found) > 4 else "")
        raise RunStateError(f"{text!r} matches {len(found)} runs: {shown}")
    return found[0]


def decision_problem(store: RunStore, run_id: str) -> str | None:
    """Why no decision on this run would be accepted, whoever makes it: its state cannot be
    authenticated. None when it can."""
    try:
        store.load(run_id, require_mac=True)
    except RunStateError as exc:
        return str(exc).removeprefix("setup: ")
    return None


def list_runs(
    store: RunStore, settings: Settings, limit: int, wanted: str | None = None
) -> tuple[list[dict[str, Any]], int]:
    """The newest ``limit`` runs in state ``wanted`` (any, if None), and how many older ones
    were not looked at. A run that cannot be read is listed as ``unreadable``."""
    rows: list[dict[str, Any]] = []
    ids = store.list_ids()[::-1]
    for seen, run_id in enumerate(ids):
        if len(rows) == limit:
            return rows, len(ids) - seen
        row: dict[str, Any] = {"run_id": run_id, "model": "?", "commit": None}
        created = datetime.strptime(run_id.split("-")[0], "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
        row["created_at"] = created.isoformat()
        try:
            run = store.load(run_id)
        except RunStateError as exc:
            row.update(state="unreadable", note=str(exc))
        else:
            state, note = standing(run, settings, run_log.activity(store.path(run_id).parent))
            row.update(model=run.source.repo_id, commit=run.source.commit, state=state, note=note)
        if wanted is None or row["state"] == wanted:
            rows.append(row)
    return rows, 0


def standing(
    run: RunState, settings: Settings, busy: dict[str, Any] | None = None
) -> tuple[str, str]:
    """One of STATES for a run, and a few words on why."""
    if busy and busy["alive"]:
        return "running", busy["step"]
    approvals = settings.config.approvals
    found = decisions.decision(run, approvals)
    if busy:
        return "interrupted", f"during {busy['step']}"
    if found == "stopped":
        return found, run.stopped or ""
    if found == "rejected" and run.rejected is not None:
        return found, f"by {run.rejected.by}: {run.rejected.reason}"
    if found == "needs-review":
        short = run.unsigned(approvals.required, approvals.approvers, approvals.keys)
        return found, f"{len(short)} warning(s): " + ", ".join(c.label(s) for s, c, _ in short)
    if found == "waiting":
        pending = [s.id for s in run.steps if s.status is Status.PENDING and s.id != "promote"]
        return found, f"to run: {', '.join(pending)}"
    if found == "failed":
        if run.mode is Mode.TESTING:
            return found, "testing mode, not promotable"
        return found, ", ".join(c.label(s) for s, c in failures(run))
    return found, ""


def is_note(check: Check) -> bool:
    """A passed check that still says something a reviewer should read: a finding recorded
    as a note, a comparison that could not be made, or tensors that were not looked at."""
    if check.status is not Status.PASSED:
        return False
    skipped = any(coverage.skipped for coverage in check.tensor_coverage.values())
    return skipped or check.detail.startswith(("note: ", "not applicable"))


def failures(run: RunState) -> list[tuple[str, Check]]:
    """The checks that failed on their own account, not because an earlier one did."""
    return [
        (step.id, check)
        for step in run.steps
        if step.id != "promote"
        for check in step.checks
        if check.status is Status.FAILED and check.why() is not Reason.NOT_RUN
    ]


def next_steps(
    run: RunState,
    settings: Settings,
    problem: str | None = None,
    program: str = "lazaret",
    busy: dict[str, Any] | None = None,
) -> list[NextStep]:
    """What to do about the run as it stands. ``problem`` is from decision_problem, and
    ``busy`` from run_log.activity."""
    if busy and busy["alive"]:
        return []
    approvals = settings.config.approvals
    found = decisions.decision(run, approvals)
    ref = short_id(run.run_id)
    again = f"{program} request {shlex.quote(run.source.repo_id)}"
    if run.source.commit:
        again += f" --revision {run.source.commit}"

    if busy and busy["command"] in ("gpu-test", "promote") and not problem:
        return [NextStep("Run it again", f"{program} {busy['command']} {ref}")]
    if busy:
        return [NextStep("An interrupted run cannot be resumed. Start again", again)]
    if found == "promoted":
        assert run.promoted is not None  # noqa: S101 - what "promoted" means
        where = shlex.quote(run.promoted.location)
        return [NextStep("Check the promoted copy", f"{program} verify {where}")]
    if found == "rejected":
        return []
    if run.mode is Mode.TESTING:
        return [NextStep("Testing runs are never promoted. For a real one", again)]
    if problem and found in ("promotable", "needs-review", "waiting"):
        return [
            NextStep(f"This run cannot be approved or promoted: {problem}"),
            NextStep(f"Set {STATE_KEY_NAME}, then start again", again),
        ]
    if found == "promotable":
        return [NextStep("Sign it and copy it to the trusted bucket", f"{program} promote {ref}")]
    if found == "needs-review":
        short = run.unsigned(approvals.required, approvals.approvers, approvals.keys)
        parts = [f"--check {check.label(step)}" for step, check, _ in short if not check.routine]
        if any(check.routine for _, check, _ in short):
            parts.append("--routine")
        named = " ".join(parts)
        return [
            NextStep("Read each warning", f"{program} checks {ref} --status warning"),
            NextStep(
                "Sign off the ones you accept",
                f'{program} approve {ref} {named} --reason "..." --by <you>',
            ),
        ]
    if found == "waiting":
        gpu = run.step("gpu-test").status is Status.PENDING
        others = [s.id for s in run.steps if s.status is Status.PENDING and s.id != "promote"]
        if gpu and others == ["gpu-test"]:
            first = (
                "Set gpu_test.provider in lazaret.yaml, then run the GPU test"
                if settings.config.gpu_test.provider == "none"
                else "Run the GPU test"
            )
            return [NextStep(first, f"{program} gpu-test {ref}")]
        return []
    if cancel.was_cancelled(run):
        return [NextStep("A cancelled run cannot be resumed. Start again", again)]
    # Failed or stopped: a setup problem can be fixed and run again, a finding cannot.
    failed = [check for _, check in failures(run)]
    steps = [NextStep("Read what failed", f"{program} checks {ref} --status failed")]
    if failed and all(check.why() is Reason.SETUP for check in failed):
        steps.append(NextStep("Fix the setup problem, then start again", again))
    return steps


def size(count: float) -> str:
    """Bytes for people."""
    for unit in ("B", "KiB", "MiB"):
        if count < 1024:
            return f"{count:.0f} {unit}" if unit == "B" else f"{count:.1f} {unit}"
        count /= 1024
    return f"{count:.2f} GiB"


def ago(then: datetime, now: datetime) -> str:
    seconds = max(0, int((now - then).total_seconds()))
    if seconds < 60:
        return "just now"
    if seconds < 3600:
        return f"{seconds // 60}m ago"
    if seconds < 86400:
        return f"{seconds // 3600}h ago"
    return f"{seconds // 86400}d ago"


def duration(seconds: float) -> str:
    whole = int(seconds)
    if whole < 60:
        return f"{whole}s"
    if whole < 3600:
        return f"{whole // 60}m {whole % 60:02d}s"
    return f"{whole // 3600}h {whole % 3600 // 60:02d}m"


def setup_warnings(config: Config) -> list[str]:
    """Setup that would fail a check partway through a run, worth saying before it starts."""
    found: list[str] = []
    provider = (config.review_model or "").partition("/")[0]
    if provider == "anthropic" and importlib.util.find_spec("anthropic") is None:
        found.append(
            "review_model uses anthropic, but the review extra is not installed "
            '(pip install "lazaret-ml[review]"): a model with Python files will fail its '
            "code review"
        )
    return found


def missing_keys(settings: Settings) -> list[str]:
    """Keys this config needs that are not set, and what fails without them."""
    config, secrets = settings.config, settings.secrets
    found: list[str] = []
    droplets = "digitalocean" in (config.sandbox.provider, config.gpu_test.provider)
    if droplets and not secrets.is_set("DIGITALOCEAN_TOKEN"):
        found.append("DIGITALOCEAN_TOKEN is not set, so no Droplet can be rented")
    storage = config.storage
    if storage.provider == "digitalocean" and storage.trusted_bucket.startswith("s3://"):
        names = ("SPACES_ACCESS_KEY_ID", "SPACES_SECRET_ACCESS_KEY")
        absent = [name for name in names if not secrets.is_set(name)]
        if absent:
            verb = "is" if len(absent) == 1 else "are"
            found.append(
                f"{' and '.join(absent)} {verb} not set, so the model cannot be stored in "
                f"{storage.trusted_bucket} and promotion will fail"
            )
    return found

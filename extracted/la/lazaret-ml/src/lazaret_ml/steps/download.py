"""Step 2: download the pinned files into quarantine, inside the sandbox.

Checks:

- ``sandbox``: the sandbox is set up and its self-test passes (gVisor, not root, no
  secrets, read-only root, no direct route out, proxy reaches only Hugging Face).
- ``download``: every file to be checked was fetched. Before anything is fetched, the
  total size is checked against ``download.max_total_gb`` and the free disk space; the
  detail says how much was fetched.
- ``hashes``: the host hashes each file again and compares it with the Hub's listing
  at the pinned commit: sha256 for large (LFS) files, the git blob id for the rest.
- ``files``: quarantine holds exactly the expected files: nothing extra, no links.
- ``egress``: every connection the download tried went to Hugging Face.
- ``activity``: what gVisor saw inside the download container: no programs started, no
  new processes, no connections except to the proxy, no writes outside quarantine, no
  reads of secrets. A monitor that saw nothing, dropped events or errored is blind, and
  blind is a fail.

The files are written and hashed, never parsed. A failure in any check is never a pass;
a sandbox that cannot be set up is a setup failure, and nothing falls back to the host.
"""

from __future__ import annotations

import hashlib
import os
import shutil
from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass, field
from functools import partial
from pathlib import Path
from typing import Any

from lazaret_ml import run_log
from lazaret_ml.checkpoints import CheckpointError, Checkpoints
from lazaret_ml.config import Config, Secrets
from lazaret_ml.hub.client import HubClient, HubError, resolve_url
from lazaret_ml.notes import note
from lazaret_ml.paths import linked_part
from lazaret_ml.runs import (
    Check,
    Fact,
    PinnedFile,
    Reason,
    RunState,
    Status,
    TensorCoverage,
    reason_for,
)
from lazaret_ml.sandbox.docker import Sandbox, SandboxSetupError, TaskOutput
from lazaret_ml.sandbox.monitor import MonitorReport, blind_reason, findings, summary
from lazaret_ml.steps.resolve import TRAINING_LOG_KIND
from lazaret_ml.tensor_findings import TensorFinding

FILES_DIR = "files"
CHECKS = ("sandbox", "download", "hashes", "files", "egress", "activity")
# What the self-test does on purpose. If the monitor did not see these, it is blind.
SELFTEST_PROBES = ("connect:169.254.169.254:80", "write:/etc/lazaret-selftest")
# Small files of gated models are fetched by the host, as bytes only, up to this size.
HOST_FETCH_MAX_BYTES = 10 * 1024 * 1024
GB = 1024**3
# Proxy log reasons that are network trouble rather than a refused destination.
NETWORK_TROUBLE = frozenset({"allowed", "cannot resolve", "cannot connect"})


SHOWN = 5


@dataclass
class _Outcome:
    status: Status
    detail: str
    # Every line. Kept with the check when the detail does not show them all, and always
    # for a warning: each line is one finding, which gets its own identity.
    items: list[str] = field(default_factory=list)
    routine: bool = False
    tensor_findings: list[TensorFinding] = field(default_factory=list, kw_only=True)
    # Why it failed or warned, when the detail alone does not say (see runs.reason_for).
    reason: Reason | None = None
    # Further independent facts with their own severity (runs.Fact).
    facts: list[Fact] = field(default_factory=list)
    tensor_coverage: dict[str, TensorCoverage] = field(default_factory=dict)

    def check(self, name: str) -> Check:
        shortened = any(item not in self.detail for item in self.items)
        keep_items = shortened or self.status is Status.WARNING or self.reason is Reason.COVERAGE
        items = list(self.items) if keep_items else []
        return Check(
            name=name,
            tensor_findings=self.tensor_findings,
            status=self.status,
            detail=self.detail,
            items=items,
            routine=self.routine,
            reason=self.reason or reason_for(name, self.status, self.detail, self.routine),
            facts=list(self.facts),
            tensor_coverage=self.tensor_coverage,
        )


def listed(lines: list[str], sep: str = "; ") -> str:
    """The first SHOWN lines, and how many more there are."""
    more = f" (+{len(lines) - SHOWN} more)" if len(lines) > SHOWN else ""
    return sep.join(lines[:SHOWN]) + more


def files_to_download(run: RunState, config: Config) -> tuple[list[PinnedFile], list[PinnedFile]]:
    """Files to fetch, and left-out files that are too large to scan."""
    wanted, not_scanned = [], []
    limit = config.scan.left_out_max_gb * GB
    for file in run.files:
        if file.kind in ("unsupported", TRAINING_LOG_KIND):
            continue
        if file.left_out and (not config.scan.left_out_files or file.size > limit):
            not_scanned.append(file)
            continue
        wanted.append(file)
    return wanted, not_scanned


def run_download(
    run: RunState,
    config: Config,
    secrets: Secrets,
    hub: HubClient,
    sandbox: Sandbox,
    quarantine: Path,
    *,
    checkpoints: Checkpoints | None = None,
) -> None:
    step = run.step("download")
    if step.status is Status.SKIPPED or run.stopped is not None or run.source.commit is None:
        return
    commit = run.source.commit
    step.status = Status.RUNNING
    step.checks = []
    results: dict[str, _Outcome] = {}

    def record(name: str, outcome: _Outcome) -> None:
        results[name] = outcome
        step.checks.append(outcome.check(name))

    def not_run(reason: str) -> None:
        for name in CHECKS:
            if name not in results:
                record(name, _Outcome(Status.FAILED, f"not run: {reason}", reason=Reason.NOT_RUN))
        step.finish()

    wanted, not_scanned = files_to_download(run, config)
    total = sum(f.size for f in wanted)
    if (
        run.source.gated
        or run.source.private
        or (checkpoints and not any(checkpoints.eligible(f) for f in wanted))
    ):
        checkpoints = None
    if checkpoints and config.download.disk_factor < 2:
        record("download", _Outcome(Status.FAILED, "checkpoints require download.disk_factor >= 2"))
        not_run("nothing was fetched")
        return
    if checkpoints:
        try:
            checkpoints.recover(run.source.repo_id, commit, wanted)
        except (OSError, CheckpointError) as exc:
            record(
                "download",
                _Outcome(Status.FAILED, f"checkpoint recovery: {exc}", reason=Reason.ERROR),
            )
            not_run("cannot recover checkpoints")
            return
    refused = size_refusal(total, config, quarantine)
    if refused is not None:
        record("sandbox", _Outcome(Status.FAILED, f"not run: {refused.detail}"))
        record("download", refused)
        not_run("nothing was fetched")
        return
    outcomes = fetch_files(
        run.source.repo_id,
        commit,
        run.source.gated or run.source.private,
        wanted,
        secrets,
        hub,
        sandbox,
        quarantine,
        FILES_DIR,
        {f"{FILES_DIR}/{f.path}" for f in wanted},
        not_scanned=len(not_scanned),
        checkpoints=checkpoints,
    )
    for name, outcome in outcomes:
        record(name, outcome)
    if len(results) < len(CHECKS):
        not_run(stopped_reason(outcomes))
        return
    verified = results["hashes"].status is Status.PASSED
    for file in wanted:
        file.downloaded = verified
    for check in step.checks:
        if check.name == "download" and check.status is Status.PASSED:
            check.detail += f"; {total / GB:.2f} GB in {len(wanted)} file(s)"
    step.finish()


def size_refusal(total: int, config: Config, quarantine: Path) -> _Outcome | None:
    """Why the files cannot be fetched at all: over the size cap, or not enough disk."""
    cap = config.download.max_total_gb * GB
    if total > cap:
        return _Outcome(
            Status.FAILED,
            f"{total / GB:.2f} GB to fetch, over download.max_total_gb "
            f"({config.download.max_total_gb:g} GB)",
        )
    need = total * config.download.disk_factor
    folder = quarantine
    while not folder.exists() and folder != folder.parent:
        folder = folder.parent
    try:
        free = shutil.disk_usage(folder).free
    except OSError as exc:
        return _Outcome(Status.FAILED, f"setup: cannot read free disk space: {exc}")
    if free < need:
        return _Outcome(
            Status.FAILED,
            f"setup: {total / GB:.2f} GB to fetch needs about {need / GB:.2f} GB free "
            f"(download.disk_factor {config.download.disk_factor:g}), "
            f"{free / GB:.2f} GB free at {folder}",
        )
    return None


def fetch_files(
    repo_id: str,
    commit: str,
    needs_token: bool,
    wanted: list[PinnedFile],
    secrets: Secrets,
    hub: HubClient,
    sandbox: Sandbox,
    quarantine: Path,
    dest: str,
    expected: set[str],
    not_scanned: int = 0,
    checkpoints: Checkpoints | None = None,
) -> list[tuple[str, _Outcome]]:
    """Fetch pinned files into ``quarantine/dest`` in the sandbox and check them.

    Returns the outcomes of :data:`CHECKS` in order, stopping early (with fewer) when
    one fails so badly that the rest cannot run. ``expected`` is every file quarantine
    should then hold, relative to it."""
    found: list[tuple[str, _Outcome]] = []

    def record(name: str, outcome: _Outcome) -> None:
        found.append((name, outcome))

    # 1. The sandbox, proved before any untrusted byte arrives.
    note("starting the sandbox")
    try:
        description = sandbox.describe()
        selftest = sandbox.run_task({"task": "selftest"}, quarantine, egress=True)
    except SandboxSetupError as exc:
        record("sandbox", _Outcome(Status.FAILED, f"setup: {exc}", reason=Reason.SETUP))
        return found
    outcome = _selftest_outcome(description, selftest.result, selftest.error)
    if outcome.status is Status.PASSED:
        outcome = _monitor_sees(selftest, outcome)
    record("sandbox", outcome)
    if outcome.status is Status.FAILED:
        return found

    # 2. Links. Public files use the plain resolve link; gated and private models get
    # signed links from the host, so the token never enters the sandbox.
    jobs: list[dict[str, Any]] = []
    host_fetch: list[PinnedFile] = []
    ranged: list[PinnedFile] = []
    if needs_token and secrets.get("HF_TOKEN") is None:
        record(
            "download",
            _Outcome(
                Status.FAILED, "setup: gated or private model needs HF_TOKEN", reason=Reason.SETUP
            ),
        )
        return found
    try:
        for file in wanted:
            if not needs_token and checkpoints and checkpoints.eligible(file):
                ranged.append(file)
                continue
            url = resolve_url(repo_id, commit, file.path)
            if needs_token:
                signed = hub.signed_url(repo_id, commit, file.path)
                if signed is None:
                    host_fetch.append(file)
                    continue
                url = signed
            jobs.append({"path": file.path, "size": file.size, "url": url})
    except HubError as exc:
        record(
            "download",
            _Outcome(Status.FAILED, f"cannot get download links: {exc}", reason=Reason.SETUP),
        )
        return found

    # 3. Download in the sandbox; small gated files as bytes on the host.
    note(_received(quarantine / dest, sum(f.size for f in wanted)))
    errors: list[str] = []
    proxy_log: list[dict[str, Any]] = []
    activity = _Outcome(Status.PASSED, "nothing ran in the sandbox: no files to fetch")
    if jobs:
        try:
            output = sandbox.run_task(
                {"task": "download", "files": jobs, "dest": dest}, quarantine, egress=True
            )
        except SandboxSetupError as exc:
            record("download", _Outcome(Status.FAILED, f"setup: {exc}", reason=Reason.SETUP))
            return found
        proxy_log = output.proxy_log
        _log_proxy_events(proxy_log)
        activity = _check_activity(output)
        if output.error or output.result is None:
            errors.append(output.error or "no result")
        else:
            for item in output.result.get("files", []):
                if isinstance(item, dict) and not item.get("ok"):
                    errors.append(f"{item.get('path')}: {item.get('error')}")
    errors.extend(_host_fetch(hub, repo_id, commit, host_fetch, quarantine / dest))

    reused = 0
    range_count = 0
    if (
        ranged
        and checkpoints
        and not errors
        and activity.status is Status.PASSED
        and _check_egress(proxy_log).status is Status.PASSED
    ):

        def fetch_part(file: PinnedFile, stage: Path, start: int, length: int) -> None:
            nonlocal activity, range_count
            spec = {
                "path": "part",
                "size": length,
                "offset": start,
                "file_size": file.size,
                "url": resolve_url(repo_id, commit, file.path),
            }
            task = sandbox.run_task(
                {"task": "download", "files": [spec], "dest": FILES_DIR}, stage, egress=True
            )
            proxy_log.extend(task.proxy_log)
            _log_proxy_events(task.proxy_log)
            activity = _check_activity(task)
            for check in (
                activity,
                _check_egress(task.proxy_log),
                _check_files({"files/part"}, stage),
            ):
                if check.status is not Status.PASSED:
                    raise CheckpointError(check.detail)
            if task.error or task.result is None or task.result.get("ok") is not True:
                raise CheckpointError(
                    f"range at byte {start} failed. Check server range support or retry without checkpoints"
                )
            range_count += 1

        for file in ranged:
            try:
                reused += checkpoints.assemble(
                    repo_id, commit, file, quarantine, partial(fetch_part, file)
                )
            except (CheckpointError, SandboxSetupError, OSError) as exc:
                errors.append(f"{file.path}: {exc}")
                break
        if range_count and activity.status is Status.PASSED:
            activity = _Outcome(
                Status.PASSED, f"no unexpected activity, including {range_count} checkpoint ranges"
            )

    detail = f"{len(wanted)} file(s), {_size(sum(f.size for f in wanted))}"
    if ranged:
        detail += f", reused {reused} checkpoint bytes"
    if host_fetch:
        detail += f"; {len(host_fetch)} small gated file(s) fetched by the host as bytes"
    if not_scanned:
        detail += f"; {not_scanned} left-out file(s) too large, not scanned"
    if errors:
        record("download", _Outcome(Status.FAILED, "; ".join(errors[:5]), reason=Reason.ERROR))
    else:
        record("download", _Outcome(Status.PASSED, detail))

    # 4. Checked again on the host, whatever the sandbox said.
    note("checking every file's hash")
    record("hashes", _check_hashes(wanted, quarantine / dest))
    record("files", _check_files(expected, quarantine))
    record("egress", _check_egress(proxy_log))
    record("activity", activity)
    if checkpoints and all(item.status is Status.PASSED for _, item in found):
        checkpoints.clear()
    return found


def _received(folder: Path, total: int) -> Callable[[], str]:
    """How much of the download has reached this machine. A remote sandbox fetches it all
    first, so nothing shows here until it is copied back."""

    def text() -> str:
        found = 0
        for root, _, names in os.walk(folder):
            for name in names:
                with suppress(OSError):
                    found += os.lstat(os.path.join(root, name)).st_size
        if not found:
            return f"downloading {_size(total)}"
        return f"downloading, {_size(min(found, total))} of {_size(total)}"

    return text


def stopped_reason(outcomes: list[tuple[str, _Outcome]]) -> str:
    """Why :func:`fetch_files` stopped early, for the checks it did not run."""
    name, outcome = outcomes[-1]
    if outcome.detail.startswith("setup: gated"):
        return "no HF_TOKEN"
    if outcome.detail.startswith("setup:"):
        return "no sandbox"
    if name == "sandbox":
        return "sandbox self-test failed"
    return "no download links"


def _selftest_outcome(
    description: str, result: dict[str, Any] | None, error: str | None
) -> _Outcome:
    if error or result is None:
        return _Outcome(
            Status.FAILED, f"self-test did not finish: {error or 'no result'}", reason=Reason.ERROR
        )
    checks = result.get("checks")
    if not isinstance(checks, list) or not checks:
        return _Outcome(Status.FAILED, "self-test returned no checks", reason=Reason.ERROR)
    if not all(isinstance(c, dict) for c in checks):
        return _Outcome(Status.FAILED, "self-test result is malformed", reason=Reason.ERROR)
    failed = [
        f"{c.get('name')}: {c.get('detail')}"
        for c in checks
        if not (isinstance(c, dict) and c.get("ok") is True)
    ]
    if failed or result.get("ok") is not True:
        return _Outcome(
            Status.FAILED,
            "self-test failed: " + "; ".join(failed or ["not ok"]),
            reason=Reason.SETUP,
        )
    kernel = next((c.get("detail") for c in checks if c.get("name") == "gvisor"), "")
    return _Outcome(Status.PASSED, f"{description}; {kernel}; {len(checks)} self-checks passed")


def _monitor_sees(selftest: TaskOutput, passed: _Outcome) -> _Outcome:
    """The self-test probes on purpose; a monitor that missed them is blind."""
    report = selftest.monitor or MonitorReport()
    events = report.for_container(selftest.container_id) if selftest.container_id else []
    blind = blind_reason(report, events)
    if blind is None:
        seen = set()
        for event in events:
            if event.kind == "connect":
                seen.add(f"connect:{event.detail.get('address')}")
            elif event.kind == "open" and int(event.detail.get("flags", 0)) & 0o3:
                seen.add(f"write:{event.detail.get('path')}")
        missing = [probe for probe in SELFTEST_PROBES if probe not in seen]
        if missing:
            blind = "did not see the self-test's probes: " + ", ".join(missing)
    if blind is not None:
        return _Outcome(Status.FAILED, f"monitor is blind: {blind}", reason=Reason.SETUP)
    return _Outcome(Status.PASSED, f"{passed.detail}; monitor saw the self-test's probes")


def _check_activity(output: TaskOutput) -> _Outcome:
    report = output.monitor or MonitorReport()
    events = report.for_container(output.container_id) if output.container_id else []
    blind = blind_reason(report, events)
    if blind is not None:
        return _Outcome(Status.FAILED, f"monitor is blind: {blind}", reason=Reason.SETUP)
    allowed = frozenset({output.proxy_address}) if output.proxy_address else frozenset()
    found = findings(events, allowed)
    if found:
        more = f" (+{len(found) - 5} more)" if len(found) > 5 else ""
        return _Outcome(Status.FAILED, "; ".join(found[:5]) + more, reason=Reason.FINDING)
    return _Outcome(Status.PASSED, f"nothing unexpected ({summary(events)})")


def _host_fetch(
    hub: HubClient, repo_id: str, commit: str, files: list[PinnedFile], base: Path
) -> list[str]:
    errors = []
    for file in files:
        if file.size > HOST_FETCH_MAX_BYTES:
            errors.append(f"{file.path}: no signed link and too large to fetch on the host")
            continue
        target = base / file.path
        if base.resolve() not in target.resolve().parents:
            errors.append(f"{file.path}: path leaves the quarantine folder")
            continue
        try:
            data = hub.fetch_small(repo_id, commit, file.path, HOST_FETCH_MAX_BYTES)
        except HubError as exc:
            errors.append(f"{file.path}: {exc}")
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
        try:
            with os.fdopen(os.open(target, flags, 0o640), "wb") as out:
                out.write(data)
        except OSError as exc:
            errors.append(f"{file.path}: cannot write: {exc.strerror}")
    return errors


def hash_file(path: Path, size: int) -> tuple[int, str, str]:
    """Bytes read, sha256, and git blob sha1 (as if the file were ``size`` long)."""
    sha256 = hashlib.sha256()
    blob = hashlib.sha1(f"blob {size}\0".encode(), usedforsecurity=False)
    total = 0
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            total += len(chunk)
            sha256.update(chunk)
            blob.update(chunk)
    return total, sha256.hexdigest(), blob.hexdigest()


def _check_hashes(files: list[PinnedFile], base: Path) -> _Outcome:
    bad = []
    for file in files:
        path = base / file.path
        linked = linked_part(base, file.path)
        if linked is not None:
            bad.append(f"{file.path}: {linked} is a link")
            continue
        if not path.is_file():
            bad.append(f"{file.path}: missing")
            continue
        size, sha256, blob = hash_file(path, file.size)
        if size != file.size:
            bad.append(f"{file.path}: {size} bytes, expected {file.size}")
        elif file.sha256 is not None:
            if sha256 != file.sha256:
                bad.append(f"{file.path}: sha256 does not match the Hub")
        elif blob != file.blob_id:
            bad.append(f"{file.path}: git blob id does not match the Hub")
    if bad:
        more = f" (+{len(bad) - 5} more)" if len(bad) > 5 else ""
        return _Outcome(Status.FAILED, "; ".join(bad[:5]) + more, reason=Reason.FINDING)
    return _Outcome(Status.PASSED, f"{len(files)} file(s) match the pinned commit")


def _check_files(expected: set[str], quarantine: Path) -> _Outcome:
    found, links = set(), []
    for root, dirs, names in os.walk(quarantine, followlinks=False):
        for name in [*dirs, *names]:
            path = Path(root) / name
            rel = path.relative_to(quarantine).as_posix()
            if path.is_symlink():
                links.append(rel)
            elif path.is_file():
                found.add(rel)
    extra = sorted(found - expected)
    problems = []
    if links:
        problems.append("links in quarantine: " + ", ".join(sorted(links)[:5]))
    if extra:
        problems.append("unexpected files: " + ", ".join(extra[:5]))
    if problems:
        return _Outcome(Status.FAILED, "; ".join(problems), reason=Reason.FINDING)
    return _Outcome(Status.PASSED, "quarantine holds only the expected files")


def _log_proxy_events(events: list[dict[str, Any]]) -> None:
    run_log.debug_events(
        "proxy",
        (
            f"{'allow' if item.get('allowed') is True else 'deny'} "
            f"host={item.get('host')!r} port={item.get('port')!r} reason={item.get('reason')!r}"
            for item in events
            if isinstance(item, dict)
        ),
        limit=1024,
    )


def _check_egress(log: list[dict[str, Any]]) -> _Outcome:
    refused = sorted(
        {
            f"{e.get('host')}:{e.get('port')} ({e.get('reason')})"
            for e in log
            if e.get("allowed") is not True and e.get("reason") not in NETWORK_TROUBLE
        }
    )
    allowed = sorted({str(e.get("host")) for e in log if e.get("allowed") is True})
    if refused:
        return _Outcome(
            Status.FAILED, "tried to reach: " + ", ".join(refused[:10]), reason=Reason.FINDING
        )
    if not log:
        return _Outcome(Status.PASSED, "no connections")
    return _Outcome(Status.PASSED, f"{len(log)} connection(s), only to {', '.join(allowed)}")


def _size(n: int) -> str:
    value = float(n)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{n} B"  # pragma: no cover

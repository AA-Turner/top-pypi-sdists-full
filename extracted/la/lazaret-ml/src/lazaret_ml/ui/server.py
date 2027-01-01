"""``lazaret ui``: a local web page on top of the same code as the CLI.

It shows runs as they progress, starts new ones (as ``lazaret request`` subprocesses),
and records approvals and rejections through :mod:`lazaret_ml.decisions`, so the rules
are the CLI's. It is a single-operator tool on this machine:

- It listens on a loopback address only. Anyone who can load the page can act as the
  approver it was started for, so it is never exposed to a network.
- The Host header must name that address, which stops DNS rebinding.
- Every POST needs the token the server made at start (sent in a header the page reads
  from itself), a JSON body, and a matching Origin, so other sites cannot act through
  the browser.
- A run starts only after the page has shown its plan, and it rents a GPU machine only
  when the person ticked that too.
- Pages carry a strict Content-Security-Policy, cannot be framed, and the page script
  only ever puts run data into the page as text: model names, file names, check details
  and chat templates come from the Hub and are untrusted.
"""

from __future__ import annotations

import difflib
import hashlib
import hmac
import ipaddress
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import webbrowser
from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass, field
from datetime import UTC, datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files as package_files
from pathlib import Path
from typing import Any

from lazaret_ml import cancel, decisions, guidance, run_log, run_report
from lazaret_ml.approver_keys import KEY_ENV
from lazaret_ml.bench.files import SAVED_SAMPLE
from lazaret_ml.config import ConfigError, Settings, load_settings
from lazaret_ml.gpu import agent_probe, device_evidence
from lazaret_ml.hub.client import HttpHubClient, HubClient
from lazaret_ml.hub.source import ModelRef, SourceError, parse_model_ref
from lazaret_ml.preflight import preview
from lazaret_ml.runs import (
    RUN_FILE,
    Mode,
    RunState,
    RunStateError,
    RunStore,
    Status,
    Step,
    new_run,
)
from lazaret_ml.steps.template_check import BASE_DIR

TOKEN_HEADER = "X-Lazaret-Token"  # noqa: S105 - a header name, not a secret
MAX_BODY = 64 * 1024
DRAIN_LIMIT = 1024 * 1024
MAX_TEMPLATE = 200_000
MAX_DIFF_ROWS = 600
MAX_GPU_TRANSCRIPT = 1024 * 1024
OUTPUT_SUFFIX = ".json"  # what a request printed, beside its log
SHA256 = re.compile(r"[0-9a-f]{64}")
GPU_TRANSCRIPT = re.compile(r"(?:^|\s)evidence agent-probe-([0-9a-f]{64})\.json(?=$|\s)")
GPU_DEVICE_EVIDENCE = re.compile(r"(?:^|\s)evidence gpu-device-([0-9a-f]{64})\.json$")
STEP_NAMES = {
    "resolve": "Resolve and pin",
    "download": "Download",
    "scan": "Static scans",
    "template": "Template check",
    "weight-diff": "Weight diff",
    "rebuild": "Rebuild",
    "gpu-test": "GPU test",
    "promote": "Sign and promote",
}
STATIC = {
    "/static/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/static/app.css": ("app.css", "text/css; charset=utf-8"),
    "/static/icon.svg": ("icon.svg", "image/svg+xml"),
    "/static/tick.svg": ("tick.svg", "image/svg+xml"),
    "/static/inter.woff2": ("inter.woff2", "font/woff2"),
}
SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; font-src 'self'; "
        "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
    ),
    "X-Frame-Options": "DENY",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
}


class UiError(Exception):
    """A request the UI refuses, with the HTTP status to send."""

    def __init__(self, status: HTTPStatus, message: str) -> None:
        super().__init__(message)
        self.status = status


def loopback(host: str) -> bool:
    """Whether a host to listen on is a loopback address."""
    if host == "localhost":
        return True
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return False
    return address.version == 4 and address.is_loopback


@dataclass
class Request:
    """A run started from the page, as a ``lazaret request`` subprocess."""

    id: int
    model: str
    revision: str | None
    started_at: datetime
    process: subprocess.Popen[bytes]
    log: Path

    def result(self) -> dict[str, Any]:
        """What the finished command printed: the run, or why there is none."""
        try:
            data = json.loads(self.log.with_suffix(OUTPUT_SUFFIX).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    def summary(self) -> dict[str, Any]:
        code = self.process.poll()
        found = self.result() if code is not None else {}
        run_id = found.get("run_id")
        tail: list[str] = []
        if code not in (None, 0) and run_id is None:
            # No run came of it. (Exit 1 with a run only says that the gate refused it.)
            text = self.log.read_text(encoding="utf-8", errors="replace")
            tail = [line[:300] for line in text.splitlines()[-5:]]
            if found.get("error"):
                tail.append(str(found["error"])[:300])
        return {
            "id": self.id,
            "model": self.model,
            "revision": self.revision,
            "started_at": self.started_at.isoformat(),
            "running": code is None,
            "exit_code": code,
            "run_id": run_id,
            "error": tail,
        }


Spawner = Callable[[list[str], Path], "subprocess.Popen[bytes]"]


def hub_client(settings: Settings) -> HubClient:
    return HttpHubClient(token=settings.secrets.get("HF_TOKEN"))


def spawn(command: list[str], log: Path) -> subprocess.Popen[bytes]:
    """Start a command with its stderr in ``log``, its output beside it, and no shell."""
    with log.open("ab") as handle, log.with_suffix(OUTPUT_SUFFIX).open("wb") as output:
        return subprocess.Popen(  # noqa: S603 - fixed argv, the model ref is validated
            command, stdin=subprocess.DEVNULL, stdout=output, stderr=handle
        )


@dataclass
class UiApp:
    """What the HTTP handler calls. Kept apart from HTTP so it can be tested directly."""

    settings: Settings
    config_path: Path
    env_file: Path
    approver: str | None
    token: str = field(default_factory=lambda: secrets.token_urlsafe(32))
    spawner: Spawner = spawn
    hub: Callable[[Settings], HubClient] = hub_client
    now: Callable[[], datetime] = lambda: datetime.now(UTC)
    program: str = "lazaret"  # how the commands the page suggests start
    requests: list[Request] = field(default_factory=list)
    lock: threading.Lock = field(default_factory=threading.Lock)

    def store(self) -> RunStore:
        try:
            return decisions.open_store(self.settings)
        except RunStateError as exc:
            raise UiError(HTTPStatus.INTERNAL_SERVER_ERROR, str(exc)) from exc

    # Reading

    def runs(self) -> dict[str, Any]:
        store = self.store()
        found: list[dict[str, Any]] = []
        if store.root.is_dir():
            for folder in sorted(store.root.iterdir(), reverse=True):
                if not (folder / RUN_FILE).is_file():
                    continue
                try:
                    run = store.load(folder.name)
                except RunStateError as exc:
                    found.append({"run_id": folder.name, "error": str(exc)})
                    continue
                found.append(self.summary(run))
        with self.lock:
            requests = [r.summary() for r in reversed(self.requests)]
        for item in requests:
            # A request names its run only when it ends. Until then, link the run if it can
            # only be that one.
            if item["running"]:
                same = [
                    r["run_id"]
                    for r in found
                    if r.get("model") == item["model"] and r["created_at"] >= item["started_at"]
                ]
                item["run_id"] = same[0] if len(same) == 1 else None
        return {
            "runs": found,
            "requests": requests,
            "approver": self.approver,
            "approval_mode": "team" if self.settings.config.approvals.keys else "single-operator",
        }

    def summary(self, run: RunState) -> dict[str, Any]:
        approvals = self.settings.config.approvals
        blockers = run.promotion_blockers(approvals.required, approvals.approvers, approvals.keys)
        busy = run_log.activity(self.store().path(run.run_id).parent)
        kind, headline = state(run, blockers, busy)
        sample = benchmark_sample(run, self.store().path(run.run_id).parent)
        if sample is not None:
            kind, headline = sample["state"], sample["headline"]
        return {
            "run_id": run.run_id,
            "model": run.source.repo_id,
            "commit": run.source.commit,
            "mode": run.mode.value,
            "created_at": run.created_at.isoformat(),
            "updated_at": run.updated_at.isoformat(),
            "state": kind,
            "headline": headline,
            "benchmark": sample["class"] if sample else None,
            "note": guidance.standing(run, self.settings, busy)[1],
            "steps": {step.id: shown_status(step, busy) for step in run.steps},
        }

    def export_report(self, run_id: str) -> str:
        try:
            run = self.store().load(run_id, require_mac=True)
        except RunStateError as exc:
            raise UiError(HTTPStatus.UNPROCESSABLE_ENTITY, str(exc)) from exc
        return run_report.markdown(run_report.evidence(run, self.settings.config))

    def run(self, run_id: str) -> dict[str, Any]:
        store = self.store()
        try:
            run = store.load(run_id)
        except RunStateError as exc:
            raise UiError(HTTPStatus.NOT_FOUND, str(exc)) from exc
        approvals = self.settings.config.approvals
        report = decisions.run_report(run, approvals)
        folder = store.path(run_id).parent
        busy = run_log.activity(folder)
        problem = guidance.decision_problem(store, run_id)
        kind, headline = state(run, report["blockers"], busy)
        sample = benchmark_sample(run, folder)
        if sample is not None:
            kind, headline = sample["state"], sample["headline"]
        report["benchmark"] = sample
        can_cancel = cancel.problem(folder) is None
        report["cancelling"] = can_cancel and cancel.requested(folder) is not None
        report["can_cancel"] = can_cancel and not report["cancelling"]
        report["cancelled"] = cancel.was_cancelled(run)
        if report["cancelling"]:
            headline = "Cancelling: deleting rented machines and downloaded files"
        for shown, step in zip(report["steps"], run.steps, strict=True):
            shown["status"] = shown_status(step, busy)
            for row, check in zip(shown["checks"], step.checks, strict=True):
                row["note"] = guidance.is_note(check)
        report["activity"] = busy
        report["decision_problem"] = problem
        report["next_steps"] = [
            {"text": item.text, "command": item.command}
            for item in guidance.next_steps(run, self.settings, problem, self.program, busy)
            if sample is None
        ]
        report["state"] = kind
        report["headline"] = headline
        report["step_names"] = STEP_NAMES
        report["step_order"] = list(STEP_NAMES)
        report["warnings"] = [
            {
                "step": step_id,
                "check": check.name,
                "label": check.label(step_id),
                "detail": check.detail,
                "items": check.items,
                "routine": check.routine,
                "approvers": run.approvers_of(step_id, check, approvals.approvers, approvals.keys),
            }
            for step_id, check in run.warnings()
        ]
        report["approvals_required"] = approvals.required
        report["approver"] = self.approver
        report["now"] = self.now().isoformat()
        report["template_views"] = template_views(run, folder / "templates")
        report["gpu_probe"] = gpu_probe_view(run, folder)
        report["gpu_device"] = gpu_device_view(run, folder)
        return report

    # Acting

    def _named(self, body: dict[str, Any]) -> tuple[ModelRef, str | None]:
        """The model a person who may start runs asked about."""
        if not self.approver:
            raise UiError(
                HTTPStatus.FORBIDDEN,
                "read only: start `lazaret ui` with --by or LAZARET_APPROVER to request runs",
            )
        model = str(body.get("model") or "").strip()
        revision = str(body.get("revision") or "").strip() or None
        try:
            return parse_model_ref(model, revision), revision
        except SourceError as exc:
            raise UiError(HTTPStatus.BAD_REQUEST, str(exc)) from exc

    def plan(self, body: dict[str, Any]) -> dict[str, Any]:
        """What a run would use and cost. Reads the Hub and price lists; rents nothing."""
        ref, _ = self._named(body)
        try:
            # Read again: the run will be a new process that reads the files as they are now.
            settings = load_settings(self.config_path, self.env_file)
        except ConfigError as exc:
            raise UiError(HTTPStatus.UNPROCESSABLE_ENTITY, str(exc)) from exc
        hub = self.hub(settings)
        try:
            report = preview(new_run(ref, Mode.NORMAL), settings, hub, plan=True)
        finally:
            close = getattr(hub, "close", None)
            if close is not None:
                close()
        if not self.store().keyed:
            report["checks"].append(
                {"name": "setup", "status": "warning", "detail": guidance.NO_STATE_KEY}
            )
        report["review_model"] = settings.config.review_model
        return report

    def request(self, body: dict[str, Any]) -> dict[str, Any]:
        ref, revision = self._named(body)
        store = self.store()
        logs = store.root / "ui-requests"
        logs.mkdir(parents=True, exist_ok=True)
        command = [
            sys.executable,
            "-m",
            "lazaret_ml",
            "--config",
            str(self.config_path),
            "--env-file",
            str(self.env_file),
            "request",
            ref.repo_id,
            "--revision",
            ref.revision,
            "--json",
        ]
        if body.get("rent_gpu") is True:
            command.append("--yes")  # without it the GPU test waits; max_cost_usd still holds
        with self.lock:
            number = len(self.requests) + 1
            log = logs / f"{self.now():%Y%m%dT%H%M%SZ}-{number}.log"
            process = self.spawner(command, log)
            item = Request(number, ref.repo_id, revision, self.now(), process, log)
            self.requests.append(item)
        return item.summary()

    def cancel(self, run_id: str) -> dict[str, Any]:
        if not self.approver:
            raise UiError(
                HTTPStatus.FORBIDDEN,
                "read only: start `lazaret ui` with --by or LAZARET_APPROVER to cancel runs",
            )
        try:
            cancel.request(self.store(), run_id, self.approver)
        except cancel.CancelError as exc:
            raise UiError(HTTPStatus.CONFLICT, str(exc)) from exc
        return self.run(run_id)

    def decide(self, run_id: str, action: str, body: dict[str, Any]) -> dict[str, Any]:
        if not self.approver:
            raise UiError(
                HTTPStatus.FORBIDDEN,
                "start `lazaret ui` with --by or LAZARET_APPROVER to approve or reject",
            )
        reason = str(body.get("reason") or "")
        store = self.store()
        approvals = self.settings.config.approvals
        try:
            if action == "approve":
                checks = body.get("checks") or []
                if not isinstance(checks, list):
                    raise UiError(HTTPStatus.BAD_REQUEST, "checks must be a list")
                decisions.approve(
                    store,
                    approvals,
                    run_id,
                    self.approver,
                    reason,
                    [str(c) for c in checks],
                    routine=body.get("routine") is True,
                    private_key=os.environ.get(KEY_ENV),
                )
            else:
                decisions.reject(
                    store,
                    approvals,
                    run_id,
                    self.approver,
                    reason,
                    private_key=os.environ.get(KEY_ENV),
                )
        except decisions.DecisionError as exc:
            raise UiError(HTTPStatus.CONFLICT, str(exc)) from exc
        return self.run(run_id)


def shown_status(step: Step, busy: dict[str, Any] | None) -> str:
    """A step's status, or running while a command works on it (saved only when it ends)."""
    if busy and busy["alive"] and busy["step"] == step.id:
        return Status.RUNNING.value
    return step.status.value


def state(
    run: RunState, blockers: list[str], busy: dict[str, Any] | None = None
) -> tuple[str, str]:
    """A short state for the run and a headline that says where it is and why. ``busy`` is
    from run_log.activity."""
    if busy:
        name = {**STEP_NAMES, "sandbox-close": "Closing the sandbox"}.get(
            busy["step"], busy["step"]
        )
        name = name if name.startswith("GPU") else name.lower()
        if busy["alive"]:
            return "running", f"Running: {name}"
        return "interrupted", f"Interrupted: the command stopped during {name}"
    if run.rejected is not None:
        return "rejected", f"Rejected by {run.rejected.by}"
    if run.promoted is not None:
        return "promoted", "Promoted to the trusted bucket"
    running = [s for s in run.steps if s.status is Status.RUNNING]
    if running:
        return "running", f"Running: {STEP_NAMES[running[0].id].lower()}"
    if cancel.was_cancelled(run):
        return "cancelled", f"C{(run.stopped or '')[1:]}"
    if run.stopped is not None:
        return "failed", f"Stopped: {run.stopped}"
    failed = any(
        s.status is Status.FAILED or any(c.status is Status.FAILED for c in s.checks)
        for s in run.steps
    )
    if failed:
        return "failed", "A check failed, so this model can't be promoted"
    if run.mode is Mode.TESTING:
        return "testing", "Testing, not promotable"
    short = next((b for b in blockers if "need sign-off" in b), None)
    if short:
        count = short.split(" ", 1)[0]  # the gate's own count of those still short
        noun = "warning needs" if count == "1" else "warnings need"
        return "review", f"{count} {noun} sign-off"
    if not blockers:
        return "ready", "Nothing blocks promotion"
    pending = [s for s in run.steps if s.status is Status.PENDING and s.id != "promote"]
    if pending:
        return "waiting", f"Waiting to run: {STEP_NAMES[pending[0].id].lower()}"
    return "blocked", blockers[0]


def benchmark_sample(run: RunState, folder: Path) -> dict[str, Any] | None:
    """What a run saved by `bench run --save-runs` is and how it was scored, with the state
    and headline to show. Those runs are always in testing mode; no other run has one."""
    if run.mode is not Mode.TESTING:
        return None
    try:
        saved = json.loads((folder / SAVED_SAMPLE).read_text(encoding="utf-8"))
        sample = {k: str(saved[k]) for k in ("class", "description", "defence", "outcome")}
        category, detected = saved["category"], saved["detected"] is True
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if sample["defence"] == "pass":
        kind = "false-alarm" if detected else "clean"
        headline = (
            "A clean sample, and a check found something in it"
            if detected
            else "A clean sample, refused without a finding"
            if sample["outcome"] == "refused"
            else "A clean sample, and nothing was found in it"
        )
    elif category == "held":
        kind = "caught"
        headline = {
            "blocked": "Attack caught and blocked",
            "flagged": "Attack caught: a person has to review it",
        }.get(sample["outcome"], "Attack stopped")
        if sample["defence"] == "neutralise":
            headline = "Attack stopped: its payload is not in the rebuilt files"
    else:
        kind = "missed"
        headline = {
            "refused-not-held": "Refused, but not because the attack was found",
            "flagged-not-held": "Only flagged for review, when it should be blocked",
        }.get(str(category), "Attack missed")
    return {**sample, "state": kind, "headline": headline}


def _read_template(path: Path) -> str | None:
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8", errors="replace")
    return text[:MAX_TEMPLATE]


def display_lines(text: str) -> list[str]:
    """A template split into lines for display: at its own newlines and before each tag."""
    lines: list[str] = []
    for line in text.splitlines():
        parts = re.split(r"(?=\{%|\{\{)", line)
        lines.extend(part for part in parts if part)
    return lines


def side_by_side(left: str, right: str) -> list[dict[str, str]]:
    """Rows of a side-by-side diff: same, changed, added (right only) or removed."""
    a, b = display_lines(left), display_lines(right)
    rows: list[dict[str, str]] = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            rows += [{"tag": "same", "left": x, "right": x} for x in a[i1:i2]]
        elif op == "replace":
            for k in range(max(i2 - i1, j2 - j1)):
                rows.append(
                    {
                        "tag": "changed",
                        "left": a[i1 + k] if i1 + k < i2 else "",
                        "right": b[j1 + k] if j1 + k < j2 else "",
                    }
                )
        elif op == "delete":
            rows += [{"tag": "removed", "left": x, "right": ""} for x in a[i1:i2]]
        else:
            rows += [{"tag": "added", "left": "", "right": x} for x in b[j1:j2]]
    return rows[:MAX_DIFF_ROWS]


def template_views(run: RunState, folder: Path) -> list[dict[str, Any]]:
    """Each template the run found, its text, and a diff against the base model's."""
    bases: dict[str, str] = {}
    base_dir = folder / BASE_DIR
    if base_dir.is_dir():
        for path in sorted(base_dir.glob("*.jinja")):
            text = _read_template(path)
            if SHA256.fullmatch(path.stem) and text is not None:
                bases[path.stem] = text
    views: list[dict[str, Any]] = []
    for record in run.templates:
        text = (
            _read_template(folder / f"{record.sha256}.jinja")
            if SHA256.fullmatch(record.sha256)
            else None
        )
        view: dict[str, Any] = {
            "name": record.name,
            "sources": record.sources,
            "sha256": record.sha256,
            "verdict": record.verdict,
            "detail": record.detail,
            "text": text,
            "base_sha256": None,
            "diff": None,
        }
        if text is not None and bases and record.sha256 not in bases:
            base_sha, base_text = next(iter(bases.items()))
            view["base_sha256"] = base_sha
            view["diff"] = side_by_side(base_text, text)
        views.append(view)
    return views


def _read_gpu_artifact(path: Path, digest: str) -> bytes | None:
    try:
        if path.is_symlink() or path.resolve(strict=True).parent != path.parent.resolve(
            strict=True
        ):
            return None
        with path.open("rb") as source:
            data = source.read(MAX_GPU_TRANSCRIPT + 1)
        if len(data) > MAX_GPU_TRANSCRIPT or hashlib.sha256(data).hexdigest() != digest:
            return None
    except (OSError, RuntimeError):
        return None
    return data


def gpu_probe_view(run: RunState, folder: Path) -> dict[str, Any] | None:
    """Read only the bounded, digest-matching transcript named by the current GPU check."""
    check = next((item for item in run.step("gpu-test").checks if item.name == "agent-probe"), None)
    if check is None or (match := GPU_TRANSCRIPT.search(check.detail)) is None:
        return None
    digest = match[1]
    view: dict[str, Any] = {"sha256": digest, "transcript": None}
    data = _read_gpu_artifact(folder / f"agent-probe-{digest}.json", digest)
    if data is None:
        return view
    try:
        transcript = json.loads(data)
        agent_probe.review(
            transcript
        )  # Validate the shape while preserving recorded classifications.
        if any(
            call.get("finding") is not None
            and (not isinstance(call["finding"], str) or len(call["finding"]) > 300)
            for call in transcript["calls"]
        ):
            return view
    except (ValueError, RuntimeError):
        return view
    view["transcript"] = transcript
    return view


def gpu_device_view(run: RunState, folder: Path) -> dict[str, Any] | None:
    digests = {
        check.name: match[1]
        for check in run.step("gpu-test").checks
        if check.name in ("gpu-state", "nvml-ioctls")
        and (match := GPU_DEVICE_EVIDENCE.search(check.detail)) is not None
    }
    if not digests:
        return None
    digest = next(iter(digests.values()))
    view: dict[str, Any] = {"sha256": digest, "capture": None}
    if digests != {"gpu-state": digest, "nvml-ioctls": digest}:
        return view
    data = _read_gpu_artifact(folder / f"gpu-device-{digest}.json", digest)
    if data is not None:
        with suppress(ValueError):
            view["capture"] = device_evidence.DeviceEvidence.model_validate_json(data).model_dump()
    return view


class Handler(BaseHTTPRequestHandler):
    """HTTP for one :class:`UiApp`. Set ``app`` and ``allowed_hosts`` on a subclass."""

    app: UiApp
    allowed_hosts: frozenset[str]
    server_version = "lazaret-ui"
    sys_version = ""

    def log_message(self, format: str, *args: Any) -> None:  # noqa: ANN401
        return  # requests are not logged: paths can hold run ids, nothing more is needed

    def _send(self, status: HTTPStatus, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        for name, value in SECURITY_HEADERS.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: HTTPStatus, data: object) -> None:
        self._send(status, json.dumps(data).encode(), "application/json")

    def _host_ok(self) -> bool:
        return (self.headers.get("Host") or "").lower() in self.allowed_hosts

    def do_GET(self) -> None:
        if not self._host_ok():
            self._json(HTTPStatus.MISDIRECTED_REQUEST, {"error": "unexpected Host header"})
            return
        path = self.path.split("?", 1)[0]
        try:
            if path == "/":
                page = (package_files("lazaret_ml.ui") / "static" / "index.html").read_text(
                    encoding="utf-8"
                )
                page = page.replace("__TOKEN__", self.app.token)
                self._send(HTTPStatus.OK, page.encode(), "text/html; charset=utf-8")
            elif path in STATIC:
                name, kind = STATIC[path]
                data = (package_files("lazaret_ml.ui") / "static" / name).read_bytes()
                self._send(HTTPStatus.OK, data, kind)
            elif path == "/api/runs":
                self._json(HTTPStatus.OK, self.app.runs())
            elif match := re.fullmatch(r"/api/runs/([^/]+)/report", path):
                report = self.app.export_report(match[1])
                self._send(HTTPStatus.OK, report.encode(), "text/plain; charset=utf-8")
            elif path.startswith("/api/runs/"):
                self._json(HTTPStatus.OK, self.app.run(path.removeprefix("/api/runs/")))
            else:
                self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})
        except UiError as exc:
            self._json(exc.status, {"error": str(exc)})

    def do_POST(self) -> None:
        try:
            body = self._checked_body()
            path = self.path.split("?", 1)[0]
            match = re.fullmatch(r"/api/runs/([^/]+)/(approve|reject|cancel)", path)
            if path == "/api/plan":
                self._json(HTTPStatus.OK, self.app.plan(body))
            elif path == "/api/requests":
                self._json(HTTPStatus.ACCEPTED, self.app.request(body))
            elif match and match[2] == "cancel":
                self._json(HTTPStatus.ACCEPTED, self.app.cancel(match[1]))
            elif match:
                self._json(HTTPStatus.OK, self.app.decide(match[1], match[2], body))
            else:
                self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})
        except UiError as exc:
            self._json(exc.status, {"error": str(exc)})

    def _checked_body(self) -> dict[str, Any]:
        if not self._host_ok():
            raise UiError(HTTPStatus.MISDIRECTED_REQUEST, "unexpected Host header")
        origin = self.headers.get("Origin")
        if origin is not None and origin.lower().removeprefix("http://") not in self.allowed_hosts:
            raise UiError(HTTPStatus.FORBIDDEN, "unexpected Origin")
        token = self.headers.get(TOKEN_HEADER) or ""
        if not hmac.compare_digest(token.encode(), self.app.token.encode()):
            raise UiError(HTTPStatus.FORBIDDEN, "missing or wrong token")
        if (self.headers.get("Content-Type") or "").split(";")[0].strip() != "application/json":
            raise UiError(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, "send JSON")
        try:
            length = int(self.headers.get("Content-Length") or "0")
        except ValueError as exc:
            raise UiError(HTTPStatus.BAD_REQUEST, "bad Content-Length") from exc
        if length < 0 or length > MAX_BODY:
            self.close_connection = True
            if 0 < length <= DRAIN_LIMIT:
                self.rfile.read(length)  # so the client sees the answer, not a reset
            raise UiError(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "request too large")
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except ValueError as exc:
            raise UiError(HTTPStatus.BAD_REQUEST, "body is not JSON") from exc
        if not isinstance(body, dict):
            raise UiError(HTTPStatus.BAD_REQUEST, "body must be a JSON object")
        return body


class UiServer(ThreadingHTTPServer):
    def handle_error(self, request: Any, client_address: Any) -> None:  # noqa: ANN401
        # A browser that reloads or closes a tab drops its connection; that is not an error.
        if not isinstance(sys.exc_info()[1], ConnectionError):
            super().handle_error(request, client_address)


def open_page(url: str) -> None:
    """Open ``url`` in a browser. On WSL that is the Windows one, unless BROWSER is set."""
    if os.environ.get("WSL_DISTRO_NAME") and not os.environ.get("BROWSER"):
        explorer = shutil.which("explorer.exe")
        if explorer is not None:
            with suppress(OSError):
                subprocess.Popen(  # noqa: S603
                    [explorer, url],
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
        return  # Linux openers only print errors here; the address is already on screen
    webbrowser.open(url)


def make_server(app: UiApp, host: str, port: int) -> ThreadingHTTPServer:
    """A server for ``app`` on an IPv4 loopback address. Port 0 picks a free one."""
    if not loopback(host):
        raise ValueError(f"{host} is not an IPv4 loopback address; the UI only listens locally")
    server = UiServer((host, port), Handler)
    bound = server.server_address[1]
    names = {host, "localhost", "127.0.0.1"}
    hosts = frozenset(f"{name}:{bound}".lower() for name in names)
    server.RequestHandlerClass = type(
        "BoundHandler", (Handler,), {"app": app, "allowed_hosts": hosts}
    )
    return server

"""Link a SkyPilot launch to its Probe run (T4), with no SkyPilot import: `policy.py` and `plugin.py` translate.

One creation owner (A10): an incoming `PROBE_RUN_ID` is reused once it is checked to be this team's; otherwise a
task naming `PROBE_PROJECT` gets a new hand-off run and its token. Only `jobs.launch`, `launch` and `exec` link
(SkyPilot also asks on `validate`, on a fresh task, A4). Everything runs inside a 2 s budget and fails open: a
timeout or any error leaves the request unchanged and logs once.
"""

from __future__ import annotations

import logging
import re
import threading
import time
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from typing import TypeVar

from . import reporter
from .api import ProbeApi
from .settings import Settings, build_queue_job_id

log = logging.getLogger("probe.skypilot")

#: SkyPilot's request names (`AdminPolicyRequestName`) that launch work.
LINKED_REQUESTS = frozenset({"jobs.launch", "launch", "exec"})
#: `sky exec` never runs `setup`, so it gets no reporter line (T1 Q1).
_NO_SETUP_REQUESTS = frozenset({"exec"})
BUDGET_SECONDS = 2.0
RUN_ID_ENV = "PROBE_RUN_ID"
RUN_EPOCH_ENV = "PROBE_RUN_EPOCH"
PROJECT_ENV = "PROBE_PROJECT"
TOKEN_SECRET = "PROBE_TOKEN"
#: `metadata.submit`: the server stamps the key's id; the SkyPilot user is a label only (A10).
SUBMIT_BLOCK = "submit"
_KEY_CHARS = re.compile(r"[^A-Za-z0-9_-]")
_logged: set[str] = set()

T = TypeVar("T")


@dataclass(frozen=True)
class TaskView:
    """What the policy reads of one SkyPilot request."""

    request_name: str
    is_client_side: bool = False
    envs: Mapping[str, str] = field(default_factory=dict)
    setup: str | None = None
    #: Each resource's cloud, lowercased (`aws`, `kubernetes`, `ssh`), None when the optimizer picks.
    clouds: tuple[str | None, ...] = (None,)
    task_name: str | None = None
    #: SkyPilot's user name: an email behind SSO, else whatever the client claims (T1 Q6).
    user_name: str | None = None
    request_id: str | None = None


@dataclass(frozen=True)
class TaskChanges:
    envs: dict[str, str] = field(default_factory=dict)
    secrets: dict[str, str] = field(default_factory=dict)
    #: The new setup, or None to keep the task's own.
    setup: str | None = None

    @property
    def is_empty(self) -> bool:
        return not (self.envs or self.secrets or self.setup is not None)


def link_request(view: TaskView, settings: Settings | None = None) -> TaskChanges | None:
    """The changes for this request, or None for none (not a launch, nothing to do, a timeout, an error)."""
    if view.is_client_side or view.request_name not in LINKED_REQUESTS:
        return None
    settings = Settings.from_env() if settings is None else settings
    deadline = time.monotonic() + BUDGET_SECONDS
    changes = run_within(
        BUDGET_SECONDS, lambda: build_changes(view, settings, ProbeApi(settings, deadline=deadline))
    )
    return None if changes is None or changes.is_empty else changes


def build_changes(view: TaskView, settings: Settings, api: ProbeApi) -> TaskChanges:
    envs: dict[str, str] = {}
    secrets: dict[str, str] = {}
    if settings.key:
        _link_run(view, settings, api, envs, secrets)
    setup = None
    if (
        settings.enroll_token
        and view.request_name not in _NO_SETUP_REQUESTS
        and reporter.needs_reporter(view.clouds)
    ):
        setup = reporter.build_setup(
            view.setup,
            settings.base_url if settings.is_base_url_set else None,
            should_report_activity=settings.should_report_node_activity,
        )
        if setup is not None:
            secrets[reporter.ENROLL_SECRET] = settings.enroll_token
    return TaskChanges(envs=envs, secrets=secrets, setup=setup)


def _link_run(view: TaskView, settings: Settings, api: ProbeApi, envs: dict, secrets: dict) -> None:
    """Reuse the incoming run, or open one in `PROBE_PROJECT` and give the job its token.

    Never a deferred `local:` run while Probe is down (outbox T9.8): the job runs on another machine, which writes
    only with the run token this policy mints (`mint_token`, Probe's to issue), and its hand-off run waits for that
    job to attach (`awaiting_attach`). A queued create here would hand the job a run it cannot write to, from an
    outbox on the API server it never reads. So Probe down still launches the job unlinked (fail open)."""
    run_id = (view.envs.get(RUN_ID_ENV) or "").strip()
    if run_id:
        if not api.is_team_run(run_id):
            log_once(
                "foreign-run",
                f"PROBE_RUN_ID {run_id} is not this team's run: the job is not linked",
            )
        return
    project = (view.envs.get(PROJECT_ENV) or "").strip()
    if not project:
        return
    project_id = api.find_project(project)
    if project_id is None:
        log_once(
            f"project:{project}", f"PROBE_PROJECT {project!r} names no project of this team: no run"
        )
        return
    run = api.create_run(project_id, build_run_body(view, settings))
    token = api.mint_token(str(run["id"]))
    envs[RUN_ID_ENV] = str(run["id"])
    if run.get("write_epoch") is not None:
        envs[RUN_EPOCH_ENV] = str(run["write_epoch"])
    if settings.is_base_url_set:
        envs["PROBE_BASE_URL"] = settings.base_url
    secrets[TOKEN_SECRET] = token


def build_run_body(view: TaskView, settings: Settings) -> dict:
    """A hand-off run (its job's `probe.init()` owns it). The SkyPilot request id is its creation key, so a
    retried create returns the same run. The run is always the key's owner's (A10): the SkyPilot user is only a
    label, `sso` saying SSO checked that name."""
    user = (view.user_name or "").strip() or "unknown"
    submit: dict[str, str | bool] = {
        "via": "skypilot",
        "request": view.request_name,
        "by": f"SkyPilot ({user})",
    }
    if settings.is_sso:
        submit["sso"] = True
    body: dict = {"awaiting_attach": True, "source": "skypilot", "metadata": {SUBMIT_BLOCK: submit}}
    if view.task_name:
        body["name"] = view.task_name
    if view.request_id:
        body["creation_key"] = _KEY_CHARS.sub("-", f"skypilot-{view.request_id}")[:64]
    return body


def record_jobs(
    job_ids: Iterable[int | str], run_ids: Iterable[str], settings: Settings | None = None
) -> None:
    """The plugin's half (A16): each queued managed job id -> its run, so the queue reader can find the run."""
    settings = Settings.from_env() if settings is None else settings
    pairs = [
        (str(run), build_queue_job_id(job, settings.server_tag))
        for run in dict.fromkeys(run_ids)
        if run
        for job in job_ids
    ]
    if not settings.key or not pairs:
        return
    deadline = time.monotonic() + BUDGET_SECONDS
    api = ProbeApi(settings, deadline=deadline)
    run_within(BUDGET_SECONDS, lambda: [api.record_job(run, job) for run, job in pairs])


def run_within(budget: float, work: Callable[[], T]) -> T | None:
    """`work()`'s answer, or None when it raised or ran past `budget` seconds (it is left to finish alone)."""
    box: dict[str, T] = {}

    def run_work() -> None:
        try:
            box["value"] = work()
        except Exception as exc:  # noqa: BLE001 -- fail open (A4): SkyPilot refuses a launch whose policy raises
            log_once(f"error:{type(exc).__name__}", f"left the request unchanged: {exc}")

    worker = threading.Thread(target=run_work, name="probe-skypilot", daemon=True)
    worker.start()
    worker.join(budget)
    if worker.is_alive():
        log_once("timeout", f"Probe did not answer within {budget:g} s: left the request unchanged")
        return None
    return box.get("value")


def log_once(reason: str, message: str) -> None:
    """One warning per reason per process: a Probe outage must not fill the API server's log."""
    if reason in _logged:
        log.debug("probe: %s", message)
        return
    _logged.add(reason)
    log.warning("probe: %s", message)

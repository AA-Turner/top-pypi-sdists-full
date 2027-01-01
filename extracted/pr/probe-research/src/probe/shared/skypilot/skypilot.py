"""Link a SkyPilot launch to its Probe run (T4), with no SkyPilot import: `policy.py` and `plugin.py` translate.

One creation owner (A10), one run per task (D1): the request's first task reuses an incoming `PROBE_RUN_ID` once it
is checked to be this team's; any other task naming `PROBE_PROJECT` (or following an incoming run) gets a new hand-off
run and its token. Only launches link (`LINKED_REQUESTS`; SkyPilot also asks on `validate`, on a fresh task, A4).
A service links each replica (D18): its deploy (`serve.up`/`serve.update`) only stamps its request id and gets the
reporter line, and each `serve.launch_replica` opens that replica's run. A pool only gets the reporter line (its jobs
link through `jobs.launch`). Each outcome goes to the job's log and the status file (`outcome.py`, D7). Probe's part
runs inside a 2 s budget and fails open: the job then runs unlinked, its only change the outcome line at the top of
`run`.
"""

from __future__ import annotations

import logging
import re
import threading
import time
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from typing import TypeVar

from probe.foundation.tls.server_ca import CA_BUNDLE_ENV

from . import reporter
from .api import ProbeApi, ProbeApiError
from .outcome import LinkOutcome, describe_outcome, save_outcome
from .request_state import RequestState
from .settings import Settings, build_queue_job_id

log = logging.getLogger("probe.skypilot")

#: A serve replica's launch, from the serve controller (`sky/execution.py` names it): one run per replica (D18).
REPLICA_REQUEST = "serve.launch_replica"
#: SkyPilot's request names (`AdminPolicyRequestName`) whose task gets a run.
LINKED_REQUESTS = frozenset({"jobs.launch", "launch", "exec", REPLICA_REQUEST})
#: A service's deploys (a pool applies as `serve.up` too): no run, the version stamp and the reporter line.
SERVICE_REQUESTS = frozenset({"serve.up", "serve.update"})
#: Set by SkyPilot on each replica's task (`sky/serve/replica_managers.py`): a restarted replica gets a new id.
REPLICA_ID_ENV = "SKYPILOT_SERVE_REPLICA_ID"
#: The deploy's request id, stamped on the service's task: one per service version, so a version's replicas group.
SERVICE_VERSION_ENV = "PROBE_SKYPILOT_SERVICE_VERSION"
#: The run a deploy came in with (`probe exec -- sky serve up`): where its replicas' runs open, never theirs.
SERVICE_RUN_ENV = "PROBE_SKYPILOT_SERVICE_RUN"
#: The agent session that launched the job (`<agent>:<id>`), which `probe exec` hands the task with its run
#: (`sdk/agent_session.py` FORWARDED_SESSION_ENV): the runs this policy opens carry it too.
SESSION_ENV = "PROBE_AGENT_SESSION"
_AGENT_NAME = re.compile(
    r"\A[a-z][a-z0-9_]{0,31}\Z"
)  # the server's rule (`app/runs/agent_session.py`)
_SESSION_ID = re.compile(r"\A[A-Za-z0-9._:-]{8,200}\Z")
#: The replicas of a service whose controller runs outside the API server launch with no admin policy.
REPLICAS_UNLINKED_MESSAGE = (
    "probe: replicas of this service are not recorded in Probe: its serve controller runs outside the "
    "API server (set serve.controller.consolidation_mode: true on the server)"
)
#: `sky exec` never runs `setup`, so it gets no reporter line (T1 Q1).
_NO_SETUP_REQUESTS = frozenset({"exec"})
BUDGET_SECONDS = 2.0
#: The status file's bound: past it the launch goes on and the count lands when the lock frees.
STATUS_BUDGET_SECONDS = 0.5
#: What the status file gets when Probe used the whole budget: a write takes milliseconds, a stuck one waits here.
STATUS_FLOOR_SECONDS = 0.1
RUN_ID_ENV = "PROBE_RUN_ID"
RUN_EPOCH_ENV = "PROBE_RUN_EPOCH"
PROJECT_ENV = "PROBE_PROJECT"
TOKEN_SECRET = "PROBE_TOKEN"
#: A per-run token's prefix (`app/accounts/auth/tokens/run_tokens.py` RUN_TOKEN_PREFIX).
RUN_TOKEN_PREFIX = "probe_run_"
#: `metadata.submit`: the server stamps the key's id; the SkyPilot user is a label only (A10).
SUBMIT_BLOCK = "submit"
_KEY_CHARS = re.compile(r"[^A-Za-z0-9_-]")
_KEY_LENGTH = 64
_logged: set[str] = set()

T = TypeVar("T")


@dataclass(frozen=True)
class TaskView:
    """What the policy reads of one task of one SkyPilot request."""

    request_name: str
    is_client_side: bool = False
    envs: Mapping[str, str] = field(default_factory=dict)
    setup: str | None = None
    #: The task's `run` when it is a shell script; None when it has none or it is a Python callable.
    run: str | None = None
    #: Each resource's cloud, lowercased (`aws`, `kubernetes`, `ssh`), None when the optimizer picks.
    clouds: tuple[str | None, ...] = (None,)
    #: Every resource asks for spot (`use_spot`), so the machine is spot whichever the optimizer picks.
    is_spot: bool = False
    task_name: str | None = None
    #: SkyPilot's user name: an email behind SSO, else whatever the client claims (T1 Q6).
    user_name: str | None = None
    request_id: str | None = None
    #: This task's place in its request (0 for the first or only task, D1).
    position: int = 0
    #: A pool's workers (`serve.up` of a `pool:` task): they run no job of their own.
    is_pool: bool = False
    #: The cluster the request launches (`<service>-<replica id>` for a replica), None for jobs and services.
    cluster_name: str | None = None
    #: The serve controller runs inside the API server (consolidation mode), so replica launches meet this policy.
    is_serve_consolidated: bool = False


@dataclass(frozen=True)
class TaskChanges:
    envs: dict[str, str] = field(default_factory=dict)
    secrets: dict[str, str] = field(default_factory=dict)
    #: The new setup, or None to keep the task's own.
    setup: str | None = None
    #: The new run, or None to keep the task's own.
    run: str | None = None

    @property
    def is_empty(self) -> bool:
        return not (self.envs or self.secrets or self.setup is not None or self.run is not None)


@dataclass(frozen=True)
class Link:
    """Probe's answer for one task: its outcome and, when a run was opened, the job's run env and token."""

    outcome: LinkOutcome
    #: The run id when linked, else what the job log names (the project, the run id, the error).
    detail: str = ""
    envs: dict[str, str] = field(default_factory=dict)
    secrets: dict[str, str] = field(default_factory=dict)
    #: Probe itself failed (no answer, a 5xx, the key refused), not this task's input: later tasks of the
    #: request take this answer without asking again.
    is_request_wide: bool = False


def link_request(
    view: TaskView, settings: Settings | None = None, request: RequestState | None = None
) -> TaskChanges | None:
    """The changes for this task, or None for none (not a launch, or nothing to add)."""
    if view.is_client_side or view.request_name not in LINKED_REQUESTS | SERVICE_REQUESTS:
        return None
    settings = Settings.from_env() if settings is None else settings
    if view.request_name in SERVICE_REQUESTS:
        return _change_service(view, settings)
    # A replica deployed before this policy stamped versions: no key would bring a retried launch its run back,
    # so it stays as its deploy left it (the setup line only).
    is_unstamped_replica = (
        view.request_name == REPLICA_REQUEST
        and not (view.envs.get(SERVICE_VERSION_ENV) or "").strip()
    )
    started = time.monotonic()
    if request is not None and view.position == 0:
        request.first_incoming_run_id = _get_incoming_run_id(view)
    is_skipped = not settings.key or view.is_pool or is_unstamped_replica
    link = None if is_skipped else link_within_budget(view, settings, request)
    envs = dict(link.envs) if link is not None else {}
    secrets = dict(link.secrets) if link is not None else {}
    run = None
    if link is not None:
        if link.outcome is not LinkOutcome.LINKED and is_inherited_run(view, request):
            # Task 0's run, token and epoch must not carry this task's writes (D1): it runs unlinked, as its log says.
            envs.update({RUN_ID_ENV: "", RUN_EPOCH_ENV: ""})
            secrets[TOKEN_SECRET] = ""
        deadline = (
            request.deadline
            if request is not None and request.deadline
            else started + BUDGET_SECONDS
        )
        _save_outcome(link, view.request_name, deadline)
        if view.run is not None:
            run = reporter.build_run(view.run, describe_outcome(link.outcome, link.detail))
    setup = None
    # Probe down: the job's setup stays its own (the regression contract: only the outcome line is added).
    if link is None or not link.outcome.is_probe_failure:
        setup = _build_reporter_setup(view, settings, secrets)
    changes = TaskChanges(envs=envs, secrets=secrets, setup=setup, run=run)
    return None if changes.is_empty else changes


def _change_service(view: TaskView, settings: Settings) -> TaskChanges | None:
    """A deploy opens no run (each replica opens its own, D18): it stamps its request id as the version, and says
    in `run` when its replicas will not meet this policy."""
    envs: dict[str, str] = {}
    secrets: dict[str, str] = {}
    run = None
    if settings.key and not view.is_pool and view.request_id:
        envs[SERVICE_VERSION_ENV] = view.request_id
        incoming = _get_incoming_run_id(view)
        if incoming:
            # Replicas never share the deploy's run (`probe exec -- sky serve up`): each opens its own where
            # that run is filed, so only its id stays, under another name.
            envs.update({SERVICE_RUN_ENV: incoming, RUN_ID_ENV: "", RUN_EPOCH_ENV: ""})
            secrets[TOKEN_SECRET] = ""
        names_probe = incoming or (view.envs.get(PROJECT_ENV) or "").strip()
        if names_probe and not view.is_serve_consolidated and view.run is not None:
            run = reporter.build_run(view.run, REPLICAS_UNLINKED_MESSAGE)
    setup = _build_reporter_setup(view, settings, secrets)
    changes = TaskChanges(envs=envs, secrets=secrets, setup=setup, run=run)
    return None if changes.is_empty else changes


def link_within_budget(view: TaskView, settings: Settings, request: RequestState | None) -> Link:
    """Probe's answer within `BUDGET_SECONDS` for the whole request: its tasks share one deadline, so a pipeline
    waits 2 s in all, not 2 s per task. Once a task found Probe down or the key refused, the later tasks take
    that answer at once."""
    if not _get_incoming_run_id(view) and not (view.envs.get(PROJECT_ENV) or "").strip():
        return Link(LinkOutcome.NO_PROJECT)  # nothing to ask Probe
    if request is not None and isinstance(request.failure, Link):
        return request.failure
    now = time.monotonic()
    deadline = now + BUDGET_SECONDS
    if request is not None:
        request.deadline = deadline if request.deadline is None else request.deadline
        deadline = request.deadline
    api = ProbeApi(settings, deadline=deadline)
    link = run_within(max(deadline - now, 0.0), lambda: link_run(view, settings, api, request))
    if link is None:
        link = Link(
            LinkOutcome.PROBE_UNREACHABLE,
            f"no answer within {BUDGET_SECONDS:g} s",
            is_request_wide=True,
        )
    if request is not None and link.is_request_wide:
        request.failure = link
    return link


def is_inherited_run(view: TaskView, request: RequestState | None) -> bool:
    """A later task carrying task 0's own PROBE_RUN_ID: it gets a run of its own (D1). A different id was set
    for this task on purpose, so it is reused like task 0's. A replica's id always came from its deploy (D18)."""
    incoming = _get_incoming_run_id(view)
    if incoming and view.request_name == REPLICA_REQUEST:
        return True
    return bool(
        incoming
        and view.position > 0
        and request is not None
        and incoming == request.first_incoming_run_id
    )


def _get_incoming_run_id(view: TaskView) -> str:
    found = (view.envs.get(RUN_ID_ENV) or "").strip()
    if not found and view.request_name == REPLICA_REQUEST:
        found = (view.envs.get(SERVICE_RUN_ENV) or "").strip()
    return found


def build_session_headers(view: TaskView) -> dict[str, str]:
    """The headers naming the agent session that launched the job, the way `probe exec` sends them on its own
    run's create (a run process's write, R41), or none for a missing or malformed `PROBE_AGENT_SESSION`."""
    agent, sep, session_id = (view.envs.get(SESSION_ENV) or "").strip().partition(":")
    if not sep or not _AGENT_NAME.match(agent) or not _SESSION_ID.match(session_id):
        return {}
    return {
        "X-Probe-Agent": agent,
        "X-Probe-Agent-Session": session_id,
        "X-Probe-Write-Origin": "run",
    }


def link_run(
    view: TaskView, settings: Settings, api: ProbeApi, request: RequestState | None
) -> Link:
    """Reuse the incoming run (first task only), or open one and give the job its token.

    Never a deferred `local:` run while Probe is down (outbox T9.8): the job runs on another machine, which writes
    only with the run token this policy mints (`mint_token`, Probe's to issue), and its hand-off run waits for that
    job to attach (`awaiting_attach`). A queued create here would hand the job a run it cannot write to, from an
    outbox on the API server it never reads. So Probe down still launches the job unlinked (fail open)."""
    try:
        return _link_run(view, settings, api, request)
    except ProbeApiError as exc:
        if exc.is_key_refused:
            log_once("key-refused", f"Probe refused this server's key ({exc}): jobs run unlinked")
            return Link(LinkOutcome.KEY_REFUSED, str(exc), is_request_wide=True)
        log_once(f"error:{type(exc).__name__}", f"the job runs unlinked: {exc}")
        # A 4xx answers this task's input (a slug too long): the next task may still link.
        is_request_wide = exc.status is None or exc.status >= 500
        return Link(LinkOutcome.PROBE_UNREACHABLE, str(exc), is_request_wide=is_request_wide)
    except Exception as exc:  # noqa: BLE001 -- an answer this policy cannot read: fail open (A4)
        log_once(f"error:{type(exc).__name__}", f"the job runs unlinked: {exc}")
        return Link(LinkOutcome.PROBE_UNREACHABLE, f"unreadable answer ({type(exc).__name__})")


def _link_run(
    view: TaskView, settings: Settings, api: ProbeApi, request: RequestState | None
) -> Link:
    incoming = _get_incoming_run_id(view)
    project = (view.envs.get(PROJECT_ENV) or "").strip()
    home = None
    if incoming:
        home = api.find_run_home(incoming)
        if home is None:
            log_once(
                "foreign-run",
                f"PROBE_RUN_ID {incoming} is not this team's run: the job is not linked",
            )
            return Link(LinkOutcome.FOREIGN_RUN, incoming)
        if not is_inherited_run(view, request):
            if request is not None and view.position == 0:
                request.first_run_id = incoming
            # The task already carries the run: no env, no token.
            return Link(LinkOutcome.LINKED, incoming)
    if project:
        home = api.find_project(project)
        if home is None:
            log_once(
                f"project:{project}",
                f"PROBE_PROJECT {project!r} names no project of this team: no run",
            )
            return Link(LinkOutcome.UNKNOWN_PROJECT, project)
    if home is None:
        return Link(LinkOutcome.NO_PROJECT)
    first_run_id = request.first_run_id if request is not None else None
    run = api.create_run(
        home, build_run_body(view, settings, first_run_id), build_session_headers(view)
    )
    run_id = str(run["id"])
    token = api.mint_token(run_id)
    if view.position == 0 and request is not None:
        request.first_run_id = run_id
    envs = {RUN_ID_ENV: run_id}
    if run.get("write_epoch") is not None:
        envs[RUN_EPOCH_ENV] = str(run["write_epoch"])
    elif RUN_EPOCH_ENV in view.envs:
        envs[RUN_EPOCH_ENV] = ""  # the incoming run's epoch is not this run's
    if settings.is_base_url_set:
        envs["PROBE_BASE_URL"] = settings.base_url
        if settings.ca_value:
            envs[CA_BUNDLE_ENV] = settings.ca_value
    return Link(LinkOutcome.LINKED, run_id, envs=envs, secrets={TOKEN_SECRET: token})


def build_run_body(view: TaskView, settings: Settings, first_run_id: str | None = None) -> dict:
    """A hand-off run (its job's `probe.init()` owns it). The SkyPilot request id and the task's position are its
    creation key, so a retried create returns the same run. The run is always the key's owner's (A10): the SkyPilot
    user is only a label, `sso` saying SSO checked that name. A later task's run says which task it is and names the
    first task's run (`submit.job`, D1)."""
    user = (view.user_name or "").strip() or "unknown"
    submit: dict = {"via": "skypilot", "request": view.request_name, "by": f"SkyPilot ({user})"}
    if settings.is_sso:
        submit["sso"] = True
    if view.position > 0:
        submit["job"] = {"task": view.position}
        if first_run_id:
            submit["job"]["run"] = first_run_id
    body: dict = {"awaiting_attach": True, "source": "skypilot", "metadata": {SUBMIT_BLOCK: submit}}
    if view.task_name:
        body["name"] = view.task_name
    if view.request_id:
        body["creation_key"] = build_creation_key(view.request_id, view.position)
    if view.request_name == REPLICA_REQUEST:
        _add_replica(body, view)
    return body


def _add_replica(body: dict, view: TaskView) -> None:
    """A replica's run (D18): keyed by its service version and replica id, so a retried launch of the replica gets
    it back and a restarted one (a new id) a new run; `submit.service` groups a version's replicas."""
    replica = (view.envs.get(REPLICA_ID_ENV) or "").strip()
    version = (view.envs.get(SERVICE_VERSION_ENV) or "").strip()
    cluster = (view.cluster_name or "").strip()
    service = (
        cluster[: -len(f"-{replica}")] if replica and cluster.endswith(f"-{replica}") else cluster
    )
    body["metadata"][SUBMIT_BLOCK]["service"] = {
        "name": service or None,
        "version": version or None,
        "replica": int(replica) if replica.isdigit() else None,
    }
    body["name"] = f"{view.task_name or service or 'service'} replica {replica or '?'}"
    if version and replica.isdigit():
        body["creation_key"] = build_replica_key(version, int(replica))


def build_creation_key(request_id: str, position: int) -> str:
    """`skypilot-<request id>` for the first task (the key every earlier policy used), `-<position>` after it."""
    suffix = f"-{position}" if position > 0 else ""
    return _KEY_CHARS.sub("-", f"skypilot-{request_id}")[: _KEY_LENGTH - len(suffix)] + suffix


def build_replica_key(version: str, replica: int) -> str:
    """`skypilot-<deploy request id>-r<replica id>`: one service version (its deploy) and one replica of it."""
    suffix = f"-r{replica}"
    return _KEY_CHARS.sub("-", f"skypilot-{version}")[: _KEY_LENGTH - len(suffix)] + suffix


def _build_reporter_setup(
    view: TaskView, settings: Settings, secrets: dict[str, str]
) -> str | None:
    if (
        not settings.enroll_token
        or view.request_name in _NO_SETUP_REQUESTS
        or not reporter.needs_reporter(view.clouds)
    ):
        return None
    setup = reporter.build_setup(
        view.setup,
        settings.base_url if settings.is_base_url_set else None,
        ca_value=settings.ca_value if settings.is_base_url_set else None,
        should_report_activity=settings.should_report_machine_activity,
        is_spot=view.is_spot,
    )
    if setup is not None:
        secrets[reporter.ENROLL_SECRET] = settings.enroll_token
    return setup


def _save_outcome(link: Link, request_name: str, deadline: float) -> None:
    """Inside what is left of the launch's 2 s (`deadline`; 0.1 s at least, 0.5 s at most): a stalled volume or
    a stuck writer never holds the launch; past it the count lands when the write ends."""
    detail = "" if link.outcome is LinkOutcome.LINKED else link.detail

    def save() -> None:
        try:
            save_outcome(link.outcome, request_name=request_name, detail=detail)
        except Exception as exc:  # noqa: BLE001 -- the status file never touches the launch
            log_once(
                f"status:{type(exc).__name__}", f"could not write the policy status file: {exc}"
            )

    # Past the bound the count lands when the lock frees; the launch goes on now.
    budget = max(STATUS_FLOOR_SECONDS, min(STATUS_BUDGET_SECONDS, deadline - time.monotonic()))
    run_within(budget, save, what="policy status file")


def record_jobs(
    job_ids: Iterable[int | str],
    task_run_ids: Iterable[str],
    settings: Settings | None = None,
    *,
    task_tokens: Iterable[str] | None = None,
) -> None:
    """The plugin's half (A16): each queued managed job id and task -> that task's run (D1), so the queue reader
    can find the run. `task_run_ids[i]` is task i's `PROBE_RUN_ID` ("" for none); i is SkyPilot's `task_id`.

    `task_tokens[i]`: task i's `PROBE_TOKEN`. This server's key records the runs it opened; a run it did not open
    (`probe exec -- sky jobs launch` hands the job a run the person opened, A10) refuses the key, and the task's own
    run token, which Probe binds to that run alone, records it instead."""
    settings = Settings.from_env() if settings is None else settings
    job_ids = list(job_ids)
    run_ids = list(task_run_ids)
    tokens = [_read_run_token(token) for token in (task_tokens or [])]
    tokens += [None] * (len(run_ids) - len(tokens))
    records = [
        (str(run), build_queue_job_id(job, settings.server_tag), task_id, tokens[task_id])
        for task_id, run in enumerate(run_ids)
        if run and (tokens[task_id] or settings.key)
        for job in job_ids
    ]
    if not records:
        return
    deadline = time.monotonic() + BUDGET_SECONDS
    api = ProbeApi(settings, deadline=deadline)
    run_within(BUDGET_SECONDS, lambda: _send_records(api, records, has_key=bool(settings.key)))


def _read_run_token(token: str | None) -> str | None:
    """A run token (`probe_run_...`), never any other credential a task names: the plugin sends it to Probe only
    to record that token's own run."""
    token = (token or "").strip()
    return token if token.startswith(RUN_TOKEN_PREFIX) else None


#: Probe's answers to a key that may not record a run: not this key's run (404), or the key itself refused.
_KEY_REFUSALS = frozenset({401, 403, 404})


def _send_records(
    api: ProbeApi, records: list[tuple[str, str, int, str | None]], *, has_key: bool
) -> None:
    """Each record on its own: one refused never drops the others."""
    failed = []
    for record in records:
        try:
            _send_record(api, *record, has_key=has_key)
        except ProbeApiError as exc:
            failed.append(str(exc))
    if failed:
        log_once(
            "record-jobs",
            f"{len(failed)} of {len(records)} job records were not saved (first: {failed[0]})",
        )


def _send_record(
    api: ProbeApi, run_id: str, job_id: str, task_id: int, run_token: str | None, *, has_key: bool
) -> None:
    """The key first: a run the policy opened records with it as before, whatever token the task carries. A run it
    did not open refuses the key, and the run's own token, when the task has one, records it."""
    if has_key:
        try:
            api.record_job(run_id, job_id, task_id)
            return
        except ProbeApiError as exc:
            if run_token is None or exc.status not in _KEY_REFUSALS:
                raise
    api.record_job(run_id, job_id, task_id, run_token)


def run_within(budget: float, work: Callable[[], T], *, what: str = "probe") -> T | None:
    """`work()`'s answer, or None when it raised or ran past `budget` seconds (it is left to finish alone).
    `what` names the work in the timeout log: Probe's answer, or the status file."""
    box: dict[str, T] = {}

    def run_work() -> None:
        try:
            box["value"] = work()
        except Exception as exc:  # noqa: BLE001 -- fail open (A4): SkyPilot refuses a launch whose policy raises
            log_once(f"error:{type(exc).__name__}", f"Probe's part did not finish: {exc}")

    worker = threading.Thread(target=run_work, name="probe-skypilot", daemon=True)
    worker.start()
    worker.join(budget)
    if worker.is_alive():
        if what == "probe":
            log_once("timeout", f"Probe did not answer within {budget:g} s: the job runs unlinked")
        else:
            log_once(
                f"timeout:{what}",
                f"the {what} took over {budget:g} s: the launch went on without it",
            )
        return None
    return box.get("value")


def log_once(reason: str, message: str) -> None:
    """One warning per reason per process: a Probe outage must not fill the API server's log."""
    if reason in _logged:
        log.debug("probe: %s", message)
        return
    _logged.add(reason)
    log.warning("probe: %s", message)

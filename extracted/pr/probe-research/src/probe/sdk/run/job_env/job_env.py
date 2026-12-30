"""`probe.job_env()`: the variables a job on another machine needs to record to Probe, for the launcher that submits
it. `probe.ray.job_runtime_env()` puts the same run part in a Ray job's runtime_env."""

from __future__ import annotations

import os
import time
from collections.abc import Mapping

from ... import agent_session, errors
from ...settings import settings as settings_mod
from ...settings.ca_bundle import get_job_ca_env
from ...settings.hosted import remove_url_login

RUN_EPOCH_ENV = "PROBE_RUN_EPOCH"
#: The most a launcher waits for Probe to look its project up, before it passes the name on as given.
PROJECT_LOOKUP_S = 30.0

#: Both ways out, for every launcher: an SDK key makes no run token, so `probe exec` alone may not be enough.
NO_TOKEN_FIX = (
    "probe: job_env() has no Probe token to give this job, so the job could not record. If the job's spec brings its "
    "own PROBE_TOKEN (a Kubernetes Secret, your secret store), call probe.job_env(has_own_token=True). Else start this "
    "launcher with `probe exec --name \"<title>\" --detached-launcher -- ...` while signed in to Probe (not with an SDK "
    "key): the job then gets the run's own token."
)
#: Said before the reason nothing names a project: those texts are written for a run, which takes `project=`.
NO_PROJECT_LEAD = (
    "probe: job_env() has no project to give this job. Set PROBE_PROJECT=<slug> for this launcher, or run "
    "`probe project use <slug>`; job_env() takes no project=. Why: "
)


def job_env(*, has_own_token: bool = False) -> dict[str, str]:
    """Probe's variables for a job this process submits to another machine: call it before submitting and add them to
    the job's environment::

        env = [{"name": k, "value": v} for k, v in probe.job_env().items()]  # a Kubernetes container's

    Under ``probe exec --name "<title>" --detached-launcher -- python launch.py`` the job joins that run with the run's
    own token. Outside `probe exec` there is no token to give: pass ``has_own_token=True`` when the job's spec brings
    its own PROBE_TOKEN (a Kubernetes Secret). The job then opens its own run in the project `probe.init()` would use
    here; a project that does not exist yet is created now, as `probe.init()` would.

    An SDK key or a login is never returned: whoever can read the job's spec would see it.

    A job that could not record is never submitted. Raises `MissingJobToken` with no token to give and no
    ``has_own_token``, before any project is looked up or created; `ProjectRequired` when nothing names a project
    (after waiting up to 90 s for the Probe daemon to pick this chat's); `CannotJoinRun` for a run Probe does not have
    yet."""
    from ...client.disabled import is_disabled_mode
    from ...fluent.attach import is_run_named_by_token

    if is_disabled_mode("" if has_own_token else None):  # its own key is not held back by this login's seat
        return {settings_mod.MODE_ENV: settings_mod.Mode.DISABLED.value}  # as this launcher: the job records nothing
    settings = settings_mod.resolve()
    run_id = settings_mod.env_run_id()
    run_env = build_run_env(os.environ, run_id) if run_id else {}
    if settings_mod.TOKEN_ENV not in run_env and not has_own_token:
        raise errors.MissingJobToken(NO_TOKEN_FIX)
    base_url = remove_url_login(settings.base_url)
    server = {settings_mod.BASE_URL_ENV: base_url, **get_job_ca_env(base_url)} if base_url else {}
    if not run_id:
        return {settings_mod.PROJECT_ENV: _find_project_ref(settings), **server, **agent_session.forwarding_env()}
    job = {**server, **run_env}
    if is_run_named_by_token() and settings_mod.TOKEN_ENV in job:
        del job[settings_mod.RUN_ID_ENV]  # beside an id, the token could reopen a run that already ended (D15)
    return job


def build_run_env(env: Mapping[str, str], run_id: str) -> dict[str, str]:
    """What a job needs to join run ``run_id``, from the launcher's ``env``: the run, its attempt, its own token, and
    the server (with its own CA, when it has one) and chat when set. Raises `CannotJoinRun` for a run only this machine holds (``local:...``)."""
    from ...delivery.offline import LOCAL_PREFIX

    if run_id.startswith(LOCAL_PREFIX):
        raise errors.CannotJoinRun(
            f"probe: a job on another machine can't join run {run_id}: it still waits on this machine (Probe was "
            "unreachable, or its project was not set). Start the launcher again with `probe exec --name \"<title>\" --detached-launcher "
            "-- ...`, which opens the run on Probe before anything is submitted."
        )
    job = {settings_mod.RUN_ID_ENV: run_id}
    for name in (RUN_EPOCH_ENV, settings_mod.BASE_URL_ENV, agent_session.FORWARDED_SESSION_ENV):
        value = (env.get(name) or "").strip()
        if name == settings_mod.BASE_URL_ENV:
            value = remove_url_login(value)
        if value:
            job[name] = value
    job.update(get_job_ca_env(job.get(settings_mod.BASE_URL_ENV), env))
    token = _get_run_token(env, run_id)
    if token:
        job[settings_mod.TOKEN_ENV] = token
    return job


def _get_run_token(env: Mapping[str, str], run_id: str) -> str | None:
    """The run's OWN token (PROBE_TOKEN, else PROBE_RUN_TOKEN), only when it records ``run_id``: never an SDK key or
    a login, which everyone who can open the job's spec or Ray's dashboard would see."""
    for name in (settings_mod.TOKEN_ENV, settings_mod.RUN_TOKEN_ENV):
        token = (env.get(name) or "").strip()
        if token and settings_mod.run_token_run_id(token) == run_id:
            return token
    return None


def _find_project_ref(settings: settings_mod.Settings) -> str:
    """The project `probe.init(project=probe.FROM_ENV)` would open a run in here, as ``id:<uuid>``; an experiment stays the
    slug it was named by (`id:` names projects only). A new slug is created here, not by the job, which may have no
    workspace to create it in."""
    from ...client import FROM_ENV, ID_PREFIX, Client, explain_missing_home, find_missing_home, resolve_run_home
    from ...delivery.transport.deadlines import deadline_scope

    with Client(settings=settings) as client:
        home = resolve_run_home(FROM_ENV, None, settings)
        if home.source is None:
            try:
                home = find_missing_home(client, home=home, is_hand_off=True)
            except errors.ProjectRequired as why:
                raise errors.ProjectRequired(NO_PROJECT_LEAD + str(why).removeprefix("probe: ")) from None
        try:
            with explain_missing_home(home), deadline_scope(time.monotonic() + PROJECT_LOOKUP_S):
                row = client._resolve_run_project(home.project, None, None, None, {})
        except (errors.AuthError, errors.ServerError, errors.TransportError):
            return home.project  # Probe can't say from here: the job looks the same name up with its own token
    return home.project if row.get("kind") == "experiment" else ID_PREFIX + row["id"]

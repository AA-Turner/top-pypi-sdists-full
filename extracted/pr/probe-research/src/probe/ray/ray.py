"""The run in a Ray runtime_env's env_vars: Ray's workers and a Ray Jobs driver never inherit the submitter's
environment. `probe exec -- ray job submit` writes it into the command; `job_runtime_env` is for `submit_job`."""

from __future__ import annotations

import copy
import os
from collections.abc import Mapping
from typing import Any

RUN_ID_ENV = "PROBE_RUN_ID"
RUN_EPOCH_ENV = "PROBE_RUN_EPOCH"
TOKEN_ENV = "PROBE_TOKEN"
RUN_TOKEN_ENV = "PROBE_RUN_TOKEN"
BASE_URL_ENV = "PROBE_BASE_URL"
AGENT_SESSION_ENV = "PROBE_AGENT_SESSION"


class RunConflictError(ValueError):
    """The runtime env already names another run: the job would record to that one, not this one."""

    def __init__(self, theirs: str, ours: str) -> None:
        self.theirs, self.ours = theirs, ours
        super().__init__(
            f"the job's runtime_env already sets PROBE_RUN_ID={theirs}, but this job belongs to run {ours}: "
            f"remove PROBE_RUN_ID from its env_vars, or record to {theirs} instead"
        )


def merge_runtime_env(base: Mapping[str, Any] | None, probe_env: Mapping[str, str]) -> dict[str, Any]:
    """``base`` (a Ray runtime_env, untouched) with ``probe_env`` merged into its ``env_vars``; every other
    field kept. Probe's values replace the same keys there, except a DIFFERENT ``PROBE_RUN_ID``, which raises
    `RunConflictError` (the same id is fine). Raises ``ValueError`` for a runtime env that is not a mapping, or
    whose ``env_vars`` is not one."""
    if base is None:
        merged: dict[str, Any] = {}
    elif isinstance(base, Mapping):
        merged = copy.deepcopy(dict(base))
    else:
        raise ValueError(f"a runtime_env is a mapping, not {type(base).__name__}")
    env_vars = merged.get("env_vars")
    if env_vars is None:
        env_vars = {}
    elif not isinstance(env_vars, Mapping):
        raise ValueError(f"runtime_env's env_vars is a mapping, not {type(env_vars).__name__}")
    env_vars = dict(env_vars)
    theirs = env_vars.get(RUN_ID_ENV)
    ours = probe_env.get(RUN_ID_ENV)
    if theirs not in (None, "") and ours and str(theirs).strip() != ours:
        raise RunConflictError(str(theirs).strip(), ours)
    env_vars.update({key: str(value) for key, value in probe_env.items()})
    merged["env_vars"] = env_vars
    return merged


def _run_token(env: Mapping[str, str], run_id: str) -> str | None:
    """The run's OWN token from ``env`` (PROBE_TOKEN, else PROBE_RUN_TOKEN), only when it records ``run_id``:
    never an SDK key or a login, which Ray's dashboard would show to everyone who can open it."""
    from probe.sdk.settings.settings import run_token_run_id

    for name in (TOKEN_ENV, RUN_TOKEN_ENV):
        token = (env.get(name) or "").strip()
        if token and run_token_run_id(token) == run_id:
            return token
    return None


def job_runtime_env(base: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """``base`` with this process's run in ``env_vars``: PROBE_RUN_ID, PROBE_RUN_EPOCH, the run's own
    PROBE_TOKEN (a per-run token only: an SDK key or login is never put where Ray's dashboard shows it; the job
    then needs PROBE_TOKEN from its own secret store), and PROBE_BASE_URL / PROBE_AGENT_SESSION when set::

        from ray.job_submission import JobSubmissionClient
        import probe.ray

        JobSubmissionClient(address).submit_job(
            entrypoint="python train.py", runtime_env=probe.ray.job_runtime_env({"working_dir": "."}))

    with the submitting script under ``probe exec --detached-launcher -- python submit.py`` (a hand-off: the run
    and its own token, and the run stays open for the job).

    Raises ``RuntimeError`` when this process has no PROBE_RUN_ID (run it under `probe exec`), and
    `RunConflictError` when ``base`` already names a different run."""
    env = os.environ
    run_id = (env.get(RUN_ID_ENV) or "").strip()
    if not run_id:
        raise RuntimeError(
            "probe.ray.job_runtime_env(): no PROBE_RUN_ID in this process's environment: run the submitting "
            "script under `probe exec --detached-launcher -- python submit.py`"
        )
    probe_env = {RUN_ID_ENV: run_id}
    for name in (RUN_EPOCH_ENV, BASE_URL_ENV, AGENT_SESSION_ENV):
        value = (env.get(name) or "").strip()
        if value:
            probe_env[name] = value
    token = _run_token(env, run_id)
    if token:
        probe_env[TOKEN_ENV] = token
    return merge_runtime_env(base, probe_env)

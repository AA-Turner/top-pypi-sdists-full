"""`ray job stop` is a stop on purpose: Ray's job supervisor SIGTERMs a Ray Jobs driver it started (its PARENT,
which `Sent.is_another_local_process` refuses), so the run closes `canceled`, not `failed`. Never imports Ray."""

from __future__ import annotations

import json
import os
from collections.abc import Mapping
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .signal_sender import Sent

#: Set by Ray's job supervisor in the driver's env (`ray._private.runtime_env.constants`).
JOB_CONFIG_ENV = "RAY_JOB_CONFIG_JSON_ENV_VAR"
#: The submission id's key in that config's metadata (`ray.dashboard.modules.job.common.JOB_ID_METADATA_KEY`).
SUBMISSION_ID_KEY = "job_submission_id"


def read_submission_id(env: Mapping[str, str] | None = None) -> str | None:
    """The Ray Jobs submission id this process runs under (a job's driver, or a process it started), else None.
    Never raises."""
    raw = (os.environ if env is None else env).get(JOB_CONFIG_ENV)
    if not raw:
        return None
    try:
        config = json.loads(raw)
    except ValueError:
        return None
    metadata = config.get("metadata") if isinstance(config, dict) else None
    found = metadata.get(SUBMISSION_ID_KEY) if isinstance(metadata, dict) else None
    return found if isinstance(found, str) and found else None


def is_ray_job_stop(sent: "Sent | None", env: Mapping[str, str] | None = None) -> bool:
    """Whether this SIGTERM is Ray's job supervisor stopping this job (`ray job stop <id>`). Never raises.

    Read from Ray 2.58-2.61 ``python/ray/dashboard/modules/job/job_supervisor.py`` (the same in each):
    ``_exec_entrypoint`` starts the entrypoint with ``subprocess.Popen(..., shell=True, start_new_session=True)``,
    so the driver leads a session of its own and the supervisor is outside it; ``run`` gives the driver the
    supervisor's env minus Ray's internal flags (``remove_ray_internal_flags_from_env`` drops ``RAY_JOB_ID``: a
    driver does NOT carry it, only Ray's workers do) plus ``RAY_JOB_CONFIG_JSON_ENV_VAR`` =
    ``{"runtime_env": ..., "metadata": {"job_submission_id": <id>}}`` (``_get_driver_env_vars``,
    ``JOB_ID_METADATA_KEY`` in ``job/common.py``); on stop, ``_kill_processes`` ``os.kill``s SIGTERM to the
    driver and ``children(recursive=True)``, then SIGKILL after ``RAY_JOB_STOP_WAIT_TIME_S`` (3 s).

    So: this process carries a submission id there, and the sender -- a process of this user, never pid 0/1 or
    this one -- sits outside this process's session. A launcher inside the job (torchrun stopping its ranks)
    shares the driver's session and keeps `failed`; Ray's workers are started by the raylet without that env,
    so a worker SIGTERMed in the same teardown, and the Ray Tune trial exit (`fluent/ray.py`), are unchanged. An
    unknown sender (no recorder), or one gone before it is read, is no Ray stop."""
    if sent is None or read_submission_id(env) is None:
        return False
    try:
        if sent.code > 0 or sent.uid != os.getuid() or sent.pid in (0, 1, os.getpid()):
            return False
        return os.getsid(sent.pid) != os.getsid(0)
    except (OSError, AttributeError):
        return False

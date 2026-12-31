"""The five Probe calls a SkyPilot API server makes with its `runs:submit` key (a job's record with that job's own
run token when the key may not record its run), stdlib only and bounded by a deadline: SkyPilot's launch path waits on them
(`skypilot.py` holds the 2 s budget)."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from typing import Any

from probe.foundation.credential_http.credential_http import open_request
from probe.foundation.tls.tls import ssl_context
from probe.generated.api_paths import PROJECT_RUNS, RUN_QUEUE_JOBS, RUN_TOKENS, SCOPE

from .settings import Settings

#: The `GET /v1/scopes` kinds a run can be opened under (an experiment is a project, served at its id).
_PROJECT_KINDS = frozenset({"project", "experiment"})
_ABSENT = frozenset({404, 410})


class ProbeApiError(Exception):
    """Probe answered something other than yes or no (an outage, a refusal, a timeout)."""

    def __init__(self, message: str, status: int | None = None) -> None:
        super().__init__(message)
        #: The HTTP status Probe answered, None when it gave none (a timeout, a refused connection).
        self.status = status

    @property
    def is_key_refused(self) -> bool:
        return self.status in (401, 403)


class ProbeApi:
    def __init__(self, settings: Settings, *, deadline: float) -> None:
        self._settings = settings
        self._deadline = deadline  # time.monotonic() past which no call starts

    def find_run_home(self, run_id: str) -> str | None:
        """Where this team's run `run_id` is filed (its experiment, else its project); None for a foreign or
        unknown id. A later task's own run opens there when the job names no PROBE_PROJECT (D1)."""
        if not _is_uuid(run_id):
            return None
        found = self._send("GET", SCOPE.format(scope_id=run_id))
        if found is None or found.get("kind") != "run":
            return None
        home = found.get("experiment_id") or found.get("project_id")
        return str(home) if home else None

    def find_project(self, ref: str) -> str | None:
        """The id of the project (or experiment) `ref` names, by id or slug; None when there is none."""
        if _is_uuid(ref):
            found = self._send("GET", SCOPE.format(scope_id=ref))
        else:
            found = self._send("GET", "/v1/scopes?" + urllib.parse.urlencode({"slug": ref}))
        if found is None or found.get("kind") not in _PROJECT_KINDS:
            return None
        return str(found["id"])

    def create_run(
        self, project_id: str, body: dict[str, Any], headers: dict[str, str] | None = None
    ) -> dict[str, Any]:
        """`headers`: the agent session that launched the job (`skypilot.build_session_headers`), so the run is
        that session's like the one `probe exec` opened (`runs.origin_session_id`)."""
        created = self._send("POST", PROJECT_RUNS.format(project_id=project_id), body, headers)
        if created is None:
            raise ProbeApiError("the project is gone")
        return created

    def mint_token(self, run_id: str) -> str:
        minted = self._send("POST", RUN_TOKENS.format(run_ref=run_id), {})
        if minted is None or not minted.get("token"):
            raise ProbeApiError("no run token")
        return str(minted["token"])

    def record_job(self, run_id: str, job_id: str, task_id: int, run_token: str | None = None) -> None:
        """`task_id`: the task's index in its managed job, SkyPilot's own `task_id` (D1). `run_token`: the run's
        own token, which the job carries: it records a run this key did not open (`probe exec`'s, A10), and only
        that run. None sends this server's key."""
        body = {"scheduler": "skypilot", "job_id": job_id, "task_id": task_id}
        if self._send("POST", RUN_QUEUE_JOBS.format(run_ref=run_id), body, bearer=run_token) is None:
            raise ProbeApiError(f"POST /v1/runs/{run_id}/queue-jobs: HTTP 404 (not this credential's run)", 404)

    def _send(
        self,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        *,
        bearer: str | None = None,
    ) -> dict[str, Any] | None:
        """The JSON answer, None for 404/410, ProbeApiError for anything else. `bearer`: a run's own token in
        place of this server's key."""
        remaining = self._deadline - time.monotonic()
        if remaining <= 0:
            raise ProbeApiError("out of time")
        request = urllib.request.Request(
            self._settings.base_url + path,
            method=method,
            data=None if body is None else json.dumps(body).encode(),
            headers={
                **(headers or {}),
                "Authorization": f"Bearer {bearer or self._settings.key}",
                "Content-Type": "application/json",
                "User-Agent": "probe-skypilot-policy",
            },
        )
        try:
            # A 3xx is an HTTPError here, never followed: the key goes to our own URL only.
            with open_request(request, timeout=remaining, context=ssl_context()) as response:
                return json.loads(response.read() or b"{}")
        except urllib.error.HTTPError as exc:
            if exc.code in _ABSENT:
                return None
            raise ProbeApiError(
                f"{method} {path.split('?')[0]}: HTTP {exc.code}", exc.code
            ) from None
        except (OSError, ValueError) as exc:
            raise ProbeApiError(f"{method} {path.split('?')[0]}: {type(exc).__name__}") from None


def _is_uuid(value: str) -> bool:
    try:
        uuid.UUID(value)
    except ValueError:
        return False
    return True

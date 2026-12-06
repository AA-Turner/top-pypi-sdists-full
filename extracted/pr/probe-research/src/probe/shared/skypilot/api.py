"""The five Probe calls a SkyPilot API server makes with its `runs:submit` key, stdlib only and bounded by a
deadline: SkyPilot's launch path waits on them (`skypilot.py` holds the 2 s budget)."""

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

from .settings import Settings

#: The `GET /v1/scopes` kinds a run can be opened under (an experiment is a project, served at its id).
_PROJECT_KINDS = frozenset({"project", "experiment"})
_ABSENT = frozenset({404, 410})


class ProbeApiError(Exception):
    """Probe answered something other than yes or no (an outage, a refusal, a timeout)."""


class ProbeApi:
    def __init__(self, settings: Settings, *, deadline: float) -> None:
        self._settings = settings
        self._deadline = deadline  # time.monotonic() past which no call starts

    def is_team_run(self, run_id: str) -> bool:
        """Whether `run_id` is one of this team's runs (a foreign or unknown id is not)."""
        if not _is_uuid(run_id):
            return False
        found = self._send("GET", f"/v1/scopes/{run_id}")
        return found is not None and found.get("kind") == "run"

    def find_project(self, ref: str) -> str | None:
        """The id of the project (or experiment) `ref` names, by id or slug; None when there is none."""
        if _is_uuid(ref):
            found = self._send("GET", f"/v1/scopes/{ref}")
        else:
            found = self._send("GET", "/v1/scopes?" + urllib.parse.urlencode({"slug": ref}))
        if found is None or found.get("kind") not in _PROJECT_KINDS:
            return None
        return str(found["id"])

    def create_run(self, project_id: str, body: dict[str, Any]) -> dict[str, Any]:
        created = self._send("POST", f"/v1/projects/{project_id}/runs", body)
        if created is None:
            raise ProbeApiError("the project is gone")
        return created

    def mint_token(self, run_id: str) -> str:
        minted = self._send("POST", f"/v1/runs/{run_id}/tokens", {})
        if minted is None or not minted.get("token"):
            raise ProbeApiError("no run token")
        return str(minted["token"])

    def record_job(self, run_id: str, job_id: str) -> None:
        self._send(
            "POST", f"/v1/runs/{run_id}/queue-jobs", {"scheduler": "skypilot", "job_id": job_id}
        )

    def _send(
        self, method: str, path: str, body: dict[str, Any] | None = None
    ) -> dict[str, Any] | None:
        """The JSON answer, None for 404/410, ProbeApiError for anything else."""
        remaining = self._deadline - time.monotonic()
        if remaining <= 0:
            raise ProbeApiError("out of time")
        request = urllib.request.Request(
            self._settings.base_url + path,
            method=method,
            data=None if body is None else json.dumps(body).encode(),
            headers={
                "Authorization": f"Bearer {self._settings.key}",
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
            raise ProbeApiError(f"{method} {path.split('?')[0]}: HTTP {exc.code}") from None
        except (OSError, ValueError) as exc:
            raise ProbeApiError(f"{method} {path.split('?')[0]}: {type(exc).__name__}") from None


def _is_uuid(value: str) -> bool:
    try:
        uuid.UUID(value)
    except ValueError:
        return False
    return True

"""Client a coding agent uses to report its run to AgntSpace.

Any harness that drives a coding agent — a Claude Code hook script, a
Cursor-style runner, a CI wrapper — reports through this class (or the
``agntspace runs report`` CLI built on it). It posts typed events to
``POST /api/agent-runs/events`` and surfaces the server's
``cancel_requested`` answer, which is how a person's Cancel click on the
dashboard reaches the agent.

Usage::

    rep = AgentRunReporter(base_url, worker_id="laptop-slot-1")
    run_id = rep.start_run(title="Fix flaky login test", repo="acme/web", branch="fix/login")
    rep.start_step(run_id, "tests", "Run tests")
    rep.log(run_id, ["collected 120 items", "120 passed"], step_id="tests")
    rep.finish_step(run_id, "tests", "passed")
    rep.finish_run(run_id, "passed", summary="All green")

Failures raise :class:`ReportError` with the server's stable error code, so
a harness can decide whether to retry (network) or fix its payload.
"""

from __future__ import annotations

from typing import Any

import httpx


class ReportError(RuntimeError):
    """The server refused or could not be reached."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class AgentRunReporter:
    """Thin synchronous client for the agent-runs ingest endpoint."""

    def __init__(
        self,
        base_url: str,
        *,
        worker_id: str = "",
        headers: dict[str, str] | None = None,
        verify: str | bool = True,
        timeout: float = 10.0,
        client: httpx.Client | None = None,
    ) -> None:
        self._url = f"{base_url.rstrip('/')}/api/agent-runs/events"
        self.worker_id = worker_id
        self._headers = headers or {}
        self._client = client or httpx.Client(timeout=timeout, verify=verify)
        self.cancel_requested: set[str] = set()
        self.guidance: list[dict] = []

    def send(self, events: list[dict[str, Any]]) -> dict:
        """Post a batch; remember which runs a person asked to cancel."""
        if self.worker_id:
            for event in events:
                if event.get("type") != "worker.heartbeat":
                    event.setdefault("worker_id", self.worker_id)
        try:
            resp = self._client.post(self._url, json={"events": events}, headers=self._headers)
        except httpx.HTTPError as exc:
            raise ReportError("unreachable", f"could not reach AgntSpace at {self._url}: {exc}") from exc
        if resp.status_code >= 400:
            try:
                detail = resp.json().get("detail")
            except ValueError:
                detail = None
            code = detail.get("code", "http_error") if isinstance(detail, dict) else "http_error"
            message = detail.get("message", resp.text) if isinstance(detail, dict) else (detail or resp.text)
            raise ReportError(code, f"AgntSpace refused the events ({resp.status_code}): {message}")
        data = resp.json()
        self.cancel_requested.update(data.get("cancel_requested") or [])
        return data

    def heartbeat(self, **machine: Any) -> dict:
        return self.send([{"type": "worker.heartbeat", "worker": {"id": self.worker_id, **machine}}])

    def queue_run(self, *, title: str, run_id: str = "", **meta: str) -> str:
        data = self.send([{"type": "run.queued", "run_id": run_id, "title": title, **meta}])
        return data["results"][0]["run_id"]

    def start_run(self, *, title: str = "", run_id: str = "", **meta: str) -> str:
        event: dict[str, Any] = {"type": "run.started", "run_id": run_id, **meta}
        if title:
            event["title"] = title
        data = self.send([event])
        self.guidance = data["results"][0].get("guidance", [])
        return data["results"][0]["run_id"]

    def start_step(self, run_id: str, step_id: str, name: str = "") -> dict:
        return self.send([{"type": "step.started", "run_id": run_id, "step_id": step_id, "name": name or step_id}])

    def finish_step(self, run_id: str, step_id: str, status: str, summary: str = "") -> dict:
        return self.send([{
            "type": "step.finished", "run_id": run_id, "step_id": step_id, "status": status, "summary": summary,
        }])

    def log(self, run_id: str, lines: list[str] | str, *, step_id: str = "", level: str = "info") -> dict:
        if isinstance(lines, str):
            lines = lines.splitlines() or [lines]
        return self.send([{"type": "log", "run_id": run_id, "step_id": step_id, "level": level, "lines": lines}])

    def finish_run(self, run_id: str, status: str, summary: str = "") -> dict:
        return self.send([{"type": "run.finished", "run_id": run_id, "status": status, "summary": summary}])

    def should_cancel(self, run_id: str) -> bool:
        return run_id in self.cancel_requested

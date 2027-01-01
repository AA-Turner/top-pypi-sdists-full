"""ComputeMixin, Client's methods: the team's GPU machines and clusters as their machine daemons report them, and
the enrollment tokens that join new machines (probe-node P0; twin: app/compute)."""

from __future__ import annotations

from collections.abc import Mapping
import math
import time
from typing import Any
from urllib.parse import quote

from probe.generated.api_paths import (
    COMPUTE_CLUSTERS,
    COMPUTE_CLUSTERS_MACHINES,
    COMPUTE_CLUSTERS_QUEUE_ACCESS,
    COMPUTE_CLUSTER_MACHINES,
    COMPUTE_ENROLLMENT_TOKEN,
    COMPUTE_ENROLLMENT_TOKENS,
    COMPUTE_IDLE_ACTION,
    COMPUTE_IDLE_ALERTS,
    COMPUTE_INSIGHTS,
    COMPUTE_MACHINE,
    COMPUTE_MACHINES,
    COMPUTE_MACHINE_SERIES,
    COMPUTE_QUEUE,
    COMPUTE_QUEUE_JOB_RUNS,
    RUN_GPUS,
    RUN_MACHINE_CURVES,
)

from probe.generated.enums import EnrollmentTokenKind, IdleActionKind

from .... import errors
from ....delivery.transport.deadlines import deadline_scope

_IDLE_ACTIONS = {
    IdleActionKind.email: "Probe emails you when a machine goes idle.",
    IdleActionKind.digest: "Idle GPU-hours go in your research digest. Stalled jobs are still emailed.",
    IdleActionKind.off: "Idle GPU emails are off.",
}
_DIGEST_LOST = "No digest reaches you right now, so Probe emails you when a machine goes idle."


class ComputeMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client.

    Reads and token writes are sent straight, never queued: a token is shown once, and a refusal is the
    answer the caller acts on. Each answer is read tolerantly: a bare list or `{"<items>": [...]}`."""

    def list_compute_machines(
        self,
        *,
        state: str | None = None,
        capacity: str | None = None,
        provider: str | None = None,
        cluster: str | None = None,
    ) -> list[dict[str, Any]]:
        """``GET /v1/compute/machines``: the team's machines, each with its cluster, GPUs and last report."""
        query = {key: value for key, value in (("state", state), ("capacity", capacity),
                                                ("provider", provider), ("cluster", cluster)) if value}
        return get_items(self.transport.get(COMPUTE_MACHINES, params=query or None), "machines")

    def get_compute_machine(self, machine_id: str) -> dict[str, Any]:
        """``GET /v1/compute/machines/{id}``: one machine, each GPU with who is on it."""
        answer = self.transport.get(COMPUTE_MACHINE.format(machine_id=_quote(machine_id)))
        return dict(answer.get("machine", answer)) if isinstance(answer, Mapping) else {}

    def list_compute_clusters(self) -> list[dict[str, Any]]:
        """``GET /v1/compute/clusters``."""
        return get_items(self.transport.get(COMPUTE_CLUSTERS), "clusters")

    def list_cluster_machines(self, cluster: str, *, status: str | None = None) -> list[dict[str, Any]]:
        """``GET /v1/compute/clusters/{id or key}/machines``: the machines Probe expects there, with status."""
        query = {"status": status} if status else None
        return get_items(self.transport.get(COMPUTE_CLUSTER_MACHINES.format(cluster_ref=_quote(cluster)), params=query),
                         "machines")

    def get_compute_queue(
        self, *, cluster: str | None = None, run: str | None = None, is_mine: bool = False
    ) -> dict[str, Any]:
        """``GET /v1/compute/queue``: each scheduler reader (how fresh, how complete) and the jobs of runs still
        waiting, oldest first (with ``run``, that run's jobs whatever its status). An empty list means empty only when
        its reader is current and not cut. `is_mine`: only runs this agent session created (the server reads the
        session header; 422 without one)."""
        query = {key: value for key, value in (("cluster", cluster), ("run", run)) if value}
        if is_mine:
            query["mine"] = "true"
        return _get_object(self.transport.get(COMPUTE_QUEUE, params=query or None))

    def find_job_runs(self, lookups: list[dict[str, Any]], *, timeout: float = 10.0) -> list[dict[str, Any]]:
        """``POST /v1/compute/queue/job-runs``: the run behind each job, by the key its scheduler gives Probe
        (``{key, scheduler, run_ref | cluster+job_id | server_tag+job_id+task_id}``), one answer per lookup in order:
        ``{key, match: found|none|ambiguous|hidden, run: {id, name, write_epoch, session_id, last_save_step, ...},
        owner_name}``. A read sent as POST (a list); at most 100 lookups."""
        with deadline_scope(time.monotonic() + timeout):
            answer = self.transport.request("POST", COMPUTE_QUEUE_JOB_RUNS, json_body={"jobs": list(lookups)},
                                            timeout=timeout, idempotent=True)
        return get_items(answer.json() if answer.content else {}, "jobs")

    def list_idle_alerts(self, *, should_include_cleared: bool = False) -> list[dict[str, Any]]:
        """``GET /v1/compute/idle-alerts``: open idle alerts (a whole machine or some GPUs unused), or all.
        A bare 404 means idle alerts are off for this server."""
        query = {"include_cleared": "true"} if should_include_cleared else None
        return get_items(self.transport.get(COMPUTE_IDLE_ALERTS, params=query), "alerts")

    def get_idle_action(self) -> dict[str, Any]:
        """``GET /v1/compute/idle-action``: what you hear when a machine goes idle: `email` (after
        `after_minutes`), `digest` (stalled jobs are still emailed) or `off`. `digest_available` False under `digest`:
        no digest reaches you, so you are emailed. `settings_url`: where you change it."""
        return _get_object(self.transport.get(COMPUTE_IDLE_ACTION))

    def get_compute_usage(
        self,
        *,
        from_at: str | None = None,
        to_at: str | None = None,
        bucket: str | None = None,
        cluster: str | None = None,
    ) -> dict[str, Any]:
        """``GET /v1/compute/insights``: known, reported and busy GPU-hours per bucket and cluster, utilization
        and the estimated cost of priced GPU-hours. Times are ISO 8601; default the last 7 days."""
        query = {key: value for key, value in (("from", from_at), ("to", to_at), ("bucket", bucket),
                                                ("cluster", cluster)) if value}
        return _get_object(self.transport.get(COMPUTE_INSIGHTS, params=query or None))

    def get_machine_history(
        self,
        machine_id: str,
        *,
        keys: list[str] | None = None,
        gpu_uuid: str | None = None,
        from_at: str | None = None,
        to_at: str | None = None,
    ) -> dict[str, Any]:
        """``GET /v1/compute/machines/{id}/series``: a machine's 60 s metric windows (default the last hour, at most
        7 days). ``gpu_uuid`` "" asks for machine-level series only. Shorten it with `summarize_series`."""
        query: dict[str, str] = {}
        if keys:
            query["keys"] = ",".join(keys)
        if gpu_uuid is not None:
            query["gpu_uuid"] = gpu_uuid
        if from_at:
            query["from"] = from_at
        if to_at:
            query["to"] = to_at
        return _get_object(self.transport.get(COMPUTE_MACHINE_SERIES.format(machine_id=_quote(machine_id)),
                                              params=query or None))

    def list_run_gpus(self, run: str) -> list[dict[str, Any]]:
        """``GET /v1/runs/{id or slug}/gpus``: each stint of the run on one GPU, with its machine. 404 when the
        run does not exist or you cannot read it."""
        return get_items(self.transport.get(RUN_GPUS.format(run_ref=_quote(run))), "stints")

    def get_run_machine_curves(self, run: str, *, max_points: int = 60) -> dict[str, Any]:
        """``GET /v1/runs/{id or slug}/machine-curves``: the run's GPU, RAM and power as its machines measured them, for
        the metrics it did not send itself: ``curves``, each with its ``machine``, ``key``, ``gpu_index``, ``min``, ``mean``,
        ``max``, at most ``max_points`` ``points`` and a ``note`` of what else is in it."""
        return _get_object(self.transport.get(RUN_MACHINE_CURVES.format(run_ref=_quote(run)),
                                              params={"max_points": str(int(max_points))}))

    def register_cluster_machines(self, page: Mapping[str, Any]) -> dict[str, Any]:
        """``POST /v1/compute/clusters/machines``: one page of a connected cluster's machine list (T7)."""
        return dict(self.transport.post(COMPUTE_CLUSTERS_MACHINES, dict(page)) or {})

    def save_queue_access(self, access: Mapping[str, Any]) -> None:
        """``PUT /v1/compute/clusters/queue-access``: where people reach a cluster's scheduler server and how they
        sign in, as connect set it up (T7)."""
        self.transport.put(COMPUTE_CLUSTERS_QUEUE_ACCESS, dict(access))

    def create_enrollment_token(
        self,
        name: str,
        *,
        kind: str,
        labels: Mapping[str, str] | None = None,
        max_machines: int | None = None,
        expires_in_seconds: int | None = None,
        runs_submit_key_id: str | None = None,
        is_for_jobs: bool = False,
    ) -> dict[str, Any]:
        """``POST /v1/compute/enrollment-tokens``: the new token, its secret included this once.
        ``kind`` (required): ``"single_use"`` installs one machine within 2 h (no ``max_machines`` above 1);
        ``"reusable"`` enrolls until it expires (a cluster, pod jobs, many hosts).
        ``runs_submit_key_id``: a SkyPilot queue reader's server key (yours), revoked with the token's cluster.
        ``is_for_jobs``: jobs a launcher starts later enroll with it, so removing one machine keeps it."""
        if not str(name or "").strip():
            raise errors.ValidationError("name the enrollment token")
        kinds = [item.value for item in EnrollmentTokenKind]
        if str(kind) not in kinds:
            raise errors.ValidationError(f"kind is one of {', '.join(kinds)}")
        body: dict[str, Any] = {"name": str(name).strip(), "kind": str(kind)}
        if labels:
            body["labels"] = dict(labels)
        if max_machines is not None:
            body["max_machines"] = int(max_machines)
        if expires_in_seconds is not None:
            body["expires_in_seconds"] = int(expires_in_seconds)
        if runs_submit_key_id:
            body["runs_submit_key_id"] = str(runs_submit_key_id)
        if is_for_jobs:
            body["is_for_jobs"] = True
        return dict(self.transport.post(COMPUTE_ENROLLMENT_TOKENS, body) or {})

    def list_enrollment_tokens(self) -> list[dict[str, Any]]:
        """``GET /v1/compute/enrollment-tokens``: the team's tokens, never their secrets."""
        return get_items(self.transport.get(COMPUTE_ENROLLMENT_TOKENS), "tokens")

    def revoke_enrollment_token(self, token_id: str, *, should_revoke_machines: bool = False) -> None:
        """``DELETE /v1/compute/enrollment-tokens/{id}``: no new machine joins with it; joined machines stay, unless
        ``should_revoke_machines`` (``?revoke_machines=true``), which revokes the machines it enrolled too."""
        query = {"revoke_machines": "true"} if should_revoke_machines else None
        self.transport.request("DELETE", COMPUTE_ENROLLMENT_TOKEN.format(token_id=_quote(token_id)), params=query,
                               idempotent=True)


def get_items(answer: Any, key: str) -> list[dict[str, Any]]:
    """A list answer as is; an object's ``key`` (or ``items``) list; anything else, empty."""
    if isinstance(answer, Mapping):
        answer = answer.get(key, answer.get("items"))
    return [dict(item) for item in answer or () if isinstance(item, Mapping)] if isinstance(answer, list) else []


def describe_idle_action(answer: Mapping[str, Any]) -> str | None:
    """A `get_idle_action` answer as a sentence, for the CLI and the MCP tool. None when the server names no action. One this CLI does not know is said by its name."""
    action = answer.get("action")
    if not action:
        return None
    if action == IdleActionKind.digest and answer.get("digest_available") is False:
        return _DIGEST_LOST
    if action == IdleActionKind.email and (minutes := answer.get("after_minutes")):  # absent on an older server
        return f"Probe emails you once a machine sits idle for {f'{minutes // 60} h' if minutes >= 60 else f'{minutes} min'}."
    return _IDLE_ACTIONS.get(action) or f"When a machine goes idle, Probe does: {action}."


def read_run_compute(client: Any, run: str, *, max_points: int = 60) -> dict[str, Any]:
    """What a run's machines say of it: its ``stints`` (`list_run_gpus`) and, once it has one, the ``curves``
    (`get_run_machine_curves`). No ``curves`` key from an older server; a ``note`` when they could not be read."""
    stints = client.list_run_gpus(run)
    if not stints:
        return {"stints": stints}
    try:
        return {"stints": stints, **client.get_run_machine_curves(run, max_points=max_points)}
    except errors.NotFoundError as exc:
        if not errors.is_route_absent(exc):
            raise
        return {"stints": stints}
    except (errors.ServerError, errors.TransportError) as exc:
        return {"stints": stints, "note": f"The machines' curves could not be read: {exc}"}


def summarize_series(history: Mapping[str, Any], *, max_points: int = 60) -> list[dict[str, Any]]:
    """Each series of a `get_machine_history` answer as last/min/mean/max plus at most ``max_points`` points
    (bucket means, each stamped with its bucket's last time). 7 days is 10,080 windows per key per GPU."""
    out = []
    for series in history.get("series") or ():
        points = [point for point in series.get("points") or ()
                  if isinstance(point, Mapping) and _is_number(point.get("value"))]
        values = [float(point["value"]) for point in points]
        out.append({
            "key": series.get("key"),
            "gpu_uuid": series.get("gpu_uuid"),
            "dims": series.get("dims") or {},
            "count": len(values),
            "last": values[-1] if values else None,
            "last_at": points[-1].get("at") if points else None,
            "min": min(values) if values else None,
            "mean": _get_mean(values) if values else None,
            "max": max(values) if values else None,
            "points": _build_bucket_points(points, max(1, max_points)),
        })
    return out


def _build_bucket_points(points: list[Mapping[str, Any]], max_points: int) -> list[dict[str, Any]]:
    if len(points) <= max_points:
        return [{"at": point.get("at"), "value": float(point["value"])} for point in points]
    size = -(-len(points) // max_points)  # ceil: every bucket but the last holds `size` points
    buckets = [points[start:start + size] for start in range(0, len(points), size)]
    return [{"at": bucket[-1].get("at"), "value": _get_mean([float(point["value"]) for point in bucket])}
            for bucket in buckets]


def _get_mean(values: list[float]) -> float:
    """Divided first, so values near 1e308 never sum past the float range."""
    return math.fsum(value / len(values) for value in values)


def _is_number(value: Any) -> bool:
    """A finite int or float: not a bool, NaN or infinity."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _get_object(answer: Any) -> dict[str, Any]:
    return dict(answer) if isinstance(answer, Mapping) else {}


def _quote(segment: str) -> str:
    value = str(segment or "").strip().removeprefix("id:")
    if not value:
        raise errors.ValidationError("name the machine or token: an id can't be empty")
    if value in {".", ".."}:  # quote() keeps dots: `/v1/runs/../gpus` would read another route
        raise errors.ValidationError(f"{value!r} is not an id")
    return quote(value, safe="")

"""Transactional PostgreSQL queue for multi-process Harbor workers."""

from __future__ import annotations

import os
import re
import socket
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from psycopg.types.json import Jsonb

from cosmosforge.core.k8s.capacity_wait import WAIT_REASONS
from cosmosforge.core.providers.qwen import QWEN_MODEL
from cosmosforge.server import store
from cosmosforge.server.queue import capacity, limits, reads, rollout_trials, writes
from cosmosforge.server.queue.postgres_connections import connect as _connect
from cosmosforge.server.queue.reads import snapshots
from cosmosforge.server.queue.writes.schema import (
    DEFAULT_WORKER_GENERATION, initialize as initialize, migrate_sqlite as migrate_sqlite,
)

LEASE_SECONDS = 90
DOCKER_START_INTERVAL_SECONDS = 5
K8S_START_WINDOW_SECONDS = 30
K8S_START_LIMIT = 12
MAX_RETRIES = int(os.environ.get("COSMOSFORGE_MAX_RETRIES", "1"))
_cancel_poll_lock = threading.Lock()
_cancel_poll_due = 0.0
_cancel_keys = frozenset()
_COUNTS_TOWARD_ROLLOUT_CAP = (
    f"kind='rollout' AND COALESCE(settings->>'model', '')<>'{QWEN_MODEL}'"
)
_DISPATCH_ORDER = "ORDER BY submitted_at, ordinal, run_id FOR UPDATE SKIP LOCKED LIMIT 1"
_CONCURRENCY_CHECK = """(cf_jobs.settings->>'concurrency' IS NULL OR
    (SELECT COUNT(*) FROM cf_jobs active
     WHERE active.run_id=cf_jobs.run_id AND active.state='running'
       AND (cf_jobs.settings->>'rollout_task_id' IS NULL OR
            active.settings->>'rollout_task_id'=cf_jobs.settings->>'rollout_task_id'))
    < (cf_jobs.settings->>'concurrency')::integer)
    AND (cf_jobs.settings->>'run_concurrency' IS NULL OR
         (SELECT COUNT(*) FROM cf_jobs active
          WHERE active.run_id=cf_jobs.run_id AND active.state='running')
         < (cf_jobs.settings->>'run_concurrency')::integer)"""
_CAPACITY_READY = """COALESCE((settings->>'capacity_retry_at')::double precision, 0)
                      <= extract(epoch FROM now())"""
_CLEAR_ATTEMPT = """attempt_id=NULL, runner_pid=NULL, worker_pid=NULL, worker_tid=NULL,
    worker_host=NULL, lease_expires_at=NULL, claimed_at=NULL, restart_requested=false"""
if MAX_RETRIES < 0:
    raise ValueError("COSMOSFORGE_MAX_RETRIES must be nonnegative")


def _validate_generation(value: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", value):
        raise ValueError("Worker generation must be 1-64 letters, digits, dots, underscores or hyphens")
    return value


def worker_generation() -> str:
    return _validate_generation(os.environ.get("COSMOSFORGE_WORKER_GENERATION",
                                               DEFAULT_WORKER_GENERATION))


def activate_workers(generation: str, *, expected: str) -> None:
    generation = _validate_generation(generation)
    expected = _validate_generation(expected)
    with _connect() as db:
        db.execute("SET LOCAL lock_timeout = '10s'")
        # Take the claim lock so every old claim finishes before this switch commits.
        db.execute("SELECT active FROM cf_capacity WHERE id=1 FOR UPDATE")
        result = db.execute("""UPDATE cf_worker_dispatch SET generation=%s
            WHERE id=1 AND generation=%s""", (generation, expected))
        if result.rowcount != 1:
            raise ValueError(f"Active worker generation is no longer {expected!r}")


def worker_status() -> dict:
    with _connect() as db:
        row = db.execute("""SELECT generation, (SELECT count(*) FROM cf_jobs
            WHERE state='running' AND worker_host=%s AND worker_pid=%s) AS running
            FROM cf_worker_dispatch WHERE id=1""",
            (socket.gethostname(), os.getpid())).fetchone()
    generation = worker_generation()
    return {"generation": generation, "active_generation": row["generation"],
            "claiming": generation == row["generation"], "running": row["running"]}


def recover_stopped_worker(pid: int) -> int:
    """Mark attempts of a stopped local worker for restart without using a retry."""
    if pid <= 1 or _worker_alive(pid, None, socket.gethostname()):
        raise ValueError("Worker PID must identify a stopped local process")
    with _connect() as db:
        result = db.execute("""UPDATE cf_jobs SET restart_requested=true,
            lease_expires_at=now() WHERE state='running' AND worker_host=%s AND worker_pid=%s""",
            (socket.gethostname(), pid))
        return result.rowcount


def prepare_submission(owner, task_ids, kind, settings):
    prepared = {task_id: capacity.prepare(owner, task_id, kind, limits.task_settings(settings, task_id))
                for task_id in task_ids}
    return [entry for ordinal, task_id in enumerate(task_ids)
               for entry in rollout_trials.dispatch(task_id, prepared[task_id], kind, ordinal)]


def submit_prepared(run_id, owner, kind, entries):
    with _connect() as db:
        db.execute("INSERT INTO cf_user_capacity VALUES (%s, 0) ON CONFLICT DO NOTHING",
                   (owner,))
        with db.cursor() as cursor:
            writes.enqueue(cursor, "cf_jobs", "%s", Jsonb, run_id, owner, kind, entries)


def submit(run_id: str, owner: str, task_ids: list[str], kind: str, settings: dict) -> None:
    submit_prepared(run_id, owner, kind, prepare_submission(owner, task_ids, kind, settings))


def try_claim() -> dict | None:
    return claim(wait_for_lock=False)


def claim(global_limit: int | None = None, user_limit: int | None = None, *,
          wait_for_lock: bool = True) -> dict | None:
    from cosmosforge.server.queue.admission import aging, local

    policy = limits.policy(global_limit, user_limit)
    budgets = limits.pools(policy)
    generation = worker_generation()
    worker_host = socket.gethostname()
    with _connect() as db:
        # Serialize claims across processes while counting each backend separately.
        lock = "SELECT active FROM cf_capacity WHERE id=1 FOR UPDATE"
        if not wait_for_lock:
            if not db.execute("SELECT 1 FROM cf_jobs WHERE state='queued' LIMIT 1").fetchone():
                return None
            lock += " SKIP LOCKED"
        if db.execute(lock).fetchone() is None:
            return None
        # Read after taking the lock: a concurrent activation may have just committed.
        active = db.execute("SELECT generation FROM cf_worker_dispatch WHERE id=1").fetchone()
        if active["generation"] != generation:
            return None
        # Local Harbor and kubectl processes allocate memory after claim. Count
        # their warm-up window across worker generations under the claim lock.
        rows = db.execute(f"""SELECT owner, 'queued' AS state, NULL AS k8s, 0 AS n, 0 AS rollout_n,
                   0 AS starting
            FROM cf_jobs WHERE state='queued' GROUP BY owner
            UNION ALL
            SELECT owner, 'running', {reads.POSTGRES_K8S} AS k8s, COUNT(*),
                   COUNT(*) FILTER (WHERE {_COUNTS_TOWARD_ROLLOUT_CAP}),
                   COUNT(*) FILTER (WHERE worker_host=%s AND
                       claimed_at > statement_timestamp() - %s * interval '1 second')
            FROM cf_jobs WHERE state='running' GROUP BY owner, k8s
            ORDER BY owner""", (worker_host, K8S_START_WINDOW_SECONDS)).fetchall()
        owners = [row["owner"] for row in rows if row["state"] == "queued"]
        if not owners:
            return None
        usage = [row for row in rows if row["state"] == "running"]
        k8s_starting = sum(row["starting"] for row in usage if row["k8s"])
        rollout_free, rollout_by_owner = limits.rollout_slots(policy, usage)
        dispatch = db.execute("""SELECT last_owner,
            COALESCE(next_claim_at <= clock_timestamp(), true) AS docker_ready
            FROM cf_scheduler LEFT JOIN cf_docker_dispatch ON worker_host=%s
            WHERE id=1""", (worker_host,)).fetchone()
        physical_fallback = None
        local_resources = False
        reservation = aging.reserved_job(
            db, policy, usage, owners, budgets, rollout_free, rollout_by_owner,
            _CONCURRENCY_CHECK, _CAPACITY_READY, _COUNTS_TOWARD_ROLLOUT_CAP)
        for owner, pools in limits.available_pools(
                policy, usage, owners, dispatch["last_owner"], budgets):
            allow_rollout = rollout_free > 0 and rollout_by_owner[owner] < limits.rollout_budget(policy, owner)
            for k8s in pools:
                if k8s and k8s_starting >= K8S_START_LIMIT:
                    continue
                if not k8s and not dispatch["docker_ready"]:
                    continue
                if not k8s and reservation and owner != reservation['owner']:
                    continue
                if not k8s:
                    if local_resources is False:
                        local_resources = local.remaining(db, worker_host)
                    if local_resources is None:
                        continue
                resources = None if k8s else local_resources
                if not k8s and reservation:
                    row = _first_queued(db, owner, False, allow_rollout,
                        _CAPACITY_READY + ' AND run_id=%s AND task_id=%s',
                        reservation['run_id'], reservation['task_id'], resources=resources)
                    if row is None:
                        continue  # Preserve local headroom; K8s work can still claim.
                else:
                    row = _first_queued(db, owner, k8s, allow_rollout, _CAPACITY_READY,
                                        resources=resources)
                switched = False
                if row is None and not k8s:
                    if physical_fallback is None:
                        physical_fallback = capacity.docker_fallback_enabled()
                    if physical_fallback:
                        row = _physical_fallback(db, owner, allow_rollout, resources)
                    if row is not None:
                        settings = capacity.switched(row["settings"], "docker")
                        settings["fallback_reason"] = "Kubernetes nodes had insufficient resources"
                        settings.pop("capacity_retry_at", None)
                        settings.pop("capacity_wait", None)
                        row["settings"] = settings
                        switched = True
                if row is None and (not k8s) not in pools:
                    target = "k8s" if k8s else "docker"
                    row = _first_queued(db, owner, not k8s, allow_rollout,
                        "settings->>'capacity_fallback'=%s AND settings->>'capacity_wait' IS NULL", target,
                        resources=resources)
                    if row is not None:
                        row["settings"] = capacity.switched(row["settings"], target)
                        switched = True
                if row is not None:
                    if os.environ.get("COSMOSFORGE_BINGXING_CONCURRENCY"):
                        from cosmosforge.server.queue.admission.providers import park_if_full
                        if park_if_full(db, row):
                            continue
                    job = _claim_job(db, row, owner, switched)
                    if not k8s:
                        db.execute("""INSERT INTO cf_docker_dispatch (worker_host, next_claim_at)
                            VALUES (%s, clock_timestamp() + %s * interval '1 second')
                            ON CONFLICT (worker_host) DO UPDATE
                            SET next_claim_at=EXCLUDED.next_claim_at""",
                            (worker_host, DOCKER_START_INTERVAL_SECONDS))
                    return job
        return None


def _first_queued(db, owner, k8s, allow_rollout, condition, *params, resources=None):
    from cosmosforge.server.queue.admission import local

    if resources is not None:
        condition += " AND " + local.FITS
        params = (*params, *resources)
    return db.execute(f"""SELECT * FROM cf_jobs WHERE owner=%s AND state='queued'
        AND COALESCE((settings->>'k8s')::boolean, false)=%s
        AND (%s OR NOT ({_COUNTS_TOWARD_ROLLOUT_CAP}))
        AND {condition} AND {_CONCURRENCY_CHECK} {_DISPATCH_ORDER}""",
        (owner, k8s, allow_rollout, *params)).fetchone()


def _claim_job(db, row, owner, switched):
    attempt_id = uuid.uuid4()
    now = datetime.now(timezone.utc)
    if os.environ.get("COSMOSFORGE_BINGXING_CONCURRENCY"):
        row["settings"]["provider_managed"] = True
        switched = True
    assignment = ", settings=%s" if switched else ""
    routing = (Jsonb(row["settings"]),) if switched else ()
    db.execute(f"""WITH claim AS (
        UPDATE cf_jobs SET state='running', attempt_id=%s, claimed_at=%s, lease_expires_at=%s,
        worker_pid=%s, worker_tid=%s, worker_host=%s{assignment}
        WHERE run_id=%s AND task_id=%s RETURNING owner
    ), capacity AS (
        UPDATE cf_capacity SET active=active+1 WHERE id=1 AND EXISTS (SELECT 1 FROM claim) RETURNING id
    ), account AS (
        UPDATE cf_user_capacity SET active=active+1 WHERE owner=(SELECT owner FROM claim)
        AND EXISTS (SELECT 1 FROM capacity)
    )
    UPDATE cf_scheduler SET last_owner=%s WHERE id=1 AND EXISTS (SELECT 1 FROM capacity)""",
    (attempt_id, now, now + timedelta(seconds=LEASE_SECONDS), os.getpid(),
     threading.get_native_id(), socket.gethostname(), *routing, row["run_id"], row["task_id"], owner))
    return {**row, "state": "running", "attempt_id": str(attempt_id)}


def _physical_fallback(db, owner, allow_rollout, resources):
    from cosmosforge.server.queue.admission import local

    candidates = f"""owner=%s AND state='queued' AND settings->>'capacity_wait'='nodes'
                    AND (%s OR NOT ({_COUNTS_TOWARD_ROLLOUT_CAP}))
                    AND COALESCE(settings->>'physical_fallback',
                                 settings->>'capacity_fallback')='docker'
                    AND settings ? 'local_resources'"""
    return db.execute(f"""SELECT * FROM cf_jobs WHERE {candidates}
        AND {local.FITS}
        AND {_CONCURRENCY_CHECK}
        {_DISPATCH_ORDER}""",
        (owner, allow_rollout, *resources)).fetchone()


def _release_capacity(db, owner):
    db.execute("""WITH capacity AS (UPDATE cf_capacity SET active=active-1 WHERE id=1 RETURNING id)
        UPDATE cf_user_capacity SET active=active-1 WHERE owner=%s
        AND EXISTS (SELECT 1 FROM capacity)""", (owner,))


def defer_capacity(run_id, task_id, attempt_id, reason):
    if reason not in WAIT_REASONS:
        raise ValueError("unknown capacity wait reason")
    with _connect() as db:
        row = db.execute("""SELECT owner, settings, cancel_requested FROM cf_jobs
            WHERE run_id=%s AND task_id=%s AND attempt_id=%s AND state='running'
            FOR UPDATE""", (run_id, task_id, attempt_id)).fetchone()
        if row is None:
            return False
        cancelled = row["cancel_requested"]
        settings = row["settings"]
        waits = settings.get("capacity_waits", 0) + 1
        settings.update(capacity_wait=reason, capacity_waits=waits,
                        capacity_retry_at=time.time() + min(300, 20 * 2 ** min(waits - 1, 4)))
        if reason == "waiting_for_provider":
            settings["capacity_retry_at"] = time.time() + 15
        db.execute(f"""UPDATE cf_jobs SET state=%s, settings=%s, {_CLEAR_ATTEMPT},
            finished_at=CASE WHEN %s THEN now() ELSE NULL END
            WHERE run_id=%s AND task_id=%s""",
            ("cancelled" if cancelled else "queued", Jsonb(settings), cancelled, run_id, task_id))
        _release_capacity(db, row["owner"])
        return True


def _update_attempt(run_id, task_id, attempt_id, assignment, value):
    with _connect() as db:
        return db.execute(f"""UPDATE cf_jobs SET {assignment}
            WHERE run_id=%s AND task_id=%s AND attempt_id=%s AND state='running'""",
            (value, run_id, task_id, attempt_id)).rowcount == 1


def heartbeat(run_id: str, task_id: str, attempt_id: str) -> bool:
    return _update_attempt(run_id, task_id, attempt_id,
                           "lease_expires_at=now()+(%s * interval '1 second')", LEASE_SECONDS)


def attach_runner(run_id: str, task_id: str, attempt_id: str, pid: int) -> bool:
    return _update_attempt(run_id, task_id, attempt_id, "runner_pid=%s", pid)


def cancel_run(run_id: str, owner: str) -> dict:
    with _connect() as db:
        cancelled, stopping = writes.cancellation(db, "cf_jobs", "%s", run_id, owner, postgres=True)
        db.execute("""UPDATE cf_jobs SET
            state=CASE WHEN state='queued' THEN 'cancelled' ELSE state END,
            finished_at=CASE WHEN state='queued' THEN now() ELSE finished_at END,
            cancel_requested=cancel_requested OR state='running'
            WHERE run_id=%s AND owner=%s AND state IN ('queued','running')""", (run_id, owner))
        result = {"cancelled": cancelled, "stopping": stopping}
        if stopping:
            result.update(state="cancelling", cancel_requested=True)
        return result


def cancellation_requested(run_id: str, task_id: str, attempt_id: str) -> bool:
    with _connect() as db:
        row = db.execute("""SELECT cancel_requested FROM cf_jobs
            WHERE run_id=%s AND task_id=%s AND attempt_id=%s AND state='running'""",
            (run_id, task_id, attempt_id)).fetchone()
        return bool(row and row["cancel_requested"])


def poll_cancellation(run_id: str, task_id: str, attempt_id: str) -> bool:
    global _cancel_keys, _cancel_poll_due
    if time.monotonic() >= _cancel_poll_due and _cancel_poll_lock.acquire(blocking=False):
        try:
            if time.monotonic() >= _cancel_poll_due:
                try:
                    with _connect() as db:
                        rows = db.execute("""SELECT run_id, task_id, attempt_id FROM cf_jobs
                            WHERE state='running' AND cancel_requested AND worker_pid=%s
                            AND worker_host=%s""", (os.getpid(), socket.gethostname())).fetchall()
                    _cancel_keys = frozenset((row["run_id"], row["task_id"], str(row["attempt_id"]))
                                             for row in rows)
                finally:
                    _cancel_poll_due = time.monotonic() + 1
        finally:
            _cancel_poll_lock.release()
    return (run_id, task_id, attempt_id) in _cancel_keys


def finish(run_id: str, task_id: str, *, attempt_id: str | None = None,
           report: dict | None = None, error: str | None = None) -> bool:
    if attempt_id is None:
        raise ValueError("attempt_id is required for PostgreSQL jobs")
    if not isinstance(attempt_id, str):
        return False
    with _connect() as db:
        row = db.execute("""SELECT owner, ordinal, cancel_requested FROM cf_jobs
            WHERE run_id=%s AND task_id=%s AND state='running' AND attempt_id::text=%s
            FOR UPDATE""", (run_id, task_id, attempt_id)).fetchone()
        if row is None:
            return False
        report_path, error = writes.persist(run_id, row["ordinal"], report, error)
        state = "cancelled" if row["cancel_requested"] else "error" if error else "done"
        db.execute("""UPDATE cf_jobs SET state=%s, report_path=%s, error=%s,
            passed=%s, finished_at=now(), lease_expires_at=NULL, restart_requested=false
            WHERE run_id=%s AND task_id=%s""",
            (state, report_path, error, bool(report.get("passed")) if report else None,
             run_id, task_id))
        _release_capacity(db, row["owner"])
        return True


def snapshot(run_id: str, include_report: bool = True) -> dict | None:
    with _connect() as db:
        rows = db.execute("""SELECT task_id, state, attempt_id, error, passed, report_path,
            cancel_requested, settings
            FROM cf_jobs WHERE run_id=%s ORDER BY ordinal""", (run_id,)).fetchall()
    return snapshots.build(run_id, rows, include_report, postgres=True)


def catalog_snapshots(selected):
    with _connect() as db:
        rows = db.execute("""SELECT run_id, task_id, state, attempt_id, error, passed, report_path,
            cancel_requested, settings
            FROM cf_jobs WHERE run_id = ANY(%s) ORDER BY run_id, ordinal""",
                          (list(selected),)).fetchall()
    return snapshots.for_catalog(selected, rows, postgres=True)


def counts() -> tuple[int, int]:
    with _connect() as db:
        return reads.counts(db, "cf_jobs")


def _worker_alive(pid: int, tid: int | None, host: str) -> bool:
    if host != socket.gethostname():
        return True
    try:
        if tid is not None:
            return Path(f"/proc/{pid}/task/{tid}").is_dir()
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def reconcile_expired() -> int:
    """Release a dead attempt only after no Harbor process or container remains."""
    from cosmosforge.server.execution import worker_runtime
    from cosmosforge.server.execution.recovery import preserve

    def read_result(path):
        result = store.read_optional_json(path)
        return result if isinstance(result, dict) and (
            "report" in result or "error" in result or result.get("capacity_wait") in WAIT_REASONS
        ) else None

    released = 0
    with _connect() as db:
        candidates = db.execute("""SELECT run_id, task_id, worker_pid, worker_host,
            worker_tid, attempt_id, settings FROM cf_jobs WHERE state='running'
            AND lease_expires_at < now()""").fetchall()
    for candidate in candidates:
        run_id, task_id = candidate["run_id"], candidate["task_id"]
        attempt_id = str(candidate["attempt_id"])
        key = (run_id, task_id, attempt_id)
        result_path = worker_runtime.task_runner.result_path(run_id, task_id, attempt_id)
        result = read_result(result_path)
        root = worker_runtime.attempt_root(*key)
        clean = result is not None and worker_runtime.active_resources(*key) is False
        if clean and not candidate["settings"].get("k8s"):
            clean = worker_runtime.cleanup_networks(root)
        if not clean:
            # Pool threads can outlive their attempts. A result or explicit abandonment
            # lets us recover once the local process group is gone.
            abandoned = store.read_optional_json(result_path.with_name("abandoned.json"))
            abandoned = isinstance(abandoned, dict) and abandoned.get("attempt_id") == attempt_id
            completed = (candidate["worker_host"] == socket.gethostname()
                         and (result is not None or abandoned)
                         and not worker_runtime._attempt_process_groups(root, attempt_id))
            if not completed and candidate["worker_pid"] and _worker_alive(
                    candidate["worker_pid"], candidate["worker_tid"], candidate["worker_host"]):
                continue
            if (completed and not preserve(root)) or not worker_runtime.stop_attempt(*key):
                continue
        # A runner can finish between the initial read and resource cleanup.
        if result is None:
            result = read_result(result_path)
        if result is None:
            released += _recover_lost(*key)
        elif result.get("capacity_wait"):
            released += defer_capacity(*key, result["capacity_wait"])
        else:
            released += finish(run_id, task_id, report=result.get("report"), error=result.get("error"),
                               attempt_id=attempt_id)
    return released


def _recover_lost(run_id, task_id, attempt_id):
    with _connect() as db:
        row = db.execute(f"""WITH lost AS (
            SELECT run_id, task_id, CASE WHEN cancel_requested THEN 'cancelled'
                WHEN restart_requested OR retries < %s THEN 'queued' ELSE 'error' END AS next_state
            FROM cf_jobs WHERE run_id=%s AND task_id=%s AND attempt_id=%s
            AND state='running' AND lease_expires_at < now() FOR UPDATE
        )
        UPDATE cf_jobs AS job SET state=lost.next_state, {_CLEAR_ATTEMPT},
            error=CASE lost.next_state WHEN 'cancelled' THEN 'cancelled after worker loss'
                WHEN 'error' THEN 'worker lost after Harbor stopped; inspect retained artifacts' END,
            finished_at=CASE WHEN lost.next_state <> 'queued' THEN now() END,
            retries=job.retries+CASE WHEN job.restart_requested THEN 0 ELSE 1 END
        FROM lost WHERE job.run_id=lost.run_id AND job.task_id=lost.task_id RETURNING job.owner""",
        (MAX_RETRIES, run_id, task_id, attempt_id)).fetchone()
        if row is None:
            return False
        _release_capacity(db, row["owner"])
        return True


def expired_count() -> int:
    with _connect() as db:
        return db.execute("""SELECT COUNT(*) AS n FROM cf_jobs WHERE state='running'
            AND lease_expires_at < now()""").fetchone()["n"]


def recover() -> None:
    reconcile_expired()


def migrate_reports() -> int:
    return 0

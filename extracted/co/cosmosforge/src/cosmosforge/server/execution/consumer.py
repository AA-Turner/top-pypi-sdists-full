"""Queue consumers shared by the standalone worker and combined service."""

import json
import logging
import os
import random
import threading
import time

from cosmosforge.core.k8s.capacity_wait import CapacityWait
from cosmosforge.server import store
from cosmosforge.server.execution import task_runner
from cosmosforge.server.execution.worker_runtime import UnfencedAttempt, run_isolated
from cosmosforge.server.queue import job_queue, limits, capacity

_logger = logging.getLogger(__name__)


def _finish(job, attempt_id, *, error=None, report=None, capacity_wait=None):
    delay = 0.5
    while True:
        try:
            if capacity_wait:
                job_queue.defer_capacity(job["run_id"], job["task_id"], attempt_id, capacity_wait)
            else:
                outcome = {"error": error} if error else {"report": report}
                job_queue.finish(job["run_id"], job["task_id"], attempt_id=attempt_id, **outcome)
            return
        except job_queue.connection_errors:
            if delay == 0.5:
                _logger.warning("queue result write unavailable for %s/%s; retrying",
                                job["run_id"], job["task_id"])
            time.sleep(random.uniform(delay / 2, delay))
            delay = min(delay * 2, 10)


def _worker(stop, claim_lock):
    delay = 0.25
    while not stop.is_set():
        try:
            # Let only one thread per process poll the database at a time.
            job = None
            if claim_lock.acquire(blocking=False):
                try:
                    if not stop.is_set() and capacity.controller_ready():
                        job = job_queue.try_claim()
                finally:
                    claim_lock.release()
        except Exception:
            _logger.exception("queue claim failed")
            stop.wait(1)
            continue
        if job is None:
            stop.wait(random.uniform(delay / 2, delay))
            delay = min(2 * delay, 2.0)
            continue
        delay = 0.25
        attempt_id = job.get("attempt_id")
        heartbeat_stop = threading.Event()
        if attempt_id:
            def send_heartbeats():
                while not heartbeat_stop.wait(30):
                    try:
                        if not job_queue.heartbeat(job["run_id"], job["task_id"], attempt_id):
                            return
                    except Exception:
                        _logger.exception("queue heartbeat failed")
            threading.Thread(target=send_heartbeats, daemon=True,
                             name=f"cf-heartbeat-{job['run_id']}").start()
        try:
            settings = (job["settings"] if isinstance(job["settings"], dict)
                        else json.loads(job["settings"]))
            if attempt_id:
                report, error = run_isolated(job, settings)
            else:
                report = task_runner._execute({**job, "settings": settings}, isolated=False)
                error = None
            _finish(job, attempt_id, error=error, report=report if not error else None)
        except CapacityWait as exc:
            _finish(job, attempt_id, capacity_wait=str(exc))
        except UnfencedAttempt:
            result = task_runner.result_path(job["run_id"], job["task_id"], attempt_id)
            path = result.with_name("abandoned.json")
            store._write_json(path, {"attempt_id": attempt_id})
            _logger.exception("attempt resources remain active for %s/%s",
                              job["run_id"], job["task_id"])
        except Exception as e:  # noqa: BLE001 - worker must survive any failure
            try:
                _finish(job, attempt_id, error=str(e))
            except Exception:
                _logger.exception("queue finish failed for %s/%s", job["run_id"], job["task_id"])
        finally:
            heartbeat_stop.set()


class Worker:
    def __init__(self):
        self.stop = threading.Event()
        self.claim_lock = threading.Lock()
        self.threads = []

    def start(self):
        worker_count = limits.worker_count()
        job_queue.initialize()
        job_queue.migrate_reports()
        job_queue.migrate_sqlite()
        job_queue.recover()
        from cosmosforge.server.execution.networks import recover_networks

        if os.environ.get("COSMOSFORGE_SKIP_STARTUP_NETWORK_SWEEP") != "1":
            recover_networks()
        self.grow(worker_count)
        if os.environ.get("COSMOSFORGE_LOCAL_SERVICE") == "1":
            from cosmosforge.server.local.concurrency import watch
            watch(self)
        threading.Thread(target=self._reconcile, daemon=True, name="cf-reconciler").start()

    def grow(self, count):
        # Shrinking admission never terminates running tasks. Retain idle threads;
        # PostgreSQL checks the current limit transactionally for every claim.
        for index in range(len(self.threads), count):
            if self.stop.is_set():
                break
            thread = threading.Thread(target=_worker, args=(self.stop, self.claim_lock),
                                      daemon=True, name=f"cf-worker-{index}")
            thread.start()
            self.threads.append(thread)

    def _reconcile(self):
        while not self.stop.wait(30):
            try:
                job_queue.reconcile_expired()
                from cosmosforge.server.queue.writes import followup
                followup.reconcile()
                if os.environ.get("COSMOSFORGE_BINGXING_CONCURRENCY"):
                    from cosmosforge.server.queue.admission.probes import reconcile
                    reconcile()
            except Exception:
                _logger.exception("queue reconciliation failed")

    def wait(self):
        for thread in self.threads:
            thread.join()

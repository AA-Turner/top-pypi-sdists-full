"""Schedule single-flight collection independent of browser traffic."""

import logging
import threading
import time
from datetime import datetime, timezone

from . import artifacts, source
from .history import HISTORY_SECONDS, History

LOG = logging.getLogger(__name__)


def live(dsn, root):
    from cosmosforge.server.queue.limits import policy

    counts, rows, queued_age, trial_counts, runtime_distribution, active_runs = source.active(dsn)
    try:
        limits = {key: value["global"] for key, value in policy()["pools"].items()}
    except (OSError, ValueError, KeyError):
        limits = {}
    return {
        "counts": [{"state": row["state"], "backend": source.backend(row),
                        "count": row["total"], "oldest": source.epoch(row["oldest"])} for row in counts],
        "queued_age": {row["bucket"]: row["total"] for row in queued_age},
        "trial_counts": [{"owner": row["owner"], "workload": row["workload"],
                          "state": row["state"], "count": row["total"]} for row in trial_counts],
        "runtime_distribution": [{"workload": row["workload"], "bucket": row["bucket"],
                                   "count": row["total"]} for row in runtime_distribution],
        "runs": [{**row, "waiting_since": source.epoch(row["waiting_since"]),
                  "running_since": source.epoch(row["running_since"])} for row in active_runs[:1000]],
        "runs_truncated": len(active_runs) > 1000,
        "active": [artifacts.active_task(root, row) for row in rows],
        "active_limit": source.ACTIVE_LIMIT, "limits": limits,
    }


def cluster(kubeconfig, namespace):
    from cosmosforge.server.views.resources.kubernetes import collect

    value = collect({"kubeconfig": str(kubeconfig), "namespace": namespace,
                     "monitoring_namespace_only": True})
    return {"namespace": namespace, "usage": value["namespace_usage"],
            "quotas": value["quotas"], "unavailable": value["unavailable"]}


def collect_loop(name, interval, action, publish, stop, *, finished=None):
    delay = interval
    while not stop.is_set():
        started = time.monotonic()
        try:
            publish(name, source.sampled(action()))
            delay = interval
        except Exception as exc:  # noqa: BLE001 - isolate polling failures from HTTP serving
            LOG.warning("%s collection failed (%s)", name, type(exc).__name__)
            publish(name, {"failed_at": time.time(), "error": type(exc).__name__})
            delay = min(600, max(interval * 2, delay * 2))
        elapsed = time.monotonic() - started
        LOG.debug("%s collection took %.3fs", name, elapsed)
        if finished and finished.is_set():
            return
        stop.wait(max(1, delay - elapsed))


def history_loop(dsn, root, database, interval, publish, stop, *, backwards=False):
    name = "backfill" if backwards else "history"
    history = History(database)
    last_prune = 0

    def action():
        nonlocal last_prune
        now = datetime.now(timezone.utc)
        history.collect(dsn, root, now, backwards=backwards)
        if not backwards and now.timestamp() - last_prune > 3600:
            history.prune(now.timestamp())
            last_prune = now.timestamp()
        return history.status()

    try:
        history.initialize(datetime.now(timezone.utc))
        if backwards and history.cursor("backfill")[0] <= time.time() - HISTORY_SECONDS:
            return
        publish(name, {"data": history.status()})
        if backwards:
            def progress(source, result):
                publish(source, result)
                start = result.get("data", {}).get("coverage_start")
                if start is not None and start <= time.time() - HISTORY_SECONDS:
                    finished.set()

            finished = threading.Event()
            collect_loop(name, interval, action, progress, stop, finished=finished)
        else:
            collect_loop(name, interval, action, publish, stop)
    finally:
        history.db.close()

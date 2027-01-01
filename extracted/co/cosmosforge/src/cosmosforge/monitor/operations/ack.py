"""Summarize the executor namespace without including Pod names or credentials."""

import datetime as dt
import json
import sqlite3
import time
from contextlib import closing

GIB = 1024**3
KEYS = {
    "cpu": ("requests.cpu", 1),
    "memory": ("requests.memory", GIB),
    "storage": ("requests.ephemeral-storage", GIB),
    "pods": ("pods", 1),
}


def measurement(value, now):
    usage = value.get("usage") or {}
    samples = usage.get("sampled_usage")
    running, measured = usage.get("running_pods"), usage.get("metrics_pods")
    timestamp = usage.get("timestamp")
    timestamp = (
        dt.datetime.fromisoformat(timestamp.replace("Z", "+00:00")).timestamp()
        if timestamp
        else None
    )
    complete = (
        samples is not None
        and running is not None
        and measured == running
        and (running or usage.get("active_pods") == 0)
        and (not running or timestamp is not None and -10 <= now - timestamp <= 120)
    )
    quotas = value.get("quotas", [])
    resources = quotas[0]["resources"] if len(quotas) == 1 else {}
    row = {}
    for key, (resource, scale) in KEYS.items():
        q = resources.get(resource) or {}
        if q.get("hard"):
            row[key] = {"used": q["used"] / scale, "total": q["hard"] / scale}
            limit = resources.get(resource.replace("requests.", "limits."))
            if limit and key != "pods":
                row[key]["limit"] = limit["hard"] / scale
    if samples and timestamp and -10 <= now - timestamp <= 120:
        row["observed"] = {
            "cpu": samples["cpu_cores"],
            "memory": samples["memory_bytes"] / GIB,
        }
    if complete:
        row["actual"] = {
            "cpu": samples["cpu_cores"],
            "memory": samples["memory_bytes"] / GIB,
        }
    row.update(
        running=running,
        measured=measured,
        pending=usage.get("pending_pods"),
        metric_at=timestamp,
    )
    return row


def report(path, namespace, value, now=None):
    now = time.time() if now is None else now
    row = measurement(value, now)
    with closing(sqlite3.connect(path, timeout=0.4)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS ack_usage (
              namespace TEXT, minute INTEGER, stamp REAL, sample TEXT,
              PRIMARY KEY(namespace,minute))""")
        db.execute("DELETE FROM ack_usage WHERE minute<?", (int(now // 60) - 1440,))
        db.execute(
            "INSERT OR REPLACE INTO ack_usage VALUES(?,?,?,?)",
            (namespace, int(now // 60), now, json.dumps(row, allow_nan=False)),
        )
        history = [
            (t, json.loads(s))
            for t, s in db.execute(
                "SELECT stamp,sample FROM ack_usage WHERE namespace=? AND minute>? ORDER BY minute",
                (namespace, int(now // 60) - 60),
            )
        ]
    avg = {}
    for field in (*KEYS, "actual", "observed"):
        entries = [(t, r[field]) for t, r in history if field in r]
        if not entries:
            continue
        keys = ("cpu", "memory") if field in ("actual", "observed") else ("used",)
        mean = {k: sum(v[k] for _, v in entries) / len(entries) for k in keys}
        if field in KEYS:
            mean["percent"] = (
                100 * sum(v["used"] / v["total"] for _, v in entries) / len(entries)
            )
        avg[field] = {
            **mean,
            "count": len(entries),
            "start": entries[0][0],
            "end": entries[-1][0],
        }
    if "observed" in avg:
        measured = [r for _, r in history if "observed" in r]
        avg["observed"]["covered"] = sum(r["measured"] for r in measured)
        avg["observed"]["running"] = sum(r["running"] for r in measured)
    return {
        "current": row,
        "average": avg,
        "minutes": len(history),
        "start": history[0][0],
        "end": now,
    }


def minute_series(path, namespace, since, until):
    """Read the executor namespace's last day of completed minutes."""
    if not namespace or not path.is_file():
        return []
    start = max(since, until - 86400)
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=0.4)) as db:
        rows = db.execute(
            "SELECT minute, sample FROM ack_usage WHERE namespace=? AND minute>=? "
            "AND minute<? ORDER BY minute",
            (namespace, start // 60, until // 60),
        )
        return [{"stamp": minute * 60, **json.loads(sample)} for minute, sample in rows]

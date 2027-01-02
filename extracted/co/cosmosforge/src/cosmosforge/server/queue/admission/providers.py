"""Global provider admission. The job attempt is also the slot lease."""

import os
import time
from contextlib import contextmanager

from psycopg.types.json import Jsonb

from cosmosforge.core.internal_analysis import MODEL_CHECKS
from cosmosforge.core.k8s.capacity_wait import CapacityWait
from cosmosforge.core.providers import deepseek as ds, health
from cosmosforge.server.queue.postgres_connections import connect

NAMES = ("bingxing", "deepseek")
MODELS = dict(zip(NAMES, (ds.ROLLOUT, ds.PRIMARY)))
WAIT = "waiting_for_provider"


def policies(db):
    result = {r["name"]: r["policy"] for r in db.execute("SELECT * FROM cf_providers")}
    for p in result.values():
        p.setdefault("state", "healthy")
    b = result["bingxing"]
    cap = b.setdefault("limit", min(64, max(0, int(os.getenv("COSMOSFORGE_BINGXING_CONCURRENCY", "64")))))
    b.setdefault("effective", cap)
    b.setdefault("target", cap)
    return result


@contextmanager
def locked():
    with connect() as db:
        db.execute("SELECT pg_advisory_xact_lock(932041)")
        data = policies(db)
        for p in data.values():
            health.ramp(p, time.time())
        yield db, data
        for name, p in data.items():
            db.execute("UPDATE cf_providers SET policy=%s WHERE name=%s AND policy<>%s",
                       (Jsonb(p), name, Jsonb(p)))


def usage(db):
    # Legacy running attempts have no lease metadata. Count them conservatively.
    rows = db.execute("""SELECT CASE
        WHEN state='queued' THEN 'waiting'
        WHEN settings->>'provider_attempt'=attempt_id::text THEN settings->>'allocated_provider'
        WHEN settings->>'model'=ANY(%s) AND NOT settings ? 'provider_managed' THEN 'bingxing'
        END AS slot, count(*) AS n FROM cf_jobs
        WHERE state='running' OR (state='queued' AND settings->>'capacity_wait'=%s)
        GROUP BY 1""", (sorted(ds.FLASH_MODELS), WAIT))
    return {r["slot"]: r["n"] for r in rows}


def status(db):
    counts = usage(db)
    data = policies(db)
    for name, p in data.items():
        p["active"] = counts.get(name, 0)
    return {"channels": data, "waiting": counts.get("waiting", 0),
            "failovers": sum(p.get("failovers", 0) for p in data.values())}


def reserve(attempt, preferred, available):
    with locked() as (db, data):
        job = db.execute("""SELECT settings FROM cf_jobs WHERE state='running' AND attempt_id=%s
                            AND NOT cancel_requested FOR UPDATE""", (attempt,)).fetchone()
        if not job:
            raise RuntimeError("Provider allocation requires a live job attempt")
        settings = job["settings"]
        current = settings.get("allocated_provider") if settings.get("provider_attempt") == attempt else None
        used = usage(db).get("bingxing", 0) - (current == "bingxing")
        if ("provider_managed" not in settings and settings.get("provider_attempt") != attempt
                and settings.get("model") in ds.FLASH_MODELS):
            used -= 1
        choices = [name for name in available if data[name]["state"] == "healthy"
                   and (name != "bingxing" or used < data[name]["effective"])]
        avoid = settings.get("provider_avoid")
        choices.sort(key=lambda name: (name == avoid, name != preferred))
        if not choices:
            raise CapacityWait(WAIT)
        selected = choices[0]
        if avoid and avoid != selected:
            data[selected]["failovers"] = data[selected].get("failovers", 0) + 1
        record = dict(provider_attempt=attempt, allocated_provider=selected, provider_managed=True)
        db.execute("""UPDATE cf_jobs SET settings=(settings-'provider_avoid'-'capacity_wait'
                      -'capacity_retry_at') || %s WHERE attempt_id=%s AND state='running'""",
                   (Jsonb(record), attempt))
        return MODELS[selected]


def release(attempt, reason=None, details=""):
    if reason:
        with locked() as (db, data):
            row = db.execute("""SELECT settings->>'allocated_provider' AS name FROM cf_jobs
                WHERE attempt_id=%s AND state='running' FOR UPDATE""", (attempt,)).fetchone()
            if row and row["name"] in data:
                health.failure(data[row["name"]], reason, time.time(), details)
                db.execute("UPDATE cf_jobs SET settings=settings-'allocated_provider' WHERE attempt_id=%s AND state='running'",
                           (attempt,))
                return True
        return False
    with connect() as db:
        db.execute("""UPDATE cf_jobs SET settings=settings-'allocated_provider'
            WHERE state='running' AND attempt_id=%s AND settings ? 'allocated_provider'""", (attempt,))


def observe(model, reason, details):
    with locked() as (_, data):
        health.failure(data[ds.provider(model)], reason, time.time(), details)


def finish_rollout(spec, report, output):
    """Keep earlier Harbor attempts while rescheduling a single interrupted trial."""
    from cosmosforge.server import store

    if len(report.get("trials", [])) != 1:
        return
    trial = report["trials"][0]
    prior = spec["settings"].get("provider_history", [])
    if trial.get("provider_fault") and len(prior) < 2:
        store._write_json(output / "provider-attempt.json", trial["attempts"])
        record = {"provider_history": [*prior, spec["attempt_id"]], "provider_avoid": trial["provider"],
                  "trial_failovers": len(prior) + 1}
        with connect() as db:
            changed = db.execute("""UPDATE cf_jobs SET settings=settings || %s
                WHERE state='running' AND attempt_id=%s AND NOT cancel_requested""",
                                 (Jsonb(record), spec["attempt_id"])).rowcount
        if changed:
            raise CapacityWait(WAIT)
    if prior:
        attempts = []
        for attempt in prior:
            path = store.harbor_dir(spec["run_id"], spec["task_id"], attempt)
            attempts.extend(store.read_optional_json(path / "provider-attempt.json", []))
        trial["attempts"] = attempts + trial.get("attempts", [])
        report["failovers_used"] = len(prior)


def configure(name, action, limit=None):
    if name not in NAMES:
        raise ValueError("Expected bingxing or deepseek")
    with locked() as (_, data):
        p = data[name]
        if action == "limit":
            if name != "bingxing" or limit is None or not 0 <= limit <= 64:
                raise ValueError("Expected bingxing and a limit between 0 and 64")
            p.update(limit=limit, effective=limit, target=limit)
        elif action == "disable":
            p.update(state="disabled", reason="manual", until=None)
        elif action == "enable":
            p.update(state="cooldown", until=time.time())


def park_if_full(db, row):
    """Avoid starting workers, image builds or Pods while both routes are blocked."""
    settings = row["settings"]
    if settings.get("model") not in ds.FLASH_MODELS:
        return False
    if row["kind"] != "rollout" and not set(settings.get("checks", ())).intersection(MODEL_CHECKS):
        return False
    data = policies(db)
    if data["deepseek"]["state"] == "healthy":
        return False
    b = data["bingxing"]
    if b["state"] == "healthy" and usage(db).get("bingxing", 0) < b["effective"]:
        return False
    db.execute("""UPDATE cf_jobs SET settings=settings || %s WHERE run_id=%s AND state='queued'
                  AND settings->>'model'=%s AND COALESCE(settings->>'capacity_wait',%s)=%s""",
               (Jsonb(dict(capacity_wait=WAIT, capacity_retry_at=time.time()+15)),
                row["run_id"], settings["model"], WAIT, WAIT))
    return True

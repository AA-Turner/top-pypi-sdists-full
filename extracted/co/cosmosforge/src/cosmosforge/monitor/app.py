"""Serve prepared snapshots over an authenticated, read-only HTTP interface."""

import fcntl
import hashlib
import json
import secrets
import sqlite3
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool

from . import collector, source, trial_view
from .history import HISTORY_SECONDS, History, account_errors, matching_errors, trends
from .builds import BuildMonitor
from .operations import collect as collect_operations
from .operations.ack import minute_series, report as ack_report
from .results import Collector, ResultsQuery, read_results

WEB = Path(__file__).with_name("web")
SCRIPTS = ("trials.js", "operations.js", "builds.js", "trends.js", "owners.js", "results/charts.js", "results/reports.js", "results/library.js", "dashboard.js")
SECURITY = HTTPBasic(auto_error=False)
HEADERS = {
    "Cache-Control": "private, no-cache",
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'",
    "Referrer-Policy": "no-referrer",
}


class Snapshots:
    def __init__(self):
        self.lock = threading.Lock()
        self.data = {}
        self.body = b"{}"
        self.etag = self.make_etag(self.body)

    @staticmethod
    def make_etag(body):
        return '"' + hashlib.blake2s(body, digest_size=16).hexdigest() + '"'

    def publish(self, name, value):
        with self.lock:
            if "failed_at" in value:
                value = {**self.data.get(name, {}), **value}
            self.data[name] = value
            self.body = json.dumps(self.data, separators=(",", ":"), allow_nan=False).encode()
            self.etag = self.make_etag(self.body)

    def response(self):
        with self.lock:
            return self.body, self.etag


def create_app(*, dsn, root, state_dir, password, live_interval=15, history_interval=20,
               kubeconfig=None, namespace=None, history_enabled=True, singapore_ssh_config=None,
               proxy_dir=None, release=None):
    snapshots = Snapshots()
    database = state_dir / "history.sqlite3"
    results_db = state_dir / "results.sqlite3"
    dashboard = b"\n".join((WEB / name).read_bytes() for name in SCRIPTS)
    stylesheet = b"\n".join((WEB / name).read_bytes() for name in ("styles.css", "results/library.css"))
    document = (WEB / "index.html").read_text()

    def sample_queue():
        stamp = time.time()
        value = collector.live(dsn, root)
        if history_enabled:
            try:
                History.record_queue_sample(database, value["trial_counts"], stamp)
                snapshots.publish("queue_history", {"sampled_at": stamp, "error": None})
            except sqlite3.Error as exc:
                snapshots.publish("queue_history", {"failed_at": time.time(), "error": type(exc).__name__})
        return value

    def sample_host():
        value = source.host()
        if history_enabled:
            try:
                History.record_host_sample(database, value)
                snapshots.publish("host_history", {"sampled_at": time.time(), "error": None})
            except sqlite3.Error as exc:
                snapshots.publish("host_history", {"failed_at": time.time(), "error": type(exc).__name__})
        return value

    def sample_ack():
        value = collector.cluster(kubeconfig, namespace)
        value["ack"] = ack_report(state_dir / "ack.sqlite3", namespace, value)
        return value

    @asynccontextmanager
    async def lifespan(app):
        state_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        with (state_dir / "collector.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            stop = threading.Event()
            builds = BuildMonitor(root, database if history_enabled else None)
            polls = [
                ("builds", 15, builds.sample),
                ("queue", live_interval, sample_queue),
                ("providers", live_interval, lambda: source.providers(dsn)),
                ("host", 30, sample_host),
                ("operations", 30, lambda: collect_operations(dsn, proxy_dir, release)),
            ]
            if history_enabled:
                polls.append(("results", 12, Collector(dsn, root, results_db, stop).sample))
            if kubeconfig and namespace:
                polls.append(("k8s", 60, sample_ack))
            if singapore_ssh_config:
                polls.append(("singapore", 30, lambda: source.singapore(singapore_ssh_config)))
            threads = [threading.Thread(target=collector.collect_loop,
                        args=(name, seconds, action, snapshots.publish, stop), daemon=True)
                       for name, seconds, action in polls]
            if history_enabled:
                History(database).db.close()
                threads.append(threading.Thread(target=collector.history_loop, daemon=True,
                    args=(dsn, root, database, history_interval,
                          snapshots.publish, stop)))
                threads.append(threading.Thread(target=collector.history_loop, daemon=True,
                    args=(dsn, root, database, 4, snapshots.publish, stop), kwargs={"backwards": True}))
            for thread in threads:
                thread.start()
            try:
                yield
            finally:
                stop.set()
                # Hold the singleton lock until current bounded collections have stopped.
                for thread in threads:
                    await run_in_threadpool(thread.join)

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

    def authenticate(credentials: Annotated[HTTPBasicCredentials | None, Depends(SECURITY)]):
        if (credentials is None or credentials.username != "monitor"
                or not secrets.compare_digest(credentials.password.encode(), password.encode())):
            raise HTTPException(401, "Monitor credentials required",
                                headers={"WWW-Authenticate": 'Basic realm="CosmosForge Monitor"'})

    @app.get("/", dependencies=[Depends(authenticate)])
    async def index():
        return HTMLResponse(document, headers={**HEADERS, "Cache-Control": "private, max-age=300"})

    @app.get("/assets/{name}", dependencies=[Depends(authenticate)])
    async def assets(name: str, request: Request):
        cache_control = ("private, max-age=31536000, immutable" if request.query_params.get("v")
                         else "private, max-age=300")
        if name == "dashboard.js":
            return Response(dashboard, media_type="text/javascript",
                            headers={**HEADERS, "Cache-Control": cache_control})
        if name == "styles.css":
            return Response(stylesheet, media_type="text/css", headers={**HEADERS, "Cache-Control": cache_control})
        if name != "trials.js":
            raise HTTPException(404)
        return FileResponse(WEB / name, headers={**HEADERS, "Cache-Control": cache_control})

    @app.get("/api/snapshot", dependencies=[Depends(authenticate)])
    async def snapshot(request: Request,
                       view: Annotated[str | None, Query(pattern="^(run-jobs|trials|results|results-csv)$")] = None,
                       run: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
                       job: Annotated[str | None, Query(min_length=1, max_length=512)] = None,
                       trial: Annotated[str | None, Query(max_length=1024)] = None,
                       after: Annotated[str, Query(max_length=512)] = "",
                       offset: Annotated[int, Query(ge=0)] = 0):
        if view in {"results", "results-csv"}:
            if not history_enabled or not results_db.exists():
                raise HTTPException(503, "Results index is initializing")
            try:
                query = ResultsQuery.model_validate(dict(request.query_params))
                data = await run_in_threadpool(read_results, results_db, query, view == "results-csv")
            except ValidationError:
                raise HTTPException(422, "Invalid results filter") from None
            except sqlite3.Error:
                raise HTTPException(503, "Results index unavailable") from None
            headers = {**HEADERS, "Cache-Control": "no-store"}
            if view == "results-csv":
                return Response(data, media_type="text/csv", headers={
                    **headers, "Content-Disposition": 'attachment; filename="cosmosforge-results.csv"'})
            return JSONResponse(data, headers=headers)
        if view is not None:
            if run is None or (view == "trials" and job is None):
                raise HTTPException(422, "Missing run or queue job")
            if view == "run-jobs":
                data = await run_in_threadpool(trial_view.run_jobs, dsn, run, after, root)
            else:
                data = await run_in_threadpool(trial_view.job_trials, dsn, root, run, job, trial, offset)
            return JSONResponse(data, headers={**HEADERS, "Cache-Control": "no-store"})
        body, etag = snapshots.response()
        headers = {**HEADERS, "ETag": etag, "Cache-Control": "private, max-age=8"}
        if request.headers.get("if-none-match") == etag:
            return Response(status_code=304, headers=headers)
        return Response(body, media_type="application/json", headers=headers)

    @app.get("/api/trends", dependencies=[Depends(authenticate)])
    def trend_data(
        hours: Annotated[int, Query(ge=1, le=HISTORY_SECONDS // 3600)] = 24,
        view: Annotated[str | None, Query(pattern="^account-errors$")] = None,
        search: Annotated[str | None, Query(max_length=256)] = None,
        offset: Annotated[int, Query(ge=0, le=10**8)] = 0,
        since: Annotated[int | None, Query(ge=0, le=10**11)] = None,
        until: Annotated[int | None, Query(ge=0, le=10**11)] = None,
        workload: Annotated[str | None, Query(pattern="^(review|rollout|tbs-analyze|trace-audit)$")] = None,
        origin: Annotated[str | None, Query(pattern="^(user|cosmosforge|unresolved)$")] = None,
        owner: Annotated[str | None, Query(min_length=1, max_length=256)] = None,
        category: Annotated[str | None, Query(min_length=1, max_length=256)] = None,
    ):
        if not history_enabled or not database.exists():
            raise HTTPException(503, "Historical cache unavailable")
        # Use a shared clock boundary so concurrent viewers reuse cached range queries.
        epoch = int(time.time() // 60) * 60
        try:
            if any(value is not None for value in (view, since, until, workload, origin, category)):
                if since is None or until is None or not 0 < until - since <= HISTORY_SECONDS or until > epoch:
                    raise HTTPException(422, "Invalid error window")
                if view == "account-errors":
                    if not owner:
                        raise HTTPException(422, "Missing account")
                    details = account_errors(database, since, until, owner, workload, origin, category, search, offset)
                    return JSONResponse(details, headers={**HEADERS, "Cache-Control": "no-store"})
                rows = matching_errors(database, since, until, workload, origin, category, owner)
                return JSONResponse({"recent_errors": rows}, headers={**HEADERS, "Cache-Control": "no-store"})
            data = trends(database, hours, epoch, owner)
            if namespace:
                try:
                    samples = minute_series(state_dir / "ack.sqlite3", namespace, data["since"], epoch)
                except sqlite3.Error:
                    samples = None
                data = {**data, "ack_series": samples}
        except sqlite3.Error:
            raise HTTPException(503, "Historical cache unavailable") from None
        return Response(json.dumps(data, separators=(",", ":")), media_type="application/json",
                        headers={**HEADERS, "Cache-Control": "private, max-age=60"})

    @app.get("/api/run-jobs", dependencies=[Depends(authenticate)])
    def run_jobs(run: Annotated[str, Query(min_length=1, max_length=100)],
                 after: Annotated[str, Query(max_length=512)] = ""):
        return JSONResponse(trial_view.run_jobs(dsn, run, after, root),
                            headers={**HEADERS, "Cache-Control": "no-store"})

    @app.get("/api/trials", dependencies=[Depends(authenticate)])
    def trials(run: Annotated[str, Query(min_length=1, max_length=100)],
               job: Annotated[str, Query(min_length=1, max_length=512)],
               trial: Annotated[str | None, Query(max_length=1024)] = None,
               offset: Annotated[int, Query(ge=0)] = 0):
        return JSONResponse(trial_view.job_trials(dsn, root, run, job, trial, offset),
                            headers={**HEADERS, "Cache-Control": "no-store"})

    return app

"""Resident HTTP service for task evaluation (FastAPI)."""

from __future__ import annotations

import logging
import os
import time
import threading
import uuid
from contextlib import contextmanager
from functools import partial, wraps
from typing import Annotated, Literal
from datetime import datetime, timezone

from anyio import CapacityLimiter, fail_after, to_thread
from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile, Query, Request
from fastapi.responses import JSONResponse
from fastapi.exception_handlers import http_exception_handler

from cosmosforge import __version__, config
from cosmosforge.server.errors import translate
from cosmosforge.core.checks import EVIDENCE_CHECKS, MODEL_CHECKS, parse_checks
from cosmosforge.core.environment.harbor_settings import DEFAULT_ROLLOUT_HARNESS
from cosmosforge.server import catalog, store
from cosmosforge.server.collect import collect, check as check_collect, list_eligibility
from cosmosforge.server.collect.metadata import CheckRequest, CollectRequest
from cosmosforge.server.queue import job_queue
from cosmosforge.server.views import run_views
from cosmosforge.server.views.resources import artifacts
from cosmosforge.server.upload import existing_hash, install_upload, write_upload
from cosmosforge.server.execution.routing import backend_plan, k8s_capability_error
from cosmosforge.server.queue import limits

app = FastAPI(title="CosmosForge")
app.state.read_only = False
app.state.api_only = False
from cosmosforge.server.storage.routes import router as storage_router
from cosmosforge.server.storage import state as storage_state, usage as storage_usage, admission
app.include_router(storage_router)

_TOKEN = os.environ.get("COSMOSFORGE_TOKEN", "")

_log = logging.getLogger(__name__)
_workers_started = False
_status_threads = CapacityLimiter(4)
_catalog_threads = CapacityLimiter(4)
_catalog_index_threads = CapacityLimiter(2)
_report_threads = CapacityLimiter(8)
_artifact_threads = CapacityLimiter(8)
_control_threads = CapacityLimiter(4)
_submission_threads = CapacityLimiter(64)
_upload_threads = CapacityLimiter(4)
_collect_threads = CapacityLimiter(2)
_collect_list_threads = CapacityLimiter(1)
_collect_check_threads = CapacityLimiter(2)


@app.exception_handler(HTTPException)
async def _log_http_rejection(request, exc):
    if exc.status_code == 503 and not (exc.headers or {}).get("X-Cosmosforge-Rejection"):
        _log.warning("API busy reason=unavailable method=%s handler=%s",
                     request.method, getattr(request.scope.get("route"), "name", "unknown"))
    return await http_exception_handler(request, exc)


def _pooled_route(route, limiter, *, wait_timeout=None):
    """Keep blocking handlers out of Starlette's shared file I/O pool."""
    def register(fn):
        @wraps(fn)
        async def endpoint(*args, **kwargs):
            call = partial(fn, *args, **kwargs)
            if wait_timeout is None:
                return await to_thread.run_sync(call, limiter=limiter)
            waiting = time.monotonic()
            try:
                started = threading.Event()
                def invoke():
                    started.set()
                    return call()
                with fail_after(wait_timeout):
                    return await to_thread.run_sync(invoke, limiter=limiter)
            except TimeoutError as exc:
                headers = {"Retry-After": "2"}
                if not started.is_set():
                    headers["X-Cosmosforge-Not-Queued"] = "true"
                    headers["X-Cosmosforge-Rejection"] = "worker_pool"
                _log.warning("API busy reason=%s handler=%s wait_ms=%d",
                             "handler_timeout" if started.is_set() else "worker_pool",
                             fn.__name__, (time.monotonic() - waiting) * 1000)
                raise HTTPException(status_code=503, detail="Service is busy; retry shortly",
                                    headers=headers) from exc
        route(endpoint)
        return fn
    return register


@contextmanager
def _mutation(token, *, k8s=False, local=False):
    user = _mutation_user(token, k8s=k8s, local=local)
    with storage_state.lock(user, timeout=5):
        yield user


def _mutation_user(token, *, k8s=False, local=False):
    user = _auth(token)
    if k8s and local:
        raise HTTPException(status_code=422, detail="local and k8s cannot be combined")
    return user


def _auth(token: str) -> str:
    """Validate token, return the user it belongs to."""
    if not token:
        raise HTTPException(status_code=401, detail="missing token")
    if _TOKEN and token == _TOKEN:
        return "admin"
    users_dir = config.USERS_DIR
    if users_dir.is_dir():
        for token_file in users_dir.glob("*/token"):
            if token_file.read_text().strip() == token:
                return token_file.parent.name
    raise HTTPException(status_code=401, detail="invalid token")


@app.get("/healthz")
async def healthz():
    return await to_thread.run_sync(_health_snapshot, limiter=_status_threads)


def _health_snapshot():
    queued, running = job_queue.counts()
    return {"ok": True, "queued": queued, "running": running,
            "expired_leases": job_queue.expired_count(),
            "runs": len(store.list_runs())}


@app.get("/readyz")
async def readiness():
    if app.state.read_only or app.state.api_only:
        await to_thread.run_sync(job_queue.counts, limiter=_status_threads)
        return {"ok": True, "version": __version__, "pid": os.getpid(),
                "role": "reader" if app.state.read_only else "writer", "worker": None,
                **({"active_requests": app.state.active_requests} if hasattr(app.state, "active_requests") else {})}
    if not _workers_started:
        raise HTTPException(status_code=503, detail="Workers have not started")
    worker = await to_thread.run_sync(job_queue.worker_status, limiter=_status_threads)
    return {"ok": True, "version": __version__, "pid": os.getpid(),
            "worker": worker}


@_pooled_route(app.get("/overview"), _report_threads)
def system_overview(x_token: str = Header(default=""), owner: str | None = None,
                    state: str | None = None, kind: str | None = None,
                    target: str | None = None, limit: int = Query(20, ge=1, le=500),
                    offset: int = Query(0, ge=0)):
    from cosmosforge.server.views import overview
    overview.authorize(_auth(x_token))
    return overview.summary(owner=owner, state=state, kind=kind,
                            target=target, limit=limit, offset=offset)


@_pooled_route(app.get("/overview/summary"), _report_threads)
def operational_overview(x_token: str = Header(default=""), owner: str | None = None,
                         state: Literal["running", "queued", "pending", "cancelling", "done", "error"] | None = None,
                         kind: Literal["review", "rollout"] | None = None,
                         target: str | None = None, limit: int = Query(20, ge=1, le=500),
                         offset: int = Query(0, ge=0)):
    from cosmosforge.server.views import overview
    overview.authorize(_auth(x_token))
    return overview.workload_summary(owner=owner, state=state, kind=kind,
                                     target=target, limit=limit, offset=offset)


@_pooled_route(app.get("/overview/runs/{run_id}"), _report_threads)
def overview_result(run_id: str, x_token: str = Header(default=""), include_progress: bool = False):
    from cosmosforge.server.views import overview
    overview.authorize(_auth(x_token))
    with translate():
        store.validate_name(run_id)
    return overview.result(run_id, include_activity=not app.state.read_only,
                           include_progress=include_progress)


@app.post("/tasks")
async def upload_task(
    file: UploadFile = File(...),
    folder: str = Form("default"),
    x_token: str = Header(default=""),
    conflict: Annotated[Literal["compare", "write", "new"] | None, Form()] = None,
    expected_hash: Annotated[str | None, Form()] = None,
):
    user = _auth(x_token)
    task_name = (file.filename or "task").removesuffix(".tar.gz").removesuffix(".tgz")
    with translate():
        store.validate_name(task_name)
        store.validate_name(folder)
    if folder not in store.list_folders(user):
        raise HTTPException(status_code=404, detail="folder not found")
    tmp_tar = config.SERVER_ROOT / "incoming" / f"{uuid.uuid4().hex}.tar.gz"
    reservation_id = "upload-" + uuid.uuid4().hex
    budget = await to_thread.run_sync(partial(storage_usage.reserve, user, reservation_id, storage_usage.policy()["expanded_bytes"], partial=True), limiter=_upload_threads)
    try:
        await write_upload(file, tmp_tar)
        return await to_thread.run_sync(
            install_upload, tmp_tar, user, folder, task_name, conflict, expected_hash, budget,
            limiter=_upload_threads,
        )
    finally:
        tmp_tar.unlink(missing_ok=True)
        await to_thread.run_sync(partial(storage_usage.release, user, reservation_id, invalidate_usage=False), limiter=_upload_threads)


@_pooled_route(app.post("/folders"), _control_threads, wait_timeout=5)
def create_folder(name: str = Form(...), x_token: Annotated[str, Header()] = ""):
    with _mutation(x_token) as user:
        with translate(), translate(FileExistsError, 409, f"folder already exists: {name}"):
            storage_state.assert_available(user, folder=name)
            store.create_folder(user, name)
        return {"folder": name}


@_pooled_route(app.get("/folders"), _catalog_index_threads, wait_timeout=5)
def list_folders(x_token: str = Header(default=""), limit: int | None = Query(None, ge=1),
                 sort: Literal["uploaded", "name"] = "uploaded"):
    return catalog.folders(_auth(x_token), cache_sizes=not app.state.read_only,
                           limit=limit, sort=sort)


@_pooled_route(app.get("/folders/{name}"), _catalog_threads, wait_timeout=5)
def get_folder(name: str, x_token: str = Header(default=""), include_checks: bool = True):
    user = _auth(x_token)
    with translate(FileNotFoundError, status=404, detail='folder not found'):
        return catalog.tasks(user, name, cache_sizes=not app.state.read_only, include_checks=include_checks)


@_pooled_route(app.get("/folders/{folder}/task-hash"), _upload_threads)
def task_hash(folder: str, name: str, x_token: str = Header(default="")):
    user = _auth(x_token)
    with translate():
        store.validate_name(folder)
        store.validate_name(name)
    if folder not in store.list_folders(user):
        raise HTTPException(status_code=404, detail="folder not found")
    return {"content_hash": existing_hash(user, folder, name)}


def _submission_tasks(user, task_id):
    with translate(), translate(FileNotFoundError, 404):
        parts = task_id.split("/")
        if len(parts) > 2:
            raise ValueError("invalid task path")
        for part in parts:
            store.validate_name(part)
        if len(parts) == 2 or task_id not in store.list_folders(user):
            store.find_task_payload(user, task_id)
            return [task_id]
        task_ids = store.folder_tasks(user, task_id)
    if not task_ids:
        raise HTTPException(status_code=400, detail="folder has no tasks")
    return task_ids


def _submit(user, task_id, kind, k8s, local, settings, *, metadata=None, expected_backend=None,
            max_concurrency=None, reserved_id=None):
    review = kind == "eval"
    checks = settings.get("checks", ())
    uses_model = not review or any(check in MODEL_CHECKS for check in checks)
    if uses_model:
        from cosmosforge.core.providers.deepseek import admission_model
        with translate((ValueError, OSError), status=503):
            model = admission_model(settings.get("model", "deepseek-flash"), "review" if review else "rollout")
        settings = {**settings, "model": model}
    evidence_review = any(check in EVIDENCE_CHECKS for check in checks)
    pinned = settings.get("rollout_run_id")
    if "trace-audit" in checks and settings.get("traces") == "off":
        raise HTTPException(422, detail="Trace audit requires rollout evidence")
    if "trace-audit" in checks and task_id.startswith("run-") and "/" not in task_id:
        pinned = task_id
        original = run_views.owned_run_meta(user, pinned)
        if original.get("kind") != "rollout":
            raise HTTPException(422, detail="Trace audit requires a rollout run")
        task_id = original["task_id"]
        task_ids = original.get("task_ids") or [task_id]
        settings = {**settings, "rollout_run_id": pinned}
    else:
        task_ids = _submission_tasks(user, task_id)
    uploads = admission.upload_snapshot(user, task_ids)
    with translate((ValueError, OSError, KeyError), status=503):
        backend = backend_plan(user, task_ids, k8s, review=review, checks=checks,
                               rollout_harness=settings["harness"] if not review else None,
                               model=settings["model"] if uses_model else None)
    if local:
        backend = {"backend": "docker", "local": True}
    if expected_backend and backend.get("backend", "docker") != expected_backend:
        raise HTTPException(status_code=409, detail="The original backend is unavailable for retry")
    if k8s and backend.get("backend") != "docker":
        _require_k8s(owner=user, task_ids=task_ids, review=review, checks=checks,
                     task_backends=backend.get("task_backends", {}), harness=settings["harness"])
    concurrency = settings.get("concurrency")
    if evidence_review and concurrency is not None:
        maximum = limits.user_budget(limits.policy(), user, k8s)
        if not 1 <= concurrency <= maximum:
            raise HTTPException(422, detail=f"{'Trace audit' if 'trace-audit' in checks else 'TBS'} concurrency must be between 1 and {maximum}")
    elif review and concurrency is not None:
        raise HTTPException(422, detail="Review concurrency requires tbs-analyze or trace-audit")
    if concurrency is not None and not evidence_review and backend.get("backend") in {"docker", "mixed"}:
        docker_limit = limits.user_budget(limits.policy(), user, False)
        if concurrency > docker_limit:
            raise HTTPException(status_code=422,
                                detail=f"concurrency must not exceed Docker fallback limit {docker_limit}")
    if max_concurrency is not None:
        cap = max_concurrency if concurrency is None else min(concurrency, max_concurrency)
        settings = {**settings, "concurrency": cap}
    run_id = reserved_id or store.new_run_id()
    linked = {}
    if kind == "rollout" and settings.get("trace_audit"):
        linked = {"trace_audit_run_id": store.new_run_id()}
    selected = None
    if evidence_review:
        from cosmosforge.server.execution.tbs import sources
        selected = sources(user, task_ids, settings.get("traces", "auto"), pinned=pinned)
        metadata = {**(metadata or {}), "tbs_sources": selected}
    queued_settings = {**settings, **({"k8s": True} if k8s else {}),
                       **(backend if local else {}), "task_backends": backend.get("task_backends", {})}
    prepared = job_queue.prepare_submission(user, task_ids, kind, queued_settings)
    with admission.run(user, run_id, task_ids, settings.get("n", 1), uploads=uploads):
        if selected is not None and "trace-audit" in checks:
            missing = [key for key, value in selected.items() if "rollout" not in value]
            if missing:
                raise HTTPException(422, detail=f"No matching current-upload rollout for {missing[0]}")
        store.save_run_meta(run_id, {
            "user": user, "task_id": task_id, "task_ids": task_ids,
            "task_provenance": admission.provenance(user, task_ids),
            "kind": kind, **settings, **backend, **linked, **(metadata or {}), "state": "queued",
            "started_at": datetime.now(timezone.utc).isoformat(),
        })
        if linked:
            from cosmosforge.server.queue.writes import followup
            followup.register(run_id, user, linked["trace_audit_run_id"], k8s, local)
        job_queue.submit_prepared(run_id, user, kind, prepared)
    receipt = {"run_id": run_id, "state": "queued", **linked, **backend}
    if kind == "rollout":
        # PostgreSQL splits trials into rows, SQLite retains n trials per task.
        counts = {"k8s": 0, "docker": 0}
        for _, entry in prepared:
            counts["k8s" if entry.get("k8s") else "docker"] += entry.get("n", 1)
        receipt.update(model=settings["model"], trial_counts=counts)
    return JSONResponse(status_code=202, content=receipt)


def _prefer_k8s(k8s: bool | None, local: bool) -> bool:
    if k8s is not None:
        return k8s
    return not local and os.environ.get("COSMOSFORGE_LOCAL_SERVICE") != "1"


@_pooled_route(app.post("/eval"), _submission_threads, wait_timeout=5)
def start_eval(task_id: str = Form(...), checks: str = Form(default=""),
               mirrors: bool = Form(True),
               x_token: Annotated[str, Header()] = "",
               model: str = Form("deepseek-flash"), harness: str = Form("codex"),
               k8s: Annotated[bool | None, Form()] = None, local: Annotated[bool, Form()] = False,
               traces: Annotated[Literal["auto", "required", "off"], Form()] = "auto",
               concurrency: Annotated[int | None, Form(ge=1)] = None):
    k8s = _prefer_k8s(k8s, local)
    user = _mutation_user(x_token, k8s=k8s, local=local)
    from cosmosforge.core.providers.deepseek import LEGACY_ROLLOUT, ROLLOUT
    if model == LEGACY_ROLLOUT:
        model = ROLLOUT
    if harness != "codex" or model not in {"deepseek-flash", ROLLOUT}:
        raise HTTPException(status_code=422, detail="Review requires harness=codex and model=deepseek-flash")
    with translate():
        selected = parse_checks([checks] if checks else None)
    return _submit(user, task_id, "eval", k8s, local,
                   {"checks": selected, "mirrors": mirrors, "model": model, "harness": harness,
                    **({"traces": traces} if any(check in EVIDENCE_CHECKS for check in selected) else {}),
                    **({"concurrency": concurrency} if concurrency is not None else {})})


@_pooled_route(app.post("/eval/local", name="start_local_eval"), _submission_threads, wait_timeout=5)
@_pooled_route(app.post("/eval/k8s", name="start_k8s_eval"), _submission_threads, wait_timeout=5)
def start_eval_on_backend(request: Request, task_id: str = Form(...), checks: str = Form(""),
                          mirrors: bool = Form(True), x_token: str = Header(default=""),
                          model: str = Form("deepseek-flash"), harness: str = Form("codex"),
                          traces: Annotated[Literal["auto", "required", "off"], Form()] = "auto",
                          concurrency: Annotated[int | None, Form(ge=1)] = None):
    k8s = request.scope["path"].endswith("/k8s")
    return start_eval(task_id, checks, mirrors, x_token, model, harness, k8s=k8s, local=not k8s, traces=traces,
                      concurrency=concurrency)


@_pooled_route(app.get("/collect/eligibility"), _collect_list_threads, wait_timeout=5)
def list_collect_eligibility(folder: str | None = None, show: Literal["ready", "blocked", "all"] = "ready",
                             x_token: str = Header(default="")):
    return list_eligibility(_auth(x_token), folder, show)


@_pooled_route(app.post("/collect/eligibility"), _collect_check_threads, wait_timeout=5)
def check_collect_eligibility(request: CheckRequest, x_token: str = Header(default="")):
    return check_collect(_auth(x_token), request)


@_pooled_route(app.post("/collect"), _collect_threads, wait_timeout=5)
def collect_task(request: CollectRequest, x_token: str = Header(default="")):
    user = _auth(x_token)
    if app.state.read_only:
        raise HTTPException(status_code=503, detail="Collect requires the CosmosForge writer")
    if not request.train:
        raise HTTPException(status_code=422, detail="--train is required for collect")
    return collect(user, request)


@_pooled_route(app.post("/rollout"), _submission_threads, wait_timeout=5)
def start_rollout(task_id: str = Form(...), n: int = Form(1),
                  mirrors: bool = Form(True),
                  concurrency: int | None = Form(None),
                  harness: str = Form(DEFAULT_ROLLOUT_HARNESS), model: str = Form(""),
                  x_token: Annotated[str, Header()] = "", k8s: Annotated[bool | None, Form()] = None,
                  local: Annotated[bool, Form()] = False, *,
                  max_concurrency: Annotated[int, Form(le=2_147_483_647)] = -1,
                  trace_audit: Annotated[bool, Form()] = False):
    k8s = _prefer_k8s(k8s, local)
    user = _mutation_user(x_token, k8s=k8s, local=local)
    from cosmosforge.core.environment.harbor_settings import resolve_rollout_model
    with translate():
        model = resolve_rollout_model(harness, model)
    if not 1 <= n <= 100:
        raise HTTPException(status_code=422, detail="N must be between 1 and 100")
    if max_concurrency != -1 and max_concurrency < 1:
        raise HTTPException(status_code=422, detail="max_concurrency must be -1 or a positive integer")
    user_limit = limits.user_budget(limits.policy(), user, k8s)
    if concurrency is not None and not 1 <= concurrency <= user_limit:
        raise HTTPException(status_code=422,
                            detail=f"concurrency must be between 1 and {user_limit}")
    return _submit(user, task_id, "rollout", k8s, local,
                   {"n": n, "mirrors": mirrors, "harness": harness,
                    **({"trace_audit": True} if trace_audit else {}),
                    "model": model, "concurrency": concurrency},
                   max_concurrency=None if max_concurrency == -1 else max_concurrency)


@_pooled_route(app.post("/rollout/local", name="start_local_rollout"), _submission_threads, wait_timeout=5)
@_pooled_route(app.post("/rollout/k8s", name="start_k8s_rollout"), _submission_threads, wait_timeout=5)
def start_rollout_on_backend(request: Request, task_id: str = Form(...), n: int = Form(1),
                             mirrors: bool = Form(True), concurrency: int | None = Form(None),
                             harness: str = Form(DEFAULT_ROLLOUT_HARNESS), model: str = Form(""),
                             x_token: str = Header(default=""),
                             max_concurrency: Annotated[int, Form(le=2_147_483_647)] = -1,
                             trace_audit: Annotated[bool, Form()] = False):
    k8s = request.scope["path"].endswith("/k8s")
    return start_rollout(task_id, n, mirrors, concurrency, harness, model, x_token,
                         k8s=k8s, local=not k8s, max_concurrency=max_concurrency, trace_audit=trace_audit)


def _require_k8s(*, owner, task_ids, task_backends, checks, harness, review):
    from cosmosforge.core.k8s.cluster import review_settings, settings

    if not os.environ.get("COSMOSFORGE_DATABASE_URL"):
        raise HTTPException(status_code=503, detail="K8s requires the isolated PostgreSQL worker")
    with translate((ValueError, OSError, KeyError), status=503, detail='K8s is not configured'):
        config = review_settings() if review else settings()
    rubrics = any(check in MODEL_CHECKS for check in checks)
    if issue := k8s_capability_error(config, static=bool(set(checks) & {"format", "ngrams"}),
                                     model=not review or rubrics, rubrics=rubrics, harness=harness):
        raise HTTPException(status_code=503, detail=issue)
    if "oracle-nop" in checks:
        registered = config.get("images", {}).get(owner, {})
        buildable = bool(config.get("build")) and owner in config.get("registry", {}).get("owners", {})
        k8s_tasks = [task_id for task_id in task_ids
                     if not task_backends or task_backends.get(task_id, {}).get("backend") == "k8s"]
        missing = [task_id for task_id in k8s_tasks if task_id not in registered and not buildable]
        if missing:
            shown = ", ".join(missing[:3])
            suffix = "..." if len(missing) > 3 else ""
            raise HTTPException(status_code=503,
                                detail=f"K8s oracle-nop images are unavailable for {owner}: {shown}{suffix}; register images or enable a build owner")


@_pooled_route(app.get("/tasks"), _catalog_index_threads, wait_timeout=5)
def list_tasks(x_token: str = Header(default="")):
    user = _auth(x_token)
    return catalog.tasks(user, cache_sizes=not app.state.read_only)


@app.get("/status")
async def user_status(x_token: str = Header(default="")):
    return await to_thread.run_sync(_user_status_snapshot, x_token, limiter=_status_threads)


def _user_status_snapshot(x_token: str):
    from cosmosforge.server.views.user_status import status

    return status(_auth(x_token))


@_pooled_route(app.get("/runs"), _report_threads)
def list_runs(x_token: str = Header(default=""),
              kind: Literal["review", "rollout"] | None = None,
              limit: Annotated[int | None, Query(ge=1)] = None, include_archived: bool = False):
    return run_views.list_runs(_auth(x_token), kind=kind, limit=limit, include_archived=include_archived)


@_pooled_route(app.get("/runs/{run_id}"), _report_threads)
def get_run(run_id: str, x_token: str = Header(default=""), include_report: bool = True,
            include_progress: bool = False):
    return run_views.get_run(_auth(x_token), run_id, include_report=include_report,
                             include_activity=not app.state.read_only, include_progress=include_progress)


@_pooled_route(app.post("/runs/{run_id}/cancel"), _control_threads, wait_timeout=5)
def cancel_run(run_id: str, x_token: str = Header(default="")):
    user = _auth(x_token)
    run_views.owned_run_meta(user, run_id)
    with translate(KeyError, 404, "run not found"), translate(RuntimeError, 409):
        return job_queue.cancel_run(run_id, user)


@_pooled_route(app.get("/runs/{run_id}/artifacts"), _artifact_threads)
def list_artifacts(run_id: str, x_token: str = Header(default=""), limit: int | None = Query(None, ge=1, le=2147483647)):
    meta = run_views.owned_run_meta(_auth(x_token), run_id)
    return artifacts.list_files(run_id, meta, limit, limiter=_artifact_threads)


@_pooled_route(app.get("/runs/{run_id}/artifacts/{artifact_path:path}"), _artifact_threads)
def get_artifact(run_id: str, artifact_path: str, x_token: str = Header(default="")):
    meta = run_views.owned_run_meta(_auth(x_token), run_id)
    return artifacts.download(run_id, meta, artifact_path)


@_pooled_route(app.get("/runs/{run_id}/trace"), _artifact_threads)
def get_trace(run_id: str, task_id: str, trial: int = 1,
              x_token: str = Header(default="")):
    run = run_views.get_run(_auth(x_token), run_id, include_activity=False)
    return artifacts.trace(run_id, run, task_id, trial)


@app.on_event("startup")
def _start_worker():
    global _workers_started
    if not _workers_started:
        from cosmosforge.server.execution.consumer import Worker

        Worker().start()
        _workers_started = True


if os.environ.get("COSMOSFORGE_LOCAL_SERVICE") == "1":
    from cosmosforge.server.local.routes import router as local_router
    app.include_router(local_router)

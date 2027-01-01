"""Rollout through Harbor, with per-trial trace references and metrics."""

from __future__ import annotations

import json
import math
import os
import secrets
from contextlib import ExitStack, contextmanager, nullcontext
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory

from cosmosforge.core.agents import harbor_agent
from cosmosforge.core.rollouts.metrics import metrics
from cosmosforge.core.rollouts.harbor_runner import AGENT_FAILURE, rollout_config, run_job
from cosmosforge.core.agent_usage import usage_fields
from cosmosforge.core.rollouts.trace import retain_trajectory
from cosmosforge.core.environment.download_proxy import download_proxy, proxy_env
from cosmosforge.core.environment.harbor_settings import (
    DEFAULT_ROLLOUT_HARNESS, resolve_rollout_model, rollout_settings,
)
from cosmosforge.core.environment.harbor_task import load_task_config
from cosmosforge.core.environment.harbor_timeouts import task_timeouts
from cosmosforge.core.environment.mirror_task import stage_task, vision_cache
from cosmosforge.core.environment.metto_proxy import _claude_app, _send_with_retries, metto_proxy, serve_bridge
from cosmosforge.core.environment.network_probe import prepare_docker_network_probe
from cosmosforge.core.environment.networking import offline_model
from cosmosforge.core.oracle_nop import _mean_reward
from cosmosforge.core.providers.qwen import QWEN_KEY, QWEN_MODEL, qwen_app, qwen_settings
from cosmosforge.core.providers import health
from cosmosforge.core.providers.deepseek import MESSAGES_MODELS, configured_route, messages_settings


@download_proxy()
def run_rollout(task_id: str, task_dir: Path, jobs_dir: Path, n: int,
                mirrors: bool = True, harness: str = DEFAULT_ROLLOUT_HARNESS,
                model: str | None = None, *, reserve_retry=None) -> dict:
    from cosmosforge.core.structure import require_single_stage
    require_single_stage(task_dir)
    if not 1 <= n <= 100:
        raise ValueError("N must be between 1 and 100")
    model = resolve_rollout_model(harness, model)
    route = configured_route(model, "rollout", "docker")
    if route:
        model = route.model
    agent_timeout, declared_timeout, job_timeout = task_timeouts(task_dir, attempts=n)
    task = load_task_config(task_dir)
    use_offline_model = (model in {"kimi-k3.1-pro", QWEN_MODEL}
                         or (model in MESSAGES_MODELS and harness == "claude-code")) and offline_model.supports_task(task)
    with ExitStack() as resources:
        unix_socket = None
        if use_offline_model:
            socket_dir = resources.enter_context(TemporaryDirectory(prefix="cf-model-", dir="/tmp"))
            unix_socket = Path(socket_dir) / "model.sock"
        return _docker_rollout(task_id, task_dir, jobs_dir, n, mirrors, harness, model,
                               agent_timeout, declared_timeout, job_timeout, reserve_retry, unix_socket, route)


def _messages_bridge(model, client_key, unix_socket):
    key, base = messages_settings(model)
    app = _claude_app(os.environ[key], client_key=client_key, upstream_base=base, upstream_model=model)
    return serve_bridge(app, os.environ.get("COSMOSFORGE_KIMI_PROXY_HOST", "172.17.0.1"),
                        unix_socket=unix_socket)


def _docker_rollout(task_id, task_dir, jobs_dir, n, mirrors, harness, model,
                    agent_timeout, declared_timeout, job_timeout, reserve_retry, unix_socket, route):
    bridge = (metto_proxy(anthropic=harness == "claude-code", unix_socket=unix_socket)
              if model == "kimi-k3.1-pro" else nullcontext(None))
    client_key = None
    if model in MESSAGES_MODELS and harness == "claude-code":
        client_key = secrets.token_urlsafe(32)
        bridge = _messages_bridge(model, client_key, unix_socket)
    if model == QWEN_MODEL:
        upstream = qwen_settings()
        client_key = secrets.token_urlsafe(32)
        app = qwen_app(os.environ[QWEN_KEY], client_key=client_key,
                       send=partial(_send_with_retries, provider=QWEN_MODEL),
                       anthropic=harness == "claude-code", **upstream)
        bridge = serve_bridge(app, os.environ.get("COSMOSFORGE_QWEN_PROXY_HOST", "172.17.0.1"),
                              unix_socket=unix_socket)
    prepare_docker_network_probe(task_dir, oracle_nop=bool(unix_socket))
    jobs_dir.mkdir(parents=True, exist_ok=True)
    staged = stage_task(task_dir, jobs_dir / "mirror-task", mirrors=mirrors,
                        dataset_cache=vision_cache())
    with bridge as proxy_url:
        if model == QWEN_MODEL and harness != "claude-code":
            proxy_url += "/v1"
        from cosmosforge.core.environment.networking.relay import inference_relay
        relay_overlay = None
        if not unix_socket:
            proxy_url, relay_overlay = inference_relay(staged, jobs_dir, proxy_url)
        settings = rollout_settings(jobs_dir, harness=harness, model=model,
                                    proxy_url=proxy_url, client_key=client_key, route_resolved=route is not None)
        if relay_overlay:
            settings["overlays"].append(str(relay_overlay))
        agent = harbor_agent(settings["harness"], settings["model"], settings["kwargs"],
                             settings.get("env", {}), import_path=settings.get("import_path"))
        config = rollout_config(staged, agent, n, agent_timeout, declared_timeout)
        config["environment"] = {"import_path": "cosmosforge.core.images.docker:DownloadEnvironment", "kwargs": {
            "original_task": str(task_dir), "staged_task": str(staged),
            "sequential_stages": not bool(load_task_config(staged).steps),
            "persistent_env": proxy_env(), "extra_docker_compose": settings["overlays"]}}
        if unix_socket:
            config["environment"]["kwargs"]["offline_model_socket"] = str(unix_socket)
        proc = run_job(jobs_dir / "job-config.yaml", config, job_timeout)
        from cosmosforge.core.rollouts.retry import recover

        @contextmanager
        def retry_setup(retry, selected):
            directory = jobs_dir / (retry["job_name"] + "-settings")
            directory.mkdir(exist_ok=True)
            with ExitStack() as stack:
                url = overlay = token = None
                env = retry["environment"]["kwargs"]
                if harness == "claude-code":
                    token = secrets.token_urlsafe(32)
                    socket = None
                    if unix_socket:
                        socket = unix_socket.with_name(retry["job_name"] + ".sock")
                        env["offline_model_socket"] = str(socket)
                    url = stack.enter_context(_messages_bridge(selected, token, socket))
                    if not socket:
                        url, overlay = inference_relay(staged, directory, url)
                alternate = rollout_settings(directory, harness=harness, model=selected,
                                             proxy_url=url, client_key=token, route_resolved=True)
                env["extra_docker_compose"] = alternate["overlays"] + ([overlay] if overlay else [])
                retry["agents"][0].update(model_name=selected, kwargs=alternate["kwargs"],
                                          env=alternate.get("env", {}))
                yield alternate

        return recover(task_id, jobs_dir, n, settings, config, proc, job_timeout,
                       reserve_retry=reserve_retry, route=route, retry_setup=retry_setup)


def rollout_result(task_id, job_dir, n, settings, proc):
    from harbor.models.trial.result import TrialResult

    results = sorted(job_dir.glob("*/result.json"))
    trials = []
    for index, path in enumerate(results, start=1):
        trial = TrialResult.model_validate_json(path.read_text())
        reward = _mean_reward(trial)
        error = None
        agent_diagnostic = {}
        try:
            failure = json.loads(path.with_name(AGENT_FAILURE).read_text())
            agent_diagnostic = {"agent_error": failure["type"], "agent_error_detail": failure["message"]}
            if failure.get("reported"):
                agent_diagnostic["provider_reported"] = True
        except (OSError, ValueError, KeyError, TypeError):
            pass
        if trial.exception_info:
            exception_type = trial.exception_info.exception_type
            error = f"{exception_type}: {trial.exception_info.exception_message}"
            if reward is not None and math.isfinite(reward):
                if exception_type == "AgentTimeoutError":
                    agent_diagnostic = {"agent_timeout": error}
                elif exception_type == "UnknownApiError":
                    agent_diagnostic["agent_error"] = exception_type
                    if health.classify(trial.exception_info.exception_message or ""):
                        agent_diagnostic["agent_error_detail"] = trial.exception_info.exception_message
                if exception_type in ("AgentTimeoutError", "UnknownApiError"):
                    error = None
            if exception_type == "DownloadVerifierDirError":
                try:
                    failure = json.loads(path.with_name("k8s-verifier-download-error.json").read_text())
                    detail = ": ".join(failure[key] for key in ("reason", "message") if failure.get(key))
                    error += f" ({detail or failure['error']})"
                    if (failure.get("implicit_storage") and failure.get("storage_mb") == 1024
                            and failure.get("reason") == "Evicted"
                            and "Pod ephemeral local storage usage exceeds" in detail):
                        agent_diagnostic["retry_verifier_storage_mb"] = 2048
                except (OSError, ValueError, KeyError, TypeError):
                    pass
        if reward is None:
            from cosmosforge.core.environment.diagnostics.verifier import diagnostic
            if status := diagnostic(path.parent):
                agent_diagnostic["verifier_diagnostic"] = status
        usage = usage_fields(path, trial.agent_result.model_dump() if trial.agent_result else {})
        trials.append({"index": index, "reward": reward, "error": error,
                       **agent_diagnostic, **usage, **retain_trajectory(path.parent, task_dir=settings.get("task_dir"))})
    valid_count = sum(t["reward"] is not None and not t["error"] for t in trials)
    complete = proc.returncode == 0 and len(trials) == valid_count == n
    scores = metrics([trial["reward"] for trial in trials], complete)
    failures = [f"trial {t['index']}: {t['error'] or 'missing reward'}"
                for t in trials if t["error"] or t["reward"] is None]
    detail = "; ".join(failures)
    if not detail:
        detail = proc.stderr[-1000:]

    return {"task_id": task_id, "kind": "rollout", "harness": settings["harness"],
            "model": settings["model"], "n": n, "trials": trials,
            **scores, "passed": bool(scores["pass_at_n"]),
            "error": None if complete else (f"Harbor exited {proc.returncode}; "
                     f"{valid_count}/{n} complete trials; {len(trials)} result files. {detail}")}

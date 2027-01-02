"""Submit reviews and rollouts and confirm the server's chosen backend."""

import time

import typer

from cosmosforge.core.environment.harbor_settings import DEFAULT_ROLLOUT_HARNESS, resolve_rollout_model


def _submission_endpoint(endpoint: str, k8s: bool, local: bool, docker: bool = False) -> str:
    if sum((k8s, local, docker)) > 1:
        raise typer.BadParameter("--docker, --k8s and deprecated --local cannot be combined.")
    if local:
        typer.echo("--local is deprecated; use --docker for server Docker, or `cf local review` for this machine.", err=True)
    local = local or docker
    if local:
        return f"{endpoint}/local"
    return f"{endpoint}/k8s" if k8s else endpoint


def _confirm_submission(result: dict, k8s: bool, local: bool = False) -> str:
    run_id = result["run_id"]
    typer.echo(f"RUN_ID={run_id}")
    if local and (result.get("backend") != "docker" or not result.get("local")):
        typer.echo("Run was submitted, but the server did not confirm Docker-only routing.", err=True)
        raise typer.Exit(1)
    counts = result.get("trial_counts")
    if counts:
        typer.echo(f"Model: {result['model']}", err=True)
        typer.echo(f"Planned trials: K8s {counts['k8s']} | Docker {counts['docker']}", err=True)
    if k8s:
        backend = result.get("backend")
        if backend == "k8s":
            return run_id
        if result.get("requested_backend") == "k8s" and backend in {"mixed", "docker"}:
            label = "Mixed (Kubernetes and Docker)" if backend == "mixed" else "Docker (fallback)"
            if not counts or backend == "docker":
                typer.echo(f"Backend: {label}", err=True)
        else:
            typer.echo("Run was submitted, but the server did not confirm Kubernetes routing.", err=True)
            raise typer.Exit(1)
    return run_id


def _submit_run(client, endpoint, data):
    """Retry only explicit pre-enqueue rejections, never ambiguous timeouts."""
    # A cold accounting scan can take more than a minute for large accounts.
    deadline = time.monotonic() + 180
    announced = False
    while True:
        response = client.post(endpoint, data=data)
        if (response.status_code != 503 or
                response.headers.get("X-Cosmosforge-Not-Queued") != "true" or
                time.monotonic() >= deadline):
            return response
        if not announced:
            typer.echo("Waiting for the server to accept the submission…", err=True)
            announced = True
        time.sleep(min(2, max(0, deadline - time.monotonic())))


def _trace_policy(traces: str, with_traces: bool) -> str:
    if traces not in {"auto", "required", "off"}:
        raise typer.BadParameter("--traces must be auto, required or off")
    if with_traces and traces == "off":
        raise typer.BadParameter("--with-traces conflicts with --traces off")
    return "required" if with_traces else traces


def tbs_analyze(
    task_id: str = typer.Argument(..., help="Task path or folder name."),
    concurrency: int | None = typer.Option(None, "--concurrency", min=1, help="Maximum concurrent analysis tasks in this run."),
    traces: str = typer.Option("auto", help="Latest same-upload rollout: auto, required or off."),
    with_traces: bool = typer.Option(False, "--with-traces", help="Require all latest rollout traces."),
    detach: bool = typer.Option(False, "--detach"),
    k8s: bool = typer.Option(False, "--k8s"),
    docker: bool = typer.Option(False, "--docker"),
    mirrors: bool = typer.Option(True, "--mirrors/--no-mirrors"),
    harness: str = typer.Option("codex"),
    model: str = typer.Option("deepseek-flash"),
):
    """Analyze scientific tasks with Harbor and optional full rollout trajectories."""
    eval(task_id, ["tbs-analyze"], model, harness, detach, k8s, docker, False, mirrors,
         concurrency, _trace_policy(traces, with_traces))


def trace_audit(
    target: str = typer.Argument(..., help="Rollout run ID, task path or folder."),
    concurrency: int | None = typer.Option(None, min=1, help="Maximum simultaneous review tasks."),
    traces: str = typer.Option("auto", help="Use retained evidence (auto) or require all traces (required)."),
    detach: bool = typer.Option(False, "--detach"),
    k8s: bool = typer.Option(False, "--k8s"),
    docker: bool = typer.Option(False, "--docker"),
    mirrors: bool = typer.Option(True, "--mirrors/--no-mirrors"),
):
    """Explain failed rollout trials with a Harbor reviewer."""
    eval(target, ["trace-audit"], "deepseek-flash", "codex", detach, k8s, docker, False, mirrors,
         concurrency, traces)


def eval(
    task_id: str = typer.Argument(..., help="Task path or folder name."),
    check: list[str] = typer.Option(None, "--check", help="Checks, comma-separated or repeated."),
    model: str = typer.Option("deepseek-flash", "--model",
                              help="Review model is fixed to deepseek-flash."),
    harness: str = typer.Option("codex", help="Review harness is fixed to codex."),
    detach: bool = typer.Option(False, "--detach", help="Return the run ID without waiting."),
    k8s: bool = typer.Option(False, "--k8s", help="Run checks on the configured Kubernetes cluster."),
    docker: bool = typer.Option(False, "--docker", help="Use only the cloud server Docker backend."),
    local: bool = typer.Option(False, "--local", hidden=True),
    mirrors: bool = typer.Option(True, "--mirrors/--no-mirrors",
                                 help="Use domestic mirrors for Harbor task setup."),
    concurrency: int | None = typer.Option(None, "--concurrency", min=1, help="Maximum concurrent analysis tasks in this run."),
    traces: str = typer.Option("auto", help="Rollout evidence for analysis: auto, required or off."),
):
    """Review a task; defaults to oracle-nop."""
    traces = _trace_policy(traces, False)
    from cosmosforge.core.checks import EVIDENCE_CHECKS, parse_checks

    endpoint = _submission_endpoint("/eval", k8s, local, docker)
    try:
        selected = parse_checks(check)
        if "trace-audit" in selected and traces == "off":
            raise ValueError("Trace audit requires rollout evidence")
        uses_evidence = any(check in EVIDENCE_CHECKS for check in selected)
        if traces != "auto" and not uses_evidence:
            raise ValueError("--traces requires one of these checks: " + ", ".join(EVIDENCE_CHECKS))
        from cosmosforge.core.environment.harbor_settings import validate_harness
        validate_harness(harness, model)
    except ValueError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from exc
    from cosmosforge.core.providers.deepseek import LEGACY_ROLLOUT, ROLLOUT
    if model == LEGACY_ROLLOUT:
        model = ROLLOUT
    if harness != "codex" or model not in {"deepseek-flash", ROLLOUT}:
        typer.echo("Review requires codex + deepseek-flash; omit model/harness overrides.", err=True)
        raise typer.Exit(2)
    data = {"task_id": task_id, "checks": ",".join(selected)}
    if concurrency is not None:
        data["concurrency"] = concurrency
    if uses_evidence:
        data["traces"] = traces
    data.update(mirrors=mirrors, model=model, harness=harness)
    if k8s:
        data["k8s"] = True
    _launch("eval", endpoint, data, k8s, local or docker, detach)


def rollout(
    task_id: str = typer.Argument(..., help="Task path or folder name."),
    trace_audit: bool = typer.Option(False, "--trace-audit", help="Queue a separate review after the rollout finishes."),
    n: int = typer.Option(1, "-n", "--n", min=1, max=100, help="Trials per task."),
    concurrency: int | None = typer.Option(None, "--concurrency", min=1,
        help="Maximum tasks from this run active together; server limits still apply."),
    max_concurrency: int = typer.Option(-1, "--max-concurrency", max=2_147_483_647,
        help="Maximum active trials across this run. Use -1 for no run-level cap."),
    harness: str = typer.Option(DEFAULT_ROLLOUT_HARNESS,
                               help="Harbor agent: claude-code, codex, or pi."),
    model: str = typer.Option("", help="Model name; defaults depend on the selected harness."),
    detach: bool = typer.Option(False, "--detach", help="Return without waiting."),
    k8s: bool = typer.Option(False, "--k8s", help="Run trials on the configured Kubernetes cluster."),
    docker: bool = typer.Option(False, "--docker", help="Use only the cloud server Docker backend."),
    local: bool = typer.Option(False, "--local", hidden=True),
    mirrors: bool = typer.Option(True, "--mirrors/--no-mirrors",
                                 help="Use domestic mirrors for Harbor task setup."),
):
    """Run trials with Harbor and report best@N, mean@N, pass@N."""
    if max_concurrency != -1 and max_concurrency < 1:
        raise typer.BadParameter("Use -1 or a positive integer.", param_hint="--max-concurrency")
    endpoint = _submission_endpoint("/rollout", k8s, local, docker)
    try:
        model = resolve_rollout_model(harness, model)
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc
    data = {"task_id": task_id, "n": n, "mirrors": mirrors, "harness": harness, "model": model}
    if concurrency is not None:
        data["concurrency"] = concurrency
    if trace_audit:
        data["trace_audit"] = True
    if max_concurrency != -1:
        data["max_concurrency"] = max_concurrency
    _launch("rollout", endpoint, data, k8s, local or docker, detach)


def _launch(kind, endpoint, data, k8s, docker, detach):
    from cosmosforge.client.cli import _client, _require_status, _wait_for_run, load_config

    with _client(load_config()) as client:
        response = _submit_run(client, endpoint, data=data)
        _require_status(response, kind, 202)
        result = response.json()
        run_id = _confirm_submission(result, k8s, docker)
        if data.get("trace_audit"):
            child = result.get("trace_audit_run_id")
            if not child:
                typer.echo("Rollout submitted. Server did not schedule a trace audit.", err=True)
                raise typer.Exit(1)
            typer.echo(f"TRACE_AUDIT_RUN_ID={child}")
        if not detach:
            _wait_for_run(client, run_id)

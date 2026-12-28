"""dreamscale train — fine-tune a base model on a LeRobot dataset (see dreamscale.trainings).

`dreamscale train --dataset towels --base pi0.5` reads the dataset, shows the exact quote and asks
once: "Start training?". Then it starts the run and follows it on one live line (Ctrl-C stops
following; training continues). The server checks every dataset before the GPUs start. A folder is
uploaded first (`dreamscale datasets upload`, datasets_cmd.py). `list`, `show`, `cancel`, `rm` and
`deploy` take it from there. Mirrors checkpoints_cmd.py.
"""

from __future__ import annotations

import asyncio
import json
import os
import shlex
import sys
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
from dreamscale_core.training_data import CHECK_SCOPE
from dreamscale_core.training_quotes import charged_usd
from rich.text import Text

from dreamscale import errors, tables
from dreamscale.checkpoints_cmd import (
    AUTO_REGION,
    _check_region,
    follow_build,
    parse_region,
    region_of,
    robot_line,
)
from dreamscale.control import ControlPlaneClient
from dreamscale.trainings import (
    _POLL_FAILURES,
    ACTIVE,
    COMMAND,
    EVAL_CAVEAT,
    _offered_bases_text,
    active_run,
    base_name,
    call,
    check_estimate,
    check_line,
    close_printer,
    dataset_body,
    dataset_line,
    duration,
    estimate_body,
    fingerprint,
    folder_lines,
    follow,
    forget_start,
    health_warning_lines,
    held_out_metric,
    live_printer,
    mapping_lines,
    outcome_lines,
    parse_datasets,
    preflight_body,
    preflight_lines,
    problem_error,
    quote_lines,
    resolve_source,
    run_line,
    run_page,
    run_settings,
    size_text,
    start_run,
    status_text,
    usd,
)

# More than this share removed usually means a calibration or logging fault, not bad demos.
REMOVED_WARNING_SHARE = 0.3
_BAR = 20


def ask(prompt: str, default: bool = True) -> bool:
    import click

    try:
        return click.confirm(prompt, default=default, err=True)
    except click.Abort:
        return False


def _stderr(line: str) -> None:
    print(line, file=sys.stderr)


def _confirm_required(what: str) -> errors.DreamscaleError:
    return errors.DreamscaleError(
        errors.ErrorInfo(
            code="confirm_required",
            problem=f"{what} needs a yes, and there is no terminal to ask in",
            cause="stdin isn't a terminal (a script, a pipe or an agent)",
            fix="rerun with --yes to accept what's shown above",
        )
    )


def _bar(label: str, done: int, total: int, started: float, now: float) -> str:
    filled = round(_BAR * done / total) if total else _BAR
    unit, scale = ("GB", 1e9) if total >= 1e8 else ("MB", 1e6)
    return (
        f"{label} {'━' * filled}{'─' * (_BAR - filled)} {done / scale:.1f} of "
        f"{total / scale:.1f} {unit} · {duration(now - started)}"
    )


def _progress(printer: Callable[[str], None], live: bool, label: str,
              clock: Callable[[], float] = time.monotonic) -> Callable[[int, int], None]:
    """A byte progress bar: redrawn on a terminal, a line per quarter in logs."""
    started, last = clock(), [-1]

    def update(done: int, total: int) -> None:
        if not total:
            return
        quarter = done * 4 // total if total else 4
        if live or quarter != last[0]:
            printer(_bar(label, done, total, started, clock()))
            last[0] = quarter

    return update


def upload_folder(client_factory, local, *, print_fn, kind: str = "dataset",
                  base_model: str | None = None) -> str:
    """Hash then upload ``local``'s files (``root``, ``files`` as (path, size), ``bytes``, and
    optional ``slices``: uploads.Slice by path) with a progress bar; Ctrl-C pauses. Returns
    the complete upload's id."""
    from dreamscale import uploads
    from dreamscale.trainings import _upload as send

    slices = getattr(local, "slices", None) or {}
    printer, live = live_printer(print_fn)
    started = time.monotonic()
    try:
        files = uploads.manifest(
            local.root, local.files, progress=_progress(printer, live, "Reading files"),
            **({"slices": slices} if slices else {}),
        )
        done = asyncio.run(send(
            client_factory, local.root, files, progress=_progress(printer, live, "Uploading"),
            kind=kind,
            **({"base_model": base_model} if base_model is not None else {}),
            **({"slices": slices} if slices else {}),
        ))
    except KeyboardInterrupt:
        close_printer(printer, print_fn)
        print_fn("Upload paused. Run the same command to resume; sent parts aren't resent.")
        raise
    finally:
        close_printer(printer, print_fn)
    took = int(time.monotonic() - started)
    if done.get("sent"):
        print_fn(f"✓ Uploaded {size_text(done['sent'])} in {duration(took)}")
    else:
        print_fn(f"✓ Already uploaded ({size_text(local.bytes)})")
    return done["id"]


def follow_run(
    run: dict,
    *,
    client_factory: Callable[..., Any],
    print_fn: Callable[[str], None],
    sleep: Callable[[float], None] = time.sleep,
    show_url: bool = True,
    show_deploy_hint: bool = True,
) -> dict:
    """Follow until the run finishes; Ctrl-C detaches with the commands to come back."""
    if show_url and (link := run_page(run["id"])):
        print_fn(f"Dashboard: {link}")
    print_fn(
        "Ctrl-C stops following; training continues. "
        f"Stop it: {COMMAND} stop {run['id']}"
    )
    try:
        run = follow(run, client_factory=client_factory, print_fn=print_fn, sleep=sleep)
    except KeyboardInterrupt:
        print_fn(f"Stopped following {run['id']}; training continues. "
                 f"Follow again: {COMMAND} show {run['id']}")
        return run
    for line in outcome_lines(run, show_deploy_hint=show_deploy_hint):
        print_fn(line)
    return run


def _deploy_plan_line(
    *, region: str | None, into: str | None, deploy_note: str | None
) -> str:
    if into is not None:
        suffix = f" ({deploy_note})" if deploy_note else ""
        return f"  After training: promote latest checkpoint into {into}{suffix}"
    return f"  After training: deploy latest checkpoint (region: {region or AUTO_REGION})"


def _deploy_followup_command(
    run_id: str, *, region: str | None, into: str | None, deploy_note: str | None
) -> str:
    parts = [f"{COMMAND} deploy {run_id}"]
    if into is not None:
        parts.append(f"--into {shlex.quote(into)}")
        if deploy_note:
            parts.append(f"--note {shlex.quote(deploy_note)}")
    elif region and region != AUTO_REGION:
        parts.append(f"--region {shlex.quote(region)}")
    return " ".join(parts)


def run_create(
    *,
    dataset: str | list[str],
    base: str | None = None,
    steps: int | None = None,
    max_usd: Any = None,
    training_mode: str | None = None,
    compute_tier: str | None = None,
    rtc: bool | None = None,
    name: str | None = None,
    notes: str | None = None,
    hf_token: str | None = None,
    learning_rate: float | None = None,
    prompt: str | None = None,
    hardware_check: bool = True,
    trim_idle: bool | None = None,
    allow_high_drop_rate: bool = False,
    image_cache: str = "jpeg",
    mapping: dict | None = None,
    inputs: dict | None = None,
    eval_fraction: float | None = None,
    base_step: int | None = None,
    normalization: str | None = None,
    batch_size: int | None = None,
    warmup_steps: int | None = None,
    lr_schedule: str | None = None,
    checkpoint_every: int | None = None,
    training_options: dict | None = None,
    auto_deploy: bool = False,
    auto_pause_on_guardrail: bool = False,
    yes: bool = False,
    wait: bool = True,
    deploy: bool = False,
    region: str | None = None,
    into: str | None = None,
    deploy_note: str | None = None,
    json_output: bool = False,
    quote_only: bool = False,
    preflight: bool = True,
    client_factory: Callable[..., Any] = ControlPlaneClient,
    print_fn: Callable[[str], None] = print,
    confirm_fn: Callable[[str], bool] = ask,
    interactive: bool | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> dict:
    """Read, quote, one confirm, start, follow. ``quote_only`` stops at the quote (``--yes`` or
    not) and returns the estimate: nothing is started. With ``deploy=True``, waits for the run
    to reach ``ready`` and then deploys the latest checkpoint (or promotes into ``into``)."""
    out = _stderr if json_output and print_fn is print else print_fn
    interactive = sys.stdin.isatty() if interactive is None else interactive
    if not deploy:
        if region is not None or into is not None or deploy_note is not None:
            raise errors.DreamscaleError(
                errors.ErrorInfo(
                    code="invalid_deploy_option",
                    problem="--region, --into, and --deploy-note require --deploy",
                    cause="deployment options were passed without --deploy",
                    fix="add --deploy, or omit the deployment option",
                )
            )
    else:
        if not wait:
            raise errors.DreamscaleError(
                errors.ErrorInfo(
                    code="invalid_deploy_option",
                    problem="--deploy cannot be combined with --no-wait",
                    cause="--deploy waits for the run to reach ready before deploying",
                    fix=f"omit --no-wait, or deploy later with `{COMMAND} deploy <run_id>`",
                )
            )
        if into is not None:
            into = into.strip()
            if not into:
                raise errors.DreamscaleError(
                    errors.ErrorInfo(
                        code="invalid_deploy_option",
                        problem="--into cannot be empty",
                        cause="no deployment name or ID was given",
                        fix="pass a deployment (<account>/<slug>, slug, or ckpt_…), or omit --into",
                    )
                )
        if deploy_note is not None and into is None:
            raise errors.DreamscaleError(
                errors.ErrorInfo(
                    code="invalid_deploy_option",
                    problem="--deploy-note requires --into",
                    cause="revision notes only apply when promoting into an existing deployment",
                    fix="pass --into <deployment>, or omit --deploy-note",
                )
            )
        if region is not None and into is not None:
            raise errors.DreamscaleError(
                errors.ErrorInfo(
                    code="invalid_deploy_option",
                    problem="--region cannot be combined with --into",
                    cause="an existing deployment keeps its own region",
                    fix="omit --region (or move it with `dreamscale deployments region`)",
                )
            )
        if region is not None:
            try:
                region = parse_region(region)
            except ValueError as error:
                raise errors.DreamscaleError(
                    errors.ErrorInfo(
                        code="invalid_region",
                        problem=str(error),
                        cause="invalid --region value",
                        fix="pass a region id such as us-west or japan, or auto",
                    )
                ) from None
    if not base:
        raise errors.catalog("base_required", bases=_offered_bases_text(client_factory))
    source = resolve_source(
        parse_datasets(dataset if isinstance(dataset, list) else [dataset]), client_factory
    )
    body = run_settings(
        base=base, steps=steps, max_usd=max_usd,
        training_mode=training_mode, compute_tier=compute_tier,
        rtc=rtc, name=name, notes=notes,
        learning_rate=learning_rate, prompt=prompt, hardware_check=hardware_check,
        trim_idle=trim_idle, allow_high_drop_rate=allow_high_drop_rate,
        mapping=mapping, eval_fraction=eval_fraction,
        base_step=base_step, normalization=normalization, batch_size=batch_size,
        warmup_steps=warmup_steps, lr_schedule=lr_schedule, checkpoint_every=checkpoint_every,
        inputs=inputs, image_cache=image_cache,
        training_options=training_options,
        auto_deploy=auto_deploy,
        auto_pause_on_guardrail=auto_pause_on_guardrail,
    )
    fp = fingerprint(source, body)

    def finish(run: dict) -> dict:
        if wait and run.get("status") in ACTIVE:
            run = follow_run(
                run,
                client_factory=client_factory,
                print_fn=out,
                sleep=sleep,
                show_url=False,
                show_deploy_hint=not deploy,
            )
        if deploy:
            status = run.get("status")
            cmd = _deploy_followup_command(
                run["id"], region=region, into=into, deploy_note=deploy_note
            )
            if status == "ready":
                try:
                    deployment = run_deploy(
                        run_id=run["id"],
                        region=None if into is not None else (region or AUTO_REGION),
                        into=into,
                        note=deploy_note,
                        wait=True,
                        client_factory=client_factory,
                        print_fn=out,
                        sleep=sleep,
                    )
                except KeyboardInterrupt:
                    out(
                        f"Stopped following deployment for {run['id']}. "
                        f"Check deployments (`dreamscale deployments list`) or deploy later: {cmd}"
                    )
                    run = {
                        **run,
                        "deploy_error": {
                            "code": "interrupted",
                            "message": "Interrupted while deploying.",
                            "fix": cmd,
                        },
                    }
                except errors.DreamscaleError as error:
                    out(error.render())
                    out(
                        f"Training run {run['id']} is ready, but deploying it failed. "
                        f"Deploy it later with: {cmd}"
                    )
                    run = {
                        **run,
                        "deploy_error": {
                            "code": error.code,
                            "message": error.info.problem,
                            "fix": error.info.fix or cmd,
                        },
                    }
                except httpx.TransportError as error:
                    out(f"✗ Deploying {run['id']} failed: {error}")
                    out(
                        f"Training run {run['id']} is ready, but deploying it failed. "
                        f"Deploy it later with: {cmd}"
                    )
                    run = {
                        **run,
                        "deploy_error": {
                            "code": "transport_error",
                            "message": str(error) or type(error).__name__,
                            "fix": cmd,
                        },
                    }
                else:
                    run = {**run, "deployment": deployment}
            elif status in ACTIVE:
                out(f"Skipped deploy because you stopped following. Once ready, run: {cmd}")
            elif status == "failed":
                out(f"Not deploying {run['id']}: training run failed.")
            else:
                out(f"Not deploying {run['id']}: training run ended as {status}, not ready.")
        if json_output:
            print_fn(json.dumps(run, indent=2, sort_keys=True))
        return run

    existing = None if quote_only else active_run(client_factory, fp)
    if existing is not None:
        out(f"{existing['id']} is already training this dataset with these settings.")
        if link := run_page(existing["id"]):
            out(f"  Dashboard: {link}")
        if deploy:
            out(_deploy_plan_line(region=region, into=into, deploy_note=deploy_note))
        return finish(existing)
    token = hf_token or os.environ.get("HF_TOKEN") or None
    extra = {"hf_token": token} if token else {}
    request = {**body, **extra, "dataset": dataset_body(source)}

    def quote() -> dict:
        estimate = call(client_factory, "estimate_training", estimate_body(request))
        # A quote alone is still shown when something would stop the run (the balance, say).
        if not (quote_only and estimate.get("quote")):
            check_estimate(estimate, f"the estimate for {source.label}")
        return estimate

    estimate = quote()
    summary = estimate.get("summary") or {}
    preset = (estimate.get("contract") or {}).get("preset")
    out(f"Reading {source.label} (LeRobot {summary.get('version', '?')})")
    out(f"  ✓ {dataset_line(summary, None if preset == 'custom' else preset)}")
    for line in [*folder_lines(summary, several=source.kind == "several"),
                 *mapping_lines(summary, picked=bool(mapping))]:
        out(f"    {line}")
    for summary_note in summary.get("notes") or []:
        out(f"! {summary_note}")
    preflight_report: dict[str, Any] | None = None
    if preflight:
        cached_pf = estimate.get("preflight")
        if isinstance(cached_pf, dict):
            preflight_report = cached_pf
        else:
            try:
                preflight_report = call(
                    client_factory, "preflight_training", preflight_body(request)
                )
            except AttributeError:
                preflight_report = None
            except errors.DreamscaleError as pf_err:
                if pf_err.code not in ("not_found", "http_404"):
                    preflight_report = {
                        "status": "unavailable",
                        "unavailable_reason": pf_err.info.problem,
                    }
    if preflight_report is not None:
        for line in preflight_lines(preflight_report):
            out(line)
    elif hardware_check:
        out("  Auto-clean: runs on our side before training starts (free)")
        out(f"    {CHECK_SCOPE}")
    else:
        out("  Auto-clean: off (heuristic cleaning skipped; structural integrity checks still run)")
    demo_hours = summary.get("demo_hours")
    question = "Start training and deploy?" if deploy else "Start training?"
    if quote_only:
        if preflight_report is not None and "preflight" not in estimate:
            estimate = {**estimate, "preflight": preflight_report}
        for line in quote_lines(estimate, demo_hours, rtc=request.get("rtc")):
            out(line)
        if deploy:
            out(_deploy_plan_line(region=region, into=into, deploy_note=deploy_note))
        if not estimate.get("can_start", True):
            for problem in estimate.get("problems") or []:
                error = problem_error(problem, f"the estimate for {source.label}")
                out(f"! Can't start yet: {error.info.problem.rstrip('.')}. {error.fix}")
        out("Quote only: nothing started.")
        if json_output:
            print_fn(json.dumps(estimate, indent=2, sort_keys=True))
        return estimate

    if preflight_report is not None and preflight_report.get("status") == "blocking":
        raise errors.DreamscaleError(
            errors.ErrorInfo(
                code="preflight_blocking",
                problem=str(
                    preflight_report.get("blocking_reason")
                    or "Pre-run dataset health check found blocking structural issues"
                ),
                cause=f"pre-run dataset health check for {source.label}",
                fix=str(
                    preflight_report.get("blocking_fix")
                    or "Inspect the findings above, fix the dataset or column mapping, or rerun "
                    "with --allow-high-drop-rate if only the high-removal tripwire fired."
                ),
            )
        )

    def accept(estimate: dict) -> None:
        for line in quote_lines(estimate, demo_hours, rtc=request.get("rtc")):
            out(line)
        if deploy:
            out(_deploy_plan_line(region=region, into=into, deploy_note=deploy_note))
        if yes:
            return
        if not interactive:
            raise _confirm_required("Starting a training run")
        if not confirm_fn(question):
            raise KeyboardInterrupt

    try:
        accept(estimate)
    except KeyboardInterrupt:
        out("Nothing started.")
        return {}
    for attempt in range(2):
        try:
            run = start_run(
                client_factory, {**request, "accept_usd": estimate["quote"]["usd"]}, fp,
                sleep=sleep,
            )
            break
        except errors.DreamscaleError as error:
            if error.code != "quote_changed" or attempt:
                raise
            forget_start(fp)
            out("The price changed since the quote:")
            estimate = quote()
            try:
                accept(estimate)
            except KeyboardInterrupt:
                out("Nothing started.")
                return {}
    quoted = run.get("quote") or estimate["quote"]
    out(
        f"Started {run['id']} · {base_name(quoted.get('base'))} · "
        f"{int(quoted.get('steps') or 0):,} steps · ~{usd(quoted.get('usd'))}, charged as it "
        "trains"
    )
    link = run_page(run["id"])
    if link:
        out(f"  Dashboard: {link}")
    if not wait:
        out(f"Follow it: {COMMAND} show {run['id']}")
    return finish(run)


def describe(run: dict) -> list[str]:
    dataset = run.get("dataset") or {}
    source = dataset.get("source") or {}
    summary = dataset.get("summary") or {}
    preset = (run.get("contract") or {}).get("preset")
    quote = run.get("quote") or {}
    cost = run.get("cost") or {}
    def where_part(part: dict) -> str:
        if part.get("kind") == "huggingface":
            return (f"hf://{part.get('repo')}{'/' + part['path'] if part.get('path') else ''}"
                    f"@{part.get('revision') or 'main'}")
        if part.get("kind") == "dataset":
            return (f"{part.get('name')} v{part.get('version')}"
                    + (" (deleted)" if part.get("deleted") else ""))
        return f"uploaded ({part.get('upload_id')})"

    where = (
        " + ".join(where_part(part) for part in source.get("datasets") or [])
        if source.get("kind") == "several"
        else where_part(source)
    )
    settings = run.get("settings") or {}
    lines = [
        f"{run['id']}  {run.get('name')}  ({base_name(run.get('base') or quote.get('base'))})",
        f"  status:   {status_text(run)}",
    ]
    if link := run_page(run["id"]):
        lines.append(f"  url:      {link}")
    lines.append(
        f"  dataset:  {where} · {dataset_line(summary, None if preset == 'custom' else preset)}"
    )
    lineage = run.get("lineage") or []
    parent = settings.get("parent") or {}
    if len(lineage) > 1:
        parts = []
        for node in lineage:
            kind = node.get("kind")
            if kind == "run":
                step = node.get("step")
                step_txt = f" (step {int(step):,})" if isinstance(step, int) else ""
                deleted_txt = " [deleted]" if node.get("exists") is False else ""
                parts.append(f"{node.get('name') or node.get('id')}{step_txt}{deleted_txt}")
            elif kind == "deployment":
                parts.append(f"deployment {node.get('name') or node.get('id')}")
            else:
                parts.append(str(node.get("name") or node.get("id") or ""))
        parts.append(str(run.get("name") or run["id"]))
        lines.append(f"  lineage:  {' → '.join(parts)}")
    elif parent:
        if parent.get("artifact_id"):  # an imported deployment: no run, no step
            source = f" (imported from {parent['source']})" if parent.get("source") else ""
            lines.append(f"  from:     deployment {parent.get('deployment')}{source}")
        else:
            lines.append(
                (f"  from:     deployment {parent['deployment']} · " if parent.get("deployment")
                 else "  from:     ")
                + f"{parent.get('name')} · step {int(parent.get('step') or 0):,} "
                f"({parent.get('run_id')})"
            )
    if run.get("notes"):
        lines.append(f"  notes:    {run['notes']}")
    if dataset.get("check"):
        lines.append(f"  check:    {check_line(dataset['check'])}")
        note = (dataset["check"].get("normalization") or {}).get("note")
        if note:
            lines.append(f"            {note}")
    mode_val = (
        run.get("training_mode") or settings.get("training_mode") or quote.get("training_mode")
    )
    tier_val = run.get("compute_tier") or settings.get("compute_tier") or quote.get("compute_tier")
    mode_tag = " · Fast (LoRA)" if mode_val == "fast" else ""
    tier_tag = " · Standard tier" if tier_val == "standard" else ""
    lines += [
        f"  length:   {int(quote.get('steps') or 0):,} steps · {quote.get('samples', 0):,} "
        f"samples · RTC {'on' if settings.get('rtc', True) else 'off'}{mode_tag}{tier_tag}",
        f"  cost:     {usd(cost.get('held_usd', 0))} taken · {usd(cost.get('charged_usd', 0))} "
        f"charged" + (f" · {usd(cost['refunded_usd'])} refunded"
                      if float(cost.get("refunded_usd") or 0) else ""),
    ]
    held = settings.get("eval_fraction")  # opt-in: only a run that held episodes out
    label, field, point = held_out_metric(run)
    if held:
        evals = [e for e in run.get("eval_metrics") or [] if isinstance(e.get(point), int | float)]
        latest = f" · {label} {evals[-1][point]:.3g}" if evals else ""
        lines.append(f"  eval:     {float(held):.0%} of episodes held out{latest}")
    shown = "held-out" if field == "eval_loss" else label
    for checkpoint in run.get("checkpoints") or []:
        loss = checkpoint.get("loss")
        held_out = checkpoint.get(field)  # shown, never used to mark a checkpoint best
        star = " ★" if checkpoint.get("starred") else ""
        label_txt = f' · "{checkpoint["label"]}"' if checkpoint.get("label") else ""
        lines.append(
            f"  checkpoint: step {int(checkpoint.get('step') or 0):,}{star}"
            + (f" · loss {loss:.3g}" if isinstance(loss, int | float) else "")
            + (f" · {shown} {held_out:.3g}" if isinstance(held_out, int | float) else "")
            + (" · RTC trained" if checkpoint.get("rtc_trained") else "")
            + label_txt
            + (f" · deployed {checkpoint['deployment_id']}"
               if checkpoint.get("deployment_id") else "")
        )
    if held:
        lines.append(f"  {EVAL_CAVEAT}")
    progress = run.get("progress") or {}
    auto_deploy = progress.get("auto_deploy")
    if isinstance(auto_deploy, dict) and (
        auto_deploy.get("enabled") or auto_deploy.get("deployment_id")
    ):
        dep_ref = auto_deploy.get("deployment_slug") or auto_deploy.get("deployment_id")
        if dep_ref and auto_deploy.get("last_deployed_step"):
            rev = auto_deploy.get("last_revision_number")
            rev_str = f" (v{rev})" if rev else ""
            tail = " · promoting new checkpoints" if auto_deploy.get("enabled") else ""
            lines.append(
                f"  auto-deploy: {dep_ref}{rev_str} at step "
                f"{int(auto_deploy['last_deployed_step']):,}{tail}"
            )
        elif auto_deploy.get("enabled"):
            lines.append(f"  auto-deploy: armed ({auto_deploy.get('mode') or 'first'})")
    lines.extend(health_warning_lines(run))
    return lines


def run_show(
    *,
    run_id: str,
    json_output: bool = False,
    client_factory: Callable[..., Any] = ControlPlaneClient,
    print_fn: Callable[[str], None] = print,
    sleep: Callable[[float], None] = time.sleep,
) -> dict:
    run = call(client_factory, "get_training", run_id)
    if json_output:
        print_fn(json.dumps(run, indent=2, sort_keys=True))
        return run
    for line in describe(run):
        print_fn(line)
    if run.get("status") in ACTIVE:
        return follow_run(
            run, client_factory=client_factory, print_fn=print_fn, sleep=sleep, show_url=False
        )
    for line in outcome_lines(run):
        print_fn(line)
    return run


def run_list(
    *,
    json_output: bool = False,
    client_factory: Callable[..., Any] = ControlPlaneClient,
    print_fn: Callable[[str], None] = print,
) -> dict:
    listed = call(client_factory, "list_trainings")
    if json_output:
        print_fn(json.dumps(listed, indent=2, sort_keys=True))
        return listed
    runs = listed.get("trainings") or []
    if not runs:
        print_fn("Training runs")
        print_fn("  None yet. Upload a dataset: dreamscale datasets upload ./my_dataset")
        print_fn(f"  Then train on it: {COMMAND} --dataset my_dataset --base BASE")
        return listed
    for line in list_lines(runs, now=_now()):
        print_fn(line)
    return listed


# A run's status as `train list` shows it: (label, tables kind).
_LIST_STATUSES = {
    "queued": ("Queued", "active"), "preparing": ("Preparing", "active"),
    "training": ("Training", "active"), "ready": ("Ready", "ok"),
    "stopped": ("Stopped", "idle"), "canceled": ("Canceled", "idle"), "failed": ("Failed", "bad"),
}


def _list_status(run: dict) -> Text:
    """`● Training · ~2 h 10 m left`, `○ Stopped · resume by Nov 23`, `● Ready`."""
    status = str(run.get("status") or "")
    label, kind = _LIST_STATUSES.get(status, (status.capitalize(), "idle"))
    progress, detail = run.get("progress") or {}, ""
    if status in ACTIVE:
        # The phase names what an active run is doing (`Checking data`, `Saving`).
        label = status_text(run).split(" · ")[0]
        if label.startswith("Training") and progress.get("eta_seconds") is not None:
            detail = f"~{duration(progress['eta_seconds'])} left"
    elif status == "stopped":
        resume = run.get("resume") or {}
        until = resume.get("resumable_until")
        if resume.get("can_resume") and isinstance(until, str):
            when = datetime.fromisoformat(until.replace("Z", "+00:00"))
            detail = f"resume by {when:%b} {when.day}"
            if resume.get("reason") == "credits":
                detail = f"out of credits · {detail}"
    return tables.status(label, kind, detail)


def _list_steps(run: dict) -> Text:
    """`33,517`, or `961 / 3,000` for a run that hasn't reached its last step."""
    progress, resume = run.get("progress") or {}, run.get("resume") or {}
    step = progress.get("step") if progress.get("step") is not None else resume.get("steps_done")
    total = progress.get("total_steps") or (run.get("quote") or {}).get("steps")
    if step is None:
        return tables.none()
    if not total or int(step) >= int(total):
        return Text(f"{int(step):,}")
    return Text.assemble(f"{int(step):,}", (f" / {int(total):,}", tables.DIM))


def _list_checkpoints(run: dict) -> Text:
    """`5`, or `5 · ★1 · 1 deployed`."""
    checkpoints = [c for c in run.get("checkpoints") or [] if isinstance(c, dict)]
    if not checkpoints:
        return tables.none()
    starred = sum(1 for c in checkpoints if c.get("starred"))
    deployed = sum(1 for c in checkpoints if c.get("deployment_id"))
    cell = Text(str(len(checkpoints)))
    if starred:
        cell.append(f" · ★{starred}", style="yellow")
    if deployed:
        cell.append(f" · {deployed} deployed", style="green")
    return cell


def _ago(value: Any, now: datetime) -> str:
    if not isinstance(value, str):
        return ""
    seconds = (now - datetime.fromisoformat(value.replace("Z", "+00:00"))).total_seconds()
    for unit, size in (("d", 86400), ("h", 3600), ("m", 60)):
        if seconds >= size:
            return f"{int(seconds // size)}{unit} ago"
    return "just now"


def _now() -> datetime:
    return datetime.now(UTC)


def list_lines(runs: list[dict], *, now: datetime, color: bool | None = None,
               width: int | None = None) -> list[str]:
    columns = [
        tables.Column("RUN", style="bold", shrink=True),
        tables.Column("BASE", drop=1),
        tables.Column("STATUS"),
        tables.Column("STEPS", drop=2, justify="right"),
        tables.Column("CHECKPOINTS", drop=3),
        tables.Column("COST", drop=4, justify="right"),
        tables.Column("STARTED", drop=5, justify="right", style=tables.DIM),
        # Names repeat; the id is what `show` and `deploy` take.
        tables.Column("ID", style=tables.DIM),
    ]
    rows = [[
        run.get("name"), base_name(run.get("base")).removesuffix(" base"), _list_status(run),
        _list_steps(run), _list_checkpoints(run),
        usd((run.get("cost") or {}).get("charged_usd", 0)),
        _ago(run.get("created_at"), now), run.get("id"),
    ] for run in runs]
    footer = [tables.hint(
        "Details: ", tables.command(f"{COMMAND} show <id>"),
        "   ·   deploy a checkpoint: ", tables.command(f"{COMMAND} deploy <id> --step N"),
    )]
    return tables.render("Training runs", f"{len(runs)}, newest first", columns, rows,
                         footer=footer, color=color, width=width)


def run_note(
    *,
    run_id: str,
    notes: str | None = None,
    clear: bool = False,
    name: str | None = None,
    json_output: bool = False,
    client_factory: Callable[..., Any] = ControlPlaneClient,
    print_fn: Callable[[str], None] = print,
) -> dict:
    """Set or clear notes (and optionally rename) a training run."""
    kwargs: dict[str, Any] = {}
    if name is not None:
        kwargs["name"] = name
    if clear:
        kwargs["notes"] = None
    elif notes is not None:
        kwargs["notes"] = notes
    run = call(client_factory, "update_training", run_id, **kwargs)
    if json_output:
        print_fn(json.dumps(run, indent=2, sort_keys=True))
        return run
    parts = [f"Updated {run['id']} ({run.get('name')})"]
    if "notes" in kwargs:
        parts.append(f"notes: {run['notes']}" if run.get("notes") else "notes cleared")
    print_fn(" · ".join(parts))
    return run


def run_star(
    *,
    run_id: str,
    step: int,
    starred: bool | None = None,
    label: str | None = None,
    clear_label: bool = False,
    json_output: bool = False,
    client_factory: Callable[..., Any] = ControlPlaneClient,
    print_fn: Callable[[str], None] = print,
) -> dict:
    """Star/unstar and/or label a saved checkpoint on a training run."""
    kwargs: dict[str, Any] = {}
    if starred is not None:
        kwargs["starred"] = starred
    if clear_label:
        kwargs["label"] = None
    elif label is not None:
        kwargs["label"] = label
    run = call(client_factory, "update_training_checkpoint", run_id, step, **kwargs)
    if json_output:
        print_fn(json.dumps(run, indent=2, sort_keys=True))
        return run
    ckpt = next(
        (c for c in run.get("checkpoints") or [] if c.get("step") == step), {}
    )
    star_str = "★ starred" if ckpt.get("starred") else "unstarred"
    label_str = f' · "{ckpt["label"]}"' if ckpt.get("label") else ""
    print_fn(f"{run['id']} step {step:,}: {star_str}{label_str}")
    return run


def run_cancel(
    *,
    run_id: str,
    yes: bool = False,
    client_factory: Callable[..., Any] = ControlPlaneClient,
    print_fn: Callable[[str], None] = print,
    confirm_fn: Callable[..., bool] = ask,
    interactive: bool | None = None,
) -> dict:
    """Stop a run (``cancel`` is its older name). One still training saves at its current
    step; when the run can resume, that is said and how."""
    interactive = sys.stdin.isatty() if interactive is None else interactive
    run = call(client_factory, "get_training", run_id)
    if run.get("status") not in ACTIVE:
        print_fn(f"{run_id} is already {run.get('status')}; nothing to stop.")
        return run
    held = (run.get("cost") or {}).get("held_usd", 0)
    resumable = bool(run.get("resumable"))
    if run.get("status") == "training":
        step = int((run.get("progress") or {}).get("step") or 0)
        pay = charged_usd(run, step)
        question = (
            f"Stop {run_id}? "
            + ("It saves at its current step and releases the GPUs. " if resumable else "")
            + f"You pay {usd(pay)} for the {step:,} completed steps (and the steps until it "
            "stops); credits it didn't use come back."
            + (" Resume within 30 days." if resumable else "")
        )
    else:
        question = f"Stop {run_id}? It hasn't started training: you pay nothing."
    print_fn(question.split("? ", 1)[1])
    if not yes:
        if not interactive:
            raise _confirm_required("Stopping a training run")
        if not confirm_fn(f"Stop {run_id}?", default=False):
            print_fn("Not stopped.")
            return run
    # /cancel is /stop's older name: every control plane answers it.
    run = call(client_factory, "cancel_training", run_id)
    cost = run.get("cost") or {}
    if run.get("status") in ("canceled", "stopped"):
        print_fn(
            f"{run.get('status').capitalize()} {run_id} · charged "
            f"{usd(cost.get('charged_usd', 0))} · refunded {usd(cost.get('refunded_usd', held))}"
        )
    else:
        print_fn(
            f"Stopping {run_id} after its current step; saved checkpoints stay deployable."
            + (f" Resume it later: {COMMAND} resume {run_id}." if resumable else "")
            + f" See it: {COMMAND} show {run_id}"
        )
    return run


def run_checkpoint(
    *,
    run_id: str,
    deploy: bool = False,
    into: str | None = None,
    region: str | None = None,
    region_fallback: bool | None = None,
    note: str | None = None,
    client_factory: Callable[..., Any] = ControlPlaneClient,
    print_fn: Callable[[str], None] = print,
) -> dict:
    """Save a deployable checkpoint now: the run saves one at its next update and trains on.
    With ``deploy=True``, also promotes that checkpoint into ONE deployment once saved."""
    if not deploy and into is None and region is None and region_fallback is None and note is None:
        run = call(client_factory, "save_checkpoint_now", run_id)
    else:
        resolved_region = parse_region(region) if region is not None else None
        run = call(
            client_factory,
            "save_checkpoint_now",
            run_id,
            deploy=deploy,
            into=into,
            region=None if into is not None else resolved_region,
            region_fallback=region_fallback,
            note=note,
        )
    if deploy:
        auto = (run.get("progress") or {}).get("auto_deploy") or {}
        target = auto.get("deployment_slug") or auto.get("deployment_id") or into
        where = f" and promoting into {target}" if target else " and deploying once saved"
        print_fn(
            f"Saving a checkpoint of {run_id} at its next step{where}; training continues. "
            f"Stop anytime to pay only for completed steps: {COMMAND} show {run_id}"
        )
    else:
        print_fn(
            f"Saving a checkpoint of {run_id} at its next step; training continues. It's listed "
            f"once written: {COMMAND} show {run_id}"
        )
    return run


def run_auto_deploy(
    *,
    run_id: str,
    enabled: bool = True,
    mode: str = "first",
    into: str | None = None,
    region: str | None = None,
    region_fallback: bool | None = None,
    note: str | None = None,
    client_factory: Callable[..., Any] = ControlPlaneClient,
    print_fn: Callable[[str], None] = print,
) -> dict:
    """Enable or disable mid-run auto-deploy into a single versioned deployment."""
    resolved_region = parse_region(region) if region is not None else None
    run = call(
        client_factory,
        "set_auto_deploy",
        run_id,
        enabled=enabled,
        mode=mode,
        into=into,
        region=None if into is not None else resolved_region,
        region_fallback=region_fallback,
        note=note,
    )
    auto = (run.get("progress") or {}).get("auto_deploy") or {}
    if enabled:
        target = auto.get("deployment_slug") or auto.get("deployment_id") or into
        which = "every new checkpoint" if mode == "latest" else "the first usable checkpoint"
        where = f" into {target}" if target else " into one versioned deployment"
        print_fn(f"Auto-deploy enabled on {run_id}: {which} will deploy{where}.")
    else:
        print_fn(f"Auto-deploy turned off for {run_id}.")
    return run


def run_guardrails(
    *,
    run_id: str,
    auto_pause: bool | None = None,
    dismiss: bool | None = None,
    client_factory: Callable[..., Any] = ControlPlaneClient,
    print_fn: Callable[[str], None] = print,
) -> dict:
    """Configure silent-failure auto-pause or dismiss an active health warning."""
    run = call(
        client_factory,
        "update_guardrails",
        run_id,
        auto_pause=auto_pause,
        dismiss=dismiss,
    )
    if auto_pause is True:
        print_fn(f"Auto-pause on silent-failure guardrail enabled for {run_id}.")
    elif auto_pause is False:
        print_fn(f"Auto-pause on silent-failure guardrail disabled for {run_id}.")
    if dismiss:
        print_fn(f"Dismissed active guardrail warning for {run_id}.")
    return run


def run_extend(
    *,
    run_id: str,
    additional_steps: int | None = None,
    max_usd: Any = None,
    base_step: int | None = None,
    learning_rate: float | None = None,
    normalization: str | None = None,
    training_mode: str | None = None,
    compute_tier: str | None = None,
    name: str | None = None,
    auto_deploy: bool = False,
    auto_pause_on_guardrail: bool = False,
    yes: bool = False,
    wait: bool = True,
    quote_only: bool = False,
    json_output: bool = False,
    client_factory: Callable[..., Any] = ControlPlaneClient,
    print_fn: Callable[[str], None] = print,
    confirm_fn: Callable[..., bool] = ask,
    interactive: bool | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> dict:
    """Extend a finished/stopped run from its latest checkpoint with an exact locked quote."""
    import uuid

    out = _stderr if json_output and print_fn is print else print_fn
    interactive = sys.stdin.isatty() if interactive is None else interactive
    est_payload: dict[str, Any] = {}
    if additional_steps is not None:
        est_payload["additional_steps"] = additional_steps
    if max_usd is not None:
        est_payload["max_usd"] = str(max_usd)
    if base_step is not None:
        est_payload["base_step"] = base_step
    if learning_rate is not None:
        est_payload["learning_rate"] = learning_rate
    if normalization is not None:
        est_payload["normalization"] = normalization
    if training_mode is not None:
        est_payload["training_mode"] = training_mode
    if compute_tier is not None:
        est_payload["compute_tier"] = compute_tier

    estimate = call(client_factory, "extend_estimate_training", run_id, est_payload)
    if not (quote_only and estimate.get("quote")):
        check_estimate(estimate, f"extending {run_id}")
    ext = estimate.get("extend") or {}
    quote = estimate.get("quote") or {}
    warm_notes = []
    if ext.get("warm_cache") is True:
        warm_notes.append("prepared cache warm")
    elif ext.get("warm_cache") is None:
        warm_notes.append("reuses cached prep if still warm")
    if ext.get("warm_optimizer_state"):
        warm_notes.append("optimizer state warm (or use `dreamscale train resume`)")
    warm_suffix = f" ({', '.join(warm_notes)})" if warm_notes else ""
    out(
        f"Extend {ext.get('parent_name') or run_id} from step "
        f"{int(ext.get('parent_step') or 0):,} by +{int(quote.get('steps') or 0):,} steps"
        f" → {int(ext.get('projected_total_steps') or 0):,} total{warm_suffix}"
    )
    bal = (
        f" (balance {usd(estimate['balance_usd'])})"
        if estimate.get("balance_usd") is not None
        else ""
    )
    tags = "".join([
        " · Fast (LoRA)" if quote.get("training_mode") == "fast" else "",
        " · Standard tier" if quote.get("compute_tier") == "standard" else "",
    ])
    out(f"  Quote: {usd(quote.get('usd'))} · ~{duration(quote.get('eta_seconds'))}{tags}{bal}")
    if quote_only:
        out("Quote only: nothing started.")
        if json_output:
            print_fn(json.dumps(estimate, indent=2, sort_keys=True))
        return estimate
    if not yes:
        if not interactive:
            raise _confirm_required("Extending a training run")
        if not confirm_fn("Start extension run?", default=True):
            out("Nothing started.")
            return {}
    create_payload = {
        **est_payload,
        "accept_usd": str(quote.get("usd")),
        **({"name": name} if name is not None else {}),
        **({"auto_deploy": True} if auto_deploy else {}),
        **({"auto_pause_on_guardrail": True} if auto_pause_on_guardrail else {}),
    }
    child = call(
        client_factory,
        "extend_training",
        run_id,
        create_payload,
        idempotency_key=f"cli-extend-{uuid.uuid4()}",
    )
    out(
        f"Started extension {child['id']} from {run_id} · "
        f"+{int((child.get('quote') or {}).get('steps') or 0):,} steps · "
        f"~{usd((child.get('quote') or {}).get('usd'))}, charged as it trains"
    )
    if link := run_page(child["id"]):
        out(f"  Dashboard: {link}")
    if wait and child.get("status") in ACTIVE:
        child = follow_run(
            child, client_factory=client_factory, print_fn=out, sleep=sleep, show_url=False
        )
    elif not wait:
        out(f"Follow it: {COMMAND} show {child['id']}")
    if json_output:
        print_fn(json.dumps(child, indent=2, sort_keys=True))
    return child


def run_resume(
    *,
    run_id: str,
    yes: bool = False,
    wait: bool = True,
    json_output: bool = False,
    client_factory: Callable[..., Any] = ControlPlaneClient,
    print_fn: Callable[[str], None] = print,
    confirm_fn: Callable[..., bool] = ask,
    interactive: bool | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> dict:
    """Resume a stopped run for its remaining steps at its own rate (one confirm)."""
    import uuid

    out = _stderr if json_output and print_fn is print else print_fn
    interactive = sys.stdin.isatty() if interactive is None else interactive
    run = call(client_factory, "get_training", run_id)
    resume = run.get("resume") or {}
    if run.get("status") != "stopped" or not resume.get("can_resume"):
        raise errors.DreamscaleError(
            errors.ErrorInfo(
                code="training_not_resumable",
                problem=f"{run_id} can't resume",
                cause=status_text(run) if run.get("status") == "stopped"
                else f"it is {run.get('status')}, not stopped",
                fix=f"start a new run from its latest checkpoint: {COMMAND} --dataset <dataset> "
                f"--base {run_id}",
            )
        )
    left = int(resume.get("steps_left") or 0)
    eta = resume.get("eta_seconds")
    out(
        f"Resume {run_id} from step {int(resume.get('steps_done') or 0):,}: {left:,} steps · "
        + (f"~{duration(eta)} · " if eta else "") + f"~{usd(resume.get('usd', 0))}, charged as "
        "it trains"
    )
    if not yes:
        if not interactive:
            raise _confirm_required("Resuming a training run")
        if not confirm_fn(f"Resume {run_id}?", default=True):
            out("Not resumed.")
            return run
    run = call(client_factory, "resume_training", run_id, accept_usd=str(resume.get("usd")),
               idempotency_key=f"cli-resume-{uuid.uuid4()}")
    if link := run_page(run_id):
        out(f"  Dashboard: {link}")
    if json_output:
        print(json.dumps(run, indent=2, sort_keys=True))
    if wait and run.get("status") in ACTIVE:
        run = follow_run(
            run, client_factory=client_factory, print_fn=out, sleep=sleep, show_url=False
        )
    elif not wait:
        out(f"Resuming {run_id}. Follow it: {COMMAND} show {run_id}")
    return run


def run_rm(
    *,
    run_id: str,
    yes: bool = False,
    client_factory: Callable[..., Any] = ControlPlaneClient,
    print_fn: Callable[[str], None] = print,
    confirm_fn: Callable[..., bool] = ask,
    interactive: bool | None = None,
) -> dict:
    """Delete a run for good, after one question; one still going is canceled first."""
    interactive = sys.stdin.isatty() if interactive is None else interactive
    run = call(client_factory, "get_training", run_id)
    if run.get("status") == "training":
        step = int((run.get("progress") or {}).get("step") or 0)
        pay = charged_usd(run, step)
        consequence = (
            f"It stops now: you pay {usd(pay)} for the {step:,} steps it completed; credits "
            "it didn't use come back."
        )
    elif run.get("status") in ACTIVE:
        consequence = "It's canceled first; it hasn't started training, so you pay nothing."
    else:
        consequence = "This can't be undone."
    if run.get("checkpoints"):
        consequence += " Its checkpoints go with it"
        deployed = any(c.get("deployment_id") for c in run["checkpoints"])
        consequence += "; deployments made from them keep running." if deployed else "."
    print_fn(consequence)
    if not yes:
        if not interactive:
            raise _confirm_required("Deleting a training run")
        if not confirm_fn(f"Delete {run_id} permanently?", default=False):
            print_fn("Not deleted.")
            return run
    result = call(client_factory, "delete_training", run_id)
    print_fn(f"Deleted training run {run_id} permanently.")
    return result


def run_deploy(
    *,
    run_id: str,
    step: int | None = None,
    region: str | None = None,
    region_fallback: bool | None = None,
    executed: int | None = None,
    into: str | None = None,
    note: str | None = None,
    wait: bool = True,
    client_factory: Callable[..., Any] = ControlPlaneClient,
    print_fn: Callable[[str], None] = print,
    sleep: Callable[[float], None] = time.sleep,
) -> dict:
    """Deploy a checkpoint (default the latest) and follow its GPU check like
    `deployments create`, or promote it into an existing deployment with ``into``.
    ``region_fallback``: whether its server may start in the next-closest region when its own is
    full (None: the server's default, on). ``executed``: the rows the robot executes per chunk
    (None: the run's own)."""
    if into is not None:
        result = call(
            client_factory,
            "deploy_training",
            run_id,
            step=step,
            into=into,
            note=note,
            **({"executed_actions": executed} if executed is not None else {}),
        )
        rev = result.get("revision") or {}
        deployment = result.get("deployment") or result
        num = rev.get("revision_number") or rev.get("number")
        which = f"{run_id} step {step:,}" if step else f"{run_id}'s latest checkpoint"
        if result.get("instant") or (
            rev.get("status") in ("ready", "active") and rev.get("is_active")
        ):
            print_fn(
                f"✓ Promoted {which} into {deployment.get('full_slug') or deployment.get('id')} "
                f"as v{num} (live now)."
            )
            return deployment
        print_fn(
            f"Building v{num} of "
            f"{deployment.get('full_slug') or deployment.get('id')} from {which} in the "
            "background (current revision stays live until ready)."
        )
        if wait and num is not None:
            from dreamscale.checkpoints_cmd import POLL_S

            failures = 0
            while rev.get("status") == "building":
                sleep(POLL_S)
                try:
                    listed = call(
                        client_factory,
                        "list_deployment_revisions",
                        deployment.get("id") or into,
                    )
                except (httpx.TransportError, errors.ServerError):
                    failures += 1
                    if failures >= _POLL_FAILURES:
                        raise
                    continue
                failures = 0
                matched = next(
                    (r for r in listed.get("revisions") or []
                     if (r.get("revision_number") or r.get("number")) == num),
                    None,
                )
                if matched is None:
                    break
                rev = matched
            if rev.get("status") in ("ready", "active"):
                print_fn(
                    f"✓ Promoted {deployment.get('full_slug') or into} to v{num}."
                )
            elif rev.get("status") == "failed":
                err = rev.get("error") or {}
                raise errors.DreamscaleError(
                    errors.ErrorInfo(
                        code=str(err.get("code") or "revision_failed"),
                        problem=str(err.get("message") or f"Revision v{num} failed"),
                        cause="the revision build failed; your previous revision remains live",
                        fix=str(
                            err.get("fix") or "Inspect the checkpoint and try promoting again."
                        ),
                    )
                )
        elif rev.get("status") == "failed":
            err = rev.get("error") or {}
            raise errors.DreamscaleError(
                errors.ErrorInfo(
                    code=str(err.get("code") or "revision_failed"),
                    problem=str(err.get("message") or f"Revision v{num} failed"),
                    cause="the revision build failed; your previous revision remains live",
                    fix=str(err.get("fix") or "Inspect the checkpoint and try promoting again."),
                )
            )
        return deployment
    region = parse_region(region)
    if region == AUTO_REGION:
        # The nearest region the run's base serves (None: the server's default).
        base = call(client_factory, "get_training", run_id).get("base")
        region = (_check_region(client_factory, base, base, region, print_fn=print_fn)
                  if isinstance(base, str) else None)
    result = call(
        client_factory, "deploy_training", run_id, step=step, region=region,
        **({"region_fallback": region_fallback} if region_fallback is not None else {}),
        **({"executed_actions": executed} if executed is not None else {}),
    )
    deployment = result.get("deployment") or result
    which = f"{run_id} step {step:,}" if step else f"{run_id}'s latest checkpoint"
    print_fn(
        f"Building {deployment['id']} (deployment) from {which} for "
        f"{robot_line(deployment)} in {region_of(deployment)} (one-time build and GPU check)."
    )
    deployment = follow_build(
        deployment, wait=wait, client_factory=client_factory, print_fn=print_fn, sleep=sleep
    )
    if deployment.get("status") == "failed":
        return deployment
    for line in _state_lines(client_factory, run_id):
        print_fn(line)
    prefix = "Run it" if deployment.get("status") == "ready" else "Once it's ready, run it"
    print_fn(f"{prefix}: {run_line(deployment)}")
    return deployment


def _state_lines(client_factory: Callable[..., Any], run_id: str) -> list[str]:
    """What the robot must send, when the run trained on some of its state's values."""
    try:
        run = call(client_factory, "get_training", run_id)
    except errors.DreamscaleError:
        return []
    names = (run.get("contract") or {}).get("state_names") or []
    state = (((run.get("dataset") or {}).get("summary") or {}).get("mapping") or {}).get("state")
    if not names or not any("[" in str(entry) for entry in state or []):
        return []
    return [f"The robot sends its state as these {len(names)} values, in order: {', '.join(names)}"]


DOWNLOAD_POLL_S = 10
DOWNLOAD_WAIT_S = 3600


def run_download(
    *,
    run_id: str,
    step: int | None = None,
    output: str | None = None,
    link: bool = False,
    client_factory: Callable[..., Any] = ControlPlaneClient,
    print_fn: Callable[[str], None] = print,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
    fetch: Callable[..., None] | None = None,
) -> dict:
    """Download a checkpoint (default the latest) and its dreamscale.json in one tar.
    The first ask packs it (a few minutes); ``link`` prints the signed link
    (valid an hour) instead of downloading."""
    started = clock()
    said = False
    while True:
        answer = call(client_factory, "download_training", run_id, step=step)
        status = answer.get("status")
        if status == "ready":
            break
        if status == "failed":
            error = answer.get("error") or {}
            raise errors.DreamscaleError(
                errors.ErrorInfo(
                    code=error.get("code") or "download_failed",
                    problem=error.get("message") or "packing the checkpoint failed",
                    cause=f"{run_id} step {answer.get('step')}",
                    fix=error.get("fix")
                    or f"run the same command again: {COMMAND} download {run_id}",
                )
            )
        if not said:
            print_fn(f"Packing {run_id} step {answer.get('step'):,} for download (a few minutes)…")
            said = True
        if clock() - started > DOWNLOAD_WAIT_S:
            raise errors.DreamscaleError(
                errors.ErrorInfo(
                    code="download_timeout",
                    problem="the checkpoint is still being packed",
                    cause=f"{run_id} step {answer.get('step')}",
                    fix=f"run the same command again later: {COMMAND} download {run_id}",
                )
            )
        sleep(DOWNLOAD_POLL_S)
    if link:
        print_fn(answer["url"])
        return answer
    from dreamscale.uploads import bare_name

    # The server's file name names a file in the folder chosen (or this one), never elsewhere.
    path = Path(output).expanduser() if output else Path(bare_name(answer.get("filename")))
    if path.is_dir():
        path = path / bare_name(answer.get("filename"))
    (fetch or _fetch_file)(answer["url"], path, int(answer.get("size_bytes") or 0), print_fn)
    print_fn(
        f"✓ Downloaded {path} ({size_text(path.stat().st_size)})"
    )
    return {**answer, "path": str(path)}


def _fetch_file(url: str, path: Path, size: int, print_fn: Callable[[str], None]) -> None:
    """Stream ``url`` to ``path`` with a progress bar (written beside it, then renamed). An
    interrupted download keeps its ``.part`` (and the object's ETag beside it), and the next one
    continues from it only if the object is still the same (``If-Range``)."""
    import httpx

    printer, live = live_printer(print_fn)
    update = _progress(printer, live, "Downloading")
    partial = path.with_name(path.name + ".part")
    etag_file = path.with_name(path.name + ".part.etag")
    etag = etag_file.read_text().strip() if etag_file.exists() else ""
    done = partial.stat().st_size if partial.exists() and etag else 0
    headers = {"Range": f"bytes={done}-", "If-Range": etag} if done else {}
    try:
        with httpx.stream(
            "GET", url, headers=headers, timeout=60.0, follow_redirects=True
        ) as response:
            if not (response.status_code == 416 and size and done == size):  # else: whole
                response.raise_for_status()
                if response.status_code != 206:
                    done = 0  # a different object, or the server sent it all again
                    if response.headers.get("etag"):
                        etag_file.write_text(response.headers["etag"])
                total = done + int(response.headers.get("content-length") or 0) or size
                with partial.open("ab" if done else "wb") as out:
                    for chunk in response.iter_bytes(8 << 20):
                        out.write(chunk)
                        done += len(chunk)
                        update(done, total)
        if size and done != size:
            partial.unlink(missing_ok=True)
            raise httpx.HTTPError(f"received {done:,} of {size:,} bytes")
        partial.replace(path)
        etag_file.unlink(missing_ok=True)
    except httpx.HTTPError as error:
        if isinstance(error, httpx.HTTPStatusError) and error.response.status_code == 416:
            partial.unlink(missing_ok=True)  # not a prefix of this file: start again
            done = 0
        raise errors.DreamscaleError(
            errors.ErrorInfo(
                code="download_failed",
                problem="the download stopped",
                cause=f"{type(error).__name__}: {error}",
                fix=f"run the same command again; it continues from {size_text(done)}",
            )
        ) from None
    finally:
        close_printer(printer, print_fn)

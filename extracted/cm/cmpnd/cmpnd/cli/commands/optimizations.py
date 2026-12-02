"""Optimizations commands."""

from __future__ import annotations

import sys
from argparse import ArgumentParser, _SubParsersAction
from typing import Any

from .. import api_client, costs, deprecation, label_args, pagination, views
from . import programs, top


def _add_list_args(p: ArgumentParser) -> None:
    p.add_argument(
        "--status",
        help="Filter by status (queued, running, interrupted, paused, completed, failed, cancelled). "
        "running, interrupted and paused runs are open. "
        "queued lists every run waiting for a slot, in the order they will start, without paging",
    )
    p.add_argument("--program", dest="program_name", type=programs.program_slot, help="Filter by program name")
    p.add_argument("--optimizer-type", help="Filter by optimizer type")
    p.add_argument("--min-score", type=float, help="Minimum best score")
    pagination.add_args(p, with_page_aliases=True, default_limit=50)
    views.add_text_flag(p)


def _add_comparability_args(p: ArgumentParser) -> None:
    """Declare the (component, valset, metric) key both compare routes are keyed on.

    Not `required=True`, even though the first two are: argparse checks a
    parser's required options after a subparser has swallowed the rest of the
    line, so requiring them on `compare` would make `compare failed-examples`
    unreachable. :func:`_comparability_params` enforces them instead, which also
    lets one message serve both commands.
    """
    p.add_argument(
        "--component-signature-hash",
        dest="component_signature_hash",
        help="Component signature hash identifying what was optimized",
    )
    p.add_argument(
        "--valset-identity-hash",
        dest="valset_identity_hash",
        help="Identity hash of the validation set the runs were scored on",
    )
    p.add_argument(
        "--metric-hash",
        dest="metric_hash",
        help="Metric hash; omit for the runs recorded without a metric",
    )


def _comparability_params(args: Any) -> dict[str, Any]:
    component = getattr(args, "component_signature_hash", None)
    valset = getattr(args, "valset_identity_hash", None)
    if not component or not valset:
        raise api_client.CliError(
            "--component-signature-hash and --valset-identity-hash are both required. "
            "`optimizations failing-examples --program NAME` reports the triple for "
            "every comparable family of a program."
        )
    params: dict[str, Any] = {
        "component_signature_hash": component,
        "valset_identity_hash": valset,
    }
    # An absent metric_hash and an empty one mean the same thing to the server —
    # the group of runs recorded without a metric — so omitting it is exact,
    # not a guess.
    if getattr(args, "metric_hash", None):
        params["metric_hash"] = args.metric_hash
    return params


def register(subparsers: _SubParsersAction[ArgumentParser]) -> None:
    parser = subparsers.add_parser("optimizations", help="Browse optimization runs")
    sub = parser.add_subparsers(dest="action")

    lst = sub.add_parser("list", help="List optimization runs, newest first")
    _add_list_args(lst)
    lst.set_defaults(func=handle_list)

    deprecation.alias(sub, "search", "list", func=handle_list, configure=_add_list_args)

    show = sub.add_parser("show", help="Show optimization run detail")
    show.add_argument("id", help="Optimization run ID (UUID)")
    views.add_text_flag(show)
    show.set_defaults(func=handle_show)

    cancel = sub.add_parser(
        "cancel",
        help="Cancel an open optimization run. A hosted run stops searching within seconds",
    )
    cancel.add_argument("id", help="Optimization run ID (op_...)")
    cancel.set_defaults(func=handle_cancel)

    pause = sub.add_parser(
        "pause",
        help="Pause a hosted optimization run. It stops at its next checkpoint, keeps its search and spends "
        "nothing until resumed",
    )
    pause.add_argument("id", help="Optimization run ID (op_...)")
    pause.set_defaults(func=handle_pause)

    resume = sub.add_parser(
        "resume",
        help="Resume a paused optimization run from its last checkpoint. It waits for a slot like a new run",
    )
    resume.add_argument("id", help="Optimization run ID (op_...)")
    resume.set_defaults(func=handle_resume)

    cont = sub.add_parser(
        "continue",
        help="Run a new optimization from one candidate of a completed run. It reuses that run's data, models "
        "and credentials, and takes a new budget. --model runs the candidate on another student model, and "
        "--reflection-model proposes its instructions with another model",
    )
    cont.add_argument("id", help="Completed optimization run ID (op_...)")
    cont.add_argument(
        "--candidate",
        metavar="CANDIDATE_ID",
        help="The ca_ id of the candidate to start from, as `cmpnd optimizations candidates ID` lists them "
        "(default: the run's best)",
    )
    cont.add_argument(
        "--model",
        default=None,
        help="The student model the new run spends, as a deploy records it, for example openai/gpt-4o-mini "
        "(default: the completed run's). Only the program's own model changes",
    )
    cont.add_argument(
        "--provider",
        metavar="NAME",
        default=None,
        help="The provider the student model spends (default: the completed run's). "
        "`cmpnd providers list` shows the names",
    )
    deprecation.renamed_flag(cont, "--credential", "--provider", dest="credential", metavar="NAME")
    cont.add_argument(
        "--reflection-model",
        dest="reflection_model",
        default=None,
        help="The model that proposes the new run's instructions, for example openai/gpt-5 (default: the "
        "completed run's). The new run keeps the completed run's reflection sampling",
    )
    cont.add_argument(
        "--reflection-provider",
        dest="reflection_provider",
        metavar="NAME",
        default=None,
        help="The provider the reflection model spends (default: the one the completed run's reflection model "
        "spent). `cmpnd providers list` shows the names",
    )
    # The budget flags are `cmpnd optimize`'s, and the SDK refuses a run with none or two,
    # so both commands answer a missing budget the same way.
    cont.add_argument(
        "--max-metric-calls",
        dest="max_metric_calls",
        type=int,
        default=None,
        help=top.MAX_METRIC_CALLS_HELP,
    )
    cont.add_argument(
        "--auto",
        choices=["light", "medium", "heavy"],
        default=None,
        help="Budget as a t-shirt size, sized from the program and valset (alternative to --max-metric-calls)",
    )
    label_args.add_run_flag(cont, help=top.OPTIMIZATION_LABEL_HELP + " (default: the completed run's labels)")
    cont.add_argument(
        "--async",
        dest="asynchronous",
        action="store_true",
        help="Return the queued run at once instead of waiting for it to finish",
    )
    cont.add_argument("--json", action="store_true", help="Emit the result summary as JSON")
    cont.set_defaults(func=handle_continue)

    delete = sub.add_parser("delete", help="Delete an optimization run and everything recorded under it")
    delete.add_argument("id", help="Optimization run ID (op_...)")
    delete.set_defaults(func=handle_delete)

    compare = sub.add_parser(
        "compare",
        help="Compare the runs sharing one component, valset and metric",
    )
    _add_comparability_args(compare)
    compare.set_defaults(func=handle_compare)

    # Nested rather than a flat `optimizations failed-examples`, which would sit
    # one letter from `optimizations failing-examples` — a different question
    # (a program's datapoints failing across every one of its optimizations).
    # Under `compare` the name reads as what it is: what the compared runs got
    # wrong. The server mounts this handler flat as well; we name only the
    # nested path.
    csub = compare.add_subparsers(dest="compare_action")
    failed = csub.add_parser(
        "failed-examples",
        help="Examples the compared runs got wrong",
    )
    _add_comparability_args(failed)
    failed.add_argument(
        "--min-failures",
        dest="min_failures",
        type=int,
        default=2,
        help="Min distinct models that must fail an example (default 2)",
    )
    failed.set_defaults(func=handle_compare_failed_examples)

    iters = sub.add_parser("iterations", help="List iterations for an optimization run")
    iters.add_argument("id", help="Optimization run ID (op_...)")
    iters.add_argument(
        "--full",
        action="store_true",
        help="Include each iteration's texts: the parent's instructions and the ones it proposed, "
        "rejected proposals included. An open run's iteration has them from its proposal on. Off "
        "by default: the text dwarfs the metrics",
    )
    views.add_text_flag(iters)
    iters.set_defaults(func=handle_iterations)

    cands = sub.add_parser(
        "candidates",
        help="List a run's candidates: each one's ca_ id, score and parent, to pick one to continue from",
    )
    cands.add_argument("id", help="Optimization run ID (op_...)")
    cands.add_argument(
        "--full",
        action="store_true",
        help="Include each candidate's proposed program text — the instructions the "
        "optimization actually wrote. Off by default: the text dwarfs the metrics, "
        "and listing candidates is usually how you find the one worth reading",
    )
    views.add_text_flag(cands)
    cands.set_defaults(func=handle_candidates)

    compiled = sub.add_parser(
        "compiled-program",
        help="Show a run's compiled program — the optimized instructions and demos",
    )
    compiled.add_argument("id", help="Optimization run ID (op_...)")
    compiled.set_defaults(func=handle_compiled_program)

    failing = sub.add_parser(
        "failing-examples",
        help="Datapoints that fail across a program's optimizations",
    )
    failing.add_argument("--program", dest="program", required=True, type=programs.program_slot, help="Program name")
    failing.add_argument(
        "--min-failures",
        dest="min_failures",
        type=int,
        default=2,
        help="Min distinct models that must fail an example (default 2)",
    )
    failing.add_argument(
        "--all",
        dest="all_models",
        action="store_true",
        help="Require failure under EVERY model in each family (overrides --min-failures)",
    )
    failing.set_defaults(func=handle_failing_examples)

    analysis = sub.add_parser(
        "dataset-analysis",
        help="Per-run always-fail / inconsistent example classification",
    )
    analysis.add_argument("id", help="Optimization run ID (op_...)")
    analysis.set_defaults(func=handle_dataset_analysis)


def handle_list(client: api_client.ApiClient, args: Any) -> Any:
    if getattr(args, "status", None) == "queued":
        payload = _list_queued(client, args)
        if getattr(args, "text", False):
            _render_queued(payload)
            return None
        return payload
    # This route paginates by page/per_page; the shared helper maps the
    # user-facing --limit/--offset onto that pair.
    body: dict[str, Any] = pagination.wire(args, "per_page")
    for attr, key in [
        ("status", "status"),
        ("program_name", "program_name"),
        ("optimizer_type", "optimizer_type"),
        ("min_score", "min_score"),
    ]:
        val = getattr(args, attr, None)
        if val is not None:
            body[key] = val
    payload = client.post("/api/v1/optimizations/search", json=body)
    if getattr(args, "text", False):
        _render_runs(payload)
        return None
    return payload


# The statuses of a run that has not settled. Serve's open set: `interrupted` is open and
# not progressing, and any delivered progress returns it to `running`. A `pausing` run
# still runs until its next checkpoint. A `paused` run holds its search and waits for its
# user to resume or cancel it.
_OPEN_STATUSES = ("running", "interrupted", "pausing", "paused")

# What a cell shows for a value serve does not hold. Never a zero: a zero is a value.
_UNRECORDED = "-"


def _rows(payload: Any, key: str) -> list[dict[str, Any]]:
    items = payload.get(key) if isinstance(payload, dict) else None
    return [item for item in items or [] if isinstance(item, dict)]


def _table(header: tuple[str, ...], rows: list[tuple[str, ...]]) -> None:
    """Print rows under a header, each column as wide as its widest cell."""
    widths = [max(len(row[i]) for row in [header, *rows]) for i in range(len(header))]
    for row in [header, *rows]:
        print("  ".join(cell.ljust(widths[i]) for i, cell in enumerate(row)).rstrip())


def _score(value: Any) -> str:
    return f"{value:.3f}" if isinstance(value, (int, float)) and not isinstance(value, bool) else _UNRECORDED


def _int(value: Any) -> str:
    return str(value) if isinstance(value, int) and not isinstance(value, bool) else _UNRECORDED


def _metric_calls(run: dict[str, Any]) -> str:
    """Metric calls spent of the budget. An open run reads its live counter, which serve
    keeps the total in step with; a settled run reads its total."""
    used = run.get("total_metric_calls")
    live = run.get("current_metric_calls")
    if isinstance(live, int) and (not isinstance(used, int) or live > used):
        used = live
    budget = run.get("max_metric_calls")
    if not isinstance(used, int):
        return _UNRECORDED
    return f"{used}/{budget}" if isinstance(budget, int) and budget > 0 else str(used)


def _best_score(run: dict[str, Any]) -> str:
    """The run's best score. Serve sends `best_score` as zero until the run records one,
    and flags that with `best_score_recorded: false`. A serve that sends no flag leaves
    an unrecorded score indistinguishable from a measured zero, so the score shows."""
    if run.get("best_score_recorded") is False:
        return _UNRECORDED
    return _score(run.get("best_score"))


def _verdicts(run: dict[str, Any]) -> str:
    """Accepted and rejected proposals, as the run's producer counted them. A run that
    never reported them shows a dash rather than 0/0."""
    accepted, rejected = run.get("candidates_accepted"), run.get("candidates_rejected")
    if accepted is None and rejected is None:
        return _UNRECORDED
    return f"{_int(accepted)}/{_int(rejected)}"


def _past_budget(run: dict[str, Any]) -> bool:
    """Whether the run counts more metric calls than its budget."""
    used, live, budget = run.get("total_metric_calls"), run.get("current_metric_calls"), run.get("max_metric_calls")
    counts = [n for n in (used, live) if isinstance(n, int) and not isinstance(n, bool)]
    return isinstance(budget, int) and budget > 0 and any(n > budget for n in counts)


# The note under a table with a run past its budget. The budget and the count measure the
# same metric calls, and gepa checks the budget only between iterations.
_PAST_BUDGET_NOTE = (
    "A run checks its budget before each iteration and finishes the iteration in flight, "
    "so its metric calls can pass the budget."
)


def _render_runs(payload: Any) -> None:
    runs = _rows(payload, "optimization_runs")
    if not runs:
        print("No optimization runs match.")
        return
    rows = [
        (
            str(run.get("run_id") or ""),
            str(run.get("status") or ""),
            str(run.get("program_name") or _UNRECORDED),
            str(run.get("optimizer_type") or ""),
            _metric_calls(run),
            _verdicts(run),
            _best_score(run),
            str(run.get("start_time") or ""),
        )
        for run in runs
    ]
    _table(("RUN", "STATUS", "PROGRAM", "OPTIMIZER", "METRIC CALLS", "ACCEPTED/REJECTED", "BEST", "STARTED"), rows)
    if any(_past_budget(run) for run in runs):
        print(_PAST_BUDGET_NOTE)
    total = payload.get("total") if isinstance(payload, dict) else None
    if isinstance(total, int) and total > len(runs):
        print(f"{len(runs)} of {total} runs. Page with --limit and --offset.")


def _render_queued(payload: Any) -> None:
    queued = _rows(payload, "optimizations")
    if not queued:
        print("No optimization runs are queued.")
        return
    rows = [
        (
            _int(run.get("position")),
            str(run.get("optimization_id") or ""),
            str(run.get("status") or "queued"),
            str(run.get("optimizer") or ""),
            str(run.get("created_at") or ""),
        )
        for run in queued
    ]
    _table(("POSITION", "RUN", "STATUS", "OPTIMIZER", "QUEUED AT"), rows)


def _list_queued(client: api_client.ApiClient, args: Any) -> Any:
    # A queued run waits for a slot and has no run record until it starts, so the run
    # search cannot find it. Its own route lists the org's waiting runs in line order.
    # The list is short and unfiltered, so the search filters do not apply.
    search_only = [("program_name", "--program"), ("optimizer_type", "--optimizer-type"), ("min_score", "--min-score")]
    for attr, flag in search_only:
        if getattr(args, attr, None) is not None:
            raise api_client.CliError(f"{flag} does not apply to --status queued, which lists every waiting run")
    return client.get("/api/v1/optimizations/queued")


def handle_show(client: api_client.ApiClient, args: Any) -> Any:
    payload = client.get(f"/api/v1/optimizations/{args.id}")
    if getattr(args, "text", False):
        _render_run(payload)
        return None
    return payload


def _render_run(payload: Any) -> None:
    """A run's status, program and cost, then its cost by role, binding and model."""
    run = payload if isinstance(payload, dict) else {}
    print(f"{run.get('run_id') or ''}  {run.get('status') or ''}  {run.get('program_name') or _UNRECORDED}")
    print(f"Cost: {costs.describe(run.get('derived_total_cost'))}")
    rows = costs.breakdown(run.get("cost_attribution"))
    if rows:
        print()
        _table(("ROLE · BINDING · MODEL", "CALLS", "COST"), rows)


def handle_cancel(client: api_client.ApiClient, args: Any) -> Any:
    """Cancel an open run and return its id and status.

    The run's record stays, marked cancelled. Serve stops a hosted run's search
    on its next watcher tick, which also frees the run's place among its org's
    running optimizations. A run that already ended answers 409 with its status.
    """
    return client.post(f"/api/v1/optimizations/{args.id}/cancel")


def handle_pause(client: api_client.ApiClient, args: Any) -> Any:
    """Pause a hosted run and return its id and status.

    Serve stops the run's search at its next checkpoint and keeps the checkpoint, so
    `show` and `list` read `pausing` until then and `paused` after. A paused run spends
    nothing. A run still waiting in serve's queue, or one that ended, answers 409.
    """
    return client.post(f"/api/v1/optimizations/{args.id}/pause")


def handle_resume(client: api_client.ApiClient, args: Any) -> Any:
    """Resume a paused run from its last checkpoint and return its id and status.

    The run returns to serve's queue and starts once its org has room, with the
    configuration it started with. `cmpnd optimizations show` follows it. On a run
    that still reads `pausing`, resume withdraws the pause and the run keeps running.
    """
    return client.post(f"/api/v1/optimizations/{args.id}/resume")


def handle_continue(client: api_client.ApiClient, args: Any) -> Any:
    """Run a new optimization from one candidate of a completed run, as `cmpnd optimize` runs one.

    The new run reuses the completed run's data and configuration and takes a new budget.
    `--model` and `--provider` run the candidate on another student model, and
    `--reflection-model` and `--reflection-provider` propose its instructions with another
    model. The command
    names the candidate it starts from, waits for the run, and prints the best program as
    `cmpnd optimize` does. `--async` returns the queued run instead. `--label` labels
    the new run's traces in place of the completed run's labels.
    """
    from ... import optimization

    labels = label_args.run_labels(getattr(args, "labels", None))
    credential_name = deprecation.renamed_value(args, "provider", "credential", new="--provider", old="--credential")
    if credential_name is not None:
        credential_name = top._ProviderLookup(client)(f"--provider {credential_name}", credential_name).name
    reflection_credential_name = getattr(args, "reflection_provider", None)
    if reflection_credential_name is not None:
        reflection_credential_name = top._ProviderLookup(client)(
            f"--reflection-provider {reflection_credential_name}", reflection_credential_name
        ).name
    reflection_model = getattr(args, "reflection_model", None)
    cfg = top.sdk_config(client)
    try:
        started = optimization.start_continuation(
            args.id,
            cfg=cfg,
            candidate=args.candidate,
            model=args.model,
            credential_name=credential_name,
            reflection_model=reflection_model,
            reflection_credential_name=reflection_credential_name,
            max_metric_calls=args.max_metric_calls,
            auto=args.auto,
            labels=labels,
        )
    except (optimization.OptimizeError, ValueError) as exc:
        raise api_client.CliError(str(exc)) from exc
    if args.asynchronous:
        return started

    texts = _instruction_texts(started.get("candidate_instructions"))
    score = started.get("candidate_score")
    print(
        top._c(
            f"continuing {args.id} from {started.get('continued_from_candidate_id')} "
            f"(score {score:.3f}): {_first_line(texts)}"
            if isinstance(score, (int, float))
            else f"continuing {args.id} from {started.get('continued_from_candidate_id')}",
            "dim",
        ),
        file=sys.stderr,
    )
    if args.model is not None or credential_name is not None:
        print(
            top._c(f"on {started.get('model')} with the provider {started.get('credential_name')}", "dim"),
            file=sys.stderr,
        )
    if reflection_model is not None or reflection_credential_name is not None:
        reflecting = f"reflecting with {started.get('reflection_model')}"
        if started.get("reflection_credential_name"):
            reflecting += f" on the provider {started.get('reflection_credential_name')}"
        print(top._c(reflecting, "dim"), file=sys.stderr)
    print(top._c(f"optimizing with {started.get('optimizer')}…", "dim"), file=sys.stderr)
    try:
        result = optimization.wait_for_continuation(started, cfg=cfg)
    except (optimization.OptimizeError, optimization.OptimizeFailed) as exc:
        raise api_client.CliError(str(exc)) from exc
    top.print_optimize_result(
        result,
        as_json=args.json,
        extra={
            "optimization_id": started.get("optimization_id"),
            "continued_from_run_id": started.get("continued_from_run_id"),
            "continued_from_candidate_id": started.get("continued_from_candidate_id"),
            **{
                key: started[key]
                for key in ("model", "credential_name", "reflection_model", "reflection_credential_name")
                if key in started
            },
        },
    )
    return None


def _instruction_texts(instructions: Any) -> list[tuple[str, str]]:
    """Instructions as (component, text) pairs, in the order serve sent them."""
    if not isinstance(instructions, dict):
        return []
    return [(str(name), text if isinstance(text, str) else str(text)) for name, text in instructions.items()]


def _first_line(texts: list[tuple[str, str]], width: int = 72) -> str:
    """The first line of the first component's text, naming the component when there are several."""
    if not texts:
        return "-"
    name, text = texts[0]
    line = next((ln.strip() for ln in text.splitlines() if ln.strip()), "")
    if len(texts) > 1:
        line = f"{name}: {line}"
    if len(line) > width:
        line = line[: width - 1] + "…"
    if len(texts) > 1:
        line += f" (+{len(texts) - 1} more)"
    return line


def handle_delete(client: api_client.ApiClient, args: Any) -> Any:
    # 204 No Content → delete() returns None; synthesize a confirmation.
    client.delete(f"/api/v1/optimizations/{args.id}")
    return {"deleted": args.id}


def handle_compare(client: api_client.ApiClient, args: Any) -> Any:
    return client.get("/api/v1/optimizations/compare", params=_comparability_params(args))


def handle_compare_failed_examples(client: api_client.ApiClient, args: Any) -> Any:
    params = _comparability_params(args)
    params["min_failures"] = args.min_failures
    return client.get("/api/v1/optimizations/compare/failed-examples", params=params)


def handle_iterations(client: api_client.ApiClient, args: Any) -> Any:
    full = getattr(args, "full", False)
    params = {"include": "instructions"} if full else None
    payload = client.get(f"/api/v1/optimizations/{args.id}/iterations", params=params)
    if not getattr(args, "text", False):
        return payload
    _render_iterations(args.id, payload, full=full)
    return None


def _verdict(iteration: dict[str, Any]) -> str:
    accepted = iteration.get("accepted")
    if accepted is None:
        return _UNRECORDED
    verdict = "accepted" if accepted else "rejected"
    return f"{verdict} merge" if iteration.get("merge") else verdict


def _parents(iteration: dict[str, Any]) -> str:
    """The candidate the iteration mutated, or a merge's two parents as `1+2`."""
    parents = iteration.get("parent_indices")
    if iteration.get("merge") and isinstance(parents, list) and parents:
        return "+".join(str(p) for p in parents)
    return _int(iteration.get("parent_candidate_idx"))


def _result(iteration: dict[str, Any]) -> str:
    """The candidate an accepted proposal became, with its validation score."""
    idx = iteration.get("result_candidate_idx")
    if not isinstance(idx, int):
        return _UNRECORDED
    score = iteration.get("validation_score")
    return f"{idx} ({_score(score)})" if isinstance(score, (int, float)) else str(idx)


def _render_iterations(run_id: str, payload: Any, *, full: bool = False) -> None:
    """One row per iteration: the candidate it mutated (both parents for a merge) and that
    candidate's minibatch mean, the proposal's mean over the same minibatch, gepa's
    verdict, and the candidate an accepted proposal became. Then each iteration's reason:
    why it proposed nothing or its proposal lost, and which rollouts failed. A dash is a
    value serve does not hold for that iteration."""
    iterations = _rows(payload, "iterations")
    if not iterations:
        print(f"{run_id} has no iterations yet.")
        return
    rows = [
        (
            _int(it.get("idx")),
            _parents(it),
            str(it.get("batch_size") or _UNRECORDED),
            _score(it.get("parent_minibatch_score")),
            _score(it.get("proposal_minibatch_score")),
            _verdict(it),
            _result(it),
            str(it.get("duration") or _UNRECORDED),
        )
        for it in iterations
    ]
    _table(
        ("ITER", "PARENT", "BATCH", "PARENT SCORE", "PROPOSAL SCORE", "VERDICT", "CANDIDATE", "DURATION"),
        rows,
    )
    print(
        "Scores are means over the iteration's minibatch. CANDIDATE is the candidate an accepted "
        "proposal became, with its validation score. A merge's PARENT names both parents."
    )
    for it in iterations:
        reason = it.get("rejection_reason")
        if reason:
            print(f"iteration {_int(it.get('idx'))}: {reason}")
    if full:
        for it in iterations:
            texts = _instruction_texts(it.get("proposed_instructions"))
            if texts:
                print(f"iteration {_int(it.get('idx'))} proposed: {_first_line(texts)}")
    if any(_UNRECORDED in row[1:] for row in rows):
        print(
            f"{_UNRECORDED}: not recorded for that iteration. An open run holds what its optimizer "
            "has reported so far, and the settled record fills the rest."
        )


def handle_candidates(client: api_client.ApiClient, args: Any) -> Any:
    params = {"include": "instructions"} if getattr(args, "full", False) else None
    payload = client.get(f"/api/v1/optimizations/{args.id}/candidates", params=params)
    if not getattr(args, "text", False):
        return payload
    _render_candidates(args.id, payload, full=getattr(args, "full", False))
    return None


def _origin(candidate: dict[str, Any]) -> str:
    """How the candidate entered the pool. The seed starts it; every other candidate came
    from an accepted proposal, a reflective mutation or a merge."""
    if "accepted" not in candidate or candidate.get("mutation_type") == "seed":
        return "seed"
    return f"accepted ({candidate.get('mutation_type') or 'proposal'})"


def _render_candidates(run_id: str, payload: Any, *, full: bool) -> None:
    candidates = _rows(payload, "candidates")
    status = payload.get("run_status") if isinstance(payload, dict) else None
    summary = [f"{run_id}: {status}" if status else run_id]
    if isinstance(payload, dict) and ("candidates_accepted" in payload or "candidates_rejected" in payload):
        summary.append(
            f"{_int(payload.get('candidates_accepted'))} accepted, {_int(payload.get('candidates_rejected'))} rejected"
        )
    summary.append(f"{len(candidates)} candidate{'' if len(candidates) == 1 else 's'} listed")
    print(" · ".join(summary))
    if candidates:
        rows = [
            (
                str(c.get("candidate_id") or ""),
                _int(c.get("candidate_idx", c.get("idx"))),
                _int(c.get("parent_candidate_idx")),
                str(c.get("generation") or _UNRECORDED),
                _score(c.get("aggregate_score")),
                _origin(c),
                "yes" if c.get("is_pareto_member") else "",
            )
            for c in candidates
        ]
        _table(("CANDIDATE", "IDX", "PARENT", "GEN", "VAL SCORE", "ORIGIN", "PARETO"), rows)
        if full:
            for c in candidates:
                print(f"{c.get('candidate_id')}: {_first_line(_instruction_texts(c.get('instructions')))}")
    if status in _OPEN_STATUSES:
        print(
            "The run is open: the list grows as the optimizer reports each candidate it accepts, "
            "and the settled record completes it."
        )


def handle_compiled_program(client: api_client.ApiClient, args: Any) -> Any:
    return client.get(f"/api/v1/optimizations/{args.id}/compiled-program")


def handle_failing_examples(client: api_client.ApiClient, args: Any) -> Any:
    params: dict[str, Any] = {"program": args.program}
    if getattr(args, "all_models", False):
        params["all"] = "true"
    else:
        params["min_failures"] = args.min_failures
    return client.get("/api/v1/optimizations/failing-examples", params=params)


def handle_dataset_analysis(client: api_client.ApiClient, args: Any) -> Any:
    return client.get(f"/api/v1/optimizations/{args.id}/dataset-analysis")

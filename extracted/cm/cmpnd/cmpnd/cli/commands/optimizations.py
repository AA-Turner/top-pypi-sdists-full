"""Optimizations commands."""

from __future__ import annotations

import json
import sys
from argparse import ArgumentParser, _SubParsersAction
from collections.abc import Callable
from typing import Any

from .. import api_client, costs, deprecation, label_args, pagination, views
from . import programs, shares, top

# The bases `cmpnd optimizations candidate --diff` takes, as the candidate route names them.
_DIFF_BASES = ("parent", "seed", "winner")


def _add_list_args(p: ArgumentParser) -> None:
    p.add_argument(
        "--status",
        action="append",
        help="Repeat to include several statuses. Filter by status "
        "(queued, running, interrupted, paused, completed, failed, cancelled). "
        "running, interrupted and paused runs are open. "
        "queued lists every run waiting for a slot, in the order they will start, without paging",
    )
    p.add_argument(
        "--program",
        dest="program_name",
        action="append",
        type=programs.program_slot,
        help="Filter by program name; repeat for several names",
    )
    p.add_argument("--program-id", help="Filter by the stable p_ program ID")
    p.add_argument("--optimizer-type", action="append", help="Filter by optimizer type; repeat for several types")
    p.add_argument("--model", dest="models", action="append", help="Filter by model; repeat for several models")
    p.add_argument("--q", help="Search for text in the program name")
    p.add_argument("--owner", choices=["mine", "others"], help="Limit runs to your own or other users' runs")
    p.add_argument("--min-score", type=float, help="Minimum best score")
    pagination.add_cursor_args(p, with_page_aliases=True, default_limit=50)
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
    show.add_argument(
        "--wright-map",
        action="store_true",
        help="Add the completed run's Wright map: each candidate and validation example on one scale, as "
        "`wright_map` (null when the run has none)",
    )
    show.add_argument(
        "--decision-settings",
        action="store_true",
        help="Add a ReAnchor run's decision settings: each decision output's setting before and after "
        "calibration, as `decision_settings` (null for a run of another optimizer)",
    )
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
        "and credentials, and takes a new budget. --model runs the candidate on another student model, "
        "--lm-override sets the student's sampling parameters, and --reflection-model proposes its "
        "instructions with another model",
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
        "--lm-override",
        dest="lm_override",
        metavar="KEY=VALUE",
        type=top._lm_override_arg,
        action="append",
        default=None,
        help="One student sampling parameter the new run sets over the completed run's, as reasoning_effort=high "
        "or temperature=0.2. KEY is a sampling parameter (temperature, max_tokens, top_p, stop, seed, "
        "reasoning_effort, ...), and VALUE parses as that key's type. Repeat it for each setting. "
        "Use --model for the model",
    )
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
    # The budget flags are `cmpnd optimize`'s, and the SDK refuses a run with none or a pair
    # other than proposals with metric calls, so both commands answer a budget the same way.
    cont.add_argument(
        "--max-metric-calls",
        dest="max_metric_calls",
        type=int,
        default=None,
        help=top.MAX_METRIC_CALLS_HELP,
    )
    cont.add_argument(
        "--max-proposals",
        dest="max_proposals",
        type=int,
        default=None,
        help=top.MAX_PROPOSALS_HELP + ". The new run counts its proposals from zero",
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

    deploy = sub.add_parser(
        "deploy",
        help="Create a deployment of a run's program that runs one of its candidates. The platform builds it from "
        "the program the run started from, so you do not upload anything. It does not move any tags.",
    )
    deploy.add_argument("id", help="Optimization run ID (op_...)")
    deploy.add_argument(
        "--candidate",
        metavar="CANDIDATE_ID",
        required=True,
        help="The ca_ id of the candidate to deploy, as `cmpnd optimizations candidates ID` lists them",
    )
    deploy.add_argument("--json", action="store_true", help="Print the platform's answer as JSON")
    deploy.set_defaults(func=handle_deploy)

    delete = sub.add_parser(
        "delete",
        help="Delete a completed, cancelled, failed, interrupted or paused optimization run. Deleting an "
        "interrupted or paused run also cancels it. Cancel a running, pausing or queued run before you delete it",
    )
    delete.add_argument("id", help="Optimization run ID (op_...)")
    delete.set_defaults(func=handle_delete)

    share = sub.add_parser(
        "share",
        help="Make an optimization run public: anyone with its link may open it. Prints the share with its url",
    )
    share.add_argument("id", help="Optimization run ID (op_...)")
    share.set_defaults(func=handle_share)

    unshare = sub.add_parser("unshare", help="Make a shared optimization run private again")
    unshare.add_argument("id", help="Optimization run ID (op_...)")
    unshare.set_defaults(func=handle_unshare)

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

    cand = sub.add_parser(
        "candidate",
        help="Show one candidate: its parents, its figures, and its instructions against a base "
        "with its score on each validation example beside the base's",
    )
    cand.add_argument("id", help="Optimization run ID (op_...)")
    cand.add_argument("candidate", help="Candidate ID (ca_...), as `cmpnd optimizations candidates` lists it")
    cand.add_argument(
        "--diff",
        choices=_DIFF_BASES,
        help="The base the instructions compare against: the candidate's parent (the default, the first "
        "parent of a merge), the seed, or the winner, the candidate the run reports as best",
    )
    views.add_text_flag(cand)
    cand.set_defaults(func=handle_candidate)

    _register_evidence(sub, csub)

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
    statuses = getattr(args, "status", None)
    if statuses == "queued" or statuses == ["queued"]:
        payload = _list_queued(client, args)
        if getattr(args, "text", False):
            _render_queued(payload)
            return None
        return payload
    # The run list pages by cursor: --limit is the page's size and --cursor the
    # next_cursor of the page before. The deprecated --offset and --page still
    # read a page by number.
    body: dict[str, Any] = pagination.cursor_wire(args, size_field="per_page")
    if isinstance(statuses, list) and "queued" in statuses:
        raise api_client.CliError("Use --status queued on its own to list runs waiting to start.")
    for singular, plural in [
        ("status", "statuses"),
        ("program_name", "program_names"),
        ("optimizer_type", "optimizer_types"),
    ]:
        values = getattr(args, singular, None)
        if isinstance(values, list) and len(values) == 1:
            values = values[0]
        if values:
            body[plural if isinstance(values, list) else singular] = values
    for field in ("program_id", "models", "q", "owner", "min_score"):
        val = getattr(args, field, None)
        if val is not None:
            body[field] = val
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


def _proposals(run: dict[str, Any]) -> str:
    """Proposals made of the run's proposal budget. A run with no proposal budget shows its
    count alone, and one that reported no count shows a dash."""
    made, budget = run.get("current_proposals"), run.get("max_proposals")
    if not isinstance(made, int) or isinstance(made, bool):
        return _UNRECORDED
    return f"{made}/{budget}" if isinstance(budget, int) and budget > 0 else str(made)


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
            _proposals(run),
            _verdicts(run),
            _best_score(run),
            str(run.get("start_time") or ""),
        )
        for run in runs
    ]
    _table(
        ("RUN", "STATUS", "PROGRAM", "OPTIMIZER", "METRIC CALLS", "PROPOSALS", "ACCEPTED/REJECTED", "BEST", "STARTED"),
        rows,
    )
    if any(_past_budget(run) for run in runs):
        print(_PAST_BUDGET_NOTE)
    next_cursor = payload.get("next_cursor") if isinstance(payload, dict) else None
    if isinstance(next_cursor, str) and next_cursor:
        total = payload.get("total")
        shown = f"{len(runs)} of {total} runs" if isinstance(total, int) else f"{len(runs)} runs"
        print(f"{shown}. Read the next page with --cursor {next_cursor}")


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
    # The list is unfiltered, so the search filters do not apply.
    search_only = [
        ("program_name", "--program"),
        ("optimizer_type", "--optimizer-type"),
        ("min_score", "--min-score"),
        ("program_id", "--program-id"),
        ("models", "--model"),
        ("q", "--q"),
        ("owner", "--owner"),
    ]
    for attr, flag in search_only:
        if getattr(args, attr, None) is not None:
            raise api_client.CliError(f"{flag} does not apply to --status queued, which lists every waiting run")
    page = client.get("/api/v1/optimizations/queued")
    runs = list(page["optimizations"])
    while cursor := page.get("next_cursor"):
        page = client.get("/api/v1/optimizations/queued", params={"cursor": cursor})
        runs.extend(page["optimizations"])
    return {"optimizations": runs}


# The reads `show` adds to the run on request: the flag and the answer's key, the
# run's route, and the error code with which serve says the run has none. Each
# route is spelled whole, so the check that every route a released client calls
# is still mounted can read it from this source.
_SHOW_EXTRAS: tuple[tuple[str, Callable[[str], str], str], ...] = (
    ("wright_map", lambda run_id: f"/api/v1/optimizations/{run_id}/wright-map", "wright_map_not_found"),
    (
        "decision_settings",
        lambda run_id: f"/api/v1/optimizations/{run_id}/decision-settings",
        "decision_settings_not_found",
    ),
)


def handle_show(client: api_client.ApiClient, args: Any) -> Any:
    payload = client.get(f"/api/v1/optimizations/{args.id}")
    asked = [extra for extra in _SHOW_EXTRAS if getattr(args, extra[0], False)]
    if asked:
        payload = dict(payload) if isinstance(payload, dict) else {}
        for key, route, absent in asked:
            payload[key] = _read_unless_absent(client, route(args.id), absent)
    if getattr(args, "text", False):
        _render_run(payload)
        for key, _, _ in asked:
            print()
            if key == "wright_map":
                _render_wright_map(payload.get(key))
            else:
                _render_decision_settings(payload.get(key))
        return None
    return payload


def _read_unless_absent(client: api_client.ApiClient, path: str, absent: str) -> Any:
    """The answer at path, or None when serve answers 404 with the code absent, which
    says the run has none. Any other refusal stops the command."""
    try:
        return client.get(path)
    except api_client.ApiError as err:
        if err.status_code == 404 and err.error_code == absent:
            return None
        raise


def _render_wright_map(wright: Any) -> None:
    """The winner against the seed, each candidate's place on the scale, and how the
    validation examples split between the fit and its two reservoirs."""
    if not isinstance(wright, dict):
        print(
            "Wright map: none. The run has not completed, or fewer than two candidates carry "
            "per-example validation scores."
        )
        return
    paired = _object(wright.get("winner_vs_seed"))
    improvement = wright.get("improvement_pts")
    gain = f"{improvement:+.1f}" if isinstance(improvement, (int, float)) else _UNRECORDED
    print(
        f"Wright map: winner {wright.get('winner_id') or _UNRECORDED} vs seed {wright.get('seed_id') or _UNRECORDED}, "
        f"{gain} pts (better on {_int(paired.get('won'))}, worse on {_int(paired.get('lost'))}: "
        f"{paired.get('verdict') or _UNRECORDED})"
    )
    if wright.get("penalized"):
        print("The scores admit no finite fit, so the order holds and the distances are approximate.")
    if wright.get("converged") is False:
        print("The fit stopped at its iteration cap.")
    candidates = _rows(wright, "candidates")
    if candidates:
        _table(
            ("", "CANDIDATE", "IDX", "ACCURACY", "LOGIT", "TIER", "ROLE"),
            [
                (
                    str(c.get("letter") or ""),
                    str(c.get("id") or ""),
                    _int(c.get("idx")),
                    f"{c['accuracy']:.1f}" if isinstance(c.get("accuracy"), (int, float)) else _UNRECORDED,
                    _logit(c),
                    str(c.get("tier") or _UNRECORDED),
                    ", ".join(
                        role
                        for role, flag in (("winner", "is_winner"), ("seed", "is_seed"), ("pareto", "is_pareto_member"))
                        if c.get(flag)
                    ),
                )
                for c in candidates
            ],
        )
    examples = _rows(wright, "examples")
    if examples:
        reservoirs = [str(e.get("reservoir") or "") for e in examples]
        inconsistent = sum(1 for e in examples if e.get("inconsistent"))
        print(
            f"Examples: {reservoirs.count('')} fitted, {reservoirs.count('saturated')} every candidate solves, "
            f"{reservoirs.count('unsolved')} none solves, {inconsistent} inconsistent"
        )


def _logit(candidate: dict[str, Any]) -> str:
    """A candidate's logit and its standard error, or `unfitted` when the fit did not place it."""
    logit, se = candidate.get("logit"), candidate.get("logit_se")
    if candidate.get("unfitted") or not isinstance(logit, (int, float)):
        return "unfitted"
    return f"{logit:.2f} ± {se:.2f}" if isinstance(se, (int, float)) else f"{logit:.2f}"


def _render_decision_settings(report: Any) -> None:
    """The training score around the calibration, then each decision output's setting
    before and after it, and whether ReAnchor kept the one it fitted."""
    if not isinstance(report, dict):
        print("Decision settings: none. Only a ReAnchor run has them.")
        return
    outputs = _rows(report, "outputs")
    print(
        f"Decision settings: training score {_score(report.get('train_score_before'))} → "
        f"{_score(report.get('train_score_after'))} over {_int(report.get('train_examples'))} examples, "
        f"{_int(report.get('moved'))} of {len(outputs)} outputs moved"
    )
    if report.get("evidence_truncated"):
        print("The run holds more calls than the report reads, so the evidence covers part of them.")
    if outputs:
        _table(
            ("OUTPUT", "KIND", "START", "FITTED", "KEPT"),
            [
                (
                    f"{o.get('predictor') or _UNRECORDED}.{o.get('field') or _UNRECORDED}",
                    str(o.get("kind") or _UNRECORDED),
                    _decision_setting(o.get("start")),
                    _decision_setting(o.get("fitted")),
                    "kept" if o.get("kept") else "not kept" + (f": {o['reason']}" if o.get("reason") else ""),
                )
                for o in outputs
            ],
        )


def _decision_setting(setting: Any) -> str:
    """A decision setting as one cell: a Noul's threshold, a Score's cuts or a Choice's weights."""
    s = _object(setting)
    if isinstance(s.get("threshold"), (int, float)):
        return f"threshold {s['threshold']:g}"
    if isinstance(s.get("cuts"), list):
        return "cuts " + ", ".join(f"{c:g}" for c in s["cuts"] if isinstance(c, (int, float)))
    if isinstance(s.get("weights"), dict):
        return ", ".join(f"{k} {v:g}" for k, v in s["weights"].items() if isinstance(v, (int, float)))
    return _UNRECORDED


def _render_run(payload: Any) -> None:
    """A run's status, program and cost, then its cost by role, binding and model, then
    the settings it recorded."""
    run = payload if isinstance(payload, dict) else {}
    print(f"{run.get('run_id') or ''}  {run.get('status') or ''}  {run.get('program_name') or _UNRECORDED}")
    print(f"Cost: {costs.describe(run.get('derived_total_cost'))}")
    rows = costs.breakdown(run.get("cost_attribution"))
    if rows:
        print()
        _table(("ROLE · BINDING · MODEL", "CALLS", "COST"), rows)
    print()
    _render_settings(run.get("config"))


# The order `show` prints a run's settings in: the budget, the reflection model, then
# dspy.GEPA's search settings. A hosted run and a local one record these under the same
# names, so two runs' settings read side by side. Any other setting follows, by name.
_SETTING_ORDER = (
    "auto",
    "max_full_evals",
    "max_metric_calls",
    "max_proposals",
    "reflection_model",
    "reflection_sampling",
    "reflection_minibatch_size",
    "batch_sampler",
    "candidate_selection_strategy",
    "component_selector",
    "use_merge",
    "max_merge_invocations",
    "skip_perfect_score",
    "perfect_score",
    "failure_score",
    "add_format_failure_as_feedback",
    "seed",
)
# Config entries that describe the program rather than how the run searched it.
_NOT_SETTINGS = ("components",)


def _render_settings(config: Any) -> None:
    """The settings a run recorded, one per line. Serve answers them as JSON text."""
    if isinstance(config, str):
        try:
            config = json.loads(config) if config else {}
        except ValueError:
            config = {}
    settings = {k: v for k, v in config.items() if k not in _NOT_SETTINGS} if isinstance(config, dict) else {}
    if not settings:
        print("Settings: none recorded")
        return
    order = [k for k in _SETTING_ORDER if k in settings] + sorted(k for k in settings if k not in _SETTING_ORDER)
    width = max(len(k) for k in order)
    print("Settings:")
    for key in order:
        print(f"  {key.ljust(width)}  {_setting(settings[key])}")


def _setting(value: Any) -> str:
    """One setting's value: text as it is, none for a setting recorded as unset, JSON otherwise."""
    if isinstance(value, str):
        return value
    if value is None:
        return "none"
    return json.dumps(value, sort_keys=True)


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
    lm_overrides = top._lm_overrides(getattr(args, "lm_override", None))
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
            max_proposals=args.max_proposals,
            labels=labels,
            lm_overrides=lm_overrides,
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
    overridden = started.get("lm_overrides")
    if lm_overrides is not None and isinstance(overridden, dict):
        settings = ", ".join(f"{key}={value}" for key, value in sorted(overridden.items()))
        print(top._c(f"with the student settings {settings}", "dim"), file=sys.stderr)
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
                for key in (
                    "model",
                    "credential_name",
                    "lm_overrides",
                    "reflection_model",
                    "reflection_credential_name",
                )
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


def handle_deploy(client: api_client.ApiClient, args: Any) -> Any:
    """Create the version that runs one candidate of a run, or name the one it has.

    The version's id goes to stdout, and a line on stderr says whether it is new. No tag
    moves, so the line says how to point one at the version. `--json` prints the
    platform's answer instead.
    """
    from ... import optimization

    try:
        answer = optimization.deploy_candidate(args.id, args.candidate, cfg=top.sdk_config(client))
    except optimization.OptimizeError as exc:
        raise api_client.CliError(str(exc)) from exc
    if args.json:
        return answer
    version = answer["deployment_id"]
    print(version)
    if answer.get("created") is False:
        print(top._c(f"{args.candidate} already has a deployment, {version}.", "dim"), file=sys.stderr)
    else:
        print(
            top._c(
                f"Created {version} from {args.candidate} of {args.id}. To send runs to it, point a tag at it: "
                f"`{top.hint_programs('tag', '<program>', '<tag>', version)}`.",
                "dim",
            ),
            file=sys.stderr,
        )
    return None


def handle_delete(client: api_client.ApiClient, args: Any) -> Any:
    """Delete a run and return its id.

    A completed, cancelled, failed, interrupted or paused run can be deleted, and
    deleting an interrupted or paused run also cancels it. A running, pausing or queued
    run answers 409 with its status, and the message says to cancel it first. The
    run's traces stay.
    """
    # 204 No Content → delete() returns None; synthesize a confirmation.
    client.delete(f"/api/v1/optimizations/{args.id}")
    return {"deleted": args.id}


def handle_share(client: api_client.ApiClient, args: Any) -> Any:
    """Publish a run at its link, and return its share: ``url`` is the link."""
    return shares.share(client, "optimization", args.id)


def handle_unshare(client: api_client.ApiClient, args: Any) -> Any:
    """Withdraw the organization's share of a run."""
    return shares.unshare(client, "optimization", args.id)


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
                str(c.get("deployment_id") or ""),
            )
            for c in candidates
        ]
        _table(("CANDIDATE", "IDX", "PARENT", "GEN", "VAL SCORE", "ORIGIN", "PARETO", "DEPLOYMENT"), rows)
        if full:
            for c in candidates:
                print(f"{c.get('candidate_id')}: {_first_line(_instruction_texts(c.get('instructions')))}")
    if status in _OPEN_STATUSES:
        print(
            "The run is open: the list grows as the optimizer reports each candidate it accepts, "
            "and the settled record completes it."
        )


def handle_candidate(client: api_client.ApiClient, args: Any) -> Any:
    diff = getattr(args, "diff", None)
    params = {"diff": diff} if diff else None
    payload = client.get(f"/api/v1/optimizations/{args.id}/candidates/{args.candidate}", params=params)
    if not getattr(args, "text", False):
        return payload
    _render_candidate(payload)
    return None


def _candidate_ref(ref: Any) -> str:
    """A candidate as the route names it: its ca_ id and its index."""
    if not isinstance(ref, dict):
        return _UNRECORDED
    return f"{ref.get('candidate_id') or _UNRECORDED} ({_int(ref.get('idx'))})"


def _base_roles(base: dict[str, Any]) -> str:
    kinds = [str(k) for k in base.get("kinds") or [base.get("kind")] if k]
    return " and ".join(kinds)


def _render_candidate(payload: Any) -> None:
    if not isinstance(payload, dict):
        print(payload)
        return
    head = (
        f"{payload.get('candidate_id')}: candidate {_int(payload.get('idx'))} of {payload.get('optimization_run_id')}"
    )
    if payload.get("is_seed"):
        head += " · the seed"
    if payload.get("is_winner"):
        head += " · the run's winner"
    if payload.get("letter"):
        picks = ", ".join(str(p) for p in payload.get("picks") or [])
        head += f" · {payload['letter']}" + (f" ({picks})" if picks else "")
    print(head)
    parents = payload.get("parents") or []
    if parents:
        print(f"Parent{'s' if len(parents) > 1 else ''}: " + ", ".join(_candidate_ref(p) for p in parents))
    facts = []
    if payload.get("proposed_in_iteration") is not None:
        facts.append(f"proposed in iteration {payload['proposed_in_iteration']}")
    if payload.get("reflection_model_name"):
        proposer = f"proposer {payload['reflection_model_name']}"
        if payload.get("proposer"):
            proposer += f" ({payload['proposer']})"
        facts.append(proposer)
    if facts:
        print(" · ".join(facts))
    figures = [f"accuracy {float(payload.get('accuracy') or 0):.1f}%"]
    vs_seed = payload.get("vs_seed")
    if isinstance(vs_seed, dict):
        won, lost = _int(vs_seed.get("won")), _int(vs_seed.get("lost"))
        figures.append(f"vs seed {vs_seed.get('verdict')}: better on {won}, worse on {lost}")
    usage = _object(payload.get("usage"))
    if usage.get("median_latency_ms") is not None:
        figures.append(f"median latency {float(usage['median_latency_ms']):.0f} ms")
    if usage.get("mean_cost_usd") is not None:
        figures.append(f"cost ${float(usage['mean_cost_usd']):.6f} per run")
    print(" · ".join(figures))

    base = _object(payload.get("diff_base"))
    if payload.get("is_seed"):
        print("Instructions: the program the run started from")
    else:
        print(f"Diff against {_candidate_ref(base)}, the {_base_roles(base)}")
        others = [b for b in payload.get("diff_bases") or [] if isinstance(b, dict) and b.get("idx") != base.get("idx")]
        if others:
            print("Other bases: " + ", ".join(f"--diff {b.get('kind')} ({_base_roles(b)})" for b in others))
    groups = payload.get("diff") or []
    if not payload.get("diff_recorded"):
        print("  The run recorded no instructions to compare for these two candidates.")
    for g in groups:
        name = g.get("component") or "instructions"
        if not g.get("changed") and not payload.get("is_seed"):
            print(f"  {name}: unchanged")
            continue
        print(f"  {name}:")
        if not payload.get("is_seed"):
            for line in str(g.get("base") or "").splitlines():
                print(f"    - {line}")
        for line in str(g.get("candidate") or "").splitlines():
            print(f"    + {line}" if not payload.get("is_seed") else f"    {line}")
    examples = [e for e in payload.get("examples") or [] if isinstance(e, dict)]
    if examples and not payload.get("is_seed"):
        better = sum(1 for e in examples if _moved(e) > 0)
        worse = sum(1 for e in examples if _moved(e) < 0)
        print(f"Examples against the base: better on {better}, worse on {worse}, of {len(examples)}")


def _object(value: Any) -> dict[str, Any]:
    """A JSON object from the answer, or an empty one when the field is absent or null."""
    return value if isinstance(value, dict) else {}


def _moved(example: dict[str, Any]) -> int:
    """1 when the candidate's score on an example rose from the base's, -1 when it fell."""
    score, base = example.get("score"), example.get("base_score")
    if score is None or base is None:
        return 0
    return (score > base) - (score < base)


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


# The parts `cmpnd optimizations iteration --include` takes, as the iteration route names them.
_ITERATION_PARTS = ("instructions", "reflective")


def _register_evidence(sub: _SubParsersAction[ArgumentParser], compare: _SubParsersAction[ArgumentParser]) -> None:
    """Declare the commands over a run's evidence: one iteration, a diff of two candidates, and the
    comparison groups, which sit under `compare` beside `failed-examples`."""
    iteration = sub.add_parser(
        "iteration",
        help="Show one iteration's reflective evidence: the instructions it proposed against its parent's, "
        "and the examples its reflection read with their feedback",
    )
    iteration.add_argument("id", help="Optimization run ID (op_...)")
    iteration.add_argument("n", type=int, help="Iteration number, as `cmpnd optimizations iterations` lists it")
    iteration.add_argument(
        "--include",
        choices=_ITERATION_PARTS,
        help="Read one part only: the proposed instructions, or the reflection's examples. Both by default",
    )
    views.add_text_flag(iteration)
    iteration.set_defaults(func=handle_iteration)

    diff = sub.add_parser(
        "diff",
        help="Diff two candidates of a run: the candidate's instructions against the base's, component by component",
    )
    diff.add_argument("id", help="Optimization run ID (op_...)")
    diff.add_argument("candidate", help="Candidate ID (ca_...), as `cmpnd optimizations candidates` lists it")
    diff.add_argument("--base", required=True, help="The candidate to diff against (ca_...)")
    views.add_text_flag(diff)
    diff.set_defaults(func=handle_diff)

    groups = compare.add_parser(
        "groups",
        help="List the groups of comparable runs: each component, valset and metric with two completed runs "
        "or more, newest first, with the hashes `optimizations compare` takes",
    )
    groups.add_argument("--program", dest="program", type=programs.program_slot, help="Narrow to one program's runs")
    groups.add_argument("--limit", type=int, help="Most groups to list, 1 to 50 (default 50)")
    views.add_text_flag(groups)
    groups.set_defaults(func=handle_compare_groups)


def handle_iteration(client: api_client.ApiClient, args: Any) -> Any:
    include = getattr(args, "include", None)
    params = {"include": include} if include else None
    payload = client.get(f"/api/v1/optimizations/{args.id}/iterations/{args.n}", params=params)
    if not getattr(args, "text", False):
        return payload
    _render_iteration(payload)
    return None


def _render_diff_groups(groups: Any) -> None:
    for g in groups or []:
        if not isinstance(g, dict):
            continue
        name = g.get("component") or "instructions"
        if not g.get("changed"):
            print(f"  {name}: unchanged")
            continue
        print(f"  {name}:")
        for line in str(g.get("base") or "").splitlines():
            print(f"    - {line}")
        for line in str(g.get("candidate") or "").splitlines():
            print(f"    + {line}")


def _render_iteration(payload: Any) -> None:
    if not isinstance(payload, dict):
        print(payload)
        return
    print(f"iteration {_int(payload.get('iteration'))} of {payload.get('optimization_run_id')}")
    instructions = _object(payload.get("instructions"))
    if instructions:
        scores = (
            f"{instructions.get('parent_score') or _UNRECORDED} -> {instructions.get('proposed_score') or _UNRECORDED}"
        )
        if instructions.get("delta"):
            scores += f" ({instructions['delta']})"
        print(f"Minibatch score, parent -> proposal: {scores}")
        print("Proposed instructions against the parent's:")
        _render_diff_groups(instructions.get("groups"))
    reflective = payload.get("reflective")
    if isinstance(reflective, list):
        if not reflective:
            print("The reflection read no examples.")
        for group in reflective:
            if not isinstance(group, dict):
                continue
            examples = [e for e in group.get("examples") or [] if isinstance(e, dict)]
            print(f"Reflection on {group.get('component') or 'the program'}: {len(examples)} example(s)")
            for e in examples:
                score = e.get("score") if e.get("has_score") else _UNRECORDED
                print(f"  example {_int(e.get('index'))} · score {score}")
                if e.get("feedback"):
                    for line in str(e["feedback"]).splitlines():
                        print(f"    {line}")


def handle_diff(client: api_client.ApiClient, args: Any) -> Any:
    payload = client.get(
        f"/api/v1/optimizations/{args.id}/candidates/{args.candidate}/diff", params={"base": args.base}
    )
    if not getattr(args, "text", False):
        return payload
    if isinstance(payload, dict):
        print(f"{_candidate_ref(payload.get('candidate'))} against {_candidate_ref(payload.get('base'))}")
        _render_diff_groups(payload.get("groups"))
    else:
        print(payload)
    return None


def handle_compare_groups(client: api_client.ApiClient, args: Any) -> Any:
    params: dict[str, Any] = {}
    program = getattr(args, "program", None)
    if program:
        params["program_id" if program.lower().startswith("p_") else "program_name"] = program
    if getattr(args, "limit", None) is not None:
        params["limit"] = args.limit
    payload = client.get("/api/v1/optimizations/compare/groups", params=params)
    if not getattr(args, "text", False):
        return payload
    groups = _rows(payload, "groups")
    if not groups:
        print("No group of comparable runs yet: a group needs two completed runs of one component, valset and metric.")
        return None
    _table(
        ("PROGRAM", "RUNS", "BEST", "WORST", "MODELS", "LATEST"),
        [
            (
                str(g.get("program_name") or _UNRECORDED),
                _int(g.get("run_count")),
                str(g.get("best_score_pct") or _UNRECORDED),
                str(g.get("worst_score_pct") or _UNRECORDED),
                ", ".join(str(m) for m in g.get("model_names") or []),
                str(g.get("latest_run_relative") or _UNRECORDED),
            )
            for g in groups
        ],
    )
    print("Compare a group's runs with:")
    for g in groups:
        command = (
            f"cmpnd optimizations compare --component-signature-hash {g.get('component_signature_hash')} "
            f"--valset-identity-hash {g.get('valset_identity_hash')}"
        )
        if g.get("metric_hash"):
            command += f" --metric-hash {g['metric_hash']}"
        print(f"  {command}")
    return None

"""Deployments commands — raw JSON subcommands.

These mirror the existing programs/traces commands and back the friendlier
top-level `cmpnd ps`, `status`, `logs`, `inspect`, `run` shortcuts.
"""

from __future__ import annotations

import difflib
import json
import sys
from argparse import ArgumentParser, _SubParsersAction
from typing import Any

import httpx

from ... import _http, deployment_runs
from ... import labels as trace_labels
from .. import api_client, deprecation, label_args, pagination

TIMEOUT_HELP = "Local wait budget in seconds (default: the HTTP timeout, CMPND_HTTP_TIMEOUT or 180)"

#: The help of a run body: the inputs, and the keys that travel beside them.
BODY_HELP = (
    "JSON object with the deployment's input fields, or with them under `inputs` "
    "beside `program_name`, `lm`, `metadata`, `tags` and `labels`"
)


def add_label_arg(parser: ArgumentParser) -> None:
    """Add a run verb's ``--label``, the run's trace labels."""
    parser.add_argument(
        "--label",
        dest="labels",
        action="append",
        type=label_args.pair,
        metavar="KEY=VALUE",
        help="A label on every trace the run produces; repeat for several. Repeat a key to set it "
        "to the list of its values (--label teams=search --label teams=support). "
        "Cannot be combined with `labels` in the body",
    )


def add_program_arg(p: ArgumentParser) -> None:
    """Add ``--program``, which lists one program's versions: its deployments, tagged or not."""
    from . import programs

    p.add_argument(
        "--program",
        type=programs.program_slot,
        metavar="NAME-OR-ID",
        help="Only the versions of this program, by its name or its p_ id",
    )


def program_params(args: Any) -> dict[str, str]:
    """The query parameter ``--program`` sends: ``program_id`` for a p_ id, else ``program_name``."""
    from ... import _traces

    program = getattr(args, "program", None)
    return _traces.program_filter(program) if program else {}


def register(subparsers: _SubParsersAction[ArgumentParser]) -> None:
    parser = subparsers.add_parser("deployments", help="Browse and operate on deployments")
    sub = parser.add_subparsers(dest="action")

    ls = sub.add_parser("list", help="List deployments")
    ls.add_argument("--status", help="Filter by status (pending, parsing, optimizing, ready, failed)")
    ls.add_argument("--since", help="ISO 8601 timestamp; only deployments created after this")
    ls.add_argument("--archived", action="store_true", help="List the archived deployments instead")
    ls.add_argument(
        "--order-by",
        choices=("created", "model"),
        default=None,
        help=(
            "created (the default) lists the newest first; model lists by model name, the model after its provider, "
            "A to Z, with the deployments that have no model last"
        ),
    )
    ls.add_argument(
        "--order",
        choices=("asc", "desc"),
        default=None,
        help="Reverse the order: asc lists the oldest first, desc lists model names Z to A",
    )
    add_program_arg(ls)
    pagination.add_cursor_args(ls, with_page_aliases=True, default_limit=50)
    ls.set_defaults(func=handle_list)

    def _id_arg(p: ArgumentParser) -> None:
        p.add_argument("id", help="Deployment UUID (or unambiguous prefix)")

    show = sub.add_parser("show", help="Show a single deployment (refreshes status from deploy stack)")
    _id_arg(show)
    show.add_argument(
        "--state",
        action="store_true",
        help="Also print the program state the deployment runs: each component's instructions and demos",
    )
    show.set_defaults(func=handle_show)

    deprecation.alias(sub, "get", "show", func=handle_show, configure=_id_arg)

    run = sub.add_parser("run", help="Submit a deployment run with a JSON input body")
    run.add_argument("id", help="A deployment id, or a program address: NAME, NAME:TAG or NAME@d_...")
    run.add_argument("body", help=BODY_HELP)
    run.add_argument("--async", dest="asynchronous", action="store_true", help="Return the accepted run handle")
    run.add_argument("--timeout", type=float, default=None, help=TIMEOUT_HELP)
    add_label_arg(run)
    run.set_defaults(func=handle_run)

    runs = sub.add_parser("runs", help="List and inspect durable deployment runs")
    run_sub = runs.add_subparsers(dest="run_action")
    run_list = run_sub.add_parser("list", help="List recent run headers")
    run_list.add_argument("--deployment", help="Limit to one deployment ID")
    run_list.add_argument("--status", choices=("queued", "running", "completed", "failed"))
    run_list.add_argument("--result-available", choices=("true", "false"))
    run_list.add_argument("--accepted-after", help="Exclusive RFC3339 timestamp")
    run_list.add_argument("--accepted-before", help="Exclusive RFC3339 timestamp")
    pagination.add_args(run_list, with_page_aliases=False, default_limit=50)
    run_list.add_argument(
        "--cursor",
        action=deprecation.DeprecatedFlag,
        replacement="--offset",
        help="deprecated; use --offset",
    )
    run_list.set_defaults(func=handle_runs_list)
    for name, handler in (("show", handle_runs_show), ("result", handle_runs_result), ("wait", handle_runs_wait)):
        command = run_sub.add_parser(name, help=f"{name.capitalize()} one deployment run")
        command.add_argument("id", help="Deployment run ID")
        if name in {"wait", "result"}:
            command.add_argument("--timeout", type=float, default=None, help=TIMEOUT_HELP)
        command.set_defaults(func=handler)
    cancel = run_sub.add_parser(
        "cancel",
        help="Request cancellation and print the current run header. A running program may still finish",
        description="Request cancellation without waiting. Use 'cmpnd deployments runs wait <id>' to read the outcome.",
    )
    cancel.add_argument("id", help="Deployment run ID")
    cancel.set_defaults(func=handle_runs_cancel)

    redeploy = sub.add_parser(
        "redeploy",
        help="Deploy a version again on another DSPy minor. The new version keeps the source and "
        "configuration, and no tag moves to it",
    )
    redeploy.add_argument("id", help="A deployment id, or a program address: NAME, NAME:TAG or NAME@d_...")
    redeploy.add_argument(
        "--dspy",
        metavar="MINOR",
        required=True,
        help="The DSPy minor the new version runs, such as 3.5. `cmpnd kernel-lines list` shows the minors offered",
    )
    redeploy.add_argument("--timeout", type=float, default=300, help="Seconds to wait for the new version to be ready")
    redeploy.set_defaults(func=handle_redeploy)

    openapi = sub.add_parser(
        "openapi",
        help="Print the deployment's OpenAPI document — the fields to send to `deployments run`",
    )
    _id_arg(openapi)
    openapi.set_defaults(func=handle_openapi)

    download = sub.add_parser(
        "download",
        help="Download a deployment as files that run outside cmpnd",
        description=(
            "Download a deployment as a directory you can run in production: its source files "
            "exactly as deployed, program.json (the version's state, its optimized candidate "
            "included), a main.py that configures the model as cmpnd runs it and loads "
            "program.json, .env.example naming every variable to set, requirements.txt, "
            "README.md, and mcp_servers.json for a program with MCP tools. A source file named "
            "like one of these keeps its bytes, and the generated file takes the cmpnd_ prefix. "
            "No address, key or other credential is included."
        ),
    )
    download.add_argument("id", help="Deployment id (any unambiguous prefix)")
    download.add_argument(
        "dir", nargs="?", help="Directory to unpack into (default: the deployment id). It must be empty."
    )
    download.add_argument("--zip", metavar="FILE", help="Write the ZIP to FILE instead of unpacking it")
    download.set_defaults(func=handle_download)

    lineage = sub.add_parser(
        "lineage",
        help="Show the versions a deployment was made from, back to the one a user deployed",
        description=(
            "Show the path from a deployment back to the version a user deployed, nearest first. "
            "Each step names its version and how it was made: uploaded, optimized by a run from one "
            "of its candidates, or redeployed with overrides."
        ),
    )
    lineage.add_argument("id", help="The deployment's d_ id")
    lineage.add_argument("--text", action="store_true", help="Render for a person instead of printing JSON")
    lineage.set_defaults(func=handle_lineage)

    diff = sub.add_parser(
        "diff",
        help="Show what differs between two deployments of one program",
        description=(
            "Compare two versions of one program: each component's instructions, demos and code, the "
            "interface, the MCP tools, the model and sampling, the kernel, and the uploaded source files. "
            "Two versions that run the same program state have the same state hash."
        ),
    )
    diff.add_argument("a", help="A deployment's d_ id")
    diff.add_argument("b", help="The d_ id of another deployment of the same program")
    diff.add_argument("--text", action="store_true", help="Render for a person instead of printing JSON")
    diff.set_defaults(func=handle_diff)

    archive = sub.add_parser(
        "archive",
        help="Archive a deployment: it leaves its program's list and takes no new runs, evals or optimizations",
        description=(
            "Archive a deployment. It leaves its program's list and takes no new runs, evals, optimizations "
            "or tags until it is unarchived. Its traces, runs, eval history and lineage stay. A deployment a tag "
            "points at, or one an eval or optimization is running on, cannot be archived. "
            "`cmpnd deployments list --archived` lists the archived ones."
        ),
    )
    archive.add_argument("id", help="The deployment's d_ id")
    archive.set_defaults(func=handle_archive)

    unarchive = sub.add_parser(
        "unarchive",
        help="Return an archived deployment to its program's list, where it takes work again",
    )
    unarchive.add_argument("id", help="The deployment's d_ id")
    unarchive.set_defaults(func=handle_unarchive)


def handle_list(client: api_client.ApiClient, args: Any) -> Any:
    # The list pages by cursor: --limit is the page's size and --cursor the
    # next_cursor of the page before. The deprecated --offset and --page still
    # read a page by number.
    params: dict[str, str] = pagination.cursor_wire(args, size_field="per_page", as_str=True)
    if args.status:
        params["status"] = args.status
    if args.since:
        params["since"] = args.since
    params.update(program_params(args))
    archived = getattr(args, "archived", False)
    if archived:
        params["archived"] = "true"
    if getattr(args, "order_by", None):
        params["order_by"] = args.order_by
    if getattr(args, "order", None):
        params["order_direction"] = args.order
    answer = client.get("/api/v1/deployments", params=params)
    # A server that predates archiving ignores the filter and lists live deployments.
    if archived and isinstance(answer, dict) and answer.get("archived") is not True:
        raise api_client.CliError(
            "this server does not support archived deployments, so it listed the live ones. "
            "Upgrade it to use --archived."
        )
    return answer


def handle_archive(client: api_client.ApiClient, args: Any) -> Any:
    """Archive one deployment. Serve's refusal names the tags or the run that block it."""
    archived = client.post(f"/api/v1/deployments/{args.id}/archive")
    print(f"Archived {archived.get('deployment_id', args.id)}", file=sys.stderr)
    return archived


def handle_unarchive(client: api_client.ApiClient, args: Any) -> Any:
    """Return one archived deployment to its program's list."""
    restored = client.post(f"/api/v1/deployments/{args.id}/unarchive")
    print(f"Unarchived {restored.get('deployment_id', args.id)}", file=sys.stderr)
    return restored


def handle_show(client: api_client.ApiClient, args: Any) -> Any:
    answer = client.get(f"/api/v1/deployments/{args.id}")
    if getattr(args, "state", False) and isinstance(answer, dict):
        answer["program_state"] = client.get(f"/api/v1/deployments/{args.id}/state")
    return answer


def handle_diff(client: api_client.ApiClient, args: Any) -> Any:
    """What differs between two deployments of one program."""
    answer = client.get(f"/api/v1/deployments/{args.a}/diff", params={"other": args.b})
    if not getattr(args, "text", False):
        return answer
    print(render_diff(answer))
    return None


def _short_hash(value: Any) -> str:
    text = str(value or "")
    return text[: len("sha256:") + 12] if text.startswith("sha256:") else text


def _binding_line(b: dict[str, Any]) -> str:
    parts = [str(b.get("model") or "")]
    for key in ("protocol", "wire", "credential"):
        if b.get(key):
            parts.append(f"{key} {b[key]}")
    return ", ".join(p for p in parts if p)


def _model_of(side: Any) -> str:
    bindings = side if isinstance(side, list) else []
    return ", ".join(str(b.get("model") or "") for b in bindings if isinstance(b, dict))


def render_diff(answer: Any) -> str:
    """One line when two deployments are the same in every section; else the parts
    that differ, with each changed instruction or code as a unified diff."""
    if not isinstance(answer, dict):
        return str(answer)
    a, b = answer.get("a", "A"), answer.get("b", "B")
    state = answer.get("state_hash") or {}
    kernel = answer.get("kernel") or {}
    bindings = answer.get("bindings") or {}
    short = _short_hash(state.get("a"))
    if answer.get("same"):
        line = (kernel.get("a") or {}).get("line", "")
        return f"{a} and {b} are the same: state {short}, model {_model_of(bindings.get('a'))}, kernel line {line}."
    lines: list[str] = []
    if answer.get("same_program"):
        lines.append(f"{a} and {b} run the same program (state {short}).")
    elif not answer.get("components_known"):
        ps = answer.get("program_state") or {}
        lines.append(
            f"{a} and {b} cannot be compared component by component: "
            f"{a} is {(ps.get('a') or {}).get('outcome')}, {b} is {(ps.get('b') or {}).get('outcome')}."
        )
    else:
        lines.append(f"{a} and {b} run different programs (state {short} → {_short_hash(state.get('b'))}).")
    for comp in answer.get("components") or []:
        if comp.get("same"):
            continue
        name = comp.get("name")
        ca, cb = comp.get("a"), comp.get("b")
        if ca is None or cb is None:
            lines.append(f"Component {name}: only in {a if cb is None else b}")
            continue
        for key, label in (("instructions", "instructions"), ("module_src", "code")):
            old, new = str(ca.get(key) or ""), str(cb.get(key) or "")
            if old != new:
                lines.append(f"Component {name}, {label}:")
                lines.extend(
                    difflib.unified_diff(
                        old.splitlines(), new.splitlines(), fromfile=f"{a}", tofile=f"{b}", lineterm=""
                    )
                )
        demos_a, demos_b = ca.get("demos") or [], cb.get("demos") or []
        if demos_a != demos_b:
            # Compare in order, so a reordering or a changed duplicate shows too.
            lines.append(f"Component {name}, demos: {len(demos_a)} → {len(demos_b)}")
            old_demos = [json.dumps(d, ensure_ascii=False, sort_keys=True) for d in demos_a]
            new_demos = [json.dumps(d, ensure_ascii=False, sort_keys=True) for d in demos_b]
            for line in difflib.ndiff(old_demos, new_demos):
                if line.startswith(("- ", "+ ")):
                    lines.append(f"  {line}")
        if ca.get("fields") != cb.get("fields"):
            lines.append(f"Component {name}, field prefixes or descriptions differ")
    if not (answer.get("interface") or {}).get("same", True):
        lines.append("Interface differs: run without --text to see both")
    if not (answer.get("tools") or {}).get("same", True):
        lines.append("MCP tools differ: run without --text to see both")
    if not bindings.get("same", True):
        side_a = [x for x in bindings.get("a") or [] if isinstance(x, dict)]
        side_b = [x for x in bindings.get("b") or [] if isinstance(x, dict)]
        for ba, bb in zip(side_a, side_b, strict=False):
            if _binding_line(ba) != _binding_line(bb):
                lines.append(f"Model: {_binding_line(ba)} → {_binding_line(bb)}")
            if ba.get("sampling") != bb.get("sampling"):
                lines.append(f"Sampling: {json.dumps(ba.get('sampling'))} → {json.dumps(bb.get('sampling'))}")
        if len(side_a) != len(side_b):
            lines.append(f"Bindings: {len(side_a)} → {len(side_b)}")
    if not kernel.get("same", True):
        ka, kb = kernel.get("a") or {}, kernel.get("b") or {}
        old_kernel = f"{ka.get('line')} {ka.get('kernel_digest', '')}".rstrip()
        new_kernel = f"{kb.get('line')} {kb.get('kernel_digest', '')}".rstrip()
        lines.append(f"Kernel: {old_kernel} → {new_kernel}")
    source = answer.get("source") or {}
    if not source.get("same", True):
        ma = {m["path"]: m["sha256"] for m in (source.get("a") or {}).get("members") or []}
        mb = {m["path"]: m["sha256"] for m in (source.get("b") or {}).get("members") or []}
        for path in sorted(set(ma) | set(mb)):
            if path not in mb:
                lines.append(f"Source {path}: only in {a}")
            elif path not in ma:
                lines.append(f"Source {path}: only in {b}")
            elif ma[path] != mb[path]:
                lines.append(f"Source {path}: changed")
    return "\n".join(lines)


def handle_redeploy(client: api_client.ApiClient, args: Any) -> None:
    """Deploy the version ``args.id`` names again on the line ``--dspy`` names.

    The new version's id goes to stdout. No tag moves, so the hint says how to point
    one at the new version once it works.
    """
    from ... import deployment, versions
    from . import top

    try:
        target = versions.parse_target(args.id)
    except ValueError as exc:
        raise api_client.CliError(str(exc)) from exc
    line = top.kernel_line_for_dspy(client, args.dspy)
    source = versions.resolve_version(client, target) if isinstance(target, versions.ProgramAddress) else target
    try:
        deployed = deployment.redeploy(source, line, top.sdk_config(client), timeout=args.timeout)
    except ValueError as exc:
        raise api_client.CliError(str(exc)) from exc
    new_id = deployed.deployment_id
    print(new_id)
    if isinstance(target, versions.ProgramAddress):
        top.say_how_to_promote(client, target.name, new_id, tag=target.tag)
    else:
        print(
            f"No tag moved. Point one at it with `cmpnd programs tag <program> <tag> {new_id}`.",
            file=sys.stderr,
        )


def handle_run(client: api_client.ApiClient, args: Any) -> Any:
    try:
        body = json.loads(args.body)
    except json.JSONDecodeError as exc:
        raise api_client.CliError(f"Invalid JSON for run body: {exc}")
    try:
        from ... import versions

        try:
            target = versions.parse_target(args.id)
        except ValueError as exc:
            raise api_client.CliError(str(exc)) from exc
        accepted, output = submit_cli_run(
            client,
            target,
            body,
            timeout=getattr(args, "timeout", None),
            asynchronous=getattr(args, "asynchronous", False),
            labels=getattr(args, "labels", None),
        )
    except (api_client.CliError, RuntimeError, TimeoutError) as exc:
        print(json.dumps({"deployment_run_id": getattr(exc, "_cmpnd_deployment_run_id", None), "error": str(exc)}))
        raise
    if getattr(args, "asynchronous", False):
        return accepted
    if accepted["status"] == "failed":
        print(json.dumps(accepted, indent=2))
        raise _failed(accepted)
    if output is None:
        print("null")
    return output


def _failed(run: dict[str, Any]) -> api_client.CliError:
    return api_client.CliError(deployment_runs.failure_summary(run), deployment_run_id=run.get("deployment_run_id"))


def local_budget(client: api_client.ApiClient, timeout: float | None) -> float | None:
    """The run verbs' local deadline: ``--timeout``, else the configured HTTP timeout."""
    budget = client.configured_timeout() if timeout is None else timeout
    try:
        return deployment_runs._deadline(budget)
    except TypeError as exc:
        raise api_client.CliError(f"--timeout or CMPND_HTTP_TIMEOUT: {exc}") from exc


def run_body(body: object, labels: list[tuple[str, str]] | None = None) -> dict[str, Any]:
    """Normalize a CLI run body into the one submission shape.

    A flat object holds the program inputs, with `program_name`, `lm`,
    `metadata`, `tags` and `labels` lifted beside them. A nested object carries the inputs
    under `inputs` and only those keys beside it. ``labels`` are the ``--label``
    pairs, which stand in for a ``labels`` key the body then must not hold.
    """
    if not isinstance(body, dict):
        raise api_client.CliError("Run body must be a JSON object")
    fields = dict(body)
    if labels:
        if "labels" in fields:
            raise api_client.CliError("labels are given both in the run body and with --label: name them in one place")
        try:
            folded = trace_labels.validate(label_args.fold(labels), argument="--label")
        except ValueError as exc:
            raise api_client.CliError(str(exc)) from exc
        fields["labels"] = trace_labels.to_wire(folded)
    owned = sorted(key for key in fields if key in deployment_runs.SERVE_OWNED_KEYS)
    if owned:
        raise api_client.CliError(f"{', '.join(owned)} is reserved for serve and cannot appear in a run body")
    beside = {key: fields.pop(key) for key in ("program_name", "lm", "metadata", "tags", "labels") if key in fields}
    if "inputs" in fields:
        inputs = fields.pop("inputs")
        if fields:
            raise api_client.CliError(f"When the run body has inputs, {', '.join(sorted(fields))} must be inside it")
        if not isinstance(inputs, dict):
            raise api_client.CliError("inputs must be a JSON object")
        hoist = False
    else:
        inputs = fields
        hoist = True
    try:
        return deployment_runs.run_request_body(inputs, hoist_selectors=hoist, **beside)
    except (TypeError, ValueError) as exc:
        raise api_client.CliError(str(exc)) from exc


def submit_cli_run(
    client: api_client.ApiClient,
    target: Any,
    body: object,
    *,
    timeout: float | None,
    asynchronous: bool,
    labels: list[tuple[str, str]] | None = None,
) -> tuple[dict[str, Any], Any]:
    """Share one POST and one result interpretation across the CLI run verbs.

    ``target`` is a deployment id or a ``cmpnd.versions.ProgramAddress``, whose
    run route serve resolves when it accepts the run. ``labels`` are the
    ``--label`` pairs.
    """
    from ... import versions

    request = run_body(body, labels)
    deadline = local_budget(client, timeout)
    run_id: str | None = None
    deployment_id = str(target)
    path = None
    if isinstance(target, versions.ProgramAddress):
        # A lookup the address needs spends the run's budget, not the client's own timeout.
        lookups = api_client.ApiClient(
            client._api_key, client.endpoints, timeout=deployment_runs.lookup_timeout(deadline)
        )
        path = versions.run_path(lookups, target)
    try:
        with deployment_runs._RunClient(client.endpoints, client._api_key) as runs:
            accepted = runs.submit(deployment_id, request, deadline, wait=not asynchronous, path=path)
            accepted_id: str = accepted["deployment_run_id"]
            run_id = accepted_id
            print(f"Deployment run: {accepted_id}", file=sys.stderr)
            if asynchronous:
                return accepted, None
            # The trace streams while the run runs, so it is named on the first read
            # that names it rather than at settlement.
            runs.on_trace = _print_trace
            settled = runs.wait(accepted_id, deadline, accepted)
    except KeyboardInterrupt:
        deployment_runs.report_interrupt(deployment_id, run_id)
        raise
    except httpx.HTTPStatusError as exc:
        raise _http_refusal(exc) from exc
    if settled["status"] == "failed":
        return settled, None
    result = settled.get("result")
    if not isinstance(result, dict) or "output" not in result:
        raise api_client.CliError(f"Deployment run {run_id} returned no output", deployment_run_id=run_id)
    return settled, result["output"]


def _print_trace(trace_id: str) -> None:
    """Name a run's trace on stderr, where `--json` keeps it off the program's output."""
    print(f"Trace: {trace_id}", file=sys.stderr)


def _http_refusal(exc: httpx.HTTPStatusError) -> api_client.CliError:
    return api_client.CliError(
        str(exc),
        status_code=exc.response.status_code,
        deployment_run_id=getattr(exc, "_cmpnd_deployment_run_id", None),
        error_code=getattr(exc, "error_code", None),
        detail=_http._json_object(exc.response),
        remedy=getattr(exc, "remedy", None),
    )


def handle_runs_list(client: api_client.ApiClient, args: Any) -> Any:
    if args.limit < 1 or args.limit > 100:
        raise api_client.CliError("--limit must be between 1 and 100")
    if args.offset < 0:
        raise api_client.CliError("--offset must be 0 or more")
    path = f"/api/v1/deployments/{args.deployment}/runs" if args.deployment else "/api/v1/deployments/runs"
    if args.cursor is not None:
        if args.offset:
            raise api_client.CliError("page with --offset or --cursor, not both")
        params = {"limit": str(args.limit), "cursor": args.cursor}
    else:
        params = pagination.wire(args, "limit_offset", as_str=True)
    for key in ("status", "result_available", "accepted_after", "accepted_before"):
        value = getattr(args, key)
        if value is not None:
            params[key] = value
    body = client.get(path, params=params)
    if args.offset and isinstance(body, dict) and "offset" not in body:
        raise api_client.CliError(deployment_runs.OFFSET_UNSUPPORTED)
    return body


def handle_runs_show(client: api_client.ApiClient, args: Any) -> Any:
    return client.get(f"/api/v1/deployments/runs/{args.id}")


def _read_answer(client: api_client.ApiClient, args: Any, *, result_only: bool) -> dict[str, Any]:
    deadline = local_budget(client, getattr(args, "timeout", None))
    try:
        with deployment_runs._RunClient(client.endpoints, client._api_key) as runs:
            return runs.result(args.id, deadline) if result_only else runs.wait(args.id, deadline)
    except KeyboardInterrupt:
        deployment_runs.report_interrupt(None, args.id)
        raise
    except httpx.HTTPStatusError as exc:
        raise _http_refusal(exc) from exc


def handle_runs_result(client: api_client.ApiClient, args: Any) -> Any:
    result = _read_answer(client, args, result_only=True)
    if "error" in result:
        print(json.dumps(result, indent=2), file=sys.stdout)
        raise _failed({"deployment_run_id": args.id, "result": result})
    return result


def handle_runs_wait(client: api_client.ApiClient, args: Any) -> Any:
    settled = _read_answer(client, args, result_only=False)
    if settled["status"] == "failed":
        print(json.dumps(settled, indent=2), file=sys.stdout)
        raise _failed(settled)
    return settled


def handle_runs_cancel(client: api_client.ApiClient, args: Any) -> Any:
    """Return the pending or final header without fetching the result."""
    return client.post(f"/api/v1/deployments/runs/{args.id}/cancel")


def handle_download(client: api_client.ApiClient, args: Any) -> dict[str, str]:
    """Download a deployment as files that run outside cmpnd, and say where they landed."""
    from . import top

    target = top.download_deployment(client, args.id, args.dir, args.zip)
    return {"path": str(target), "format": "zip" if args.zip else "directory"}


def handle_lineage(client: api_client.ApiClient, args: Any) -> Any:
    """The path from a deployment back to the version a user deployed."""
    answer = client.get(f"/api/v1/deployments/{args.id}/lineage")
    if not getattr(args, "text", False):
        return answer
    print(render_lineage(answer))
    return None


def render_lineage(answer: Any) -> str:
    """One line per version, nearest first: the version, how it was made, and for an
    optimization the run and the candidate of that run it runs."""
    steps = answer.get("lineage", []) if isinstance(answer, dict) else []
    width = max((len(str(step.get("deployment_id") or "")) for step in steps), default=0)
    lines = []
    for i, step in enumerate(steps):
        made = step.get("made_by")
        if made == "optimization":
            run = step.get("optimization_run_id")
            how = f"optimized by {run}" if run else "optimized"
            index = step.get("candidate_index")
            if index is not None:
                how += " from the seed" if index == 0 else f" from candidate {index}"
            score = step.get("candidate_score")
            if score is not None:
                how += f", val {score:.3f}"
        elif made == "redeploy":
            how = "redeployed"
        else:
            how = "uploaded"
        if i + 1 == len(steps) and made != "upload" and step.get("parent_deployment_id") is None:
            how += " (the version it was made from was deleted)"
        here = "this version  " if i == 0 else " " * 14
        created = str(step.get("created_at") or "")[:16].replace("T", " ")
        lines.append(f"{str(step.get('deployment_id') or ''):<{width}}  {here}{how}  {created}".rstrip())
    return "\n".join(lines)


def handle_openapi(client: api_client.ApiClient, args: Any) -> None:
    """Write the deployment's OpenAPI document to stdout.

    This is the schema-discovery step before a caller can invoke the URL
    `cmpnd ps` prints. The route answers YAML, so the document goes straight to
    stdout instead of being returned: the CLI JSON-encodes whatever a handler
    hands back, which would wrap the whole spec in one quoted string and make
    `cmpnd deployments openapi <id> > openapi.yaml` write a file no spec reader
    can open.
    """
    print(client.get_text(f"/api/v1/deployments/{args.id}/openapi").rstrip("\n"))

"""Evals commands."""

from __future__ import annotations

import sys
from argparse import ArgumentParser, _SubParsersAction
from pathlib import Path
from typing import Any

from .. import api_client, costs, deprecation, pagination, views
from . import programs


def _add_list_args(p: ArgumentParser) -> None:
    p.add_argument(
        "--program",
        dest="program_name",
        metavar="NAME",
        type=programs.program_slot,
        help="Only the runs of the program whose current name is NAME",
    )
    p.add_argument(
        "--module",
        dest="module_class",
        metavar="CLASS",
        help="Only the runs that evaluated this module class, matched exactly (e.g. ReAct)",
    )
    p.add_argument("--metric", dest="metric_name", help="Filter by metric name")
    p.add_argument("--status", help="Filter by status (running, completed, failed, cancelled)")
    pagination.add_args(p, with_page_aliases=True, default_limit=50)


def _add_source_options(parser: ArgumentParser) -> None:
    from . import top

    top._add_source_options(parser)


def register(subparsers: _SubParsersAction[ArgumentParser]) -> None:
    parser = subparsers.add_parser("evals", help="Browse evaluation runs")
    sub = parser.add_subparsers(dest="action")

    lst = sub.add_parser("list", help="List eval runs, newest first")
    _add_list_args(lst)
    lst.set_defaults(func=handle_list)

    deprecation.alias(sub, "search", "list", func=handle_list, configure=_add_list_args)

    show = sub.add_parser("show", help="Show eval run detail")
    show.add_argument("id", help="Eval run ID (ev_...)")
    views.add_text_flag(show)
    show.set_defaults(func=handle_show)

    push = sub.add_parser(
        "push",
        help="Push a dspy.Evaluate file to a program as a named eval",
        description=(
            "Stage a file that binds one module-level dspy.Evaluate and push its devset, its metric and "
            "the judges the metric spends. `-` reads the file from stdin. A module-level `lms` dict "
            "declares named judges, and dspy.settings.lm is recorded as judge-lm. Pushing a name again "
            "replaces an eval that never received its bundle."
        ),
    )
    push.add_argument("source", help="Python file binding one dspy.Evaluate, or - for stdin")
    push.add_argument("program_name", metavar="PROGRAM", type=programs.program_slot, help="Program name or p_ id")
    push.add_argument("--name", required=True, help="The eval's name under the program")
    _add_source_options(push)
    from . import top

    push.add_argument(
        "--lm-provider",
        dest="lm_provider",
        metavar="BINDING=NAME",
        type=top._lm_provider_arg,
        action="append",
        default=None,
        help="The provider one judge of the file's `lms` spends, as judge=typesafe. The eval records it, so "
        "every run spends that provider. Repeat it for each judge",
    )
    push.set_defaults(func=handle_push)

    pushed = sub.add_parser(
        "pushed",
        help="List the evals pushed to a program",
        description=(
            "List the ready evals of a program with each eval's id, example count and judges. "
            "`cmpnd evals run` takes one of these names. `cmpnd evals list` lists eval runs instead."
        ),
    )
    pushed.add_argument("program_name", metavar="PROGRAM", type=programs.program_slot, help="Program name or p_ id")
    views.add_text_flag(pushed)
    pushed.set_defaults(func=handle_pushed)

    run = sub.add_parser(
        "run",
        help="Run a pushed eval on one deployment of its program",
        description="Run a pushed eval on one deployment of its program. `cmpnd evals pushed PROGRAM` lists its evals.",
    )
    run.add_argument("program_name", metavar="PROGRAM", type=programs.program_slot, help="Program name or p_ id")
    run.add_argument("eval_name", metavar="EVAL", help="Name of the pushed eval, from `cmpnd evals pushed PROGRAM`")
    which = run.add_mutually_exclusive_group(required=True)
    which.add_argument("--deployment", metavar="D_ID", help="The deployment (d_...) to score")
    which.add_argument("--tag", help="The tag whose version to score")
    run.set_defaults(func=handle_run)

    cancel = sub.add_parser("cancel", help="Cancel a running or queued eval run")
    cancel.add_argument("id", help="Eval run ID")
    cancel.set_defaults(func=handle_cancel)

    # Recording an eval run is deliberately not a command. `POST /evals` and
    # `PATCH /evals/{id}` are the two halves of one handshake the SDK runs
    # around dspy's evaluate: the start mints the id and files a `running`
    # header, the finish supersedes it with the whole record and its examples.
    # The id lives in memory between them, so neither half stands alone — a
    # start with no finish leaves a run `running` forever, and a finish from
    # here replaces what the SDK recorded, examples included. Use the SDK to
    # record an eval; these commands read what it recorded.

    delete = sub.add_parser("delete", help="Delete an eval run and its examples")
    delete.add_argument("id", help="Eval run ID (ev_...)")
    delete.set_defaults(func=handle_delete)

    examples = sub.add_parser("examples", help="List an eval run's per-example rows")
    examples.add_argument("id", help="Eval run ID (ev_...)")
    pagination.add_args(examples, with_page_aliases=False, default_limit=100)
    examples.set_defaults(func=handle_examples)

    # `evals compare` is deliberately absent. The route requires a
    # `dataset_hash`, and no eval read returns one: neither the list nor the
    # detail projection carries it, and nor does the compare response itself.
    # The only surface that emits one is `programs evals`, so the command
    # would ship with a required argument its own noun cannot produce. It goes
    # in once the projection carries the hash.


def handle_list(client: api_client.ApiClient, args: Any) -> Any:
    # This route paginates by page/page_size; the shared helper maps the
    # user-facing --limit/--offset onto that pair. `--metric` posts metric — an
    # unread key raises no error on either side of the wire, so the mapping
    # below is what actually applies the filter.
    body: dict[str, Any] = pagination.wire(args, "page_size")
    for attr, key in [
        ("program_name", "program_name"),
        ("module_class", "module_class"),
        ("metric_name", "metric"),
        ("status", "status"),
    ]:
        val = getattr(args, attr, None)
        if val is not None:
            body[key] = val
    return client.post("/api/v1/evals/search", json=body)


def handle_show(client: api_client.ApiClient, args: Any) -> Any:
    payload = client.get(f"/api/v1/evals/{args.id}")
    if getattr(args, "text", False):
        run = payload if isinstance(payload, dict) else {}
        print(f"{run.get('eval_run_id') or ''}  {run.get('status') or ''}  {run.get('program_name') or '-'}")
        print(f"Score: {run.get('score') or '-'}")
        print(f"Cost: {costs.describe(run.get('derived_total_cost'))}")
        return None
    return payload


def handle_delete(client: api_client.ApiClient, args: Any) -> Any:
    # 204 No Content -> delete() returns None; synthesize a confirmation.
    client.delete(f"/api/v1/evals/{args.id}")
    return {"deleted": args.id}


def handle_examples(client: api_client.ApiClient, args: Any) -> Any:
    params = pagination.wire(args, "limit_offset", as_str=True)
    return client.get(f"/api/v1/evals/{args.id}/examples", params=params)


def handle_push(client: api_client.ApiClient, args: Any) -> Any:
    """Stage the file in an isolated import, then create the eval and upload its bundle."""
    from ... import _http, authored, program_evals

    program_id, _ = programs.resolve(client, args.program_name)
    providers = _judge_providers(client, getattr(args, "lm_provider", None) or [])
    try:
        if args.source == "-":
            prepared = authored.prepare_eval_stdin(
                sys.stdin.buffer.read(), api_key=client._api_key, endpoint=client._endpoint
            )
        else:
            prepared = authored.prepare_eval_file(
                Path(args.source),
                source_root=Path(args.source_root) if args.source_root else None,
                includes=[Path(item) for item in args.include],
                api_key=client._api_key,
                endpoint=client._endpoint,
            )
        facts = prepared.facts
        judges = _with_providers(facts.judges, providers)
        pushed = program_evals.publish(
            _http.ApiClient(client._api_key, client._endpoint),
            program_id,
            args.name,
            bundle=prepared.eval_bundle,
            example_count=facts.example_count,
            input_fields=facts.input_fields,
            label_fields=facts.label_fields,
            judges=judges,
            failure_score=facts.failure_score,
            api_key=client._api_key,
            endpoint=client._endpoint,
        )
    except (OSError, ValueError) as exc:
        raise api_client.CliError(str(exc)) from exc
    return {
        "id": pushed.id,
        "name": pushed.name,
        "example_count": pushed.example_count,
        "judges": pushed.judges,
    }


def _judge_providers(client: api_client.ApiClient, pairs: list[tuple[str, str]]) -> dict[str, str]:
    """The provider name each ``--lm-provider`` judge spends, looked up before the file is staged."""
    from . import top

    lookup = top._ProviderLookup(client)
    found: dict[str, str] = {}
    for binding, name in pairs:
        if binding in found:
            raise api_client.CliError(
                f"--lm-provider names the judge {binding!r} more than once. Give each judge one provider."
            )
        found[binding] = lookup(f"--lm-provider {binding}={name}", name).name
    return found


def _with_providers(judges: dict[str, Any], providers: dict[str, str]) -> dict[str, Any]:
    """``judges`` with each named judge recording the provider it spends."""
    unknown = sorted(set(providers) - set(judges))
    if unknown:
        raise api_client.CliError(
            f"--lm-provider names {', '.join(unknown)}, which the eval file declares no judge for. "
            f"Its judges are {', '.join(sorted(judges)) or 'none'}."
        )
    return {
        binding: {**entry, "credential": providers[binding]} if binding in providers else entry
        for binding, entry in judges.items()
    }


def handle_pushed(client: api_client.ApiClient, args: Any) -> Any:
    """The program's ready evals, as ``Client.list_evals`` returns them."""
    import dataclasses

    from ... import _http, program_evals
    from . import top

    program_id, _ = programs.resolve(client, args.program_name)
    found = program_evals.list_evals(_http.ApiClient(client._api_key, client._endpoint), program_id)
    rows = [dataclasses.asdict(each) for each in found]
    if not getattr(args, "text", False):
        return rows
    if not rows:
        push = top.hint_evals("push", "FILE", args.program_name, "--name", "NAME")
        print(f"{args.program_name} has no pushed evals. Push one with `{push}`.")
        return None
    width = max(len(row["name"]) for row in rows)
    for row in rows:
        judges = ", ".join(
            f"{binding} {judge.get('model', '')}".rstrip() for binding, judge in sorted(row["judges"].items())
        )
        print(f"{row['name'].ljust(width)}  {row['id']}  {row['example_count']} examples  judges: {judges or 'none'}")
    # `evals run` resolves a tag only under a program name, so a program given by id
    # names a version by its d_ id.
    version = ("--deployment", "D_ID") if args.program_name.lower().startswith("p_") else ("--tag", "TAG")
    print(f"Run one with `{top.hint_evals('run', args.program_name, 'EVAL', *version)}`.")
    return None


def handle_run(client: api_client.ApiClient, args: Any) -> Any:
    """Start the eval on the deployment ``--deployment`` names or ``--tag`` resolves to."""
    from ... import _http, program_evals, versions

    api = _http.ApiClient(client._api_key, client._endpoint)
    program_id, _ = programs.resolve(client, args.program_name)
    if args.deployment is not None:
        if not args.deployment.startswith("d_"):
            raise api_client.CliError(f"--deployment takes a d_ id, not {args.deployment!r}. Use --tag for a tag.")
        deployment_id = args.deployment
    else:
        if args.program_name.lower().startswith("p_"):
            raise api_client.CliError("--tag resolves under a program name. Pass the name, or use --deployment.")
        deployment_id = versions.resolve_version(api, versions.ProgramAddress(name=args.program_name, tag=args.tag))
    try:
        started = program_evals.run(api, deployment_id, args.eval_name, program_id, args.program_name)
    except program_evals.DeploymentOfAnotherProgram as exc:
        raise api_client.CliError(str(exc)) from None
    return {"eval_run_id": started.id, "status": started.status, "deployment_id": deployment_id}


def handle_cancel(client: api_client.ApiClient, args: Any) -> Any:
    """Cancel a waiting or running eval run and return its id and status, `cancelled`.

    A run already cancelled answers the same. A run that already completed or
    failed is refused with `eval_run_settled`, naming its status, and keeps it.
    An id the org has no run for is refused with `eval_run_not_found`.
    """
    return client.post(f"/api/v1/eval-runs/{args.id}/cancel")

"""Assessments commands.

An assessment is a person's judgement of a trace: an up/down/neutral
conclusion, a prose body, and annotations. An annotation attaches a note to a
typed target, given as ``--annotate KIND REF NOTE``. KIND is ``span`` (REF is a
span id) or ``output`` (REF is an RFC 6901 JSON pointer such as /trends/2). See
the assessments API.
"""

from __future__ import annotations

from argparse import ArgumentParser, _SubParsersAction
from typing import Any

from .. import api_client, pagination

# The annotation kinds --annotate accepts; sent through to the wire unchanged.
_ANNOTATION_KINDS = {"span", "output"}


def register(subparsers: _SubParsersAction[ArgumentParser]) -> None:
    parser = subparsers.add_parser("assessments", help="Record and read judgements of traces")
    sub = parser.add_subparsers(dest="action")

    create = sub.add_parser("create", help="Record a judgement of a trace")
    create.add_argument("trace_id", help="The trace to assess (its SDK trace id)")
    conclusion = create.add_mutually_exclusive_group()
    conclusion.add_argument(
        "--up", dest="conclusion", action="store_const", const="up", help="Affirm the trace's output"
    )
    conclusion.add_argument(
        "--down", dest="conclusion", action="store_const", const="down", help="Dispute the trace's output"
    )
    conclusion.add_argument(
        "--neutral",
        dest="conclusion",
        action="store_const",
        const="neutral",
        help="Neither affirm nor dispute (the default when no conclusion is given)",
    )
    create.set_defaults(conclusion="neutral")
    create.add_argument("-m", "--message", dest="body", help="The prose body of the judgement")
    create.add_argument(
        "--annotate",
        dest="annotations",
        action="append",
        nargs=3,
        metavar=("KIND", "REF", "NOTE"),
        help="Attach a note to a target: KIND is 'span' (REF is a span id) or "
        "'output' (REF is an RFC 6901 JSON pointer like /trends/2). Repeat for multiple.",
    )
    create.set_defaults(func=handle_create)

    ls = sub.add_parser("list", help="List assessments by program or by trace")
    scope = ls.add_mutually_exclusive_group(required=True)
    scope.add_argument(
        "program",
        nargs="?",
        metavar="PROGRAM",
        help="Program name or p_ id",
    )
    scope.add_argument("--trace", dest="trace_id", metavar="TRACE_ID", help="A single trace's assessments")
    pagination.add_args(ls, with_page_aliases=False, default_limit=50)
    ls.set_defaults(func=handle_list)

    show = sub.add_parser("show", help="Show one assessment with its annotations")
    show.add_argument("id", help="Assessment id")
    show.set_defaults(func=handle_show)

    delete = sub.add_parser("delete", help="Delete one assessment")
    delete.add_argument("id", help="Assessment id")
    delete.set_defaults(func=handle_delete)


def handle_create(client: api_client.ApiClient, args: Any) -> Any:
    body: dict[str, Any] = {"trace_id": args.trace_id, "conclusion": args.conclusion}
    if args.body:
        body["body"] = args.body
    annotations: list[dict[str, str]] = []
    for kind, ref, note in args.annotations or []:
        if kind not in _ANNOTATION_KINDS:
            raise api_client.CliError(
                f"--annotate KIND must be one of: {', '.join(sorted(_ANNOTATION_KINDS))} (got {kind!r})"
            )
        annotations.append({"kind": kind, "ref": ref, "note": note})
    if annotations:
        body["annotations"] = annotations
    return client.post("/api/v1/assessments", json=body)


def handle_list(client: api_client.ApiClient, args: Any) -> Any:
    if args.trace_id:
        scope = {"trace_id": args.trace_id}
    else:
        from . import programs

        program_id, _ = programs.resolve(
            client, args.program, old_server_remedy="Upgrade the server to name a program."
        )
        scope = {"program": program_id}
    params = {**scope, **pagination.wire(args, "limit_offset", as_str=True)}
    return client.get("/api/v1/assessments", params=params)


def handle_show(client: api_client.ApiClient, args: Any) -> Any:
    return client.get(f"/api/v1/assessments/{args.id}")


def handle_delete(client: api_client.ApiClient, args: Any) -> Any:
    client.delete(f"/api/v1/assessments/{args.id}")
    return {"deleted": args.id}

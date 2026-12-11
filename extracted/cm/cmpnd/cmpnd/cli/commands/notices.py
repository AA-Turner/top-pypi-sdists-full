"""`cmpnd notices`: what happened to a program's deployments that its org has not seen.

A notice reports an eval run on a deployment that failed, an optimization or
redeploy that created a deployment, or a version its owner must deploy again.
Marking a notice seen clears it for everyone in the organization.
"""

from __future__ import annotations

from argparse import ArgumentParser, _SubParsersAction
from typing import Any

from .. import api_client
from . import programs

NOTICE_KINDS = ("eval_failed", "new_deployment", "redeploy_needed")


def register(subparsers: _SubParsersAction[ArgumentParser]) -> None:
    parser = subparsers.add_parser(
        "notices",
        help="List and clear the notices on a program's deployments: failed evals and new deployments",
    )
    sub = parser.add_subparsers(dest="action")

    ls = sub.add_parser("list", help="List a page of a program's open notices, newest first")
    ls.add_argument("program", type=programs.program_slot, help="The program, by its name or its p_ id")
    ls.add_argument("--deployment", metavar="D_ID", help="Only the notices on this deployment of the program")
    ls.add_argument("--kind", choices=NOTICE_KINDS, help="Only notices of this kind")
    ls.add_argument("--limit", type=int, help="Notices per page, 1 to 200 (default 50)")
    ls.add_argument("--cursor", help="The next_cursor of the previous page")
    ls.set_defaults(func=handle_list)

    seen = sub.add_parser(
        "mark-seen",
        help="Mark a notice seen, or every notice on a deployment, for everyone in your organization",
    )
    target = seen.add_mutually_exclusive_group(required=True)
    target.add_argument("id", nargs="?", help="The notice's dn_ id, from `cmpnd notices list`")
    target.add_argument("--deployment", metavar="D_ID", help="Mark every open notice on this deployment seen")
    seen.set_defaults(func=handle_mark_seen)


def handle_list(client: api_client.ApiClient, args: Any) -> Any:
    program_id, _ = programs.resolve(client, args.program)
    params = {"program_id": program_id}
    if args.deployment:
        params["deployment_id"] = args.deployment
    if args.kind:
        params["kind"] = args.kind
    if args.limit is not None:
        params["limit"] = str(args.limit)
    if args.cursor:
        params["cursor"] = args.cursor
    return client.get("/api/v1/notices", params=params)


def handle_mark_seen(client: api_client.ApiClient, args: Any) -> Any:
    if args.deployment:
        return client.post(f"/api/v1/deployments/{args.deployment}/notices/seen")
    return client.post(f"/api/v1/notices/{args.id}/seen")

"""Public shares: a trace or an optimization run anyone with its link may open.

``cmpnd traces share`` and ``cmpnd optimizations share`` publish one, and
``unshare`` withdraws it. ``cmpnd shares list`` lists what the organization
shares.
"""

from __future__ import annotations

from argparse import ArgumentParser, _SubParsersAction
from typing import Any, Literal

from .. import api_client

#: The kinds of resource a share publishes, as the share routes name them.
ShareKind = Literal["trace", "optimization"]

SHARE_KINDS: tuple[ShareKind, ...] = ("trace", "optimization")


def register(subparsers: _SubParsersAction[ArgumentParser]) -> None:
    parser = subparsers.add_parser("shares", help="List the traces and optimization runs your organization shares")
    sub = parser.add_subparsers(dest="action")

    ls = sub.add_parser(
        "list",
        help="List the organization's public shares, newest first, each with the link anyone may open",
    )
    ls.add_argument("--kind", choices=SHARE_KINDS, help="Only shares of this kind")
    ls.add_argument("--limit", type=int, default=50, help="Shares per page, 1 to 200 (default 50)")
    ls.add_argument("--cursor", help="The next_cursor of the previous page")
    ls.set_defaults(func=handle_list)


def handle_list(client: api_client.ApiClient, args: Any) -> Any:
    params = {"limit": str(args.limit)}
    if args.kind:
        params["kind"] = args.kind
    if args.cursor:
        params["cursor"] = args.cursor
    return client.get("/api/v1/shares", params=params)


def share(client: api_client.ApiClient, kind: ShareKind, resource_id: str) -> Any:
    """Publish a resource at its link and return its share, whose ``url`` is the link."""
    return client.put(f"/api/v1/shares/{kind}/{resource_id}")


def unshare(client: api_client.ApiClient, kind: ShareKind, resource_id: str) -> Any:
    """Withdraw the organization's share of a resource."""
    client.delete(f"/api/v1/shares/{kind}/{resource_id}")
    return {"unshared": resource_id}

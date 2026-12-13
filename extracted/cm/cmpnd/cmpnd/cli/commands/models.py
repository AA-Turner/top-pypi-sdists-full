"""`cmpnd models`: the models your org's traces called, with their usage.

`cmpnd models list` reads GET /api/v1/models: each model's raw name (the name
filters and traces take), the display name the org gave it, its calls, tokens,
latency sums and known cost in a window, how many models the org has called,
and their totals.
"""

from __future__ import annotations

from argparse import ArgumentParser, _SubParsersAction
from typing import Any

from .. import api_client

WINDOWS = ("all", "30d", "7d")
ORDERS = ("name", "calls", "prompt_tokens", "completion_tokens", "cost", "avg_latency", "tok_s", "last_seen")


def register(subparsers: _SubParsersAction[ArgumentParser]) -> None:
    parser = subparsers.add_parser("models", help="List the models your org's traces called, with their usage")
    sub = parser.add_subparsers(dest="action")

    ls = sub.add_parser(
        "list",
        help="List the org's models with their calls, tokens and known cost",
        description=(
            "Lists the models your org's traces called, most recently called first. `count` is how many "
            "models the org has called, and `totals` sum the calls, tokens and known cost of all of them, "
            "listed or not."
        ),
    )
    ls.add_argument("--window", choices=WINDOWS, help="all (lifetime, the default), 30d or 7d")
    ls.add_argument("--order-by", choices=ORDERS, help="The column to sort by (default last_seen)")
    ls.add_argument("--asc", action="store_true", help="Sort ascending (default descending)")
    ls.add_argument("--limit", type=int, help="Models to list, 1 to 500 (the server's default is 100)")
    ls.add_argument("--cursor", help="Continue from next_cursor with the same window and sort")
    ls.set_defaults(func=handle_list)


def handle_list(client: api_client.ApiClient, args: Any) -> Any:
    if args.limit is not None and not 1 <= args.limit <= 500:
        raise api_client.CliError("--limit must be between 1 and 500")
    params: dict[str, str] = {}
    if args.cursor:
        params["cursor"] = args.cursor
    if args.window:
        params["window"] = args.window
    if args.order_by:
        params["order_by"] = args.order_by
    if args.asc:
        params["order_direction"] = "asc"
    if args.limit is not None:
        params["limit"] = str(args.limit)
    return client.get("/api/v1/models", params=params)

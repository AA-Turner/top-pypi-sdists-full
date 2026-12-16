"""Shared pagination flags for the list commands.

Every list verb offers the same user-facing pair — ``--limit`` (max rows,
newest first) and ``--offset`` (skip this many) — so a reader writes
``--limit 3`` once and it means the same thing everywhere. The wire shape
each endpoint reads is not uniform, though: some routes paginate by
``page``/``page_size``, some by ``page``/``per_page``, and some already speak
``limit``/``offset``. This module owns that translation in one place, so the
flags unify without touching any server.

``--page`` / ``--per-page`` stay as deprecated aliases (they warn, then still
work) on the page-number endpoints that used to expose them, so existing
scripts keep running while users migrate.

A trace list and the optimization run list page by cursor instead
(:func:`add_cursor_args`): ``--cursor`` takes the ``next_cursor`` of the page
before, and ``--offset`` and ``--page`` are its deprecated spellings.
"""

from __future__ import annotations

from argparse import ArgumentParser
from typing import Any

from . import api_client, deprecation


def add_args(p: ArgumentParser, *, with_page_aliases: bool, default_limit: int) -> None:
    """Add ``--limit``/``--offset`` to a parser, plus the deprecated
    ``--per-page``/``--page`` aliases when ``with_page_aliases`` is set."""
    p.add_argument("--limit", type=int, default=default_limit, help="Max rows, newest first (default %(default)s)")
    p.add_argument("--offset", type=int, default=0, help="Skip this many rows (default 0)")
    if with_page_aliases:
        p.add_argument(
            "--per-page",
            dest="per_page",
            type=int,
            default=None,
            action=deprecation.DeprecatedFlag,
            replacement="--limit",
            help="deprecated; use --limit",
        )
        p.add_argument(
            "--page",
            dest="page",
            type=int,
            default=None,
            action=deprecation.DeprecatedFlag,
            replacement="--offset",
            help="deprecated; use --offset",
        )


def add_cursor_args(p: ArgumentParser, *, with_page_aliases: bool, default_limit: int) -> None:
    """Add ``--limit`` and ``--cursor`` to a cursor list's parser, with ``--offset``
    (and ``--page``/``--per-page`` when ``with_page_aliases`` is set) as deprecated
    spellings that warn and still read their page."""
    p.add_argument("--limit", type=int, default=default_limit, help="Max rows, newest first (default %(default)s)")
    p.add_argument(
        "--cursor",
        metavar="CURSOR",
        help="The next_cursor of the page before: read the page after it",
    )
    p.add_argument(
        "--offset",
        type=int,
        default=0,
        action=deprecation.DeprecatedFlag,
        replacement="--cursor",
        help="deprecated; use --cursor",
    )
    if with_page_aliases:
        p.add_argument(
            "--per-page",
            dest="per_page",
            type=int,
            default=None,
            action=deprecation.DeprecatedFlag,
            replacement="--limit",
            help="deprecated; use --limit",
        )
        p.add_argument(
            "--page",
            dest="page",
            type=int,
            default=None,
            action=deprecation.DeprecatedFlag,
            replacement="--cursor",
            help="deprecated; use --cursor",
        )


def cursor_wire(args: Any, *, size_field: str = "page_size", as_str: bool = False) -> dict[str, Any]:
    """The page a cursor list asks for: its size under ``size_field``
    (``page_size`` for trace search, ``per_page`` for optimization search and
    the deployments list), and the ``cursor`` that continues after the page
    before.

    A deprecated ``--offset`` or ``--page`` reads its page by number, as
    :func:`wire` maps it, and a ``--cursor`` beside one is refused. With
    ``as_str`` every value is a string, for GET query params.
    """
    cursor = getattr(args, "cursor", None)
    by_number = bool(getattr(args, "offset", 0)) or getattr(args, "page", None) is not None
    if cursor and by_number:
        raise api_client.CliError("--cursor continues after the page before: drop --offset and --page")
    if by_number:
        return wire(args, size_field, as_str=as_str)
    size = getattr(args, "per_page", None) or args.limit
    if size <= 0:
        raise api_client.CliError("--limit must be positive")
    return {size_field: str(size) if as_str else size, **({"cursor": cursor} if cursor else {})}


def wire(args: Any, style: str, *, as_str: bool = False) -> dict[str, Any]:
    """Resolve ``--limit``/``--offset`` (honoring the deprecated
    ``--page``/``--per-page`` path when either is set) and map to the native
    params of the given endpoint ``style``.

    - ``"limit_offset"`` → ``{"limit", "offset"}``.
    - ``"page_size"`` / ``"per_page"`` → page-number endpoints: the offset must
      be a whole multiple of the limit, since these routes address rows by page.

    With ``as_str`` every value is stringified, for GET query params.
    """
    page = getattr(args, "page", None)
    per_page = getattr(args, "per_page", None)
    if page is not None or per_page is not None:
        size = per_page if per_page is not None else args.limit
        page_num = page if page is not None else 1
        limit, offset = size, (page_num - 1) * size
    else:
        limit, offset = args.limit, args.offset

    if style == "limit_offset":
        params: dict[str, Any] = {"limit": limit, "offset": offset}
    elif style in ("page_size", "per_page"):
        if limit <= 0:
            raise api_client.CliError("--limit must be positive")
        if offset % limit != 0:
            lower = (offset // limit) * limit
            raise api_client.CliError(
                "--offset must be a multiple of --limit for this command "
                f"(it paginates by page); try --offset {lower} or {lower + limit}"
            )
        params = {"page": offset // limit + 1, style: limit}
    else:
        raise ValueError(f"unknown pagination style: {style!r}")

    if as_str:
        params = {k: str(v) for k, v in params.items()}
    return params

"""Programs commands."""

from __future__ import annotations

import argparse
import json
import sys
import urllib.parse
from argparse import ArgumentParser, _SubParsersAction
from typing import Any

from .. import api_client, pagination
from . import provider_credentials


# `show`, `traces`, `stats`, `usage`, `examples`, `evals` and `history` take a
# program name or a p_ id, as the Trash commands do. The `programs optimized` group and `select` take a compiled
# program hash, the value `programs optimized list` prints as `program_hash`.
# The routes resolve that hash against optimization runs, so a program
# signature hash 404s there. A compiled hash and a program name have the same
# shape, so no command takes both in one slot.
def register(subparsers: _SubParsersAction[ArgumentParser]) -> None:
    parser = subparsers.add_parser("programs", help="Create and browse programs")
    sub = parser.add_subparsers(dest="action")

    create = sub.add_parser(
        "create",
        help="Create a program with a name",
        description=(
            "Create a program with PROGRAM_NAME in your organization. A program name that already "
            "has a program is refused. A deploy makes the program the first time it uses the program "
            "name, so this command is needed only to make the program first. Deploy under the program "
            "name with `cmpnd deploy SOURCE PROGRAM_NAME`, and declare it in Python with "
            "cmpnd.Program(PROGRAM_NAME, module=..., lm=...)."
        ),
    )
    create.add_argument(
        "name", nargs="?", default=None, metavar="PROGRAM_NAME", help="Program name, unique in your organization"
    )
    # Deprecated program id input: --name, the display name of an unnamed program, is refused, and goes when the
    # deprecated inputs are stripped out. It stays declared so that a command that passes it gets an error naming
    # the program name form.
    create.add_argument(
        "--name",
        dest="display_name",
        default=None,
        help=argparse.SUPPRESS,
    )
    create.add_argument("--json", action="store_true", help="Emit the created program as JSON instead of its id")
    create.set_defaults(func=handle_create)

    ls = sub.add_parser(
        "list",
        help="List your organization's programs",
        description=(
            "List your organization's live programs, newest first, with each program's name and p_ id. A named "
            "program lists from its creation on, before anything runs under it, and an unnamed one once it has a "
            "version or a trace. --tag keeps the programs whose traces carry every tag named, and --untagged those "
            "whose traces carry none. With --trashed, list the Trash instead."
        ),
    )
    ls.add_argument(
        "--trashed",
        action="store_true",
        help="List the programs in the Trash instead, with when each is purged",
    )
    ls.add_argument(
        "--tag",
        dest="tags",
        action="append",
        default=None,
        metavar="TAG",
        help="Only the programs whose traces carry this tag. Repeat it to require every tag named",
    )
    ls.add_argument(
        "--untagged",
        action="store_true",
        help="Only the programs whose traces carry no tag, with or without traffic",
    )
    pagination.add_args(ls, with_page_aliases=True, default_limit=50)
    # The optimized-program filters and sort moved to `programs optimized list`. They stay declared so that a
    # command that passes one gets an error naming the command that takes it.
    for flag, dest in [
        ("--name", "program_name"),
        ("--model", "model_name"),
        ("--order-by", "order_by"),
        ("--order", "order"),
    ]:
        ls.add_argument(flag, dest=dest, default=None, help=argparse.SUPPRESS)
    ls.set_defaults(func=handle_list)

    # The optimized programs are the compiled programs optimization runs produced, grouped by compiled program
    # hash. They are different records from the org's programs, so they nest, as the registry does.
    optimized = sub.add_parser("optimized", help="Browse the optimized programs that optimization runs produced")
    optimized_sub = optimized.add_subparsers(dest="optimized_action")
    opt_list = optimized_sub.add_parser(
        "list",
        help="List optimized programs by compiled program hash",
        description=(
            "List the compiled programs your optimization runs produced, one row per compiled program hash, with "
            "their run counts and scores. `programs optimized show`, `traces`, `stats` and `usage` take the hash "
            "from the "
            "program_hash column."
        ),
    )
    opt_list.add_argument("--name", dest="program_name", help="Filter by program name")
    opt_list.add_argument("--model", dest="model_name", help="Filter by model name")
    opt_list.add_argument("--order-by", default="run_count", help="Sort field (default: run_count)")
    opt_list.add_argument("--order", default="desc", choices=["asc", "desc"], help="Sort direction")
    pagination.add_args(opt_list, with_page_aliases=True, default_limit=50)
    opt_list.set_defaults(func=handle_optimized_list)

    opt_show = optimized_sub.add_parser("show", help="Show the optimization runs that produced a compiled program")
    opt_show.add_argument("hash", help=_COMPILED_HASH_HELP)
    opt_show.set_defaults(func=handle_optimized_show)

    opt_traces = optimized_sub.add_parser("traces", help="List the traces of a compiled program's program")
    opt_traces.add_argument("hash", help=_COMPILED_HASH_HELP)
    pagination.add_args(opt_traces, with_page_aliases=False, default_limit=50)
    opt_traces.set_defaults(func=handle_optimized_traces)

    opt_stats = optimized_sub.add_parser("stats", help="Show the execution statistics of a compiled program's program")
    opt_stats.add_argument("hash", help=_COMPILED_HASH_HELP)
    opt_stats.set_defaults(func=handle_optimized_stats)

    opt_usage = optimized_sub.add_parser("usage", help="Show the usage over time of a compiled program's program")
    opt_usage.add_argument("hash", help=_COMPILED_HASH_HELP)
    _add_usage_window(opt_usage)
    opt_usage.set_defaults(func=handle_optimized_usage)

    show = sub.add_parser(
        "show",
        help="Show a program",
        description=(
            "Show PROGRAM: its name, p_ id, whether it is in the Trash, its trace count and latest trace, and "
            "the optimized programs its optimization runs produced."
        ),
    )
    show.add_argument("program", metavar="PROGRAM", help="Program name or p_ id")
    show.add_argument(
        "--include",
        dest="sections",
        action="append",
        choices=SHOW_SECTIONS,
        default=None,
        metavar="SECTION",
        help=(
            "Show only this section beside the program's identity: "
            + ", ".join(SHOW_SECTIONS)
            + ". Repeat it to show several. Without it, show activity, optimized_programs and default_tag"
        ),
    )
    show.set_defaults(func=handle_show)

    tr = sub.add_parser(
        "traces",
        help="List a program's traces, newest first, over the widest window trace search reads",
        description=(
            "List PROGRAM's traces, newest first, through trace search over its widest window, 365 days. "
            "`cmpnd traces list --program PROGRAM --since DATE` sets the window itself. --limit is at most 500."
        ),
    )
    tr.add_argument("program", metavar="PROGRAM", help="Program name or p_ id")
    pagination.add_args(tr, with_page_aliases=False, default_limit=50)
    tr.set_defaults(func=handle_traces)

    stats = sub.add_parser("stats", help="Show a program's execution statistics over all history")
    stats.add_argument("program", metavar="PROGRAM", help="Program name or p_ id")
    stats.set_defaults(func=handle_stats)

    usage = sub.add_parser("usage", help="Show a program's trace volume, tokens and cost over time")
    usage.add_argument("program", metavar="PROGRAM", help="Program name or p_ id")
    _add_usage_window(usage)
    usage.set_defaults(func=handle_usage)

    examples = sub.add_parser("examples", help="List a program's recorded input/output examples, newest first")
    examples.add_argument("program", metavar="PROGRAM", help="Program name or p_ id")
    pagination.add_args(examples, with_page_aliases=False, default_limit=25)
    examples.set_defaults(func=handle_examples)

    evals = sub.add_parser("evals", help="List the eval runs that touched a program, newest first")
    evals.add_argument("program", metavar="PROGRAM", help="Program name or p_ id")
    # This route caps rows and has no offset of any spelling, so it gets a bare
    # --limit rather than the shared pagination pair: an --offset the server
    # drops would read as a page the caller never received.
    evals.add_argument("--limit", type=int, default=10, help="Max eval runs, newest first (default %(default)s)")
    evals.set_defaults(func=handle_evals)

    history = sub.add_parser("history", help="Show a program's distinct prompt instructions over time")
    history.add_argument("program", metavar="PROGRAM", help="Program name or p_ id")
    history.set_defaults(func=handle_history)

    # The registry is the programs an SDK client registered, as distinct from
    # the optimized programs `programs list` aggregates out of runs — different
    # records, so they nest rather than share a flat verb.
    registry = sub.add_parser("registry", help="Browse the program registry")
    registry_sub = registry.add_subparsers(dest="registry_action")

    reg_list = registry_sub.add_parser("list", help="List registered programs")
    pagination.add_args(reg_list, with_page_aliases=False, default_limit=50)
    reg_list.set_defaults(func=handle_registry_list)

    reg_show = registry_sub.add_parser("show", help="Show a registry entry and its signatures")
    reg_show.add_argument("id", help="Registry ID")
    reg_show.set_defaults(func=handle_registry_show)

    # The Trash. Each command takes a program name or a p_ id. A program in the
    # Trash leaves every view and frees its place under the plan's program limit,
    # and stays restorable until it is purged.
    trash = sub.add_parser(
        "trash",
        help="Move a program to the Trash",
        description=(
            "Move PROGRAM to the Trash. It leaves every view and no longer counts toward your plan's program "
            "limit. Restore it with `cmpnd programs restore PROGRAM` before it is purged, 7 days later."
        ),
    )
    trash.add_argument("program", metavar="PROGRAM", help="Program name or p_ id")
    trash.set_defaults(func=handle_trash)

    restore = sub.add_parser("restore", help="Restore a program from the Trash")
    restore.add_argument("program", metavar="PROGRAM", help="Program name or p_ id")
    restore.set_defaults(func=handle_restore)

    purge = sub.add_parser(
        "purge",
        help="Delete a program in the Trash for good",
        description=(
            "Delete PROGRAM, which must be in the Trash, for good, or every program in the Trash with --all. "
            "Nothing restores a purged program."
        ),
    )
    purge.add_argument("program", metavar="PROGRAM", nargs="?", default=None, help="Program name or p_ id")
    purge.add_argument("--all", action="store_true", help="Purge every program in the Trash")
    purge.add_argument("--force", action="store_true", help="Skip the confirmation (required when not on a terminal)")
    purge.set_defaults(func=handle_purge)

    rename = sub.add_parser(
        "rename",
        help="Name or rename a program",
        description=(
            "Make NAME the current name of PROGRAM, which keeps its id and history. The name it had is free at "
            "once: it no longer resolves, and any program can take it, so code that still declares the old name "
            "reaches a new program. Another program's current name is refused. With --clear instead of NAME, "
            "PROGRAM keeps no name and is found by its p_ id alone; a program with a deployment that can serve "
            "keeps a name."
        ),
    )
    rename.add_argument("program", metavar="PROGRAM", help="Program name or p_ id")
    rename.add_argument(
        "new_name", metavar="NAME", nargs="?", default=None, help="The program's new name, unique in your organization"
    )
    rename.add_argument("--clear", action="store_true", help="Leave the program with no name instead")
    rename.set_defaults(func=handle_rename)

    tags = sub.add_parser(
        "tags",
        help="List a program's tags and the versions they name",
        description=(
            "List the tags of PROGRAM, each with the version, a d_ id, it points at. The default tag, marked *, "
            "is the version `cmpnd run PROGRAM` runs. Run a tag with `cmpnd run PROGRAM:TAG`."
        ),
    )
    tags.add_argument("program", metavar="PROGRAM", help="Program name or p_ id")
    tags.set_defaults(func=handle_tags)

    tag = sub.add_parser(
        "tag",
        help="Point a program's tag at a version, creating the tag if needed",
        description=(
            "Point TAG of PROGRAM at VERSION, a ready deployment of the program, and create the tag if the program "
            "has none by that name. A deploy never moves a tag; this command is how a version becomes the one a "
            "name runs. It shows the version the tag points at now, asks to confirm, and sends that version, so "
            "the move fails if someone moved the tag in between. Pointing the tag main at a version makes it the "
            "default when the program has none."
        ),
        epilog=(
            "Examples:\n"
            "  cmpnd programs tag capital-qa main d_0123456789Ab\n"
            "  cmpnd programs tag capital-qa canary d_0123456789Ab --create --yes\n"
            "  cmpnd programs tag capital-qa main d_new --expect d_old --yes   # in CI, after reading d_old\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    tag.add_argument("program", metavar="PROGRAM", help="Program name or p_ id")
    tag.add_argument("tag", metavar="TAG", help="The tag's name")
    tag.add_argument("version", metavar="VERSION", help="The d_ id of the version the tag will point at")
    expect = tag.add_mutually_exclusive_group()
    expect.add_argument(
        "--expect",
        metavar="VERSION",
        help="The version the tag must point at now, which you read earlier; the move fails otherwise",
    )
    expect.add_argument("--create", action="store_true", help="The tag must not exist yet")
    tag.add_argument("--reason", help="A note the tag log keeps with the move")
    tag.add_argument("--yes", action="store_true", help="Skip the confirmation (required when not on a terminal)")
    tag.set_defaults(func=handle_tag)

    untag = sub.add_parser(
        "untag",
        help="Remove one of a program's tags",
        description=(
            "Remove TAG from PROGRAM. The version it pointed at stays, and the tag log records the removal. "
            "The default tag, which `cmpnd run PROGRAM` runs, can only move: point it at another version with "
            "`cmpnd programs tag`. This command shows the version the tag points at, asks to confirm, and sends "
            "that version, so the removal fails if someone moved the tag in between."
        ),
        epilog=(
            "Examples:\n"
            "  cmpnd programs untag capital-qa canary\n"
            "  cmpnd programs untag capital-qa canary --expect d_0123456789Ab   # in CI, after reading it\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    untag.add_argument("program", metavar="PROGRAM", help="Program name or p_ id")
    untag.add_argument("tag", metavar="TAG", help="The tag's name")
    untag.add_argument(
        "--expect",
        metavar="VERSION",
        help="The version the tag must point at now, which you read earlier; the removal fails otherwise",
    )
    untag.add_argument("--reason", help="A note the tag log keeps with the removal")
    untag.add_argument("--yes", action="store_true", help="Skip the confirmation (required when not on a terminal)")
    untag.set_defaults(func=handle_untag)

    log = sub.add_parser(
        "tag-log",
        help="Read the log of a program's tag moves, newest first",
        description="Every act that created or moved a tag of PROGRAM, newest first.",
    )
    log.add_argument("program", metavar="PROGRAM", help="Program name or p_ id")
    log.add_argument("--tag", help="Only the tag that holds this name now")
    log.add_argument("--limit", type=int, default=50, help="How many entries to show (default 50)")
    log.set_defaults(func=handle_tag_log)

    select = sub.add_parser("select", help="Retired: tags name versions (`cmpnd programs tag`)")
    select.add_argument("id", nargs="?", help=argparse.SUPPRESS)
    select.add_argument("--run", dest="run_id", help=argparse.SUPPRESS)
    select.set_defaults(func=handle_select)


_COMPILED_HASH_HELP = "Compiled program hash, as `programs optimized list` prints it in the program_hash column"


def _add_usage_window(parser: ArgumentParser) -> None:
    parser.add_argument("--hours", type=int, default=24, help="Rolling window in hours (default %(default)s)")
    # Constrained on purpose: an unrecognised period buckets hourly server-side
    # rather than failing, so a typo would answer a different question silently.
    parser.add_argument(
        "--period",
        choices=["minute", "5m", "10m", "30m", "hour", "day"],
        help="Bucket width (default: hour)",
    )


def _usage_params(args: Any) -> dict[str, str]:
    params = {"hours": str(args.hours)}
    if args.period:
        params["period"] = args.period
    return params


def handle_create(client: api_client.ApiClient, args: Any) -> Any:
    """Create the program named ``args.name``, and refuse a name that already has one.

    Prints the bare id on stdout and says what it made on stderr; ``--json`` returns
    serve's whole answer instead, printed like the group's reads. The program name is
    the only form: a create without one, and ``--name``, are refused.
    """
    from ... import programs
    from . import top

    # Deprecated program id input: both refusals go when the deprecated inputs are stripped out.
    if args.display_name is not None:
        top.refuse_deprecated_program_id_input("`cmpnd programs create --name`", top.hint_programs_create())
    if args.name is None:
        top.refuse_deprecated_program_id_input(
            "`cmpnd programs create` without a program name", top.hint_programs_create()
        )
    try:
        answer = programs.send_resolve(client, args.name)
    except ValueError as exc:
        raise api_client.CliError(str(exc)) from exc
    if answer is None:
        raise api_client.CliError(
            "This server has no program names, so it cannot create a program from a program name. A serve from "
            "before program names, such as self-host release 2026-001, needs no program first: "
            f"`{top._hint_program_name('deploy', source='SOURCE', name='PROGRAM_NAME')}` deploys there without "
            "a program id."
        )
    if not answer.get("created"):
        raise api_client.CliError(
            f"the program name {args.name!r} already has a program, {answer['program_id']}. "
            f"Deploy under it with `{top._hint_program_name('deploy', source='SOURCE', name=args.name)}`."
        )
    if getattr(args, "json", False):
        return answer
    print(answer["program_id"])
    print(f"created program {answer['program_id']} named {args.name}", file=sys.stderr)
    return None


def handle_list(client: api_client.ApiClient, args: Any) -> Any:
    """List the org's live programs by name and p_ id, or the Trash with ``--trashed``."""
    for attr, flag in [
        ("program_name", "--name"),
        ("model_name", "--model"),
        ("order_by", "--order-by"),
        ("order", "--order"),
    ]:
        if getattr(args, attr, None) is not None:
            from . import top

            raise api_client.CliError(
                f"{flag} filters the optimized programs, which `{top.hint_programs('optimized', 'list')}` lists. "
                f"`{top.hint_programs('list')}` lists your organization's programs by name and p_ id."
            )
    tags: list[str] = getattr(args, "tags", None) or []
    untagged = bool(getattr(args, "untagged", False))
    if tags and untagged:
        raise api_client.CliError("--untagged lists the programs with no tag, so it cannot be combined with --tag")
    if getattr(args, "trashed", False):
        if tags or untagged:
            raise api_client.CliError("--tag and --untagged do not apply to --trashed, which lists the whole Trash")
        # The Trash is its own short list, unpaged and newest first, so paging does not apply. A flag left at its
        # default cannot be told apart from one not passed.
        for attr, flag, default in [
            ("limit", "--limit", 50),
            ("offset", "--offset", 0),
            ("per_page", "--per-page", None),
            ("page", "--page", None),
        ]:
            if getattr(args, attr, default) != default:
                raise api_client.CliError(f"{flag} does not apply to --trashed, which lists the whole Trash")
        return _trash_listing(client)
    params = pagination.wire(args, "limit_offset", as_str=True)
    if tags or untagged:
        query: dict[str, str | list[str]] = {**params, "untagged": "true"} if untagged else {**params, "tags": tags}
        return client.get("/api/v1/programs", params=query)
    # Read as text: a server from before the program list, such as self-host release 2026-001, redirects this
    # path to its dispatcher, and the redirect's body is HTML.
    try:
        raw = client.get_text("/api/v1/programs", params=params)
    except api_client.CliError as exc:
        if exc.status_code not in (404, 405):
            raise
        return _list_recorded(client, params)
    try:
        listed = json.loads(raw)
    except ValueError:
        listed = None
    if isinstance(listed, dict) and "programs" in listed:
        return listed
    return _list_recorded(client, params)


# GET /api/v1/modules on a server from before the program list answers at most this many programs
# (modulesPageCap in self-host release 2026-001), and nothing pages past them.
_RECORDED_PROGRAMS_CAP = 200


def _list_recorded(client: api_client.ApiClient, params: dict[str, str]) -> dict[str, Any]:
    """List the programs a server from before the program list recorded traces for, paged here.

    GET /api/v1/modules answers them in one array, up to its cap. A program with no traces yet is not in it. A
    full array may be missing programs past the cap, so the answer then has no total and says it is incomplete.
    Each row keeps what the server recorded except its signature hash, which names no program and which no
    command takes.
    """
    answered = client.get("/api/v1/modules")
    if not isinstance(answered, list):
        raise api_client.CliError(
            "this cmpnd server answered neither the program list nor the list of recorded programs"
        )
    rows = [
        {key: value for key, value in row.items() if key != "program_signature_hash"} if isinstance(row, dict) else row
        for row in answered
    ]
    complete = len(rows) < _RECORDED_PROGRAMS_CAP
    note = "note: this cmpnd server predates the program list, so this lists the programs it recorded traces for."
    if not complete:
        note += f" It answers at most {_RECORDED_PROGRAMS_CAP} of them, so programs past those are missing."
    print(note + " Upgrade the server to list every program by name and p_ id.", file=sys.stderr)
    limit, offset = int(params["limit"]), int(params["offset"])
    return {
        "programs": rows[offset : offset + limit],
        "total": len(rows) if complete else None,
        "complete": complete,
        "limit": limit,
        "offset": offset,
        "has_more": offset + limit < len(rows),
    }


def handle_optimized_list(client: api_client.ApiClient, args: Any) -> Any:
    """List the optimized programs, one row per compiled program hash."""
    params: dict[str, str] = pagination.wire(args, "per_page", as_str=True)
    params["order_by"] = args.order_by
    params["order_direction"] = args.order
    if args.program_name:
        params["program_name"] = args.program_name
    if args.model_name:
        params["model_name"] = args.model_name
    return client.get("/api/v1/programs/v2", params=params)


# A server from before program names, p_ ids and the Trash API, such as self-host release 2026-001, reads every
# path under /api/v1/programs/ as a compiled program hash. A GET there answers 404 and a POST answers 405, and its
# trace search ignores program_id. A current server answers the Trash listing with 200, so that read tells them
# apart once a command has already failed.
_OLD_SERVER = "this cmpnd server predates program names, p_ ids and the Trash API, as self-host release 2026-001 does."


def _predates_program_ids(client: api_client.ApiClient) -> bool:
    try:
        client.get("/api/v1/programs/trash")
    except api_client.CliError as exc:
        return exc.status_code == 404
    return False


def _old_server_refusal(remedy: str) -> api_client.CliError:
    return api_client.CliError(f"{_OLD_SERVER} {remedy}")


def _refuse_if_old(client: api_client.ApiClient, exc: api_client.CliError, remedy: str) -> None:
    """Raise the old-server refusal in place of ``exc`` when the server predates program ids."""
    if exc.status_code in (404, 405) and _predates_program_ids(client):
        raise _old_server_refusal(remedy) from exc


def _trash_remedy() -> str:
    return "Manage its Trash in the web app, at /ui/account/trash, or upgrade the server."


# The reads that have a `programs optimized` counterpart taking a compiled program hash.
_OPTIMIZED_VERBS = frozenset({"show", "traces", "stats", "usage"})


def _read_remedy(verb: str) -> str:
    from . import top

    if verb not in _OPTIMIZED_VERBS:
        return f"Upgrade the server to read a program's {verb} by its name or p_ id."
    return (
        f"`{top.hint_programs('optimized', verb, 'HASH')}` reads a compiled program hash there, and "
        f"`{top.hint_programs('list')}` lists the programs it recorded traces for."
    )


def _resolve_for_read(client: api_client.ApiClient, ref: str, verb: str, *, trashed_ok: bool = False) -> str:
    """Return the p_ id of the program ``ref`` names, for a read of its activity.

    A program in the Trash has no activity to read, so it is refused unless
    ``trashed_ok``. For a verb with a ``programs optimized`` counterpart, an
    unknown name may be a compiled program hash, which that command takes.
    """
    from . import top

    unknown_hint = ""
    if verb in _OPTIMIZED_VERBS:
        unknown_hint = f"A compiled program hash goes to `{top.hint_programs('optimized', verb, ref)}`."
    program_id, trashed = resolve(client, ref, unknown_hint=unknown_hint, old_server_remedy=_read_remedy(verb))
    if trashed and not trashed_ok:
        raise api_client.CliError(
            f"{ref} is in the Trash, so it has no activity to read. "
            f"Restore it with `{top.hint_programs('restore', ref)}`."
        )
    return program_id


def _read(client: api_client.ApiClient, verb: str, path: str, params: dict[str, str] | None = None) -> Any:
    try:
        return client.get(path) if params is None else client.get(path, params=params)
    except api_client.CliError as exc:
        _refuse_if_old(client, exc, _read_remedy(verb))
        raise


# The sections `programs show --include` asks for, in the order the route documents them: the program's traffic and
# lifetime figures, the compiled programs its runs produced, its default tag, and the version that tag points at with
# its kernel line.
SHOW_SECTIONS = ("activity", "optimized_programs", "default_tag", "default_version")


def handle_show(client: api_client.ApiClient, args: Any) -> Any:
    program_id = _resolve_for_read(client, args.program, "show", trashed_ok=True)
    sections: list[str] | None = getattr(args, "sections", None)
    params = None if sections is None else {"include": ",".join(dict.fromkeys(sections))}
    return _read(client, "show", f"/api/v1/programs/{program_id}", params)


# Trace search reads a page_size above this as its default of 50, which would answer other rows than the ones asked
# for.
_MAX_TRACE_PAGE = 500


def handle_traces(client: api_client.ApiClient, args: Any) -> Any:
    """List the program's traces through trace search, which takes a program id, over its widest window."""
    if args.limit > _MAX_TRACE_PAGE:
        raise api_client.CliError(
            f"--limit is at most {_MAX_TRACE_PAGE}, the largest page trace search returns. Page with --offset."
        )
    program_id = _resolve_for_read(client, args.program, "traces")
    body: dict[str, Any] = {"program_id": program_id, **pagination.wire(args, "page_size"), "max_window": True}
    answer = client.post("/api/v1/traces/search", json=body)
    # A server that ignores program_id answers every trace in the org, which must not pass for the program's.
    if "program_id" in (answer.get("ignored_fields") or []):
        raise _old_server_refusal(_read_remedy("traces"))
    return answer


def handle_stats(client: api_client.ApiClient, args: Any) -> Any:
    program_id = _resolve_for_read(client, args.program, "stats")
    return _read(client, "stats", f"/api/v1/programs/{program_id}/execution-stats")


def handle_usage(client: api_client.ApiClient, args: Any) -> Any:
    program_id = _resolve_for_read(client, args.program, "usage")
    return _read(client, "usage", f"/api/v1/programs/{program_id}/usage-history", _usage_params(args))


# The per-program record reads live under /api/v1/signatures/{program}, which takes the program's p_ id.
def handle_examples(client: api_client.ApiClient, args: Any) -> Any:
    params = pagination.wire(args, "per_page", as_str=True)
    program_id = _resolve_for_read(client, args.program, "examples")
    return _read(client, "examples", f"/api/v1/signatures/{program_id}/examples", params)


def handle_evals(client: api_client.ApiClient, args: Any) -> Any:
    program_id = _resolve_for_read(client, args.program, "evals")
    return _read(client, "evals", f"/api/v1/signatures/{program_id}/evals", {"limit": str(args.limit)})


def handle_history(client: api_client.ApiClient, args: Any) -> Any:
    program_id = _resolve_for_read(client, args.program, "history")
    return _read(client, "history", f"/api/v1/signatures/{program_id}/history")


def handle_optimized_show(client: api_client.ApiClient, args: Any) -> Any:
    return client.get(f"/api/v1/programs/{args.hash}")


def handle_optimized_traces(client: api_client.ApiClient, args: Any) -> Any:
    params = pagination.wire(args, "limit_offset", as_str=True)
    return client.get(f"/api/v1/programs/{args.hash}/traces", params=params)


def handle_optimized_stats(client: api_client.ApiClient, args: Any) -> Any:
    return client.get(f"/api/v1/programs/{args.hash}/execution-stats")


def handle_optimized_usage(client: api_client.ApiClient, args: Any) -> Any:
    return client.get(f"/api/v1/programs/{args.hash}/usage-history", params=_usage_params(args))


def handle_registry_list(client: api_client.ApiClient, args: Any) -> Any:
    # This route reads limit/offset directly, unlike the page-numbered
    # `programs list`.
    params = pagination.wire(args, "limit_offset", as_str=True)
    return client.get("/api/v1/programs/registry", params=params)


def handle_registry_show(client: api_client.ApiClient, args: Any) -> Any:
    return client.get(f"/api/v1/programs/registry/{args.id}")


def _tags_route(program_id: str, suffix: str = "tags") -> str:
    return f"/api/v1/programs/{program_id}/{suffix}"


def _versions_call(client: api_client.ApiClient, call: Any) -> Any:
    """Run a tag route call, and name an older server that has no tag routes."""
    from ... import versions

    try:
        return call()
    except api_client.CliError as exc:
        if exc.status_code == 405 or (exc.status_code == 404 and exc.error_code is None):
            raise versions.VersionsUnsupported(getattr(client, "_endpoint", "")) from exc
        raise


def handle_tags(client: api_client.ApiClient, args: Any) -> Any:
    """List a program's tags. The default comes first and is marked."""
    program_id, _ = resolve(client, args.program)
    answer = _versions_call(client, lambda: client.get(_tags_route(program_id)))
    rows = sorted(answer.get("tags") or [], key=lambda t: (not t.get("is_default"), str(t.get("name", "")).lower()))
    if getattr(args, "json", False) or not sys.stdout.isatty():
        return {"program_id": program_id, "tags": rows}
    if not rows:
        print(
            f"{args.program} has no tags. Point one at a version with `cmpnd programs tag {args.program} main d_...`."
        )
        return None
    for row in rows:
        mark = "*" if row.get("is_default") else " "
        print(f"{mark} {row['name']:<24} {row['deployment_id']}")
    return None


def _refuse_empty_expect(expect: str | None) -> None:
    """Refuse an --expect that names nothing, as an unset CI variable would.

    Read as absent, it would compare against a version re-read now, which the
    caller never checked.
    """
    if expect is not None and not expect.strip():
        raise api_client.CliError("--expect names no version. Pass the d_ id the tag must point at, or leave it out.")


def handle_tag(client: api_client.ApiClient, args: Any) -> Any:
    """Create or move a tag, comparing against the version the user saw."""
    from . import top

    _refuse_empty_expect(args.expect)
    program_id, _ = resolve(client, args.program)
    body: dict[str, Any] = {"deployment_id": args.version}
    if args.reason:
        body["reason"] = args.reason
    if args.create:
        body["expect_absent"] = True
    elif args.expect is not None:
        body["expected_deployment_id"] = args.expect
    else:
        # Compare against what the user confirms, never a version re-read later.
        current = next(
            (
                t
                for t in _versions_call(client, lambda: client.get(_tags_route(program_id))).get("tags") or []
                if str(t.get("name", "")).lower() == args.tag.lower()
            ),
            None,
        )
        if current is None:
            body["expect_absent"] = True
            change = f"create {args.program}:{args.tag} on {args.version}"
        elif current["deployment_id"] == args.version:
            print(f"{args.program}:{args.tag} already points at {args.version}.", file=sys.stderr)
            return {"name": current["name"], "deployment_id": args.version, "is_default": current.get("is_default")}
        else:
            body["expected_deployment_id"] = current["deployment_id"]
            change = f"move {args.program}:{current['name']} from {current['deployment_id']} to {args.version}"
            if current.get("is_default"):
                change += f", so `cmpnd run {args.program}` runs it"
        if not args.yes:
            if not sys.stdin.isatty():
                raise api_client.CliError(f"this would {change}. Re-run with --yes to do it.")
            if input(f"About to {change}. Continue? [y/N] ").strip().lower() not in {"y", "yes"}:
                raise api_client.CliError("cancelled.")
    try:
        moved = _versions_call(
            client,
            lambda: client.put(_tags_route(program_id) + "/" + urllib.parse.quote(args.tag, safe=""), json=body),
        )
    except api_client.CliError as exc:
        if exc.error_code == "tag_exists":
            now = exc.detail.get("current_deployment_id")
            raise api_client.CliError(
                f"{args.program}:{args.tag} already exists and points at {now}, so --create cannot make it. "
                f"Move it with `cmpnd programs tag {args.program} {args.tag} {args.version} --expect {now}`.",
                status_code=exc.status_code,
            ) from exc
        if exc.error_code == "tag_moved":
            now = exc.detail.get("current_deployment_id") or "no version (the tag does not exist)"
            raise api_client.CliError(
                f"{args.program}:{args.tag} changed since it was read: it points at {now}. "
                f"Check `{top.hint_programs('tag-log', args.program)}` and run the command again.",
                status_code=exc.status_code,
            ) from exc
        raise
    print(f"{args.program}:{moved['name']} -> {moved['deployment_id']}", file=sys.stderr)
    return moved


def handle_untag(client: api_client.ApiClient, args: Any) -> Any:
    """Remove a tag, comparing against the version the user saw."""
    from . import top

    _refuse_empty_expect(args.expect)
    program_id, _ = resolve(client, args.program)
    expected = args.expect
    if expected is None:
        # Compare against what the user confirms, never a version re-read later.
        tags = _versions_call(client, lambda: client.get(_tags_route(program_id))).get("tags") or []
        current = next((t for t in tags if str(t.get("name", "")).lower() == args.tag.lower()), None)
        if current is None:
            names = ", ".join(str(t.get("name")) for t in tags) or "none"
            raise api_client.CliError(f"{args.program} has no tag {args.tag}. Its tags: {names}.")
        if current.get("is_default"):
            raise api_client.CliError(
                f"{args.program}:{current['name']} is the default tag, which a run of {args.program} with no tag "
                f"runs, so it can only move. Move it with "
                f"`{top.hint_programs('tag', args.program, current['name'], '<d_…>')}`."
            )
        expected = current["deployment_id"]
        change = f"remove {args.program}:{current['name']} from {expected}"
        if not args.yes:
            if not sys.stdin.isatty():
                raise api_client.CliError(f"this would {change}. Re-run with --yes to do it.")
            if input(f"About to {change}. Continue? [y/N] ").strip().lower() not in {"y", "yes"}:
                raise api_client.CliError("cancelled.")
    query = {"expected_deployment_id": expected}
    if args.reason:
        query["reason"] = args.reason
    path = _tags_route(program_id) + "/" + urllib.parse.quote(args.tag, safe="") + "?" + urllib.parse.urlencode(query)
    try:
        removed = _versions_call(client, lambda: client.delete(path))
    except api_client.CliError as exc:
        if exc.error_code == "tag_moved":
            now = exc.detail.get("current_deployment_id") or "no version (the tag does not exist)"
            raise api_client.CliError(
                f"{args.program}:{args.tag} changed since it was read: it points at {now}. "
                f"Check `{top.hint_programs('tag-log', args.program)}` and run the command again.",
                status_code=exc.status_code,
            ) from exc
        raise
    print(f"Removed {args.program}:{removed['name']} from {removed['deployment_id']}", file=sys.stderr)
    return removed


def handle_tag_log(client: api_client.ApiClient, args: Any) -> Any:
    """Read the tag log newest first, up to --limit entries."""
    program_id, _ = resolve(client, args.program)
    entries: list[dict[str, Any]] = []
    params: dict[str, str] = {"limit": str(max(1, min(args.limit, 500)))}
    if args.tag:
        params["tag"] = args.tag
    while len(entries) < args.limit:
        page = _versions_call(client, lambda: client.get(_tags_route(program_id, "tag-log"), params=params))
        entries.extend(page.get("entries") or [])
        cursor = page.get("next_cursor")
        if not cursor:
            break
        params["cursor"] = cursor
    return {"program_id": program_id, "entries": entries[: args.limit]}


#: What `cmpnd programs select` says now that tags name versions. Serve's retired
#: route answers 410 with the same steps.
SELECT_RETIRED = (
    "`cmpnd programs select` is retired: a pin never changed what ran. Tags name versions now. "
    "Point a tag at a version with `cmpnd programs tag PROGRAM TAG d_...`, "
    "and run it as `PROGRAM:TAG`."
)


def handle_select(client: api_client.ApiClient, args: Any) -> Any:
    """Refuse with the steps that replace pins; nothing reaches the server."""
    del client, args
    raise api_client.CliError(SELECT_RETIRED)


def program_slot(value: str) -> str:
    """An argparse type for a flag that takes a program: refuses an address that names a version."""
    from ... import versions

    try:
        return versions.refuse_version_in_program_slot(value, "--program")
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc


def resolve(
    client: api_client.ApiClient, ref: str, *, unknown_hint: str = "", old_server_remedy: str = ""
) -> tuple[str, bool | None]:
    """Return the program id ``ref`` names, and whether it is in the Trash when known.

    A ``p_`` id is used as given, because no program name starts with ``p_``, and its
    Trash state is unknown until the route answers. A name is looked up, which never
    makes a program, and the answer says whether it is in the Trash. ``unknown_hint``
    follows the error for a name no program has. On a server from before program
    names the lookup fails too, and the error is the old-server refusal with
    ``old_server_remedy``.
    """
    from ... import programs, versions

    try:
        versions.refuse_version_in_program_slot(ref)
    except ValueError as exc:
        raise api_client.CliError(str(exc)) from exc
    if ref.lower().startswith("p_"):
        return ref, None
    try:
        programs.validate_program_name(ref)
    except ValueError as exc:
        raise api_client.CliError(str(exc)) from exc
    try:
        answer = client.get("/api/v1/programs/by-name/" + urllib.parse.quote(ref, safe=""))
    except api_client.CliError as exc:
        if exc.status_code == 404:
            _refuse_if_old(client, exc, old_server_remedy)
            message = f"no program in your organization is named {ref!r}"
            raise api_client.CliError(f"{message}. {unknown_hint}" if unknown_hint else message) from exc
        if exc.status_code == 410:
            raise api_client.CliError(f"{ref!r} belongs to a purged program, which nothing restores") from exc
        raise
    return answer["program_id"], bool(answer.get("trashed"))


def handle_trash(client: api_client.ApiClient, args: Any) -> Any:
    """Move a program to the Trash, which frees its place under the plan's program limit."""
    from . import top

    program_id, trashed = resolve(client, args.program, old_server_remedy=_trash_remedy())
    if trashed:
        print(
            f"{args.program} is already in the Trash. Restore it with `{top.hint_programs('restore', args.program)}`.",
            file=sys.stderr,
        )
        return {"program_id": program_id, "trashed": True}
    return _trash_write(client, f"/api/v1/programs/{program_id}/trash")


def handle_restore(client: api_client.ApiClient, args: Any) -> Any:
    """Return a program from the Trash. The server refuses it when the plan's program limit is full."""
    from . import top

    program_id, trashed = resolve(client, args.program, old_server_remedy=_trash_remedy())
    if trashed is False:
        # A name another program took from a Trashed one reaches the new, live program. The Trashed one is
        # restored by its id.
        raise api_client.CliError(
            f"{args.program} is not in the Trash. If its name now belongs to another program, restore the one "
            f"in the Trash by the p_ id that `{top.hint_programs('list', '--trashed')}` prints."
        )
    return _trash_write(client, f"/api/v1/programs/{program_id}/restore")


def handle_purge(client: api_client.ApiClient, args: Any) -> Any:
    """Delete one program in the Trash, or the whole Trash with ``--all``, for good."""
    from . import top

    consequence = "Nothing restores a purged program, and its traces stay hidden."
    if args.all:
        if args.program is not None:
            raise api_client.CliError("name either one PROGRAM or --all, not both")
        # The count is for the person confirming. --force skips the listing, which needs traces:read, so a key
        # that may only write can still empty the Trash.
        if not args.force:
            listed = _trash_listing(client)
            count = len(listed.get("programs") or [])
            if count == 0:
                return {"purged": 0, "kept": 0}
            noun = "program" if count == 1 else "programs"
            provider_credentials.confirm(args, f"the {count} {noun} in the Trash for good", consequence)
        return _trash_write(client, "/api/v1/programs/trash/empty")
    if args.program is None:
        raise api_client.CliError("name the PROGRAM to purge, or pass --all to empty the Trash")
    program_id, trashed = resolve(client, args.program, old_server_remedy=_trash_remedy())
    if trashed is False:
        raise api_client.CliError(
            f"{args.program} is live, and only a program in the Trash can be purged. "
            f"Move it there first with `{top.hint_programs('trash', args.program)}`."
        )
    provider_credentials.confirm(args, f"the program {args.program} for good", consequence)
    return _trash_write(client, f"/api/v1/programs/{program_id}/purge")


def handle_rename(client: api_client.ApiClient, args: Any) -> Any:
    """Make ``args.new_name`` the current name of the program ``args.program`` names, keeping its id, or
    with ``--clear`` leave it unnamed."""
    from ... import programs
    from . import top

    if (args.new_name is None) == (not args.clear):
        raise api_client.CliError("name either a new NAME or --clear, which leaves the program unnamed")
    if not args.clear:
        try:
            programs.validate_program_name(args.new_name)
        except ValueError as exc:
            raise api_client.CliError(str(exc)) from exc
    program_id, trashed = resolve(client, args.program, old_server_remedy=_rename_remedy())
    if trashed:
        raise api_client.CliError(
            f"{args.program} is in the Trash. Restore it with `{top.hint_programs('restore', args.program)}` "
            "before you rename it."
        )
    if args.clear:
        return client.delete(f"/api/v1/programs/{program_id}/name")
    try:
        return client.post(f"/api/v1/programs/{program_id}/rename", json={"name": args.new_name})
    except api_client.CliError as exc:
        # A server from before the rename route answers 405, because its GET dispatcher owns the path.
        if exc.status_code == 405:
            _refuse_if_old(client, exc, _rename_remedy(program_id))
            raise api_client.CliError(
                f"this cmpnd server predates renaming a program through the API. {_rename_remedy(program_id)}"
            ) from exc
        raise


def _rename_remedy(program_id: str = "") -> str:
    where = f"on its page in the web app, at /ui/programs/{program_id}" if program_id else "in the web app"
    return f"Rename the program {where}, or upgrade the server."


def _trash_listing(client: api_client.ApiClient) -> Any:
    """GET the Trash. On a server from before the Trash API it answers 404, which is the old-server signal."""
    try:
        return client.get("/api/v1/programs/trash")
    except api_client.CliError as exc:
        if exc.status_code == 404:
            raise _old_server_refusal(_trash_remedy()) from exc
        raise


def _trash_write(client: api_client.ApiClient, path: str) -> Any:
    try:
        return client.post(path)
    except api_client.CliError as exc:
        _refuse_if_old(client, exc, _trash_remedy())
        raise

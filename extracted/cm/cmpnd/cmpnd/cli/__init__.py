"""cmpnd CLI entry point."""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import sys
import typing
from collections.abc import Sequence

import httpx

from .. import _http, caller_notices
from . import api_client, credentials, deprecation, tree_help
from .commands import (
    admin,
    assessments,
    auth,
    billing,
    datasets,
    deployments,
    evals,
    kernel_lines,
    labels,
    login,
    models,
    notices,
    optimizations,
    org,
    programs,
    provider_credentials,
    providers,
    shares,
    skill,
    tool_servers,
    top,
    traces,
    valsets,
)


class _LazyVersionAction(argparse.Action):
    """Resolve the cmpnd version only when --version is invoked.

    Why: a top-level ``import cmpnd`` to read ``__version__`` drags in
    cmpnd.deployment/execution, which transitively import dspy and litellm —
    ~1s of import time on every CLI invocation, including ``--help``.
    """

    def __init__(self, option_strings, dest=argparse.SUPPRESS, default=argparse.SUPPRESS, help=None):
        super().__init__(
            option_strings=option_strings,
            dest=dest,
            default=default,
            nargs=0,
            help=help,
        )

    def __call__(self, parser, namespace, values, option_string=None):
        try:
            version = importlib.metadata.version("cmpnd")
        except importlib.metadata.PackageNotFoundError:
            version = "unknown"
        sys.stdout.write(f"cmpnd {version}\n")
        # A second line, on stderr so scripts that parse the first see no change,
        # when the installed skill is older than this CLI. It reads one record
        # file and never fails the command.
        try:
            from .skill import offer

            if notice := offer.stale_notice(version):
                sys.stderr.write(notice + "\n")
        except Exception:
            pass
        parser.exit()


_EPILOG = """\
deploy-flow workflow (Docker-style; the path an agent should reach for first):

  cmpnd providers list --text                           # the provider names a deploy may spend
  cmpnd deploy program.py qa --provider NAME --run '{"question": "..."}'
                                                        # deploy program name qa + smoke test
  cmpnd ps                                              # list deployments
  cmpnd status <id> -f                                  # wait for terminal state
  cmpnd run <id> '{"...": "..."}'                       # invoke a ready deployment
  cmpnd logs <id>                                       # narrative timeline + traces
  cmpnd inspect <id>                                    # full JSON record

A deploy without --provider spends the organization's default provider, if
one is set.

answering a question (question-shaped flows, resolved in one or two calls):

  "get the last 3 traces and tell me where it's slow"
    cmpnd traces list --limit 3         # the 3 most recent traces (ids + timing)
    cmpnd traces show <id>              # that trace's spans, each with its duration

  "test my program, then write a script that processes data through it"
    cmpnd schema <id>                   # the program's input fields (what to send)
    cmpnd sample <id>                   # one valid example input to start from
    cmpnd run <id> '{...}'              # invoke it; loop this in your batch script

Every command that prints JSON accepts `--json`; the deploy-flow commands use it
for stable, scriptable output.
Deployment ids accept any unambiguous prefix (e.g. `d_a1b2c3d4`).

Auth: set CMPND_API_KEY and (optionally) CMPND_ENDPOINT, or pass --api-key /
--endpoint. `cmpnd auth` confirms the resolved identity.
"""


def parse(parser: argparse.ArgumentParser, argv: list[str]) -> argparse.Namespace:
    """Parse ``argv``, and give a late positional the one word argparse could not place.

    argparse fills optional positionals from the first run of bare words, so in
    ``cmpnd deploy program.py --entrypoint qa capital-qa`` the program name comes too
    late and is left over. A command that sets ``_late_positional`` takes one such
    word into that argument when it is still empty. Anything else left over is the
    usual usage error.
    """
    args, extras = parser.parse_known_args(argv)
    late = getattr(args, "_late_positional", None)
    if late and len(extras) == 1 and not extras[0].startswith("-") and getattr(args, late) is None:
        setattr(args, late, extras.pop())
    # The deepest command argparse reached reports a leftover, with its own usage, so
    # the user sees which command refused the flag rather than the root's usage.
    reached = vars(args).pop("_usage_parser", None) or parser
    if extras:
        reached.error("unrecognized arguments: " + " ".join(extras))
    return args


# The commands that have no JSON form, so they take no `--json`. `logout` and the
# org commands report a change to this machine's stored login in a sentence, and
# `deployments openapi` prints the YAML document serve answers, for a spec reader.
# `login` has a JSON form: an agent reads its link and code before it blocks.
COMMANDS_WITHOUT_JSON = frozenset({"logout", "org switch", "org leave", "deployments openapi"})


def _finish_tree(parser: argparse.ArgumentParser, path: tuple[str, ...] = ()) -> None:
    """Give every command `--json` and a usage of its own for a bad flag.

    Every command that can print JSON accepts `--json`, even where JSON is its
    default, so the flag a user learns on one command works on every other. Adding
    it here, over the whole tree, keeps a new command from missing it. Each parser
    also records itself, so ``parse`` reports a leftover argument with the usage of
    the deepest command argparse reached.
    """
    parser.set_defaults(_usage_parser=parser)
    options = {option for action in parser._actions for option in action.option_strings}
    has_json_form = " ".join(path) not in COMMANDS_WITHOUT_JSON
    if parser.get_default("func") is not None and has_json_form and "--json" not in options:
        # Hidden, as views.add_text_flag hides it: this command prints JSON already,
        # so the flag changes nothing and its help would suggest a text default.
        parser.add_argument("--json", action="store_true", help=argparse.SUPPRESS)
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            seen: set[int] = set()
            for name, child in action.choices.items():
                if id(child) not in seen:
                    seen.add(id(child))
                    _finish_tree(child, (*path, name))


def _endpoint_in(argv: Sequence[str]) -> str:
    """The endpoint a command line will use, as ``api_client.resolve_endpoint`` picks it.

    The root parser reads ``--endpoint``, but the tree has to exist before it can
    parse, so this reads the root's flags ahead of it with argparse's own rules
    (``--endpoint=URL`` and abbreviations included) and falls back to
    ``CMPND_ENDPOINT`` and the default the same way. Everything from the command
    name on is left alone, so a command's own flag, such as ``--end``, is never
    read as an abbreviated ``--endpoint``. A malformed root flag, such as
    ``--endpoint`` with no value, falls back to the environment here, and the
    root parser then refuses it with its own usage.
    """
    peek = _QuietParser(add_help=False)
    peek.add_argument("--api-key")
    peek.add_argument("--endpoint")
    peek.add_argument("command", nargs=argparse.REMAINDER)
    try:
        known, _ = peek.parse_known_args(list(argv))
    except argparse.ArgumentError:
        return api_client.resolve_endpoint(None)
    return api_client.resolve_endpoint(known)


class _QuietParser(argparse.ArgumentParser):
    """A parser that raises on a bad command line instead of printing and exiting."""

    def error(self, message: str) -> typing.NoReturn:
        raise argparse.ArgumentError(None, message)


def build_parser(argv: Sequence[str] | None = None) -> argparse.ArgumentParser:
    """The whole `cmpnd` argparse tree, with every command group registered.

    ``argv`` is the command line about to be parsed. It only picks the endpoint
    whose stored key decides whether ``admin`` is listed; without it the endpoint
    comes from ``CMPND_ENDPOINT`` or the default.
    """
    parser = tree_help.TreeHelpParser(
        prog="cmpnd",
        description=(
            "CMPND platform CLI — deploy, run, and inspect DSPy programs.\n\n"
            "The top-level commands are the Docker-style deploy-and-run loop. ps, run and inspect are\n"
            "shortcuts for deployments list, run and show."
        ),
        epilog=_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action=_LazyVersionAction, help="show program's version number and exit")
    parser.add_argument("--api-key", dest="api_key", help="API key (or set CMPND_API_KEY)")
    parser.add_argument("--endpoint", help="API endpoint (or set CMPND_ENDPOINT)")

    # The root parser is a TreeHelpParser, so add_subparsers() is typed
    # _SubParsersAction[TreeHelpParser]; the command modules' register() take
    # _SubParsersAction[ArgumentParser], and that generic is invariant. A
    # TreeHelpParser IS an ArgumentParser at runtime, so cast to the base.
    subparsers = typing.cast(
        "argparse._SubParsersAction[argparse.ArgumentParser]",
        parser.add_subparsers(dest="resource"),
    )

    # Auth subcommand (part of the primary flow, always available)
    auth.register(subparsers)
    login.register(subparsers)

    # Org membership (owner-facing approval queue). Always
    # registered — the server gates each action on org ownership, so a
    # non-owner just gets a 403, not a hidden command.
    org.register(subparsers)

    # The caller's own Pro subscription. Always registered: a user pays, never an
    # org, and the server answers whether this install sells Pro at all.
    billing.register(subparsers)

    # The model providers a deployment is run with. Always registered, and for the
    # reason the group exists: a deploy that reports a missing provider is no help if
    # the only place to add one is a browser somebody else has to open. The server
    # authorizes the write as the org's owner, so a non-owner gets a 403 that says to
    # ask one rather than a command that was never there. `credentials` is the older
    # spelling, and it also holds MCP tool-server keys.
    providers.register(subparsers)
    provider_credentials.register(subparsers)

    # The MCP tool servers an org's programs may call. Registered on the same footing
    # and for the same reason: registering a server and revoking one are org-owner
    # actions, and with no settings page yet this is the only place to press either.
    tool_servers.register(subparsers)

    # The coding-agent skill this package ships. Local files only, so it needs
    # no key and works before `cmpnd login`.
    skill.register(subparsers)

    # Platform-operator commands, listed only when the stored key for this
    # endpoint came from `cmpnd login --admin`, which serve approves only for a
    # platform admin. The mark keeps the group out of customers' --help and grants
    # nothing: serve still authorizes every admin route, on a key carrying its
    # admin:* scope and owned by a platform admin. Reading the mark reads the local
    # credentials file and never the network.
    if credentials.in_use_is_admin(_endpoint_in(argv or ())):
        admin.register(subparsers)

    # Optimizations is productized: the program-scoped failing-examples flow is
    # a supported power-user path, so the group is always registered — the
    # server gates each read on optimizations:read, so a caller without scope
    # just gets a 403, not a hidden command.
    optimizations.register(subparsers)

    # Read/inspection resource groups are always registered so an agent
    # running `cmpnd --help` can discover the queryable surface. The server
    # gates each read on scope, so a caller without it gets a 403, not a
    # hidden command.
    programs.register(subparsers)
    traces.register(subparsers)
    labels.register(subparsers)
    evals.register(subparsers)
    datasets.register(subparsers)
    deployments.register(subparsers)
    notices.register(subparsers)
    models.register(subparsers)
    kernel_lines.register(subparsers)
    assessments.register(subparsers)
    valsets.register(subparsers)
    shares.register(subparsers)

    # Top-level Docker-style shortcuts (human-readable by default; --json opts in)
    top.register(subparsers)
    _finish_tree(parser)
    return parser


def main() -> None:
    parser = build_parser(sys.argv[1:])
    args = parse(parser, sys.argv[1:])

    if not args.resource:
        # Bare `cmpnd` drops into an interactive Python shell with platform
        # verbs preloaded. See cmpnd.cli.shell for the namespace contract.
        from . import shell

        # The shell's verbs print what the platform asks of the user as the
        # commands do, in plain lines on stderr.
        caller_notices.report_with(caller_notices.print_to_stderr)
        shell.launch(api_key=args.api_key, endpoint=args.endpoint)
        return

    if not hasattr(args, "func"):
        parser.parse_args([args.resource, "--help"])
        sys.exit(2)

    # A command reached by a deprecated spelling says so once, here, before the
    # handler runs. Announcing it centrally is what makes an alias free to add:
    # `deprecation.alias()` sets `_deprecated_as` and the handler stays unaware
    # of which name it was reached by. Only argparse sets this default, so the
    # REPL — which calls handlers directly — never trips it.
    if dep := getattr(args, "_deprecated_as", None):
        deprecation.warn(*dep)

    # What the platform asks of the user, such as accepting changed Terms of
    # Service, goes to stderr once per command, so stdout and `--json` stay the
    # answer alone. The commands that read and accept the Terms say nothing more.
    caller_notices.report_with(None if clears_caller_notices(args) else caller_notices.print_to_stderr)

    try:
        # `login` / `logout` opt out of resolve_config: they don't have a key yet
        # (login) or don't need one (logout). They handle their own endpoint.
        # A command that needs no key only with some flags names a predicate.
        skip = getattr(args, "_skip_resolve_config", False)
        if skip(args) if callable(skip) else skip:
            result = args.func(None, args)
        else:
            api_key, _ = api_client.resolve_config(args)
            client = api_client.ApiClient(api_key, api_client.resolve_endpoints(args))
            result = args.func(client, args)
        # Top-level commands take responsibility for their own output and
        # return None. Sub-namespace commands return a dict; we pretty-print.
        if result is not None:
            print(json.dumps(result, indent=2, default=str))
    except api_client.CliError as e:
        report_refusal(e, as_json=bool(getattr(args, "json", False)))
        sys.exit(e.exit_code)
    except KeyboardInterrupt:
        sys.exit(130)
    except (RuntimeError, TimeoutError) as e:
        # SDK-side wrapped errors (deploy, execute, DeployFailed)
        # plus the TimeoutError that a deploy raises when a deployment
        # doesn't reach a terminal state within its window. TimeoutError is
        # an OSError subclass, not a RuntimeError, so it needs its own arm.
        # Both already carry an actionable message — print it clean instead
        # of dumping a Python traceback at users.
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except httpx.HTTPStatusError as e:
        # A run refusal (`deployment_runs.RunRefused`) carries serve's remedy.
        if isinstance(getattr(e, "remedy", None), _http.Remedy):
            report_refusal(e, as_json=bool(getattr(args, "json", False)))
        else:
            print(f"Error: HTTP request failed: {e}", file=sys.stderr)
        sys.exit(1)
    except httpx.HTTPError as e:
        # Last-resort guard for any httpx-level error not caught upstream.
        # If this fires, an HTTP call site is missing a `_raise_http_error`
        # / `ApiClient._request` wrapper — fix the call site, but until
        # then don't traceback at the user.
        print(f"Error: HTTP request failed: {e}", file=sys.stderr)
        sys.exit(1)


def clears_caller_notices(args: argparse.Namespace) -> bool:
    """Whether the command is one a caller notice names as its remedy, which
    reports no notice: `cmpnd auth terms`, `show` and `accept`."""
    return getattr(args, "resource", None) == "auth" and getattr(args, "action", None) == "terms"


def report_refusal(error: BaseException, *, as_json: bool) -> None:
    """Print a refusal and the steps that clear it, as commands to copy.

    Under ``--json`` the error, its code and its remedy go to stdout as one JSON
    object, the remedy as serve sent it, and the prose still goes to stderr.
    """
    print(f"Error: {error}", file=sys.stderr)
    remedy = getattr(error, "remedy", None)
    if not isinstance(remedy, _http.Remedy):
        return
    if as_json and getattr(error, "_cmpnd_json_reported", False):
        return
    if as_json:
        out = {"error": str(error), "error_code": getattr(error, "error_code", None), "remedy": remedy.as_json()}
        print(json.dumps(out, indent=2))
        return
    if steps := remedy.describe():
        print("To fix it:\n" + steps, file=sys.stderr)

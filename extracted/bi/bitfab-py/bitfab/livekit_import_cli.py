from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from typing import Any, TextIO

from bitfab.exit_status import exit_status
from bitfab.livekit_cloud import (
    call_entries,
    import_cloud_session,
    import_cloud_sessions,
    list_cloud_sessions,
    livekit_integration,
    print_import,
)
from bitfab.livekit_reports import (
    import_reports,
    load_call_inputs,
    read_report_source,
    report_sources,
)
from bitfab.replay_cli import _load_registry, _parse_command_args
from bitfab.replay_registry import ReplayRegistry, _require_registry_entry

USAGE = (
    "Usage: bitfab-import-livekit --registry <path> [<pipeline>] "
    "(--report <path, folder, or gs:// URL> | --session <RM_ session ID> | "
    "--since DURATION [--room PREFIX] [--limit N]) [--livekit-project NAME] "
    "[--job-metadata TEXT] [--userdata JSON] [--inputs MODULE:FUNCTION] "
    "[--call-direction inbound|outbound] [--external-id ID] [--name NAME] [--turns]"
)
HELP = f"{USAGE}\nRun bitfab-import-livekit --registry <path> --help for details."
DEFAULT_SESSION_LIMIT = 50


def _positive(raw: str) -> int:
    value = int(raw)
    if value < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return value


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bitfab-import-livekit --registry <path>",
        description=(
            "Import LiveKit calls Bitfab did not record, from a session report "
            "or from LiveKit Cloud, as call traces that can be run again like recorded "
            "ones. Nothing runs and no LLM is called. Importing the same call "
            "again (same --external-id, by default its room ID) updates its "
            "trace instead of adding another."
        ),
    )
    parser.add_argument(
        "pipeline",
        nargs="?",
        help=(
            "The registry entry that runs whole calls: what "
            "integration.simulate_call() returned. Optional when the registry "
            "has only one such entry."
        ),
    )
    source = parser.add_mutually_exclusive_group()
    source.add_argument(
        "--report",
        help=(
            "The call's LiveKit session report as JSON (SessionReport.to_dict()), "
            "or its chat history items: a file path, a gs:// URL read with "
            "gcloud storage cat, or - for standard input. A saved "
            "lk analytics session transcript --json also imports. Pass a folder, "
            "or a gs:// prefix such as gs://bucket/2026-12-01/, to import every "
            ".json report under it at any depth. A call imported before is kept as "
            "it is, or updated in place when its report or inputs changed. A "
            "report that cannot be imported is named and the rest still go in."
        ),
    )
    source.add_argument(
        "--session",
        help=(
            "The call's LiveKit Cloud session ID (RM_...), read with the lk CLI "
            "(lk analytics session transcript and get). Needs the admin role on "
            "the project, agent observability on, and a session that ended "
            "within LiveKit's retention window (30 days by default)."
        ),
    )
    parser.add_argument(
        "--since",
        help=(
            "Import every call LiveKit Cloud kept that ended and started within "
            "this long ago, such as 24h or 7d, listed with lk analytics session "
            "list. Calls imported before are kept, not added again."
        ),
    )
    parser.add_argument(
        "--room",
        help=(
            "Import only the LiveKit Cloud calls whose room name starts with "
            "this. Without --since, lk looks back 14 days."
        ),
    )
    parser.add_argument(
        "--limit",
        type=_positive,
        default=DEFAULT_SESSION_LIMIT,
        help=(
            "With --since or --room, the most calls to import, newest first. "
            f"Defaults to {DEFAULT_SESSION_LIMIT}."
        ),
    )
    parser.add_argument(
        "--livekit-project",
        help=(
            "With --session, --since, or --room, the lk project to read from. "
            "Omitted, lk's default."
        ),
    )
    parser.add_argument(
        "--job-metadata",
        help=(
            "The job's dispatch metadata, which reports and LiveKit Cloud leave "
            "out: the text your agent reads from ctx.job.metadata. Omitted, it "
            "is empty. Every call imported gets the same: use --inputs to give "
            "each its own."
        ),
    )
    parser.add_argument(
        "--userdata",
        help=(
            "A JSON object a scenario run hands the agent as the scenario's userdata, "
            "as instrument(session, replay_userdata=) records it."
        ),
    )
    parser.add_argument(
        "--inputs",
        metavar="MODULE:FUNCTION",
        help=(
            "A function called with each call's report (a dict) that returns "
            "that call's job_metadata, replay_userdata, call_direction, and "
            "agent_expectations (what the agent should have done) in a dict, "
            "with any of them left out, or None. What it returns wins over "
            "--job-metadata, --userdata, and --call-direction. The module is "
            "imported from the folder the command runs in."
        ),
    )
    parser.add_argument(
        "--call-direction",
        choices=("inbound", "outbound"),
        help=(
            "outbound when the agent placed the call, so a scenario run has the "
            "simulated person answer as the party it called. Omitted, the "
            "simulated person plays the caller."
        ),
    )
    parser.add_argument(
        "--external-id",
        help=(
            "Your name for the call. Defaults to its room ID. Only when "
            "importing one call."
        ),
    )
    parser.add_argument(
        "--name",
        help=(
            "The trace's title. Defaults to LiveKit conversation <job ID>. Only "
            "when importing one call."
        ),
    )
    parser.add_argument(
        "--turns",
        action="store_true",
        help=(
            "Also import each user turn as its own trace under the integration's "
            "key, as a recorded call's turns are, so a run_turn() entry can run "
            "one turn on its own. Each turn links to the call's trace."
        ),
    )
    return parser


def _userdata(raw: str | None) -> dict[str, Any] | None:
    if raw is None:
        return None
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError("--userdata must be a JSON object.")
    return value


def _pipeline(registry: ReplayRegistry, named: str | None, stderr: TextIO) -> str:
    if named is not None:
        _require_registry_entry(registry, named, stderr)
        return named
    entries = call_entries(registry)
    if len(entries) == 1:
        return entries[0]
    if not entries:
        raise ValueError(
            "The registry has no entry that runs recorded LiveKit calls. "
            "Register what integration.simulate_call() returns."
        )
    raise ValueError(
        "The registry has more than one entry that runs LiveKit calls, so "
        f"name one: {', '.join(entries)}"
    )


def _replay_hint(registry_path: str, pipeline: str, trace_ids: list[str]) -> str:
    return (
        f"[import] Run with: bitfab-run-scenarios --registry {registry_path} "
        f"{pipeline} --trace-ids {','.join(trace_ids)} "
        "--code-change working-tree --experiment-group-id <uuid>"
    )


def _turn_hint(
    registry: ReplayRegistry,
    registry_path: str,
    integration: Any,
    turn_ids: list[str],
) -> str:
    key = integration._trace_function_key
    entries = [
        name for name in registry.names if registry.get(name).trace_function_key == key
    ]
    if not entries:
        return (
            "[import] To run a turn on its own, register what run_turn() "
            f'returns under "{key}".'
        )
    return (
        f"[import] Run turns with: bitfab-run-scenarios --registry {registry_path} "
        f"{entries[0]} --trace-ids {','.join(turn_ids)} "
        "--code-change working-tree --experiment-group-id <uuid>"
    )


def _printable(imported: dict[str, Any]) -> dict[str, Any]:
    result = {"traceId": imported["id"], **imported}
    del result["id"]
    return result


def run_import_livekit_cli(
    registry: ReplayRegistry,
    registry_path: str,
    argv: Sequence[str],
    *,
    stdout: TextIO = sys.stdout,
    stderr: TextIO = sys.stderr,
    stdin: TextIO = sys.stdin,
) -> dict[str, Any] | list[dict[str, Any]]:
    parser = _parser()
    args = parser.parse_args(argv)
    listing = args.since is not None or args.room is not None
    if listing and (args.report or args.session):
        parser.error(
            "--since and --room list calls, so leave out --report and --session."
        )
    if not listing and not (args.report or args.session):
        parser.error("one of --report, --session, --since, or --room is required.")
    if listing and (args.external_id or args.name):
        parser.error(
            "--external-id and --name name one call, so not with --since or --room."
        )
    pipeline = _pipeline(registry, args.pipeline, stderr)
    integration = livekit_integration(registry, pipeline)
    options = {
        "job_metadata": args.job_metadata,
        "replay_userdata": _userdata(args.userdata),
        "call_direction": args.call_direction,
        "turns": args.turns,
        "inputs": None if args.inputs is None else load_call_inputs(args.inputs),
    }
    reports = report_sources(args.report) if args.report else None
    if reports is not None and (args.external_id or args.name):
        parser.error(
            "--external-id and --name name one call, so not with a folder of reports."
        )

    def finish_many(
        results: list[dict[str, Any]], failed: list[dict[str, str]]
    ) -> list[dict[str, Any]]:
        replayable = [result["id"] for result in results if result["replayable"]]
        if replayable:
            print(_replay_hint(registry_path, pipeline, replayable), file=stderr)
        turn_ids = [turn for result in results for turn in result.get("turnIds", [])]
        if turn_ids:
            print(
                _turn_hint(registry, registry_path, integration, turn_ids),
                file=stderr,
            )
        printed = [*(_printable(result) for result in results), *failed]
        print(json.dumps(printed, indent=2), file=stdout)
        if failed:
            raise SystemExit(1)
        return printed

    if reports is not None:
        if not reports:
            print(f"[import] No .json reports under {args.report}.", file=stderr)
        return finish_many(
            *import_reports(integration, reports, stderr=stderr, **options)
        )
    if listing:
        session_ids = list_cloud_sessions(
            since=args.since,
            room=args.room,
            limit=args.limit,
            project=args.livekit_project,
        )
        if not session_ids:
            print(
                "[import] LiveKit Cloud listed no finished calls to import.",
                file=stderr,
            )
        return finish_many(
            *import_cloud_sessions(
                integration,
                session_ids,
                project=args.livekit_project,
                stderr=stderr,
                **options,
            )
        )
    if args.session:
        imported = import_cloud_session(
            integration,
            args.session,
            project=args.livekit_project,
            stderr=stderr,
            external_id=args.external_id,
            name=args.name,
            **options,
        )
        del imported["session"]
    else:
        imported = integration._import_call(
            read_report_source(args.report, stdin),
            external_id=args.external_id,
            name=args.name,
            **options,
        )
        print_import(integration, imported, args.report, stderr)
    if imported["replayable"]:
        print(_replay_hint(registry_path, pipeline, [imported["id"]]), file=stderr)
    if imported.get("turnIds"):
        print(
            _turn_hint(registry, registry_path, integration, imported["turnIds"]),
            file=stderr,
        )
    printed = _printable(imported)
    print(json.dumps(printed, indent=2), file=stdout)
    return printed


def run_import_livekit_main(
    argv: Sequence[str],
    *,
    stdout: TextIO = sys.stdout,
    stderr: TextIO = sys.stderr,
    stdin: TextIO = sys.stdin,
) -> int:
    if any(value in ("--help", "-h") for value in argv) and "--registry" not in argv:
        print(HELP, file=stdout)
        return 0
    try:
        try:
            registry_path, import_args = _parse_command_args(argv)
        except ValueError as error:
            raise ValueError(USAGE) from error
        run_import_livekit_cli(
            _load_registry(registry_path),
            registry_path,
            import_args,
            stdout=stdout,
            stderr=stderr,
            stdin=stdin,
        )
    except SystemExit as error:
        return exit_status(error, stderr)
    except Exception as error:
        print(str(error), file=stderr)
        return 1
    return 0


def main() -> int:
    return run_import_livekit_main(sys.argv[1:])


if __name__ == "__main__":
    raise SystemExit(main())

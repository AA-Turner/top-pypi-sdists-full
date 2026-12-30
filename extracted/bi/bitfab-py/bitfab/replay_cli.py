"""Installed ``bitfab-run-scenarios`` command that loads a project-owned registry module.

``bitfab-replay`` is the deprecated name of the same command.
"""

from __future__ import annotations

import json
import os
import runpy
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, TextIO

import requests

from bitfab.cloud_replay_cli import HINT as CLOUD_HINT
from bitfab.cloud_replay_cli import is_cloud_command, run_cloud_command
from bitfab.exit_status import exit_status
from bitfab.http import server_error_reason
from bitfab.replay import ReplayResult
from bitfab.replay_registry import (
    SIGINT_EXIT_CODE,
    ScenarioRegistry,
    check_replay_arguments,
    import_livekit_sessions,
    parse_known_replay_arguments,
    record_child_command_context,
    registration_for_args,
    run_replay_cli,
)

RegistryLoader = Callable[[str], ScenarioRegistry]
ReplayRunner = Callable[..., ReplayResult]

CHECK_ARGUMENTS_FLAG = "--check-arguments"
PRINT_API_KEY_FLAG = "--print-api-key"
API_KEY_PREFIX = "@@bitfab:api-key "
LIVEKIT_SESSION_FLAGS = ("--livekit-sessions", "--livekit-project")
TRACE_IDS_FLAG = "--trace-ids"

USAGE = "Usage: bitfab-run-scenarios --registry <path> <pipeline> [run options]"
DEPRECATED_NAME = (
    "bitfab-replay is the deprecated name of this command and takes the same arguments."
)
HELP = f"{USAGE}\nRun bitfab-run-scenarios --registry <path> --help to list run options.\n{CLOUD_HINT}\n{DEPRECATED_NAME}"


def _parse_command_args(argv: Sequence[str]) -> tuple[str, list[str]]:
    try:
        registry_index = argv.index("--registry")
    except ValueError as error:
        raise ValueError(USAGE) from error

    try:
        registry_path = argv[registry_index + 1]
    except IndexError as error:
        raise ValueError(USAGE) from error
    if registry_path.startswith("--"):
        raise ValueError(USAGE)

    replay_args = [
        value
        for index, value in enumerate(argv)
        if index not in (registry_index, registry_index + 1)
    ]
    if not replay_args:
        raise ValueError(USAGE)
    return str(Path(registry_path).resolve()), replay_args


def _registry_import_hint(path: str) -> str:
    return "\n".join(
        [
            f"The scenario registry '{path}' could not load one of its imports.",
            "A registry belongs in the project that builds the traced function's call and already depends on everything it imports (its tools, clients, and config), and bitfab-run-scenarios runs from that project's directory.",
            "bitfab-run-scenarios adds only the registry file's own folder to the import path, so when the registry imports the app by package name, install the app in the active environment or run with PYTHONPATH=. from the project root.",
            "When the traced function lives in a lower-level library that an app calls, put the registry in the app and add bitfab to its dependencies. Copying the app's dependencies into the library is the wrong fix.",
            'See "When the traced function needs the app\'s dependencies" at https://docs.bitfab.ai/python-sdk.',
        ]
    )


def _load_registry(path: str) -> ScenarioRegistry:
    registry_directory = str(Path(path).parent)
    sys.path.insert(0, registry_directory)
    try:
        namespace = runpy.run_path(path)
    except ModuleNotFoundError as error:
        raise ModuleNotFoundError(
            f"{error}\n\n{_registry_import_hint(path)}", name=error.name
        ) from error
    finally:
        sys.path.remove(registry_directory)
    registry: Any = namespace.get("registry")
    if not isinstance(registry, ScenarioRegistry):
        raise ValueError(
            f"Scenario registry '{path}' must define a ScenarioRegistry named 'registry'."
        )
    return registry


def run_replay_command(
    argv: Sequence[str],
    *,
    stdout: TextIO = sys.stdout,
    stderr: TextIO = sys.stderr,
    loader: RegistryLoader = _load_registry,
    runner: ReplayRunner = run_replay_cli,
) -> ReplayResult:
    """Load the passed registry module and start the SDK-owned scenario runner."""
    registry_path, replay_args = _parse_command_args(argv)
    record_child_command_context(registry_path, replay_args, os.environ)
    return runner(loader(registry_path), replay_args, stdout=stdout, stderr=stderr)


def _split_livekit_flags(argv: Sequence[str]) -> tuple[list[str], list[str]]:
    kept: list[str] = []
    livekit: list[str] = []
    index = 0
    while index < len(argv):
        name, equals, _ = argv[index].partition("=")
        if name not in LIVEKIT_SESSION_FLAGS:
            kept.append(argv[index])
            index += 1
            continue
        width = 1 if equals else 2
        livekit.extend(argv[index : index + width])
        index += width
    return kept, livekit


def _with_trace_ids(argv: list[str], trace_ids: list[str]) -> list[str]:
    for index, token in enumerate(argv):
        if token == TRACE_IDS_FLAG and index + 1 < len(argv):
            return [
                *argv[: index + 1],
                ",".join([argv[index + 1], *trace_ids]),
                *argv[index + 2 :],
            ]
        if token.startswith(TRACE_IDS_FLAG + "="):
            return [
                *argv[:index],
                ",".join([token, *trace_ids]),
                *argv[index + 1 :],
            ]
    return [*argv, TRACE_IDS_FLAG, ",".join(trace_ids)]


def import_livekit_sessions_before_cloud(
    argv: Sequence[str],
    *,
    stderr: TextIO = sys.stderr,
    loader: RegistryLoader = _load_registry,
) -> list[str]:
    kept, livekit = _split_livekit_flags(argv)
    if not livekit:
        return list(argv)
    registry_path, replay_args = _parse_command_args(kept)
    registry = loader(registry_path)
    args = parse_known_replay_arguments(registry, [*replay_args, *livekit])
    trace_ids = import_livekit_sessions(registry, args, stderr)
    return _with_trace_ids(kept, trace_ids) if trace_ids else kept


def print_replay_api_key(
    argv: Sequence[str],
    *,
    stdout: TextIO = sys.stdout,
    loader: RegistryLoader = _load_registry,
) -> None:
    registry_path, replay_args = _parse_command_args(argv)
    registration = registration_for_args(loader(registry_path), replay_args)
    client = registration.client
    line = {
        "apiKey": client._resolve_api_key_without_raising(),
        "serviceUrl": client.service_url,
    }
    print(f"{API_KEY_PREFIX}{json.dumps(line)}", file=stdout, flush=True)


def run_replay_main(
    argv: Sequence[str], *, stdout: TextIO = sys.stdout, stderr: TextIO = sys.stderr
) -> int:
    if argv[:1] == [CHECK_ARGUMENTS_FLAG]:
        return _check_arguments(argv[1:], stderr)
    if is_cloud_command(argv):
        try:
            argv = import_livekit_sessions_before_cloud(argv, stderr=stderr)
        except SystemExit as error:
            return exit_status(error, stderr)
        except Exception as error:
            print(_readable_error(error), file=stderr)
            return 1
        return run_cloud_command(argv)
    if any(value in ("--help", "-h") for value in argv) and "--registry" not in argv:
        print(HELP, file=stdout)
        return 0
    try:
        if PRINT_API_KEY_FLAG in argv:
            print_replay_api_key(
                [value for value in argv if value != PRINT_API_KEY_FLAG],
                stdout=stdout,
            )
        else:
            run_replay_command(argv, stdout=stdout, stderr=stderr)
    except SystemExit as error:
        return exit_status(error, stderr)
    except KeyboardInterrupt:
        return SIGINT_EXIT_CODE
    except Exception as error:
        print(_readable_error(error), file=stderr)
        return 1
    return 0


def _readable_error(error: Exception) -> str:
    if not isinstance(error, requests.exceptions.HTTPError):
        return str(error)
    response = error.response
    reason = server_error_reason(response)
    if response is None or reason is None or not 400 <= response.status_code < 500:
        return str(error)
    return f"Bitfab refused the run (HTTP {response.status_code}): {reason}"


def _check_arguments(argv: Sequence[str], stderr: TextIO) -> int:
    try:
        _, replay_args = _parse_command_args(argv)
        check_replay_arguments(replay_args)
    except SystemExit as error:
        return exit_status(error, stderr)
    except ValueError as error:
        print(str(error), file=stderr)
        return 1
    return 0


def main() -> int:
    """Console-script entry point."""
    return run_replay_main(sys.argv[1:])


if __name__ == "__main__":
    raise SystemExit(main())

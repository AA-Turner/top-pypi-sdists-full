"""Installed command that sends a registry's function parameters to Bitfab."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Sequence
from typing import Any, TextIO

from bitfab.exit_status import exit_status
from bitfab.function_signature import describe_registered_function, register_functions
from bitfab.replay_cli import _load_registry
from bitfab.replay_registry import ReplayRegistration, ScenarioRegistry

RegistryLoader = Callable[[str], ScenarioRegistry]

USAGE = "Usage: bitfab-register --registry <path> [key...]"
DESCRIPTION = (
    "Send the parameters of each function in a scenario registry to Bitfab, so "
    "inputs can be written for scenarios before the function has ever been "
    "traced. Reads each function's signature, type annotations, and "
    "docstring. Never calls a traced function. Exits 1 only when nothing "
    "could be sent."
)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bitfab-register", usage=USAGE[len("Usage: ") :], description=DESCRIPTION
    )
    parser.add_argument(
        "--registry",
        required=True,
        help="The scenario registry module, the same file bitfab-run-scenarios loads.",
    )
    parser.add_argument(
        "keys",
        nargs="*",
        metavar="key",
        help=(
            "Registry names or trace function keys to send. Omitted sends "
            "every function in the registry."
        ),
    )
    return parser


def _selected(
    registry: ScenarioRegistry, keys: Sequence[str]
) -> list[tuple[str, ReplayRegistration]]:
    if not keys:
        return [(name, registry.get(name)) for name in registry.names]
    names: list[str] = []
    unknown: list[str] = []
    for key in keys:
        matching = [
            name
            for name in registry.names
            if name == key or registry.get(name).trace_function_key == key
        ]
        if not matching:
            unknown.append(key)
        names.extend(name for name in matching if name not in names)
    if unknown:
        raise ValueError(
            f"Unknown registry entry or trace function key: {', '.join(unknown)}. "
            f"Registered: {', '.join(registry.names)}"
        )
    return [(name, registry.get(name)) for name in names]


def run_register_command(
    argv: Sequence[str],
    *,
    stdout: TextIO = sys.stdout,
    stderr: TextIO = sys.stderr,
    loader: RegistryLoader = _load_registry,
) -> dict[str, Any]:
    """Read and send the signatures of a registry's functions.

    Prints one line per function on ``stdout`` with its parameters and
    whether it is new to Bitfab. Returns ``{"sent": [...], "notSent":
    {...}}``: the trace function keys sent, and each registry name not sent
    with the reason. Raises ``ValueError`` naming any key the registry does
    not have, before anything is read or sent.
    """
    args = _parser().parse_args(list(argv))
    registry = loader(args.registry)
    selected = _selected(registry, args.keys)
    print(
        f"[register] Reading the parameters of {len(selected)} function(s) from "
        f"{args.registry}...",
        file=stderr,
    )
    outcomes = register_functions(
        [
            (
                name,
                registration.trace_function_key,
                registration.fn,
                registration.client,
            )
            for name, registration in selected
        ]
    )
    for outcome in outcomes:
        print(describe_registered_function(outcome), file=stdout)
    return {
        "sent": [o["traceFunctionKey"] for o in outcomes if o["status"] != "not sent"],
        "notSent": {
            o["name"]: o["reason"] for o in outcomes if o["status"] == "not sent"
        },
    }


def run_register_main(
    argv: Sequence[str], *, stdout: TextIO = sys.stdout, stderr: TextIO = sys.stderr
) -> int:
    try:
        result = run_register_command(argv, stdout=stdout, stderr=stderr)
    except SystemExit as error:
        return exit_status(error, stderr)
    except Exception as error:
        print(str(error), file=stderr)
        return 1
    total = len(result["sent"]) + len(result["notSent"])
    if not result["sent"]:
        print(
            "[register] Nothing was sent to Bitfab: none of the "
            f"{total} function(s) could be read and sent.",
            file=stderr,
        )
        return 1
    print(
        f"[register] Sent {len(result['sent'])} of {total} function(s) to Bitfab. "
        "None of them was called.",
        file=stderr,
    )
    return 0


def main() -> int:
    """Console-script entry point."""
    return run_register_main(sys.argv[1:])


if __name__ == "__main__":
    raise SystemExit(main())

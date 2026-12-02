"""The ``--label KEY=VALUE`` flag the trace, run and optimization commands share."""

from __future__ import annotations

from argparse import ArgumentParser, ArgumentTypeError
from collections.abc import Mapping

from .. import labels as trace_labels
from . import api_client


def pair(value: str) -> tuple[str, str]:
    """Parse one ``--label KEY=VALUE``, splitting on the first ``=``.

    A label key holds no ``=``, so the first one always ends the key and a value
    may contain more. A key that cannot name a label is refused here with the rule
    it breaks. Each command checks the rest, such as a reserved key or a value
    past a cap, with the SDK's own checks.
    """
    key, sep, val = value.partition("=")
    if not sep:
        raise ArgumentTypeError(f"must be KEY=VALUE, got {value!r}")
    problem = trace_labels.key_problem(key)
    if problem is not None:
        raise ArgumentTypeError(problem)
    return key, val


def fold(pairs: list[tuple[str, str]]) -> dict[str, str | list[str]]:
    """Fold repeated ``--label`` pairs into one map.

    A key given once maps to its value, and a key given again maps to the list
    of its values, in the order given.
    """
    values: dict[str, list[str]] = {}
    for key, val in pairs:
        values.setdefault(key, []).append(val)
    return {key: vals[0] if len(vals) == 1 else vals for key, vals in values.items()}


def add_run_flag(parser: ArgumentParser, *, help: str) -> None:
    """Add ``--label KEY=VALUE``, repeatable, collected as pairs under ``labels``."""
    parser.add_argument("--label", dest="labels", action="append", type=pair, metavar="KEY=VALUE", help=help)


def run_labels(value: list[tuple[str, str]] | Mapping[str, object] | None) -> dict[str, trace_labels.LabelValue] | None:
    """A run's labels, checked by the SDK's rules, or None when none are given.

    ``value`` is the ``--label`` pairs, folded with :func:`fold`, or the dict the
    shell passes. A label the rules refuse raises ``CliError`` naming the flag or
    the argument.
    """
    if not value:
        return None
    try:
        if isinstance(value, list):
            return trace_labels.validate(fold(value), argument="--label")
        return trace_labels.validate(value, argument="labels")
    except ValueError as exc:
        raise api_client.CliError(str(exc)) from None

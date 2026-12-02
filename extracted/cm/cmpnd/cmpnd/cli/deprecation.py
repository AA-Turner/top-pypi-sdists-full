"""Backwards-compatible deprecated CLI names: a renamed subcommand or flag kept
working, announcing its replacement on stderr so existing scripts keep running
while users migrate."""

from __future__ import annotations

import argparse
import sys
from typing import Any, Callable


def warn(old: str, new: str) -> None:
    print(f"warning: '{old}' is deprecated; use '{new}' instead.", file=sys.stderr)


def alias(
    sub: Any,
    old: str,
    canonical: str,
    *,
    func: Callable[..., Any],
    configure: Callable[[argparse.ArgumentParser], None] | None = None,
) -> argparse.ArgumentParser:
    """Register ``old`` as a deprecated spelling of the ``canonical`` subcommand.

    The alias takes the same arguments and the same handler as the command it
    stands in for; ``configure`` re-applies whatever ``add_argument`` calls the
    canonical parser got. The warning itself is emitted centrally by
    ``cli.main`` off the ``_deprecated_as`` default set here, so a handler never
    has to know it was reached by an old name.
    """
    p = sub.add_parser(old, help=f"deprecated; use '{canonical}'")
    if configure is not None:
        configure(p)
    p.set_defaults(func=func, _deprecated_as=(old, canonical))
    return p


class DeprecatedFlag(argparse.Action):
    """A store-like flag that warns (naming its replacement) when used, then
    stores the value like a normal store action. Pass replacement='--newname'."""

    def __init__(self, option_strings, dest, replacement="", **kwargs):
        self._replacement = replacement
        super().__init__(option_strings, dest, **kwargs)

    def __call__(self, parser, namespace, values, option_string=None):
        warn(option_string or self.dest, self._replacement)
        setattr(namespace, self.dest, values)


class DeprecatedAppendFlag(DeprecatedFlag):
    """:class:`DeprecatedFlag` for a flag a command takes more than once: it warns, then
    appends the value as ``action="append"`` does."""

    def __call__(self, parser, namespace, values, option_string=None):
        warn(option_string or self.dest, self._replacement)
        setattr(namespace, self.dest, [*(getattr(namespace, self.dest, None) or []), values])


def renamed_flag(parser: argparse.ArgumentParser, old: str, new: str, *, dest: str, **kwargs: Any) -> None:
    """Add ``old`` as the deprecated spelling of the flag ``new``, kept out of the help.

    ``old`` stores into ``dest``, its own destination, so a command can tell which
    spelling it got and refuse both at once with :func:`renamed_value`. Pass
    ``action="append"`` for a flag the command takes more than once; the other keywords
    go to ``add_argument`` as they do for ``new``.
    """
    action = DeprecatedAppendFlag if kwargs.pop("action", None) == "append" else DeprecatedFlag
    parser.add_argument(old, dest=dest, action=action, replacement=new, default=None, help=argparse.SUPPRESS, **kwargs)


def renamed_value(args: Any, dest: str, old_dest: str, *, new: str, old: str) -> Any:
    """The value of a renamed flag, from ``new`` at ``dest`` or the deprecated ``old`` at
    ``old_dest``, or None when neither was given. Both at once is refused, because two
    answers to one question would hide which one the command acts on."""
    from . import api_client

    value = getattr(args, dest, None)
    legacy = getattr(args, old_dest, None)
    if value is not None and legacy is not None:
        raise api_client.CliError(f"{old} is the deprecated spelling of {new}; give {new} alone.")
    return value if value is not None else legacy

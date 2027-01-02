"""A run's declared type (`general`, `sft` or `rl`) as the text the server takes, checked before any request."""

from __future__ import annotations

from ...generated.records import RunType
from .. import errors


class LibraryRunType(str):
    """The type a trainer integration opens its runs with. Nobody chose it, so on a run it continues it fills only a
    type nobody declared."""

    __slots__ = ()


def to_run_type(value: str | RunType, *, label: str = "run_type") -> str:
    """``value`` as a `RunType` value (a `LibraryRunType` stays one); anything else is a `BadArgument`, so
    `probe.init()` drops it with a warning and the run still records.

    Case-sensitive like the server: "RL" is refused, not guessed. ``label`` names the argument."""
    try:
        known = RunType(value).value
        return value if isinstance(value, LibraryRunType) else known
    except ValueError:
        choices = ", ".join(member.value for member in RunType)
        raise errors.BadArgument(
            f"{label} {value!r} is not a run type. Use one of: {choices} "
            "(sft for supervised fine-tuning, rl for RL training or agent evals).",
            argument=label,
        ) from None

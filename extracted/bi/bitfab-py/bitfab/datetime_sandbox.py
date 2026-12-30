from __future__ import annotations

import datetime
from collections.abc import Sequence
from typing import Any

from bitfab import clock_reads
from bitfab.mock_override import MockOverrideCtx, SpanNodeMeta
from bitfab.sandbox import (
    CLOCK_STARTED_AT,
    DATETIME_SANDBOX_NAME,
    DatetimeSandbox,
    Sandbox,
    SandboxStartCtx,
    clock_state,
    parse_timestamp,
)

RECORDED = "recorded"
SET_BY_RECORDING = "recording"
SET_BY_OFFSET = "offset"
SET_BY_START_AT = "start-at"
NO_TIME = datetime.timedelta(0)


def _answers_nothing(_node: SpanNodeMeta) -> bool:
    return False


def _no_answer(_state: Any, _call: MockOverrideCtx) -> None:
    return None


def _checked_start_at(
    start_at: datetime.datetime | str | None,
) -> datetime.datetime | None:
    if start_at is None:
        return None
    moment = start_at
    if isinstance(moment, str):
        try:
            moment = datetime.datetime.fromisoformat(
                moment.strip().replace("Z", "+00:00")
            )
        except ValueError:
            raise ValueError(
                f"datetime_sandbox start_at {start_at!r} is not an ISO 8601 time, "
                'such as "2026-03-01T21:00:00-05:00".'
            ) from None
    if not isinstance(moment, datetime.datetime):
        raise TypeError(
            "datetime_sandbox start_at must be a datetime or an ISO 8601 string, not "
            f"{type(start_at).__name__}."
        )
    if moment.utcoffset() is None:
        raise ValueError(
            f"datetime_sandbox start_at {start_at!r} has no time zone, so it names no "
            'one moment. Add one, such as "2026-03-01T21:00:00-05:00" or '
            "datetime(..., tzinfo=ZoneInfo(...))."
        )
    return moment.astimezone(datetime.timezone.utc)


def _checked_offset(offset: datetime.timedelta | float | None) -> datetime.timedelta:
    if offset is None:
        return NO_TIME
    if isinstance(offset, datetime.timedelta):
        return offset
    if isinstance(offset, bool) or not isinstance(offset, (int, float)):
        raise TypeError(
            "datetime_sandbox offset must be a timedelta or a number of seconds, not "
            f"{type(offset).__name__}."
        )
    return datetime.timedelta(seconds=offset)


def _checked_packages(packages: Sequence[str]) -> tuple[str, ...]:
    if isinstance(packages, str) or not all(
        isinstance(package, str) and package for package in packages
    ):
        raise TypeError(
            "datetime_sandbox packages must be a list of import names, such as "
            '["acme_core"].'
        )
    return tuple(packages)


def datetime_sandbox(
    mode: str = RECORDED,
    *,
    start_at: datetime.datetime | str | None = None,
    offset: datetime.timedelta | float | None = None,
    packages: Sequence[str] = (),
    inside_trace_only: bool = False,
) -> Sandbox:
    """The datetime sandbox: your code reads the recording's time during a scenario run.

    It is off until you turn it on. ``sandboxes={"datetime": True}`` does it
    with no settings; pass this for the ones below::

        client.replay(fn, sandboxes={"datetime": datetime_sandbox(offset=3600)})

    In each scenario run, ``datetime.now()``, ``utcnow()`` and ``today()``,
    ``date.today()``, ``time.time()``, ``time.time_ns()``, and
    ``time.localtime()``, ``gmtime()``, ``ctime()``, ``asctime()`` and
    ``strftime()`` with no time given, return the time the original trace
    started, moving forward at the normal rate. Only reads made by your own
    code change, in the function under test and the threads and tasks it starts.
    Installed packages keep the real time, so timeouts, token expiry and
    request signatures work, except date libraries such as ``arrow`` and
    ``django.utils.timezone``, which answer the code that called them.
    ``time.monotonic()`` and ``time.perf_counter()`` never change. The run
    trace shows the time the clock started at.

    Args:
        mode: ``"recorded"``, the only mode and the default.
        start_at: Start every item's clock at this time instead, to test
            something like a call that comes in at 9pm. A ``datetime`` with a
            time zone, or an ISO 8601 string with one.
        offset: Start the clock this far from the recording's time, as a
            ``timedelta`` or a number of seconds. Negative is earlier. Cannot
            be given with ``start_at``.
        packages: Import names of installed packages that are your own code,
            such as ``["acme_core"]``, whose reads change too. Code that is
            not in ``site-packages`` is already covered.
        inside_trace_only: ``True`` gives code that runs after the traced
            function returns the real time. ``False`` (default) changes it for
            everything the item starts.
    """
    if mode != RECORDED:
        raise ValueError(
            f"The {DATETIME_SANDBOX_NAME} sandbox has no mode {mode!r}. Its modes "
            f"are {RECORDED!r}."
        )
    if start_at is not None and offset is not None:
        raise ValueError(
            "datetime_sandbox takes start_at or offset, not both: start_at replaces "
            "the recording's time and offset is counted from it."
        )
    fixed = _checked_start_at(start_at)
    moved = _checked_offset(offset)

    def starting_from(recorded: datetime.datetime) -> dict[str, Any]:
        if fixed is not None:
            return clock_state(fixed, SET_BY_START_AT)
        return clock_state(
            recorded + moved, SET_BY_OFFSET if offset is not None else SET_BY_RECORDING
        )

    def start(ctx: SandboxStartCtx) -> dict[str, Any]:
        recorded = parse_timestamp(ctx.trace_started_at)
        if recorded is None and fixed is None and ctx.original_trace_id is not None:
            raise ValueError(
                "The datetime sandbox starts the clock when the original trace "
                "started, and that time is not known for this trace. Pass "
                "datetime_sandbox(start_at=...) to choose one."
            )
        return starting_from(recorded or datetime.datetime.now(datetime.timezone.utc))

    def load(ctx: SandboxStartCtx, value: Any) -> dict[str, Any]:
        saved = value.get(CLOCK_STARTED_AT) if isinstance(value, dict) else None
        recorded = parse_timestamp(saved) if isinstance(saved, str) else None
        if recorded is None:
            raise ValueError(
                f"The datetime sandbox's saved state must be "
                f'{{"{CLOCK_STARTED_AT}": "<ISO 8601 time>"}}, not {value!r}.'
            )
        return starting_from(recorded)

    return DatetimeSandbox(
        name=DATETIME_SANDBOX_NAME,
        match=_answers_nothing,
        handle=_no_answer,
        start=start,
        load=load,
        mode=RECORDED,
        inside_trace_only=inside_trace_only,
        start_at=fixed,
        offset=moved,
        packages=_checked_packages(packages),
    )


def install_for(sandbox: Sandbox) -> None:
    clock_reads.install(
        sandbox.packages if isinstance(sandbox, DatetimeSandbox) else ()
    )

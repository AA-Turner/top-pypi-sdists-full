from __future__ import annotations

from typing import Any

from bitfab.sandbox import (
    NO_RECORDING,
    STARTED_EMPTY,
    STARTED_WITH_NOTHING,
    SandboxStartCtx,
)

FAIL = "fail"
EMPTY = "empty"
WHEN_NO_RECORDING = (FAIL, EMPTY)
STARTED_FROM = "startedFrom"


def checked_when_no_recording(sandbox: str, value: Any) -> str:
    if value not in WHEN_NO_RECORDING:
        raise ValueError(
            f"The {sandbox} sandbox's when_no_recording must be "
            f"{' or '.join(repr(v) for v in WHEN_NO_RECORDING)}; got {value!r}."
        )
    return str(value)


def refuse_empty_start(sandbox: str, mode: str, value: Any) -> None:
    if checked_when_no_recording(sandbox, value) == EMPTY:
        raise ValueError(
            f'The {sandbox} sandbox takes no when_no_recording="{EMPTY}" in '
            f'mode="{mode}": it does not start from what the original trace '
            f"recorded from {sandbox}."
        )


def no_recording(ctx: SandboxStartCtx) -> bool:
    return ctx.original_trace_id is not None and ctx.recorded_modes is None


def start_mark(when: str) -> str:
    return STARTED_EMPTY if when == EMPTY else NO_RECORDING


def mark_start(
    state: dict[str, Any], ctx: SandboxStartCtx, when: str
) -> dict[str, Any]:
    if no_recording(ctx):
        state[STARTED_FROM] = start_mark(when)
    return state


def keep_mark(state: dict[str, Any], saved: Any, when: str) -> dict[str, Any]:
    if isinstance(saved, dict) and saved.get(STARTED_FROM) in STARTED_WITH_NOTHING:
        state[STARTED_FROM] = start_mark(when)
    return state


def fails_unrecorded(state: dict[str, Any]) -> bool:
    return state.get(STARTED_FROM) == NO_RECORDING


def started_empty(state: dict[str, Any]) -> bool:
    return state.get(STARTED_FROM) == STARTED_EMPTY


def no_recording_message(
    sandbox: str, service: str, mode: str, what: str, other_ways: str = ""
) -> str:
    return (
        f"The original trace has no {sandbox} recording, so the {sandbox} "
        f"sandbox cannot answer {what}. The trace was probably recorded "
        f"before {sandbox} recording was turned on. To replay it, do one of these: build the "
        "starting state from what your own functions returned, with "
        f'{service}_sandbox(start=...) and ctx.recorded_spans("your_function"); '
        f"{other_ways}mock the function that makes the call, so it returns its "
        f"recorded output; or start from an empty {sandbox}, with "
        f'sandboxes={{"{service}": {{"mode": "{mode}", "when_no_recording": '
        f'"{EMPTY}"}}}}. Traces recorded with '
        f'Bitfab(sandboxes={{"{service}": "{mode}"}}) replay without this.'
    )

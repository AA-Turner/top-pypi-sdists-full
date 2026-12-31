"""The Continuation State: what one Workflow Run hands to the next at Continue-As-New (ADR 0044).

One writer and one reader. ``save`` writes the latest version. ``load`` reads any version this
build knows: it runs the migration steps from the payload's version up to the latest, puts back
the tool copies the latest version leaves out, and validates the result. Nothing else knows the
layout of the payload.

Version 0 is the payload with no ``version`` key: the plain state, which every build has written
and every build still reads. Version 1 is the state with each listed MCP tool's copies carried
once (``carried_catalog``). A version this build does not know is refused, because an older
build would read it wrongly.

Each new version adds one step to ``MIGRATIONS``, from the body of the version before it to the
body of the next. The steps are plain JSON functions, so each only has to know what changed.
"""

from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from typing import Any

from pydantic import ConfigDict

from ...capabilities import carried_catalog
from ...model import RuntimeModel, validate_carried_state
from ...sandbox import SandboxContinuation
from ...session import runtime_state
from ...session.state import RuntimeSessionState
from ...session.transaction import runtime_state_image_omission

LATEST_VERSION = 1
VERSION_KEY = "version"
STATE_KEY = "state"

type Body = dict[str, Any]


class ContinuationState(RuntimeModel):
    # Continue-as-new can hand this state to another build. Keep the fields another build
    # added and write them back, as Harness Core ADR 0019 (persisted shapes are compatible
    # both ways) asks.
    model_config = ConfigDict(extra="allow")

    runtime: RuntimeSessionState
    sandbox: SandboxContinuation


class UnsupportedContinuationStateVersionError(ValueError):
    """A Continuation State is in a version this build does not read."""


def save(state: ContinuationState) -> dict[str, Any]:
    """The payload a Continue-As-New carries for ``state``: the latest version, with each listed
    copy carried once (``carried_catalog``). The only writer."""

    body = state.model_dump(mode="json", by_alias=True, exclude={"runtime"})
    body["runtime"] = runtime_state.save(state.runtime, carry=carried_catalog.without_tool_copies)
    return {VERSION_KEY: LATEST_VERSION, STATE_KEY: body}


def load(payload: Mapping[str, Any]) -> ContinuationState:
    """The Continuation State a payload holds. The only reader: it migrates the body to the latest
    version, then loads the runtime part through ``runtime_state`` with the copies put back, and
    validates the rest. The runtime part is validated by its own reader, so a migrated body is
    checked as the model it becomes. Both parts are read with ``validate_carried_state``: the
    state goes forward only and is never written back with ``saved_state_json`` (ADR 0050)."""

    version, body = _version_and_body(payload)
    for migrate in MIGRATIONS[version:]:
        body = migrate(body)
    if "runtime" in body:
        # Every version from 1 on leaves the listed copies out, so the runtime part is restored too.
        restore = carried_catalog.with_tool_copies if version >= 1 else _unchanged
        # The Continuation State goes forward only, so its runtime part is read as carried state.
        body["runtime"] = runtime_state.load(
            body["runtime"], restore=restore, read=validate_carried_state
        )
    loaded = validate_carried_state(ContinuationState, body)
    carried_catalog.share_tool_catalog(loaded.runtime)
    return loaded


def _unchanged(body: Body) -> Body:
    return body


@contextmanager
def older_image_omission(
    state: ContinuationState,
) -> Iterator[Callable[[int], tuple[ContinuationState, int, int]]]:
    """Yield the Runtime State's omission ladder wrapped in its Continuation State.

    Each call returns the latest Continuation State, that step's replacement delta, and the
    canonical retained-image count. A zero delta returns the identical latest Continuation
    State. The Runtime State owns the restore and its pending-call invariants.
    """

    current_state = state
    with runtime_state_image_omission(state.runtime) as omit:

        def keeping(keep_latest: int) -> tuple[ContinuationState, int, int]:
            nonlocal current_state
            smaller, replaced, images_kept = omit(keep_latest)
            if replaced:
                current_state = state.model_copy(update={"runtime": smaller})
            return current_state, replaced, images_kept

        yield keeping


def _version_and_body(payload: Mapping[str, Any]) -> tuple[int, Body]:
    if VERSION_KEY not in payload:
        return 0, dict(payload)
    version = payload[VERSION_KEY]
    is_int = isinstance(version, int) and not isinstance(version, bool)
    if not is_int or not 1 <= version <= LATEST_VERSION:
        raise UnsupportedContinuationStateVersionError(
            f"the Continuation State is version {version!r}; this build reads versions "
            f"0 to {LATEST_VERSION}"
        )
    body = payload.get(STATE_KEY)
    if not isinstance(body, dict):
        raise UnsupportedContinuationStateVersionError(
            f"the Continuation State of version {version} has no state"
        )
    return version, dict(body)


def v0_to_v1(body: Body) -> Body:
    """Version 0 carries every copy in full: version 1 has nothing to add to it."""

    return body


MIGRATIONS: tuple[Callable[[Body], Body], ...] = (v0_to_v1,)
assert len(MIGRATIONS) == LATEST_VERSION

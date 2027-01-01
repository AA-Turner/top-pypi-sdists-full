"""What Probe says of an old SDK: on a run it recorded (`probe run get`, `probe run check`; the server records
`runs.sdk_version`), and in the Python a script is about to run in (`probe exec`). Bugs fixed since still show, and a job that joined
a run with one may have sent no hardware readings."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from ...generated.run_hardware_gap import JOINED_HARDWARE_SDK, HardwareGap
from . import version

#: A smaller gap is said by the field alone: 50 releases is about a week of them.
OLD_SDK_RELEASES = 50
GAP_FIELD = "sdk_releases_behind"
#: The server's word for why the run stores no hardware readings (`Run.hardware_gap`).
HARDWARE_FIELD = "hardware_gap"


def describe_old_gap(sdk: object) -> str | None:
    """How far SDK version `sdk` is behind this CLI, when that is worth saying (`OLD_SDK_RELEASES`), else None: a
    smaller gap, a newer SDK, or no version to compare."""
    gap = version.count_releases_behind(sdk, version.VERSION)
    if gap is None:
        return "a major version older" if version.is_older(sdk, version.VERSION) else None
    return f"{gap} releases older" if gap >= OLD_SDK_RELEASES else None


def _describe_old_run(run: Mapping[str, Any]) -> str | None:
    """The one line about the SDK that recorded `run`: how old it is, that it sent no hardware readings, or both."""
    sdk = run.get("sdk_version")
    how_old = describe_old_gap(sdk)
    has_no_readings = run.get(HARDWARE_FIELD) == HardwareGap.OLD_SDK
    if how_old is None:
        return (f"The job sent no hardware readings: it ran Probe {sdk}. Update probe-research in its image to "
                f"{JOINED_HARDWARE_SDK} or later.") if has_no_readings else None
    line = f"written by Probe SDK {sdk}, {how_old} than this CLI ({version.VERSION}): bugs fixed since may show here"
    if has_no_readings:
        return f"{line}, and the job sent no hardware readings; upgrade probe-research in the job's image to {JOINED_HARDWARE_SDK} or later"
    return f"{line}; upgrade probe-research in the job's image"


def report_sdk_gap(data: Any, warn: Callable[[str], None], fields: str | None = None) -> Any:
    """`data` (a run, or its check) with `sdk_releases_behind`: how many releases its SDK is behind this CLI. An SDK
    `OLD_SDK_RELEASES` or more behind, one of an older major version (whose releases cannot be counted: no gap field), or
    one that sent no hardware readings for being old (`hardware_gap`) is also one `warn` line, unless `--fields` picked
    `fields`. A run with no version to compare (an older server, an unknown or newer SDK) is unchanged, but a field
    `--fields` names reads null, never unknown."""
    if not isinstance(data, dict):
        return data
    if not fields and (line := _describe_old_run(data)) is not None:
        warn(line)
    gap = version.count_releases_behind(data.get("sdk_version"), version.VERSION)
    named = {name.strip() for name in (fields or "").split(",")} & {"sdk_version", GAP_FIELD, HARDWARE_FIELD}
    return {**dict.fromkeys(named), **data, **({} if gap is None else {GAP_FIELD: gap})}

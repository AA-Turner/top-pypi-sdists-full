"""What Probe says of an old SDK: on a run it recorded (`probe run get`, `probe run check`; the server records
`runs.sdk_version`), and in the Python a script is about to run in (`probe exec`). Bugs fixed since still show."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from . import version

#: A smaller gap is said by the field alone: 50 releases is about a week of them.
OLD_SDK_RELEASES = 50
GAP_FIELD = "sdk_releases_behind"


def describe_old_gap(sdk: object) -> str | None:
    """How far SDK version `sdk` is behind this CLI, when that is worth saying (`OLD_SDK_RELEASES`), else None: a
    smaller gap, a newer SDK, or no version to compare."""
    gap = version.count_releases_behind(sdk, version.VERSION)
    if gap is None:
        return "a major version older" if version.is_older(sdk, version.VERSION) else None
    return f"{gap} releases older" if gap >= OLD_SDK_RELEASES else None


def report_sdk_gap(data: Any, warn: Callable[[str], None], fields: str | None = None) -> Any:
    """`data` (a run, or its check) with `sdk_releases_behind`: how many releases its SDK is behind this CLI. A gap of
    `OLD_SDK_RELEASES` or more, or an older major version (whose releases cannot be counted: no gap field), is also one
    `warn` line, unless `--fields` picked `fields`. A run with no version to compare (an older server, an unknown or
    newer SDK) is unchanged, but a field `--fields` names reads null, never unknown."""
    if not isinstance(data, dict):
        return data
    sdk = data.get("sdk_version")
    gap = version.count_releases_behind(sdk, version.VERSION)
    if not fields and (how_old := describe_old_gap(sdk)) is not None:
        warn(f"written by Probe SDK {sdk}, {how_old} than this CLI ({version.VERSION}): bugs fixed since may show here; "
             "upgrade probe-research in the job's image")
    if gap is None:
        named = {name.strip() for name in (fields or "").split(",")} & {"sdk_version", GAP_FIELD}
        return {**dict.fromkeys(named), **data}
    return {**data, GAP_FIELD: gap}

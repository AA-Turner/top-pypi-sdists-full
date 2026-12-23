"""What `probe run get` and `probe run check` say of a run an old Probe SDK recorded: a job image keeps the SDK it was
built with, so bugs fixed since still show in its runs. The server records the version (`runs.sdk_version`)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from . import version

#: A smaller gap is said by the field alone: 50 releases is about a week of them.
OLD_SDK_RELEASES = 50
GAP_FIELD = "sdk_releases_behind"


def report_sdk_gap(data: Any, warn: Callable[[str], None], fields: str | None = None) -> Any:
    """`data` (a run, or its check) with `sdk_releases_behind`: how many releases its SDK is behind this CLI. A gap of
    `OLD_SDK_RELEASES` or more, or an older major version (whose releases cannot be counted: no gap field), is also one
    `warn` line, unless `--fields` picked `fields`. A run with no version to compare (an older server, an unknown or
    newer SDK) is unchanged, but a field `--fields` names reads null, never unknown."""
    if not isinstance(data, dict):
        return data
    sdk = data.get("sdk_version")
    gap = version.count_releases_behind(sdk, version.VERSION)
    is_older_major = gap is None and version.is_older(sdk, version.VERSION)
    if not fields and (is_older_major or (gap or 0) >= OLD_SDK_RELEASES):
        how_old = "a major version older" if is_older_major else f"{gap} releases older"
        warn(f"written by Probe SDK {sdk}, {how_old} than this CLI ({version.VERSION}): bugs fixed since may show here; "
             "upgrade probe-research in the job's image")
    if gap is None:
        named = {name.strip() for name in (fields or "").split(",")} & {"sdk_version", GAP_FIELD}
        return {**dict.fromkeys(named), **data}
    return {**data, GAP_FIELD: gap}

"""Is this process older than its installed files? An update can swap them under a running Probe; new code must not
then load beside the old modules it holds (12-08: `cannot import name 'AFTER_KEY'`). A file no release before 0.824
shipped: an older process reads it from the new files, taking no name its held `version` lacks."""

from __future__ import annotations

from probe.foundation.version import version

def is_code_stale() -> bool:
    """Did an update swap the installed files under this process (the release on disk is not the one it loaded)?
    False in a source tree (no release on disk, then or now). Never raises."""
    read = getattr(version, "read_installed_version", None)
    if read is None:  # a release before the reader: older than these files
        return True
    try:
        found = read() or _read_metadata_version()
    except Exception:  # noqa: BLE001 -- cannot tell: the process goes on as before
        return False
    if found is None:  # no release on disk now: stale when it started from one (a swap mid-way, an uninstall)
        return version.VERSION != getattr(version, "SOURCE_TREE_VERSION", "0.0.0.dev0")
    return found != version.VERSION


def _read_metadata_version() -> str | None:
    """The release `importlib.metadata` finds (an egg-info or other install the dist-info reader skips), else None."""
    from importlib import metadata  # noqa: PLC0415 -- only when the reader found none (~40 ms)

    try:
        return metadata.version(getattr(version, "DISTRIBUTION", "probe-research"))
    except metadata.PackageNotFoundError:
        return None

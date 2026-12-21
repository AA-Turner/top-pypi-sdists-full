"""client.runs.allow_file(): upload one file a run's code snapshot held back as a possible key (D14 c, rev 2; twin:
app/files/artifacts).

Any hold can be allowed (a rule, an unfinished scan, a key file's name). The exact bytes go up as ONE complete
capture row of the run (never through `log_artifact`, which redacts); the snapshot row is never rewritten: that row
IS the allow record, its author and time the server's. A `.probeallow` line lets later runs upload it too, only for a
file committed at HEAD with these bytes (E10)."""

from __future__ import annotations

import hashlib
import os
import stat
from dataclasses import dataclass
from datetime import date
from typing import Any

from ..... import errors

#: The `skipped` reasons of a file the content gate or the name rules held back.
HELD_REASONS = frozenset({"secret", "scan_budget", "uninspectable"})
#: Why no `.probeallow` line was written, by case.
RUN_ONLY_ASKED = "you passed --this-run-only"
RUN_ONLY_FENCED = "a sandboxed agent's `probe` runs no git, so it cannot tell the file is committed"
RUN_ONLY_NOT_WRITTEN = "the `.probeallow` line could not be written"
RUN_ONLY_NOT_AT_HEAD = (
    "it is not committed at HEAD with these bytes, and a line would publish the hash of a file the repo does not hold"
)


@dataclass(frozen=True)
class AllowedFile:
    """What `allow_file` uploaded and where it pinned it."""

    run_id: str
    path: str
    sha256: str
    size: int
    #: Why it was held, in words ("looks like a GitHub token, line 3").
    held_because: str
    #: A vendor's key shape or a key file's name: if it is a real key, rotate it.
    is_known_key_shape: bool
    #: Storage already held these bytes (this run's or another's), so none were sent.
    is_already_stored: bool
    #: The `.probeallow` written, or None (then ``run_only_reason`` says why).
    allow_file_path: str | None
    run_only_reason: str | None


def allow_file(client: Any, run: str, path: str, *, cwd: str | None = None, is_this_run_only: bool = False) -> AllowedFile:
    """Upload ``path`` (relative to ``cwd``, the folder the run captured) into run ``run``'s snapshot. Refuses a
    per-run token, a path outside the folder, a file the run did not hold back, and one whose size (or sha256, for
    a file of 1 MiB and up) differs from what the run recorded."""
    from .....capture import code as _snapshot
    from .....run import upload_capture_file
    from .....settings.settings import RUN_TOKEN_PREFIX

    if str(getattr(client.settings, "token", "") or "").startswith(RUN_TOKEN_PREFIX):
        raise errors.BadArgument(
            "a run's own token cannot allow a held-back file: run `probe run allow-file` from your own shell",
            argument="token",
        )
    root = os.path.abspath(cwd or os.getcwd())
    rel = _to_tree_path(path, root)
    row = client.get_run(run)
    run_id = str(row["id"])
    skip, entry = _find_hold(client, row, rel)
    sha256, size, mode = _read_file(os.path.join(root, rel))
    _check_same_file(rel, entry, sha256, size)
    stored = upload_capture_file(client, run_id, root, {"path": rel, "sha256": sha256, "size": size, "mode": mode})
    if stored.get("n_files") != 1:
        why = next((u["reason"] for u in stored.get("unstored") or []), "storage did not confirm it")
        raise errors.RosError(f"{rel} was not uploaded: {why}")
    try:
        saved, run_only = _pin_bytes(root, rel, sha256, skip, is_this_run_only=is_this_run_only)
    except (OSError, errors.RosError) as exc:
        # The upload is done and confirmed: a line that could not be written never turns it into a failure.
        saved, run_only = None, f"{RUN_ONLY_NOT_WRITTEN}: {exc}"
    return AllowedFile(
        run_id=run_id, path=rel, sha256=sha256, size=size, held_because=_snapshot.describe_hold(skip),
        is_known_key_shape=_snapshot.is_known_key_shape(skip), is_already_stored=bool(stored.get("n_deduped")),
        allow_file_path=saved, run_only_reason=run_only,
    )


def _to_tree_path(path: str, root: str) -> str:
    """``path`` as the manifest spells it: POSIX, relative to ``root``. Refused when it leaves ``root``."""
    from .....capture import code as _snapshot

    full = os.path.normpath(os.path.join(root, os.path.expanduser(path)))
    try:
        rel = os.path.relpath(full, root).replace(os.sep, "/")
        real_root = os.path.realpath(root)
        # A linked folder on the way (`conf -> ~/.ssh`) leaves the folder too: never upload bytes from outside it.
        is_inside = _snapshot.is_inside_tree(rel) and os.path.commonpath([real_root, os.path.realpath(full)]) == real_root
    except ValueError:  # Windows: a path or a link on another drive (`D:\\`) shares no path with the root
        is_inside = False
    if not is_inside:
        raise errors.BadArgument(f"{path} is outside {root}: pass --cwd the folder the run captured", argument="path")
    return rel


def _find_hold(client: Any, row: dict, rel: str) -> tuple[dict, dict | None]:
    """``(the run's skipped entry for rel, its withheld manifest entry or None)``, from the execution record."""
    env_ref = row.get("env_ref") or (row.get("metadata") or {}).get("env_ref")
    if not env_ref:
        raise errors.BadArgument(
            "this run has no code record yet (its outbox may still be sending it): try again once it lands",
            argument="run",
        )
    record = client.transport.get(f"/v1/execution-records/{env_ref}") or {}
    manifest = (record.get("code") or {}).get("manifest") or {}
    held = [
        s for s in manifest.get("skipped") or []
        if isinstance(s, dict) and s.get("reason") in HELD_REASONS and s.get("path") == rel
    ]
    if not held:
        others = sorted(
            str(s.get("path")) for s in manifest.get("skipped") or []
            if isinstance(s, dict) and s.get("reason") in HELD_REASONS
        )
        listed = f"; held back on it: {', '.join(others[:5])}" if others else ""
        raise errors.BadArgument(f"{rel} was not held back on this run{listed}", argument="path")
    entry = next(
        (e for e in manifest.get("entries") or [] if e.get("path") == rel and e.get("source") == "withheld"), None
    )
    return held[0], entry


def _read_file(full: str) -> tuple[str, int, str]:
    """``(sha256, size, git mode)`` of a regular file, never through a symlink."""
    try:
        info = os.lstat(full)
    except OSError:
        raise errors.BadArgument(f"{full} is not there to upload", argument="path") from None
    if not stat.S_ISREG(info.st_mode):
        raise errors.BadArgument(f"{full} is not a regular file (a link or a folder)", argument="path")
    digest = hashlib.sha256()
    size = 0
    with open(full, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size, "100755" if info.st_mode & stat.S_IXUSR else "100644"


def _check_same_file(rel: str, entry: dict | None, sha256: str, size: int) -> None:
    """The run's record has the size (and from 1 MiB the sha256): today's file must match it (D14 c)."""
    if entry is None:
        return  # a file held by its name has no entry, so nothing to compare
    if entry.get("size") is not None and int(entry["size"]) != size:
        raise errors.BadArgument(
            f"{rel} is {size} bytes now but {entry['size']} when the run held it back: it changed since, "
            "so it is not the file the run used",
            argument="path",
        )
    if entry.get("sha256") and entry["sha256"] != sha256:
        raise errors.BadArgument(
            f"{rel} has other bytes than when the run held it back: it changed since, so it is not the file the run used",
            argument="path",
        )


def _pin_bytes(root: str, rel: str, sha256: str, skip: dict, *, is_this_run_only: bool) -> tuple[str | None, str | None]:
    """Write the `.probeallow` line when allowed: ``(its file, None)``, else ``(None, why not)``."""
    from .....capture import code as _snapshot
    from probe.foundation.service_api.env import CALLER_FENCED_ENV

    if is_this_run_only:
        return None, RUN_ONLY_ASKED
    if os.environ.get(CALLER_FENCED_ENV) == "1":
        return None, RUN_ONLY_FENCED
    if not _snapshot.is_same_as_head(root, rel, sha256):
        return None, RUN_ONLY_NOT_AT_HEAD
    allow = _snapshot.AllowList.load(root)
    rules = "+".join(str(r) for r in skip.get("rules") or ()) or str(skip.get("found_in") or "name")
    lines = [str(n) for n in skip.get("lines") or ()][:5]
    where = f", line{'s' if len(lines) > 1 else ''} {', '.join(lines)}" if lines else ""
    allow.save_line(rel, sha256, f"{rules}{where}, {date.today().isoformat()} (probe run allow-file)")
    return allow.path, None

# @scry.entry
# id: code.track-alias~be53c1cd
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:track-rename", "track-rename", "topic:tracks", "tracks",
#        "kind:code", "code"]
# summary: >
#   Renaming a track. The folder moves to the new name and a relative
#   symlink is left at the old one, so old paths, /t/<old> links and old
#   wake IDs keep resolving. A symlink in tracks/ is an alias, not a
#   track: every pass that walks the track folders skips it, and every
#   entry point that takes a track name turns an old name into the new
#   one with canonical(). Also: reflect track rename, track alias, old
#   track name, worker-001, general-worker, symlinked track folder.
# rationale: >
#   Without one rule for the alias, a pass that walks tracks/ would see
#   the track twice and could start two wakes, count its cost twice or
#   send a notification twice.
# applies: >
#   renaming a track, writing a loop over the track folders, resolving a
#   track name given by a person or an old link
# seeded_questions:
#   - "How do I rename a track?"
#   - "Why is there a symlink in agent/runtime/tracks/?"
#   - "track alias canonical name"
# @scry.entry.end
"""Track rename and the old-name alias it leaves behind."""

from __future__ import annotations

import os
import re
from pathlib import Path

_HEADING = "# Track: "


def is_alias(track_dir: Path) -> bool:
    """True when this entry of tracks/ is an old name, not a track."""
    return Path(track_dir).is_symlink()


def canonical(name: str, tracks_dir: Path | None = None) -> str:
    """The present name of the track ``name`` refers to.

    A name that is not an alias (including one that does not exist) is
    returned as given. An alias that points outside tracks/ is returned
    as given too.
    """
    if not name or "/" in name or name.startswith("."):
        return name
    if tracks_dir is None:
        from agent.lib.root import resolve_project_root

        tracks_dir = resolve_project_root() / "agent" / "runtime" / "tracks"
    path = Path(tracks_dir) / name
    if not path.is_symlink():
        return name
    target = Path(os.path.realpath(path))
    if target.parent != Path(os.path.realpath(tracks_dir)) or not target.is_dir():
        return name
    return target.name


def _live_locks(track_dir: Path) -> list[Path]:
    """The wake.lock files under a track whose process is alive."""
    live = []
    for lock in [track_dir / "wake.lock", *track_dir.glob(".instances/*/wake.lock")]:
        try:
            pid = int(lock.read_text().split()[0])
            os.kill(pid, 0)
        except PermissionError:
            live.append(lock)
        except (OSError, ValueError, IndexError):
            continue
        else:
            live.append(lock)
    return live


def _rewrite(path: Path, pattern: str, repl: str) -> None:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return
    new = re.sub(pattern, repl, text, flags=re.MULTILINE)
    if new != text:
        path.write_text(new, encoding="utf-8")


def rename(old: str, new: str, tracks_dir: Path) -> dict:
    """Rename track ``old`` to ``new``. Returns {"ok": bool, "message": str}.

    Refused, with nothing changed, when ``old`` is not a track, ``new``
    is taken or not a valid name, or a wake of ``old`` is running.
    """
    from agent.cli.ops.track import _track_name_refusal
    from agent.runtime.track_flags import clear_manual, set_manual

    def refuse(message: str) -> dict:
        return {"ok": False, "message": message}

    refusal = _track_name_refusal(new)
    if refusal is not None:
        return refuse(refusal["message"])
    tracks_dir = Path(tracks_dir)
    src, dst = tracks_dir / old, tracks_dir / new
    if src.is_symlink() or not (src / "wake.md").is_file():
        return refuse(f"Track '{old}' not found")
    if (src / "human.flag").exists():
        return refuse(f"Track '{old}' is a person's track and cannot be renamed")
    wakes = tracks_dir.parent / "wakes"
    for taken in (dst, wakes / new):
        if taken.exists() or taken.is_symlink():
            return refuse(f"'{new}' is already taken: {taken}")

    # manual.flag stops the dispatcher from starting a wake mid-move.
    paused_here = set_manual(src)
    live = _live_locks(src)
    if live:
        if paused_here:
            clear_manual(src)
        return refuse(f"Track '{old}' has a running wake ({live[0]}); nothing changed")

    moved: list[tuple[Path, Path]] = []
    try:
        for a, b in ((src, dst), (wakes / old, wakes / new)):
            if a.is_dir() and not a.is_symlink():
                os.rename(a, b)
                moved.append((a, b))
                os.symlink(b.name, a, target_is_directory=True)
    except OSError as exc:
        for a, b in reversed(moved):
            if a.is_symlink():
                a.unlink()
            os.rename(b, a)
        if paused_here:
            clear_manual(src)
        return refuse(f"Rename failed, nothing changed: {exc}")

    name = re.escape(old)
    _rewrite(dst / "wake.md", rf"^{_HEADING}{name}\s*$", f"{_HEADING}{new}")
    for status in [dst / "status.yaml", *dst.glob(".instances/*/status.yaml")]:
        _rewrite(status, rf"^track: {name}$", f"track: {new}")
    if paused_here:
        clear_manual(dst)

    # A live board under the new name; the old board keeps its posts.
    try:
        from agent.lib import channels

        board_root = channels.channels_root_for_tracks_dir(tracks_dir)
        if board_root is not None:
            channels.provision_live_board(new, channels_root=board_root)
    except Exception:  # noqa: BLE001 - the board is made on first post too
        pass
    return {"ok": True, "message": f"Track '{old}' renamed to '{new}'. "
            f"'{old}' stays as an alias for old links and wake IDs."}

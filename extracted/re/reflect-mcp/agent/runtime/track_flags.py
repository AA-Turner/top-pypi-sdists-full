# @scry.entry
# id: internal.track-flags~3a1c9b42
# kind: internal
# status: active
# weight: 0.7
# tags:
#   - "topic:track-flags"
#   - "track-flags"
#   - "topic:auto-manual"
#   - "auto-manual"
#   - "scope:substrate"
#   - "substrate"
#   - "topic:dispatcher"
#   - "dispatcher"
# summary: >
#   Shared helper for the auto/manual cron-firing disposition of a track.
#   Canonical filename is manual.flag; legacy disabled.flag is still accepted
#   so the dual-accept migration window does not break existing tracks.
#   Functions: is_manual(track_dir), set_manual(track_dir),
#   clear_manual(track_dir). Also: manual.flag, disabled.flag, legacy flag,
#   cron-firing disposition, dispatcher gating, enable disable rename.
# rationale: >
#   Inlining the dual-check at every read site would scatter the legacy
#   compatibility surface across the dispatcher, CLI, doctor, and dashboard.
#   A single helper keeps the migration window narrow and the eventual
#   commit-3 cleanup mechanical.
# applies: gating cron dispatch, reading track manual/disabled state,
#   enabling/disabling a track via CLI or TUI, removing the legacy
#   disabled.flag compatibility in commit-3
# seeded_questions:
#   - "How do I check if a track is in manual mode?"
#   - "manual.flag vs disabled.flag"
#   - "track auto manual rename helper"
#   - "where does manual.flag get written"
# @scry.entry.end
"""Track auto/manual disposition flag helper.

A track is in **manual** mode when it carries a `manual.flag` file in its
track directory. Manual tracks are skipped by the cron dispatcher; they
can still be woken explicitly via `reflect wake start <track>`.

`disabled.flag` is the legacy filename for the same disposition. The
runtime accepts both during the dual-accept migration window. Going
forward, only `manual.flag` is written.
"""

from __future__ import annotations

from pathlib import Path

MANUAL_FLAG = "manual.flag"
LEGACY_DISABLED_FLAG = "disabled.flag"
HUMAN_FLAG = "human.flag"


def is_human(track_dir: Path) -> bool:
    """Return True if *track_dir* is a human-inbox track (carries ``human.flag``).

    Human-inbox tracks are surfaces for human-targeted messages (e.g. the
    ``originator`` track). They MUST NEVER be wake-fired — neither by cron,
    nor by ``interrupt_track``, nor by ``reflect wake start``, nor by the
    MCP ``wake(action="start")`` surface. The wake supervisor itself also
    refuses to run on a human track as belt-and-suspenders.
    """
    return (track_dir / HUMAN_FLAG).exists()


def is_manual(track_dir: Path) -> bool:
    """Return True if *track_dir* is in manual (non-cron-firing) mode.

    Accepts either ``manual.flag`` (canonical) or ``disabled.flag``
    (legacy) — they are equivalent until the legacy flag is dropped in
    a future commit.
    """
    return (
        (track_dir / MANUAL_FLAG).exists()
        or (track_dir / LEGACY_DISABLED_FLAG).exists()
    )


def set_manual(track_dir: Path) -> bool:
    """Mark *track_dir* as manual. Returns True iff a new flag was written.

    Writes ``manual.flag``. If the track is already manual (either flag
    present), this is a no-op and returns False. Does NOT remove an
    existing legacy ``disabled.flag`` — that cleanup happens via the
    one-shot mass rename, not on every disable call.
    """
    if is_manual(track_dir):
        return False
    (track_dir / MANUAL_FLAG).touch()
    return True


def clear_manual(track_dir: Path) -> bool:
    """Mark *track_dir* as auto (cron-firing). Returns True iff a flag was removed.

    Removes both ``manual.flag`` and ``disabled.flag`` if present, so a
    legacy-flagged track is fully restored to auto on enable.
    """
    removed = False
    for name in (MANUAL_FLAG, LEGACY_DISABLED_FLAG):
        path = track_dir / name
        if path.exists():
            try:
                path.unlink()
                removed = True
            except FileNotFoundError:
                pass  # race: another writer beat us — fine
    return removed

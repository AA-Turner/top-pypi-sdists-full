"""Dashboard TUI — live multi-track status for reflect dashboard.

Design notes:
- Polling model: set_interval(1.0, ...) for table refresh, 500ms for tail view.
  No inotify — deliberate choice. Keeps deps minimal and works on NFS/remote
  filesystems without kernel-level FS event support.
- Cost column reads /tmp/reflect-wake-cost-{track}.json for {"usd": float}.
  This file is not yet written by the wake runtime — column always shows '-'
  until wired up. Lazy approach by design: the file is optional.
- Expand/collapse rebuilds table rows (simplest DataTable approach — clear +
  re-add). DataTable doesn't support nested rows natively.
"""
from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess
import time
import zlib
from pathlib import Path
from typing import Optional

import yaml

from rich.text import Text
from textual.app import App, ComposeResult, Screen
from textual.binding import Binding
from textual.events import Key
from textual.widgets import DataTable, Header, Input, Label, Static
from textual.containers import Container, Vertical, VerticalScroll

from .inbox_app import _apply_mouse_capture
from agent.lib.roots import instance_root


# v0.4.91 (item 33 escalation): canonical shortcuts-bar text, used both
# at compose-time and when toggling out of selection mode in
# _refresh_select_mode_indicator. ⟨v⟩ Select added; bar overflows ~120
# cols intentionally — Textual truncates with markup=False without
# leaking Rich-markup interpretation (v0.4.78 fix).
_SHORTCUTS_BAR_TEXT = (
    " ⟨j/k⟩ Move  ⟨spc⟩ Expand  ⟨enter⟩ Session  ⟨tab⟩ Focus  "
    "⟨+/-⟩ Resize  ⟨e⟩ En/Dis  ⟨i⟩ Inbox  ⟨I⟩ Orig.Inbox  ⟨O⟩ Sort  "
    "⟨v⟩ Select  ⟨s⟩ Start  ⟨x⟩ Stop  ⟨/⟩ Filter  ⟨q⟩ Quit "
)


# ── helpers ────────────────────────────────────────────────────────────────


def _is_pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except (OSError, ProcessLookupError):
        return False


def _read_lock_pid(lock_path: Path) -> Optional[int]:
    try:
        content = lock_path.read_text().strip()
        for line in content.splitlines():
            line = line.strip()
            if line.isdigit():
                return int(line)
    except (OSError, ValueError):
        pass
    return None


def _track_state(track_dir: Path) -> str:
    from agent.cli.ops.track import _resolve_track_state
    return _resolve_track_state(track_dir)


_STATE_ICON = {
    "running": "●",
    "paused": "⏸",
    "idle": "◌",
    "disabled": "⊘",
    "disabled · running": "⊘●",
    "disabled · paused": "⊘⏸",
}


def _fmt_runtime(last_wake_start_path: Path) -> str:
    try:
        epoch = float(last_wake_start_path.read_text().strip())
        elapsed = int(time.time() - epoch)
        if elapsed < 0:
            return "-"
        mins, secs = divmod(elapsed, 60)
        if mins:
            return f"{mins}m{secs:02d}s"
        return f"{secs}s"
    except (OSError, ValueError):
        return "-"


def _fmt_activity(track_name: str) -> str:
    log_path = Path(f"/tmp/reflect-tick-{track_name}.log")
    try:
        lines = log_path.read_text().splitlines()[-20:]
    except OSError:
        return "-"
    emoji_starts = "🔧🧠💭📝🔍✅❌⚡🌐📦🗂️💡🚀📊"
    for line in reversed(lines):
        if line and line[0] in emoji_starts:
            return line[:30]
    return "-"


def _fmt_cost(track_name: str) -> str:
    cost_path = Path(f"/tmp/reflect-wake-cost-{track_name}.json")
    try:
        data = json.loads(cost_path.read_text())
        usd = float(data.get("usd", 0.0))
        return f"${usd:.4f}"
    except (OSError, ValueError, KeyError, json.JSONDecodeError):
        return "-"


def _unread_count(track_dir: Path) -> int:
    """Count unread inbox messages. P9: reads from inbox/ (unified), not inbox/from-originator/."""
    inbox_dir = track_dir / "inbox"
    if not inbox_dir.exists():
        return 0
    consumed_dir = inbox_dir / ".consumed"
    # Only count .md files directly in inbox/, not subdirs
    all_md = {p.name for p in inbox_dir.glob("*.md")}
    consumed_md: set[str] = set()
    if consumed_dir.exists():
        consumed_md = {p.name for p in consumed_dir.glob("*.md")}
    count = len(all_md - consumed_md)
    # Also count inbox/.routing-n0/ messages (n=0 staging for multi-instance tracks; v0.9.58+)
    routing_n0_dir = inbox_dir / ".routing-n0"
    if routing_n0_dir.exists():
        count += sum(1 for _ in routing_n0_dir.glob("*.md"))
    return count


def _followup_count(track_dir: Path) -> int:
    """Count active (non-completed, non-blocked) followups for a track.

    Per protocol P9: followup/*.md is active work; followup/.completed/ and
    followup/blocked-on-trigger/ are excluded. Other dotfile subdirs are
    excluded by the top-level .md glob.
    """
    followup_dir = track_dir / "followup"
    if not followup_dir.exists():
        return 0
    return sum(1 for _ in followup_dir.glob("*.md"))


def _active_instance_count(track_dir: Path) -> int:
    """Count running synthetic-instance wakes (n>=1) for a track.

    Checks .instances/{n}/wake.lock files for live PIDs.
    Returns 0 for tracks with no .instances/ dir or no live instances.
    (design.synthetic-track-instances~e05399ab §Q5 dashboard badge)
    """
    instances_dir = track_dir / ".instances"
    if not instances_dir.is_dir():
        return 0
    count = 0
    for inst in instances_dir.iterdir():
        if not inst.is_dir() or inst.name.startswith("."):
            continue
        lock = inst / "wake.lock"
        if not lock.is_file():
            continue
        try:
            pid = int(lock.read_text().strip().splitlines()[0])
            import os as _os
            _os.kill(pid, 0)
            count += 1
        except (ValueError, OSError, ProcessLookupError):
            continue
    return count


def _dispatch_status() -> str:
    log = Path("/tmp/reflect-dispatch.log")
    try:
        mtime = log.stat().st_mtime
        ago = int(time.time() - mtime)
        if ago > 300:
            return f"⚠ stale ({ago}s ago)"
        return f"✓ {ago}s ago"
    except OSError:
        return "⚠ no log"


# v0.4.78 item 29 (originator 2026-05-20T11:36Z): per-track active
# deliverable file. Workers self-declare their current deliverable by
# writing `agent/runtime/tracks/<track>/state/active-deliverable.yaml`
# (schema: {deliverable: <id>, set_at: <ts>}). The dashboard reads it
# read-only and displays the slug portion. Absence ⇒ "ambient" (the
# track is not scoped to a specific deliverable).
_AMBIENT_DELIVERABLE = "ambient"


def _active_deliverable(track_dir: Path) -> str:
    """Read state/active-deliverable.yaml; return the deliverable slug.

    Returns the slug portion of the ID (between the leading kind prefix
    and the trailing ``~hash``). When the file is missing, malformed,
    or the value is null/blank, returns the ``_AMBIENT_DELIVERABLE``
    sentinel so the cell renders as a clear non-scoped indicator.

    Example: ``deliverable.customer-instance-d4~abcd1234`` → ``customer-instance-d4``.
    """
    p = track_dir / "state" / "active-deliverable.yaml"
    try:
        if not p.exists():
            return _AMBIENT_DELIVERABLE
        data = yaml.safe_load(p.read_text())
    except (OSError, yaml.YAMLError):
        return _AMBIENT_DELIVERABLE
    if not isinstance(data, dict):
        return _AMBIENT_DELIVERABLE
    raw = data.get("deliverable")
    if not isinstance(raw, str) or not raw.strip():
        return _AMBIENT_DELIVERABLE
    slug = raw.strip()
    # Strip the canonical ``deliverable.`` prefix when present so the
    # column reads as `customer-instance-d4` rather than
    # `deliverable.customer-instance-d4~hash`.
    if "." in slug:
        # Match the loose kind-prefix convention: kind.slug~hash. We
        # split on the first dot — anything before is the kind tag.
        prefix, _, after = slug.partition(".")
        # Only strip when the prefix looks like a scry kind tag
        # (lowercase letters / dashes only) — leaves arbitrary user
        # strings untouched.
        if prefix and prefix.replace("-", "").isalpha():
            slug = after
    if "~" in slug:
        slug = slug.split("~", 1)[0]
    return slug or _AMBIENT_DELIVERABLE


# v0.4.77 item 23: column-sort sortable column names. The set determines
# which `sort_column` config values are honored on load.
# v0.4.78 item 29: `deliverable` joins the sortable set so the
# active-deliverable column can be hotkey-sorted alongside the others.
_SORTABLE_COLUMNS = frozenset(
    {"name", "activity", "runtime", "inbox", "followup", "cost", "state", "deliverable"}
)

# v0.4.94 (originator 2026-05-21T08:48Z): order in which the ⟨O⟩ hotkey
# advances the sort. Matches column display order so each press walks
# left-to-right across the visible header. Membership is a subset of
# _SORTABLE_COLUMNS — any addition there should also be added here at
# the appropriate display position.
_SORT_CYCLE_ORDER: tuple[str, ...] = (
    "state",
    "name",
    "activity",
    "runtime",
    "inbox",
    "followup",
    "deliverable",
    "cost",
)

# v0.4.96 (originator 2026-05-21T09:19Z): per-column natural sort
# direction. Numeric / count columns default to ``desc`` so the tracks
# with the largest value (most inbox messages, longest runtime, highest
# cost) float to the top. Text columns default to ``asc`` (alphabetical).
# Activity stays in the text bucket because its `_sort_value` key
# already negates the timestamp so newest sorts first under ``asc``.
_NUMERIC_COLUMNS = frozenset({"runtime", "inbox", "followup", "cost"})


def _default_sort_direction(column: str) -> str:
    """Return the natural sort direction for ``column``.

    Numeric columns (runtime, inbox, followup, cost) default to
    ``desc`` so the row with the highest value is on top. Text and
    state columns default to ``asc``.
    """
    return "desc" if column in _NUMERIC_COLUMNS else "asc"


# Triage-rank for state sort (item 23). Lower rank floats to top in `asc`
# direction; running first, disabled last. Matches the default-sort
# grouping in _sort_key.
_STATE_RANK = {
    "running": 0, "disabled · running": 0,
    "paused": 1, "disabled · paused": 1,
    "stale-lock": 2,
    "idle": 3,
    "disabled": 4,
}


def _sort_value(name: str, column: str, state: str, track_dir: Path):
    """Return a comparable value for sort `column` on track `name`.

    Designed for use as a key fn in `sorted()`. All branches return a
    (primary, name) tuple so ties break by track name — deterministic
    across reloads. `column` must be a member of `_SORTABLE_COLUMNS`;
    caller is expected to validate.
    """
    if column == "name":
        return (name.lower(), name)
    if column == "state":
        return (_STATE_RANK.get(state, 99), name.lower())
    if column == "activity":
        lw_path = track_dir / "last-wake.timestamp"
        try:
            ts = int(lw_path.read_text().strip())
        except (OSError, ValueError):
            ts = 0
        # Larger ts → more recent; we want recent first in `asc` direction,
        # so negate. Direction-flip in _refresh_table then puts oldest first
        # on `desc`. This matches the originator's mental model "sort by
        # last activity — newest first by default".
        return (-ts, name.lower())
    if column == "runtime":
        lw_start = track_dir / "last-wake-start.timestamp"
        try:
            epoch = float(lw_start.read_text().strip())
            elapsed = max(0, int(time.time() - epoch))
        except (OSError, ValueError):
            elapsed = -1  # tracks without runtime sort to the bottom in asc
        return (elapsed, name.lower())
    if column == "inbox":
        return (_unread_count(track_dir), name.lower())
    if column == "followup":
        return (_followup_count(track_dir), name.lower())
    if column == "cost":
        cost_path = Path(f"/tmp/reflect-wake-cost-{name}.json")
        try:
            data = json.loads(cost_path.read_text())
            usd = float(data.get("usd", 0.0))
        except (OSError, ValueError, KeyError, json.JSONDecodeError):
            usd = -1.0
        return (usd, name.lower())
    if column == "deliverable":
        # Sort lexically by slug. The `_AMBIENT_DELIVERABLE` sentinel
        # ("ambient") sorts among its alphabetical neighbors — operators
        # who want scoped tracks first can toggle `desc`.
        return (_active_deliverable(track_dir).lower(), name.lower())
    # Fallback — should never reach because caller validates.
    return (name.lower(),)


def _sort_is_missing(name: str, column: str, state: str, track_dir: Path) -> bool:
    """Return True when ``column`` would render as ``-`` for this track.

    v0.4.96 (originator 2026-05-21T09:19Z). Em-dash rows must sink to
    the bottom of the table regardless of sort direction: a missing
    value is not a small number, it is a no-value, and the operator
    wants real values clustered together at the top. Match the cell
    rendering logic in ``_refresh_table`` so the sort partition lines
    up exactly with what the operator sees.

    Numeric / count columns only — text columns (name, state, activity,
    deliverable) don't render em-dashes, so callers should not invoke
    this for them.
    """
    is_active = ("running" in state) or ("paused" in state)
    if column == "runtime":
        if not is_active:
            return True
        return _fmt_runtime(track_dir / "last-wake-start.timestamp") == "-"
    if column == "cost":
        if not is_active:
            return True
        return _fmt_cost(name) == "-"
    if column == "inbox":
        return _unread_count(track_dir) == 0
    if column == "followup":
        return _followup_count(track_dir) == 0
    return False


def _sort_key(name: str, state: str, track_dir: Path) -> tuple:
    # disabled·running/paused sort alongside their enabled counterparts so live
    # wakes always float to the top regardless of dispatcher state.
    order = {
        "running": 0, "disabled · running": 0,
        "paused": 1, "disabled · paused": 1,
        "stale-lock": 2,
        "idle": 3,
        "disabled": 4,
    }
    rank = order.get(state, 3)
    lw_path = track_dir / "last-wake.timestamp"
    try:
        ts = int(lw_path.read_text().strip())
    except (OSError, ValueError):
        ts = 0
    return (rank, -ts)


# Curated palette for the per-track status-bar color. Buckets only into
# vibrant, medium, and pastel hues — no browns, olives, mustardy yellows,
# or muddy mid-tones. Indexed by a stable crc32 hash of the track name so
# a given track always renders with the same color across runs.
_TRACK_PALETTE: list[str] = [
    # Vibrant
    "#FF1744", "#FF4081", "#E91E63", "#9C27B0", "#673AB7",
    "#3F51B5", "#2196F3", "#00BCD4", "#009688", "#4CAF50",
    "#8BC34A", "#FF5722", "#FF9800",
    # Medium
    "#FF6B6B", "#4ECDC4", "#45B7D1", "#FFA07A", "#98D8C8",
    "#7FB3D5", "#F1948A",
    # Pastel
    "#FFB6C1", "#B5EAD7", "#C7CEEA", "#C2F0FC", "#E0BBE4",
    "#FEC8D8", "#FFDFD3", "#B3E5FC", "#80DEEA",
]


def _track_color(name: str) -> tuple[str, str]:
    """Return (background_hex, foreground_hex) for a track's status bar.

    Stable across runs: same name → same color. Foreground is black or
    white depending on background luminance for legibility.
    """
    bucket = zlib.crc32(name.encode("utf-8")) % len(_TRACK_PALETTE)
    bg = _TRACK_PALETTE[bucket]
    r = int(bg[1:3], 16)
    g = int(bg[3:5], 16)
    b = int(bg[5:7], 16)
    luminance = 0.299 * r + 0.587 * g + 0.114 * b
    fg = "#000000" if luminance > 140 else "#FFFFFF"
    return bg, fg


# Semantic ANSI color for the canonical state strings produced by
# _resolve_track_state. Read at-a-glance health: green = alive,
# magenta = paused, dim = idle/disabled, yellow = needs attention.
def _state_color(state: str) -> str:
    if "running" in state:
        return "green"
    if "paused" in state:
        return "magenta"
    if state == "stale-lock":
        return "yellow"
    if state == "disabled":
        return "bright_black"
    # idle (and any unknown/composite state) gets cyan
    return "cyan"


# ── status-cell helper (spec.dashboard-column-layout-v2~3370f397) ──────────


_EM_DASH = "—"  # U+2014 — non-current sentinel per FR3
_ELLIPSIS = "…"  # U+2026 right-side truncation marker per FR5


# ── responsive-column layout (item 22, originator 2026-05-20T10:31Z) ──────
#
# Background: the dashboard table has eleven columns. Seven are fixed-min
# (never grow regardless of terminal width); four are content-bearing
# flex columns that benefit from extra room when the terminal is wide.
#
# At narrow widths (≤ ~143 cols) the flex columns hold their declared
# minima — exactly the widths the dashboard has shipped with since
# spec.dashboard-column-layout-v2~3370f397 FR4. At wider terminals the
# extra space is distributed to the flex columns proportionally to their
# weights (activity has the most content on average, blocked has the
# least), giving the operator a luxurious view at 200+ cols without
# wasting screen real-estate on fixed columns whose content does not
# benefit from extra width (state words are short, cost is a number).

_FIXED_COLUMN_WIDTHS: dict[str, int] = {
    "expand": 3,    # ▸/▾
    "state": 20,
    "name": 24,
    "runtime": 10,
    "inbox": 4,     # 📨
    "followup": 4,  # ✅
    "cost": 10,
}

# Flex columns: minima are the widths shipped through v0.4.75.
# v0.4.78 item 29: `deliverable` joins the flex set — slugs vary in
# length (8-30 chars typical) so a fixed width either clips most names
# or wastes space; the responsive layout absorbs the variance.
_FLEX_COLUMN_MIN: dict[str, int] = {
    "activity": 20,
    "deliverable": 18,
    "focus": 18,
    "plan": 16,
    "blocked": 14,
}

# Relative weights for distributing extra width across flex columns.
# activity > deliverable = focus = plan > blocked because activity is
# the densest content (wake-report tail), deliverable + focus + plan
# are deliberate writer signals, blocked is occasional + short.
_FLEX_COLUMN_WEIGHTS: dict[str, int] = {
    "activity": 3,
    "deliverable": 2,
    "focus": 2,
    "plan": 2,
    "blocked": 1,
}

# Baseline + cushion derivation:
#   sum(fixed) = 75
#   sum(flex_min) = 86  (was 68; +18 for deliverable in v0.4.78)
#   baseline = 75 + 86 = 161
# Plus a small cushion for the DataTable's per-column gutter / inter-cell
# padding + the right-edge scrollbar reservation Textual draws when the
# table is taller than the viewport.
_LAYOUT_BASELINE: int = 161
_LAYOUT_CUSHION: int = 6


def _compute_flex_widths(term_width: int) -> dict[str, int]:
    """Distribute extra width above baseline across flex columns.

    Args:
        term_width: terminal width in cells (typically ``App.size.width``
            or ``shutil.get_terminal_size().columns``).

    Returns:
        Mapping ``{"activity", "focus", "plan", "blocked"} → int``.
        Each width ≥ the column's declared minimum. At ``term_width`` <=
        ``_LAYOUT_BASELINE + _LAYOUT_CUSHION`` returns exactly the
        minima — preserving the pre-item-22 layout for narrow terminals.

    Item 22 (originator 2026-05-20T10:31Z): the spec
    ``spec.dashboard-column-layout-v2~3370f397`` FR4 currently declares
    fixed per-column widths; this responsive behavior is a substantive
    amendment in which those widths become *minima* + *weights*. The
    spec update is a separate trail with spec-writer; this
    implementation ships against the existing spec's understanding of
    the minima.
    """
    extra = term_width - _LAYOUT_BASELINE - _LAYOUT_CUSHION
    if extra <= 0:
        return dict(_FLEX_COLUMN_MIN)
    total_weight = sum(_FLEX_COLUMN_WEIGHTS.values())  # 8
    # Two-pass largest-remainder (Hamilton) distribution: floor each
    # column's quota first, then assign the leftover cells to the
    # columns with the largest fractional remainders. Ties broken by
    # weight, then by the declared column order — both of which favor
    # activity over blocked. This is strictly monotonic on this fixed
    # weight set (verified by test_item22_monotonic_growth) — naive
    # "last column takes the remainder" was not, because at low extras
    # the remainder consistently landed on the lowest-weight column
    # and then got stolen back as the higher-weight floors caught up.
    keys = list(_FLEX_COLUMN_MIN.keys())
    floors: dict[str, int] = {}
    remainders: list[tuple[float, int, int, str]] = []
    for idx, name in enumerate(keys):
        weight = _FLEX_COLUMN_WEIGHTS[name]
        quota = (extra * weight) / total_weight
        floor = int(quota)
        floors[name] = floor
        # Sort key (desc by remainder, desc by weight, asc by index) —
        # negate to match Python's ascending sort.
        remainders.append((-(quota - floor), -weight, idx, name))
    leftover = extra - sum(floors.values())
    remainders.sort()
    for i in range(leftover):
        _, _, _, name = remainders[i]
        floors[name] += 1
    return {name: _FLEX_COLUMN_MIN[name] + floors[name] for name in keys}


# ── v0.5.18 — fit-to-terminal layout (originator 2026-05-21T15:20Z) ──────
#
# Directive: "tables should size their columns to the actual terminal
# width — fill the available width, with no fixed widths that overflow
# the terminal or leave dead space on the right. Columns reflow
# responsively when the terminal is resized."
#
# Supersedes the fixed/flex split. EVERY column now participates in the
# layout: each has a hard floor (the smallest width it can render at
# without destroying its content), a preferred width (the v0.4.78 width
# we shipped), and a growth weight (>0 means it keeps growing past
# preferred when there's headroom). Total widths sum to ~term_width
# regardless of terminal size, modulo a 2-cell cushion for the scrollbar.
#
# Order matches add_column order in on_mount.
_COLUMN_LAYOUT: list[tuple[str, int, int, int]] = [
    # name,         floor, preferred, growth_weight
    ("expand",      3,     3,         0),
    ("state",       8,     20,        0),
    ("name",        10,    24,        1),
    ("activity",    12,    20,        3),
    ("runtime",     8,     10,        0),
    ("inbox",       4,     4,         0),
    ("followup",    4,     4,         0),
    ("deliverable", 8,     18,        2),
    ("focus",       8,     18,        2),
    ("plan",        7,     16,        2),
    ("blocked",     6,     14,        1),
    ("cost",        7,     10,        0),
]

_LAYOUT_FIT_CUSHION: int = 2  # right-edge scrollbar / inter-cell gutter


def _largest_remainder(amount: int, weights: dict[str, int]) -> dict[str, int]:
    """Hamilton/largest-remainder allocation. Distributes `amount` cells
    across `weights` so the result sums exactly to `amount` and is
    monotone in weight."""
    total = sum(weights.values())
    out: dict[str, int] = {k: 0 for k in weights}
    if total <= 0 or amount <= 0:
        return out
    rems: list[tuple[float, int, int, str]] = []
    for idx, (k, w) in enumerate(weights.items()):
        q = amount * w / total
        f = int(q)
        out[k] = f
        rems.append((-(q - f), -w, idx, k))
    leftover = amount - sum(out.values())
    rems.sort()
    for i in range(leftover):
        _, _, _, k = rems[i]
        out[k] += 1
    return out


def _compute_column_widths(term_width: int) -> dict[str, int]:
    """Fit every dashboard column to the actual terminal width.

    Returns a dict keyed by column name in declaration order. The widths
    sum to ``max(min_total, term_width - cushion)`` where ``min_total``
    is the sum of the absolute floors — below that the table will
    horizontally scroll, but the floors are tight enough that any sane
    terminal (≥ ~90 cols) fits without overflow.

    Above the sum of preferred widths, the remainder is distributed to
    growth-weight columns so wide terminals fill, not waste, the right
    side.
    """
    floors = {n: f for n, f, _, _ in _COLUMN_LAYOUT}
    prefs  = {n: p for n, _, p, _ in _COLUMN_LAYOUT}
    growth = {n: g for n, _, _, g in _COLUMN_LAYOUT}

    target = max(sum(floors.values()), term_width - _LAYOUT_FIT_CUSHION)
    widths = dict(floors)
    used = sum(widths.values())

    # Phase 1 — grow each column from floor toward preferred, weighted by
    # its headroom (preferred - floor).
    grow_caps = {n: prefs[n] - floors[n] for n in floors}
    total_cap = sum(grow_caps.values())
    headroom = target - used
    if headroom > 0 and total_cap > 0:
        phase1 = min(headroom, total_cap)
        alloc = _largest_remainder(phase1, grow_caps)
        for n, v in alloc.items():
            widths[n] += v
        headroom -= phase1

    # Phase 2 — distribute any remaining headroom to growth-weight columns
    # only. Past preferred, only flex columns keep growing.
    if headroom > 0:
        alloc = _largest_remainder(headroom, growth)
        for n, v in alloc.items():
            widths[n] += v

    return widths


def _fmt_status_cell(field_value, max_width: int, state: str) -> str:
    """Render a focus / plan / blocked cell value per FR2 + FR3 + FR5.

    spec.dashboard-column-layout-v2~3370f397.

    Single site for the em-dash, newline-collapse, and ellipsis-
    truncation rules. INV-NO-MARKUP-EXEC is enforced by callers
    wrapping the result in ``Text(..., markup=False)``.

    Args:
        field_value: the raw value from status.yaml (str or None or missing
            — missing is signalled by passing the result of ``dict.get(key)``).
        max_width: declared bounded width per FR4 (18 for focus, 16 for
            plan, 14 for blocked).
        state: the resolved track state (the same value the dashboard
            renders in the ``state`` column). Anything not containing
            ``"running"`` triggers the FR3 em-dash branch.

    Returns:
        The display string — either an empty string (null/missing/non-
        running) or the truncated value (FR2 + FR5). Always a ``str``;
        never ``None``.

    v0.4.83 (item 34): per originator directive 2026-05-20T12:28Z drop
    the "(not set)" / em-dash placeholder for null focus/plan/blocked.
    "trust the user to understand absence by absence." Cells render as
    a literal empty string instead.
    """
    # Null/missing/non-running → blank cell (no em-dash, no placeholder).
    if "running" not in (state or ""):
        return ""
    if field_value is None:
        return ""
    if not isinstance(field_value, str):
        # Defensive — at the Python boundary set_status enforces str|None.
        return ""
    if field_value == "":
        return ""

    # FR2 newline collapse — one space per newline
    collapsed = field_value.replace("\n", " ")

    # FR5 right-side ellipsis truncation
    if len(collapsed) > max_width:
        if max_width <= 0:
            return _ELLIPSIS[:max_width] if max_width >= 0 else ""
        return collapsed[: max_width - 1] + _ELLIPSIS
    return collapsed


def _render_status_block(status_payload: dict) -> Text:
    """Render the FOCUS / PLAN / BLOCKED ON section block for the
    dashboard expanded-row view and the session view.

    Returns a Rich ``Text`` containing labeled sections ONLY for fields
    that are populated; null/missing/empty fields are omitted entirely
    (no label, no placeholder). If all three fields are null, the
    returned Text is empty.

    Each section's label is rendered in bold dim cyan as a subtle
    accent; the value renders as plain text and may span multiple
    lines (plans are typically multi-step). The block does not
    truncate — the expanded view has the room the column display
    lacks.

    History:
        - v0.4.75 (item 21): hide-when-empty behavior introduced.
        - v0.4.81 (third-complaint escalation 2026-05-20T11:49Z):
          switched to always-visible with "(not set)" placeholders so
          operators could confirm the feature rendered.
        - v0.4.83 (item 34, originator directive 2026-05-20T12:28Z):
          dropped "(not set)" placeholders as UX noise. The feature is
          proven; sections omit entirely when null.

            > thta also means the (not set) is not necessary. just UX
            > noise

    Originator directive 2026-05-20T10:27Z (item 21):
        > reflect dashboard inview should show full focus, plan and
        > blocked above the tail, same with session
    """
    block = Text(no_wrap=False)
    populated_count = 0
    for key, label in (("focus", "FOCUS"),
                       ("plan", "PLAN"),
                       ("blocked_on", "BLOCKED ON")):
        val = status_payload.get(key)
        if val is None or not isinstance(val, str) or not val.strip():
            continue
        if populated_count > 0:
            block.append("\n")
        block.append(f"{label}:", style="bold dim cyan")
        # Indent every line of the value by two spaces so labels and
        # content visually separate. Trailing newlines are stripped to
        # keep section spacing predictable.
        for line in val.rstrip("\n").splitlines() or [""]:
            block.append("\n  ")
            block.append(line)
        populated_count += 1
    return block


def _render_all_instances_status_block(all_snaps: list) -> Text:
    """Render FOCUS / PLAN / BLOCKED ON for all instances of a track.

    Single-instance path (0 or 1 populated snapshot): delegates to
    ``_render_status_block`` so the single-instance case is visually
    unchanged.

    Multi-instance path (2+ snapshots with at least one populated
    field): each instance is rendered with prefixed labels of the form
    ``[N] FOCUS:`` / ``[N] PLAN:`` / ``[N] BLOCKED ON:`` so the
    operator can distinguish which running wake owns which status.
    Instances with all-null/empty fields are silently skipped.

    Args:
        all_snaps: list of status dicts as returned by
            ``agent.lib.status.get_all_statuses``. Each dict may have
            an ``instance_id`` key (None for root / instance 0, int
            for explicit instances); ``focus``, ``plan``, and
            ``blocked_on`` string fields; and any other schema fields.

    Returns:
        Rich ``Text`` ready to pass to a ``Static.update()`` call.
        Empty Text when all snapshots are null / no snapshots provided.
    """
    # Filter to instances that have at least one populated field.
    _STATUS_KEYS = ("focus", "plan", "blocked_on")
    populated = [
        s for s in all_snaps
        if any(
            s.get(k) and isinstance(s.get(k), str) and s[k].strip()
            for k in _STATUS_KEYS
        )
    ]

    if not populated:
        return Text(no_wrap=False)

    if len(populated) == 1:
        # Single instance — no instance-prefix noise; identical output
        # to the existing single-snapshot render path.
        return _render_status_block(populated[0])

    # Multiple instances — prefix each label with [N] so the operator
    # knows which running wake owns the focus / plan / blocked_on.
    block = Text(no_wrap=False)
    section_count = 0
    for snap in populated:
        instance_id = snap.get("instance_id")
        prefix = f"[{instance_id}] " if instance_id is not None else "[0] "
        for key, label in (
            ("focus", "FOCUS"),
            ("plan", "PLAN"),
            ("blocked_on", "BLOCKED ON"),
        ):
            val = snap.get(key)
            if not val or not isinstance(val, str) or not val.strip():
                continue
            if section_count > 0:
                block.append("\n")
            block.append(f"{prefix}{label}:", style="bold dim cyan")
            for line in val.rstrip("\n").splitlines() or [""]:
                block.append("\n  ")
                block.append(line)
            section_count += 1

    return block


def _read_track_status_safe(track_name: str) -> dict:
    """Read status.yaml for a track without raising.

    Returns a dict (possibly empty) — callers index defensively with
    ``.get(...)`` to handle v1/v2/v3 schema_version variants
    (spec.track-status-surface~3f9fe56b FR6).

    For multi-instance tracks the first running instance is preferred;
    falls back to the root status (instance 0) when no instance reports
    state='running'. Relies on get_all_statuses to gather all instances.

    The dashboard MUST tolerate missing keys, missing files, and
    malformed YAML — none of these are operator-correctable from the
    dashboard surface, so any failure renders as an empty payload
    (which collapses to em-dashes per FR3 absent-key branch).
    """
    try:
        from agent.lib.status import get_all_statuses
        all_snaps = get_all_statuses(track_name)
    except Exception:
        return {}

    if not all_snaps:
        return {}

    # Prefer the first running instance; fall back to root (instance_id=None)
    # or the first entry if root is absent.
    for snap in all_snaps:
        if snap.get("state") == "running":
            return snap

    # No running instance — return root status (instance_id=None) or first.
    for snap in all_snaps:
        if snap.get("instance_id") is None:
            return snap
    return all_snaps[0]


def _dashboard_config_path() -> Path:
    """Filesystem path to the dashboard YAML config.

    Honors XDG_CONFIG_HOME when set, else `~/.config`. Per the project
    YAML-for-state convention (feedback_yaml_for_state_not_json) — never
    JSON for a human-touched config file.
    """
    base = os.environ.get("XDG_CONFIG_HOME")
    if base:
        root = Path(base)
    else:
        root = Path.home() / ".config"
    return root / "reflect" / "dashboard.yaml"


def _load_dashboard_config() -> dict:
    """Read the dashboard config file. Returns {} on any error (best-effort)."""
    path = _dashboard_config_path()
    if not path.exists():
        return {}
    try:
        loaded = yaml.safe_load(path.read_text())
        return loaded if isinstance(loaded, dict) else {}
    except (OSError, yaml.YAMLError):
        return {}


def _save_dashboard_config(cfg: dict) -> None:
    """Atomically persist the dashboard config. Never raises."""
    path = _dashboard_config_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".yaml.tmp")
        tmp.write_text(yaml.safe_dump(cfg, sort_keys=False))
        tmp.replace(path)
    except (OSError, yaml.YAMLError):
        pass


# v0.4.73 item 18 bounds — keeps `+`/`-` resize hotkeys from producing
# pathological tail sizes via held-down keypresses or weird terminals.
_TAIL_LINES_MIN = 10
_TAIL_LINES_MAX = 1000
# v0.4.77 item 25 (originator directive 2026-05-20T10:52Z): bumped
# default from 100 → 150. Env var override (REFLECT_DASHBOARD_EXPANDED_LINES)
# and ~/.config/reflect/dashboard.yaml `expanded_tail_lines` key still win.
_TAIL_LINES_DEFAULT = 150
_TAIL_LINES_STEP = 10


def _expanded_lines() -> int:
    """Number of tail lines to show under an expanded track row.

    Loading priority (v0.4.73 item 18):
        REFLECT_DASHBOARD_EXPANDED_LINES env var
        ~/.config/reflect/dashboard.yaml `expanded_tail_lines:` key
        default 100

    Values are clamped to [_TAIL_LINES_MIN, _TAIL_LINES_MAX]. v0.4.71 item 12
    bumped the default from 20 → 100 — 100 gives meaningful scrollback for
    active tracks when paired with the scrollable VerticalScroll wrapper.
    v0.4.73 item 18 makes the value configurable at runtime via `+`/`-`
    hotkeys, persisting the operator's choice to the YAML config file so
    it survives dashboard restart.
    """
    env = os.environ.get("REFLECT_DASHBOARD_EXPANDED_LINES")
    if env is not None:
        try:
            return max(_TAIL_LINES_MIN, min(_TAIL_LINES_MAX, int(env)))
        except ValueError:
            pass
    cfg = _load_dashboard_config()
    val = cfg.get("expanded_tail_lines")
    if isinstance(val, int) and val > 0:
        return max(_TAIL_LINES_MIN, min(_TAIL_LINES_MAX, val))
    return _TAIL_LINES_DEFAULT


# v0.4.71 item 10: tick logs at /tmp/reflect-tick-*.log contain NO ANSI
# escape sequences (verified by xxd grep '1b 5b' = 0). `Text.from_ansi`
# was correctly producing plain text — there was nothing to color.
# Apply heuristic colorization at render time so the tail panel actually
# displays color.
def _colorize_tail_line(line: str) -> Text:
    """Heuristic-colorize a single tail line into a Rich Text object.

    Rules (first-match wins):
    - `🔧 Read:` / `🔧 Glob:` / `🔧 Grep:`  → cyan (read tools)
    - `🔧 Bash:`                            → green (shell)
    - `🔧 Write:` / `🔧 Edit:`              → magenta (write tools)
    - `🔧 ` (other tool calls)              → blue
    - Lines containing ERROR / Failed / FAIL / Traceback → red
    - Lines containing WARN / Warning       → yellow
    - Default                               → plain text

    Lines with embedded ANSI escapes are still parsed via Text.from_ansi
    first; the heuristic only fires when the parsed text has no styling.
    """
    parsed = Text.from_ansi(line)
    # If the line already carried styled spans from ANSI escapes, keep them.
    if parsed.spans:
        return parsed
    stripped = line.lstrip()
    style = None
    if stripped.startswith("🔧 Read:") or stripped.startswith("🔧 Glob:") or stripped.startswith("🔧 Grep:"):
        style = "cyan"
    elif stripped.startswith("🔧 Bash:"):
        style = "green"
    elif stripped.startswith("🔧 Write:") or stripped.startswith("🔧 Edit:"):
        style = "magenta"
    elif stripped.startswith("🔧 "):
        style = "blue"
    else:
        # Lower-priority content scan
        lc = line.lower()
        if "error" in lc or "failed" in lc or "fail" in lc or "traceback" in lc:
            style = "red"
        elif "warn" in lc or "warning" in lc:
            style = "yellow"
    if style is None:
        return parsed
    return Text(line, style=style, no_wrap=False)


def _tail_lines(track_name: str, n: int = 8) -> list[str]:
    log_path = Path(f"/tmp/reflect-tick-{track_name}.log")
    try:
        lines = log_path.read_text().splitlines()
        return lines[-n:]
    except OSError:
        return []


# ── tail screen ────────────────────────────────────────────────────────────


class TailScreen(Screen):
    """Full-screen transcript tail for a single track.

    Auto-transitions when a new wake fires — no need to restart.

    Detection: polls the latest-wake-for-track helper every second.
    When a new wake_id appears, a separator line is printed and the
    transcript reader resets to the new file.

    Content: AssistantMessage events rendered as thinking / text / tool-use
    lines.  UserMessage (tool results) and SystemMessage are omitted.

    Status bar: track color + wake_id (last 14 chars) + turn count + cost.
    Between wakes: idle state with "waiting for next wake".
    """

    BINDINGS = [
        Binding("escape", "app.pop_screen", "Back", show=True),
        Binding("l", "open_in_pager", "Less", show=True),
        # v0.5.10: explicit select-mode bindings on TailScreen (originator
        # directive 2026-05-21T11-48-39Z — text selection must work in
        # every dashboard CLI view). The DashboardApp's `v` binding is
        # `priority=True` so it already bubbles through a pushed Screen,
        # but adding them at Screen level too is defensive — keeps the
        # footer hint visible while inside the tail view and survives
        # any future Textual change to App-vs-Screen priority routing.
        Binding("v", "app.select_mode", "Select", show=True),
        Binding("ctrl+s", "app.select_mode", "Select", show=False),
    ]

    DEFAULT_CSS = """
    #track-bar {
        dock: bottom;
        height: 1;
        padding: 0 2;
        text-style: bold;
    }
    #tail-content {
        padding: 1 2;
    }
    """

    def __init__(self, track_name: str) -> None:
        super().__init__()
        self.track_name = track_name
        self._current_wake_id: Optional[str] = None
        self._transcript_path: Optional[Path] = None
        self._transcript_line: int = 0
        self._display_lines: list[str] = []
        # Synthesizer state
        self._latest_status: Optional[str] = None
        self._synth_in_flight: bool = False
        self._synth_task: Optional[asyncio.Task] = None
        self._synthesizer = None  # lazy — import StatusSynthesizer on mount

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield Static(id="tail-content")
        yield Static(id="track-bar")

    def on_mount(self) -> None:
        self.title = f"reflect tail  ·  {self.track_name}"
        bg, fg = _track_color(self.track_name)
        bar = self.query_one("#track-bar", Static)
        bar.styles.background = bg
        bar.styles.color = fg
        self._set_bar_idle()
        # Seed with any current or most-recent wake
        self._check_for_new_wake()
        self.set_interval(0.5, self._poll_transcript)
        self.set_interval(1.0, self._check_for_new_wake)
        # Synthesizer: try to import; silently disable if anthropic not available
        try:
            from .status_synthesizer import StatusSynthesizer
            self._synthesizer = StatusSynthesizer()
        except Exception:
            self._synthesizer = None
        # Fire synthesizer every 15s
        self.set_interval(15.0, self._trigger_synthesis)

    def on_unmount(self) -> None:
        """Cancel in-flight synthesizer task on screen exit."""
        if self._synth_task is not None and not self._synth_task.done():
            self._synth_task.cancel()

    # ── status bar ──────────────────────────────────────────────────────────

    def _set_bar_idle(self) -> None:
        self.query_one("#track-bar", Static).update(
            f" {self.track_name}  ·  idle — waiting for next wake "
        )

    def _set_bar_wake(
        self,
        wake_id: str,
        turns: int,
        cost_usd: Optional[float],
        is_running: bool,
    ) -> None:
        short_id = wake_id[-14:] if len(wake_id) > 14 else wake_id
        state = "●" if is_running else "◌"
        cost_str = f"  ${cost_usd:.4f}" if cost_usd is not None else ""
        # Build core slots (fixed-width, high information density)
        core = f" {state} {self.track_name}  ·  {short_id}  ·  {turns} turns{cost_str}"
        # Live status slot (right side, truncated to fit terminal)
        if self._latest_status:
            status_slot = f'  ·  "{self._latest_status}"'
            # Respect terminal width: truncate status slot from the end
            try:
                term_width = os.get_terminal_size().columns
            except OSError:
                term_width = 200
            available = term_width - len(core) - 1  # 1 for trailing space
            if available < 6:
                status_slot = ""
            elif len(status_slot) > available:
                # Truncate with ellipsis, keep the opening quote
                status_slot = status_slot[: available - 1] + "…"
        else:
            status_slot = ""
        self.query_one("#track-bar", Static).update(f"{core}{status_slot} ")

    # ── pager ────────────────────────────────────────────────────────────────

    def action_open_in_pager(self) -> None:
        """Suspend the TUI and open current content in `less` for selection/copy."""
        import re
        import tempfile

        # Strip Rich markup to plain text for pager display
        plain = re.sub(r"\[/?[^\]]*\]", "", "\n".join(self._display_lines))
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".txt", delete=False, prefix=f"reflect-tail-{self.track_name}-"
        ) as f:
            f.write(plain)
            tmp_path = f.name

        with self.app.suspend():
            subprocess.run(["less", "-R", tmp_path], check=False)

        import os as _os
        try:
            _os.unlink(tmp_path)
        except OSError:
            pass

    # ── synthesizer ─────────────────────────────────────────────────────────

    def _trigger_synthesis(self) -> None:
        """Fire a Haiku synthesis if track is running and no call in flight."""
        if self._synthesizer is None:
            return
        if not self._is_track_running():
            return
        if not self._display_lines:
            return
        if self._synth_in_flight:
            return  # drop — previous call hasn't returned

        self._synth_in_flight = True
        lines_snapshot = list(self._display_lines)

        async def _run():
            try:
                result = await self._synthesizer.synthesize(lines_snapshot)
                if result:
                    self._latest_status = result
                    # Re-render the bar immediately on update
                    self._set_bar_wake(
                        self._current_wake_id or "",
                        self._count_tool_turns(),
                        None,
                        self._is_track_running(),
                    )
            except Exception as exc:
                # Silent fallback — log to stderr only
                import sys
                print(f"[synthesizer error] {exc}", file=sys.stderr)
            finally:
                self._synth_in_flight = False

        self._synth_task = asyncio.create_task(_run())

    # ── wake detection ───────────────────────────────────────────────────────

    def _check_for_new_wake(self) -> None:
        """Detect a new or finished wake; transition display accordingly."""
        from ..ops.wake import latest_wake_for_track

        info = latest_wake_for_track(self.track_name)
        if info is None:
            if self._current_wake_id is not None:
                self._current_wake_id = None
                self._transcript_path = None
                self._latest_status = None
                self._set_bar_idle()
            return

        new_id = info["wake_id"]

        if new_id == self._current_wake_id:
            # Same wake — update bar when it finishes with final cost
            if not info["is_running"] and info["cost_usd"] is not None:
                self._set_bar_wake(
                    new_id, self._count_tool_turns(), info["cost_usd"], False
                )
            return

        # ── new wake! ────────────────────────────────────────────────────────
        if self._current_wake_id is not None:
            # Print transition separator
            self._display_lines.append("")
            self._display_lines.append(
                "─" * 40 + f"  {new_id}  " + "─" * 40
            )
            self._display_lines.append("")

        self._current_wake_id = new_id
        self._transcript_path = info["transcript_path"]
        self._transcript_line = 0
        # Clear live status on wake transition; synthesizer repopulates within 15s
        self._latest_status = None
        self._set_bar_wake(new_id, 0, info["cost_usd"], info["is_running"])
        # Drain whatever is already in the transcript
        self._poll_transcript()

    # ── transcript polling ───────────────────────────────────────────────────

    def _poll_transcript(self) -> None:
        """Append any new transcript events to the display."""
        if self._transcript_path is None:
            return
        from ..ops.wake import parse_transcript_tail

        new_lines, new_pos = parse_transcript_tail(
            self._transcript_path, self._transcript_line
        )
        if new_pos == self._transcript_line:
            return  # nothing new

        self._transcript_line = new_pos
        self._display_lines.extend(new_lines)

        # Render — cap at last 150 display lines to avoid unbounded growth
        content = "\n".join(self._display_lines[-150:])
        self.query_one("#tail-content", Static).update(content)

        # Refresh bar (cost unknown while running; will update on wake complete)
        turns = self._count_tool_turns()
        self._set_bar_wake(
            self._current_wake_id or "",
            turns,
            None,
            self._is_track_running(),
        )

    def _count_tool_turns(self) -> int:
        """Proxy for turn count: number of tool-call lines in the display buffer."""
        return sum(1 for line in self._display_lines if line.startswith("  🔧"))

    def _is_track_running(self) -> bool:
        # Same detection as latest_wake_for_track: start_ts > end_ts.
        track_dir = (
            instance_root()
            / "agent" / "runtime" / "tracks" / self.track_name
        )
        lws = track_dir / "last-wake-start.timestamp"
        lwe = track_dir / "last-wake.timestamp"
        try:
            start_ts = int(lws.read_text().strip())
        except (OSError, ValueError):
            return False
        try:
            end_ts = int(lwe.read_text().strip())
        except (OSError, ValueError):
            end_ts = 0
        return start_ts > end_ts


# ── dashboard app ─────────────────────────────────────────────────────────


class DashboardApp(App[Optional[str]]):
    """Live multi-track dashboard.

    Returns track name if user pressed 'i' (caller opens inbox TUI).
    """

    CSS = """
    #status-bar {
        height: 1;
        background: $primary-darken-2;
        color: $text;
        padding: 0 2;
    }
    #filter-input {
        height: 3;
        display: none;
    }
    #filter-input.visible {
        display: block;
    }
    DataTable {
        height: 1fr;
    }
    /* v0.4.73 item 19 / v0.4.77 item 24: focus indicator. Tab cycles
       focus between the DataTable (table rows) and the expand-tail
       scroll. The focused widget gets a thick light-blue border so
       the operator can tell which keys do what.

       v0.4.77 item 24 (originator directive 2026-05-20T10:55Z):
       switched from `$accent` (resolved to orange in the originator's
       Textual theme — "hideous" per the directive) to a literal hex
       light-blue (#7dd3fc, Tailwind sky-300). Literal hex bypasses
       theme-token resolution so the color reads consistently across
       terminal themes. */
    DataTable.has-focus {
        border: heavy #7dd3fc;
    }
    /* v0.5.44 (originator 2026-05-26T10-46-40Z): the focus/plan/blocked
       status block and the tail scroll now share a single sized
       container (#expand-pane). Resizing via +/- sets the pane's height
       imperatively; the status block takes its natural height at the
       top, and the tail-scroll fills the remainder via height:1fr. The
       outer pane footprint does not grow when focus/plan appears —
       only the tail's visible region shrinks. Hidden (display:none)
       when no track is expanded; .visible toggled by
       _refresh_expand_tail. Height is asserted on every render via
       _apply_tail_max_height so a stale CSS default cannot revive. */
    #expand-pane {
        height: auto;
        background: $surface;
        display: none;
    }
    #expand-pane.visible {
        display: block;
    }
    /* v0.4.86 item 21 (4th complaint, originator 2026-05-20T11:49Z):
       a dedicated Static widget renders the FOCUS / PLAN / BLOCKED ON
       block above the tail scroll, mirroring session_view's
       #status-panel structure. Hidden (display:none) when no track
       is expanded OR all three status fields are null — only consumes
       vertical room inside #expand-pane when it has something to say. */
    #expand-status-panel {
        height: auto;
        background: $surface;
        padding: 0 1;
        border-bottom: heavy #7dd3fc;
        display: none;
    }
    #expand-status-panel.visible {
        display: block;
    }
    /* v0.4.71 item 12 / v0.5.44: the tail panel is a VerticalScroll
       containing a Static, nested inside #expand-pane. Height is 1fr
       so it fills whatever vertical space the pane has left over after
       the status panel renders. The pane itself carries the user's
       resized height (+/- hotkeys). */
    #expand-tail-scroll {
        height: 1fr;
        background: $surface;
        padding: 0 1;
        border-top: heavy $primary;
    }
    #expand-tail-scroll.has-focus {
        border: heavy #7dd3fc;
    }
    #expand-tail {
        height: auto;
        color: $text;
    }
    /* v0.4.73 item 17 + v0.4.77 escalation: shortcuts-bar STILL not
       visible was the originator's 5th complaint on this surface
       (2026-05-20T10:58Z). Prior attempts:
         - v0.4.70: hotkey footer claim — not visible
         - v0.4.71 item 11: "contrast bumped" via $accent 35% — not visible
         - v0.4.73 item 17: dock:bottom + $primary bg — STILL not visible

       The escalation diagnostic supplement (2026-05-20T10:57Z):
       Textual theme tokens `$primary` and `$text` were resolving to
       similar colors in the originator's terminal theme — fg == bg,
       so the bar rendered but was invisible. The fix is literal hex
       colors that bypass theme-token resolution entirely.

       Color choice: deep navy (#1e3a8a) on near-white (#f1f5f9) +
       bold + dock:bottom. Pinned to bottom regardless of expand-tail
       state. Hex bypasses any theme token mismatch. */
    #shortcuts-bar {
        dock: bottom;
        height: 1;
        background: #1e3a8a;
        color: #f1f5f9;
        padding: 0 1;
        text-style: bold;
        overflow-x: hidden;
    }
    """

    BINDINGS = [
        Binding("j", "cursor_down", "Down", show=False, priority=True),
        Binding("k", "cursor_up", "Up", show=False, priority=True),
        Binding("down", "cursor_down", "Down", show=False, priority=True),
        Binding("up", "cursor_up", "Up", show=False, priority=True),
        Binding("space", "toggle_expand", "Expand", show=True, priority=True),
        Binding("enter", "open_session", "Session", show=True, priority=True),
        Binding("e", "toggle_enable", "Enable/Disable", show=True, priority=True),
        Binding("i", "open_inbox", "Inbox", show=True, priority=True),
        # v0.4.77 item 26 (originator directive 2026-05-20T10:54Z):
        # Shift+I jumps straight to the originator's inbox regardless
        # of which track row is currently selected. The originator
        # inbox is where callbacks accumulate and gets checked most
        # often, so this shortcut bypasses the row-cursor step.
        Binding("I", "open_originator_inbox", "Orig.Inbox", show=True, priority=True),
        Binding("s", "wake_start", "Start", show=True, priority=True),
        Binding("x", "wake_stop", "Stop", show=True, priority=True),
        # v0.4.73 item 19: Tab cycles focus between table rows and the
        # tail panel (when expanded). When tail has focus, j/k scroll
        # the tail content instead of moving the table cursor.
        Binding("tab", "toggle_focus", "Focus", show=True, priority=True),
        # v0.4.73 item 18: `+`/`-` grow/shrink the tail panel by 20 lines
        # at a time, persisting the choice to ~/.config/reflect/dashboard.yaml.
        Binding("plus", "tail_grow", "Grow", show=True, priority=True),
        Binding("equals_sign", "tail_grow", "Grow", show=False, priority=True),
        Binding("minus", "tail_shrink", "Shrink", show=True, priority=True),
        # v0.4.77 item 23 (originator directive 2026-05-20T10:50Z):
        # Direct uppercase-letter hotkeys sort the table by their column.
        # Pressing the same key twice toggles direction. Active sort is
        # surfaced as `↑`/`↓` on the column header, and the spec
        # (sort_column, sort_direction) is persisted to
        # ~/.config/reflect/dashboard.yaml so it survives restart.
        #   N — name (alphabetic)
        #   A — activity (last-activity timestamp; recent first by default)
        #   R — runtime (numeric)
        #   B — inbox count (📨)
        #   F — followup count (✅)
        #   C — cost (numeric USD)
        #   T — state (categorical, running > paused > idle > disabled)
        # `I` is reserved for "originator inbox" (item 26); `S` is paired
        # with lowercase `s` (wake_start) — using `T` (Triage state) avoids
        # the cognitive overlap.
        Binding("N", "sort_name", "Sort name", show=False, priority=True),
        Binding("A", "sort_activity", "Sort activity", show=False, priority=True),
        Binding("R", "sort_runtime", "Sort runtime", show=False, priority=True),
        Binding("B", "sort_inbox", "Sort inbox", show=False, priority=True),
        Binding("F", "sort_followup", "Sort followup", show=False, priority=True),
        Binding("C", "sort_cost", "Sort cost", show=False, priority=True),
        Binding("T", "sort_state", "Sort state", show=False, priority=True),
        # v0.4.78 item 29: `D` sorts the new deliverable column. `D` is
        # free (no current binding) and mnemonic for Deliverable.
        Binding("D", "sort_deliverable", "Sort deliverable", show=False, priority=True),
        # v0.4.94: ⟨O⟩ cycles through the sortable columns in display
        # order (state → name → activity → runtime → inbox → followup →
        # deliverable → cost → wrap). Replaces the prior sort-clear
        # binding — the cycle is its own way to return to any column.
        # v0.4.95 (originator 2026-05-21T09:02Z): bind BOTH uppercase and
        # lowercase 'o' to the cycle action. The other column-sort hotkeys
        # are uppercase-only by convention, but ⟨O⟩ is a meta-hotkey that
        # walks the whole cycle — operators reach for it more often, and
        # forcing Shift on every press is the friction that produced the
        # "doesn't work" complaint. Both bindings dispatch to the same
        # action; the cycle behavior is unchanged.
        # v0.4.97 (originator 2026-05-21T09:23Z): ``O`` and ``o`` cycle
        # the sort column in OPPOSITE directions. Capital ⟨O⟩ steps
        # right (next column, wraps); lowercase ⟨o⟩ steps left
        # (previous column, wraps).
        Binding("O", "sort_cycle", "Sort cycle right", show=False, priority=True),
        Binding("o", "sort_cycle_left", "Sort cycle left", show=False, priority=True),
        Binding("/", "focus_filter", "Filter", show=True, priority=True),
        # v0.4.91 (item 33 escalation): `v` toggles selection mode by
        # releasing Textual's mouse capture in-place — the user can then
        # drag-select with the terminal's native click-drag in the
        # expand-view tail panel and copy via the terminal's clipboard.
        # `v` again (or `Esc` from select mode) restores normal Textual
        # mouse handling. tmux copy-mode idiom. Shares the helper
        # `_apply_mouse_capture` with inbox_app.py.
        Binding("v", "select_mode", "Select", show=True, priority=True),
        # v0.5.10: ctrl+s is the universal select-mode shortcut across
        # every reflect TUI surface (originator directive
        # 2026-05-21T11-48-39Z — text selection must work in every
        # dashboard CLI view, including the session view whose Input
        # widget swallows single-key bindings).
        Binding("ctrl+s", "select_mode", "Select", show=False, priority=True),
        # v0.5.10: `f` opens a followups panel for the selected track —
        # same rendering as the inbox panel, pointed at `followup/`
        # instead of `inbox/` (originator directive
        # 2026-05-21T12-41-13Z). The selected-track shortcut analogous
        # to `i` for the inbox.
        Binding("f", "open_followups", "Followups", show=True, priority=True),
        Binding("escape", "clear_filter", "Clear filter", show=False, priority=True),
        Binding("q", "quit", "Quit", show=True, priority=True),
    ]

    def __init__(self, tracks_dir: Path) -> None:
        super().__init__()
        self.tracks_dir = tracks_dir
        # Single-track expansion: tail rendered in a full-width bottom panel
        # rather than DataTable sub-rows (which couldn't render ANSI colors
        # at full width — the sub-row went into column 0, width=3).
        self._expanded_track: Optional[str] = None
        self._filter: str = ""
        self._track_rows: list[str] = []  # ordered track names in current table
        self._filtering = False
        # v0.4.91 item 33 escalation: selection-mode toggle state. When
        # True, Textual's mouse capture has been released (driver-level)
        # so the terminal's native click-drag selection works in the
        # expand-view tail panel. Footer (shortcuts-bar) renders a SELECT
        # MODE indicator while active. Toggled by action_select_mode.
        self._select_mode: bool = False
        # v0.4.73 item 18: tail-panel line count is now per-instance and
        # mutable at runtime via `+`/`-` hotkeys. Initial value comes from
        # _expanded_lines() which resolves env > config-file > default.
        self._tail_lines: int = _expanded_lines()
        # v0.4.73 item 19: which widget currently has keyboard focus —
        # "table" (DataTable, cursor + row actions) or "tail"
        # (VerticalScroll, j/k scrolls the tail content). Tab toggles.
        self._focus_target: str = "table"
        # v0.4.76 item 22: per-flex-column widths recomputed on resize.
        # Initial values are the declared minima; _apply_responsive_widths
        # (called from on_mount + on_resize) replaces them with values
        # scaled to the actual terminal width.
        self._flex_widths: dict[str, int] = dict(_FLEX_COLUMN_MIN)
        # ColumnKey handles returned by DataTable.add_column, indexed by
        # the column's stable string name so on_resize can mutate
        # `.width` on the four flex columns without touching the fixed
        # set. Populated by on_mount.
        self._col_keys: dict[str, object] = {}
        # v0.4.77 item 23: user-driven column sort. Persisted via
        # ~/.config/reflect/dashboard.yaml. When set, _refresh_table sorts
        # by _sort_value(name, column, ...) in the given direction.
        # v0.4.78 item 28 (originator 2026-05-20T11:32Z): default sort
        # column is now `state` (asc) when the operator has not
        # configured anything. _STATE_RANK encodes triage priority with
        # running=0 (highest), so `state` + `asc` places running tracks
        # at the top — matching the originator's enumerated directive
        # "running first, unhealthy next, idle middle, paused, disabled
        # last". The directive wrote `sort_direction: desc` semantically
        # ("desc by triage priority"); the rank encoding already inverts
        # for us, so the literal direction stored on disk is `asc`.
        # Operators with an explicit prior sort_column/sort_direction in
        # their config still get their persisted choice.
        cfg = _load_dashboard_config()
        sc = cfg.get("sort_column")
        sd = cfg.get("sort_direction")
        self._sort_column: Optional[str] = sc if sc in _SORTABLE_COLUMNS else "state"
        self._sort_direction: str = sd if sd in ("asc", "desc") else "asc"

    # ── lifecycle ──────────────────────────────────────────────────────────

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield Static(id="status-bar")
        yield Input(placeholder="filter tracks…", id="filter-input")
        yield DataTable(id="dashboard-table")
        # Bundled-polish item 4: full-width ANSI-rendered tail panel below
        # the DataTable. Renders the currently-expanded track's tail with
        # ANSI escape sequences parsed as Rich styling (Text.from_ansi).
        # Replaces the prior column-0 sub-row approach which clipped the
        # tail content to 3 chars (the ▸/▾ column width).
        # v0.4.86 item 21 (4th complaint): dedicated Static for the
        # FOCUS / PLAN / BLOCKED ON block above the tail scroll. Mirrors
        # session_view's #status-panel — heavy bottom border separates
        # the block visually from the tail log content. Empty when no
        # track is expanded (CSS display:none); .visible class added in
        # _refresh_expand_tail when any of the three fields is populated.
        # v0.5.44 (originator 2026-05-26T10-46-40Z): focus/plan/blocked
        # block and the tail scroll share a single sized container so
        # that adding a focus value does not push the outer pane down.
        # _apply_tail_max_height sets the container's height; the status
        # panel renders at its natural height inside; the tail scroll
        # fills the remainder via CSS height:1fr.
        with Container(id="expand-pane"):
            yield Static("", id="expand-status-panel", markup=False)
            with VerticalScroll(id="expand-tail-scroll"):
                yield Static(id="expand-tail", markup=False)
        # v0.4.73 item 17: this bar is `dock: bottom` (see CSS); guaranteed
        # to render at the bottom edge regardless of how other widgets
        # size themselves. Text trimmed to fit ~120 columns.
        # v0.4.78 escalation (6th complaint): ASCII `[ ]` brackets were
        # being consumed by Rich's markup parser as `[i]` / `[s]` /
        # `[tab]` tags despite `markup=False` on the Static — italics
        # rendered across the bar and bracket characters were dropped
        # from the visible output. Root-cause diagnosis from originator
        # 2026-05-20T11:18Z. Replaced ASCII brackets with Unicode
        # mathematical angle brackets U+27E8 / U+27E9 (⟨ ⟩) which
        # render similarly in monospace fonts but carry no Rich-markup
        # semantics, so the bar text passes through untouched.
        yield Static(
            _SHORTCUTS_BAR_TEXT,
            id="shortcuts-bar",
            markup=False,
        )

    def on_mount(self) -> None:
        self.title = "reflect dashboard"
        table: DataTable = self.query_one("#dashboard-table", DataTable)
        table.cursor_type = "row"
        # spec.dashboard-column-layout-v2~3370f397 FR1 — ten columns,
        # fixed order. Widths per FR4: fixed `width=N` for state/runtime/
        # cost/expand/inbox; bounded columns (name/activity/focus/plan/
        # blocked) auto-size up to their declared max because the cell
        # renderer pre-truncates per FR5 via _fmt_status_cell + _truncate.
        # Headers are plain lowercase ASCII per FR7.
        # v0.4.72 item 13: `runtime` moved between `activity` and 📨 to
        # keep temporal columns adjacent. v0.4.72 item 14: followup
        # column header swapped from U+2611 (☑, monochrome ballot-box,
        # rendered as ASCII-style in many terminal fonts) to U+2705 (✅,
        # white heavy check mark, colored-emoji in most modern terminals)
        # per originator directive 2026-05-20T09:29Z. Inbox column glyph
        # remains 📨. Final column order:
        #   ▸/▾ | state | name | activity | runtime | 📨 | ✅ | focus | plan | blocked | cost
        # v0.4.76 item 22: per-flex-column widths come from
        # _compute_flex_widths(term_width). Fixed columns keep their
        # declared widths (state/name/runtime/inbox/followup/cost/expand
        # do not benefit from extra room). on_resize re-runs the
        # computation and mutates `.width` on the four flex columns.
        # v0.5.20 — at on_mount, ``self.size.width`` is unreliable on
        # some Textual versions (returns 0 before the first compositor
        # pass). Fall back to ``shutil.get_terminal_size().columns`` so
        # the initial column layout matches the real terminal, not the
        # 80-col floor that left dead space on the right of every
        # subsequent render (originator directive 2026-05-21T15:36Z).
        _live_w = int(self.size.width or 0)
        if _live_w <= 0:
            _live_w = shutil.get_terminal_size(fallback=(80, 24)).columns
        initial_term_width = max(80, _live_w)
        # v0.5.18 — fit-to-terminal: every column is sized from
        # _compute_column_widths(term_width) so the table fills the
        # terminal exactly, never overflowing on narrow widths nor
        # leaving dead space on wide ones (originator 2026-05-21T15:20Z).
        self._col_widths = _compute_column_widths(initial_term_width)
        # Back-compat: _flex_widths still consumed by cell-truncation
        # call sites (focus / plan / blocked / deliverable / activity).
        # It's now a view of the full width table for those columns.
        self._flex_widths = {
            k: self._col_widths[k]
            for k in ("activity", "deliverable", "focus", "plan", "blocked")
        }
        cw = self._col_widths
        self._col_keys["expand"]      = table.add_column("▸/▾", width=cw["expand"])
        self._col_keys["state"]       = table.add_column("state", width=cw["state"])
        self._col_keys["name"]        = table.add_column("name", width=cw["name"])
        self._col_keys["activity"]    = table.add_column("activity", width=cw["activity"])
        self._col_keys["runtime"]     = table.add_column("runtime", width=cw["runtime"])
        self._col_keys["inbox"]       = table.add_column("📨", width=cw["inbox"])
        self._col_keys["followup"]    = table.add_column("✅", width=cw["followup"])
        # v0.4.78 item 29: active-deliverable column groups with the
        # other writer-signal columns (focus/plan/blocked). Slot is
        # immediately before `focus` because deliverable is the
        # "what scope is this track in right now" declaration, and
        # focus/plan/blocked are the "what is the track doing within
        # that scope" declarations.
        self._col_keys["deliverable"] = table.add_column("deliverable", width=cw["deliverable"])
        self._col_keys["focus"]       = table.add_column("focus", width=cw["focus"])
        self._col_keys["plan"]        = table.add_column("plan", width=cw["plan"])
        self._col_keys["blocked"]     = table.add_column("blocked", width=cw["blocked"])
        self._col_keys["cost"]        = table.add_column("cost", width=cw["cost"])
        # Bundled-polish item 5: zebra-striping for row tracking across
        # the full terminal width. Track-colored name cells (via
        # _track_color) keep their hue; zebra background only renders
        # against cells without their own background.
        table.zebra_stripes = True
        self._refresh_status_bar()
        self._refresh_table()
        self.set_interval(1.0, self._refresh_table)
        self.set_interval(5.0, self._refresh_status_bar)
        # DataTable is the primary interactive widget; ensure it has focus on startup
        # so keyboard bindings (j/k/e/s/x/space/enter) work immediately without
        # the operator having to click or tab into it.
        table.focus()
        # v0.4.73 item 19: visible focus indicator. Add the has-focus class
        # to the initially-focused DataTable; Tab toggles this between
        # table and tail.
        table.add_class("has-focus")
        # v0.4.73 item 18: apply the persisted tail-line count to the
        # scroll wrapper's max-height. Static CSS can't reference instance
        # state, so we set the style imperatively here at mount time.
        self._apply_tail_max_height()
        # v0.4.77 item 23: surface persisted sort with arrow indicator on
        # the active column's header. on_mount happens after column adds
        # so the ColumnKeys in self._col_keys resolve cleanly.
        if self._sort_column is not None:
            self._apply_sort_indicators()
        # v0.5.17 — restore default mouse capture ON so single-click
        # row-select keeps working in the DataTable. Text remains
        # selectable via Textual's built-in text-selection (Textual
        # ≥0.86): click-drag selects text in non-interactive widgets,
        # and the `v` / `ctrl+s` toggle remains as an escape hatch
        # for fully-native terminal selection inside the DataTable.
        # Supersedes v0.5.15's default-off which broke row-click
        # (originator directive 2026-05-21T14-49-52Z).

    # ── responsive layout (v0.4.76 item 22) ────────────────────────────────

    def on_resize(self, event) -> None:  # type: ignore[no-untyped-def]
        """Re-run flex-column distribution when the terminal resizes.

        Item 22 (originator 2026-05-20T10:31Z): on terminal resize
        re-distribute the available width across the four flex
        columns (activity / focus / plan / blocked) and re-truncate
        cell content so the new widths take effect. Fixed columns
        (state / name / runtime / cost / inbox / followup / expand)
        are left untouched — they don't benefit from extra room.

        Textual fires ``Resize`` against any widget whose size
        changes; the top-level app resize (terminal-window resize)
        is what we actually care about, but Textual's per-widget
        event firing means this handler may run more frequently
        than once per real-terminal-resize. Recomputing is cheap
        (one int op per flex column) so we run it every fire and
        early-return when nothing changed.
        """
        try:
            term_width = max(40, int(self.size.width or 0))
        except Exception:
            return
        new_widths = _compute_column_widths(term_width)
        if new_widths == getattr(self, "_col_widths", None):
            return  # No-op — early return avoids spurious refreshes
        self._col_widths = new_widths
        self._flex_widths = {
            k: new_widths[k]
            for k in ("activity", "deliverable", "focus", "plan", "blocked")
        }
        # Push the new widths into the live DataTable columns. Textual's
        # DataTable exposes mutable Column objects keyed by ColumnKey;
        # changing `.width` causes the next render pass to lay them out
        # at the new size. We refresh the table afterwards so the cell
        # contents (which we pre-truncate against the new widths) are
        # regenerated at the new column boundaries. v0.5.18 — every
        # column participates, not just the flex set.
        try:
            table: DataTable = self.query_one("#dashboard-table", DataTable)
        except Exception:
            return
        for name in new_widths:
            key = self._col_keys.get(name)
            if key is None:
                continue
            col = table.columns.get(key)
            if col is None:
                continue
            try:
                # v0.5.20 — read from ``new_widths`` (all 12 columns),
                # not ``self._flex_widths`` (5 keys only). The prior
                # code KeyError'd silently for the 7 fixed columns,
                # leaving them frozen at on_mount widths so the table
                # never expanded to fill the terminal after a resize
                # (originator directive 2026-05-21T15:36Z).
                col.width = new_widths[name]
                # Some Textual versions cache the rendered content_width
                # alongside the declared width; reset auto_width to force
                # the layout engine to honor the new width.
                if hasattr(col, "auto_width"):
                    col.auto_width = False
            except Exception:
                pass
        # Re-render rows with the new max_widths. _refresh_table is
        # already idempotent (clear + re-add) so this is safe to call.
        try:
            self._refresh_table()
        except Exception:
            pass

    # ── helpers ────────────────────────────────────────────────────────────

    def _build_track_map(self) -> dict[str, Path]:
        """Map track name → track directory across every linked project.

        Phase 2 cross-project aggregation
        (design.per-project-agent-ownership~e130546a §4.3): the dashboard
        used to scan only ``self.tracks_dir`` (reflection's own tracks).
        Now it walks every linked project's tracks dir so cross-project
        tracks (e.g. ``tbd/agent/runtime/tracks/crimes-drafter/``) show
        up in the Wakes section.

        Orchestrator entries win on name collision (yielded first by
        :func:`each_linked_project_root`); a duplicate name in a linked
        project is skipped.
        """
        from agent.runtime.lib.linked_projects import (  # noqa: PLC0415
            each_linked_project_root,
        )
        # self.tracks_dir is <reflection_root>/agent/runtime/tracks; its
        # parents[2] is reflection's own root.
        try:
            reflection_root = self.tracks_dir.resolve().parents[2]
        except (IndexError, OSError):
            reflection_root = None
        mapping: dict[str, Path] = {}
        for proj_root in each_linked_project_root(reflection_root):
            tracks_dir = proj_root / "agent" / "runtime" / "tracks"
            if not tracks_dir.is_dir():
                continue
            for d in sorted(tracks_dir.iterdir(), key=lambda p: p.name):
                if not d.is_dir() or d.is_symlink() or d.name.startswith("."):
                    continue
                if d.name in mapping:
                    continue
                mapping[d.name] = d
        return mapping

    def _track_dir(self, name: str) -> Path:
        """Resolve a track name to its directory across linked projects.

        Falls back to ``self.tracks_dir / name`` for unknown names so
        callers that probe hypothetical paths keep their prior behavior.
        """
        mapping = self._build_track_map()
        return mapping.get(name, self.tracks_dir / name)

    def _all_tracks(self) -> list[str]:
        return sorted(self._build_track_map().keys())

    def _selected_track(self) -> Optional[str]:
        table: DataTable = self.query_one("#dashboard-table", DataTable)
        if not self._track_rows:
            return None
        row_idx = table.cursor_row
        # _track_rows includes only track rows (not expand sub-rows)
        # We need to figure out which track row the cursor is on
        # by iterating through the rendered rows
        if row_idx < 0 or row_idx >= table.row_count:
            return None
        # Walk through the row keys to find the track at cursor_row
        row_keys = list(table.rows.keys())
        if row_idx >= len(row_keys):
            return None
        key = row_keys[row_idx].value
        # key is either "track:{name}" or "expand:{name}:{lineno}"
        if key and key.startswith("track:"):
            return key[6:]
        # if on an expand sub-row, find the parent track
        if key and key.startswith("expand:"):
            parts = key.split(":", 2)
            return parts[1] if len(parts) >= 2 else None
        return None

    # ── refresh ────────────────────────────────────────────────────────────

    def _contract_health_badge(self) -> str:
        """Protocol validator removed — always clean."""
        return "✅ contract"

    def _refresh_status_bar(self) -> None:
        # Skip refresh when a sub-screen is active — the #status-bar widget
        # lives in the default screen's DOM; querying it from a pushed screen
        # raises NoMatches.
        if len(self.screen_stack) > 1:
            return
        import datetime
        today = datetime.date.today().isoformat()
        disp = _dispatch_status()
        badge = self._contract_health_badge()
        self.query_one("#status-bar", Static).update(
            f"reflection  ·  {today}  ·  dispatcher: {disp}  ·  {badge}"
        )

    def _refresh_table(self) -> None:
        # Skip refresh when a sub-screen is active — the #dashboard-table
        # widget lives in the default screen's DOM; querying it from a pushed
        # screen raises NoMatches.
        if len(self.screen_stack) > 1:
            return
        table: DataTable = self.query_one("#dashboard-table", DataTable)
        old_cursor = table.cursor_row

        # Bundled-polish item 3 (v0.4.71) + item 35 (v0.4.83): capture scroll
        # state before rebuild and restore inside the same batch_update window
        # so the intermediate empty/scrolled-to-top frame never paints. Pre-
        # v0.4.83 used call_after_refresh to restore — the deferred restore
        # left a one-frame flash because the table painted with scroll_y=0
        # before the deferred callback ran. Wrapping clear/rebuild/restore in
        # `self.batch_update()` suspends the screen paint until the context
        # exits with the final scroll position in place.
        old_scroll_y = float(table.scroll_y)
        old_max_scroll = float(table.max_scroll_y)
        was_at_bottom = (
            old_max_scroll > 0 and old_scroll_y >= old_max_scroll - 0.5
        )

        # Phase 2: build the cross-project track map once per refresh
        # (design.per-project-agent-ownership~e130546a §4.3). All path
        # expressions below resolve through this map so cross-project
        # tracks (e.g. <tbd>/agent/runtime/tracks/crimes-drafter/) carry
        # the correct dir, not a phantom path under reflection.
        track_map = self._build_track_map()

        def _td(name: str) -> Path:
            return track_map.get(name, self.tracks_dir / name)

        all_names = sorted(track_map.keys())

        # Filter
        if self._filter:
            names = [n for n in all_names if self._filter.lower() in n.lower()]
        else:
            names = all_names

        # Build state map and sort
        states = {}
        for name in names:
            track_dir = _td(name)
            states[name] = _track_state(track_dir)

        # v0.4.77 item 23: user-driven sort takes priority. When unset,
        # fall back to the default _sort_key (running > paused > idle ...
        # grouping, then last-activity recency).
        if self._sort_column is not None:
            # v0.4.96 (originator 2026-05-21T09:19Z): partition em-dash
            # rows out so they always sink to the bottom regardless of
            # sort direction. `reverse=True` flips both the value order
            # *and* a single-key missing flag, which is the opposite of
            # what the operator wants — em-dashes belong at the bottom
            # whether the column is sorted asc or desc. A two-list
            # partition avoids the flip entirely.
            col = self._sort_column
            has_value: list[str] = []
            missing: list[str] = []
            for n in names:
                if col in _NUMERIC_COLUMNS and _sort_is_missing(
                    n, col, states[n], _td(n)
                ):
                    missing.append(n)
                else:
                    has_value.append(n)
            has_value.sort(
                key=lambda n: _sort_value(n, col, states[n], _td(n)),
                reverse=(self._sort_direction == "desc"),
            )
            missing.sort(key=lambda n: n.lower())
            names = has_value + missing
        else:
            names.sort(key=lambda n: _sort_key(n, states[n], _td(n)))

        # Rebuild table — wrapped in batch_update so the intermediate state
        # (empty table, scroll_y=0) never paints. The matching context-manager
        # exit is after _restore_scroll() runs synchronously below.
        _rebuild_ctx = self.batch_update()
        _rebuild_ctx.__enter__()
        table.clear()
        self._track_rows = []
        new_row_count = 0

        for name in names:
            state = states[name]
            icon = _STATE_ICON.get(state, "?")
            track_dir = _td(name)

            if "running" in state or "paused" in state:
                activity = _fmt_activity(name)
                runtime = _fmt_runtime(track_dir / "last-wake-start.timestamp")
                cost = _fmt_cost(name)
            else:
                activity = "-"
                runtime = "-"
                cost = "-"

            unread = _unread_count(track_dir)
            followups = _followup_count(track_dir)
            expand_marker = "▾" if name == self._expanded_track else "▸"

            # spec.dashboard-column-layout-v2~3370f397 FR2/FR3/FR5 —
            # read focus/plan/blocked_on from status.yaml and pre-truncate
            # in _fmt_status_cell. INV-NO-MARKUP-EXEC: every user-data
            # cell wrapped in Text(..., markup=False).
            status_payload = _read_track_status_safe(name)
            # v0.4.76 item 22: max_width comes from the live responsive
            # layout instead of hardcoded constants. Widths grow when
            # the terminal is wider than the 161-col baseline (was 143
            # pre-v0.4.78 item 29); the truncation rule per FR5 is
            # unchanged.
            focus_str = _fmt_status_cell(
                status_payload.get("focus"), self._flex_widths["focus"], state
            )
            plan_str = _fmt_status_cell(
                status_payload.get("plan"), self._flex_widths["plan"], state
            )
            blocked_str = _fmt_status_cell(
                status_payload.get("blocked_on"), self._flex_widths["blocked"], state
            )

            # v0.4.78 item 29: active-deliverable cell. Read-only;
            # truncated with the standard ellipsis at the flex max.
            # The cell is populated whether the track is running or
            # not — "ambient" / a scoped deliverable is meaningful at
            # rest, unlike focus/plan/blocked which are wake-scoped.
            deliverable_raw = _active_deliverable(track_dir)
            deliv_max = self._flex_widths["deliverable"]
            if len(deliverable_raw) > deliv_max:
                deliverable_str = deliverable_raw[: deliv_max - 1] + _ELLIPSIS
            else:
                deliverable_str = deliverable_raw

            # FR5 also clamps name + activity. Name stays fixed (24);
            # activity participates in the responsive layout and grows
            # with terminal width.
            # v0.5.18 — name participates in fit-to-terminal layout.
            name_max = self._col_widths.get("name", _FIXED_COLUMN_WIDTHS["name"])
            name_trunc = name if len(name) <= name_max else name[: name_max - 1] + _ELLIPSIS
            activity_max = self._flex_widths["activity"]
            activity_trunc = (
                activity if len(activity) <= activity_max
                else activity[: activity_max - 1] + _ELLIPSIS
            )

            # Semantic color for state word + stable color for track title.
            # Shares _track_color with `reflect track session` so a given
            # track renders the same hue across both views.
            state_text = Text(f"{icon} {state}", style=_state_color(state))
            track_bg, _ = _track_color(name)
            # INV-NO-MARKUP-EXEC: rich.text.Text(plain_str, ...) stores the
            # literal string — markup is only parsed by Text.from_markup
            # (which we never call). Passing user-data through this ctor
            # is safe by construction.
            # Instance badge: append "·N" when N>=1 synthetic instances are running
            inst_count = _active_instance_count(track_dir)
            name_display = name_trunc + (f" \xb7{inst_count + 1}" if inst_count >= 1 else "")
            name_text = Text(name_display, style=track_bg, no_wrap=True)
            activity_text = Text(activity_trunc, no_wrap=True)
            focus_text = Text(focus_str, no_wrap=True)
            plan_text = Text(plan_str, no_wrap=True)
            blocked_text = Text(blocked_str, no_wrap=True)
            # Ambient deliverable cells dim slightly so the scoped tracks
            # visually float to the foreground — operator at-a-glance
            # signal for "where is real product work happening".
            if deliverable_str == _AMBIENT_DELIVERABLE:
                deliverable_text = Text(deliverable_str, style="dim", no_wrap=True)
            else:
                deliverable_text = Text(deliverable_str, no_wrap=True)

            # v0.4.72 items 13+14: runtime relocated between activity
            # and 📨; followup glyph swapped ☑ → ✅. v0.4.78 item 29:
            # deliverable column inserted before focus. Column order:
            #   ▸/▾ | state | name | activity | runtime | 📨 | ✅ | deliverable | focus | plan | blocked | cost
            table.add_row(
                expand_marker,
                state_text,
                name_text,
                activity_text,
                runtime,
                str(unread) if unread else "-",
                str(followups) if followups else "-",
                deliverable_text,
                focus_text,
                plan_text,
                blocked_text,
                cost,
                key=f"track:{name}",
            )
            self._track_rows.append(name)
            new_row_count += 1

        # Restore cursor position. v0.5.23 — root-cause of the scroll-jump:
        # Textual DataTable.clear() does `cursor_coordinate = Coordinate(0,0)`
        # which fires the `watch_cursor_coordinate` watcher; the watcher
        # ALWAYS enqueues a deferred `_scroll_cursor_into_view` via
        # `call_after_refresh` when `_require_update_dimensions` is True
        # (DataTable lines 1190-1193). v0.5.21 thought `move_cursor(
        # scroll=False)` would suppress this — but the watcher fires on the
        # `cursor_coordinate = destination` assignment inside move_cursor,
        # independent of the `scroll` arg. Two scroll-cursor-into-view
        # callbacks end up enqueued (one from clear()'s reset, one from
        # move_cursor's set) and both fire AFTER any synchronous scroll_to
        # we make inside the batch — yanking the viewport to wherever the
        # cursor is.
        #
        # Fix: pass scroll=False to suppress move_cursor's own explicit
        # scroll call, AND enqueue our scroll restore via call_after_refresh
        # so it lands in the FIFO queue AFTER the watcher's deferred scrolls
        # and AFTER _update_dimensions (on idle) gives us correct
        # virtual_size. batch_update suppresses intermediate paints, so the
        # one-frame flash that motivated the pre-v0.4.83 synchronous restore
        # does not occur — the next paint after batch exit + idle runs once
        # the queue is drained.
        if new_row_count > 0:
            table.move_cursor(
                row=min(old_cursor, new_row_count - 1), scroll=False
            )

        # Best-effort synchronous restore (covers the common case where
        # virtual_size is already correct). The call_after_refresh below
        # is the actual guard.
        try:
            if was_at_bottom:
                table.scroll_end(animate=False)
            else:
                table.scroll_to(y=old_scroll_y, animate=False)
        except Exception:
            pass

        # Close the batch_update context that wrapped clear + rebuild + restore.
        try:
            _rebuild_ctx.__exit__(None, None, None)
        except Exception:
            pass

        # Real fix — enqueue scroll restore AFTER the cursor_coordinate
        # watcher's deferred scroll-cursor-into-view callbacks. Textual
        # processes call_after_refresh in FIFO order; the watcher enqueued
        # its scroll-cursor-into-view during clear() and move_cursor()
        # above, so our restore landing last is what holds the operator's
        # scroll position across the 1Hz refresh (originator directive
        # 2026-05-21T16:12Z — "scroll-jump bug STILL persists — v0.5.21
        # did not fix it").
        def _restore_scroll_after_refresh() -> None:
            try:
                if was_at_bottom:
                    table.scroll_end(animate=False)
                else:
                    table.scroll_to(y=old_scroll_y, animate=False)
            except Exception:
                pass

        try:
            self.call_after_refresh(_restore_scroll_after_refresh)
        except Exception:
            pass

        # Bundled-polish item 4 — render the expanded-track tail panel
        # below the DataTable with ANSI escape sequences parsed as styled
        # Rich text.
        self._refresh_expand_tail()

    # ── actions ────────────────────────────────────────────────────────────

    def on_key(self, event: Key) -> None:
        """Explicit key routing — belt-and-suspenders over BINDINGS priority=True.

        Textual 0.89.x DataTable swallows keypresses before App-level BINDINGS
        fire even with priority=True. Route explicitly here to guarantee all
        shortcuts invoke their handlers.
        """
        if self._filtering:
            return  # Input widget handles keys while filter is active
        # v0.4.73 item 19: when focus is on the tail panel, route the
        # navigation keys (j/k/down/up) to scroll the tail content
        # instead of moving the table cursor. PgUp/PgDn/Home/End fall
        # through to the existing block below (works in both focus modes).
        if (
            self._focus_target == "tail"
            and self._expanded_track is not None
            and event.key in ("j", "k", "down", "up")
        ):
            try:
                scroll = self.query_one("#expand-tail-scroll", VerticalScroll)
            except Exception:
                scroll = None
            if scroll is not None:
                event.prevent_default()
                event.stop()
                if event.key in ("j", "down"):
                    scroll.scroll_down(animate=False)
                else:
                    scroll.scroll_up(animate=False)
                return
        # v0.4.71 item 12: PgUp/PgDn/Home/End scroll the tail panel when
        # a track is expanded. When nothing is expanded, these keys fall
        # through to default DataTable scrolling.
        if self._expanded_track is not None and event.key in (
            "pageup", "pagedown", "home", "end",
        ):
            try:
                scroll = self.query_one("#expand-tail-scroll", VerticalScroll)
            except Exception:
                scroll = None
            if scroll is not None:
                event.prevent_default()
                event.stop()
                if event.key == "pageup":
                    scroll.scroll_page_up(animate=False)
                elif event.key == "pagedown":
                    scroll.scroll_page_down(animate=False)
                elif event.key == "home":
                    scroll.scroll_home(animate=False)
                elif event.key == "end":
                    scroll.scroll_end(animate=False)
                return
        key_to_action: dict[str, str] = {
            "j": "cursor_down",
            "k": "cursor_up",
            "down": "cursor_down",
            "up": "cursor_up",
            "space": "toggle_expand",
            "enter": "open_session",
            "e": "toggle_enable",
            "i": "open_inbox",
            # v0.5.10: belt-and-suspenders routing for `f` analogous to
            # `i` — opens the followups panel for the selected track.
            "f": "open_followups",
            "s": "wake_start",
            "x": "wake_stop",
            "tab": "toggle_focus",
            "plus": "tail_grow",
            "equals_sign": "tail_grow",
            "minus": "tail_shrink",
            "slash": "focus_filter",
            "escape": "clear_filter",
            "q": "quit",
            # v0.4.95 (originator 2026-05-21T09:02Z): belt-and-suspenders
            # routing for the sort hotkeys. Some terminal stacks (esp.
            # tmux / mosh / containerized PTYs) don't deliver uppercase
            # letter event.key reliably to App-level Binding dispatch
            # even with priority=True — DataTable's local key handlers
            # win the race. Routing the column-sort hotkeys through
            # the same on_key dispatcher used for j/k/etc. guarantees
            # the action fires regardless of focus or terminal quirks.
            # Lowercase and uppercase both map to the same action so
            # v0.4.97: ⟨O⟩ cycles right (next column), ⟨o⟩ cycles
            # left (previous column). Both wrap.
            "O": "sort_cycle",
            "o": "sort_cycle_left",
            "N": "sort_name",
            "A": "sort_activity",
            "R": "sort_runtime",
            "B": "sort_inbox",
            "F": "sort_followup",
            "C": "sort_cost",
            "T": "sort_state",
            "D": "sort_deliverable",
        }
        action_name = key_to_action.get(event.key)
        if action_name is not None:
            event.prevent_default()
            event.stop()
            self.call_later(self.run_action, action_name)

    def _move_cursor_skip_expand(self, direction: int) -> None:
        """Advance cursor by `direction` (±1), skipping expand: sub-rows.

        The selection set is "top-level track rows only" — expand-row
        keys (prefix `expand:`) are display-only and never selectable.
        Wraps top↔bottom.
        """
        table: DataTable = self.query_one("#dashboard-table", DataTable)
        row_keys = list(table.rows.keys())
        n = len(row_keys)
        if n == 0:
            return
        current = table.cursor_row
        for step in range(1, n + 1):
            idx = (current + direction * step) % n
            key = row_keys[idx].value
            if key and key.startswith("track:"):
                table.move_cursor(row=idx)
                return

    def action_cursor_down(self) -> None:
        self._move_cursor_skip_expand(1)

    def action_cursor_up(self) -> None:
        self._move_cursor_skip_expand(-1)

    def action_toggle_expand(self) -> None:
        track = self._selected_track()
        if track is None:
            return
        # Single-track expansion (item 4): toggling the currently-expanded
        # track collapses it; toggling any other track replaces the
        # expansion. The tail is rendered in the full-width bottom panel.
        if self._expanded_track == track:
            self._expanded_track = None
            # v0.4.73 item 19: collapsing the tail panel restores focus
            # to the table — otherwise the operator could end up with
            # focus on a now-invisible widget.
            if self._focus_target != "table":
                try:
                    tbl = self.query_one("#dashboard-table", DataTable)
                    scr = self.query_one("#expand-tail-scroll", VerticalScroll)
                    tbl.focus()
                    tbl.add_class("has-focus")
                    scr.remove_class("has-focus")
                    self._focus_target = "table"
                except Exception:
                    pass
        else:
            self._expanded_track = track
        self._refresh_table()

    # ── v0.4.73 item 18: tail-panel resize ─────────────────────────────────

    def _apply_tail_max_height(self) -> None:
        """Set the expand-pane height from self._tail_lines.

        Static CSS can't reference instance state, so we set the style
        imperatively at mount time and after every resize. Bounded by
        the current terminal height so the panel can't push the
        DataTable below visibility.

        v0.5.44 (originator 2026-05-26T10-46-40Z): height applies to
        the OUTER pane (#expand-pane), not the inner tail scroll. The
        pane carries the sized region; the focus/plan block and the
        tail scroll share that region inside it. Mirror the same value
        onto #expand-tail-scroll.styles.max_height for back-compat
        (older regression tests assert against the scroll widget).
        """
        try:
            pane = self.query_one("#expand-pane", Container)
        except Exception:
            return
        # Cap at terminal_height - 5 so the table stays visible. Fall back
        # to self._tail_lines when self.size isn't populated yet (boot).
        try:
            term_h = int(self.size.height) if self.size.height else 0
        except Exception:
            term_h = 0
        if term_h > 0:
            ceiling = max(_TAIL_LINES_MIN, term_h - 5)
            applied = min(self._tail_lines, ceiling)
        else:
            applied = self._tail_lines
        pane.styles.height = applied
        # Mirror onto the inner scroll's max_height so prior tests /
        # introspection paths that look there still see the right value.
        # The scroll's height is 1fr inside the pane; max_height bounds
        # it identically when the pane is the constraining parent.
        try:
            scroll = self.query_one("#expand-tail-scroll", VerticalScroll)
            scroll.styles.max_height = applied
        except Exception:
            pass

    def _resize_tail(self, delta: int) -> None:
        """Adjust the tail-panel line count and persist the new value.

        Clamps to [_TAIL_LINES_MIN, terminal_height - 5]. Writes to
        ~/.config/reflect/dashboard.yaml so the choice survives restart.
        No-ops when the new value equals the current.
        """
        try:
            term_h = int(self.size.height) if self.size.height else 0
        except Exception:
            term_h = 0
        if term_h > 0:
            hard_max = max(_TAIL_LINES_MIN, term_h - 5)
        else:
            hard_max = _TAIL_LINES_MAX
        new_val = max(_TAIL_LINES_MIN, min(hard_max, self._tail_lines + delta))
        if new_val == self._tail_lines:
            return
        self._tail_lines = new_val
        # Persist (best-effort; never raises). Loading priority puts env
        # var above the config file, so a user with the env var set will
        # see runtime changes apply to the live session but not persist —
        # documented behavior.
        cfg = _load_dashboard_config()
        cfg["expanded_tail_lines"] = new_val
        _save_dashboard_config(cfg)
        # Re-render the tail panel with the new line count and update
        # the visible max-height immediately.
        self._apply_tail_max_height()
        self._refresh_expand_tail()

    # ── v0.4.77 item 23: column-sort actions ───────────────────────────────

    def _set_sort(self, column: str) -> None:
        """Apply or toggle a user-driven sort by `column`.

        Pressing the same column key twice flips ascending ↔ descending.
        Pressing a new column key lands the sort at its natural default
        direction — ``desc`` for numeric / count columns (runtime, inbox,
        followup, cost) so the highest value floats to the top; ``asc``
        for text columns. Persists the new (column, direction) to
        ~/.config/reflect/dashboard.yaml so the operator's choice
        survives a dashboard restart.
        """
        if column not in _SORTABLE_COLUMNS:
            return
        if self._sort_column == column:
            self._sort_direction = "desc" if self._sort_direction == "asc" else "asc"
        else:
            self._sort_column = column
            # v0.4.96: numeric columns land DESC by default so the largest
            # value floats to the top; text columns stay ASC. Toggle still
            # flips both directions via the branch above.
            self._sort_direction = _default_sort_direction(column)
        self._persist_sort()
        self._apply_sort_indicators()
        self._refresh_table()

    def _clear_sort(self) -> None:
        """Drop the user-driven sort and return to the default ordering."""
        if self._sort_column is None:
            return
        self._sort_column = None
        self._sort_direction = "asc"
        self._persist_sort()
        self._apply_sort_indicators()
        self._refresh_table()

    def _cycle_sort(self, direction: int = +1) -> None:
        """Advance the sort to the next column in `_SORT_CYCLE_ORDER`.

        v0.4.94 (originator 2026-05-21T08:48Z). Each press steps one
        position to the right; the position after the last wraps back
        to the first.

        v0.4.96 (originator 2026-05-21T09:19Z). Direction resets to the
        column's natural default on every step — ``desc`` for numeric /
        count columns (runtime, inbox, followup, cost) so the largest
        value is on top; ``asc`` for text columns (state, name,
        activity, deliverable). The behavior stays predictable: each
        cycle position lands the column in the direction operators
        almost always want, and a press of the column's dedicated
        hotkey (or another full cycle) flips it.

        v0.4.97 (originator 2026-05-21T09:23Z). ``direction`` parameter
        added — ``+1`` steps right (next column, wraps from last back
        to first), ``-1`` steps left (previous column, wraps from
        first back to last). ``O`` binds to right; ``o`` binds to
        left. The natural-default-direction behavior from v0.4.96 is
        preserved on every step regardless of stride sign.

        When the current `_sort_column` is `None` or not a member of
        `_SORT_CYCLE_ORDER` (a legacy persisted value), the cycle
        starts at the first position when stepping right (``+1``) and
        at the last position when stepping left (``-1``) — so the
        very first ``o`` press lands on the rightmost sortable column
        (``deliverable``) and the very first ``O`` press lands on the
        leftmost (``state``).
        """
        cur = self._sort_column
        try:
            idx = _SORT_CYCLE_ORDER.index(cur) if cur is not None else None
        except ValueError:
            idx = None
        if idx is None:
            # Cold-start behavior depends on direction so the first press
            # lands somewhere intuitive: forward starts at the first
            # column, backward starts at the last column.
            nxt_idx = 0 if direction >= 0 else len(_SORT_CYCLE_ORDER) - 1
        else:
            nxt_idx = (idx + direction) % len(_SORT_CYCLE_ORDER)
        nxt = _SORT_CYCLE_ORDER[nxt_idx]
        self._sort_column = nxt
        # v0.4.96: each cycle step lands the new column in its natural
        # default direction (desc for numeric / count columns, asc for
        # text). Operator can still toggle by re-pressing the column's
        # dedicated hotkey or cycling around back to it.
        self._sort_direction = _default_sort_direction(nxt)
        self._persist_sort()
        self._apply_sort_indicators()
        self._refresh_table()

    def _persist_sort(self) -> None:
        cfg = _load_dashboard_config()
        if self._sort_column is None:
            cfg.pop("sort_column", None)
            cfg.pop("sort_direction", None)
        else:
            cfg["sort_column"] = self._sort_column
            cfg["sort_direction"] = self._sort_direction
        _save_dashboard_config(cfg)

    # Display labels per column key — match the headers added in on_mount.
    # When the active sort points at one of these columns, the label gets
    # an `↑` or `↓` suffix so the operator can see what they sorted by.
    _SORT_HEADER_BASE = {
        "expand": "▸/▾",
        "state": "state",
        "name": "name",
        "activity": "activity",
        "runtime": "runtime",
        "inbox": "📨",
        "followup": "✅",
        "deliverable": "deliverable",
        "focus": "focus",
        "plan": "plan",
        "blocked": "blocked",
        "cost": "cost",
    }

    def _apply_sort_indicators(self) -> None:
        """Refresh DataTable column header labels with sort arrows.

        Mutates the `.label` of each `Column` via the ColumnKey handles
        stored in `self._col_keys`. Best-effort — silently swallows any
        Textual-internal access errors so a sort-key press never crashes
        the app.
        """
        try:
            table: DataTable = self.query_one("#dashboard-table", DataTable)
        except Exception:
            return
        arrow = " ↑" if self._sort_direction == "asc" else " ↓"
        for col_name, base in self._SORT_HEADER_BASE.items():
            key = self._col_keys.get(col_name)
            if key is None:
                continue
            col = table.columns.get(key)
            if col is None:
                continue
            if self._sort_column == col_name:
                new_label = Text(f"{base}{arrow}", style="bold yellow")
            else:
                new_label = base
            try:
                col.label = new_label
            except Exception:
                pass
        # Force a header repaint by toggling DataTable refresh.
        try:
            table.refresh()
        except Exception:
            pass

    def action_sort_name(self) -> None:
        self._set_sort("name")

    def action_sort_activity(self) -> None:
        self._set_sort("activity")

    def action_sort_runtime(self) -> None:
        self._set_sort("runtime")

    def action_sort_inbox(self) -> None:
        self._set_sort("inbox")

    def action_sort_followup(self) -> None:
        self._set_sort("followup")

    def action_sort_cost(self) -> None:
        self._set_sort("cost")

    def action_sort_state(self) -> None:
        self._set_sort("state")

    def action_sort_deliverable(self) -> None:
        # v0.4.78 item 29: lexical sort by deliverable slug.
        self._set_sort("deliverable")

    def action_sort_clear(self) -> None:
        self._clear_sort()

    def action_sort_cycle(self) -> None:
        # v0.4.94: ⟨O⟩ — cycle through sortable columns in display order.
        # v0.4.97: ⟨O⟩ (right / forward), paired with action_sort_cycle_left.
        self._cycle_sort(direction=+1)

    def action_sort_cycle_left(self) -> None:
        # v0.4.97 (originator 2026-05-21T09:23Z): ⟨o⟩ — cycle through
        # sortable columns in REVERSE display order. Pairs with the
        # forward cycle bound to ⟨O⟩.
        self._cycle_sort(direction=-1)

    def action_tail_grow(self) -> None:
        self._resize_tail(+_TAIL_LINES_STEP)

    def action_tail_shrink(self) -> None:
        self._resize_tail(-_TAIL_LINES_STEP)

    # ── v0.4.73 item 19: focus toggle ──────────────────────────────────────

    def action_toggle_focus(self) -> None:
        """Switch keyboard focus between the table and the tail panel.

        No-op when no track is expanded (tail panel not visible).
        Updates the has-focus class for visual indication and flips
        self._focus_target so on_key routes j/k correctly.
        """
        if self._expanded_track is None:
            return  # Tail panel not visible — nothing to switch to.
        try:
            table = self.query_one("#dashboard-table", DataTable)
            scroll = self.query_one("#expand-tail-scroll", VerticalScroll)
        except Exception:
            return
        if self._focus_target == "table":
            scroll.focus()
            table.remove_class("has-focus")
            scroll.add_class("has-focus")
            self._focus_target = "tail"
        else:
            table.focus()
            scroll.remove_class("has-focus")
            table.add_class("has-focus")
            self._focus_target = "table"

    def _refresh_expand_tail(self) -> None:
        """Render the currently-expanded track's tail log into the
        bottom panel with ANSI escape sequences parsed as styled Rich text.

        Bundled-polish item 4 (originator directive 2026-05-20T08:39Z).
        Replaces the prior DataTable column-0 sub-row approach which
        clipped tail content to the 3-char ▸/▾ column width and rendered
        ANSI escapes as literal `\\x1b[...m` text.
        """
        try:
            panel = self.query_one("#expand-tail", Static)
            scroll = self.query_one("#expand-tail-scroll", VerticalScroll)
            status_panel = self.query_one("#expand-status-panel", Static)
            pane = self.query_one("#expand-pane", Container)
        except Exception:
            return
        track = self._expanded_track
        if track is None:
            pane.remove_class("visible")
            scroll.remove_class("visible")
            status_panel.remove_class("visible")
            status_panel.update("")
            panel.update("")
            return
        # v0.5.43: the tail-pane height is a GLOBAL UI setting, not
        # per-track. Re-assert self._tail_lines on every render so a
        # track-switch (collapse-A / expand-B) cannot revive the CSS
        # default `max-height: 40` or any stale per-widget style. The
        # +/- hotkeys mutate self._tail_lines once; every render mirrors
        # that single source of truth onto the live scroll wrapper.
        self._apply_tail_max_height()
        # v0.4.73 item 18: line count is per-instance (self._tail_lines)
        # and mutable via the +/- hotkeys. _expanded_lines() seeds the
        # initial value at __init__.
        lines = _tail_lines(track, self._tail_lines)
        if not lines:
            body = Text("(no log)", style="dim italic")
            line_count = 0
        else:
            body = Text(no_wrap=False)
            for i, line in enumerate(lines):
                if i > 0:
                    body.append("\n")
                # v0.4.71 item 10: _colorize_tail_line applies heuristic
                # styling (cyan for Read/Glob/Grep, green for Bash, magenta
                # for Write/Edit, red for errors, yellow for warnings).
                # Embedded ANSI escapes — if present — pass through via
                # Text.from_ansi inside the helper.
                body.append_text(_colorize_tail_line(line))
            line_count = len(lines)
        # Header: track-colored bar identifying which track this is.
        bg, fg = _track_color(track)
        header = Text(
            f" {track}  ·  tail ({line_count} lines) ",
            style=f"bold {fg} on {bg}",
            no_wrap=True,
        )
        # v0.4.86 item 21 (4th complaint, originator 2026-05-20T11:49Z):
        # render the FOCUS / PLAN / BLOCKED ON block into a DEDICATED
        # Static widget above the tail scroll — same structure as
        # session_view's #status-panel. Previously the status block was
        # assembled INTO the tail Static (via Text.assemble); functionally
        # rendered but visually indistinguishable from the tail log
        # content, which is what the originator was seeing as "missing".
        # The dedicated widget + heavy bottom border (CSS) makes the
        # block visually separate. When all three fields are null the
        # status panel is hidden entirely (display:none via CSS).
        # For multi-instance tracks, _render_all_instances_status_block
        # shows each running instance's focus/plan/blocked_on with [N]
        # prefixed labels so the operator can distinguish which wake
        # owns which status.
        try:
            from agent.lib.status import get_all_statuses
            _all_snaps = get_all_statuses(track)
        except Exception:
            _all_snaps = []
        status_block = _render_all_instances_status_block(_all_snaps)
        if len(status_block.plain) > 0:
            status_panel.add_class("visible")
            status_panel.update(status_block)
        else:
            status_panel.remove_class("visible")
            status_panel.update("")
        full = Text.assemble(header, "\n", body)
        # v0.5.44: visibility is now controlled at the pane level so the
        # status block + tail scroll appear together as a single sized
        # region. .visible on scroll is kept harmless for back-compat.
        pane.add_class("visible")
        scroll.add_class("visible")
        panel.update(full)
        # Auto-scroll to bottom so newest tail lines are visible by default.
        # User can PgUp to review earlier content.
        try:
            scroll.scroll_end(animate=False)
        except Exception:
            pass

    def action_open_session(self) -> None:
        """Open the interactive session view for the selected track.

        Suspends the dashboard, runs SessionApp via the reflect CLI as a
        subprocess, then resumes the dashboard when the user exits.  This
        preserves the dashboard's full state (cursor, filter, expanded set)
        across the round-trip, and avoids asyncio event-loop nesting that
        would result from calling SessionApp.run() inside the dashboard's
        own loop.
        """
        track = self._selected_track()
        if track is None:
            return
        with self.suspend():
            subprocess.run(["reflect", "track", "session", track])

    def action_toggle_enable(self) -> None:
        track = self._selected_track()
        if track is None:
            return
        from agent.runtime.track_flags import is_manual, set_manual, clear_manual
        track_dir = self._track_dir(track)
        if is_manual(track_dir):
            clear_manual(track_dir)
        else:
            set_manual(track_dir)
        self._refresh_table()

    def action_open_inbox(self) -> None:
        track = self._selected_track()
        if track is None:
            return
        self.exit(track)

    def action_open_followups(self) -> None:
        """v0.5.10: open a followups panel for the selected track.

        Originator directive 2026-05-21T12-41-13Z: reuse the inbox
        view's rendering, pointed at ``followup/`` instead of
        ``inbox/``. The wrapper in
        [agent/cli/dashboard.py](/agent/cli/dashboard.py) parses the
        ``followup:`` prefix and instantiates ``InboxApp`` with the
        followup directory + ``.completed/`` archive + label
        ``"followups"``.
        """
        track = self._selected_track()
        if track is None:
            return
        self.exit(f"followup:{track}")

    def action_open_originator_inbox(self) -> None:
        """v0.4.77 item 26: jump straight to the originator's inbox.

        The caller (cmd_dashboard in agent/cli/dashboard.py) opens an
        InboxApp on whatever string we return from .exit(). Passing
        the literal "originator" routes the operator there regardless
        of the cursor's current row. The selected-track shortcut `i`
        is unchanged.
        """
        self.exit("originator")

    def action_wake_start(self) -> None:
        track = self._selected_track()
        if track is None:
            return
        subprocess.Popen(
            ["reflect", "wake", "start", track],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    def action_wake_stop(self) -> None:
        track = self._selected_track()
        if track is None:
            return
        subprocess.Popen(
            ["reflect", "wake", "stop", track],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    def action_focus_filter(self) -> None:
        inp: Input = self.query_one("#filter-input", Input)
        inp.add_class("visible")
        inp.focus()
        self._filtering = True

    def action_clear_filter(self) -> None:
        # v0.4.91 (item 33 escalation): `escape` first exits selection
        # mode if active (so the user can leave select mode without
        # having to remember a second hotkey), THEN falls through to
        # filter-clear behaviour.
        if self._select_mode:
            if _apply_mouse_capture(self, enabled=True):
                self._select_mode = False
                self._refresh_select_mode_indicator()
            return
        if self._filtering:
            inp: Input = self.query_one("#filter-input", Input)
            inp.remove_class("visible")
            inp.value = ""
            self._filter = ""
            self._filtering = False
            self.query_one("#dashboard-table", DataTable).focus()
            self._refresh_table()

    # v0.4.91 (item 33 escalation): selection-mode toggle. Releases
    # Textual's mouse capture in-place so the terminal's native
    # click-drag selection works in the expand-view tail panel.
    # Shares _apply_mouse_capture with inbox_app.
    def action_select_mode(self) -> None:
        new_state = not self._select_mode
        if not _apply_mouse_capture(self, enabled=not new_state):
            return
        self._select_mode = new_state
        self._refresh_select_mode_indicator()

    def _refresh_select_mode_indicator(self) -> None:
        """Update the shortcuts-bar to reflect selection-mode state."""
        try:
            bar: Static = self.query_one("#shortcuts-bar", Static)
        except Exception:
            return
        if self._select_mode:
            bar.update(
                " ⟨SELECT MODE⟩ drag to copy with mouse  ·  ⟨v⟩ or ⟨Esc⟩ exit "
            )
        else:
            bar.update(_SHORTCUTS_BAR_TEXT)

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "filter-input":
            self._filter = event.value
            self._refresh_table()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "filter-input":
            self.action_clear_filter()

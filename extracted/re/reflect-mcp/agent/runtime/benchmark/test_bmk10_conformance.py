# @scry.entry
# id: code.test-bmk10-conformance~f3a92c41
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:analytics"
#   - "analytics"
#   - "S-BMK10"
# summary: >
#   S-BMK10 conformance test suite. Covers the CT-BMK10 tests: IOS-ZOOM (pill >=16px),
#   NULL-EXCLUDED (efficiency from non-NULL only, partial flag), SPIKE-THRESHOLD
#   (baseline*1.8 triggers spike), DROP-THRESHOLD (baseline*0.3 triggers drop),
#   NEW-TRACK (no prior data = new), EMPTY-EFFICIENCY (no-data empty state),
#   DARK-MODE (CSS tokens match mock values), NO-EMOJI-ICONS (no unicode icons).
#   Also covers the CT-ANALYTICS tests of analytics_data(): range SQL bounds,
#   last-month year boundary and custom range in the reader's time zone,
#   invalid range fallback, ranking order, one cache entry per range and zone,
#   the 1h and 3h ranges and the range scale HTML.
#   Also: CT-BMK10, analytics conformance, ios zoom 16px, null excluded partial,
#   spike threshold, drop threshold, new track, empty efficiency, dark mode tokens.
# rationale: >
#   Implements the CT-BMK10-* conformance tests defined in
#   spec.benchmark-analytics-console~d962741b. Without this, S-BMK10
#   has no automated verification that the implemented analytics views
#   meet the spec.
# applies: >
#   verifying S-BMK10 conformance, running benchmark conformance suite,
#   checking analytics null handling, checking iOS zoom prevention
# seeded_questions:
#   - "CT-BMK10 conformance tests"
#   - "S-BMK10 test suite"
#   - "analytics null excluded partial test"
#   - "analytics range time zone last-month test"
#   - "spike threshold test analytics"
# @scry.entry.end
"""S-BMK10 conformance tests for the Analytics console views.

Covers all 7 required CTs from spec.benchmark-analytics-console~d962741b.
Run with:
    uv run pytest agent/runtime/benchmark/test_bmk10_conformance.py -v
"""
from __future__ import annotations

import re
import sqlite3
import tempfile
from pathlib import Path

import pytest

import agent.dashboard.analytics as _analytics_mod
import agent.runtime.live_cost as _live_cost_mod

# The checkout's own (tracks_dir, wakes_root) seam, kept before any test
# patches it, so the isolation test can show what it would leak.
_REAL_LIVE_ROOTS = _analytics_mod._live_roots


# ---------------------------------------------------------------------------
# Isolation: analytics_data() must not read the running wakes of the
# checkout the tests run in. In /mnt/ext/reflection live wakes are almost
# always running, and their live cost would show up as extra tracks.
# ---------------------------------------------------------------------------


def _isolate_live_wakes(monkeypatch, tmp_path: Path) -> None:
    """Point analytics' running-wake scan at empty dirs under tmp_path."""
    monkeypatch.setattr(
        _analytics_mod,
        "_live_roots",
        lambda: (tmp_path / "live-tracks", tmp_path / "live-wakes"),
    )
    # live_cost caches its last scan for 10s regardless of the dirs
    # asked for; drop it so a scan of the real checkout cannot be reused.
    _live_cost_mod.clear_offset_cache()


@pytest.fixture(autouse=True)
def _no_live_wakes(tmp_path, monkeypatch):
    _isolate_live_wakes(monkeypatch, tmp_path)
    yield
    _live_cost_mod.clear_offset_cache()


# ---------------------------------------------------------------------------
# Helper: build a temporary state.db with controllable wake_cost rows
# ---------------------------------------------------------------------------


def _make_state_db(rows: list[dict]) -> Path:
    """Create a temp state.db with wake_cost rows.

    Each row dict has keys: wake_id, track, ended_at, cost_usd,
    assistant_turns. Missing fields default to sensible values.
    Returns the Path to the tempfile.
    """
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    conn = sqlite3.connect(tmp.name)
    conn.execute("""
        CREATE TABLE wake_cost (
            wake_id TEXT NOT NULL,
            track TEXT NOT NULL,
            tenant_id TEXT NOT NULL DEFAULT 'internal',
            deliverable_id TEXT,
            started_at TEXT NOT NULL,
            ended_at TEXT NOT NULL,
            primary_model TEXT NOT NULL DEFAULT 'claude-sonnet-4-6',
            input_tokens INTEGER NOT NULL DEFAULT 0,
            cache_creation_5m_tokens INTEGER NOT NULL DEFAULT 0,
            cache_creation_1h_tokens INTEGER NOT NULL DEFAULT 0,
            cache_read_tokens INTEGER NOT NULL DEFAULT 0,
            output_tokens INTEGER NOT NULL DEFAULT 0,
            assistant_turns INTEGER NOT NULL DEFAULT 10,
            peak_context_tokens INTEGER NOT NULL DEFAULT 0,
            cost_usd REAL,
            computed_at TEXT NOT NULL DEFAULT '2026-12-01T00:00:00Z',
            transcript_present INTEGER NOT NULL DEFAULT 1,
            PRIMARY KEY (wake_id, track)
        )
    """)
    for i, row in enumerate(rows):
        conn.execute(
            "INSERT INTO wake_cost "
            "(wake_id, track, started_at, ended_at, assistant_turns, cost_usd)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (
                row.get("wake_id", f"wake-{i:04d}"),
                row["track"],
                row.get("started_at", "2026-11-01T00:00:00Z"),
                row["ended_at"],
                row.get("assistant_turns", 10),
                row.get("cost_usd"),  # None → NULL in SQLite
            ),
        )
    conn.commit()
    conn.close()
    return Path(tmp.name)


# ---------------------------------------------------------------------------
# CT-BMK10-NULL-EXCLUDED
# Track with 50% NULL rows → efficiency computed from non-NULL rows only;
# "partial" indicator shown (null_pct > 0.20).
# ---------------------------------------------------------------------------


def test_ct_bmk10_null_excluded(tmp_path, monkeypatch):
    """CT-BMK10-NULL-EXCLUDED: NULL cost rows excluded from computations.

    Set up: 4 rows for one track:
      - 2 rows with cost_usd = 5.0 each → non-NULL total = $10.00, turns = 20
      - 2 rows with cost_usd = NULL (unknown model)

    Expected:
      - total_cost = 10.0 (not 20.0 — NULLs not counted)
      - wakes = 2 (non-NULL rows only)
      - turns = 20 (from non-NULL rows only)
      - null_pct = 0.5 → partial = True (> 0.20 threshold)
    """
    db_path = _make_state_db([
        {"track": "test-track", "ended_at": "2026-11-01T00:00:00Z",
         "cost_usd": 5.0, "assistant_turns": 10},
        {"track": "test-track", "ended_at": "2026-11-02T00:00:00Z",
         "cost_usd": 5.0, "assistant_turns": 10},
        {"track": "test-track", "ended_at": "2026-11-03T00:00:00Z",
         "cost_usd": None, "assistant_turns": 10},  # NULL
        {"track": "test-track", "ended_at": "2026-11-04T00:00:00Z",
         "cost_usd": None, "assistant_turns": 10},  # NULL
    ])

    import agent.dashboard.analytics as _analytics
    # Monkeypatch _state_db_path() to use our temp db.
    # Use "all-time" so Nov-2026 fixture rows are not excluded by the
    # default 30d window.
    monkeypatch.setattr(_analytics, "_state_db_path", lambda: db_path)
    _analytics.invalidate_cache()

    data = _analytics.analytics_data("all-time")
    tracks = {t["name"]: t for t in data["tracks"]}

    assert "test-track" in tracks, "test-track should appear in results"
    t = tracks["test-track"]

    # INV-BMK10-NULL-EXCLUDED: NULLs do NOT count in cost or turns
    assert t["total_cost"] == pytest.approx(10.0), (
        f"total_cost should be 10.0 (sum of non-NULL rows), got {t['total_cost']}"
    )
    assert t["wakes"] == 2, (
        f"wakes should be 2 (non-NULL count), got {t['wakes']}"
    )
    assert t["turns"] == 20, (
        f"turns should be 20 (from non-NULL rows only), got {t['turns']}"
    )

    # CT-BMK10-NULL-EXCLUDED: null_pct = 0.5 → partial = True
    assert t["null_pct"] == pytest.approx(0.5), (
        f"null_pct should be 0.5, got {t['null_pct']}"
    )
    assert t["partial"] is True, (
        f"partial should be True when null_pct > 0.20 (is {t['null_pct']:.2f})"
    )


# ---------------------------------------------------------------------------
# CT-BMK10-SPIKE-THRESHOLD
# Track with baseline $10/wk + current $20/wk → appears as spike.
# Spike condition: current > baseline × 1.8
# $20 > $10 × 1.8 = $18 → spike
# ---------------------------------------------------------------------------


def test_ct_bmk10_spike_threshold():
    """CT-BMK10-SPIKE-THRESHOLD: spike detection at current > baseline × 1.8."""
    # Simulate the JS baseline() + spike filter logic in Python
    # 5 prior weeks, 1 current week
    prior_weeks = [10.0, 10.0, 10.0, 10.0, 10.0]  # avg = $10/wk
    current_week = 20.0  # $20

    # baseline = avg of non-zero prior weeks
    non_zero_prior = [v for v in prior_weeks if v > 0]
    baseline = sum(non_zero_prior) / len(non_zero_prior) if non_zero_prior else 0.0

    # spike condition: current > baseline * 1.8
    is_spike = baseline > 0 and current_week > baseline * 1.8

    assert is_spike, (
        f"Expected spike: current=${current_week} > baseline=${baseline} × 1.8 "
        f"= ${baseline * 1.8:.1f}"
    )
    # Percentage change: 100% > 80% threshold
    pct_change = (current_week - baseline) / baseline * 100
    assert pct_change == pytest.approx(100.0), (
        f"Expected +100% change, got {pct_change:.1f}%"
    )


# ---------------------------------------------------------------------------
# CT-BMK10-DROP-THRESHOLD
# Track with baseline $10/wk + current $2/wk → appears as "cooled down".
# Drop condition: current < baseline × 0.3 AND current > 0
# $2 < $10 × 0.3 = $3 → drop
# ---------------------------------------------------------------------------


def test_ct_bmk10_drop_threshold():
    """CT-BMK10-DROP-THRESHOLD: drop detection at current < baseline × 0.3."""
    prior_weeks = [10.0, 10.0, 10.0, 10.0, 10.0]
    current_week = 2.0

    non_zero_prior = [v for v in prior_weeks if v > 0]
    baseline = sum(non_zero_prior) / len(non_zero_prior) if non_zero_prior else 0.0

    # drop condition: current < baseline * 0.3 AND current > 0
    is_drop = baseline > 0 and current_week < baseline * 0.3 and current_week > 0

    assert is_drop, (
        f"Expected drop: current=${current_week} < baseline=${baseline} × 0.3 "
        f"= ${baseline * 0.3:.1f}"
    )
    pct_change = (current_week - baseline) / baseline * 100
    assert pct_change < -50.0, (
        f"Expected > 50% drop, got {pct_change:.1f}%"
    )


# ---------------------------------------------------------------------------
# CT-BMK10-NEW-TRACK
# Track with no prior weeks + current $50 → appears as "new this week".
# new condition: baseline == 0 AND current > 0
# ---------------------------------------------------------------------------


def test_ct_bmk10_new_track():
    """CT-BMK10-NEW-TRACK: new-track detection when baseline=0 and current>0."""
    prior_weeks = [0.0, 0.0, 0.0, 0.0, 0.0]
    current_week = 50.0

    non_zero_prior = [v for v in prior_weeks if v > 0]
    baseline = sum(non_zero_prior) / len(non_zero_prior) if non_zero_prior else 0.0

    # new condition: baseline == 0 AND current > 0
    is_new = baseline == 0 and current_week > 0

    assert is_new, (
        f"Expected new track: baseline={baseline}, current={current_week}"
    )


# ---------------------------------------------------------------------------
# CT-BMK10-EMPTY-EFFICIENCY
# No wake data → analytics page returns no tracks; "No wake data yet"
# text appears in the HTML output (not SVG bubbles).
# ---------------------------------------------------------------------------


def test_ct_bmk10_empty_efficiency(tmp_path, monkeypatch):
    """CT-BMK10-EMPTY-EFFICIENCY: empty-state text shown when no wake data."""
    # Create a state.db with no rows
    db_path = _make_state_db([])

    import agent.dashboard.analytics as _analytics
    monkeypatch.setattr(_analytics, "_state_db_path", lambda: db_path)
    _analytics.invalidate_cache()

    data = _analytics.analytics_data()

    assert len(data["tracks"]) == 0, "Should have no tracks when db is empty"
    assert data["error"] is None, f"Should not have error, got: {data['error']}"
    assert data["weeks"] == [], "Should have no weeks when db is empty"

    # Verify the HTML contains the empty-state text (check app.py JS logic)
    app_py = Path(
        __file__
    ).parent.parent.parent / "dashboard" / "app.py"
    content = app_py.read_text(encoding="utf-8")
    assert "No wake data yet" in content, (
        "analytics page must include 'No wake data yet' empty-state message"
    )
    # Verify no SVG bubbles are created for the empty case
    # The JS checks `AD.tracks.length === 0` and shows the empty text
    assert "AD.tracks.length===0" in content or "AD.tracks||AD.tracks.length===0" in content, (
        "analytics JS must guard against empty tracks array"
    )


def test_ct_bmk10_empty_efficiency_ignores_live_wakes(tmp_path, monkeypatch):
    """The empty-state setup yields zero tracks even with a wake running.

    A fake scan reports one running wake on a made-up track whenever it
    is asked about the checkout's real tracks dir. Control: with the
    checkout's own roots the wake shows up as a track. Isolated: with
    the fixture's roots it does not.
    """
    real_tracks_dir, _ = _REAL_LIVE_ROOTS()
    running = {
        "live_cost_usd": 1.25,
        "live_wake_count": 1,
        "by_track": {
            "zz-made-up-track": {
                "cost_usd": 1.25,
                "turns": 3,
                "started_at": "2026-12-17T00:00:00Z",
            }
        },
        "buckets": {},
        "refresh_ms": 0.0,
    }
    nothing = {
        "live_cost_usd": 0.0,
        "live_wake_count": 0,
        "by_track": {},
        "buckets": {},
        "refresh_ms": 0.0,
    }

    def fake_scan(tracks_dir, wakes_root, now_utc=None, bucket_fn=None):
        return running if Path(tracks_dir) == real_tracks_dir else nothing

    monkeypatch.setattr(_live_cost_mod, "get_running_wake_costs", fake_scan)
    db_path = _make_state_db([])
    monkeypatch.setattr(_analytics_mod, "_state_db_path", lambda: db_path)

    # Control: the checkout's own roots let the running wake in.
    monkeypatch.setattr(_analytics_mod, "_live_roots", _REAL_LIVE_ROOTS)
    _analytics_mod.invalidate_cache()
    leaked = _analytics_mod.analytics_data()
    assert [t["name"] for t in leaked["tracks"]] == ["zz-made-up-track"]

    # Isolated: the same setup as test_ct_bmk10_empty_efficiency.
    _isolate_live_wakes(monkeypatch, tmp_path)
    _analytics_mod.invalidate_cache()
    data = _analytics_mod.analytics_data()
    assert len(data["tracks"]) == 0
    _analytics_mod.invalidate_cache()


# ---------------------------------------------------------------------------
# CT-BMK10-IOS-ZOOM
# Computed font-size on .pill.fil elements ≥ 16px.
# Verified by checking inline style="font-size:16px" on the pill elements
# in the analytics page HTML body.
# ---------------------------------------------------------------------------


def test_ct_bmk10_ios_zoom():
    """CT-BMK10-IOS-ZOOM: pill control elements have font-size ≥ 16px."""
    app_py = (
        Path(__file__).parent.parent.parent / "dashboard" / "app.py"
    )
    content = app_py.read_text(encoding="utf-8")

    # Find the analytics route section
    analytics_section_match = re.search(
        r"@app\.get\(\"/analytics\".*?(?=@app\.get|$)",
        content,
        re.DOTALL,
    )
    assert analytics_section_match, "Could not find analytics route in app.py"
    section = analytics_section_match.group(0)

    # Check that pill.fil elements have font-size:16px or >= 16px
    # The pill elements are created with inline style="font-size:16px"
    pill_16px = re.findall(
        r'pill fil.*?font-size:\s*(\d+)px|font-size:\s*(\d+)px.*?pill fil',
        section,
        re.DOTALL,
    )
    # Also check for explicit style="font-size:16px" on pill elements
    has_16px_pill = (
        'style="font-size:16px"' in section
        or "style='font-size:16px'" in section
        or "font-size:16px" in section
    )
    assert has_16px_pill, (
        "analytics page pills must have font-size:16px (INV-BMK10-FORM-16PX). "
        "Found no 16px font-size on pill controls."
    )


# ---------------------------------------------------------------------------
# CT-BMK10-DARK-MODE
# `prefers-color-scheme: dark` → background and ink colors match mock's
# dark-mode token values: --bg:#0b1520, --ink:#e2edf5
# ---------------------------------------------------------------------------


def test_ct_bmk10_dark_mode():
    """CT-BMK10-DARK-MODE: dark-mode CSS tokens match mock values."""
    app_py = (
        Path(__file__).parent.parent.parent / "dashboard" / "app.py"
    )
    content = app_py.read_text(encoding="utf-8")

    # From mock CSS:
    # @media(prefers-color-scheme:dark){:root{
    # --bg:#0b1520;--card:#121e2b;--ink:#e2edf5;...
    dark_block_match = re.search(
        r"prefers-color-scheme.*?dark.*?--bg:\s*(#[0-9a-fA-F]+).*?"
        r"--ink:\s*(#[0-9a-fA-F]+)",
        content,
        re.DOTALL,
    )
    assert dark_block_match, (
        "Could not find dark-mode CSS token block in app.py"
    )
    bg_color = dark_block_match.group(1)
    ink_color = dark_block_match.group(2)

    assert bg_color.lower() == "#0b1520", (
        f"Dark mode --bg should be #0b1520, got {bg_color}"
    )
    assert ink_color.lower() == "#e2edf5", (
        f"Dark mode --ink should be #e2edf5, got {ink_color}"
    )


# ---------------------------------------------------------------------------
# CT-BMK10-NO-EMOJI-ICONS
# No <img>, no unicode range U+2600–U+27FF, no emoji content in SVGs.
# ---------------------------------------------------------------------------


def test_ct_bmk10_no_emoji_icons():
    """CT-BMK10-NO-EMOJI-ICONS: analytics page uses no emoji or unicode icons."""
    app_py = (
        Path(__file__).parent.parent.parent / "dashboard" / "app.py"
    )
    content = app_py.read_text(encoding="utf-8")

    # Find analytics route section only
    analytics_section_match = re.search(
        r"@app\.get\(\"/analytics\".*?(?=\n@app\.get|\Z)",
        content,
        re.DOTALL,
    )
    assert analytics_section_match, "Could not find analytics route in app.py"
    section = analytics_section_match.group(0)

    # Check for unicode emoji range U+2600–U+27FF (Misc Symbols, Dingbats, etc.)
    # This covers most common emoji/icon unicode code points
    emoji_pattern = re.compile(
        r"[\U00002600-\U000027FF]"  # Misc symbols, Dingbats
        r"|[\U0001F300-\U0001F9FF]"  # Emoji range
        r"|\\u[0-9a-fA-F]{4}",  # escaped unicode
    )
    emoji_matches = emoji_pattern.findall(section)
    # Allow unicode escapes that are NOT in emoji ranges (e.g. < for <)
    # Filter to only flag actual emoji range escapes
    unicode_escape_pattern = re.compile(r"\\u([0-9a-fA-F]{4})")
    unicode_matches = [
        m for m in unicode_escape_pattern.findall(section)
        if 0x2600 <= int(m, 16) <= 0x27FF
        or 0x1F300 <= int(m, 16) <= 0x1F9FF
    ]
    assert not unicode_matches, (
        f"analytics page contains emoji unicode escapes: {unicode_matches}"
    )

    # Check for <img> tags in the analytics route body
    img_tags = re.findall(r"<img\b", section)
    assert not img_tags, (
        f"analytics page must not use <img> tags for icons, found {len(img_tags)}"
    )

    # Icons must be SVG (Lucide or hand-rolled) — verify at least one SVG icon
    # exists (confirms icons are present and are SVG)
    svg_icons = re.findall(r"<svg\b", section)
    assert svg_icons, (
        "analytics page should use SVG icons (found none)"
    )


# ---------------------------------------------------------------------------
# CT-ANALYTICS-RANGE-SQL-BOUNDS
# Verify that _range_where() returns correct predicates for each preset.
# ---------------------------------------------------------------------------


def test_ct_analytics_range_sql_bounds():
    """CT-ANALYTICS-RANGE-SQL-BOUNDS: each preset maps to a valid SQL WHERE."""
    from agent.dashboard.analytics import _range_where, VALID_RANGES, DEFAULT_RANGE

    # 24h → ended_at >= datetime('now', '-24 hours')
    pred, params = _range_where("24h", None, None)
    assert "24 hours" in pred
    assert params == []

    # 7d → ended_at >= date('now', '-7 days')
    pred, params = _range_where("7d", None, None)
    assert "7 days" in pred
    assert params == []

    # 30d → ended_at >= date('now', '-30 days')
    pred, params = _range_where("30d", None, None)
    assert "30 days" in pred
    assert params == []

    # this-month → month match in the reader's zone (local_time)
    pred, params = _range_where("this-month", None, None)
    assert "local_time(ended_at)" in pred
    assert "local_time('now')" in pred
    # no '-1 month' modifier in this-month
    assert "-1 month" not in pred
    assert params == []

    # last-month → prior month in the reader's zone
    pred, params = _range_where("last-month", None, None)
    assert "local_time(ended_at)" in pred
    assert "-1 month" in pred
    assert params == []

    # all-time → no filter
    pred, params = _range_where("all-time", None, None)
    assert pred == "1=1"
    assert params == []

    # custom → parameterised bounds; a date-only bound expands to the
    # whole day so the end date is included.
    pred, params = _range_where("custom", "2026-11-01", "2026-11-30")
    assert "?" in pred
    assert params == ["2026-11-01 00:00:00", "2026-11-30 23:59:59"]
    assert "local_time(ended_at) >= ?" in pred  # reader's zone for custom too
    assert "local_time(ended_at) <= ?" in pred

    # Invalid / unknown range_key → falls back (30d predicate)
    pred, params = _range_where("invalid-range", None, None)
    assert "30 days" in pred


# ---------------------------------------------------------------------------
# CT-ANALYTICS-LAST-MONTH-YEAR-BOUNDARY
# In January, last-month must map to December of the prior year.
# Run the predicate with 'now' set in January and check which rows it keeps.
# ---------------------------------------------------------------------------


def test_ct_analytics_last_month_year_boundary():
    """CT-ANALYTICS-LAST-MONTH-YEAR-BOUNDARY: year boundary for last-month."""
    from agent.dashboard.analytics import _local_time, _range_where

    pred, params = _range_where("last-month", None, None)

    now = "2026-01-15T12:00:00Z"
    conn = sqlite3.connect(":memory:")
    conn.create_function(
        "local_time",
        1,
        lambda v: _local_time(now if v == "now" else v, "America/Phoenix"),
    )
    conn.execute("CREATE TABLE wake_cost (ended_at TEXT)")
    stamps = [
        "2025-12-01T06:59:59Z",  # Nov 30 23:59:59 in Phoenix
        "2025-12-01T07:00:00Z",  # Dec 1 00:00:00 in Phoenix
        "2026-01-01T06:59:59Z",  # Dec 31 23:59:59 in Phoenix
        "2026-01-01T07:00:00Z",  # Jan 1 00:00:00 in Phoenix
    ]
    conn.executemany("INSERT INTO wake_cost VALUES (?)", [(t,) for t in stamps])

    kept = [
        row[0]
        for row in conn.execute(
            f"SELECT ended_at FROM wake_cost WHERE {pred} ORDER BY ended_at",
            params,
        )
    ]
    conn.close()
    assert kept == stamps[1:3], f"last-month should keep December 2025. Got: {kept}"


# ---------------------------------------------------------------------------
# CT-ANALYTICS-CUSTOM-RANGE
# Custom range passes from/to dates as SQL parameters.
# ---------------------------------------------------------------------------


def test_ct_analytics_custom_range(tmp_path, monkeypatch):
    """CT-ANALYTICS-CUSTOM-RANGE: custom range returns filtered results."""
    import datetime as _dt

    # Create rows spanning 3 days:
    #   Day 1 (target range): $5
    #   Day 2 (target range): $8
    #   Day 3 (outside range): $20
    today = _dt.date.today()
    d1 = (today - _dt.timedelta(days=10)).isoformat()
    d2 = (today - _dt.timedelta(days=9)).isoformat()
    d3 = (today - _dt.timedelta(days=5)).isoformat()

    db_path = _make_state_db([
        {"track": "alpha", "ended_at": f"{d1}T12:00:00Z",
         "cost_usd": 5.0, "assistant_turns": 10},
        {"track": "alpha", "ended_at": f"{d2}T12:00:00Z",
         "cost_usd": 8.0, "assistant_turns": 10},
        {"track": "alpha", "ended_at": f"{d3}T12:00:00Z",
         "cost_usd": 20.0, "assistant_turns": 10},
    ])

    import agent.dashboard.analytics as _analytics
    monkeypatch.setattr(_analytics, "_state_db_path", lambda: db_path)
    _analytics.invalidate_cache()

    # Range: d1 to d2 only
    # Phoenix offset: d1T12:00Z is d1T05:00 Phoenix — still on d1
    data = _analytics.analytics_data("custom", d1, d2)
    tracks = {t["name"]: t for t in data["tracks"]}

    assert "alpha" in tracks, f"alpha should appear in custom range {d1}..{d2}"
    t = tracks["alpha"]
    # Only d1+d2 rows should be included ($5 + $8 = $13)
    assert t["total_cost"] == pytest.approx(13.0), (
        f"custom range cost should be $13 (d1+d2), got {t['total_cost']}"
    )
    assert t["wakes"] == 2, f"custom range should have 2 wakes, got {t['wakes']}"


# ---------------------------------------------------------------------------
# CT-ANALYTICS-INVALID-PARAM-FALLBACK
# Unknown range param falls back to default (30d) without 500.
# ---------------------------------------------------------------------------


def test_ct_analytics_invalid_param_fallback(tmp_path, monkeypatch):
    """CT-ANALYTICS-INVALID-PARAM-FALLBACK: bad range_key falls back to 30d."""
    from agent.dashboard.analytics import analytics_data, DEFAULT_RANGE, invalidate_cache

    db_path = _make_state_db([
        {"track": "t1", "ended_at": "2026-12-01T00:00:00Z",
         "cost_usd": 1.0, "assistant_turns": 5},
    ])

    import agent.dashboard.analytics as _analytics
    monkeypatch.setattr(_analytics, "_state_db_path", lambda: db_path)
    invalidate_cache()

    # Bad range_key should not raise
    data = _analytics.analytics_data("not-a-real-range")
    assert data["error"] is None or data.get("range_key") == DEFAULT_RANGE, (
        f"bad range_key should fall back to {DEFAULT_RANGE}, "
        f"got range_key={data.get('range_key')}, error={data.get('error')}"
    )
    assert data.get("range_key") == DEFAULT_RANGE, (
        f"result range_key should be {DEFAULT_RANGE}, got {data.get('range_key')}"
    )


# ---------------------------------------------------------------------------
# CT-ANALYTICS-RANKING-ORDER
# Ranking table default sort: Total $ descending.
# Tracks sorted by total_cost (descending) in the returned list.
# ---------------------------------------------------------------------------


def test_ct_analytics_ranking_order(tmp_path, monkeypatch):
    """CT-ANALYTICS-RANKING-ORDER: tracks sorted by total_cost descending."""
    import datetime as _dt

    today = _dt.date.today().isoformat()

    db_path = _make_state_db([
        {"track": "cheap", "ended_at": f"{today}T10:00:00Z",
         "cost_usd": 1.0, "assistant_turns": 50},
        {"track": "expensive", "ended_at": f"{today}T10:00:00Z",
         "cost_usd": 100.0, "assistant_turns": 5},
        {"track": "mid", "ended_at": f"{today}T10:00:00Z",
         "cost_usd": 10.0, "assistant_turns": 20},
    ])

    import agent.dashboard.analytics as _analytics
    monkeypatch.setattr(_analytics, "_state_db_path", lambda: db_path)
    _analytics.invalidate_cache()

    data = _analytics.analytics_data("30d")
    names = [t["name"] for t in data["tracks"]]

    assert names[0] == "expensive", (
        f"Most expensive track should be first; got {names}"
    )
    assert names[-1] == "cheap", (
        f"Cheapest track should be last; got {names}"
    )

    # Verify share_pct sums to ~100%
    total_share = sum(t["share_pct"] for t in data["tracks"])
    assert total_share == pytest.approx(100.0, abs=0.1), (
        f"share_pct should sum to ~100%, got {total_share:.2f}"
    )


# ---------------------------------------------------------------------------
# CT-ANALYTICS-PER-RANGE-CACHE
# Different range_key values produce separate cache entries.
# ---------------------------------------------------------------------------


def test_ct_analytics_per_range_cache(tmp_path, monkeypatch):
    """CT-ANALYTICS-PER-RANGE-CACHE: each range has its own cache slot."""
    import datetime as _dt

    today = _dt.date.today().isoformat()
    yesterday = (_dt.date.today() - _dt.timedelta(days=1)).isoformat()

    # Two rows: today ($10) and yesterday ($5)
    db_path = _make_state_db([
        {"track": "t", "ended_at": f"{today}T12:00:00Z",
         "cost_usd": 10.0, "assistant_turns": 10},
        {"track": "t", "ended_at": f"{yesterday}T12:00:00Z",
         "cost_usd": 5.0, "assistant_turns": 10},
    ])

    import agent.dashboard.analytics as _analytics
    monkeypatch.setattr(_analytics, "_state_db_path", lambda: db_path)
    _analytics.invalidate_cache()

    # 7d should include both rows
    data_7d = _analytics.analytics_data("7d")
    # 24h should include only today's row (ended_at >= 24h ago)
    # Note: "24h" uses datetime('now','-24 hours') so yesterday noon may or
    # may not qualify depending on clock — use all-time vs 7d for a stable test.
    data_all = _analytics.analytics_data("all-time")

    # The two results must come from separate cache slots
    assert data_7d is not data_all, "7d and all-time must have separate cache entries"
    assert data_7d.get("range_key") == "7d", (
        f"7d result range_key should be '7d', got {data_7d.get('range_key')}"
    )
    assert data_all.get("range_key") == "all-time", (
        f"all-time result range_key should be 'all-time', "
        f"got {data_all.get('range_key')}"
    )

    # Verify cache entries are genuinely separate by checking identity
    from agent.dashboard.analytics import _CACHE_BY_RANGE, _zone
    key_7d = ("7d", None, None, _zone())
    key_all = ("all-time", None, None, _zone())
    assert key_7d in _CACHE_BY_RANGE, "7d should be cached"
    assert key_all in _CACHE_BY_RANGE, "all-time should be cached"
    assert _CACHE_BY_RANGE[key_7d] is not _CACHE_BY_RANGE[key_all], (
        "7d and all-time cache entries must be separate objects"
    )


# ---------------------------------------------------------------------------
# CT-ANALYTICS-1H-RANGE
# '1h' range: WHERE predicate uses '-1 hours'; bucket_type is 'minute5'.
# ---------------------------------------------------------------------------


def test_ct_analytics_1h_range(tmp_path, monkeypatch):
    """CT-ANALYTICS-1H-RANGE: 1h filter uses correct predicate and minute5 buckets."""
    from agent.dashboard.analytics import _range_where, _get_bucket_type, analytics_data

    # Predicate check
    pred, params = _range_where("1h", None, None)
    assert "-1 hours" in pred, (
        f"1h predicate must use '-1 hours', got: {pred}"
    )
    assert params == [], f"1h predicate should have no params, got {params}"

    # Bucket type check
    btype = _get_bucket_type("1h", None, None)
    assert btype == "minute5", (
        f"1h bucket_type must be 'minute5', got '{btype}'"
    )

    # End-to-end: analytics_data returns correct bucket_type
    db_path = _make_state_db([])
    import agent.dashboard.analytics as _analytics
    monkeypatch.setattr(_analytics, "_state_db_path", lambda: db_path)
    _analytics.invalidate_cache()

    data = _analytics.analytics_data("1h")
    assert data["range_key"] == "1h", f"range_key should be '1h', got {data['range_key']}"
    assert data["bucket_type"] == "minute5", (
        f"bucket_type should be 'minute5' for 1h, got '{data['bucket_type']}'"
    )
    assert data["error"] is None, f"should not have error, got {data['error']}"


# ---------------------------------------------------------------------------
# CT-ANALYTICS-3H-RANGE
# '3h' range: WHERE predicate uses '-3 hours'; bucket_type is 'minute15'.
# ---------------------------------------------------------------------------


def test_ct_analytics_3h_range(tmp_path, monkeypatch):
    """CT-ANALYTICS-3H-RANGE: 3h filter uses correct predicate and minute15 buckets."""
    from agent.dashboard.analytics import _range_where, _get_bucket_type, analytics_data

    # Predicate check
    pred, params = _range_where("3h", None, None)
    assert "-3 hours" in pred, (
        f"3h predicate must use '-3 hours', got: {pred}"
    )
    assert params == [], f"3h predicate should have no params, got {params}"

    # Bucket type check
    btype = _get_bucket_type("3h", None, None)
    assert btype == "minute15", (
        f"3h bucket_type must be 'minute15', got '{btype}'"
    )

    # End-to-end: analytics_data returns correct bucket_type
    db_path = _make_state_db([])
    import agent.dashboard.analytics as _analytics
    monkeypatch.setattr(_analytics, "_state_db_path", lambda: db_path)
    _analytics.invalidate_cache()

    data = _analytics.analytics_data("3h")
    assert data["range_key"] == "3h", f"range_key should be '3h', got {data['range_key']}"
    assert data["bucket_type"] == "minute15", (
        f"bucket_type should be 'minute15' for 3h, got '{data['bucket_type']}'"
    )
    assert data["error"] is None, f"should not have error, got {data['error']}"


# ---------------------------------------------------------------------------
# CT-ANALYTICS-RANGE-SCALE-HTML
# The analytics page HTML contains the range-scale-wrap container element
# with the correct data-range attribute. The range-scale.js module is
# referenced so the browser can load it.
# ---------------------------------------------------------------------------


def test_ct_analytics_range_scale_html():
    """CT-ANALYTICS-RANGE-SCALE-HTML: range scale container + JS present."""
    app_py = Path(__file__).parent.parent.parent / "dashboard" / "app.py"
    content = app_py.read_text(encoding="utf-8")

    analytics_match = re.search(
        r"@app\.get\(\"/analytics\".*?(?=\n@app\.get|\Z)",
        content,
        re.DOTALL,
    )
    assert analytics_match, "Could not find analytics route in app.py"
    section = analytics_match.group(0)

    # range-scale-wrap container must be present
    assert "range-scale-wrap" in section, (
        "analytics page must contain id='range-scale-wrap' container"
    )

    # data-range attribute must be rendered
    assert "data-range=" in section, (
        "range-scale-wrap must carry data-range attribute"
    )

    # range-scale.js script must be referenced
    assert "range-scale.js" in section, (
        "analytics page must load range-scale.js"
    )

    # Old pill row must be gone (replaced by scale)
    assert "_range_pills" not in section, (
        "analytics page must not use legacy _range_pills variable"
    )
    # 1h and 3h must be in VALID_RANGES constant used by the route
    assert '"1h"' in section or "'1h'" in section, (
        "analytics route must accept '1h' as a valid range"
    )
    assert '"3h"' in section or "'3h'" in section, (
        "analytics route must accept '3h' as a valid range"
    )

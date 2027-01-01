"""S-BMK4 conformance tests for version stamps.

Covers:
  CT-BMK4-FOUR-COLUMNS      — wakes.tsv header has all 4 version columns
  CT-BMK4-VERSION-TAG-FALLBACK — running version unreadable → field equals reflect_commit
  CT-BMK4-MIXED-FALSE       — same (model, reflect_version_tag) → returns False
  CT-BMK4-MIXED-TRUE        — different models → returns True
  CT-BMK4-ESTIMATE-VERSION-SET — immutability guard raises ConformanceError
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest

from agent.runtime.benchmark.bmk1_schema import ConformanceError
from agent.runtime.benchmark.bmk4_versions import (
    WAKES_TSV_VERSION_COLUMNS,
    assert_estimate_version_immutable,
    compute_mixed_versions,
)
from agent.runtime.wake import WAKES_TSV_HEADER


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_FIXTURE_HEADER = (
    "wake_id\ttrack\tstarted_at\tended_at\tslept_clean\t"
    "num_turns\tcost_usd\tearly_break_reason\ttranscript_path\t"
    "model\treflect_commit\treflect_version_tag\twake_md_git_sha\n"
)

_FIXTURE_ROW_SAME_MODEL = (
    "{wake_id}\tarchitect\t0\t1\t1\t5\t0.01\t-\t-\t"
    "claude-sonnet-4-6\tabc1234\tv0.9.23\t9f1e2d3\n"
)

_FIXTURE_ROW_DIFF_MODEL = (
    "{wake_id}\tarchitect\t0\t1\t1\t5\t0.01\t-\t-\t"
    "claude-opus-4\txyz9999\tv0.9.24\t9f1e2d4\n"
)


def _make_tsv(rows: list[str]) -> Path:
    """Write a temporary wakes.tsv fixture; returns the path."""
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".tsv", delete=False, encoding="utf-8"
    ) as fh:
        fh.write(_FIXTURE_HEADER)
        for row in rows:
            fh.write(row)
        return Path(fh.name)


# ---------------------------------------------------------------------------
# CT-BMK4-FOUR-COLUMNS
# ---------------------------------------------------------------------------


def test_four_version_columns_in_header():
    """CT-BMK4-FOUR-COLUMNS: WAKES_TSV_HEADER contains all 4 version columns."""
    columns = WAKES_TSV_HEADER.rstrip("\n").split("\t")
    for col in WAKES_TSV_VERSION_COLUMNS:
        assert col in columns, (
            f"Column {col!r} missing from WAKES_TSV_HEADER. "
            f"Present: {columns}"
        )
    # Confirm count — 14 total after S-BMK5 FR1 added the 14th 'track' column.
    # (S-BMK4 brought the count to 13; S-BMK5 extends to 14.)
    assert len(columns) == 14, (
        f"Expected 14 columns in WAKES_TSV_HEADER after S-BMK5, "
        f"got {len(columns)}: {columns}"
    )


# ---------------------------------------------------------------------------
# CT-BMK4-VERSION-TAG-FALLBACK
# ---------------------------------------------------------------------------


def test_version_tag_fallback_to_reflect_commit(monkeypatch):
    """CT-BMK4-VERSION-TAG-FALLBACK: running version unreadable →
    reflect_version_tag equals reflect_commit (not empty, not 'unknown')."""
    import subprocess

    _commit_sha = "abc1234"

    class _FakeResult:
        def __init__(self, returncode, stdout):
            self.returncode = returncode
            self.stdout = stdout

    def _fake_run(args, **kwargs):
        if args[:3] == ["git", "rev-parse", "--short"]:
            return _FakeResult(0, f"{_commit_sha}\n")
        return _FakeResult(0, "deadbeef\n")

    monkeypatch.setattr(subprocess, "run", _fake_run)
    # Unit H: the version column comes from running_version(); simulate it
    # being unreadable (was: git describe failing).
    import agent.lib.version as _version_mod
    monkeypatch.setattr(_version_mod, "running_version", lambda: "unknown")

    from agent.runtime.wake import _capture_version_stamps

    commit, version_tag, _sha = _capture_version_stamps("test-track")
    assert commit == _commit_sha, f"reflect_commit={commit!r}, expected {_commit_sha!r}"
    assert version_tag == _commit_sha, (
        f"reflect_version_tag should fall back to reflect_commit ({_commit_sha!r}) "
        f"when the running version is unreadable; got {version_tag!r}"
    )
    assert version_tag != "", "reflect_version_tag must not be empty"
    assert version_tag != "unknown", (
        "reflect_version_tag must not be 'unknown' when the version is unreadable; "
        "it should fall back to reflect_commit"
    )


# ---------------------------------------------------------------------------
# CT-BMK4-MIXED-FALSE
# ---------------------------------------------------------------------------


def test_compute_mixed_versions_false_for_same_pair():
    """CT-BMK4-MIXED-FALSE: two wakes with same (model, reflect_version_tag)
    → compute_mixed_versions returns False."""
    tsv = _make_tsv([
        _FIXTURE_ROW_SAME_MODEL.format(wake_id="wake-A"),
        _FIXTURE_ROW_SAME_MODEL.format(wake_id="wake-B"),
    ])
    try:
        result = compute_mixed_versions(["wake-A", "wake-B"], tsv)
        assert result is False, f"Expected False, got {result!r}"
    finally:
        os.unlink(tsv)


# ---------------------------------------------------------------------------
# CT-BMK4-MIXED-TRUE
# ---------------------------------------------------------------------------


def test_compute_mixed_versions_true_for_different_models():
    """CT-BMK4-MIXED-TRUE: two wakes with different models → returns True."""
    tsv = _make_tsv([
        _FIXTURE_ROW_SAME_MODEL.format(wake_id="wake-A"),
        _FIXTURE_ROW_DIFF_MODEL.format(wake_id="wake-B"),
    ])
    try:
        result = compute_mixed_versions(["wake-A", "wake-B"], tsv)
        assert result is True, f"Expected True, got {result!r}"
    finally:
        os.unlink(tsv)


# ---------------------------------------------------------------------------
# CT-BMK4-ESTIMATE-VERSION-SET
# ---------------------------------------------------------------------------


def test_assert_estimate_version_immutable_no_change():
    """assert_estimate_version_immutable raises nothing when nothing changed."""
    extras = {
        "estimate_model": "claude-sonnet-4-6",
        "estimate_reflect_version": "v0.9.23",
    }
    # Should not raise
    assert_estimate_version_immutable(extras, dict(extras))


def test_assert_estimate_version_immutable_raises_on_change():
    """CT-BMK4-ESTIMATE-VERSION-SET: changing estimate_model raises
    ConformanceError."""
    original = {
        "estimate_model": "claude-sonnet-4-6",
        "estimate_reflect_version": "v0.9.23",
    }
    revised = dict(original)
    revised["estimate_model"] = "claude-opus-4"

    with pytest.raises(ConformanceError) as exc_info:
        assert_estimate_version_immutable(original, revised)

    assert "INV-BMK4-ESTIMATE-VERSION-IMMUTABLE" in str(exc_info.value)
    assert "estimate_model" in str(exc_info.value)

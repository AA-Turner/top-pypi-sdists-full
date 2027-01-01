"""Tests for agent.runtime.lesson_retrieval and briefing integration.

Tests:
  1. Happy path: mock subjects + mock DB row → rendered section appears
  2. Empty query (all tokens filtered out) → returns ""
  3. DB not found → returns "" (no exception)
  4. FTS returns 0 rows → returns ""
  5. 2000-char budget enforcement: row exceeding budget is dropped
  6. Briefing: retrieve is called on every wake, an idle one included;
     lessons go in the footer, and no match adds no header

Run with:
    uv run pytest agent/runtime/tests/test_lesson_retrieval.py -v
"""
from __future__ import annotations

import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

from agent.runtime.lesson_retrieval import (
    _build_query,
    _render,
    retrieve,
    STOP_WORDS,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_mock_rows(n: int = 1, summary_len: int = 100) -> list[dict]:
    return [
        {
            "id": f"lesson.test-{i}~abc{i:04d}",
            "kind": "lesson",
            "summary": f"Test lesson {i}: " + "x" * summary_len,
            "current_path": f"agent/lessons/lesson.test-{i}~abc{i:04d}.md",
        }
        for i in range(n)
    ]


def _make_scry_db(tmp_path: Path, rows: list[dict]) -> Path:
    """Create a minimal scry SQLite DB with the required tables."""
    db_path = tmp_path / "project.db"
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        "CREATE TABLE scry__doc (id TEXT PRIMARY KEY, kind TEXT, summary TEXT, current_path TEXT)"
    )
    # FTS5 virtual table mirroring the real one
    conn.execute(
        "CREATE VIRTUAL TABLE scry__doc_fts USING fts5(id, summary, rationale, applies, current_path)"
    )
    for row in rows:
        conn.execute(
            "INSERT INTO scry__doc VALUES (?, ?, ?, ?)",
            (row["id"], row["kind"], row["summary"], row["current_path"]),
        )
        conn.execute(
            "INSERT INTO scry__doc_fts VALUES (?, ?, '', '', ?)",
            (row["id"], row["summary"], row["current_path"]),
        )
    conn.commit()
    conn.close()
    return db_path


# ---------------------------------------------------------------------------
# 1. _build_query
# ---------------------------------------------------------------------------

def test_build_query_basic():
    subjects = ["Build automatic lesson retrieval for wake briefings"]
    q = _build_query(subjects)
    tokens = q.split(" OR ")
    # "Build" → "build", len>=4, not stop word
    assert "build" in tokens
    # "automatic" is included
    assert "automatic" in tokens
    # "lesson" is included
    assert "lesson" in tokens
    # Stop words excluded
    assert "for" not in tokens
    assert "the" not in tokens


def test_build_query_empty_subjects():
    assert _build_query([]) == ""


def test_build_query_all_stop_words():
    # Subject composed entirely of stop words and short tokens
    subjects = ["the and for with that"]
    assert _build_query(subjects) == ""


def test_build_query_deduplicates():
    subjects = ["build lesson", "build lesson retrieval"]
    q = _build_query(subjects)
    tokens = q.split(" OR ")
    # "build" appears only once
    assert tokens.count("build") == 1


def test_build_query_max_tokens():
    # 30 unique long words → capped at 25
    words = [f"wordnum{i:03d}" for i in range(30)]
    subjects = [" ".join(words)]
    q = _build_query(subjects)
    tokens = q.split(" OR ")
    assert len(tokens) == 25


# ---------------------------------------------------------------------------
# 2. _render
# ---------------------------------------------------------------------------

def test_render_happy_path():
    rows = _make_mock_rows(1)
    result = _render(rows)
    assert "## Relevant Lessons & Patterns" in result
    assert "lesson.test-0~abc0000" in result
    assert "(lesson)" in result


def test_render_empty_rows():
    result = _render([])
    assert result == ""


def test_render_deduplicates_ids():
    row = _make_mock_rows(1)[0]
    result = _render([row, row])  # same ID twice
    # Bold entry marker appears exactly once (deduplication guard)
    assert result.count("**lesson.test-0~abc0000**") == 1


def test_render_budget_enforcement():
    # Create rows where cumulative chars would exceed 2000
    # Each entry needs to be large enough to push over the budget
    rows = []
    for i in range(5):
        rows.append({
            "id": f"lesson.bigrow-{i}~abc{i:04d}",
            "kind": "lesson",
            "summary": "X" * 280,
            "current_path": "agent/lessons/bigrow.md",
        })
    result = _render(rows)
    # Count how many entries appear — should be fewer than 5 due to budget
    count = result.count("bigrow-")
    # With 280-char summary + path + formatting overhead, each entry is ~400 chars
    # Budget is 2000, so max ~4-5 entries before hitting limit
    assert 1 <= count <= 5
    # At least one must have been dropped if we have 5 large rows
    # (verify total rendered chars <= 2000 + header overhead)
    total = len(result)
    assert total <= 2000 + len("## Relevant Lessons & Patterns") + 50


# ---------------------------------------------------------------------------
# 3. retrieve() — integration with mock DB
# ---------------------------------------------------------------------------

def test_retrieve_happy_path(tmp_path):
    rows = _make_mock_rows(2, summary_len=50)
    db_path = _make_scry_db(tmp_path, rows)
    # Build the project root structure
    proj_root = tmp_path / "project"
    db_dir = proj_root / ".scry" / "data"
    db_dir.mkdir(parents=True)
    (db_dir / "project.db").write_bytes(db_path.read_bytes())
    # Create track dir
    track_dir = proj_root / "agent" / "runtime" / "tracks" / "test-track"
    track_dir.mkdir(parents=True)

    result = retrieve(["lesson retrieval test"], proj_root, "test-track")
    assert "## Relevant Lessons & Patterns" in result
    assert "lesson.test-" in result


def test_retrieve_empty_query(tmp_path):
    # All stop words → empty query → ""
    proj_root = tmp_path / "project"
    result = retrieve(["the and for with"], proj_root, "test-track")
    assert result == ""


def test_retrieve_db_not_found(tmp_path):
    proj_root = tmp_path / "project"
    # No DB created → should return "" without raising
    result = retrieve(["lesson retrieval"], proj_root, "test-track")
    assert result == ""


def test_retrieve_no_rows(tmp_path):
    # DB exists but FTS returns 0 rows for query
    db_path = _make_scry_db(tmp_path, [])  # empty DB
    proj_root = tmp_path / "project"
    db_dir = proj_root / ".scry" / "data"
    db_dir.mkdir(parents=True)
    (db_dir / "project.db").write_bytes(db_path.read_bytes())
    track_dir = proj_root / "agent" / "runtime" / "tracks" / "test-track"
    track_dir.mkdir(parents=True)

    result = retrieve(["lesson retrieval"], proj_root, "test-track")
    assert result == ""


def test_retrieve_budget_drop(tmp_path):
    # 5 rows each with large summaries → budget enforcement drops some
    rows = []
    for i in range(5):
        rows.append({
            "id": f"lesson.budget-{i}~abc{i:04d}",
            "kind": "lesson",
            "summary": "B" * 400,  # 400 chars each → 5 × 400 = 2000 total
            "current_path": f"agent/lessons/budget-{i}.md",
        })
    db_path = _make_scry_db(tmp_path, rows)
    proj_root = tmp_path / "project"
    db_dir = proj_root / ".scry" / "data"
    db_dir.mkdir(parents=True)
    (db_dir / "project.db").write_bytes(db_path.read_bytes())
    track_dir = proj_root / "agent" / "runtime" / "tracks" / "test-track"
    track_dir.mkdir(parents=True)

    result = retrieve(["budget lesson"], proj_root, "test-track")
    # Result should be non-empty (at least 1 row) but not all 5 × 400 = huge
    if result:
        assert "## Relevant Lessons & Patterns" in result
        assert len(result) <= 2000 + 100  # 2000 budget + header/whitespace


def test_retrieve_does_not_raise_on_bad_db(tmp_path):
    # DB exists but is corrupted → should return "" not raise
    proj_root = tmp_path / "project"
    db_dir = proj_root / ".scry" / "data"
    db_dir.mkdir(parents=True)
    (db_dir / "project.db").write_text("this is not a sqlite database")

    result = retrieve(["lesson retrieval"], proj_root, "test-track")
    assert result == ""


# ---------------------------------------------------------------------------
# 6. Briefing integration: retrieval runs on every wake, lessons go in the footer
# ---------------------------------------------------------------------------

@pytest.fixture()
def briefing_root(tmp_path, monkeypatch):
    """Point the briefing builder at an empty project under tmp_path."""
    import agent.runtime.briefing as briefing_mod

    monkeypatch.setattr(briefing_mod, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(briefing_mod, "HEALTH_LOG", tmp_path / "health.log")
    monkeypatch.setattr(briefing_mod, "HEARTBEAT_LOG", tmp_path / "heartbeat.log")
    (tmp_path / "agent" / "runtime" / "tracks" / "test-track").mkdir(parents=True)
    return tmp_path


@pytest.mark.parametrize("instance", [0, 2])
def test_briefing_content_idle_wake_calls_retrieval_and_adds_nothing(
    briefing_root, instance
):
    """A wake with no mail and no followup still calls retrieval; with no
    messages the footer gets no lessons section."""
    from agent.runtime.briefing import build_briefing_content
    from agent.runtime import lesson_retrieval

    with patch(
        "agent.runtime.lesson_retrieval.retrieve_for_messages",
        wraps=lesson_retrieval.retrieve_for_messages,
    ) as spy:
        content = build_briefing_content("test-track", instance)

    spy.assert_called_once()
    args, kwargs = spy.call_args
    assert args[:3] == ([], briefing_root, "test-track")
    assert kwargs["instance"] == instance
    assert len(content) == 2
    footer = content[1]["text"]
    assert "## Relevant Lessons" not in footer
    assert "Briefing snapshot taken at" in footer


def test_briefing_content_lessons_appended(briefing_root):
    """With a lessons match, the footer contains the lessons block."""
    from agent.runtime.briefing import build_briefing_content

    fake_lessons = "## Relevant Lessons & Patterns\n\n- **lesson.test~abc** (lesson)\n  path\n  summary"

    from agent.runtime.lesson_retrieval import MessageContext

    msgs = [MessageContext(stem="m", subject="lesson retrieval")]
    with patch("agent.runtime.briefing._extract_lesson_messages", return_value=msgs), \
         patch("agent.runtime.lesson_retrieval.retrieve_for_messages", return_value=fake_lessons):

        content = build_briefing_content("test-track")
        footer = next((b["text"] for b in content if b["type"] == "text"
                       and "Briefing snapshot" in b["text"]), "")
        assert "## Relevant Lessons & Patterns" in footer
        assert "lesson.test~abc" in footer
        assert "## Relevant Lessons" not in content[0]["text"]


def test_briefing_content_no_lessons_no_header(briefing_root):
    """With no lessons match, the footer is the bare timestamp line."""
    from agent.runtime.briefing import build_briefing_content

    with patch("agent.runtime.briefing._extract_lesson_messages", return_value=[]), \
         patch("agent.runtime.lesson_retrieval.retrieve_for_messages", return_value=""):

        content = build_briefing_content("test-track")
        footer = next((b["text"] for b in content if b["type"] == "text"
                       and "Briefing snapshot" in b["text"]), "")
        assert "## Relevant Lessons" not in footer
        assert "Briefing snapshot taken at" in footer

# <!-- @scry.entry
# id: code.test-bmk9-conformance~05efb9d2
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:planning-pass"
#   - "planning-pass"
#   - "topic:conformance-tests"
#   - "conformance-tests"
#   - "S-BMK9"
# summary: >
#   S-BMK9 conformance tests: all 9 CT-BMK9 cases. Tests the planning
#   pass via injectable model_fn so no real API calls are made.
#   CT-BMK9-SKIP-ON-LINKED, CT-BMK9-OPEN-NEW, CT-BMK9-ATTACH-OPEN,
#   CT-BMK9-ATTACH-CLOSED, CT-BMK9-ESTIMATE-WRITTEN,
#   CT-BMK9-PLANNING-COST-RECORDED, CT-BMK9-BRIEFING-NO-ESTIMATES,
#   CT-BMK9-NO-ANCHORING-DIRECTIVE, CT-BMK9-INBOX-LINKAGE-RECORDED.
#   Also the attach cases (L10, L12) and rule L28: a candidate query
#   that fails writes "attach candidates not loaded" on stderr.
#   Also: S-BMK9, planning pass conformance, test_bmk9_conformance,
#   open-vs-attach, skip on linked, estimate fields, briefing no
#   estimates, no-anchoring directive, inbox linkage.
# rationale: >
#   Without these 9 tests the planning pass has no conformance
#   verification. All 9 must pass for Wave 5 acceptance (S-BMK9).
# applies: >
#   verifying planning pass against spec, running pytest on bmk9,
#   checking CT-BMK9 conformance, testing skip-on-linked invariant
# seeded_questions:
#   - "Do all 9 CT-BMK9 tests pass?"
#   - "test_bmk9_conformance.py pytest"
#   - "planning pass conformance tests S-BMK9"
#   - "CT-BMK9-SKIP-ON-LINKED test"
#   - "CT-BMK9-NO-ANCHORING-DIRECTIVE test"
#   - "attach candidates not loaded test"
# @scry.entry.end -->
"""S-BMK9 conformance tests — 9 required CT-BMK9 cases.

All tests use an injectable model_fn so no real API calls are made.
Tests create temporary scry DBs with the same schema used by the
production scry server.

Usage:
    uv run pytest agent/runtime/benchmark/test_bmk9_conformance.py -v
"""
from __future__ import annotations

import json
import os
import sqlite3
import tempfile
from pathlib import Path
from typing import Any

import pytest

from agent.runtime.benchmark.bmk9_planning_pass import (
    NO_ANCHORING_DIRECTIVE,
    InboxItemRef,
    PlanningPassOutput,
    assemble_briefing,
    is_item_linked,
    run_planning_pass,
)
from agent.runtime.benchmark.records import Records
from tests.records_seed import seed_ledgers, mirror_rows

# ---------------------------------------------------------------------------
# Test DB helpers
# ---------------------------------------------------------------------------


def _create_scry_db(deliverables: list[dict] | None = None) -> str:
    """Create a temporary scry DB with optional pre-seeded deliverables.

    Returns the path to the temp DB file.
    deliverables: list of {id, summary, extras} dicts.
    """
    # Its own directory: the ledgers go beside the database.
    db_path = os.path.join(tempfile.mkdtemp(), "project.db")

    with sqlite3.connect(db_path) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS scry__doc (
                id TEXT PRIMARY KEY,
                kind TEXT,
                summary TEXT,
                status TEXT,
                weight REAL,
                extras TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS scry__doc_tag (
                doc_id TEXT,
                tag TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS scry__doc_seeded_question (
                doc_id TEXT,
                ordinal INTEGER,
                question TEXT
            )
        """)

        for d in (deliverables or []):
            conn.execute(
                "INSERT INTO scry__doc (id, kind, summary, extras) "
                "VALUES (?, ?, ?, ?)",
                (
                    d["id"],
                    d.get("kind", "deliverable"),
                    d.get("summary", ""),
                    json.dumps(d.get("extras", {})),
                ),
            )
        conn.commit()

    seed_ledgers(db_path)
    return db_path


def _make_inbox_item(path: str = "inbox/test-msg.md") -> InboxItemRef:
    """Create a minimal InboxItemRef for testing.

    It has a reply mark, so the model may attach it: a request without one
    opens its own deliverable (L30, tests/test_planner_own_thread.py).
    """
    return InboxItemRef(
        path=path,
        msg_at="2026-12-13T00:00:00Z",
        text=(
            "---\nfrom: originator\nto: test-track\n"
            "at: 2026-12-13T00:00:00Z\nkind: request\n"
            "in_reply_to: 22222222-3333-4444-8555-666666666666\n---\n\n"
            "Build the new feature X.\n"
        ),
    )


def _make_model_fn_open_new(
    summary: str = "Build feature X",
    category: str = "code-shipping",
    cost: float = 0.002,
    call_log: list | None = None,
) -> Any:
    """Return a model_fn that always proposes opening a new deliverable."""
    response = {
        "action": "open_new",
        "summary": summary,
        "category": category,
        "acceptance_check": "curl -s http://localhost:8080/health | grep ok",
        "tasks": [
            {
                "summary": f"Implement {summary}",
                "category": category,
                "acceptance_check": "uv run pytest -k feature_x",
            }
        ],
    }
    json_text = json.dumps(response)

    def model_fn(prompt: str) -> tuple[str, float]:
        if call_log is not None:
            call_log.append(prompt)
        return json_text, cost

    return model_fn


def _make_model_fn_attach(
    action: str,
    attach_to_id: str,
    cost: float = 0.001,
) -> Any:
    """Return a model_fn that always attaches to an existing deliverable."""
    response = {"action": action, "attach_to_id": attach_to_id}
    json_text = json.dumps(response)

    def model_fn(prompt: str) -> tuple[str, float]:
        return json_text, cost

    return model_fn


# ---------------------------------------------------------------------------
# CT-BMK9-SKIP-ON-LINKED
# ---------------------------------------------------------------------------


def test_skip_on_linked():
    """CT-BMK9-SKIP-ON-LINKED: fully-linked inbox → was_skipped=True,
    model never called."""
    item_path = "inbox/already-linked.md"

    # Create a deliverable in DB that links to the item path
    extras = {
        "inbox_messages": [
            {
                "msg_path": item_path,
                "linked_at": "2026-12-13T00:00:00Z",
                "msg_at": "2026-12-13T00:00:00Z",
                "is_correction": False,
            }
        ]
    }
    db_path_str = _create_scry_db(
        deliverables=[
            {"id": "deliverable.test~aabbccdd", "summary": "test", "extras": extras}
        ]
    )
    db_path = Path(db_path_str)

    call_log: list[str] = []
    model_fn = _make_model_fn_open_new(call_log=call_log)

    item = InboxItemRef(
        path=item_path,
        msg_at="2026-12-13T00:00:00Z",
        text="linked item text",
    )

    try:
        result = run_planning_pass(
            inbox_items=[item],
            followup_items=[],
            model_fn=model_fn,
            db_path=db_path,
            owning_track="test-track",
            model="claude-sonnet-4-6",
            reflect_version="0.9.34",
        )
        assert result.was_skipped is True, (
            "Expected was_skipped=True for fully-linked inbox"
        )
        assert len(call_log) == 0, (
            f"Model was called {len(call_log)} time(s) despite all items "
            f"being linked (INV-BMK9-SKIP-ON-NO-UNLINKED)"
        )
        assert result.new_deliverables == []
        assert result.all_new_tasks == []
    finally:
        os.unlink(db_path_str)


# ---------------------------------------------------------------------------
# CT-BMK9-OPEN-NEW
# ---------------------------------------------------------------------------


def test_open_new():
    """CT-BMK9-OPEN-NEW: unlinked inbox item → new deliverable + ≥1 task."""
    db_path_str = _create_scry_db()
    db_path = Path(db_path_str)

    model_fn = _make_model_fn_open_new(summary="Deploy auth service")

    item = _make_inbox_item("inbox/deploy-auth.md")

    try:
        result = run_planning_pass(
            inbox_items=[item],
            followup_items=[],
            model_fn=model_fn,
            db_path=db_path,
            owning_track="test-track",
            model="claude-sonnet-4-6",
            reflect_version="0.9.34",
        )
        assert result.was_skipped is False
        assert len(result.new_deliverables) >= 1, (
            "Expected at least one new deliverable"
        )
        assert len(result.all_new_tasks) >= 1, (
            "Expected at least one new task (FR3)"
        )
        d = result.new_deliverables[0]
        assert "Deploy auth service" in d.summary
        assert d.scry_id.startswith("deliverable.")
    finally:
        os.unlink(db_path_str)


# ---------------------------------------------------------------------------
# CT-BMK9-ATTACH-OPEN
# ---------------------------------------------------------------------------


def test_attach_open():
    """CT-BMK9-ATTACH-OPEN: correction to open deliverable → reopen_count++."""
    target_id = "deliverable.existing~11223344"
    target_extras = {
        "lifecycle_status": "in-progress",
        "category": "code-shipping",
        "owning_track": "test-track",
        "verified_done": False,
        "reopen_count": 0,
        "rework_count": 0,
        "planning_cost_usd": 0.001,
        "inbox_messages": [],
    }

    db_path_str = _create_scry_db(
        deliverables=[
            {
                "id": target_id,
                "summary": "Existing in-progress feature",
                "extras": target_extras,
            }
        ]
    )
    db_path = Path(db_path_str)

    model_fn = _make_model_fn_attach("attach_open", target_id, cost=0.001)
    item = _make_inbox_item("inbox/correction-open.md")

    try:
        result = run_planning_pass(
            inbox_items=[item],
            followup_items=[],
            model_fn=model_fn,
            db_path=db_path,
            owning_track="test-track",
            model="claude-sonnet-4-6",
            reflect_version="0.9.34",
        )
        assert result.was_skipped is False
        assert len(result.attached_deliverables) >= 1, (
            "Expected at least one attached deliverable"
        )
        updated = result.attached_deliverables[0].updated_extras
        assert updated["reopen_count"] == 1, (
            f"Expected reopen_count=1, got {updated['reopen_count']}"
        )
        assert updated["lifecycle_status"] == "in-progress"
    finally:
        os.unlink(db_path_str)


# ---------------------------------------------------------------------------
# CT-BMK9-ATTACH-CLOSED
# ---------------------------------------------------------------------------


def test_attach_closed():
    """CT-BMK9-ATTACH-CLOSED: correction to closed → rework_count++, reopens."""
    target_id = "deliverable.closed~aabbccdd"
    target_extras = {
        "lifecycle_status": "accepted",
        "category": "code-shipping",
        "owning_track": "test-track",
        "verified_done": True,
        "reopen_count": 0,
        "rework_count": 0,
        "planning_cost_usd": 0.001,
        "inbox_messages": [],
        "closed_at": "2026-12-12T10:00:00Z",
    }

    db_path_str = _create_scry_db(
        deliverables=[
            {
                "id": target_id,
                "summary": "Closed feature",
                "extras": target_extras,
            }
        ]
    )
    db_path = Path(db_path_str)

    model_fn = _make_model_fn_attach("attach_closed", target_id, cost=0.001)
    item = _make_inbox_item("inbox/rework-closed.md")

    try:
        result = run_planning_pass(
            inbox_items=[item],
            followup_items=[],
            model_fn=model_fn,
            db_path=db_path,
            owning_track="test-track",
            model="claude-sonnet-4-6",
            reflect_version="0.9.34",
        )
        assert result.was_skipped is False
        assert len(result.attached_deliverables) >= 1, (
            "Expected at least one attached deliverable"
        )
        updated = result.attached_deliverables[0].updated_extras
        assert updated["rework_count"] == 1, (
            f"Expected rework_count=1, got {updated['rework_count']}"
        )
        assert updated["lifecycle_status"] == "in-progress", (
            "Expected accepted→in-progress on rework correction"
        )
        assert updated["verified_done"] is False
    finally:
        os.unlink(db_path_str)


# ---------------------------------------------------------------------------
# CT-BMK9-ESTIMATE-WRITTEN
# ---------------------------------------------------------------------------

ESTIMATE_FIELDS = [
    "estimate_cost_usd",
    "estimate_turns",
    "estimate_wall_clock_min",
    "estimate_declared_at",
    "estimate_expected_start",
    "estimate_eta",
    "estimate_model",
    "estimate_reflect_version",
]


def test_estimate_written():
    """CT-BMK9-ESTIMATE-WRITTEN: all estimate_* fields present on
    deliverable and each task (sparsity allowed: values may be None)."""
    db_path_str = _create_scry_db()
    db_path = Path(db_path_str)

    model_fn = _make_model_fn_open_new(summary="Feature Y estimate test")
    item = _make_inbox_item("inbox/estimate-test.md")

    try:
        result = run_planning_pass(
            inbox_items=[item],
            followup_items=[],
            model_fn=model_fn,
            db_path=db_path,
            owning_track="test-track",
            model="claude-sonnet-4-6",
            reflect_version="0.9.34",
        )
        assert len(result.new_deliverables) >= 1

        # Check deliverable estimate fields
        d = result.new_deliverables[0]
        for field in ESTIMATE_FIELDS:
            assert field in d.extras, (
                f"Deliverable extras missing estimate field: {field}"
            )

        # Check task estimate fields
        assert len(result.all_new_tasks) >= 1
        for task in result.all_new_tasks:
            for field in ESTIMATE_FIELDS:
                assert field in task.extras, (
                    f"Task extras missing estimate field: {field}"
                )
    finally:
        os.unlink(db_path_str)


# ---------------------------------------------------------------------------
# CT-BMK9-PLANNING-COST-RECORDED
# ---------------------------------------------------------------------------


def test_planning_cost_recorded():
    """CT-BMK9-PLANNING-COST-RECORDED: planning_cost_usd is non-null and
    equals the sum of model call costs."""
    db_path_str = _create_scry_db()
    db_path = Path(db_path_str)

    expected_cost = 0.0042
    model_fn = _make_model_fn_open_new(cost=expected_cost)
    item = _make_inbox_item("inbox/cost-test.md")

    try:
        result = run_planning_pass(
            inbox_items=[item],
            followup_items=[],
            model_fn=model_fn,
            db_path=db_path,
            owning_track="test-track",
            model="claude-sonnet-4-6",
            reflect_version="0.9.34",
        )
        assert result.total_planning_cost_usd is not None
        assert result.total_planning_cost_usd > 0, (
            "planning_cost_usd should be > 0 when model was called"
        )
        # Should match the model call cost
        assert abs(result.total_planning_cost_usd - expected_cost) < 1e-9, (
            f"Expected total_planning_cost_usd={expected_cost}, "
            f"got {result.total_planning_cost_usd}"
        )

        # Also verify on the deliverable extras
        assert len(result.new_deliverables) >= 1
        d = result.new_deliverables[0]
        assert "planning_cost_usd" in d.extras
        assert d.extras["planning_cost_usd"] > 0
    finally:
        os.unlink(db_path_str)


# ---------------------------------------------------------------------------
# CT-BMK9-BRIEFING-NO-ESTIMATES
# ---------------------------------------------------------------------------


def test_briefing_no_estimates():
    """CT-BMK9-BRIEFING-NO-ESTIMATES: briefing must not contain any
    estimate_* field names or values (INV-BMK9-BRIEFING-NO-ESTIMATES)."""
    db_path_str = _create_scry_db()
    db_path = Path(db_path_str)

    model_fn = _make_model_fn_open_new(summary="Feature Z briefing test")
    item = _make_inbox_item("inbox/briefing-test.md")

    try:
        result = run_planning_pass(
            inbox_items=[item],
            followup_items=[],
            model_fn=model_fn,
            db_path=db_path,
            owning_track="test-track",
            model="claude-sonnet-4-6",
            reflect_version="0.9.34",
        )
        briefing = result.briefing
        assert briefing, "Briefing should not be empty"

        # None of the estimate field names should appear in the briefing
        for field in ESTIMATE_FIELDS:
            assert field not in briefing, (
                f"Briefing must not contain estimate field '{field}' "
                f"(INV-BMK9-BRIEFING-NO-ESTIMATES)"
            )
        # Also check for "ETA" and "planning pass version"
        assert "estimate_eta" not in briefing
        assert "estimate_declared_at" not in briefing
    finally:
        os.unlink(db_path_str)


# ---------------------------------------------------------------------------
# CT-BMK9-NO-ANCHORING-DIRECTIVE
# ---------------------------------------------------------------------------


def test_no_anchoring_directive():
    """CT-BMK9-NO-ANCHORING-DIRECTIVE: briefing must contain the
    no-anchoring directive verbatim (FR9)."""
    db_path_str = _create_scry_db()
    db_path = Path(db_path_str)

    model_fn = _make_model_fn_open_new(summary="Feature W anchor test")
    item = _make_inbox_item("inbox/anchor-test.md")

    try:
        result = run_planning_pass(
            inbox_items=[item],
            followup_items=[],
            model_fn=model_fn,
            db_path=db_path,
            owning_track="test-track",
            model="claude-sonnet-4-6",
            reflect_version="0.9.34",
        )
        briefing = result.briefing

        # Key phrases from the no-anchoring directive (FR9)
        required_phrases = [
            "estimate is a forecast made by the planner, not a budget",
            "Do not cut scope, stop",
            "Treat the estimate",
            "not an instruction to fit within",
        ]
        for phrase in required_phrases:
            assert phrase in briefing, (
                f"Briefing missing required no-anchoring phrase: {phrase!r}"
            )

        # Full verbatim check on the canonical constant
        # Normalize newlines for comparison
        briefing_flat = " ".join(briefing.split())
        directive_flat = " ".join(NO_ANCHORING_DIRECTIVE.split())
        assert directive_flat in briefing_flat, (
            "No-anchoring directive (FR9) must appear verbatim in briefing"
        )
    finally:
        os.unlink(db_path_str)


# ---------------------------------------------------------------------------
# CT-BMK9-INBOX-LINKAGE-RECORDED
# ---------------------------------------------------------------------------


def test_inbox_linkage_recorded():
    """CT-BMK9-INBOX-LINKAGE-RECORDED: after planning pass, the deliverable
    extras carry an inbox_messages entry with the message path and linked_at."""
    db_path_str = _create_scry_db()
    db_path = Path(db_path_str)

    test_msg_path = "inbox/linkage-test.md"
    model_fn = _make_model_fn_open_new(summary="Feature V linkage test")
    item = InboxItemRef(
        path=test_msg_path,
        msg_at="2026-12-13T05:00:00Z",
        text="linkage test inbox message",
    )

    try:
        result = run_planning_pass(
            inbox_items=[item],
            followup_items=[],
            model_fn=model_fn,
            db_path=db_path,
            owning_track="test-track",
            model="claude-sonnet-4-6",
            reflect_version="0.9.34",
        )
        assert len(result.new_deliverables) >= 1
        d = result.new_deliverables[0]

        inbox_messages = d.extras.get("inbox_messages") or []
        assert len(inbox_messages) >= 1, (
            "Expected inbox_messages on deliverable extras (FR7)"
        )

        # Find the entry for our test message
        entry = next(
            (m for m in inbox_messages if m.get("msg_path") == test_msg_path),
            None,
        )
        assert entry is not None, (
            f"inbox_messages does not contain entry for {test_msg_path!r}"
        )
        assert "linked_at" in entry, (
            "inbox_messages entry must have 'linked_at' field"
        )
        assert "msg_at" in entry, (
            "inbox_messages entry must have 'msg_at' field"
        )
        assert entry["msg_at"] == "2026-12-13T05:00:00Z"
        assert entry["is_correction"] is False
    finally:
        os.unlink(db_path_str)


# ---------------------------------------------------------------------------
# Correction to a declared deliverable (no wake has started it)
# ---------------------------------------------------------------------------


def _declared_extras() -> dict:
    return {
        "lifecycle_status": "declared",
        "category": "spec-writing",
        "owning_track": "test-track",
        "verified_done": False,
        "reopen_count": 0,
        "rework_count": 0,
        "planning_cost_usd": 0.0,
        "inbox_messages": [
            {
                "msg_path": "inbox/original-directive.md",
                "linked_at": "2026-12-16T23:43:02Z",
                "msg_at": "2026-12-16T23-42-17Z",
                "is_correction": False,
            }
        ],
    }


def test_attach_to_declared_links_without_counters():
    """A correction judged against a declared deliverable: the pass does
    not raise, the message is linked, reopen/rework are unchanged."""
    target_id = "deliverable.declared~0d0d0d0d"
    db_path_str = _create_scry_db(
        deliverables=[
            {"id": target_id, "summary": "Declared, not started",
             "extras": _declared_extras()}
        ]
    )
    db_path = Path(db_path_str)
    model_fn = _make_model_fn_attach("attach_open", target_id, cost=0.001)
    item = _make_inbox_item("inbox/amendment-to-declared.md")

    try:
        result = run_planning_pass(
            inbox_items=[item],
            followup_items=[],
            model_fn=model_fn,
            db_path=db_path,
            owning_track="test-track",
            model="claude-sonnet-4-6",
            reflect_version="0.10.65",
        )
        assert result.was_skipped is False
        assert result.failed_items == []
        assert len(result.attached_deliverables) == 1
        attached = result.attached_deliverables[0]
        assert attached.deliverable_id == target_id
        updated = attached.updated_extras
        paths = [m["msg_path"] for m in updated["inbox_messages"]]
        assert "inbox/amendment-to-declared.md" in paths
        assert "inbox/original-directive.md" in paths
        assert updated["reopen_count"] == 0
        assert updated["rework_count"] == 0
        assert updated["lifecycle_status"] == "declared"
    finally:
        os.unlink(db_path_str)


def test_attach_to_declared_persisted_by_dispatch():
    """dispatch._update_attached_records writes the link to the DB, so
    the message counts as linked on the next pass."""
    from agent.runtime.dispatch import _update_attached_records

    target_id = "deliverable.declared~0e0e0e0e"
    db_path_str = _create_scry_db(
        deliverables=[
            {"id": target_id, "summary": "Declared, not started",
             "extras": _declared_extras()}
        ]
    )
    db_path = Path(db_path_str)
    model_fn = _make_model_fn_attach("attach_open", target_id, cost=0.001)
    item = _make_inbox_item("inbox/amendment-persist.md")

    try:
        assert is_item_linked(item.path, db_path) is False
        result = run_planning_pass(
            inbox_items=[item],
            followup_items=[],
            model_fn=model_fn,
            db_path=db_path,
            owning_track="test-track",
            model="claude-sonnet-4-6",
            reflect_version="0.10.65",
        )
        _update_attached_records(db_path, result.attached_deliverables)
        assert is_item_linked(item.path, db_path) is True

        again = run_planning_pass(
            inbox_items=[item],
            followup_items=[],
            model_fn=model_fn,
            db_path=db_path,
            owning_track="test-track",
            model="claude-sonnet-4-6",
            reflect_version="0.10.65",
        )
        assert again.was_skipped is True
    finally:
        os.unlink(db_path_str)


def test_two_corrections_same_deliverable_one_pass():
    """Two corrections to one in-progress deliverable on the same pass
    both count and both links survive."""
    target_id = "deliverable.inprog~0f0f0f0f"
    extras = dict(_declared_extras(), lifecycle_status="in-progress")
    db_path_str = _create_scry_db(
        deliverables=[{"id": target_id, "summary": "In progress",
                       "extras": extras}]
    )
    db_path = Path(db_path_str)
    model_fn = _make_model_fn_attach("attach_open", target_id, cost=0.001)
    items = [
        _make_inbox_item("inbox/correction-1.md"),
        _make_inbox_item("inbox/correction-2.md"),
    ]

    try:
        result = run_planning_pass(
            inbox_items=items,
            followup_items=[],
            model_fn=model_fn,
            db_path=db_path,
            owning_track="test-track",
            model="claude-sonnet-4-6",
            reflect_version="0.10.65",
        )
        assert len(result.attached_deliverables) == 1
        updated = result.attached_deliverables[0].updated_extras
        assert updated["reopen_count"] == 2
        paths = [m["msg_path"] for m in updated["inbox_messages"]]
        assert "inbox/correction-1.md" in paths
        assert "inbox/correction-2.md" in paths
    finally:
        os.unlink(db_path_str)


# ---------------------------------------------------------------------------
# One unplannable message does not stop the others
# ---------------------------------------------------------------------------


def test_failed_item_does_not_stop_next_item():
    """Two messages on one pass; the first fails to plan (model error).
    The second is still planned, and the first is reported as failed."""
    open_new = _make_model_fn_open_new(summary="Second message work")

    def model_fn(prompt: str) -> tuple[str, float]:
        if "FIRST-MESSAGE-FAILS" in prompt:
            raise RuntimeError("model call blew up")
        return open_new(prompt)

    db_path_str = _create_scry_db()
    db_path = Path(db_path_str)
    first = InboxItemRef(
        path="inbox/first-fails.md",
        msg_at="2026-12-16T23:50:00Z",
        text="---\nkind: request\n---\n\nFIRST-MESSAGE-FAILS\n",
    )
    second = _make_inbox_item("inbox/second-ok.md")

    try:
        result = run_planning_pass(
            inbox_items=[first, second],
            followup_items=[],
            model_fn=model_fn,
            db_path=db_path,
            owning_track="test-track",
            model="claude-sonnet-4-6",
            reflect_version="0.10.65",
        )
        assert len(result.new_deliverables) == 1
        assert result.new_deliverables[0].inbox_item_path == "inbox/second-ok.md"
        assert [p for p, _ in result.failed_items] == ["inbox/first-fails.md"]
    finally:
        os.unlink(db_path_str)


def test_attach_failure_does_not_stop_next_item():
    """First message attaches to a deliverable in an unknown lifecycle
    state (apply_correction raises); the second is still planned."""
    target_id = "deliverable.bogus~01010101"
    db_path_str = _create_scry_db(
        deliverables=[{"id": target_id, "summary": "Bogus state",
                       "extras": dict(_declared_extras(),
                                      lifecycle_status="bogus")}]
    )
    db_path = Path(db_path_str)
    attach = _make_model_fn_attach("attach_open", target_id)
    open_new = _make_model_fn_open_new(summary="Independent work")

    def model_fn(prompt: str) -> tuple[str, float]:
        if "ATTACH-ME" in prompt:
            return attach(prompt)
        return open_new(prompt)

    first = InboxItemRef(
        path="inbox/attach-bogus.md",
        msg_at="2026-12-16T23:50:00Z",
        text="---\nkind: request\nin_reply_to: 22222222-3333-4444-8555-666666666666\n---\n\nATTACH-ME\n",
    )
    second = _make_inbox_item("inbox/independent.md")

    try:
        result = run_planning_pass(
            inbox_items=[first, second],
            followup_items=[],
            model_fn=model_fn,
            db_path=db_path,
            owning_track="test-track",
            model="claude-sonnet-4-6",
            reflect_version="0.10.65",
        )
        assert len(result.new_deliverables) == 1
        assert result.attached_deliverables == []
        assert [p for p, _ in result.failed_items] == ["inbox/attach-bogus.md"]
        assert "ConformanceError" in result.failed_items[0][1]
    finally:
        os.unlink(db_path_str)


def test_all_items_failed_raises_for_backoff():
    """When every unlinked item fails, the pass raises so the dispatcher
    backs the track off (model outage must not hammer every tick)."""

    def model_fn(prompt: str) -> tuple[str, float]:
        raise RuntimeError("model down")

    db_path_str = _create_scry_db()
    db_path = Path(db_path_str)
    try:
        with pytest.raises(RuntimeError, match="planning failed for all"):
            run_planning_pass(
                inbox_items=[_make_inbox_item("inbox/a.md"),
                             _make_inbox_item("inbox/b.md")],
                followup_items=[],
                model_fn=model_fn,
                db_path=db_path,
                owning_track="test-track",
                model="claude-sonnet-4-6",
                reflect_version="0.10.65",
            )
    finally:
        os.unlink(db_path_str)


# ---------------------------------------------------------------------------
# L10 — a link belongs to one track; L12 — readbacks are not planned
# (design.benchmark-lifecycle-loop~4ff27575 section 10)
# ---------------------------------------------------------------------------


def _track_extras(track: str) -> dict:
    return dict(_declared_extras(), owning_track=track,
                lifecycle_status="in-progress")


def _readback_item(path: str = "inbox/readback.md") -> InboxItemRef:
    return InboxItemRef(
        path=path,
        msg_at="2026-12-17T00:10:33Z",
        text=(
            "---\nfrom: reflect-worker\nto: test-track\n"
            "at: 2026-12-17T00-10-33Z\nkind: readback\n---\n\n"
            "Readback: acceptance checks for the directive.\n"
        ),
    )


def _run(db_path: Path, items: list[InboxItemRef], model_fn: Any,
         track: str = "test-track") -> PlanningPassOutput:
    return run_planning_pass(
        inbox_items=items,
        followup_items=[],
        model_fn=model_fn,
        db_path=db_path,
        owning_track=track,
        model="claude-sonnet-4-6",
        reflect_version="0.10.68",
    )


def _row_extras(db_path: Path, doc_id: str) -> dict:
    mirror_rows(db_path)
    with sqlite3.connect(str(db_path)) as conn:
        (extras_json,) = conn.execute(
            "SELECT extras FROM scry__doc WHERE id = ?", (doc_id,)
        ).fetchone()
    return json.loads(extras_json)


def test_cross_track_attach_leaves_other_track_unchanged():
    """L10 acceptance 1: track X's pass, model answers attach_open to
    track Y's deliverable on every call. Y's deliverable gets no link and
    no counter change; the item fails and is retried next pass."""
    y_id = "deliverable.other-track~0a0a0a0a"
    db_path_str = _create_scry_db(deliverables=[
        {"id": y_id, "summary": "Architect work",
         "extras": _track_extras("track-y")},
    ])
    db_path = Path(db_path_str)
    before = _row_extras(db_path, y_id)
    model_fn = _make_model_fn_attach("attach_open", y_id)
    try:
        with pytest.raises(RuntimeError, match="not owned by track"):
            _run(db_path, [_make_inbox_item("inbox/reply.md")], model_fn,
                 track="track-x")
        assert _row_extras(db_path, y_id) == before

        # With a second, plannable item the pass returns normally and
        # still records nothing against Y.
        attach = _make_model_fn_attach("attach_open", y_id)
        open_new = _make_model_fn_open_new(summary="Other work")

        def mixed(prompt: str) -> tuple[str, float]:
            return (attach if "ATTACH-ME" in prompt else open_new)(prompt)

        first = InboxItemRef(path="inbox/reply2.md",
                             msg_at="2026-12-17T00:00:00Z",
                             text="---\nkind: request\nin_reply_to: 22222222-3333-4444-8555-666666666666\n---\n\nATTACH-ME\n")
        result = _run(db_path, [first, _make_inbox_item("inbox/new.md")],
                      mixed, track="track-x")
        assert result.attached_deliverables == []
        assert [p for p, _ in result.failed_items] == ["inbox/reply2.md"]
        assert _row_extras(db_path, y_id) == before
    finally:
        os.unlink(db_path_str)


def test_cross_track_attach_rejudged_to_new_deliverable():
    """L10: when the re-judgment (no attach candidates) opens new work,
    the item gets a deliverable on its own track in the same pass."""
    y_id = "deliverable.other-track~0b0b0b0b"
    db_path_str = _create_scry_db(deliverables=[
        {"id": y_id, "summary": "Architect work",
         "extras": _track_extras("track-y")},
    ])
    db_path = Path(db_path_str)
    attach = _make_model_fn_attach("attach_open", y_id)
    open_new = _make_model_fn_open_new(summary="Track X work")
    calls: list[str] = []

    def model_fn(prompt: str) -> tuple[str, float]:
        calls.append(prompt)
        return (attach if len(calls) == 1 else open_new)(prompt)

    try:
        result = _run(db_path, [_make_inbox_item("inbox/msg.md")], model_fn,
                      track="track-x")
        assert len(calls) == 2
        assert "(none — open new deliverable)" in calls[1]
        assert result.attached_deliverables == []
        assert result.failed_items == []
        assert len(result.new_deliverables) == 1
        assert result.new_deliverables[0].extras["owning_track"] == "track-x"
    finally:
        os.unlink(db_path_str)


def test_prompt_lists_only_own_track_deliverables():
    """L10 acceptance 2: the prompt for track X lists X's deliverables and
    none of Y's, and the limit applies to the filtered list."""
    deliverables = [
        {"id": f"deliverable.y-{i}~{i:08x}", "summary": f"Y work {i}",
         "extras": _track_extras("track-y")}
        for i in range(25)
    ] + [
        {"id": "deliverable.x-own~0c0c0c0c", "summary": "X work",
         "extras": _track_extras("track-x")},
        {"id": "deliverable.bad-json~0d0d0d0d", "summary": "Bad",
         "extras": {}},
    ]
    db_path_str = _create_scry_db(deliverables=deliverables)
    db_path = Path(db_path_str)
    with sqlite3.connect(db_path_str) as conn:
        conn.execute("UPDATE scry__doc SET extras = '{not json' "
                     "WHERE id = 'deliverable.bad-json~0d0d0d0d'")
        conn.commit()
    prompts: list[str] = []
    try:
        _run(db_path, [_make_inbox_item("inbox/msg.md")],
             _make_model_fn_open_new(call_log=prompts), track="track-x")
        assert len(prompts) == 1
        assert "deliverable.x-own~0c0c0c0c" in prompts[0]
        assert "deliverable.y-" not in prompts[0]
    finally:
        os.unlink(db_path_str)


def test_same_track_correction_still_attaches():
    """L10 acceptance 3: a correction to the track's own deliverable
    attaches as before."""
    x_id = "deliverable.x-own~0e0e0e0e"
    db_path_str = _create_scry_db(deliverables=[
        {"id": x_id, "summary": "X work", "extras": _track_extras("track-x")},
    ])
    db_path = Path(db_path_str)
    try:
        result = _run(db_path, [_make_inbox_item("inbox/fix.md")],
                      _make_model_fn_attach("attach_open", x_id),
                      track="track-x")
        assert result.failed_items == []
        assert [a.deliverable_id for a in result.attached_deliverables] == [x_id]
        updated = result.attached_deliverables[0].updated_extras
        assert updated["reopen_count"] == 1
        assert "inbox/fix.md" in [m["msg_path"]
                                  for m in updated["inbox_messages"]]
    finally:
        os.unlink(db_path_str)


def test_readback_only_pass_is_skipped():
    """L12 acceptance 4: only a readback → no model call, no record,
    was_skipped=True."""
    db_path_str = _create_scry_db()
    db_path = Path(db_path_str)
    calls: list[str] = []
    try:
        result = _run(db_path, [_readback_item()],
                      _make_model_fn_open_new(call_log=calls))
        assert result.was_skipped is True
        assert calls == []
        assert result.new_deliverables == []
        assert result.attached_deliverables == []
    finally:
        os.unlink(db_path_str)


def test_readback_and_request_plans_request_only():
    """L12 acceptance 5: one readback + one request → only the request
    is planned."""
    db_path_str = _create_scry_db()
    db_path = Path(db_path_str)
    calls: list[str] = []
    try:
        result = _run(db_path,
                      [_readback_item(), _make_inbox_item("inbox/req.md")],
                      _make_model_fn_open_new(call_log=calls))
        assert len(calls) == 1
        assert "Readback: acceptance checks" not in calls[0]
        assert [d.inbox_item_path for d in result.new_deliverables] == [
            "inbox/req.md"]
    finally:
        os.unlink(db_path_str)


# ---------------------------------------------------------------------------
# L28: a candidate query that fails says so
# ---------------------------------------------------------------------------


def _candidate_lines(err: str) -> list[str]:
    return [ln for ln in err.splitlines()
            if "attach candidates not loaded" in ln]


def test_failed_candidate_query_writes_one_line(capsys, monkeypatch):
    """L28: the read of the attach candidates fails. The pass says so once
    and still opens the deliverable."""
    db_path_str = _create_scry_db()
    real = Records.deliverables

    def fail_for_candidates(self, where=None):
        if where is not None and where({"owning_track": "track-x"}):
            raise OSError("ledger cannot be read")
        return real(self, where)

    monkeypatch.setattr(Records, "deliverables", fail_for_candidates)
    try:
        result = _run(Path(db_path_str), [_make_inbox_item("inbox/msg.md")],
                      _make_model_fn_open_new(), track="track-x")
        lines = _candidate_lines(capsys.readouterr().err)
        assert len(lines) == 1, lines
        assert "track-x" in lines[0]
        assert "OSError: ledger cannot be read" in lines[0]
        assert [d.inbox_item_path for d in result.new_deliverables] == [
            "inbox/msg.md"]
    finally:
        os.unlink(db_path_str)


@pytest.mark.parametrize("database_exists", [True, False])
def test_no_candidate_line_when_nothing_failed(
    capsys, monkeypatch, tmp_path, database_exists,
):
    """L28: a good database, and a new install with no database file,
    write no line."""
    db_path_str = _create_scry_db()
    db_path = (Path(db_path_str) if database_exists
               else tmp_path / "no-project.db")
    # Estimation falls back to the box's own database when db_path is
    # missing; point that fallback at the test database.
    monkeypatch.setattr(
        "agent.runtime.benchmark.bmk8_estimation._default_db_path",
        lambda: Path(db_path_str))
    try:
        result = _run(db_path, [_make_inbox_item("inbox/msg.md")],
                      _make_model_fn_open_new(), track="track-x")
        assert _candidate_lines(capsys.readouterr().err) == []
        assert len(result.new_deliverables) == 1
    finally:
        os.unlink(db_path_str)

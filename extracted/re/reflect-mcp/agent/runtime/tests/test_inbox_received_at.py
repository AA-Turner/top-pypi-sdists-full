# <!-- @scry.entry
# id: code.test-inbox-received-at~0387c8f8
# kind: code
# status: active
# weight: 0.6
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "msg_at"
# summary: >
#   Tests of the received-time rule for inbox messages and its uses: a
#   .routing-n0 message with no `at:` gets its file-name stamp, not
#   1970; a dashed `at:` becomes ISO with colons; a stated time later
#   than the file's write time gives the write time; the planning pass
#   (_collect_inbox_items) stores that time; the msg_at repair sets rows
#   from the message file or its .consumed/ copy, keeps msg_at at or
#   before linked_at, writes a ledger line and changes nothing on a
#   second run. Also: msg_at tests, received_at tests, 1970 msg_at
#   regression, routing-n0 msg_at, repair-msg-at tests.
# rationale: >
#   Guards the fix of followup 2026-12-19T00-18-19Z (msg_at 1970-01-01
#   and later than pickup on deliverable rows).
# applies: >
#   changing how msg_at is read, changing _collect_inbox_items, changing
#   the msg_at repair
# seeded_questions:
#   - "Which tests cover msg_at?"
#   - "msg_at 1970 regression test"
# @scry.entry.end -->
"""Run: uv run pytest agent/runtime/tests/test_inbox_received_at.py -q"""
from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from agent.runtime import dispatch
from agent.runtime import inbox_received as ir
from agent.runtime.benchmark import msg_at_repair
from agent.runtime.benchmark import record_ledger as rl
from tests.records_seed import mirror_rows, seed_ledgers


def _write(p: Path, text: str, mtime_iso: str) -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    ts = datetime.strptime(mtime_iso, "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=timezone.utc).timestamp()
    os.utime(p, (ts, ts))
    return p


NO_AT = "---\nfrom: originator\nto: worker\nkind: request\n---\nbody\n"


def test_routing_n0_message_without_at_gets_its_name_stamp_not_1970(tmp_path):
    d = tmp_path / "inbox" / ".routing-n0"
    _write(d / "2026-12-18T23-38-00Z-mocks.md", NO_AT, "2026-12-18T23:38:24Z")
    items = dispatch._collect_inbox_items(d)
    assert [i.msg_at for i in items] == ["2026-12-18T23:38:00Z"]


def test_dashed_at_is_stored_iso_with_colons(tmp_path):
    p = _write(tmp_path / "m.md", "---\nat: 2026-12-18T23-10-00Z\n---\nx\n",
               "2026-12-18T23:12:43Z")
    assert ir.received_at(p) == "2026-12-18T23:10:00Z"


def test_stated_time_later_than_the_write_time_gives_the_write_time(tmp_path):
    # The voice-confirmation case: at: 23-28-00Z on a file written 23:12:43.
    p = _write(tmp_path / "2026-12-18T23-28-00Z-bug.md",
               "---\nat: 2026-12-18T23-28-00Z\n---\nx\n", "2026-12-18T23:12:43Z")
    assert ir.received_at(p) == "2026-12-18T23:12:43Z"
    # No at: and a name stamp ahead of the write time: the write time too.
    q = _write(tmp_path / "2026-12-18T23-58-00Z-x.md", NO_AT, "2026-12-18T23:38:24Z")
    assert ir.received_at(q) == "2026-12-18T23:38:24Z"


def test_no_stated_time_gives_the_write_time(tmp_path):
    p = _write(tmp_path / "plain-name.md", NO_AT, "2026-12-18T10:00:05Z")
    assert ir.received_at(p) == "2026-12-18T10:00:05Z"


def test_quoted_and_iso_at_are_kept(tmp_path):
    p = _write(tmp_path / "m.md", "---\nat: '2026-12-18T09:00:00Z'\n---\nx\n",
               "2026-12-18T09:00:30Z")
    assert ir.received_at(p) == "2026-12-18T09:00:00Z"


# ---- repair -----------------------------------------------------------------

SCHEMA = (
    "CREATE TABLE scry__doc (id TEXT PRIMARY KEY, kind TEXT NOT NULL DEFAULT 'internal', "
    "summary TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'active', "
    "extras TEXT, updated_at TEXT)"
)


def _db(tmp_path: Path, rows: dict[str, dict]) -> Path:
    db = tmp_path / "project.db"
    with sqlite3.connect(db) as c:
        c.execute(SCHEMA)
        for did, ex in rows.items():
            c.execute("INSERT INTO scry__doc (id, kind, extras) VALUES (?, 'deliverable', ?)",
                      (did, json.dumps(ex)))
    seed_ledgers(db)
    return db


def _row(db: Path, did: str) -> dict:
    mirror_rows(db)
    with sqlite3.connect(db) as c:
        return json.loads(c.execute("SELECT extras FROM scry__doc WHERE id=?",
                                    (did,)).fetchone()[0])


def test_repair_sets_msg_at_from_the_consumed_copy_and_caps_at_linked_at(tmp_path):
    tracks = tmp_path / "tracks"
    (tracks / "worker").mkdir(parents=True)
    inbox = tracks / "worker" / "inbox" / ".routing-n0"
    name = "2026-12-18T23-58-00Z-mocks.md"
    _write(inbox / ".consumed" / name, NO_AT, "2026-12-18T23:38:24Z")
    rows = {
        "deliverable.a~1": {"owning_track": "worker", "inbox_messages": [{
            "msg_path": str(inbox / name), "linked_at": "2026-12-19T00:06:13Z",
            "msg_at": "1970-01-01T00:00:00Z", "is_correction": False}]},
        # File gone, dashed time after the link: capped at linked_at.
        "deliverable.b~2": {"owning_track": "worker", "inbox_messages": [{
            "msg_path": str(tmp_path / "gone" / "2026-12-18T23-28-00Z-x.md"),
            "linked_at": "2026-12-18T23:13:12Z", "msg_at": "2026-12-18T23-28-00Z"}]},
        # File gone, 1970: the name stamp.
        "deliverable.c~3": {"owning_track": "worker", "inbox_messages": [{
            "msg_path": str(tmp_path / "gone" / "2026-12-18T20-00-00Z-y.md"),
            "linked_at": "2026-12-18T21:00:00Z", "msg_at": "1970-01-01T00:00:00Z"}]},
        # Already right: untouched.
        "deliverable.d~4": {"owning_track": "worker", "inbox_messages": [{
            "msg_path": str(tmp_path / "gone" / "z.md"),
            "linked_at": "2026-12-18T21:00:00Z", "msg_at": "2026-12-18T20:59:00Z"}]},
    }
    db = _db(tmp_path, rows)

    dry = msg_at_repair.repair(tracks, db, dry_run=True)
    assert dry["entries"] == 3 and _row(db, "deliverable.a~1") == rows["deliverable.a~1"]

    res = msg_at_repair.repair(tracks, db, by="test")
    assert {r["id"] for r in res["rows"]} == {
        "deliverable.a~1", "deliverable.b~2", "deliverable.c~3"}
    msg = lambda d: _row(db, d)["inbox_messages"][0]["msg_at"]  # noqa: E731
    assert msg("deliverable.a~1") == "2026-12-18T23:38:24Z"
    assert msg("deliverable.b~2") == "2026-12-18T23:13:12Z"
    assert msg("deliverable.c~3") == "2026-12-18T20:00:00Z"
    assert msg("deliverable.d~4") == "2026-12-18T20:59:00Z"

    ledger = tracks / "worker" / "state" / rl.LEDGER_NAME
    def written() -> list[dict]:  # not the seeded rows
        return [x for x in map(json.loads, ledger.read_text().splitlines())
                if x["event"] != "snapshot"]

    lines = written()
    assert len(lines) == 3 and {x["event"] for x in lines} == {"repair-msg-at"}

    again = msg_at_repair.repair(tracks, db, by="test")
    assert again["entries"] == 0
    assert len(written()) == 3

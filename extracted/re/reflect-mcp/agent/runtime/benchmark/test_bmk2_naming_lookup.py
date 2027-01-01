# @scry.bind impl.bmk2-naming-lookup-tests~c39a1517 design.benchmark-lifecycle-loop~4ff27575 rule L25
"""L25: the reconciler finds a deliverable's followups from a lookup.

Every followup asked about every deliverable was 1.27 s of each read pass
on reflect-worker.  The lookup must change the cost and nothing else.

Run:
    uv run pytest agent/runtime/benchmark/test_bmk2_naming_lookup.py -q
"""
from __future__ import annotations

import json
import sqlite3
import random
from pathlib import Path

from tests.records_seed import seed_ledgers
from agent.runtime.benchmark import bmk2_reconcile as rec
from agent.runtime.benchmark.bmk2_reconcile import FollowupFact, TrackFacts
from agent.runtime.benchmark.test_bmk2_reconcile import TRACK, _db, _extras, _row

CONSUMED = "2026-12-17T00:20:00Z"
BOOT_AT = "2026-12-17T00:10:12Z"
CLOSED = "2026-12-17T01:30:00Z"
MTIME = "2026-12-17T02:00:00Z"

MINTED = "2026-12-17T03-00-00Z-minted"
PROSE = "2026-12-17T03-01-00Z-prose"
INSIDE = "2026-12-17T03-02-00Z-inside-a-path"
SHORT = "2026-12-17T03-03-00Z-fix"
LONG = SHORT + "-more"
MOVED = "2026-12-17T03-04-00Z-moved-into-followup"
ODD = "voice-note-42"
FIRST = "2026-12-17T03-05-00Z-first"
SECOND = "2026-12-17T03-06-00Z-second"
FOREIGN = "2026-12-17T03-07-00Z-elsewhere"


def _followup(name: str, state: str, *, source: str | None = None,
              text: str = "", accept: int = 0) -> FollowupFact:
    return FollowupFact(
        name=name, state=state, source_stem=source, text=text,
        consumed_at="2026-12-17T00-10-12Z" if source else None,
        closed_at=CLOSED if state == "completed" else None, mtime=MTIME,
        acceptance_items=accept,
    )


def _facts() -> TrackFacts:
    boot = "2026-12-17T00-10-12Z-"
    return TrackFacts(
        consumed={s: CONSUMED for s in (
            MINTED, PROSE, INSIDE, SHORT, LONG, ODD, FIRST, SECOND)},
        followups=[
            _followup(boot + SECOND + ".md", "open", source=SECOND),
            _followup(boot + MINTED + ".md", "completed", source=MINTED, accept=2),
            _followup("a-continue.md", "open",
                      text=f"Continues {PROSE}; worktree still open."),
            _followup("b-path.md", "blocked",
                      text=f"See agent/x/inbox/{INSIDE}.md for the ask."),
            _followup("c-longer.md", "open", text=f"Left over from {LONG}."),
            _followup(MOVED + ".md", "completed", text="no stem in here"),
            _followup("d-odd.md", "open", text=f"re {ODD}, later"),
            _followup(boot + FIRST + ".md", "completed", source=FIRST, accept=1),
            _followup("e-foreign.md", "open", text=f"about {FOREIGN}"),
        ],
    )


def _in_progress(stem: str, **kw) -> rec.Derived:
    """Consumed, named only by self-filed followups that hold it open."""
    return rec.Derived(
        lifecycle_status="in-progress", started_at=CONSUMED,
        started_at_source="mtime", message_consumed_at={stem: CONSUMED}, **kw)


def test_every_way_of_naming_derives_the_same_record():
    facts = _facts()
    foreign = _extras(FOREIGN)
    foreign["inbox_messages"][0]["msg_path"] = f"/x/tracks/other/inbox/{FOREIGN}.md"
    cases = {
        "minted from the message": (_extras(MINTED), rec.Derived(
            lifecycle_status="accepted", started_at=BOOT_AT,
            started_at_source="followup", closed_at=CLOSED,
            closed_at_source="stamp", verified_done=True,
            message_consumed_at={MINTED: BOOT_AT})),
        "self-filed, in prose": (_extras(PROSE), _in_progress(PROSE)),
        "self-filed, inside a path": (_extras(INSIDE), _in_progress(INSIDE)),
        # "the stem is in the text": the longer stem holds the shorter one.
        "start of a longer stem": (_extras(SHORT), _in_progress(SHORT)),
        "the longer stem": (_extras(LONG), _in_progress(LONG)),
        "followup file named as the message": (_extras(MOVED), rec.Derived(
            lifecycle_status="accepted", closed_at=CLOSED,
            closed_at_source="stamp")),
        "stem with no timestamp": (_extras(ODD), _in_progress(ODD)),
        "two messages, two followups": (_extras(FIRST, SECOND), rec.Derived(
            lifecycle_status="in-progress", started_at=BOOT_AT,
            started_at_source="followup",
            message_consumed_at={FIRST: BOOT_AT, SECOND: BOOT_AT})),
        "foreign link names nothing": (foreign, rec.Derived(
            lifecycle_status="declared", foreign_stems={FOREIGN})),
    }
    for case, (extras, expected) in cases.items():
        assert rec.derive_lifecycle(extras, facts) == expected, case


def test_reconcile_asks_far_fewer_than_every_followup(tmp_path, monkeypatch):
    stems = [f"2026-12-18T{i // 60:02d}-{i % 60:02d}-00Z-unit-{i}" for i in range(200)]
    followups = [_followup(f"2026-12-19T00-00-00Z-{s}.md", "completed", source=s)
                 for s in stems]
    followups += [_followup(f"minted-{i}.md", "completed", source=f"other-{i}")
                  for i in range(160)]
    followups += [_followup(f"self-{i}.md", "open", text=f"continues {stems[i]}")
                  for i in range(40)]
    assert len(followups) == 400
    db = _db(tmp_path, {f"deliverable.u{i}~1": _extras(s) for i, s in enumerate(stems)})
    facts = TrackFacts(consumed={s: CONSUMED for s in stems}, followups=followups)
    calls = []
    real = rec.followup_names

    def counting(*args):
        calls.append(None)
        return real(*args)

    monkeypatch.setattr(rec, "followup_names", counting)
    r = rec.reconcile_track(TRACK, tracks_root=tmp_path, db_path=db, facts=facts)
    assert r.deliverables == 200
    assert r.by_status == {"in-progress": 40, "accepted": 160}
    # Every followup asked about every deliverable is 80,000.
    assert len(calls) < 2_000, len(calls)


def test_message_linked_during_the_pass_is_found_in_the_files_read_again(
        tmp_path, monkeypatch):
    """The second read of the files gets its own lookup, not the first's."""
    one, two = MINTED, PROSE
    tracks = tmp_path / "tracks"
    consumed = tracks / TRACK / "inbox" / ".consumed"
    consumed.mkdir(parents=True)
    (consumed / f"{one}.md").write_text("msg\n")
    db = _db(tmp_path, {"deliverable.a~1": _extras(one)})
    real = rec._take_write_lock

    def link_then_lock(records):
        (consumed / f"{two}.md").write_text("msg\n")
        fdir = tracks / TRACK / "followup"
        fdir.mkdir(parents=True)
        (fdir / "continue.md").write_text(f"continues {two}\n")
        conn = sqlite3.connect(db)
        conn.execute("UPDATE scry__doc SET extras=? WHERE id='deliverable.a~1'",
                     (json.dumps(_extras(one, two)),))
        conn.commit()
        conn.close()
        seed_ledgers(db)
        return real(records)

    monkeypatch.setattr(rec, "_take_write_lock", link_then_lock)
    rec.reconcile_track(TRACK, tracks_root=tracks, db_path=db)
    row = _row(db, "deliverable.a~1")
    assert row["lifecycle_status"] == "in-progress"
    assert row.get("closed_at") is None


def test_lookup_finds_what_asking_every_followup_finds():
    rng = random.Random(25)
    times = ["2026-12-20T00-00-00Z", "2026-12-20T00-00-01Z"]
    stems = [f"{t}-{s}" for t in times for s in ("a", "ab", "abc", "b")]
    stems += times + ["odd", "od", "2026-12-20T00-00-00", ""]
    words = stems + ["x", " ", "/", ".md", "2026-12-"]
    for _ in range(300):
        followups = []
        for i in range(rng.randint(0, 6)):
            source = rng.choice([None, None, rng.choice(stems)])
            name = rng.choice([f"{rng.choice(stems)}.md", f"f{i}.md"])
            text = "".join(rng.choices(words, k=rng.randint(0, 4)))
            followups.append(_followup(name, "open", source=source, text=text))
        lookup = rec.NamingLookup(followups)
        asked = rng.sample(stems, rng.randint(0, 3))
        assert lookup.naming(asked) == [
            f for f in followups if any(f.names(s) for s in asked)
        ], (asked, followups)

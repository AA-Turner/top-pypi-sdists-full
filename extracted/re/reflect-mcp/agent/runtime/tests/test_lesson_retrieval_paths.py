# <!-- @scry.entry
# id: code.test-lesson-retrieval-paths~dcf92783
# kind: code
# status: active
# weight: 0.6
# tags:
#   - "topic:lesson-retrieval"
#   - "lesson-retrieval"
#   - "topic:testing"
#   - "testing"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   Tests for the two lesson retrieval paths of the wake briefing: the
#   query cleaner (no digit, date, month, ID, hash or UUID token
#   survives), planning-pass lesson phrases parsed, stored per message
#   stem and used for retrieval when planning is on, the subject+summary
#   fallback when planning is off or no phrases exist, the JSONL log,
#   briefing message extraction from followups, and the named-later
#   measure. Also: test_query_cleaner, test_planning_phrases_used,
#   lesson_phrases, lesson-phrases.json, lessons-retrieval.jsonl.
# rationale: >
#   Originator request 603d7fb9 asks for unit tests proving the cleaner
#   and the planning path's phrases.
# applies: >
#   changing lesson retrieval, changing the planning pass prompt,
#   changing the briefing's lesson section
# implements: ["code.lesson-retrieval~4744ca4a"]
# seeded_questions:
#   - "Which tests cover the lesson retrieval query cleaner?"
#   - "test planning phrases used lesson retrieval"
# @scry.entry.end -->
"""Lesson retrieval paths (originator request 603d7fb9, 2026-12-18)."""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from unittest.mock import patch

import pytest

from agent.runtime import lesson_retrieval as lr
from agent.runtime.lesson_retrieval import (
    DATE_WORDS,
    MessageContext,
    clean_query,
    clean_tokens,
    load_phrases,
    normalize_phrases,
    plan_queries,
    retrieve_for_messages,
    store_phrases,
)


def _db(tmp_path: Path, rows: list[tuple[str, str]]) -> Path:
    """A scry-shaped project.db holding (id, summary) lessons."""
    db = tmp_path / ".scry" / "data" / "project.db"
    db.parent.mkdir(parents=True)
    conn = sqlite3.connect(str(db))
    conn.execute(
        "CREATE TABLE scry__doc (id TEXT PRIMARY KEY, kind TEXT, "
        "summary TEXT, current_path TEXT)"
    )
    conn.execute(
        "CREATE VIRTUAL TABLE scry__doc_fts USING fts5(id, summary, "
        "rationale, applies, current_path)"
    )
    for doc_id, summary in rows:
        path = f"agent/lessons/{doc_id}.md"
        conn.execute("INSERT INTO scry__doc VALUES (?, 'lesson', ?, ?)",
                     (doc_id, summary, path))
        conn.execute("INSERT INTO scry__doc_fts VALUES (?, ?, '', '', ?)",
                     (doc_id, summary, path))
    conn.commit()
    conn.close()
    return db


@pytest.fixture()
def root(tmp_path, monkeypatch):
    db = _db(tmp_path, [
        ("lesson.dated~aaaa0001", "On 2026 12 18 the 2026 run in December 2026"),
        ("lesson.playwright-viewport~aaaa0002",
         "Playwright viewport screenshots need the ultrawide size"),
        ("lesson.land-lock~aaaa0003", "The land lock is held per worktree land"),
        ("lesson.sidebar-pane~aaaa0004", "A list pane docked beside the sidebar"),
    ])
    monkeypatch.setattr(lr, "resolve_project_db", lambda _root: db)
    return tmp_path


def _log_records(root: Path, track: str = "t") -> list[dict]:
    p = root / "agent" / "runtime" / "tracks" / track / "lessons-retrieval.jsonl"
    return [json.loads(x) for x in p.read_text().splitlines()]


# --- the query cleaner ----------------------------------------------------

MESSY = (
    "2026-12-18T19-38-27Z-wake-lesson-retrieval-fix Amend b7fb899f "
    "(request b7fb899f-e16a-4998-a85a-d8a91195faa1) v0.10.335 at 19:38Z "
    "Dec 18, Friday, December 2026 UTC; see "
    "report.wake-orientation-compaction-opinion-audit~8aa4a442 and "
    "deadbeefcafe; 98% of queries contain 2026; list pane beside sidebar"
)


def test_query_cleaner():
    toks = clean_tokens(MESSY)
    for t in toks:
        assert not re.search(r"\d", t), t
        assert t not in DATE_WORDS, t
    for bad in ("2026", "18t19", "b7fb899f", "deadbeefcafe", "december",
                "friday", "dec", "utc", "orientation", "8aa4a442", "e16a"):
        assert bad not in toks
    for good in ("wake", "retrieval", "list", "pane", "sidebar",
                 "queries"):
        assert good in toks
    q = clean_query("Wake lesson retrieval 2026-12-18", MESSY)
    assert not re.search(r"\d", q)
    assert '"wake"' in q and " OR " in q


@pytest.mark.parametrize("text", [
    "2026-12-18T17-08-19Z-list-pane-beside-sidebar",
    "Amend b7fb899f: list panes dock beside the sidebar",
    "Readback: 603d7fb9-d47c-4b85-bb75-be262bf1f1be",
    "Ship 0.10.336 on Mon Dec 21 at 09:00 UTC",
])
def test_query_cleaner_no_digit_or_date_survives(text):
    for t in clean_tokens(text):
        assert not any(c.isdigit() for c in t)
        assert t not in DATE_WORDS


def test_query_cleaner_only_noise_gives_empty_query():
    assert clean_query("2026-12-18T19-38-27Z", "b7fb899f 0.10.335 Dec") == ""


# --- planning phrases ------------------------------------------------------

def test_normalize_phrases_caps_and_filters():
    raw = ["git worktree land", "", 7, "2026-12-18", "git worktree land",
           "a", "sqlite fts", "playwright viewport", "dashboard css", "six"]
    out = normalize_phrases(raw)
    assert out == ["git worktree land", "sqlite fts", "playwright viewport",
                   "dashboard css", "six"]
    assert normalize_phrases("not a list") == []


def test_store_and_load_phrases(tmp_path):
    store_phrases(tmp_path, {"msg-a": ["land lock", "worktree"]})
    store_phrases(tmp_path, {"msg-b": ["playwright viewport"], "msg-c": []})
    got = load_phrases(tmp_path)
    assert got == {"msg-a": ["land lock", "worktree"],
                   "msg-b": ["playwright viewport"]}
    assert load_phrases(tmp_path / "missing") == {}


def test_store_phrases_keeps_newest(tmp_path, monkeypatch):
    monkeypatch.setattr(lr, "_PHRASES_KEEP", 2)
    for i in "abc":
        store_phrases(tmp_path, {f"m{i}": ["land lock"]})
    assert list(load_phrases(tmp_path)) == ["mb", "mc"]


def test_planning_phrases_used(root):
    """Planning on + stored phrases: one search per phrase, path planning."""
    msg = MessageContext(
        stem="2026-12-18T19-38-27Z-x",
        subject="Amend the list pane beside the sidebar",
        summary="",
        phrases=["playwright viewport screenshot", "land lock worktree"],
    )
    out = retrieve_for_messages([msg], root, "t", planning_on=True,
                                wake_id="w1", instance=3)
    assert "lesson.playwright-viewport~aaaa0002" in out
    assert "lesson.land-lock~aaaa0003" in out
    # The subject's words were not searched.
    assert "lesson.sidebar-pane~aaaa0004" not in out
    rec = _log_records(root)[-1]
    assert rec["wake_id"] == "w1" and rec["instance"] == 3
    assert rec["planning_on"] is True
    assert rec["messages"][0]["path"] == "planning"
    assert rec["messages"][0]["phrases"] == msg.phrases
    assert len(rec["messages"][0]["queries"]) == 2
    assert set(rec["injected"]) == {
        "lesson.playwright-viewport~aaaa0002", "lesson.land-lock~aaaa0003"}
    assert set(rec["sources"].values()) == {"planning"}


def test_planning_off_ignores_phrases_and_uses_subject_summary(root):
    msg = MessageContext(
        stem="m", subject="2026-12-18 list pane beside the sidebar",
        summary="b7fb899f", phrases=["playwright viewport"],
    )
    out = retrieve_for_messages([msg], root, "t", planning_on=False)
    assert "lesson.sidebar-pane~aaaa0004" in out
    assert "lesson.dated~aaaa0001" not in out
    rec = _log_records(root)[-1]
    assert rec["messages"][0]["path"] == "clean"
    assert not re.search(r"\d", rec["messages"][0]["queries"][0])


def test_planning_on_without_phrases_falls_back_to_clean(root):
    plans = plan_queries(
        [MessageContext(stem="a", subject="land lock", phrases=[]),
         MessageContext(stem="b", subject="x", phrases=["playwright viewport"])],
        planning_on=True,
    )
    assert [p["path"] for p in plans] == ["clean", "planning"]


def test_old_tsv_log_still_written(root):
    retrieve_for_messages([MessageContext(stem="m", subject="land lock")],
                          root, "t", planning_on=False)
    tsv = root / "agent" / "runtime" / "tracks" / "t" / "lessons-retrieval.log"
    f = tsv.read_text().splitlines()[-1].split("\t")
    assert f[1] == "1" and f[3] == "lesson.land-lock~aaaa0003"


def test_retrieve_for_messages_never_raises(root, monkeypatch):
    monkeypatch.setattr(lr, "plan_queries", lambda *a: 1 / 0)
    assert retrieve_for_messages([], root, "t", planning_on=True) == ""


# --- the planning pass returns the phrases ---------------------------------

def test_judge_item_parses_lesson_phrases():
    from agent.runtime.benchmark.bmk9_planning_pass import (
        InboxItemRef, _OPEN_VS_ATTACH_PROMPT, _judge_item,
    )
    assert "lesson_phrases" in _OPEN_VS_ATTACH_PROMPT
    answer = {
        "action": "open_new", "summary": "s", "category": "ops",
        "acceptance_check": "true",
        "tasks": [{"summary": "t", "category": "ops", "acceptance_check": "x"}],
        "lesson_phrases": ["git worktree land", "sqlite fts query",
                           "planning pass prompt"],
    }
    item = InboxItemRef(path="/x/inbox/m1.md", msg_at="", text="hello")
    j = _judge_item(item, [], lambda prompt: (json.dumps(answer), 0.0))
    assert j.lesson_phrases == answer["lesson_phrases"]
    attach = {"action": "attach_open", "attach_to_id": "deliverable.x~1",
              "lesson_phrases": ["land lock"]}
    j2 = _judge_item(item, [], lambda prompt: (json.dumps(attach), 0.0))
    assert j2.action == "attach_open" and j2.lesson_phrases == ["land lock"]
    none = dict(answer)
    del none["lesson_phrases"]
    j3 = _judge_item(item, [], lambda prompt: (json.dumps(none), 0.0))
    assert j3.lesson_phrases == []


# --- the briefing reads subject, summary and phrases per message -----------

FOLLOWUP = """---
consumed_from: /x/inbox/.consumed/2026-12-18T19-38-27Z-fix.md
msg_id: 2026-12-18T19-38-27Z-fix
status: open
---

# Followup: 2026-12-18T19-38-27Z-fix

---
schema_version: 1
from: originator
subject: "Wake lesson retrieval: planning pass finds lessons"
summary: >
  Fix lessons injected into wakes
  without dates
---

body
"""


def test_briefing_extracts_messages_with_phrases(tmp_path, monkeypatch):
    import agent.runtime.briefing as b
    monkeypatch.setattr(b, "PROJECT_ROOT", tmp_path)
    inst = tmp_path / "agent/runtime/tracks/t/.instances/2"
    (inst / "followup").mkdir(parents=True)
    (inst / "followup" / "2026-12-18T19-47-33Z-2026-12-18T19-38-27Z-fix.md"
     ).write_text(FOLLOWUP)
    (inst / "inbox").mkdir()
    (inst / "inbox" / "plain.md").write_text("# Land lock stuck\n\nbody\n")
    store_phrases(inst / "state", {"2026-12-18T19-38-27Z-fix": ["land lock"]})
    msgs = {m.stem: m for m in b._extract_lesson_messages("t", 2)}
    m = msgs["2026-12-18T19-38-27Z-fix"]
    assert m.subject == "Wake lesson retrieval: planning pass finds lessons"
    assert m.summary == "Fix lessons injected into wakes without dates"
    assert m.phrases == ["land lock"]
    assert msgs["plain"].subject == "Land lock stuck"
    assert msgs["plain"].phrases == []


def test_briefing_passes_planning_flag_and_wake_id(tmp_path, monkeypatch):
    import agent.runtime.briefing as b
    monkeypatch.setattr(b, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(b, "HEALTH_LOG", tmp_path / "health.log")
    monkeypatch.setattr(b, "HEARTBEAT_LOG", tmp_path / "hb.log")
    monkeypatch.setenv("REFLECT_WAKE_ID", "wake-xyz")
    (tmp_path / "agent/runtime/tracks/t").mkdir(parents=True)
    for disabled in (False, True):
        with patch.object(b, "_is_planner_disabled_briefing",
                          return_value=disabled), \
             patch("agent.runtime.lesson_retrieval.retrieve_for_messages",
                   return_value="") as spy:
            b.build_briefing_content("t", 0)
        kw = spy.call_args.kwargs
        assert kw["planning_on"] is (not disabled)
        assert kw["wake_id"] == "wake-xyz"


# --- the measure ------------------------------------------------------------

def test_measure_counts_named_later_per_path(root):
    from agent.runtime import lesson_retrieval_measure as m
    tracks = root / "agent" / "runtime" / "tracks" / "t"
    tracks.mkdir(parents=True)
    recs = [
        {"at": "2026-12-18T20:00:00Z", "wake_id": "w1", "injected":
         ["lesson.land-lock~aaaa0003", "lesson.sidebar-pane~aaaa0004"],
         "sources": {"lesson.land-lock~aaaa0003": "planning",
                     "lesson.sidebar-pane~aaaa0004": "planning"}},
        {"at": "2026-12-18T20:01:00Z", "wake_id": "w2", "injected":
         ["lesson.dated~aaaa0001"], "sources": {"lesson.dated~aaaa0001": "clean"}},
        {"at": "2026-12-18T10:00:00Z", "wake_id": "old", "injected": ["x"]},
    ]
    (tracks / "lessons-retrieval.jsonl").write_text(
        "\n".join(json.dumps(r) for r in recs) + "\n")
    w1 = root / "agent/runtime/wakes/t/w1"
    w1.mkdir(parents=True)
    named = {"type": "AssistantMessage", "data": {"content": [
        {"name": "Read", "input": {
            "file_path": "/r/agent/lessons/lesson.land-lock~aaaa0003.md"}}]}}
    (w1 / "transcript.jsonl").write_text(json.dumps(named) + "\n")
    w2 = root / "agent/runtime/wakes/t/w2"
    w2.mkdir(parents=True)
    (w2 / "transcript.jsonl").write_text(json.dumps(
        {"type": "AssistantMessage", "data": {"content": [{"text": "hi"}]}}) + "\n")
    with patch.object(m, "_doc_paths", return_value={
            "lesson.land-lock~aaaa0003": "agent/lessons/lesson.land-lock~aaaa0003.md"}):
        res = m.measure(root, "2026-12-18T19:00:00Z", write=True)
        m.measure(root, "2026-12-18T19:00:00Z", write=True)
    assert res["paths"]["planning"] == {"injected": 2, "named": 1, "rate": 0.5}
    assert res["paths"]["clean"] == {"injected": 1, "named": 0, "rate": 0.0}
    assert res["wakes"]["measured"] == 2 and res["wakes"]["named_any"] == 1
    out = (tracks / "lessons-retrieval-outcomes.jsonl").read_text().splitlines()
    assert len(out) == 2  # the second run appended nothing
    assert json.loads(out[0])["named_later"]["lesson.land-lock~aaaa0003"] is True


# --- the dispatcher stores the phrases for the holder ----------------------

def test_dispatcher_commit_plan_stores_phrases(tmp_path, monkeypatch):
    from agent.runtime import dispatch
    monkeypatch.delenv("REFLECT_DISABLE_PLANNER", raising=False)
    db = tmp_path / "project.db"
    conn = sqlite3.connect(db)
    conn.execute(
        "CREATE TABLE scry__doc (id TEXT PRIMARY KEY, kind TEXT,"
        " summary TEXT, status TEXT, weight REAL, extras TEXT,"
        " created_at TEXT, updated_at TEXT)"
    )
    conn.commit()
    conn.close()
    track = tmp_path / "agent" / "runtime" / "tracks" / "demo-worker"
    (track / ".instances" / "1").mkdir(parents=True)
    (track / "config.yaml").write_text("max_instances: 2\n")
    inbox = track / ".instances" / "1" / "inbox"
    inbox.mkdir()
    stem = "2026-12-18T00-00-00Z-land-it"
    (inbox / f"{stem}.md").write_text(
        "---\nfrom: architect\nto: demo-worker\nat: 2026-12-18T00-00-00Z\n"
        "kind: request\nsubject: land it\n---\n\nbody\n")

    def model_fn(prompt):
        return json.dumps({
            "action": "open_new", "summary": "Land it", "category": "ops",
            "acceptance_check": "true",
            "tasks": [{"summary": "t", "category": "ops",
                       "acceptance_check": "true"}],
            "lesson_phrases": ["land lock hold", "git worktree rebase",
                               "reflect land tests"],
        }), 0.0

    for n, inbox_dir, state_dir in dispatch._planning_holders(track, 2):
        items = dispatch._collect_inbox_items(inbox_dir)
        if not items:
            continue
        job = dispatch._PlanJob(
            track_dir=track, track_name="demo-worker", project_root=track,
            n=n, inbox_dir=inbox_dir, state_dir=state_dir, items=items,
            db_path=db,
        )
        result = dispatch._plan_one_holder(job, (model_fn, "m", "v"))
        dispatch._commit_plan(job, result)
    got = load_phrases(track / ".instances" / "1" / "state")
    assert got == {stem: ["land lock hold", "git worktree rebase",
                          "reflect land tests"]}


def test_fts_terms_match_word_forms():
    q = lr.fts_or_query(["docking", "screenshots", "pass", "ui"])
    assert q == '"dock"* OR "screenshot"* OR "pass"* OR "ui"'
    assert "lesson" not in clean_tokens("lesson lessons pattern retrieval")


# --- all-word rows first, no single-word fill (request 603d7fb9, 2026-12-19) ---


@pytest.fixture()
def tiered(tmp_path, monkeypatch):
    db = _db(tmp_path, [
        # every word of phrase 1 ("worktree rebase conflict")
        ("lesson.all-one~bbbb0001", "worktree rebase conflict during a land"),
        ("lesson.all-two~bbbb0002", "a rebase conflict in a worktree needs hands"),
        # two words of phrase 1 only
        ("lesson.pair~bbbb0003", "worktree rebase onto main"),
        # one word of phrase 1 only
        ("lesson.single~bbbb0004", "a merge conflict in a spreadsheet"),
        # one word of phrase 2 ("dashboard sidebar playwright") only
        ("lesson.single-two~bbbb0005", "dashboard colours for the mobile"),
        # two words of phrase 2
        ("lesson.pair-two~bbbb0006", "sidebar width in the dashboard"),
    ])
    monkeypatch.setattr(lr, "resolve_project_db", lambda _root: db)
    return tmp_path


def test_pair_query_needs_three_terms():
    assert lr.pair_query('"work"*') == ""
    assert lr.pair_query('"work"* OR "rebase"*') == ""
    q = lr.pair_query('"a" OR "b" OR "c"')
    assert q == '("a" AND "b") OR ("a" AND "c") OR ("b" AND "c")'
    many = " OR ".join(f'"t{i}"' for i in range(16))
    assert lr.pair_query(many).count(" AND ") == 45      # first 10 terms only


def test_all_word_rows_of_every_phrase_come_before_any_pair(tiered):
    msg = MessageContext(stem="m", phrases=["dashboard sidebar playwright",
                                            "worktree rebase conflict"])
    retrieve_for_messages([msg], tiered, "t", planning_on=True)
    rec = _log_records(tiered)[-1]
    # Phrase 1 has no all-word row and phrase 2 has two; the old round
    # robin took phrase 1's pair row second, ahead of phrase 2's second
    # all-word row.
    assert rec["injected"] == ["lesson.all-one~bbbb0001", "lesson.all-two~bbbb0002",
                               "lesson.pair-two~bbbb0006", "lesson.pair~bbbb0003"]
    assert rec["tiers"] == {"lesson.all-one~bbbb0001": "all", "lesson.all-two~bbbb0002": "all",
                            "lesson.pair-two~bbbb0006": "pair", "lesson.pair~bbbb0003": "pair"}


def test_no_lesson_matching_one_word_only_is_injected(tiered):
    msg = MessageContext(stem="m", phrases=["worktree rebase conflict",
                                            "dashboard sidebar playwright"])
    out = retrieve_for_messages([msg], tiered, "t", planning_on=True)
    assert "lesson.single~bbbb0004" not in out
    assert "lesson.single-two~bbbb0005" not in out
    assert len(_log_records(tiered)[-1]["injected"]) == 4        # fewer than 5 is fine


def test_clean_path_uses_the_same_tiers(tiered):
    msg = MessageContext(stem="m", subject="Fix the worktree rebase conflict on land",
                         summary="")
    retrieve_for_messages([msg], tiered, "t", planning_on=False)
    rec = _log_records(tiered)[-1]
    assert rec["messages"][0]["path"] == "clean"
    # "fix" is in no lesson, so nothing matches every word; the three
    # lessons with two or more of the words fill in, the one-word match
    # ("conflict" in a spreadsheet) does not.
    assert set(rec["injected"]) == {"lesson.all-one~bbbb0001", "lesson.all-two~bbbb0002",
                                    "lesson.pair~bbbb0003"}
    assert set(rec["tiers"].values()) == {"pair"}
    for doc_id in rec["injected"]:
        assert rec["sources"][doc_id] == "clean"


def test_single_word_query_still_matches(tiered):
    """A one-word phrase's all-word match is a one-word match, and stays."""
    msg = MessageContext(stem="m", phrases=["spreadsheet"])
    out = retrieve_for_messages([msg], tiered, "t", planning_on=True)
    assert "lesson.single~bbbb0004" in out

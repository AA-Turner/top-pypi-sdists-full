# @scry.entry
# id: code.test-inbox-reallocation-order~27f9b070
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "scope:runtime"
#   - "runtime"
#   - "topic:tests"
#   - "tests"
#   - "topic:reallocation"
#   - "reallocation"
#   - "topic:routing"
#   - "routing"
#   - "rule-4"
# summary: >
#   Tests of what inbox reallocation unit 1 says a would-move group
#   would have got (instance_if_ordered): the instance rule 4 gave, in
#   the same pass, to the next new message; the instance free after the
#   pass's loop, worked out by reads only, with a dead wake.lock passed
#   over and left; null when none is free. idle_pick is compared with
#   rule 4's picker in dispatch.py over eleven track states. Also tests
#   the three settings (environment, reflect.env, a changed T used by
#   the next pass) and that the record list holds the decision log.
#   Also: architect request 5bb21d02 acceptance 9, 11, 14,
#   instances_if_ordered, idle_pick, _pick_instance, _next_free_instance,
#   crash-wait mark, rate-limit hold, read_settings, RECORD_LIST.
# rationale: >
#   idle_pick repeats rule 4 without its side effects. The comparison
#   test fails when rule 4 changes and idle_pick does not.
# applies: >
#   changing _pick_instance or _next_free_instance in dispatch.py,
#   changing idle_pick or instances_if_ordered, changing the settings
#   of inbox reallocation
# seeded_questions:
#   - "Which test keeps idle_pick in step with rule 4?"
#   - "Which test covers instance_if_ordered?"
#   - "Which test proves a changed T is used by the next pass?"
# @scry.entry.end
"""Inbox reallocation unit 1: instance_if_ordered, the settings, the record list."""
from __future__ import annotations

import shutil
import time
from pathlib import Path

import pytest

from agent.runtime import dispatch
from agent.runtime import record_commit
from agent.runtime.lib import inbox_reallocation as realloc
from agent.runtime.lib import inbox_reallocation_work as work
from agent.runtime.lib import rate_limit_hold
from agent.runtime.tests.realloc_track import Track, dead_pid, ts
from agent.runtime.tests.test_inbox_reallocation import A, D, F, N, NOW, answer, one, scene

NEW = D + "11-50-00Z-a-new-directive"  # sorts after the answer's file name
EARLY = D + "11-05-00Z-an-earlier-directive"  # sorts before it
MARK = ".crash-backoff.timestamp"


@pytest.fixture(autouse=True)
def _default_settings(monkeypatch):
    monkeypatch.setenv(realloc.MODE_KEY, "log")
    monkeypatch.setenv(realloc.UNREAD_KEY, "1800")
    monkeypatch.setenv(realloc.WAKE_KEY, "2700")


def stuck(tmp_path) -> Track:
    """Instance 3 holds one stuck answer about a parked, blocked followup."""
    track = scene(tmp_path, "blocked")
    answer(track)
    return track


# -- instance_if_ordered (acceptance 9) -------------------------------------

def test_a_the_group_gets_the_instance_rule_4_gave_the_next_new_message(tmp_path, monkeypatch):
    track = stuck(tmp_path)
    track.busy(0, D + "11:59:00Z")
    track.idle(1)
    track.message(None, NEW, D + "11:50:00Z")
    lines = track.run(NOW, monkeypatch, max_instances=2, new_mail=True)
    assert [(line["msg_id"], line["instance_if_ordered"]) for line in lines] == [(A, 1)]
    assert (track.inbox(1) / f"{NEW}.md").is_file()  # still routed to instance 1
    last = work.read_jsonl(track.routing_log)[-1]
    assert (last["msg_id"], last["instance"], last["reason"]) == (NEW, 1, "auto")
    assert (track.inbox(N) / f"{A}.md").is_file()


def test_b_the_group_gets_the_instance_free_after_the_loop_by_reads_only(tmp_path, monkeypatch):
    track = stuck(tmp_path)
    lock = track.base(0) / "wake.lock"
    lock.write_text(f"{dead_pid()}\n")  # rule 4 would remove it and start a crash wait
    track.idle(1)
    routing_before = track.routing_log.read_bytes()
    line = one(track, monkeypatch)  # run() fails if any file but the log changed
    assert line["instance_if_ordered"] == 1
    assert lock.is_file() and not (track.dir / MARK).exists()
    assert list(track.inbox(1).iterdir()) == []
    assert not (track.base(1) / "wake.lock").exists() and not (track.base(1) / MARK).exists()
    assert track.routing_log.read_bytes() == routing_before


def test_c_null_when_no_instance_is_free(tmp_path, monkeypatch):
    track = stuck(tmp_path)
    track.busy(0, D + "11:59:00Z")
    track.busy(1, D + "11:59:00Z")
    lines = track.run(NOW, monkeypatch, max_instances=2)
    assert [(line["msg_id"], line["instance_if_ordered"]) for line in lines] == [(A, None)]


def test_a_new_message_that_sorts_before_the_group_keeps_its_instance(tmp_path, monkeypatch):
    track = stuck(tmp_path)
    track.busy(0, D + "11:59:00Z")
    track.idle(1)
    track.message(None, EARLY, D + "11:05:00Z")
    lines = track.run(NOW, monkeypatch, max_instances=2, new_mail=True)
    assert lines[0]["instance_if_ordered"] is None  # instance 1 went to the earlier message
    assert (track.inbox(1) / f"{EARLY}.md").is_file()


def test_an_ended_crash_wait_mark_does_not_make_an_instance_busy_and_stays(tmp_path, monkeypatch):
    track = stuck(tmp_path)
    (track.dir / MARK).write_text(f"{int(ts(NOW)) - 301}\n")
    assert one(track, monkeypatch)["instance_if_ordered"] == 0
    assert (track.dir / MARK).is_file()


def test_a_running_crash_wait_and_a_lock_that_names_no_process(tmp_path, monkeypatch):
    track = stuck(tmp_path)
    (track.dir / MARK).write_text(f"{int(ts(NOW)) - 10}\n")  # instance 0 waits
    (track.base(1) / "wake.lock").write_text("")  # names no process: not busy
    track.idle(1)
    assert one(track, monkeypatch)["instance_if_ordered"] == 1
    assert (track.base(1) / "wake.lock").read_text() == ""


def test_groups_and_new_messages_take_instances_in_one_file_name_order():
    # Order by file name: group a, new message b (rule 4 gave it 1), groups c, z.
    # a takes 1; b would then take the next free instance, 4; c takes 7; z none.
    picks = iter([4, 7, None])
    got = realloc.instances_if_ordered(
        ["c.md", "a.md", "z.md"], [("b.md", 1)], lambda _extra: next(picks))
    assert got == {"a.md": 1, "c.md": 7, "z.md": None}
    # Two groups after the only new message: they take what is free after the loop.
    picks = iter([4, 7])
    got = realloc.instances_if_ordered(["c.md", "d.md"], [("b.md", 1)], lambda _e: next(picks))
    assert got == {"c.md": 4, "d.md": 7}
    assert realloc.instances_if_ordered(["a.md"], [], lambda _extra: None) == {"a.md": None}


# -- idle_pick answers what rule 4 answers ----------------------------------

def _state(track: Track, name: str) -> tuple[int, set[int]]:
    """Builds one track state; returns (max_instances, claimed)."""
    now = int(time.time())
    for n in (1, 2):
        track.idle(n)
    if name in ("0-busy", "1-pending", "1-dead", "all-busy", "1-held"):
        track.busy(0, D + "11:59:00Z")
    if name == "1-pending":
        track.message(1, D + "11-00-00Z-waiting", D + "11:00:00Z")
    if name == "0-waits":
        (track.dir / MARK).write_text(f"{now - 10}\n")
    if name == "0-wait-ended":
        (track.dir / MARK).write_text(f"{now - 400}\n")
    if name == "0-dead":
        (track.dir / "wake.lock").write_text(f"{dead_pid()}\n")
    if name == "1-dead":
        (track.base(1) / "wake.lock").write_text(f"{dead_pid()}\n")
        return 2, set()
    if name == "0-empty-lock":
        (track.dir / "wake.lock").write_text("")
    if name == "all-busy":
        track.busy(1, D + "11:59:00Z")
        track.busy(2, D + "11:59:00Z")
    if name == "1-held":
        assert rate_limit_hold.record_ending(rate_limit_hold.state_dir_for(track.dir, 1))
    return 3, ({0, 1} if name == "claimed" else set())


@pytest.mark.parametrize("name,expected", [
    ("all-idle", 0), ("0-busy", 1), ("1-pending", 2), ("0-waits", 1),
    ("0-wait-ended", 0), ("0-dead", 1), ("1-dead", None), ("claimed", 2),
    ("0-empty-lock", 0), ("all-busy", None), ("1-held", 2),
])
def test_idle_pick_answers_what_rule_4_answers(tmp_path, name, expected):
    track = Track(tmp_path)
    max_instances, claimed = _state(track, name)
    copy = tmp_path / "copy" / track.dir.name
    shutil.copytree(track.dir, copy, symlinks=True)
    before = track.snapshot()
    mine = realloc.idle_pick(track.dir, max_instances, set(claimed), time.time())
    assert track.snapshot() == before  # reads only
    theirs, _reason = dispatch._pick_instance(  # on a copy: it removes dead locks
        "m", {}, "", copy, max_instances, copy / ".instances" / ".routing-log.jsonl",
        set(claimed))
    assert mine == theirs == expected


# -- settings (acceptance 11) ------------------------------------------------

def test_settings_come_from_the_environment_then_reflect_env_then_the_defaults(tmp_path, monkeypatch):
    for key in (realloc.MODE_KEY, realloc.UNREAD_KEY, realloc.WAKE_KEY):
        monkeypatch.delenv(key)
    assert realloc.read_settings() == realloc.Settings("log", 1800, 2700)
    root = tmp_path / "project"
    env = root / "agent" / "runtime" / "reflect.env"
    env.parent.mkdir(parents=True)
    env.write_text("REFLECT_REALLOC_MODE=off\nREFLECT_REALLOC_UNREAD_S=900\nREFLECT_REALLOC_WAKE_S=x\n")
    assert realloc.read_settings(root, env) == realloc.Settings("off", 900, 2700)
    (root / "reflect.env").write_text("REFLECT_REALLOC_MODE=log\n")  # the project's own file
    assert realloc.read_settings(root, env).mode == "log"
    env.write_text("REFLECT_REALLOC_UNREAD_S=600\nREFLECT_REALLOC_WAKE_S=-5\n")
    assert realloc.read_settings(root, env) == realloc.Settings("log", 600, 2700)
    monkeypatch.setenv(realloc.UNREAD_KEY, "60")
    assert realloc.read_settings(root, env).unread_s == 60


def test_a_changed_t_in_reflect_env_is_used_by_the_next_pass(tmp_path, monkeypatch):
    for key in (realloc.MODE_KEY, realloc.UNREAD_KEY, realloc.WAKE_KEY):
        monkeypatch.delenv(key)
    root = tmp_path / "project"
    env = root / "agent" / "runtime" / "reflect.env"
    env.parent.mkdir(parents=True)
    monkeypatch.setattr(dispatch, "PROJECT_ROOT", root)
    track = scene(tmp_path, "blocked")
    answer(track, routed=D + "11:40:00Z")  # unread 1200 s at NOW
    env.write_text("REFLECT_REALLOC_UNREAD_S=1800\n")
    assert track.run(NOW, monkeypatch) == []
    env.write_text("REFLECT_REALLOC_UNREAD_S=1200\n")
    line = one(track, monkeypatch)
    assert (line["unread_s"], line["cause"], line["work"]) == (1200, "parked-blocked", f"{F}.md")
    env.write_text("REFLECT_REALLOC_MODE=off\n")
    track.log_file.unlink()
    assert track.run(NOW, monkeypatch) == [] and not track.log_file.exists()


# -- the record list (acceptance 14) -----------------------------------------

def test_the_record_list_holds_the_decision_log():
    path = "agent/runtime/tracks/reflect-worker/.instances/.reallocation-log.jsonl"
    assert record_commit.classify(path) == "reallocation-log"
    assert realloc.log_path(Path("t")).as_posix() == "t/.instances/.reallocation-log.jsonl"

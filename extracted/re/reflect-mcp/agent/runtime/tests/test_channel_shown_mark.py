# @scry.entry
# id: code.test-channel-shown-mark~72825384
# kind: code
# status: active
# weight: 0.85
# tags: ["scope:reflect", "reflect", "topic:channels", "channels",
#        "topic:tests", "tests", "shown-mark", "notice-log",
#        "topic:briefing", "briefing", "multi-instance", "pytest"]
# summary: >
#   Tests a to n of architect request 4d596a3f: every instance of a
#   track is shown each post on its channels once, in its briefing or
#   as a mid-wake notice, and each hand-over is logged. One shown mark
#   per channel and reader (agent/channels/<channel>/.shown_<track>_<n>,
#   a line count of posts.jsonl) is read by collect_notices and
#   collect_catchup and moved only by confirm_shown, which wake.py calls
#   after client.query or client.connect returned. Cases: three
#   instances of one track each get a board post and the poster does
#   not; a post in the clock hour of the reader's sleep; a post between
#   the last poll and the sleep; no second showing after a briefing;
#   two posts with one timestamp; a failed hand-over keeps the mark and
#   logs delivered false; no mark starts at the end of the file; topic
#   channels; originator posts; the ten fields of .notice_log.jsonl;
#   a mark above the line count, a line with no newline, a line that is
#   not JSON; git ignores the mark and the log; the heading and the
#   date. Sleep times come from the real mark_idle. Also:
#   test_channel_shown_mark, M1 to M10, .shown_ file, .notice_log.jsonl,
#   _connect_and_confirm_catchup, _poll_channel_notices, start_marks,
#   second session of one wake, cap-1 to cap-5, rule M18, the caps of
#   20 and 50 cut a channel's oldest posts, older skipped, heads-up
#   posts listed first.
# rationale: >
#   Until reflect-mcp 0.10.193 a board post reached one running instance
#   as a notice and the briefing left out posts made in the clock hour
#   of the reader's sleep; these tests hold the rule that replaced both
#   boundaries with one mark.
# applies: >
#   changing collect_notices, changing collect_catchup, changing
#   confirm_shown, changing _poll_channel_notices, changing the
#   briefing's channel updates section, debugging a post an instance
#   was not shown or was shown twice
# seeded_questions:
#   - "Why was an instance not shown a post on its live board?"
#   - "When does a channel shown mark move?"
#   - "shown mark tests per channel and instance"
#   - "notice_log.jsonl fields test"
#   - "What does a failed client.query do to the channel mark?"
# @scry.entry.end

"""One shown mark per channel and instance (tests a to n).

Every test builds its project under pytest's tmp_path and runs the real
functions.  An instance gets its marks the way a wake gives them: its
first briefing, handed over and confirmed.  A sleep time is written by
the real mark_idle; no test writes previous_sleep_at.
"""
from __future__ import annotations

import asyncio
import json
import re
import subprocess
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from claude_agent_sdk import (
    AssistantMessage,
    ResultMessage,
    TextBlock,
    ToolResultBlock,
    UserMessage,
)

import agent.lib.channels as channels
import agent.lib.status as status_mod
import agent.runtime.briefing as briefing_mod
import agent.runtime.wake as wake_mod
from agent.runtime.briefing import build_briefing_content

T = "t"
BOARD = f"live/{T}"
LOG_FIELDS = {
    "at", "track", "instance", "wake_id", "channel", "surface",
    "first_line", "last_line", "shown", "delivered",
}


@pytest.fixture()
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A project with track ``t`` and its empty live board."""
    tracks = tmp_path / "agent" / "runtime" / "tracks"
    (tracks / T).mkdir(parents=True)
    (tracks / T / "wake.md").write_text("# t\n")
    board = tmp_path / "agent" / "channels" / "live" / T
    board.mkdir(parents=True)
    (board / "posts.jsonl").write_text("")
    (tmp_path / "agent" / "channels" / "topics").mkdir()
    heartbeat = tmp_path / "heartbeat.log"
    heartbeat.write_text("")

    monkeypatch.setattr(channels, "resolve_project_root", lambda: tmp_path)
    monkeypatch.setattr(status_mod, "TRACKS_ROOT", tracks)
    monkeypatch.setattr(briefing_mod, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(briefing_mod, "HEARTBEAT_LOG", heartbeat)
    monkeypatch.setattr(briefing_mod, "HEALTH_LOG", tmp_path / "health.log")
    monkeypatch.setattr(wake_mod, "CHANNEL_POLL_INTERVAL_SECONDS", 0.01)
    monkeypatch.setattr(wake_mod, "REFLECT_TRACK", T)
    monkeypatch.setattr(wake_mod, "_WAKE_ENDING", False)
    monkeypatch.setenv("REFLECT_TRACK", T)
    monkeypatch.delenv("REFLECT_DISABLE_PLANNER", raising=False)
    monkeypatch.delenv("REFLECT_PROJECT_ROOT", raising=False)
    return tmp_path


# The messages a session gives its wake, built with the SDK's classes.

def answer() -> AssistantMessage:
    """An assistant message of the model, with no error."""
    return AssistantMessage(content=[TextBlock(text="ok")], model="claude-test")


def tool_result() -> UserMessage:
    """A user message that carries a tool result: it ends a tool call."""
    return UserMessage(
        content=[ToolResultBlock(tool_use_id="toolu_1", content="done")])


def turn_end(is_error: bool = False, result: str = "") -> ResultMessage:
    return ResultMessage(
        subtype="success", duration_ms=863, duration_api_ms=0,
        is_error=is_error, num_turns=1, session_id="s", result=result)


def refused() -> list:
    """The two messages of a wake the model API refused, as in
    agent/runtime/wakes/architect/2026-12-17T16-30-11Z_architect_n000/
    transcript.jsonl: the SDK's own assistant message with the error
    name, then a result message that is an error."""
    text = ("API Error: Request rejected (429) · This request would "
            "exceed your account's rate limit. Please try again later.")
    return [
        AssistantMessage(content=[TextBlock(text=text)], model="<synthetic>",
                         error="rate_limit"),
        turn_end(is_error=True, result=text),
    ]


class Session:
    """One session of a wake of one instance, driven by the test.

    It calls what _run_wake calls: _new_channel_handovers,
    _connect_and_confirm_catchup, the real poll task with the session's
    hand-overs, _note_channel_message for each message the session
    gives, and _end_channel_handovers when the session ends.
    """

    def __init__(self, box: "Box", instance: int, wake_id: str,
                 start_marks: dict | None = None):
        self.box = box
        self.instance = instance
        self.wake_id = wake_id
        self.start_marks = start_marks
        self.client = AsyncMock()
        self.footer = ""
        self.read_from: dict | None = None
        box._be(instance)
        self.handovers = wake_mod._new_channel_handovers(wake_id)
        assert self.handovers is not None

    def connect(self, *, connect_error: Exception | None = None) -> str:
        """Build the briefing and hand it over with client.connect."""
        self.box._be(self.instance)
        catchup: list = []
        blocks = build_briefing_content(
            T, self.instance, channel_catchup=catchup,
            channel_start_marks=self.start_marks)
        assert len(blocks) == 2
        self.footer = blocks[1]["text"]
        if connect_error is not None:
            self.client.connect.side_effect = connect_error
        self.read_from = asyncio.run(wake_mod._connect_and_confirm_catchup(
            self.client, "stream", catchup, self.wake_id, self.handovers))
        return self.footer

    def give(self, *messages) -> None:
        """The session gives the wake these messages, in order."""
        for message in messages:
            wake_mod._note_channel_message(self.handovers, message)

    def poll(self, *, query_error: Exception | None = None) -> AsyncMock:
        """Run the wake's real poll task for a few ticks."""
        self.box._be(self.instance)
        self.box.mp.setattr(wake_mod, "_WAKE_ENDING", False)
        self.client.query.side_effect = query_error

        async def run() -> None:
            task = asyncio.create_task(wake_mod._poll_channel_notices(
                self.client, self.wake_id, self.handovers))
            await asyncio.sleep(0.12)
            wake_mod._WAKE_ENDING = True
            await asyncio.sleep(0.05)
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

        asyncio.run(run())
        return self.client

    def end(self) -> None:
        """The session ends: sleep, a stop, an error or a second session."""
        self.box._be(self.instance)
        wake_mod._end_channel_handovers(self.handovers)


class Box:
    """The instances of the test's tracks, acting on one project."""

    def __init__(self, root: Path, monkeypatch: pytest.MonkeyPatch):
        self.root = root
        self.mp = monkeypatch

    def _be(self, instance: int, track: str = T) -> None:
        self.mp.setenv("REFLECT_TRACK", track)
        self.mp.setenv("REFLECT_INSTANCE", str(instance))
        self.mp.setattr(wake_mod, "REFLECT_TRACK", track)
        self.mp.setattr(wake_mod, "REFLECT_INSTANCE", instance)

    def post(self, instance: int, body: str, *, channel: str = BOARD,
             heads_up: bool = False, track: str = T) -> str:
        """A post by a running wake of ``track`` instance ``instance``."""
        self._be(instance, track)
        return channels.channel_post(channel, body, heads_up=heads_up)

    def session(self, instance: int, *, wake_id: str = "wake-s",
                start_marks: dict | None = None) -> "Session":
        """One session of a wake of the instance, not yet connected."""
        return Session(self, instance, wake_id, start_marks)

    def briefing(self, instance: int, *, connect_error: Exception | None = None,
                 wake_id: str = "wake-b") -> str:
        """Build the instance's briefing, hand it to a session that
        answers it, and end the session.

        Returns the footer.  With ``connect_error`` client.connect
        raises it, as a session that could not be started does.
        """
        session = self.session(instance, wake_id=wake_id)
        if connect_error is not None:
            with pytest.raises(type(connect_error)):
                session.connect(connect_error=connect_error)
        else:
            session.connect()
            session.give(answer())
        session.end()
        return session.footer

    def poll(self, instance: int, *, query_error: Exception | None = None,
             wake_id: str = "wake-p") -> AsyncMock:
        """Run the wake's real poll task for a few ticks in a session
        whose model then answers, and end the session; return the client."""
        session = self.session(instance, wake_id=wake_id)
        session.poll(query_error=query_error)
        session.give(tool_result(), answer())
        session.end()
        return session.client

    def sleep(self, instance: int) -> str:
        """The instance's wake ends: the real mark_idle writes the time."""
        self._be(instance)
        status_mod.mark_idle(T, "slept")
        state = self.root / "agent" / "runtime" / "tracks" / T
        if instance:
            state = state / ".instances" / str(instance)
        import yaml
        return str(yaml.safe_load((state / "status.yaml").read_text())
                   ["previous_sleep_at"])

    def mark(self, instance: int, channel: str = BOARD,
             track: str = T) -> str | None:
        path = (self.root / "agent" / "channels" / channel
                / f".shown_{track}_{instance}")
        return path.read_text() if path.is_file() else None

    def log(self) -> list[dict]:
        path = self.root / "agent" / "channels" / ".notice_log.jsonl"
        if not path.is_file():
            return []
        return [json.loads(line) for line in path.read_text().splitlines()]


@pytest.fixture()
def box(project: Path, monkeypatch: pytest.MonkeyPatch) -> Box:
    return Box(project, monkeypatch)


def _confirm(collected, instance: int, wake_id: str = "wake-n") -> None:
    channels.confirm_shown(collected, T, instance, wake_id, "notice")


# a ---------------------------------------------------------------------

def test_a_board_post_reaches_every_other_instance_once(box: Box):
    for n in (1, 2, 3):
        box.briefing(n)                      # each has run a wake before
    box.post(1, "n1: starting the land", heads_up=True)

    for_2 = channels.collect_notices(T, 2)
    for_3 = channels.collect_notices(T, 3)
    for_1 = channels.collect_notices(T, 1)
    for text in (for_2.text, for_3.text):
        assert text.startswith(f"HEADS-UP on {BOARD}")
        assert "n1: starting the land" in text
    assert for_1.text == "", "the poster is not shown its own post"
    assert channels.collect_pending_notices(T, 1) is None

    _confirm(for_2, 2)
    _confirm(for_3, 3)
    assert channels.collect_notices(T, 2).text == ""
    assert channels.collect_notices(T, 3).text == ""
    # The poster's mark moves over its own post, with no log line.
    assert for_1.moves_a_mark()
    _confirm(for_1, 1)
    assert box.mark(1) == "1\n"
    assert sorted(row["instance"] for row in box.log()) == [2, 3]


# b ---------------------------------------------------------------------

def test_b_post_in_the_clock_hour_of_the_sleep_is_in_the_briefing(box: Box):
    box.briefing(2)
    slept = box.sleep(2)
    assert ":" in slept, "mark_idle writes the time with colons"
    at = box.post(1, "posted seconds after n2 slept")
    assert ":" not in at, "a post's time is written with dashes"

    footer = box.briefing(2)

    assert channels.CATCHUP_HEADING in footer
    assert "posted seconds after n2 slept" in footer


# c ---------------------------------------------------------------------

def test_c_post_between_last_poll_and_sleep_is_in_the_briefing(box: Box):
    box.briefing(2)
    box.post(1, "seen by the poll")
    client = box.poll(2)
    assert client.query.call_count == 1
    box.post(1, "made after the last poll")
    box.sleep(2)

    footer = box.briefing(2)

    assert "made after the last poll" in footer
    assert "seen by the poll" not in footer


# d ---------------------------------------------------------------------

def test_d_post_listed_in_the_briefing_is_not_in_the_first_poll(box: Box):
    box.briefing(2)
    box.sleep(2)
    box.post(1, "made while n2 slept")
    assert "made while n2 slept" in box.briefing(2)

    assert channels.collect_notices(T, 2).text == ""
    client = box.poll(2)
    client.query.assert_not_called()


# e ---------------------------------------------------------------------

def test_e_second_post_with_the_same_time_is_shown_once(
        box: Box, monkeypatch: pytest.MonkeyPatch):
    box.briefing(2)
    monkeypatch.setattr(channels, "_now_iso", lambda: "2026-12-17T17-00-19Z")
    box.post(1, "first of the second")
    first = channels.collect_notices(T, 2)
    assert "first of the second" in first.text
    _confirm(first, 2)

    box.post(3, "second of the second")
    posts = [json.loads(line) for line in
             (box.root / "agent/channels" / BOARD / "posts.jsonl")
             .read_text().splitlines()]
    assert posts[0]["at"] == posts[1]["at"]

    second = channels.collect_notices(T, 2)
    assert "second of the second" in second.text
    assert "first of the second" not in second.text
    _confirm(second, 2)
    assert channels.collect_notices(T, 2).text == ""


# f ---------------------------------------------------------------------

def test_f_failed_query_keeps_the_mark_and_logs_delivered_false(box: Box):
    box.briefing(2)
    assert box.mark(2) == "0\n"
    box.post(1, "the notice that fails")

    client = box.poll(2, query_error=RuntimeError("Stream closed"))

    assert client.query.call_count >= 2, "tried again at the next poll"
    assert box.mark(2) == "0\n"
    assert "the notice that fails" in channels.collect_notices(T, 2).text
    rows = box.log()
    assert len(rows) == 1, "one line for a run of failures on the same lines"
    assert rows[0]["delivered"] is False
    assert rows[0]["surface"] == "notice"
    assert (rows[0]["first_line"], rows[0]["last_line"]) == (1, 1)

    client = box.poll(2)                     # the session takes it now
    assert client.query.call_count == 1
    assert box.mark(2) == "1\n"
    assert [row["delivered"] for row in box.log()] == [False, True]


def test_f_failed_connect_keeps_the_mark_and_logs_delivered_false(box: Box):
    box.briefing(2)
    box.sleep(2)
    box.post(1, "owed to the next briefing")

    footer = box.briefing(2, connect_error=RuntimeError("no session"))

    assert "owed to the next briefing" in footer
    assert box.mark(2) == "0\n"
    rows = box.log()
    assert len(rows) == 1
    assert rows[0]["delivered"] is False
    assert rows[0]["surface"] == "briefing"

    assert "owed to the next briefing" in box.briefing(2)
    assert box.mark(2) == "1\n"
    assert [row["delivered"] for row in box.log()] == [False, True]


# g ---------------------------------------------------------------------

def test_g_no_mark_starts_at_the_end_of_the_file(box: Box):
    for i in range(300):
        box.post(1, f"old post {i}")
    assert box.mark(2) is None

    catchup: list = []
    blocks = build_briefing_content(T, 2, channel_catchup=catchup)
    assert "## Channel updates" not in blocks[1]["text"]
    assert "old post" not in blocks[1]["text"]
    assert box.mark(2) is None, "building a briefing writes no mark"

    assert "## Channel updates" not in box.briefing(2)
    assert box.mark(2) == "300\n"
    assert channels.collect_notices(T, 2).text == ""
    assert box.log() == []


# h ---------------------------------------------------------------------

def test_h_topic_channel_post_reaches_each_instance_of_a_member(box: Box):
    # Set up as real use is: the channel is made and the post follows,
    # with no collection by a member in between.
    box.mp.setenv("REFLECT_TRACK", "u")
    channels.channel_create("coord", "Coord", members=[T])
    topic = "topics/coord"
    box.post(0, "u: the doc is at agent/research/x.md",
             channel=topic, track="u")

    for n in (1, 2):
        got = channels.collect_notices(T, n)
        assert f"New post on {topic}" in got.text
        assert "u: the doc is at" in got.text
        _confirm(got, n)
        assert channels.collect_notices(T, n).text == ""
        assert box.mark(n, topic) == "1\n"
    assert [(row["channel"], row["instance"]) for row in box.log()] == [
        (topic, 1), (topic, 2)]


# i ---------------------------------------------------------------------

def test_i_originator_post_reaches_every_instance(box: Box):
    for n in (1, 2, 3, 4):
        box.briefing(n)
    box.sleep(4)                             # instance 4 is asleep
    channels.originator_post(BOARD, "stop and land first")

    for n in (1, 2, 3):
        client = box.poll(n)
        assert client.query.call_count == 1
        text = client.query.call_args[0][0]
        assert text.startswith(f"FROM THE ORIGINATOR on {BOARD}")
        assert channels.ORIGINATOR_WEIGHT_RULE in text
        assert "stop and land first" in text

    footer = box.briefing(4)
    assert "### From the originator" in footer
    assert "stop and land first" in footer.split(
        "### From the originator", 1)[1]
    assert channels.ORIGINATOR_WEIGHT_RULE in footer
    assert [(r["instance"], r["surface"]) for r in box.log()] == [
        (1, "notice"), (2, "notice"), (3, "notice"), (4, "briefing")]


# j ---------------------------------------------------------------------

def test_j_notice_log_has_one_line_per_hand_over_and_channel(box: Box):
    for n in (1, 2, 3):
        box.briefing(n)
    box.post(1, "a heads-up", heads_up=True)            # as in test a
    box.poll(2, wake_id="wake-2")
    box.poll(3, wake_id="wake-3")
    box.poll(1, wake_id="wake-1")
    box.sleep(2)                                         # as in test b
    box.post(1, "after n2 slept")
    box.post(3, "and one more")
    box.briefing(2, wake_id="wake-2b")

    rows = box.log()
    assert len(rows) == 3, rows   # notices to n2 and n3, n2's briefing
    for row in rows:
        assert set(row) == LOG_FIELDS
        assert row["track"] == T and row["channel"] == BOARD
        assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d-\d\d-\d\dZ", row["at"])
    by_wake = {row["wake_id"]: row for row in rows}
    assert by_wake["wake-2"] == {
        **by_wake["wake-2"], "instance": 2, "surface": "notice",
        "first_line": 1, "last_line": 1, "shown": 1, "delivered": True}
    assert by_wake["wake-3"]["instance"] == 3
    # Instance 2's briefing read lines 2 and 3 and listed both.
    assert by_wake["wake-2b"] == {
        **by_wake["wake-2b"], "instance": 2, "surface": "briefing",
        "first_line": 2, "last_line": 3, "shown": 2, "delivered": True}
    # Instance 1 was never handed its own posts: no line from wake-1.
    assert "wake-1" not in by_wake


def test_j_poster_gets_no_log_line_and_is_shown_others_posts(box: Box):
    for n in (1, 2):
        box.briefing(n)
    box.post(1, "mine")
    box.post(2, "theirs")

    client = box.poll(1, wake_id="wake-1")

    assert client.query.call_count == 1
    assert "theirs" in client.query.call_args[0][0]
    assert "mine" not in client.query.call_args[0][0]
    (row,) = box.log()
    assert (row["first_line"], row["last_line"], row["shown"]) == (1, 2, 1)


# k ---------------------------------------------------------------------

def test_k_mark_above_the_line_count_is_set_to_the_line_count(box: Box):
    box.briefing(2)
    for body in ("one", "two", "three"):
        box.post(1, body)
    box.poll(2)
    assert box.mark(2) == "3\n"
    posts = box.root / "agent" / "channels" / BOARD / "posts.jsonl"
    posts.write_text(posts.read_text().splitlines(keepends=True)[0])

    got = channels.collect_notices(T, 2)

    assert got.text == ""
    assert box.mark(2) == "3\n", "collecting writes nothing"
    _confirm(got, 2)
    assert box.mark(2) == "1\n"
    box.post(1, "after the file shrank")
    assert "after the file shrank" in channels.collect_notices(T, 2).text


def test_k_line_with_no_newline_waits_until_it_is_complete(box: Box):
    box.briefing(2)
    posts = box.root / "agent" / "channels" / BOARD / "posts.jsonl"
    line = json.dumps({"at": "2026-12-17T17-00-19Z",
                       "from": {"track": T, "instance": 1},
                       "body": "half written", "heads_up": False})
    with open(posts, "a", encoding="utf-8") as fh:
        fh.write(line[:40])

    got = channels.collect_notices(T, 2)
    assert got.text == "" and not got.moves_a_mark()
    assert "half written" not in box.briefing(2)
    assert box.mark(2) == "0\n"

    with open(posts, "a", encoding="utf-8") as fh:
        fh.write(line[40:] + "\n")
    assert "half written" in channels.collect_notices(T, 2).text


def test_k_line_that_is_not_json_is_passed_over(box: Box):
    box.briefing(2)
    posts = box.root / "agent" / "channels" / BOARD / "posts.jsonl"
    with open(posts, "a", encoding="utf-8") as fh:
        fh.write("not json at all\n\n[1, 2]\n")
    box.post(1, "a real post")

    client = box.poll(2)

    assert client.query.call_count == 1
    assert "a real post" in client.query.call_args[0][0]
    assert "not json" not in client.query.call_args[0][0]
    assert box.mark(2) == "4\n"
    (row,) = box.log()
    assert (row["first_line"], row["last_line"], row["shown"]) == (1, 4, 1)


# l ---------------------------------------------------------------------

@pytest.mark.instance
def test_l_git_ignores_the_mark_and_the_log():
    repo = Path(__file__).resolve().parents[3]
    if not (repo / ".git").exists():
        pytest.skip("not a git checkout")
    for path in ("agent/channels/live/x/.shown_x_1",
                 "agent/channels/.notice_log.jsonl"):
        done = subprocess.run(
            ["git", "check-ignore", "-q", path], cwd=repo, timeout=30)
        assert done.returncode == 0, f"git does not ignore {path}"


# m ---------------------------------------------------------------------

def test_m_briefing_does_not_list_the_readers_own_post(box: Box):
    box.briefing(1)
    box.post(1, "n1: done for now")
    box.sleep(1)

    footer = box.briefing(1)

    assert "## Channel updates" not in footer
    assert "n1: done for now" not in footer
    assert box.mark(1) == "1\n"
    assert box.log() == []


# n ---------------------------------------------------------------------

def test_n_heading_and_date_of_a_listed_post(
        box: Box, monkeypatch: pytest.MonkeyPatch):
    box.briefing(2)
    monkeypatch.setattr(channels, "_now_iso", lambda: "2026-12-17T16-52-31Z")
    box.post(1, "days old by the time it is read", heads_up=True)
    channels.originator_post(BOARD, "from the originator")

    footer = box.briefing(2)

    assert "## Channel updates (posts you have not been shown yet)" in footer
    assert "since you last slept" not in footer
    assert ('  HEADS-UP 2026-12-17 16:52:31  t #1'
            '  "days old by the time it is read"') in footer
    assert f"{BOARD}, 2026-12-17 16:52:31 UTC:" in footer


# The caps of the catch-up (M8) and a wake's second session ---------------

def test_skipped_posts_are_passed_over(box: Box):
    box.briefing(2)
    for i in range(25):
        box.post(1, f"post {i:02d}")

    footer = box.briefing(2)

    assert "20 posts  (+5 older skipped)" in footer
    assert "post 04" not in footer and "post 05" in footer
    assert box.mark(2) == "25\n"
    (row,) = box.log()
    assert (row["first_line"], row["last_line"], row["shown"]) == (1, 25, 20)
    assert "## Channel updates" not in box.briefing(2)


# The caps cut a channel's oldest posts (M18, tests cap-1 to cap-5) -------
#
# "Post k" is line k of the channel's posts.jsonl.  The reader is
# instance 2 with mark 0; the posts are by another track.

def _numbered(box: Box, count: int, heads_up=(), *, channel: str = BOARD,
              word: str = "post") -> None:
    """Posts 1 to ``count``; ``heads_up`` holds the heads-up numbers."""
    for k in range(1, count + 1):
        box.post(0, f"{word} {k:02d}", channel=channel,
                 heads_up=k in heads_up, track="other")


def _listed(footer: str, word: str = "post") -> list[tuple[int, bool]]:
    """(number, has HEADS-UP) of each listed line, in the order written."""
    found = []
    for line in footer.splitlines():
        match = re.search(rf'"{word} (\d\d)"$', line)
        if match:
            found.append((int(match.group(1)),
                          line.startswith("  HEADS-UP ")))
    return found


def _two_topics_of_20(box: Box) -> None:
    """Topic channels a-one and b-two, t a member from line 0, 20 posts."""
    box.mp.setenv("REFLECT_TRACK", "other")
    for slug, word in (("a-one", "one"), ("b-two", "two")):
        channels.channel_create(slug, slug, members=[T])
        _numbered(box, 20, channel=f"topics/{slug}", word=word)


def test_cap_1_newest_heads_up_posts_are_listed_not_skipped(box: Box):
    box.briefing(2)
    _numbered(box, 25, heads_up=range(21, 26))

    footer = box.briefing(2)

    assert f"{BOARD}: 20 posts  (+5 older skipped)" in footer
    listed = _listed(footer)
    assert sorted(k for k, _ in listed) == list(range(6, 26))
    assert listed[:5] == [(k, True) for k in range(21, 26)]
    assert listed[5:] == [(k, False) for k in range(6, 21)]


def test_cap_2_old_heads_up_post_gets_no_place_ahead_of_newer(box: Box):
    box.briefing(2)
    _numbered(box, 25, heads_up=range(1, 6))

    footer = box.briefing(2)

    assert f"{BOARD}: 20 posts  (+5 older skipped)" in footer
    assert _listed(footer) == [(k, False) for k in range(6, 26)]
    assert "HEADS-UP" not in footer


def test_cap_3_listed_posts_are_heads_up_first_then_routine(box: Box):
    box.briefing(2)
    _numbered(box, 30, heads_up=range(2, 31, 2))

    footer = box.briefing(2)

    assert f"{BOARD}: 20 posts  (+10 older skipped)" in footer
    assert _listed(footer) == (
        [(k, True) for k in range(12, 31, 2)]
        + [(k, False) for k in range(11, 30, 2)])


def test_cap_4_cap_of_50_cuts_the_boards_oldest_posts(box: Box):
    box.briefing(2)
    _numbered(box, 20, heads_up=range(11, 21), word="board")
    _two_topics_of_20(box)

    footer = box.briefing(2)

    assert f"{BOARD}: 10 posts  (+10 older skipped)" in footer
    assert _listed(footer, "board") == [(k, True) for k in range(11, 21)]
    assert "topics/a-one: 20 posts\n" in footer
    assert "topics/b-two: 20 posts\n" in footer + "\n"
    assert _listed(footer, "one") == [(k, False) for k in range(1, 21)]
    assert _listed(footer, "two") == [(k, False) for k in range(1, 21)]


def test_cap_5_both_caps_cut_the_boards_oldest_posts(box: Box):
    box.briefing(2)
    _numbered(box, 30, word="board")
    _two_topics_of_20(box)

    footer = box.briefing(2)

    assert f"{BOARD}: 10 posts  (+20 older skipped)" in footer
    assert _listed(footer, "board") == [(k, False) for k in range(21, 31)]
    assert len(_listed(footer, "one")) == 20
    assert len(_listed(footer, "two")) == 20


def test_second_session_of_a_wake_is_shown_what_the_first_was(box: Box):
    box.briefing(2)
    box.sleep(2)
    box.post(1, "made while n2 slept")
    first = box.session(2, wake_id="wake-r")
    first.connect()
    read_from = first.read_from
    assert read_from == {BOARD: 0}
    first.give(answer())
    box.post(3, "a notice in the first session")
    first.poll()
    first.give(tool_result(), answer())
    first.end()
    assert box.mark(2) == "2\n"

    # The wake starts a second session: it remembers nothing.
    retry = build_briefing_content(T, 2, channel_start_marks=read_from)
    assert "made while n2 slept" in retry[1]["text"]
    assert "a notice in the first session" in retry[1]["text"]
    # The next wake's briefing lists neither.
    assert "## Channel updates" not in box.briefing(2)


def test_building_a_briefing_and_collecting_write_nothing(box: Box):
    box.briefing(2)
    box.post(1, "owed")
    channels_dir = box.root / "agent" / "channels"

    def tree() -> dict:
        return {str(p): p.read_bytes()
                for p in sorted(channels_dir.rglob("*")) if p.is_file()}

    before = tree()
    build_briefing_content(T, 2)
    build_briefing_content(T, 2, channel_catchup=[])
    channels.collect_notices(T, 2)
    channels.collect_pending_notices(T, 2)
    channels.collect_catchup(T, 2)
    assert tree() == before


# o, p, q: a topic channel with no mark starts where its track joined ------

def _meta(box: Box, slug: str) -> dict:
    import yaml
    return yaml.safe_load(
        (box.root / "agent" / "channels" / "topics" / slug / "meta.yaml")
        .read_text())


def test_o_first_post_on_a_new_topic_channel_reaches_its_members(box: Box):
    box.briefing(1)
    box.briefing(2)
    box.sleep(2)                             # instance 2 is asleep
    box.mp.setenv("REFLECT_TRACK", "maker")
    channels.channel_create("handoff", "Handoff", members=[T])
    topic = "topics/handoff"
    assert _meta(box, "handoff")["member_from"] == {"maker": 0, T: 0}
    box.post(0, "maker: the worktree is yours", channel=topic, track="maker")

    client = box.poll(1)                     # running: its first poll
    assert client.query.call_count == 1
    assert "maker: the worktree is yours" in client.query.call_args[0][0]
    assert box.mark(1, topic) == "1\n"

    footer = box.briefing(2)                 # asleep: its next briefing
    assert "maker: the worktree is yours" in footer
    assert box.mark(2, topic) == "1\n"
    # The maker's own instance is not shown its post.
    assert channels.collect_notices("maker", 0).text == ""


def test_p_join_starts_at_the_line_count_of_the_join(box: Box):
    box.mp.setenv("REFLECT_TRACK", "maker")
    channels.channel_create("sprint", "Sprint")
    topic = "topics/sprint"
    for i in range(5):
        box.post(0, f"before the join {i}", channel=topic, track="maker")
    channels.channel_members(topic, "join", track=T)
    assert _meta(box, "sprint")["member_from"][T] == 5
    box.post(0, "the sixth", channel=topic, track="maker")

    got = channels.collect_notices(T, 1)
    assert "the sixth" in got.text
    assert "before the join" not in got.text
    _confirm(got, 1)
    assert box.mark(1, topic) == "6\n"
    # A join by a member changes nothing.
    channels.channel_members(topic, "join", track=T)
    assert _meta(box, "sprint")["member_from"][T] == 5

    channels.channel_members(topic, "leave", track=T)
    box.post(0, "while t was away 1", channel=topic, track="maker")
    box.post(0, "while t was away 2", channel=topic, track="maker")
    channels.channel_members(topic, "join", track=T)
    assert _meta(box, "sprint")["member_from"][T] == 8

    for n in (1, 3):                         # one with a mark, one with none
        again = channels.collect_notices(T, n)
        assert again.text == ""
        _confirm(again, n)
        assert box.mark(n, topic) == "8\n"
    assert "while t was away" not in box.briefing(1)
    box.post(0, "after the second join", channel=topic, track="maker")
    assert "after the second join" in channels.collect_notices(T, 1).text
    assert "after the second join" in channels.collect_notices(T, 3).text


def test_q_topic_meta_with_no_member_from_starts_at_the_end(box: Box):
    import yaml
    box.mp.setenv("REFLECT_TRACK", "maker")
    channels.channel_create("older", "Older", members=[T])
    topic = "topics/older"
    meta_path = box.root / "agent" / "channels" / topic / "meta.yaml"
    meta = yaml.safe_load(meta_path.read_text())
    del meta["member_from"]                  # a channel made before M11
    meta_path.write_text(yaml.safe_dump(meta))
    for i in range(3):
        box.post(0, f"old topic post {i}", channel=topic, track="maker")

    got = channels.collect_notices(T, 1)
    assert got.text == ""
    assert box.mark(1, topic) is None
    _confirm(got, 1)
    assert box.mark(1, topic) == "3\n"
    assert "old topic post" not in box.briefing(2)
    assert box.mark(2, topic) == "3\n"
    assert box.log() == []


# r to y: the mark moves when the model has answered (rules M14 to M17) --

def _owed_post(box: Box, instance: int = 2, body: str = "owed to n2") -> None:
    """The instance has a mark, sleeps, and another instance posts."""
    box.briefing(instance)
    box.sleep(instance)
    box.post(1, body)


def _answered_session(box: Box, instance: int = 2,
                      wake_id: str = "wake-s") -> Session:
    """A session of the instance whose briefing the model answered."""
    box.briefing(instance)                   # it has a mark
    session = box.session(instance, wake_id=wake_id)
    session.connect()
    session.give(answer())
    return session


def test_r_refused_wake_keeps_the_mark_and_is_owed_the_post(box: Box):
    _owed_post(box)
    session = box.session(2, wake_id="wake-refused")
    assert "owed to n2" in session.connect()          # client.connect returned
    session.give(*refused())
    session.end()

    assert box.mark(2) == "0\n"
    rows = box.log()
    assert [(r["surface"], r["delivered"], r["wake_id"]) for r in rows] == [
        ("briefing", False, "wake-refused")]
    assert set(rows[0]) == LOG_FIELDS
    assert "owed to n2" in box.briefing(2)            # the next briefing lists it


def test_s_briefing_mark_moves_at_the_first_answer_not_at_connect(box: Box):
    _owed_post(box)
    session = box.session(2, wake_id="wake-ok")
    session.connect()
    assert box.mark(2) == "0\n", "client.connect returned: no mark yet"
    assert box.log() == []
    box.post(3, "made after the briefing was built")

    session.give(answer())
    assert box.mark(2) == "1\n", "the line count the briefing read"
    rows = box.log()
    assert [(r["surface"], r["delivered"]) for r in rows] == [("briefing", True)]
    assert (rows[0]["first_line"], rows[0]["last_line"]) == (1, 1)

    client = session.poll()
    assert client.query.call_count == 1
    text = client.query.call_args[0][0]
    assert "made after the briefing was built" in text
    assert "owed to n2" not in text, "the briefing listed it"


def test_t_notice_mark_moves_after_a_tool_result_and_an_answer(box: Box):
    session = _answered_session(box)
    box.post(1, "a notice for n2")
    client = session.poll()
    assert client.query.call_count == 1               # client.query returned
    assert box.mark(2) == "0\n"
    assert box.log() == []

    session.poll()
    session.poll()
    assert client.query.call_count == 1, "one session is handed a post once"
    assert box.mark(2) == "0\n"

    session.give(tool_result())
    assert box.mark(2) == "0\n", "the request with the notice is not answered yet"
    session.give(answer())
    assert box.mark(2) == "1\n"
    assert [(r["surface"], r["delivered"]) for r in box.log()] == [("notice", True)]


def test_u_notice_handed_over_during_the_last_request_is_not_read(box: Box):
    session = _answered_session(box)
    box.post(1, "queued while the model wrote its sleep call")
    session.poll()
    # The answer that was already being written, then the sleep tool's
    # result, and the session ends.
    session.give(answer(), tool_result())
    session.end()

    assert box.mark(2) == "0\n"
    assert [(r["surface"], r["delivered"]) for r in box.log()] == [("notice", False)]
    assert "queued while the model wrote its sleep call" in box.briefing(2)


def test_v_two_notices_are_answered_by_one_request(box: Box):
    session = _answered_session(box)
    box.post(1, "the first post")
    session.poll()
    box.post(3, "the second post")
    client = session.poll()
    assert client.query.call_count == 2
    assert "the second post" in client.query.call_args[0][0]
    assert "the first post" not in client.query.call_args[0][0]
    assert box.mark(2) == "0\n"

    session.give(tool_result(), answer())
    assert box.mark(2) == "2\n"
    rows = box.log()
    assert [(r["surface"], r["delivered"]) for r in rows] == [
        ("notice", True), ("notice", True)]
    assert [(r["first_line"], r["last_line"]) for r in rows] == [(1, 1), (2, 2)]


def test_w_own_post_does_not_move_the_mark_past_a_waiting_notice(box: Box):
    session = _answered_session(box)
    box.post(1, "from another instance")
    session.poll()                                    # waits for its answer
    box.post(2, "the reader's own post")
    client = session.poll()
    assert client.query.call_count == 1
    assert box.mark(2) == "0\n", "not past the line that waits"
    session.end()                                     # unanswered

    assert box.mark(2) == "0\n"
    nxt = box.session(2, wake_id="wake-next")
    footer = nxt.connect()
    assert "from another instance" in footer
    assert "the reader's own post" not in footer
    nxt.give(answer())
    assert box.mark(2) == "2\n"


def test_w_own_post_moves_with_the_notice_when_it_is_answered(box: Box):
    session = _answered_session(box)
    box.post(1, "from another instance")
    session.poll()
    box.post(2, "the reader's own post")
    session.poll()
    assert box.mark(2) == "0\n"
    session.give(tool_result(), answer())
    assert box.mark(2) == "2\n", "over the notice and the own post after it"
    assert [(r["first_line"], r["last_line"]) for r in box.log()] == [(1, 1)]


def test_x_query_that_raises_keeps_the_mark_and_is_tried_again(box: Box):
    session = _answered_session(box)
    box.post(1, "the query raises")
    client = session.poll(query_error=RuntimeError("Stream closed"))
    assert client.query.call_count >= 2
    assert box.mark(2) == "0\n"
    assert [(r["surface"], r["delivered"]) for r in box.log()] == [("notice", False)]

    client.query.reset_mock()
    session.poll()                                    # the call works now
    assert client.query.call_count == 1
    assert "the query raises" in client.query.call_args[0][0]


def test_y_second_session_is_owed_what_the_first_did_not_answer(box: Box):
    box.briefing(2)
    first = box.session(2, wake_id="wake-two")
    first.connect()
    first.give(answer())
    box.post(1, "handed over, not answered")
    first.poll()
    first.end()                                       # a second session starts
    assert [(r["surface"], r["delivered"]) for r in box.log()] == [("notice", False)]
    assert box.mark(2) == "0\n"

    second = box.session(2, wake_id="wake-two", start_marks=first.read_from)
    assert "handed over, not answered" in second.connect()
    assert box.mark(2) == "0\n"
    second.give(answer())
    assert box.mark(2) == "1\n"
    assert [(r["surface"], r["delivered"]) for r in box.log()] == [
        ("notice", False), ("briefing", True)]


# What counts as an answer (readback assumptions A and B) ----------------

def test_sdk_made_and_subagent_messages_are_not_answers(box: Box):
    _owed_post(box)
    session = box.session(2)
    session.connect()
    made = AssistantMessage(content=[TextBlock(text="No response requested.")],
                            model="<synthetic>")
    sub = AssistantMessage(content=[TextBlock(text="a subagent")],
                           model="claude-test", parent_tool_use_id="toolu_9")
    session.give(made, sub)
    assert box.mark(2) == "0\n"
    session.give(answer())
    assert box.mark(2) == "1\n"

    box.post(1, "a notice")
    session.poll()
    sub_result = UserMessage(
        content=[ToolResultBlock(tool_use_id="toolu_8", content="x")],
        parent_tool_use_id="toolu_9")
    session.give(sub_result, answer())
    assert box.mark(2) == "1\n", "a subagent's tool result ends no main tool call"
    session.give(turn_end(), answer())
    assert box.mark(2) == "2\n", "a result message ends a turn"


# z, za: amendment 1011c23d, rules M19 and M20 ---------------------------

def _board_and_topic(box: Box) -> str:
    """Three board posts by instance 1 and one topic post by track u,
    with instance 2 having no mark on the board."""
    for i in range(3):
        box.post(1, f"board line {i + 1}")
    box.mp.setenv("REFLECT_TRACK", "u")
    channels.channel_create("mixed", "Mixed", members=[T])
    box.post(0, "u: the topic post", channel="topics/mixed", track="u")
    return "topics/mixed"


def test_z_channel_with_nothing_to_show_moves_at_once_beside_text(box: Box):
    topic = _board_and_topic(box)
    assert box.mark(2) is None

    session = box.session(2, wake_id="wake-z")
    footer = session.connect()                        # client.connect returned
    assert "u: the topic post" in footer and "board line" not in footer
    assert box.mark(2) == "3\n", "the board had nothing to show: at once"
    assert box.mark(2, topic) is None, "the topic's text waits for its answer"
    assert box.log() == []

    session.give(*refused())
    session.end()
    rows = box.log()
    assert [(r["surface"], r["channel"], r["delivered"]) for r in rows] == [
        ("briefing", topic, False)]
    assert box.mark(2) == "3\n" and box.mark(2, topic) is None

    box.post(1, "board line 4")
    nxt = box.briefing(2)
    assert "u: the topic post" in nxt
    assert "board line 4" in nxt
    assert "board line 3" not in nxt


def test_z_mark_above_the_line_count_is_set_at_once_beside_text(box: Box):
    topic = _board_and_topic(box)
    board = box.root / "agent" / "channels" / "live" / T
    (board / f".shown_{T}_2").write_text("9\n")

    session = box.session(2, wake_id="wake-z9")
    session.connect()
    assert box.mark(2) == "3\n"
    assert box.mark(2, topic) is None
    assert box.log() == []


def test_z_settling_does_not_move_a_passed_over_mark_back(box: Box):
    """M19, last sentence: the board's mark moved at once and moved
    again while the topic notice waited; the answer leaves it there."""
    topic = _board_and_topic(box)
    session = box.session(2, wake_id="wake-zb")
    session.connect()                                 # board 3, topic waits
    box.post(2, "the reader's own board post")
    session.poll()
    assert box.mark(2) == "4\n", "own post on a channel with nothing waiting"
    session.give(answer())                            # settles the briefing
    assert box.mark(2) == "4\n"
    assert box.mark(2, topic) == "1\n"


def test_za_mark_bookkeeping_never_raises_into_the_wake(
    box: Box, monkeypatch: pytest.MonkeyPatch
):
    box.briefing(2)
    box.briefing(3)
    box.sleep(2)
    box.sleep(3)
    box.post(1, "owed to n2 and n3")
    session = box.session(2, wake_id="wake-za")
    session.connect()
    other = box.session(3, wake_id="wake-za3")
    other.connect()
    assert session.handovers.waiting() == 1
    assert other.handovers.waiting() == 1

    def boom(*args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(channels, "confirm_shown", boom)
    # An assistant message that answers a waiting briefing: no exception.
    session.give(answer())
    box.post(1, "a notice")
    session.poll()
    session.give(tool_result(), answer())
    session.end()                                     # no exception
    # The end of a session whose briefing still waits: no exception.
    other.end()
    assert box.log() == []

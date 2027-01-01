# @scry.entry
# id: code.test-channels~e3f2a1b4
# kind: code
# status: active
# weight: 0.85
# tags: ["scope:reflect", "reflect", "topic:channels", "channels",
#        "topic:tests", "tests", "channel_post", "channel_read",
#        "channel_create", "collect_pending_notices", "collect_catchup",
#        "shown-mark",
#        "live-board", "topic-channel", "notice-injection", "pytest"]
# summary: >
#   Unit tests for channels v2 (design.track-channels-v2~a528b513).
#   Covers channel_post (body size limit, sender from env, fcntl lock),
#   channel_read (since filter, limit cap, empty file), channel_create
#   (slug validation, member seeding, duplicate error), channel_close
#   and channel_members, provision_live_board (creates board, idempotent,
#   creates parent dirs), create_track auto-provision (live board
#   created, failure does not break create_track),
#   collect_pending_notices (no channels, single new
#   post, notice formatting, heads-up own notice, merge routine posts,
#   a reader with no shown mark is shown nothing, collecting does not
#   move the mark, the mark moves after the hand-over, closed topic
#   channels skipped),
#   collect_catchup (no channels, no new posts, new post in
#   section with its date, heads-up before routine, per-channel cap 20,
#   total cap 50, a post at the mark is not listed, missing channels
#   root),
#   auto_close_idle_channels (no topics dir, already-closed skipped,
#   no-posts not closed, one-wake not enough, two-wakes closes,
#   all-members must qualify, new-post resets counts, member-without-
#   wake-ts blocks close, iso_to_unix round-trip, state file written).
#   Also: channel-post test, channel-read test, collect-pending-notices
#   test, collect-catchup test, shown mark, channel-merge-
#   rules, heads-up flag test, briefing catch-up C3 test,
#   auto-close idle channels, wake count tracking, C2 test.
# rationale: >
#   collect_pending_notices is a pure function called from wake.py
#   asyncio polling task; collect_catchup is called from
#   briefing.py. Without tests, a subtle off-by-one or merge regression
#   could silently deliver duplicate or missing notices.
# applies: >
#   building channels v2, changing channels.py, debugging notice
#   delivery, checking that the shown mark moves, verifying merge rules,
#   briefing catch-up C3
# seeded_questions:
#   - "channels unit tests"
#   - "collect_pending_notices test"
#   - "collect_catchup test"
#   - "notice merge test"
#   - "channel_post size limit test"
#   - "briefing channel updates test"
# @scry.entry.end

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path
from unittest import mock

import pytest


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture()
def channels_tree(tmp_path: Path, monkeypatch):
    """Set up a minimal channels + tracks directory tree and patch root resolution."""
    channels_root = tmp_path / "agent" / "channels"
    tracks_root = tmp_path / "agent" / "runtime" / "tracks"
    channels_root.mkdir(parents=True)
    (channels_root / "live").mkdir()
    (channels_root / "topics").mkdir()
    tracks_root.mkdir(parents=True)

    # Patch resolve_project_root so channels.py uses our tmp tree.
    import agent.lib.channels as channels_mod
    monkeypatch.setattr(
        "agent.lib.channels.resolve_project_root", lambda: tmp_path
    )
    # Ensure REFLECT_TRACK / REFLECT_INSTANCE are set to something predictable.
    monkeypatch.setenv("REFLECT_TRACK", "test-track")
    monkeypatch.setenv("REFLECT_INSTANCE", "1")

    return tmp_path


def _make_live_board(root: Path, track: str) -> Path:
    board = root / "agent" / "channels" / "live" / track
    board.mkdir(parents=True, exist_ok=True)
    posts = board / "posts.jsonl"
    if not posts.exists():
        posts.touch()
    return board


def _append_post(board_or_posts: Path, at: str, body: str, track: str = "other",
                 instance: int = 1, heads_up: bool = False):
    if board_or_posts.is_dir():
        posts_file = board_or_posts / "posts.jsonl"
    else:
        posts_file = board_or_posts
    record = {
        "at": at,
        "from": {"track": track, "instance": instance},
        "body": body,
        "heads_up": heads_up,
    }
    with open(posts_file, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record) + "\n")


# ── channel_post ──────────────────────────────────────────────────────────────

class TestChannelPost:
    def test_post_creates_jsonl_line(self, channels_tree):
        from agent.lib.channels import channel_post
        board = _make_live_board(channels_tree, "test-track")
        at = channel_post("live/test-track", "hello world")
        posts_file = board / "posts.jsonl"
        lines = [json.loads(l) for l in posts_file.read_text().splitlines() if l.strip()]
        assert len(lines) == 1
        assert lines[0]["body"] == "hello world"
        assert lines[0]["at"] == at
        assert lines[0]["heads_up"] is False

    def test_post_body_too_large(self, channels_tree):
        from agent.lib.channels import channel_post
        _make_live_board(channels_tree, "test-track")
        with pytest.raises(ValueError, match="too large"):
            channel_post("live/test-track", "x" * 2049)

    def test_post_nonexistent_channel(self, channels_tree):
        from agent.lib.channels import channel_post
        with pytest.raises(ValueError, match="does not exist"):
            channel_post("live/no-such-track", "hi")

    def test_post_heads_up_flag(self, channels_tree):
        from agent.lib.channels import channel_post
        board = _make_live_board(channels_tree, "test-track")
        channel_post("live/test-track", "urgent", heads_up=True)
        lines = [json.loads(l) for l in (board / "posts.jsonl").read_text().splitlines() if l.strip()]
        assert lines[0]["heads_up"] is True

    def test_invalid_channel_id(self, channels_tree):
        from agent.lib.channels import channel_post
        with pytest.raises(ValueError, match="Invalid channel_id"):
            channel_post("bad/format/here", "hi")


# ── channel_read ──────────────────────────────────────────────────────────────

class TestChannelRead:
    def test_read_empty(self, channels_tree):
        from agent.lib.channels import channel_read
        _make_live_board(channels_tree, "test-track")
        assert channel_read("live/test-track") == []

    def test_read_all_posts(self, channels_tree):
        from agent.lib.channels import channel_read
        board = _make_live_board(channels_tree, "test-track")
        _append_post(board, "2026-12-12T07-00-00Z", "first")
        _append_post(board, "2026-12-12T07-01-00Z", "second")
        posts = channel_read("live/test-track")
        assert len(posts) == 2

    def test_read_since_filter(self, channels_tree):
        from agent.lib.channels import channel_read
        board = _make_live_board(channels_tree, "test-track")
        _append_post(board, "2026-12-12T07-00-00Z", "old")
        _append_post(board, "2026-12-12T07-02-00Z", "new")
        posts = channel_read("live/test-track", since="2026-12-12T07-01-00Z")
        assert len(posts) == 1
        assert posts[0]["body"] == "new"

    def test_read_limit(self, channels_tree):
        from agent.lib.channels import channel_read
        board = _make_live_board(channels_tree, "test-track")
        for i in range(10):
            _append_post(board, f"2026-12-12T07-{i:02d}-00Z", f"post {i}")
        posts = channel_read("live/test-track", limit=3)
        assert len(posts) == 3
        # Should return the most recent
        assert posts[-1]["body"] == "post 9"

    def test_read_limit_capped_at_100(self, channels_tree):
        from agent.lib.channels import channel_read
        board = _make_live_board(channels_tree, "test-track")
        for i in range(5):
            _append_post(board, f"2026-12-12T07-{i:02d}-00Z", f"post {i}")
        # limit=200 should be capped to 100 max, return all 5
        posts = channel_read("live/test-track", limit=200)
        assert len(posts) == 5


# ── channel_create ────────────────────────────────────────────────────────────

class TestChannelCreate:
    def test_create_topic_channel(self, channels_tree):
        from agent.lib.channels import channel_create
        channel_id = channel_create("my-topic", "My Topic", members=["iris-worker"])
        assert channel_id == "topics/my-topic"
        meta_path = channels_tree / "agent" / "channels" / "topics" / "my-topic" / "meta.yaml"
        assert meta_path.is_file()
        import yaml
        meta = yaml.safe_load(meta_path.read_text())
        assert meta["slug"] == "my-topic"
        assert "test-track" in meta["members"]  # creator auto-added
        assert "iris-worker" in meta["members"]

    def test_create_duplicate_raises(self, channels_tree):
        from agent.lib.channels import channel_create
        channel_create("dup-topic", "Dup")
        with pytest.raises(ValueError, match="already exists"):
            channel_create("dup-topic", "Dup Again")

    def test_create_invalid_slug(self, channels_tree):
        from agent.lib.channels import channel_create
        with pytest.raises(ValueError, match="Invalid slug"):
            channel_create("bad/slug", "Bad")

    def test_create_with_purpose(self, channels_tree):
        from agent.lib.channels import channel_create
        import yaml
        channel_create(
            "coord-sprint",
            "Coordinate Sprint",
            purpose="coordinate worktree handoff for iris-v2",
        )
        meta_path = (
            channels_tree / "agent" / "channels" / "topics" / "coord-sprint" / "meta.yaml"
        )
        meta = yaml.safe_load(meta_path.read_text())
        assert meta["purpose"] == "coordinate worktree handoff for iris-v2"

    def test_create_without_purpose_defaults_empty(self, channels_tree):
        from agent.lib.channels import channel_create
        import yaml
        channel_create("no-purpose", "No Purpose")
        meta_path = (
            channels_tree / "agent" / "channels" / "topics" / "no-purpose" / "meta.yaml"
        )
        meta = yaml.safe_load(meta_path.read_text())
        assert meta["purpose"] == ""


# ── channel_close / channel_members ──────────────────────────────────────────

class TestChannelClose:
    def test_close_and_reopen(self, channels_tree):
        from agent.lib.channels import channel_create, channel_close
        channel_create("closeable", "Closeable")
        result = channel_close("topics/closeable")
        assert result["ok"] is True
        assert result.get("closed_at")
        # Reopen
        result2 = channel_close("topics/closeable", action="reopen")
        assert result2["ok"] is True
        assert result2.get("reopened") is True

    def test_close_live_board_fails(self, channels_tree):
        from agent.lib.channels import channel_close
        result = channel_close("live/test-track")
        assert result["ok"] is False


class TestChannelMembers:
    def test_list_topic_members(self, channels_tree):
        from agent.lib.channels import channel_create, channel_members
        channel_create("member-test", "Member Test", members=["iris-worker"])
        result = channel_members("topics/member-test")
        assert result["ok"] is True
        assert "iris-worker" in result["members"]

    def test_join_and_leave(self, channels_tree):
        from agent.lib.channels import channel_create, channel_members
        channel_create("join-test", "Join Test")
        # Join a new track
        channel_members("topics/join-test", action="join",
                        track="new-track")
        result = channel_members("topics/join-test")
        assert "new-track" in result["members"]
        # Leave
        channel_members("topics/join-test", action="leave",
                        track="new-track")
        result2 = channel_members("topics/join-test")
        assert "new-track" not in result2["members"]

    def test_live_board_list(self, channels_tree):
        from agent.lib.channels import channel_members
        result = channel_members("live/test-track")
        assert result["ok"] is True
        assert "test-track" in result["members"]


# ── collect_pending_notices ───────────────────────────────────────────────────

def _give_marks(track: str = "test-track", instance: int = 1) -> None:
    """Give the reader its shown marks at the current end of each channel.

    A reader with no mark starts at the end of the file, so a test makes
    the channel, calls this, and then appends the posts it wants shown.
    Uses the real functions: a collection, confirmed.
    """
    from agent.lib.channels import collect_notices, confirm_shown
    confirm_shown(collect_notices(track, instance), track, instance,
                  "wake-test", "notice")


def _confirm_notice(track: str = "test-track", instance: int = 1) -> None:
    """The wake handed the pending notice to its session."""
    _give_marks(track, instance)


class TestCollectPendingNotices:
    def test_no_channels_returns_none(self, channels_tree):
        from agent.lib.channels import collect_pending_notices
        # No live board exists
        result = collect_pending_notices("test-track", 1)
        assert result is None

    def test_empty_board_returns_none(self, channels_tree):
        from agent.lib.channels import collect_pending_notices
        _make_live_board(channels_tree, "test-track")
        result = collect_pending_notices("test-track", 1)
        assert result is None

    def test_single_new_post_returns_notice(self, channels_tree):
        from agent.lib.channels import collect_pending_notices
        board = _make_live_board(channels_tree, "test-track")
        _give_marks()
        _append_post(board, "2026-12-12T07-01-00Z", "Hello from other")
        notice = collect_pending_notices("test-track", 1)
        assert notice is not None
        assert "New post on live/test-track" in notice
        assert "Hello from other" in notice

    def test_reader_with_no_mark_is_shown_nothing(self, channels_tree):
        from agent.lib.channels import collect_pending_notices
        board = _make_live_board(channels_tree, "test-track")
        _append_post(board, "2026-12-12T07-01-00Z", "before the first wake")
        assert collect_pending_notices("test-track", 1) is None

    def test_collecting_does_not_move_the_mark(self, channels_tree):
        from agent.lib.channels import collect_pending_notices
        board = _make_live_board(channels_tree, "test-track")
        _give_marks()
        _append_post(board, "2026-12-12T07-01-00Z", "Post A")
        notice1 = collect_pending_notices("test-track", 1)
        assert notice1 is not None
        # Not handed over yet: the same post is owed again.
        assert collect_pending_notices("test-track", 1) == notice1

    def test_mark_moves_after_the_hand_over(self, channels_tree):
        from agent.lib.channels import collect_pending_notices
        board = _make_live_board(channels_tree, "test-track")
        _give_marks()
        _append_post(board, "2026-12-12T07-01-00Z", "Post A")
        assert collect_pending_notices("test-track", 1) is not None
        _confirm_notice()
        # Post A is now below the mark
        assert collect_pending_notices("test-track", 1) is None

    def test_new_post_after_the_mark_delivered(self, channels_tree):
        from agent.lib.channels import collect_pending_notices
        board = _make_live_board(channels_tree, "test-track")
        _give_marks()
        _append_post(board, "2026-12-12T07-01-00Z", "Post A")
        _confirm_notice()  # the mark moves past A
        _append_post(board, "2026-12-12T07-02-00Z", "Post B")
        notice = collect_pending_notices("test-track", 1)
        assert notice is not None
        assert "Post B" in notice
        assert "Post A" not in notice

    def test_heads_up_gets_own_notice(self, channels_tree):
        from agent.lib.channels import collect_pending_notices
        board = _make_live_board(channels_tree, "test-track")
        _give_marks()
        _append_post(board, "2026-12-12T07-01-00Z", "Urgent!", heads_up=True)
        notice = collect_pending_notices("test-track", 1)
        assert notice is not None
        assert "HEADS-UP" in notice
        assert "Urgent!" in notice

    def test_routine_posts_merged(self, channels_tree):
        from agent.lib.channels import collect_pending_notices
        board = _make_live_board(channels_tree, "test-track")
        _give_marks()
        _append_post(board, "2026-12-12T07-01-00Z", "First")
        _append_post(board, "2026-12-12T07-02-00Z", "Second")
        _append_post(board, "2026-12-12T07-03-00Z", "Third")
        notice = collect_pending_notices("test-track", 1)
        assert notice is not None
        # Should be ONE notice mentioning 3 posts (merged), not 3 separate notices
        assert "3 new posts" in notice
        # Should NOT have "HEADS-UP" (none flagged)
        assert "HEADS-UP" not in notice

    def test_closed_topic_channel_skipped(self, channels_tree):
        from agent.lib.channels import collect_pending_notices, channel_create, channel_close
        # Create a topic channel and add test-track as member
        channel_create("closed-test", "Closed Test", members=["test-track"])
        _give_marks()
        # Add a post to it
        topic_dir = channels_tree / "agent" / "channels" / "topics" / "closed-test"
        _append_post(topic_dir, "2026-12-12T07-01-00Z", "Closed post")
        assert collect_pending_notices("test-track", 1) is not None
        # Close the channel
        channel_close("topics/closed-test")
        # No live board for this track, and topic channel is closed
        result = collect_pending_notices("test-track", 1)
        # No live board exists for test-track → None (closed topic skipped)
        assert result is None

    def test_topic_channel_post_delivered(self, channels_tree):
        from agent.lib.channels import collect_pending_notices, channel_create
        # Create topic channel with test-track as member
        channel_create("open-topic", "Open Topic", members=["test-track"])
        _give_marks()
        topic_dir = channels_tree / "agent" / "channels" / "topics" / "open-topic"
        _append_post(topic_dir, "2026-12-12T07-01-00Z", "Topic post")
        notice = collect_pending_notices("test-track", 1)
        assert notice is not None
        assert "topics/open-topic" in notice
        assert "Topic post" in notice

    def test_preview_truncated_at_120(self, channels_tree):
        from agent.lib.channels import collect_pending_notices
        board = _make_live_board(channels_tree, "test-track")
        _give_marks()
        long_body = "a" * 200
        _append_post(board, "2026-12-12T07-01-00Z", long_body)
        notice = collect_pending_notices("test-track", 1)
        assert notice is not None
        assert "…" in notice  # truncation marker present


# ── collect_catchup ───────────────────────────────────────────────────────────

class TestCollectCatchup:
    """Tests for the briefing catch-up surface (C3).

    The catch-up reads from the reader's shown mark; the cases with
    several instances, a sleep time and the hand-over to the session are
    in test_channel_shown_mark.py.
    """

    def test_no_channels_returns_empty(self, channels_tree):
        from agent.lib.channels import collect_catchup
        assert collect_catchup("test-track", 1).text == ""

    def test_no_new_posts_returns_empty(self, channels_tree):
        from agent.lib.channels import collect_catchup
        board = _make_live_board(channels_tree, "test-track")
        # Post made before the reader's mark was set
        _append_post(board, "2026-12-12T06-59-00Z", "old post")
        _give_marks()
        assert collect_catchup("test-track", 1).text == ""

    def test_new_post_appears_in_section(self, channels_tree):
        from agent.lib.channels import collect_catchup
        board = _make_live_board(channels_tree, "test-track")
        _give_marks()
        _append_post(board, "2026-12-12T07-01-00Z", "new content after sleep")
        result = collect_catchup("test-track", 1).text
        assert "## Channel updates" in result
        assert "live/test-track" in result
        assert "new content after sleep" in result
        assert "2026-12-12 07:01:00" in result

    def test_headsup_listed_before_routine(self, channels_tree):
        from agent.lib.channels import collect_catchup
        board = _make_live_board(channels_tree, "test-track")
        _give_marks()
        _append_post(board, "2026-12-12T07-01-00Z", "routine post")
        _append_post(board, "2026-12-12T07-02-00Z", "urgent post", heads_up=True)
        result = collect_catchup("test-track", 1).text
        assert result != ""
        # Heads-up post should appear before routine post
        hu_idx = result.find("urgent post")
        routine_idx = result.find("routine post")
        assert hu_idx < routine_idx, "heads-up should come before routine"

    def test_per_channel_cap_20(self, channels_tree):
        from agent.lib.channels import collect_catchup
        board = _make_live_board(channels_tree, "test-track")
        _give_marks()
        # Post 25 messages
        for i in range(25):
            _append_post(board, f"2026-12-12T07-{i:02d}-00Z", f"post {i}")
        collected = collect_catchup("test-track", 1)
        assert "## Channel updates" in collected.text
        # Should note 5 were skipped
        assert "+5 older skipped" in collected.text
        assert collected.channels[0].shown == 20

    def test_total_cap_50_trims_the_first_channels(self, channels_tree):
        from agent.lib.channels import collect_catchup, channel_create
        board = _make_live_board(channels_tree, "test-track")
        for slug in ("a-one", "b-two"):
            channel_create(slug, slug, members=["test-track"])
        _give_marks()
        topics = channels_tree / "agent" / "channels" / "topics"
        for i in range(20):
            _append_post(board, f"2026-12-12T07-{i:02d}-00Z", f"board {i}")
            _append_post(topics / "a-one", f"2026-12-12T08-{i:02d}-00Z", f"one {i}")
            _append_post(topics / "b-two", f"2026-12-12T09-{i:02d}-00Z", f"two {i}")
        collected = collect_catchup("test-track", 1)
        shown = {c.channel_id: c.shown for c in collected.channels}
        assert shown == {"live/test-track": 10, "topics/a-one": 20,
                         "topics/b-two": 20}
        assert "10 posts  (+10 older skipped)" in collected.text

    def test_post_at_the_mark_is_not_listed(self, channels_tree):
        from agent.lib.channels import collect_catchup
        board = _make_live_board(channels_tree, "test-track")
        _append_post(board, "2026-12-12T07-00-00Z", "below the mark")
        _give_marks()
        # A later post with the same time is above the mark and is listed.
        _append_post(board, "2026-12-12T07-00-00Z", "above the mark")
        result = collect_catchup("test-track", 1).text
        assert "below the mark" not in result
        assert "above the mark" in result

    def test_missing_channels_root_returns_empty(self, tmp_path, monkeypatch):
        from agent.lib.channels import collect_catchup
        monkeypatch.setattr(
            "agent.lib.channels.resolve_project_root", lambda: tmp_path
        )
        # No channels dir at all
        assert collect_catchup("test-track", 1).text == ""


# ── provision_live_board ──────────────────────────────────────────────────────

class TestProvisionLiveBoard:
    def test_creates_posts_jsonl(self, channels_tree):
        from agent.lib.channels import provision_live_board
        result = provision_live_board("new-track")
        assert result is True
        posts = channels_tree / "agent" / "channels" / "live" / "new-track" / "posts.jsonl"
        assert posts.is_file()

    def test_idempotent_returns_false(self, channels_tree):
        from agent.lib.channels import provision_live_board
        provision_live_board("new-track")
        result = provision_live_board("new-track")
        assert result is False

    def test_creates_parent_dirs(self, tmp_path, monkeypatch):
        from agent.lib.channels import provision_live_board
        # channels root doesn't exist yet
        monkeypatch.setattr(
            "agent.lib.channels.resolve_project_root", lambda: tmp_path
        )
        result = provision_live_board("fresh-track")
        assert result is True
        posts = tmp_path / "agent" / "channels" / "live" / "fresh-track" / "posts.jsonl"
        assert posts.is_file()

    def test_channels_root_argument_is_used(self, channels_tree, tmp_path):
        """A given channels_root gets the board; this project's does not."""
        from agent.lib.channels import provision_live_board
        other = tmp_path / "other-project" / "agent" / "channels"
        assert provision_live_board("visiting-track", channels_root=other) is True
        assert (other / "live" / "visiting-track" / "posts.jsonl").is_file()
        assert not (
            channels_tree / "agent" / "channels" / "live" / "visiting-track"
        ).exists()


class TestChannelsRootForTracksDir:
    def test_project_tracks_dir_gives_that_projects_channels(self, tmp_path):
        from agent.lib.channels import channels_root_for_tracks_dir
        tracks_dir = tmp_path / "proj" / "agent" / "runtime" / "tracks"
        assert channels_root_for_tracks_dir(tracks_dir) == (
            tmp_path / "proj" / "agent" / "channels"
        )

    def test_bare_directory_has_no_channels_root(self, tmp_path):
        from agent.lib.channels import channels_root_for_tracks_dir
        assert channels_root_for_tracks_dir(tmp_path) is None
        assert channels_root_for_tracks_dir(tmp_path / "tracks") is None


# ── create_track auto-provisions live board ───────────────────────────────────

class TestCreateTrackProvisionLiveBoard:
    def test_create_track_provisions_live_board(self, channels_tree, monkeypatch):
        """create_track() should auto-create agent/channels/live/{name}/posts.jsonl."""
        from agent.cli.ops.track import create_track
        import agent.cli.ops.root as cli_root_mod
        import agent.lib.channels as channels_mod

        tracks_dir = channels_tree / "agent" / "runtime" / "tracks"

        # Patch both root resolvers to point at our tmp tree.
        monkeypatch.setattr(
            "agent.cli.ops.track.resolve_project_root", lambda: channels_tree
        )
        monkeypatch.setattr(
            "agent.lib.channels.resolve_project_root", lambda: channels_tree
        )

        result = create_track("brand-new-track", tracks_dir=tracks_dir)
        assert result["ok"] is True

        posts = (
            channels_tree / "agent" / "channels" / "live"
            / "brand-new-track" / "posts.jsonl"
        )
        assert posts.is_file(), "Live board should have been provisioned by create_track()"

    def test_create_track_provision_failure_does_not_break_track_creation(
        self, channels_tree, monkeypatch
    ):
        """If provision_live_board raises, create_track() still succeeds."""
        from agent.cli.ops.track import create_track

        tracks_dir = channels_tree / "agent" / "runtime" / "tracks"

        monkeypatch.setattr(
            "agent.cli.ops.track.resolve_project_root", lambda: channels_tree
        )
        # Make channels provision fail silently by patching provision_live_board
        import agent.lib.channels as channels_mod
        monkeypatch.setattr(
            channels_mod, "provision_live_board",
            lambda name, channels_root=None: (_ for _ in ()).throw(
                RuntimeError("simulated failure")
            )
        )

        result = create_track("resilient-track", tracks_dir=tracks_dir)
        assert result["ok"] is True
        track_dir = tracks_dir / "resilient-track"
        assert track_dir.is_dir()


# ── auto_close_idle_channels ──────────────────────────────────────────────────

def _make_topic_channel(root: Path, slug: str, members: list) -> Path:
    """Helper: create a topic channel directory for tests."""
    import yaml
    topics_dir = root / "agent" / "channels" / "topics"
    topics_dir.mkdir(parents=True, exist_ok=True)
    ch_dir = topics_dir / slug
    ch_dir.mkdir()
    meta = {
        "slug": slug,
        "name": slug,
        "creator": members[0] if members else "unknown",
        "created_at": "2026-12-12T00-00-00Z",
        "members": members,
        "closed_at": None,
    }
    (ch_dir / "meta.yaml").write_text(
        yaml.safe_dump(meta, default_flow_style=False, sort_keys=False),
        encoding="utf-8",
    )
    (ch_dir / "posts.jsonl").touch()
    return ch_dir


def _write_last_wake_ts(tracks_root: Path, track: str, ts: float) -> None:
    """Helper: write a last-wake.timestamp for a track."""
    track_dir = tracks_root / track
    track_dir.mkdir(parents=True, exist_ok=True)
    (track_dir / "last-wake.timestamp").write_text(str(int(ts)), encoding="utf-8")


class TestAutoCloseIdleChannels:
    """Tests for auto_close_idle_channels() / _auto_close_check_channel()."""

    def _setup(self, tmp_path, monkeypatch):
        """Create a minimal channels + tracks tree and patch root resolver."""
        (tmp_path / "agent" / "channels" / "live").mkdir(parents=True)
        (tmp_path / "agent" / "channels" / "topics").mkdir(parents=True)
        (tmp_path / "agent" / "runtime" / "tracks").mkdir(parents=True)
        monkeypatch.setattr(
            "agent.lib.channels.resolve_project_root", lambda: tmp_path
        )
        return tmp_path

    def test_no_topics_dir_returns_empty(self, tmp_path, monkeypatch):
        from agent.lib.channels import auto_close_idle_channels
        # Only live dir exists, no topics dir
        (tmp_path / "agent" / "channels" / "live").mkdir(parents=True)
        monkeypatch.setattr(
            "agent.lib.channels.resolve_project_root", lambda: tmp_path
        )
        result = auto_close_idle_channels()
        assert result == []

    def test_already_closed_channel_skipped(self, tmp_path, monkeypatch):
        from agent.lib.channels import auto_close_idle_channels
        import yaml
        root = self._setup(tmp_path, monkeypatch)
        ch_dir = _make_topic_channel(root, "my-chan", ["alice", "bob"])
        # Mark already closed
        meta = yaml.safe_load((ch_dir / "meta.yaml").read_text())
        meta["closed_at"] = "2026-12-11T00-00-00Z"
        (ch_dir / "meta.yaml").write_text(
            yaml.safe_dump(meta, default_flow_style=False, sort_keys=False)
        )
        result = auto_close_idle_channels()
        assert result == []

    def test_no_posts_not_closed(self, tmp_path, monkeypatch):
        """Channel with no posts should never be auto-closed."""
        from agent.lib.channels import auto_close_idle_channels
        root = self._setup(tmp_path, monkeypatch)
        tracks_root = root / "agent" / "runtime" / "tracks"
        _make_topic_channel(root, "empty-chan", ["alice"])
        # Even if alice has 5 wakes, an empty channel stays open
        _write_last_wake_ts(tracks_root, "alice", 1797060000.0)
        result = auto_close_idle_channels()
        assert result == []

    def test_one_wake_not_enough(self, tmp_path, monkeypatch):
        """Only 1 wake since last post — should not close (need >= 2)."""
        from agent.lib.channels import auto_close_idle_channels
        import yaml
        root = self._setup(tmp_path, monkeypatch)
        tracks_root = root / "agent" / "runtime" / "tracks"
        ch_dir = _make_topic_channel(root, "one-wake", ["alice"])

        post_unix = 1797050000.0  # post at t=0
        post_at = "2026-12-12T00-00-00Z"
        _append_post(ch_dir / "posts.jsonl", post_at, "hello")

        # Alice wakes once after the post
        _write_last_wake_ts(tracks_root, "alice", post_unix + 100)

        # First check: alice's wake_count becomes 1
        result = auto_close_idle_channels()
        assert result == []

        # Confirm meta still open
        meta = yaml.safe_load((ch_dir / "meta.yaml").read_text())
        assert meta["closed_at"] is None

    def test_two_wakes_closes_channel(self, tmp_path, monkeypatch):
        """Two distinct wakes after last post for all members → auto-close."""
        from agent.lib.channels import auto_close_idle_channels
        import yaml
        root = self._setup(tmp_path, monkeypatch)
        tracks_root = root / "agent" / "runtime" / "tracks"
        ch_dir = _make_topic_channel(root, "two-wake", ["alice"])

        post_at = "2026-12-12T00-00-00Z"
        post_unix = 1797050000.0
        _append_post(ch_dir / "posts.jsonl", post_at, "first post")

        # Wake 1: alice's last-wake.timestamp = post_unix + 100
        _write_last_wake_ts(tracks_root, "alice", post_unix + 100)
        result = auto_close_idle_channels()
        assert result == []  # Only 1 wake so far

        # Wake 2: alice's last-wake.timestamp = post_unix + 200 (changed again)
        _write_last_wake_ts(tracks_root, "alice", post_unix + 200)
        result = auto_close_idle_channels()
        assert result == ["topics/two-wake"]

        # Verify meta.yaml is closed
        import yaml
        meta = yaml.safe_load((ch_dir / "meta.yaml").read_text())
        assert meta["closed_at"] is not None

    def test_all_members_must_qualify(self, tmp_path, monkeypatch):
        """Channel with two members: both must have >= 2 wakes."""
        from agent.lib.channels import auto_close_idle_channels
        root = self._setup(tmp_path, monkeypatch)
        tracks_root = root / "agent" / "runtime" / "tracks"
        ch_dir = _make_topic_channel(root, "two-members", ["alice", "bob"])

        post_at = "2026-12-12T00-00-00Z"
        post_unix = 1797050000.0
        _append_post(ch_dir / "posts.jsonl", post_at, "hello both")

        # Alice gets 2 wakes; bob gets only 1
        _write_last_wake_ts(tracks_root, "alice", post_unix + 100)
        auto_close_idle_channels()
        _write_last_wake_ts(tracks_root, "alice", post_unix + 200)
        _write_last_wake_ts(tracks_root, "bob", post_unix + 150)
        result = auto_close_idle_channels()
        assert result == []  # Bob only has 1 wake → not closed

        # Now bob gets a 2nd wake
        _write_last_wake_ts(tracks_root, "bob", post_unix + 300)
        result = auto_close_idle_channels()
        assert result == ["topics/two-members"]

    def test_new_post_resets_wake_counts(self, tmp_path, monkeypatch):
        """A new post arriving resets wake counts; channel stays open."""
        from agent.lib.channels import auto_close_idle_channels
        root = self._setup(tmp_path, monkeypatch)
        tracks_root = root / "agent" / "runtime" / "tracks"
        ch_dir = _make_topic_channel(root, "reset-chan", ["alice"])

        post_unix = 1797050000.0
        _append_post(ch_dir / "posts.jsonl", "2026-12-12T00-00-00Z", "first")

        # Alice gets 2 wakes → almost ready to close
        _write_last_wake_ts(tracks_root, "alice", post_unix + 100)
        auto_close_idle_channels()
        _write_last_wake_ts(tracks_root, "alice", post_unix + 200)
        # But before we check, a new post arrives
        _append_post(ch_dir / "posts.jsonl", "2026-12-12T01-00-00Z", "new post")
        result = auto_close_idle_channels()
        assert result == []  # Counts reset; alice needs 2 more wakes now

    def test_member_without_wake_ts_blocks_close(self, tmp_path, monkeypatch):
        """Member track that has never woken cannot qualify."""
        from agent.lib.channels import auto_close_idle_channels
        root = self._setup(tmp_path, monkeypatch)
        tracks_root = root / "agent" / "runtime" / "tracks"
        ch_dir = _make_topic_channel(root, "no-wake-track", ["alice", "ghost"])

        post_unix = 1797050000.0
        _append_post(ch_dir / "posts.jsonl", "2026-12-12T00-00-00Z", "hi")

        # Alice gets 2 wakes; ghost track has no last-wake.timestamp at all
        _write_last_wake_ts(tracks_root, "alice", post_unix + 100)
        auto_close_idle_channels()
        _write_last_wake_ts(tracks_root, "alice", post_unix + 200)
        result = auto_close_idle_channels()
        assert result == []  # ghost never woke → cannot qualify

    def test_iso_to_unix_round_trip(self):
        """_iso_to_unix correctly parses channel timestamp format."""
        from agent.lib.channels import _iso_to_unix
        # Canonical format used in posts.jsonl
        ts = _iso_to_unix("2026-12-12T07-46-23Z")
        assert ts > 0
        # Rough sanity check: 2026-12-12 is ~1797 million seconds
        assert 1_790_000_000 < ts < 1_820_000_000

    def test_auto_close_state_gitignored_path(self, tmp_path, monkeypatch):
        """The .auto_close_state.yaml file is created inside the channel dir."""
        from agent.lib.channels import auto_close_idle_channels
        root = self._setup(tmp_path, monkeypatch)
        tracks_root = root / "agent" / "runtime" / "tracks"
        ch_dir = _make_topic_channel(root, "state-file-check", ["alice"])

        post_unix = 1797050000.0
        _append_post(ch_dir / "posts.jsonl", "2026-12-12T00-00-00Z", "hello")
        _write_last_wake_ts(tracks_root, "alice", post_unix + 100)
        auto_close_idle_channels()

        state_file = ch_dir / ".auto_close_state.yaml"
        assert state_file.is_file(), ".auto_close_state.yaml should be written"

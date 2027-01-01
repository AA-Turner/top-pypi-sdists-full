# @scry.entry
# id: code.test-channels-live-board-on-post~c3b211ca
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:channels"
#   - "channels"
#   - "topic:live-board"
#   - "live-board"
#   - "topic:track-channels-v2"
#   - "track-channels-v2"
#   - "scope:substrate"
#   - "substrate"
#   - "pytest"
# summary: >
#   Tests that a post to live/<track> makes the board when the track
#   exists and has none (agent.lib.channels.channel_post and
#   originator_post, through _ensure_live_board). Covers: a track
#   directory with wake.md and no board gets the board and the post; a
#   name with no track is refused with "there is no track" and nothing
#   is created; a folder with no wake.md is not a track; channel_read,
#   collect_catchup and collect_pending_notices of an existing
#   track with no board return nothing and create nothing; a post to a
#   board that exists is unchanged; a post to a topic channel that does
#   not exist is still refused; a name with a path separator or ".." is
#   refused and nothing is created; the track is looked up in the
#   project that owns the channels root. Also: Channel does not exist,
#   reach-auditor, scry-health-monitor, create_from_template has no
#   live board, board created on first post, provision_live_board.
# rationale: >
#   Every wake's prompt says each track has a live board at
#   live/<track>. Before this rule only create_track made one, so two
#   tracks made another way (reach-auditor, scry-health-monitor) could
#   not post to their own board.
# applies: >
#   changing channel_post or originator_post, debugging "Channel
#   live/<x> does not exist", adding a way to create a track, asking
#   whether reading a channel creates files
# seeded_questions:
#   - "What happens when a track posts to its live board and the board does not exist?"
#   - "Does reading live/<track> create the board?"
#   - "channel post creates live board test"
#   - "Channel live does not exist there is no track"
# @scry.entry.end
"""A post to `live/<track>` makes the board when the track exists.

Rule of design.track-channels-v2~a528b513, "Amended 2026-12-17": a live
board's existence follows from the track's, so no way of creating a
track has to remember to create the board.

Every test builds its own project root under tmp_path.  The track is
looked up from the channels root, so nothing here reads the checkout
the tests run in.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

import agent.lib.channels as channels


@pytest.fixture()
def project(tmp_path: Path, monkeypatch) -> Path:
    """A project root with an empty channels tree and tracks directory."""
    root = tmp_path / "project"
    (root / "agent" / "channels" / "live").mkdir(parents=True)
    (root / "agent" / "channels" / "topics").mkdir()
    (root / "agent" / "runtime" / "tracks").mkdir(parents=True)
    monkeypatch.setattr(channels, "resolve_project_root", lambda: root)
    monkeypatch.setenv("REFLECT_TRACK", "poster")
    monkeypatch.setenv("REFLECT_INSTANCE", "0")
    return root


def _track(root: Path, name: str, *, wake_md: bool = True) -> Path:
    td = root / "agent" / "runtime" / "tracks" / name
    td.mkdir(parents=True)
    if wake_md:
        (td / "wake.md").write_text("# track\n", encoding="utf-8")
    return td


def _live(root: Path) -> Path:
    return root / "agent" / "channels" / "live"


def _tree(root: Path) -> list[str]:
    """Every path under the project's agent/channels, for a
    nothing-was-created check."""
    base = root / "agent" / "channels"
    return sorted(str(p.relative_to(base)) for p in base.rglob("*"))


def _posts(root: Path, name: str) -> list[dict]:
    text = (_live(root) / name / "posts.jsonl").read_text(encoding="utf-8")
    return [json.loads(ln) for ln in text.splitlines() if ln.strip()]


# a ---------------------------------------------------------------------

def test_post_to_a_track_with_no_board_makes_the_board(project):
    _track(project, "reach-auditor")
    assert not (_live(project) / "reach-auditor").exists()

    at = channels.channel_post("live/reach-auditor", "first post")

    board = _live(project) / "reach-auditor"
    assert board.is_dir()
    assert (board / "posts.jsonl").is_file()
    posts = _posts(project, "reach-auditor")
    assert [p["body"] for p in posts] == ["first post"]
    assert posts[0]["at"] == at
    assert sorted(p.name for p in board.iterdir()) == ["posts.jsonl"], \
        "a live board has no meta.yaml"


def test_second_post_appends_to_the_board_the_first_made(project):
    _track(project, "reach-auditor")
    channels.channel_post("live/reach-auditor", "one")
    channels.channel_post("live/reach-auditor", "two")

    assert [p["body"] for p in _posts(project, "reach-auditor")] == [
        "one", "two"]


def test_originator_post_to_a_track_with_no_board_makes_the_board(project):
    _track(project, "reach-auditor")
    root = project / "agent" / "channels"

    rec = channels.originator_post(
        "live/reach-auditor", "from the dashboard", channels_root=root)

    assert rec["from"] == {"track": "originator"}
    assert [p["body"] for p in _posts(project, "reach-auditor")] == [
        "from the dashboard"]


# b ---------------------------------------------------------------------

def test_post_to_a_name_with_no_track_is_refused(project):
    before = _tree(project)

    with pytest.raises(ValueError, match="there is no track 'ghost'"):
        channels.channel_post("live/ghost", "hello")

    assert _tree(project) == before, "no directory is created"


def test_a_folder_with_no_wake_md_is_not_a_track(project):
    _track(project, "leftover", wake_md=False)
    before = _tree(project)

    with pytest.raises(ValueError, match="there is no track 'leftover'"):
        channels.channel_post("live/leftover", "hello")

    assert _tree(project) == before


def test_a_directory_named_wake_md_is_not_the_file(project):
    td = _track(project, "odd", wake_md=False)
    (td / "wake.md").mkdir()

    with pytest.raises(ValueError, match="there is no track 'odd'"):
        channels.channel_post("live/odd", "hello")


def test_originator_post_to_a_name_with_no_track_is_refused(project):
    before = _tree(project)
    root = project / "agent" / "channels"

    with pytest.raises(ValueError, match="there is no track 'ghost'"):
        channels.originator_post("live/ghost", "hello", channels_root=root)

    assert _tree(project) == before


def test_the_refusal_names_no_backfill_function(project):
    with pytest.raises(ValueError) as exc:
        channels.channel_post("live/ghost", "hello")

    assert "backfill" not in str(exc.value)
    assert "channel_create" not in str(exc.value), \
        "a live board is not made with channel_create"


# c ---------------------------------------------------------------------

def test_read_of_a_track_with_no_board_gives_nothing_and_creates_nothing(
        project):
    _track(project, "reach-auditor")
    before = _tree(project)

    assert channels.channel_read("live/reach-auditor") == []
    assert channels.channel_read(
        "live/reach-auditor", since="2026-01-01T00-00-00Z", limit=5) == []

    assert _tree(project) == before, "not even the read log is written"


def test_briefing_catch_up_of_a_track_with_no_board_creates_nothing(project):
    _track(project, "reach-auditor")
    before = _tree(project)

    assert channels.collect_catchup("reach-auditor", 0).text == ""
    assert channels.collect_pending_notices("reach-auditor", 0) is None

    assert _tree(project) == before


def test_members_of_a_track_with_no_board_creates_nothing(project):
    _track(project, "reach-auditor")
    before = _tree(project)

    assert channels.channel_members("live/reach-auditor")["ok"] is True

    assert _tree(project) == before


# d ---------------------------------------------------------------------

def test_post_to_a_board_that_exists_is_unchanged(project):
    _track(project, "poster")
    assert channels.provision_live_board("poster") is True
    board = _live(project) / "poster"

    channels.channel_post("live/poster", "as before", heads_up=True)

    posts = _posts(project, "poster")
    assert posts[0]["body"] == "as before"
    assert posts[0]["heads_up"] is True
    assert posts[0]["from"] == {"track": "poster", "instance": 0}
    assert sorted(p.name for p in board.iterdir()) == ["posts.jsonl"]


def test_post_to_a_board_whose_track_is_gone_still_writes(project):
    """A board that exists is posted to as before, whether or not the
    track still has a wake.md: the lookup runs only when no board
    exists."""
    assert channels.provision_live_board("retired") is True

    channels.channel_post("live/retired", "still here")

    assert [p["body"] for p in _posts(project, "retired")] == ["still here"]


# e ---------------------------------------------------------------------

def test_post_to_a_topic_that_does_not_exist_is_refused(project):
    _track(project, "plans")  # a track of the same name changes nothing
    before = _tree(project)

    with pytest.raises(ValueError, match="channel_create"):
        channels.channel_post("topics/plans", "hello")

    assert _tree(project) == before


def test_originator_post_to_a_topic_that_does_not_exist_is_refused(project):
    before = _tree(project)
    root = project / "agent" / "channels"

    with pytest.raises(ValueError, match="does not exist"):
        channels.originator_post("topics/plans", "hello", channels_root=root)

    assert _tree(project) == before


# f ---------------------------------------------------------------------

@pytest.mark.parametrize("channel_id", [
    "live/a/b",
    "live/../escape",
    "live/sub/../../escape",
    "live/.hidden",
    "live/a..b",
])
def test_a_name_with_a_separator_or_dots_is_refused(project, channel_id):
    # Tracks that a careless join could reach from each name.
    _track(project, "a")
    (project / "agent" / "runtime" / "tracks" / "a" / "b").mkdir()
    (project / "agent" / "runtime" / "tracks" / "a" / "b" / "wake.md"
     ).write_text("# nested\n", encoding="utf-8")
    _track(project, "escape")
    _track(project, "a..b")
    before = _tree(project)
    outside_before = sorted(p.name for p in (project / "agent").iterdir())

    with pytest.raises(ValueError):
        channels.channel_post(channel_id, "hello")

    assert _tree(project) == before, "nothing is created under channels"
    assert sorted(p.name for p in (project / "agent").iterdir()) == \
        outside_before, "nothing is created beside channels"


# where the track is looked up ------------------------------------------

def test_the_track_is_looked_up_in_the_project_that_owns_the_root(
        project, tmp_path):
    """originator_post is given another project's channels root.  A
    track of this project is not a track of that one."""
    _track(project, "here-only")
    other = tmp_path / "other-project"
    (other / "agent" / "channels" / "live").mkdir(parents=True)
    _track(other, "there-only")
    other_root = other / "agent" / "channels"

    with pytest.raises(ValueError, match="there is no track 'here-only'"):
        channels.originator_post("live/here-only", "x", channels_root=other_root)
    channels.originator_post("live/there-only", "x", channels_root=other_root)

    assert (other_root / "live" / "there-only" / "posts.jsonl").is_file()
    assert not (_live(project) / "there-only").exists()
    assert not (_live(project) / "here-only").exists()

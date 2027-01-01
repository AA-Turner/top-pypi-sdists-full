# @scry.entry
# id: code.test-channels-id-is-one-name~4cfd306a
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:channels"
#   - "channels"
#   - "topic:channel-id"
#   - "channel-id"
#   - "topic:path-traversal"
#   - "path-traversal"
#   - "topic:track-channels-v2"
#   - "track-channels-v2"
#   - "scope:substrate"
#   - "substrate"
#   - "pytest"
# summary: >
#   Tests that agent.lib.channels._resolve_channel_path refuses every
#   channel id that is not live/<name> or topics/<name> with <name> one
#   plain path component, and that channel_post, channel_read,
#   channel_close and channel_members therefore raise ValueError and
#   touch no file for ids such as live/.., live/., live/../topics,
#   live/../../.., live/a/b, live/.hidden and live/a..b. Each test
#   builds its project two directories below tmp_path and compares a
#   listing of the whole tmp_path tree, with file contents, before and
#   after, so a write above the channels root would be seen. Also
#   covers: a leading or trailing slash is still dropped, so
#   live/<name>/ posts to the board of <name>; originator_post refuses
#   the same ids. Also: Invalid channel_id, channel id validation,
#   dot-dot channel id, agent/channels/posts.jsonl written by a bad id,
#   _is_channel_id, _CHANNEL_ID_RE.
# rationale: >
#   Before this check channel_post("live/..", body) resolved to
#   agent/channels itself, which exists, and appended to
#   agent/channels/posts.jsonl; an id with more ".." reached directories
#   above the project. Only originator_post checked the name.
# applies: >
#   changing _resolve_channel_path, adding a function that takes a
#   channel id, debugging "Invalid channel_id", asking which channel ids
#   are accepted
# seeded_questions:
#   - "Which channel ids does channel_post accept?"
#   - "Can a channel id with .. write outside agent/channels?"
#   - "channel id validation test"
#   - "Invalid channel_id live/.."
# @scry.entry.end
"""A channel id is `live/<name>` or `topics/<name>`, and nothing else.

`_resolve_channel_path` is the one place the id is checked.  Every
function that takes a channel id from a caller goes through it, so an
id it refuses reaches no file.

Every test builds its project at `<tmp_path>/outer/project` and lists
the whole of `tmp_path` before and after.  An id with `..` that got
through would write in `agent/`, in `outer/` or above; the listing
covers all three.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

import agent.lib.channels as channels

# Ids named in the request, each with what it would resolve to if the
# name were joined to the channels root unchecked.
BAD_IDS = [
    "live/..",              # agent/channels
    "live/.",               # agent/channels/live
    "live/../topics",       # agent/channels/topics
    "topics/..",            # agent/channels
    "live/../..",           # agent
    "live/../../..",        # the project root
    "live/../../../..",     # the directory above the project
    "live/a/b",             # a directory inside a board
    "live/../escape",       # agent/channels/escape
    "live/.hidden",         # a dot-directory beside the boards
    "live/a..b",            # holds ".."
]

# Ids that were refused before this check and still are.
OTHER_BAD_IDS = ["", "/", "live", "live/", "topics/", "other/name",
                 "live//name", "live/na me", "live/-name"]


@pytest.fixture()
def project(tmp_path: Path, monkeypatch) -> Path:
    """A project root two directories below tmp_path, with one track
    that has a board and one topic channel."""
    root = tmp_path / "outer" / "project"
    (root / "agent" / "channels" / "live").mkdir(parents=True)
    (root / "agent" / "channels" / "topics").mkdir()
    td = root / "agent" / "runtime" / "tracks" / "architect"
    td.mkdir(parents=True)
    (td / "wake.md").write_text("# track\n", encoding="utf-8")
    monkeypatch.setattr(channels, "resolve_project_root", lambda: root)
    monkeypatch.setenv("REFLECT_TRACK", "architect")
    monkeypatch.setenv("REFLECT_INSTANCE", "0")
    channels.channel_post("live/architect", "a post that is already there")
    channels.channel_create("plain-topic", "Plain topic",
                            purpose="a topic for the tests")
    return root


def _listing(tmp_path: Path) -> dict[str, str | None]:
    """Every path under tmp_path, with the text of each file."""
    out: dict[str, str | None] = {}
    for p in sorted(tmp_path.rglob("*")):
        rel = str(p.relative_to(tmp_path))
        out[rel] = p.read_text(encoding="utf-8") if p.is_file() else None
    return out


def _posts(root: Path, name: str) -> list[dict]:
    path = root / "agent" / "channels" / "live" / name / "posts.jsonl"
    return [json.loads(ln) for ln in path.read_text().splitlines() if ln.strip()]


# a ---------------------------------------------------------------------

@pytest.mark.parametrize("bad_id", BAD_IDS + OTHER_BAD_IDS)
def test_post_with_a_bad_id_raises_and_writes_nothing(project, tmp_path, bad_id):
    before = _listing(tmp_path)
    with pytest.raises(ValueError) as err:
        channels.channel_post(bad_id, "must not be written anywhere")
    assert "Invalid channel_id" in str(err.value)
    assert repr(bad_id) in str(err.value)
    assert "live/<track>" in str(err.value) and "topics/<slug>" in str(err.value)
    assert _listing(tmp_path) == before


# b ---------------------------------------------------------------------

@pytest.mark.parametrize("bad_id", BAD_IDS + OTHER_BAD_IDS)
def test_read_with_a_bad_id_raises_and_writes_nothing(project, tmp_path, bad_id):
    before = _listing(tmp_path)
    with pytest.raises(ValueError) as err:
        channels.channel_read(bad_id)
    assert "Invalid channel_id" in str(err.value)
    assert _listing(tmp_path) == before


def test_read_does_not_return_a_file_a_bad_id_would_reach(project, tmp_path):
    """A posts.jsonl left in agent/channels by a version without the
    check is not served as the posts of `live/..`."""
    stray = project / "agent" / "channels" / "posts.jsonl"
    stray.write_text('{"at": "2026-12-17T00-00-00Z", "body": "stray"}\n')
    before = _listing(tmp_path)
    with pytest.raises(ValueError):
        channels.channel_read("live/..")
    assert _listing(tmp_path) == before


# the other two functions that take an id ---------------------------------

@pytest.mark.parametrize("bad_id", BAD_IDS)
@pytest.mark.parametrize("action", ["list", "join", "leave"])
def test_members_with_a_bad_id_raises_and_writes_nothing(
    project, tmp_path, bad_id, action
):
    before = _listing(tmp_path)
    with pytest.raises(ValueError):
        channels.channel_members(bad_id, action=action, track="architect")
    assert _listing(tmp_path) == before


@pytest.mark.parametrize("bad_id", ["topics/..", "topics/../live", "topics/a/b",
                                    "topics/.hidden", "topics/a..b"])
@pytest.mark.parametrize("action", ["close", "reopen"])
def test_close_with_a_bad_topic_id_raises_and_writes_nothing(
    project, tmp_path, bad_id, action
):
    before = _listing(tmp_path)
    with pytest.raises(ValueError):
        channels.channel_close(bad_id, action=action)
    assert _listing(tmp_path) == before


@pytest.mark.parametrize("bad_id", BAD_IDS)
def test_originator_post_refuses_the_same_ids(project, tmp_path, bad_id):
    before = _listing(tmp_path)
    with pytest.raises(ValueError):
        channels.originator_post(bad_id, "must not be written anywhere")
    assert _listing(tmp_path) == before


# c ---------------------------------------------------------------------

@pytest.mark.parametrize("good_id", ["live/architect/", "/live/architect",
                                     "/live/architect/", "live/architect"])
def test_a_leading_or_trailing_slash_still_posts(project, good_id):
    channels.channel_post(good_id, "second post")
    bodies = [p["body"] for p in _posts(project, "architect")]
    assert bodies == ["a post that is already there", "second post"]
    assert [p["body"] for p in channels.channel_read(good_id)] == bodies


@pytest.mark.parametrize("name", ["a", "A1", "reflect-worker", "iris_worker",
                                  "v1.2", "9lives"])
def test_plain_names_resolve_under_the_channels_root(project, name):
    base = project / "agent" / "channels"
    assert channels._resolve_channel_path(f"live/{name}") == base / "live" / name
    assert channels._resolve_channel_path(f"topics/{name}") == base / "topics" / name


def test_members_of_a_live_board_is_the_name_without_slashes(project):
    assert channels.channel_members("live/architect/", action="list") == {
        "ok": True, "members": ["architect"], "note": "implicit",
    }


def test_topic_channel_still_works_end_to_end(project):
    channels.channel_post("topics/plain-topic", "in the topic")
    assert [p["body"] for p in channels.channel_read("topics/plain-topic")] == [
        "in the topic"
    ]
    assert channels.channel_members("topics/plain-topic", action="list")["ok"]
    assert channels.channel_close("topics/plain-topic")["ok"]

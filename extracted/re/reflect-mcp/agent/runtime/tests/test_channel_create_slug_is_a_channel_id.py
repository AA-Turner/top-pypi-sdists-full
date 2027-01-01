# @scry.entry
# id: code.test-channel-create-slug-is-a-channel-id~d33ddc17
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:channels"
#   - "channels"
#   - "topic:channel-id"
#   - "channel-id"
#   - "topic:channel-create"
#   - "channel-create"
#   - "topic:track-channels-v2"
#   - "track-channels-v2"
#   - "scope:substrate"
#   - "substrate"
#   - "pytest"
# summary: >
#   Tests that agent.lib.channels.channel_create refuses, before it
#   makes any directory, every slug whose id topics/<slug> the channel
#   id check (_is_channel_id) refuses: .hidden, a..b, -name, "na me",
#   a slug with a letter outside ASCII, a slug that ends in a newline,
#   "..", ".", a/b, a\b and the empty string. Also tests that
#   _is_channel_id refuses an id that ends in a newline
#   (topics/name\n, live/architect\n), so channel_post, channel_read,
#   channel_close, channel_members and originator_post refuse it and
#   write nothing, and that good slugs (plain-topic, a.b_c-1) still
#   make a channel that can be posted to and read. Each test lists the
#   whole tmp_path tree with file contents before and after. Also:
#   Invalid slug, channel_create validation, topic channel nobody can
#   post to, regex dollar matches before final newline, fullmatch,
#   request 7e90f391.
# rationale: >
#   Until this check channel_create made topic channels under slugs
#   such as .hidden or "na me", and every other channel function then
#   refused their id, so the channel could not be used or closed. The
#   id pattern ended in $ and was used with .match, which accepts a
#   final newline.
# applies: >
#   changing channel_create, changing _is_channel_id or
#   _CHANNEL_ID_RE, debugging "Invalid slug", asking which slugs a
#   topic channel may have
# seeded_questions:
#   - "Which slugs does channel_create accept?"
#   - "Why does channel_create raise Invalid slug?"
#   - "channel id ends in newline accepted"
#   - "channel_create slug validation test"
# @scry.entry.end
"""`channel_create` makes a topic channel only under a slug whose id
`topics/<slug>` the channel id check accepts.

Every other channel function refuses an id the check refuses, so a
channel made under such a slug could not be posted to, read, closed
or listed.  The check itself refuses an id that ends in a newline.

Every test builds its project at `<tmp_path>/outer/project` and lists
the whole of `tmp_path`, with file contents, before and after.
"""
from __future__ import annotations

from pathlib import Path

import pytest

import agent.lib.channels as channels

# a: slugs channel_create refuses.
BAD_SLUGS = [
    ".hidden",
    "a..b",
    "-name",
    "na me",
    "übersicht",
    "name\n",
    "..",
    ".",
    "a/b",
    "a\\b",
    "",
]

# b: ids that passed the check while it used `.match`.
NEWLINE_IDS = ["topics/name\n", "live/architect\n"]


@pytest.fixture()
def project(tmp_path: Path, monkeypatch) -> Path:
    """A project root two directories below tmp_path, with one track
    that has a board and the topic channel `name`."""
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
    # The channel a `topics/name\n` id would be mistaken for.
    channels.channel_create("name", "Name", purpose="a topic for the tests")
    return root


def _listing(tmp_path: Path) -> dict[str, str | None]:
    """Every path under tmp_path, with the text of each file."""
    out: dict[str, str | None] = {}
    for p in sorted(tmp_path.rglob("*")):
        rel = str(p.relative_to(tmp_path))
        out[rel] = p.read_text(encoding="utf-8") if p.is_file() else None
    return out


# 1 ---------------------------------------------------------------------

@pytest.mark.parametrize("bad_id", NEWLINE_IDS + ["live/name\n", "topics/a\n\n"])
def test_an_id_that_ends_in_a_newline_is_not_a_channel_id(bad_id):
    assert channels._is_channel_id(bad_id) is False


@pytest.mark.parametrize("good_id", ["topics/name", "live/architect",
                                     "topics/a.b_c-1", "live/Caps", "live/0"])
def test_an_id_without_a_final_newline_is_still_a_channel_id(good_id):
    assert channels._is_channel_id(good_id) is True


# a ---------------------------------------------------------------------

@pytest.mark.parametrize("slug", BAD_SLUGS)
def test_create_with_a_bad_slug_raises_and_makes_nothing(project, tmp_path, slug):
    before = _listing(tmp_path)
    with pytest.raises(ValueError) as err:
        channels.channel_create(slug, "A name", purpose="must not be made")
    text = str(err.value)
    assert text.startswith("Invalid slug"), text
    assert repr(slug) in text
    # The words of the "Invalid channel_id" message.
    assert ("starts with a letter or digit and holds only letters, "
            "digits, '.', '_' and '-', with no '..'") in text
    assert _listing(tmp_path) == before


@pytest.mark.parametrize("slug", BAD_SLUGS)
def test_a_refused_slug_is_one_the_id_check_refuses(slug):
    """The slug rule is the id rule: nothing is refused here that a
    post to `topics/<slug>` would accept."""
    assert channels._is_channel_id("topics/" + slug) is False


def test_a_slug_that_is_not_a_string_is_refused(project, tmp_path):
    before = _listing(tmp_path)
    with pytest.raises(ValueError) as err:
        channels.channel_create(None, "A name")  # type: ignore[arg-type]
    assert str(err.value).startswith("Invalid slug")
    assert _listing(tmp_path) == before


def test_a_good_slug_that_exists_still_says_already_exists(project, tmp_path):
    before = _listing(tmp_path)
    with pytest.raises(ValueError) as err:
        channels.channel_create("name", "Name again")
    assert "already exists" in str(err.value)
    assert "Invalid slug" not in str(err.value)
    assert _listing(tmp_path) == before


# b ---------------------------------------------------------------------

@pytest.mark.parametrize("bad_id", NEWLINE_IDS)
def test_post_and_read_refuse_an_id_that_ends_in_a_newline(
    project, tmp_path, bad_id
):
    before = _listing(tmp_path)
    with pytest.raises(ValueError) as err:
        channels.channel_post(bad_id, "must not be written anywhere")
    assert "Invalid channel_id" in str(err.value)
    with pytest.raises(ValueError):
        channels.channel_read(bad_id)
    assert _listing(tmp_path) == before


@pytest.mark.parametrize("bad_id", NEWLINE_IDS)
@pytest.mark.parametrize("action", ["close", "reopen"])
def test_close_refuses_an_id_that_ends_in_a_newline(
    project, tmp_path, bad_id, action
):
    """A `topics/` id raises; any other id answers ok False ("Only
    topic channels can be closed.").  Neither touches a file."""
    before = _listing(tmp_path)
    if bad_id.startswith("topics/"):
        with pytest.raises(ValueError):
            channels.channel_close(bad_id, action=action)
    else:
        try:
            result = channels.channel_close(bad_id, action=action)
        except ValueError:
            result = {"ok": False}
        assert result.get("ok") is False
    assert _listing(tmp_path) == before


@pytest.mark.parametrize("bad_id", NEWLINE_IDS)
@pytest.mark.parametrize("action", ["list", "join", "leave"])
def test_members_refuses_an_id_that_ends_in_a_newline(
    project, tmp_path, bad_id, action
):
    before = _listing(tmp_path)
    with pytest.raises(ValueError):
        channels.channel_members(bad_id, action=action, track="architect")
    assert _listing(tmp_path) == before


@pytest.mark.parametrize("bad_id", NEWLINE_IDS)
def test_originator_post_refuses_an_id_that_ends_in_a_newline(
    project, tmp_path, bad_id
):
    before = _listing(tmp_path)
    with pytest.raises(ValueError):
        channels.originator_post(bad_id, "must not be written anywhere")
    assert _listing(tmp_path) == before


# c ---------------------------------------------------------------------

@pytest.mark.parametrize("slug", ["plain-topic", "a.b_c-1"])
def test_a_good_slug_makes_a_channel_that_can_be_posted_to_and_read(
    project, slug
):
    channel_id = channels.channel_create(slug, "A good one",
                                         purpose="a topic for the tests")
    assert channel_id == f"topics/{slug}"
    topic = project / "agent" / "channels" / "topics" / slug
    assert (topic / "meta.yaml").is_file()
    assert (topic / "posts.jsonl").is_file()
    channels.channel_post(channel_id, "first post")
    assert [p["body"] for p in channels.channel_read(channel_id)] == ["first post"]

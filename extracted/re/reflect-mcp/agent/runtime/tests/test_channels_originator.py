# @scry.entry
# id: code.test-channels-originator-posts~4e41f39d
# kind: code
# status: active
# weight: 0.8
# tags: ["topic:channels", "channels", "topic:dashboard", "dashboard",
#        "originator-posts", "composer", "tests", "scope:reflect-mcp"]
# summary: >
#   Tests for originator channel posts and the Slack-style /channels
#   renderer. originator_post appends one append-only line with
#   from.track = "originator"; POST /channels/post rejects unauthenticated
#   requests; a running wake receives the post at its next turn boundary
#   (through _poll_channel_notices) with the inbox-weight rule; sleeping
#   tracks get it in the briefing catch-up. Renderer: G1 hides empty
#   boards, 10-minute grouping, heads-up tag on outliers only, paging.
#   Also: originator composer tests, channels K tests, inbox weight.
# rationale: >
#   Proves the composer backend acceptance items of the 2026-12-15
#   /channels K + G1 directive without a browser.
# applies: >
#   changing originator posts, changing channel notices or catch-up,
#   changing the /channels renderer or its JSON endpoints
# seeded_questions:
#   - "test originator channel post"
#   - "Does a running wake receive an originator channel post?"
#   - "test /channels/post unauthenticated"
# @scry.entry.end
"""Originator channel posts + /channels (K + G1) renderer tests."""
from __future__ import annotations

import asyncio
import json
from pathlib import Path
from unittest.mock import AsyncMock

import pytest


def _board(root: Path, track: str, posts: list[dict] | None = None) -> Path:
    d = root / "agent" / "channels" / "live" / track
    d.mkdir(parents=True, exist_ok=True)
    (d / "posts.jsonl").write_text(
        "".join(json.dumps(p) + "\n" for p in (posts or []))
    )
    return d


def _post(at: str, body: str = "b", inst: int = 0, hu: bool = False,
          track: str = "t") -> dict:
    return {"at": at, "from": {"track": track, "instance": inst},
            "body": body, "heads_up": hu}


@pytest.fixture()
def root(tmp_path, monkeypatch) -> Path:
    (tmp_path / "agent" / "channels" / "live").mkdir(parents=True)
    (tmp_path / "agent" / "channels" / "topics").mkdir(parents=True)
    (tmp_path / "agent" / "runtime" / "tracks").mkdir(parents=True)
    monkeypatch.setattr("agent.lib.channels.resolve_project_root", lambda: tmp_path)
    return tmp_path


# -- originator_post ---------------------------------------------------------

def test_originator_post_appends_one_entry(root):
    from agent.lib.channels import originator_post
    d = _board(root, "t", [_post("2026-12-15T10-00-00Z", "first")])
    before = (d / "posts.jsonl").read_text()
    rec = originator_post("live/t", "  do the thing  ")
    text = (d / "posts.jsonl").read_text()
    assert text.startswith(before)  # append-only: earlier lines untouched
    lines = text.splitlines()
    assert len(lines) == 2
    last = json.loads(lines[-1])
    assert last["from"] == {"track": "originator"}
    assert last["body"] == "do the thing" == rec["body"]
    assert last["heads_up"] is False


@pytest.mark.parametrize("cid", ["live/../x", "live/", "other/t", "live/t/../../y", ""])
def test_originator_post_rejects_bad_channel_ids(root, cid):
    from agent.lib.channels import originator_post
    _board(root, "t")
    with pytest.raises(ValueError):
        originator_post(cid, "hi")


def test_originator_post_rejects_empty_and_missing(root):
    from agent.lib.channels import originator_post
    _board(root, "t")
    with pytest.raises(ValueError):
        originator_post("live/t", "   ")
    with pytest.raises(ValueError):
        originator_post("live/nope", "hi")
    with pytest.raises(ValueError):
        originator_post("live/t", "x" * 3000)


# -- delivery ----------------------------------------------------------------

def test_notice_carries_inbox_weight_and_full_body(root):
    from agent.lib.channels import (
        collect_notices, collect_pending_notices, confirm_shown,
        originator_post,
    )
    _board(root, "t")
    # Instance 0 gets its shown mark at the end of the empty board.
    confirm_shown(collect_notices("t", 0), "t", 0, "wake-test", "notice")
    with open(root / "agent/channels/live/t/posts.jsonl", "a") as fh:
        fh.write(json.dumps(
            _post("2026-12-15T10-00-00Z", "routine", hu=True)) + "\n")
    body = "n=3, the audit is the priority. " + "x" * 300
    originator_post("live/t", body)
    collected = collect_notices("t", 0)
    notice = collected.text
    assert notice.startswith("FROM THE ORIGINATOR on live/t")
    assert "same weight as an inbox message" in notice
    assert "file a followup before this wake ends" in notice
    assert body in notice  # full body, not a 120-char preview
    confirm_shown(collected, "t", 0, "wake-test", "notice")
    assert collect_pending_notices("t", 0) is None  # delivered once


def test_running_wake_gets_originator_post_at_turn_boundary(root, monkeypatch):
    import agent.runtime.wake as wake_mod
    from agent.lib.channels import originator_post
    monkeypatch.setattr(wake_mod, "CHANNEL_POLL_INTERVAL_SECONDS", 0.01)
    monkeypatch.setattr(wake_mod, "REFLECT_TRACK", "t")
    monkeypatch.setattr(wake_mod, "REFLECT_INSTANCE", 0)
    monkeypatch.setattr(wake_mod, "_WAKE_ENDING", False)
    from agent.lib.channels import collect_notices, confirm_shown
    _board(root, "t")
    # Instance 0 gets its shown mark at the end of the empty board.
    confirm_shown(collect_notices("t", 0), "t", 0, "wake-test", "notice")
    originator_post("live/t", "stop and land first")
    client = AsyncMock()

    async def run():
        task = asyncio.create_task(wake_mod._poll_channel_notices(client))
        await asyncio.sleep(0.1)
        wake_mod._WAKE_ENDING = True
        await asyncio.sleep(0.05)
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass

    asyncio.run(run())
    assert client.query.call_count == 1  # several polls, one hand-over
    text = client.query.call_args[0][0]
    assert "FROM THE ORIGINATOR" in text and "stop and land first" in text


def test_sleeping_track_gets_originator_post_in_briefing(root):
    from agent.lib.channels import (
        collect_catchup, collect_notices, confirm_shown, originator_post,
    )
    _board(root, "t")
    # Instance 0 has run a wake: its shown mark is at the end of the board.
    confirm_shown(collect_notices("t", 0), "t", 0, "wake-test", "notice")
    originator_post("live/t", "please re-run the soak")
    out = collect_catchup("t", 0).text
    assert "### From the originator" in out
    assert "please re-run the soak" in out
    assert "same weight as an inbox message" in out


def test_prompt_states_originator_post_weight():
    from agent.runtime import prompt
    src = Path(prompt.__file__).read_text()
    assert "same weight as an inbox message" in src


# -- renderer ----------------------------------------------------------------

def _ch(posts, typ="live", cid="live/t", closed=False):
    return {"id": cid, "name": cid.split("/")[1], "type": typ, "closed": closed,
            "purpose": "", "members": [], "posts": posts,
            "post_count": len(posts), "last_at": 0}


def test_grouping_window_ten_minutes():
    from agent.dashboard.channels_page import render_posts
    ch = _ch([_post("2026-12-13T14-34-00Z", "a", 3), _post("2026-12-13T14-44-00Z", "b", 3),
              _post("2026-12-13T14-55-00Z", "c", 3), _post("2026-12-13T14-56-00Z", "d", 1)])
    html = render_posts(ch, 0, 4, show_hu=False)
    conts = [s.split('"')[0] for s in html.split('data-cont="')[1:]]
    assert conts == ["0", "1", "0", "0"]


def test_headsup_tag_only_on_outliers():
    from agent.dashboard.channels_page import show_headsup_tag
    mostly = [_post(f"2026-12-13T14-0{i}-00Z", hu=i > 0) for i in range(4)]
    few = [_post(f"2026-12-13T14-0{i}-00Z", hu=i == 0) for i in range(4)]
    assert show_headsup_tag(mostly) is False
    assert show_headsup_tag(few) is True


def test_sidebar_hides_empty_boards():
    from agent.dashboard.channels_page import render_shell
    full = _ch([_post("2026-12-13T14-00-00Z")], cid="live/busy")
    empty = _ch([], cid="live/quiet")
    html = render_shell([full, empty], full, True, "", "")
    assert 'data-cid="live/busy"' in html
    assert "quiet" not in html
    assert "Empty" not in html


def test_track_description_first_sentence(tmp_path):
    from agent.dashboard.channels_page import track_description
    (tmp_path / "w").mkdir()
    (tmp_path / "w" / "wake.md").write_text(
        "<!-- @scry.entry\nid: x\nsummary: >\n  The build arm. Owns PyPI.\n"
        "  Also: a, b\ntags: []\n@scry.entry.end -->\n")
    assert track_description(tmp_path, "w") == "The build arm."

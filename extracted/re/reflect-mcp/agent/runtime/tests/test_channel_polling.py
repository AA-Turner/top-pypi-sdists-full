# @scry.entry
# id: code.test-channel-polling~e493da76
# kind: code
# status: active
# weight: 0.85
# tags: ["scope:reflect", "reflect", "topic:channels", "channels",
#        "topic:tests", "tests", "_poll_channel_notices", "asyncio-polling",
#        "notice-injection", "client.query", "pytest", "pytest-asyncio",
#        "integration-test", "channels-v2"]
# summary: >
#   Integration tests for the _poll_channel_notices asyncio background task
#   in wake.py. Verifies that a seeded channel post causes client.query() to
#   be called with the notice text, that an empty channel board produces no
#   call, that a RuntimeError from client.query() is swallowed (never
#   propagates out of the task), and that the loop exits immediately when
#   _WAKE_ENDING is True at task start. 4 tests total.
#   Also: _poll_channel_notices test, asyncio polling integration, notice
#   delivery, client.query called, wake ending sentinel, channel polling task,
#   channels-v2 integration test.
# rationale: >
#   collect_pending_notices is already unit-tested (test_channels.py).
#   This file closes the gap between that pure-function coverage and the
#   actual delivery path: does wake.py's asyncio task call client.query()
#   with the right content? Without this, a silent break in the
#   collect->query bridge would not surface until a live wake.
# applies: >
#   changing _poll_channel_notices, changing channels.py notice format,
#   debugging notice delivery in production, reviewing channels v2 coverage
# seeded_questions:
#   - "Does _poll_channel_notices call client.query when a post is seeded?"
#   - "Is the asyncio polling loop tested?"
#   - "channels integration test client.query"
#   - "test _poll_channel_notices wake.py"
#   - "channel notice delivery integration"
# @scry.entry.end

"""Integration tests for the _poll_channel_notices asyncio task in wake.py.

Covers:
  - A seeded post causes client.query() to be called with notice text.
  - An empty board produces no client.query() call.
  - RuntimeError from client.query() is swallowed (task does not raise).
  - _WAKE_ENDING=True at task start causes the loop to exit without any
    client.query() call.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest
from unittest.mock import AsyncMock


# ── Shared fixture ────────────────────────────────────────────────────────────


@pytest.fixture()
def polling_tree(tmp_path: Path, monkeypatch):
    """Set up a minimal channels + tracks dir and patch globals for polling."""
    channels_root = tmp_path / "agent" / "channels"
    tracks_root = tmp_path / "agent" / "runtime" / "tracks"
    channels_root.mkdir(parents=True)
    (channels_root / "live").mkdir()
    (channels_root / "topics").mkdir()
    tracks_root.mkdir(parents=True)

    # Redirect channels.py's root resolution to tmp_path.
    monkeypatch.setattr(
        "agent.lib.channels.resolve_project_root", lambda: tmp_path
    )

    # Wake module globals: fast poll interval, test track, not ending.
    import agent.runtime.wake as wake_mod
    monkeypatch.setattr(wake_mod, "CHANNEL_POLL_INTERVAL_SECONDS", 0.01)
    monkeypatch.setattr(wake_mod, "REFLECT_TRACK", "test-track")
    monkeypatch.setattr(wake_mod, "REFLECT_INSTANCE", 0)
    monkeypatch.setattr(wake_mod, "_WAKE_ENDING", False)

    return tmp_path


# ── Helpers ───────────────────────────────────────────────────────────────────


def _make_live_board(root: Path, track: str) -> Path:
    board = root / "agent" / "channels" / "live" / track
    board.mkdir(parents=True, exist_ok=True)
    posts = board / "posts.jsonl"
    if not posts.exists():
        posts.touch()
    return board


def _append_post(
    board: Path,
    at: str,
    body: str,
    from_track: str = "other",
    instance: int = 1,
    heads_up: bool = False,
) -> None:
    posts_file = board / "posts.jsonl"
    record = {
        "at": at,
        "from": {"track": from_track, "instance": instance},
        "body": body,
        "heads_up": heads_up,
    }
    with open(posts_file, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record) + "\n")


def _give_marks(track: str = "test-track", instance: int = 0) -> None:
    """Give the reader its shown marks at the end of each channel, with
    the real functions (a reader with no mark is shown nothing)."""
    from agent.lib.channels import collect_notices, confirm_shown
    confirm_shown(collect_notices(track, instance), track, instance,
                  "wake-test", "notice")


def _mark(board: Path, track: str = "test-track", instance: int = 0) -> str:
    return (board / f".shown_{track}_{instance}").read_text()


async def _run_poll_once(wake_mod, client) -> None:
    """Start the polling task, let it tick at least once, then stop it."""
    task = asyncio.create_task(wake_mod._poll_channel_notices(client))
    # Wait longer than the poll interval to let one tick fire.
    await asyncio.sleep(0.1)
    wake_mod._WAKE_ENDING = True
    await asyncio.sleep(0.05)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


# ── Tests ─────────────────────────────────────────────────────────────────────


class TestPollChannelNotices:
    @pytest.mark.asyncio
    async def test_new_post_calls_client_query(
        self, polling_tree: Path, monkeypatch
    ) -> None:
        """A seeded post causes client.query() to be called with notice text."""
        import agent.runtime.wake as wake_mod

        board = _make_live_board(polling_tree, "test-track")
        _give_marks()
        _append_post(board, "2026-12-12T09-00-00Z", "hello from other")

        client = AsyncMock()
        await _run_poll_once(wake_mod, client)

        # Several polls ran; the post was handed over once.
        assert client.query.call_count == 1
        # The notice text should reference the posting track ("other").
        notice_text: str = client.query.call_args[0][0]
        assert "other" in notice_text
        # The return of client.query moves no mark (rule M14): the mark
        # moves when the model has answered, which
        # test_channel_shown_mark.py tests t to y cover.
        assert _mark(board) == "0\n"

    @pytest.mark.asyncio
    async def test_no_new_posts_no_client_query(
        self, polling_tree: Path, monkeypatch
    ) -> None:
        """An empty live board produces no client.query() call."""
        import agent.runtime.wake as wake_mod

        # Board exists but has no posts.
        _make_live_board(polling_tree, "test-track")

        client = AsyncMock()
        await _run_poll_once(wake_mod, client)

        client.query.assert_not_called()

    @pytest.mark.asyncio
    async def test_client_query_error_swallowed(
        self, polling_tree: Path, monkeypatch
    ) -> None:
        """A RuntimeError from client.query() is swallowed; task does not raise."""
        import agent.runtime.wake as wake_mod

        board = _make_live_board(polling_tree, "test-track")
        _give_marks()
        _append_post(board, "2026-12-12T09-00-00Z", "trigger notice")

        client = AsyncMock()
        client.query.side_effect = RuntimeError("SDK failure")

        # _run_poll_once must complete without raising — the error is swallowed.
        await _run_poll_once(wake_mod, client)

        # query was attempted despite the error.
        client.query.assert_called()
        # The hand-over failed: the mark stays and the post is still owed.
        assert _mark(board) == "0\n"

    @pytest.mark.asyncio
    async def test_wake_ending_true_at_start_no_query(
        self, polling_tree: Path, monkeypatch
    ) -> None:
        """_WAKE_ENDING=True before the task starts prevents any client.query() call."""
        import agent.runtime.wake as wake_mod

        # Flip the sentinel before creating the task.
        wake_mod._WAKE_ENDING = True

        board = _make_live_board(polling_tree, "test-track")
        _append_post(board, "2026-12-12T09-00-00Z", "should not deliver")

        client = AsyncMock()

        task = asyncio.create_task(wake_mod._poll_channel_notices(client))
        # Task should exit almost immediately because the while-condition is False.
        await asyncio.wait_for(task, timeout=1.0)

        client.query.assert_not_called()

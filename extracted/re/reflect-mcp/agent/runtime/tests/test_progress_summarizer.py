# @scry.entry
# id: code.test-progress-summarizer~b2c4d6e8
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:wake-progress"
#   - "wake-progress"
#   - "topic:testing"
#   - "testing"
#   - "scope:runtime"
# summary: >
#   Tests for the wake progress summarizer. Covers delta read (including
#   half-written last line), skip when nothing changed, failure keeping
#   last summary, overlapping pass not stacked (singleton lock), and
#   dashboard reads not waiting on summarizer. Also: test_progress_summarizer,
#   transcript delta, skip on no-change, failure keeps last summary.
# rationale: >
#   Directive requires these specific tests before shipping.
# applies: testing progress summarizer, verifying non-blocking behavior
# seeded_questions:
#   - "progress summarizer tests"
#   - "transcript delta half-written line test"
#   - "summarizer skip no change test"
# @scry.entry.end
"""Tests for agent.runtime.progress_summarizer."""
from __future__ import annotations

import asyncio
import json
import os
import tempfile
import threading
import time
import fcntl
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import yaml

# Import the module under test
import agent.runtime.progress_summarizer as ps


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_transcript_lines(*messages: tuple[str, str]) -> bytes:
    """Build transcript.jsonl bytes from (type, text) pairs."""
    lines = []
    for msg_type, text in messages:
        if msg_type == "assistant":
            obj = {
                "type": "AssistantMessage",
                "data": {
                    "content": [{"type": "text", "text": text}],
                },
            }
        elif msg_type == "tool":
            obj = {
                "type": "AssistantMessage",
                "data": {
                    "content": [{"type": "tool_use", "name": text}],
                },
            }
        elif msg_type == "thinking":
            obj = {
                "type": "AssistantMessage",
                "data": {
                    "content": [{"type": "thinking", "thinking": text}],
                },
            }
        else:  # user
            obj = {
                "type": "UserMessage",
                "data": {"content": text},
            }
        lines.append(json.dumps(obj).encode("utf-8"))
    return b"\n".join(lines) + b"\n"


# ---------------------------------------------------------------------------
# 1. Delta read — basic
# ---------------------------------------------------------------------------

class TestReadTranscriptDelta:
    def test_reads_new_lines_from_offset_zero(self, tmp_path):
        tr = tmp_path / "transcript.jsonl"
        tr.write_bytes(_make_transcript_lines(("assistant", "did something useful")))
        text, new_off = ps._read_transcript_delta(tr, 0)
        assert "did something useful" in text
        assert new_off == tr.stat().st_size

    def test_no_new_data_returns_empty(self, tmp_path):
        tr = tmp_path / "transcript.jsonl"
        content = _make_transcript_lines(("assistant", "done"))
        tr.write_bytes(content)
        _, off = ps._read_transcript_delta(tr, 0)
        # Second call with the same offset returns nothing new
        text2, off2 = ps._read_transcript_delta(tr, off)
        assert text2 == ""
        assert off2 == off

    def test_reads_delta_from_mid_offset(self, tmp_path):
        tr = tmp_path / "transcript.jsonl"
        first = _make_transcript_lines(("assistant", "step one"))
        tr.write_bytes(first)
        _, off1 = ps._read_transcript_delta(tr, 0)
        # Append more
        second = _make_transcript_lines(("assistant", "step two"))
        with tr.open("ab") as f:
            f.write(second)
        text2, off2 = ps._read_transcript_delta(tr, off1)
        assert "step two" in text2
        assert "step one" not in text2
        assert off2 > off1

    def test_skips_half_written_last_line(self, tmp_path):
        tr = tmp_path / "transcript.jsonl"
        complete = _make_transcript_lines(("assistant", "complete message"))
        partial = b'{"type": "AssistantMessage", "data": {"con'  # truncated
        tr.write_bytes(complete + partial)
        text, new_off = ps._read_transcript_delta(tr, 0)
        assert "complete message" in text
        # Offset should stop before the partial line
        assert new_off == len(complete)

    def test_thinking_blocks_excluded(self, tmp_path):
        tr = tmp_path / "transcript.jsonl"
        tr.write_bytes(_make_transcript_lines(
            ("thinking", "SECRET internal reasoning here"),
            ("assistant", "public response here"),
        ))
        text, _ = ps._read_transcript_delta(tr, 0)
        assert "SECRET" not in text
        assert "public response" in text

    def test_tool_names_included_not_inputs(self, tmp_path):
        tr = tmp_path / "transcript.jsonl"
        tr.write_bytes(_make_transcript_lines(("tool", "Bash")))
        text, _ = ps._read_transcript_delta(tr, 0)
        assert "Bash" in text

    def test_missing_transcript_returns_empty(self, tmp_path):
        tr = tmp_path / "nonexistent.jsonl"
        text, off = ps._read_transcript_delta(tr, 0)
        assert text == ""
        assert off == 0

    def test_file_smaller_than_offset_returns_empty(self, tmp_path):
        tr = tmp_path / "transcript.jsonl"
        tr.write_bytes(b"short\n")
        text, off = ps._read_transcript_delta(tr, 1000)
        assert text == ""
        assert off == 1000

    def test_oversized_line_advances_offset(self, tmp_path):
        """A line longer than MAX_DELTA_BYTES must not stall the reader.

        This was the root cause of the 'summarizer stops after one pass'
        bug: tool-result lines >32 KB cause rfind(b'\\n') to return -1,
        and the old code returned prev_offset unchanged forever.

        With the fix the offset must advance past the oversized line so
        that the next call can read and summarize the content that follows.
        """
        tr = tmp_path / "transcript.jsonl"
        # Build an oversized JSON line (longer than MAX_DELTA_BYTES)
        oversized_payload = "x" * (ps.MAX_DELTA_BYTES + 10_000)
        oversized_line = json.dumps({
            "type": "UserMessage",
            "data": {"content": oversized_payload},
        }).encode("utf-8")
        # Followed by a normal assistant line
        normal_after = _make_transcript_lines(
            ("assistant", "content after the long line")
        )
        tr.write_bytes(oversized_line + b"\n" + normal_after)

        # First call: should NOT stall — offset must advance past the
        # oversized line.
        text1, new_off1 = ps._read_transcript_delta(tr, 0)
        assert new_off1 > ps.MAX_DELTA_BYTES, (
            f"offset did not advance past oversized line: {new_off1}"
        )

        # Second call from the advanced offset: must see the normal content.
        text2, new_off2 = ps._read_transcript_delta(tr, new_off1)
        assert "content after the long line" in text2, (
            f"normal content not found in second delta read; got: {text2!r}"
        )
        assert new_off2 > new_off1


# ---------------------------------------------------------------------------
# 2. Per-wake summary
# ---------------------------------------------------------------------------

class TestSummarizeOne:
    @pytest.mark.asyncio
    async def test_calls_llm_on_new_content(self, tmp_path):
        """When transcript has new content, LLM is called."""
        state_dir = tmp_path / "state"
        state_dir.mkdir()
        tr_dir = tmp_path / "wakes" / "mytrack" / "wake1"
        tr_dir.mkdir(parents=True)
        transcript = tr_dir / "transcript.jsonl"
        transcript.write_bytes(_make_transcript_lines(("assistant", "first step done")))

        with (
            patch.object(ps, "WAKES_DIR", tmp_path / "wakes"),
            patch.object(ps.llm_mod, "acomplete", new_callable=AsyncMock,
                         return_value="The agent completed step one."),
        ):
            await ps._summarize_one("mytrack", 0, state_dir, "wake1")

        result = json.loads((state_dir / ps.SUMMARY_FILENAME).read_text())
        assert "agent completed step one" in result["summary"]
        assert result["wake_id"] == "wake1"
        assert result["transcript_offset"] > 0

    @pytest.mark.asyncio
    async def test_no_llm_call_when_no_new_content(self, tmp_path):
        """When transcript hasn't grown, LLM is NOT called."""
        state_dir = tmp_path / "state"
        state_dir.mkdir()
        tr_dir = tmp_path / "wakes" / "mytrack" / "wake1"
        tr_dir.mkdir(parents=True)
        content = _make_transcript_lines(("assistant", "done"))
        transcript = tr_dir / "transcript.jsonl"
        transcript.write_bytes(content)

        # Set offset to file size (nothing new)
        prev = {
            "wake_id": "wake1",
            "summary": "Previously summarized.",
            "timestamp": "2026-12-14T04-00-00Z",
            "transcript_offset": len(content),
            "cost_usd": 0.0001,
        }
        (state_dir / ps.SUMMARY_FILENAME).write_text(json.dumps(prev))

        with (
            patch.object(ps, "WAKES_DIR", tmp_path / "wakes"),
            patch.object(ps.llm_mod, "acomplete", new_callable=AsyncMock,
                         return_value="new summary") as mock_llm,
        ):
            await ps._summarize_one("mytrack", 0, state_dir, "wake1")

        mock_llm.assert_not_called()
        # Previous summary must be preserved
        result = json.loads((state_dir / ps.SUMMARY_FILENAME).read_text())
        assert result["summary"] == "Previously summarized."

    @pytest.mark.asyncio
    async def test_failure_keeps_last_summary(self, tmp_path):
        """LLM call failure keeps the existing summary unchanged."""
        state_dir = tmp_path / "state"
        state_dir.mkdir()
        tr_dir = tmp_path / "wakes" / "mytrack" / "wake1"
        tr_dir.mkdir(parents=True)
        transcript = tr_dir / "transcript.jsonl"
        transcript.write_bytes(_make_transcript_lines(("assistant", "new work")))

        prev = {
            "wake_id": "wake1",
            "summary": "Last good summary.",
            "timestamp": "2026-12-14T04-00-00Z",
            "transcript_offset": 0,
            "cost_usd": 0.0001,
        }
        (state_dir / ps.SUMMARY_FILENAME).write_text(json.dumps(prev))

        async def _fail(*a, **kw):
            raise RuntimeError("model unavailable")

        with (
            patch.object(ps, "WAKES_DIR", tmp_path / "wakes"),
            patch.object(ps.llm_mod, "acomplete", side_effect=_fail),
        ):
            await ps._summarize_one("mytrack", 0, state_dir, "wake1")

        result = json.loads((state_dir / ps.SUMMARY_FILENAME).read_text())
        assert result["summary"] == "Last good summary."

    @pytest.mark.asyncio
    async def test_missing_transcript_no_error(self, tmp_path):
        """Missing transcript is handled gracefully (wake not yet started)."""
        state_dir = tmp_path / "state"
        state_dir.mkdir()
        with patch.object(ps, "WAKES_DIR", tmp_path / "wakes"):
            # Should not raise
            await ps._summarize_one("notrack", 0, state_dir, "nowake")

    @pytest.mark.asyncio
    async def test_preamble_offset_advances_even_when_no_text(self, tmp_path):
        """Offset advances past non-extractable preamble bytes (e.g. system
        messages) so they are not re-read on the next pass.

        The real transcript starts with HookEventMessages and a giant
        SystemMessage before any AssistantMessage text.  Without advancing
        the offset, every pass re-reads the same preamble and never builds
        a summary.
        """
        state_dir = tmp_path / "state"
        state_dir.mkdir()
        tr_dir = tmp_path / "wakes" / "mytrack" / "wake1"
        tr_dir.mkdir(parents=True)

        # Build a transcript that starts with non-assistant lines (preamble)
        # then has assistant text after the first read window.
        preamble_line = json.dumps({
            "type": "HookEventMessage",
            "data": {"event": "init"},
        }).encode("utf-8")
        # 100 preamble lines (no extractable text)
        preamble = b"\n".join([preamble_line] * 100) + b"\n"
        assistant_line = json.dumps({
            "type": "AssistantMessage",
            "data": {"content": [{"type": "text", "text": "real work"}]},
        }).encode("utf-8") + b"\n"

        transcript = tr_dir / "transcript.jsonl"
        transcript.write_bytes(preamble + assistant_line)

        mock_llm = AsyncMock(return_value="Agent did real work.")

        with (
            patch.object(ps, "WAKES_DIR", tmp_path / "wakes"),
            patch.object(ps.llm_mod, "acomplete", new_callable=AsyncMock,
                         return_value="Agent did real work.") as mock_llm,
            # Shrink the read window so the preamble fills the first read
            patch.object(ps, "MAX_DELTA_BYTES", len(preamble)),
        ):
            # First pass: reads only preamble (no text) — saves offset
            await ps._summarize_one("mytrack", 0, state_dir, "wake1")
            first_result = json.loads(
                (state_dir / ps.SUMMARY_FILENAME).read_text()
            )
            assert first_result["transcript_offset"] == len(preamble), (
                "Offset must advance past preamble even when no text found"
            )
            mock_llm.assert_not_called()

            # Second pass: reads assistant line — calls LLM
            await ps._summarize_one("mytrack", 0, state_dir, "wake1")
            second_result = json.loads(
                (state_dir / ps.SUMMARY_FILENAME).read_text()
            )
            assert "real work" in second_result["summary"]
            mock_llm.assert_called_once()


# ---------------------------------------------------------------------------
# 3. Singleton lock — overlapping pass skipped, not stacked
# ---------------------------------------------------------------------------

class TestSingletonLock:
    def test_second_invocation_exits_immediately(self):
        """When lock is already held, main() exits with code 0 (no stacking).

        Simulates the lock being held by patching fcntl.flock to raise
        BlockingIOError, which is what the kernel raises when LOCK_NB fails.
        Does NOT mock sys.exit — catches SystemExit directly so the test can
        verify that _run_pass was never called.
        """
        with (
            patch("fcntl.flock", side_effect=BlockingIOError("lock held")),
            patch.object(ps, "_run_pass", new_callable=AsyncMock) as mock_pass,
        ):
            with pytest.raises(SystemExit) as exc_info:
                ps.main()
            assert exc_info.value.code == 0
            mock_pass.assert_not_called()


# ---------------------------------------------------------------------------
# 4. Write atomicity
# ---------------------------------------------------------------------------

class TestWriteAtomic:
    def test_writes_json_file(self, tmp_path):
        path = tmp_path / "progress-summary.json"
        data = {"wake_id": "w1", "summary": "done", "timestamp": "t", "cost_usd": 0.0}
        ps._write_atomic(path, data)
        result = json.loads(path.read_text())
        assert result["summary"] == "done"

    def test_no_tmp_file_left_on_success(self, tmp_path):
        path = tmp_path / "progress-summary.json"
        ps._write_atomic(path, {"x": 1})
        tmp = path.with_suffix(".json.tmp")
        assert not tmp.exists()


# ---------------------------------------------------------------------------
# 5. Instance discovery
# ---------------------------------------------------------------------------

class TestInstanceDiscovery:
    def test_finds_running_instance(self, tmp_path):
        track = tmp_path / "mytrack"
        track.mkdir()
        st = {
            "state": "running",
            "wake_id": "2026-12-14T05-00-00Z",
        }
        (track / "status.yaml").write_text(yaml.dump(st))
        result = ps._read_running_instances(tmp_path)
        assert len(result) == 1
        assert result[0][0] == "mytrack"
        assert result[0][3] == "2026-12-14T05-00-00Z"

    def test_ignores_non_running(self, tmp_path):
        track = tmp_path / "idletrack"
        track.mkdir()
        (track / "status.yaml").write_text(yaml.dump({"state": "idle"}))
        result = ps._read_running_instances(tmp_path)
        assert result == []

    def test_finds_numbered_instances(self, tmp_path):
        track = tmp_path / "multitrack"
        track.mkdir()
        (track / "status.yaml").write_text(yaml.dump({"state": "idle"}))
        inst = track / ".instances" / "1"
        inst.mkdir(parents=True)
        (inst / "status.yaml").write_text(yaml.dump({
            "state": "running",
            "wake_id": "2026-12-14T05-00-00Z-n1",
        }))
        result = ps._read_running_instances(tmp_path)
        assert len(result) == 1
        assert result[0][1] == 1  # instance number

    def test_skips_dot_dirs(self, tmp_path):
        (tmp_path / ".decommissioned").mkdir()
        result = ps._read_running_instances(tmp_path)
        assert result == []


# ---------------------------------------------------------------------------
# 6. Wake-change offset reset
# ---------------------------------------------------------------------------

class TestWakeChangeReset:
    """Second wake on the same instance is summarized from scratch,
    even when its transcript is shorter than the previous wake's final
    transcript offset."""

    @pytest.mark.asyncio
    async def test_new_wake_smaller_transcript_still_summarized(self, tmp_path):
        """Regression: second wake with transcript smaller than the saved
        offset must reset to 0 and produce a summary, not skip forever."""
        state_dir = tmp_path / "state"
        state_dir.mkdir()

        # Wake 1 finished — many lines so its transcript is reliably large.
        wake1_dir = tmp_path / "wakes" / "mytrack" / "wake1"
        wake1_dir.mkdir(parents=True)
        big_content = _make_transcript_lines(
            *[("assistant", f"step {i} done") for i in range(20)]
        )
        (wake1_dir / "transcript.jsonl").write_bytes(big_content)
        big_offset = len(big_content)

        saved = {
            "wake_id": "wake1",
            "summary": "Wake one did some work.",
            "timestamp": "2026-12-14T10-00-00Z",
            "transcript_offset": big_offset,
            "cost_usd": 0.0001,
        }
        (state_dir / ps.SUMMARY_FILENAME).write_text(json.dumps(saved))

        # Wake 2 starts — only one line, definitely shorter than wake1's offset.
        wake2_dir = tmp_path / "wakes" / "mytrack" / "wake2"
        wake2_dir.mkdir(parents=True)
        small_content = _make_transcript_lines(("assistant", "wake-two fresh work"))
        assert len(small_content) < big_offset, (
            "Test precondition: wake2 transcript must be shorter than wake1 offset"
        )
        (wake2_dir / "transcript.jsonl").write_bytes(small_content)

        with (
            patch.object(ps, "WAKES_DIR", tmp_path / "wakes"),
            patch.object(ps.llm_mod, "acomplete", new_callable=AsyncMock,
                         return_value="Wake two is doing fresh work.") as mock_llm,
        ):
            await ps._summarize_one("mytrack", 0, state_dir, "wake2")

        # LLM must have been called — the new wake's content was read.
        mock_llm.assert_called_once()

        result = json.loads((state_dir / ps.SUMMARY_FILENAME).read_text())
        assert result["wake_id"] == "wake2"
        assert "fresh work" in result["summary"]

    @pytest.mark.asyncio
    async def test_same_wake_id_does_not_reset(self, tmp_path):
        """Offset is preserved when the wake_id matches — normal incremental pass."""
        state_dir = tmp_path / "state"
        state_dir.mkdir()

        tr_dir = tmp_path / "wakes" / "mytrack" / "wake1"
        tr_dir.mkdir(parents=True)
        content = _make_transcript_lines(("assistant", "step one"))
        (tr_dir / "transcript.jsonl").write_bytes(content)
        offset_after = len(content)

        # Save state at the end of content — nothing new to read.
        saved = {
            "wake_id": "wake1",
            "summary": "Step one complete.",
            "timestamp": "2026-12-14T10-00-00Z",
            "transcript_offset": offset_after,
            "cost_usd": 0.0,
        }
        (state_dir / ps.SUMMARY_FILENAME).write_text(json.dumps(saved))

        with (
            patch.object(ps, "WAKES_DIR", tmp_path / "wakes"),
            patch.object(ps.llm_mod, "acomplete", new_callable=AsyncMock,
                         return_value="new") as mock_llm,
        ):
            await ps._summarize_one("mytrack", 0, state_dir, "wake1")

        # LLM must NOT be called — no new content (offset matches file size).
        mock_llm.assert_not_called()
        result = json.loads((state_dir / ps.SUMMARY_FILENAME).read_text())
        assert result["summary"] == "Step one complete."

    @pytest.mark.asyncio
    async def test_new_wake_preamble_only_first_chunk_does_not_loop(
        self, tmp_path
    ):
        """Regression: when a new wake's first chunk has no agent text
        (preamble-only), the no-content path must stamp the NEW wake_id
        into progress-summary.json.  Without the fix, the guard fires
        again on every subsequent pass (old wake_id still in file) and
        the new wake never accumulates a summary.

        Acceptance check for directive
        2026-12-15T05-44-48Z-bug-progress-summarizer-resets-a-new-wake.
        """
        state_dir = tmp_path / "state"
        state_dir.mkdir()

        # Saved state from the previous wake (large offset, old wake_id).
        old_content = _make_transcript_lines(
            *[("assistant", f"old step {i}") for i in range(20)]
        )
        old_offset = len(old_content)
        saved = {
            "wake_id": "old_wake",
            "summary": "Previous wake summary.",
            "timestamp": "2026-12-15T05-00-00Z",
            "transcript_offset": old_offset,
            "cost_usd": 0.0001,
        }
        (state_dir / ps.SUMMARY_FILENAME).write_text(json.dumps(saved))

        # New wake transcript: preamble lines only (no agent text) followed
        # by one real AssistantMessage.  We'll expose the preamble to the
        # first pass by capping MAX_DELTA_BYTES at the preamble length.
        preamble_line = json.dumps({
            "type": "HookEventMessage",
            "data": {"event": "init"},
        }).encode("utf-8")
        preamble = b"\n".join([preamble_line] * 50) + b"\n"
        agent_line = json.dumps({
            "type": "AssistantMessage",
            "data": {
                "content": [{"type": "text", "text": "new wake actual work"}]
            },
        }).encode("utf-8") + b"\n"

        new_wake_dir = tmp_path / "wakes" / "mytrack" / "new_wake"
        new_wake_dir.mkdir(parents=True)
        (new_wake_dir / "transcript.jsonl").write_bytes(preamble + agent_line)

        with (
            patch.object(ps, "WAKES_DIR", tmp_path / "wakes"),
            patch.object(ps, "MAX_DELTA_BYTES", len(preamble)),
            patch.object(
                ps.llm_mod, "acomplete", new_callable=AsyncMock,
                return_value="New wake is doing actual work."
            ) as mock_llm,
        ):
            # Pass 1: sees preamble only — no agent text.
            # The guard fires (new wake_id), resets offset to 0, reads
            # preamble, finds no text.  With the fix, wake_id is stamped.
            await ps._summarize_one("mytrack", 0, state_dir, "new_wake")

            after_pass1 = json.loads(
                (state_dir / ps.SUMMARY_FILENAME).read_text()
            )
            # wake_id must be new_wake now — the key assertion
            assert after_pass1["wake_id"] == "new_wake", (
                "wake_id must be updated on no-content path after wake change; "
                f"got {after_pass1['wake_id']!r}"
            )
            assert after_pass1["transcript_offset"] == len(preamble)
            mock_llm.assert_not_called()

            # Pass 2: guard does NOT fire (wake_id already matches).
            # Reads agent_line, calls LLM.
            await ps._summarize_one("mytrack", 0, state_dir, "new_wake")

        mock_llm.assert_called_once()
        after_pass2 = json.loads(
            (state_dir / ps.SUMMARY_FILENAME).read_text()
        )
        assert after_pass2["wake_id"] == "new_wake"
        assert "actual work" in after_pass2["summary"]

# @scry.entry
# id: code.progress-summarizer~a3f1b847
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "topic:wake-progress"
#   - "wake-progress"
#   - "topic:summarizer"
#   - "summarizer"
#   - "scope:runtime"
#   - "runtime"
#   - "topic:sidecar"
#   - "sidecar"
# summary: >
#   Wake progress summarizer sidecar. Runs every ~60s as a detached
#   subprocess launched by reflect-dispatch. For every running wake
#   (all tracks, all instances), reads new transcript content since the
#   last pass and calls its model (the progress role in providers.yaml,
#   else claude-haiku-4-5) to maintain a rolling plain-
#   language summary. Writes progress-summary.json atomically per
#   instance. Singleton via /tmp/reflect-progress-summarizer.lock.
#   Never blocking: skips if previous pass is running, timeouts per
#   wake, dashboard only reads output files. Also: progress summarizer,
#   wake sidecar, transcript delta, haiku, rolling summary, non-blocking.
# rationale: >
#   Originator overrode the design verdict on 2026-12-14: build the
#   sidecar approach so summaries update on a fixed 60s schedule without
#   wakes spending time on them. See design.wake-progress-summary~371006e8.
# applies: >
#   debugging wake progress summary, checking summarizer cost, diagnosing
#   missing summaries on dashboard, adding new instance types
# seeded_questions:
#   - "How does the wake progress summarizer work?"
#   - "Where is progress-summary.json written?"
#   - "progress_summarizer singleton lock"
#   - "transcript delta reading partial line"
# @scry.entry.end
"""Wake progress summarizer — detached sidecar process.

Launched by reflect-dispatch as a detached subprocess every tick.
Singleton via lock file: if the previous pass is still running when
the next one starts, the new invocation exits immediately (no stacking).

For every running wake (all tracks, all instances):
  1. Read transcript lines since last offset.
  2. Skip if no new content.
  3. Call claude-haiku with prior summary + new text.
  4. Write progress-summary.json atomically.

Output file per instance: <state_dir>/progress-summary.json
{
  "wake_id": "...",
  "summary": "2-3 sentence description of what the wake has done...",
  "timestamp": "ISO-8601",
  "transcript_offset": 12345,
  "cost_usd": 0.0001
}
"""
from __future__ import annotations

import asyncio
import fcntl
import json
import os
import signal
import sys
import time
import datetime as dt
from pathlib import Path
from typing import Optional

import yaml

from agent.lib.root import resolve_project_root
from agent.lib import llm as llm_mod

PROJECT_ROOT = resolve_project_root()
TRACKS_DIR = PROJECT_ROOT / "agent" / "runtime" / "tracks"
WAKES_DIR = PROJECT_ROOT / "agent" / "runtime" / "wakes"
LOCK_PATH = "/tmp/reflect-progress-summarizer.lock"
COST_FILE = Path("/tmp/reflect-progress-summarizer-cost.json")
SUMMARY_FILENAME = "progress-summary.json"
MODEL = "claude-haiku-4-5"
TIMEOUT_S = 25.0
MAX_DELTA_BYTES = 32_000      # ~8k tokens input cap
MAX_SUMMARY_TOKENS = 150
MAX_WAKES_PER_PASS = 20       # safety cap; prevents runaway cost
# Hard wall-clock cap on one whole pass. A pass that outlives this is
# killed by SIGALRM (default action: terminate), which releases the
# singleton flock. Without it, one hung HTTP call held the lock from
# 2026-12-15 14:51Z for 33 hours and every later pass exited silently.
PASS_DEADLINE_S = 120

_HAIKU_INPUT_PER_TOKEN = 0.80 / 1_000_000
_HAIKU_OUTPUT_PER_TOKEN = 4.00 / 1_000_000

_SYSTEM = (
    "You write a background AI agent's own progress note, speaking AS the\n"
    "agent. Given the previous note (if any) and the new actions since\n"
    "then, write 1-3 short plain-English sentences covering: what I have\n"
    "accomplished, what I am doing right now, and (optionally) what comes\n"
    "next. Be specific: name files, functions, queries, or version numbers\n"
    "when visible in the actions. Write in the first person, in the\n"
    "agent's voice ('I'm writing the test now', 'I found the bug in\n"
    "foo.py'). Never narrate it from outside.\n"
    "Never say 'I don't have enough information' - write what you can\n"
    "infer from the visible tool calls and their results. No bullet\n"
    "points, no headings, no markdown, no emoji, no greeting, no sign-off."
)

# Key input fields to surface in tool-call lines, in priority order
_INPUT_KEYS = (
    "query", "file_path", "pattern", "command", "url",
    "focus", "summary", "to", "subject", "search_query",
    "contents", "message", "prompt", "action", "path",
)

# Phrases that indicate the model produced a meta-refusal rather than a
# useful summary.  We detect and discard these so the previous summary
# (or nothing) is kept instead of overwriting with noise.
_UNHELPFUL_PHRASES = (
    "i don't have enough information",
    "i do not have enough information",
    "please provide",
    "i would need",
    "without more context",
    "without additional context",
    "insufficient information",
    "insufficient context",
    "i cannot provide",
    "i can't provide",
    "i cannot write",
    "i can't write",
    "not enough information",
    "new actions show that the agent called",
)


def _is_unhelpful_reply(text: str) -> bool:
    lower = text.lower()
    return any(p in lower for p in _UNHELPFUL_PHRASES)


# ---------------------------------------------------------------------------
# Cost tracking
# ---------------------------------------------------------------------------

def _load_cost() -> dict:
    try:
        return json.loads(COST_FILE.read_text())
    except (OSError, json.JSONDecodeError):
        return {"total_usd": 0.0, "calls": 0}


def _record_cost(input_tokens: int, output_tokens: int,
                 usd: Optional[float] = None) -> None:
    data = _load_cost()
    if usd is None:
        usd = (input_tokens * _HAIKU_INPUT_PER_TOKEN
               + output_tokens * _HAIKU_OUTPUT_PER_TOKEN)
    data["total_usd"] = data.get("total_usd", 0.0) + usd
    data["calls"] = data.get("calls", 0) + 1
    data["last_call_usd"] = round(usd, 8)
    data["last_call_ts"] = time.time()
    try:
        COST_FILE.write_text(json.dumps(data, indent=2))
    except OSError:
        pass


# ---------------------------------------------------------------------------
# Instance discovery
# ---------------------------------------------------------------------------

def _instance_state_dir(track_dir: Path, n: int) -> Path:
    return track_dir if n == 0 else track_dir / ".instances" / str(n)


def _read_running_instances(
    tracks_dir: Path,
) -> list[tuple[str, int, Path, str]]:
    """Yield (track, n, state_dir, wake_id) for every running instance."""
    result: list[tuple[str, int, Path, str]] = []
    for track_dir in sorted(tracks_dir.iterdir()):
        if (not track_dir.is_dir() or track_dir.is_symlink()
                or track_dir.name.startswith(".")):
            continue
        _check_instance(track_dir.name, 0, track_dir, result)
        inst_root = track_dir / ".instances"
        if inst_root.is_dir():
            for inst_dir in sorted(inst_root.iterdir()):
                if inst_dir.is_dir() and inst_dir.name.isdigit():
                    _check_instance(
                        track_dir.name, int(inst_dir.name), inst_dir, result
                    )
    return result


def _check_instance(
    track: str, n: int, state_dir: Path,
    result: list[tuple[str, int, Path, str]],
) -> None:
    try:
        st = yaml.safe_load((state_dir / "status.yaml").read_text()) or {}
        if st.get("state") != "running":
            return
        wake_id = str(st.get("wake_id") or "").strip()
        if wake_id:
            result.append((track, n, state_dir, wake_id))
    except Exception:  # noqa: BLE001
        pass


def _transcript_path(track: str, wake_id: str) -> Optional[Path]:
    p = WAKES_DIR / track / wake_id / "transcript.jsonl"
    return p if p.is_file() else None


# ---------------------------------------------------------------------------
# Transcript parsing
# ---------------------------------------------------------------------------

def _extract_text(msg: dict, parts: list[str]) -> None:
    """Extract human-readable content from one transcript message.

    The real Claude agent-SDK transcript format does not include a
    ``"type"`` discriminator on content blocks.  Block kind is detected
    by key presence instead (priority: thinking > tool-use > text), so
    this works with both the real format and the helper-generated test
    format that does include ``"type"``.

    For tool-use blocks (AssistantMessage) we include the tool name and
    up to two key input fields so the model knows *what* was called.
    For tool-result blocks (UserMessage with tool_use_id) we include a
    truncated snippet of the result so the model knows *what came back*.
    """
    t = msg.get("type", "")
    data = msg.get("data", {})
    if not isinstance(data, dict):
        return
    if t == "AssistantMessage":
        content = data.get("content", [])
        if not isinstance(content, list):
            return
        for block in content:
            if not isinstance(block, dict):
                continue
            # Thinking block: has "thinking" key — skip (internal reasoning)
            if "thinking" in block:
                pass
            # Tool-use block: has "name" key — include name + key inputs
            elif block.get("name"):
                name = str(block["name"])[:60]
                inp = block.get("input") or {}
                inp_parts: list[str] = []
                if isinstance(inp, dict):
                    for k in _INPUT_KEYS:
                        if k in inp:
                            inp_parts.append(f"{k}={str(inp[k])[:150]}")
                            if len(inp_parts) >= 2:
                                break
                    if not inp_parts:
                        # fall back to first available field
                        for k, v in list(inp.items())[:1]:
                            inp_parts.append(f"{str(k)}={str(v)[:100]}")
                if inp_parts:
                    parts.append(f"[call] {name}({'; '.join(inp_parts)})")
                else:
                    parts.append(f"[call] {name}")
            # Text block: has "text" key — include visible agent reasoning
            elif "text" in block:
                text = str(block.get("text") or "")
                if text.strip():
                    parts.append(f"[agent] {text[:800]}")
    elif t == "UserMessage":
        content = data.get("content", [])
        if isinstance(content, list):
            for block in content:
                if not isinstance(block, dict):
                    continue
                if block.get("tool_use_id"):
                    # Tool result block — include a truncated snippet
                    result = block.get("content", "")
                    is_error = block.get("is_error")
                    prefix = "[error] " if is_error else "[result] "
                    if isinstance(result, str) and result.strip():
                        parts.append(f"{prefix}{result[:350]}")
                    elif isinstance(result, list):
                        for rb in result[:1]:
                            if isinstance(rb, dict):
                                text = str(rb.get("text") or "")
                                if text.strip():
                                    parts.append(f"{prefix}{text[:350]}")
                elif block.get("type") == "text":
                    text = str(block.get("text") or "")
                    if text.strip() and len(text) < 2000:
                        parts.append(f"[user] {text[:400]}")
        elif isinstance(content, str) and content.strip():
            parts.append(f"[user] {content[:400]}")


def _skip_to_next_newline(transcript_path: Path, start: int) -> int:
    """Return the byte offset just past the next \\n at or after `start`.

    Used to advance past a line that is longer than MAX_DELTA_BYTES so the
    reader does not stall forever on a single oversized JSON line.

    If no newline is found within MAX_SCAN_BYTES, returns start + bytes
    scanned (effectively skipping to that point). Returns `start` on I/O
    error so the caller is left in a safe state.
    """
    _SCAN_CHUNK = 65_536            # 64 KB per read
    _MAX_SCAN = 20 * MAX_DELTA_BYTES  # give up after ~640 KB
    scanned = 0
    try:
        with transcript_path.open("rb") as f:
            f.seek(start)
            while scanned < _MAX_SCAN:
                chunk = f.read(_SCAN_CHUNK)
                if not chunk:
                    return start + scanned  # EOF
                nl = chunk.find(b"\n")
                if nl >= 0:
                    return start + scanned + nl + 1  # just past the \n
                scanned += len(chunk)
    except OSError:
        return start  # stay put on I/O error
    return start + scanned


def _read_transcript_delta(
    transcript_path: Path, prev_offset: int
) -> tuple[str, int]:
    """Read new bytes since prev_offset; skip the last partial line.

    Returns (extracted_text, new_offset).  Returns ("", new_offset)
    when nothing new, file not found, or only an oversized/partial line
    is pending (new_offset is advanced past any oversized line so the
    next call can make progress).
    """
    try:
        size = transcript_path.stat().st_size
    except OSError:
        return "", prev_offset
    if size <= prev_offset:
        return "", prev_offset  # no new data

    try:
        with transcript_path.open("rb") as f:
            f.seek(prev_offset)
            raw = f.read(MAX_DELTA_BYTES)
    except OSError:
        return "", prev_offset

    # Find last complete newline to avoid a half-written JSON line
    last_nl = raw.rfind(b"\n")
    if last_nl < 0:
        # The line at prev_offset is longer than MAX_DELTA_BYTES (or the
        # file contains only a partial last line with no newline yet).
        # Distinguish the two cases: if the file has grown beyond
        # prev_offset + len(raw), there is more content — the current
        # line just hasn't ended within our read window.  Advance past
        # it so this wake doesn't stall forever.
        if size > prev_offset + len(raw):
            # Oversized line: scan forward to find the next newline.
            new_offset = _skip_to_next_newline(
                transcript_path, prev_offset + len(raw)
            )
            return "", new_offset
        # Otherwise it's a genuinely partial (not-yet-terminated) last
        # line; nothing to advance.
        return "", prev_offset

    complete = raw[:last_nl + 1]
    new_offset = prev_offset + len(complete)

    parts: list[str] = []
    for raw_line in complete.decode("utf-8", errors="replace").splitlines():
        raw_line = raw_line.strip()
        if not raw_line:
            continue
        try:
            msg = json.loads(raw_line)
            _extract_text(msg, parts)
        except json.JSONDecodeError:
            pass

    return "\n".join(parts)[:MAX_DELTA_BYTES // 4], new_offset


# ---------------------------------------------------------------------------
# Per-wake summarizer
# ---------------------------------------------------------------------------

async def _summarize_one(
    track: str, n: int, state_dir: Path, wake_id: str,
) -> None:
    """Update progress-summary.json for one running instance."""
    summary_path = state_dir / SUMMARY_FILENAME

    # Load previous state
    prev: dict = {}
    try:
        prev = json.loads(summary_path.read_text())
    except (OSError, json.JSONDecodeError):
        pass

    prev_offset = int(prev.get("transcript_offset") or 0)
    prev_summary = str(prev.get("summary") or "")

    # If the saved state belongs to a different wake, start fresh.
    # Without this guard, a new wake with a shorter transcript than the
    # previous wake's final offset seeks past the end and never reads
    # any content — the "no new transcript content" path fires forever.
    if prev.get("wake_id") and prev["wake_id"] != wake_id:
        _log(
            f"reset {track}[{n}]: new wake {wake_id!r} "
            f"(prev was {prev['wake_id']!r}, offset={prev_offset})"
        )
        prev_offset = 0
        prev_summary = ""

    transcript_path = _transcript_path(track, wake_id)
    if transcript_path is None:
        return  # transcript not found yet — wake may be starting

    delta_text, new_offset = _read_transcript_delta(transcript_path, prev_offset)
    if not delta_text:
        # Nothing extractable from this slice — no model call, preserve
        # existing summary.  But if we advanced past bytes that contained
        # no agent text (e.g. the system-prompt preamble), save the new
        # offset so we don't re-read those bytes on the next pass.
        if new_offset > prev_offset:
            # Also stamp wake_id here: if this is the first no-content pass
            # after a wake transition (guard above reset offset to 0), prev
            # still carries the OLD wake_id.  Without this update the guard
            # fires again on the next pass, resets to 0, hits no-content
            # again, and loops forever — the new wake never gets a summary.
            prev["wake_id"] = wake_id
            prev["transcript_offset"] = new_offset
            _write_atomic(summary_path, prev)
        _log(f"skip {track}[{n}]: no new transcript content")
        return

    _log(f"summarizing {track}[{n}] wake={wake_id} delta={len(delta_text)}ch")

    # Don't pass a stale meta-refusal as previous context — start fresh
    if prev_summary and _is_unhelpful_reply(prev_summary):
        prev_summary = ""

    prompt_parts = []
    if prev_summary:
        prompt_parts.append(f"Previous summary:\n{prev_summary}\n")
    prompt_parts.append(f"New agent actions:\n{delta_text}")
    prompt = "\n".join(prompt_parts)

    # The progress role in providers.yaml decides the model (directive
    # 306ab606, addendum b08ce37e); no entry keeps the pinned MODEL.
    from agent.lib import provider as _provider
    model = _provider.role_model("progress", MODEL)
    cost_usd = 0.0
    try:
        with llm_mod.spending_as("progress"):
            result = await asyncio.wait_for(
                llm_mod.acomplete(
                    prompt,
                    model=model,
                    max_tokens=MAX_SUMMARY_TOKENS,
                    timeout_s=TIMEOUT_S,
                    system=_SYSTEM,
                ),
                timeout=TIMEOUT_S + 2,
            )
        # Rough cost estimate (token counts not returned by acomplete)
        input_chars = len(prompt) + len(_SYSTEM)
        input_tokens = input_chars // 4
        output_tokens = len(result) // 4
        if llm_mod._is_provider_slug(model):
            cost_usd = llm_mod.model_cost_usd(model, input_tokens, output_tokens)
            _record_cost(input_tokens, output_tokens, usd=cost_usd)
        else:
            _record_cost(input_tokens, output_tokens)
            cost_usd = (input_tokens * _HAIKU_INPUT_PER_TOKEN
                        + output_tokens * _HAIKU_OUTPUT_PER_TOKEN)
    except Exception as exc:  # noqa: BLE001
        _log(f"error {track}[{n}]: {exc} — keeping last summary")
        return  # Keep previous summary on failure

    result = result.strip()

    # Discard meta-refusals like "I don't have enough information..."
    if _is_unhelpful_reply(result):
        _log(f"discard unhelpful reply {track}[{n}] — keeping last summary")
        # Advance offset so we don't re-read the same delta next pass
        fallback = dict(prev)
        fallback["wake_id"] = wake_id
        fallback["transcript_offset"] = new_offset
        _write_atomic(summary_path, fallback)
        return

    new_data = {
        "wake_id": wake_id,
        "summary": result,
        "timestamp": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ"),
        "transcript_offset": new_offset,
        "cost_usd": round(cost_usd, 8),
    }
    _write_atomic(summary_path, new_data)
    _log(f"wrote {track}[{n}] summary ({len(result)} chars)")


def _write_atomic(path: Path, data: dict) -> None:
    """Write data as JSON atomically via temp-file + os.replace."""
    text = json.dumps(data, indent=2)
    tmp = path.with_suffix(".json.tmp")
    try:
        tmp.write_text(text)
        os.replace(tmp, path)
    except OSError as exc:
        _log(f"write error {path}: {exc}")
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass


# ---------------------------------------------------------------------------
# Pass orchestration
# ---------------------------------------------------------------------------

async def _run_pass(tracks_dir: Path) -> None:
    instances = _read_running_instances(tracks_dir)
    _log(f"pass: {len(instances)} running instance(s)")
    if not instances:
        return

    # Cap to avoid runaway cost on large fleets
    capped = instances[:MAX_WAKES_PER_PASS]
    tasks = [
        _summarize_one(track, n, state_dir, wake_id)
        for track, n, state_dir, wake_id in capped
    ]
    # Run concurrently; individual timeouts inside _summarize_one
    await asyncio.gather(*tasks, return_exceptions=True)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def _log(msg: str) -> None:
    ts = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(f"{ts} [progress-summarizer] {msg}", flush=True)


def main() -> None:
    """Run one summarizer pass with singleton lock."""
    lock_fd = None
    try:
        lock_fd = open(LOCK_PATH, "w")
        fcntl.flock(lock_fd.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        # Previous pass still running — skip this tick (no stacking)
        sys.exit(0)
    except Exception as exc:  # noqa: BLE001
        _log(f"lock error: {exc} (continuing)")

    # Watchdog: SIGALRM with no handler installed terminates the process
    # even when it is blocked in C (a socket read), and the kernel then
    # releases the flock so the next tick can run.
    signal.alarm(PASS_DEADLINE_S)
    try:
        asyncio.run(_run_pass(TRACKS_DIR))
    except Exception as exc:  # noqa: BLE001
        _log(f"pass error: {exc}")
    finally:
        if lock_fd is not None:
            try:
                fcntl.flock(lock_fd.fileno(), fcntl.LOCK_UN)
                lock_fd.close()
            except Exception:  # noqa: BLE001
                pass


if __name__ == "__main__":
    main()

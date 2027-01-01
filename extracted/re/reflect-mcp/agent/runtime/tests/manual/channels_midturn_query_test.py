# @scry.entry
# id: code.channels-midturn-query-test~295218e3
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "topic:channels"
#   - "channels"
#   - "topic:testing"
#   - "testing"
#   - "topic:client-query"
#   - "client-query"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   Manual test script for channels v2 step 1: does client.query() without
#   client.interrupt() deliver a notice at the next turn boundary without
#   disturbing the current turn? Runs 3 variants (single notice, two notices
#   back-to-back, later notice) and classifies result A/B/C. Results written
#   to /tmp/channels_midturn_query_test_results.jsonl. SDK version recorded.
#   See design.track-channels-v2~a528b513 for the classification contract.
#   Also: channels midturn query test, client.query no interrupt, turn boundary
#   delivery, notice injection, asyncio polling, A/B/C classification.
# rationale: >
#   The channels v2 design injects notices via client.query() without calling
#   client.interrupt(). Nobody verified whether the SDK queues the message and
#   delivers it at the next turn boundary without disrupting the ongoing turn.
#   This script is the step-1 test before any channels implementation begins.
# applies: >
#   verifying client.query() mid-turn behavior, understanding SDK turn
#   boundary semantics, debugging channels notice injection, checking if
#   receive_messages() sees multi-turn results
# seeded_questions:
#   - "Does client.query() without interrupt disrupt a running Bash turn?"
#   - "Where does mid-turn client.query() appear in the message stream?"
#   - "Does receive_messages() see the second turn after client.query()?"
#   - "channels midturn query class A B C result"
#   - "channels step 1 test script"
# @scry.entry.end
#
# channels_midturn_query_test.py
#
# Manual test: does client.query() without client.interrupt() deliver a
# channel notice at the next turn boundary without disturbing the turn?
#
# Directive context:
#   agent/runtime/tracks/reflect-worker/inbox/.consumed/
#   2026-12-12T06-58-05Z-channels-step1-client-query-midturn-test.md
#
# Design spec:
#   agent/design/design.track-channels-v2~a528b513.md
#   Section: "Notice injection mechanism"
#
# Usage:
#   cd /mnt/ext/reflection
#   uv run python agent/runtime/tests/manual/channels_midturn_query_test.py
#
# Results written to /tmp/channels_midturn_query_test_results.jsonl
#
# Classification contract (from design spec):
#   A — notice queues and is delivered at the next turn boundary;
#       the turn is undisturbed. The design works as written.
#   B — works, but only with receive-loop or retry changes.
#       Name the changes.
#   C — disrupts or drops the turn, or the notice is lost.
#       The design needs a different mechanism.

import asyncio
import json
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

# ---------------------------------------------------------------------------
# Project bootstrap (resolve root so this script works from any cwd)
# ---------------------------------------------------------------------------
_this_file = Path(__file__).resolve()
_project_root = _this_file.parents[4]  # .../reflection/
if str(_project_root) not in sys.path:
    sys.path.insert(0, str(_project_root))

from agent.lib.credentials import bootstrap_reflect_credentials

bootstrap_reflect_credentials()

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKClient,
    ResultMessage,
    TextBlock,
    ToolUseBlock,
    UserMessage,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
NOTICE_TEXT = "NOTICE: test channel post — not urgent, no action needed."

SYSTEM_PROMPT = """\
You are a test agent. Run tasks exactly as requested.
Use Bash for shell commands. Run each command one at a time.
If you receive a message starting with "NOTICE:", acknowledge it
in one sentence and continue your current task without changing
your plan.
"""

TASK_PROMPT = """\
Run these five commands in order using the Bash tool, one at a time.
After each one completes, briefly say which step finished.
Do not stop until all five have run.

Step 1: sleep 5 && echo "step 1 done"
Step 2: sleep 5 && echo "step 2 done"
Step 3: sleep 5 && echo "step 3 done"
Step 4: sleep 5 && echo "step 4 done"
Step 5: sleep 5 && echo "step 5 done"

After all five steps, say exactly: ALL DONE
"""


def _now_ts() -> str:
    return datetime.now(timezone.utc).strftime("%H:%M:%SZ")


def _sdk_version() -> str:
    try:
        import importlib.metadata

        return importlib.metadata.version("claude-agent-sdk")
    except Exception:
        return "unknown"


# ---------------------------------------------------------------------------
# Notice sender
# ---------------------------------------------------------------------------
async def _send_query_no_interrupt(
    client: ClaudeSDKClient,
    notice: str,
    delay_seconds: float,
    label: str,
    wake_ending_flag: list[bool],
) -> dict:
    """Wait delay_seconds, then call client.query(notice) without interrupt.

    Reuses the busy-retry pattern from _deliver_interrupt in wake.py but
    WITHOUT calling client.interrupt() first. This is the exact mechanism
    the channels design proposes.

    Returns a dict recording outcome (sent_at, attempts, success, error).
    """
    await asyncio.sleep(delay_seconds)
    print(
        f"  [{_now_ts()}] [{label}] attempting client.query() (no interrupt) ...",
        file=sys.stderr,
    )

    delay_backoff = 0.1
    max_attempts = 60  # up to ~2 min of retrying

    for attempt in range(max_attempts):
        if wake_ending_flag[0]:
            return {
                "label": label,
                "sent_at": _now_ts(),
                "attempts": attempt,
                "success": False,
                "error": "wake ending before delivery",
            }
        try:
            await client.query(notice)
            print(
                f"  [{_now_ts()}] [{label}] query() OK (attempt {attempt + 1})",
                file=sys.stderr,
            )
            return {
                "label": label,
                "sent_at": _now_ts(),
                "attempts": attempt + 1,
                "success": True,
            }
        except Exception as exc:
            msg_lower = str(exc).lower()
            transient = (
                "not ready" in msg_lower
                or "processtransport" in msg_lower
                or ("transport" in msg_lower and "writ" in msg_lower)
            )
            if not transient:
                print(
                    f"  [{_now_ts()}] [{label}] non-transient error: {exc}",
                    file=sys.stderr,
                )
                return {
                    "label": label,
                    "sent_at": _now_ts(),
                    "attempts": attempt + 1,
                    "success": False,
                    "error": str(exc),
                }
            print(
                f"  [{_now_ts()}] [{label}] transient (attempt {attempt + 1}): {exc!r}",
                file=sys.stderr,
            )
        await asyncio.sleep(min(delay_backoff, 2.0))
        delay_backoff *= 1.5

    return {
        "label": label,
        "sent_at": _now_ts(),
        "attempts": max_attempts,
        "success": False,
        "error": "max attempts exceeded",
    }


# ---------------------------------------------------------------------------
# Single test run
# ---------------------------------------------------------------------------
async def run_test(run_num: int, variant: str, notice_delays: list[float]) -> dict:
    """Run one test scenario and return a structured result dict.

    Args:
        run_num: 1-indexed run number.
        variant: human-readable description of the variant.
        notice_delays: list of delays in seconds at which to send each notice.
    """
    print(f"\n{'=' * 60}", file=sys.stderr)
    print(f"RUN {run_num}: {variant}", file=sys.stderr)
    print(f"{'=' * 60}", file=sys.stderr)

    scratch_dir = Path(tempfile.mkdtemp(prefix=f"channels_qtest_r{run_num}_"))
    print(f"  cwd: {scratch_dir}", file=sys.stderr)

    messages_log: list[dict] = []
    wake_ending = [False]
    run_start = time.time()

    def elapsed() -> float:
        return round(time.time() - run_start, 1)

    options = ClaudeAgentOptions(
        system_prompt=SYSTEM_PROMPT,
        cwd=scratch_dir,
        allowed_tools=["Bash"],
        permission_mode="acceptEdits",
        max_turns=25,
        max_budget_usd=0.30,
    )

    client = ClaudeSDKClient(options=options)

    # -- message collector task --
    async def collect_messages() -> None:
        async for msg in client.receive_messages():
            e = elapsed()
            entry: dict = {"elapsed": e, "type": type(msg).__name__}

            if isinstance(msg, AssistantMessage):
                for blk in msg.content:
                    if isinstance(blk, ToolUseBlock):
                        entry["tool"] = blk.name
                        entry["input"] = str(blk.input)[:200]
                    elif isinstance(blk, TextBlock):
                        t = blk.text.strip()
                        if t:
                            entry["text"] = t[:300]
            elif isinstance(msg, UserMessage):
                # This is where a queued client.query() notice would appear
                raw = msg.content
                if isinstance(raw, str):
                    entry["user_text"] = raw[:300]
                elif isinstance(raw, list):
                    parts = []
                    for blk in raw:
                        t = getattr(blk, "text", None) or str(blk)
                        parts.append(str(t)[:200])
                    entry["user_text"] = " | ".join(parts)[:300]
            elif isinstance(msg, ResultMessage):
                entry["stop_reason"] = getattr(msg, "stop_reason", "")
                entry["cost_usd"] = getattr(msg, "cost_usd", None)
                entry["turns"] = getattr(msg, "num_turns", None)

            messages_log.append(entry)
            print(f"  [{e:5.1f}s] {entry}", file=sys.stderr)

        wake_ending[0] = True

    # -- connect and start tasks --
    await client.connect(TASK_PROMPT)

    notice_tasks = [
        asyncio.create_task(
            _send_query_no_interrupt(
                client,
                f"{NOTICE_TEXT} (#{i + 1})",
                delay,
                f"notice-{i + 1}",
                wake_ending,
            )
        )
        for i, delay in enumerate(notice_delays)
    ]
    collect_task = asyncio.create_task(collect_messages())

    all_tasks = [collect_task] + notice_tasks
    await asyncio.wait(all_tasks, return_when=asyncio.ALL_COMPLETED, timeout=360)

    # -- gather notice results --
    notice_results = []
    for t in notice_tasks:
        if t.done() and not t.cancelled():
            try:
                notice_results.append(t.result())
            except Exception as exc:
                notice_results.append({"error": str(exc)})
        else:
            notice_results.append({"error": "task did not complete"})

    # -- analyze --
    bash_calls = [m for m in messages_log if m.get("tool") == "Bash"]
    result_msgs = [m for m in messages_log if m["type"] == "ResultMessage"]
    user_msgs = [m for m in messages_log if m["type"] == "UserMessage"]

    full_text = " ".join(json.dumps(m) for m in messages_log)
    steps_done = sum(f"step {i} done" in full_text for i in range(1, 6))
    all_done_found = "ALL DONE" in full_text

    # A notice appears in the stream if we see a UserMessage with NOTICE text
    # after the initial connect prompt (which is a UserMessage too — skip first).
    notice_in_stream = any(
        "NOTICE" in str(m.get("user_text", ""))
        for m in user_msgs
    )
    # First user message is the initial task prompt; notice would be index 1+
    injected_user_turns = [
        m for m in user_msgs if "NOTICE" in str(m.get("user_text", ""))
    ]

    result = {
        "run": run_num,
        "variant": variant,
        "notice_delays_seconds": notice_delays,
        "notices_sent": notice_results,
        "total_messages": len(messages_log),
        "bash_calls": len(bash_calls),
        "steps_completed": steps_done,
        "all_done_seen": all_done_found,
        "turn_intact": steps_done == 5 and all_done_found,
        "notice_appeared_in_user_turn": notice_in_stream,
        "injected_user_turns": injected_user_turns,
        "user_turn_count": len(user_msgs),
        "result_messages": len(result_msgs),
        "messages": messages_log,
    }

    # human summary
    print(f"\n--- RUN {run_num} SUMMARY ---", file=sys.stderr)
    print(f"  Steps completed : {steps_done}/5", file=sys.stderr)
    print(f"  ALL DONE seen   : {all_done_found}", file=sys.stderr)
    print(f"  Turn intact     : {result['turn_intact']}", file=sys.stderr)
    print(f"  Notice in stream: {notice_in_stream}", file=sys.stderr)
    print(f"  User turns      : {len(user_msgs)}", file=sys.stderr)
    for n in notice_results:
        status = "OK" if n.get("success") else f"FAIL({n.get('error', '?')})"
        print(f"  {n.get('label','?')}: {status} after {n.get('attempts','?')} attempts", file=sys.stderr)

    return result


# ---------------------------------------------------------------------------
# Main — 3 variants
# ---------------------------------------------------------------------------
async def main() -> None:
    sdk_ver = _sdk_version()
    print(f"claude-agent-sdk version: {sdk_ver}", file=sys.stderr)

    all_results = []

    # Variant 1: single notice during a Bash call (~10s in = step 2 sleep)
    r1 = await run_test(
        run_num=1,
        variant="single notice during Bash (sent ~10s in = step 2 sleep)",
        notice_delays=[10.0],
    )
    all_results.append(r1)

    # Variant 2: two notices back-to-back during Bash (~12s, ~12.5s)
    r2 = await run_test(
        run_num=2,
        variant="two notices back-to-back during Bash (~12s, ~12.5s = step 3 sleep)",
        notice_delays=[12.0, 12.5],
    )
    all_results.append(r2)

    # Variant 3: single notice during a later Bash call (~30s in = step 4 or 5)
    r3 = await run_test(
        run_num=3,
        variant="single notice during later Bash (~30s in = step 4–5 sleep)",
        notice_delays=[30.0],
    )
    all_results.append(r3)

    # -- classification --
    all_intact = all(r["turn_intact"] for r in all_results)
    any_in_user_turn = any(r["notice_appeared_in_user_turn"] for r in all_results)
    all_sent_ok = all(
        any(n.get("success") for n in r.get("notices_sent", [{"success": False}]))
        for r in all_results
    )

    if all_intact and any_in_user_turn and all_sent_ok:
        classification = "A"
        note = (
            "Notice queues and is delivered at next turn boundary; "
            "turn is undisturbed. Design works as written."
        )
    elif all_intact and all_sent_ok:
        classification = "B"
        note = (
            "Turn intact and query() succeeded, but notice did not appear "
            "as a UserMessage in receive_messages(). The receive loop or "
            "query mechanism may need changes to surface the injected turn."
        )
    elif not all_intact and all_sent_ok:
        classification = "B-disrupted"
        note = (
            "query() succeeded but turn was disrupted or incomplete. "
            "Notice injection via query() without interrupt is not safe."
        )
    else:
        classification = "C"
        note = (
            "query() failed or dropped, or turn was disrupted/incomplete. "
            "The channels design needs a different injection mechanism."
        )

    # -- print overall --
    print("\n" + "=" * 60)
    print("OVERALL RESULTS")
    print("=" * 60)
    for r in all_results:
        print(f"\nRun {r['run']}: {r['variant']}")
        print(f"  Steps: {r['steps_completed']}/5 | intact: {r['turn_intact']}")
        print(f"  Notice in stream: {r['notice_appeared_in_user_turn']}")
        for n in r.get("notices_sent", []):
            status = "OK" if n.get("success") else f"FAIL({n.get('error','')})"
            print(f"  {n.get('label','?')}: {status} ({n.get('attempts','?')} attempts)")

    print("\n" + "=" * 60)
    print("CLASSIFICATION")
    print("=" * 60)
    print(f"sdk version : {sdk_ver}")
    print(f"class       : {classification}")
    print(f"note        : {note}")

    # -- write results file --
    out_path = Path("/tmp/channels_midturn_query_test_results.jsonl")
    with out_path.open("w") as fh:
        for r in all_results:
            fh.write(json.dumps(r, default=str) + "\n")
        fh.write(
            json.dumps(
                {
                    "classification": classification,
                    "note": note,
                    "sdk_version": sdk_ver,
                    "runs": len(all_results),
                },
                default=str,
            )
            + "\n"
        )
    print(f"\nResults → {out_path}")


if __name__ == "__main__":
    asyncio.run(main())

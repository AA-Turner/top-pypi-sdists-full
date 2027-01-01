# @scry.entry
# id: code.test-non-claude-wake-finish~93abdef4
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "topic:sleep-retry"
#   - "sleep-retry"
#   - "topic:non-claude-models"
#   - "non-claude-models"
#   - "topic:pricing"
#   - "pricing"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   Tests that a non-Claude wake can finish: the system prompt says a
#   wake ends only with sleep, the sleep follow-up turn is sent once and
#   only when the model ended without sleep, a Claude wake never gets
#   it, the prompt stream carries the follow-up and then ends, and
#   gpt-4o and gpt-4o-mini are priced (longest model name wins; cost is
#   priced per API call from the session file, falling back to the
#   result's aggregate usage, for Claude and non-Claude alike — the
#   CLI's total_cost_usd is never kept). Also: wake-prompt-sleep-only,
#   supervisor-retry-on-no-sleep, pricing-entry-recorded,
#   test_non_claude_wake_finish, FollowUpChannel tests, _result_cost_usd,
#   once per call, usage fallback, claude priced too.
# rationale: >
#   Pins the three parts of the 2026-12-21 directive so a regression in
#   one shows as one failing test.
# applies: >
#   editing the wake prompt, _as_stream, sleep_retry.py or the model
#   pricing tables
# seeded_questions:
#   - "Which test covers the sleep retry?"
#   - "test non-claude wake finish"
# @scry.entry.end
"""Non-Claude wakes finish: prompt rule, sleep follow-up turn, pricing."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace


# ---- 1. prompt rule ------------------------------------------------------

def test_wake_prompt_sleep_only_rule(monkeypatch) -> None:
    from agent.runtime.prompt import build_system_prompt
    monkeypatch.setenv("REFLECT_TRACK", "smoke-test-auditor")
    text = build_system_prompt()
    assert "How a wake ends" in text
    assert "A wake ends only when you call the `sleep` tool" in text
    assert "never end it by asking the user a question" in text.replace("\n", " ")


# ---- 2. sleep follow-up turn --------------------------------------------

def test_retry_enabled_for_non_claude_only() -> None:
    from agent.runtime.lib.sleep_retry import retry_enabled
    assert retry_enabled("openai/gpt-4o", {}) is True
    assert retry_enabled("openai/gpt-4o-mini", {}) is True
    assert retry_enabled("claude-sonnet-5-5", {}) is False
    assert retry_enabled("claude-opus-5-5", {}) is False
    # config overrides either way
    assert retry_enabled("claude-sonnet-5-5", {"sleep_retry": True}) is True
    assert retry_enabled("openai/gpt-4o", {"sleep_retry": False}) is False


def test_decide_retry_then_fail_when_no_sleep() -> None:
    from agent.runtime.lib.sleep_retry import FollowUpChannel, decide_on_result
    ch = FollowUpChannel(enabled=True)
    assert decide_on_result(ch, sleep_seen=False, is_error=False) == "retry"
    ch.send_retry()
    assert decide_on_result(ch, sleep_seen=False, is_error=False) == "fail"


def test_decide_never_retries_after_sleep_or_error_or_for_claude() -> None:
    from agent.runtime.lib.sleep_retry import FollowUpChannel, decide_on_result
    ch = FollowUpChannel(enabled=True)
    assert decide_on_result(ch, sleep_seen=True, is_error=False) == "close"
    assert decide_on_result(ch, sleep_seen=False, is_error=True) == "close"
    off = FollowUpChannel(enabled=False)
    assert decide_on_result(off, sleep_seen=False, is_error=False) == "close"
    assert decide_on_result(None, sleep_seen=False, is_error=False) == "close"
    ch.close()
    assert decide_on_result(ch, sleep_seen=False, is_error=False) == "close"


def _drain(stream) -> list:
    async def go():
        return [m async for m in stream]
    return asyncio.run(go())


def test_stream_ends_after_directive_when_disabled() -> None:
    from agent.runtime.lib.sleep_retry import FollowUpChannel
    from agent.runtime.wake import _as_stream
    out = _drain(_as_stream("w1", [{"type": "text", "text": "brief"}],
                            followups=FollowUpChannel(enabled=False)))
    assert len(out) == 2  # briefing + directive, as before
    out = _drain(_as_stream("w1", [{"type": "text", "text": "brief"}]))
    assert len(out) == 2


def test_stream_carries_follow_up_then_ends() -> None:
    from agent.runtime.lib.sleep_retry import SLEEP_RETRY_NOTE, FollowUpChannel
    from agent.runtime.wake import _as_stream

    async def go():
        ch = FollowUpChannel(enabled=True)
        got = []
        stream = _as_stream("w1", [{"type": "text", "text": "brief"}], followups=ch)
        async for m in stream:
            got.append(m)
            if len(got) == 2:  # directive seen: the model ended without sleep
                ch.send_retry()
            elif len(got) == 3:  # follow-up seen: second result, no sleep
                ch.close()
        return got

    got = asyncio.run(asyncio.wait_for(go(), timeout=5))
    assert len(got) == 3
    assert got[2]["message"]["content"] == SLEEP_RETRY_NOTE
    assert "sleep" in SLEEP_RETRY_NOTE


def test_wake_loop_simulation_records_failure_reason() -> None:
    """Two results with no sleep: one retry, then the failure reason."""
    from agent.runtime.lib.sleep_retry import (
        FAIL_REASON, FollowUpChannel, decide_on_result,
    )
    ch = FollowUpChannel(enabled=True)
    actions = []
    for _ in range(2):
        a = decide_on_result(ch, sleep_seen=False, is_error=False)
        actions.append(a)
        if a == "retry":
            ch.send_retry()
    assert actions == ["retry", "fail"]
    assert FAIL_REASON == "no sleep call after follow-up turn"


# ---- 3. pricing ----------------------------------------------------------

def test_pricing_entries_for_gpt_models() -> None:
    from agent.runtime import wake
    m = wake._get_model_pricing("openai/gpt-4o")
    mini = wake._get_model_pricing("openai/gpt-4o-mini")
    assert m is not None and mini is not None
    assert m["input"] == 2.50 / 1_000_000
    assert mini["input"] == 0.15 / 1_000_000
    assert mini["output"] == 0.60 / 1_000_000
    # longest name wins for a dated model id
    assert wake._get_model_pricing("openai/gpt-4o-mini-2024-07-18") == mini


def test_result_cost_priced_from_usage_for_non_claude() -> None:
    from agent.runtime import wake
    usage = {"input_tokens": 1_000_000, "output_tokens": 1_000_000,
             "cache_read_input_tokens": 1_000_000,
             "cache_creation_input_tokens": 0}
    res = SimpleNamespace(usage=usage, total_cost_usd=99.0)
    cost = wake._result_cost_usd(res, "openai/gpt-4o")
    assert abs(cost - (2.50 + 10.00 + 1.25)) < 1e-9
    # Claude wakes are priced the same way (once per API call); with no
    # session file the result's aggregate usage is the fallback, not the
    # CLI's total_cost_usd, which overcounts per content block.
    claude_cost = wake._result_cost_usd(res, "claude-sonnet-5-5")
    assert abs(claude_cost - wake._cost_from_usage(usage, "claude-sonnet-5-5")) < 1e-9
    # unknown non-Claude model: no price, caller keeps its value
    assert wake._result_cost_usd(res, "acme/unknown-1") is None


def test_aggregator_prices_gpt_models() -> None:
    from agent.runtime.cost_aggregator.pricing import compute_cost_usd
    c = compute_cost_usd(model="openai/gpt-4o-mini", input_tokens=1_000_000,
                         output_tokens=1_000_000)
    assert abs(c - 0.75) < 1e-9
    c2 = compute_cost_usd(model="openai/gpt-4o", input_tokens=1_000_000)
    assert abs(c2 - 2.50) < 1e-9


# ---- 3b. cost of a wake that ends at sleep (no ResultMessage) -----------

def _write_session(tmp_path, sid: str) -> None:
    import json
    proj = tmp_path / "projects" / "-some-project"
    proj.mkdir(parents=True)
    lines = [
        {"type": "assistant", "message": {"id": "m1", "usage": {
            "input_tokens": 100, "output_tokens": 5,
            "cache_read_input_tokens": 0}}},
        # same message again with its final counts: counts once
        {"type": "assistant", "message": {"id": "m1", "usage": {
            "input_tokens": 1_000_000, "output_tokens": 0,
            "cache_read_input_tokens": 0}}},
        {"type": "assistant", "message": {"id": "m2", "usage": {
            "input_tokens": 0, "output_tokens": 1_000_000,
            "cache_read_input_tokens": 1_000_000}}},
        {"type": "user", "message": {"id": "u1", "usage": {"input_tokens": 9}}},
    ]
    (proj / f"{sid}.jsonl").write_text("\n".join(json.dumps(x) for x in lines))


def test_session_usage_totals_counts_each_message_once(tmp_path) -> None:
    from agent.runtime.lib.session_usage import session_usage_totals
    _write_session(tmp_path, "sid-1")
    t = session_usage_totals("sid-1", config_dir=tmp_path)
    assert t["input_tokens"] == 1_000_000
    assert t["output_tokens"] == 1_000_000
    assert t["cache_read_input_tokens"] == 1_000_000
    assert session_usage_totals("nope", config_dir=tmp_path) is None
    assert session_usage_totals(None, config_dir=tmp_path) is None


def test_wake_without_result_is_priced_from_session_file(
    tmp_path, monkeypatch
) -> None:
    from agent.runtime import wake
    _write_session(tmp_path, "sid-2")
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path))
    cost = wake._result_cost_usd(None, "openai/gpt-4o", "sid-2")
    assert abs(cost - (2.50 + 10.00 + 1.25)) < 1e-9
    # Claude is priced per call from the same session file: m1's final
    # line replaces its first, m2 counts once; the CLI figure is not kept.
    m1 = {"input_tokens": 1_000_000, "output_tokens": 0,
          "cache_read_input_tokens": 0}
    m2 = {"input_tokens": 0, "output_tokens": 1_000_000,
          "cache_read_input_tokens": 1_000_000}
    expected = (wake._cost_from_usage(m1, "claude-sonnet-5-5")
                + wake._cost_from_usage(m2, "claude-sonnet-5-5"))
    claude_cost = wake._result_cost_usd(None, "claude-sonnet-5-5", "sid-2")
    assert abs(claude_cost - expected) < 1e-9
    assert wake._result_cost_usd(None, "openai/gpt-4o", None) is None


def test_message_session_id_from_init_and_result() -> None:
    from agent.runtime.wake import _message_session_id
    init = SimpleNamespace(data={"session_id": "abc"})
    res = SimpleNamespace(session_id="def")
    assert _message_session_id(init) == "abc"
    assert _message_session_id(res) == "def"
    assert _message_session_id(SimpleNamespace()) is None

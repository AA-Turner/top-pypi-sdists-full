# @scry.entry
# id: code.test-gate-cost-count~4bef42c3
# kind: code
# status: active
# weight: 0.85
# tags: ["scope:runtime", "runtime", "topic:pre-wake-gate", "pre-wake-gate",
#        "topic:budget", "budget", "topic:cost-accounting", "cost-accounting",
#        "topic:tests", "tests", "gate", "llm", "pytest"]
# summary: >
#   Tests that the pre-wake gate counts what each model call cost
#   (gate_decide and _call_gate_model in agent/lib/gate.py, and
#   complete_with_usage in agent/lib/llm.py). Every reply the model sent
#   (start, veto, parse-error, schema-error) adds a cost above 0 to the
#   track's gate-budget.json and the gate-log.jsonl line carries the
#   same cost with cost_source 'reported' or 'estimated'. A call that
#   raised adds nothing. Once the day's spend reaches daily_budget_usd
#   the next call makes no model call and logs budget-exhausted. The cli
#   path's prompt tokens are the sum of input, cache-creation and
#   cache-read tokens read from the result message only. complete()
#   still returns a string. Also: gate budget never counted, cost_usd
#   0.0, gate-budget.json not written, add_today_spend, read_today_spend,
#   cost_source, FR3 daily gate budget, finding F15, architect de3a3913,
#   price table _MODEL_PRICING, claude-haiku-4-5 constants.
# rationale: >
#   From reflect-mcp 0.9.43 to this fix the gate recorded a cost of 0 for
#   every call, so the daily budget bounded nothing and no test noticed:
#   no gate test contained the word budget next to a model call.
# applies: >
#   changing _call_gate_model or gate_decide, changing agent/lib/llm.py
#   call paths, moving the gate to another call wrapper, changing gate
#   prices, reading a gate-budget.json whose date is old
# seeded_questions:
#   - "Which test shows the gate's daily budget is counted?"
#   - "Why was gate-budget.json never written?"
#   - "gate cost_source reported estimated test"
#   - "complete_with_usage test"
# @scry.entry.end
# @scry.bind impl-gate-cost-count-tests~e4173832 spec.pre-wake-llm-gate~48e30afb#FR3
"""The pre-wake gate counts the cost of each model call (FR3).

The model is stubbed at the lowest point of each call path, so that the
code in ``agent/lib/llm.py`` that carries the token counts runs too:
``anthropic.Anthropic`` for the REST path, ``claude_agent_sdk.query``
for the cli path.
"""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from agent.lib import gate as G
from agent.lib import llm

TRACK = "demo-worker"
ANSWER = '{"start": true, "reason": "unread mail"}'


@pytest.fixture()
def root(tmp_path: Path, monkeypatch) -> Path:
    """A project root with one gated track, on the REST call path."""
    track_dir = tmp_path / "agent" / "runtime" / "tracks" / TRACK
    (track_dir / "inbox").mkdir(parents=True)
    (track_dir / "followup").mkdir(parents=True)
    monkeypatch.setenv("REFLECT_CREDENTIAL_SCHEME", "")
    monkeypatch.setattr(
        "agent.lib.credentials.bootstrap_reflect_credentials", lambda: None)
    return tmp_path


def _config(root: Path, **gate_block) -> None:
    import yaml  # type: ignore
    path = root / "agent" / "runtime" / "tracks" / TRACK / "config.yaml"
    path.write_text(yaml.safe_dump({"gate": {"enabled": True, **gate_block}}))


def _rest_model(monkeypatch, reply=ANSWER, usage=None, error=None) -> list:
    """Replace the REST client. Returns the list of calls it received."""
    import anthropic
    calls: list = []

    class FakeClient:
        def __init__(self, **_kw):
            self.messages = SimpleNamespace(create=self._create)

        def _create(self, **kwargs):
            calls.append(kwargs)
            if error is not None:
                raise error
            return SimpleNamespace(
                content=[SimpleNamespace(text=reply)], usage=usage)

    monkeypatch.setattr(anthropic, "Anthropic", FakeClient)
    return calls


def _usage(input_tokens=1200, output_tokens=40):
    return SimpleNamespace(input_tokens=input_tokens,
                           output_tokens=output_tokens)


def _log_lines(root: Path) -> list[dict]:
    text = G._gate_log_path(TRACK, root).read_text()
    return [json.loads(line) for line in text.splitlines()]


def _decide(root: Path) -> G.GateDecision:
    return G.gate_decide(TRACK, upstream_reason="liveness", root=root)


# ---------------------------------------------------------------------------
# R1, R2, R3: an answered call is counted
# ---------------------------------------------------------------------------

def test_answered_call_adds_its_cost_to_the_days_spend(root, monkeypatch):
    _config(root)
    _rest_model(monkeypatch, usage=_usage(1200, 40))
    decision = _decide(root)
    spend = G.read_today_spend(TRACK, root)
    line = _log_lines(root)[0]
    assert decision.start is True and decision.failure_mode is None
    # 1200 input tokens at 1 dollar per million, 40 output at 5.
    assert spend == pytest.approx(0.0014)
    assert line["gate_decision"] == "start"
    assert line["cost_usd"] == spend > 0
    assert line["cost_source"] == "reported"
    assert (line["prompt_tokens"], line["completion_tokens"]) == (1200, 40)
    budget = json.loads(G._budget_file(TRACK, root).read_text())
    assert budget == {"date": G._today_utc(), "spent_usd": spend}


def test_veto_is_counted_too(root, monkeypatch):
    _config(root)
    _rest_model(monkeypatch, reply='{"start": false, "reason": "idle"}',
                usage=_usage())
    decision = _decide(root)
    line = _log_lines(root)[0]
    assert decision.start is False
    assert line["gate_decision"] == "veto"
    assert line["cost_usd"] == G.read_today_spend(TRACK, root) > 0


def test_cost_is_estimated_when_the_path_reports_no_counts(root, monkeypatch):
    _config(root)
    calls = _rest_model(monkeypatch, usage=None)
    _decide(root)
    line = _log_lines(root)[0]
    sent = len(calls[0]["system"]) + len(calls[0]["messages"][0]["content"])
    assert line["cost_source"] == "estimated"
    assert line["prompt_tokens"] == sent // 4
    assert line["completion_tokens"] == len(ANSWER) // 4
    assert line["cost_usd"] == G.read_today_spend(TRACK, root) > 0


@pytest.mark.parametrize("reply, mode", [
    ("I think this wake should start.", "parse-error"),
    ('{"reason": "no start key"}', "schema-error"),
])
def test_a_reply_that_cannot_be_used_is_counted(root, monkeypatch, reply, mode):
    _config(root)
    _rest_model(monkeypatch, reply=reply, usage=_usage())
    decision = _decide(root)
    line = _log_lines(root)[0]
    assert decision.start is True and decision.failure_mode == mode
    assert line["gate_decision"] == "fail-open"
    assert line["failure_mode"] == mode
    assert line["cost_source"] == "reported"
    assert line["cost_usd"] == G.read_today_spend(TRACK, root) > 0


# ---------------------------------------------------------------------------
# R4: a call that raised adds nothing
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("error, mode", [
    (RuntimeError("upstream exploded"), "api-error"),
    (RuntimeError("Error code: 429 rate_limit_error"), "api-rate-limit"),
    (TimeoutError("request timeout"), "timeout"),
])
def test_a_call_that_raised_adds_nothing(root, monkeypatch, error, mode):
    _config(root)
    calls = _rest_model(monkeypatch, error=error)
    decision = _decide(root)
    line = _log_lines(root)[0]
    assert len(calls) == 1
    assert decision.start is True and decision.failure_mode == mode
    assert line["cost_usd"] == 0
    assert "cost_source" not in line
    assert G.read_today_spend(TRACK, root) == 0.0
    assert not G._budget_file(TRACK, root).exists()


# ---------------------------------------------------------------------------
# R5: the budget is reached
# ---------------------------------------------------------------------------

def test_second_call_is_skipped_once_the_budget_is_spent(root, monkeypatch):
    _config(root, daily_budget_usd=0.001)  # one call costs 0.0014
    calls = _rest_model(monkeypatch, usage=_usage(1200, 40))
    first = _decide(root)
    second = _decide(root)
    lines = _log_lines(root)
    assert len(calls) == 1, "the second gate_decide must make no model call"
    assert first.failure_mode is None
    assert second.start is True
    assert second.failure_mode == "budget-exhausted"
    assert lines[1]["gate_decision"] == "fail-open"
    assert lines[1]["failure_mode"] == "budget-exhausted"
    assert lines[1]["cost_usd"] == 0
    assert G.read_today_spend(TRACK, root) == pytest.approx(0.0014)


# ---------------------------------------------------------------------------
# R2 on the cli path, R6
# ---------------------------------------------------------------------------

def _sdk_model(monkeypatch, result_usage):
    """Replace the SDK's query: one assistant message, one result message."""
    import claude_agent_sdk

    async def fake_query(*, prompt, options):
        yield SimpleNamespace(
            content=[SimpleNamespace(text=ANSWER)],
            usage={"input_tokens": 900, "cache_creation_input_tokens": 300,
                   "cache_read_input_tokens": 2000, "output_tokens": 30})
        if result_usage is not None:
            yield SimpleNamespace(subtype="success", usage=result_usage)

    monkeypatch.setenv("REFLECT_CREDENTIAL_SCHEME", "cli")
    monkeypatch.setattr(claude_agent_sdk, "query", fake_query)


def test_cli_path_counts_cache_tokens_from_one_message(root, monkeypatch):
    _config(root)
    _sdk_model(monkeypatch, result_usage={
        "input_tokens": 900, "cache_creation_input_tokens": 300,
        "cache_read_input_tokens": 2000, "output_tokens": 30})
    _decide(root)
    line = _log_lines(root)[0]
    assert line["cost_source"] == "reported"
    # 900 + 300 + 2000, once: the assistant message's block is not added.
    assert (line["prompt_tokens"], line["completion_tokens"]) == (3200, 30)
    # 900 at 1, 300 at 1.25, 2000 at 0.1, 30 at 5 dollars per million.
    assert line["cost_usd"] == pytest.approx(0.001625)
    assert G.read_today_spend(TRACK, root) == line["cost_usd"]


def test_cli_path_falls_back_to_the_assistant_message(root, monkeypatch):
    _config(root)
    _sdk_model(monkeypatch, result_usage=None)
    _decide(root)
    line = _log_lines(root)[0]
    assert line["cost_source"] == "reported"
    assert line["prompt_tokens"] == 3200


def test_complete_still_returns_a_string(root, monkeypatch):
    _rest_model(monkeypatch, reply="hello", usage=_usage(7, 3))
    kwargs = dict(model="m", max_tokens=5, timeout_s=5.0)
    assert llm.complete("hi", **kwargs) == "hello"
    counted = llm.complete_with_usage("hi", **kwargs)
    assert (counted.text, counted.prompt_tokens, counted.output_tokens) == (
        "hello", 7, 3)
    assert counted.usage_reported is True
    _sdk_model(monkeypatch, result_usage=None)
    assert llm.complete("hi", **kwargs) == ANSWER


# ---------------------------------------------------------------------------
# Prices
# ---------------------------------------------------------------------------

def test_default_model_is_priced_without_loading_the_runtime(monkeypatch):
    import builtins
    real_import = builtins.__import__

    def no_wake(name, *args, **kwargs):
        assert name != "agent.runtime.wake", "the default model loaded wake.py"
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", no_wake)
    prices = G._gate_prices(G.DEFAULT_MODEL)
    assert prices["input"] == pytest.approx(1e-6)
    assert prices["output"] == pytest.approx(5e-6)


def test_another_model_is_priced_from_the_runtime_table():
    from agent.runtime.wake import _MODEL_PRICING
    prices = G._gate_prices("claude-haiku-5-5")
    assert prices["input"] == _MODEL_PRICING["claude-haiku-5-5"]["input"]
    assert prices["output"] == _MODEL_PRICING["claude-haiku-5-5"]["output"]


def test_a_model_the_table_does_not_know_gets_the_constants():
    assert G._gate_prices("some-model-nobody-priced") == G._gate_prices(
        G.DEFAULT_MODEL)

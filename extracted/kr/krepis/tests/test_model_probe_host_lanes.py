"""The subscription lanes grade only the model's own answer and ask as their rows say."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from krepis import model_registry as mr
from krepis.router_probes import model_probe_host as host
from krepis.router_probes.settings import RouterProbeSettings

NOW = datetime(2026, 12, 21, 11, 30, tzinfo=timezone.utc)
CYCLE = host.Cycle(id="20261221T113000Z-" + "a" * 32, prepared_at=NOW)


def _events(*events):
    return "\n".join(json.dumps(event) for event in events).encode()


def _item(kind, text):
    return {"type": "item.completed", "item": {"type": kind, "text": text}}


def _message(text):
    return _item("agent_message", text)


def _done(**usage):
    return {"type": "turn.completed", "usage": usage}


def test_codex_grades_only_the_agent_message():
    cases = [
        (_events(_item("error", "391"), _message("no"), _done()), "wrong_answer"),
        (_events(_item("command_execution", "391"), _message("no"), _done()), "wrong_answer"),
        (_events({"type": "item.updated", "item": {"type": "agent_message", "text": "391"}},
                 _message("no"), _done()), "wrong_answer"),
        (_events(_message("391"), _done()), None),
    ]
    for stdout, reason in cases:
        graded = host.grade_codex_events(stdout)
        assert (graded["measured"], graded["reason"]) == (True, reason)


def test_codex_passes_over_an_item_that_is_not_an_object_and_a_number_text():
    stdout = _events(
        {"type": "item.completed", "item": "391"},
        {"type": "item.completed", "item": ["391"]},
        _item("agent_message", 391),
        _message("no"),
        _done(),
    )
    graded = host.grade_codex_events(stdout)
    assert (graded["measured"], graded["reason"]) == (True, "wrong_answer")


def test_codex_a_json_list_line_is_a_broken_stream():
    stdout = _events([_message("391")], _message("391"), _done())
    graded = host.grade_codex_events(stdout)
    assert (graded["measured"], graded["reason"], graded["thinking"]) == (
        False, "stream_broken", "not_observed")


@pytest.mark.parametrize(("events", "thinking"), [
    ((_item("reasoning", ""), _message("391"), _done()), "observed"),
    ((_item("reasoning", ""), _message("391"), _done(reasoning_output_tokens=9)), "observed"),
    ((_message("391"), _done(reasoning_output_tokens=9)), "observed"),
    ((_message("391"), _done()), "not_observed"),
    ((_message("391"), _done(reasoning_output_tokens=0)), "not_observed"),
])
def test_codex_thinking_is_observed_from_a_reasoning_item_or_reasoning_tokens(events, thinking):
    graded = host.grade_codex_events(_events(*events))
    assert (graded["measured"], graded["reason"], graded["thinking"]) == (True, None, thinking)


@pytest.mark.parametrize(("channel", "expected_argv", "expected_input"), [
    ("stdin", ["codex", "exec", "--json"], b"question"),
    ("arg", ["codex", "exec", "--json", "question"], b""),
])
def test_ask_cli_puts_the_prompt_where_its_row_says(channel, expected_argv, expected_input):
    seen = []

    def run(argv, stdin):
        seen.append((argv, stdin))
        return _events(_message("391"), _done())

    request = host.LaneRequest(cycle=CYCLE, lane="codex-sub", prompt="question",
                               prompt_channel=channel, argv=("codex", "exec"))
    graded = host.ask_cli(request, ["--json"], run)
    assert (graded["measured"], graded["reason"]) == (True, None)
    assert seen == [(expected_argv, expected_input)]
    if channel == "stdin":
        assert "question" not in seen[0][0]


class _Native:
    def __init__(self, ready=True, reason="", text="391"):
        self.ready, self.reason, self.text = ready, reason, text
        self.submitted = []

    def readiness(self):
        return SimpleNamespace(ready=self.ready, reason=self.reason)

    def submit(self, request_id, content):
        self.submitted.append((request_id, content))
        return SimpleNamespace(text=self.text)


def _request(lane="claude-sub", **over):
    return host.LaneRequest(cycle=CYCLE, lane=lane, prompt="question", **over)


@pytest.mark.parametrize("reason", sorted(host.NATIVE_REFUSALS))
def test_ask_native_keeps_a_known_refusal_reason(reason):
    client = _Native(ready=False, reason=reason)
    assert host.ask_native(_request(), client) == {
        "measured": False, "reason": reason, "thinking": "cli_internal"}
    assert client.submitted == []


def test_ask_native_does_not_record_an_unknown_refusal_text():
    secret = "vendor says SECRET do not publish"
    client = _Native(ready=False, reason=secret)
    result = host.ask_native(_request(), client)
    assert result == {"measured": False, "reason": "readiness_reason_unavailable",
                      "thinking": "cli_internal"}
    assert secret not in json.dumps(result)
    assert client.submitted == []


def _settings(tmp_path, lane="codex-sub"):
    registry = tmp_path / "registry.yaml"
    registry.write_text(yaml.safe_dump({"models": [], "model_groups": {}}))
    doc = {
        "region": "us-east-1",
        "exec_context": "ec2",
        "registry_path": str(registry),
        "router_url": "https://example.net:8443",
        "router_credential_secret": "ROUTER_PROBE",
        "metrics_dsn_parameter": "/x/DSN",
        "results_bucket": "bucket-x",
        "funded_depth_prefix": "fd",
        "spend_export_prefix": "spend",
        "router_calls_table": "x.call",
        "state_dir": str(tmp_path / "state"),
        "request_timeout_s": 5,
        "cli_lanes": {lane: ["--json"]},
    }
    path = tmp_path / "settings.yaml"
    path.write_text(yaml.safe_dump({"router_probes": doc}))
    for name in ("requests", "results", f"results/{lane}"):
        (tmp_path / "state" / name).mkdir(parents=True, exist_ok=True, mode=0o755)
    return RouterProbeSettings.load(path)


def _prepared(tmp_path, lane="codex-sub"):
    settings = _settings(tmp_path, lane)
    host.prepare(settings, resolve=lambda _: {"argv": ["codex", "exec"], "prompt": "arg"}, now=NOW)
    return settings


@pytest.mark.parametrize(("error", "reason"), [
    (FileNotFoundError("no such program"), "cli_not_installed"),
    (TimeoutError("took too long"), "agent_failed"),
])
def test_run_lane_names_a_missing_cli_and_a_failed_run(tmp_path, error, reason):
    settings = _prepared(tmp_path)

    def ask(_request):
        raise error

    result = host.run_lane(settings, "codex-sub", ask, now=NOW)
    assert (result.measured, result.reason, result.error) == (
        False, reason, type(error).__name__)


def test_run_lane_refuses_a_request_for_another_lane_without_asking(tmp_path):
    settings = _prepared(tmp_path)
    requests = settings.state_dir / "requests"
    cycle = host.Cycle.parse((requests / "cycle").read_text())
    request = host.LaneRequest(cycle=cycle, lane="other-lane", prompt="question",
                               argv=("codex", "exec"))
    (requests / "codex-sub.json").write_text(request.model_dump_json())
    asked = []
    with pytest.raises(host.Unmeasured):
        host.run_lane(
            settings, "codex-sub",
            lambda q: asked.append(q) or {
                "measured": True, "reason": None, "thinking": "not_observed"},
            now=NOW,
        )
    assert asked == []


def _agent(agent_id, status):
    return {
        "id": agent_id,
        "name": f"Agent {agent_id}",
        "kind": "agent",
        "family": "family-a",
        "provider": "vendor-a",
        "status": status,
        "billing": "subscription",
        "credential_type": "vendor_a_subscription_login",
        "runs_via": {"argv": [agent_id, "exec", "-"], "prompt": "stdin"},
    }


@pytest.mark.parametrize("status", ["deprecated", "unavailable", "pending"])
def test_lane_targets_does_not_owe_an_inactive_agent(status):
    agents = [_agent("active-agent", "active"), _agent("inactive-agent", status)]
    doc = {
        "schema_version": 1,
        "models": [{"id": "alpha", "provider": "p1", "model": "m-alpha", "route": "direct",
                    "status": "active", "reachable_from": ["ec2"]}],
        "model_groups": {"low": ["alpha"]},
        "agent_registry": {
            "schema_version": 1,
            "agents": agents,
            "agent_groups": {"all": [agent["id"] for agent in agents]},
        },
    }
    registry = mr.Registry(Path("registry.yaml"), doc)
    ids = {result.id for result in host.lane_targets(registry)}
    assert "active-agent" in ids
    assert "inactive-agent" not in ids

"""The rules of the weekly declared-routes check, isolated from the HTTP server.

A capability answer cut off at the token limit is unmeasured, not a fault; a refusal of a
declared capability is a fault. The capability and fallback lists leave out rows the router
does not serve from the caller's context.
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from krepis.llm import LLMResult, LLMUsage
from krepis.llm_config import ModelSpec
from krepis.router_probes import declared_routes as dr


def _spec(max_tokens: int = 100) -> ModelSpec:
    return ModelSpec(provider="p1", model="m", max_tokens=max_tokens)


def _result(*, finish_reason: str = "stop", output_tokens: int | None = 1,
            content: str = "Paris", tool_calls: list[dict[str, object]] | None = None) -> LLMResult:
    message: dict[str, object] = {"content": content}
    if tool_calls is not None:
        message["tool_calls"] = tool_calls
    usage = LLMUsage()
    usage.output_tokens = output_tokens  # type: ignore[assignment] - None models a provider that reported no usage
    return LLMResult(
        text=content,
        model="m",
        provider="p1",
        usage=usage,
        raw_request={},
        raw_response={"choices": [{"message": message, "finish_reason": finish_reason}]},
    )


def _probe_settings() -> SimpleNamespace:
    return SimpleNamespace(exec_context="ec2", request_timeout_s=5)


def _prepare_capability(monkeypatch, answer) -> None:
    monkeypatch.setattr(
        dr.router,
        "resolve_model_spec",
        lambda *_args, **_kwargs: (_spec(), None),
    )
    monkeypatch.setattr(dr, "ask", answer)


class _StatusError(RuntimeError):
    def __init__(self, status_code: int) -> None:
        super().__init__(f"HTTP {status_code}")
        self.status_code = status_code


@pytest.mark.parametrize(
    ("finish_reason", "output_tokens", "cut_off"),
    [
        ("length", 1, True),
        ("length", None, True),
        ("stop", 100, True),
        ("stop", 99, False),
        ("stop", None, False),
    ],
)
def test_chat_answer_reports_cut_off_at_the_finish_reason_or_the_token_limit(
    finish_reason: str, output_tokens: int | None, cut_off: bool,
) -> None:
    _, got = dr.chat_answer(
        _spec(max_tokens=100),
        _result(finish_reason=finish_reason, output_tokens=output_tokens),
    )
    assert got is cut_off


@pytest.mark.parametrize(
    ("finish_reason", "output_tokens"),
    [("length", 1), ("stop", 100)],
)
def test_ask_capability_calls_a_cut_off_answer_without_the_ability_unmeasured(
    monkeypatch, finish_reason: str, output_tokens: int,
) -> None:
    _prepare_capability(
        monkeypatch,
        lambda *_args, **_kwargs: _result(finish_reason=finish_reason, output_tokens=output_tokens),
    )
    with pytest.raises(dr.Unmeasured):
        dr.ask_capability("tool_choice", "m", _probe_settings())


def test_ask_capability_calls_an_answer_without_the_ability_a_finding(monkeypatch) -> None:
    _prepare_capability(monkeypatch, lambda *_args, **_kwargs: _result())
    with pytest.raises(dr.Finding):
        dr.ask_capability("tool_choice", "m", _probe_settings())


@pytest.mark.parametrize("status", [400, 422])
def test_ask_capability_calls_a_refusal_a_finding(monkeypatch, status: int) -> None:
    def refuse(*_args, **_kwargs):
        raise _StatusError(status)

    _prepare_capability(monkeypatch, refuse)
    with pytest.raises(dr.Finding):
        dr.ask_capability("tool_choice", "m", _probe_settings())


def test_ask_capability_passes_another_http_error_on(monkeypatch) -> None:
    error = _StatusError(500)

    def fail(*_args, **_kwargs):
        raise error

    _prepare_capability(monkeypatch, fail)
    with pytest.raises(_StatusError) as caught:
        dr.ask_capability("tool_choice", "m", _probe_settings())
    assert caught.value is error


def _row(mid: str, **over: object) -> dict[str, object]:
    return {
        "id": mid,
        "provider": "p1",
        "model": f"m-{mid}",
        "route": "direct",
        "status": "active",
        "reachable_from": ["ec2"],
        "capabilities": {"tool_choice": True},
        **over,
    }


def test_declared_leaves_out_rows_the_router_does_not_serve_from_here() -> None:
    ordinary = [
        _row("ordinary-chaos"),
        _row("ordinary-transport"),
        _row("ordinary-elsewhere"),
    ]
    excluded = [
        _row("chaos", chaos_probe=True),
        _row("native-transport", execution_transport="native"),
        _row("elsewhere", reachable_from=["laptop"]),
    ]
    rows = [row for pair in zip(ordinary, excluded, strict=True) for row in pair]
    registry = SimpleNamespace(live_models={str(row["id"]): row for row in rows})
    assert dr.declared(registry, "ec2") == [("tool_choice", str(row["id"])) for row in ordinary]


def test_failing_endpoint_skips_a_chaos_row_not_reachable_from_here(tmp_path) -> None:
    away = _row("chaos-away", chaos_probe=True, reachable_from=["laptop"], api_base="https://away.example")
    here = _row("chaos-here", chaos_probe=True, api_base="https://here.example")
    path = tmp_path / "registry.yaml"
    registry = dr.Registry(path, {"models": [away, here], "model_groups": {}})
    assert dr.failing_endpoint(registry, "ec2") == "https://here.example"
    only_away = dr.Registry(path, {"models": [away], "model_groups": {}})
    with pytest.raises(dr.Unmeasured):
        dr.failing_endpoint(only_away, "ec2")

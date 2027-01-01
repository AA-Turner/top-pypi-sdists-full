"""Fallback-chain generation for the LiteLLM proxy config."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml
from krepis import generate_litellm_proxy_config as g


def _model(**over):
    entry = {
        "id": "a",
        "name": "A",
        "provider": "deepseek",
        "route": "egress_proxy",
        "api_base": "http://egress.example.invalid",
        "upstream_host": "provider.example.invalid",
        "model": "a-1",
        "status": "active",
        "params": {"max_tokens": 8192},
    }
    entry.update(over)
    return entry


def _write(tmp_path, models, groups) -> Path:
    path = tmp_path / "registry.yaml"
    path.write_text(
        yaml.safe_dump(
            {"schema_version": 1, "models": models, "model_groups": groups},
            sort_keys=False,
        )
    )
    return path


def _names(cfg) -> list[str]:
    return [m["model_name"] for m in cfg["model_list"]]


def _fallbacks(cfg) -> list[dict[str, list[str]]]:
    return cfg["router_settings"]["fallbacks"]


def _assert_chains_are_served(cfg) -> None:
    served = set(_names(cfg))
    for fallback in _fallbacks(cfg):
        for chain in fallback.values():
            assert set(chain) <= served, (
                f"fallback chain names a model not in model_list: "
                f"{fallback!r} vs {sorted(served)!r}"
            )


def test_single_model_group_emits_no_fallback_entry(tmp_path):
    """A one-member group must not gain an empty fallback chain."""
    models = [_model(id="a", capabilities={"streaming": True})]
    cfg = g.generate(_write(tmp_path, models, {"g": ["a"]}))
    assert _names(cfg) == ["a", "g-a", "g-cap-streaming"]
    assert _fallbacks(cfg) == []
    _assert_chains_are_served(cfg)


def test_group_falls_back_through_members_carrying_the_ability(tmp_path):
    """Only the second and third members carry the ability; both are chained."""
    models = [
        _model(id="a"),
        _model(id="b", capabilities={"streaming": True}),
        _model(id="c", capabilities={"streaming": True}),
    ]
    cfg = g.generate(_write(tmp_path, models, {"g": ["a", "b", "c"]}))
    assert _names(cfg) == ["a", "b", "c", "g-a", "g-cap-streaming", "g-b"]
    assert _fallbacks(cfg) == [
        {"g": ["b", "c"]},
        {"g-a": ["b", "c"]},
        {"g-cap-streaming": ["c"]},
        {"g-b": ["c"]},
    ]
    _assert_chains_are_served(cfg)


def test_group_whose_first_model_lacks_an_ability_starts_that_chain_later(tmp_path):
    """The first member lacks tool_choice, so that chain starts at the second."""
    models = [
        _model(id="a", capabilities={"streaming": True}),
        _model(id="b", capabilities={"streaming": True, "tool_choice": True}),
        _model(id="c", capabilities={"streaming": True, "tool_choice": True}),
    ]
    cfg = g.generate(_write(tmp_path, models, {"g": ["a", "b", "c"]}))
    assert _names(cfg) == [
        "a",
        "b",
        "c",
        "g-a",
        "g-cap-streaming",
        "g-cap-tool_choice",
        "g-cap-streaming-tool_choice",
        "g-b",
    ]
    assert _fallbacks(cfg) == [
        {"g": ["b", "c"]},
        {"g-a": ["b", "c"]},
        {"g-cap-streaming": ["b", "c"]},
        {"g-cap-tool_choice": ["c"]},
        {"g-cap-streaming-tool_choice": ["c"]},
        {"g-b": ["c"]},
    ]
    _assert_chains_are_served(cfg)


def test_shared_legacy_name_keeps_only_the_capability_it_belongs_to(tmp_path):
    """Two capabilities sharing a legacy primary intersect their chains."""
    models = [
        _model(id="a"),
        _model(id="b", capabilities={"streaming": True, "tool_choice": True}),
        _model(id="c", capabilities={"streaming": True}),
        _model(id="d", capabilities={"tool_choice": True}),
    ]
    cfg = g.generate(_write(tmp_path, models, {"g": ["a", "b", "c", "d"]}))
    assert _names(cfg) == [
        "a",
        "b",
        "c",
        "d",
        "g-a",
        "g-cap-streaming",
        "g-cap-tool_choice",
        "g-cap-streaming-tool_choice",
        "g-b",
    ]
    assert _fallbacks(cfg) == [
        {"g": ["b", "c", "d"]},
        {"g-a": ["b", "c", "d"]},
        {"g-cap-streaming": ["c"]},
        {"g-cap-tool_choice": ["d"]},
        {"g-b": []},
    ]
    _assert_chains_are_served(cfg)


def test_switched_off_member_is_not_a_fallback_target(tmp_path):
    """An unavailable group member is neither emitted nor chained."""
    models = [
        _model(id="a"),
        _model(id="off", status="unavailable"),
        _model(id="b", provider="xai", model="b-1"),
    ]
    cfg = g.generate(_write(tmp_path, models, {"g": ["a", "off", "b"]}))
    assert _names(cfg) == ["a", "b", "g-a"]
    assert _fallbacks(cfg) == [{"g": ["b"]}, {"g-a": ["b"]}]
    _assert_chains_are_served(cfg)


def test_unknown_member_in_group_is_not_a_fallback_target(tmp_path):
    """A group member the model list does not contain is skipped."""
    models = [_model(id="a"), _model(id="b", provider="xai", model="b-1")]
    cfg = g.generate(_write(tmp_path, models, {"g": ["a", "ghost", "b"]}))
    assert _names(cfg) == ["a", "b", "g-a"]
    assert _fallbacks(cfg) == [{"g": ["b"]}, {"g-a": ["b"]}]
    _assert_chains_are_served(cfg)


@pytest.mark.parametrize(
    ("payload", "error"),
    [
        (["testprov"], "JSON object"),
        ({"testprov": 0}, "positive integers"),
        ({"testprov": -1}, "positive integers"),
        ({"testprov": True}, "positive integers"),
    ],
    ids=["not-an-object", "zero", "negative", "boolean"],
)
def test_provider_rpm_file_rejects_an_unusable_limit(
    tmp_path, monkeypatch, payload, error
):
    """A list, zero, negative, or boolean limit must fail instead of capping."""
    rpm_path = tmp_path / "rpm.json"
    rpm_path.write_text(json.dumps(payload))
    monkeypatch.setenv("LITELLM_PROVIDER_RPM_PATH", str(rpm_path))
    reg = _write(tmp_path, [_model(id="a", provider="testprov")], {})
    with pytest.raises(ValueError, match=error):
        g.generate(reg)


def test_provider_rpm_file_accepts_the_smallest_positive_limit(tmp_path, monkeypatch):
    """A limit of 1 is the smallest valid value and must be accepted."""
    rpm_path = tmp_path / "rpm.json"
    rpm_path.write_text(json.dumps({"testprov": 1}))
    monkeypatch.setenv("LITELLM_PROVIDER_RPM_PATH", str(rpm_path))
    reg = _write(tmp_path, [_model(id="a", provider="testprov")], {})
    cfg = g.generate(reg)
    assert [m["litellm_params"]["rpm"] for m in cfg["model_list"]] == [1]

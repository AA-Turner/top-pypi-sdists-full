"""``cmpnd._provider_types``: the provider types the CLI and the Client share.

The SDK copies the name, label and host of each of serve's presets. The test below
reads serve's preset table from the repository and holds the copy to it, so a preset
added to serve fails here until the SDK lists it too.
"""

from __future__ import annotations

import pathlib
import re
import urllib.parse

import pytest

from cmpnd import _provider_types

SERVE_PRESETS = pathlib.Path(__file__).resolve().parents[2] / "serve" / "internal" / "web" / "credentials_lm.go"

_PRESET = re.compile(
    r'\{Name: "(?P<name>[^"]+)"(?:, ModelListProtocol: "[^"]*")?'
    r'(?:, Label: "(?P<label>[^"]*)")?(?:, APIBase: "(?P<base>[^"]*)")?'
)


def _serve_presets() -> list[tuple[str, str, str]]:
    if not SERVE_PRESETS.exists():
        pytest.skip("serve's preset table is not in this checkout")
    source = SERVE_PRESETS.read_text()
    table = source[source.index("var credentialPresets") :]
    table = table[: table.index("\n}\n")]
    return [
        (m["name"], m["label"] or "", urllib.parse.urlsplit(m["base"] or "").hostname or "")
        for m in _PRESET.finditer(table)
    ]


def test_the_types_match_serves_presets():
    presets = _serve_presets()
    labeled = [(name, label, host) for name, label, host in presets if label]
    unlabeled = [name for name, label, _ in presets if not label]
    sdk = [(t.name, t.label, t.host) for t in _provider_types.TYPES if t.name != _provider_types.OPENAI_COMPATIBLE]
    assert sdk == labeled
    assert list(_provider_types.OPENAI_COMPATIBLE_ALIASES) == unlabeled


def test_the_model_list_protocols_match_serves():
    if not SERVE_PRESETS.exists():
        pytest.skip("serve's preset table is not in this checkout")
    source = SERVE_PRESETS.read_text()
    body = source[source.index("func ModelListProtocols()") :]
    body = body[: body.index("\n}\n")]
    named = re.findall(r'"([a-z_]+)"', body)
    assert list(_provider_types.MODEL_LIST_PROTOCOLS) == [*named, "none"]


def test_the_types_with_no_endpoint_need_a_field():
    for t in _provider_types.TYPES:
        assert bool(t.host) != bool(t.needs), t


@pytest.mark.parametrize(
    ("api_base", "protocols", "label"),
    [
        ("https://api.openai.com/v1", ["chat_completions"], "OpenAI"),
        ("https://gw.lunaroute.com", ["chat_completions", "system_one"], "LunaRoute"),
        ("https://bedrock-runtime.eu-west-1.amazonaws.com", ["converse"], "Amazon Bedrock"),
        ("https://acme.openai.azure.com/openai/v1", ["chat_completions"], "Azure OpenAI"),
        ("https://inference.example.com/v1", ["chat_completions"], "OpenAI-compatible"),
        ("https://judge.example.com", ["system_one"], "System One endpoint"),
        ("", [], "Custom endpoint"),
    ],
)
def test_the_label_follows_serves_rule(api_base, protocols, label):
    assert _provider_types.label(api_base, protocols) == label


def test_a_refusal_speaks_the_callers_spelling():
    with pytest.raises(_provider_types.ProviderTypeError) as cli:
        _provider_types.seal_body("bedrock", spelling=_provider_types.CLI_SPELLING)
    with pytest.raises(_provider_types.ProviderTypeError) as client:
        _provider_types.seal_body("bedrock", spelling=_provider_types.CLIENT_SPELLING)
    assert "--region" in str(cli.value)
    assert "region=" in str(client.value) and "--region" not in str(client.value)


def test_a_rotation_body_names_only_the_provider():
    assert _provider_types.rotation_body("p") == {"kind": "lm", "name": "p"}

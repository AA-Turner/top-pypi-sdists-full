# @scry.entry
# id: code.test-extra-mcp-servers~4a9b2c1d
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "topic:mcp"
#   - "mcp"
#   - "topic:per-track-config"
#   - "per-track-config"
#   - "scope:substrate"
#   - "substrate"
#   - "guesty"
#   - "eventbrite"
# summary: >
#   Tests for per-track opt-in MCP server support: a track with
#   mcp_servers: [guesty] in config.yaml gets the guesty server and
#   tools; a track without the key gets nothing extra; unknown server
#   names are ignored with a warning. Also: _resolve_extra_mcp_servers,
#   _extra_mcp_registry, _GUESTY_TOOLS, per-track mcp, guesty opt-in,
#   config.yaml mcp_servers, eventbrite opt-in for event-worker only,
#   disallowed_tools, _EVENTBRITE_DENIED.
# rationale: >
#   Pins the contract that per-track MCP opt-in is additive only: opting
#   out is the default, opting in is explicit, and unknown names are safe
#   (no crash, no silent wrong server). The guesty server must not start
#   for tracks that don't request it.
# applies: >
#   modifying per-track MCP registry, adding new opt-in servers,
#   debugging why guesty is/isn't available in a wake, reviewing PRs
#   touching wake.py mcp_servers handling
# seeded_questions:
#   - "How does per-track MCP opt-in work?"
#   - "Does guesty start for tracks that don't opt in?"
#   - "What happens with an unknown mcp_servers name in config.yaml?"
#   - "_resolve_extra_mcp_servers test"
# @scry.entry.end
"""Tests for per-track opt-in MCP server support in wake.py."""

from __future__ import annotations

import pytest

import ast
import inspect
import sys
from pathlib import Path
from types import SimpleNamespace

_REPO = Path(__file__).resolve().parents[3]


def _import_wake():
    """Import wake module (delayed to avoid module-level side effects in bare import)."""
    import agent.runtime.wake as wake
    return wake


def test_no_config_returns_empty() -> None:
    """Track with no mcp_servers key gets no extra servers or tools."""
    wake = _import_wake()
    servers, tools = wake._resolve_extra_mcp_servers({})
    assert servers == {}
    assert tools == []


def test_no_mcp_servers_key_returns_empty() -> None:
    """Track config without mcp_servers key returns empty."""
    wake = _import_wake()
    servers, tools = wake._resolve_extra_mcp_servers({"model": "claude-opus-4-5"})
    assert servers == {}
    assert tools == []


def test_guesty_opt_in_returns_server_and_tools() -> None:
    """Track with mcp_servers: [guesty] gets server config and all tool names."""
    wake = _import_wake()
    servers, tools = wake._resolve_extra_mcp_servers({"mcp_servers": ["guesty"]})
    assert "guesty" in servers, "guesty server config must be present"
    assert isinstance(servers["guesty"], dict)
    assert servers["guesty"]["type"] == "stdio"
    assert servers["guesty"]["command"] == "/usr/bin/python3"
    assert len(servers["guesty"]["args"]) == 1
    assert servers["guesty"]["args"][0].endswith("guesty_mcp_launcher.py")

    assert len(tools) > 0, "guesty must expose at least one tool"
    assert all(t.startswith("mcp__guesty__") for t in tools), \
        "all guesty tools must have mcp__guesty__ prefix"


def test_guesty_tools_match_registry_constant() -> None:
    """_resolve_extra_mcp_servers tools match the _GUESTY_TOOLS constant."""
    wake = _import_wake()
    _, tools = wake._resolve_extra_mcp_servers({"mcp_servers": ["guesty"]})
    assert set(tools) == set(wake._GUESTY_TOOLS)


def test_unknown_server_ignored_with_warning(capsys) -> None:
    """Unknown server name is skipped and a warning is printed to stderr."""
    wake = _import_wake()
    servers, tools = wake._resolve_extra_mcp_servers(
        {"mcp_servers": ["nonexistent-server"]}
    )
    assert servers == {}
    assert tools == []
    captured = capsys.readouterr()
    assert "nonexistent-server" in captured.err
    assert "unknown" in captured.err.lower() or "skipping" in captured.err.lower()


def test_mixed_known_and_unknown() -> None:
    """Known server is added; unknown is skipped; no crash."""
    wake = _import_wake()
    servers, tools = wake._resolve_extra_mcp_servers(
        {"mcp_servers": ["guesty", "nope"]}
    )
    assert "guesty" in servers
    assert "nope" not in servers
    assert len(tools) > 0


def test_non_list_mcp_servers_returns_empty() -> None:
    """mcp_servers value that isn't a list returns empty safely."""
    wake = _import_wake()
    servers, tools = wake._resolve_extra_mcp_servers({"mcp_servers": "guesty"})
    assert servers == {}
    assert tools == []


def test_guesty_server_path_anchored_to_project_root() -> None:
    """Guesty launcher arg path is PROJECT_ROOT / agent/scripts/guesty_mcp_launcher.py."""
    wake = _import_wake()
    registry = wake._extra_mcp_registry()
    launcher_path = registry["guesty"]["server"]["args"][0]
    # Must be under the wake's PROJECT_ROOT.
    assert str(wake.PROJECT_ROOT) in launcher_path, \
        f"launcher path {launcher_path!r} must be under PROJECT_ROOT {wake.PROJECT_ROOT}"
    # Must end with the expected relative path.
    assert launcher_path.endswith("agent/scripts/guesty_mcp_launcher.py"), \
        f"launcher path must end with agent/scripts/guesty_mcp_launcher.py, got {launcher_path!r}"


# ── eventbrite: event-worker only ─────────────────────────────────────


def _wake_options(track: str) -> dict:
    """mcp_servers, allowed_tools and disallowed_tools of ``track``'s wake.

    Reads the track's real config.yaml and evaluates the three keyword
    expressions of the ClaudeAgentOptions(...) call in wake.py.
    """
    wake = _import_wake()
    config = wake._load_track_config(_REPO / "agent" / "runtime" / "tracks" / track)
    servers, tools = wake._resolve_extra_mcp_servers(config)
    call = next(
        n for n in ast.walk(ast.parse(inspect.getsource(wake)))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
        and n.func.id == "ClaudeAgentOptions"
    )
    names = {
        **vars(wake),
        "_extra_mcp_servers": servers,
        "_extra_mcp_tools": tools,
        "_plugin_opts": SimpleNamespace(mcp_servers={}),
        "reflect_mcp_server": lambda: {},
    }
    return {
        k.arg: eval(compile(ast.Expression(k.value), "wake.py", "eval"), names)  # noqa: S307
        for k in call.keywords
        if k.arg in ("mcp_servers", "allowed_tools", "disallowed_tools")
    }


@pytest.mark.instance
def test_event_worker_wake_has_eventbrite() -> None:
    options = _wake_options("event-worker")
    server = options["mcp_servers"]["eventbrite"]
    assert server["command"] == "reflect"
    assert server["args"] == [
        "secret", "exec", "EVENTBRITE_API_TOKEN=eventbrite.private_token",
        "--", "npx", "-y", "@prmichaelsen/eventbrite-mcp@1.0.7",
    ]
    for tool in ("create_event", "get_event", "publish_event"):
        assert f"mcp__eventbrite__{tool}" in options["allowed_tools"]


@pytest.mark.instance
def test_event_worker_wake_denies_cancel_delete_webhooks_discounts() -> None:
    options = _wake_options("event-worker")
    denied = set(options["disallowed_tools"])
    allowed = set(options["allowed_tools"])
    for tool in (
        "cancel_event", "delete_event", "create_webhook", "delete_webhook",
        "create_discount", "update_discount", "delete_discount",
    ):
        assert f"mcp__eventbrite__{tool}" in denied
    assert not denied & allowed
    assert "mcp__eventbrite__publish_event" not in denied
    eventbrite = [t for t in allowed if t.startswith("mcp__eventbrite__")]
    assert not [t for t in eventbrite if "delete" in t or "cancel" in t]
    assert not [t for t in eventbrite if "webhook" in t or "discount" in t]


def test_other_tracks_do_not_get_eventbrite() -> None:
    options = _wake_options("reflect-worker")
    assert "eventbrite" not in options["mcp_servers"]
    for key in ("allowed_tools", "disallowed_tools"):
        assert not [t for t in options[key] if t.startswith("mcp__eventbrite__")]


@pytest.mark.instance
def test_only_event_worker_config_opts_in() -> None:
    wake = _import_wake()
    tracks = _REPO / "agent" / "runtime" / "tracks"
    opted = [
        d.name for d in sorted(tracks.iterdir())
        if (d / "config.yaml").is_file()
        and "eventbrite" in (wake._load_track_config(d).get("mcp_servers") or [])
    ]
    assert opted == ["event-worker"]


def test_eventbrite_lists_cover_the_pinned_servers_tools() -> None:
    """1.0.7 has 81 tools; each is either usable or denied."""
    wake = _import_wake()
    usable, denied = set(wake._EVENTBRITE_TOOLS), set(wake._EVENTBRITE_DENIED)
    assert not usable & denied
    assert (len(usable), len(denied)) == (68, 13)

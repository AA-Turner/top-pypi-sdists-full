"""`xpander agent deploy|versions|rollback` calls /v1/agents/{id}/container/* with the API key and says what happened;
a failed test turn exits 3 and a refusal exits 1."""
import json

import httpx
import pytest

from xpander_sdk import cli

AGENT = "aaaaaaaa-0000-4000-8000-000000000001"
DIGEST = "sha256:" + "c" * 64


@pytest.fixture
def api(monkeypatch):
    state = {"calls": [], "answers": []}

    def fake_request(method, url, json=None, headers=None, timeout=None):
        state["calls"].append({"method": method, "url": url, "body": json, "headers": headers})
        status, body = state["answers"].pop(0)
        return httpx.Response(status, json=body, request=httpx.Request(method, url))

    monkeypatch.setattr(cli.httpx, "request", fake_request)
    monkeypatch.setenv("XPANDER_API_KEY", "k-123")
    monkeypatch.delenv("XPANDER_API_URL", raising=False)
    return state


def test_deploy_with_a_test_turn(api, capsys):
    api["answers"].append((200, {"version": 5, "previous_version": 4, "image": "ghcr.io/acme/agent:5", "digest": DIGEST, "test": {"passed": True, "task_id": "t1"}}))
    assert cli.main(["agent", "deploy", AGENT, "--image", "ghcr.io/acme/agent:5", "--test-prompt", "ping", "--expect", "pong"]) == 0
    call = api["calls"][0]
    assert call["method"] == "POST" and call["url"] == f"https://api.xpander.ai/v1/agents/{AGENT}/container/deploy"
    assert call["body"] == {"image": "ghcr.io/acme/agent:5", "test": {"prompt": "ping", "expect": "pong"}}
    assert call["headers"]["x-api-key"] == "k-123"
    out = capsys.readouterr().out
    assert "Test turn passed" in out and "version 5, was 4" in out


def test_a_failed_test_exits_3_and_says_live_was_kept(api, capsys):
    api["answers"].append((422, {"detail": {"error_code": "test_failed", "message": "The test turn on the new image did not pass; the live image was not changed.", "test": {"status": "error", "result": "boom"}}}))
    assert cli.main(["agent", "deploy", AGENT, "--image", "ghcr.io/acme/agent:5", "--test-prompt", "ping"]) == 3
    err = capsys.readouterr().err
    assert "live image was not changed" in err and "boom" in err


def test_a_refusal_exits_1(api, capsys):
    api["answers"].append((409, {"detail": "That image is already live (digest x)."}))
    assert cli.main(["agent", "deploy", AGENT, "--image", "ghcr.io/acme/agent:4"]) == 1
    assert "already live" in capsys.readouterr().err


def test_stage_only_then_switch_by_version(api, capsys, monkeypatch):
    monkeypatch.setenv("XPANDER_API_URL", "https://xpander.example.com/")
    api["answers"] += [(200, {"version": 5, "live_version": 4, "image": "a/b:5", "digest": DIGEST}), (200, {"version": 5, "previous_version": 4})]
    assert cli.main(["agent", "deploy", AGENT, "--image", "a/b:5", "--stage-only"]) == 0
    assert cli.main(["agent", "deploy", AGENT, "--version", "5"]) == 0
    assert [c["url"].rsplit("/", 1)[-1] for c in api["calls"]] == ["candidate", "deploy"]
    assert api["calls"][0]["url"].startswith("https://xpander.example.com/v1/")
    assert api["calls"][1]["body"] == {"version": 5}


def test_versions_and_rollback(api, capsys):
    api["answers"] += [
        (200, {"versions": [{"version": 6, "image": "a/b:2", "digest": DIGEST, "state": "live", "at": "2026-12-18", "by": "u1"}]}),
        (200, {"version": 7, "image": "a/b:1", "digest": DIGEST}),
    ]
    assert cli.main(["agent", "versions", AGENT]) == 0
    assert "* live" in capsys.readouterr().out
    assert cli.main(["--json", "agent", "rollback", AGENT, "--version", "3"]) == 0
    assert json.loads(capsys.readouterr().out)["version"] == 7
    assert api["calls"][1]["body"] == {"version": 3}


def test_usage_errors_exit_2(api, monkeypatch):
    assert cli.main(["agent", "deploy", AGENT, "--image", "a/b:1", "--expect", "x"]) == 2
    monkeypatch.delenv("XPANDER_API_KEY")
    assert cli.main(["agent", "versions", AGENT]) == 2
    assert api["calls"] == []


def test_auto_update_on_and_off(api, capsys):
    api["answers"].append((200, {"available": True, "followable": True, "enabled": True, "tag": "ghcr.io/acme/agent:stable"}))
    assert cli.main(["agent", "auto-update", AGENT, "--on", "--expect", "ready"]) == 0
    call = api["calls"][0]
    assert call["method"] == "PUT" and call["url"].endswith(f"/v1/agents/{AGENT}/container/auto-update")
    assert call["body"] == {"enabled": True, "expect": "ready"}
    assert "Auto-update is on" in capsys.readouterr().out
    api["answers"].append((200, {"enabled": False}))
    assert cli.main(["agent", "auto-update", AGENT, "--off"]) == 0
    assert api["calls"][1]["body"] == {"enabled": False}
    api["answers"].append((409, {"detail": "Auto-update is not turned on for this organization."}))
    assert cli.main(["agent", "auto-update", AGENT, "--on"]) == 1

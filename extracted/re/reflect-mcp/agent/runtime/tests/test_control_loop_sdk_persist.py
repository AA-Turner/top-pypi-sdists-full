# @scry.entry
# id: code.test-control-loop-sdk-persist~b3c4d5e6
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "scope:dashboard"
#   - "dashboard"
#   - "topic:relay"
#   - "relay"
#   - "topic:control-loop"
#   - "control-loop"
#   - "topic:tests"
#   - "tests"
#   - "agent-sdk"
#   - "control-session"
#   - "sdk-persist"
#   - "idle-timeout"
# summary: >
#   Unit tests for the persistent-SDK-client feature of ControlSessionManager
#   (control_loop.py). Covers: two messages reuse one client; concurrent
#   sends serialize; idle timeout disconnects and next send reconnects;
#   a client error mid-turn is recovered on the next send; shutdown
#   disconnects all clients. No real API calls — fake client throughout.
#   The ctrl_root fixture also stubs _resolve_provider to None so the
#   tests never read live providers.yaml or the secrets folder (a
#   worktree has no agent/secrets; q1151 put control on OpenRouter).
#   Also: relay per-session client test, sdk persist test,
#   control_loop_sdk_persist, REFLECT_RELAY_IDLE_MINUTES test,
#   worktree land fails, openrouter key missing in test, provider stub.
# rationale: >
#   Without these tests a regression that re-creates the SDK client on every
#   message (and pays the ~5s startup cost) would go undetected. The idle-
#   timeout and error-recovery paths are equally hard to exercise manually.
# applies: >
#   changing control_loop.py client lifecycle, debugging relay latency,
#   verifying idle disconnect, verifying concurrent serialization
# seeded_questions:
#   - "relay per-session SDK client tests"
#   - "control loop idle timeout test"
#   - "two messages reuse one client"
#   - "concurrent sends serialize relay test"
#   - "sdk persist client error recovery test"
#   - "Why does test_client_reused fail in a worktree?"
# @scry.entry.end

"""Tests for persistent-SDK-client feature of ControlSessionManager."""
from __future__ import annotations

import asyncio
import json
import sys
import time
import uuid
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture()
def ctrl_root(tmp_path, monkeypatch):
    """Patch ControlSessionManager to use a temporary state directory."""
    state_dir = tmp_path / "agent" / "runtime" / "state"
    state_dir.mkdir(parents=True)

    import agent.dashboard.control_loop as ctrl_mod

    monkeypatch.setattr(ctrl_mod, "_ROOT", tmp_path)
    monkeypatch.setattr(ctrl_mod, "_RUNTIME", tmp_path / "agent" / "runtime")
    monkeypatch.setattr(ctrl_mod, "_STATE_DIR", state_dir)
    monkeypatch.setattr(
        ctrl_mod, "_SESSIONS_FILE", state_dir / "control-sessions.json"
    )
    monkeypatch.setattr(
        ctrl_mod, "_SYSTEM_PROMPT_FILE", state_dir / "ctrl-system-prompt.md"
    )
    monkeypatch.setattr(ctrl_mod, "_build_system_prompt", lambda: "STUB")
    # No real provider resolution: providers.yaml may route a role to a
    # metered provider whose key file is absent in a worktree (no
    # agent/secrets there), which failed test_client_reused on every
    # worktree land after q1151 put control on OpenRouter. None means
    # "no provider, nothing to guard" (authorize_spend returns None).
    monkeypatch.setattr(ctrl_mod, "_resolve_provider", lambda role: None)

    # These tests exercise SDK client reuse/persistence, not provider
    # selection. Neutralize the provider seam so they run hermetically:
    # with a role on a metered provider in providers.yaml (e.g. qwen via
    # OpenRouter), resolve_provider would otherwise raise on a missing key
    # file in the test env and the turn would error before query() ran.
    monkeypatch.setattr(ctrl_mod, "_resolve_provider", lambda role: None)
    monkeypatch.setattr(ctrl_mod, "_guard_provider", lambda role, what: None)

    return tmp_path, ctrl_mod, state_dir


def _seed_session(ctrl_mod, state_dir) -> str:
    """Write a minimal session entry and empty events log. Return session_id."""
    sid = str(uuid.uuid4())
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    ctrl_mod._SESSIONS_FILE.write_text(
        json.dumps({sid: {
            "session_id": sid,
            "title": "test",
            "created_at": now,
            "last_active_at": now,
            "sdk_session_id": sid,
            "kind": "control",
        }})
    )
    (state_dir / f"ctrl-{sid}.jsonl").touch()
    return sid


class _FakeClient:
    """
    Fake SDK client that records calls and yields configurable events.
    Use `set_responses` to configure what receive_response() yields.
    """

    def __init__(self):
        self.connect = AsyncMock()
        self.disconnect = AsyncMock()
        self.query = AsyncMock()
        self._responses: list = []

    def set_responses(self, responses: list):
        self._responses = list(responses)

    async def receive_response(self):
        for item in self._responses:
            yield item


def _build_sdk_stub(monkeypatch):
    """
    Build a minimal `claude_agent_sdk` module stub and patch sys.modules.
    Returns (sdk_module, AM_class, TB_class, RM_class).
    """
    import types as _types

    sdk = _types.ModuleType("claude_agent_sdk")

    class AssistantMessage:
        def __init__(self, content=None):
            self.content = content or []

    class TextBlock:
        def __init__(self, text: str):
            self.text = text
            self.name = None  # not a ToolUseBlock

    class ToolUseBlock:
        def __init__(self, name: str, input=None):
            self.name = name
            self.input = input or {}
            self.text = None

    class ResultMessage:
        pass

    class ClaudeAgentOptions:
        def __init__(self, **kw):
            pass

    sdk.AssistantMessage = AssistantMessage
    sdk.TextBlock = TextBlock
    sdk.ToolUseBlock = ToolUseBlock
    sdk.ResultMessage = ResultMessage
    sdk.ClaudeAgentOptions = ClaudeAgentOptions
    sdk.ClaudeSDKClient = type("ClaudeSDKClient", (), {})
    sdk.SystemMessage = type("SystemMessage", (), {})

    monkeypatch.setitem(sys.modules, "claude_agent_sdk", sdk)
    return sdk, AssistantMessage, TextBlock, ToolUseBlock, ResultMessage


def _make_connect(fake_client, monkeypatch, ctrl_mod):
    """Patch _connect_session to inject *fake_client* instead of a real SDK client."""

    async def _patched(self_m, session_id):
        self_m._clients[session_id] = fake_client
        self_m._last_active[session_id] = time.monotonic()
        await fake_client.connect()
        return fake_client

    monkeypatch.setattr(ctrl_mod.ControlSessionManager, "_connect_session", _patched)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestTwoMessagesReuseOneClient:
    """Two consecutive sends must connect once and query twice."""

    @pytest.mark.asyncio
    async def test_client_reused(self, ctrl_root, monkeypatch):
        root, ctrl_mod, state_dir = ctrl_root
        sdk, AM, TB, TU, RM = _build_sdk_stub(monkeypatch)
        sid = _seed_session(ctrl_mod, state_dir)

        fake = _FakeClient()
        connect_count = [0]

        orig_patch = _make_connect.__wrapped__ if hasattr(_make_connect, "__wrapped__") else None

        async def patched_connect(self_m, session_id):
            connect_count[0] += 1
            self_m._clients[session_id] = fake
            self_m._last_active[session_id] = time.monotonic()
            await fake.connect()
            return fake

        monkeypatch.setattr(ctrl_mod.ControlSessionManager, "_connect_session",
                            patched_connect)

        m = ctrl_mod.ControlSessionManager()
        m._idle_timeout = 3600

        # Drain one send
        async def drain(text, responses):
            fake.set_responses(responses)
            evs = []
            async for ev in m.send_message(sid, text):
                evs.append(ev)
            return evs

        # First send
        await drain("msg1", [AM([TB("r1")]), RM()])
        assert connect_count[0] == 1
        assert fake.query.call_count == 1

        # Second send — must reuse the same client
        await drain("msg2", [AM([TB("r2")]), RM()])
        assert connect_count[0] == 1, "must not reconnect on second send"
        assert fake.query.call_count == 2


class TestConcurrentSendsSerialize:
    """Two concurrent sends to the same session must run sequentially."""

    @pytest.mark.asyncio
    async def test_serialized(self, ctrl_root, monkeypatch):
        root, ctrl_mod, state_dir = ctrl_root
        sid = _seed_session(ctrl_mod, state_dir)
        sdk, AM, TB, TU, RM = _build_sdk_stub(monkeypatch)

        order: list[str] = []
        gate = asyncio.Event()  # first turn holds here until released

        class SlowClient(_FakeClient):
            async def receive_response(self):
                order.append("start")
                # First call waits; second returns immediately
                if len(order) <= 1:
                    await asyncio.sleep(0.05)
                order.append("end")
                yield RM()

        slow = SlowClient()

        async def patched_connect(self_m, session_id):
            self_m._clients[session_id] = slow
            self_m._last_active[session_id] = time.monotonic()
            await slow.connect()
            return slow

        monkeypatch.setattr(ctrl_mod.ControlSessionManager, "_connect_session",
                            patched_connect)

        m = ctrl_mod.ControlSessionManager()
        m._idle_timeout = 3600

        async def drain(text):
            async for _ in m.send_message(sid, text):
                pass

        await asyncio.gather(drain("a"), drain("b"))

        # Verify no interleaving: must be [start, end, start, end]
        assert order == ["start", "end", "start", "end"], (
            f"turns interleaved: {order}"
        )


class TestDropClient:
    """_drop_client removes the client entry and disconnects it."""

    @pytest.mark.asyncio
    async def test_removes_all_state(self, ctrl_root, monkeypatch):
        root, ctrl_mod, state_dir = ctrl_root

        m = ctrl_mod.ControlSessionManager()
        fake = _FakeClient()
        m._clients["s1"] = fake
        m._last_active["s1"] = time.monotonic()
        m._locks["s1"] = asyncio.Lock()

        await m._drop_client("s1")

        assert "s1" not in m._clients
        assert "s1" not in m._last_active
        assert "s1" not in m._locks
        fake.disconnect.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_missing_session_no_error(self, ctrl_root, monkeypatch):
        root, ctrl_mod, state_dir = ctrl_root
        m = ctrl_mod.ControlSessionManager()
        # Must not raise for a session that was never registered
        await m._drop_client("nonexistent")


class TestIdleCleanupLoop:
    """_idle_cleanup_loop disconnects stale sessions."""

    @pytest.mark.asyncio
    async def test_stale_client_disconnected(self, ctrl_root, monkeypatch):
        root, ctrl_mod, state_dir = ctrl_root

        m = ctrl_mod.ControlSessionManager()
        m._idle_timeout = 60

        fake = _FakeClient()
        m._clients["s1"] = fake
        m._last_active["s1"] = time.monotonic() - 999  # very stale

        # Run one tick by patching asyncio.sleep to exit after first check
        ticks = [0]

        async def patched_sleep(secs):
            ticks[0] += 1
            if ticks[0] >= 2:
                raise asyncio.CancelledError()

        with patch("asyncio.sleep", patched_sleep):
            try:
                await m._idle_cleanup_loop()
            except asyncio.CancelledError:
                pass

        assert "s1" not in m._clients
        fake.disconnect.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_fresh_client_kept(self, ctrl_root, monkeypatch):
        root, ctrl_mod, state_dir = ctrl_root

        m = ctrl_mod.ControlSessionManager()
        m._idle_timeout = 3600  # 1 hour

        fake = _FakeClient()
        m._clients["s1"] = fake
        m._last_active["s1"] = time.monotonic()  # just active

        ticks = [0]

        async def patched_sleep(secs):
            ticks[0] += 1
            if ticks[0] >= 2:
                raise asyncio.CancelledError()

        with patch("asyncio.sleep", patched_sleep):
            try:
                await m._idle_cleanup_loop()
            except asyncio.CancelledError:
                pass

        assert "s1" in m._clients, "fresh client must be kept"
        fake.disconnect.assert_not_awaited()


class TestErrorRecovery:
    """A client error mid-turn drops the client so the next send reconnects."""

    @pytest.mark.asyncio
    async def test_error_drops_client_reconnects(self, ctrl_root, monkeypatch):
        root, ctrl_mod, state_dir = ctrl_root
        sdk, AM, TB, TU, RM = _build_sdk_stub(monkeypatch)
        sid = _seed_session(ctrl_mod, state_dir)

        connect_calls: list[int] = []
        call_n = [0]

        async def patched_connect(self_m, session_id):
            call_n[0] += 1
            connect_calls.append(call_n[0])

            if call_n[0] == 1:
                fc = _FakeClient()
                fc.query.side_effect = RuntimeError("boom")
            else:
                fc = _FakeClient()
                fc.set_responses([RM()])

            self_m._clients[session_id] = fc
            self_m._last_active[session_id] = time.monotonic()
            await fc.connect()
            return fc

        monkeypatch.setattr(ctrl_mod.ControlSessionManager, "_connect_session",
                            patched_connect)

        m = ctrl_mod.ControlSessionManager()
        m._idle_timeout = 3600

        async def drain(text):
            evs = []
            async for ev in m.send_message(sid, text):
                evs.append(ev)
            return evs

        # First send: hits the error
        evs = await drain("msg1")
        assert any(e.get("t") == "error" for e in evs), "expected error event"
        assert len(connect_calls) == 1
        # Client must be dropped
        assert sid not in m._clients

        # Second send: reconnects
        evs = await drain("msg2")
        assert len(connect_calls) == 2
        assert not any(e.get("t") == "error" for e in evs)


class TestShutdown:
    """shutdown() disconnects all open clients."""

    @pytest.mark.asyncio
    async def test_disconnects_all(self, ctrl_root, monkeypatch):
        root, ctrl_mod, state_dir = ctrl_root

        m = ctrl_mod.ControlSessionManager()
        f1 = _FakeClient()
        f2 = _FakeClient()
        m._clients["s1"] = f1
        m._clients["s2"] = f2

        await m.shutdown()

        assert len(m._clients) == 0
        f1.disconnect.assert_awaited_once()
        f2.disconnect.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_empty_shutdown_no_error(self, ctrl_root, monkeypatch):
        root, ctrl_mod, state_dir = ctrl_root
        m = ctrl_mod.ControlSessionManager()
        # Must not raise with no open clients
        await m.shutdown()

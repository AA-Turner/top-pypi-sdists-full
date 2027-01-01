# @scry.entry
# id: code.test-dashboard-local-mode~b7c4a812
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "topic:dashboard"
#   - "dashboard"
#   - "topic:local-mode"
#   - "local-mode"
#   - "scope:reflect-mcp"
#   - "reflect-mcp"
#   - "topic:tests"
#   - "tests"
#   - "--no-login"
#   - "reflect-dash"
# summary: >
#   Tests for the dashboard local mode (--no-login), login-mode guards,
#   root resolution with REFLECT_ROOT, reflect console non-systemd path,
#   and console_url() with no tunnel secret. Covers: local-mode 200 no
#   redirect, Host 403, Origin 403, relay local-mode notice, login-mode
#   still redirects, --no-login non-loopback refused, no-login-user
#   start refusal, REFLECT_ROOT resolution, console non-systemd pid/stop,
#   console_url no-tunnel returns None. Also: test local mode dashboard,
#   host guard, origin guard, relay notice local mode, reflect console
#   without systemd, pid file, dash.pid, console_url no tunnel.
# rationale: >
#   Without these tests, the local-mode feature can silently regress.
#   Specifically: auth bypass could fail (exposing all pages behind auth),
#   the Host/Origin guards could break (allowing CSRF from other origins),
#   the relay notice could fail to render (calling tmux in local mode),
#   or the non-systemd path could break (breaking installs without systemd).
# applies: >
#   adding local-mode features to dashboard, debugging reflect console
#   without systemd, verifying Host/Origin guards, testing console_url
# seeded_questions:
#   - "test local mode dashboard"
#   - "test --no-login dashboard"
#   - "Host header guard test dashboard"
#   - "relay notice local mode test"
#   - "reflect console without systemd test"
#   - "console_url no tunnel secret test"
# @scry.entry.end
"""
Tests for dashboard local mode (--no-login), console non-systemd path,
and console_url() with no tunnel secret.

Run: cd /mnt/ext/reflection && uv run pytest agent/runtime/tests/test_dashboard_local_mode.py -v
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock
import pytest

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_project(tmp_path: Path) -> Path:
    """Return a minimal reflect project tree under tmp_path."""
    (tmp_path / "agent" / "runtime" / "tracks" / "main" / "inbox").mkdir(parents=True)
    (tmp_path / "agent" / "secrets").mkdir(parents=True)
    return tmp_path


# ---------------------------------------------------------------------------
# Local mode: basic auth bypass and Host guard
# ---------------------------------------------------------------------------

class TestLocalMode:
    """reflect-dash --no-login behaviour."""

    @pytest.fixture(autouse=True)
    def _patch_root(self, tmp_path, monkeypatch):
        """Create a minimal project and point dashboard at it."""
        root = _make_project(tmp_path)
        monkeypatch.setenv("REFLECT_PROJECT", str(root))

        # Reset module-level globals to known state
        import agent.dashboard.app as app
        monkeypatch.setattr(app, "_LOCAL_MODE", True)
        monkeypatch.setattr(app, "_LOCAL_PORT", 8790)
        monkeypatch.setattr(app, "ROOT", root)
        monkeypatch.setattr(app, "RUNTIME", root / "agent" / "runtime")
        monkeypatch.setattr(app, "SECRETS", root / "agent" / "secrets")
        self._app = app

    def _client(self):
        from fastapi.testclient import TestClient
        return TestClient(self._app.app, raise_server_exceptions=False)

    def test_local_mode_serves_main_page_without_login(self):
        """In local mode, / returns 200 and does not redirect to /login."""
        client = self._client()
        resp = client.get(
            "/",
            headers={"Host": "127.0.0.1:8790"},
            follow_redirects=False,
        )
        assert resp.status_code == 200, f"Expected 200, got {resp.status_code}"
        assert "/login" not in resp.headers.get("location", "")

    def test_wrong_host_gets_403(self):
        """In local mode, a request with a non-loopback Host is rejected."""
        client = self._client()
        resp = client.get(
            "/",
            headers={"Host": "evil.example.com"},
            follow_redirects=False,
        )
        assert resp.status_code == 403

    def test_post_with_foreign_origin_gets_403(self):
        """In local mode, a POST with a non-loopback Origin is rejected."""
        client = self._client()
        resp = client.post(
            "/inbox/set-preview",
            data={"enabled": "1"},
            headers={
                "Host": "127.0.0.1:8790",
                "Origin": "http://evil.example.com",
            },
            follow_redirects=False,
        )
        assert resp.status_code == 403

    def test_post_with_correct_origin_passes_guard(self):
        """In local mode, a POST with matching Origin passes the guard."""
        client = self._client()
        resp = client.post(
            "/inbox/set-preview",
            data={"enabled": "1"},
            headers={
                "Host": "127.0.0.1:8790",
                "Origin": "http://127.0.0.1:8790",
            },
            follow_redirects=False,
        )
        # We may get 200, 303, or some other app-level code — not 403.
        assert resp.status_code != 403

    def test_relay_returns_local_mode_notice(self):
        """In local mode, /relay returns a notice, not the tmux page."""
        client = self._client()
        resp = client.get(
            "/relay",
            headers={"Host": "127.0.0.1:8790"},
            follow_redirects=False,
        )
        assert resp.status_code == 200
        body = resp.text
        assert "local mode" in body.lower() or "unavailable in local mode" in body.lower()

    def test_relay_session_returns_notice_in_local_mode(self):
        """In local mode, /relay/<session_id> also returns a notice."""
        client = self._client()
        resp = client.get(
            "/relay/test-session-abc123",
            headers={"Host": "127.0.0.1:8790"},
            follow_redirects=False,
        )
        assert resp.status_code in (200, 404)
        if resp.status_code == 200:
            body = resp.text
            assert "local mode" in body.lower() or "unavailable in local mode" in body.lower()

    def test_relay_post_returns_503_in_local_mode(self):
        """In local mode, POST /relay/<id>/send returns 503."""
        client = self._client()
        resp = client.post(
            "/relay/test-session-abc123/send",
            data={"message": "hello"},
            headers={
                "Host": "127.0.0.1:8790",
                "Origin": "http://127.0.0.1:8790",
                "X-Reflect-XHR": "1",
            },
            follow_redirects=False,
        )
        assert resp.status_code == 503


# ---------------------------------------------------------------------------
# Login mode: auth checks still work
# ---------------------------------------------------------------------------

class TestLoginMode:
    """Non-local mode (login required) behaviour."""

    @pytest.fixture(autouse=True)
    def _patch_root(self, tmp_path, monkeypatch):
        root = _make_project(tmp_path)
        monkeypatch.setenv("REFLECT_PROJECT", str(root))
        import agent.dashboard.app as app
        monkeypatch.setattr(app, "_LOCAL_MODE", False)
        monkeypatch.setattr(app, "_LOCAL_PORT", 8790)
        monkeypatch.setattr(app, "ROOT", root)
        monkeypatch.setattr(app, "RUNTIME", root / "agent" / "runtime")
        monkeypatch.setattr(app, "SECRETS", root / "agent" / "secrets")
        self._app = app

    def _client(self):
        from fastapi.testclient import TestClient
        return TestClient(self._app.app, raise_server_exceptions=False)

    def test_login_mode_redirects_unauthenticated_request(self):
        """Without --no-login, / redirects to /login for unauthenticated users."""
        client = self._client()
        resp = client.get(
            "/",
            headers={"Host": "prmichaelsen.reflecttech.ai"},
            follow_redirects=False,
        )
        assert resp.status_code in (302, 303)
        assert "/login" in resp.headers.get("location", "")

    def test_login_mode_accepts_public_hostname(self):
        """Without --no-login, Host checking is inactive — public hostnames are OK."""
        client = self._client()
        resp = client.get(
            "/login",
            headers={"Host": "prmichaelsen.reflecttech.ai"},
            follow_redirects=False,
        )
        # /login returns 200 for unauthenticated requests
        assert resp.status_code == 200


# ---------------------------------------------------------------------------
# Root resolution: REFLECT_ROOT env var
# ---------------------------------------------------------------------------

class TestRootResolution:
    def test_reflect_root_accepted_by_resolve_project_root(self, tmp_path, monkeypatch):
        """REFLECT_ROOT is accepted as an alias for REFLECT_PROJECT."""
        root = _make_project(tmp_path)
        monkeypatch.delenv("REFLECT_PROJECT", raising=False)
        monkeypatch.setenv("REFLECT_ROOT", str(root))
        # Also cd away from any reflect project so cwd walk-up doesn't match
        monkeypatch.chdir(tmp_path)
        from agent.lib.root import resolve_project_root
        result = resolve_project_root()
        assert result == root.resolve()

    def test_reflect_project_wins_over_reflect_root(self, tmp_path, monkeypatch):
        """When both are set, REFLECT_PROJECT takes precedence."""
        project_dir = _make_project(tmp_path / "project")
        root_dir = _make_project(tmp_path / "root")
        monkeypatch.setenv("REFLECT_PROJECT", str(project_dir))
        monkeypatch.setenv("REFLECT_ROOT", str(root_dir))
        from agent.lib.root import resolve_project_root
        result = resolve_project_root()
        assert result == project_dir.resolve()

    def test_users_py_uses_resolve_project_root(self, tmp_path, monkeypatch):
        """users.py _users_file() uses resolve_project_root() not REFLECT_ROOT alone."""
        root = _make_project(tmp_path)
        monkeypatch.setenv("REFLECT_PROJECT", str(root))
        (root / "agent" / "secrets" / "users.yaml").write_text(
            "version: 1\nusers:\n  - email: test@example.com\n    roles: [login]\ngroups: {}\n"
        )
        from agent.lib import users as _users
        # Reload to pick up new REFLECT_PROJECT
        import importlib
        importlib.reload(_users)
        assert "test@example.com" in _users.login_emails()


# ---------------------------------------------------------------------------
# reflect console: non-systemd path
# ---------------------------------------------------------------------------

class TestConsoleNonSystemd:
    """console_start / console_stop without systemd."""

    @pytest.fixture(autouse=True)
    def _setup(self, tmp_path, monkeypatch):
        root = _make_project(tmp_path)
        monkeypatch.setenv("REFLECT_PROJECT", str(root))
        from agent.cli.ops import console as _c
        import importlib
        importlib.reload(_c)
        self._c = _c
        self._root = root

    def test_console_start_without_systemd_spawns_process(self, monkeypatch):
        """console_start() with no systemd unit spawns reflect-dash and writes dash.pid."""
        import subprocess as sp
        spawned: list[list] = []

        class _FakeProc:
            pid = 99999

        def _fake_popen(cmd, **kwargs):
            spawned.append(cmd)
            return _FakeProc()

        def _fake_wait(host, port, timeout):
            return True

        def _fake_unit_present(unit):
            return False

        monkeypatch.setattr(self._c, "_systemd_unit_present", _fake_unit_present)
        monkeypatch.setattr(sp, "Popen", _fake_popen)
        monkeypatch.setattr(self._c, "_wait_for_port", _fake_wait)

        result = self._c.console_start(host="127.0.0.1")
        assert result["ok"] is True
        assert len(spawned) == 1
        assert "reflect-dash" in spawned[0][0]
        assert "--no-login" in spawned[0]

        pid_file = self._root / "agent" / "runtime" / "dash.pid"
        assert pid_file.exists()
        assert pid_file.read_text().strip() == "99999"

    def test_console_stop_removes_pid_file(self, monkeypatch):
        """console_stop() sends SIGTERM and removes dash.pid."""
        import signal as _sig

        pid_file = self._root / "agent" / "runtime" / "dash.pid"
        pid_file.parent.mkdir(parents=True, exist_ok=True)
        pid_file.write_text("99998")

        killed: list = []

        def _fake_kill(pid, sig):
            killed.append((pid, sig))

        def _fake_check(pid, sig=0):
            if killed:
                raise ProcessLookupError
            # First call: process present (before kill)
            return None

        def _fake_unit_present(unit):
            return False

        monkeypatch.setattr(self._c, "_systemd_unit_present", _fake_unit_present)
        monkeypatch.setattr(os, "kill", _fake_kill)

        result = self._c.console_stop()
        assert result["ok"] is True
        assert not pid_file.exists()

    def test_console_start_with_systemd_uses_systemctl(self, monkeypatch):
        """When systemd unit is present, console_start uses systemctl, not Popen."""
        spawned: list = []

        def _fake_unit_present(unit):
            return unit == "reflect-dash"

        def _fake_run_systemctl(verb, units, timeout=30):
            spawned.append(verb)
            return {"ok": True, "exit_code": 0, "stdout": "ok", "stderr": "", "units": units, "verb": verb}

        monkeypatch.setattr(self._c, "_systemd_unit_present", _fake_unit_present)
        monkeypatch.setattr(self._c, "_run_systemctl", _fake_run_systemctl)

        result = self._c.console_start()
        assert result["ok"] is True
        assert "start" in spawned

    def test_start_with_tunnel_fails_when_tunnel_unit_absent(self, monkeypatch):
        """console_start(with_tunnel=True) fails before starting anything."""
        import subprocess as sp

        spawned: list = []

        def _fake_unit_present(unit):
            return False  # neither unit present

        def _fake_popen(cmd, **kwargs):
            spawned.append(cmd)

        monkeypatch.setattr(self._c, "_systemd_unit_present", _fake_unit_present)
        monkeypatch.setattr(sp, "Popen", _fake_popen)

        result = self._c.console_start(with_tunnel=True)
        assert result["ok"] is False
        assert len(spawned) == 0  # nothing started
        assert "reflect-dash-tunnel" in result.get("stderr", "")

    def test_env_with_xdg_uses_current_uid(self):
        """_env_with_xdg() uses the actual uid, not 1000."""
        env = self._c._env_with_xdg()
        expected = f"/run/user/{os.getuid()}"
        assert env.get("XDG_RUNTIME_DIR") == expected


# ---------------------------------------------------------------------------
# console_url: no tunnel secret → public: None
# ---------------------------------------------------------------------------

class TestConsoleUrl:
    def test_console_url_no_tunnel_returns_none(self, tmp_path, monkeypatch):
        """With no cloudflare.tunnel.url secret, console_url returns public: None."""
        root = _make_project(tmp_path)
        monkeypatch.setenv("REFLECT_PROJECT", str(root))
        from agent.cli.ops import console as _c
        import importlib
        importlib.reload(_c)

        result = _c.console_url()
        assert result["ok"] is True
        assert result["public"] is None
        assert result["local"] == "http://127.0.0.1:8790"
        assert result["ssh"] is None

    def test_console_url_with_tunnel_secret(self, tmp_path, monkeypatch):
        """With a tunnel secret, console_url returns the URL and an ssh line."""
        root = _make_project(tmp_path)
        secret_path = root / "agent" / "secrets" / "cloudflare.tunnel.url"
        secret_path.write_text("https://example.reflecttech.ai")
        monkeypatch.setenv("REFLECT_PROJECT", str(root))
        from agent.cli.ops import console as _c
        import importlib
        importlib.reload(_c)

        result = _c.console_url()
        assert result["public"] == "https://example.reflecttech.ai"
        assert result["ssh"] is not None

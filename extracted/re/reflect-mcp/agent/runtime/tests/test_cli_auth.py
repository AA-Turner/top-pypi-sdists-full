"""Tests for the REFLECT_CREDENTIAL_SCHEME=cli auth scheme.

Covers:
  - configure_credentials() under cli: all five variables are cleared
  - reflect.env with cli + exported ANTHROPIC_BASE_URL: variable is gone
    after bootstrap_reflect_credentials()
  - proxy, api, aws_bedrock set exactly the expected vars (regression)
  - REFLECT_CREDENTIAL_SCHEME=cli with REFLECT_USE_API=1 → behaves as cli
  - dispatch proxy preflight returns False under cli
  - llm.py routes to SDK path under cli and aws_bedrock, client path otherwise
  - llm.py complete() raises RuntimeError with running event loop
  - doctor under cli emits cli-login, no proxy-* checks (subprocess mocked)
"""
from __future__ import annotations

import asyncio
import os
import socket
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


# ---------------------------------------------------------------------------
# credentials.py tests
# ---------------------------------------------------------------------------

def _fresh_env(overrides: dict) -> dict:
    """Return a copy of os.environ with overrides applied."""
    env = dict(os.environ)
    env.update(overrides)
    return env


class TestConfigureCredentials:
    """configure_credentials() behaviour under each scheme."""

    _CLEARED = (
        "ANTHROPIC_BASE_URL",
        "ANTHROPIC_API_KEY",
        "ANTHROPIC_AUTH_TOKEN",
        "CLAUDE_CODE_USE_BEDROCK",
        "CLAUDE_CODE_USE_VERTEX",
    )

    def _run(self, pre_env: dict) -> dict:
        """Run configure_credentials() with pre_env, return post-env delta."""
        import agent.lib.credentials as cred_mod
        with patch.dict(os.environ, pre_env, clear=True):
            cred_mod.configure_credentials()
            return dict(os.environ)

    def test_cli_clears_all_five(self):
        pre = {
            "REFLECT_CREDENTIAL_SCHEME": "cli",
            "ANTHROPIC_BASE_URL": "http://localhost:9000",
            "ANTHROPIC_API_KEY": "dummy",
            "ANTHROPIC_AUTH_TOKEN": "tok",
            "CLAUDE_CODE_USE_BEDROCK": "1",
            "CLAUDE_CODE_USE_VERTEX": "1",
        }
        post = self._run(pre)
        for var in self._CLEARED:
            assert var not in post, f"{var} should be absent after cli scheme"

    def test_cli_with_reflect_use_api_behaves_as_cli(self):
        """REFLECT_CREDENTIAL_SCHEME=cli wins over REFLECT_USE_API=1."""
        pre = {
            "REFLECT_CREDENTIAL_SCHEME": "cli",
            "REFLECT_USE_API": "1",
            "ANTHROPIC_BASE_URL": "http://localhost:9000",
            "ANTHROPIC_API_KEY": "sk-test",
        }
        post = self._run(pre)
        assert "ANTHROPIC_BASE_URL" not in post
        assert "ANTHROPIC_API_KEY" not in post

    def test_proxy_sets_base_url_and_dummy_key(self):
        pre: dict = {}  # default scheme
        post = self._run(pre)
        assert post.get("ANTHROPIC_BASE_URL") == "http://localhost:9000"
        assert post.get("ANTHROPIC_API_KEY") == "dummy"

    def test_api_sets_nothing(self):
        pre = {"REFLECT_CREDENTIAL_SCHEME": "api", "ANTHROPIC_API_KEY": "sk-real"}
        post = self._run(pre)
        # api scheme returns early; existing key untouched
        assert post.get("ANTHROPIC_API_KEY") == "sk-real"
        assert "ANTHROPIC_BASE_URL" not in post

    def test_aws_bedrock_sets_aws_vars(self):
        pre = {
            "REFLECT_CREDENTIAL_SCHEME": "aws_bedrock",
            "REFLECT_AWS_PROFILE": "my-profile",
            "REFLECT_AWS_REGION": "eu-west-1",
        }
        post = self._run(pre)
        assert post.get("AWS_PROFILE") == "my-profile"
        assert post.get("AWS_REGION") == "eu-west-1"
        assert "ANTHROPIC_BASE_URL" not in post
        assert "ANTHROPIC_API_KEY" not in post


class TestBootstrapFromFile:
    """bootstrap_reflect_credentials() with cli + exported ANTHROPIC_BASE_URL."""

    def test_exported_base_url_cleared_under_cli(self, tmp_path):
        env_dir = tmp_path / "agent" / "runtime"
        env_dir.mkdir(parents=True)
        env_file = env_dir / "reflect.env"
        env_file.write_text("REFLECT_CREDENTIAL_SCHEME=cli\n")

        import agent.lib.credentials as cred_mod
        import agent.lib.root as root_mod

        with patch("agent.lib.credentials.resolve_project_root", return_value=tmp_path):
            with patch.dict(
                os.environ,
                {"ANTHROPIC_BASE_URL": "http://localhost:9000"},
                clear=False,
            ):
                cred_mod.bootstrap_reflect_credentials()
                assert "ANTHROPIC_BASE_URL" not in os.environ


# ---------------------------------------------------------------------------
# dispatch.py proxy preflight test
# ---------------------------------------------------------------------------

class TestProxyPreflight:
    def test_cli_scheme_returns_false(self):
        """_proxy_preflight_check() must return False under cli scheme."""
        import agent.runtime.dispatch as dispatch_mod

        with patch.dict(
            os.environ,
            {"REFLECT_CREDENTIAL_SCHEME": "cli"},
            clear=False,
        ):
            # Patch _load_reflect_env_for_dispatch to be a no-op so the
            # function reads from os.environ directly.
            with patch.object(dispatch_mod, "_load_reflect_env_for_dispatch"):
                result = dispatch_mod._proxy_preflight_check()
        assert result is False, "cli scheme should not block wakes"


# ---------------------------------------------------------------------------
# llm.py routing tests
# ---------------------------------------------------------------------------

class TestLlmRouting:
    """llm.complete() and llm.acomplete() route by scheme."""

    def _mock_client_call(self, text="OK"):
        """Return a patch for _client_call that returns `text`."""
        return patch("agent.lib.llm._client_call", return_value=text)

    def _mock_sdk_call(self, text="OK"):
        """Return a patch for _sdk_call coroutine that returns `text`."""
        async def _fake(*a, **kw):
            return text
        return patch("agent.lib.llm._sdk_call", side_effect=_fake)

    def _run_complete(self, scheme: str, text="OK") -> str:
        import agent.lib.llm as llm_mod
        env = {"REFLECT_CREDENTIAL_SCHEME": scheme}
        with patch.dict(os.environ, env, clear=False):
            with patch.object(
                sys.modules.get("agent.lib.credentials", __import__("agent.lib.credentials")),
                "bootstrap_reflect_credentials",
            ):
                if scheme in ("cli", "aws_bedrock"):
                    with self._mock_sdk_call(text):
                        return llm_mod.complete(
                            "hi", model="claude-haiku-4-5",
                            max_tokens=10, timeout_s=5.0,
                        )
                else:
                    with self._mock_client_call(text):
                        return llm_mod.complete(
                            "hi", model="claude-haiku-4-5",
                            max_tokens=10, timeout_s=5.0,
                        )

    def test_proxy_uses_client_path(self):
        import agent.lib.llm as llm_mod
        with patch.dict(os.environ, {"REFLECT_CREDENTIAL_SCHEME": ""}, clear=False):
            with patch("agent.lib.credentials.bootstrap_reflect_credentials"):
                with patch("agent.lib.llm._client_call", return_value="client-ok") as m:
                    result = llm_mod.complete(
                        "hi", model="m", max_tokens=10, timeout_s=5.0,
                    )
        assert result == "client-ok"
        m.assert_called_once()

    def test_cli_uses_sdk_path(self):
        import agent.lib.llm as llm_mod

        async def _fake_sdk(*a, **kw):
            return "sdk-ok"

        with patch.dict(os.environ, {"REFLECT_CREDENTIAL_SCHEME": "cli"}, clear=False):
            with patch("agent.lib.credentials.bootstrap_reflect_credentials"):
                with patch("agent.lib.llm._sdk_call", side_effect=_fake_sdk) as m:
                    result = llm_mod.complete(
                        "hi", model="m", max_tokens=10, timeout_s=5.0,
                    )
        assert result == "sdk-ok"
        m.assert_called_once()

    def test_aws_bedrock_uses_sdk_path(self):
        import agent.lib.llm as llm_mod

        async def _fake_sdk(*a, **kw):
            return "bedrock-ok"

        with patch.dict(
            os.environ, {"REFLECT_CREDENTIAL_SCHEME": "aws_bedrock"}, clear=False
        ):
            with patch("agent.lib.credentials.bootstrap_reflect_credentials"):
                with patch("agent.lib.llm._sdk_call", side_effect=_fake_sdk) as m:
                    result = llm_mod.complete(
                        "hi", model="m", max_tokens=10, timeout_s=5.0,
                    )
        assert result == "bedrock-ok"
        m.assert_called_once()

    def test_sdk_call_passes_tools_empty_list(self):
        """_sdk_call uses tools=[] (not tools=None)."""
        import agent.lib.llm as llm_mod

        captured_opts = {}

        # claude_agent_sdk.query is an async generator — mock must match.
        # Use a named class so duck-typing in _sdk_call works.
        class _FakeTextBlock:
            text = "answer"

        class _FakeMsg:
            content = [_FakeTextBlock()]

        async def _fake_query(*, prompt, options=None, **kw):
            captured_opts["opts"] = options
            yield _FakeMsg()

        with patch.dict(os.environ, {"REFLECT_CREDENTIAL_SCHEME": "cli"}, clear=False):
            with patch("agent.lib.credentials.bootstrap_reflect_credentials"):
                with patch("claude_agent_sdk.query", new=_fake_query):
                    asyncio.run(llm_mod.acomplete(
                        "hi", model="m", max_tokens=10, timeout_s=5.0,
                    ))
        opts = captured_opts.get("opts")
        assert opts is not None
        assert opts.tools == [], "tools must be [] to restrict tool access"

    def test_complete_raises_in_running_loop(self):
        """complete() raises RuntimeError when an event loop is running."""
        import agent.lib.llm as llm_mod

        async def _test():
            with pytest.raises(RuntimeError, match="running event loop"):
                llm_mod.complete("hi", model="m", max_tokens=10, timeout_s=5.0)

        asyncio.run(_test())


# ---------------------------------------------------------------------------
# doctor.py tests
# ---------------------------------------------------------------------------

class TestDoctorCliScheme:
    """doctor.run_checks() under cli scheme emits cli-login, no proxy-*."""

    def _run(self, auth_status_json: str) -> list[dict]:
        import agent.cli.doctor as doc

        proc = MagicMock()
        proc.stdout = auth_status_json
        proc.returncode = 0

        # Use a fresh temp dir with no DB files so doctor skips DB checks.
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            tracks_dir = td_path / "agent" / "runtime" / "tracks"
            tracks_dir.mkdir(parents=True)
            # DB paths point to non-existent files → doctor skips those checks.
            scry_db = td_path / "no-such-scry.db"
            state_db = td_path / "no-such-state.db"

            # Create a fake CLI binary so the binary-not-found path isn't taken.
            fake_cli_dir = td_path / "fakesdk" / "_bundled"
            fake_cli_dir.mkdir(parents=True)
            fake_cli = fake_cli_dir / "claude"
            fake_cli.write_text("#!/bin/sh\n")
            fake_cli.chmod(0o755)

            doc.PROJECT_ROOT = td_path
            doc.TRACKS_DIR = tracks_dir
            doc.SCRY_DB = scry_db
            doc.STATE_DB = state_db

            try:
                with patch.dict(
                    os.environ,
                    {"REFLECT_CREDENTIAL_SCHEME": "cli"},
                    clear=False,
                ):
                    with patch("agent.lib.credentials.bootstrap_reflect_credentials"):
                        # Mock subprocess.run for crontab + auth status calls.
                        def _mock_run(cmd, **kw):
                            m = MagicMock()
                            m.returncode = 0
                            if "auth" in cmd and "status" in cmd:
                                m.stdout = auth_status_json
                            else:
                                m.stdout = ""
                            return m

                        with patch("subprocess.run", side_effect=_mock_run):
                            # Point SDK __file__ at our fake binary's parent parent.
                            fake_sdk_init = td_path / "fakesdk" / "__init__.py"
                            fake_sdk_init.write_text("")
                            with patch("claude_agent_sdk.__file__", str(fake_sdk_init)):
                                return doc.run_checks()
            finally:
                doc.PROJECT_ROOT = None
                doc.TRACKS_DIR = None
                doc.SCRY_DB = None
                doc.STATE_DB = None

    def test_cli_scheme_has_cli_login_check(self):
        checks = self._run('{"loggedIn": true, "authMethod": "claude.ai"}')
        check_ids = [c["check"] for c in checks]
        assert "cli-login" in check_ids, "cli-login check must be present under cli scheme"

    def test_cli_scheme_no_proxy_checks(self):
        checks = self._run('{"loggedIn": true, "authMethod": "claude.ai"}')
        check_ids = [c["check"] for c in checks]
        assert "proxy-running" not in check_ids
        assert "proxy-credentials-valid" not in check_ids

    def test_cli_login_pass_when_logged_in(self):
        checks = self._run('{"loggedIn": true, "authMethod": "api_key"}')
        cli_check = next(c for c in checks if c["check"] == "cli-login")
        assert cli_check["status"] == "PASS"

    def test_cli_login_fail_when_not_logged_in(self):
        checks = self._run('{"loggedIn": false, "authMethod": "none"}')
        cli_check = next(c for c in checks if c["check"] == "cli-login")
        assert cli_check["status"] == "FAIL"

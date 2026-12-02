"""Tests for cmpnd.cli.commands.login."""

from __future__ import annotations

import argparse
import json
import threading
import urllib.parse
import urllib.request
from argparse import Namespace
from unittest import mock

import httpx
import pytest

from cmpnd import _http
from cmpnd.cli import credentials
from cmpnd.cli.api_client import CliError
from cmpnd.cli.commands import login
from cmpnd_ingest import user_agent


@pytest.fixture
def config_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("CMPND_CONFIG_DIR", str(tmp_path))
    # Login ends with the skill offer, which reads the home folder's install record.
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    return tmp_path


class TestBrowserFlow:
    def test_captures_code_and_exchanges_for_token(self, config_dir):
        captured_url: dict[str, str] = {}
        exchange_calls: list[tuple[str, str]] = []

        def fake_open(url: str) -> bool:
            captured_url["url"] = url
            parsed = urllib.parse.urlparse(url)
            params = dict(urllib.parse.parse_qsl(parsed.query))
            callback = params["callback"]
            state = params["state"]

            # Simulate the Rails-side redirect back to the loopback — with
            # an opaque code, not the credential.
            def hit_callback():
                final = f"{callback}?state={urllib.parse.quote(state)}&code=test_code_xyz"
                urllib.request.urlopen(final, timeout=5).read()

            threading.Thread(target=hit_callback, daemon=True).start()
            return True

        def fake_exchange(endpoint: str, code: str) -> str:
            exchange_calls.append((endpoint, code))
            return "cmpnd_test_token"

        token = login._run_browser_flow(
            "http://localhost:3000",
            open_url=fake_open,
            print_fn=lambda _s: None,
            timeout_seconds=10,
            exchange_fn=fake_exchange,
        )
        assert token == "cmpnd_test_token"
        assert captured_url["url"].startswith("http://localhost:3000/cli/auth?")
        assert exchange_calls == [("http://localhost:3000", "test_code_xyz")]

    def test_rejects_mismatched_state(self, config_dir):
        def fake_open(url: str) -> bool:
            parsed = urllib.parse.urlparse(url)
            params = dict(urllib.parse.parse_qsl(parsed.query))
            callback = params["callback"]

            def hit_callback():
                bad = f"{callback}?state=WRONG&code=test_code_xyz"
                try:
                    urllib.request.urlopen(bad, timeout=5).read()
                except Exception:
                    pass  # 400 is expected

            threading.Thread(target=hit_callback, daemon=True).start()
            return True

        with pytest.raises(CliError, match="Timed out"):
            login._run_browser_flow(
                "http://localhost:3000",
                open_url=fake_open,
                print_fn=lambda _s: None,
                timeout_seconds=2,
                exchange_fn=lambda _e, _c: "should_not_be_called",
            )

    def test_timeout_when_callback_never_arrives(self, config_dir):
        with pytest.raises(CliError, match="Timed out"):
            login._run_browser_flow(
                "http://localhost:3000",
                open_url=lambda _url: True,
                print_fn=lambda _s: None,
                timeout_seconds=1,
                exchange_fn=lambda _e, _c: "unused",
            )


def _auth_url_params(**flow_kwargs) -> dict[str, str]:
    """Run the browser flow to the point the URL is opened; return its query."""
    captured: dict[str, str] = {}

    def fake_open(url: str) -> bool:
        captured["url"] = url
        return True

    with pytest.raises(CliError, match="Timed out"):
        login._run_browser_flow(
            "http://localhost:3000",
            open_url=fake_open,
            print_fn=lambda _s: None,
            timeout_seconds=0,
            exchange_fn=lambda _e, _c: "unused",
            **flow_kwargs,
        )
    return dict(urllib.parse.parse_qsl(urllib.parse.urlparse(captured["url"]).query))


class TestAdminScope:
    def test_plain_login_asks_for_no_scope_group(self, config_dir):
        # The server mints its default key scopes when no scope is sent.
        assert "scope" not in _auth_url_params()

    def test_admin_login_asks_for_the_admin_group(self, config_dir):
        assert _auth_url_params(admin=True)["scope"] == "admin"

    def test_admin_timeout_names_the_likely_refusal(self, config_dir):
        # serve refuses a non-admin's --admin request in the browser, so the CLI
        # sees only a missing callback; the timeout says what that usually means.
        with pytest.raises(CliError, match="platform admin"):
            login._run_browser_flow(
                "http://localhost:3000",
                open_url=lambda _url: True,
                print_fn=lambda _s: None,
                timeout_seconds=0,
                exchange_fn=lambda _e, _c: "unused",
                admin=True,
            )

    def test_parser_accepts_admin_flag(self):
        parser = argparse.ArgumentParser(prog="cmpnd")
        login.register(parser.add_subparsers(dest="resource"))
        assert parser.parse_args(["login", "--admin"]).admin is True
        assert parser.parse_args(["login"]).admin is False

    def test_handle_login_passes_admin_to_the_browser_flow(self, config_dir):
        with (
            mock.patch.object(login, "_run_browser_flow", autospec=True, return_value="cmpnd_admin_key") as flow,
            mock.patch.object(login, "_verify_and_store", autospec=True, return_value={}),
        ):
            login.handle_login(
                None,
                Namespace(endpoint="http://localhost:3000", with_token=False, no_browser=True, admin=True),
            )
        flow.assert_called_once_with("http://localhost:3000", no_browser=True, admin=True, org=None)

    def test_admin_and_org_reach_the_browser_flow_together(self, config_dir):
        with (
            mock.patch.object(login, "_run_browser_flow", autospec=True, return_value="cmpnd_admin_key") as flow,
            mock.patch.object(login, "_verify_and_store", autospec=True, return_value={}) as verify,
        ):
            login.handle_login(
                None,
                Namespace(endpoint="http://localhost:3000", with_token=False, no_browser=True, admin=True, org="acme"),
            )
        flow.assert_called_once_with("http://localhost:3000", no_browser=True, admin=True, org="acme")
        verify.assert_called_once_with("http://localhost:3000", "cmpnd_admin_key", "acme", admin=True)

    def test_admin_with_token_is_refused(self, config_dir, monkeypatch):
        # A pasted key keeps the scopes it was minted with, so --admin cannot
        # apply; saying so beats silently storing a key without admin scopes.
        monkeypatch.setattr("sys.stdin.isatty", lambda: False)
        monkeypatch.setattr("sys.stdin.read", lambda: "cmpnd_pasted_key\n")
        with pytest.raises(CliError, match="--admin"):
            login.handle_login(
                None,
                Namespace(endpoint="http://localhost:3000", with_token=True, no_browser=False, admin=True),
            )
        assert credentials.load("http://localhost:3000") is None


def _me(scopes: list[str]) -> dict[str, object]:
    return {
        "user": {"email": "op@example.com"},
        "organization": {"name": "Ops"},
        "api_key": {"id": "k_minted", "name": "CLI admin: box", "scopes": scopes},
    }


def _admin_login(config_dir, me: dict[str, object]):
    """Drive handle_login --admin with the browser flow returning a fresh key and a
    spec'd ApiClient answering /auth/me with ``me``; returns the client double."""
    credentials.save("http://localhost:3000", "cmpnd_previous_working_key")
    client = mock.create_autospec(login.api_client.ApiClient, instance=True)
    client.get.return_value = me
    with (
        mock.patch.object(login, "_run_browser_flow", autospec=True, return_value="cmpnd_fresh_key"),
        mock.patch.object(login.api_client, "ApiClient", return_value=client),
    ):
        login.handle_login(
            None,
            Namespace(endpoint="http://localhost:3000", with_token=False, no_browser=True, admin=True),
        )
    return client


class TestAdminScopesVerified:
    """serve and the CLI release independently. A serve that predates --admin
    ignores scope=admin and mints an ordinary key, which /auth/me accepts, so the
    CLI reads the scopes back before it stores anything."""

    def test_key_with_admin_scopes_is_stored(self, config_dir, capsys):
        client = _admin_login(config_dir, _me(["traces:read", "admin:orgs:read", "admin:users:read"]))
        assert credentials.load("http://localhost:3000") == "cmpnd_fresh_key"
        client.delete.assert_not_called()
        assert "op@example.com" in capsys.readouterr().out

    def test_key_without_admin_scopes_is_revoked_and_not_stored(self, config_dir):
        with pytest.raises(CliError, match="does not support cmpnd login --admin") as err:
            _admin_login(config_dir, _me(["traces:read", "traces:write"]))
        assert "has been revoked" in str(err.value)
        assert "serve release that supports admin login" in str(err.value)
        # The previously stored, working key survives.
        assert credentials.load("http://localhost:3000") == "cmpnd_previous_working_key"

    def test_minted_key_is_revoked_by_its_own_id(self, config_dir):
        client = mock.create_autospec(login.api_client.ApiClient, instance=True)
        client.get.return_value = _me(["traces:read"])
        with (
            mock.patch.object(login.api_client, "ApiClient", return_value=client),
            pytest.raises(CliError),
        ):
            login._verify_and_store("http://localhost:3000", "cmpnd_fresh_key", admin=True)
        client.delete.assert_called_once_with("/api/v1/auth/api-keys/k_minted")

    def test_failed_revoke_says_to_revoke_by_hand(self, config_dir):
        client = mock.create_autospec(login.api_client.ApiClient, instance=True)
        client.get.return_value = _me(["traces:read"])
        client.delete.side_effect = CliError("boom")
        with (
            mock.patch.object(login.api_client, "ApiClient", return_value=client),
            pytest.raises(CliError, match="Revoke the key it minted"),
        ):
            login._verify_and_store("http://localhost:3000", "cmpnd_fresh_key", admin=True)
        assert credentials.load("http://localhost:3000") is None

    def test_plain_login_does_not_check_scopes(self, config_dir):
        client = mock.create_autospec(login.api_client.ApiClient, instance=True)
        client.get.return_value = _me(["traces:read"])
        with mock.patch.object(login.api_client, "ApiClient", return_value=client):
            login._verify_and_store("http://localhost:3000", "cmpnd_plain_key")
        assert credentials.load("http://localhost:3000") == "cmpnd_plain_key"
        client.delete.assert_not_called()


class TestHandleLogin:
    def test_with_token_stores_after_verify(self, config_dir, monkeypatch, capsys):
        monkeypatch.setattr("sys.stdin.isatty", lambda: False)
        monkeypatch.setattr("sys.stdin.read", lambda: "cmpnd_pasted_key\n")

        fake_client = mock.MagicMock()
        fake_client.get.return_value = {
            "user": {"email": "u@example.com"},
            "organization": {"name": "Acme"},
        }
        with mock.patch.object(login.api_client, "ApiClient", return_value=fake_client):
            login.handle_login(
                None,
                Namespace(endpoint="http://localhost:3000", with_token=True, no_browser=False),
            )

        fake_client.get.assert_called_once_with("/api/v1/auth/me")
        assert credentials.load("http://localhost:3000") == "cmpnd_pasted_key"
        out = capsys.readouterr().out
        assert "u@example.com" in out
        assert "Acme" in out

    def test_second_org_login_keeps_both_keys(self, config_dir, monkeypatch):
        # Keys are bound to one org at mint, so logging in for a second org
        # stores a second key beside the first instead of overwriting it.
        monkeypatch.setattr("sys.stdin.isatty", lambda: False)
        ep = "http://localhost:3000"
        for key, org_id, slug in (("cmpnd_own", "o_own", "own"), ("cmpnd_acme", "o_acme", "acme")):
            monkeypatch.setattr("sys.stdin.read", lambda key=key: key + "\n")
            fake_client = mock.MagicMock()
            fake_client.get.return_value = {
                "user": {"email": "u@example.com"},
                "organization": {"id": org_id, "name": slug.title(), "slug": slug},
            }
            with mock.patch.object(login.api_client, "ApiClient", return_value=fake_client):
                login.handle_login(None, Namespace(endpoint=ep, with_token=True, no_browser=False))

        assert {k.org_id: k.api_key for k in credentials.stored_keys(ep)} == {
            "o_own": "cmpnd_own",
            "o_acme": "cmpnd_acme",
        }
        assert credentials.active_org(ep) == "o_acme"
        assert credentials.load(ep) == "cmpnd_acme"

    def test_org_flag_rides_on_the_approval_url(self, config_dir):
        opened: list[str] = []
        with pytest.raises(CliError, match="Timed out"):
            login._run_browser_flow(
                "http://localhost:3000",
                open_url=lambda url: opened.append(url) or True,
                print_fn=lambda _s: None,
                timeout_seconds=0,
                org="acme",
            )
        params = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(opened[0]).query))
        assert params["org"] == "acme"

    def test_no_org_flag_sends_no_org(self, config_dir):
        opened: list[str] = []
        with pytest.raises(CliError, match="Timed out"):
            login._run_browser_flow(
                "http://localhost:3000",
                open_url=lambda url: opened.append(url) or True,
                print_fn=lambda _s: None,
                timeout_seconds=0,
            )
        params = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(opened[0]).query))
        assert "org" not in params

    def test_org_flag_passes_through_handle_login(self, config_dir):
        fake_client = mock.MagicMock()
        fake_client.get.return_value = {"organization": {"id": "o_acme", "name": "Acme", "slug": "acme"}}
        with (
            mock.patch.object(login, "_run_browser_flow", return_value="cmpnd_acme") as flow,
            mock.patch.object(login.api_client, "ApiClient", return_value=fake_client),
        ):
            login.handle_login(
                None,
                Namespace(endpoint="http://localhost:3000", with_token=False, no_browser=True, org="acme"),
            )
        assert flow.call_args.kwargs["org"] == "acme"
        assert credentials.active_org("http://localhost:3000") == "o_acme"

    def test_key_for_another_org_than_requested_is_not_stored(self, config_dir, monkeypatch):
        monkeypatch.setattr("sys.stdin.isatty", lambda: False)
        monkeypatch.setattr("sys.stdin.read", lambda: "cmpnd_own\n")
        fake_client = mock.MagicMock()
        fake_client.get.return_value = {"organization": {"id": "o_own", "name": "Own", "slug": "own"}}
        with mock.patch.object(login.api_client, "ApiClient", return_value=fake_client):
            with pytest.raises(CliError, match="bound to Own, not 'acme'"):
                login.handle_login(
                    None,
                    Namespace(endpoint="http://localhost:3000", with_token=True, no_browser=False, org="acme"),
                )
        assert credentials.load("http://localhost:3000") is None

    def test_with_token_empty_raises(self, config_dir, monkeypatch):
        monkeypatch.setattr("sys.stdin.isatty", lambda: False)
        monkeypatch.setattr("sys.stdin.read", lambda: "\n")

        with pytest.raises(CliError, match="No API key"):
            login.handle_login(
                None,
                Namespace(endpoint="http://localhost:3000", with_token=True, no_browser=False),
            )
        assert credentials.load("http://localhost:3000") is None

    def test_failed_verify_does_not_store(self, config_dir, monkeypatch):
        monkeypatch.setattr("sys.stdin.isatty", lambda: False)
        monkeypatch.setattr("sys.stdin.read", lambda: "cmpnd_bad\n")

        fake_client = mock.MagicMock()
        fake_client.get.side_effect = CliError("Invalid API key")
        with mock.patch.object(login.api_client, "ApiClient", return_value=fake_client):
            with pytest.raises(CliError, match="Invalid API key"):
                login.handle_login(
                    None,
                    Namespace(endpoint="http://localhost:3000", with_token=True, no_browser=False),
                )
        assert credentials.load("http://localhost:3000") is None


class TestCodeExchange:
    """The code exchange goes through the SDK's HTTP client, so serve can count the
    release that logged in by its ``User-Agent``."""

    @pytest.fixture
    def sent(self, monkeypatch):
        requests: list[httpx.Request] = []
        answers: list[httpx.Response] = []

        def handle(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            return answers.pop(0) if answers else httpx.Response(200, json={"api_key": "cmpnd_exchanged"})

        real_new_client = _http.new_client

        def new_client(**kwargs):
            return real_new_client(transport=httpx.MockTransport(handle), **kwargs)

        monkeypatch.setattr(_http, "new_client", new_client)
        return requests, answers

    def test_exchange_sends_the_release_user_agent(self, sent):
        requests, _ = sent
        token = login._exchange_code("http://localhost:3000/", "code_abc")
        assert token == "cmpnd_exchanged"
        assert len(requests) == 1
        request = requests[0]
        assert request.method == "POST"
        assert str(request.url) == "http://localhost:3000/api/v1/auth/cli/exchange"
        assert request.headers["User-Agent"] == user_agent.user_agent()
        assert request.headers["User-Agent"].startswith("cmpnd/")
        assert request.headers["Content-Type"] == "application/json"
        assert request.headers["Accept"] == "application/json"
        assert "X-API-Key" not in request.headers
        assert json.loads(request.read()) == {"code": "code_abc"}

    def test_refused_code_names_the_server_reason(self, sent):
        _, answers = sent
        answers.append(httpx.Response(400, json={"error": "code expired or already used"}))
        with pytest.raises(CliError, match="Failed to exchange login code.*code expired or already used"):
            login._exchange_code("http://localhost:3000", "stale")

    def test_unreachable_server_is_a_cli_error(self, monkeypatch):
        real_new_client = _http.new_client

        def refuse(request: httpx.Request) -> httpx.Response:
            raise httpx.ConnectError("connection refused", request=request)

        monkeypatch.setattr(
            _http, "new_client", lambda **kwargs: real_new_client(transport=httpx.MockTransport(refuse), **kwargs)
        )
        with pytest.raises(CliError, match="Failed to exchange login code"):
            login._exchange_code("http://localhost:3000", "code_abc")

    def test_answer_without_a_key_is_refused(self, sent):
        _, answers = sent
        answers.append(httpx.Response(200, json={"something": "else"}))
        with pytest.raises(CliError, match="did not include an api_key"):
            login._exchange_code("http://localhost:3000", "code_abc")


class TestHandleLogout:
    def test_clears_stored_credentials(self, config_dir, capsys):
        credentials.save("http://localhost:3000", "cmpnd_x")
        login.handle_logout(None, Namespace(endpoint="http://localhost:3000"))
        assert credentials.load("http://localhost:3000") is None
        assert "Removed" in capsys.readouterr().out

    def test_noop_when_nothing_stored(self, config_dir, capsys):
        login.handle_logout(None, Namespace(endpoint="http://localhost:3000"))
        assert "No stored credentials" in capsys.readouterr().out


class TestResolveConfigFallback:
    def test_stored_credentials_used_when_no_flag_or_env(self, config_dir, monkeypatch):
        from cmpnd.cli.api_client import resolve_config

        monkeypatch.delenv("CMPND_API_KEY", raising=False)
        credentials.save("http://localhost:3000", "cmpnd_stored")
        api_key, endpoint = resolve_config(Namespace(api_key=None, endpoint="http://localhost:3000"))
        assert api_key == "cmpnd_stored"
        assert endpoint == "http://localhost:3000"

    def test_flag_wins_over_stored(self, config_dir, monkeypatch):
        from cmpnd.cli.api_client import resolve_config

        monkeypatch.delenv("CMPND_API_KEY", raising=False)
        credentials.save("http://localhost:3000", "cmpnd_stored")
        api_key, _ = resolve_config(Namespace(api_key="cmpnd_flag", endpoint="http://localhost:3000"))
        assert api_key == "cmpnd_flag"

    def test_error_points_at_login(self, config_dir, monkeypatch):
        from cmpnd.cli.api_client import resolve_config

        monkeypatch.delenv("CMPND_API_KEY", raising=False)
        with pytest.raises(CliError, match="cmpnd login"):
            resolve_config(Namespace(api_key=None, endpoint="http://localhost:3000"))

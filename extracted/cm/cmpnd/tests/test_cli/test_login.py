"""Tests for cmpnd.cli.commands.login."""

from __future__ import annotations

import argparse
import io
import json
import sys
from argparse import Namespace
from unittest import mock

import httpx
import pytest

from cmpnd import _http
from cmpnd.cli import credentials
from cmpnd.cli.api_client import CliError
from cmpnd.cli.commands import login
from cmpnd_ingest import endpoints, user_agent
from cmpnd_ingest.endpoints import Endpoints


@pytest.fixture
def config_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("CMPND_CONFIG_DIR", str(tmp_path))
    # Login ends with the skill offer, which reads the home folder's install record.
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    return tmp_path


ENDPOINT = "http://localhost:3000"


class Server:
    """Scripted answers for the start and the exchange, over a real httpx client
    on a MockTransport, so each test asserts what goes on the wire."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []
        self.start = httpx.Response(
            201,
            json={
                "device_code": "dev_secret",
                "user_code": "BCDF-GHJK",
                "verification_uri": "https://platform.example/cli/auth",
                "verification_uri_complete": "https://platform.example/cli/auth?code=BCDF-GHJK",
                "expires_in": 600,
                "interval": 5,
            },
        )
        self.polls: list[httpx.Response | Exception] = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if request.url.path == login.START_PATH:
            return self.start
        answer = self.polls.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    def bodies(self, path: str) -> list[dict[str, object]]:
        return [json.loads(r.read()) for r in self.requests if r.url.path == path]


def pending(code: str = "authorization_pending", interval: int = 5) -> httpx.Response:
    return httpx.Response(
        400,
        headers={"Retry-After": str(interval)},
        json={"error": "waiting", "error_code": code, "interval": interval, "retryable": True, "retry_after": interval},
    )


def granted() -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "api_key": "ck_minted",
            "key_name": "CLI: box 2026-12-10",
            "user": {"id": "u_1", "email": "u@example.com"},
            "org": {"id": "o_acme", "name": "Acme", "slug": "acme"},
        },
    )


def refused(status: int, code: str) -> httpx.Response:
    return httpx.Response(
        status,
        json={
            "error": "no",
            "error_code": code,
            "remedy": {"steps": [{"kind": "command", "command": "cmpnd login"}]},
        },
    )


@pytest.fixture
def server(monkeypatch):
    srv = Server()
    real_new_client = _http.new_client
    monkeypatch.setattr(
        _http, "new_client", lambda **kwargs: real_new_client(transport=httpx.MockTransport(srv.handle), **kwargs)
    )
    return srv


class Clock:
    """A fake monotonic clock that advances by each sleep."""

    def __init__(self) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds

    def __call__(self) -> float:
        return self.now


def polls_without_sleeping(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make every login poll at once.

    poll_for_key took ``time.sleep`` as its default when it was defined, so
    patching ``time.sleep`` leaves the polls sleeping for real.
    """
    poll = login.poll_for_key
    monkeypatch.setattr(login, "poll_for_key", lambda *a, **kw: poll(*a, **{**kw, "sleep": lambda _s: None}))


def run(server: Server, clock: Clock | None = None, endpoints: Endpoints | None = None, **kwargs) -> login.SignedIn:
    clock = clock or Clock()
    out = io.StringIO()
    kwargs.setdefault("stdout", out)
    return login.run_device_sign_in(endpoints or Endpoints(ENDPOINT), sleep=clock.sleep, clock=clock, **kwargs)


class TestStart:
    def test_start_names_the_machine_and_sends_the_release_user_agent(self, server, config_dir):
        server.polls = [granted()]
        run(server)
        start = server.requests[0]
        assert str(start.url) == ENDPOINT + "/api/v1/auth/device-sign-ins"
        assert start.headers["User-Agent"] == user_agent.user_agent()
        assert "X-API-Key" not in start.headers
        assert server.bodies(login.START_PATH) == [{"hostname": mock.ANY}]

    def test_admin_and_org_ride_on_the_start(self, server, config_dir):
        server.polls = [granted()]
        run(server, admin=True, org="acme")
        assert server.bodies(login.START_PATH) == [{"hostname": mock.ANY, "scope_group": "admin", "org": "acme"}]

    def test_a_relative_link_is_completed_with_the_endpoint(self, server, config_dir):
        body = json.loads(server.start.content)
        body["verification_uri_complete"] = "/cli/auth?code=BCDF-GHJK"
        server.start = httpx.Response(201, json=body)
        server.polls = [granted()]
        out = io.StringIO()
        run(server, stdout=out)
        assert "Link: http://localhost:3000/cli/auth?code=BCDF-GHJK\n" in out.getvalue()

    def test_the_hosted_sign_in_runs_on_the_api_and_links_to_the_app(self, server, config_dir):
        body = json.loads(server.start.content)
        body["verification_uri_complete"] = "/cli/auth?code=BCDF-GHJK"
        server.start = httpx.Response(201, json=body)
        server.polls = [granted()]
        out = io.StringIO()
        clock = Clock()
        login.run_device_sign_in(
            Endpoints("https://platform.cmpnd.ai"),
            sleep=clock.sleep,
            clock=clock,
            stdout=out,
            environ={},
        )
        assert [str(r.url) for r in server.requests] == [
            "https://api.cmpnd.ai/api/v1/auth/device-sign-ins",
            "https://api.cmpnd.ai/api/v1/auth/cli/exchange",
        ]
        assert "Link: https://platform.cmpnd.ai/cli/auth?code=BCDF-GHJK\n" in out.getvalue()

    def test_a_self_hosted_sign_in_runs_on_the_api_the_platform_states(self, server, config_dir, monkeypatch):
        split = endpoints.Addresses(app=ENDPOINT, api="http://localhost:4000", ingest="http://localhost:5000")
        monkeypatch.setattr(endpoints, "_discover", lambda app, api_key: split)
        body = json.loads(server.start.content)
        body["verification_uri_complete"] = "/cli/auth?code=BCDF-GHJK"
        server.start = httpx.Response(201, json=body)
        server.polls = [granted()]
        out = io.StringIO()
        run(server, stdout=out)
        assert {r.url.host + ":" + str(r.url.port) for r in server.requests} == {"localhost:4000"}
        assert "Link: http://localhost:3000/cli/auth?code=BCDF-GHJK\n" in out.getvalue()

    def test_the_endpoint_flag_beats_cmpnd_endpoint(self, server, config_dir, monkeypatch):
        polls_without_sleeping(monkeypatch)
        monkeypatch.setenv("CMPND_ENDPOINT", "http://localhost:4000")
        server.polls = [granted()]
        login.handle_login(None, login_args(endpoint=ENDPOINT))
        assert {f"{r.url.host}:{r.url.port}" for r in server.requests} == {"localhost:3000"}
        assert credentials.load(ENDPOINT) == "ck_minted"

    def test_a_hosted_login_is_stored_under_the_platform_address(self, server, config_dir, monkeypatch):
        polls_without_sleeping(monkeypatch)
        server.polls = [granted()]
        login.handle_login(None, login_args(endpoint="https://platform.cmpnd.ai"))
        assert credentials.load("https://platform.cmpnd.ai") == "ck_minted"
        assert credentials.load("https://api.cmpnd.ai") is None

    def test_a_refused_start_names_its_code(self, server, config_dir):
        server.start = httpx.Response(
            429,
            headers={"Retry-After": "600"},
            json={"error": "too many", "error_code": "device_sign_ins_rate_limited", "retryable": True},
        )
        with pytest.raises(CliError, match="Could not start the sign-in: too many") as err:
            run(server)
        assert err.value.error_code == "device_sign_ins_rate_limited"


class TestPolling:
    def test_polls_every_interval_until_the_key_arrives(self, server, config_dir):
        server.polls = [pending(), pending(), granted()]
        clock = Clock()
        got = run(server, clock)
        assert got == login.SignedIn(
            api_key="ck_minted",
            key_name="CLI: box 2026-12-10",
            user_id="u_1",
            user_email="u@example.com",
            org_id="o_acme",
            org_name="Acme",
            org_slug="acme",
        )
        assert clock.sleeps == [5, 5, 5]
        assert server.bodies(login.EXCHANGE_PATH) == [{"device_code": "dev_secret"}] * 3

    def test_retry_after_raises_the_interval(self, server, config_dir):
        server.polls = [pending(interval=12), granted()]
        clock = Clock()
        run(server, clock)
        assert clock.sleeps == [5, 12]

    def test_slow_down_adds_five_seconds_at_least(self, server, config_dir):
        server.polls = [pending("slow_down", interval=5), pending("slow_down", interval=20), granted()]
        clock = Clock()
        run(server, clock)
        assert clock.sleeps == [5, 10, 20]

    def test_a_server_blip_or_lost_answer_polls_again(self, server, config_dir):
        server.polls = [
            httpx.Response(503, headers={"Retry-After": "7"}, json={"error": "busy", "retryable": True}),
            httpx.ConnectError("reset"),
            granted(),
        ]
        clock = Clock()
        run(server, clock)
        assert clock.sleeps == [5, 7, 7]

    @pytest.mark.parametrize(
        ("status", "code", "message"),
        [
            (403, "access_denied", "denied"),
            (410, "expired_token", "expired"),
            (404, "device_code_not_found", "no longer waiting"),
        ],
    )
    def test_a_final_refusal_ends_with_its_code_and_remedy(self, server, config_dir, status, code, message):
        server.polls = [pending(), refused(status, code)]
        with pytest.raises(CliError, match=message) as err:
            run(server)
        assert err.value.error_code == code
        assert err.value.remedy is not None and str(err.value.remedy.steps[0]) == "cmpnd login"

    def test_the_client_gives_up_at_the_expiry(self, server, config_dir):
        body = json.loads(server.start.content)
        body["expires_in"] = 12
        server.start = httpx.Response(201, json=body)
        server.polls = [pending(), pending(), pending()]
        with pytest.raises(CliError, match="expired") as err:
            run(server)
        assert err.value.error_code == "expired_token"
        assert len(server.bodies(login.EXCHANGE_PATH)) == 2

    def test_an_unknown_refusal_stops(self, server, config_dir):
        blank = {"error": "device_code is blank", "error_code": "device_code_missing"}
        server.polls = [httpx.Response(400, json=blank)]
        with pytest.raises(CliError, match="device_code is blank"):
            run(server)


class TestBrowser:
    def test_a_desktop_terminal_opens_the_link(self, server, config_dir):
        server.polls = [granted()]
        opened: list[str] = []
        tty = mock.create_autospec(io.StringIO, instance=True)
        tty.isatty.return_value = True
        run(server, stdout=tty, open_url=lambda u: opened.append(u) or True, environ={"DISPLAY": ":0"})
        assert opened == ["https://platform.example/cli/auth?code=BCDF-GHJK"]

    def test_no_browser_and_a_pipe_open_nothing(self, server, config_dir):
        opened: list[str] = []
        server.polls = [granted(), granted()]
        tty = mock.create_autospec(io.StringIO, instance=True)
        tty.isatty.return_value = True
        run(server, stdout=tty, no_browser=True, open_url=lambda u: opened.append(u) or True, environ={"DISPLAY": ":0"})
        run(server, stdout=io.StringIO(), open_url=lambda u: opened.append(u) or True, environ={"DISPLAY": ":0"})
        assert opened == []

    def test_a_headless_terminal_opens_nothing(self, server, config_dir, monkeypatch):
        monkeypatch.setattr(login.sys, "platform", "linux")
        server.polls = [granted()]
        opened: list[str] = []
        tty = mock.create_autospec(io.StringIO, instance=True)
        tty.isatty.return_value = True
        run(server, stdout=tty, open_url=lambda u: opened.append(u) or True, environ={})
        assert opened == []


def login_args(**kwargs) -> Namespace:
    defaults = {"endpoint": ENDPOINT, "with_token": False, "no_browser": False, "admin": False, "org": None}
    defaults["json"] = False
    return Namespace(**{**defaults, **kwargs})


class TestHandleDeviceLogin:
    @pytest.fixture(autouse=True)
    def no_sleep(self, monkeypatch):
        polls_without_sleeping(monkeypatch)

    def test_text_output_is_stable_lines_and_the_key_is_stored(self, server, config_dir, capsys):
        server.polls = [pending(), granted()]
        login.handle_login(None, login_args())
        out = capsys.readouterr().out.splitlines()
        assert out[0] == "Link: https://platform.example/cli/auth?code=BCDF-GHJK"
        assert out[1] == "Code: BCDF-GHJK"
        assert "Logged in as u@example.com @ Acme" in out
        assert credentials.load(ENDPOINT) == "ck_minted"
        assert credentials.active_org(ENDPOINT) == "o_acme"

    def test_an_admin_login_marks_the_stored_key(self, server, config_dir):
        # serve approves an --admin sign-in only for a platform admin, so the key
        # it mints carries the admin scopes; the mark records that fact.
        server.polls = [granted()]
        login.handle_login(None, login_args(admin=True))
        assert credentials.load(ENDPOINT) == "ck_minted"
        assert credentials.in_use_is_admin(ENDPOINT)

    def test_a_plain_login_stores_no_mark(self, server, config_dir):
        server.polls = [granted()]
        login.handle_login(None, login_args())
        assert not credentials.in_use_is_admin(ENDPOINT)

    def test_a_plain_login_after_an_admin_one_clears_the_mark(self, server, config_dir):
        server.polls = [granted(), granted()]
        login.handle_login(None, login_args(admin=True))
        login.handle_login(None, login_args())
        assert not credentials.in_use_is_admin(ENDPOINT)

    def test_json_prints_the_link_first_then_the_result(self, server, config_dir, capsys):
        server.polls = [pending(), granted()]
        login.handle_login(None, login_args(json=True))
        lines = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
        assert lines[0] == {
            "status": "pending",
            "verification_uri_complete": "https://platform.example/cli/auth?code=BCDF-GHJK",
            "user_code": "BCDF-GHJK",
            "expires_in": 600,
            "interval": 5,
        }
        assert lines[1]["status"] == "approved"
        assert lines[1]["org"] == {"id": "o_acme", "name": "Acme", "slug": "acme"}
        assert lines[1]["user"] == {"id": "u_1", "email": "u@example.com"}
        assert len(lines) == 2
        assert credentials.load(ENDPOINT) == "ck_minted"

    def test_json_denial_prints_its_code_and_remedy_and_stores_nothing(self, server, config_dir, capsys):
        server.polls = [refused(403, "access_denied")]
        with pytest.raises(CliError) as err:
            login.handle_login(None, login_args(json=True))
        lines = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
        assert lines[-1] == {
            "status": "failed",
            "error": str(err.value),
            "error_code": "access_denied",
            "remedy": {"steps": [{"kind": "command", "command": "cmpnd login"}]},
        }
        assert err.value._cmpnd_json_reported
        assert credentials.load(ENDPOINT) is None

    def test_json_reports_a_key_that_could_not_be_saved(self, server, config_dir, capsys, monkeypatch):
        server.polls = [granted()]

        def refuse(*_args, **_kwargs):
            raise PermissionError(13, "Permission denied")

        monkeypatch.setattr(credentials, "save", refuse)
        with pytest.raises(CliError, match="Could not save the API key") as err:
            login.handle_login(None, login_args(json=True))
        lines = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
        assert [line["status"] for line in lines] == ["pending", "failed"]
        assert lines[-1]["error_code"] == "credentials_not_saved"
        assert lines[-1]["error"] == str(err.value)
        assert err.value._cmpnd_json_reported

    def test_json_reports_a_platform_whose_addresses_cannot_be_learned(self, server, config_dir, capsys, monkeypatch):
        def unreachable(app, api_key):
            raise endpoints.PlatformAddressesUnavailable(f"could not ask the Cmpnd server at {app} for its addresses")

        monkeypatch.setattr(endpoints, "_discover", unreachable)
        with pytest.raises(CliError, match="Could not start the sign-in: could not ask") as err:
            login.handle_login(None, login_args(json=True))
        lines = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
        assert lines == [{"status": "failed", "error": str(err.value), "error_code": None}]
        assert err.value._cmpnd_json_reported
        assert server.requests == []

    def test_json_with_token_on_a_terminal_refuses_and_never_prompts(self, config_dir, capsys, monkeypatch):
        monkeypatch.setattr("sys.stdin.isatty", lambda: True)
        prompt = mock.create_autospec(login.getpass.getpass)
        monkeypatch.setattr(login.getpass, "getpass", prompt)
        with pytest.raises(CliError, match="never prompts") as err:
            login.handle_login(None, login_args(json=True, with_token=True))
        prompt.assert_not_called()
        assert json.loads(capsys.readouterr().out) == {
            "status": "failed",
            "error": str(err.value),
            "error_code": "api_key_not_piped",
        }
        assert credentials.load(ENDPOINT) is None

    def test_json_with_an_empty_piped_token_prints_the_failure(self, config_dir, capsys, monkeypatch):
        monkeypatch.setattr("sys.stdin.isatty", lambda: False)
        monkeypatch.setattr("sys.stdin.read", lambda: "\n")
        with pytest.raises(CliError, match="No API key") as err:
            login.handle_login(None, login_args(json=True, with_token=True))
        assert json.loads(capsys.readouterr().out) == {
            "status": "failed",
            "error": "No API key provided.",
            "error_code": "api_key_missing",
        }
        assert err.value._cmpnd_json_reported

    def test_json_with_a_piped_token_prints_one_result(self, config_dir, capsys, monkeypatch):
        monkeypatch.setattr("sys.stdin.isatty", lambda: False)
        monkeypatch.setattr("sys.stdin.read", lambda: "cmpnd_pasted_key\n")
        client = mock.create_autospec(login.api_client.ApiClient, instance=True)
        client.get.return_value = {
            "user": {"id": "u_1", "email": "u@example.com"},
            "organization": {"id": "o_acme", "name": "Acme", "slug": "acme"},
        }
        with mock.patch.object(login.api_client, "ApiClient", autospec=True, return_value=client):
            login.handle_login(None, login_args(json=True, with_token=True))
        out = json.loads(capsys.readouterr().out)
        assert out["status"] == "approved"
        assert out["org"] == {"id": "o_acme", "name": "Acme", "slug": "acme"}
        assert credentials.load(ENDPOINT) == "cmpnd_pasted_key"

    def test_a_denial_exits_non_zero_through_main(self, server, config_dir, capsys, monkeypatch):
        from cmpnd import cli

        server.polls = [refused(403, "access_denied")]
        monkeypatch.setattr(sys, "argv", ["cmpnd", "--endpoint", ENDPOINT, "login", "--no-skill"])
        with pytest.raises(SystemExit) as exit_:
            cli.main()
        assert exit_.value.code == 1
        err = capsys.readouterr().err
        assert "denied" in err and "cmpnd login" in err

    def test_admin_with_token_is_refused(self, config_dir):
        with pytest.raises(CliError, match="--admin applies to signing in"):
            login.handle_login(None, login_args(with_token=True, admin=True))

    def test_parser_accepts_the_flags(self):
        parser = argparse.ArgumentParser()
        login.register(parser.add_subparsers())
        args = parser.parse_args(["login", "--admin", "--org", "acme", "--json", "--no-browser"])
        assert (args.admin, args.org, args.json, args.no_browser) == (True, "acme", True, True)


class TestHandleLogin:
    def test_with_token_stores_after_verify(self, config_dir, monkeypatch, capsys):
        monkeypatch.setattr("sys.stdin.isatty", lambda: False)
        monkeypatch.setattr("sys.stdin.read", lambda: "cmpnd_pasted_key\n")

        fake_client = mock.create_autospec(login.api_client.ApiClient, instance=True)
        fake_client.get.return_value = {
            "user": {"email": "u@example.com"},
            "organization": {"name": "Acme"},
        }
        with mock.patch.object(login.api_client, "ApiClient", autospec=True, return_value=fake_client):
            login.handle_login(
                None,
                Namespace(endpoint="http://localhost:3000", with_token=True, no_browser=False),
            )

        fake_client.get.assert_called_once_with("/api/v1/auth/me")
        assert credentials.load("http://localhost:3000") == "cmpnd_pasted_key"
        out = capsys.readouterr().out
        assert "u@example.com" in out
        assert "Acme" in out

    def test_a_pasted_key_clears_the_admin_mark(self, config_dir, monkeypatch):
        # A pasted key keeps the scopes it was created with, which the CLI does not
        # know, so it stores no mark even over an org whose key had one.
        credentials.save(ENDPOINT, "ck_admin", org_id="o_acme", admin=True)
        monkeypatch.setattr("sys.stdin.isatty", lambda: False)
        monkeypatch.setattr("sys.stdin.read", lambda: "cmpnd_pasted_key\n")
        fake_client = mock.create_autospec(login.api_client.ApiClient, instance=True)
        fake_client.get.return_value = {
            "user": {"email": "u@example.com"},
            "organization": {"id": "o_acme", "name": "Acme", "slug": "acme"},
        }
        with mock.patch.object(login.api_client, "ApiClient", autospec=True, return_value=fake_client):
            login.handle_login(None, Namespace(endpoint=ENDPOINT, with_token=True, no_browser=False))
        assert credentials.load(ENDPOINT) == "cmpnd_pasted_key"
        assert not credentials.in_use_is_admin(ENDPOINT)

    def test_second_org_login_keeps_both_keys(self, config_dir, monkeypatch):
        # Keys are bound to one org at mint, so logging in for a second org
        # stores a second key beside the first instead of overwriting it.
        monkeypatch.setattr("sys.stdin.isatty", lambda: False)
        ep = "http://localhost:3000"
        for key, org_id, slug in (("cmpnd_own", "o_own", "own"), ("cmpnd_acme", "o_acme", "acme")):
            monkeypatch.setattr("sys.stdin.read", lambda key=key: key + "\n")
            fake_client = mock.create_autospec(login.api_client.ApiClient, instance=True)
            fake_client.get.return_value = {
                "user": {"email": "u@example.com"},
                "organization": {"id": org_id, "name": slug.title(), "slug": slug},
            }
            with mock.patch.object(login.api_client, "ApiClient", autospec=True, return_value=fake_client):
                login.handle_login(None, Namespace(endpoint=ep, with_token=True, no_browser=False))

        assert {k.org_id: k.api_key for k in credentials.stored_keys(ep)} == {
            "o_own": "cmpnd_own",
            "o_acme": "cmpnd_acme",
        }
        assert credentials.active_org(ep) == "o_acme"
        assert credentials.load(ep) == "cmpnd_acme"

    def test_key_for_another_org_than_requested_is_not_stored(self, config_dir, monkeypatch):
        monkeypatch.setattr("sys.stdin.isatty", lambda: False)
        monkeypatch.setattr("sys.stdin.read", lambda: "cmpnd_own\n")
        fake_client = mock.create_autospec(login.api_client.ApiClient, instance=True)
        fake_client.get.return_value = {"organization": {"id": "o_own", "name": "Own", "slug": "own"}}
        with mock.patch.object(login.api_client, "ApiClient", autospec=True, return_value=fake_client):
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

        fake_client = mock.create_autospec(login.api_client.ApiClient, instance=True)
        fake_client.get.side_effect = CliError("Invalid API key")
        with mock.patch.object(login.api_client, "ApiClient", autospec=True, return_value=fake_client):
            with pytest.raises(CliError, match="Invalid API key"):
                login.handle_login(
                    None,
                    Namespace(endpoint="http://localhost:3000", with_token=True, no_browser=False),
                )
        assert credentials.load("http://localhost:3000") is None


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

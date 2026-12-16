"""The platform's three addresses, how the SDK finds them, and the address each route goes to.

A server that runs ingest apart from the API answers each route on its own
address only, so the SDK's list of ingest routes must name what the server's
ingest role serves. The server pins that list in its route goldens, and the
tests at the end read them from the repository.
"""

from __future__ import annotations

import json
import os
import pathlib
import threading
import time

import httpx
import pytest

from cmpnd_ingest import endpoints
from cmpnd_ingest.endpoints import (
    ADDRESSES_PATH,
    HOSTED,
    HOSTED_API,
    HOSTED_APP,
    HOSTED_INGEST,
    INGEST_ROUTES,
    Addresses,
    Endpoints,
    PlatformAddressesRefused,
    PlatformAddressesUnavailable,
    is_ingest_route,
)

_SERVE_TESTDATA = pathlib.Path(__file__).resolve().parents[2] / "serve" / "cmd" / "cmpnd-serve" / "testdata"

_SELF_HOSTED = "https://cmpnd.example.test"
_SPLIT = Addresses(app=_SELF_HOSTED, api="https://api.example.test", ingest="https://ingest.example.test")


class Platform:
    """A server that answers the addresses route, over a real httpx client on a MockTransport."""

    def __init__(self, answer: httpx.Response | None = None) -> None:
        self.asked: list[httpx.Request] = []
        self.answer = answer or httpx.Response(
            200, json={"app": _SPLIT.app, "api": _SPLIT.api + "/", "ingest": _SPLIT.ingest}
        )

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.asked.append(request)
        return self.answer


@pytest.fixture
def platform(platform_discovery: None, monkeypatch: pytest.MonkeyPatch) -> Platform:
    served = Platform()
    monkeypatch.setattr(endpoints, "_new_client", lambda: httpx.Client(transport=httpx.MockTransport(served.handle)))
    return served


class TestTheHostedPlatform:
    _MOVED = Addresses(app=HOSTED_APP, api="https://api-eu.cmpnd.test", ingest="https://ingest-eu.cmpnd.test")

    @pytest.mark.parametrize("platform_address", [HOSTED_APP, HOSTED_APP + "/"])
    def test_the_built_in_answer_serves_until_the_platform_answers(self, platform_address: str) -> None:
        # The suite's own lookup refreshes nothing, so the built-in answer stays.
        assert Endpoints(platform_address, "ck_a").addresses() == HOSTED
        assert (
            (HOSTED.api, HOSTED.ingest)
            == (HOSTED_API, HOSTED_INGEST)
            == (
                "https://api.cmpnd.ai",
                "https://ingest.cmpnd.ai",
            )
        )

    def test_it_asks_in_the_background_and_switches_to_the_answer(self, platform: Platform) -> None:
        platform.answer = _answer(self._MOVED)
        hosted = Endpoints(HOSTED_APP, "ck_a")
        # The first answer is the built-in one; the platform is asked behind it.
        assert hosted.addresses() == HOSTED
        assert [str(r.url) for r in platform.asked] == [HOSTED_APP + ADDRESSES_PATH]
        assert platform.asked[0].headers["X-API-Key"] == "ck_a"
        assert hosted.addresses() == self._MOVED

    def test_an_unreachable_platform_goes_back_to_the_built_in_answer(
        self, platform: Platform, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        platform.answer = _answer(self._MOVED)
        hosted = Endpoints(HOSTED_APP, "ck_a")
        hosted.addresses()
        assert hosted.addresses() == self._MOVED
        _refuse_connections(monkeypatch)
        assert hosted.rediscover("POST", "/api/v1/traces/batch", self._MOVED.ingest) == HOSTED
        assert hosted.addresses() == HOSTED


def _answer(addresses: Addresses) -> httpx.Response:
    return httpx.Response(200, json={"app": addresses.app, "api": addresses.api, "ingest": addresses.ingest})


def _background_lookups_that_finish_at_once():
    """The SDK's own background lookup, its thread joined before it returns."""
    from tests.conftest import REAL_REFRESH_LATER

    def refresh_later(app: str, api_key: str | None) -> None:
        before = set(threading.enumerate())
        REAL_REFRESH_LATER(app, api_key)
        for thread in set(threading.enumerate()) - before:
            thread.join(5)

    return refresh_later


def _refuse_connections(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    monkeypatch.setattr(endpoints, "_new_client", lambda: httpx.Client(transport=httpx.MockTransport(refuse)))


class TestDiscovery:
    def test_another_platform_states_its_addresses_once(self, platform: Platform) -> None:
        assert Endpoints(_SELF_HOSTED + "/").addresses() == _SPLIT
        assert Endpoints(_SELF_HOSTED).addresses() == _SPLIT
        assert [str(r.url) for r in platform.asked] == [_SELF_HOSTED + ADDRESSES_PATH]
        assert platform.asked[0].method == "GET"
        assert "X-API-Key" not in platform.asked[0].headers

    def test_a_key_asks_for_its_own_answer_and_never_reaches_the_file(
        self, platform: Platform, tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("CMPND_CONFIG_DIR", str(tmp_path))
        other = Addresses(app=_SELF_HOSTED, api="https://api-b.example.test", ingest="https://ingest-b.example.test")

        def by_key(request: httpx.Request) -> httpx.Response:
            platform.asked.append(request)
            return _answer(other if request.headers.get("X-API-Key") == "ck_secret_b" else _SPLIT)

        monkeypatch.setattr(endpoints, "_new_client", lambda: httpx.Client(transport=httpx.MockTransport(by_key)))
        assert Endpoints(_SELF_HOSTED, "ck_secret_a").addresses() == _SPLIT
        assert Endpoints(_SELF_HOSTED, "ck_secret_b").addresses() == other
        assert Endpoints(_SELF_HOSTED, "ck_secret_a").addresses() == _SPLIT
        assert [r.headers["X-API-Key"] for r in platform.asked] == ["ck_secret_a", "ck_secret_b"]
        text = (tmp_path / "platform-addresses.json").read_text()
        assert "ck_secret" not in text
        assert set(json.loads(text)[_SELF_HOSTED]) == {
            endpoints.fingerprint("ck_secret_a"),
            endpoints.fingerprint("ck_secret_b"),
        }

    def test_an_hour_old_answer_serves_while_the_platform_is_asked_again(
        self, platform: Platform, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        handle = Endpoints(_SELF_HOSTED, "ck_a")
        assert handle.addresses() == _SPLIT
        moved = Addresses(app=_SELF_HOSTED, api="https://api2.example.test", ingest="https://ingest2.example.test")
        platform.answer = _answer(moved)
        assert handle.addresses() == _SPLIT  # fresh: nothing asked
        assert len(platform.asked) == 1
        later = endpoints.time.time() + endpoints.REFRESH_AFTER_SECONDS + 1
        monkeypatch.setattr(endpoints.time, "time", lambda: later)
        assert handle.addresses() == _SPLIT  # stale: served, and asked again behind it
        assert len(platform.asked) == 2
        assert handle.addresses() == moved

    def test_a_refused_key_is_an_auth_error(self, platform: Platform) -> None:
        platform.answer = httpx.Response(401, json={"error": "invalid api key"})
        with pytest.raises(PlatformAddressesRefused, match="refused the API key"):
            Endpoints(_SELF_HOSTED, "ck_bad").addresses()

    def test_building_the_value_asks_nothing(self, platform: Platform) -> None:
        Endpoints(_SELF_HOSTED)
        assert platform.asked == []

    def test_the_answer_is_kept_beside_the_saved_logins(
        self, platform: Platform, tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("CMPND_CONFIG_DIR", str(tmp_path))
        Endpoints(_SELF_HOSTED).addresses()
        kept = json.loads((tmp_path / "platform-addresses.json").read_text())
        (answer,) = kept[_SELF_HOSTED].values()
        assert list(kept[_SELF_HOSTED]) == [endpoints.fingerprint(None)]
        assert {k: answer[k] for k in ("app", "api", "ingest")} == {
            "app": _SPLIT.app,
            "api": _SPLIT.api,
            "ingest": _SPLIT.ingest,
        }
        assert (tmp_path / "platform-addresses.json").stat().st_mode & 0o777 == 0o600

        # Another process finds it on disk and asks nothing.
        monkeypatch.setattr(endpoints, "_known", {})
        platform.asked.clear()
        assert Endpoints(_SELF_HOSTED).addresses() == _SPLIT
        assert platform.asked == []

    def test_a_server_older_than_the_route_serves_every_role_on_its_address(
        self, platform: Platform, monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path
    ) -> None:
        """A server that predates the route has no setting to split its hosts, so its one address is the answer."""
        monkeypatch.setenv("CMPND_CONFIG_DIR", str(tmp_path))
        platform.answer = httpx.Response(404, text="404 page not found\n")
        one = Addresses(app=_SELF_HOSTED, api=_SELF_HOSTED, ingest=_SELF_HOSTED)
        assert Endpoints(_SELF_HOSTED, "ck_a").addresses() == one
        assert [str(r.url) for r in platform.asked] == [_SELF_HOSTED + ADDRESSES_PATH]

        # Kept like any answer, in this process and on disk.
        assert Endpoints(_SELF_HOSTED, "ck_a").addresses() == one
        monkeypatch.setattr(endpoints, "_known", {})
        assert Endpoints(_SELF_HOSTED, "ck_a").addresses() == one
        assert len(platform.asked) == 1

    def test_an_upgraded_server_is_picked_up_at_the_next_refresh(
        self, platform: Platform, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        platform.answer = httpx.Response(404, text="404 page not found\n")
        handle = Endpoints(_SELF_HOSTED, "ck_a")
        assert handle.addresses().ingest == _SELF_HOSTED
        platform.answer = _answer(_SPLIT)
        later = endpoints.time.time() + endpoints.REFRESH_AFTER_SECONDS + 1
        monkeypatch.setattr(endpoints.time, "time", lambda: later)
        assert handle.addresses().ingest == _SELF_HOSTED  # stale: served, and asked again behind it
        assert handle.addresses() == _SPLIT

    @pytest.mark.parametrize("status", [500, 502, 503])
    def test_a_server_error_is_not_an_answer(self, platform: Platform, status: int) -> None:
        platform.answer = httpx.Response(status, json={"error": "down"})
        with pytest.raises(PlatformAddressesUnavailable, match=f"HTTP {status}"):
            Endpoints(_SELF_HOSTED).addresses()

    def test_a_server_that_does_not_answer_is_reported(self, platform: Platform, monkeypatch) -> None:
        _refuse_connections(monkeypatch)
        with pytest.raises(PlatformAddressesUnavailable, match=rf"{_SELF_HOSTED}.*CMPND_ENDPOINT") as caught:
            Endpoints(_SELF_HOSTED).addresses()
        assert "CMPND_ENDPOINT" in str(caught.value)

    @pytest.mark.parametrize("body", [{"app": _SELF_HOSTED}, {"app": "x", "api": "y", "ingest": "z"}, ["no"]])
    def test_an_answer_without_three_origins_is_refused(self, platform: Platform, body: object) -> None:
        platform.answer = httpx.Response(200, json=body)
        with pytest.raises(PlatformAddressesUnavailable, match="no app, api and ingest origins"):
            Endpoints(_SELF_HOSTED).addresses()

    def test_rediscovery_returns_moved_addresses_only(self, platform: Platform) -> None:
        handle = Endpoints(_SELF_HOSTED)
        handle.addresses()
        assert handle.rediscover("POST", "/api/v1/traces/batch", _SPLIT.ingest) is None
        assert handle.rediscover("GET", "/api/v1/traces/t1", _SPLIT.api + "/") is None
        moved = Addresses(app=_SELF_HOSTED, api="https://api2.example.test", ingest="https://ingest2.example.test")
        platform.answer = _answer(moved)
        assert handle.rediscover("POST", "/api/v1/traces/batch", _SPLIT.ingest) == moved
        assert handle.addresses() == moved

    def test_rediscovery_moves_a_request_that_failed_after_another_learned_the_address(
        self, platform: Platform
    ) -> None:
        """A batch sent to the old address fails after a refresh already kept the new one: it still moves."""
        handle = Endpoints(_SELF_HOSTED)
        handle.addresses()
        moved = Addresses(app=_SELF_HOSTED, api="https://api2.example.test", ingest="https://ingest2.example.test")
        platform.answer = _answer(moved)
        assert handle.refresh() == moved  # another thread's refresh, while the batch was on the wire
        assert handle.rediscover("POST", "/api/v1/traces/batch", _SPLIT.ingest) == moved

    def test_rediscovery_falls_back_to_the_kept_answer_when_the_platform_cannot_be_asked(
        self, platform: Platform, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        handle = Endpoints(_SELF_HOSTED)
        moved = Addresses(app=_SELF_HOSTED, api="https://api2.example.test", ingest="https://ingest2.example.test")
        platform.answer = _answer(moved)
        handle.addresses()
        _refuse_connections(monkeypatch)
        assert handle.rediscover("POST", "/api/v1/traces/batch", _SPLIT.ingest) == moved
        assert handle.rediscover("POST", "/api/v1/traces/batch", moved.ingest) is None

    def test_a_failed_background_lookup_waits_before_the_next(
        self, platform: Platform, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        handle = Endpoints(_SELF_HOSTED, "ck_a")
        assert handle.addresses() == _SPLIT
        platform.answer = httpx.Response(503, json={"error": "down"})
        now = [endpoints.time.time() + endpoints.REFRESH_AFTER_SECONDS + 1]
        clock = [1000.0]
        monkeypatch.setattr(endpoints.time, "time", lambda: now[0])
        monkeypatch.setattr(endpoints.time, "monotonic", lambda: clock[0])
        monkeypatch.setattr(endpoints, "_refresh_later", _background_lookups_that_finish_at_once())
        assert handle.addresses() == _SPLIT  # stale: served, asked, and the lookup failed
        assert len(platform.asked) == 2
        assert handle.addresses() == _SPLIT
        assert len(platform.asked) == 2  # within the wait: not asked again
        clock[0] += endpoints.RETRY_AFTER_FAILURE_SECONDS + 1
        platform.answer = _answer(_SPLIT)
        assert handle.addresses() == _SPLIT
        assert len(platform.asked) == 3

    def test_a_hosted_kernel_never_asks(self, platform: Platform, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("CMPND_SANDBOX", "1")
        with pytest.raises(PlatformAddressesUnavailable, match="hosted kernel"):
            Endpoints("worker-kernel").addresses()
        assert platform.asked == []


def test_a_missing_route_is_a_404_that_says_so() -> None:
    # A load balancer's 404 for a hostname it routes nowhere.
    assert endpoints.answers_a_missing_route(httpx.Response(404, text="404 page not found\n"))
    assert endpoints.answers_a_missing_route(httpx.Response(404))
    # Serve's 404 for a path no route serves (apierr.RouteNotFound).
    assert endpoints.answers_a_missing_route(
        httpx.Response(
            404,
            json={
                "error": "Cmpnd has no route at this path. If the route is new, upgrade the server.",
                "error_code": "route_not_found",
            },
        )
    )
    # A missing record on a route the address serves.
    assert not endpoints.answers_a_missing_route(
        httpx.Response(404, json={"error": "deployment not found", "error_code": "deployment_not_found"})
    )
    assert not endpoints.answers_a_missing_route(httpx.Response(404, json={"error": "deployment not found"}))
    assert not endpoints.answers_a_missing_route(httpx.Response(200))


class TestTheCallersAddressWins:
    def test_an_endpoint_argument_beats_cmpnd_endpoint(self, monkeypatch: pytest.MonkeyPatch) -> None:
        import argparse

        import cmpnd
        from cmpnd import _account
        from cmpnd.cli import api_client

        monkeypatch.setenv("CMPND_ENDPOINT", "http://env.test")
        assert _account.endpoints("http://passed.test") == Endpoints("http://passed.test")
        assert _account.endpoints(None) == Endpoints("http://env.test")
        with cmpnd.Client(api_key="ck_test", endpoint="http://passed.test/") as passed:
            assert passed._config.endpoints == Endpoints("http://passed.test")
        with cmpnd.Client(api_key="ck_test") as from_env:
            assert from_env._config.endpoints == Endpoints("http://env.test")
        assert api_client.resolve_endpoints(argparse.Namespace(endpoint="http://passed.test")).app == (
            "http://passed.test"
        )
        assert api_client.resolve_endpoints(argparse.Namespace(endpoint=None)).app == "http://env.test"


class TestRouting:
    _SPLIT = Addresses(app="https://app.test", api="https://api.test", ingest="https://ingest.test")

    @pytest.mark.parametrize(
        ("method", "path", "base"),
        [
            ("POST", "/api/v1/traces/batch", "https://ingest.test"),
            ("PUT", "/api/v1/programs/by-name/my%20program", "https://ingest.test"),
            ("PATCH", "/api/v1/traces/0190-ab/labels", "https://ingest.test"),
            ("patch", "/api/v1/traces/0190-ab/labels?x=1", "https://ingest.test"),
            ("GET", "/api/v1/programs/by-name/my-program", "https://api.test"),
            ("GET", "/api/v1/traces/0190-ab", "https://api.test"),
            ("GET", "/api/v1/datasets/check/abc123", "https://api.test"),
            ("POST", "/api/v1/traces/search", "https://api.test"),
            ("PUT", "/api/v1/optimizations/op_1/bundle", "https://api.test"),
            ("POST", "/api/v1/auth/cli/exchange", "https://api.test"),
        ],
    )
    def test_each_route_goes_to_the_address_that_answers_it(self, method: str, path: str, base: str) -> None:
        assert self._SPLIT.base_for(method, path) == base
        assert self._SPLIT.url(method, path) == base + path

    def test_a_segment_placeholder_matches_one_segment_only(self) -> None:
        assert not is_ingest_route("PUT", "/api/v1/programs/by-name/a/b")
        assert not is_ingest_route("POST", "/api/v1/traces/t1/spans/extra")


def _golden(name: str) -> list[str]:
    path = _SERVE_TESTDATA / name
    if not path.is_file():
        pytest.fail(f"{path} is missing: these tests read serve's route goldens from the repository checkout")
    return [line.strip() for line in path.read_text().splitlines() if line.strip()]


def _sample(pattern: str) -> str:
    """A concrete path for a mux pattern: each ``{name}`` becomes a value."""
    return "/".join("x1" if s.startswith("{") and s.endswith("}") else s for s in pattern.split("/"))


def test_the_ingest_routes_are_the_ones_the_server_ingest_role_answers() -> None:
    assert sorted(INGEST_ROUTES) == sorted(_golden("ingest_role_routes.txt"))


def test_every_other_server_route_goes_to_the_api() -> None:
    ingest = set(_golden("ingest_role_routes.txt"))
    misrouted = []
    for line in _golden("route_table.txt"):
        listener, _, route = line.partition(" ")
        method, _, pattern = route.partition(" ")
        if listener == "usage" or not pattern or "{$}" in pattern:
            continue  # the private usage listener, method-less prefixes, and the root page
        expected = route in ingest
        if is_ingest_route(method, _sample(pattern)) != expected:
            misrouted.append(f"{route} -> {'ingest' if not expected else 'api'}")
    assert misrouted == []


def test_a_forked_child_asks_although_its_parent_was_asking(monkeypatch):
    """A child inherits the parent's in-flight set but not its threads, so it starts its own lookup."""
    from tests.conftest import REAL_REFRESH_LATER

    asked = threading.Event()

    def discover(app, api_key):
        asked.set()
        return endpoints.Addresses(app=app, api=app, ingest=app)

    monkeypatch.setattr(endpoints, "_discover", discover)
    monkeypatch.setattr(endpoints, "_refresh_later", REAL_REFRESH_LATER)
    entry = ("http://cmpnd.test", endpoints.fingerprint("k"))
    endpoints._asking.add(entry)  # the parent's lookup, whose thread the child lacks
    monkeypatch.setattr(endpoints, "_asking_pid", os.getpid() + 1)
    endpoints._refresh_later("http://cmpnd.test", "k")
    assert asked.wait(5)
    deadline = time.monotonic() + 5
    while entry in endpoints._asking and time.monotonic() < deadline:
        time.sleep(0.01)
    assert entry not in endpoints._asking
    assert Endpoints("http://cmpnd.test", "k").kept() is not None


def test_one_process_asks_once_at_a_time(monkeypatch):
    from tests.conftest import REAL_REFRESH_LATER

    started: list[str] = []
    monkeypatch.setattr(endpoints, "_discover", lambda app, api_key: started.append(app))
    monkeypatch.setattr(endpoints, "_refresh_later", REAL_REFRESH_LATER)
    entry = ("http://cmpnd.test", endpoints.fingerprint("k"))
    endpoints._asking.add(entry)
    monkeypatch.setattr(endpoints, "_asking_pid", os.getpid())
    endpoints._refresh_later("http://cmpnd.test", "k")
    time.sleep(0.1)
    assert started == []
    assert entry in endpoints._asking

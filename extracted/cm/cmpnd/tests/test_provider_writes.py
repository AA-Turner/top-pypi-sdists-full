"""``cmpnd.Client``'s provider writes: add, rotate, set and clear the default, and remove.

They mirror `cmpnd providers` and call the same routes. A loopback server answers
``/api/v1/org/credentials`` as serve does, records each request, and refuses writes
with a 403 when asked to, as serve refuses a caller who is not an owner. So each test
reads the request ``httpx`` put on the wire.

The key is a Python argument. These tests hold that it reaches the request body and
nothing else: not a return value, not a ``repr``, not an error.
"""

from __future__ import annotations

import collections.abc
import contextlib
import dataclasses
import http.server
import json
import threading
import typing

import pytest

import cmpnd
from cmpnd import configuration

KEY = "test-provider-key"


def _listing() -> dict[str, typing.Any]:
    return {
        "credentials": [
            {
                "name": "luna-exec",
                "kind": "lm",
                "target": "luna-exec",
                "protocols": ["chat_completions", "system_one"],
                "protocols_source": "stated",
                "api_base": "https://gw.lunaroute.com/v1",
                "created_at": "2026-10-24T09:00:00Z",
            },
            {
                "name": "openai",
                "kind": "lm",
                "target": "openai",
                "protocols": ["chat_completions"],
                "protocols_source": "derived",
                "api_base": "https://api.openai.com/v1",
                "created_at": "2026-10-20T09:00:00Z",
            },
        ],
        "default": "luna-exec",
    }


@dataclasses.dataclass
class Platform:
    endpoint: str = ""
    refuse_writes: bool = False
    listing: dict[str, typing.Any] = dataclasses.field(default_factory=_listing)
    requests: list[tuple[str, str, typing.Any]] = dataclasses.field(default_factory=list)
    hide_first_listing: bool = False


@contextlib.contextmanager
def platform(refuse_writes: bool = False) -> collections.abc.Generator[Platform]:
    """Serve the credentials routes on a free loopback port for the length of the block."""
    served = Platform(refuse_writes=refuse_writes)

    class Handler(http.server.BaseHTTPRequestHandler):
        def _answer(self, status: int, payload: typing.Any) -> None:
            data = json.dumps(payload).encode() if payload is not None else b""
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _body(self) -> typing.Any:
            length = int(self.headers.get("Content-Length") or 0)
            return json.loads(self.rfile.read(length)) if length else None

        def _write(self, method: str) -> None:
            body = self._body()
            served.requests.append((method, self.path, body))
            if served.refuse_writes:
                self._answer(403, {"error": "only an organization owner may change its credentials"})
                return
            if (
                method == "DELETE"
                and self.path == "/api/v1/org/credentials"
                and not any(c["name"] == body["name"] for c in served.listing["credentials"])
            ):
                self._answer(404, {"error": "no provider named " + body["name"] + " exists"})
                return
            if method == "POST":
                name = body["name"]
                if body.get("create_only") and any(c["name"] == name for c in served.listing["credentials"]):
                    self._answer(400, {"error": "provider already exists; use force=True"})
                    return
                # As serve does, a seal with no address and no preset keeps the held
                # provider's address, and a seal with no protocols keeps its protocols.
                held = next((c for c in served.listing["credentials"] if c["name"] == name), None)
                rotation = held is not None and not body.get("api_base") and not body.get("preset")
                api_base = held["api_base"] if rotation else body.get("api_base") or "https://api.openai.com/v1"
                if body.get("protocols"):
                    protocols, source = body["protocols"], "stated"
                elif held is not None:
                    protocols, source = held["protocols"], held["protocols_source"]
                else:
                    protocols, source = ["chat_completions"], "derived"
                rows = [c for c in served.listing["credentials"] if c["name"] != name]
                rows.append(
                    {
                        "name": name,
                        "kind": "lm",
                        "target": name,
                        "protocols": protocols,
                        "protocols_source": source,
                        "api_base": api_base,
                        "created_at": "2026-11-12T09:00:00Z",
                    }
                )
                served.listing["credentials"] = rows
                self._answer(201, {"name": name, "target": name, "api_base": api_base})
                return
            self._answer(200, {"ok": True})

        def do_GET(self) -> None:
            served.requests.append(("GET", self.path, None))
            if served.hide_first_listing:
                served.hide_first_listing = False
                self._answer(200, {"credentials": []})
                return
            self._answer(200, served.listing)

        def do_POST(self) -> None:
            self._write("POST")

        def do_PUT(self) -> None:
            self._write("PUT")

        def do_DELETE(self) -> None:
            self._write("DELETE")

        def log_message(self, format: str, *args: typing.Any) -> None:
            return

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    served.endpoint = f"http://127.0.0.1:{server.server_address[1]}"
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield served
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


@pytest.fixture(autouse=True)
def _isolated(monkeypatch):
    monkeypatch.delenv("CMPND_API_KEY", raising=False)
    monkeypatch.delenv("CMPND_ENDPOINT", raising=False)
    monkeypatch.delenv("CMPND_SANDBOX", raising=False)
    saved = configuration.get_config()
    configuration._config = None
    try:
        yield
    finally:
        configuration._config = saved


def _client(served: Platform) -> cmpnd.Client:
    return cmpnd.Client(api_key="ct_owner", endpoint=served.endpoint)


def _writes(served: Platform) -> list[tuple[str, str, typing.Any]]:
    return [r for r in served.requests if r[0] != "GET"]


class TestAddProvider:
    def test_an_existing_name_needs_force_without_writing_a_key(self):
        with platform() as served:
            with pytest.raises(ValueError, match="force=True"):
                _client(served).add_provider("openai", api_key=KEY)
            assert _writes(served) == []

    def test_force_replaces_the_named_provider(self):
        with platform() as served:
            added = _client(served).add_provider("openai", type="groq", api_key=KEY, force=True)
            assert added.name == "openai"
            assert _writes(served)[0][2]["preset"] == "groq"
            assert "create_only" not in _writes(served)[0][2]

    def test_a_stale_listing_cannot_authorize_replacement(self):
        from cmpnd._http import ApiError

        with platform() as served:
            held = list(served.listing["credentials"])
            served.hide_first_listing = True
            with pytest.raises(ApiError, match="400.*already exists"):
                _client(served).add_provider("openai", api_key=KEY)
            assert _writes(served)[0][2]["create_only"] is True
            assert served.listing["credentials"] == held

    def test_a_provider_named_for_its_type_needs_only_the_key(self):
        with platform() as served:
            served.listing["credentials"] = []
            added = _client(served).add_provider("openai", api_key=KEY)
        assert _writes(served) == [
            (
                "POST",
                "/api/v1/org/credentials",
                {"name": "openai", "preset": "openai", "api_key": KEY, "create_only": True},
            )
        ]
        assert isinstance(added, cmpnd.Provider)
        assert added.name == "openai"
        assert added.api_base == "https://api.openai.com/v1"

    def test_openai_compatible_sends_its_base_url_and_the_openai_list_and_no_preset(self):
        url = "https://inference.example.com/v1"
        with platform() as served:
            added = _client(served).add_provider("my-vllm", type="openai-compatible", api_key=KEY, base_url=url)
        assert _writes(served)[0][2] == {
            "name": "my-vllm",
            "api_base": url,
            "model_list_protocol": "openai",
            "api_key": KEY,
            "create_only": True,
        }
        assert added.api_base == url

    def test_bedrock_builds_its_base_url_from_the_region(self):
        with platform() as served:
            _client(served).add_provider("bedrock-east", type="bedrock", api_key=KEY, region="us-east-1")
        assert _writes(served)[0][2] == {
            "name": "bedrock-east",
            "preset": "bedrock",
            "create_only": True,
            "api_base": "https://bedrock-runtime.us-east-1.amazonaws.com",
            "api_key": KEY,
        }

    def test_a_missing_field_is_refused_in_the_clients_spelling_before_any_request(self):
        with platform() as served:
            with pytest.raises(ValueError) as excinfo:
                _client(served).add_provider("bedrock", api_key=KEY)
        assert "region=" in str(excinfo.value)
        assert KEY not in str(excinfo.value)
        assert served.requests == []

    def test_a_name_that_is_no_type_asks_for_one(self):
        with platform() as served:
            with pytest.raises(ValueError) as excinfo:
                _client(served).add_provider("my-endpoint", api_key=KEY)
        assert "type=" in str(excinfo.value)
        assert served.requests == []

    @pytest.mark.parametrize("bad", ["", "   ", None, 42])
    def test_a_key_that_is_not_a_string_is_refused_without_showing_it(self, bad):
        with platform() as served:
            with pytest.raises(TypeError) as excinfo:
                _client(served).add_provider("openai", api_key=bad)
        assert "api_key=" in str(excinfo.value)
        assert "42" not in str(excinfo.value)
        assert served.requests == []

    def test_the_key_appears_in_no_return_value_or_repr(self):
        with platform() as served:
            client = _client(served)
            added = client.add_provider("openai", api_key=KEY, force=True)
        for shown in (repr(added), str(added), repr(client)):
            assert KEY not in shown

    def test_an_owner_refusal_reaches_the_caller_without_the_key(self):
        with platform(refuse_writes=True) as served:
            with pytest.raises(cmpnd.ApiError) as excinfo:
                _client(served).add_provider("openai", api_key=KEY, force=True)
        assert excinfo.value.status_code == 403
        assert "owner" in str(excinfo.value)
        assert KEY not in str(excinfo.value)
        assert KEY not in repr(excinfo.value)
        assert KEY not in json.dumps(excinfo.value.detail)


class TestRotateProviderKey:
    def test_sends_only_the_name_and_the_key(self):
        """Serve keeps the stored address and the stated protocols, so the body carries neither."""
        with platform() as served:
            rotated = _client(served).rotate_provider_key("luna-exec", api_key=KEY)
        assert _writes(served) == [
            ("POST", "/api/v1/org/credentials", {"kind": "lm", "name": "luna-exec", "api_key": KEY})
        ]
        assert rotated.name == "luna-exec"
        assert rotated.api_base == "https://gw.lunaroute.com/v1"
        assert rotated.protocols == ("chat_completions", "system_one")
        assert KEY not in repr(rotated)

    def test_takes_a_provider_value(self):
        with platform() as served:
            client = _client(served)
            client.rotate_provider_key(client.get_provider("openai"), api_key=KEY)
        assert _writes(served)[0][2] == {"kind": "lm", "name": "openai", "api_key": KEY}

    def test_an_unknown_name_is_refused_before_any_write(self):
        with platform() as served:
            with pytest.raises(cmpnd.ProviderNotFound) as excinfo:
                _client(served).rotate_provider_key("anthropic", api_key=KEY)
        assert excinfo.value.names == ["luna-exec", "openai"]
        assert KEY not in str(excinfo.value)
        assert _writes(served) == []

    def test_an_address_listed_without_its_path_is_never_sent_back(self):
        """A caller who reads only the scheme and host rotates the key without moving it."""
        with platform() as served:
            served.listing["credentials"][1]["api_base"] = "https://api.openai.com"
            _client(served).rotate_provider_key("openai", api_key=KEY)
        assert _writes(served)[0][2] == {"kind": "lm", "name": "openai", "api_key": KEY}

    def test_an_owner_refusal_reaches_the_caller(self):
        with platform(refuse_writes=True) as served:
            with pytest.raises(cmpnd.ApiError) as excinfo:
                _client(served).rotate_provider_key("openai", api_key=KEY)
        assert excinfo.value.status_code == 403
        assert KEY not in str(excinfo.value)


class TestDefaultProvider:
    def test_sets_the_default(self):
        with platform() as served:
            assert _client(served).set_default_provider("openai") is None
        assert _writes(served) == [("PUT", "/api/v1/org/credentials/default", {"name": "openai"})]

    def test_clears_the_default(self):
        with platform() as served:
            assert _client(served).clear_default_provider() is None
        assert _writes(served) == [("DELETE", "/api/v1/org/credentials/default", None)]

    def test_an_owner_refusal_reaches_the_caller(self):
        with platform(refuse_writes=True) as served:
            with pytest.raises(cmpnd.ApiError) as excinfo:
                _client(served).set_default_provider("openai")
        assert excinfo.value.status_code == 403


class TestRemoveProvider:
    def test_removes_the_provider(self):
        with platform() as served:
            assert _client(served).remove_provider("openai") is None
        assert _writes(served) == [
            ("DELETE", "/api/v1/org/credentials", {"kind": "lm", "name": "openai", "target": "openai"})
        ]

    def test_the_docstring_says_calls_stop_at_once(self):
        doc = cmpnd.Client.remove_provider.__doc__ or ""
        assert "at once" in doc and "in progress" in doc

    @pytest.mark.parametrize("bad", ["", None, 3])
    def test_a_name_that_is_not_a_name_is_refused(self, bad):
        with platform() as served:
            with pytest.raises(TypeError):
                _client(served).remove_provider(bad)
        assert served.requests == []


def test_a_hosted_program_cannot_write_providers(monkeypatch):
    with platform() as served:
        client = _client(served)
        monkeypatch.setenv("CMPND_SANDBOX", "1")
        with pytest.raises(RuntimeError):
            client.add_provider("openai", api_key=KEY)
    assert served.requests == []


def test_remove_unknown_provider_propagates_the_servers_404():
    with platform() as served:
        with pytest.raises(cmpnd.ApiError, match="no provider named missing"):
            _client(served).remove_provider("missing")


def test_rotate_suggests_the_nearest_provider():
    with platform() as served:
        with pytest.raises(cmpnd.ProviderNotFound, match="Did you mean 'openai'"):
            _client(served).rotate_provider_key("opena", api_key=KEY)
        assert _writes(served) == []

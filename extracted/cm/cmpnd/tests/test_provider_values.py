"""``Client.get_provider`` and ``list_providers``: a provider is a value the platform hands out.

The deprecated ``cmpnd.credentials.get`` and ``list`` keep working on the
``cmpnd.configure()`` account and warn with the Client line that replaces them.

The listing comes from a loopback server that answers ``GET /api/v1/org/credentials``
with the shape serve's member read returns, so the request the SDK makes is the one
``httpx`` puts on the wire. The SDK's end-to-end suite reads the same route on a live
serve.
"""

from __future__ import annotations

import json
import threading
import warnings
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

import pytest

import cmpnd
from cmpnd import configuration, credentials

LISTING = {
    "credentials": [
        {
            "name": "luna-exec",
            "kind": "lm",
            "target": "luna-exec",
            "protocols": ["chat_completions", "system_one"],
            "protocols_source": "stated",
            "api_base": "https://gw.lunaroute.com",
            "created_at": "2026-10-24T09:00:00Z",
        },
        {
            "name": "openai",
            "kind": "lm",
            "target": "openai",
            "protocols": ["chat_completions"],
            "protocols_source": "derived",
            "api_base": "https://api.openai.com",
            "created_at": "2026-10-20T09:00:00Z",
        },
        {"kind": "mcp", "server": "https://mcp.example.test/mcp", "name": "exa-prod", "target": "exa-prod"},
    ],
    "default": "luna-exec",
}


@dataclass
class Listing:
    endpoint: str
    status: int = 200
    answer: dict[str, Any] = field(default_factory=dict)
    requests: list[tuple[str, str | None]] = field(default_factory=list)


@contextmanager
def listing(answer: dict[str, Any] | None = None, status: int = 200) -> Generator[Listing]:
    """Serve the member listing on a free loopback port for the length of the block."""
    served = Listing(endpoint="", status=status, answer=LISTING if answer is None else answer)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            served.requests.append((self.path, self.headers.get("X-API-Key")))
            payload = json.dumps(served.answer).encode()
            self.send_response(served.status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, format: str, *args: Any) -> None:
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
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


def _client(served: Listing, api_key: str = "k") -> cmpnd.Client:
    return cmpnd.Client(api_key=api_key, endpoint=served.endpoint)


LUNA = ("luna-exec", ("chat_completions", "system_one"), "https://gw.lunaroute.com")


def test_get_provider_returns_the_named_provider_from_the_member_listing():
    with listing() as served:
        luna = _client(served, "ct_member").get_provider("luna-exec")

    assert isinstance(luna, cmpnd.Provider)
    assert luna.name == "luna-exec"
    assert luna.protocols == ("chat_completions", "system_one")
    assert luna.api_base == "https://gw.lunaroute.com"
    assert served.requests == [("/api/v1/org/credentials", "ct_member")]


def test_get_provider_reads_the_clients_account_and_not_the_configured_one():
    """A Client and ``cmpnd.configure()`` are independent, so a Client with key B reads
    B's providers even after ``configure(api_key=A)``."""
    with listing() as served:
        cmpnd.configure(api_key="ct_a", endpoint=served.endpoint)
        sdk = _client(served, "ct_b")
        sdk.get_provider("openai")
        sdk.list_providers()
    assert [key for _, key in served.requests] == ["ct_b", "ct_b"]


def test_a_client_does_not_change_the_configured_account():
    with listing() as served:
        cmpnd.configure(api_key="ct_a", endpoint=served.endpoint)
        _client(served, "ct_b").get_provider("openai")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            cmpnd.credentials.get("openai")
    assert served.requests[-1][1] == "ct_a"


def test_a_missing_name_raises_listing_the_org_names_and_the_nearest():
    with listing() as served:
        with pytest.raises(cmpnd.ProviderNotFound) as raised:
            _client(served).get_provider("luna-exc")

    error = raised.value
    assert error.nearest == "luna-exec"
    assert error.names == ["luna-exec", "openai"]
    message = str(error)
    assert "no provider named 'luna-exc'" in message
    assert "Did you mean 'luna-exec'?" in message
    assert "luna-exec, openai" in message


@pytest.mark.parametrize("name", ["", "  ", None, 42])
def test_get_provider_takes_a_name(name):
    with pytest.raises(TypeError, match=r"cmpnd\.Client\.get_provider takes a provider's name"):
        cmpnd.Client(api_key="k", endpoint="http://127.0.0.1:9").get_provider(name)


def test_an_mcp_credential_is_not_a_provider():
    with listing() as served:
        with pytest.raises(cmpnd.ProviderNotFound):
            _client(served).get_provider("exa-prod")


def test_an_org_with_no_providers_is_told_how_to_add_one():
    with listing({"credentials": [], "default": None}) as served:
        with pytest.raises(cmpnd.ProviderNotFound, match=r"cmpnd providers add openai --type"):
            _client(served).get_provider("openai")


def test_list_providers_returns_every_provider_in_order():
    with listing() as served:
        held = _client(served).list_providers()
    assert [provider.name for provider in held] == ["luna-exec", "openai"]
    assert all(isinstance(provider, cmpnd.Provider) for provider in held)


def test_a_listing_from_an_egress_without_protocols_gives_no_protocols():
    """Serve omits ``protocols`` when the credential service is older than protocol sets.
    The value still names the provider, which is all a deploy records."""
    answer = {
        "credentials": [{"name": "openai", "kind": "lm", "target": "openai", "api_base": "https://api.openai.com"}]
    }
    with listing(answer) as served:
        assert _client(served).get_provider("openai").protocols == ()


def test_a_refused_listing_raises_the_servers_refusal():
    with listing({"error": "only an owner may list credentials"}, status=403) as served:
        with pytest.raises(cmpnd.ApiError, match="403"):
            _client(served).get_provider("openai")


def test_a_closed_client_reads_no_providers():
    sdk = cmpnd.Client(api_key="k", endpoint="http://127.0.0.1:9")
    sdk.close()
    with pytest.raises(RuntimeError, match="closed"):
        sdk.get_provider("openai")
    with pytest.raises(RuntimeError, match="closed"):
        sdk.list_providers()


def test_only_the_platform_makes_a_provider():
    with pytest.raises(TypeError, match=r"cmpnd\.Provider comes from the platform.*client\.get_provider\(NAME\)"):
        cmpnd.Provider("openai", ("chat_completions",), "https://api.openai.com")


def test_an_offline_provider_uses_the_public_test_helper():
    provider = cmpnd.Provider.for_testing("openai", protocols=("chat_completions",), api_base="https://example.test/v1")
    assert provider.name == "openai"
    assert provider.protocols == ("chat_completions",)
    with pytest.raises(AttributeError):
        provider.name = "changed"


def test_a_provider_is_frozen_and_holds_no_secret():
    with listing() as served:
        luna = _client(served).get_provider("luna-exec")
    with pytest.raises(AttributeError):
        luna.name = "openai"
    assert set(type(luna).__slots__) == {"name", "protocols", "api_base"}
    assert repr(luna).startswith("cmpnd.Provider(name='luna-exec'")
    assert luna == credentials._mint(*LUNA)


@pytest.mark.parametrize("value", ["luna-exec", 42])
def test_a_string_where_a_provider_belongs_is_refused_with_the_client_line(value):
    with pytest.raises(TypeError) as raised:
        credentials.name_of(value, "cmpnd.Client.deploy_program(provider=)")
    message = str(raised.value)
    assert "cmpnd.credentials" not in message
    assert "takes a cmpnd.Provider" in message
    if isinstance(value, str):
        assert "provider=client.get_provider('luna-exec')" in message
    else:
        assert "client.get_provider(NAME)" in message


def test_a_hosted_kernel_cannot_look_a_provider_up(monkeypatch):
    monkeypatch.setenv("CMPND_SANDBOX", "1")
    sdk = cmpnd.Client(api_key="k", endpoint="http://127.0.0.1:9")
    with pytest.raises(RuntimeError, match="cannot reach") as raised:
        sdk.get_provider("openai")
    assert "provider=client.get_provider(NAME)" in str(raised.value)
    with pytest.raises(RuntimeError, match="cannot reach"):
        sdk.list_providers()


# The deprecated value-type names: the same classes, and each access warns.


@pytest.mark.parametrize(
    ("owner", "old", "new"),
    [
        ("cmpnd", "Credential", "Provider"),
        ("cmpnd", "CredentialNotFound", "ProviderNotFound"),
        ("cmpnd.credentials", "Credential", "Provider"),
        ("cmpnd.credentials", "CredentialNotFound", "ProviderNotFound"),
    ],
)
def test_a_deprecated_type_name_is_the_same_class_and_warns(owner, old, new):
    module = cmpnd if owner == "cmpnd" else cmpnd.credentials
    with pytest.warns(DeprecationWarning) as caught:
        alias = getattr(module, old)
    assert alias is getattr(cmpnd, new)
    [warning] = caught
    assert str(warning.message) == f"{owner}.{old} is deprecated; use cmpnd.{new}, the same class."
    assert warning.filename == __file__


def test_a_provider_is_an_instance_of_the_deprecated_name():
    with pytest.warns(DeprecationWarning):
        old = cmpnd.Credential
    assert isinstance(credentials._mint(*LUNA), old)


def test_an_except_clause_on_the_deprecated_name_catches_a_missing_provider():
    with pytest.warns(DeprecationWarning):
        old = cmpnd.CredentialNotFound
    with listing() as served:
        try:
            _client(served).get_provider("luna-exc")
        except old as error:
            caught = error
    assert isinstance(caught, cmpnd.ProviderNotFound)
    assert isinstance(caught, LookupError)


def test_the_current_names_do_not_warn():
    with warnings.catch_warnings():
        warnings.simplefilter("error", DeprecationWarning)
        assert cmpnd.Provider is credentials.Provider
        assert cmpnd.ProviderNotFound is credentials.ProviderNotFound


# The deprecated module functions: they still work, on the configure() account, and warn.


def test_deprecated_get_warns_with_the_client_line_and_still_works():
    with listing() as served:
        with pytest.warns(DeprecationWarning) as caught:
            luna = cmpnd.credentials.get("luna-exec", api_key="ct_member", endpoint=served.endpoint)
    assert luna == credentials._mint(*LUNA)
    assert served.requests == [("/api/v1/org/credentials", "ct_member")]
    [warning] = caught
    assert str(warning.message) == (
        "cmpnd.credentials.get() is deprecated; use client.get_provider('luna-exec') on your cmpnd.Client, "
        "which reads that client's account. cmpnd.credentials.get reads the cmpnd.configure() account."
    )
    assert warning.filename == __file__


def test_deprecated_list_warns_with_the_client_line_and_still_works():
    with listing() as served:
        with pytest.warns(DeprecationWarning) as caught:
            held = cmpnd.credentials.list(api_key="k", endpoint=served.endpoint)
    assert [provider.name for provider in held] == ["luna-exec", "openai"]
    [warning] = caught
    assert str(warning.message) == (
        "cmpnd.credentials.list() is deprecated; use client.list_providers() on your cmpnd.Client, "
        "which reads that client's account. cmpnd.credentials.list reads the cmpnd.configure() account."
    )
    assert warning.filename == __file__


def test_deprecated_get_uses_the_configured_key_and_endpoint():
    with listing() as served:
        cmpnd.configure(api_key="ct_configured", endpoint=served.endpoint)
        with pytest.warns(DeprecationWarning):
            assert cmpnd.credentials.get("openai").protocols == ("chat_completions",)
    assert served.requests[0][1] == "ct_configured"


def test_deprecated_get_still_raises_provider_not_found():
    with listing() as served:
        with pytest.warns(DeprecationWarning), pytest.raises(cmpnd.ProviderNotFound):
            cmpnd.credentials.get("luna-exc", api_key="k", endpoint=served.endpoint)


def test_deprecated_get_refuses_in_a_hosted_kernel(monkeypatch):
    monkeypatch.setenv("CMPND_SANDBOX", "1")
    with pytest.warns(DeprecationWarning), pytest.raises(RuntimeError, match="cannot reach"):
        cmpnd.credentials.get("openai", api_key="k", endpoint="http://127.0.0.1:9")

import ssl
import types
from unittest import mock

import certifi
import httpx
import pytest
from pydantic import SecretStr

from mistralai.workflows._mistral_http import MISTRAL_HTTP
from mistralai.workflows.client import _get_async_client, _get_sync_client, get_mistral_client
from mistralai.workflows.core import _http_transport as http_transport
from mistralai.workflows.core.auth import RunAs, StaticTokenProvider
from mistralai.workflows.core.config.config import AppConfig, HttpConfig, _loggable_config, config
from mistralai.workflows.core.worker_client import get_worker_client
from mistralai.workflows.hooks.executor_credentials_hook import (
    AsyncExecutorCredentialsHook,
    SyncExecutorCredentialsHook,
)

_CLIENT_FACTORIES = [
    pytest.param(_get_async_client, id="async"),
    pytest.param(_get_sync_client, id="sync"),
]


@pytest.fixture(autouse=True)
def reset_http_config():
    original = config.http
    config.http = HttpConfig()
    yield config.http
    config.http = original


@pytest.fixture(autouse=True)
def fresh_ssl_context_cache():
    http_transport._default_ssl_context.cache_clear()
    yield
    http_transport._default_ssl_context.cache_clear()


def _client(get_client) -> httpx.Client | httpx.AsyncClient:
    return get_client(server_url="http://localhost", run_as=RunAs.DEPLOYMENT)


def _proxy_origin(transport) -> tuple[bytes, bytes, int] | None:
    proxy_url = getattr(transport._pool, "_proxy_url", None)
    if proxy_url is None:
        return None
    return proxy_url.scheme, proxy_url.host, proxy_url.port


def _route_to(client: httpx.Client | httpx.AsyncClient, url: str) -> tuple[bytes, bytes, int] | None:
    return _proxy_origin(client._transport_for_url(httpx.URL(url)))


def _verifies(transport) -> bool:
    return transport._pool._ssl_context.verify_mode is not ssl.CERT_NONE


_CORP_PROXY = (b"http", b"corp-proxy", 3128)
_EU_PROXY = (b"http", b"eu-proxy", 3128)
_ENV_PROXY = (b"http", b"env-proxy", 1111)


class TestDefaults:
    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    def test_the_environment_proxies_are_still_honoured(self, get_client, monkeypatch):
        monkeypatch.setenv("HTTPS_PROXY", "http://env-proxy:1111")

        assert _route_to(_client(get_client), "https://api.mistral.ai/v1") == _ENV_PROXY

    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    def test_timeout_defaults_to_sixty_seconds(self, get_client):
        assert _client(get_client).timeout.connect == 60.0


class TestProxy:
    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    def test_proxy_reaches_the_client_transport(self, get_client):
        config.http.proxy = "http://corp-proxy:3128"

        assert _proxy_origin(_client(get_client)._transport) == _CORP_PROXY

    @pytest.mark.parametrize(
        "hook_cls,attribute",
        [
            pytest.param(AsyncExecutorCredentialsHook, "async_client", id="async"),
            pytest.param(SyncExecutorCredentialsHook, "client", id="sync"),
        ],
    )
    def test_proxy_reaches_the_executor_credentials_clients(self, hook_cls, attribute):
        config.http.proxy = "http://corp-proxy:3128"

        hook = hook_cls(server_url="http://localhost", token_provider=StaticTokenProvider("test-key"))

        httpx_client = getattr(hook._worker_client.sdk_configuration, attribute)
        assert _proxy_origin(httpx_client._transport) == _CORP_PROXY

    async def test_proxy_reaches_the_worker_client(self):
        config.http.proxy = "http://corp-proxy:3128"

        async with get_worker_client(base_url="http://localhost", api_key="test-key") as client:
            httpx_client = client.sdk_configuration.async_client

        assert _proxy_origin(httpx_client._transport) == _CORP_PROXY

    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    def test_the_sdk_owned_arguments_survive(self, get_client):
        config.http.proxy = "http://corp-proxy:3128"

        client = _client(get_client)

        assert client.headers["user-agent"]
        assert client.event_hooks["request"]
        assert client.follow_redirects is True


class TestTransportOptions:
    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    def test_retries_reach_the_connection_pool(self, get_client):
        config.http.retries = 3

        assert _client(get_client)._transport._pool._retries == 3

    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    def test_limits_reach_the_connection_pool(self, get_client):
        config.http.max_connections = 5
        config.http.max_keepalive_connections = 2

        pool = _client(get_client)._transport._pool

        assert pool._max_connections == 5
        assert pool._max_keepalive_connections == 2

    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    @pytest.mark.parametrize("field, value", [("retries", 3), ("max_connections", 5)])
    def test_they_do_not_cost_the_environment_proxies(self, get_client, monkeypatch, field, value):
        monkeypatch.setenv("HTTPS_PROXY", "http://env-proxy:1111")
        setattr(config.http, field, value)

        assert _route_to(_client(get_client), "https://api.mistral.ai/v1") == _ENV_PROXY

    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    def test_no_proxy_is_still_honoured_alongside_retries(self, get_client, monkeypatch):
        monkeypatch.setenv("HTTPS_PROXY", "http://env-proxy:1111")
        monkeypatch.setenv("NO_PROXY", "internal.corp")
        config.http.retries = 3

        client = _client(get_client)

        assert _route_to(client, "https://internal.corp/v1") is None
        assert _route_to(client, "https://api.mistral.ai/v1") == _ENV_PROXY

    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    @pytest.mark.parametrize(
        "field, value, other, other_default",
        [
            ("max_keepalive_connections", 2, "max_connections", 100),
            ("max_connections", 200, "max_keepalive_connections", 20),
        ],
    )
    def test_one_limit_leaves_the_other_at_its_default(self, get_client, field, value, other, other_default):
        setattr(config.http, field, value)

        pool = _client(get_client)._transport._pool

        assert getattr(pool, f"_{field}") == value
        assert getattr(pool, f"_{other}") == other_default

    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    def test_timeout_is_configurable(self, get_client):
        config.http.timeout = 7.0

        assert _client(get_client).timeout.connect == 7.0

    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    def test_an_explicit_timeout_still_wins(self, get_client):
        config.http.timeout = 7.0

        assert get_client(timeout=1.0, server_url="http://localhost", run_as=RunAs.DEPLOYMENT).timeout.connect == 1.0

    def test_the_mistral_client_honours_it(self):
        config.http.timeout = 7.0

        client = get_mistral_client(api_key="k", server_url="http://localhost")

        assert client.sdk_configuration.client.timeout.connect == 7.0
        assert client.sdk_configuration.async_client.timeout.connect == 7.0

    def test_it_does_not_cap_the_mistral_per_request_timeout(self):
        config.http.timeout = 7.0

        client = get_mistral_client(api_key="k", server_url="http://localhost")

        assert client.sdk_configuration.timeout_ms is None

    def test_an_explicit_timeout_ms_still_wins_over_it(self):
        config.http.timeout = 7.0

        client = get_mistral_client(api_key="k", server_url="http://localhost", timeout_ms=1000)

        assert client.sdk_configuration.client.timeout.connect == 1.0

    def test_the_worker_client_honours_it(self):
        config.http.timeout = 7.0

        client = get_worker_client(base_url="http://localhost", api_key="k")

        assert client.sdk_configuration.async_client.timeout.connect == 7.0
        assert client.sdk_configuration.timeout_ms == 7000

    @pytest.mark.parametrize(
        "hook_cls,attribute",
        [
            pytest.param(AsyncExecutorCredentialsHook, "async_client", id="async"),
            pytest.param(SyncExecutorCredentialsHook, "client", id="sync"),
        ],
    )
    def test_the_executor_credentials_clients_do_not_inherit_it(self, hook_cls, attribute):
        config.http.timeout = 7.0

        hook = hook_cls(server_url="http://localhost", token_provider=StaticTokenProvider("k"))

        assert getattr(hook._worker_client.sdk_configuration, attribute).timeout.connect == 5.0

    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    def test_the_ca_bundle_reaches_the_transport_we_build(self, get_client, monkeypatch, tmp_path):
        ca_bundle = tmp_path / "ca.pem"
        loaded: list[str | None] = []
        monkeypatch.setattr(
            "ssl.SSLContext.load_verify_locations",
            lambda self, cafile=None, capath=None, cadata=None: loaded.append(cafile),
        )
        monkeypatch.setattr(config.common, "ca_bundle", str(ca_bundle))
        config.http.proxy = "http://corp-proxy:3128"

        _client(get_client)

        assert loaded == [str(ca_bundle)]

    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    def test_the_client_cert_reaches_the_transport_we_build(self, get_client, monkeypatch, tmp_path):
        loaded: list[tuple[str, str | None]] = []
        monkeypatch.setattr(
            "ssl.SSLContext.load_cert_chain",
            lambda self, certfile, keyfile=None, password=None: loaded.append((certfile, keyfile)),
        )
        monkeypatch.setattr(config.common, "mtls_client_cert_path", str(tmp_path / "client.crt"))
        monkeypatch.setattr(config.common, "mtls_client_key_path", str(tmp_path / "client.key"))
        config.http.proxy = "http://corp-proxy:3128"

        _client(get_client)

        assert loaded == [(str(tmp_path / "client.crt"), str(tmp_path / "client.key"))]

    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    def test_the_client_cert_reaches_the_default_transport(self, get_client, monkeypatch, tmp_path):
        # No proxy/routes means transport=None, so the cert must ride the client-level argument.
        loaded: list[tuple[str, str | None]] = []
        monkeypatch.setattr(
            "ssl.SSLContext.load_cert_chain",
            lambda self, certfile, keyfile=None, password=None: loaded.append((certfile, keyfile)),
        )
        monkeypatch.setattr(config.common, "mtls_client_cert_path", str(tmp_path / "client.crt"))
        monkeypatch.setattr(config.common, "mtls_client_key_path", str(tmp_path / "client.key"))

        _client(get_client)

        assert loaded == [(str(tmp_path / "client.crt"), str(tmp_path / "client.key"))]

    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    def test_the_client_cert_is_presented_without_verification(self, get_client, monkeypatch, tmp_path):
        loaded: list[tuple[str, str | None]] = []
        monkeypatch.setattr(
            "ssl.SSLContext.load_cert_chain",
            lambda self, certfile, keyfile=None, password=None: loaded.append((certfile, keyfile)),
        )
        monkeypatch.setattr(config.common, "mtls_client_cert_path", str(tmp_path / "client.crt"))
        monkeypatch.setattr(config.common, "mtls_client_key_path", str(tmp_path / "client.key"))
        config.http.verify = False

        client = _client(get_client)

        assert loaded == [(str(tmp_path / "client.crt"), str(tmp_path / "client.key"))]
        assert not _verifies(client._transport)


class TestRoutes:
    @pytest.fixture(autouse=True)
    def split_horizon(self):
        config.http.proxy = "http://corp-proxy:3128"
        config.http.routes = {
            "all://internal.corp": None,
            "all://*.eu.corp": {"proxy": "http://eu-proxy:3128"},
        }

    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    def test_each_destination_takes_its_own_route(self, get_client):
        client = _client(get_client)

        assert _route_to(client, "https://internal.corp/v1") is None
        assert _route_to(client, "https://api.eu.corp/v1") == _EU_PROXY
        assert _route_to(client, "https://api.mistral.ai/v1") == _CORP_PROXY

    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    def test_the_environment_proxies_are_shut_out(self, get_client, monkeypatch):
        monkeypatch.setenv("HTTPS_PROXY", "http://env-proxy:1111")

        client = _client(get_client)

        assert _route_to(client, "https://api.mistral.ai/v1") == _CORP_PROXY

    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    def test_routes_reach_every_client_the_sdk_builds(self, get_client):
        hook = AsyncExecutorCredentialsHook(server_url="http://localhost", token_provider=StaticTokenProvider("k"))

        httpx_client = hook._worker_client.sdk_configuration.async_client
        assert _route_to(httpx_client, "https://api.eu.corp/v1") == _EU_PROXY

    def test_a_route_gets_its_own_transport_per_client(self):
        first = _client(_get_sync_client)
        second = _client(_get_sync_client)

        first.close()

        assert second._transport_for_url(httpx.URL("https://api.eu.corp")) is not first._transport_for_url(
            httpx.URL("https://api.eu.corp")
        )

    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    def test_transport_options_apply_to_every_route(self, get_client):
        config.http.max_connections = 5

        client = _client(get_client)

        assert client._transport._pool._max_connections == 5
        assert client._transport_for_url(httpx.URL("https://api.eu.corp"))._pool._max_connections == 5

    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    def test_retries_only_reach_the_direct_routes(self, get_client):
        config.http.retries = 2

        client = _client(get_client)

        assert client._transport_for_url(httpx.URL("https://internal.corp"))._pool._retries == 2
        assert client._transport_for_url(httpx.URL("https://api.eu.corp"))._pool._retries == 0


class TestVerify:
    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    def test_turning_it_off_does_not_cost_the_environment_proxies(self, get_client, monkeypatch):
        monkeypatch.setenv("HTTPS_PROXY", "http://env-proxy:1111")
        config.http.verify = False

        client = _client(get_client)

        assert not _verifies(client._transport)
        assert _route_to(client, "https://api.mistral.ai/v1") == _ENV_PROXY

    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    def test_verification_can_be_turned_off_behind_a_proxy(self, get_client):
        config.http.proxy = "http://mitm:3128"
        config.http.verify = False

        assert not _verifies(_client(get_client)._transport)

    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    def test_a_route_overrides_the_section_default(self, get_client):
        config.http.proxy = "http://corp-proxy:3128"
        config.http.routes = {"all://mitm.corp": {"verify": False}}

        client = _client(get_client)

        assert _verifies(client._transport)
        intercepted = client._transport_for_url(httpx.URL("https://mitm.corp"))
        assert not _verifies(intercepted)
        assert _proxy_origin(intercepted) == _CORP_PROXY

    def test_disabling_verification_is_reported(self, caplog):
        HttpConfig(verify=False, routes={"all://mitm.corp": {"verify": False}})

        assert "TLS certificate verification is disabled" in caplog.text
        assert "all://mitm.corp" in caplog.text

    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    def test_the_ca_bundle_is_the_fallback(self, get_client, monkeypatch, tmp_path):
        ca_bundle = tmp_path / "ca.pem"
        loaded: list[str | None] = []
        monkeypatch.setattr(
            "ssl.SSLContext.load_verify_locations",
            lambda self, cafile=None, capath=None, cadata=None: loaded.append(cafile),
        )
        monkeypatch.setattr(config.common, "ca_bundle", str(ca_bundle))

        _client(get_client)

        assert loaded == [str(ca_bundle)]

    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    def test_verify_wins_over_the_ca_bundle(self, get_client, monkeypatch):
        monkeypatch.setattr(config.common, "ca_bundle", "/tmp/ca.pem")
        config.http.verify = False

        assert not _verifies(_client(get_client)._transport)


def _fake_http_library() -> types.ModuleType:
    fake_http = types.ModuleType("fake_http")
    fake_http.__dict__.update(vars(httpx))
    fake_http.create_ssl_context = mock.Mock(side_effect=lambda: ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT))
    return fake_http


def _verify_off(monkeypatch, tmp_path):
    config.http.verify = False


def _ca_bundle(monkeypatch, tmp_path):
    monkeypatch.setattr(
        "ssl.SSLContext.load_verify_locations", lambda self, cafile=None, capath=None, cadata=None: None
    )
    monkeypatch.setattr(config.common, "ca_bundle", str(tmp_path / "ca.pem"))


def _client_cert(monkeypatch, tmp_path):
    monkeypatch.setattr("ssl.SSLContext.load_cert_chain", lambda self, certfile, keyfile=None, password=None: None)
    monkeypatch.setattr(config.common, "mtls_client_cert_path", str(tmp_path / "client.crt"))
    monkeypatch.setattr(config.common, "mtls_client_key_path", str(tmp_path / "client.key"))


class TestSharedSslContext:
    @pytest.fixture(autouse=True)
    def standard_ssl_context(self, monkeypatch):
        # Without it, httpx2 returns a truststore context, which is not shared.
        monkeypatch.setenv("SSL_CERT_FILE", certifi.where())

    def test_it_is_built_once_by_the_clients_http_library(self):
        sentinel = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        fake_http = types.ModuleType("fake_http")
        fake_http.create_ssl_context = mock.Mock(return_value=sentinel)

        assert http_transport.verify(http=fake_http) is sentinel
        assert http_transport.verify(http=fake_http) is sentinel
        assert fake_http.create_ssl_context.call_count == 1
        assert http_transport.verify(http=httpx) is not sentinel

    @pytest.mark.parametrize("library", ["httpx", "httpx2"])
    def test_it_offers_http11_and_ignores_later_alpn_changes(self, library):
        http = pytest.importorskip(library)
        context = http_transport.verify(http=http)
        set_on_build = mock.Mock()

        with mock.patch.object(ssl.SSLContext, "set_alpn_protocols", set_on_build):
            # What httpcore does at every connection, here as an http2=True client would.
            context.set_alpn_protocols(["http/1.1", "h2"])
            http_transport._default_ssl_context.cache_clear()
            http_transport.verify(http=http)

        set_on_build.assert_called_once_with(["http/1.1"])

    def test_a_truststore_context_is_not_shared(self):
        class TruststoreLike(ssl.SSLContext):
            pass

        fake_http = types.ModuleType("fake_http")
        fake_http.create_ssl_context = mock.Mock(side_effect=lambda: TruststoreLike(ssl.PROTOCOL_TLS_CLIENT))

        assert http_transport.verify(http=fake_http) is True
        assert http_transport.verify(http=fake_http) is True

    @pytest.fixture
    def truststore_injected_into_ssl(self):
        truststore = pytest.importorskip("truststore")
        truststore.inject_into_ssl()
        yield
        truststore.extract_from_ssl()

    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    def test_a_truststore_context_injected_into_ssl_is_not_shared(self, get_client, truststore_injected_into_ssl):
        first = _client(get_client)._transport._pool._ssl_context
        second = _client(get_client)._transport._pool._ssl_context

        assert type(first).__module__.endswith("truststore._api")
        assert first is not second

    def test_httpx2_gets_its_own(self):
        httpx2 = pytest.importorskip("httpx2")

        context = http_transport.verify(http=httpx2)

        assert type(context) is ssl.SSLContext
        assert context is not http_transport.verify(http=httpx)

    def test_the_sync_and_async_clients_share_it(self):
        sync_client = _client(_get_sync_client)
        async_client = _client(_get_async_client)

        assert sync_client._transport._pool._ssl_context is async_client._transport._pool._ssl_context

    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    @pytest.mark.parametrize("retries", [0, 2], ids=["httpx-mounts", "sdk-mounts"])
    def test_the_environment_proxy_mount_shares_it(self, get_client, retries, monkeypatch):
        monkeypatch.setenv("HTTPS_PROXY", "http://env-proxy:1111")
        config.http.retries = retries

        client = _client(get_client)

        proxied = client._transport_for_url(httpx.URL("https://api.mistral.ai/v1"))
        assert _proxy_origin(proxied) == _ENV_PROXY
        assert proxied._pool._ssl_context is _client(get_client)._transport._pool._ssl_context

    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    def test_the_configured_proxy_and_routes_share_it(self, get_client):
        config.http.proxy = "http://corp-proxy:3128"
        config.http.routes = {"all://internal.corp": None, "all://*.eu.corp": {"proxy": "http://eu-proxy:3128"}}

        client = _client(get_client)

        shared = client._transport._pool._ssl_context
        assert client._transport_for_url(httpx.URL("https://internal.corp"))._pool._ssl_context is shared
        assert client._transport_for_url(httpx.URL("https://api.eu.corp"))._pool._ssl_context is shared

    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    @pytest.mark.parametrize("retries", [0, 2])
    @pytest.mark.parametrize(
        "routes", [None, {"all://*.eu.corp": {"proxy": "http://eu-proxy:3128"}}], ids=["no-route", "a-route"]
    )
    def test_each_client_gets_its_own_librarys_context(self, get_client, retries, routes, monkeypatch):
        monkeypatch.setenv("HTTPS_PROXY", "http://env-proxy:1111")
        config.http.retries = retries
        config.http.routes = routes
        fake_http = _fake_http_library()

        client = get_client(server_url="http://localhost", run_as=RunAs.DEPLOYMENT, _http=fake_http)

        shared = http_transport.verify(http=fake_http)
        mounts = [transport for transport in client._mounts.values() if transport is not None]
        assert mounts
        assert client._transport._pool._ssl_context is shared
        assert all(transport._pool._ssl_context is shared for transport in mounts)
        assert fake_http.create_ssl_context.call_count == 1

    def test_a_client_cert_is_loaded_into_a_fresh_context_of_the_clients_library(self, monkeypatch, tmp_path):
        _client_cert(monkeypatch, tmp_path)
        fake_http = _fake_http_library()

        first = http_transport.verify(http=fake_http)
        second = http_transport.verify(http=fake_http)

        assert fake_http.create_ssl_context.call_count == 2
        assert first is not second

    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    @pytest.mark.parametrize("setting", [_verify_off, _ca_bundle, _client_cert])
    def test_other_settings_get_a_fresh_context_per_client(self, get_client, setting, monkeypatch, tmp_path):
        setting(monkeypatch, tmp_path)

        first = _client(get_client)._transport._pool._ssl_context
        second = _client(get_client)._transport._pool._ssl_context

        assert first is not second


class TestTransportFactory:
    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    def test_the_factory_supplies_the_transport(self, get_client):
        built = []

        def factory(client_cls):
            transport = (
                httpx.AsyncHTTPTransport() if issubclass(client_cls, httpx.AsyncClient) else httpx.HTTPTransport()
            )
            built.append((client_cls, transport))
            return transport

        config.http.transport_factory = factory

        client = _client(get_client)

        assert built[0][0] is type(client)
        assert client._transport is built[0][1]

    def test_each_client_gets_its_own_instance(self):
        config.http.transport_factory = lambda client_cls: httpx.HTTPTransport()

        assert _client(_get_sync_client)._transport is not _client(_get_sync_client)._transport

    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    def test_routes_still_layer_on_top(self, get_client):
        config.http.transport_factory = lambda client_cls: (
            httpx.AsyncHTTPTransport() if issubclass(client_cls, httpx.AsyncClient) else httpx.HTTPTransport()
        )
        config.http.routes = {"all://*.eu.corp": {"proxy": "http://eu-proxy:3128"}}

        assert _route_to(_client(get_client), "https://api.eu.corp") == _EU_PROXY

    def test_the_factory_stays_out_of_the_config_dump(self):
        config.http.transport_factory = lambda client_cls: httpx.HTTPTransport()

        assert "transport_factory" not in config.http.model_dump()


class TestEnvironment:
    def test_the_options_are_read_from_the_environment(self, monkeypatch):
        monkeypatch.setenv("MISTRAL_WORKFLOWS_HTTP_PROXY", "http://env-proxy:3128")
        monkeypatch.setenv("MISTRAL_WORKFLOWS_HTTP_RETRIES", "2")
        monkeypatch.setenv("MISTRAL_WORKFLOWS_HTTP_VERIFY", "false")

        http_config = HttpConfig()

        assert http_config.proxy == "http://env-proxy:3128"
        assert http_config.retries == 2
        assert http_config.verify is False

    def test_routes_are_read_from_the_environment_as_json(self, monkeypatch):
        monkeypatch.setenv(
            "MISTRAL_WORKFLOWS_HTTP_ROUTES",
            '{"all://internal.corp": null, "all://": {"proxy": "http://mitm:3128", "verify": false}}',
        )

        http_config = HttpConfig()

        assert http_config.routes["all://internal.corp"] is None
        assert http_config.route_proxy(http_config.routes["all://"]) == "http://mitm:3128"
        assert http_config.route_verify(http_config.routes["all://"]) is False

    def test_the_standard_proxy_variables_are_left_to_httpx(self, monkeypatch):
        monkeypatch.setenv("HTTP_PROXY", "http://standard-proxy:3128")

        assert HttpConfig().proxy is None


class TestLoggableConfig:
    """The 'Configuration loaded' log must not leak config.http proxy credentials."""

    def test_proxy_credentials_are_stripped(self):
        cfg = AppConfig()
        cfg.http.proxy = "http://user:S3cret@corp-proxy:3128"
        cfg.http.routes = {"all://*.eu.corp": {"proxy": "http://ruser:rpass@eu-proxy:3128"}}

        data = _loggable_config(cfg)

        assert data["http"]["proxy"] == "http://***@corp-proxy:3128"
        assert data["http"]["routes"]["all://*.eu.corp"]["proxy"] == "http://***@eu-proxy:3128"
        assert "S3cret" not in str(data)
        assert "rpass" not in str(data)

    def test_proxy_without_credentials_is_left_untouched(self):
        cfg = AppConfig()
        cfg.http.proxy = "http://corp-proxy:3128"

        assert _loggable_config(cfg)["http"]["proxy"] == "http://corp-proxy:3128"

    def test_secretstr_fields_stay_masked(self):
        cfg = AppConfig()
        cfg.common.mistral_api_key = SecretStr("supersecret")

        assert "supersecret" not in str(_loggable_config(cfg))


class TestHeaderConfigRedaction:
    def test_arbitrary_header_values_are_masked_without_mutating_runtime(self):
        cfg = AppConfig()
        cfg.worker.mistral_api_headers = {"x-private-access": "fake-private-value", "X-Custom": "fake-custom"}
        data = _loggable_config(cfg)
        assert data["worker"]["mistral_api_headers"] == {"x-private-access": "***", "X-Custom": "***"}
        assert cfg.worker.mistral_api_headers["x-private-access"] == "fake-private-value"


_CHAT_COMPLETION = {
    "id": "c",
    "object": "chat.completion",
    "model": "m",
    "created": 0,
    "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
    "choices": [],
}


def _recording_transport(seen: list[dict], client_cls: type, body: dict | None = None) -> httpx.MockTransport:
    # The client's own library: httpx2 under mistralai 3, httpx for the worker client.
    http = MISTRAL_HTTP if issubclass(client_cls, (MISTRAL_HTTP.Client, MISTRAL_HTTP.AsyncClient)) else httpx

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.extensions["timeout"])
        return http.Response(200, json=body if body is not None else {"object": "list", "data": []})

    return http.MockTransport(handler)


async def _get(client: httpx.Client | httpx.AsyncClient, **kwargs) -> None:
    if isinstance(client, (httpx.AsyncClient, MISTRAL_HTTP.AsyncClient)):
        await client.get("http://localhost/x", **kwargs)
    else:
        client.get("http://localhost/x", **kwargs)


class TestPoolTimeout:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    @pytest.mark.parametrize(
        ("request_timeout", "pool"),
        [(None, 2.0), (600.0, 2.0), (1.0, 1.0)],
        ids=["client-timeout", "longer-request-timeout", "shorter-request-timeout"],
    )
    async def test_it_caps_only_the_pool_wait(self, get_client, request_timeout, pool):
        seen: list[dict] = []
        config.http.timeout = 7.0
        config.http.pool_timeout = 2.0
        config.http.transport_factory = lambda client_cls: _recording_transport(seen, client_cls)
        kwargs = {} if request_timeout is None else {"timeout": request_timeout}

        await _get(_client(get_client), **kwargs)

        expected_rest = 7.0 if request_timeout is None else request_timeout
        assert seen == [{"connect": expected_rest, "read": expected_rest, "write": expected_rest, "pool": pool}]

    @pytest.mark.asyncio
    @pytest.mark.parametrize("get_client", _CLIENT_FACTORIES)
    async def test_unset_it_leaves_the_request_timeout_alone(self, get_client):
        seen: list[dict] = []
        config.http.timeout = 7.0
        config.http.transport_factory = lambda client_cls: _recording_transport(seen, client_cls)

        await _get(_client(get_client))

        assert seen == [{"connect": 7.0, "read": 7.0, "write": 7.0, "pool": 7.0}]

    @pytest.mark.asyncio
    async def test_it_survives_the_mistral_clients_per_request_timeout(self):
        seen: list[dict] = []
        config.http.pool_timeout = 2.0
        config.http.transport_factory = lambda client_cls: _recording_transport(seen, client_cls)

        client = get_mistral_client(
            api_key="k", server_url="http://localhost", timeout_ms=600_000, run_as=RunAs.DEPLOYMENT
        )
        await client.models.list_async()

        assert seen[-1]["read"] == 600.0
        assert seen[-1]["pool"] == 2.0

    @pytest.mark.asyncio
    async def test_it_survives_the_chat_default_per_request_timeout(self):
        seen: list[dict] = []
        config.http.pool_timeout = 2.0
        config.http.transport_factory = lambda client_cls: _recording_transport(seen, client_cls, _CHAT_COMPLETION)

        client = get_mistral_client(api_key="k", server_url="http://localhost", run_as=RunAs.DEPLOYMENT)
        await client.chat.complete_async(model="m", messages=[{"role": "user", "content": "hi"}])

        assert seen[-1]["read"] == 300.0
        assert seen[-1]["pool"] == 2.0

    @pytest.mark.asyncio
    async def test_it_survives_the_worker_clients_per_request_timeout(self):
        seen: list[dict] = []
        config.http.timeout = 7.0
        config.http.pool_timeout = 2.0
        config.http.transport_factory = lambda client_cls: _recording_transport(seen, client_cls)

        client = get_worker_client(base_url="http://localhost", api_key="k")
        await client.sdk_configuration.async_client.get(
            "http://localhost/x", timeout=client.sdk_configuration.timeout_ms / 1000
        )

        assert client.sdk_configuration.timeout_ms == 7000
        assert seen == [{"connect": 7.0, "read": 7.0, "write": 7.0, "pool": 2.0}]

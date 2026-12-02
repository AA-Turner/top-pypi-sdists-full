"""configure() reads and checks the settings the sender thread will use, before any trace.

The sender starts on the first trace, on a thread where an error reaches no caller,
so a bad proxy, CA path or endpoint has to be reported when cmpnd is configured.
"""

from __future__ import annotations

import warnings

import pytest

import cmpnd
from cmpnd.configuration import SendingSettingsWarning
from cmpnd_ingest import network

_PROXY_VARIABLES = (
    "HTTP_PROXY",
    "HTTPS_PROXY",
    "ALL_PROXY",
    "NO_PROXY",
    "http_proxy",
    "https_proxy",
    "all_proxy",
    "no_proxy",
    "SSL_CERT_FILE",
    "SSL_CERT_DIR",
)


@pytest.fixture(autouse=True)
def _clean_environment(monkeypatch: pytest.MonkeyPatch):
    for name in _PROXY_VARIABLES:
        monkeypatch.delenv(name, raising=False)
    yield
    network.resolve()


def _sending_warnings(**configure_kwargs) -> list[str]:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        cmpnd.configure(api_key="ck_test", **configure_kwargs)
    return [str(w.message) for w in caught if issubclass(w.category, SendingSettingsWarning)]


def test_good_settings_warn_nothing() -> None:
    assert _sending_warnings(endpoint="https://example.test") == []


def test_an_endpoint_that_is_not_http_warns() -> None:
    (message,) = _sending_warnings(endpoint="ftp://example.test")
    assert "ftp://example.test" in message


def test_a_ca_file_that_does_not_exist_warns(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    missing = str(tmp_path / "missing.pem")
    monkeypatch.setenv("SSL_CERT_FILE", missing)
    (message,) = _sending_warnings(endpoint="https://example.test")
    assert "SSL_CERT_FILE" in message and missing in message


def test_a_proxy_that_is_not_a_url_warns(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("https_proxy", "http://")
    (message,) = _sending_warnings(endpoint="https://example.test")
    assert "https proxy" in message


@pytest.mark.parametrize("proxy", ["http://proxy.test:notaport", "http://proxy.test:99999"])
def test_a_proxy_with_a_bad_port_warns_and_is_left_out(monkeypatch: pytest.MonkeyPatch, proxy: str) -> None:
    """A port httpx cannot read would fail every client the sender builds."""
    monkeypatch.setenv("https_proxy", proxy)
    (message,) = _sending_warnings(endpoint="https://example.test")
    assert "https proxy" in message
    assert "https://" not in network.resolve().proxies


def test_a_platform_without_threads_warns(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(network, "can_start_threads", lambda: False)
    (message,) = _sending_warnings(endpoint="https://example.test")
    assert "cannot start threads" in message


def test_the_ca_settings_are_read_without_trust_env(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    """``trust_env=False`` would drop ``SSL_CERT_FILE``; the resolved settings carry it."""
    import certifi

    bundle = tmp_path / "ca.pem"
    bundle.write_bytes(open(certifi.where(), "rb").read())
    monkeypatch.setenv("SSL_CERT_FILE", str(bundle))
    assert network.resolve().cafile == str(bundle)


def test_all_proxy_and_no_proxy_route_as_httpx_would() -> None:
    problems: list[str] = []
    mounts = network._proxy_mounts(
        {"all": "proxy.test:3128", "no": "localhost, 10.0.0.1, ::1, internal.test"}, problems
    )
    assert problems == []
    assert mounts == {
        "all://": "http://proxy.test:3128",
        "all://localhost": None,
        "all://10.0.0.1": None,
        "all://[::1]": None,
        "all://*internal.test": None,
    }


def test_no_proxy_star_turns_every_proxy_off() -> None:
    assert network._proxy_mounts({"https": "http://proxy.test", "no": "*"}, []) == {}


def test_flush_with_nothing_recorded_is_done() -> None:
    assert cmpnd.flush(0.1) is True


def test_sender_health_reports_this_process() -> None:
    import os

    health = cmpnd.sender_health()
    assert health.pid == os.getpid()
    assert health.start_failures == 0


def test_a_process_without_the_transport_checks_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    """The hosted kernel's vendored SDK has no transport, and configure() must still work there."""
    import sys

    import cmpnd_ingest

    monkeypatch.setitem(sys.modules, "cmpnd_ingest.network", None)
    monkeypatch.delattr(cmpnd_ingest, "network", raising=False)
    assert _sending_warnings(endpoint="ftp://not-checked.test") == []


def test_an_endpoint_whose_port_is_not_a_number_warns() -> None:
    (message,) = _sending_warnings(endpoint="https://example.test:notaport")
    assert "port" in message


def test_a_forked_child_keeps_its_parents_settings_without_reading_them(monkeypatch: pytest.MonkeyPatch) -> None:
    """On macOS the read reaches CoreFoundation, which can crash a child of a threaded parent."""
    import os

    inherited = network.NetworkSettings(proxies={"all://": "http://proxy.test:3128"})
    monkeypatch.setattr(network, "_settings", inherited)
    monkeypatch.setattr(network, "_settings_pid", os.getpid() - 1)

    def refuse() -> network.NetworkSettings:
        raise AssertionError("a forked child read the system proxy settings")

    monkeypatch.setattr(network, "_read", refuse)
    assert network.resolve() is inherited
    assert network.settings() is inherited


def test_the_tls_context_is_built_once_and_kept(monkeypatch: pytest.MonkeyPatch) -> None:
    """Preparing the sender builds the TLS context on the caller's thread, once for
    the same settings, and every client reuses it."""
    import ssl

    from cmpnd_ingest import sender

    loads: list[object] = []
    real = ssl.SSLContext.load_verify_locations

    def counting(self: ssl.SSLContext, *args: object, **kwargs: object) -> None:
        loads.append(args)
        real(self, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(network, "_context", None)
    monkeypatch.setattr(ssl.SSLContext, "load_verify_locations", counting)
    sender._import_what_the_sender_needs()
    built = len(loads)
    first = network.client_kwargs(asynchronous=True)["verify"]
    second = network.client_kwargs(asynchronous=False)["verify"]
    assert built == 1
    assert len(loads) == 1
    assert first is second


def test_the_distribution_declares_sniffio() -> None:
    """httpcore imports sniffio on every request it sends. Without it installed the
    import fails each time, on the sender thread, and nothing caches the failure."""
    import tomllib
    from pathlib import Path

    declared = tomllib.loads((Path(__file__).resolve().parents[1] / "pyproject.toml").read_text())["project"][
        "dependencies"
    ]
    assert any(requirement.split(">")[0].split("=")[0].strip() == "sniffio" for requirement in declared)


@pytest.mark.parametrize("entry", ["configure", "Client"])
def test_configuring_prepares_the_sender_so_the_first_record_does_not(
    entry: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The imports and the TLS context the sender needs cost the first record tens of
    milliseconds. configure() and Client() pay it instead, in the process that
    configures, which a preloading server does before it forks."""
    from cmpnd_ingest import sender

    prepared: list[None] = []
    monkeypatch.setattr(sender, "_prepared", False)
    monkeypatch.setattr(sender, "_import_what_the_sender_needs", lambda: prepared.append(None))
    if entry == "configure":
        cmpnd.configure(api_key="ck_test", endpoint="https://example.test")
    else:
        cmpnd.Client(api_key="ck_test", endpoint="https://example.test")
    assert prepared == [None]
    assert sender._prepare_the_sender() is None
    assert prepared == [None]


@pytest.mark.parametrize("call", ["configure", "Client"])
def test_the_warning_points_at_the_users_call(call: str) -> None:
    """Both entry points are wrapped by the refusal of the deprecated program_id=, so a
    fixed stack level pointed into cmpnd's own files."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        if call == "configure":
            cmpnd.configure(api_key="ck_test", endpoint="ftp://example.test")
        else:
            cmpnd.Client(api_key="ck_test", endpoint="ftp://example.test")
    (found,) = [w for w in caught if issubclass(w.category, SendingSettingsWarning)]
    assert found.filename == __file__


def test_concurrent_first_records_build_one_tls_context(monkeypatch: pytest.MonkeyPatch) -> None:
    """Loading CA certificates takes tens of milliseconds, and each caller that found
    no context built its own."""
    import ssl
    import threading
    import time

    monkeypatch.setattr(network, "_context", None)
    original = ssl.create_default_context
    builds: list[int] = []

    def slow(*args, **kwargs):
        builds.append(threading.get_ident())
        time.sleep(0.05)
        return original(*args, **kwargs)

    monkeypatch.setattr(ssl, "create_default_context", slow)
    resolved = network.settings()
    callers = [threading.Thread(target=network.ssl_context, args=(resolved,)) for _ in range(8)]
    for caller in callers:
        caller.start()
    for caller in callers:
        caller.join()

    assert len(builds) == 1


_NO_SYSTEM_PROXY = """<dictionary> {
  ExceptionsList : <array> {
    0 : *.local
    1 : 169.254/16
  }
  FTPPassive : 1
}
"""

_SYSTEM_HTTPS_PROXY = """<dictionary> {
  HTTPSEnable : 1
  HTTPSPort : 3128
  HTTPSProxy : proxy.corp.test
}
"""


def _forked_mac_child_problems(monkeypatch: pytest.MonkeyPatch, scutil_output: str | None) -> tuple[str, ...]:
    """The problems a macOS process forked before configuring reads, with ``scutil``
    answering ``scutil_output`` (None: it could not run)."""
    monkeypatch.setattr(network, "_imported_pid", -1)
    monkeypatch.setattr(network.sys, "platform", "darwin")
    monkeypatch.setattr(network, "_scutil_proxy_output", lambda: scutil_output)
    return network._read().problems


def test_a_forked_mac_child_with_no_system_proxy_warns_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Skipping the system settings changed nothing, so saying so would only alarm."""
    assert _forked_mac_child_problems(monkeypatch, _NO_SYSTEM_PROXY) == ()


def test_a_forked_mac_child_warns_when_the_system_names_a_proxy(monkeypatch: pytest.MonkeyPatch) -> None:
    (problem,) = _forked_mac_child_problems(monkeypatch, _SYSTEM_HTTPS_PROXY)
    assert "system proxy" in problem and "configure cmpnd before forking" in problem


def test_a_forked_mac_child_with_an_environment_proxy_warns_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    """urllib on macOS reads the system settings only when the environment names no proxy."""
    monkeypatch.setenv("https_proxy", "http://proxy.env.test:8080")
    assert _forked_mac_child_problems(monkeypatch, _SYSTEM_HTTPS_PROXY) == ()
    assert network._read().proxies["https://"] == "http://proxy.env.test:8080"


def test_a_forked_mac_child_that_cannot_ask_scutil_still_warns(monkeypatch: pytest.MonkeyPatch) -> None:
    (problem,) = _forked_mac_child_problems(monkeypatch, None)
    assert "system proxy" in problem


class _RefusingProxy:
    """A proxy that answers every CONNECT with ``status``, as a proxy that forwards plain
    HTTP only answers the tunnel a TLS endpoint needs."""

    def __init__(self, status: str) -> None:
        import socket
        import threading

        self.status = status
        self.connects = 0
        self._server = socket.create_server(("127.0.0.1", 0))
        self.port = self._server.getsockname()[1]
        threading.Thread(target=self._serve, daemon=True).start()

    def _serve(self) -> None:
        while True:
            try:
                connection, _ = self._server.accept()
            except OSError:
                return
            with connection:
                request = b""
                while b"\r\n\r\n" not in request:
                    chunk = connection.recv(4096)
                    if not chunk:
                        break
                    request += chunk
                if request.startswith(b"CONNECT "):
                    self.connects += 1
                connection.sendall(f"HTTP/1.1 {self.status}\r\nContent-Length: 0\r\n\r\n".encode())

    def close(self) -> None:
        self._server.close()


def _export_through(proxy: _RefusingProxy, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture):
    import logging
    import time

    from cmpnd.configuration import Config
    from cmpnd_ingest.exporter_http import BatchExporter
    from tests._lifecycle import completed_trace

    monkeypatch.setenv("https_proxy", f"http://127.0.0.1:{proxy.port}")
    network.resolve()
    exporter = BatchExporter(Config(api_key="ck_test", endpoint="https://ingest.example.test"))
    exporter.start()
    try:
        with caplog.at_level(logging.ERROR, logger="cmpnd.exporter"):
            began = time.monotonic()
            exporter.export_trace(completed_trace(()))
            flushed = exporter.flush(timeout=5)
            took = time.monotonic() - began
        return flushed, took, exporter.health()
    finally:
        exporter.shutdown(timeout=1)
        proxy.close()


@pytest.mark.parametrize("status", ["501 Not Implemented", "403 Forbidden", "407 Proxy Authentication Required"])
def test_a_proxy_that_refuses_the_tunnel_is_reported_on_the_first_failure(
    status: str, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """No retry changes a proxy's refusal, so retrying only hid it for a minute."""
    proxy = _RefusingProxy(status)
    flushed, took, health = _export_through(proxy, monkeypatch, caplog)

    assert flushed is False
    assert took < 3, f"a refused tunnel was retried for {took:.1f}s"
    assert proxy.connects == 1
    assert health.errored == 1
    (line,) = [record.getMessage() for record in caplog.records if "proxy" in record.getMessage()]
    assert "refused" in line and status in line and "HTTPS_PROXY" in line


def test_a_proxy_that_cannot_reach_the_server_is_retried(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """A proxy's 502, 503 or 504 says the server is unreachable for now, as a direct
    connection's failure would."""
    proxy = _RefusingProxy("503 Service Unavailable")
    _, _, _ = _export_through(proxy, monkeypatch, caplog)
    assert proxy.connects > 1

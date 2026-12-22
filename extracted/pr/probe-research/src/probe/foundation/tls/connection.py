"""One stdlib HTTP(S) connection to a base URL, verified by the shared trust (`tls.ssl_context`): the service's
alert poll and its freeze sender open theirs here (G1g E8). Stdlib only, `http.client` loaded at first use."""

from __future__ import annotations

from urllib.parse import urlsplit


def get_verify_context():
    """The shared verifying context (`tls.ssl_context`, cached for the process), else the OS store's: either one
    verifies certificates and hostnames. Blocking the first time (certifi's bundle is read): a thread."""
    try:
        from probe.foundation.tls.tls import ssl_context

        return ssl_context()
    except Exception:  # noqa: BLE001 -- the OS store still verifies
        import ssl

        return ssl.create_default_context()


def open_connection(base_url: str, *, timeout: float, context=None):
    """An unopened `http.client` connection to `base_url`'s host: HTTPS with `context` (default
    `get_verify_context()`), plain HTTP only for an `http://` URL (a local test server)."""
    import http.client

    url = urlsplit(base_url)
    if url.scheme == "https":
        return http.client.HTTPSConnection(url.hostname, url.port, timeout=timeout,
                                           context=context if context is not None else get_verify_context())
    return http.client.HTTPConnection(url.hostname, url.port, timeout=timeout)

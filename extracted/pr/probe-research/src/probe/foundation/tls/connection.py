"""One stdlib HTTP(S) connection to a base URL, verified by the shared trust (`tls.ssl_context`): the service's
check-in, its live stream and its freeze sender open theirs here (G1g E8). Stdlib only, `http.client` loaded at
first use."""

from __future__ import annotations

from urllib.parse import urlsplit

from probe.foundation.tls.route import DIRECT, Route

_HTTP_PORT = 80


def get_verify_context(route: Route = DIRECT):
    """The shared verifying context (`tls.ssl_context`, cached for the process; `route.trust`'s own when it names
    one), else the OS store's: either one verifies certificates and hostnames. Blocking the first time (certifi's
    bundle is read): a thread."""
    try:
        from probe.foundation.tls.tls import ssl_context

        return ssl_context(dict(route.trust)) if route.trust else ssl_context()
    except Exception:  # noqa: BLE001 -- the OS store still verifies
        import ssl

        return ssl.create_default_context()


def open_connection(base_url: str, *, timeout: float, context=None, route: Route = DIRECT):
    """An unopened `http.client` connection to `base_url`'s host: HTTPS with `context` (default
    `get_verify_context()`), plain HTTP only for an `http://` URL (a local test server). Through `route.proxy` when
    it names one: HTTPS inside its tunnel, plain HTTP with `get_request_target`. ValueError for a proxy that is not
    plain HTTP (a SOCKS or `https://` one)."""
    import http.client

    url = urlsplit(base_url)
    host, port = url.hostname, url.port
    if route.proxy:
        proxy = urlsplit(route.proxy)
        if proxy.scheme != "http" or not proxy.hostname:
            raise ValueError("only an http:// proxy can be used")
        host, port = proxy.hostname, proxy.port or _HTTP_PORT
    if url.scheme == "https":
        connection = http.client.HTTPSConnection(host, port, timeout=timeout,
                                                 context=context if context is not None else get_verify_context(route))
        if route.proxy:
            connection.set_tunnel(url.hostname, url.port, headers=route.get_proxy_headers())
        return connection
    return http.client.HTTPConnection(host, port, timeout=timeout)


def get_request_target(base_url: str, path: str, route: Route = DIRECT) -> tuple[str, dict[str, str]]:
    """What a request line names for `path`, and the headers the proxy needs: the whole URL for plain HTTP through a
    proxy, else the path."""
    url = urlsplit(base_url)
    if not route.proxy or url.scheme == "https":
        return path, {}
    return f"{url.scheme}://{url.netloc}{path}", route.get_proxy_headers()

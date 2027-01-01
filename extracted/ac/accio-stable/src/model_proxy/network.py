"""HTTP client defaults and TCP keepalive for Model Proxy connections."""

import socket
import ssl

import certifi
import httpx2


def create_http_client(**kwargs) -> httpx2.AsyncClient:
    """Use the packaged CA bundle for Proxy-owned HTTP connections."""
    return httpx2.AsyncClient(
        verify=ssl.create_default_context(cafile=certifi.where()), trust_env=False, **kwargs,
    )


async def tcp_keepalive(event, info):
    if event != "connection.connect_tcp.complete":
        return
    sock = info["return_value"].get_extra_info("socket")
    if sock is None:
        return
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
    except OSError:
        return
    idle = getattr(socket, "TCP_KEEPIDLE", None) or getattr(socket, "TCP_KEEPALIVE", None)
    for option, value in ((idle, 30), (getattr(socket, "TCP_KEEPINTVL", None), 15),
                          (getattr(socket, "TCP_KEEPCNT", None), 4)):
        if option is not None:
            try:
                sock.setsockopt(socket.IPPROTO_TCP, option, value)
            except OSError:
                pass

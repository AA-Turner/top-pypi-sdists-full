"""Stage-21 Linux64 stubs for `http_request` and `browser_open` (no TLS/desktop launcher)."""

from __future__ import annotations

from pyfasmc.backend.emitter import AsmEmitter


def rt_http_request_sysv(em: AsmEmitter) -> None:
    # Returns "-1\nTLS/HTTP client not implemented on linux64" cleanly.
    em.blank()
    em.label("_rt_http_request")
    with em.indented():
        em.emit("lea", "rax", "[_rt_str_http_unimpl]")
        em.emit("ret")


def rt_browser_open_sysv(em: AsmEmitter) -> None:
    em.blank()
    em.label("_rt_browser_open")
    with em.indented():
        em.emit("xor", "eax", "eax")
        em.emit("ret")

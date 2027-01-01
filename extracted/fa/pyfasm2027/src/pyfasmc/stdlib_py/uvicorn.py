"""Pure-FASM compiled `uvicorn` server runner delegating directly to `FastAPI.serve`."""

from __future__ import annotations

from fastapi import FastAPI


def run(
    app: FastAPI,
    host: str = "127.0.0.1",
    port: int = 8000,
    max_requests: int = 0,
    log_level: str = "info",
) -> None:
    _lvl: str = log_level
    app.serve(host, port, max_requests)

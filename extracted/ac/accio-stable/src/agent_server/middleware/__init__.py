"""HTTP middleware and exception-handler registration."""

from fastapi import FastAPI

from agent_server.middleware.errors import register_exception_handlers
from agent_server.middleware.request_id import register_request_id_middleware


def register_middleware(app: FastAPI) -> None:
    """Install the complete Agent Server HTTP middleware stack."""
    register_request_id_middleware(app)
    register_exception_handlers(app)


__all__ = ["register_middleware"]

"""Accio Model Proxy public integration surface."""

from importlib import import_module
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from model_proxy.app import create_app
    from model_proxy.server import ModelProxyServer
    from model_proxy.types.config import ModelProxyConfig

_EXPORTS = {
    "ModelProxyConfig": "model_proxy.types.config",
    "ModelProxyServer": "model_proxy.server",
    "create_app": "model_proxy.app",
}
__all__ = ["ModelProxyConfig", "ModelProxyServer", "create_app"]


def __getattr__(name: str):
    # CLI and config imports don't need the HTTP server or protocol SDKs.
    if name not in _EXPORTS:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(_EXPORTS[name]), name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted(set(globals()).union(__all__))

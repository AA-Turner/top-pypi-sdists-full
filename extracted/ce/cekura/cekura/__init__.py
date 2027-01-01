"""
Cekura — Testing and Observability SDK for AI Agents

Install extras for additional features:
    pip install cekura[sdk]       — API client (Cekura, AsyncCekura)
    pip install cekura[cli]       — CLI commands
    pip install cekura[livekit]   — LiveKitTracer
    pip install cekura[pipecat]   — PipecatTracer
"""

__author__ = "Cekura"
__email__ = "support@cekura.ai"

try:
    from importlib.metadata import version

    __version__ = version("cekura")
except Exception:
    __version__ = "0.0.0.dev0"

__all__ = [
    "LiveKitTracer", "PipecatTracer", "Cekura", "AsyncCekura",
    "CekuraError", "APIError", "AuthenticationError", "NotFoundError", "RateLimitError", "ServerError",
    "__version__",
]


def __getattr__(name: str):
    if name == "LiveKitTracer":
        try:
            from cekura.livekit import LiveKitTracer

            return LiveKitTracer
        except ImportError:
            raise ImportError(
                "To use LiveKitTracer, install livekit-agents: pip install cekura[livekit]"
            ) from None

    if name == "PipecatTracer":
        try:
            from cekura.pipecat import PipecatTracer

            return PipecatTracer
        except ImportError as e:
            raise ImportError(
                "To use PipecatTracer, install pipecat extras: pip install cekura[pipecat]\n"
                f"Original error: {e}"
            ) from e

    if name in ("Cekura", "AsyncCekura"):
        try:
            import httpx  # noqa: F401
        except ImportError:
            raise ImportError(
                f"To use {name}, install SDK dependencies: pip install cekura[sdk]"
            ) from None
        from cekura._client import AsyncCekura, Cekura

        return Cekura if name == "Cekura" else AsyncCekura

    _EXCEPTIONS = {"CekuraError", "APIError", "AuthenticationError", "NotFoundError", "RateLimitError", "ServerError"}
    if name in _EXCEPTIONS:
        from cekura._exceptions import (
            APIError, AuthenticationError, CekuraError, NotFoundError, RateLimitError, ServerError,
        )
        return locals()[name]

    raise AttributeError(f"module 'cekura' has no attribute {name}")

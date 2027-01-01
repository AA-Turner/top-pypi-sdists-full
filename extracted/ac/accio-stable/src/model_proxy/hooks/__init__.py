"""In-process extension points for one Harness-bound Model Proxy."""

from model_proxy.hooks.disposable import Disposable
from model_proxy.hooks.request import LLMCallRequestHandler
from model_proxy.hooks.response import LLMCallResponseHandler
from model_proxy.hooks.registry import ModelProxyHooks

__all__ = (
    "Disposable",
    "LLMCallRequestHandler",
    "LLMCallResponseHandler",
    "ModelProxyHooks",
)

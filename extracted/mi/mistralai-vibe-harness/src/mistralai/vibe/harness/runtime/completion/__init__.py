"""Provider-neutral completion models, execution, aggregation, and adapters."""

from typing import TYPE_CHECKING

from .._lazy_exports import lazy_exports as _lazy_exports

if TYPE_CHECKING:
    from .config import (
        CompletionConfig,
        completion_config_type,
        parse_completion_config,
        register_completion_provider,
        serialize_completion_config,
    )
    from .extensions import (
        CompletionConfigBase,
        UnsupportedCompletionProviderError,
    )
    from .policy import DEFAULT_COMPLETION_REQUEST_POLICY, CompletionRequestPolicy
    from .provider import CallableCompletionProvider, CompletionProvider
    from .retry import RetryConfig

_EXPORTS: dict[str, tuple[str, ...]] = {
    ".config": (
        "CompletionConfig",
        "completion_config_type",
        "parse_completion_config",
        "register_completion_provider",
        "serialize_completion_config",
    ),
    ".extensions": (
        "CompletionConfigBase",
        "UnsupportedCompletionProviderError",
    ),
    ".policy": (
        "DEFAULT_COMPLETION_REQUEST_POLICY",
        "CompletionRequestPolicy",
    ),
    ".provider": (
        "CallableCompletionProvider",
        "CompletionProvider",
    ),
    ".retry": ("RetryConfig",),
}

__all__ = [
    "DEFAULT_COMPLETION_REQUEST_POLICY",
    "CallableCompletionProvider",
    "CompletionConfig",
    "CompletionConfigBase",
    "CompletionProvider",
    "CompletionRequestPolicy",
    "UnsupportedCompletionProviderError",
    "RetryConfig",
    "completion_config_type",
    "parse_completion_config",
    "register_completion_provider",
    "serialize_completion_config",
]

# A module `__getattr__` makes type checkers accept any imported name, so they do not see it.
if not TYPE_CHECKING:
    __getattr__, __dir__ = _lazy_exports(__name__, _EXPORTS, globals())
    del TYPE_CHECKING, _lazy_exports

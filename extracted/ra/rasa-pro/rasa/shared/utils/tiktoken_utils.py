from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Optional, Sequence

import structlog
import tiktoken

O200K_BASE_ENCODING = "o200k_base"

MODEL_PREFIX_TO_ENCODING_ALIASES = {
    "gpt-6-": O200K_BASE_ENCODING,
    "gpt-6.1-": O200K_BASE_ENCODING,
    "gpt-5.1-": O200K_BASE_ENCODING,
    "gpt-5.2-": O200K_BASE_ENCODING,
    "gpt-5-mini-": O200K_BASE_ENCODING,
    "gpt-5-nano-": O200K_BASE_ENCODING,
}

MODEL_TO_ENCODING_ALIASES = {
    "gpt-6-luna": O200K_BASE_ENCODING,
    "gpt-6-sol": O200K_BASE_ENCODING,
    "gpt-6-astra": O200K_BASE_ENCODING,
    "gpt-6.1-sol": O200K_BASE_ENCODING,
    "gpt-5.1": O200K_BASE_ENCODING,
    "gpt-5.2": O200K_BASE_ENCODING,
    "gpt-5-mini": O200K_BASE_ENCODING,
    "gpt-5-nano": O200K_BASE_ENCODING,
}

structlogger = structlog.get_logger()


def register_tiktoken_model_aliases() -> None:
    """Register runtime model aliases for tiktoken model resolution."""
    import tiktoken.model

    for model_prefix, encoding in MODEL_PREFIX_TO_ENCODING_ALIASES.items():
        tiktoken.model.MODEL_PREFIX_TO_ENCODING.setdefault(model_prefix, encoding)

    for model, encoding in MODEL_TO_ENCODING_ALIASES.items():
        tiktoken.model.MODEL_TO_ENCODING.setdefault(model, encoding)


@dataclass(frozen=True)
class TiktokenEncoder:
    """An encode callable and the tiktoken encoding it uses."""

    encode: Callable[[str], Sequence[Any]]
    encoding_name: Optional[str]
    """Name of the tiktoken encoding, or ``None`` for the whitespace split
    used when no tiktoken encoding could be loaded."""


def resolve_tiktoken_encode(
    model_name: str, fallback_encoding: str = "cl100k_base"
) -> Callable[[str], Sequence[Any]]:
    """Return a resilient encode callable for the given model name."""
    return resolve_tiktoken_encoder(model_name, fallback_encoding).encode


def resolve_tiktoken_encoder(
    model_name: str, fallback_encoding: str = "cl100k_base"
) -> TiktokenEncoder:
    """Return a resilient encoder for the model, with the encoding it resolved to.

    Falls back to *fallback_encoding* when the model's encoding cannot be
    resolved, and to a whitespace split when that fails too. A fallback can be
    temporary (tiktoken downloads encodings on first use), so the result names
    the encoding that was actually loaded. Callers that keep token counts must
    key them on it instead of on the model name.

    Args:
        model_name: Model whose tokenizer to use.
        fallback_encoding: tiktoken encoding to use for an unknown model.

    Returns:
        The encode callable and the name of its encoding, or ``None`` as the
        name for the whitespace split.
    """
    register_tiktoken_model_aliases()

    if not model_name.strip():
        return _fallback_encode(fallback_encoding)

    try:
        return _encoder_for(tiktoken.encoding_for_model(model_name))
    except KeyError:
        structlogger.debug(
            "tiktoken_utils.resolve_tiktoken_encode.unknown_model",
            model_name=model_name,
            fallback_encoding=fallback_encoding,
        )
    except Exception as exc:
        structlogger.warning(
            "tiktoken_utils.resolve_tiktoken_encode.error",
            event_info=(
                f"Failed to resolve tokenizer for model '{model_name}', "
                f"using '{fallback_encoding}' encoding as fallback."
            ),
            error=repr(exc),
        )

    return _fallback_encode(fallback_encoding)


def _fallback_encode(fallback_encoding: str) -> TiktokenEncoder:
    try:
        return _encoder_for(tiktoken.get_encoding(fallback_encoding))
    except Exception:
        return TiktokenEncoder(encode=lambda value: value.split(), encoding_name=None)


def _encoder_for(encoding: tiktoken.Encoding) -> TiktokenEncoder:
    return TiktokenEncoder(encode=encoding.encode, encoding_name=encoding.name)

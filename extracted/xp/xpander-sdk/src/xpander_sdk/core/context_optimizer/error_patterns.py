"""Provider-error classification for context-window overflows.

Used by Layer 2 to decide whether to fall through to the chunked map-reduce
path and to extract the provider-reported max-input-tokens hint so chunks
are sized to the provider's actual ceiling on the next attempt.
"""

import re
from typing import Iterator, List, Optional

# Regex patterns that signal the LLM rejected the prompt because it exceeded
# the model context window. Covers Anthropic, OpenAI, vLLM / OpenAI-compat,
# Bedrock Claude, and Gemini. Matched against every message on the cause chain.
_CONTEXT_OVERFLOW_PATTERNS = [
    re.compile(r"prompt is too long", re.IGNORECASE),
    re.compile(r"context_length_exceeded", re.IGNORECASE),
    re.compile(r"maximum context length", re.IGNORECASE),
    re.compile(r"input length exceeds the context length", re.IGNORECASE),
    re.compile(r"input is too long for requested model", re.IGNORECASE),
    re.compile(r"input_length and max_tokens exceed context limit", re.IGNORECASE),
    re.compile(r"model's context length is only", re.IGNORECASE),
    re.compile(r"request_too_large", re.IGNORECASE),
    # Gemini: "The input token count exceeds the maximum number of tokens allowed 1048576."
    re.compile(
        r"input token count .*exceeds the maximum number of tokens allowed",
        re.IGNORECASE,
    ),
]

# Patterns that extract the provider-reported maximum input tokens from the
# error message. Order matters: first match wins.
_MAX_TOKEN_PATTERNS = [
    # Anthropic: "prompt is too long: 6432565 tokens > 1000000 maximum"
    re.compile(r">\s*(\d{3,})\s*maximum", re.IGNORECASE),
    # Anthropic Bedrock: "input_length and max_tokens exceed context limit: A+B > 2000000"
    re.compile(r"context\s+limit[:\s]+[^>]*>\s*(\d{3,})", re.IGNORECASE),
    # OpenAI: "This model's maximum context length is 16385 tokens"
    re.compile(r"maximum context length is\s*(\d{3,})\s*tokens?", re.IGNORECASE),
    # vLLM-style: "model's context length is only 131072 tokens"
    re.compile(r"context length is only\s*(\d{3,})\s*tokens?", re.IGNORECASE),
    # Gemini: "exceeds the maximum number of tokens allowed 1048576"
    re.compile(r"tokens allowed\s*\(?(\d{3,})", re.IGNORECASE),
]

# agno's Gemini adapter formats the uncalled ``e.response.text``; the real message lives on the cause.
_OPAQUE_ERROR_MARKERS = (
    "<bound method",
    "<clientresponse",
    "cimultidictproxy",
    "<google.genai._api_client.httpresponse object",
)
_ERROR_CAUSE_DEPTH = 5


def _is_opaque_error_text(text: str) -> bool:
    lowered = text.lower()
    return any(marker in lowered for marker in _OPAQUE_ERROR_MARKERS)


def _error_chain(exc: BaseException) -> Iterator[BaseException]:
    """Yield *exc* and its explicit cause chain, bounded and cycle-safe."""
    seen: set = set()
    current: Optional[BaseException] = exc
    while current is not None and len(seen) < _ERROR_CAUSE_DEPTH:
        if id(current) in seen:
            return
        seen.add(id(current))
        yield current
        current = current.__cause__


def _error_texts(exc: BaseException) -> List[str]:
    """Every readable message along *exc*'s cause chain, outermost first."""
    texts: List[str] = []
    for item in _error_chain(exc):
        try:
            message = getattr(item, "message", None)
        except Exception:
            message = None
        for candidate in (message, item):
            try:
                text = str(candidate) if candidate is not None else ""
            except Exception:
                continue
            if text and text not in texts:
                texts.append(text)
    return texts


def readable_error_message(exc: BaseException) -> str:
    """The first provider message in *exc*'s cause chain that is text, not an object repr."""
    for text in _error_texts(exc):
        if not _is_opaque_error_text(text):
            return text
    try:
        return str(exc)
    except Exception:
        return type(exc).__name__


def _is_context_overflow_error(exc: BaseException) -> bool:
    """Return True when *exc* looks like a provider context-window overflow."""
    for text in _error_texts(exc):
        for pat in _CONTEXT_OVERFLOW_PATTERNS:
            if pat.search(text):
                return True
    return False


def _parse_provider_max_tokens(exc: BaseException) -> Optional[int]:
    """Extract the provider-reported max input tokens from *exc*, if present."""
    for text in _error_texts(exc):
        for pat in _MAX_TOKEN_PATTERNS:
            m = pat.search(text)
            if m:
                try:
                    return int(m.group(1))
                except Exception:
                    continue
    return None

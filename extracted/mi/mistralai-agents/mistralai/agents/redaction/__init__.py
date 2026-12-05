"""Redaction policies for ``agents.Agent(redaction=...)``."""

from mistralai.agents import _silence

# Direct submodule imports bypass the parent package's lazy `__getattr__`, so they import through
# `sdk_imports()` here too, as `mistralai.agents.pattern` does.
with _silence.sdk_imports():
    from mistralai.observability.otel import (
        CARD_NUMBER_PATTERN,
        DEFAULT_PII_SECRET_PATTERNS,
        DEFAULT_REDACTED_VALUE,
        DEFAULT_SAFE_ATTRIBUTE_KEYS,
        DEFAULT_SENSITIVE_ATTRIBUTE_FRAGMENTS,
        DEFAULT_SENSITIVE_ATTRIBUTE_KEYS,
        DEFAULT_TOKEN_PATTERNS,
        EMAIL_PATTERN,
        IPV4_PATTERN,
        AttributeMaskCallback,
        AttributeRedactionPolicy,
        CallbackRedactionPolicy,
        RegexRedactionPolicy,
    )
    from mistralai.vibe_agents.sdk.authoring.redaction import Redaction, RedactionPolicy

__all__ = [
    "CARD_NUMBER_PATTERN",
    "DEFAULT_PII_SECRET_PATTERNS",
    "DEFAULT_REDACTED_VALUE",
    "DEFAULT_SAFE_ATTRIBUTE_KEYS",
    "DEFAULT_SENSITIVE_ATTRIBUTE_FRAGMENTS",
    "DEFAULT_SENSITIVE_ATTRIBUTE_KEYS",
    "DEFAULT_TOKEN_PATTERNS",
    "EMAIL_PATTERN",
    "IPV4_PATTERN",
    "AttributeMaskCallback",
    "AttributeRedactionPolicy",
    "CallbackRedactionPolicy",
    "Redaction",
    "RedactionPolicy",
    "RegexRedactionPolicy",
]

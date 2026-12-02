"""Input sanitization for LLM context."""

from __future__ import annotations

import re

# Maximum input length (characters) to prevent context stuffing
MAX_INPUT_LENGTH = 32_000


def sanitize_input(text: str, max_length: int = MAX_INPUT_LENGTH) -> str:
    """Sanitize user input before including in LLM context.

    - Strip null bytes
    - Truncate to max_length
    - Normalize excessive whitespace
    """
    # Remove null bytes
    text = text.replace("\x00", "")

    # Truncate
    if len(text) > max_length:
        text = text[:max_length]

    # Collapse runs of whitespace (preserve single newlines)
    text = re.sub(r"[^\S\n]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


# NOTE: `sanitize_for_log()` was deleted 2026-07-15. Its docstring promised
# "no PII leaking"; it stripped newlines and truncated to 200 chars — nothing
# about PII. It had zero production call sites, so the docstring's only
# possible effect was to mislead a future caller into trusting it. Dead code
# that overstates its guarantee is worse than no code at all.
# The real scrubber is `infra/pii_redaction.py`, wired at the persistence
# boundary of all three log sinks. Use that.

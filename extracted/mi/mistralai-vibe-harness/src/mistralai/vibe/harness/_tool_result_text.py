"""The text a model reads for a tool result that has structured content and no content blocks.

It is internal to the hosts of this package, and no package exports it. Each host may pin
another release of this package, so its names change only in ways that keep the callers of
earlier releases working.

It imports only the standard library: a host that loads it at start pays nothing for it.
"""

import json

__all__ = ["structured_content_text"]


def structured_content_text(structured: object) -> str:
    """``structured_content`` as the model reads it when a tool result has no content blocks.

    A string as is, any other value as compact JSON, as the Harness Core writes it. A host that
    adds a block to such a result writes this text first, or the model would read the block
    instead of the result.
    """

    if isinstance(structured, str):
        return structured
    return json.dumps(structured, ensure_ascii=False, separators=(",", ":"))

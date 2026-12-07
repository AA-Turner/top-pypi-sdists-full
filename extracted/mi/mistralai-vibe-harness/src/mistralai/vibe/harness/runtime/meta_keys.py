"""The ``_meta`` namespaces the Runtime owns on content blocks."""

from typing import Final

RUNTIME_META_KEY_PREFIX: Final = "mistralai.vibe.harness/"
"""The prefix of the Runtime's own block ``_meta`` keys, save the source image key."""
AGENTS_META_KEY_PREFIX: Final = "ai.mistral.agents/"
"""The prefix of the source image key, ``ai.mistral.agents/source``."""
RUNTIME_META_KEY_PREFIXES: Final = (AGENTS_META_KEY_PREFIX, RUNTIME_META_KEY_PREFIX)
"""Block ``_meta`` prefixes the Runtime owns; Session content never shows them, and a
client or MCP server cannot set them. ``ai.mistral.agents/source`` names a source image."""

__all__ = ["AGENTS_META_KEY_PREFIX", "RUNTIME_META_KEY_PREFIX", "RUNTIME_META_KEY_PREFIXES"]

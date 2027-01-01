"""Connection defaults and payload keys for the v1 Qdrant store."""

from __future__ import annotations

from rasa.api.knowledge.v1.constants import DEFAULT_SEARCH_TIMEOUT_SECONDS

DEFAULT_CONTENT_PAYLOAD_KEY = "text"
DEFAULT_METADATA_PAYLOAD_KEY = "metadata"
DEFAULT_SEARCH_K = 4
DEFAULT_PORT = 6333
DEFAULT_GRPC_PORT = 6334
DEFAULT_PREFER_GRPC = False
# ``AsyncQdrantClient`` accepts only a whole number of seconds.
DEFAULT_TIMEOUT = int(DEFAULT_SEARCH_TIMEOUT_SECONDS)

# Keys ``QdrantStore.connect`` reads from ``KnowledgeStoreSettings.params``.
# Train rejects anything else on a ``qdrant`` entry. A test checks this set
# against the ``params.get`` calls in ``connect``.
QDRANT_CONNECT_PARAM_KEYS = frozenset(
    {
        "api_key",
        "collection",
        "content_payload_key",
        "grpc_port",
        "host",
        "https",
        "location",
        "metadata_payload_key",
        "path",
        "port",
        "prefer_grpc",
        "prefix",
        "timeout",
        "url",
        "vector_name",
    }
)

# Without these a Mantle ``qdrant`` entry is skipped at model load, before a
# client opens against the default host.
QDRANT_REQUIRED_CONNECT_PARAM_KEYS = frozenset({"collection"})

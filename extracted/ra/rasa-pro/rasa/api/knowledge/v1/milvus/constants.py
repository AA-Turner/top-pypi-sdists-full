"""Search defaults and field names for the v1 Milvus store."""

from __future__ import annotations

DEFAULT_SEARCH_K = 4
# Fallback when the collection index does not advertise a metric.
DEFAULT_METRIC_TYPE = "L2"
# Metrics where a higher score means a better match (similarity). Every other
# metric (L2, HAMMING, JACCARD, ...) is a distance where lower is better.
SIMILARITY_METRIC_TYPES = frozenset({"IP", "COSINE"})
CONTENT_FIELD = "text"
VECTOR_FIELD = "vector"
METADATA_FIELD = "metadata"
DISTANCE_FIELD = "distance"
ENTITY_FIELD = "entity"

# Keys ``MilvusStore.connect`` reads from ``KnowledgeStoreSettings.params``.
# Train rejects anything else on a ``milvus`` entry. A test checks this set
# against the ``params.get`` calls in ``connect``.
MILVUS_CONNECT_PARAM_KEYS = frozenset(
    {
        "collection",
        "db_name",
        "host",
        "password",
        "port",
        "timeout",
        "token",
        "uri",
        "user",
    }
)

# Without these a Mantle ``milvus`` entry is skipped at model load, before the
# client connects.
MILVUS_REQUIRED_CONNECT_PARAM_KEYS = frozenset({"collection"})

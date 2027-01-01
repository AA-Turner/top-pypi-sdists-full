"""File names, search defaults, and error text for the v1 FAISS store."""

from __future__ import annotations

INDEX_FAISS_FILENAME = "index.faiss"
STORE_JSON_FILENAME = "store.json"
LEGACY_PICKLE_FILENAME = "index.pkl"
STORE_JSON_VERSION = 1

DISTANCE_METRIC_INNER_PRODUCT = "inner_product"
DISTANCE_METRIC_L2 = "l2"
DEFAULT_SEARCH_K = 4
EMBEDDING_BATCH_SIZE = 50
DEFAULT_CHUNK_SIZE = 1000
DEFAULT_CHUNK_OVERLAP = 20
BYTES_PER_GIBIBYTE = 1024 * 1024 * 1024
LARGE_DOCUMENT_WARNING_GIBIBYTES = 2

LEGACY_RETRAIN_ERROR_MESSAGE = (
    "Cannot load this model: it contains a legacy LangChain-serialized FAISS "
    f"index ('{LEGACY_PICKLE_FILENAME}'), which is no longer supported. "
    "Retrain the model with the current version of Rasa Pro before running it "
    "again (for Enterprise Search, also re-ingest your documents)."
)

MISSING_INDEX_ERROR_MESSAGE = (
    "No Enterprise Search FAISS index was found at '{path}'. Expected "
    f"'{STORE_JSON_FILENAME}' (and '{INDEX_FAISS_FILENAME}') under "
    f"'documents_faiss/'. The model may not have been trained with Enterprise "
    "Search enabled, or the index was not persisted. Please retrain the model "
    "(and re-ingest documents) to use semantic search."
)

# ``connect`` loads an existing index from this path. Train rejects any
# other connection key on a ``faiss`` entry.
FAISS_CONNECT_PARAM_KEYS: frozenset[str] = frozenset({"index_path"})

# Without these a Mantle ``faiss`` entry is skipped at model load: the store
# would connect empty and fail every search.
FAISS_REQUIRED_CONNECT_PARAM_KEYS: frozenset[str] = frozenset({"index_path"})

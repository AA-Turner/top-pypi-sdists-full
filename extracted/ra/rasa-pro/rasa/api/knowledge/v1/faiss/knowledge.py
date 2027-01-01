"""Version 1 in-model FAISS store.

This module freezes the complete v1 FAISS behavior, including construction,
indexing, persistence, ingestion, and search. Later API versions must copy or
explicitly adapt this implementation when any of those contracts change.
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any, Dict, List, Self, Tuple

import faiss
import numpy as np
import structlog
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from rasa.api.knowledge.v1.base import KnowledgeStore
from rasa.api.knowledge.v1.exceptions import KnowledgeStoreError
from rasa.api.knowledge.v1.faiss.constants import (
    BYTES_PER_GIBIBYTE,
    DEFAULT_CHUNK_OVERLAP,
    DEFAULT_CHUNK_SIZE,
    DEFAULT_SEARCH_K,
    DISTANCE_METRIC_INNER_PRODUCT,
    DISTANCE_METRIC_L2,
    EMBEDDING_BATCH_SIZE,
    INDEX_FAISS_FILENAME,
    LARGE_DOCUMENT_WARNING_GIBIBYTES,
    LEGACY_PICKLE_FILENAME,
    LEGACY_RETRAIN_ERROR_MESSAGE,
    STORE_JSON_FILENAME,
    STORE_JSON_VERSION,
)
from rasa.api.knowledge.v1.faiss.exceptions import (
    LegacyFaissModelError,
    MissingFaissIndexError,
)
from rasa.api.knowledge.v1.types import (
    KnowledgeStoreSettings,
    SearchRequest,
    SearchResultList,
)
from rasa.core.information_retrieval.ingestion.faq_parser import _format_faq_documents
from rasa.core.information_retrieval.ingestion.text_splitter import (
    RecursiveCharacterTextSplitter,
)
from rasa.core.information_retrieval.models import Document
from rasa.shared.exceptions import RasaException
from rasa.shared.providers.embedding.embedding_utils import (
    aembed_query,
    embed_documents,
    embed_query,
)

logger = structlog.get_logger()


class _StoredDocument(BaseModel):
    """One document object inside ``store.json``."""

    model_config = ConfigDict(extra="ignore")

    text: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class _FaissStorePayload(BaseModel):
    """On-disk ``store.json`` body.

    Field names and defaults match indexes CALM already writes. Unknown keys
    are ignored so those files still load.
    """

    model_config = ConfigDict(extra="ignore")

    version: int | None = None
    distance_metric: str = DISTANCE_METRIC_L2
    normalize_l2: bool = False
    documents: dict[str, _StoredDocument] = Field(default_factory=dict)
    index_to_docstore_id: dict[str, str] = Field(default_factory=dict)


class FAISSStore(KnowledgeStore):
    """Version 1 in-model FAISS implementation."""

    embeddings: Any

    def __init__(
        self,
        embeddings: Any,
        index_path: str | None = None,
        docs_folder: str | None = None,
        create_index: bool = False,
        parse_as_faq_pairs: bool = False,
        *,
        distance_metric: str = DISTANCE_METRIC_L2,
        normalize_l2: bool = False,
        search_k: int = DEFAULT_SEARCH_K,
    ) -> None:
        super().__init__(embeddings)
        self.distance_metric = distance_metric
        self.normalize_l2 = normalize_l2
        self.search_k = search_k
        self.chunk_size = DEFAULT_CHUNK_SIZE
        self.chunk_overlap = DEFAULT_CHUNK_OVERLAP
        self.parse_as_faq_pairs = parse_as_faq_pairs
        self._index: Any | None = None
        self.documents: Dict[str, Document] = {}
        self.index_to_docstore_id: Dict[int, str] = {}

        if index_path is None:
            return

        folder = Path(index_path) / "documents_faiss"
        if create_index:
            logger.info(
                "information_retrieval.faiss_store.create_index",
                path=folder.absolute(),
            )
            self._build_enterprise_index(docs_folder)
            self.save(folder)
        else:
            self._load_persisted_index(index_path)

    @classmethod
    def from_texts(
        cls,
        texts: List[str],
        embeddings: Any,
        metadatas: List[dict] | None = None,
        *,
        distance_metric: str = DISTANCE_METRIC_L2,
        normalize_l2: bool = False,
    ) -> Self:
        store = cls(
            embeddings,
            distance_metric=distance_metric,
            normalize_l2=normalize_l2,
        )
        store.add_texts(texts, metadatas=metadatas)
        return store

    @classmethod
    def from_documents(
        cls,
        documents: List[Document],
        embeddings: Any,
        *,
        distance_metric: str = DISTANCE_METRIC_L2,
        normalize_l2: bool = False,
    ) -> Self:
        return cls.from_texts(
            [doc.text for doc in documents],
            embeddings,
            metadatas=[doc.metadata for doc in documents],
            distance_metric=distance_metric,
            normalize_l2=normalize_l2,
        )

    def add_texts(
        self, texts: List[str], metadatas: List[dict] | None = None
    ) -> List[str]:
        if not texts:
            return []
        metadatas = metadatas or [{} for _ in texts]
        vectors = embed_documents(self.embeddings, list(texts))
        return self._add_embeddings(list(texts), vectors, metadatas)

    def similarity_search_with_score_by_vector(
        self, embedding: List[float], k: int = DEFAULT_SEARCH_K
    ) -> List[Tuple[Document, float]]:
        return self._search_by_vector(embedding, k)

    def similarity_search_by_vector(
        self, embedding: List[float], k: int = DEFAULT_SEARCH_K
    ) -> List[Document]:
        return [doc for doc, _ in self._search_by_vector(embedding, k)]

    def similarity_search(
        self, query: str, k: int = DEFAULT_SEARCH_K
    ) -> List[Document]:
        embedding = embed_query(self.embeddings, query)
        return [doc for doc, _ in self._search_by_vector(embedding, k)]

    async def asimilarity_search_with_score(
        self, query: str, k: int = DEFAULT_SEARCH_K
    ) -> List[Tuple[Document, float]]:
        embedding = await aembed_query(self.embeddings, query)
        return self._search_by_vector(embedding, k)

    def save(self, path: str | Path) -> None:
        folder = Path(path)
        folder.mkdir(parents=True, exist_ok=True)

        if self._index is not None:
            faiss.write_index(self._index, str(folder / INDEX_FAISS_FILENAME))

        payload = _FaissStorePayload(
            version=STORE_JSON_VERSION,
            distance_metric=self.distance_metric,
            normalize_l2=self.normalize_l2,
            documents={
                doc_id: _StoredDocument(text=doc.text, metadata=dict(doc.metadata))
                for doc_id, doc in self.documents.items()
            },
            index_to_docstore_id={
                str(row): doc_id for row, doc_id in self.index_to_docstore_id.items()
            },
        )
        (folder / STORE_JSON_FILENAME).write_text(
            json.dumps(payload.model_dump(), ensure_ascii=False),
            encoding="utf-8",
        )

    @classmethod
    def load_native(cls, path: str | Path, embeddings: Any) -> Self:
        folder = Path(path)
        store_json_path = folder / STORE_JSON_FILENAME
        index_path = folder / INDEX_FAISS_FILENAME

        if not store_json_path.exists():
            raise FileNotFoundError(f"No '{STORE_JSON_FILENAME}' found at '{folder}'.")
        if not index_path.exists():
            raise FileNotFoundError(
                f"Found '{STORE_JSON_FILENAME}' but no '{INDEX_FAISS_FILENAME}' "
                f"at '{folder}'. The FAISS index binary is missing."
            )

        raw = json.loads(store_json_path.read_text(encoding="utf-8"))
        try:
            payload = _FaissStorePayload.model_validate(raw)
        except ValidationError as exc:
            raise RasaException(
                f"Could not read '{STORE_JSON_FILENAME}' at '{folder}'."
            ) from exc
        if payload.version != STORE_JSON_VERSION:
            raise RasaException(
                f"Unsupported '{STORE_JSON_FILENAME}' version: {payload.version}. "
                f"This build of Rasa supports version {STORE_JSON_VERSION}. Please "
                "retrain the model."
            )

        store = cls(
            embeddings,
            distance_metric=payload.distance_metric,
            normalize_l2=payload.normalize_l2,
        )
        store._index = faiss.read_index(str(index_path))
        store.documents = {
            doc_id: Document(text=doc.text, metadata=dict(doc.metadata))
            for doc_id, doc in payload.documents.items()
        }
        store.index_to_docstore_id = {
            int(row): doc_id for row, doc_id in payload.index_to_docstore_id.items()
        }
        return store

    @staticmethod
    def load_documents(docs_folder: str) -> List[Document]:
        folder = Path(docs_folder)
        logger.info(
            "information_retrieval.faiss_store.load_documents",
            docs_folder=folder.absolute(),
        )
        documents: List[Document] = []
        for file_path in sorted(folder.glob("**/*.txt")):
            if file_path.is_file():
                documents.append(
                    Document(
                        text=file_path.read_text(encoding="utf-8"),
                        metadata={"source": str(file_path)},
                    )
                )
        return documents

    def connect(self, settings: KnowledgeStoreSettings) -> None:
        """Load an existing index when ``params["index_path"]`` is set.

        No path is a no-op: CALM's in-model store loads its index in
        ``__init__`` and connects with no settings. A path that has no
        ``documents_faiss`` index raises.
        """
        index_path = settings.params.get("index_path")
        if index_path is None or index_path == "":
            return
        if not isinstance(index_path, str):
            raise KnowledgeStoreError()
        self._load_persisted_index(index_path)

    def _load_persisted_index(self, index_path: str) -> None:
        """Load ``<index_path>/documents_faiss`` the way construction does."""
        folder = Path(index_path) / "documents_faiss"
        logger.info(
            "information_retrieval.faiss_store.load_index",
            path=folder.absolute(),
        )
        if (folder / STORE_JSON_FILENAME).exists():
            self._adopt_index_state(type(self).load_native(folder, self.embeddings))
            return
        if (folder / LEGACY_PICKLE_FILENAME).exists():
            logger.error(
                "information_retrieval.faiss_store.legacy_model_detected",
                path=str(folder),
                event_info=LEGACY_RETRAIN_ERROR_MESSAGE,
            )
            raise LegacyFaissModelError()
        logger.error(
            "information_retrieval.faiss_store.missing_index",
            path=str(folder),
        )
        raise MissingFaissIndexError(folder)

    async def search(self, request: SearchRequest) -> SearchResultList:
        """Search for documents matching ``request``."""
        query = request.query
        if self._index is None:
            raise KnowledgeStoreError()
        try:
            # ``threshold`` is intentionally ignored for in-model FAISS (R6).
            results = await self.asimilarity_search_with_score(query, k=self.search_k)
            documents = [doc for doc, _ in results]
        except Exception as exc:
            raise KnowledgeStoreError from exc

        return SearchResultList.from_document_list(documents)

    def _adopt_index_state(self, other: FAISSStore) -> None:
        self._index = other._index
        self.documents = other.documents
        self.index_to_docstore_id = other.index_to_docstore_id
        self.distance_metric = other.distance_metric
        self.normalize_l2 = other.normalize_l2

    def _new_faiss_index(self, dimension: int):  # type: ignore[no-untyped-def]
        if self.distance_metric == DISTANCE_METRIC_INNER_PRODUCT:
            return faiss.IndexFlatIP(dimension)
        return faiss.IndexFlatL2(dimension)

    def _prepare_vectors(self, embeddings: List[List[float]]) -> np.ndarray:
        vectors = np.array(embeddings, dtype=np.float32)
        if vectors.ndim == 1:
            vectors = vectors.reshape(1, -1)
        if self.normalize_l2:
            vectors = np.ascontiguousarray(vectors)
            faiss.normalize_L2(vectors)
        return vectors

    def _add_embeddings(
        self,
        texts: List[str],
        embeddings: List[List[float]],
        metadatas: List[dict],
    ) -> List[str]:
        vectors = self._prepare_vectors(embeddings)
        if self._index is None:
            self._index = self._new_faiss_index(vectors.shape[1])

        starting_row = self._index.ntotal
        self._index.add(vectors)

        ids: List[str] = []
        for offset, (text, metadata) in enumerate(zip(texts, metadatas)):
            doc_id = str(uuid.uuid4())
            self.documents[doc_id] = Document(text=text, metadata=metadata or {})
            self.index_to_docstore_id[starting_row + offset] = doc_id
            ids.append(doc_id)
        return ids

    def _search_by_vector(
        self, embedding: List[float], k: int
    ) -> List[Tuple[Document, float]]:
        if self._index is None or self._index.ntotal == 0:
            return []
        vectors = self._prepare_vectors([embedding])
        scores, indices = self._index.search(vectors, k)
        results: List[Tuple[Document, float]] = []
        for score, row in zip(scores[0], indices[0]):
            if row == -1:
                continue
            doc_id = self.index_to_docstore_id.get(int(row))
            if doc_id is not None:
                results.append((self.documents[doc_id], float(score)))
        return results

    def _build_enterprise_index(self, docs_folder: str | None) -> None:
        if not docs_folder:
            raise ValueError("parameter `docs_folder` needs to be specified")

        documents = self.load_documents(docs_folder)
        if not self.parse_as_faq_pairs:
            splitter = RecursiveCharacterTextSplitter(
                chunk_size=self.chunk_size,
                chunk_overlap=self.chunk_overlap,
                length_function=len,
            )
            parsed_documents = splitter.split_documents(documents)
        else:
            parsed_documents = _format_faq_documents(documents)

        logger.info(
            "information_retrieval.faiss_store._create_document_index",
            len_chunks=len(parsed_documents),
        )
        if not parsed_documents:
            raise ValueError(f"No documents found at '{docs_folder}'.")

        texts = [document.text for document in parsed_documents]
        metadatas = [document.metadata for document in parsed_documents]
        total_size_bytes = sum(len(text.encode("utf-8")) for text in texts)
        if total_size_bytes > LARGE_DOCUMENT_WARNING_GIBIBYTES * BYTES_PER_GIBIBYTE:
            logger.warning(
                "information_retrieval.faiss_store.large_document_size",
                message=(
                    "Document size exceeds "
                    f"{LARGE_DOCUMENT_WARNING_GIBIBYTES}GB. FAISS in-memory "
                    "vector store performance may degrade significantly with "
                    "large datasets. Consider using a dedicated vector database "
                    "for better performance."
                ),
                total_size_gb=round(total_size_bytes / BYTES_PER_GIBIBYTE, 2),
            )

        total_batches = (len(texts) + EMBEDDING_BATCH_SIZE - 1) // EMBEDDING_BATCH_SIZE
        for batch_index, start in enumerate(
            range(0, len(texts), EMBEDDING_BATCH_SIZE), start=1
        ):
            logger.info(
                "information_retrieval.faiss_store._create_document_index"
                ".embedding_batch",
                batch=batch_index,
                total_batches=total_batches,
            )
            self.add_texts(
                texts[start : start + EMBEDDING_BATCH_SIZE],
                metadatas=metadatas[start : start + EMBEDDING_BATCH_SIZE],
            )

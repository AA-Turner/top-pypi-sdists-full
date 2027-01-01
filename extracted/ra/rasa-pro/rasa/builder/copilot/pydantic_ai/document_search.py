"""Copilot v2's documentation-search tool: local retrieval core + registration."""

import functools
from typing import List, Optional

import structlog
from pydantic import BaseModel, Field
from pydantic_ai import Agent, RunContext

from rasa.builder import config
from rasa.builder.copilot.constants import TOOL_SEARCH_RASA_DOCUMENTATION
from rasa.builder.copilot.pydantic_ai.run_context import CopilotRunContext
from rasa.builder.document_retrieval.base import BaseRetriever, RetrievalStatus
from rasa.builder.document_retrieval.local.config import (
    EmbedConfig,
    LocalRetrievalConfig,
)
from rasa.builder.document_retrieval.local.embedding import Embedder, build_embedder
from rasa.builder.document_retrieval.local.retrieval import (
    LocalDocumentRetrieval,
)
from rasa.builder.document_retrieval.mintlify import MANTLE_DOCS_SITE
from rasa.builder.telemetry.langfuse_integration.langfuse_compat import observe
from rasa.shared.engine_version import MANTLE_ENGINE_VERSION
from rasa.tracing.langfuse_telemetry import mark_current_observation_failed

structlogger = structlog.get_logger()

# What the tool tells the model on a project that isn't a Mantle agent. Only the
# Mantle docs index ships, so there is nothing to search for any other engine.
DOCS_SEARCH_MANTLE_ONLY_ERROR = (
    "Documentation search covers Mantle agents only, and this project is not a "
    "Mantle agent. Answer without searching the documentation."
)


class DocumentSearchDocument(BaseModel):
    """A single retrieved documentation passage with provenance."""

    index: int
    title: str
    url: str
    content: str


class DocumentSearchToolResponse(BaseModel):
    """Structured response for the ``search_rasa_documentation`` tool."""

    documents: List[DocumentSearchDocument] = Field(default_factory=list)
    error: Optional[str] = None


# Read-only, built once and reused for the whole service session: the Mantle
# docs retriever and its query embedder (a ~130 MB model). main.py builds the
# retriever at server startup, so no request has to build the index; the cached
# getters still build on first use for runs without the Sanic server. They run
# on the event-loop thread with no await inside, so the caches need no lock.


def _local_config() -> LocalRetrievalConfig:
    """Return the config the serving retriever searches with."""
    return LocalRetrievalConfig(
        index_cache_dir=config.LOCAL_INDEX_CACHE_DIR,
        embedder=EmbedConfig(embed_cache_dir=config.LOCAL_EMBED_CACHE_DIR),
    )


@functools.cache
def _get_embedder() -> Embedder:
    """Return the query embedder, building it on first use."""
    return build_embedder(_local_config().embedder)


def _build_retriever(
    artifact_path: Optional[str], setting: str, corpus: str
) -> BaseRetriever:
    """Construct a retriever for ``corpus`` by ingesting its prebuilt parquet vectors.

    Pull-and-serve: the vectors are built off the serving path (CI) and ingested
    directly here, with no corpus load and no embedding at deploy time. The
    retriever uses the shared embedder, built from the same config it searches
    with.

    Args:
        artifact_path: Path to the corpus's parquet vector artifact.
        setting: Name of the builder setting holding ``artifact_path``, for the
            error message.
        corpus: Name of the corpus; each corpus is cached in its own folder.

    Raises:
        ValueError: If ``artifact_path`` is not set.
    """
    if not artifact_path:
        raise ValueError(
            f"Document retrieval for {corpus} requires {setting} (a prebuilt "
            "parquet vector artifact) to be set."
        )
    return LocalDocumentRetrieval.from_artifact(
        _local_config(), artifact_path, corpus=corpus, embedder=_get_embedder()
    )


@functools.cache
def get_retriever() -> BaseRetriever:
    """Return the Mantle docs retriever, building it on first use.

    The builder server calls it once at startup, so no request has to build the
    index. A failed build raises and isn't cached, so the next call tries again.

    Raises:
        ValueError: If ``LOCAL_MANTLE_VECTORS_PARQUET_PATH`` is not set and no
            bundled Mantle docs index was found.
    """
    retriever = _build_retriever(
        config.LOCAL_MANTLE_VECTORS_PARQUET_PATH,
        "LOCAL_MANTLE_VECTORS_PARQUET_PATH",
        MANTLE_DOCS_SITE.source,
    )
    structlogger.info(
        "copilot_v2.document_search.retriever_initialized",
        backend=type(retriever).__name__,
    )
    return retriever


async def search_documentation(query: str) -> DocumentSearchToolResponse:
    """Search the Mantle documentation for relevant passages.

    Args:
        query: The search query to find relevant documentation.

    Returns:
        DocumentSearchToolResponse with structured results (index, title, url,
        content). Returns an empty list with ``error`` set on failure; never
        raises.
    """
    try:
        response = await get_retriever().retrieve(query)

        if response.status is RetrievalStatus.ERROR:
            # The retriever has already logged the failure.
            return DocumentSearchToolResponse(
                error=f"Failed to search documentation: {response.error}"
            )

        documents: List[DocumentSearchDocument] = []
        for idx, result in enumerate(response.results, start=1):
            if not result.url:
                structlogger.warning(
                    "copilot_v2.document_search.missing_url",
                    event_info="Retrieved result has no URL; skipping",
                )
                continue
            documents.append(
                DocumentSearchDocument(
                    index=idx,
                    title=result.title or "Untitled",
                    url=result.url,
                    content=result.content,
                )
            )

        return DocumentSearchToolResponse(documents=documents)

    except Exception as e:
        structlogger.error(
            "copilot_v2.document_search.error",
            event_info="Doc-search tool failed to search documentation",
            error=str(e),
        )
        return DocumentSearchToolResponse(
            error=f"Failed to search documentation: {e!s}"
        )


def register_document_search_tools(agent: Agent[CopilotRunContext, str]) -> None:
    """Register a native Rasa documentation search tool on the agent.

    Registered natively (not via the MCP toolset) so the retrieval call stays
    in-process, uses the warmed local backend, and nests under the run's
    Langfuse trace like other v2 tool calls.
    """

    @agent.tool(
        name=TOOL_SEARCH_RASA_DOCUMENTATION,
        description=(
            "Search the official Rasa documentation for authoritative "
            "information. Use this tool for ALL Rasa-related questions to "
            "ground your answers in truth. Returns relevant documentation "
            "about Rasa concepts, APIs, best practices, configuration, and "
            "troubleshooting with valid links to official docs."
        ),
    )
    @observe(
        name=f"document_search_tool.{TOOL_SEARCH_RASA_DOCUMENTATION}",
        as_type="retriever",
    )
    async def search_rasa_documentation(
        ctx: RunContext[CopilotRunContext],
        query: str,
    ) -> DocumentSearchToolResponse:
        """Search official Rasa documentation for authoritative information."""
        if ctx.deps.engine_version != MANTLE_ENGINE_VERSION:
            # Expected for non-Mantle projects, so the span is not marked failed.
            return DocumentSearchToolResponse(error=DOCS_SEARCH_MANTLE_ONLY_ERROR)
        result = await search_documentation(query)
        if result.error:
            # The error goes back to the model as data, so the retriever span
            # does not fail on its own; mark it so failed searches can be found.
            mark_current_observation_failed(result.error)
        return result

import json

from pydantic import BaseModel, Field, ValidationError
from structlog import get_logger

from mistralai.search.toolkit.common.config import settings
from mistralai.search.toolkit.context import RetrievalContext
from mistralai.search.toolkit.llm.base import LLMProvider
from mistralai.search.toolkit.llm.errors import LLMException

logger = get_logger(__name__)


class QueryExtensionPromptConfig(BaseModel):
    """Configuration for query extension prompts."""

    user_prompt: str | None = Field(
        default=None,
        description=(
            "Custom user prompt template for extension. Must contain '{query}' and '{n}' placeholders for formatting."
        ),
    )
    system_prompt: str | None = Field(
        default=None,
        description="Custom system prompt for query extension.",
    )


class QueryExtensionResponse(BaseModel):
    """Model for LLM query extension response."""

    queries: list[str] = Field(description="List of extended sub-queries")


class QueryExtensionResult(BaseModel):
    """Result of query extension operation."""

    original_query: str = Field(description="The original query string")
    extended_queries: list[str] = Field(description="List of extended sub-queries")


class LLMQueryExtension:
    """
    Query extension that uses an LLM to generate multiple sub-queries from an original query.

    This extension creates n sub-queries that are used for retrieval. When evaluating,
    recall is calculated on the union of all results from all sub-queries (max k value).
    """

    def __init__(
        self,
        llm_provider: LLMProvider,
        num_queries: int = 3,
        prompt_config: QueryExtensionPromptConfig | None = None,
    ):
        """
        Initialize the LLM query extension.

        Args:
            llm_provider: LLM provider for query extension
            num_queries: Number of sub-queries to generate (default: 3)
            prompt_config: Optional default prompt configuration for extension.
        """
        self.llm_provider = llm_provider
        self.num_queries = num_queries
        self.prompt_config = prompt_config

    async def extend(self, query: str, context: RetrievalContext = RetrievalContext()) -> QueryExtensionResult:
        """
        Extend a query into multiple sub-queries using an LLM.

        Args:
            query: Original search query string

        Returns:
            QueryExtensionResult containing the original query and list of extended queries

        Raises:
            ValueError: If user_prompt is provided but cannot be formatted with query and n
        """
        n = self.num_queries

        config = self.prompt_config
        user_prompt = config.user_prompt if config and config.user_prompt is not None else None
        system_prompt = config.system_prompt if config and config.system_prompt is not None else None

        # validate and format the prompt
        if user_prompt:
            # validate that user_prompt can be formatted with query and n
            if "{query}" not in user_prompt:
                raise ValueError("user_prompt must contain '{query}' placeholder for formatting")
            if "{n}" not in user_prompt:
                raise ValueError("user_prompt must contain '{n}' placeholder for formatting")
            try:
                formatted_prompt = user_prompt.format(query=query, n=n)
            except (KeyError, ValueError) as e:
                raise ValueError(f"user_prompt cannot be formatted with query and n: {str(e)}") from e
        else:
            # use default prompt from settings
            formatted_prompt = settings.query_extension.user_prompt.format(query=query, n=n)

        # get system prompt
        final_system_prompt = system_prompt if system_prompt is not None else settings.query_extension.system_prompt

        try:
            response = await self.llm_provider.call_llm_with_config(
                system_prompt=final_system_prompt,
                user_prompt=formatted_prompt,
                response_format={"type": "json_object"},
                context=context,
            )
        except LLMException:
            raise

        if hasattr(response, "choices") and response.choices:
            try:
                content = response.choices[0].message.content
            except (AttributeError, IndexError) as exc:
                raise LLMException(f"Query extension failed: invalid LLM response: {exc}") from exc

            try:
                extension_data = json.loads(content)
                extension_response = QueryExtensionResponse(**extension_data)
                extended_queries = extension_response.queries
            except (
                json.JSONDecodeError,
                TypeError,
                ValueError,
                ValidationError,
            ) as exc:
                logger.error(
                    "Failed to parse LLM response for query extension; falling back to original query",
                    query=query,
                    error=str(exc),
                )
                extended_queries = [query]
        else:
            logger.warning("No valid response from LLM for query extension", query=query)
            extended_queries = [query]

        # validate we got the expected number of queries
        if len(extended_queries) != n:
            logger.warning(
                "Unexpected number of sub-queries returned; using available queries",
                expected_query_count=n,
                actual_query_count=len(extended_queries),
                query=query,
            )

        # ensure we have at least one query
        if not extended_queries:
            logger.warning(
                "No sub-queries generated; falling back to original query",
                query=query,
            )
            extended_queries = [query]

        return QueryExtensionResult(
            original_query=query,
            extended_queries=extended_queries,
        )

from pydantic import BaseModel, Field, ValidationError
from structlog import get_logger

from mistralai.search.toolkit.common.config import settings
from mistralai.search.toolkit.context import RetrievalContext
from mistralai.search.toolkit.llm.base import LLMProvider
from mistralai.search.toolkit.llm.errors import LLMException

logger = get_logger(__name__)


class QueryRewriterPromptConfig(BaseModel):
    """Configuration for query rewriting prompts."""

    user_prompt: str | None = Field(
        default=None,
        description="Custom user prompt template for rewriting. Must contain '{query}' placeholder for formatting.",
    )
    system_prompt: str | None = Field(
        default=None,
        description="Custom system prompt for rewriting.",
    )


class QueryRewriteResult(BaseModel):
    """Result of query rewriting operation."""

    original_query: str = Field(description="The original query string")
    rewritten_query: str = Field(description="The rewritten query string")


class LLMQueryRewriter:
    """
    Query rewriter that uses an LLM to rewrite search queries.
    """

    def __init__(
        self,
        llm_provider: LLMProvider,
        prompt_config: QueryRewriterPromptConfig | None = None,
    ):
        """
        Initialize the LLM query rewriter.

        Args:
            llm_provider: LLM provider for query rewriting
            prompt_config: Optional default prompt configuration for rewriting.
        """
        self.llm_provider = llm_provider
        self.prompt_config = prompt_config

    async def rewrite(self, query: str, context: RetrievalContext = RetrievalContext()) -> QueryRewriteResult:
        """
        Rewrite a query using an LLM.

        Args:
            query: Original search query string

        Returns:
            QueryRewriteResult containing the rewritten query

        Raises:
            ValueError: If user_prompt is provided but cannot be formatted with query
        """
        config = self.prompt_config
        user_prompt = config.user_prompt if config and config.user_prompt is not None else None
        system_prompt = config.system_prompt if config and config.system_prompt is not None else None

        # validate and format the prompt
        if user_prompt:
            # validate that user_prompt can be formatted with query
            if "{query}" not in user_prompt:
                raise ValueError("user_prompt must contain '{query}' placeholder for formatting")
            try:
                formatted_prompt = user_prompt.format(query=query)
            except (KeyError, ValueError) as e:
                raise ValueError(f"user_prompt cannot be formatted with query: {str(e)}") from e
        else:
            formatted_prompt = settings.query_rewriting.user_prompt.format(query=query)

        # get system prompt
        final_system_prompt = system_prompt if system_prompt is not None else settings.query_rewriting.system_prompt

        try:
            response = await self.llm_provider.call_llm_with_config(
                system_prompt=final_system_prompt,
                user_prompt=formatted_prompt,
                response_format={"type": "text"},
                context=context,
            )
        except LLMException:
            raise

        try:
            rewritten_query = response.choices[0].message.content
        except (AttributeError, IndexError, TypeError) as exc:
            raise LLMException(f"Query rewriting failed: invalid LLM response: {exc}") from exc

        try:
            return QueryRewriteResult(
                original_query=query,
                rewritten_query=rewritten_query,
            )
        except ValidationError as exc:
            raise LLMException(f"Query rewriting failed: invalid LLM response: {exc}") from exc

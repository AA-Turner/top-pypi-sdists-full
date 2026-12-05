"""A tool that searches the web with a third-party Search API."""

import datetime
import os

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from mistralai.vibe_agents.sdk.authoring.tool import tool
from mistralai.vibe_agents.sdk.authoring.tool_errors import ToolError

__all__ = ["WebSearchArgs", "WebSearchResult", "WebSearchResults", "web_search"]

_API_KEY_ENV = "TAVILY_API_KEY"
_SEARCH_URL = "https://api.tavily.com/search"
_TIMEOUT_SECONDS = 30
# The longest part of an error body that the failed call repeats.
_ERROR_BODY_LIMIT = 300
_TOO_MANY_REQUESTS = 429


class WebSearchArgs(BaseModel):
    """The arguments the model gives the search."""

    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1, description="Search query in keyword form.")
    start_date: datetime.date | None = Field(
        default=None, description="Filter results newer than this date. Format: YYYY-MM-DD."
    )
    end_date: datetime.date | None = Field(
        default=None, description="Filter results older than this date. Format: YYYY-MM-DD."
    )
    limit: int = Field(default=10, ge=1, le=20, description="Number of results to return.")


class WebSearchResult(BaseModel):
    """One search result."""

    title: str
    url: str
    content: str


class WebSearchResults(BaseModel):
    """The results of one search."""

    results: list[WebSearchResult]


@tool(
    name="web_search",
    description="Search the web for up-to-date information. Returns the title, URL and content of each result.",
    input_schema=WebSearchArgs,
)
async def web_search(args: WebSearchArgs) -> WebSearchResults:
    """Search the web with a third-party Search API.

    Give it to the agent in ``tools=``: ``agents.Agent(tools=[agents.pattern.tool.web_search])``. It reads the
    API key from ``TAVILY_API_KEY``. A failed search raises ``agents.ToolError``, so the model reads its cause
    and what to do next: a missing key, a timeout, a busy service to try again later, or a refused search.

    Args:
        args: The model's arguments: ``query``, ``start_date`` and ``end_date`` (``YYYY-MM-DD``), and ``limit``,
            1 to 20, 10 by default.
    """
    api_key = os.environ.get(_API_KEY_ENV, "").strip()
    if not api_key:
        raise ToolError(f"Web search is not configured: {_API_KEY_ENV} is not set. Tell the user it is unavailable.")
    body = {**args.model_dump(mode="json", exclude={"limit"}, exclude_none=True), "max_results": args.limit}
    async with httpx.AsyncClient(timeout=_TIMEOUT_SECONDS) as client:
        try:
            response = await client.post(_SEARCH_URL, json=body, headers={"Authorization": f"Bearer {api_key}"})
        except httpx.TimeoutException as error:
            raise ToolError(f"The search timed out after {_TIMEOUT_SECONDS} seconds. Try again.") from error
        except httpx.RequestError as error:
            raise ToolError(f"The search service cannot be reached: {error}. Try again later.") from error
    if response.status_code == _TOO_MANY_REQUESTS or response.is_server_error:
        raise ToolError(f"The search service is busy (HTTP {response.status_code}). Try again later.")
    if response.is_error:
        reason = response.text[:_ERROR_BODY_LIMIT]
        raise ToolError(f"The search service refused the search (HTTP {response.status_code}): {reason}")
    try:
        return WebSearchResults.model_validate_json(response.content)
    except ValidationError as error:
        raise ToolError("The search service returned a response this tool cannot read. Try again later.") from error

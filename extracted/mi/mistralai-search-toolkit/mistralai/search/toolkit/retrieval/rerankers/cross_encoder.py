import httpx
from structlog import get_logger

from mistralai.search.toolkit.context import RetrievalContext
from mistralai.search.toolkit.retrieval.errors import RerankerException
from mistralai.search.toolkit.retrieval.rerankers.base import ReRanker
from mistralai.search.toolkit.search import SearchResult

logger = get_logger(__name__)


class CrossEncoderReRanker(ReRanker):
    """Reranker using a hosted cross-encoder model's /score OpenAI-compatible endpoint."""

    def __init__(
        self,
        base_url: str,
        model: str,
        top_k: int | None = None,
        http_client: httpx.AsyncClient | None = None,
        timeout: float = 300.0,
    ):
        self.model = model
        self.top_k = top_k
        if http_client:
            self.client = http_client
        else:
            self.client = httpx.AsyncClient(base_url=base_url, timeout=timeout)

    async def rerank(
        self, query: str, search_results: list[SearchResult], context: RetrievalContext = RetrievalContext()
    ) -> list[SearchResult]:
        try:
            if not search_results:
                return search_results

            logger.info("Reranking with cross encoder", result_count=len(search_results), query=query)

            texts = [result.chunk.content for result in search_results]
            payload = {
                "model": self.model,
                "text_1": [query] * len(texts),
                "text_2": texts,
            }

            response = await self.client.post("/score", json=payload)
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as exc:
                message = f"Error response {exc.response.status_code} while requesting {exc.request.url!r}."
                if exc.response.text:
                    message = f"{message} API error message: {exc.response.text}"
                else:
                    message = f"{message} No specific API error message in the response body."
                raise RerankerException(f"Cross encoder reranking failed: {message}") from exc

            body = response.json()

            # extract scores from the response data array
            if "data" in body and isinstance(body["data"], list):
                scores = [item["score"] for item in body["data"]]
            else:
                raise ValueError(f"Unexpected response format: {body}")

            if len(scores) != len(search_results):
                raise ValueError(
                    f"Number of scores ({len(scores)}) doesn't match number of results ({len(search_results)})"
                )

            scored = list(zip(search_results, scores))
            scored.sort(key=lambda x: x[1], reverse=True)

            reranked = [result.model_copy(update={"score": float(score)}) for result, score in scored]

            return reranked[: self.top_k] if self.top_k else reranked
        except RerankerException:
            raise
        except Exception as exc:
            raise RerankerException(f"Cross encoder reranking failed: {exc}") from exc

from pydantic import BaseModel, Field

from mistralai.search.toolkit.search import SearchResult, SearchResultChunk


class EvaluationQuery(BaseModel):
    """Represents a query with ground truth for evaluation."""

    query: str = Field(description="The search query")
    relevant_ids: list[str] = Field(description="List of relevant IDs")
    relevant_reference_ids: list[str] | None = Field(
        default=None,
        description="List of relevant ID proxies",
    )
    metadata: dict[str, str | int | float | bool] = Field(default_factory=dict, description="Additional metadata")


class EvaluationDataset(BaseModel):
    """Dataset containing evaluation queries and ground truth."""

    queries: list[EvaluationQuery] = Field(description="List of evaluation queries")
    name: str | None = Field(default=None, description="Dataset name")
    description: str | None = Field(default=None, description="Dataset description")


class RetrievalStepResult(BaseModel):
    """Results from a single step in the retrieval pipeline."""

    step_name: str = Field(description="Name of the retrieval step")
    results: list["SearchResult"] = Field(description="Search results from this step")
    top_k: int = Field(description="Number of results requested")
    execution_time_ms: float | None = Field(default=None, description="Execution time in milliseconds")
    k_values: list[int] | None = Field(
        default=None,
        description=(
            "List of k values for metrics calculation for this step. If None, uses evaluator's global k_values."
        ),
    )


class QueryRewriteStepResult(BaseModel):
    """Results from query rewriting step."""

    original_query: str = Field(description="Original query")
    rewritten_query: str = Field(description="Rewritten query")
    execution_time_ms: float | None = Field(default=None, description="Execution time in milliseconds")


class EvaluationResult(BaseModel):
    """Results from evaluating a single query."""

    query: str = Field(description="The evaluated query")
    relevant_ids: list[str] = Field(description="Ground truth relevant IDs")
    relevant_reference_ids: list[str] | None = Field(
        default=None,
        description="Ground truth relevant ID proxies (page_number x file_name)",
    )

    # Workflow steps and metrics (generic - works for all workflows)
    workflow_steps: dict[str, RetrievalStepResult] = Field(
        default_factory=dict,
        description="Retrieval steps from workflows (e.g., vector, keyword, rrf, agent searches, etc.)",
    )
    workflow_metrics: dict[str, "RetrievalMetrics"] = Field(
        default_factory=dict,
        description="Metrics for each workflow step",
    )


class RetrievalMetrics(BaseModel):
    """Metrics for retrieval performance.

    All fields are optional to support evaluators that only compute a subset
    of metrics (e.g. Vespa match-phase vs ranking-phase evaluators).
    """

    # basic metrics
    recall_at_k: dict[int, float] = Field(default_factory=dict, description="Recall@k for different k values")
    precision_at_k: dict[int, float] = Field(default_factory=dict, description="Precision@k for different k values")
    f1_at_k: dict[int, float] = Field(default_factory=dict, description="F1@k for different k values")

    # advanced metrics
    mrr: float | None = Field(default=None, description="Mean Reciprocal Rank")
    map: float | None = Field(default=None, description="Mean Average Precision")
    ndcg_at_k: dict[int, float] = Field(default_factory=dict, description="NDCG@k for different k values")

    # coverage metrics
    total_relevant: int | None = Field(default=None, description="Total number of relevant documents")
    retrieved_relevant: int | None = Field(default=None, description="Number of relevant documents retrieved")
    coverage: float | None = Field(default=None, description="Coverage of relevant documents")

    # additional metrics
    avg_precision: float | None = Field(default=None, description="Average precision")
    reciprocal_rank: float | None = Field(default=None, description="Reciprocal rank of first relevant result")

    # binary metrics
    hit_rate: float | None = Field(
        default=None,
        description=(
            "Hit rate - whether at least one relevant result was retrieved"
            " (1.0=True, 0.0=False, or percentage when aggregated)"
        ),
    )
    perfect_recall: float | None = Field(
        default=None,
        description=(
            "Perfect recall - whether all ground truth results were retrieved"
            " (1.0=True, 0.0=False, or percentage when aggregated)"
        ),
    )


class EvaluationSummary(BaseModel):
    """Summary of evaluation results across all queries."""

    dataset_name: str | None = Field(default=None)
    total_queries: int = Field(description="Total number of queries evaluated")

    # aggregated metrics for each workflow step
    workflow_metrics_avg: dict[str, RetrievalMetrics] = Field(
        default_factory=dict,
        description=(
            "Aggregated metrics for each workflow step name (e.g., 'vector', 'keyword', 'rrf', 'agent_search_1', etc.)"
        ),
    )

    # performance metrics
    total_execution_time_ms: float = Field(description="Total execution time in milliseconds")
    avg_execution_time_per_query_ms: float = Field(description="Average execution time per query")


def generate_proxy(chunk: SearchResultChunk, metadata_keys: list[str]) -> str:
    """
    Generate a relevant ID proxy using specified metadata keys.

    Args:
        chunk: Chunk object with metadata
        metadata_keys: list of metadata key names to use for proxy generation.

    Returns:
        String combining the specified metadata values with underscores

    Raises:
        ValueError: If metadata_keys is empty or None
    """
    if not metadata_keys:
        raise ValueError("metadata_keys must be provided and cannot be empty")

    proxy_parts = []
    for key in metadata_keys:
        value = chunk.metadata.get(key)
        if value is not None:
            proxy_parts.append(f"{key}_{str(value)}")

    if not proxy_parts:
        return "unknown"

    return "_".join(proxy_parts)


RetrievalStepResult.model_rebuild()
EvaluationResult.model_rebuild()
EvaluationSummary.model_rebuild()

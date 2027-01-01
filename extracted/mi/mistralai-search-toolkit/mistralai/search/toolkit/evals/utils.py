import json
from pathlib import Path

from mistralai.search.toolkit.embedding import MistralEmbedder
from mistralai.search.toolkit.evals.models import EvaluationDataset, EvaluationSummary


async def build_query_embeddings(
    dataset: EvaluationDataset,
    embedder: MistralEmbedder,
) -> dict[str, list[float]]:
    """Compute embeddings for all unique queries in the dataset."""
    query_texts = list({q.query for q in dataset.queries})
    print(f"Embedding {len(query_texts)} unique queries...")  # noqa: T201
    result = await embedder.embed(query_texts)
    if len(result.embeddings) != len(query_texts):
        raise ValueError(f"Embedder returned {len(result.embeddings)} embeddings but expected {len(query_texts)}")
    return dict(zip(query_texts, result.embeddings))


def build_query_languages(
    dataset: EvaluationDataset,
    default_language: str = "en",
) -> dict[str, str]:
    """Build query-to-language mapping from dataset metadata.

    Reads the ``language`` key from each query's metadata.
    Falls back to *default_language* when the key is absent.

    Raises:
        ValueError: If duplicate query texts have conflicting language metadata.
    """
    query_languages: dict[str, str] = {}
    for q in dataset.queries:
        lang = str(q.metadata.get("language", default_language))
        if q.query in query_languages:
            if query_languages[q.query] != lang:
                raise ValueError(
                    f"Conflicting language metadata for query '{q.query}': '{query_languages[q.query]}' vs '{lang}'"
                )
        else:
            query_languages[q.query] = lang
    return query_languages


def print_evaluation_summary(summary: EvaluationSummary) -> None:
    """
    Print evaluation summary to console.

    Args:
        summary: EvaluationSummary to print
    """
    print("\n" + "=" * 80)  # noqa: T201
    print("RAG EVALUATION SUMMARY")  # noqa: T201
    print("=" * 80)  # noqa: T201

    if summary.dataset_name:
        print(f"Dataset: {summary.dataset_name}")  # noqa: T201
    print(f"Total Queries: {summary.total_queries}")  # noqa: T201
    print(f"Total Execution Time: {summary.total_execution_time_ms:.2f}ms")  # noqa: T201
    print(f"Avg Time per Query: {summary.avg_execution_time_per_query_ms:.2f}ms")  # noqa: T201
    _print_evaluation_metrics(summary)

    print("\n" + "=" * 80)  # noqa: T201


def _print_evaluation_metrics(summary: EvaluationSummary) -> None:
    """Print evaluation metrics for each workflow step."""
    if not summary.workflow_metrics_avg:
        print("\n" + "-" * 50)  # noqa: T201
        print("EVALUATION METRICS")  # noqa: T201
        print("-" * 50)  # noqa: T201
        print("No workflow metrics available.")  # noqa: T201
        return

    print("\n" + "-" * 50)  # noqa: T201
    print("EVALUATION METRICS")  # noqa: T201
    print("-" * 50)  # noqa: T201

    for step_name, metrics in summary.workflow_metrics_avg.items():
        print(f"\n{step_name}:")  # noqa: T201
        if metrics.coverage is not None:
            print(f"  Coverage: {metrics.coverage:.3f}")  # noqa: T201
        if metrics.hit_rate is not None:
            print(f"  Hit Rate: {metrics.hit_rate:.3f}")  # noqa: T201
        if metrics.perfect_recall is not None:
            print(f"  Perfect Recall: {metrics.perfect_recall:.3f}")  # noqa: T201
        if metrics.retrieved_relevant is not None and metrics.total_relevant is not None:
            print(f"  Retrieved Relevant: {metrics.retrieved_relevant}/{metrics.total_relevant}")  # noqa: T201

        if not metrics.recall_at_k:
            if metrics.coverage is not None:
                print(f"  Overall Recall (coverage): {metrics.coverage:.3f}")  # noqa: T201
        else:
            print("  Recall@k:")  # noqa: T201
            for k, recall in metrics.recall_at_k.items():
                print(f"    k={k:2d}: {recall:.3f}")  # noqa: T201

            if metrics.precision_at_k:
                print("  Precision@k:")  # noqa: T201
                for k, precision in metrics.precision_at_k.items():
                    print(f"    k={k:2d}: {precision:.3f}")  # noqa: T201


def save_evaluation_summary_to_json(summary: EvaluationSummary, file_path: str | Path) -> None:
    """
    Save evaluation summary to JSON file.

    Args:
        summary: EvaluationSummary to save
        file_path: Path where to save the JSON file
    """
    file_path = Path(file_path)
    file_path.parent.mkdir(parents=True, exist_ok=True)

    summary_dict = summary.model_dump()

    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(summary_dict, f, indent=2, ensure_ascii=False)

    print(f"Evaluation summary saved to: {file_path}")  # noqa: T201

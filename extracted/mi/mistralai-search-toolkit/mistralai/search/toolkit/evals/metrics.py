import math

from mistralai.search.toolkit.evals.models import RetrievalMetrics, generate_proxy
from mistralai.search.toolkit.search import SearchResult


class MetricsCalculator:
    """Calculator for various retrieval evaluation metrics."""

    @staticmethod
    def calculate_metrics(
        results: list[SearchResult],
        relevant_ids: list[str],
        k_values: list[int] | None = None,
        use_relevant_id_proxies: bool = False,
        metadata_keys: list[str] | None = None,
    ) -> RetrievalMetrics:
        """
        Calculate comprehensive retrieval metrics.

        Args:
            results: List of search results ordered by relevance
            relevant_ids: List of relevant IDs or relevant ID proxies
            k_values: List of k values to calculate metrics for
            use_relevant_id_proxies: Whether to use proxies for matching
            metadata_keys: List of metadata key names to use for proxy generation.
                          Required when use_relevant_id_proxies is True.

        Returns:
            RetrievalMetrics object with all calculated metrics

        Raises:
            ValueError: If use_relevant_id_proxies is True but metadata_keys is not provided
        """
        if k_values is None:
            k_values = [1, 3, 5, 10]

        if use_relevant_id_proxies and not metadata_keys:
            raise ValueError("metadata_keys must be provided when use_relevant_id_proxies is True")

        ground_truth_set = set(relevant_ids)
        total_relevant = len(ground_truth_set)

        if use_relevant_id_proxies:
            assert metadata_keys is not None
            retrieved_ids = [generate_proxy(result.chunk, metadata_keys) for result in results]
        else:
            retrieved_ids = [result.chunk.id for result in results]

        # calculate basic metrics
        recall_at_k = MetricsCalculator._calculate_recall_at_k(retrieved_ids, ground_truth_set, k_values)
        precision_at_k = MetricsCalculator._calculate_precision_at_k(retrieved_ids, ground_truth_set, k_values)
        f1_at_k = MetricsCalculator._calculate_f1_at_k(recall_at_k, precision_at_k, k_values)

        # calculate advanced metrics
        mrr = MetricsCalculator._calculate_mrr(retrieved_ids, ground_truth_set)
        map_score = MetricsCalculator._calculate_map(retrieved_ids, ground_truth_set)
        ndcg_at_k = MetricsCalculator._calculate_ndcg_at_k(retrieved_ids, ground_truth_set, k_values)

        # calculate coverage
        retrieved_relevant = len(set(retrieved_ids) & ground_truth_set)
        coverage = retrieved_relevant / total_relevant if total_relevant > 0 else 0.0

        # calculate average precision
        avg_precision = MetricsCalculator._calculate_average_precision(retrieved_ids, ground_truth_set)

        # calculate reciprocal rank
        reciprocal_rank = MetricsCalculator._calculate_reciprocal_rank(retrieved_ids, ground_truth_set)

        # calculate binary metrics
        hit_rate = 1.0 if retrieved_relevant > 0 else 0.0
        perfect_recall = 1.0 if retrieved_relevant == total_relevant else 0.0

        return RetrievalMetrics(
            recall_at_k=recall_at_k,
            precision_at_k=precision_at_k,
            f1_at_k=f1_at_k,
            mrr=mrr,
            map=map_score,
            ndcg_at_k=ndcg_at_k,
            total_relevant=total_relevant,
            retrieved_relevant=retrieved_relevant,
            coverage=coverage,
            avg_precision=avg_precision,
            reciprocal_rank=reciprocal_rank,
            hit_rate=hit_rate,
            perfect_recall=perfect_recall,
        )

    @staticmethod
    def _calculate_recall_at_k(
        retrieved_ids: list[str], ground_truth_set: set[str], k_values: list[int]
    ) -> dict[int, float]:
        """Calculate recall@k for different k values."""
        recall_at_k = {}

        for k in k_values:
            top_k_retrieved = retrieved_ids[:k]
            relevant_in_top_k = len(set(top_k_retrieved) & ground_truth_set)
            recall_at_k[k] = relevant_in_top_k / len(ground_truth_set) if ground_truth_set else 0.0

        return recall_at_k

    @staticmethod
    def _calculate_precision_at_k(
        retrieved_ids: list[str], ground_truth_set: set[str], k_values: list[int]
    ) -> dict[int, float]:
        """Calculate precision@k for different k values."""
        precision_at_k = {}

        for k in k_values:
            top_k_retrieved = retrieved_ids[:k]
            if len(top_k_retrieved) == 0:
                precision_at_k[k] = 0.0
            else:
                relevant_in_top_k = len(set(top_k_retrieved) & ground_truth_set)
                precision_at_k[k] = relevant_in_top_k / len(top_k_retrieved)

        return precision_at_k

    @staticmethod
    def _calculate_f1_at_k(
        recall_at_k: dict[int, float],
        precision_at_k: dict[int, float],
        k_values: list[int],
    ) -> dict[int, float]:
        """Calculate F1@k for different k values."""
        f1_at_k = {}

        for k in k_values:
            recall = recall_at_k[k]
            precision = precision_at_k[k]

            if recall + precision == 0:
                f1_at_k[k] = 0.0
            else:
                f1_at_k[k] = 2 * (recall * precision) / (recall + precision)

        return f1_at_k

    @staticmethod
    def _calculate_mrr(retrieved_ids: list[str], ground_truth_set: set[str]) -> float:
        """Calculate Mean Reciprocal Rank."""
        for i, rid in enumerate(retrieved_ids):
            if rid in ground_truth_set:
                return 1.0 / (i + 1)
        return 0.0

    @staticmethod
    def _calculate_map(retrieved_ids: list[str], ground_truth_set: set[str]) -> float:
        """Calculate Mean Average Precision."""
        if not ground_truth_set:
            return 0.0

        precision_sum = 0.0
        relevant_count = 0

        for i, rid in enumerate(retrieved_ids):
            if rid in ground_truth_set:
                relevant_count += 1
                precision_at_i = relevant_count / (i + 1)
                precision_sum += precision_at_i

        return precision_sum / len(ground_truth_set) if ground_truth_set else 0.0

    @staticmethod
    def _calculate_ndcg_at_k(
        retrieved_ids: list[str], ground_truth_set: set[str], k_values: list[int]
    ) -> dict[int, float]:
        """Calculate Normalized Discounted Cumulative Gain@k."""
        ndcg_at_k = {}

        def dcg_at_k(relevance_scores: list[float], k: int) -> float:
            dcg = 0.0
            for i in range(min(k, len(relevance_scores))):
                dcg += relevance_scores[i] / math.log2(i + 2)  # i+2 because log2(1) = 0
            return dcg

        relevance_scores = [1.0 if rid in ground_truth_set else 0.0 for rid in retrieved_ids]

        for k in k_values:
            dcg = dcg_at_k(relevance_scores, k)

            # calculate ideal DCG: for NDCG@k, ideal ranking is k most relevant documents
            # first, get the top-k most relevant documents from ground truth
            ideal_relevance_scores = [1.0] * min(k, len(ground_truth_set)) + [0.0] * max(0, k - len(ground_truth_set))
            idcg = dcg_at_k(ideal_relevance_scores, k)

            if idcg == 0:
                ndcg_at_k[k] = 0.0
            else:
                ndcg_at_k[k] = dcg / idcg

        return ndcg_at_k

    @staticmethod
    def _calculate_average_precision(retrieved_ids: list[str], ground_truth_set: set[str]) -> float:
        """Calculate Average Precision (same as MAP for single query)."""
        return MetricsCalculator._calculate_map(retrieved_ids, ground_truth_set)

    @staticmethod
    def _calculate_reciprocal_rank(retrieved_ids: list[str], ground_truth_set: set[str]) -> float:
        """Calculate Reciprocal Rank (same as MRR for single query)."""
        return MetricsCalculator._calculate_mrr(retrieved_ids, ground_truth_set)

    @staticmethod
    def aggregate_metrics(metrics_list: list[RetrievalMetrics]) -> RetrievalMetrics:
        """
        Aggregate multiple RetrievalMetrics into a single average metric.

        Args:
            metrics_list: List of RetrievalMetrics to aggregate

        Returns:
            Aggregated RetrievalMetrics with average values
        """
        if not metrics_list:
            raise ValueError("Cannot aggregate empty list of metrics")

        # collect all unique k values across all metrics (for query extension, each query may have different k)
        all_k_values: set[int] = set()
        for metrics in metrics_list:
            all_k_values.update(metrics.recall_at_k.keys())
        k_values = sorted(list(all_k_values))

        # aggregate recall@k - only aggregate where k exists
        recall_at_k = {}
        for k in k_values:
            metrics_with_k = [m for m in metrics_list if k in m.recall_at_k]
            if metrics_with_k:
                recall_at_k[k] = sum(m.recall_at_k[k] for m in metrics_with_k) / len(metrics_with_k)

        # aggregate precision@k - only aggregate where k exists
        precision_at_k = {}
        for k in k_values:
            metrics_with_k = [m for m in metrics_list if k in m.precision_at_k]
            if metrics_with_k:
                precision_at_k[k] = sum(m.precision_at_k[k] for m in metrics_with_k) / len(metrics_with_k)

        # aggregate F1@k - only aggregate where k exists
        f1_at_k = {}
        for k in k_values:
            metrics_with_k = [m for m in metrics_list if k in m.f1_at_k]
            if metrics_with_k:
                f1_at_k[k] = sum(m.f1_at_k[k] for m in metrics_with_k) / len(metrics_with_k)

        # aggregate NDCG@k - only aggregate where k exists
        ndcg_at_k = {}
        for k in k_values:
            metrics_with_k = [m for m in metrics_list if k in m.ndcg_at_k]
            if metrics_with_k:
                ndcg_at_k[k] = sum(m.ndcg_at_k[k] for m in metrics_with_k) / len(metrics_with_k)

        # aggregate scalar metrics, skipping None values
        def _avg_optional(
            values: list[float | None],
        ) -> float | None:
            present = [v for v in values if v is not None]
            return sum(present) / len(present) if present else None

        def _sum_optional(
            values: list[int | None],
        ) -> int | None:
            present = [v for v in values if v is not None]
            return sum(present) if present else None

        mrr = _avg_optional([m.mrr for m in metrics_list])
        map_score = _avg_optional([m.map for m in metrics_list])
        avg_precision = _avg_optional([m.avg_precision for m in metrics_list])
        reciprocal_rank = _avg_optional([m.reciprocal_rank for m in metrics_list])

        total_relevant = _sum_optional([m.total_relevant for m in metrics_list])
        retrieved_relevant = _sum_optional([m.retrieved_relevant for m in metrics_list])

        coverage: float | None = None
        if total_relevant is not None and retrieved_relevant is not None:
            coverage = retrieved_relevant / total_relevant if total_relevant > 0 else 0.0

        hit_rate = _avg_optional([m.hit_rate for m in metrics_list])
        perfect_recall = _avg_optional([m.perfect_recall for m in metrics_list])

        return RetrievalMetrics(
            recall_at_k=recall_at_k,
            precision_at_k=precision_at_k,
            f1_at_k=f1_at_k,
            mrr=mrr,
            map=map_score,
            ndcg_at_k=ndcg_at_k,
            total_relevant=total_relevant,
            retrieved_relevant=retrieved_relevant,
            coverage=coverage,
            avg_precision=avg_precision,
            reciprocal_rank=reciprocal_rank,
            hit_rate=hit_rate,
            perfect_recall=perfect_recall,
        )

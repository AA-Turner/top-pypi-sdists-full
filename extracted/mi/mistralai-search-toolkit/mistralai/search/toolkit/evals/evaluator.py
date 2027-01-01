import asyncio
import time
from typing import Awaitable, Callable

from structlog import get_logger

from mistralai.search.toolkit.evals.base import BaseEvaluator
from mistralai.search.toolkit.evals.dataset import create_batches
from mistralai.search.toolkit.evals.metrics import MetricsCalculator
from mistralai.search.toolkit.evals.models import (
    EvaluationDataset,
    EvaluationQuery,
    EvaluationResult,
    EvaluationSummary,
    RetrievalStepResult,
)

logger = get_logger(__name__)


class RetrieverEvaluator(BaseEvaluator):
    """Evaluator for QueryEngine performance across all retrieval steps."""

    def __init__(
        self,
        k_values: list[int] | None = None,
        metadata_keys: list[str] | None = None,
    ):
        """
        Initialize the RAG evaluator.

        Args:
            k_values: List of k values for metrics calculation
            metadata_keys: List of metadata key names to use for proxy generation.
        """
        super().__init__(k_values=k_values)
        self.metadata_keys = metadata_keys

    async def evaluate_workflow_dataset_batch(
        self,
        dataset: EvaluationDataset,
        workflow: Callable[[str], Awaitable[list[RetrievalStepResult]]],
        batch_size: int = 10,
        max_concurrent_batches: int = 3,
    ) -> EvaluationSummary:
        """
        Evaluate a generic workflow on a dataset using batch processing.

        The workflow function should take a query string and return a list of
        RetrievalStepResult objects, one for each retrieval step in the workflow.
        This allows evaluation of agent workflows, custom pipelines, etc.

        Args:
            dataset: Evaluation dataset
            workflow: Async function that takes a query string and returns a list of
                     RetrievalStepResult objects representing each retrieval step
            batch_size: Number of queries to process in each batch
            max_concurrent_batches: Maximum number of concurrent batches

        Returns:
            EvaluationSummary with aggregated results for all workflow steps

        Example:
            async def agent_workflow(query: str) -> list[RetrievalStepResult]:
                # Agent performs multiple searches
                steps = []
                # ... perform searches and collect steps
                return steps

            summary = await evaluator.evaluate_workflow_dataset_batch(
                dataset, agent_workflow
            )
        """
        summary, _ = await self.evaluate_workflow_dataset_batch_with_results(
            dataset=dataset,
            workflow=workflow,
            batch_size=batch_size,
            max_concurrent_batches=max_concurrent_batches,
        )
        return summary

    async def evaluate_workflow_dataset_batch_with_results(
        self,
        dataset: EvaluationDataset,
        workflow: Callable[[str], Awaitable[list[RetrievalStepResult]]],
        batch_size: int = 10,
        max_concurrent_batches: int = 3,
    ) -> tuple[EvaluationSummary, list[EvaluationResult]]:
        """
        Same as :meth:`evaluate_workflow_dataset_batch`, but also returns the
        per-query :class:`EvaluationResult` objects alongside the aggregated summary.

        The per-query results preserve dataset order (batches processed in order,
        sequentially within a batch), so they zip 1:1 with ``dataset.queries``.
        Useful for downstream reporting that needs per-query records (e.g. pushing
        to AI Studio).

        Returns:
            A tuple of (EvaluationSummary, list of per-query EvaluationResult).
        """
        logger.info("Starting workflow evaluation on dataset", dataset_name=dataset.name)
        logger.info("Workflow evaluation query count", total_queries=len(dataset.queries))

        start_time = time.time()
        evaluation_results = []

        # split dataset into batches
        batches = create_batches(samples=dataset.queries, batch_size=batch_size)
        logger.info("Created workflow evaluation batches", batch_count=len(batches))

        # process batches with concurrency control
        semaphore = asyncio.Semaphore(max_concurrent_batches)

        async def process_batch(
            batch_queries: list[EvaluationQuery],
        ) -> list[EvaluationResult]:
            async with semaphore:
                batch_results = []
                for query in batch_queries:
                    try:
                        result = await self._evaluate_workflow_query(
                            query=query,
                            workflow=workflow,
                        )
                        batch_results.append(result)
                        logger.info("Processed workflow evaluation query", query=query.query)
                    except Exception as exc:
                        raise RuntimeError(f"Workflow evaluation failed for query '{query.query}': {str(exc)}") from exc
                return batch_results

        # execute all batches concurrently
        batch_tasks = [process_batch(batch) for batch in batches]
        try:
            batch_results_list = await asyncio.gather(*batch_tasks)
        except Exception as exc:
            raise RuntimeError(f"Workflow evaluation failed during batch processing: {str(exc)}") from exc

        # flatten results
        for batch_results in batch_results_list:
            evaluation_results.extend(batch_results)

        # validate that all queries were processed successfully
        if len(evaluation_results) != len(dataset.queries):
            raise RuntimeError(
                f"Workflow evaluation incomplete: processed {len(evaluation_results)} queries "
                f"but expected {len(dataset.queries)} queries"
            )

        logger.info("Completed processing workflow evaluation queries", processed_query_count=len(evaluation_results))

        end_time = time.time()
        total_execution_time = (end_time - start_time) * 1000  # convert to milliseconds

        logger.info("Workflow evaluation completed", total_execution_time_ms=round(total_execution_time, 2))

        # aggregate results
        summary = self._aggregate_workflow_results(evaluation_results, dataset.name, total_execution_time)

        return summary, evaluation_results

    async def _evaluate_workflow_query(
        self,
        query: EvaluationQuery,
        workflow: Callable[[str], Awaitable[list[RetrievalStepResult]]],
    ) -> EvaluationResult:
        """
        Evaluate a single query using a workflow function.

        Args:
            query: EvaluationQuery to evaluate
            workflow: Async function that takes a query string and returns a list of
                     RetrievalStepResult objects

        Returns:
            EvaluationResult with metrics for each workflow step
        """
        result = EvaluationResult(
            query=query.query,
            relevant_ids=query.relevant_ids,
            relevant_reference_ids=query.relevant_reference_ids,
        )

        use_proxies = query.relevant_reference_ids is not None
        ground_truth: list[str] = (
            query.relevant_reference_ids if use_proxies and query.relevant_reference_ids else query.relevant_ids
        )

        # execute workflow to get retrieval steps
        workflow_steps = await workflow(query.query)

        # evaluate each step
        for step_result in workflow_steps:
            step_name = step_result.step_name
            step_results = step_result.results

            # store the step result
            result.workflow_steps[step_name] = step_result

            # use step-specific k_values if provided, otherwise use evaluator's global k_values
            step_k_values = step_result.k_values if step_result.k_values is not None else self.k_values

            # calculate metrics for this step
            step_metrics = MetricsCalculator.calculate_metrics(
                step_results,
                ground_truth,
                step_k_values,
                use_relevant_id_proxies=use_proxies,
                metadata_keys=self.metadata_keys,
            )

            # store metrics
            result.workflow_metrics[step_name] = step_metrics

            logger.debug(
                "Evaluated workflow step",
                step_name=step_name,
                retrieved_results_count=len(step_results),
                coverage=round(step_metrics.coverage, 3) if step_metrics.coverage is not None else None,
            )

        return result

    def _aggregate_workflow_results(
        self,
        evaluation_results: list[EvaluationResult],
        dataset_name: str | None,
        total_execution_time: float,
    ) -> EvaluationSummary:
        """
        Aggregate workflow evaluation results into a summary.

        Args:
            evaluation_results: List of individual evaluation results
            dataset_name: Name of the dataset
            total_execution_time: Total execution time in milliseconds

        Returns:
            EvaluationSummary with aggregated metrics for all workflow steps
        """
        # collect all unique step names across all queries
        all_step_names: set[str] = set()
        for result in evaluation_results:
            all_step_names.update(result.workflow_metrics.keys())

        # aggregate metrics for each step name
        workflow_metrics_avg = {}
        for step_name in all_step_names:
            step_metrics_list = [
                result.workflow_metrics[step_name]
                for result in evaluation_results
                if step_name in result.workflow_metrics
            ]

            if step_metrics_list:
                workflow_metrics_avg[step_name] = MetricsCalculator.aggregate_metrics(step_metrics_list)
                logger.debug(
                    "Aggregated workflow step metrics",
                    step_name=step_name,
                    query_count=len(step_metrics_list),
                )

        return EvaluationSummary(
            dataset_name=dataset_name,
            total_queries=len(evaluation_results),
            workflow_metrics_avg=workflow_metrics_avg,
            total_execution_time_ms=total_execution_time,
            avg_execution_time_per_query_ms=total_execution_time / len(evaluation_results)
            if evaluation_results
            else 0.0,
        )

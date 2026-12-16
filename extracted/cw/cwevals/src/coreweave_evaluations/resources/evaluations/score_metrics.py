# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

import httpx

from ..._types import Body, Omit, Query, Headers, NotGiven, SequenceNotStr, omit, not_given
from ..._utils import path_template, maybe_transform, async_maybe_transform
from ..._compat import cached_property
from ..._resource import SyncAPIResource, AsyncAPIResource
from ..._response import (
    to_raw_response_wrapper,
    to_streamed_response_wrapper,
    async_to_raw_response_wrapper,
    async_to_streamed_response_wrapper,
)
from ..._base_client import make_request_options
from ...types.evaluations import score_metric_batch_list_params
from ...types.evaluations.score_metric_batch_list_response import ScoreMetricBatchListResponse

__all__ = ["ScoreMetricsResource", "AsyncScoreMetricsResource"]


class ScoreMetricsResource(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> ScoreMetricsResourceWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://www.github.com/wandb/core#accessing-raw-response-data-eg-headers
        """
        return ScoreMetricsResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> ScoreMetricsResourceWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://www.github.com/wandb/core#with_streaming_response
        """
        return ScoreMetricsResourceWithStreamingResponse(self)

    def batch_list(
        self,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        evaluation_ids: SequenceNotStr[str],
        metrics: SequenceNotStr[str] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> ScoreMetricBatchListResponse:
        """
        Reads each requested evaluation's Score metrics at the same scope publication
        cutoff, with the values `group-evaluations` returns for its member runs. This
        operation does not change the evaluations. It returns 404 if any requested
        evaluation is missing, deleted, or outside the scope, and the error details list
        each such evaluation at its position in `evaluation_ids`, such as
        `body.evaluation_ids[3]`.

        An evaluation has a Score metric for each integer, number, or boolean Scorer it
        selects that accepts its primary target kind. The value is the mean of the
        newest Scores on its latest data: the targets of its live Dataset head or fixed
        DatasetVersion, Cases or Trajectories with children included, and the newest
        Score per target published by the cutoff. Reported metrics are not returned. Use
        `batch-list-evaluation-metrics` for them.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          evaluation_ids: Unique evaluation IDs in response order.

          metrics: Score metric names to return. A name the evaluation has no Score metric of is
              not returned for it. Omit to return every Score metric of each evaluation.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

          idempotency_key: Specify a custom idempotency key for this request
        """
        if namespace is None:
            namespace = self._client._get_namespace_path_param()
        if not namespace:
            raise ValueError(f"Expected a non-empty value for `namespace` but received {namespace!r}")
        if scope_id is None:
            scope_id = self._client._get_scope_id_path_param()
        if not scope_id:
            raise ValueError(f"Expected a non-empty value for `scope_id` but received {scope_id!r}")
        return self._post(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluations/score-metrics",
                namespace=namespace,
                scope_id=scope_id,
            ),
            body=maybe_transform(
                {
                    "evaluation_ids": evaluation_ids,
                    "metrics": metrics,
                },
                score_metric_batch_list_params.ScoreMetricBatchListParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=ScoreMetricBatchListResponse,
        )


class AsyncScoreMetricsResource(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncScoreMetricsResourceWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://www.github.com/wandb/core#accessing-raw-response-data-eg-headers
        """
        return AsyncScoreMetricsResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncScoreMetricsResourceWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://www.github.com/wandb/core#with_streaming_response
        """
        return AsyncScoreMetricsResourceWithStreamingResponse(self)

    async def batch_list(
        self,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        evaluation_ids: SequenceNotStr[str],
        metrics: SequenceNotStr[str] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> ScoreMetricBatchListResponse:
        """
        Reads each requested evaluation's Score metrics at the same scope publication
        cutoff, with the values `group-evaluations` returns for its member runs. This
        operation does not change the evaluations. It returns 404 if any requested
        evaluation is missing, deleted, or outside the scope, and the error details list
        each such evaluation at its position in `evaluation_ids`, such as
        `body.evaluation_ids[3]`.

        An evaluation has a Score metric for each integer, number, or boolean Scorer it
        selects that accepts its primary target kind. The value is the mean of the
        newest Scores on its latest data: the targets of its live Dataset head or fixed
        DatasetVersion, Cases or Trajectories with children included, and the newest
        Score per target published by the cutoff. Reported metrics are not returned. Use
        `batch-list-evaluation-metrics` for them.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          evaluation_ids: Unique evaluation IDs in response order.

          metrics: Score metric names to return. A name the evaluation has no Score metric of is
              not returned for it. Omit to return every Score metric of each evaluation.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds

          idempotency_key: Specify a custom idempotency key for this request
        """
        if namespace is None:
            namespace = self._client._get_namespace_path_param()
        if not namespace:
            raise ValueError(f"Expected a non-empty value for `namespace` but received {namespace!r}")
        if scope_id is None:
            scope_id = self._client._get_scope_id_path_param()
        if not scope_id:
            raise ValueError(f"Expected a non-empty value for `scope_id` but received {scope_id!r}")
        return await self._post(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluations/score-metrics",
                namespace=namespace,
                scope_id=scope_id,
            ),
            body=await async_maybe_transform(
                {
                    "evaluation_ids": evaluation_ids,
                    "metrics": metrics,
                },
                score_metric_batch_list_params.ScoreMetricBatchListParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=ScoreMetricBatchListResponse,
        )


class ScoreMetricsResourceWithRawResponse:
    def __init__(self, score_metrics: ScoreMetricsResource) -> None:
        self._score_metrics = score_metrics

        self.batch_list = to_raw_response_wrapper(
            score_metrics.batch_list,
        )


class AsyncScoreMetricsResourceWithRawResponse:
    def __init__(self, score_metrics: AsyncScoreMetricsResource) -> None:
        self._score_metrics = score_metrics

        self.batch_list = async_to_raw_response_wrapper(
            score_metrics.batch_list,
        )


class ScoreMetricsResourceWithStreamingResponse:
    def __init__(self, score_metrics: ScoreMetricsResource) -> None:
        self._score_metrics = score_metrics

        self.batch_list = to_streamed_response_wrapper(
            score_metrics.batch_list,
        )


class AsyncScoreMetricsResourceWithStreamingResponse:
    def __init__(self, score_metrics: AsyncScoreMetricsResource) -> None:
        self._score_metrics = score_metrics

        self.batch_list = async_to_streamed_response_wrapper(
            score_metrics.batch_list,
        )

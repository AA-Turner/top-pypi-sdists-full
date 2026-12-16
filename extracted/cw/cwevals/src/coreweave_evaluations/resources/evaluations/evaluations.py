# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Dict, Union, Iterable, Optional
from datetime import datetime
from typing_extensions import Literal

import httpx

from .rows import (
    RowsResource,
    AsyncRowsResource,
    RowsResourceWithRawResponse,
    AsyncRowsResourceWithRawResponse,
    RowsResourceWithStreamingResponse,
    AsyncRowsResourceWithStreamingResponse,
)
from .scores import (
    ScoresResource,
    AsyncScoresResource,
    ScoresResourceWithRawResponse,
    AsyncScoresResourceWithRawResponse,
    ScoresResourceWithStreamingResponse,
    AsyncScoresResourceWithStreamingResponse,
)
from ...types import (
    evaluation_log_params,
    evaluation_list_params,
    evaluation_group_params,
    evaluation_create_params,
    evaluation_update_params,
)
from .metrics import (
    MetricsResource,
    AsyncMetricsResource,
    MetricsResourceWithRawResponse,
    AsyncMetricsResourceWithRawResponse,
    MetricsResourceWithStreamingResponse,
    AsyncMetricsResourceWithStreamingResponse,
)
from .scorers import (
    ScorersResource,
    AsyncScorersResource,
    ScorersResourceWithRawResponse,
    AsyncScorersResourceWithRawResponse,
    ScorersResourceWithStreamingResponse,
    AsyncScorersResourceWithStreamingResponse,
)
from ..._types import Body, Omit, Query, Headers, NoneType, NotGiven, SequenceNotStr, omit, not_given
from ..._utils import path_template, maybe_transform, async_maybe_transform
from .progress import (
    ProgressResource,
    AsyncProgressResource,
    ProgressResourceWithRawResponse,
    AsyncProgressResourceWithRawResponse,
    ProgressResourceWithStreamingResponse,
    AsyncProgressResourceWithStreamingResponse,
)
from ..._compat import cached_property
from ..._resource import SyncAPIResource, AsyncAPIResource
from ..._response import (
    to_raw_response_wrapper,
    to_streamed_response_wrapper,
    async_to_raw_response_wrapper,
    async_to_streamed_response_wrapper,
)
from .score_metrics import (
    ScoreMetricsResource,
    AsyncScoreMetricsResource,
    ScoreMetricsResourceWithRawResponse,
    AsyncScoreMetricsResourceWithRawResponse,
    ScoreMetricsResourceWithStreamingResponse,
    AsyncScoreMetricsResourceWithStreamingResponse,
)
from ..._base_client import make_request_options
from .queries.queries import (
    QueriesResource,
    AsyncQueriesResource,
    QueriesResourceWithRawResponse,
    AsyncQueriesResourceWithRawResponse,
    QueriesResourceWithStreamingResponse,
    AsyncQueriesResourceWithStreamingResponse,
)
from .trajectory_rows import (
    TrajectoryRowsResource,
    AsyncTrajectoryRowsResource,
    TrajectoryRowsResourceWithRawResponse,
    AsyncTrajectoryRowsResourceWithRawResponse,
    TrajectoryRowsResourceWithStreamingResponse,
    AsyncTrajectoryRowsResourceWithStreamingResponse,
)
from .versions.versions import (
    VersionsResource,
    AsyncVersionsResource,
    VersionsResourceWithRawResponse,
    AsyncVersionsResourceWithRawResponse,
    VersionsResourceWithStreamingResponse,
    AsyncVersionsResourceWithStreamingResponse,
)
from ...types.evaluation_get_response import EvaluationGetResponse
from ...types.evaluation_log_response import EvaluationLogResponse
from ...types.evaluation_list_response import EvaluationListResponse
from ...types.evaluation_group_response import EvaluationGroupResponse
from ...types.evaluation_create_response import EvaluationCreateResponse
from ...types.evaluation_update_response import EvaluationUpdateResponse

__all__ = ["EvaluationsResource", "AsyncEvaluationsResource"]


class EvaluationsResource(SyncAPIResource):
    @cached_property
    def progress(self) -> ProgressResource:
        return ProgressResource(self._client)

    @cached_property
    def scores(self) -> ScoresResource:
        return ScoresResource(self._client)

    @cached_property
    def metrics(self) -> MetricsResource:
        return MetricsResource(self._client)

    @cached_property
    def score_metrics(self) -> ScoreMetricsResource:
        return ScoreMetricsResource(self._client)

    @cached_property
    def rows(self) -> RowsResource:
        return RowsResource(self._client)

    @cached_property
    def trajectory_rows(self) -> TrajectoryRowsResource:
        return TrajectoryRowsResource(self._client)

    @cached_property
    def scorers(self) -> ScorersResource:
        return ScorersResource(self._client)

    @cached_property
    def queries(self) -> QueriesResource:
        return QueriesResource(self._client)

    @cached_property
    def versions(self) -> VersionsResource:
        return VersionsResource(self._client)

    @cached_property
    def with_raw_response(self) -> EvaluationsResourceWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://www.github.com/wandb/core#accessing-raw-response-data-eg-headers
        """
        return EvaluationsResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> EvaluationsResourceWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://www.github.com/wandb/core#with_streaming_response
        """
        return EvaluationsResourceWithStreamingResponse(self)

    def create(
        self,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        name: str,
        attributes: Dict[str, object] | Omit = omit,
        primary_target_kind: Literal["case", "trajectory"] | Omit = omit,
        source: evaluation_create_params.Source | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> EvaluationCreateResponse:
        """Defines which data and target kind an evaluation uses.

        This operation stores a
        definition. It does not run a model or calculate scores.

        When `source` is omitted, creates an empty live Dataset in the same transaction.
        To use existing data, choose one source:

        - **Fixed:** Set `source.kind` to `fixed` and provide
          `source.dataset_version_id` to evaluate a specific dataset version.
        - **Live:** Set `source.kind` to `live` and provide `source.dataset_id` to
          follow a dataset's current head.

        Provide only the ID for the selected source kind. A source outside the requested
        scope returns 404. Attributes are stored as canonical JSON. An exact retry with
        the same idempotency key returns the original response.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          attributes: Metadata object of at most 16384 canonical JSON bytes. Every number must fit in
              a 64-bit float.

          primary_target_kind: Which rows this evaluation lists. A case evaluation supports evaluation rows,
              row comparisons, and eval tables. A trajectory evaluation supports trajectory
              rows. Saved queries choose their own target_kind and run on either.

          source: Omit to create an empty live Dataset for this Evaluation.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluations", namespace=namespace, scope_id=scope_id
            ),
            body=maybe_transform(
                {
                    "name": name,
                    "attributes": attributes,
                    "primary_target_kind": primary_target_kind,
                    "source": source,
                },
                evaluation_create_params.EvaluationCreateParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=EvaluationCreateResponse,
        )

    def update(
        self,
        evaluation_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        attributes: Dict[str, object] | Omit = omit,
        name: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> EvaluationUpdateResponse:
        """Replaces the evaluation's name, attributes, or both.

        Omitted fields keep their
        values, and attributes are replaced as a whole object. Attributes of more than
        16384 canonical JSON bytes, or with a number outside the 64-bit float range,
        return 400. A body without either field is rejected. The source, primary target
        kind, evaluation versions, saved queries, and metrics are unchanged. Concurrent
        updates are last-writer-wins. A retry with the same Idempotency-Key replays the
        first response.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          attributes: Replaces the attributes as a whole object. Omit to keep them.

          name: Replaces the name. Omit to keep it.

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
        if not evaluation_id:
            raise ValueError(f"Expected a non-empty value for `evaluation_id` but received {evaluation_id!r}")
        return self._patch(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluations/{evaluation_id}",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_id=evaluation_id,
            ),
            body=maybe_transform(
                {
                    "attributes": attributes,
                    "name": name,
                },
                evaluation_update_params.EvaluationUpdateParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=EvaluationUpdateResponse,
        )

    def list(
        self,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        created_after: Union[str, datetime] | Omit = omit,
        created_before: Union[str, datetime] | Omit = omit,
        created_within: str | Omit = omit,
        cursor: str | Omit = omit,
        dataset_id: str | Omit = omit,
        dataset_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        filter: str | Omit = omit,
        limit: int | Omit = omit,
        name: str | Omit = omit,
        name_contains: str | Omit = omit,
        own_only: bool | Omit = omit,
        tags: Optional[SequenceNotStr[str]] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> EvaluationListResponse:
        """
        Returns evaluations in creation order, including evaluations created through the
        evaluation table API. Supplied discovery filters are combined before pagination.
        A scope with no matching evaluations returns an empty page. `created_before`
        must be later than `created_after` when both are supplied. `created_within`
        cannot be combined with `created_after` or `created_before`. It is measured back
        from the time of the first page's request, and `next_cursor` carries that time,
        so every page of the query has the same lower bound. When `tags` is supplied, a
        request may return fewer than `limit` items (including zero) with a non-empty
        `next_cursor`, because a deployment without attribute index reads scans a
        bounded number of candidate evaluations. Keep paging until `next_cursor` is
        empty. Own-only filtering returns 501 until the creator metadata schema is
        installed. `filter` returns 501 until the deployment turns on attribute index
        reads.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          created_after: Return evaluations created strictly after this RFC 3339 timestamp, whose UTC
              year must be between 1000 and 9999.

          created_before: Return evaluations created strictly before this RFC 3339 timestamp, whose UTC
              year must be between 1000 and 9999.

          created_within: Return evaluations created within this ISO 8601 day duration before the first
              page's request time, from P1D to P366D, such as P7D.

          cursor: The previous response's next_cursor value. Omit for the first page.

          dataset_id: Return evaluations sourced from this Dataset, including live sources and fixed
              versions of the Dataset.

          dataset_ids: Comma-separated Dataset IDs. Return evaluations sourced from any of these
              Datasets, including live sources and fixed versions. An ID that names no Dataset
              in the scope returns 404, and a repeated dataset_ids parameter returns 422.

          filter: Attribute filter over a.<key> columns, with attributes.<key> as an alias and
              JSON-quoted keys such as a."prompt version". Each comparison takes a JSON
              string, number, boolean, or null. = keeps evaluations whose attribute is exactly
              the value, and != keeps the rest, including evaluations without that value. A
              list never equals a single value, so = skips an evaluation whose attribute is a
              list and != keeps it. a.<key> = null keeps evaluations whose attribute is
              missing or null, or holds a value the index does not hold, which counts as no
              value: an object, a string longer than 1,024 characters, an empty list, a list
              of more than 1,000 elements, or a list without a string, number, or boolean
              element. != null keeps the rest. <, <=, >, and >= compare numbers or strings of
              the same type and skip lists. Numbers compare as 64-bit floats, so integers
              above 2^53 that round to the same float compare equal. : keeps evaluations whose
              attribute equals the value or holds it as a list element. In a string compared
              with = or !=, _ matches any run of characters, and \\** and \\ match a literal _
              and \\.. Join comparisons with AND or OR, using parentheses to mix them, and
              negate one with NOT or -. A filter has at most 100 comparisons and 64 KiB of
              JSON values.

          limit: Maximum number of results to return in one page.

          name: Return only evaluations with exactly this name, including evaluation tables.

          name_contains: Return only evaluations whose name contains this text, ignoring case.

          own_only: Return only evaluations created by the authenticated user. Evaluations without
              recorded creator attribution do not match. Requires the creator metadata schema.

          tags: Comma-separated tags in one parameter. Return only evaluations whose tags
              attribute equals or contains at least one of them. Each tag is 1 to 256
              characters of valid UTF-8. A tag that contains a comma cannot be filtered on,
              and a repeated tags parameter returns 422. While attribute index reads are on,
              an evaluation whose tags attribute is a list of more than 1,000 elements matches
              no tag.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        if namespace is None:
            namespace = self._client._get_namespace_path_param()
        if not namespace:
            raise ValueError(f"Expected a non-empty value for `namespace` but received {namespace!r}")
        if scope_id is None:
            scope_id = self._client._get_scope_id_path_param()
        if not scope_id:
            raise ValueError(f"Expected a non-empty value for `scope_id` but received {scope_id!r}")
        return self._get(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluations", namespace=namespace, scope_id=scope_id
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query=maybe_transform(
                    {
                        "created_after": created_after,
                        "created_before": created_before,
                        "created_within": created_within,
                        "cursor": cursor,
                        "dataset_id": dataset_id,
                        "dataset_ids": dataset_ids,
                        "filter": filter,
                        "limit": limit,
                        "name": name,
                        "name_contains": name_contains,
                        "own_only": own_only,
                        "tags": tags,
                    },
                    evaluation_list_params.EvaluationListParams,
                ),
            ),
            cast_to=EvaluationListResponse,
        )

    def delete(
        self,
        evaluation_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> None:
        """Soft-deletes the evaluation.

        It, its evaluation versions, saved queries, saved
        views, query results, metrics, rows, trajectory rows, and evaluation table
        routes then return 404, and writes to them are rejected with 404. Its source
        dataset and its scores are unchanged. An absent or already deleted evaluation
        returns 404. A retry with the same Idempotency-Key replays the first response.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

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
        if not evaluation_id:
            raise ValueError(f"Expected a non-empty value for `evaluation_id` but received {evaluation_id!r}")
        extra_headers = {"Accept": "*/*", **(extra_headers or {})}
        return self._delete(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluations/{evaluation_id}",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_id=evaluation_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=NoneType,
        )

    def get(
        self,
        evaluation_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> EvaluationGetResponse:
        """
        Returns the evaluation definition in the same form as the create response,
        reflecting any updates to its name or attributes while its source and primary
        target kind stay fixed. An evaluation that does not exist or is outside the
        requested scope returns 404.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        if namespace is None:
            namespace = self._client._get_namespace_path_param()
        if not namespace:
            raise ValueError(f"Expected a non-empty value for `namespace` but received {namespace!r}")
        if scope_id is None:
            scope_id = self._client._get_scope_id_path_param()
        if not scope_id:
            raise ValueError(f"Expected a non-empty value for `scope_id` but received {scope_id!r}")
        if not evaluation_id:
            raise ValueError(f"Expected a non-empty value for `evaluation_id` but received {evaluation_id!r}")
        return self._get(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluations/{evaluation_id}",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_id=evaluation_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers, extra_query=extra_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=EvaluationGetResponse,
        )

    def group(
        self,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        group_by: str,
        aggregation: Literal["mean", "sum", "min", "max", "count", "stddev"] | Omit = omit,
        cursor: str | Omit = omit,
        filters: evaluation_group_params.Filters | Omit = omit,
        limit: int | Omit = omit,
        metrics: SequenceNotStr[str] | Omit = omit,
        scorer_versions: Dict[str, str] | Omit = omit,
        sort: evaluation_group_params.Sort | Omit = omit,
        unscored_reason_field: str | Omit = omit,
        weighting: Literal["equal", "pooled"] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> EvaluationGroupResponse:
        """
        Groups the evaluations that match `filters` by one field and aggregates their
        Score and reported metrics per group, giving each run equal weight or pooling
        the scored targets of Score metrics. This operation does not change the
        evaluations.

        Each group returns its run count, source Datasets, member runs, and for each
        metric the aggregated value with the min, max, and sample standard deviation of
        its runs' values. A Score metric also counts the group's scored and total
        targets. A run's targets are its primary target kind: Cases, or Trajectories
        with children included. Score metrics read each run's latest data: the targets
        of its live Dataset head or fixed DatasetVersion, and the newest Score per
        target published by the cutoff. The No value group, with a null key, comes last
        whatever the sort.

        One request groups at most 1,000 evaluations. Filters that match more return
        400, so narrow them. Without attribute index reads, a `tags` filter where 1,000
        or more evaluations match the other filters also returns 400. Each page
        recomputes the groups from the evaluations that match when it is read, and reads
        metrics at the first page's cutoff. A cursor works only with the filters,
        grouping, aggregation, sort, metrics, unscored reason field, weighting, and
        scorer versions that produced it.

        Own-only filtering returns 501 until the creator metadata schema is installed,
        and `filters.filter` returns 501 until the deployment turns on attribute index
        reads.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          group_by: Field to group by: dataset for the source Dataset, model for the reported metric
              subject, tag for each element of the tags attribute, or a.<key> for a run
              attribute, with attributes.<key> as an alias and JSON-quoted keys such as
              a."prompt version". A list attribute puts a run in one group per distinct
              element. A run without the attribute, with null, or with a value the attribute
              index does not hold, which is an object, a string longer than 1,024 characters,
              an empty list, a list of more than 1,000 elements, or a list without a string,
              number, or boolean element, joins the No value group, whose key is null. Object
              and list elements of a list are ignored.

          aggregation: How each group combines its runs' values of a metric. count counts the runs that
              report a number for it, and stddev is the sample standard deviation. Under
              pooled weighting, count of a Score metric adds the scored targets of the pooled
              runs.

          cursor: The previous response's next_cursor value. Omit for the first page.

          filters: Run filters, matched as list-evaluations matches its parameters of the same
              names.

          limit: Maximum number of results to return in one page.

          metrics: Metric names to aggregate. A name is a Score metric when a run selects an
              integer, number, or boolean Scorer of that name that accepts the run's primary
              target kind, and a Score metric wins over a reported metric of the same name.
              Otherwise it names a reported metric. Omit to aggregate the first 10 of the
              Score metrics and then the metrics reported as a number, each in ascending name
              order, and the sort metric and the scorer_versions names when they are among the
              others. omitted_metrics and omitted_metric_count then list and count the rest. A
              sort column other than key must be one of these names.

          scorer_versions: Scorer version to pool, by Score metric name, which narrows the metric to the
              runs that select it and counts the others in left_out_runs. Requires pooled
              weighting. A name that is not a Score metric of the matching runs returns 400. A
              version that no matching run selects leaves each group with no value for the
              metric, or 0 with the count aggregation, and counts the group's runs that select
              a Scorer of that name in left_out_runs. When metrics is set, each name must be
              one of them.

          sort: Orders groups by key, their key value, or by a metric's aggregated value.
              Members of each group follow the same metric. Groups and members without a value
              of the metric come after those with one. Omit to order groups by key ascending.

          unscored_reason_field: Case output field, written o.<name>, whose value says why a target is unscored,
              such as o.exception_type. Each Score metric then breaks its unscored targets
              down by that field's value, read from the Case of a run on Cases or from the
              root Case of a Trajectory. A run whose Dataset has no such field counts them
              under null.

          weighting: How a group weights its runs. equal counts each run once. pooled adds up the
              scored targets of a Score metric's runs, so a run with more scored targets
              weighs more, and returns no value for a reported metric, whose method is
              not_poolable. A pooled Score metric pools every run whose Scorer of that name
              has the same value type, whatever its scorer version, with integer and number as
              one type, so runs that each register their own Scorer by name pool together.
              When its runs select both a numeric and a boolean Scorer of that name and
              scorer_versions chooses none, its method is mixed_value_types. Scores belong to
              a target and a scorer version, so a group counts each such Score once, even when
              several of its runs select that scorer version on the same Dataset: count, sum,
              scored, total, unscored_reasons, and the mean read as if one run had scored
              those targets.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluations/groups",
                namespace=namespace,
                scope_id=scope_id,
            ),
            body=maybe_transform(
                {
                    "group_by": group_by,
                    "aggregation": aggregation,
                    "cursor": cursor,
                    "filters": filters,
                    "limit": limit,
                    "metrics": metrics,
                    "scorer_versions": scorer_versions,
                    "sort": sort,
                    "unscored_reason_field": unscored_reason_field,
                    "weighting": weighting,
                },
                evaluation_group_params.EvaluationGroupParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=EvaluationGroupResponse,
        )

    def log(
        self,
        evaluation_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        results: Iterable[evaluation_log_params.Result],
        variant: str,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> EvaluationLogResponse:
        """
        Logs results for one variant to a live case evaluation using canonical dataset
        membership, cases, scorers, and scores. It does not calculate scores. No dataset
        or case IDs are required.

        Results with the same variant and example key reuse one canonical case while it
        belongs to the source dataset, including across requests and evaluations. After
        removal, a fresh log for the same variant and key creates a new case. Supplied
        scores merge with earlier scores. Missing scores leave earlier values unchanged.
        A repeated score uses the latest published value, with later result order
        winning within one request. Scorer names select the evaluation's immutable
        scorer versions. New names infer number, boolean, or string types on first use.
        Existing definitions are never changed by logging.

        A request is limited to 10000 results, 10000 total scores, and 1000 distinct
        scorer names.

        An exact retry with the same Idempotency-Key returns the same IDs. A changed
        payload with that key returns 409. Writes are resumable, not atomic across the
        batch: after an interrupted request, some canonical resources may already be
        visible. Retry the unchanged request with the same key to finish it without
        duplicate examples. If another request is still creating an example, retry after
        publication_pending. A new Idempotency-Key adds scores to the cases currently
        bound to the example keys. Current and frozen evaluation rows use the existing
        read APIs.

        Request bodies must be at most 16 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          variant: Model, agent, prompt, or checkpoint shared by these results. Leading and
              trailing whitespace are not allowed.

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
        if not evaluation_id:
            raise ValueError(f"Expected a non-empty value for `evaluation_id` but received {evaluation_id!r}")
        return self._post(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluations/{evaluation_id}/log",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_id=evaluation_id,
            ),
            body=maybe_transform(
                {
                    "results": results,
                    "variant": variant,
                },
                evaluation_log_params.EvaluationLogParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=EvaluationLogResponse,
        )


class AsyncEvaluationsResource(AsyncAPIResource):
    @cached_property
    def progress(self) -> AsyncProgressResource:
        return AsyncProgressResource(self._client)

    @cached_property
    def scores(self) -> AsyncScoresResource:
        return AsyncScoresResource(self._client)

    @cached_property
    def metrics(self) -> AsyncMetricsResource:
        return AsyncMetricsResource(self._client)

    @cached_property
    def score_metrics(self) -> AsyncScoreMetricsResource:
        return AsyncScoreMetricsResource(self._client)

    @cached_property
    def rows(self) -> AsyncRowsResource:
        return AsyncRowsResource(self._client)

    @cached_property
    def trajectory_rows(self) -> AsyncTrajectoryRowsResource:
        return AsyncTrajectoryRowsResource(self._client)

    @cached_property
    def scorers(self) -> AsyncScorersResource:
        return AsyncScorersResource(self._client)

    @cached_property
    def queries(self) -> AsyncQueriesResource:
        return AsyncQueriesResource(self._client)

    @cached_property
    def versions(self) -> AsyncVersionsResource:
        return AsyncVersionsResource(self._client)

    @cached_property
    def with_raw_response(self) -> AsyncEvaluationsResourceWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://www.github.com/wandb/core#accessing-raw-response-data-eg-headers
        """
        return AsyncEvaluationsResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncEvaluationsResourceWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://www.github.com/wandb/core#with_streaming_response
        """
        return AsyncEvaluationsResourceWithStreamingResponse(self)

    async def create(
        self,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        name: str,
        attributes: Dict[str, object] | Omit = omit,
        primary_target_kind: Literal["case", "trajectory"] | Omit = omit,
        source: evaluation_create_params.Source | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> EvaluationCreateResponse:
        """Defines which data and target kind an evaluation uses.

        This operation stores a
        definition. It does not run a model or calculate scores.

        When `source` is omitted, creates an empty live Dataset in the same transaction.
        To use existing data, choose one source:

        - **Fixed:** Set `source.kind` to `fixed` and provide
          `source.dataset_version_id` to evaluate a specific dataset version.
        - **Live:** Set `source.kind` to `live` and provide `source.dataset_id` to
          follow a dataset's current head.

        Provide only the ID for the selected source kind. A source outside the requested
        scope returns 404. Attributes are stored as canonical JSON. An exact retry with
        the same idempotency key returns the original response.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          attributes: Metadata object of at most 16384 canonical JSON bytes. Every number must fit in
              a 64-bit float.

          primary_target_kind: Which rows this evaluation lists. A case evaluation supports evaluation rows,
              row comparisons, and eval tables. A trajectory evaluation supports trajectory
              rows. Saved queries choose their own target_kind and run on either.

          source: Omit to create an empty live Dataset for this Evaluation.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluations", namespace=namespace, scope_id=scope_id
            ),
            body=await async_maybe_transform(
                {
                    "name": name,
                    "attributes": attributes,
                    "primary_target_kind": primary_target_kind,
                    "source": source,
                },
                evaluation_create_params.EvaluationCreateParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=EvaluationCreateResponse,
        )

    async def update(
        self,
        evaluation_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        attributes: Dict[str, object] | Omit = omit,
        name: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> EvaluationUpdateResponse:
        """Replaces the evaluation's name, attributes, or both.

        Omitted fields keep their
        values, and attributes are replaced as a whole object. Attributes of more than
        16384 canonical JSON bytes, or with a number outside the 64-bit float range,
        return 400. A body without either field is rejected. The source, primary target
        kind, evaluation versions, saved queries, and metrics are unchanged. Concurrent
        updates are last-writer-wins. A retry with the same Idempotency-Key replays the
        first response.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          attributes: Replaces the attributes as a whole object. Omit to keep them.

          name: Replaces the name. Omit to keep it.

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
        if not evaluation_id:
            raise ValueError(f"Expected a non-empty value for `evaluation_id` but received {evaluation_id!r}")
        return await self._patch(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluations/{evaluation_id}",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_id=evaluation_id,
            ),
            body=await async_maybe_transform(
                {
                    "attributes": attributes,
                    "name": name,
                },
                evaluation_update_params.EvaluationUpdateParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=EvaluationUpdateResponse,
        )

    async def list(
        self,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        created_after: Union[str, datetime] | Omit = omit,
        created_before: Union[str, datetime] | Omit = omit,
        created_within: str | Omit = omit,
        cursor: str | Omit = omit,
        dataset_id: str | Omit = omit,
        dataset_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        filter: str | Omit = omit,
        limit: int | Omit = omit,
        name: str | Omit = omit,
        name_contains: str | Omit = omit,
        own_only: bool | Omit = omit,
        tags: Optional[SequenceNotStr[str]] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> EvaluationListResponse:
        """
        Returns evaluations in creation order, including evaluations created through the
        evaluation table API. Supplied discovery filters are combined before pagination.
        A scope with no matching evaluations returns an empty page. `created_before`
        must be later than `created_after` when both are supplied. `created_within`
        cannot be combined with `created_after` or `created_before`. It is measured back
        from the time of the first page's request, and `next_cursor` carries that time,
        so every page of the query has the same lower bound. When `tags` is supplied, a
        request may return fewer than `limit` items (including zero) with a non-empty
        `next_cursor`, because a deployment without attribute index reads scans a
        bounded number of candidate evaluations. Keep paging until `next_cursor` is
        empty. Own-only filtering returns 501 until the creator metadata schema is
        installed. `filter` returns 501 until the deployment turns on attribute index
        reads.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          created_after: Return evaluations created strictly after this RFC 3339 timestamp, whose UTC
              year must be between 1000 and 9999.

          created_before: Return evaluations created strictly before this RFC 3339 timestamp, whose UTC
              year must be between 1000 and 9999.

          created_within: Return evaluations created within this ISO 8601 day duration before the first
              page's request time, from P1D to P366D, such as P7D.

          cursor: The previous response's next_cursor value. Omit for the first page.

          dataset_id: Return evaluations sourced from this Dataset, including live sources and fixed
              versions of the Dataset.

          dataset_ids: Comma-separated Dataset IDs. Return evaluations sourced from any of these
              Datasets, including live sources and fixed versions. An ID that names no Dataset
              in the scope returns 404, and a repeated dataset_ids parameter returns 422.

          filter: Attribute filter over a.<key> columns, with attributes.<key> as an alias and
              JSON-quoted keys such as a."prompt version". Each comparison takes a JSON
              string, number, boolean, or null. = keeps evaluations whose attribute is exactly
              the value, and != keeps the rest, including evaluations without that value. A
              list never equals a single value, so = skips an evaluation whose attribute is a
              list and != keeps it. a.<key> = null keeps evaluations whose attribute is
              missing or null, or holds a value the index does not hold, which counts as no
              value: an object, a string longer than 1,024 characters, an empty list, a list
              of more than 1,000 elements, or a list without a string, number, or boolean
              element. != null keeps the rest. <, <=, >, and >= compare numbers or strings of
              the same type and skip lists. Numbers compare as 64-bit floats, so integers
              above 2^53 that round to the same float compare equal. : keeps evaluations whose
              attribute equals the value or holds it as a list element. In a string compared
              with = or !=, _ matches any run of characters, and \\** and \\ match a literal _
              and \\.. Join comparisons with AND or OR, using parentheses to mix them, and
              negate one with NOT or -. A filter has at most 100 comparisons and 64 KiB of
              JSON values.

          limit: Maximum number of results to return in one page.

          name: Return only evaluations with exactly this name, including evaluation tables.

          name_contains: Return only evaluations whose name contains this text, ignoring case.

          own_only: Return only evaluations created by the authenticated user. Evaluations without
              recorded creator attribution do not match. Requires the creator metadata schema.

          tags: Comma-separated tags in one parameter. Return only evaluations whose tags
              attribute equals or contains at least one of them. Each tag is 1 to 256
              characters of valid UTF-8. A tag that contains a comma cannot be filtered on,
              and a repeated tags parameter returns 422. While attribute index reads are on,
              an evaluation whose tags attribute is a list of more than 1,000 elements matches
              no tag.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        if namespace is None:
            namespace = self._client._get_namespace_path_param()
        if not namespace:
            raise ValueError(f"Expected a non-empty value for `namespace` but received {namespace!r}")
        if scope_id is None:
            scope_id = self._client._get_scope_id_path_param()
        if not scope_id:
            raise ValueError(f"Expected a non-empty value for `scope_id` but received {scope_id!r}")
        return await self._get(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluations", namespace=namespace, scope_id=scope_id
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query=await async_maybe_transform(
                    {
                        "created_after": created_after,
                        "created_before": created_before,
                        "created_within": created_within,
                        "cursor": cursor,
                        "dataset_id": dataset_id,
                        "dataset_ids": dataset_ids,
                        "filter": filter,
                        "limit": limit,
                        "name": name,
                        "name_contains": name_contains,
                        "own_only": own_only,
                        "tags": tags,
                    },
                    evaluation_list_params.EvaluationListParams,
                ),
            ),
            cast_to=EvaluationListResponse,
        )

    async def delete(
        self,
        evaluation_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> None:
        """Soft-deletes the evaluation.

        It, its evaluation versions, saved queries, saved
        views, query results, metrics, rows, trajectory rows, and evaluation table
        routes then return 404, and writes to them are rejected with 404. Its source
        dataset and its scores are unchanged. An absent or already deleted evaluation
        returns 404. A retry with the same Idempotency-Key replays the first response.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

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
        if not evaluation_id:
            raise ValueError(f"Expected a non-empty value for `evaluation_id` but received {evaluation_id!r}")
        extra_headers = {"Accept": "*/*", **(extra_headers or {})}
        return await self._delete(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluations/{evaluation_id}",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_id=evaluation_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=NoneType,
        )

    async def get(
        self,
        evaluation_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> EvaluationGetResponse:
        """
        Returns the evaluation definition in the same form as the create response,
        reflecting any updates to its name or attributes while its source and primary
        target kind stay fixed. An evaluation that does not exist or is outside the
        requested scope returns 404.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          extra_headers: Send extra headers

          extra_query: Add additional query parameters to the request

          extra_body: Add additional JSON properties to the request

          timeout: Override the client-level default timeout for this request, in seconds
        """
        if namespace is None:
            namespace = self._client._get_namespace_path_param()
        if not namespace:
            raise ValueError(f"Expected a non-empty value for `namespace` but received {namespace!r}")
        if scope_id is None:
            scope_id = self._client._get_scope_id_path_param()
        if not scope_id:
            raise ValueError(f"Expected a non-empty value for `scope_id` but received {scope_id!r}")
        if not evaluation_id:
            raise ValueError(f"Expected a non-empty value for `evaluation_id` but received {evaluation_id!r}")
        return await self._get(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluations/{evaluation_id}",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_id=evaluation_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers, extra_query=extra_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=EvaluationGetResponse,
        )

    async def group(
        self,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        group_by: str,
        aggregation: Literal["mean", "sum", "min", "max", "count", "stddev"] | Omit = omit,
        cursor: str | Omit = omit,
        filters: evaluation_group_params.Filters | Omit = omit,
        limit: int | Omit = omit,
        metrics: SequenceNotStr[str] | Omit = omit,
        scorer_versions: Dict[str, str] | Omit = omit,
        sort: evaluation_group_params.Sort | Omit = omit,
        unscored_reason_field: str | Omit = omit,
        weighting: Literal["equal", "pooled"] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> EvaluationGroupResponse:
        """
        Groups the evaluations that match `filters` by one field and aggregates their
        Score and reported metrics per group, giving each run equal weight or pooling
        the scored targets of Score metrics. This operation does not change the
        evaluations.

        Each group returns its run count, source Datasets, member runs, and for each
        metric the aggregated value with the min, max, and sample standard deviation of
        its runs' values. A Score metric also counts the group's scored and total
        targets. A run's targets are its primary target kind: Cases, or Trajectories
        with children included. Score metrics read each run's latest data: the targets
        of its live Dataset head or fixed DatasetVersion, and the newest Score per
        target published by the cutoff. The No value group, with a null key, comes last
        whatever the sort.

        One request groups at most 1,000 evaluations. Filters that match more return
        400, so narrow them. Without attribute index reads, a `tags` filter where 1,000
        or more evaluations match the other filters also returns 400. Each page
        recomputes the groups from the evaluations that match when it is read, and reads
        metrics at the first page's cutoff. A cursor works only with the filters,
        grouping, aggregation, sort, metrics, unscored reason field, weighting, and
        scorer versions that produced it.

        Own-only filtering returns 501 until the creator metadata schema is installed,
        and `filters.filter` returns 501 until the deployment turns on attribute index
        reads.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          group_by: Field to group by: dataset for the source Dataset, model for the reported metric
              subject, tag for each element of the tags attribute, or a.<key> for a run
              attribute, with attributes.<key> as an alias and JSON-quoted keys such as
              a."prompt version". A list attribute puts a run in one group per distinct
              element. A run without the attribute, with null, or with a value the attribute
              index does not hold, which is an object, a string longer than 1,024 characters,
              an empty list, a list of more than 1,000 elements, or a list without a string,
              number, or boolean element, joins the No value group, whose key is null. Object
              and list elements of a list are ignored.

          aggregation: How each group combines its runs' values of a metric. count counts the runs that
              report a number for it, and stddev is the sample standard deviation. Under
              pooled weighting, count of a Score metric adds the scored targets of the pooled
              runs.

          cursor: The previous response's next_cursor value. Omit for the first page.

          filters: Run filters, matched as list-evaluations matches its parameters of the same
              names.

          limit: Maximum number of results to return in one page.

          metrics: Metric names to aggregate. A name is a Score metric when a run selects an
              integer, number, or boolean Scorer of that name that accepts the run's primary
              target kind, and a Score metric wins over a reported metric of the same name.
              Otherwise it names a reported metric. Omit to aggregate the first 10 of the
              Score metrics and then the metrics reported as a number, each in ascending name
              order, and the sort metric and the scorer_versions names when they are among the
              others. omitted_metrics and omitted_metric_count then list and count the rest. A
              sort column other than key must be one of these names.

          scorer_versions: Scorer version to pool, by Score metric name, which narrows the metric to the
              runs that select it and counts the others in left_out_runs. Requires pooled
              weighting. A name that is not a Score metric of the matching runs returns 400. A
              version that no matching run selects leaves each group with no value for the
              metric, or 0 with the count aggregation, and counts the group's runs that select
              a Scorer of that name in left_out_runs. When metrics is set, each name must be
              one of them.

          sort: Orders groups by key, their key value, or by a metric's aggregated value.
              Members of each group follow the same metric. Groups and members without a value
              of the metric come after those with one. Omit to order groups by key ascending.

          unscored_reason_field: Case output field, written o.<name>, whose value says why a target is unscored,
              such as o.exception_type. Each Score metric then breaks its unscored targets
              down by that field's value, read from the Case of a run on Cases or from the
              root Case of a Trajectory. A run whose Dataset has no such field counts them
              under null.

          weighting: How a group weights its runs. equal counts each run once. pooled adds up the
              scored targets of a Score metric's runs, so a run with more scored targets
              weighs more, and returns no value for a reported metric, whose method is
              not_poolable. A pooled Score metric pools every run whose Scorer of that name
              has the same value type, whatever its scorer version, with integer and number as
              one type, so runs that each register their own Scorer by name pool together.
              When its runs select both a numeric and a boolean Scorer of that name and
              scorer_versions chooses none, its method is mixed_value_types. Scores belong to
              a target and a scorer version, so a group counts each such Score once, even when
              several of its runs select that scorer version on the same Dataset: count, sum,
              scored, total, unscored_reasons, and the mean read as if one run had scored
              those targets.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluations/groups",
                namespace=namespace,
                scope_id=scope_id,
            ),
            body=await async_maybe_transform(
                {
                    "group_by": group_by,
                    "aggregation": aggregation,
                    "cursor": cursor,
                    "filters": filters,
                    "limit": limit,
                    "metrics": metrics,
                    "scorer_versions": scorer_versions,
                    "sort": sort,
                    "unscored_reason_field": unscored_reason_field,
                    "weighting": weighting,
                },
                evaluation_group_params.EvaluationGroupParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=EvaluationGroupResponse,
        )

    async def log(
        self,
        evaluation_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        results: Iterable[evaluation_log_params.Result],
        variant: str,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> EvaluationLogResponse:
        """
        Logs results for one variant to a live case evaluation using canonical dataset
        membership, cases, scorers, and scores. It does not calculate scores. No dataset
        or case IDs are required.

        Results with the same variant and example key reuse one canonical case while it
        belongs to the source dataset, including across requests and evaluations. After
        removal, a fresh log for the same variant and key creates a new case. Supplied
        scores merge with earlier scores. Missing scores leave earlier values unchanged.
        A repeated score uses the latest published value, with later result order
        winning within one request. Scorer names select the evaluation's immutable
        scorer versions. New names infer number, boolean, or string types on first use.
        Existing definitions are never changed by logging.

        A request is limited to 10000 results, 10000 total scores, and 1000 distinct
        scorer names.

        An exact retry with the same Idempotency-Key returns the same IDs. A changed
        payload with that key returns 409. Writes are resumable, not atomic across the
        batch: after an interrupted request, some canonical resources may already be
        visible. Retry the unchanged request with the same key to finish it without
        duplicate examples. If another request is still creating an example, retry after
        publication_pending. A new Idempotency-Key adds scores to the cases currently
        bound to the example keys. Current and frozen evaluation rows use the existing
        read APIs.

        Request bodies must be at most 16 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          variant: Model, agent, prompt, or checkpoint shared by these results. Leading and
              trailing whitespace are not allowed.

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
        if not evaluation_id:
            raise ValueError(f"Expected a non-empty value for `evaluation_id` but received {evaluation_id!r}")
        return await self._post(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluations/{evaluation_id}/log",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_id=evaluation_id,
            ),
            body=await async_maybe_transform(
                {
                    "results": results,
                    "variant": variant,
                },
                evaluation_log_params.EvaluationLogParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=EvaluationLogResponse,
        )


class EvaluationsResourceWithRawResponse:
    def __init__(self, evaluations: EvaluationsResource) -> None:
        self._evaluations = evaluations

        self.create = to_raw_response_wrapper(
            evaluations.create,
        )
        self.update = to_raw_response_wrapper(
            evaluations.update,
        )
        self.list = to_raw_response_wrapper(
            evaluations.list,
        )
        self.delete = to_raw_response_wrapper(
            evaluations.delete,
        )
        self.get = to_raw_response_wrapper(
            evaluations.get,
        )
        self.group = to_raw_response_wrapper(
            evaluations.group,
        )
        self.log = to_raw_response_wrapper(
            evaluations.log,
        )

    @cached_property
    def progress(self) -> ProgressResourceWithRawResponse:
        return ProgressResourceWithRawResponse(self._evaluations.progress)

    @cached_property
    def scores(self) -> ScoresResourceWithRawResponse:
        return ScoresResourceWithRawResponse(self._evaluations.scores)

    @cached_property
    def metrics(self) -> MetricsResourceWithRawResponse:
        return MetricsResourceWithRawResponse(self._evaluations.metrics)

    @cached_property
    def score_metrics(self) -> ScoreMetricsResourceWithRawResponse:
        return ScoreMetricsResourceWithRawResponse(self._evaluations.score_metrics)

    @cached_property
    def rows(self) -> RowsResourceWithRawResponse:
        return RowsResourceWithRawResponse(self._evaluations.rows)

    @cached_property
    def trajectory_rows(self) -> TrajectoryRowsResourceWithRawResponse:
        return TrajectoryRowsResourceWithRawResponse(self._evaluations.trajectory_rows)

    @cached_property
    def scorers(self) -> ScorersResourceWithRawResponse:
        return ScorersResourceWithRawResponse(self._evaluations.scorers)

    @cached_property
    def queries(self) -> QueriesResourceWithRawResponse:
        return QueriesResourceWithRawResponse(self._evaluations.queries)

    @cached_property
    def versions(self) -> VersionsResourceWithRawResponse:
        return VersionsResourceWithRawResponse(self._evaluations.versions)


class AsyncEvaluationsResourceWithRawResponse:
    def __init__(self, evaluations: AsyncEvaluationsResource) -> None:
        self._evaluations = evaluations

        self.create = async_to_raw_response_wrapper(
            evaluations.create,
        )
        self.update = async_to_raw_response_wrapper(
            evaluations.update,
        )
        self.list = async_to_raw_response_wrapper(
            evaluations.list,
        )
        self.delete = async_to_raw_response_wrapper(
            evaluations.delete,
        )
        self.get = async_to_raw_response_wrapper(
            evaluations.get,
        )
        self.group = async_to_raw_response_wrapper(
            evaluations.group,
        )
        self.log = async_to_raw_response_wrapper(
            evaluations.log,
        )

    @cached_property
    def progress(self) -> AsyncProgressResourceWithRawResponse:
        return AsyncProgressResourceWithRawResponse(self._evaluations.progress)

    @cached_property
    def scores(self) -> AsyncScoresResourceWithRawResponse:
        return AsyncScoresResourceWithRawResponse(self._evaluations.scores)

    @cached_property
    def metrics(self) -> AsyncMetricsResourceWithRawResponse:
        return AsyncMetricsResourceWithRawResponse(self._evaluations.metrics)

    @cached_property
    def score_metrics(self) -> AsyncScoreMetricsResourceWithRawResponse:
        return AsyncScoreMetricsResourceWithRawResponse(self._evaluations.score_metrics)

    @cached_property
    def rows(self) -> AsyncRowsResourceWithRawResponse:
        return AsyncRowsResourceWithRawResponse(self._evaluations.rows)

    @cached_property
    def trajectory_rows(self) -> AsyncTrajectoryRowsResourceWithRawResponse:
        return AsyncTrajectoryRowsResourceWithRawResponse(self._evaluations.trajectory_rows)

    @cached_property
    def scorers(self) -> AsyncScorersResourceWithRawResponse:
        return AsyncScorersResourceWithRawResponse(self._evaluations.scorers)

    @cached_property
    def queries(self) -> AsyncQueriesResourceWithRawResponse:
        return AsyncQueriesResourceWithRawResponse(self._evaluations.queries)

    @cached_property
    def versions(self) -> AsyncVersionsResourceWithRawResponse:
        return AsyncVersionsResourceWithRawResponse(self._evaluations.versions)


class EvaluationsResourceWithStreamingResponse:
    def __init__(self, evaluations: EvaluationsResource) -> None:
        self._evaluations = evaluations

        self.create = to_streamed_response_wrapper(
            evaluations.create,
        )
        self.update = to_streamed_response_wrapper(
            evaluations.update,
        )
        self.list = to_streamed_response_wrapper(
            evaluations.list,
        )
        self.delete = to_streamed_response_wrapper(
            evaluations.delete,
        )
        self.get = to_streamed_response_wrapper(
            evaluations.get,
        )
        self.group = to_streamed_response_wrapper(
            evaluations.group,
        )
        self.log = to_streamed_response_wrapper(
            evaluations.log,
        )

    @cached_property
    def progress(self) -> ProgressResourceWithStreamingResponse:
        return ProgressResourceWithStreamingResponse(self._evaluations.progress)

    @cached_property
    def scores(self) -> ScoresResourceWithStreamingResponse:
        return ScoresResourceWithStreamingResponse(self._evaluations.scores)

    @cached_property
    def metrics(self) -> MetricsResourceWithStreamingResponse:
        return MetricsResourceWithStreamingResponse(self._evaluations.metrics)

    @cached_property
    def score_metrics(self) -> ScoreMetricsResourceWithStreamingResponse:
        return ScoreMetricsResourceWithStreamingResponse(self._evaluations.score_metrics)

    @cached_property
    def rows(self) -> RowsResourceWithStreamingResponse:
        return RowsResourceWithStreamingResponse(self._evaluations.rows)

    @cached_property
    def trajectory_rows(self) -> TrajectoryRowsResourceWithStreamingResponse:
        return TrajectoryRowsResourceWithStreamingResponse(self._evaluations.trajectory_rows)

    @cached_property
    def scorers(self) -> ScorersResourceWithStreamingResponse:
        return ScorersResourceWithStreamingResponse(self._evaluations.scorers)

    @cached_property
    def queries(self) -> QueriesResourceWithStreamingResponse:
        return QueriesResourceWithStreamingResponse(self._evaluations.queries)

    @cached_property
    def versions(self) -> VersionsResourceWithStreamingResponse:
        return VersionsResourceWithStreamingResponse(self._evaluations.versions)


class AsyncEvaluationsResourceWithStreamingResponse:
    def __init__(self, evaluations: AsyncEvaluationsResource) -> None:
        self._evaluations = evaluations

        self.create = async_to_streamed_response_wrapper(
            evaluations.create,
        )
        self.update = async_to_streamed_response_wrapper(
            evaluations.update,
        )
        self.list = async_to_streamed_response_wrapper(
            evaluations.list,
        )
        self.delete = async_to_streamed_response_wrapper(
            evaluations.delete,
        )
        self.get = async_to_streamed_response_wrapper(
            evaluations.get,
        )
        self.group = async_to_streamed_response_wrapper(
            evaluations.group,
        )
        self.log = async_to_streamed_response_wrapper(
            evaluations.log,
        )

    @cached_property
    def progress(self) -> AsyncProgressResourceWithStreamingResponse:
        return AsyncProgressResourceWithStreamingResponse(self._evaluations.progress)

    @cached_property
    def scores(self) -> AsyncScoresResourceWithStreamingResponse:
        return AsyncScoresResourceWithStreamingResponse(self._evaluations.scores)

    @cached_property
    def metrics(self) -> AsyncMetricsResourceWithStreamingResponse:
        return AsyncMetricsResourceWithStreamingResponse(self._evaluations.metrics)

    @cached_property
    def score_metrics(self) -> AsyncScoreMetricsResourceWithStreamingResponse:
        return AsyncScoreMetricsResourceWithStreamingResponse(self._evaluations.score_metrics)

    @cached_property
    def rows(self) -> AsyncRowsResourceWithStreamingResponse:
        return AsyncRowsResourceWithStreamingResponse(self._evaluations.rows)

    @cached_property
    def trajectory_rows(self) -> AsyncTrajectoryRowsResourceWithStreamingResponse:
        return AsyncTrajectoryRowsResourceWithStreamingResponse(self._evaluations.trajectory_rows)

    @cached_property
    def scorers(self) -> AsyncScorersResourceWithStreamingResponse:
        return AsyncScorersResourceWithStreamingResponse(self._evaluations.scorers)

    @cached_property
    def queries(self) -> AsyncQueriesResourceWithStreamingResponse:
        return AsyncQueriesResourceWithStreamingResponse(self._evaluations.queries)

    @cached_property
    def versions(self) -> AsyncVersionsResourceWithStreamingResponse:
        return AsyncVersionsResourceWithStreamingResponse(self._evaluations.versions)

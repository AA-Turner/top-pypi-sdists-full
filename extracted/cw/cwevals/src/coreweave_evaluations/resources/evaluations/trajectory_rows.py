# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

import httpx

from ..._types import Body, Omit, Query, Headers, NotGiven, omit, not_given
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
from ...types.evaluations import trajectory_row_get_params, trajectory_row_list_params, trajectory_row_search_params
from ...types.evaluations.trajectory_row_get_response import TrajectoryRowGetResponse
from ...types.evaluations.trajectory_row_list_response import TrajectoryRowListResponse
from ...types.evaluations.trajectory_row_search_response import TrajectoryRowSearchResponse

__all__ = ["TrajectoryRowsResource", "AsyncTrajectoryRowsResource"]


class TrajectoryRowsResource(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> TrajectoryRowsResourceWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://www.github.com/wandb/core#accessing-raw-response-data-eg-headers
        """
        return TrajectoryRowsResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> TrajectoryRowsResourceWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://www.github.com/wandb/core#with_streaming_response
        """
        return TrajectoryRowsResourceWithStreamingResponse(self)

    def list(
        self,
        evaluation_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        cursor: str | Omit = omit,
        filter: str | Omit = omit,
        include_score_attributes: bool | Omit = omit,
        limit: int | Omit = omit,
        order_by: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> TrajectoryRowListResponse:
        """Reads the evaluation's latest data without cutting an evaluation version.

        The
        rows are the trajectories published to a live evaluation's dataset head, or in a
        fixed evaluation's dataset version, that match `filter`, in `order_by` order or
        else in the order the trajectories were created. Child trajectories are rows
        too. Each row holds the trajectory, its root case, and the newest published
        score of each scorer the evaluation selects. The evaluation's
        `primary_target_kind` must be `trajectory`.

        Use these column names in `filter` and `order_by`:

        - `name`, `depth`, `parent_trajectory_id`, `rollout_role`, or
          `evaluated_trajectory_id` for the trajectory's own fields.
          `parent_trajectory_id` is null for a top-level trajectory, `rollout_role` is
          null when the trajectory has no rollout context, and `evaluated_trajectory_id`
          is null when not set. Compare `parent_trajectory_id` and
          `evaluated_trajectory_id` with a whole trajectory ID in either letter case.
          Any other string, including a wildcard pattern, returns 400. Exact
          `rollout_role` comparisons accept `evaluated_rollout`, `child_agent`, `judge`,
          or null. An unknown role returns 400. Wildcard filters still match role text.
        - `variant`, `i.<name>`, or `o.<name>` for the root case's variant or one of its
          input or output fields.
        - `s.<name>` for the trajectory's score from a selected scorer.

        `input`, `output`, and `score` are also accepted as the longer forms of `i`,
        `o`, and `s`. Filtering and sorting happen before pagination.

        Pass the returned `next_cursor` as `cursor`, with the same `filter` and
        `order_by`, to read the next page. The last page has no `next_cursor`. The first
        page pins that data, and later pages read the same trajectories and scores. If
        the evaluation's scorer selection changes between pages, a continuation returns
        400 and the read must start again without a cursor.

        Filtering or sorting by `rollout_role` or `evaluated_trajectory_id` returns 501
        until the ClickHouse rollout-context schema is installed.

        The encoded request target (path and query string) must be at most 8000 bytes.
        Larger requests return 414 URI Too Long with error code `request_uri_too_long`.
        Retry the same parameters through the corresponding POST
        `/trajectory-rows/search` operation.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          cursor: The previous response's next_cursor value. Omit for the first page.

          filter: Selects rows using column comparisons joined with AND, OR, and NOT. Parentheses
              group expressions. NOT and - bind tighter than AND and OR, and mixing AND and OR
              at one level needs parentheses. Parentheses nest at most 32 deep. A number
              compares numerically with an integer input, output, or score column.

              For string comparisons with = or !=, use these patterns:

                  *    matches zero or more characters

              - matches a literal asterisk \\ matches a literal backslash

              When rows are cases, the predicate tags:"<name>" matches a case that has that
              tag.

              A filter can contain at most 100 predicates and 65,536 bytes of normalized JSON
              literals in total.

              Example:

                  variant = "model-a" AND i.split = "test"

          include_score_attributes: Include each score's attributes object in the response, such as judge
              rationales. Omit or set to false to leave score attributes out.

          limit: Maximum number of results to return in one page.

          order_by: Column to sort by, optionally followed by desc for descending order. Without
              desc, sorting is ascending. Rows cannot be sorted by tags. Omit to use the
              operation's standard order.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluations/{evaluation_id}/trajectory-rows",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_id=evaluation_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query=maybe_transform(
                    {
                        "cursor": cursor,
                        "filter": filter,
                        "include_score_attributes": include_score_attributes,
                        "limit": limit,
                        "order_by": order_by,
                    },
                    trajectory_row_list_params.TrajectoryRowListParams,
                ),
            ),
            cast_to=TrajectoryRowListResponse,
        )

    def get(
        self,
        trajectory_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        evaluation_id: str,
        include_score_attributes: bool | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> TrajectoryRowGetResponse:
        """Returns the trajectory's row as a new list-trajectory-rows read returns it.

        Each
        read sees the scores published by then, so two reads can differ. The trajectory
        must be in the evaluation's dataset: published to a live evaluation's dataset
        head, or in a fixed evaluation's dataset version. Child trajectories are rows
        too. Any other trajectory returns 404. The evaluation's `primary_target_kind`
        must be `trajectory`.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          include_score_attributes: Include each score's attributes object in the response, such as judge
              rationales. Omit or set to false to leave score attributes out.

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
        if not trajectory_id:
            raise ValueError(f"Expected a non-empty value for `trajectory_id` but received {trajectory_id!r}")
        return self._get(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluations/{evaluation_id}/trajectory-rows/{trajectory_id}",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_id=evaluation_id,
                trajectory_id=trajectory_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query=maybe_transform(
                    {"include_score_attributes": include_score_attributes},
                    trajectory_row_get_params.TrajectoryRowGetParams,
                ),
            ),
            cast_to=TrajectoryRowGetResponse,
        )

    def search(
        self,
        evaluation_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        cursor: str | Omit = omit,
        filter: str | Omit = omit,
        include_score_attributes: bool | Omit = omit,
        limit: int | Omit = omit,
        order_by: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> TrajectoryRowSearchResponse:
        """
        Reads the same latest trajectory rows as list-trajectory-rows, with `filter`,
        `order_by`, `limit`, and `cursor` in a JSON body. `filter` and `order_by` take
        the same columns, and a `next_cursor` from either operation continues on the
        other with the same `filter` and `order_by`. Filtering and sorting happen before
        pagination.

        Filtering or sorting by `rollout_role` or `evaluated_trajectory_id` returns 501
        until the ClickHouse rollout-context schema is installed.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          cursor: The previous response's next_cursor value. Omit for the first page.

          filter: Selects rows using column comparisons joined with AND, OR, and NOT. Parentheses
              group expressions. NOT and - bind tighter than AND and OR, and mixing AND and OR
              at one level needs parentheses. Parentheses nest at most 32 deep. A number
              compares numerically with an integer input, output, or score column.

              For string comparisons with = or !=, use these patterns:

                  *    matches zero or more characters

              - matches a literal asterisk \\ matches a literal backslash

              When rows are cases, the predicate tags:"<name>" matches a case that has that
              tag.

              A filter can contain at most 100 predicates and 65,536 bytes of normalized JSON
              literals in total.

              Example:

                  variant = "model-a" AND i.split = "test"

          include_score_attributes: Include each score's attributes object in the response, such as judge
              rationales. Omit or set to false to leave score attributes out.

          limit: Maximum number of results to return in one page.

          order_by: Column to sort by, optionally followed by desc for descending order. Without
              desc, sorting is ascending. Rows cannot be sorted by tags. Omit to use the
              operation's standard order.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluations/{evaluation_id}/trajectory-rows/search",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_id=evaluation_id,
            ),
            body=maybe_transform(
                {
                    "cursor": cursor,
                    "filter": filter,
                    "include_score_attributes": include_score_attributes,
                    "limit": limit,
                    "order_by": order_by,
                },
                trajectory_row_search_params.TrajectoryRowSearchParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=TrajectoryRowSearchResponse,
        )


class AsyncTrajectoryRowsResource(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncTrajectoryRowsResourceWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://www.github.com/wandb/core#accessing-raw-response-data-eg-headers
        """
        return AsyncTrajectoryRowsResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncTrajectoryRowsResourceWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://www.github.com/wandb/core#with_streaming_response
        """
        return AsyncTrajectoryRowsResourceWithStreamingResponse(self)

    async def list(
        self,
        evaluation_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        cursor: str | Omit = omit,
        filter: str | Omit = omit,
        include_score_attributes: bool | Omit = omit,
        limit: int | Omit = omit,
        order_by: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> TrajectoryRowListResponse:
        """Reads the evaluation's latest data without cutting an evaluation version.

        The
        rows are the trajectories published to a live evaluation's dataset head, or in a
        fixed evaluation's dataset version, that match `filter`, in `order_by` order or
        else in the order the trajectories were created. Child trajectories are rows
        too. Each row holds the trajectory, its root case, and the newest published
        score of each scorer the evaluation selects. The evaluation's
        `primary_target_kind` must be `trajectory`.

        Use these column names in `filter` and `order_by`:

        - `name`, `depth`, `parent_trajectory_id`, `rollout_role`, or
          `evaluated_trajectory_id` for the trajectory's own fields.
          `parent_trajectory_id` is null for a top-level trajectory, `rollout_role` is
          null when the trajectory has no rollout context, and `evaluated_trajectory_id`
          is null when not set. Compare `parent_trajectory_id` and
          `evaluated_trajectory_id` with a whole trajectory ID in either letter case.
          Any other string, including a wildcard pattern, returns 400. Exact
          `rollout_role` comparisons accept `evaluated_rollout`, `child_agent`, `judge`,
          or null. An unknown role returns 400. Wildcard filters still match role text.
        - `variant`, `i.<name>`, or `o.<name>` for the root case's variant or one of its
          input or output fields.
        - `s.<name>` for the trajectory's score from a selected scorer.

        `input`, `output`, and `score` are also accepted as the longer forms of `i`,
        `o`, and `s`. Filtering and sorting happen before pagination.

        Pass the returned `next_cursor` as `cursor`, with the same `filter` and
        `order_by`, to read the next page. The last page has no `next_cursor`. The first
        page pins that data, and later pages read the same trajectories and scores. If
        the evaluation's scorer selection changes between pages, a continuation returns
        400 and the read must start again without a cursor.

        Filtering or sorting by `rollout_role` or `evaluated_trajectory_id` returns 501
        until the ClickHouse rollout-context schema is installed.

        The encoded request target (path and query string) must be at most 8000 bytes.
        Larger requests return 414 URI Too Long with error code `request_uri_too_long`.
        Retry the same parameters through the corresponding POST
        `/trajectory-rows/search` operation.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          cursor: The previous response's next_cursor value. Omit for the first page.

          filter: Selects rows using column comparisons joined with AND, OR, and NOT. Parentheses
              group expressions. NOT and - bind tighter than AND and OR, and mixing AND and OR
              at one level needs parentheses. Parentheses nest at most 32 deep. A number
              compares numerically with an integer input, output, or score column.

              For string comparisons with = or !=, use these patterns:

                  *    matches zero or more characters

              - matches a literal asterisk \\ matches a literal backslash

              When rows are cases, the predicate tags:"<name>" matches a case that has that
              tag.

              A filter can contain at most 100 predicates and 65,536 bytes of normalized JSON
              literals in total.

              Example:

                  variant = "model-a" AND i.split = "test"

          include_score_attributes: Include each score's attributes object in the response, such as judge
              rationales. Omit or set to false to leave score attributes out.

          limit: Maximum number of results to return in one page.

          order_by: Column to sort by, optionally followed by desc for descending order. Without
              desc, sorting is ascending. Rows cannot be sorted by tags. Omit to use the
              operation's standard order.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluations/{evaluation_id}/trajectory-rows",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_id=evaluation_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query=await async_maybe_transform(
                    {
                        "cursor": cursor,
                        "filter": filter,
                        "include_score_attributes": include_score_attributes,
                        "limit": limit,
                        "order_by": order_by,
                    },
                    trajectory_row_list_params.TrajectoryRowListParams,
                ),
            ),
            cast_to=TrajectoryRowListResponse,
        )

    async def get(
        self,
        trajectory_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        evaluation_id: str,
        include_score_attributes: bool | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> TrajectoryRowGetResponse:
        """Returns the trajectory's row as a new list-trajectory-rows read returns it.

        Each
        read sees the scores published by then, so two reads can differ. The trajectory
        must be in the evaluation's dataset: published to a live evaluation's dataset
        head, or in a fixed evaluation's dataset version. Child trajectories are rows
        too. Any other trajectory returns 404. The evaluation's `primary_target_kind`
        must be `trajectory`.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          include_score_attributes: Include each score's attributes object in the response, such as judge
              rationales. Omit or set to false to leave score attributes out.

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
        if not trajectory_id:
            raise ValueError(f"Expected a non-empty value for `trajectory_id` but received {trajectory_id!r}")
        return await self._get(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluations/{evaluation_id}/trajectory-rows/{trajectory_id}",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_id=evaluation_id,
                trajectory_id=trajectory_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query=await async_maybe_transform(
                    {"include_score_attributes": include_score_attributes},
                    trajectory_row_get_params.TrajectoryRowGetParams,
                ),
            ),
            cast_to=TrajectoryRowGetResponse,
        )

    async def search(
        self,
        evaluation_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        cursor: str | Omit = omit,
        filter: str | Omit = omit,
        include_score_attributes: bool | Omit = omit,
        limit: int | Omit = omit,
        order_by: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> TrajectoryRowSearchResponse:
        """
        Reads the same latest trajectory rows as list-trajectory-rows, with `filter`,
        `order_by`, `limit`, and `cursor` in a JSON body. `filter` and `order_by` take
        the same columns, and a `next_cursor` from either operation continues on the
        other with the same `filter` and `order_by`. Filtering and sorting happen before
        pagination.

        Filtering or sorting by `rollout_role` or `evaluated_trajectory_id` returns 501
        until the ClickHouse rollout-context schema is installed.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          cursor: The previous response's next_cursor value. Omit for the first page.

          filter: Selects rows using column comparisons joined with AND, OR, and NOT. Parentheses
              group expressions. NOT and - bind tighter than AND and OR, and mixing AND and OR
              at one level needs parentheses. Parentheses nest at most 32 deep. A number
              compares numerically with an integer input, output, or score column.

              For string comparisons with = or !=, use these patterns:

                  *    matches zero or more characters

              - matches a literal asterisk \\ matches a literal backslash

              When rows are cases, the predicate tags:"<name>" matches a case that has that
              tag.

              A filter can contain at most 100 predicates and 65,536 bytes of normalized JSON
              literals in total.

              Example:

                  variant = "model-a" AND i.split = "test"

          include_score_attributes: Include each score's attributes object in the response, such as judge
              rationales. Omit or set to false to leave score attributes out.

          limit: Maximum number of results to return in one page.

          order_by: Column to sort by, optionally followed by desc for descending order. Without
              desc, sorting is ascending. Rows cannot be sorted by tags. Omit to use the
              operation's standard order.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluations/{evaluation_id}/trajectory-rows/search",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_id=evaluation_id,
            ),
            body=await async_maybe_transform(
                {
                    "cursor": cursor,
                    "filter": filter,
                    "include_score_attributes": include_score_attributes,
                    "limit": limit,
                    "order_by": order_by,
                },
                trajectory_row_search_params.TrajectoryRowSearchParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=TrajectoryRowSearchResponse,
        )


class TrajectoryRowsResourceWithRawResponse:
    def __init__(self, trajectory_rows: TrajectoryRowsResource) -> None:
        self._trajectory_rows = trajectory_rows

        self.list = to_raw_response_wrapper(
            trajectory_rows.list,
        )
        self.get = to_raw_response_wrapper(
            trajectory_rows.get,
        )
        self.search = to_raw_response_wrapper(
            trajectory_rows.search,
        )


class AsyncTrajectoryRowsResourceWithRawResponse:
    def __init__(self, trajectory_rows: AsyncTrajectoryRowsResource) -> None:
        self._trajectory_rows = trajectory_rows

        self.list = async_to_raw_response_wrapper(
            trajectory_rows.list,
        )
        self.get = async_to_raw_response_wrapper(
            trajectory_rows.get,
        )
        self.search = async_to_raw_response_wrapper(
            trajectory_rows.search,
        )


class TrajectoryRowsResourceWithStreamingResponse:
    def __init__(self, trajectory_rows: TrajectoryRowsResource) -> None:
        self._trajectory_rows = trajectory_rows

        self.list = to_streamed_response_wrapper(
            trajectory_rows.list,
        )
        self.get = to_streamed_response_wrapper(
            trajectory_rows.get,
        )
        self.search = to_streamed_response_wrapper(
            trajectory_rows.search,
        )


class AsyncTrajectoryRowsResourceWithStreamingResponse:
    def __init__(self, trajectory_rows: AsyncTrajectoryRowsResource) -> None:
        self._trajectory_rows = trajectory_rows

        self.list = async_to_streamed_response_wrapper(
            trajectory_rows.list,
        )
        self.get = async_to_streamed_response_wrapper(
            trajectory_rows.get,
        )
        self.search = async_to_streamed_response_wrapper(
            trajectory_rows.search,
        )

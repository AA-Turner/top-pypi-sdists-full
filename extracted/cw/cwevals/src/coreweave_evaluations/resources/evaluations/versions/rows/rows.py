# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Optional

import httpx

from .compare import (
    CompareResource,
    AsyncCompareResource,
    CompareResourceWithRawResponse,
    AsyncCompareResourceWithRawResponse,
    CompareResourceWithStreamingResponse,
    AsyncCompareResourceWithStreamingResponse,
)
from ....._types import Body, Omit, Query, Headers, NotGiven, omit, not_given
from ....._utils import path_template, maybe_transform, async_maybe_transform
from ....._compat import cached_property
from ....._resource import SyncAPIResource, AsyncAPIResource
from ....._response import (
    to_raw_response_wrapper,
    to_streamed_response_wrapper,
    async_to_raw_response_wrapper,
    async_to_streamed_response_wrapper,
)
from ....._base_client import make_request_options
from .....types.evaluations.versions import row_list_params, row_search_params
from .....types.evaluations.versions.row_list_response import RowListResponse
from .....types.evaluations.versions.row_search_response import RowSearchResponse

__all__ = ["RowsResource", "AsyncRowsResource"]


class RowsResource(SyncAPIResource):
    @cached_property
    def compare(self) -> CompareResource:
        return CompareResource(self._client)

    @cached_property
    def with_raw_response(self) -> RowsResourceWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://www.github.com/wandb/core#accessing-raw-response-data-eg-headers
        """
        return RowsResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> RowsResourceWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://www.github.com/wandb/core#with_streaming_response
        """
        return RowsResourceWithStreamingResponse(self)

    def list(
        self,
        evaluation_version_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        columns: str | Omit = omit,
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
    ) -> RowListResponse:
        """
        Returns cases and their selected scores from the frozen evaluation version.
        Filtering and sorting happen before pagination.

        Use these column names in `filter` and `order_by`:

        - `variant` or `example_key` for the row's model/checkpoint label or external
          example reference.
        - `i.<name>` for an input field.
        - `o.<name>` for an output field.
        - `s.<name>` for a score column.
        - `tags:"<name>"` in `filter` only to match cases carrying that tag.

        `input`, `output`, and `score` are also accepted as the longer forms of `i`,
        `o`, and `s`. Quote field names that are not identifiers and escape them as JSON
        strings.

        Column selection changes the response shape without changing which rows match or
        their order. Selected names resolve against the queried dataset version and
        scorer versions, including JSON-valued columns. Fixed row fields and complete
        attributes remain present. Exact selections return empty input/output objects
        for unselected categories and non-object values, and an empty scores array when
        no scores are selected. Missing fields and scores are omitted. Explicit nulls
        remain present. Filters and sorting can use hidden columns. Cursors bind row
        membership and ordering independently of column selection, so callers can change
        columns while reading the same page or continuing a traversal.

        The encoded request target (path and query string) must be at most 8000 bytes.
        Larger requests return 414 URI Too Long with error code `request_uri_too_long`.
        Retry the same parameters through the corresponding POST `/rows/search`
        operation.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          columns: Comma-separated i.<name>, o.<name>, or s.<name> selectors with
              input/output/score aliases and JSON-quoted names, such as i."two words". Omit,
              leave blank, or use _ for all dynamic columns. Use none for zero. Unknown names,
              duplicate selectors after alias normalization, and lists combining selectors
              with _ or none are rejected.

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
        if not evaluation_version_id:
            raise ValueError(
                f"Expected a non-empty value for `evaluation_version_id` but received {evaluation_version_id!r}"
            )
        return self._get(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-versions/{evaluation_version_id}/rows",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_version_id=evaluation_version_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query=maybe_transform(
                    {
                        "columns": columns,
                        "cursor": cursor,
                        "filter": filter,
                        "include_score_attributes": include_score_attributes,
                        "limit": limit,
                        "order_by": order_by,
                    },
                    row_list_params.RowListParams,
                ),
            ),
            cast_to=RowListResponse,
        )

    def search(
        self,
        evaluation_version_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        columns: Optional[row_search_params.Columns] | Omit = omit,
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
    ) -> RowSearchResponse:
        """
        Returns the same frozen rows as the GET rows operation, with the filter, sort
        order, and pagination parameters supplied in a JSON body.

        Filtering and sorting happen before pagination. This operation does not create a
        saved query.

        Column selection changes the response shape without changing which rows match or
        their order. Selected names resolve against the queried dataset version and
        scorer versions, including JSON-valued columns. Fixed row fields and complete
        attributes remain present. Exact selections return empty input/output objects
        for unselected categories and non-object values, and an empty scores array when
        no scores are selected. Missing fields and scores are omitted. Explicit nulls
        remain present. Filters and sorting can use hidden columns. Cursors bind row
        membership and ordering independently of column selection, so callers can change
        columns while reading the same page or continuing a traversal.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          columns: Input, output, and score field selections. Omit for all dynamic columns. An
              empty object selects none. Omitted categories select none. Fixed row fields and
              attributes remain present.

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
        if not evaluation_version_id:
            raise ValueError(
                f"Expected a non-empty value for `evaluation_version_id` but received {evaluation_version_id!r}"
            )
        return self._post(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-versions/{evaluation_version_id}/rows/search",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_version_id=evaluation_version_id,
            ),
            body=maybe_transform(
                {
                    "columns": columns,
                    "cursor": cursor,
                    "filter": filter,
                    "include_score_attributes": include_score_attributes,
                    "limit": limit,
                    "order_by": order_by,
                },
                row_search_params.RowSearchParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=RowSearchResponse,
        )


class AsyncRowsResource(AsyncAPIResource):
    @cached_property
    def compare(self) -> AsyncCompareResource:
        return AsyncCompareResource(self._client)

    @cached_property
    def with_raw_response(self) -> AsyncRowsResourceWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://www.github.com/wandb/core#accessing-raw-response-data-eg-headers
        """
        return AsyncRowsResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncRowsResourceWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://www.github.com/wandb/core#with_streaming_response
        """
        return AsyncRowsResourceWithStreamingResponse(self)

    async def list(
        self,
        evaluation_version_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        columns: str | Omit = omit,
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
    ) -> RowListResponse:
        """
        Returns cases and their selected scores from the frozen evaluation version.
        Filtering and sorting happen before pagination.

        Use these column names in `filter` and `order_by`:

        - `variant` or `example_key` for the row's model/checkpoint label or external
          example reference.
        - `i.<name>` for an input field.
        - `o.<name>` for an output field.
        - `s.<name>` for a score column.
        - `tags:"<name>"` in `filter` only to match cases carrying that tag.

        `input`, `output`, and `score` are also accepted as the longer forms of `i`,
        `o`, and `s`. Quote field names that are not identifiers and escape them as JSON
        strings.

        Column selection changes the response shape without changing which rows match or
        their order. Selected names resolve against the queried dataset version and
        scorer versions, including JSON-valued columns. Fixed row fields and complete
        attributes remain present. Exact selections return empty input/output objects
        for unselected categories and non-object values, and an empty scores array when
        no scores are selected. Missing fields and scores are omitted. Explicit nulls
        remain present. Filters and sorting can use hidden columns. Cursors bind row
        membership and ordering independently of column selection, so callers can change
        columns while reading the same page or continuing a traversal.

        The encoded request target (path and query string) must be at most 8000 bytes.
        Larger requests return 414 URI Too Long with error code `request_uri_too_long`.
        Retry the same parameters through the corresponding POST `/rows/search`
        operation.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          columns: Comma-separated i.<name>, o.<name>, or s.<name> selectors with
              input/output/score aliases and JSON-quoted names, such as i."two words". Omit,
              leave blank, or use _ for all dynamic columns. Use none for zero. Unknown names,
              duplicate selectors after alias normalization, and lists combining selectors
              with _ or none are rejected.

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
        if not evaluation_version_id:
            raise ValueError(
                f"Expected a non-empty value for `evaluation_version_id` but received {evaluation_version_id!r}"
            )
        return await self._get(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-versions/{evaluation_version_id}/rows",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_version_id=evaluation_version_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query=await async_maybe_transform(
                    {
                        "columns": columns,
                        "cursor": cursor,
                        "filter": filter,
                        "include_score_attributes": include_score_attributes,
                        "limit": limit,
                        "order_by": order_by,
                    },
                    row_list_params.RowListParams,
                ),
            ),
            cast_to=RowListResponse,
        )

    async def search(
        self,
        evaluation_version_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        columns: Optional[row_search_params.Columns] | Omit = omit,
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
    ) -> RowSearchResponse:
        """
        Returns the same frozen rows as the GET rows operation, with the filter, sort
        order, and pagination parameters supplied in a JSON body.

        Filtering and sorting happen before pagination. This operation does not create a
        saved query.

        Column selection changes the response shape without changing which rows match or
        their order. Selected names resolve against the queried dataset version and
        scorer versions, including JSON-valued columns. Fixed row fields and complete
        attributes remain present. Exact selections return empty input/output objects
        for unselected categories and non-object values, and an empty scores array when
        no scores are selected. Missing fields and scores are omitted. Explicit nulls
        remain present. Filters and sorting can use hidden columns. Cursors bind row
        membership and ordering independently of column selection, so callers can change
        columns while reading the same page or continuing a traversal.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          columns: Input, output, and score field selections. Omit for all dynamic columns. An
              empty object selects none. Omitted categories select none. Fixed row fields and
              attributes remain present.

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
        if not evaluation_version_id:
            raise ValueError(
                f"Expected a non-empty value for `evaluation_version_id` but received {evaluation_version_id!r}"
            )
        return await self._post(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-versions/{evaluation_version_id}/rows/search",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_version_id=evaluation_version_id,
            ),
            body=await async_maybe_transform(
                {
                    "columns": columns,
                    "cursor": cursor,
                    "filter": filter,
                    "include_score_attributes": include_score_attributes,
                    "limit": limit,
                    "order_by": order_by,
                },
                row_search_params.RowSearchParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=RowSearchResponse,
        )


class RowsResourceWithRawResponse:
    def __init__(self, rows: RowsResource) -> None:
        self._rows = rows

        self.list = to_raw_response_wrapper(
            rows.list,
        )
        self.search = to_raw_response_wrapper(
            rows.search,
        )

    @cached_property
    def compare(self) -> CompareResourceWithRawResponse:
        return CompareResourceWithRawResponse(self._rows.compare)


class AsyncRowsResourceWithRawResponse:
    def __init__(self, rows: AsyncRowsResource) -> None:
        self._rows = rows

        self.list = async_to_raw_response_wrapper(
            rows.list,
        )
        self.search = async_to_raw_response_wrapper(
            rows.search,
        )

    @cached_property
    def compare(self) -> AsyncCompareResourceWithRawResponse:
        return AsyncCompareResourceWithRawResponse(self._rows.compare)


class RowsResourceWithStreamingResponse:
    def __init__(self, rows: RowsResource) -> None:
        self._rows = rows

        self.list = to_streamed_response_wrapper(
            rows.list,
        )
        self.search = to_streamed_response_wrapper(
            rows.search,
        )

    @cached_property
    def compare(self) -> CompareResourceWithStreamingResponse:
        return CompareResourceWithStreamingResponse(self._rows.compare)


class AsyncRowsResourceWithStreamingResponse:
    def __init__(self, rows: AsyncRowsResource) -> None:
        self._rows = rows

        self.list = async_to_streamed_response_wrapper(
            rows.list,
        )
        self.search = async_to_streamed_response_wrapper(
            rows.search,
        )

    @cached_property
    def compare(self) -> AsyncCompareResourceWithStreamingResponse:
        return AsyncCompareResourceWithStreamingResponse(self._rows.compare)

# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

import httpx

from .cases import (
    CasesResource,
    AsyncCasesResource,
    CasesResourceWithRawResponse,
    AsyncCasesResourceWithRawResponse,
    CasesResourceWithStreamingResponse,
    AsyncCasesResourceWithStreamingResponse,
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
from .....types.datasets.versions import trajectory_list_params, trajectory_search_params
from .....types.datasets.versions.trajectory_get_response import TrajectoryGetResponse
from .....types.datasets.versions.trajectory_list_response import TrajectoryListResponse
from .....types.datasets.versions.trajectory_search_response import TrajectorySearchResponse

__all__ = ["TrajectoriesResource", "AsyncTrajectoriesResource"]


class TrajectoriesResource(SyncAPIResource):
    @cached_property
    def cases(self) -> CasesResource:
        return CasesResource(self._client)

    @cached_property
    def with_raw_response(self) -> TrajectoriesResourceWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://www.github.com/wandb/core#accessing-raw-response-data-eg-headers
        """
        return TrajectoriesResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> TrajectoriesResourceWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://www.github.com/wandb/core#with_streaming_response
        """
        return TrajectoriesResourceWithStreamingResponse(self)

    def list(
        self,
        dataset_version_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        cursor: str | Omit = omit,
        filter: str | Omit = omit,
        limit: int | Omit = omit,
        order_by: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> TrajectoryListResponse:
        """
        Returns the version's trajectories, top-level and nested, in the order they were
        created unless `order_by` is set.

        - A published version uses its recorded publication cutoff. Trajectories added
          later are not included.
        - A pending version uses the scope's latest published commit on each request.
          Later pages can include newly published trajectories. With `order_by`, a newly
          published trajectory that sorts before the cursor is not returned.

        `filter` and `order_by` accept `name`, `depth`, `parent_trajectory_id`, and
        `trajectory_variant`. `parent_trajectory_id` is null for a top-level trajectory.
        `trajectory_variant` is the trajectory's own variant, not its root case's, and
        is null for a trajectory created without one. A null sorts last in either
        direction. Trajectories with equal sort values stay in creation order.

        Pass the returned `next_cursor` as `cursor` to read the next page, with the same
        `filter` and `order_by`. The last page has no `next_cursor`.

        The encoded request target (path and query string) must be at most 8000 bytes.
        Larger requests return 414 URI Too Long with error code `request_uri_too_long`.
        Retry the same parameters through the corresponding POST `/trajectories/search`
        operation.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          cursor: The previous response's next_cursor value. Omit for the first page.

          filter: Selects trajectories using comparisons on name, depth, parent_trajectory_id, and
              trajectory_variant joined with AND, OR, and NOT. A top-level trajectory's
              parent_trajectory_id is null. trajectory_variant is the trajectory's own
              variant, not its root case's, and is null for a trajectory created without one.
              Compare parent_trajectory_id with null or a whole trajectory ID in either letter
              case. Any other string, including a wildcard pattern, returns 400. Parentheses
              group expressions. NOT and - bind tighter than AND and OR, and mixing AND and OR
              at one level needs parentheses. Parentheses nest at most 32 deep.

              For name and trajectory_variant comparisons with = or !=, use these patterns:

                  *    matches zero or more characters

              - matches a literal asterisk \\ matches a literal backslash

              A filter can contain at most 100 predicates and 65,536 bytes of normalized JSON
              literals in total.

              Example:

                  depth = 0

          limit: Maximum number of results to return in one page.

          order_by: name, depth, parent_trajectory_id, or trajectory_variant, optionally followed by
              desc for descending order. Without desc, sorting is ascending. Omit to list
              trajectories in the order they were created.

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
        if not dataset_version_id:
            raise ValueError(f"Expected a non-empty value for `dataset_version_id` but received {dataset_version_id!r}")
        return self._get(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/dataset-versions/{dataset_version_id}/trajectories",
                namespace=namespace,
                scope_id=scope_id,
                dataset_version_id=dataset_version_id,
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
                        "limit": limit,
                        "order_by": order_by,
                    },
                    trajectory_list_params.TrajectoryListParams,
                ),
            ),
            cast_to=TrajectoryListResponse,
        )

    def get(
        self,
        trajectory_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        dataset_version_id: str,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> TrajectoryGetResponse:
        """
        Returns one trajectory when the dataset version holds it, and 404 otherwise.

        - A published version uses its recorded publication cutoff. A trajectory created
          later returns 404.
        - A pending version uses the scope's latest published commit.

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
        if not dataset_version_id:
            raise ValueError(f"Expected a non-empty value for `dataset_version_id` but received {dataset_version_id!r}")
        if not trajectory_id:
            raise ValueError(f"Expected a non-empty value for `trajectory_id` but received {trajectory_id!r}")
        return self._get(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/dataset-versions/{dataset_version_id}/trajectories/{trajectory_id}",
                namespace=namespace,
                scope_id=scope_id,
                dataset_version_id=dataset_version_id,
                trajectory_id=trajectory_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers, extra_query=extra_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=TrajectoryGetResponse,
        )

    def search(
        self,
        dataset_version_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        cursor: str | Omit = omit,
        filter: str | Omit = omit,
        limit: int | Omit = omit,
        order_by: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> TrajectorySearchResponse:
        """
        Returns the same trajectories as list-dataset-version-trajectories, with the
        filter, sort order, and pagination parameters supplied in a JSON body. Use this
        operation when the parameters are too large for a URL.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          cursor: The previous response's next_cursor value. Omit for the first page.

          filter: Selects trajectories using comparisons on name, depth, parent_trajectory_id, and
              trajectory_variant joined with AND, OR, and NOT. A top-level trajectory's
              parent_trajectory_id is null. trajectory_variant is the trajectory's own
              variant, not its root case's, and is null for a trajectory created without one.
              Compare parent_trajectory_id with null or a whole trajectory ID in either letter
              case. Any other string, including a wildcard pattern, returns 400. Parentheses
              group expressions. NOT and - bind tighter than AND and OR, and mixing AND and OR
              at one level needs parentheses. Parentheses nest at most 32 deep.

              For name and trajectory_variant comparisons with = or !=, use these patterns:

                  *    matches zero or more characters

              - matches a literal asterisk \\ matches a literal backslash

              A filter can contain at most 100 predicates and 65,536 bytes of normalized JSON
              literals in total.

              Example:

                  depth = 0

          limit: Maximum number of results to return in one page.

          order_by: name, depth, parent_trajectory_id, or trajectory_variant, optionally followed by
              desc for descending order. Without desc, sorting is ascending. Omit to list
              trajectories in the order they were created.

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
        if not dataset_version_id:
            raise ValueError(f"Expected a non-empty value for `dataset_version_id` but received {dataset_version_id!r}")
        return self._post(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/dataset-versions/{dataset_version_id}/trajectories/search",
                namespace=namespace,
                scope_id=scope_id,
                dataset_version_id=dataset_version_id,
            ),
            body=maybe_transform(
                {
                    "cursor": cursor,
                    "filter": filter,
                    "limit": limit,
                    "order_by": order_by,
                },
                trajectory_search_params.TrajectorySearchParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=TrajectorySearchResponse,
        )


class AsyncTrajectoriesResource(AsyncAPIResource):
    @cached_property
    def cases(self) -> AsyncCasesResource:
        return AsyncCasesResource(self._client)

    @cached_property
    def with_raw_response(self) -> AsyncTrajectoriesResourceWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://www.github.com/wandb/core#accessing-raw-response-data-eg-headers
        """
        return AsyncTrajectoriesResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncTrajectoriesResourceWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://www.github.com/wandb/core#with_streaming_response
        """
        return AsyncTrajectoriesResourceWithStreamingResponse(self)

    async def list(
        self,
        dataset_version_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        cursor: str | Omit = omit,
        filter: str | Omit = omit,
        limit: int | Omit = omit,
        order_by: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> TrajectoryListResponse:
        """
        Returns the version's trajectories, top-level and nested, in the order they were
        created unless `order_by` is set.

        - A published version uses its recorded publication cutoff. Trajectories added
          later are not included.
        - A pending version uses the scope's latest published commit on each request.
          Later pages can include newly published trajectories. With `order_by`, a newly
          published trajectory that sorts before the cursor is not returned.

        `filter` and `order_by` accept `name`, `depth`, `parent_trajectory_id`, and
        `trajectory_variant`. `parent_trajectory_id` is null for a top-level trajectory.
        `trajectory_variant` is the trajectory's own variant, not its root case's, and
        is null for a trajectory created without one. A null sorts last in either
        direction. Trajectories with equal sort values stay in creation order.

        Pass the returned `next_cursor` as `cursor` to read the next page, with the same
        `filter` and `order_by`. The last page has no `next_cursor`.

        The encoded request target (path and query string) must be at most 8000 bytes.
        Larger requests return 414 URI Too Long with error code `request_uri_too_long`.
        Retry the same parameters through the corresponding POST `/trajectories/search`
        operation.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          cursor: The previous response's next_cursor value. Omit for the first page.

          filter: Selects trajectories using comparisons on name, depth, parent_trajectory_id, and
              trajectory_variant joined with AND, OR, and NOT. A top-level trajectory's
              parent_trajectory_id is null. trajectory_variant is the trajectory's own
              variant, not its root case's, and is null for a trajectory created without one.
              Compare parent_trajectory_id with null or a whole trajectory ID in either letter
              case. Any other string, including a wildcard pattern, returns 400. Parentheses
              group expressions. NOT and - bind tighter than AND and OR, and mixing AND and OR
              at one level needs parentheses. Parentheses nest at most 32 deep.

              For name and trajectory_variant comparisons with = or !=, use these patterns:

                  *    matches zero or more characters

              - matches a literal asterisk \\ matches a literal backslash

              A filter can contain at most 100 predicates and 65,536 bytes of normalized JSON
              literals in total.

              Example:

                  depth = 0

          limit: Maximum number of results to return in one page.

          order_by: name, depth, parent_trajectory_id, or trajectory_variant, optionally followed by
              desc for descending order. Without desc, sorting is ascending. Omit to list
              trajectories in the order they were created.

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
        if not dataset_version_id:
            raise ValueError(f"Expected a non-empty value for `dataset_version_id` but received {dataset_version_id!r}")
        return await self._get(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/dataset-versions/{dataset_version_id}/trajectories",
                namespace=namespace,
                scope_id=scope_id,
                dataset_version_id=dataset_version_id,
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
                        "limit": limit,
                        "order_by": order_by,
                    },
                    trajectory_list_params.TrajectoryListParams,
                ),
            ),
            cast_to=TrajectoryListResponse,
        )

    async def get(
        self,
        trajectory_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        dataset_version_id: str,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> TrajectoryGetResponse:
        """
        Returns one trajectory when the dataset version holds it, and 404 otherwise.

        - A published version uses its recorded publication cutoff. A trajectory created
          later returns 404.
        - A pending version uses the scope's latest published commit.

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
        if not dataset_version_id:
            raise ValueError(f"Expected a non-empty value for `dataset_version_id` but received {dataset_version_id!r}")
        if not trajectory_id:
            raise ValueError(f"Expected a non-empty value for `trajectory_id` but received {trajectory_id!r}")
        return await self._get(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/dataset-versions/{dataset_version_id}/trajectories/{trajectory_id}",
                namespace=namespace,
                scope_id=scope_id,
                dataset_version_id=dataset_version_id,
                trajectory_id=trajectory_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers, extra_query=extra_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=TrajectoryGetResponse,
        )

    async def search(
        self,
        dataset_version_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        cursor: str | Omit = omit,
        filter: str | Omit = omit,
        limit: int | Omit = omit,
        order_by: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> TrajectorySearchResponse:
        """
        Returns the same trajectories as list-dataset-version-trajectories, with the
        filter, sort order, and pagination parameters supplied in a JSON body. Use this
        operation when the parameters are too large for a URL.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          cursor: The previous response's next_cursor value. Omit for the first page.

          filter: Selects trajectories using comparisons on name, depth, parent_trajectory_id, and
              trajectory_variant joined with AND, OR, and NOT. A top-level trajectory's
              parent_trajectory_id is null. trajectory_variant is the trajectory's own
              variant, not its root case's, and is null for a trajectory created without one.
              Compare parent_trajectory_id with null or a whole trajectory ID in either letter
              case. Any other string, including a wildcard pattern, returns 400. Parentheses
              group expressions. NOT and - bind tighter than AND and OR, and mixing AND and OR
              at one level needs parentheses. Parentheses nest at most 32 deep.

              For name and trajectory_variant comparisons with = or !=, use these patterns:

                  *    matches zero or more characters

              - matches a literal asterisk \\ matches a literal backslash

              A filter can contain at most 100 predicates and 65,536 bytes of normalized JSON
              literals in total.

              Example:

                  depth = 0

          limit: Maximum number of results to return in one page.

          order_by: name, depth, parent_trajectory_id, or trajectory_variant, optionally followed by
              desc for descending order. Without desc, sorting is ascending. Omit to list
              trajectories in the order they were created.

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
        if not dataset_version_id:
            raise ValueError(f"Expected a non-empty value for `dataset_version_id` but received {dataset_version_id!r}")
        return await self._post(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/dataset-versions/{dataset_version_id}/trajectories/search",
                namespace=namespace,
                scope_id=scope_id,
                dataset_version_id=dataset_version_id,
            ),
            body=await async_maybe_transform(
                {
                    "cursor": cursor,
                    "filter": filter,
                    "limit": limit,
                    "order_by": order_by,
                },
                trajectory_search_params.TrajectorySearchParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=TrajectorySearchResponse,
        )


class TrajectoriesResourceWithRawResponse:
    def __init__(self, trajectories: TrajectoriesResource) -> None:
        self._trajectories = trajectories

        self.list = to_raw_response_wrapper(
            trajectories.list,
        )
        self.get = to_raw_response_wrapper(
            trajectories.get,
        )
        self.search = to_raw_response_wrapper(
            trajectories.search,
        )

    @cached_property
    def cases(self) -> CasesResourceWithRawResponse:
        return CasesResourceWithRawResponse(self._trajectories.cases)


class AsyncTrajectoriesResourceWithRawResponse:
    def __init__(self, trajectories: AsyncTrajectoriesResource) -> None:
        self._trajectories = trajectories

        self.list = async_to_raw_response_wrapper(
            trajectories.list,
        )
        self.get = async_to_raw_response_wrapper(
            trajectories.get,
        )
        self.search = async_to_raw_response_wrapper(
            trajectories.search,
        )

    @cached_property
    def cases(self) -> AsyncCasesResourceWithRawResponse:
        return AsyncCasesResourceWithRawResponse(self._trajectories.cases)


class TrajectoriesResourceWithStreamingResponse:
    def __init__(self, trajectories: TrajectoriesResource) -> None:
        self._trajectories = trajectories

        self.list = to_streamed_response_wrapper(
            trajectories.list,
        )
        self.get = to_streamed_response_wrapper(
            trajectories.get,
        )
        self.search = to_streamed_response_wrapper(
            trajectories.search,
        )

    @cached_property
    def cases(self) -> CasesResourceWithStreamingResponse:
        return CasesResourceWithStreamingResponse(self._trajectories.cases)


class AsyncTrajectoriesResourceWithStreamingResponse:
    def __init__(self, trajectories: AsyncTrajectoriesResource) -> None:
        self._trajectories = trajectories

        self.list = async_to_streamed_response_wrapper(
            trajectories.list,
        )
        self.get = async_to_streamed_response_wrapper(
            trajectories.get,
        )
        self.search = async_to_streamed_response_wrapper(
            trajectories.search,
        )

    @cached_property
    def cases(self) -> AsyncCasesResourceWithStreamingResponse:
        return AsyncCasesResourceWithStreamingResponse(self._trajectories.cases)

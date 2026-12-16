# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

import httpx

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
from .....types.datasets.versions.trajectories import case_list_params
from .....types.datasets.versions.trajectories.case_list_response import CaseListResponse

__all__ = ["CasesResource", "AsyncCasesResource"]


class CasesResource(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> CasesResourceWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://www.github.com/wandb/core#accessing-raw-response-data-eg-headers
        """
        return CasesResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> CasesResourceWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://www.github.com/wandb/core#with_streaming_response
        """
        return CasesResourceWithStreamingResponse(self)

    def list(
        self,
        trajectory_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        dataset_version_id: str,
        cursor: str | Omit = omit,
        limit: int | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> CaseListResponse:
        """
        Returns the trajectory's cases as list-trajectory-cases does, read at the
        dataset version's cutoff, so cases and child trajectories published after the
        version was cut are not listed. Cases removed from the dataset by the cutoff are
        left out, so a page can hold fewer cases than `limit`, or none, while
        `next_cursor` continues. A trajectory the version does not hold returns 404.

        - A published version uses its recorded publication cutoff.
        - A pending version uses the scope's latest published commit on each request.
          Later pages can include newly published cases.

        Pass the returned `next_cursor` as `cursor` to read the next page. The last page
        has no `next_cursor`.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          cursor: The previous response's next_cursor value. Omit for the first page.

          limit: Maximum number of results to return in one page.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/dataset-versions/{dataset_version_id}/trajectories/{trajectory_id}/cases",
                namespace=namespace,
                scope_id=scope_id,
                dataset_version_id=dataset_version_id,
                trajectory_id=trajectory_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query=maybe_transform(
                    {
                        "cursor": cursor,
                        "limit": limit,
                    },
                    case_list_params.CaseListParams,
                ),
            ),
            cast_to=CaseListResponse,
        )


class AsyncCasesResource(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncCasesResourceWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://www.github.com/wandb/core#accessing-raw-response-data-eg-headers
        """
        return AsyncCasesResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncCasesResourceWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://www.github.com/wandb/core#with_streaming_response
        """
        return AsyncCasesResourceWithStreamingResponse(self)

    async def list(
        self,
        trajectory_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        dataset_version_id: str,
        cursor: str | Omit = omit,
        limit: int | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> CaseListResponse:
        """
        Returns the trajectory's cases as list-trajectory-cases does, read at the
        dataset version's cutoff, so cases and child trajectories published after the
        version was cut are not listed. Cases removed from the dataset by the cutoff are
        left out, so a page can hold fewer cases than `limit`, or none, while
        `next_cursor` continues. A trajectory the version does not hold returns 404.

        - A published version uses its recorded publication cutoff.
        - A pending version uses the scope's latest published commit on each request.
          Later pages can include newly published cases.

        Pass the returned `next_cursor` as `cursor` to read the next page. The last page
        has no `next_cursor`.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          cursor: The previous response's next_cursor value. Omit for the first page.

          limit: Maximum number of results to return in one page.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/dataset-versions/{dataset_version_id}/trajectories/{trajectory_id}/cases",
                namespace=namespace,
                scope_id=scope_id,
                dataset_version_id=dataset_version_id,
                trajectory_id=trajectory_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                query=await async_maybe_transform(
                    {
                        "cursor": cursor,
                        "limit": limit,
                    },
                    case_list_params.CaseListParams,
                ),
            ),
            cast_to=CaseListResponse,
        )


class CasesResourceWithRawResponse:
    def __init__(self, cases: CasesResource) -> None:
        self._cases = cases

        self.list = to_raw_response_wrapper(
            cases.list,
        )


class AsyncCasesResourceWithRawResponse:
    def __init__(self, cases: AsyncCasesResource) -> None:
        self._cases = cases

        self.list = async_to_raw_response_wrapper(
            cases.list,
        )


class CasesResourceWithStreamingResponse:
    def __init__(self, cases: CasesResource) -> None:
        self._cases = cases

        self.list = to_streamed_response_wrapper(
            cases.list,
        )


class AsyncCasesResourceWithStreamingResponse:
    def __init__(self, cases: AsyncCasesResource) -> None:
        self._cases = cases

        self.list = async_to_streamed_response_wrapper(
            cases.list,
        )

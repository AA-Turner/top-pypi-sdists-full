# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

import httpx

from ..._types import Body, Query, Headers, NotGiven, not_given
from ..._utils import path_template
from ..._compat import cached_property
from ..._resource import SyncAPIResource, AsyncAPIResource
from ..._response import (
    to_raw_response_wrapper,
    to_streamed_response_wrapper,
    async_to_raw_response_wrapper,
    async_to_streamed_response_wrapper,
)
from ..._base_client import make_request_options
from ...types.evaluations.progress_get_response import ProgressGetResponse

__all__ = ["ProgressResource", "AsyncProgressResource"]


class ProgressResource(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> ProgressResourceWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://www.github.com/wandb/core#accessing-raw-response-data-eg-headers
        """
        return ProgressResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> ProgressResourceWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://www.github.com/wandb/core#with_streaming_response
        """
        return ProgressResourceWithStreamingResponse(self)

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
    ) -> ProgressGetResponse:
        """Counts published score cells across a fixed dataset version without listing
        rows.

        Rewriting a score for the same row and selected scorer version does not
        add another cell. The totals describe score coverage, not whether the evaluation
        is running or has finished.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluations/{evaluation_id}/progress",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_id=evaluation_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers, extra_query=extra_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=ProgressGetResponse,
        )


class AsyncProgressResource(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncProgressResourceWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://www.github.com/wandb/core#accessing-raw-response-data-eg-headers
        """
        return AsyncProgressResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncProgressResourceWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://www.github.com/wandb/core#with_streaming_response
        """
        return AsyncProgressResourceWithStreamingResponse(self)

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
    ) -> ProgressGetResponse:
        """Counts published score cells across a fixed dataset version without listing
        rows.

        Rewriting a score for the same row and selected scorer version does not
        add another cell. The totals describe score coverage, not whether the evaluation
        is running or has finished.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluations/{evaluation_id}/progress",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_id=evaluation_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers, extra_query=extra_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=ProgressGetResponse,
        )


class ProgressResourceWithRawResponse:
    def __init__(self, progress: ProgressResource) -> None:
        self._progress = progress

        self.get = to_raw_response_wrapper(
            progress.get,
        )


class AsyncProgressResourceWithRawResponse:
    def __init__(self, progress: AsyncProgressResource) -> None:
        self._progress = progress

        self.get = async_to_raw_response_wrapper(
            progress.get,
        )


class ProgressResourceWithStreamingResponse:
    def __init__(self, progress: ProgressResource) -> None:
        self._progress = progress

        self.get = to_streamed_response_wrapper(
            progress.get,
        )


class AsyncProgressResourceWithStreamingResponse:
    def __init__(self, progress: AsyncProgressResource) -> None:
        self._progress = progress

        self.get = async_to_streamed_response_wrapper(
            progress.get,
        )

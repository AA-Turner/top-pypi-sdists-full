# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Optional

import httpx

from ....._types import Body, Omit, Query, Headers, NotGiven, SequenceNotStr, omit, not_given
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
from .....types.evaluations.versions.trajectories import turn_list_params
from .....types.evaluations.versions.trajectories.turn_list_response import TurnListResponse

__all__ = ["TurnsResource", "AsyncTurnsResource"]


class TurnsResource(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> TurnsResourceWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://www.github.com/wandb/core#accessing-raw-response-data-eg-headers
        """
        return TurnsResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> TurnsResourceWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://www.github.com/wandb/core#with_streaming_response
        """
        return TurnsResourceWithStreamingResponse(self)

    def list(
        self,
        trajectory_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        evaluation_version_id: str,
        cursor: str | Omit = omit,
        include_children: bool | Omit = omit,
        limit: int | Omit = omit,
        scorer_version_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> TurnListResponse:
        """
        Returns a trajectory's turn cases from the evaluation version's frozen dataset
        version in creation order. The trajectory's root case is not listed. Unlike the
        live trajectory cases route, this read uses the frozen dataset version and can
        include child IDs and scores. The evaluation version's `primary_target_kind`
        must be `trajectory`, and the trajectory must belong to the evaluation version's
        dataset version. Turn cases removed from the dataset by the cutoff are left out,
        so a page can hold fewer turns than `limit`, or none, while `next_cursor`
        continues.

        When `include_children` is true, each turn includes the direct child
        trajectories started from that turn case in the frozen dataset version. When
        `scorer_version_ids` is supplied, every ID must name a case-target scorer
        version selected on the evaluation version or a live case-target scorer version
        in the scope, and each turn includes the newest score for each requested scorer
        at the evaluation version's score cutoff.

        Pass the returned `next_cursor` as `cursor` on the same route to read the next
        page. The last page has no `next_cursor`.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          cursor: The previous response's next_cursor value. Omit for the first page.

          include_children: Include direct child trajectory IDs started from each turn case.

          limit: Maximum number of results to return in one page.

          scorer_version_ids: Optional comma-separated case-target scorer version IDs whose newest scores at
              the evaluation version's score cutoff are returned for each turn.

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
        if not trajectory_id:
            raise ValueError(f"Expected a non-empty value for `trajectory_id` but received {trajectory_id!r}")
        return self._get(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-versions/{evaluation_version_id}/trajectories/{trajectory_id}/turns",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_version_id=evaluation_version_id,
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
                        "include_children": include_children,
                        "limit": limit,
                        "scorer_version_ids": scorer_version_ids,
                    },
                    turn_list_params.TurnListParams,
                ),
            ),
            cast_to=TurnListResponse,
        )


class AsyncTurnsResource(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncTurnsResourceWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://www.github.com/wandb/core#accessing-raw-response-data-eg-headers
        """
        return AsyncTurnsResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncTurnsResourceWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://www.github.com/wandb/core#with_streaming_response
        """
        return AsyncTurnsResourceWithStreamingResponse(self)

    async def list(
        self,
        trajectory_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        evaluation_version_id: str,
        cursor: str | Omit = omit,
        include_children: bool | Omit = omit,
        limit: int | Omit = omit,
        scorer_version_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> TurnListResponse:
        """
        Returns a trajectory's turn cases from the evaluation version's frozen dataset
        version in creation order. The trajectory's root case is not listed. Unlike the
        live trajectory cases route, this read uses the frozen dataset version and can
        include child IDs and scores. The evaluation version's `primary_target_kind`
        must be `trajectory`, and the trajectory must belong to the evaluation version's
        dataset version. Turn cases removed from the dataset by the cutoff are left out,
        so a page can hold fewer turns than `limit`, or none, while `next_cursor`
        continues.

        When `include_children` is true, each turn includes the direct child
        trajectories started from that turn case in the frozen dataset version. When
        `scorer_version_ids` is supplied, every ID must name a case-target scorer
        version selected on the evaluation version or a live case-target scorer version
        in the scope, and each turn includes the newest score for each requested scorer
        at the evaluation version's score cutoff.

        Pass the returned `next_cursor` as `cursor` on the same route to read the next
        page. The last page has no `next_cursor`.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          cursor: The previous response's next_cursor value. Omit for the first page.

          include_children: Include direct child trajectory IDs started from each turn case.

          limit: Maximum number of results to return in one page.

          scorer_version_ids: Optional comma-separated case-target scorer version IDs whose newest scores at
              the evaluation version's score cutoff are returned for each turn.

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
        if not trajectory_id:
            raise ValueError(f"Expected a non-empty value for `trajectory_id` but received {trajectory_id!r}")
        return await self._get(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-versions/{evaluation_version_id}/trajectories/{trajectory_id}/turns",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_version_id=evaluation_version_id,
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
                        "include_children": include_children,
                        "limit": limit,
                        "scorer_version_ids": scorer_version_ids,
                    },
                    turn_list_params.TurnListParams,
                ),
            ),
            cast_to=TurnListResponse,
        )


class TurnsResourceWithRawResponse:
    def __init__(self, turns: TurnsResource) -> None:
        self._turns = turns

        self.list = to_raw_response_wrapper(
            turns.list,
        )


class AsyncTurnsResourceWithRawResponse:
    def __init__(self, turns: AsyncTurnsResource) -> None:
        self._turns = turns

        self.list = async_to_raw_response_wrapper(
            turns.list,
        )


class TurnsResourceWithStreamingResponse:
    def __init__(self, turns: TurnsResource) -> None:
        self._turns = turns

        self.list = to_streamed_response_wrapper(
            turns.list,
        )


class AsyncTurnsResourceWithStreamingResponse:
    def __init__(self, turns: AsyncTurnsResource) -> None:
        self._turns = turns

        self.list = async_to_streamed_response_wrapper(
            turns.list,
        )

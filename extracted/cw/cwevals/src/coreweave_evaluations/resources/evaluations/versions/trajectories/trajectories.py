# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from .turns import (
    TurnsResource,
    AsyncTurnsResource,
    TurnsResourceWithRawResponse,
    AsyncTurnsResourceWithRawResponse,
    TurnsResourceWithStreamingResponse,
    AsyncTurnsResourceWithStreamingResponse,
)
from .children import (
    ChildrenResource,
    AsyncChildrenResource,
    ChildrenResourceWithRawResponse,
    AsyncChildrenResourceWithRawResponse,
    ChildrenResourceWithStreamingResponse,
    AsyncChildrenResourceWithStreamingResponse,
)
from ....._compat import cached_property
from ....._resource import SyncAPIResource, AsyncAPIResource

__all__ = ["TrajectoriesResource", "AsyncTrajectoriesResource"]


class TrajectoriesResource(SyncAPIResource):
    @cached_property
    def turns(self) -> TurnsResource:
        return TurnsResource(self._client)

    @cached_property
    def children(self) -> ChildrenResource:
        return ChildrenResource(self._client)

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


class AsyncTrajectoriesResource(AsyncAPIResource):
    @cached_property
    def turns(self) -> AsyncTurnsResource:
        return AsyncTurnsResource(self._client)

    @cached_property
    def children(self) -> AsyncChildrenResource:
        return AsyncChildrenResource(self._client)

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


class TrajectoriesResourceWithRawResponse:
    def __init__(self, trajectories: TrajectoriesResource) -> None:
        self._trajectories = trajectories

    @cached_property
    def turns(self) -> TurnsResourceWithRawResponse:
        return TurnsResourceWithRawResponse(self._trajectories.turns)

    @cached_property
    def children(self) -> ChildrenResourceWithRawResponse:
        return ChildrenResourceWithRawResponse(self._trajectories.children)


class AsyncTrajectoriesResourceWithRawResponse:
    def __init__(self, trajectories: AsyncTrajectoriesResource) -> None:
        self._trajectories = trajectories

    @cached_property
    def turns(self) -> AsyncTurnsResourceWithRawResponse:
        return AsyncTurnsResourceWithRawResponse(self._trajectories.turns)

    @cached_property
    def children(self) -> AsyncChildrenResourceWithRawResponse:
        return AsyncChildrenResourceWithRawResponse(self._trajectories.children)


class TrajectoriesResourceWithStreamingResponse:
    def __init__(self, trajectories: TrajectoriesResource) -> None:
        self._trajectories = trajectories

    @cached_property
    def turns(self) -> TurnsResourceWithStreamingResponse:
        return TurnsResourceWithStreamingResponse(self._trajectories.turns)

    @cached_property
    def children(self) -> ChildrenResourceWithStreamingResponse:
        return ChildrenResourceWithStreamingResponse(self._trajectories.children)


class AsyncTrajectoriesResourceWithStreamingResponse:
    def __init__(self, trajectories: AsyncTrajectoriesResource) -> None:
        self._trajectories = trajectories

    @cached_property
    def turns(self) -> AsyncTurnsResourceWithStreamingResponse:
        return AsyncTurnsResourceWithStreamingResponse(self._trajectories.turns)

    @cached_property
    def children(self) -> AsyncChildrenResourceWithStreamingResponse:
        return AsyncChildrenResourceWithStreamingResponse(self._trajectories.children)

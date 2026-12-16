# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Iterable, Optional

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
from ...types.comparisons import tuple_create_params, tuple_lookup_params
from ...types.comparisons.tuple_create_response import TupleCreateResponse
from ...types.comparisons.tuple_lookup_response import TupleLookupResponse

__all__ = ["TuplesResource", "AsyncTuplesResource"]


class TuplesResource(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> TuplesResourceWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://www.github.com/wandb/core#accessing-raw-response-data-eg-headers
        """
        return TuplesResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> TuplesResourceWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://www.github.com/wandb/core#with_streaming_response
        """
        return TuplesResourceWithStreamingResponse(self)

    def create(
        self,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        tuples: Iterable[tuple_create_params.Tuple],
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> TupleCreateResponse:
        """
        Creates missing comparisons for tuples of 2 to 100 distinct published cases.
        Member IDs are sorted by UUID bytes, so every permutation shares one comparison
        ID. Results follow request order.

        Request bodies must be at most 16 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          tuples: Unordered tuples of published cases to resolve to canonical comparisons.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/comparisons/tuples",
                namespace=namespace,
                scope_id=scope_id,
            ),
            body=maybe_transform({"tuples": tuples}, tuple_create_params.TupleCreateParams),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=TupleCreateResponse,
        )

    def lookup(
        self,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        tuples: Iterable[tuple_lookup_params.Tuple],
        include_score_attributes: bool | Omit = omit,
        scorer_version_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> TupleLookupResponse:
        """
        Resolves up to 200 unordered case tuples to their deterministic canonical
        comparison IDs, reports which tuples exist in the scope, and optionally returns
        the latest visible scores for up to 100 requested scorer versions on each
        existing tuple.

        Each occurrence of a tuple includes its scores. Omit score attributes when
        listing verdicts. For detailed rationales, start with 10 tuples per request and
        reduce the batch size for large attributes or many scorers.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          tuples: Unordered tuples of cases to resolve and look up.

          include_score_attributes: Include each score's attributes object in the response, such as rationales or
              blind presentation metadata. Omit or set to false to leave score attributes out.

          scorer_version_ids: Optional scorer version IDs whose latest scores on each existing canonical tuple
              comparison should be returned.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/comparisons/tuples/lookup",
                namespace=namespace,
                scope_id=scope_id,
            ),
            body=maybe_transform(
                {
                    "tuples": tuples,
                    "include_score_attributes": include_score_attributes,
                    "scorer_version_ids": scorer_version_ids,
                },
                tuple_lookup_params.TupleLookupParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=TupleLookupResponse,
        )


class AsyncTuplesResource(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncTuplesResourceWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://www.github.com/wandb/core#accessing-raw-response-data-eg-headers
        """
        return AsyncTuplesResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncTuplesResourceWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://www.github.com/wandb/core#with_streaming_response
        """
        return AsyncTuplesResourceWithStreamingResponse(self)

    async def create(
        self,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        tuples: Iterable[tuple_create_params.Tuple],
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> TupleCreateResponse:
        """
        Creates missing comparisons for tuples of 2 to 100 distinct published cases.
        Member IDs are sorted by UUID bytes, so every permutation shares one comparison
        ID. Results follow request order.

        Request bodies must be at most 16 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          tuples: Unordered tuples of published cases to resolve to canonical comparisons.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/comparisons/tuples",
                namespace=namespace,
                scope_id=scope_id,
            ),
            body=await async_maybe_transform({"tuples": tuples}, tuple_create_params.TupleCreateParams),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=TupleCreateResponse,
        )

    async def lookup(
        self,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        tuples: Iterable[tuple_lookup_params.Tuple],
        include_score_attributes: bool | Omit = omit,
        scorer_version_ids: Optional[SequenceNotStr[str]] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> TupleLookupResponse:
        """
        Resolves up to 200 unordered case tuples to their deterministic canonical
        comparison IDs, reports which tuples exist in the scope, and optionally returns
        the latest visible scores for up to 100 requested scorer versions on each
        existing tuple.

        Each occurrence of a tuple includes its scores. Omit score attributes when
        listing verdicts. For detailed rationales, start with 10 tuples per request and
        reduce the batch size for large attributes or many scorers.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          tuples: Unordered tuples of cases to resolve and look up.

          include_score_attributes: Include each score's attributes object in the response, such as rationales or
              blind presentation metadata. Omit or set to false to leave score attributes out.

          scorer_version_ids: Optional scorer version IDs whose latest scores on each existing canonical tuple
              comparison should be returned.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/comparisons/tuples/lookup",
                namespace=namespace,
                scope_id=scope_id,
            ),
            body=await async_maybe_transform(
                {
                    "tuples": tuples,
                    "include_score_attributes": include_score_attributes,
                    "scorer_version_ids": scorer_version_ids,
                },
                tuple_lookup_params.TupleLookupParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=TupleLookupResponse,
        )


class TuplesResourceWithRawResponse:
    def __init__(self, tuples: TuplesResource) -> None:
        self._tuples = tuples

        self.create = to_raw_response_wrapper(
            tuples.create,
        )
        self.lookup = to_raw_response_wrapper(
            tuples.lookup,
        )


class AsyncTuplesResourceWithRawResponse:
    def __init__(self, tuples: AsyncTuplesResource) -> None:
        self._tuples = tuples

        self.create = async_to_raw_response_wrapper(
            tuples.create,
        )
        self.lookup = async_to_raw_response_wrapper(
            tuples.lookup,
        )


class TuplesResourceWithStreamingResponse:
    def __init__(self, tuples: TuplesResource) -> None:
        self._tuples = tuples

        self.create = to_streamed_response_wrapper(
            tuples.create,
        )
        self.lookup = to_streamed_response_wrapper(
            tuples.lookup,
        )


class AsyncTuplesResourceWithStreamingResponse:
    def __init__(self, tuples: AsyncTuplesResource) -> None:
        self._tuples = tuples

        self.create = async_to_streamed_response_wrapper(
            tuples.create,
        )
        self.lookup = async_to_streamed_response_wrapper(
            tuples.lookup,
        )

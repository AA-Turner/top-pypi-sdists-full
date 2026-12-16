# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import List, Iterable, Optional
from typing_extensions import Literal

import httpx

from .tags import (
    TagsResource,
    AsyncTagsResource,
    TagsResourceWithRawResponse,
    AsyncTagsResourceWithRawResponse,
    TagsResourceWithStreamingResponse,
    AsyncTagsResourceWithStreamingResponse,
)
from ...._types import Body, Omit, Query, Headers, NotGiven, omit, not_given
from ...._utils import path_template, maybe_transform, async_maybe_transform
from ...._compat import cached_property
from ...._resource import SyncAPIResource, AsyncAPIResource
from ...._response import (
    to_raw_response_wrapper,
    to_streamed_response_wrapper,
    async_to_raw_response_wrapper,
    async_to_streamed_response_wrapper,
)
from ...._base_client import make_request_options
from ....types.datasets import case_add_params, case_revise_params
from ....types.case_value_param import CaseValueParam
from ....types.datasets.case_add_response import CaseAddResponse
from ....types.datasets.case_revise_response import CaseReviseResponse

__all__ = ["CasesResource", "AsyncCasesResource"]


class CasesResource(SyncAPIResource):
    @cached_property
    def tags(self) -> TagsResource:
        return TagsResource(self._client)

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

    def add(
        self,
        dataset_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        cases: Iterable[case_add_params.Case],
        example_key_fields: List[Literal["input"]] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> CaseAddResponse:
        """Stores a batch of cases.

        Each case contains an input, an output, and optional
        metadata, such as the model or checkpoint that produced the output.

        Top-level fields in input and output objects are added to the dataset's field
        catalog. The response returns case IDs in request order.

        A request that sets `production_trace` returns 501 `not_implemented` with
        `Cache-Control: no-store` before reserving a write if the production-trace
        column is not installed. A completed request with the same `Idempotency-Key`
        still returns its receipt.

        Request bodies must be at most 16 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          example_key_fields: Derives an example key for each case from a hash of its input, so row comparison
              can match cases by input. Each top-level extension field hashes by its identity,
              which leaves out file locations. Numbers hash as float64, so integers that
              differ only beyond 2^53 derive the same example key, and a number never matches
              a string. Log numeric identifiers as strings. A case with a null input gets no
              example key. Without it, a case logged without an example key matches only
              itself, in versions that read its dataset.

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
        if not dataset_id:
            raise ValueError(f"Expected a non-empty value for `dataset_id` but received {dataset_id!r}")
        return self._patch(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/datasets/{dataset_id}/cases",
                namespace=namespace,
                scope_id=scope_id,
                dataset_id=dataset_id,
            ),
            body=maybe_transform(
                {
                    "cases": cases,
                    "example_key_fields": example_key_fields,
                },
                case_add_params.CaseAddParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=CaseAddResponse,
        )

    def revise(
        self,
        dataset_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        case_id: str,
        source_version_id: str,
        input: Optional[CaseValueParam] | Omit = omit,
        output: Optional[CaseValueParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> CaseReviseResponse:
        """
        In the current pending version, replace a case with a new case that keeps its
        example key, variant, attributes, trace and tags. If no example key exists, the
        original case ID becomes the key. Previous versions, scores and trajectory turns
        keep the original case. When the source version belongs to a different dataset
        in the same scope, add the original case to the destination without changing its
        ID or content. A duplicate promotion returns 409. Revisions require case removal
        to be enabled. A retry with the same Idempotency-Key replays the first result.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          input: Replacement input. Omit to keep the current input. Send null to clear it.

          output: Replacement expected output. Omit to keep the current output. Send null to clear
              it.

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
        if not dataset_id:
            raise ValueError(f"Expected a non-empty value for `dataset_id` but received {dataset_id!r}")
        return self._post(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/datasets/{dataset_id}/cases/revise",
                namespace=namespace,
                scope_id=scope_id,
                dataset_id=dataset_id,
            ),
            body=maybe_transform(
                {
                    "case_id": case_id,
                    "source_version_id": source_version_id,
                    "input": input,
                    "output": output,
                },
                case_revise_params.CaseReviseParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=CaseReviseResponse,
        )


class AsyncCasesResource(AsyncAPIResource):
    @cached_property
    def tags(self) -> AsyncTagsResource:
        return AsyncTagsResource(self._client)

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

    async def add(
        self,
        dataset_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        cases: Iterable[case_add_params.Case],
        example_key_fields: List[Literal["input"]] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> CaseAddResponse:
        """Stores a batch of cases.

        Each case contains an input, an output, and optional
        metadata, such as the model or checkpoint that produced the output.

        Top-level fields in input and output objects are added to the dataset's field
        catalog. The response returns case IDs in request order.

        A request that sets `production_trace` returns 501 `not_implemented` with
        `Cache-Control: no-store` before reserving a write if the production-trace
        column is not installed. A completed request with the same `Idempotency-Key`
        still returns its receipt.

        Request bodies must be at most 16 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          example_key_fields: Derives an example key for each case from a hash of its input, so row comparison
              can match cases by input. Each top-level extension field hashes by its identity,
              which leaves out file locations. Numbers hash as float64, so integers that
              differ only beyond 2^53 derive the same example key, and a number never matches
              a string. Log numeric identifiers as strings. A case with a null input gets no
              example key. Without it, a case logged without an example key matches only
              itself, in versions that read its dataset.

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
        if not dataset_id:
            raise ValueError(f"Expected a non-empty value for `dataset_id` but received {dataset_id!r}")
        return await self._patch(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/datasets/{dataset_id}/cases",
                namespace=namespace,
                scope_id=scope_id,
                dataset_id=dataset_id,
            ),
            body=await async_maybe_transform(
                {
                    "cases": cases,
                    "example_key_fields": example_key_fields,
                },
                case_add_params.CaseAddParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=CaseAddResponse,
        )

    async def revise(
        self,
        dataset_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        case_id: str,
        source_version_id: str,
        input: Optional[CaseValueParam] | Omit = omit,
        output: Optional[CaseValueParam] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> CaseReviseResponse:
        """
        In the current pending version, replace a case with a new case that keeps its
        example key, variant, attributes, trace and tags. If no example key exists, the
        original case ID becomes the key. Previous versions, scores and trajectory turns
        keep the original case. When the source version belongs to a different dataset
        in the same scope, add the original case to the destination without changing its
        ID or content. A duplicate promotion returns 409. Revisions require case removal
        to be enabled. A retry with the same Idempotency-Key replays the first result.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          input: Replacement input. Omit to keep the current input. Send null to clear it.

          output: Replacement expected output. Omit to keep the current output. Send null to clear
              it.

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
        if not dataset_id:
            raise ValueError(f"Expected a non-empty value for `dataset_id` but received {dataset_id!r}")
        return await self._post(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/datasets/{dataset_id}/cases/revise",
                namespace=namespace,
                scope_id=scope_id,
                dataset_id=dataset_id,
            ),
            body=await async_maybe_transform(
                {
                    "case_id": case_id,
                    "source_version_id": source_version_id,
                    "input": input,
                    "output": output,
                },
                case_revise_params.CaseReviseParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=CaseReviseResponse,
        )


class CasesResourceWithRawResponse:
    def __init__(self, cases: CasesResource) -> None:
        self._cases = cases

        self.add = to_raw_response_wrapper(
            cases.add,
        )
        self.revise = to_raw_response_wrapper(
            cases.revise,
        )

    @cached_property
    def tags(self) -> TagsResourceWithRawResponse:
        return TagsResourceWithRawResponse(self._cases.tags)


class AsyncCasesResourceWithRawResponse:
    def __init__(self, cases: AsyncCasesResource) -> None:
        self._cases = cases

        self.add = async_to_raw_response_wrapper(
            cases.add,
        )
        self.revise = async_to_raw_response_wrapper(
            cases.revise,
        )

    @cached_property
    def tags(self) -> AsyncTagsResourceWithRawResponse:
        return AsyncTagsResourceWithRawResponse(self._cases.tags)


class CasesResourceWithStreamingResponse:
    def __init__(self, cases: CasesResource) -> None:
        self._cases = cases

        self.add = to_streamed_response_wrapper(
            cases.add,
        )
        self.revise = to_streamed_response_wrapper(
            cases.revise,
        )

    @cached_property
    def tags(self) -> TagsResourceWithStreamingResponse:
        return TagsResourceWithStreamingResponse(self._cases.tags)


class AsyncCasesResourceWithStreamingResponse:
    def __init__(self, cases: AsyncCasesResource) -> None:
        self._cases = cases

        self.add = async_to_streamed_response_wrapper(
            cases.add,
        )
        self.revise = async_to_streamed_response_wrapper(
            cases.revise,
        )

    @cached_property
    def tags(self) -> AsyncTagsResourceWithStreamingResponse:
        return AsyncTagsResourceWithStreamingResponse(self._cases.tags)

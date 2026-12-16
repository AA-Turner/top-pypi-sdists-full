# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Dict, Iterable, Optional
from typing_extensions import Literal

import httpx

from ..types import (
    scoring_pass_list_params,
    scoring_pass_create_params,
    scoring_pass_compare_params,
    scoring_pass_list_items_params,
    scoring_pass_record_results_params,
)
from .._types import Body, Omit, Query, Headers, NotGiven, SequenceNotStr, omit, not_given
from .._utils import path_template, maybe_transform, async_maybe_transform
from .._compat import cached_property
from .._resource import SyncAPIResource, AsyncAPIResource
from .._response import (
    to_raw_response_wrapper,
    to_streamed_response_wrapper,
    async_to_raw_response_wrapper,
    async_to_streamed_response_wrapper,
)
from .._base_client import make_request_options
from ..types.scoring_pass_get_response import ScoringPassGetResponse
from ..types.scoring_pass_list_response import ScoringPassListResponse
from ..types.scoring_pass_seal_response import ScoringPassSealResponse
from ..types.scoring_pass_cancel_response import ScoringPassCancelResponse
from ..types.scoring_pass_create_response import ScoringPassCreateResponse
from ..types.scoring_pass_compare_response import ScoringPassCompareResponse
from ..types.scoring_pass_list_items_response import ScoringPassListItemsResponse
from ..types.scoring_pass_record_results_response import ScoringPassRecordResultsResponse

__all__ = ["ScoringPassesResource", "AsyncScoringPassesResource"]


class ScoringPassesResource(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> ScoringPassesResourceWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://www.github.com/wandb/core#accessing-raw-response-data-eg-headers
        """
        return ScoringPassesResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> ScoringPassesResourceWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://www.github.com/wandb/core#with_streaming_response
        """
        return ScoringPassesResourceWithStreamingResponse(self)

    def create(
        self,
        evaluation_version_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        case_ids: SequenceNotStr[str],
        scorer_id: str,
        scorer_version_id: str,
        executor: Dict[str, object] | Omit = omit,
        required_context: Optional[Iterable[Optional[SequenceNotStr[str]]]] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> ScoringPassCreateResponse:
        """
        Freezes the selected Cases and one Scorer version against a published Case
        Evaluation version. The caller runs the scorer and reports outcomes. The source
        version and its Scores are unchanged.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          case_ids: Explicit Case membership at the source Dataset version. Each ID must be unique.

          executor: Caller-supplied, non-secret execution provenance. CES does not execute it. At
              most 4096 bytes as canonical JSON.

          required_context: Each path starts with input, output, or attributes, followed by literal object
              keys. At most 16 segments per path.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-versions/{evaluation_version_id}/scoring-passes",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_version_id=evaluation_version_id,
            ),
            body=maybe_transform(
                {
                    "case_ids": case_ids,
                    "scorer_id": scorer_id,
                    "scorer_version_id": scorer_version_id,
                    "executor": executor,
                    "required_context": required_context,
                },
                scoring_pass_create_params.ScoringPassCreateParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=ScoringPassCreateResponse,
        )

    def list(
        self,
        evaluation_version_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        cursor: str | Omit = omit,
        limit: int | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> ScoringPassListResponse:
        """
        Lists up to 100 passes created from this Evaluation version with their
        publication progress.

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
        if not evaluation_version_id:
            raise ValueError(
                f"Expected a non-empty value for `evaluation_version_id` but received {evaluation_version_id!r}"
            )
        return self._get(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-versions/{evaluation_version_id}/scoring-passes",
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
                        "cursor": cursor,
                        "limit": limit,
                    },
                    scoring_pass_list_params.ScoringPassListParams,
                ),
            ),
            cast_to=ScoringPassListResponse,
        )

    def cancel(
        self,
        scoring_pass_id: str,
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
    ) -> ScoringPassCancelResponse:
        """Closes an open pass with no live result publication.

        Existing outcomes remain
        readable and the pass cannot be compared.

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
        if not scoring_pass_id:
            raise ValueError(f"Expected a non-empty value for `scoring_pass_id` but received {scoring_pass_id!r}")
        return self._post(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/scoring-passes/{scoring_pass_id}/cancel",
                namespace=namespace,
                scope_id=scope_id,
                scoring_pass_id=scoring_pass_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=ScoringPassCancelResponse,
        )

    def compare(
        self,
        evaluation_version_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        left: scoring_pass_compare_params.Left,
        right: scoring_pass_compare_params.Right,
        cursor: str | Omit = omit,
        limit: int | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> ScoringPassCompareResponse:
        """Compares two ordered sides from this source Evaluation version.

        At least one
        side must be a sealed pass. Rows are the union of the pass selections, ordered
        by Case ID. Each side uses only its own pinned Scores. Summaries cover the
        entire union, not just this page.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          left: A scoring_pass_id, or a scorer_version_id selected on this Evaluation version.

          right: A scoring_pass_id, or a scorer_version_id selected on this Evaluation version.

          cursor: The previous response's next_cursor value. Omit for the first page.

          limit: Maximum number of results to return in one page.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-versions/{evaluation_version_id}/scoring-passes/compare",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_version_id=evaluation_version_id,
            ),
            body=maybe_transform(
                {
                    "left": left,
                    "right": right,
                    "cursor": cursor,
                    "limit": limit,
                },
                scoring_pass_compare_params.ScoringPassCompareParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=ScoringPassCompareResponse,
        )

    def get(
        self,
        scoring_pass_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> ScoringPassGetResponse:
        """
        Returns the frozen manifest metadata and current publication progress.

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
        if not scoring_pass_id:
            raise ValueError(f"Expected a non-empty value for `scoring_pass_id` but received {scoring_pass_id!r}")
        return self._get(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/scoring-passes/{scoring_pass_id}",
                namespace=namespace,
                scope_id=scope_id,
                scoring_pass_id=scoring_pass_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers, extra_query=extra_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=ScoringPassGetResponse,
        )

    def list_items(
        self,
        scoring_pass_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        cursor: str | Omit = omit,
        limit: int | Omit = omit,
        state: Literal["pending", "publishing", "scored", "skipped", "errored"] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> ScoringPassListItemsResponse:
        """
        Returns up to 100 selected Cases with retained context and pass outcomes.
        Omitted and explicit top-level null input or output cannot be distinguished, so
        a required root at null has presence_unknown. Source Scores never fill pass
        gaps.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          cursor: The previous response's next_cursor value. Omit for the first page.

          limit: Maximum number of results to return in one page.

          state: Restrict the page to this item state.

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
        if not scoring_pass_id:
            raise ValueError(f"Expected a non-empty value for `scoring_pass_id` but received {scoring_pass_id!r}")
        return self._get(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/scoring-passes/{scoring_pass_id}/items",
                namespace=namespace,
                scope_id=scope_id,
                scoring_pass_id=scoring_pass_id,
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
                        "state": state,
                    },
                    scoring_pass_list_items_params.ScoringPassListItemsParams,
                ),
            ),
            cast_to=ScoringPassListItemsResponse,
        )

    def record_results(
        self,
        scoring_pass_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        outcomes: Iterable[scoring_pass_record_results_params.Outcome],
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> ScoringPassRecordResultsResponse:
        """Records terminal outcomes for selected Cases in an open pass.

        A batch that names
        a Case that already has an outcome fails with 409 and records nothing. A skip or
        error has a reason and no score. After a retryable error, submit the same body
        and Idempotency-Key.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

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
        if not scoring_pass_id:
            raise ValueError(f"Expected a non-empty value for `scoring_pass_id` but received {scoring_pass_id!r}")
        return self._post(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/scoring-passes/{scoring_pass_id}/results",
                namespace=namespace,
                scope_id=scope_id,
                scoring_pass_id=scoring_pass_id,
            ),
            body=maybe_transform(
                {"outcomes": outcomes}, scoring_pass_record_results_params.ScoringPassRecordResultsParams
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=ScoringPassRecordResultsResponse,
        )

    def seal(
        self,
        scoring_pass_id: str,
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
    ) -> ScoringPassSealResponse:
        """
        Seals an open pass when every selected Case has a published terminal outcome.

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
        if not scoring_pass_id:
            raise ValueError(f"Expected a non-empty value for `scoring_pass_id` but received {scoring_pass_id!r}")
        return self._post(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/scoring-passes/{scoring_pass_id}/seal",
                namespace=namespace,
                scope_id=scope_id,
                scoring_pass_id=scoring_pass_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=ScoringPassSealResponse,
        )


class AsyncScoringPassesResource(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncScoringPassesResourceWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://www.github.com/wandb/core#accessing-raw-response-data-eg-headers
        """
        return AsyncScoringPassesResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncScoringPassesResourceWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://www.github.com/wandb/core#with_streaming_response
        """
        return AsyncScoringPassesResourceWithStreamingResponse(self)

    async def create(
        self,
        evaluation_version_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        case_ids: SequenceNotStr[str],
        scorer_id: str,
        scorer_version_id: str,
        executor: Dict[str, object] | Omit = omit,
        required_context: Optional[Iterable[Optional[SequenceNotStr[str]]]] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> ScoringPassCreateResponse:
        """
        Freezes the selected Cases and one Scorer version against a published Case
        Evaluation version. The caller runs the scorer and reports outcomes. The source
        version and its Scores are unchanged.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          case_ids: Explicit Case membership at the source Dataset version. Each ID must be unique.

          executor: Caller-supplied, non-secret execution provenance. CES does not execute it. At
              most 4096 bytes as canonical JSON.

          required_context: Each path starts with input, output, or attributes, followed by literal object
              keys. At most 16 segments per path.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-versions/{evaluation_version_id}/scoring-passes",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_version_id=evaluation_version_id,
            ),
            body=await async_maybe_transform(
                {
                    "case_ids": case_ids,
                    "scorer_id": scorer_id,
                    "scorer_version_id": scorer_version_id,
                    "executor": executor,
                    "required_context": required_context,
                },
                scoring_pass_create_params.ScoringPassCreateParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=ScoringPassCreateResponse,
        )

    async def list(
        self,
        evaluation_version_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        cursor: str | Omit = omit,
        limit: int | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> ScoringPassListResponse:
        """
        Lists up to 100 passes created from this Evaluation version with their
        publication progress.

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
        if not evaluation_version_id:
            raise ValueError(
                f"Expected a non-empty value for `evaluation_version_id` but received {evaluation_version_id!r}"
            )
        return await self._get(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-versions/{evaluation_version_id}/scoring-passes",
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
                        "cursor": cursor,
                        "limit": limit,
                    },
                    scoring_pass_list_params.ScoringPassListParams,
                ),
            ),
            cast_to=ScoringPassListResponse,
        )

    async def cancel(
        self,
        scoring_pass_id: str,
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
    ) -> ScoringPassCancelResponse:
        """Closes an open pass with no live result publication.

        Existing outcomes remain
        readable and the pass cannot be compared.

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
        if not scoring_pass_id:
            raise ValueError(f"Expected a non-empty value for `scoring_pass_id` but received {scoring_pass_id!r}")
        return await self._post(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/scoring-passes/{scoring_pass_id}/cancel",
                namespace=namespace,
                scope_id=scope_id,
                scoring_pass_id=scoring_pass_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=ScoringPassCancelResponse,
        )

    async def compare(
        self,
        evaluation_version_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        left: scoring_pass_compare_params.Left,
        right: scoring_pass_compare_params.Right,
        cursor: str | Omit = omit,
        limit: int | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> ScoringPassCompareResponse:
        """Compares two ordered sides from this source Evaluation version.

        At least one
        side must be a sealed pass. Rows are the union of the pass selections, ordered
        by Case ID. Each side uses only its own pinned Scores. Summaries cover the
        entire union, not just this page.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          left: A scoring_pass_id, or a scorer_version_id selected on this Evaluation version.

          right: A scoring_pass_id, or a scorer_version_id selected on this Evaluation version.

          cursor: The previous response's next_cursor value. Omit for the first page.

          limit: Maximum number of results to return in one page.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-versions/{evaluation_version_id}/scoring-passes/compare",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_version_id=evaluation_version_id,
            ),
            body=await async_maybe_transform(
                {
                    "left": left,
                    "right": right,
                    "cursor": cursor,
                    "limit": limit,
                },
                scoring_pass_compare_params.ScoringPassCompareParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=ScoringPassCompareResponse,
        )

    async def get(
        self,
        scoring_pass_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> ScoringPassGetResponse:
        """
        Returns the frozen manifest metadata and current publication progress.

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
        if not scoring_pass_id:
            raise ValueError(f"Expected a non-empty value for `scoring_pass_id` but received {scoring_pass_id!r}")
        return await self._get(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/scoring-passes/{scoring_pass_id}",
                namespace=namespace,
                scope_id=scope_id,
                scoring_pass_id=scoring_pass_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers, extra_query=extra_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=ScoringPassGetResponse,
        )

    async def list_items(
        self,
        scoring_pass_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        cursor: str | Omit = omit,
        limit: int | Omit = omit,
        state: Literal["pending", "publishing", "scored", "skipped", "errored"] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> ScoringPassListItemsResponse:
        """
        Returns up to 100 selected Cases with retained context and pass outcomes.
        Omitted and explicit top-level null input or output cannot be distinguished, so
        a required root at null has presence_unknown. Source Scores never fill pass
        gaps.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          cursor: The previous response's next_cursor value. Omit for the first page.

          limit: Maximum number of results to return in one page.

          state: Restrict the page to this item state.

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
        if not scoring_pass_id:
            raise ValueError(f"Expected a non-empty value for `scoring_pass_id` but received {scoring_pass_id!r}")
        return await self._get(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/scoring-passes/{scoring_pass_id}/items",
                namespace=namespace,
                scope_id=scope_id,
                scoring_pass_id=scoring_pass_id,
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
                        "state": state,
                    },
                    scoring_pass_list_items_params.ScoringPassListItemsParams,
                ),
            ),
            cast_to=ScoringPassListItemsResponse,
        )

    async def record_results(
        self,
        scoring_pass_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        outcomes: Iterable[scoring_pass_record_results_params.Outcome],
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> ScoringPassRecordResultsResponse:
        """Records terminal outcomes for selected Cases in an open pass.

        A batch that names
        a Case that already has an outcome fails with 409 and records nothing. A skip or
        error has a reason and no score. After a retryable error, submit the same body
        and Idempotency-Key.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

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
        if not scoring_pass_id:
            raise ValueError(f"Expected a non-empty value for `scoring_pass_id` but received {scoring_pass_id!r}")
        return await self._post(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/scoring-passes/{scoring_pass_id}/results",
                namespace=namespace,
                scope_id=scope_id,
                scoring_pass_id=scoring_pass_id,
            ),
            body=await async_maybe_transform(
                {"outcomes": outcomes}, scoring_pass_record_results_params.ScoringPassRecordResultsParams
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=ScoringPassRecordResultsResponse,
        )

    async def seal(
        self,
        scoring_pass_id: str,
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
    ) -> ScoringPassSealResponse:
        """
        Seals an open pass when every selected Case has a published terminal outcome.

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
        if not scoring_pass_id:
            raise ValueError(f"Expected a non-empty value for `scoring_pass_id` but received {scoring_pass_id!r}")
        return await self._post(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/scoring-passes/{scoring_pass_id}/seal",
                namespace=namespace,
                scope_id=scope_id,
                scoring_pass_id=scoring_pass_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=ScoringPassSealResponse,
        )


class ScoringPassesResourceWithRawResponse:
    def __init__(self, scoring_passes: ScoringPassesResource) -> None:
        self._scoring_passes = scoring_passes

        self.create = to_raw_response_wrapper(
            scoring_passes.create,
        )
        self.list = to_raw_response_wrapper(
            scoring_passes.list,
        )
        self.cancel = to_raw_response_wrapper(
            scoring_passes.cancel,
        )
        self.compare = to_raw_response_wrapper(
            scoring_passes.compare,
        )
        self.get = to_raw_response_wrapper(
            scoring_passes.get,
        )
        self.list_items = to_raw_response_wrapper(
            scoring_passes.list_items,
        )
        self.record_results = to_raw_response_wrapper(
            scoring_passes.record_results,
        )
        self.seal = to_raw_response_wrapper(
            scoring_passes.seal,
        )


class AsyncScoringPassesResourceWithRawResponse:
    def __init__(self, scoring_passes: AsyncScoringPassesResource) -> None:
        self._scoring_passes = scoring_passes

        self.create = async_to_raw_response_wrapper(
            scoring_passes.create,
        )
        self.list = async_to_raw_response_wrapper(
            scoring_passes.list,
        )
        self.cancel = async_to_raw_response_wrapper(
            scoring_passes.cancel,
        )
        self.compare = async_to_raw_response_wrapper(
            scoring_passes.compare,
        )
        self.get = async_to_raw_response_wrapper(
            scoring_passes.get,
        )
        self.list_items = async_to_raw_response_wrapper(
            scoring_passes.list_items,
        )
        self.record_results = async_to_raw_response_wrapper(
            scoring_passes.record_results,
        )
        self.seal = async_to_raw_response_wrapper(
            scoring_passes.seal,
        )


class ScoringPassesResourceWithStreamingResponse:
    def __init__(self, scoring_passes: ScoringPassesResource) -> None:
        self._scoring_passes = scoring_passes

        self.create = to_streamed_response_wrapper(
            scoring_passes.create,
        )
        self.list = to_streamed_response_wrapper(
            scoring_passes.list,
        )
        self.cancel = to_streamed_response_wrapper(
            scoring_passes.cancel,
        )
        self.compare = to_streamed_response_wrapper(
            scoring_passes.compare,
        )
        self.get = to_streamed_response_wrapper(
            scoring_passes.get,
        )
        self.list_items = to_streamed_response_wrapper(
            scoring_passes.list_items,
        )
        self.record_results = to_streamed_response_wrapper(
            scoring_passes.record_results,
        )
        self.seal = to_streamed_response_wrapper(
            scoring_passes.seal,
        )


class AsyncScoringPassesResourceWithStreamingResponse:
    def __init__(self, scoring_passes: AsyncScoringPassesResource) -> None:
        self._scoring_passes = scoring_passes

        self.create = async_to_streamed_response_wrapper(
            scoring_passes.create,
        )
        self.list = async_to_streamed_response_wrapper(
            scoring_passes.list,
        )
        self.cancel = async_to_streamed_response_wrapper(
            scoring_passes.cancel,
        )
        self.compare = async_to_streamed_response_wrapper(
            scoring_passes.compare,
        )
        self.get = async_to_streamed_response_wrapper(
            scoring_passes.get,
        )
        self.list_items = async_to_streamed_response_wrapper(
            scoring_passes.list_items,
        )
        self.record_results = async_to_streamed_response_wrapper(
            scoring_passes.record_results,
        )
        self.seal = async_to_streamed_response_wrapper(
            scoring_passes.seal,
        )

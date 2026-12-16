# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Dict
from typing_extensions import Literal

import httpx

from ..types import (
    evaluation_view_list_params,
    evaluation_view_create_params,
    evaluation_view_update_params,
    evaluation_view_list_evaluations_params,
)
from .._types import Body, Omit, Query, Headers, NoneType, NotGiven, omit, not_given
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
from ..types.evaluation_view_get_response import EvaluationViewGetResponse
from ..types.evaluation_view_list_response import EvaluationViewListResponse
from ..types.evaluation_view_create_response import EvaluationViewCreateResponse
from ..types.evaluation_view_update_response import EvaluationViewUpdateResponse
from ..types.evaluation_view_record_use_response import EvaluationViewRecordUseResponse
from ..types.evaluation_view_list_evaluations_response import EvaluationViewListEvaluationsResponse

__all__ = ["EvaluationViewsResource", "AsyncEvaluationViewsResource"]


class EvaluationViewsResource(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> EvaluationViewsResourceWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://www.github.com/wandb/core#accessing-raw-response-data-eg-headers
        """
        return EvaluationViewsResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> EvaluationViewsResourceWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://www.github.com/wandb/core#with_streaming_response
        """
        return EvaluationViewsResourceWithStreamingResponse(self)

    def create(
        self,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        definition: evaluation_view_create_params.Definition,
        name: str,
        attributes: Dict[str, object] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> EvaluationViewCreateResponse:
        """
        Creates a named project-shared view retaining dynamic run filters, grouping,
        column visibility and order, sort criteria, metric settings, and optional client
        attributes. View names do not need to be unique within a scope. Any referenced
        dataset IDs must exist in this scope. `created_within` cannot be combined with
        `created_after` or `created_before` in the view's filters. When credentials
        identify a W&B user, the new view is also recorded in that user's recently used
        views. Returns 501 `not_implemented` without consuming the idempotency key when
        the evaluation-view schema is not installed. A retry with the same
        `Idempotency-Key` replays the first response.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          name: Display name for this project-shared view.

          attributes: Canonical JSON object for client presentation metadata.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-views", namespace=namespace, scope_id=scope_id
            ),
            body=maybe_transform(
                {
                    "definition": definition,
                    "name": name,
                    "attributes": attributes,
                },
                evaluation_view_create_params.EvaluationViewCreateParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=EvaluationViewCreateResponse,
        )

    def update(
        self,
        evaluation_view_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        attributes: Dict[str, object] | Omit = omit,
        definition: evaluation_view_update_params.Definition | Omit = omit,
        name: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> EvaluationViewUpdateResponse:
        """
        Explicitly saves updates to the view's name, definition, attributes, or any
        combination so other project members see the updated configuration. Omitted
        fields keep their saved values, and definition and attributes are replaced as
        whole objects. `created_within` cannot be combined with `created_after` or
        `created_before` in the view's filters. An empty body or explicit null for name,
        definition, or attributes is rejected. When credentials identify a W&B user,
        saving also updates that user's recent usage timestamp. Concurrent saves are
        last-writer-wins. Returns 501 `not_implemented` without consuming the
        idempotency key when the evaluation-view schema is not installed. A retry with
        the same `Idempotency-Key` replays the first response.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          attributes: Replaces the saved view attributes as a whole object. Omit to keep them.

          definition: Replaces the saved view definition as a whole object. Omit to keep it.

          name: Replaces the saved view name. Omit to keep it.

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
        if not evaluation_view_id:
            raise ValueError(f"Expected a non-empty value for `evaluation_view_id` but received {evaluation_view_id!r}")
        return self._patch(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-views/{evaluation_view_id}",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_view_id=evaluation_view_id,
            ),
            body=maybe_transform(
                {
                    "attributes": attributes,
                    "definition": definition,
                    "name": name,
                },
                evaluation_view_update_params.EvaluationViewUpdateParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=EvaluationViewUpdateResponse,
        )

    def list(
        self,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        cursor: str | Omit = omit,
        limit: int | Omit = omit,
        sort: Literal["created", "recent"] | Omit = omit,
        used_only: bool | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> EvaluationViewListResponse:
        """Returns active project-shared evaluation views in this scope.

        Use `sort=recent`
        or `used_only=true` to list views ordered by the calling user's most recent
        usage. Recent-usage ordering requires credentials that identify a W&B user and
        returns 403 `caller_identity_required` otherwise. Returns 501 `not_implemented`
        when the evaluation-view schema is not installed.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          cursor: The previous response's next_cursor value. Omit for the first page.

          limit: Maximum number of results to return in one page.

          sort: Order of returned views. Omit for creation order, or recent usage order when
              used_only is true. Choosing recent requires credentials that identify a W&B
              user.

          used_only: Return only views previously opened, created, or saved by the calling user.
              Requires credentials that identify a W&B user and cannot be combined with
              sort=created.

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
        return self._get(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-views", namespace=namespace, scope_id=scope_id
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
                        "sort": sort,
                        "used_only": used_only,
                    },
                    evaluation_view_list_params.EvaluationViewListParams,
                ),
            ),
            cast_to=EvaluationViewListResponse,
        )

    def delete(
        self,
        evaluation_view_id: str,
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
    ) -> None:
        """
        Soft-deletes the evaluation view so subsequent reads, saves, usage updates, and
        evaluation listings return 404. An absent or already deleted view returns 404.
        Returns 501 `not_implemented` without consuming the idempotency key when the
        evaluation-view schema is not installed. A retry with the same `Idempotency-Key`
        replays the first response.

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
        if not evaluation_view_id:
            raise ValueError(f"Expected a non-empty value for `evaluation_view_id` but received {evaluation_view_id!r}")
        extra_headers = {"Accept": "*/*", **(extra_headers or {})}
        return self._delete(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-views/{evaluation_view_id}",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_view_id=evaluation_view_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=NoneType,
        )

    def get(
        self,
        evaluation_view_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> EvaluationViewGetResponse:
        """
        Returns the saved project-shared evaluation view without modifying it or
        recording usage. A view outside this scope or a deleted view returns 404.
        Returns 501 `not_implemented` when the evaluation-view schema is not installed.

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
        if not evaluation_view_id:
            raise ValueError(f"Expected a non-empty value for `evaluation_view_id` but received {evaluation_view_id!r}")
        return self._get(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-views/{evaluation_view_id}",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_view_id=evaluation_view_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers, extra_query=extra_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=EvaluationViewGetResponse,
        )

    def list_evaluations(
        self,
        evaluation_view_id: str,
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
    ) -> EvaluationViewListEvaluationsResponse:
        """
        Dynamically lists live evaluations in this scope matching the saved view's run
        filters without modifying the saved view. Evaluations logged after the view was
        saved appear automatically when they match its dataset, name, creation-time,
        creator, tag, and attribute filters. A saved `created_within` is measured back
        from the time of the first page's request, and `next_cursor` carries that time,
        so every page has the same lower bound. When tag or attribute filters are
        configured, one request scans a bounded number of candidate evaluations and may
        return fewer than `limit` items (including zero) with a non-empty `next_cursor`.
        Keep paging until `next_cursor` is empty. A view with a saved `filter` returns
        501 `not_implemented` until the deployment turns on attribute index reads.
        Persisted metric range filters remain part of the view definition for
        metric-aware clients. Views with `own_only` enabled require credentials that
        identify a W&B user and return 403 `caller_identity_required` otherwise. An
        absent, deleted, or foreign view returns 404. Returns 501 `not_implemented` when
        the required schema is not installed.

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
        if not evaluation_view_id:
            raise ValueError(f"Expected a non-empty value for `evaluation_view_id` but received {evaluation_view_id!r}")
        return self._get(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-views/{evaluation_view_id}/evaluations",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_view_id=evaluation_view_id,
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
                    evaluation_view_list_evaluations_params.EvaluationViewListEvaluationsParams,
                ),
            ),
            cast_to=EvaluationViewListEvaluationsResponse,
        )

    def record_use(
        self,
        evaluation_view_id: str,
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
    ) -> EvaluationViewRecordUseResponse:
        """
        Records that the calling W&B user opened or used this saved view without
        modifying the shared view configuration or updated_at timestamp. Read-only
        project members can record their own recent usage. Credentials that do not
        identify a W&B user return 403 `caller_identity_required`. An absent, deleted,
        or foreign view returns 404. Returns 501 `not_implemented` when the
        evaluation-view schema is not installed.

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
        if not evaluation_view_id:
            raise ValueError(f"Expected a non-empty value for `evaluation_view_id` but received {evaluation_view_id!r}")
        return self._post(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-views/{evaluation_view_id}/use",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_view_id=evaluation_view_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=EvaluationViewRecordUseResponse,
        )


class AsyncEvaluationViewsResource(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncEvaluationViewsResourceWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://www.github.com/wandb/core#accessing-raw-response-data-eg-headers
        """
        return AsyncEvaluationViewsResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncEvaluationViewsResourceWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://www.github.com/wandb/core#with_streaming_response
        """
        return AsyncEvaluationViewsResourceWithStreamingResponse(self)

    async def create(
        self,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        definition: evaluation_view_create_params.Definition,
        name: str,
        attributes: Dict[str, object] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> EvaluationViewCreateResponse:
        """
        Creates a named project-shared view retaining dynamic run filters, grouping,
        column visibility and order, sort criteria, metric settings, and optional client
        attributes. View names do not need to be unique within a scope. Any referenced
        dataset IDs must exist in this scope. `created_within` cannot be combined with
        `created_after` or `created_before` in the view's filters. When credentials
        identify a W&B user, the new view is also recorded in that user's recently used
        views. Returns 501 `not_implemented` without consuming the idempotency key when
        the evaluation-view schema is not installed. A retry with the same
        `Idempotency-Key` replays the first response.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          name: Display name for this project-shared view.

          attributes: Canonical JSON object for client presentation metadata.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-views", namespace=namespace, scope_id=scope_id
            ),
            body=await async_maybe_transform(
                {
                    "definition": definition,
                    "name": name,
                    "attributes": attributes,
                },
                evaluation_view_create_params.EvaluationViewCreateParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=EvaluationViewCreateResponse,
        )

    async def update(
        self,
        evaluation_view_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        attributes: Dict[str, object] | Omit = omit,
        definition: evaluation_view_update_params.Definition | Omit = omit,
        name: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> EvaluationViewUpdateResponse:
        """
        Explicitly saves updates to the view's name, definition, attributes, or any
        combination so other project members see the updated configuration. Omitted
        fields keep their saved values, and definition and attributes are replaced as
        whole objects. `created_within` cannot be combined with `created_after` or
        `created_before` in the view's filters. An empty body or explicit null for name,
        definition, or attributes is rejected. When credentials identify a W&B user,
        saving also updates that user's recent usage timestamp. Concurrent saves are
        last-writer-wins. Returns 501 `not_implemented` without consuming the
        idempotency key when the evaluation-view schema is not installed. A retry with
        the same `Idempotency-Key` replays the first response.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          attributes: Replaces the saved view attributes as a whole object. Omit to keep them.

          definition: Replaces the saved view definition as a whole object. Omit to keep it.

          name: Replaces the saved view name. Omit to keep it.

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
        if not evaluation_view_id:
            raise ValueError(f"Expected a non-empty value for `evaluation_view_id` but received {evaluation_view_id!r}")
        return await self._patch(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-views/{evaluation_view_id}",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_view_id=evaluation_view_id,
            ),
            body=await async_maybe_transform(
                {
                    "attributes": attributes,
                    "definition": definition,
                    "name": name,
                },
                evaluation_view_update_params.EvaluationViewUpdateParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=EvaluationViewUpdateResponse,
        )

    async def list(
        self,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        cursor: str | Omit = omit,
        limit: int | Omit = omit,
        sort: Literal["created", "recent"] | Omit = omit,
        used_only: bool | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> EvaluationViewListResponse:
        """Returns active project-shared evaluation views in this scope.

        Use `sort=recent`
        or `used_only=true` to list views ordered by the calling user's most recent
        usage. Recent-usage ordering requires credentials that identify a W&B user and
        returns 403 `caller_identity_required` otherwise. Returns 501 `not_implemented`
        when the evaluation-view schema is not installed.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          cursor: The previous response's next_cursor value. Omit for the first page.

          limit: Maximum number of results to return in one page.

          sort: Order of returned views. Omit for creation order, or recent usage order when
              used_only is true. Choosing recent requires credentials that identify a W&B
              user.

          used_only: Return only views previously opened, created, or saved by the calling user.
              Requires credentials that identify a W&B user and cannot be combined with
              sort=created.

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
        return await self._get(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-views", namespace=namespace, scope_id=scope_id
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
                        "sort": sort,
                        "used_only": used_only,
                    },
                    evaluation_view_list_params.EvaluationViewListParams,
                ),
            ),
            cast_to=EvaluationViewListResponse,
        )

    async def delete(
        self,
        evaluation_view_id: str,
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
    ) -> None:
        """
        Soft-deletes the evaluation view so subsequent reads, saves, usage updates, and
        evaluation listings return 404. An absent or already deleted view returns 404.
        Returns 501 `not_implemented` without consuming the idempotency key when the
        evaluation-view schema is not installed. A retry with the same `Idempotency-Key`
        replays the first response.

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
        if not evaluation_view_id:
            raise ValueError(f"Expected a non-empty value for `evaluation_view_id` but received {evaluation_view_id!r}")
        extra_headers = {"Accept": "*/*", **(extra_headers or {})}
        return await self._delete(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-views/{evaluation_view_id}",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_view_id=evaluation_view_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=NoneType,
        )

    async def get(
        self,
        evaluation_view_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
    ) -> EvaluationViewGetResponse:
        """
        Returns the saved project-shared evaluation view without modifying it or
        recording usage. A view outside this scope or a deleted view returns 404.
        Returns 501 `not_implemented` when the evaluation-view schema is not installed.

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
        if not evaluation_view_id:
            raise ValueError(f"Expected a non-empty value for `evaluation_view_id` but received {evaluation_view_id!r}")
        return await self._get(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-views/{evaluation_view_id}",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_view_id=evaluation_view_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers, extra_query=extra_query, extra_body=extra_body, timeout=timeout
            ),
            cast_to=EvaluationViewGetResponse,
        )

    async def list_evaluations(
        self,
        evaluation_view_id: str,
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
    ) -> EvaluationViewListEvaluationsResponse:
        """
        Dynamically lists live evaluations in this scope matching the saved view's run
        filters without modifying the saved view. Evaluations logged after the view was
        saved appear automatically when they match its dataset, name, creation-time,
        creator, tag, and attribute filters. A saved `created_within` is measured back
        from the time of the first page's request, and `next_cursor` carries that time,
        so every page has the same lower bound. When tag or attribute filters are
        configured, one request scans a bounded number of candidate evaluations and may
        return fewer than `limit` items (including zero) with a non-empty `next_cursor`.
        Keep paging until `next_cursor` is empty. A view with a saved `filter` returns
        501 `not_implemented` until the deployment turns on attribute index reads.
        Persisted metric range filters remain part of the view definition for
        metric-aware clients. Views with `own_only` enabled require credentials that
        identify a W&B user and return 403 `caller_identity_required` otherwise. An
        absent, deleted, or foreign view returns 404. Returns 501 `not_implemented` when
        the required schema is not installed.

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
        if not evaluation_view_id:
            raise ValueError(f"Expected a non-empty value for `evaluation_view_id` but received {evaluation_view_id!r}")
        return await self._get(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-views/{evaluation_view_id}/evaluations",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_view_id=evaluation_view_id,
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
                    evaluation_view_list_evaluations_params.EvaluationViewListEvaluationsParams,
                ),
            ),
            cast_to=EvaluationViewListEvaluationsResponse,
        )

    async def record_use(
        self,
        evaluation_view_id: str,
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
    ) -> EvaluationViewRecordUseResponse:
        """
        Records that the calling W&B user opened or used this saved view without
        modifying the shared view configuration or updated_at timestamp. Read-only
        project members can record their own recent usage. Credentials that do not
        identify a W&B user return 403 `caller_identity_required`. An absent, deleted,
        or foreign view returns 404. Returns 501 `not_implemented` when the
        evaluation-view schema is not installed.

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
        if not evaluation_view_id:
            raise ValueError(f"Expected a non-empty value for `evaluation_view_id` but received {evaluation_view_id!r}")
        return await self._post(
            path_template(
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-views/{evaluation_view_id}/use",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_view_id=evaluation_view_id,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=EvaluationViewRecordUseResponse,
        )


class EvaluationViewsResourceWithRawResponse:
    def __init__(self, evaluation_views: EvaluationViewsResource) -> None:
        self._evaluation_views = evaluation_views

        self.create = to_raw_response_wrapper(
            evaluation_views.create,
        )
        self.update = to_raw_response_wrapper(
            evaluation_views.update,
        )
        self.list = to_raw_response_wrapper(
            evaluation_views.list,
        )
        self.delete = to_raw_response_wrapper(
            evaluation_views.delete,
        )
        self.get = to_raw_response_wrapper(
            evaluation_views.get,
        )
        self.list_evaluations = to_raw_response_wrapper(
            evaluation_views.list_evaluations,
        )
        self.record_use = to_raw_response_wrapper(
            evaluation_views.record_use,
        )


class AsyncEvaluationViewsResourceWithRawResponse:
    def __init__(self, evaluation_views: AsyncEvaluationViewsResource) -> None:
        self._evaluation_views = evaluation_views

        self.create = async_to_raw_response_wrapper(
            evaluation_views.create,
        )
        self.update = async_to_raw_response_wrapper(
            evaluation_views.update,
        )
        self.list = async_to_raw_response_wrapper(
            evaluation_views.list,
        )
        self.delete = async_to_raw_response_wrapper(
            evaluation_views.delete,
        )
        self.get = async_to_raw_response_wrapper(
            evaluation_views.get,
        )
        self.list_evaluations = async_to_raw_response_wrapper(
            evaluation_views.list_evaluations,
        )
        self.record_use = async_to_raw_response_wrapper(
            evaluation_views.record_use,
        )


class EvaluationViewsResourceWithStreamingResponse:
    def __init__(self, evaluation_views: EvaluationViewsResource) -> None:
        self._evaluation_views = evaluation_views

        self.create = to_streamed_response_wrapper(
            evaluation_views.create,
        )
        self.update = to_streamed_response_wrapper(
            evaluation_views.update,
        )
        self.list = to_streamed_response_wrapper(
            evaluation_views.list,
        )
        self.delete = to_streamed_response_wrapper(
            evaluation_views.delete,
        )
        self.get = to_streamed_response_wrapper(
            evaluation_views.get,
        )
        self.list_evaluations = to_streamed_response_wrapper(
            evaluation_views.list_evaluations,
        )
        self.record_use = to_streamed_response_wrapper(
            evaluation_views.record_use,
        )


class AsyncEvaluationViewsResourceWithStreamingResponse:
    def __init__(self, evaluation_views: AsyncEvaluationViewsResource) -> None:
        self._evaluation_views = evaluation_views

        self.create = async_to_streamed_response_wrapper(
            evaluation_views.create,
        )
        self.update = async_to_streamed_response_wrapper(
            evaluation_views.update,
        )
        self.list = async_to_streamed_response_wrapper(
            evaluation_views.list,
        )
        self.delete = async_to_streamed_response_wrapper(
            evaluation_views.delete,
        )
        self.get = async_to_streamed_response_wrapper(
            evaluation_views.get,
        )
        self.list_evaluations = async_to_streamed_response_wrapper(
            evaluation_views.list_evaluations,
        )
        self.record_use = async_to_streamed_response_wrapper(
            evaluation_views.record_use,
        )

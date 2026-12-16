# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

from typing import Iterable, Optional
from typing_extensions import Literal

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
from .....types.evaluations.versions.rows import (
    compare_list_params,
    compare_search_params,
    compare_rollups_params,
    compare_summarize_params,
)
from .....types.evaluations.versions.rows.compare_list_response import CompareListResponse
from .....types.evaluations.versions.rows.compare_search_response import CompareSearchResponse
from .....types.evaluations.versions.rows.compare_rollups_response import CompareRollupsResponse
from .....types.evaluations.versions.rows.compare_summarize_response import CompareSummarizeResponse

__all__ = ["CompareResource", "AsyncCompareResource"]


class CompareResource(SyncAPIResource):
    @cached_property
    def with_raw_response(self) -> CompareResourceWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://www.github.com/wandb/core#accessing-raw-response-data-eg-headers
        """
        return CompareResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> CompareResourceWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://www.github.com/wandb/core#with_streaming_response
        """
        return CompareResourceWithStreamingResponse(self)

    def list(
        self,
        evaluation_version_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        compare_to: Optional[SequenceNotStr[str]],
        columns: str | Omit = omit,
        cursor: str | Omit = omit,
        delta_change: Literal["improved", "regressed", "unchanged"] | Omit = omit,
        delta_higher_is_better: bool | Omit = omit,
        delta_score: str | Omit = omit,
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
    ) -> CompareListResponse:
        """
        Matches the reference version's rows with each compared version's rows by
        example key, and pages through the union. A case logged without an example key
        but with an input matches by the key derived from that input when it was
        appended as an eval table row or written with `example_key_fields`. Any other
        case without an example key matches only itself, in versions that read its
        dataset. The k-th copy of an example key in one version matches the k-th copy in
        another. Each version reads its cases and selected scores at its own cutoff.
        Each version's row carries its own input, which can differ between versions when
        rows match by a logged example key. A row written before the service hashed
        example keys matches no other row.

        `filter` uses the rows operations' columns, without a version qualifier. Each
        version's row is tested on its own, and a row is kept, with every version's
        values, when any version's row passes. A version without a filter column reads
        as null in it. A comparison matches none of the rows of a version whose column
        cannot take it, by the value's type or because the column holds JSON, negated or
        not. The request fails only when no version can take the comparison.

        `order_by` accepts up to five comma-separated columns, each qualified by its
        compared version, as in `v."<evaluation_version_id>".s.accuracy desc` or
        `v."<evaluation_version_id>".example_key`. Each later column breaks ties in the
        earlier columns. Missing values sort last for each column. Without `order_by`,
        rows follow the reference's order, then each later version's rows that earlier
        versions lack. Filtering and ordering apply before pagination, and every page
        reports the total.

        Column selections resolve against the union of compared versions. Each version's
        row returns only the selected fields and scores it has, including its own input
        fields. Column selection changes the response shape without changing which rows
        match or their order. Selected names resolve against the queried dataset version
        and scorer versions, including JSON-valued columns. Fixed row fields and
        complete attributes remain present. Exact selections return empty input/output
        objects for unselected categories and non-object values, and an empty scores
        array when no scores are selected. Missing fields and scores are omitted.
        Explicit nulls remain present. Filters and sorting can use hidden columns.
        Cursors bind row membership and ordering independently of column selection, so
        callers can change columns while reading the same page or continuing a
        traversal.

        Set `delta_score` and `delta_higher_is_better` to classify each row against a
        single compared version. The row's `delta` contains both score values, the
        compared-minus-reference difference, and its change classification. Missing rows
        or scores are uncomparable. `delta_change` selects improved, regressed, or
        unchanged rows before pagination and total counting. The delta is computed even
        when its score is not selected in `columns`. If the deployment may include older
        server versions, use the POST search operation with the delta fields to check
        support.

        The encoded request target (path and query string) must be at most 8000 bytes.
        Larger requests return 414 URI Too Long with error code `request_uri_too_long`.
        Retry the same parameters through the corresponding POST `/rows/compare/search`
        operation.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          compare_to: Comma-separated evaluation version IDs to compare with the reference, in result
              order.

          columns: Comma-separated i.<name>, o.<name>, or s.<name> selectors with
              input/output/score aliases and JSON-quoted names, such as i."two words". Omit,
              leave blank, or use _ for all dynamic columns. Use none for zero. Unknown names,
              duplicate selectors after alias normalization, and lists combining selectors
              with _ or none are rejected.

          cursor: The previous response's next_cursor value. Omit for the first page.

          delta_change: Selects a change classification before pagination. Requires delta_score and
              delta_higher_is_better. Rows or scores missing from either version do not pass.

          delta_higher_is_better: Whether higher scores are better. Set to false when lower scores are better.
              Requires delta_score.

          delta_score: Score column name for a row delta. Requires delta_higher_is_better and one
              selected compared version. The score must be numeric or boolean, with the same
              type wherever present. A score absent from one version is uncomparable.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-versions/{evaluation_version_id}/rows/compare",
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
                        "compare_to": compare_to,
                        "columns": columns,
                        "cursor": cursor,
                        "delta_change": delta_change,
                        "delta_higher_is_better": delta_higher_is_better,
                        "delta_score": delta_score,
                        "filter": filter,
                        "include_score_attributes": include_score_attributes,
                        "limit": limit,
                        "order_by": order_by,
                    },
                    compare_list_params.CompareListParams,
                ),
            ),
            cast_to=CompareListResponse,
        )

    def rollups(
        self,
        evaluation_version_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        compare_to: SequenceNotStr[str],
        delta_change: Literal["improved", "regressed", "unchanged"] | Omit = omit,
        delta_compare_to: str | Omit = omit,
        delta_higher_is_better: bool | Omit = omit,
        delta_score: str | Omit = omit,
        excluded_examples: Optional[SequenceNotStr[str]] | Omit = omit,
        field: str | Omit = omit,
        filter: str | Omit = omit,
        group_by: Literal["input", "metadata", "variant"] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> CompareRollupsResponse:
        """
        Aligns examples as in the row comparison and summarizes numeric and boolean
        scores by version and scorer version. Each version contributes its own non-null
        scores, including unmatched examples. Grouping and exclusions use the first
        present version in request order. If the filtered row count exceeds 2,000 before
        exclusions, both result arrays are empty.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          compare_to: Other evaluation versions in comparison order.

          delta_change: Selects a change classification before pagination. Requires delta_score and
              delta_higher_is_better. Rows or scores missing from either version do not pass.

          delta_compare_to: Version from compare_to to compare with the reference. Required for deltas with
              multiple compared versions.

          delta_higher_is_better: Whether higher scores are better. Set to false when lower scores are better.
              Requires delta_score.

          delta_score: Score column name for a row delta. Requires delta_higher_is_better and one
              selected compared version. The score must be numeric or boolean, with the same
              type wherever present. A score absent from one version is uncomparable.

          excluded_examples: Exclude matching rows from all statistics. Use
              example:<example_key>#<zero-based occurrence>, case:<case_id> without an example
              key, or legacy:<evaluation_version_id>:<case_id> for rows without a match hash.

          field: Top-level key, required only for input or metadata grouping.

          filter: Selects rows using column comparisons joined with AND, OR, and NOT. Parentheses
              group expressions and are required to mix AND and OR at one level. Parentheses
              nest at most 32 deep. NOT and - bind tighter than AND and OR. A filter can
              contain at most 100 predicates and 65,536 bytes of normalized JSON literals in
              total. In string comparisons with = or !=, \\** matches zero or more characters.
              Each version's row is tested on its own, and a matched row is kept when any
              version passes.

          group_by: Also summarize by the first available row's input field, metadata field, or
              variant. Missing and null values share a group.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-versions/{evaluation_version_id}/rows/compare/rollups",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_version_id=evaluation_version_id,
            ),
            body=maybe_transform(
                {
                    "compare_to": compare_to,
                    "delta_change": delta_change,
                    "delta_compare_to": delta_compare_to,
                    "delta_higher_is_better": delta_higher_is_better,
                    "delta_score": delta_score,
                    "excluded_examples": excluded_examples,
                    "field": field,
                    "filter": filter,
                    "group_by": group_by,
                },
                compare_rollups_params.CompareRollupsParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=CompareRollupsResponse,
        )

    def search(
        self,
        evaluation_version_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        compare_to: SequenceNotStr[str],
        columns: str | Omit = omit,
        cursor: str | Omit = omit,
        delta_change: Literal["improved", "regressed", "unchanged"] | Omit = omit,
        delta_compare_to: str | Omit = omit,
        delta_higher_is_better: bool | Omit = omit,
        delta_score: str | Omit = omit,
        field: str | Omit = omit,
        filter: str | Omit = omit,
        group_by: Literal["input", "metadata", "variant"] | Omit = omit,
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
    ) -> CompareSearchResponse:
        """
        Returns the same comparison as compare-evaluation-version-rows, with the
        parameters supplied in a JSON body. Use this operation when the parameters are
        too large for a URL.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          compare_to: EvaluationVersion IDs to compare with the reference, in result order.

          columns: Comma-separated i.<name>, o.<name>, or s.<name> selectors with
              input/output/score aliases and JSON-quoted names, such as i."two words". Omit,
              leave blank, or use _ for all dynamic columns. Use none for zero. Unknown names,
              duplicate selectors after alias normalization, and lists combining selectors
              with _ or none are rejected.

          cursor: The previous response's next_cursor value. Omit for the first page.

          delta_change: Selects a change classification before pagination. Requires delta_score and
              delta_higher_is_better. Rows or scores missing from either version do not pass.

          delta_compare_to: Version from compare_to to compare with the reference. Required for deltas with
              multiple compared versions.

          delta_higher_is_better: Whether higher scores are better. Set to false when lower scores are better.
              Requires delta_score.

          delta_score: Score column name for a row delta. Requires delta_higher_is_better and one
              selected compared version. The score must be numeric or boolean, with the same
              type wherever present. A score absent from one version is uncomparable.

          field: Top-level key, required only for input or metadata grouping.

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

          group_by: Order by the first present row's group before order_by. Missing and null values
              sort together last.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-versions/{evaluation_version_id}/rows/compare/search",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_version_id=evaluation_version_id,
            ),
            body=maybe_transform(
                {
                    "compare_to": compare_to,
                    "columns": columns,
                    "cursor": cursor,
                    "delta_change": delta_change,
                    "delta_compare_to": delta_compare_to,
                    "delta_higher_is_better": delta_higher_is_better,
                    "delta_score": delta_score,
                    "field": field,
                    "filter": filter,
                    "group_by": group_by,
                    "include_score_attributes": include_score_attributes,
                    "limit": limit,
                    "order_by": order_by,
                },
                compare_search_params.CompareSearchParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=CompareSearchResponse,
        )

    def summarize(
        self,
        evaluation_version_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        compare_to: str,
        scores: Iterable[compare_summarize_params.Score],
        filter: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> CompareSummarizeResponse:
        """
        Matches the reference version's rows with one compared version's rows by example
        key and summarizes paired score deltas for 1 to 100 numeric or boolean score
        columns in one pass without returning row payloads.

        For each score, returns paired and uncomparable row counts, increase, decrease,
        and tie counts, direction-aware improved and regressed counts when
        higher_is_better is supplied or declared without conflict by the scorer
        versions, paired means, mean delta (compared minus reference), sample standard
        deviation, standard error, the two-sided 95% Student's t confidence interval,
        and whether that interval excludes zero. Standard deviation, standard error,
        confidence interval, and significance are null when fewer than two rows are
        paired.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          compare_to: EvaluationVersion ID to compare with the reference version.

          scores: Numeric or boolean score columns to summarize. Names must be unique.

          filter: Selects rows using column comparisons joined with AND, OR, and NOT. Parentheses
              group expressions and are required to mix AND and OR at one level. Parentheses
              nest at most 32 deep. NOT and - bind tighter than AND and OR. A filter can
              contain at most 100 predicates and 65,536 bytes of normalized JSON literals in
              total. In string comparisons with = or !=, \\** matches zero or more characters.
              Each version's row is tested on its own, and a matched row is kept when either
              version passes.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-versions/{evaluation_version_id}/rows/compare/summary",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_version_id=evaluation_version_id,
            ),
            body=maybe_transform(
                {
                    "compare_to": compare_to,
                    "scores": scores,
                    "filter": filter,
                },
                compare_summarize_params.CompareSummarizeParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=CompareSummarizeResponse,
        )


class AsyncCompareResource(AsyncAPIResource):
    @cached_property
    def with_raw_response(self) -> AsyncCompareResourceWithRawResponse:
        """
        This property can be used as a prefix for any HTTP method call to return
        the raw response object instead of the parsed content.

        For more information, see https://www.github.com/wandb/core#accessing-raw-response-data-eg-headers
        """
        return AsyncCompareResourceWithRawResponse(self)

    @cached_property
    def with_streaming_response(self) -> AsyncCompareResourceWithStreamingResponse:
        """
        An alternative to `.with_raw_response` that doesn't eagerly read the response body.

        For more information, see https://www.github.com/wandb/core#with_streaming_response
        """
        return AsyncCompareResourceWithStreamingResponse(self)

    async def list(
        self,
        evaluation_version_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        compare_to: Optional[SequenceNotStr[str]],
        columns: str | Omit = omit,
        cursor: str | Omit = omit,
        delta_change: Literal["improved", "regressed", "unchanged"] | Omit = omit,
        delta_higher_is_better: bool | Omit = omit,
        delta_score: str | Omit = omit,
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
    ) -> CompareListResponse:
        """
        Matches the reference version's rows with each compared version's rows by
        example key, and pages through the union. A case logged without an example key
        but with an input matches by the key derived from that input when it was
        appended as an eval table row or written with `example_key_fields`. Any other
        case without an example key matches only itself, in versions that read its
        dataset. The k-th copy of an example key in one version matches the k-th copy in
        another. Each version reads its cases and selected scores at its own cutoff.
        Each version's row carries its own input, which can differ between versions when
        rows match by a logged example key. A row written before the service hashed
        example keys matches no other row.

        `filter` uses the rows operations' columns, without a version qualifier. Each
        version's row is tested on its own, and a row is kept, with every version's
        values, when any version's row passes. A version without a filter column reads
        as null in it. A comparison matches none of the rows of a version whose column
        cannot take it, by the value's type or because the column holds JSON, negated or
        not. The request fails only when no version can take the comparison.

        `order_by` accepts up to five comma-separated columns, each qualified by its
        compared version, as in `v."<evaluation_version_id>".s.accuracy desc` or
        `v."<evaluation_version_id>".example_key`. Each later column breaks ties in the
        earlier columns. Missing values sort last for each column. Without `order_by`,
        rows follow the reference's order, then each later version's rows that earlier
        versions lack. Filtering and ordering apply before pagination, and every page
        reports the total.

        Column selections resolve against the union of compared versions. Each version's
        row returns only the selected fields and scores it has, including its own input
        fields. Column selection changes the response shape without changing which rows
        match or their order. Selected names resolve against the queried dataset version
        and scorer versions, including JSON-valued columns. Fixed row fields and
        complete attributes remain present. Exact selections return empty input/output
        objects for unselected categories and non-object values, and an empty scores
        array when no scores are selected. Missing fields and scores are omitted.
        Explicit nulls remain present. Filters and sorting can use hidden columns.
        Cursors bind row membership and ordering independently of column selection, so
        callers can change columns while reading the same page or continuing a
        traversal.

        Set `delta_score` and `delta_higher_is_better` to classify each row against a
        single compared version. The row's `delta` contains both score values, the
        compared-minus-reference difference, and its change classification. Missing rows
        or scores are uncomparable. `delta_change` selects improved, regressed, or
        unchanged rows before pagination and total counting. The delta is computed even
        when its score is not selected in `columns`. If the deployment may include older
        server versions, use the POST search operation with the delta fields to check
        support.

        The encoded request target (path and query string) must be at most 8000 bytes.
        Larger requests return 414 URI Too Long with error code `request_uri_too_long`.
        Retry the same parameters through the corresponding POST `/rows/compare/search`
        operation.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          compare_to: Comma-separated evaluation version IDs to compare with the reference, in result
              order.

          columns: Comma-separated i.<name>, o.<name>, or s.<name> selectors with
              input/output/score aliases and JSON-quoted names, such as i."two words". Omit,
              leave blank, or use _ for all dynamic columns. Use none for zero. Unknown names,
              duplicate selectors after alias normalization, and lists combining selectors
              with _ or none are rejected.

          cursor: The previous response's next_cursor value. Omit for the first page.

          delta_change: Selects a change classification before pagination. Requires delta_score and
              delta_higher_is_better. Rows or scores missing from either version do not pass.

          delta_higher_is_better: Whether higher scores are better. Set to false when lower scores are better.
              Requires delta_score.

          delta_score: Score column name for a row delta. Requires delta_higher_is_better and one
              selected compared version. The score must be numeric or boolean, with the same
              type wherever present. A score absent from one version is uncomparable.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-versions/{evaluation_version_id}/rows/compare",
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
                        "compare_to": compare_to,
                        "columns": columns,
                        "cursor": cursor,
                        "delta_change": delta_change,
                        "delta_higher_is_better": delta_higher_is_better,
                        "delta_score": delta_score,
                        "filter": filter,
                        "include_score_attributes": include_score_attributes,
                        "limit": limit,
                        "order_by": order_by,
                    },
                    compare_list_params.CompareListParams,
                ),
            ),
            cast_to=CompareListResponse,
        )

    async def rollups(
        self,
        evaluation_version_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        compare_to: SequenceNotStr[str],
        delta_change: Literal["improved", "regressed", "unchanged"] | Omit = omit,
        delta_compare_to: str | Omit = omit,
        delta_higher_is_better: bool | Omit = omit,
        delta_score: str | Omit = omit,
        excluded_examples: Optional[SequenceNotStr[str]] | Omit = omit,
        field: str | Omit = omit,
        filter: str | Omit = omit,
        group_by: Literal["input", "metadata", "variant"] | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> CompareRollupsResponse:
        """
        Aligns examples as in the row comparison and summarizes numeric and boolean
        scores by version and scorer version. Each version contributes its own non-null
        scores, including unmatched examples. Grouping and exclusions use the first
        present version in request order. If the filtered row count exceeds 2,000 before
        exclusions, both result arrays are empty.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          compare_to: Other evaluation versions in comparison order.

          delta_change: Selects a change classification before pagination. Requires delta_score and
              delta_higher_is_better. Rows or scores missing from either version do not pass.

          delta_compare_to: Version from compare_to to compare with the reference. Required for deltas with
              multiple compared versions.

          delta_higher_is_better: Whether higher scores are better. Set to false when lower scores are better.
              Requires delta_score.

          delta_score: Score column name for a row delta. Requires delta_higher_is_better and one
              selected compared version. The score must be numeric or boolean, with the same
              type wherever present. A score absent from one version is uncomparable.

          excluded_examples: Exclude matching rows from all statistics. Use
              example:<example_key>#<zero-based occurrence>, case:<case_id> without an example
              key, or legacy:<evaluation_version_id>:<case_id> for rows without a match hash.

          field: Top-level key, required only for input or metadata grouping.

          filter: Selects rows using column comparisons joined with AND, OR, and NOT. Parentheses
              group expressions and are required to mix AND and OR at one level. Parentheses
              nest at most 32 deep. NOT and - bind tighter than AND and OR. A filter can
              contain at most 100 predicates and 65,536 bytes of normalized JSON literals in
              total. In string comparisons with = or !=, \\** matches zero or more characters.
              Each version's row is tested on its own, and a matched row is kept when any
              version passes.

          group_by: Also summarize by the first available row's input field, metadata field, or
              variant. Missing and null values share a group.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-versions/{evaluation_version_id}/rows/compare/rollups",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_version_id=evaluation_version_id,
            ),
            body=await async_maybe_transform(
                {
                    "compare_to": compare_to,
                    "delta_change": delta_change,
                    "delta_compare_to": delta_compare_to,
                    "delta_higher_is_better": delta_higher_is_better,
                    "delta_score": delta_score,
                    "excluded_examples": excluded_examples,
                    "field": field,
                    "filter": filter,
                    "group_by": group_by,
                },
                compare_rollups_params.CompareRollupsParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=CompareRollupsResponse,
        )

    async def search(
        self,
        evaluation_version_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        compare_to: SequenceNotStr[str],
        columns: str | Omit = omit,
        cursor: str | Omit = omit,
        delta_change: Literal["improved", "regressed", "unchanged"] | Omit = omit,
        delta_compare_to: str | Omit = omit,
        delta_higher_is_better: bool | Omit = omit,
        delta_score: str | Omit = omit,
        field: str | Omit = omit,
        filter: str | Omit = omit,
        group_by: Literal["input", "metadata", "variant"] | Omit = omit,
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
    ) -> CompareSearchResponse:
        """
        Returns the same comparison as compare-evaluation-version-rows, with the
        parameters supplied in a JSON body. Use this operation when the parameters are
        too large for a URL.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          compare_to: EvaluationVersion IDs to compare with the reference, in result order.

          columns: Comma-separated i.<name>, o.<name>, or s.<name> selectors with
              input/output/score aliases and JSON-quoted names, such as i."two words". Omit,
              leave blank, or use _ for all dynamic columns. Use none for zero. Unknown names,
              duplicate selectors after alias normalization, and lists combining selectors
              with _ or none are rejected.

          cursor: The previous response's next_cursor value. Omit for the first page.

          delta_change: Selects a change classification before pagination. Requires delta_score and
              delta_higher_is_better. Rows or scores missing from either version do not pass.

          delta_compare_to: Version from compare_to to compare with the reference. Required for deltas with
              multiple compared versions.

          delta_higher_is_better: Whether higher scores are better. Set to false when lower scores are better.
              Requires delta_score.

          delta_score: Score column name for a row delta. Requires delta_higher_is_better and one
              selected compared version. The score must be numeric or boolean, with the same
              type wherever present. A score absent from one version is uncomparable.

          field: Top-level key, required only for input or metadata grouping.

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

          group_by: Order by the first present row's group before order_by. Missing and null values
              sort together last.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-versions/{evaluation_version_id}/rows/compare/search",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_version_id=evaluation_version_id,
            ),
            body=await async_maybe_transform(
                {
                    "compare_to": compare_to,
                    "columns": columns,
                    "cursor": cursor,
                    "delta_change": delta_change,
                    "delta_compare_to": delta_compare_to,
                    "delta_higher_is_better": delta_higher_is_better,
                    "delta_score": delta_score,
                    "field": field,
                    "filter": filter,
                    "group_by": group_by,
                    "include_score_attributes": include_score_attributes,
                    "limit": limit,
                    "order_by": order_by,
                },
                compare_search_params.CompareSearchParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=CompareSearchResponse,
        )

    async def summarize(
        self,
        evaluation_version_id: str,
        *,
        namespace: str | None = None,
        scope_id: str | None = None,
        compare_to: str,
        scores: Iterable[compare_summarize_params.Score],
        filter: str | Omit = omit,
        # Use the following arguments if you need to pass additional parameters to the API that aren't available via kwargs.
        # The extra values given here take precedence over values defined on the client or passed to this method.
        extra_headers: Headers | None = None,
        extra_query: Query | None = None,
        extra_body: Body | None = None,
        timeout: float | httpx.Timeout | None | NotGiven = not_given,
        idempotency_key: str | None = None,
    ) -> CompareSummarizeResponse:
        """
        Matches the reference version's rows with one compared version's rows by example
        key and summarizes paired score deltas for 1 to 100 numeric or boolean score
        columns in one pass without returning row payloads.

        For each score, returns paired and uncomparable row counts, increase, decrease,
        and tie counts, direction-aware improved and regressed counts when
        higher_is_better is supplied or declared without conflict by the scorer
        versions, paired means, mean delta (compared minus reference), sample standard
        deviation, standard error, the two-sided 95% Student's t confidence interval,
        and whether that interval excludes zero. Standard deviation, standard error,
        confidence interval, and significance are null when fewer than two rows are
        paired.

        Request bodies must be at most 1 MiB. Bodies larger than the limit are rejected
        with 413 Request Entity Too Large.

        Args:
          namespace: Namespace that assigned the scope reference.

          scope_id: For wandb, use the internal W&B project ID. Resolve an entity/project path with
              GET /v1/namespaces/wandb/projects/resolve. Percent-encode reserved characters so
              the reference occupies one URL path segment. Only printable ASCII is accepted.

          compare_to: EvaluationVersion ID to compare with the reference version.

          scores: Numeric or boolean score columns to summarize. Names must be unique.

          filter: Selects rows using column comparisons joined with AND, OR, and NOT. Parentheses
              group expressions and are required to mix AND and OR at one level. Parentheses
              nest at most 32 deep. NOT and - bind tighter than AND and OR. A filter can
              contain at most 100 predicates and 65,536 bytes of normalized JSON literals in
              total. In string comparisons with = or !=, \\** matches zero or more characters.
              Each version's row is tested on its own, and a matched row is kept when either
              version passes.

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
                "/v1/namespaces/{namespace}/scopes/{scope_id}/evaluation-versions/{evaluation_version_id}/rows/compare/summary",
                namespace=namespace,
                scope_id=scope_id,
                evaluation_version_id=evaluation_version_id,
            ),
            body=await async_maybe_transform(
                {
                    "compare_to": compare_to,
                    "scores": scores,
                    "filter": filter,
                },
                compare_summarize_params.CompareSummarizeParams,
            ),
            options=make_request_options(
                extra_headers=extra_headers,
                extra_query=extra_query,
                extra_body=extra_body,
                timeout=timeout,
                idempotency_key=idempotency_key,
            ),
            cast_to=CompareSummarizeResponse,
        )


class CompareResourceWithRawResponse:
    def __init__(self, compare: CompareResource) -> None:
        self._compare = compare

        self.list = to_raw_response_wrapper(
            compare.list,
        )
        self.rollups = to_raw_response_wrapper(
            compare.rollups,
        )
        self.search = to_raw_response_wrapper(
            compare.search,
        )
        self.summarize = to_raw_response_wrapper(
            compare.summarize,
        )


class AsyncCompareResourceWithRawResponse:
    def __init__(self, compare: AsyncCompareResource) -> None:
        self._compare = compare

        self.list = async_to_raw_response_wrapper(
            compare.list,
        )
        self.rollups = async_to_raw_response_wrapper(
            compare.rollups,
        )
        self.search = async_to_raw_response_wrapper(
            compare.search,
        )
        self.summarize = async_to_raw_response_wrapper(
            compare.summarize,
        )


class CompareResourceWithStreamingResponse:
    def __init__(self, compare: CompareResource) -> None:
        self._compare = compare

        self.list = to_streamed_response_wrapper(
            compare.list,
        )
        self.rollups = to_streamed_response_wrapper(
            compare.rollups,
        )
        self.search = to_streamed_response_wrapper(
            compare.search,
        )
        self.summarize = to_streamed_response_wrapper(
            compare.summarize,
        )


class AsyncCompareResourceWithStreamingResponse:
    def __init__(self, compare: AsyncCompareResource) -> None:
        self._compare = compare

        self.list = async_to_streamed_response_wrapper(
            compare.list,
        )
        self.rollups = async_to_streamed_response_wrapper(
            compare.rollups,
        )
        self.search = async_to_streamed_response_wrapper(
            compare.search,
        )
        self.summarize = async_to_streamed_response_wrapper(
            compare.summarize,
        )

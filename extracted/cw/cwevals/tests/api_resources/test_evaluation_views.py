# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

import os
from typing import Any, cast

import pytest

from tests.utils import assert_matches_type
from coreweave_evaluations import Client, AsyncClient
from coreweave_evaluations.types import (
    EvaluationViewGetResponse,
    EvaluationViewListResponse,
    EvaluationViewCreateResponse,
    EvaluationViewUpdateResponse,
    EvaluationViewRecordUseResponse,
    EvaluationViewListEvaluationsResponse,
)
from coreweave_evaluations._utils import parse_datetime

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")


class TestEvaluationViews:
    parametrize = pytest.mark.parametrize("client", [False, True], indirect=True, ids=["loose", "strict"])

    @parametrize
    def test_method_create(self, client: Client) -> None:
        evaluation_view = client.evaluation_views.create(
            namespace="wandb",
            scope_id="scope_id",
            definition={},
            name="x",
        )
        assert_matches_type(EvaluationViewCreateResponse, evaluation_view, path=["response"])

    @parametrize
    def test_method_create_with_all_params(self, client: Client) -> None:
        evaluation_view = client.evaluation_views.create(
            namespace="wandb",
            scope_id="scope_id",
            definition={
                "columns": {
                    "hidden": ["string"],
                    "order": ["string"],
                    "pinned": ["string"],
                },
                "filters": {
                    "attribute_filters": [
                        {
                            "field": "x",
                            "values": ["string"],
                        }
                    ],
                    "created_after": parse_datetime("2019-12-27T18:11:19.117Z"),
                    "created_before": parse_datetime("2019-12-27T18:11:19.117Z"),
                    "created_within": "P366D",
                    "dataset_ids": ["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
                    "filter": "filter",
                    "metric_filters": [
                        {
                            "metric": "x",
                            "max": 0,
                            "min": 0,
                        }
                    ],
                    "name_contains": "name_contains",
                    "own_only": True,
                    "tags": ["string"],
                },
                "grouping": {
                    "column_group_by": "x",
                    "row_group_by": ["string"],
                },
                "metrics": {
                    "default_aggregation": "mean",
                    "settings": [
                        {
                            "name": "x",
                            "aggregation": "mean",
                            "higher_is_better": True,
                            "missing_scores": "skip",
                        }
                    ],
                },
                "sort": [
                    {
                        "column": "x",
                        "direction": "asc",
                    }
                ],
            },
            name="x",
            attributes={"foo": "bar"},
        )
        assert_matches_type(EvaluationViewCreateResponse, evaluation_view, path=["response"])

    @parametrize
    def test_raw_response_create(self, client: Client) -> None:
        response = client.evaluation_views.with_raw_response.create(
            namespace="wandb",
            scope_id="scope_id",
            definition={},
            name="x",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        evaluation_view = response.parse()
        assert_matches_type(EvaluationViewCreateResponse, evaluation_view, path=["response"])

    @parametrize
    def test_streaming_response_create(self, client: Client) -> None:
        with client.evaluation_views.with_streaming_response.create(
            namespace="wandb",
            scope_id="scope_id",
            definition={},
            name="x",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            evaluation_view = response.parse()
            assert_matches_type(EvaluationViewCreateResponse, evaluation_view, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_create(self, client: Client) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            client.evaluation_views.with_raw_response.create(
                namespace="",
                scope_id="scope_id",
                definition={},
                name="x",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            client.evaluation_views.with_raw_response.create(
                namespace="wandb",
                scope_id="",
                definition={},
                name="x",
            )

    @parametrize
    def test_method_update(self, client: Client) -> None:
        evaluation_view = client.evaluation_views.update(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(EvaluationViewUpdateResponse, evaluation_view, path=["response"])

    @parametrize
    def test_method_update_with_all_params(self, client: Client) -> None:
        evaluation_view = client.evaluation_views.update(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            attributes={"foo": "bar"},
            definition={
                "columns": {
                    "hidden": ["string"],
                    "order": ["string"],
                    "pinned": ["string"],
                },
                "filters": {
                    "attribute_filters": [
                        {
                            "field": "x",
                            "values": ["string"],
                        }
                    ],
                    "created_after": parse_datetime("2019-12-27T18:11:19.117Z"),
                    "created_before": parse_datetime("2019-12-27T18:11:19.117Z"),
                    "created_within": "P366D",
                    "dataset_ids": ["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
                    "filter": "filter",
                    "metric_filters": [
                        {
                            "metric": "x",
                            "max": 0,
                            "min": 0,
                        }
                    ],
                    "name_contains": "name_contains",
                    "own_only": True,
                    "tags": ["string"],
                },
                "grouping": {
                    "column_group_by": "x",
                    "row_group_by": ["string"],
                },
                "metrics": {
                    "default_aggregation": "mean",
                    "settings": [
                        {
                            "name": "x",
                            "aggregation": "mean",
                            "higher_is_better": True,
                            "missing_scores": "skip",
                        }
                    ],
                },
                "sort": [
                    {
                        "column": "x",
                        "direction": "asc",
                    }
                ],
            },
            name="x",
        )
        assert_matches_type(EvaluationViewUpdateResponse, evaluation_view, path=["response"])

    @parametrize
    def test_raw_response_update(self, client: Client) -> None:
        response = client.evaluation_views.with_raw_response.update(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        evaluation_view = response.parse()
        assert_matches_type(EvaluationViewUpdateResponse, evaluation_view, path=["response"])

    @parametrize
    def test_streaming_response_update(self, client: Client) -> None:
        with client.evaluation_views.with_streaming_response.update(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            evaluation_view = response.parse()
            assert_matches_type(EvaluationViewUpdateResponse, evaluation_view, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_update(self, client: Client) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            client.evaluation_views.with_raw_response.update(
                evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            client.evaluation_views.with_raw_response.update(
                evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `evaluation_view_id` but received ''"):
            client.evaluation_views.with_raw_response.update(
                evaluation_view_id="",
                namespace="wandb",
                scope_id="scope_id",
            )

    @parametrize
    def test_method_list(self, client: Client) -> None:
        evaluation_view = client.evaluation_views.list(
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(EvaluationViewListResponse, evaluation_view, path=["response"])

    @parametrize
    def test_method_list_with_all_params(self, client: Client) -> None:
        evaluation_view = client.evaluation_views.list(
            namespace="wandb",
            scope_id="scope_id",
            cursor="cursor",
            limit=1,
            sort="created",
            used_only=True,
        )
        assert_matches_type(EvaluationViewListResponse, evaluation_view, path=["response"])

    @parametrize
    def test_raw_response_list(self, client: Client) -> None:
        response = client.evaluation_views.with_raw_response.list(
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        evaluation_view = response.parse()
        assert_matches_type(EvaluationViewListResponse, evaluation_view, path=["response"])

    @parametrize
    def test_streaming_response_list(self, client: Client) -> None:
        with client.evaluation_views.with_streaming_response.list(
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            evaluation_view = response.parse()
            assert_matches_type(EvaluationViewListResponse, evaluation_view, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_list(self, client: Client) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            client.evaluation_views.with_raw_response.list(
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            client.evaluation_views.with_raw_response.list(
                namespace="wandb",
                scope_id="",
            )

    @parametrize
    def test_method_delete(self, client: Client) -> None:
        evaluation_view = client.evaluation_views.delete(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert evaluation_view is None

    @parametrize
    def test_raw_response_delete(self, client: Client) -> None:
        response = client.evaluation_views.with_raw_response.delete(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        evaluation_view = response.parse()
        assert evaluation_view is None

    @parametrize
    def test_streaming_response_delete(self, client: Client) -> None:
        with client.evaluation_views.with_streaming_response.delete(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            evaluation_view = response.parse()
            assert evaluation_view is None

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_delete(self, client: Client) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            client.evaluation_views.with_raw_response.delete(
                evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            client.evaluation_views.with_raw_response.delete(
                evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `evaluation_view_id` but received ''"):
            client.evaluation_views.with_raw_response.delete(
                evaluation_view_id="",
                namespace="wandb",
                scope_id="scope_id",
            )

    @parametrize
    def test_method_get(self, client: Client) -> None:
        evaluation_view = client.evaluation_views.get(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(EvaluationViewGetResponse, evaluation_view, path=["response"])

    @parametrize
    def test_raw_response_get(self, client: Client) -> None:
        response = client.evaluation_views.with_raw_response.get(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        evaluation_view = response.parse()
        assert_matches_type(EvaluationViewGetResponse, evaluation_view, path=["response"])

    @parametrize
    def test_streaming_response_get(self, client: Client) -> None:
        with client.evaluation_views.with_streaming_response.get(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            evaluation_view = response.parse()
            assert_matches_type(EvaluationViewGetResponse, evaluation_view, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_get(self, client: Client) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            client.evaluation_views.with_raw_response.get(
                evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            client.evaluation_views.with_raw_response.get(
                evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `evaluation_view_id` but received ''"):
            client.evaluation_views.with_raw_response.get(
                evaluation_view_id="",
                namespace="wandb",
                scope_id="scope_id",
            )

    @parametrize
    def test_method_list_evaluations(self, client: Client) -> None:
        evaluation_view = client.evaluation_views.list_evaluations(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(EvaluationViewListEvaluationsResponse, evaluation_view, path=["response"])

    @parametrize
    def test_method_list_evaluations_with_all_params(self, client: Client) -> None:
        evaluation_view = client.evaluation_views.list_evaluations(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            cursor="cursor",
            limit=1,
        )
        assert_matches_type(EvaluationViewListEvaluationsResponse, evaluation_view, path=["response"])

    @parametrize
    def test_raw_response_list_evaluations(self, client: Client) -> None:
        response = client.evaluation_views.with_raw_response.list_evaluations(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        evaluation_view = response.parse()
        assert_matches_type(EvaluationViewListEvaluationsResponse, evaluation_view, path=["response"])

    @parametrize
    def test_streaming_response_list_evaluations(self, client: Client) -> None:
        with client.evaluation_views.with_streaming_response.list_evaluations(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            evaluation_view = response.parse()
            assert_matches_type(EvaluationViewListEvaluationsResponse, evaluation_view, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_list_evaluations(self, client: Client) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            client.evaluation_views.with_raw_response.list_evaluations(
                evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            client.evaluation_views.with_raw_response.list_evaluations(
                evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `evaluation_view_id` but received ''"):
            client.evaluation_views.with_raw_response.list_evaluations(
                evaluation_view_id="",
                namespace="wandb",
                scope_id="scope_id",
            )

    @parametrize
    def test_method_record_use(self, client: Client) -> None:
        evaluation_view = client.evaluation_views.record_use(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(EvaluationViewRecordUseResponse, evaluation_view, path=["response"])

    @parametrize
    def test_raw_response_record_use(self, client: Client) -> None:
        response = client.evaluation_views.with_raw_response.record_use(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        evaluation_view = response.parse()
        assert_matches_type(EvaluationViewRecordUseResponse, evaluation_view, path=["response"])

    @parametrize
    def test_streaming_response_record_use(self, client: Client) -> None:
        with client.evaluation_views.with_streaming_response.record_use(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            evaluation_view = response.parse()
            assert_matches_type(EvaluationViewRecordUseResponse, evaluation_view, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_record_use(self, client: Client) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            client.evaluation_views.with_raw_response.record_use(
                evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            client.evaluation_views.with_raw_response.record_use(
                evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `evaluation_view_id` but received ''"):
            client.evaluation_views.with_raw_response.record_use(
                evaluation_view_id="",
                namespace="wandb",
                scope_id="scope_id",
            )


class TestAsyncEvaluationViews:
    parametrize = pytest.mark.parametrize(
        "async_client", [False, True, {"http_client": "aiohttp"}], indirect=True, ids=["loose", "strict", "aiohttp"]
    )

    @parametrize
    async def test_method_create(self, async_client: AsyncClient) -> None:
        evaluation_view = await async_client.evaluation_views.create(
            namespace="wandb",
            scope_id="scope_id",
            definition={},
            name="x",
        )
        assert_matches_type(EvaluationViewCreateResponse, evaluation_view, path=["response"])

    @parametrize
    async def test_method_create_with_all_params(self, async_client: AsyncClient) -> None:
        evaluation_view = await async_client.evaluation_views.create(
            namespace="wandb",
            scope_id="scope_id",
            definition={
                "columns": {
                    "hidden": ["string"],
                    "order": ["string"],
                    "pinned": ["string"],
                },
                "filters": {
                    "attribute_filters": [
                        {
                            "field": "x",
                            "values": ["string"],
                        }
                    ],
                    "created_after": parse_datetime("2019-12-27T18:11:19.117Z"),
                    "created_before": parse_datetime("2019-12-27T18:11:19.117Z"),
                    "created_within": "P366D",
                    "dataset_ids": ["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
                    "filter": "filter",
                    "metric_filters": [
                        {
                            "metric": "x",
                            "max": 0,
                            "min": 0,
                        }
                    ],
                    "name_contains": "name_contains",
                    "own_only": True,
                    "tags": ["string"],
                },
                "grouping": {
                    "column_group_by": "x",
                    "row_group_by": ["string"],
                },
                "metrics": {
                    "default_aggregation": "mean",
                    "settings": [
                        {
                            "name": "x",
                            "aggregation": "mean",
                            "higher_is_better": True,
                            "missing_scores": "skip",
                        }
                    ],
                },
                "sort": [
                    {
                        "column": "x",
                        "direction": "asc",
                    }
                ],
            },
            name="x",
            attributes={"foo": "bar"},
        )
        assert_matches_type(EvaluationViewCreateResponse, evaluation_view, path=["response"])

    @parametrize
    async def test_raw_response_create(self, async_client: AsyncClient) -> None:
        response = await async_client.evaluation_views.with_raw_response.create(
            namespace="wandb",
            scope_id="scope_id",
            definition={},
            name="x",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        evaluation_view = await response.parse()
        assert_matches_type(EvaluationViewCreateResponse, evaluation_view, path=["response"])

    @parametrize
    async def test_streaming_response_create(self, async_client: AsyncClient) -> None:
        async with async_client.evaluation_views.with_streaming_response.create(
            namespace="wandb",
            scope_id="scope_id",
            definition={},
            name="x",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            evaluation_view = await response.parse()
            assert_matches_type(EvaluationViewCreateResponse, evaluation_view, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_create(self, async_client: AsyncClient) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            await async_client.evaluation_views.with_raw_response.create(
                namespace="",
                scope_id="scope_id",
                definition={},
                name="x",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            await async_client.evaluation_views.with_raw_response.create(
                namespace="wandb",
                scope_id="",
                definition={},
                name="x",
            )

    @parametrize
    async def test_method_update(self, async_client: AsyncClient) -> None:
        evaluation_view = await async_client.evaluation_views.update(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(EvaluationViewUpdateResponse, evaluation_view, path=["response"])

    @parametrize
    async def test_method_update_with_all_params(self, async_client: AsyncClient) -> None:
        evaluation_view = await async_client.evaluation_views.update(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            attributes={"foo": "bar"},
            definition={
                "columns": {
                    "hidden": ["string"],
                    "order": ["string"],
                    "pinned": ["string"],
                },
                "filters": {
                    "attribute_filters": [
                        {
                            "field": "x",
                            "values": ["string"],
                        }
                    ],
                    "created_after": parse_datetime("2019-12-27T18:11:19.117Z"),
                    "created_before": parse_datetime("2019-12-27T18:11:19.117Z"),
                    "created_within": "P366D",
                    "dataset_ids": ["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
                    "filter": "filter",
                    "metric_filters": [
                        {
                            "metric": "x",
                            "max": 0,
                            "min": 0,
                        }
                    ],
                    "name_contains": "name_contains",
                    "own_only": True,
                    "tags": ["string"],
                },
                "grouping": {
                    "column_group_by": "x",
                    "row_group_by": ["string"],
                },
                "metrics": {
                    "default_aggregation": "mean",
                    "settings": [
                        {
                            "name": "x",
                            "aggregation": "mean",
                            "higher_is_better": True,
                            "missing_scores": "skip",
                        }
                    ],
                },
                "sort": [
                    {
                        "column": "x",
                        "direction": "asc",
                    }
                ],
            },
            name="x",
        )
        assert_matches_type(EvaluationViewUpdateResponse, evaluation_view, path=["response"])

    @parametrize
    async def test_raw_response_update(self, async_client: AsyncClient) -> None:
        response = await async_client.evaluation_views.with_raw_response.update(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        evaluation_view = await response.parse()
        assert_matches_type(EvaluationViewUpdateResponse, evaluation_view, path=["response"])

    @parametrize
    async def test_streaming_response_update(self, async_client: AsyncClient) -> None:
        async with async_client.evaluation_views.with_streaming_response.update(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            evaluation_view = await response.parse()
            assert_matches_type(EvaluationViewUpdateResponse, evaluation_view, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_update(self, async_client: AsyncClient) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            await async_client.evaluation_views.with_raw_response.update(
                evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            await async_client.evaluation_views.with_raw_response.update(
                evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `evaluation_view_id` but received ''"):
            await async_client.evaluation_views.with_raw_response.update(
                evaluation_view_id="",
                namespace="wandb",
                scope_id="scope_id",
            )

    @parametrize
    async def test_method_list(self, async_client: AsyncClient) -> None:
        evaluation_view = await async_client.evaluation_views.list(
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(EvaluationViewListResponse, evaluation_view, path=["response"])

    @parametrize
    async def test_method_list_with_all_params(self, async_client: AsyncClient) -> None:
        evaluation_view = await async_client.evaluation_views.list(
            namespace="wandb",
            scope_id="scope_id",
            cursor="cursor",
            limit=1,
            sort="created",
            used_only=True,
        )
        assert_matches_type(EvaluationViewListResponse, evaluation_view, path=["response"])

    @parametrize
    async def test_raw_response_list(self, async_client: AsyncClient) -> None:
        response = await async_client.evaluation_views.with_raw_response.list(
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        evaluation_view = await response.parse()
        assert_matches_type(EvaluationViewListResponse, evaluation_view, path=["response"])

    @parametrize
    async def test_streaming_response_list(self, async_client: AsyncClient) -> None:
        async with async_client.evaluation_views.with_streaming_response.list(
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            evaluation_view = await response.parse()
            assert_matches_type(EvaluationViewListResponse, evaluation_view, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_list(self, async_client: AsyncClient) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            await async_client.evaluation_views.with_raw_response.list(
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            await async_client.evaluation_views.with_raw_response.list(
                namespace="wandb",
                scope_id="",
            )

    @parametrize
    async def test_method_delete(self, async_client: AsyncClient) -> None:
        evaluation_view = await async_client.evaluation_views.delete(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert evaluation_view is None

    @parametrize
    async def test_raw_response_delete(self, async_client: AsyncClient) -> None:
        response = await async_client.evaluation_views.with_raw_response.delete(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        evaluation_view = await response.parse()
        assert evaluation_view is None

    @parametrize
    async def test_streaming_response_delete(self, async_client: AsyncClient) -> None:
        async with async_client.evaluation_views.with_streaming_response.delete(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            evaluation_view = await response.parse()
            assert evaluation_view is None

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_delete(self, async_client: AsyncClient) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            await async_client.evaluation_views.with_raw_response.delete(
                evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            await async_client.evaluation_views.with_raw_response.delete(
                evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `evaluation_view_id` but received ''"):
            await async_client.evaluation_views.with_raw_response.delete(
                evaluation_view_id="",
                namespace="wandb",
                scope_id="scope_id",
            )

    @parametrize
    async def test_method_get(self, async_client: AsyncClient) -> None:
        evaluation_view = await async_client.evaluation_views.get(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(EvaluationViewGetResponse, evaluation_view, path=["response"])

    @parametrize
    async def test_raw_response_get(self, async_client: AsyncClient) -> None:
        response = await async_client.evaluation_views.with_raw_response.get(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        evaluation_view = await response.parse()
        assert_matches_type(EvaluationViewGetResponse, evaluation_view, path=["response"])

    @parametrize
    async def test_streaming_response_get(self, async_client: AsyncClient) -> None:
        async with async_client.evaluation_views.with_streaming_response.get(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            evaluation_view = await response.parse()
            assert_matches_type(EvaluationViewGetResponse, evaluation_view, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_get(self, async_client: AsyncClient) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            await async_client.evaluation_views.with_raw_response.get(
                evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            await async_client.evaluation_views.with_raw_response.get(
                evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `evaluation_view_id` but received ''"):
            await async_client.evaluation_views.with_raw_response.get(
                evaluation_view_id="",
                namespace="wandb",
                scope_id="scope_id",
            )

    @parametrize
    async def test_method_list_evaluations(self, async_client: AsyncClient) -> None:
        evaluation_view = await async_client.evaluation_views.list_evaluations(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(EvaluationViewListEvaluationsResponse, evaluation_view, path=["response"])

    @parametrize
    async def test_method_list_evaluations_with_all_params(self, async_client: AsyncClient) -> None:
        evaluation_view = await async_client.evaluation_views.list_evaluations(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            cursor="cursor",
            limit=1,
        )
        assert_matches_type(EvaluationViewListEvaluationsResponse, evaluation_view, path=["response"])

    @parametrize
    async def test_raw_response_list_evaluations(self, async_client: AsyncClient) -> None:
        response = await async_client.evaluation_views.with_raw_response.list_evaluations(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        evaluation_view = await response.parse()
        assert_matches_type(EvaluationViewListEvaluationsResponse, evaluation_view, path=["response"])

    @parametrize
    async def test_streaming_response_list_evaluations(self, async_client: AsyncClient) -> None:
        async with async_client.evaluation_views.with_streaming_response.list_evaluations(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            evaluation_view = await response.parse()
            assert_matches_type(EvaluationViewListEvaluationsResponse, evaluation_view, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_list_evaluations(self, async_client: AsyncClient) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            await async_client.evaluation_views.with_raw_response.list_evaluations(
                evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            await async_client.evaluation_views.with_raw_response.list_evaluations(
                evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `evaluation_view_id` but received ''"):
            await async_client.evaluation_views.with_raw_response.list_evaluations(
                evaluation_view_id="",
                namespace="wandb",
                scope_id="scope_id",
            )

    @parametrize
    async def test_method_record_use(self, async_client: AsyncClient) -> None:
        evaluation_view = await async_client.evaluation_views.record_use(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(EvaluationViewRecordUseResponse, evaluation_view, path=["response"])

    @parametrize
    async def test_raw_response_record_use(self, async_client: AsyncClient) -> None:
        response = await async_client.evaluation_views.with_raw_response.record_use(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        evaluation_view = await response.parse()
        assert_matches_type(EvaluationViewRecordUseResponse, evaluation_view, path=["response"])

    @parametrize
    async def test_streaming_response_record_use(self, async_client: AsyncClient) -> None:
        async with async_client.evaluation_views.with_streaming_response.record_use(
            evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            evaluation_view = await response.parse()
            assert_matches_type(EvaluationViewRecordUseResponse, evaluation_view, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_record_use(self, async_client: AsyncClient) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            await async_client.evaluation_views.with_raw_response.record_use(
                evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            await async_client.evaluation_views.with_raw_response.record_use(
                evaluation_view_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `evaluation_view_id` but received ''"):
            await async_client.evaluation_views.with_raw_response.record_use(
                evaluation_view_id="",
                namespace="wandb",
                scope_id="scope_id",
            )

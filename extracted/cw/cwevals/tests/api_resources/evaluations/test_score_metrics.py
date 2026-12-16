# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

import os
from typing import Any, cast

import pytest

from tests.utils import assert_matches_type
from coreweave_evaluations import Client, AsyncClient
from coreweave_evaluations.types.evaluations import ScoreMetricBatchListResponse

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")


class TestScoreMetrics:
    parametrize = pytest.mark.parametrize("client", [False, True], indirect=True, ids=["loose", "strict"])

    @parametrize
    def test_method_batch_list(self, client: Client) -> None:
        score_metric = client.evaluations.score_metrics.batch_list(
            namespace="wandb",
            scope_id="scope_id",
            evaluation_ids=["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
        )
        assert_matches_type(ScoreMetricBatchListResponse, score_metric, path=["response"])

    @parametrize
    def test_method_batch_list_with_all_params(self, client: Client) -> None:
        score_metric = client.evaluations.score_metrics.batch_list(
            namespace="wandb",
            scope_id="scope_id",
            evaluation_ids=["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
            metrics=["string"],
        )
        assert_matches_type(ScoreMetricBatchListResponse, score_metric, path=["response"])

    @parametrize
    def test_raw_response_batch_list(self, client: Client) -> None:
        response = client.evaluations.score_metrics.with_raw_response.batch_list(
            namespace="wandb",
            scope_id="scope_id",
            evaluation_ids=["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        score_metric = response.parse()
        assert_matches_type(ScoreMetricBatchListResponse, score_metric, path=["response"])

    @parametrize
    def test_streaming_response_batch_list(self, client: Client) -> None:
        with client.evaluations.score_metrics.with_streaming_response.batch_list(
            namespace="wandb",
            scope_id="scope_id",
            evaluation_ids=["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            score_metric = response.parse()
            assert_matches_type(ScoreMetricBatchListResponse, score_metric, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_batch_list(self, client: Client) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            client.evaluations.score_metrics.with_raw_response.batch_list(
                namespace="",
                scope_id="scope_id",
                evaluation_ids=["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            client.evaluations.score_metrics.with_raw_response.batch_list(
                namespace="wandb",
                scope_id="",
                evaluation_ids=["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
            )


class TestAsyncScoreMetrics:
    parametrize = pytest.mark.parametrize(
        "async_client", [False, True, {"http_client": "aiohttp"}], indirect=True, ids=["loose", "strict", "aiohttp"]
    )

    @parametrize
    async def test_method_batch_list(self, async_client: AsyncClient) -> None:
        score_metric = await async_client.evaluations.score_metrics.batch_list(
            namespace="wandb",
            scope_id="scope_id",
            evaluation_ids=["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
        )
        assert_matches_type(ScoreMetricBatchListResponse, score_metric, path=["response"])

    @parametrize
    async def test_method_batch_list_with_all_params(self, async_client: AsyncClient) -> None:
        score_metric = await async_client.evaluations.score_metrics.batch_list(
            namespace="wandb",
            scope_id="scope_id",
            evaluation_ids=["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
            metrics=["string"],
        )
        assert_matches_type(ScoreMetricBatchListResponse, score_metric, path=["response"])

    @parametrize
    async def test_raw_response_batch_list(self, async_client: AsyncClient) -> None:
        response = await async_client.evaluations.score_metrics.with_raw_response.batch_list(
            namespace="wandb",
            scope_id="scope_id",
            evaluation_ids=["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        score_metric = await response.parse()
        assert_matches_type(ScoreMetricBatchListResponse, score_metric, path=["response"])

    @parametrize
    async def test_streaming_response_batch_list(self, async_client: AsyncClient) -> None:
        async with async_client.evaluations.score_metrics.with_streaming_response.batch_list(
            namespace="wandb",
            scope_id="scope_id",
            evaluation_ids=["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            score_metric = await response.parse()
            assert_matches_type(ScoreMetricBatchListResponse, score_metric, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_batch_list(self, async_client: AsyncClient) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            await async_client.evaluations.score_metrics.with_raw_response.batch_list(
                namespace="",
                scope_id="scope_id",
                evaluation_ids=["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            await async_client.evaluations.score_metrics.with_raw_response.batch_list(
                namespace="wandb",
                scope_id="",
                evaluation_ids=["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
            )

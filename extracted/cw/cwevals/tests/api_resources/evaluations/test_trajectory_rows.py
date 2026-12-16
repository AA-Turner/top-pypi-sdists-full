# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

import os
from typing import Any, cast

import pytest

from tests.utils import assert_matches_type
from coreweave_evaluations import Client, AsyncClient
from coreweave_evaluations.types.evaluations import (
    TrajectoryRowGetResponse,
    TrajectoryRowListResponse,
    TrajectoryRowSearchResponse,
)

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")


class TestTrajectoryRows:
    parametrize = pytest.mark.parametrize("client", [False, True], indirect=True, ids=["loose", "strict"])

    @parametrize
    def test_method_list(self, client: Client) -> None:
        trajectory_row = client.evaluations.trajectory_rows.list(
            evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(TrajectoryRowListResponse, trajectory_row, path=["response"])

    @parametrize
    def test_method_list_with_all_params(self, client: Client) -> None:
        trajectory_row = client.evaluations.trajectory_rows.list(
            evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            cursor="cursor",
            filter="filter",
            include_score_attributes=True,
            limit=1,
            order_by="order_by",
        )
        assert_matches_type(TrajectoryRowListResponse, trajectory_row, path=["response"])

    @parametrize
    def test_raw_response_list(self, client: Client) -> None:
        response = client.evaluations.trajectory_rows.with_raw_response.list(
            evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        trajectory_row = response.parse()
        assert_matches_type(TrajectoryRowListResponse, trajectory_row, path=["response"])

    @parametrize
    def test_streaming_response_list(self, client: Client) -> None:
        with client.evaluations.trajectory_rows.with_streaming_response.list(
            evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            trajectory_row = response.parse()
            assert_matches_type(TrajectoryRowListResponse, trajectory_row, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_list(self, client: Client) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            client.evaluations.trajectory_rows.with_raw_response.list(
                evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            client.evaluations.trajectory_rows.with_raw_response.list(
                evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `evaluation_id` but received ''"):
            client.evaluations.trajectory_rows.with_raw_response.list(
                evaluation_id="",
                namespace="wandb",
                scope_id="scope_id",
            )

    @parametrize
    def test_method_get(self, client: Client) -> None:
        trajectory_row = client.evaluations.trajectory_rows.get(
            trajectory_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
        )
        assert_matches_type(TrajectoryRowGetResponse, trajectory_row, path=["response"])

    @parametrize
    def test_method_get_with_all_params(self, client: Client) -> None:
        trajectory_row = client.evaluations.trajectory_rows.get(
            trajectory_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            include_score_attributes=True,
        )
        assert_matches_type(TrajectoryRowGetResponse, trajectory_row, path=["response"])

    @parametrize
    def test_raw_response_get(self, client: Client) -> None:
        response = client.evaluations.trajectory_rows.with_raw_response.get(
            trajectory_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        trajectory_row = response.parse()
        assert_matches_type(TrajectoryRowGetResponse, trajectory_row, path=["response"])

    @parametrize
    def test_streaming_response_get(self, client: Client) -> None:
        with client.evaluations.trajectory_rows.with_streaming_response.get(
            trajectory_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            trajectory_row = response.parse()
            assert_matches_type(TrajectoryRowGetResponse, trajectory_row, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_get(self, client: Client) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            client.evaluations.trajectory_rows.with_raw_response.get(
                trajectory_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
                evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            client.evaluations.trajectory_rows.with_raw_response.get(
                trajectory_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
                evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `evaluation_id` but received ''"):
            client.evaluations.trajectory_rows.with_raw_response.get(
                trajectory_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="scope_id",
                evaluation_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `trajectory_id` but received ''"):
            client.evaluations.trajectory_rows.with_raw_response.get(
                trajectory_id="",
                namespace="wandb",
                scope_id="scope_id",
                evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            )

    @parametrize
    def test_method_search(self, client: Client) -> None:
        trajectory_row = client.evaluations.trajectory_rows.search(
            evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(TrajectoryRowSearchResponse, trajectory_row, path=["response"])

    @parametrize
    def test_method_search_with_all_params(self, client: Client) -> None:
        trajectory_row = client.evaluations.trajectory_rows.search(
            evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            cursor="cursor",
            filter="filter",
            include_score_attributes=True,
            limit=1,
            order_by="order_by",
        )
        assert_matches_type(TrajectoryRowSearchResponse, trajectory_row, path=["response"])

    @parametrize
    def test_raw_response_search(self, client: Client) -> None:
        response = client.evaluations.trajectory_rows.with_raw_response.search(
            evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        trajectory_row = response.parse()
        assert_matches_type(TrajectoryRowSearchResponse, trajectory_row, path=["response"])

    @parametrize
    def test_streaming_response_search(self, client: Client) -> None:
        with client.evaluations.trajectory_rows.with_streaming_response.search(
            evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            trajectory_row = response.parse()
            assert_matches_type(TrajectoryRowSearchResponse, trajectory_row, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_search(self, client: Client) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            client.evaluations.trajectory_rows.with_raw_response.search(
                evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            client.evaluations.trajectory_rows.with_raw_response.search(
                evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `evaluation_id` but received ''"):
            client.evaluations.trajectory_rows.with_raw_response.search(
                evaluation_id="",
                namespace="wandb",
                scope_id="scope_id",
            )


class TestAsyncTrajectoryRows:
    parametrize = pytest.mark.parametrize(
        "async_client", [False, True, {"http_client": "aiohttp"}], indirect=True, ids=["loose", "strict", "aiohttp"]
    )

    @parametrize
    async def test_method_list(self, async_client: AsyncClient) -> None:
        trajectory_row = await async_client.evaluations.trajectory_rows.list(
            evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(TrajectoryRowListResponse, trajectory_row, path=["response"])

    @parametrize
    async def test_method_list_with_all_params(self, async_client: AsyncClient) -> None:
        trajectory_row = await async_client.evaluations.trajectory_rows.list(
            evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            cursor="cursor",
            filter="filter",
            include_score_attributes=True,
            limit=1,
            order_by="order_by",
        )
        assert_matches_type(TrajectoryRowListResponse, trajectory_row, path=["response"])

    @parametrize
    async def test_raw_response_list(self, async_client: AsyncClient) -> None:
        response = await async_client.evaluations.trajectory_rows.with_raw_response.list(
            evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        trajectory_row = await response.parse()
        assert_matches_type(TrajectoryRowListResponse, trajectory_row, path=["response"])

    @parametrize
    async def test_streaming_response_list(self, async_client: AsyncClient) -> None:
        async with async_client.evaluations.trajectory_rows.with_streaming_response.list(
            evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            trajectory_row = await response.parse()
            assert_matches_type(TrajectoryRowListResponse, trajectory_row, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_list(self, async_client: AsyncClient) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            await async_client.evaluations.trajectory_rows.with_raw_response.list(
                evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            await async_client.evaluations.trajectory_rows.with_raw_response.list(
                evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `evaluation_id` but received ''"):
            await async_client.evaluations.trajectory_rows.with_raw_response.list(
                evaluation_id="",
                namespace="wandb",
                scope_id="scope_id",
            )

    @parametrize
    async def test_method_get(self, async_client: AsyncClient) -> None:
        trajectory_row = await async_client.evaluations.trajectory_rows.get(
            trajectory_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
        )
        assert_matches_type(TrajectoryRowGetResponse, trajectory_row, path=["response"])

    @parametrize
    async def test_method_get_with_all_params(self, async_client: AsyncClient) -> None:
        trajectory_row = await async_client.evaluations.trajectory_rows.get(
            trajectory_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            include_score_attributes=True,
        )
        assert_matches_type(TrajectoryRowGetResponse, trajectory_row, path=["response"])

    @parametrize
    async def test_raw_response_get(self, async_client: AsyncClient) -> None:
        response = await async_client.evaluations.trajectory_rows.with_raw_response.get(
            trajectory_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        trajectory_row = await response.parse()
        assert_matches_type(TrajectoryRowGetResponse, trajectory_row, path=["response"])

    @parametrize
    async def test_streaming_response_get(self, async_client: AsyncClient) -> None:
        async with async_client.evaluations.trajectory_rows.with_streaming_response.get(
            trajectory_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            trajectory_row = await response.parse()
            assert_matches_type(TrajectoryRowGetResponse, trajectory_row, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_get(self, async_client: AsyncClient) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            await async_client.evaluations.trajectory_rows.with_raw_response.get(
                trajectory_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
                evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            await async_client.evaluations.trajectory_rows.with_raw_response.get(
                trajectory_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
                evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `evaluation_id` but received ''"):
            await async_client.evaluations.trajectory_rows.with_raw_response.get(
                trajectory_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="scope_id",
                evaluation_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `trajectory_id` but received ''"):
            await async_client.evaluations.trajectory_rows.with_raw_response.get(
                trajectory_id="",
                namespace="wandb",
                scope_id="scope_id",
                evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            )

    @parametrize
    async def test_method_search(self, async_client: AsyncClient) -> None:
        trajectory_row = await async_client.evaluations.trajectory_rows.search(
            evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(TrajectoryRowSearchResponse, trajectory_row, path=["response"])

    @parametrize
    async def test_method_search_with_all_params(self, async_client: AsyncClient) -> None:
        trajectory_row = await async_client.evaluations.trajectory_rows.search(
            evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            cursor="cursor",
            filter="filter",
            include_score_attributes=True,
            limit=1,
            order_by="order_by",
        )
        assert_matches_type(TrajectoryRowSearchResponse, trajectory_row, path=["response"])

    @parametrize
    async def test_raw_response_search(self, async_client: AsyncClient) -> None:
        response = await async_client.evaluations.trajectory_rows.with_raw_response.search(
            evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        trajectory_row = await response.parse()
        assert_matches_type(TrajectoryRowSearchResponse, trajectory_row, path=["response"])

    @parametrize
    async def test_streaming_response_search(self, async_client: AsyncClient) -> None:
        async with async_client.evaluations.trajectory_rows.with_streaming_response.search(
            evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            trajectory_row = await response.parse()
            assert_matches_type(TrajectoryRowSearchResponse, trajectory_row, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_search(self, async_client: AsyncClient) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            await async_client.evaluations.trajectory_rows.with_raw_response.search(
                evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            await async_client.evaluations.trajectory_rows.with_raw_response.search(
                evaluation_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `evaluation_id` but received ''"):
            await async_client.evaluations.trajectory_rows.with_raw_response.search(
                evaluation_id="",
                namespace="wandb",
                scope_id="scope_id",
            )

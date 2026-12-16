# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

import os
from typing import Any, cast

import pytest

from tests.utils import assert_matches_type
from coreweave_evaluations import Client, AsyncClient
from coreweave_evaluations.types import (
    ScorerGetResponse,
    ScorerListResponse,
    ScorerCreateResponse,
)

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")


class TestScorers:
    parametrize = pytest.mark.parametrize("client", [False, True], indirect=True, ids=["loose", "strict"])

    @parametrize
    def test_method_create(self, client: Client) -> None:
        scorer = client.scorers.create(
            namespace="wandb",
            scope_id="scope_id",
            allowed_target_kinds=["case"],
            name="x",
            value_type="null",
        )
        assert_matches_type(ScorerCreateResponse, scorer, path=["response"])

    @parametrize
    def test_method_create_with_all_params(self, client: Client) -> None:
        scorer = client.scorers.create(
            namespace="wandb",
            scope_id="scope_id",
            allowed_target_kinds=["case"],
            name="x",
            value_type="null",
            description="description",
            higher_is_better=True,
            implementation={
                "kind": "llm_judge",
                "attributes": {"foo": "bar"},
                "code": {
                    "uri": "x",
                    "ref": "x",
                },
                "display_name": "x",
                "endpoint": {"uri": "x"},
                "model": {
                    "name": "x",
                    "provider": "x",
                },
                "parameters": {"foo": "bar"},
                "prompt": {
                    "digest": "ecc2efdd09bd231a9ad9bd2aada37aa7ccc3d38a03cc25beb6c28aa0aaa316be",
                    "text": "text",
                    "uri": "x",
                },
                "revision": "x",
            },
        )
        assert_matches_type(ScorerCreateResponse, scorer, path=["response"])

    @parametrize
    def test_raw_response_create(self, client: Client) -> None:
        response = client.scorers.with_raw_response.create(
            namespace="wandb",
            scope_id="scope_id",
            allowed_target_kinds=["case"],
            name="x",
            value_type="null",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        scorer = response.parse()
        assert_matches_type(ScorerCreateResponse, scorer, path=["response"])

    @parametrize
    def test_streaming_response_create(self, client: Client) -> None:
        with client.scorers.with_streaming_response.create(
            namespace="wandb",
            scope_id="scope_id",
            allowed_target_kinds=["case"],
            name="x",
            value_type="null",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            scorer = response.parse()
            assert_matches_type(ScorerCreateResponse, scorer, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_create(self, client: Client) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            client.scorers.with_raw_response.create(
                namespace="",
                scope_id="scope_id",
                allowed_target_kinds=["case"],
                name="x",
                value_type="null",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            client.scorers.with_raw_response.create(
                namespace="wandb",
                scope_id="",
                allowed_target_kinds=["case"],
                name="x",
                value_type="null",
            )

    @parametrize
    def test_method_list(self, client: Client) -> None:
        scorer = client.scorers.list(
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(ScorerListResponse, scorer, path=["response"])

    @parametrize
    def test_method_list_with_all_params(self, client: Client) -> None:
        scorer = client.scorers.list(
            namespace="wandb",
            scope_id="scope_id",
            cursor="cursor",
            limit=1,
        )
        assert_matches_type(ScorerListResponse, scorer, path=["response"])

    @parametrize
    def test_raw_response_list(self, client: Client) -> None:
        response = client.scorers.with_raw_response.list(
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        scorer = response.parse()
        assert_matches_type(ScorerListResponse, scorer, path=["response"])

    @parametrize
    def test_streaming_response_list(self, client: Client) -> None:
        with client.scorers.with_streaming_response.list(
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            scorer = response.parse()
            assert_matches_type(ScorerListResponse, scorer, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_list(self, client: Client) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            client.scorers.with_raw_response.list(
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            client.scorers.with_raw_response.list(
                namespace="wandb",
                scope_id="",
            )

    @parametrize
    def test_method_delete(self, client: Client) -> None:
        scorer = client.scorers.delete(
            scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert scorer is None

    @parametrize
    def test_raw_response_delete(self, client: Client) -> None:
        response = client.scorers.with_raw_response.delete(
            scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        scorer = response.parse()
        assert scorer is None

    @parametrize
    def test_streaming_response_delete(self, client: Client) -> None:
        with client.scorers.with_streaming_response.delete(
            scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            scorer = response.parse()
            assert scorer is None

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_delete(self, client: Client) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            client.scorers.with_raw_response.delete(
                scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            client.scorers.with_raw_response.delete(
                scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scorer_id` but received ''"):
            client.scorers.with_raw_response.delete(
                scorer_id="",
                namespace="wandb",
                scope_id="scope_id",
            )

    @parametrize
    def test_method_get(self, client: Client) -> None:
        scorer = client.scorers.get(
            scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(ScorerGetResponse, scorer, path=["response"])

    @parametrize
    def test_raw_response_get(self, client: Client) -> None:
        response = client.scorers.with_raw_response.get(
            scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        scorer = response.parse()
        assert_matches_type(ScorerGetResponse, scorer, path=["response"])

    @parametrize
    def test_streaming_response_get(self, client: Client) -> None:
        with client.scorers.with_streaming_response.get(
            scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            scorer = response.parse()
            assert_matches_type(ScorerGetResponse, scorer, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_get(self, client: Client) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            client.scorers.with_raw_response.get(
                scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            client.scorers.with_raw_response.get(
                scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scorer_id` but received ''"):
            client.scorers.with_raw_response.get(
                scorer_id="",
                namespace="wandb",
                scope_id="scope_id",
            )


class TestAsyncScorers:
    parametrize = pytest.mark.parametrize(
        "async_client", [False, True, {"http_client": "aiohttp"}], indirect=True, ids=["loose", "strict", "aiohttp"]
    )

    @parametrize
    async def test_method_create(self, async_client: AsyncClient) -> None:
        scorer = await async_client.scorers.create(
            namespace="wandb",
            scope_id="scope_id",
            allowed_target_kinds=["case"],
            name="x",
            value_type="null",
        )
        assert_matches_type(ScorerCreateResponse, scorer, path=["response"])

    @parametrize
    async def test_method_create_with_all_params(self, async_client: AsyncClient) -> None:
        scorer = await async_client.scorers.create(
            namespace="wandb",
            scope_id="scope_id",
            allowed_target_kinds=["case"],
            name="x",
            value_type="null",
            description="description",
            higher_is_better=True,
            implementation={
                "kind": "llm_judge",
                "attributes": {"foo": "bar"},
                "code": {
                    "uri": "x",
                    "ref": "x",
                },
                "display_name": "x",
                "endpoint": {"uri": "x"},
                "model": {
                    "name": "x",
                    "provider": "x",
                },
                "parameters": {"foo": "bar"},
                "prompt": {
                    "digest": "ecc2efdd09bd231a9ad9bd2aada37aa7ccc3d38a03cc25beb6c28aa0aaa316be",
                    "text": "text",
                    "uri": "x",
                },
                "revision": "x",
            },
        )
        assert_matches_type(ScorerCreateResponse, scorer, path=["response"])

    @parametrize
    async def test_raw_response_create(self, async_client: AsyncClient) -> None:
        response = await async_client.scorers.with_raw_response.create(
            namespace="wandb",
            scope_id="scope_id",
            allowed_target_kinds=["case"],
            name="x",
            value_type="null",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        scorer = await response.parse()
        assert_matches_type(ScorerCreateResponse, scorer, path=["response"])

    @parametrize
    async def test_streaming_response_create(self, async_client: AsyncClient) -> None:
        async with async_client.scorers.with_streaming_response.create(
            namespace="wandb",
            scope_id="scope_id",
            allowed_target_kinds=["case"],
            name="x",
            value_type="null",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            scorer = await response.parse()
            assert_matches_type(ScorerCreateResponse, scorer, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_create(self, async_client: AsyncClient) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            await async_client.scorers.with_raw_response.create(
                namespace="",
                scope_id="scope_id",
                allowed_target_kinds=["case"],
                name="x",
                value_type="null",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            await async_client.scorers.with_raw_response.create(
                namespace="wandb",
                scope_id="",
                allowed_target_kinds=["case"],
                name="x",
                value_type="null",
            )

    @parametrize
    async def test_method_list(self, async_client: AsyncClient) -> None:
        scorer = await async_client.scorers.list(
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(ScorerListResponse, scorer, path=["response"])

    @parametrize
    async def test_method_list_with_all_params(self, async_client: AsyncClient) -> None:
        scorer = await async_client.scorers.list(
            namespace="wandb",
            scope_id="scope_id",
            cursor="cursor",
            limit=1,
        )
        assert_matches_type(ScorerListResponse, scorer, path=["response"])

    @parametrize
    async def test_raw_response_list(self, async_client: AsyncClient) -> None:
        response = await async_client.scorers.with_raw_response.list(
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        scorer = await response.parse()
        assert_matches_type(ScorerListResponse, scorer, path=["response"])

    @parametrize
    async def test_streaming_response_list(self, async_client: AsyncClient) -> None:
        async with async_client.scorers.with_streaming_response.list(
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            scorer = await response.parse()
            assert_matches_type(ScorerListResponse, scorer, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_list(self, async_client: AsyncClient) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            await async_client.scorers.with_raw_response.list(
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            await async_client.scorers.with_raw_response.list(
                namespace="wandb",
                scope_id="",
            )

    @parametrize
    async def test_method_delete(self, async_client: AsyncClient) -> None:
        scorer = await async_client.scorers.delete(
            scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert scorer is None

    @parametrize
    async def test_raw_response_delete(self, async_client: AsyncClient) -> None:
        response = await async_client.scorers.with_raw_response.delete(
            scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        scorer = await response.parse()
        assert scorer is None

    @parametrize
    async def test_streaming_response_delete(self, async_client: AsyncClient) -> None:
        async with async_client.scorers.with_streaming_response.delete(
            scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            scorer = await response.parse()
            assert scorer is None

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_delete(self, async_client: AsyncClient) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            await async_client.scorers.with_raw_response.delete(
                scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            await async_client.scorers.with_raw_response.delete(
                scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scorer_id` but received ''"):
            await async_client.scorers.with_raw_response.delete(
                scorer_id="",
                namespace="wandb",
                scope_id="scope_id",
            )

    @parametrize
    async def test_method_get(self, async_client: AsyncClient) -> None:
        scorer = await async_client.scorers.get(
            scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(ScorerGetResponse, scorer, path=["response"])

    @parametrize
    async def test_raw_response_get(self, async_client: AsyncClient) -> None:
        response = await async_client.scorers.with_raw_response.get(
            scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        scorer = await response.parse()
        assert_matches_type(ScorerGetResponse, scorer, path=["response"])

    @parametrize
    async def test_streaming_response_get(self, async_client: AsyncClient) -> None:
        async with async_client.scorers.with_streaming_response.get(
            scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            scorer = await response.parse()
            assert_matches_type(ScorerGetResponse, scorer, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_get(self, async_client: AsyncClient) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            await async_client.scorers.with_raw_response.get(
                scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            await async_client.scorers.with_raw_response.get(
                scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scorer_id` but received ''"):
            await async_client.scorers.with_raw_response.get(
                scorer_id="",
                namespace="wandb",
                scope_id="scope_id",
            )

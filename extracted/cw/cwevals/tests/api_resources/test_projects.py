# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

import os
from typing import Any, cast

import pytest

from tests.utils import assert_matches_type
from coreweave_evaluations import Client, AsyncClient
from coreweave_evaluations.types import ProjectResolveResponse

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")


class TestProjects:
    parametrize = pytest.mark.parametrize("client", [False, True], indirect=True, ids=["loose", "strict"])

    @parametrize
    def test_method_resolve(self, client: Client) -> None:
        project = client.projects.resolve(
            namespace="wandb",
            project="E3$F'.*&Em3L/pro",
        )
        assert_matches_type(ProjectResolveResponse, project, path=["response"])

    @parametrize
    def test_raw_response_resolve(self, client: Client) -> None:
        response = client.projects.with_raw_response.resolve(
            namespace="wandb",
            project="E3$F'.*&Em3L/pro",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        project = response.parse()
        assert_matches_type(ProjectResolveResponse, project, path=["response"])

    @parametrize
    def test_streaming_response_resolve(self, client: Client) -> None:
        with client.projects.with_streaming_response.resolve(
            namespace="wandb",
            project="E3$F'.*&Em3L/pro",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            project = response.parse()
            assert_matches_type(ProjectResolveResponse, project, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_resolve(self, client: Client) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            client.projects.with_raw_response.resolve(
                namespace="",
                project="E3$F'.*&Em3L/pro",
            )


class TestAsyncProjects:
    parametrize = pytest.mark.parametrize(
        "async_client", [False, True, {"http_client": "aiohttp"}], indirect=True, ids=["loose", "strict", "aiohttp"]
    )

    @parametrize
    async def test_method_resolve(self, async_client: AsyncClient) -> None:
        project = await async_client.projects.resolve(
            namespace="wandb",
            project="E3$F'.*&Em3L/pro",
        )
        assert_matches_type(ProjectResolveResponse, project, path=["response"])

    @parametrize
    async def test_raw_response_resolve(self, async_client: AsyncClient) -> None:
        response = await async_client.projects.with_raw_response.resolve(
            namespace="wandb",
            project="E3$F'.*&Em3L/pro",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        project = await response.parse()
        assert_matches_type(ProjectResolveResponse, project, path=["response"])

    @parametrize
    async def test_streaming_response_resolve(self, async_client: AsyncClient) -> None:
        async with async_client.projects.with_streaming_response.resolve(
            namespace="wandb",
            project="E3$F'.*&Em3L/pro",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            project = await response.parse()
            assert_matches_type(ProjectResolveResponse, project, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_resolve(self, async_client: AsyncClient) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            await async_client.projects.with_raw_response.resolve(
                namespace="",
                project="E3$F'.*&Em3L/pro",
            )

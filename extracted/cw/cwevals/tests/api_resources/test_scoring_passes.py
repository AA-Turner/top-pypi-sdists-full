# File generated from our OpenAPI spec by Stainless. See CONTRIBUTING.md for details.

from __future__ import annotations

import os
from typing import Any, cast

import pytest

from tests.utils import assert_matches_type
from coreweave_evaluations import Client, AsyncClient
from coreweave_evaluations.types import (
    ScoringPassGetResponse,
    ScoringPassListResponse,
    ScoringPassSealResponse,
    ScoringPassCancelResponse,
    ScoringPassCreateResponse,
    ScoringPassCompareResponse,
    ScoringPassListItemsResponse,
    ScoringPassRecordResultsResponse,
)

base_url = os.environ.get("TEST_API_BASE_URL", "http://127.0.0.1:4010")


class TestScoringPasses:
    parametrize = pytest.mark.parametrize("client", [False, True], indirect=True, ids=["loose", "strict"])

    @parametrize
    def test_method_create(self, client: Client) -> None:
        scoring_pass = client.scoring_passes.create(
            evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            case_ids=["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
            scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            scorer_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
        )
        assert_matches_type(ScoringPassCreateResponse, scoring_pass, path=["response"])

    @parametrize
    def test_method_create_with_all_params(self, client: Client) -> None:
        scoring_pass = client.scoring_passes.create(
            evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            case_ids=["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
            scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            scorer_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            executor={"foo": "bar"},
            required_context=[["string"]],
        )
        assert_matches_type(ScoringPassCreateResponse, scoring_pass, path=["response"])

    @parametrize
    def test_raw_response_create(self, client: Client) -> None:
        response = client.scoring_passes.with_raw_response.create(
            evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            case_ids=["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
            scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            scorer_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        scoring_pass = response.parse()
        assert_matches_type(ScoringPassCreateResponse, scoring_pass, path=["response"])

    @parametrize
    def test_streaming_response_create(self, client: Client) -> None:
        with client.scoring_passes.with_streaming_response.create(
            evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            case_ids=["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
            scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            scorer_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            scoring_pass = response.parse()
            assert_matches_type(ScoringPassCreateResponse, scoring_pass, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_create(self, client: Client) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            client.scoring_passes.with_raw_response.create(
                evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
                case_ids=["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
                scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                scorer_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            client.scoring_passes.with_raw_response.create(
                evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
                case_ids=["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
                scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                scorer_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `evaluation_version_id` but received ''"):
            client.scoring_passes.with_raw_response.create(
                evaluation_version_id="",
                namespace="wandb",
                scope_id="scope_id",
                case_ids=["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
                scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                scorer_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            )

    @parametrize
    def test_method_list(self, client: Client) -> None:
        scoring_pass = client.scoring_passes.list(
            evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(ScoringPassListResponse, scoring_pass, path=["response"])

    @parametrize
    def test_method_list_with_all_params(self, client: Client) -> None:
        scoring_pass = client.scoring_passes.list(
            evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            cursor="cursor",
            limit=1,
        )
        assert_matches_type(ScoringPassListResponse, scoring_pass, path=["response"])

    @parametrize
    def test_raw_response_list(self, client: Client) -> None:
        response = client.scoring_passes.with_raw_response.list(
            evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        scoring_pass = response.parse()
        assert_matches_type(ScoringPassListResponse, scoring_pass, path=["response"])

    @parametrize
    def test_streaming_response_list(self, client: Client) -> None:
        with client.scoring_passes.with_streaming_response.list(
            evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            scoring_pass = response.parse()
            assert_matches_type(ScoringPassListResponse, scoring_pass, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_list(self, client: Client) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            client.scoring_passes.with_raw_response.list(
                evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            client.scoring_passes.with_raw_response.list(
                evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `evaluation_version_id` but received ''"):
            client.scoring_passes.with_raw_response.list(
                evaluation_version_id="",
                namespace="wandb",
                scope_id="scope_id",
            )

    @parametrize
    def test_method_cancel(self, client: Client) -> None:
        scoring_pass = client.scoring_passes.cancel(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(ScoringPassCancelResponse, scoring_pass, path=["response"])

    @parametrize
    def test_raw_response_cancel(self, client: Client) -> None:
        response = client.scoring_passes.with_raw_response.cancel(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        scoring_pass = response.parse()
        assert_matches_type(ScoringPassCancelResponse, scoring_pass, path=["response"])

    @parametrize
    def test_streaming_response_cancel(self, client: Client) -> None:
        with client.scoring_passes.with_streaming_response.cancel(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            scoring_pass = response.parse()
            assert_matches_type(ScoringPassCancelResponse, scoring_pass, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_cancel(self, client: Client) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            client.scoring_passes.with_raw_response.cancel(
                scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            client.scoring_passes.with_raw_response.cancel(
                scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scoring_pass_id` but received ''"):
            client.scoring_passes.with_raw_response.cancel(
                scoring_pass_id="",
                namespace="wandb",
                scope_id="scope_id",
            )

    @parametrize
    def test_method_compare(self, client: Client) -> None:
        scoring_pass = client.scoring_passes.compare(
            evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            left={},
            right={},
        )
        assert_matches_type(ScoringPassCompareResponse, scoring_pass, path=["response"])

    @parametrize
    def test_method_compare_with_all_params(self, client: Client) -> None:
        scoring_pass = client.scoring_passes.compare(
            evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            left={
                "scorer_version_id": "182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                "scoring_pass_id": "182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            },
            right={
                "scorer_version_id": "182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                "scoring_pass_id": "182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            },
            cursor="cursor",
            limit=1,
        )
        assert_matches_type(ScoringPassCompareResponse, scoring_pass, path=["response"])

    @parametrize
    def test_raw_response_compare(self, client: Client) -> None:
        response = client.scoring_passes.with_raw_response.compare(
            evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            left={},
            right={},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        scoring_pass = response.parse()
        assert_matches_type(ScoringPassCompareResponse, scoring_pass, path=["response"])

    @parametrize
    def test_streaming_response_compare(self, client: Client) -> None:
        with client.scoring_passes.with_streaming_response.compare(
            evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            left={},
            right={},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            scoring_pass = response.parse()
            assert_matches_type(ScoringPassCompareResponse, scoring_pass, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_compare(self, client: Client) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            client.scoring_passes.with_raw_response.compare(
                evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
                left={},
                right={},
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            client.scoring_passes.with_raw_response.compare(
                evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
                left={},
                right={},
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `evaluation_version_id` but received ''"):
            client.scoring_passes.with_raw_response.compare(
                evaluation_version_id="",
                namespace="wandb",
                scope_id="scope_id",
                left={},
                right={},
            )

    @parametrize
    def test_method_get(self, client: Client) -> None:
        scoring_pass = client.scoring_passes.get(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(ScoringPassGetResponse, scoring_pass, path=["response"])

    @parametrize
    def test_raw_response_get(self, client: Client) -> None:
        response = client.scoring_passes.with_raw_response.get(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        scoring_pass = response.parse()
        assert_matches_type(ScoringPassGetResponse, scoring_pass, path=["response"])

    @parametrize
    def test_streaming_response_get(self, client: Client) -> None:
        with client.scoring_passes.with_streaming_response.get(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            scoring_pass = response.parse()
            assert_matches_type(ScoringPassGetResponse, scoring_pass, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_get(self, client: Client) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            client.scoring_passes.with_raw_response.get(
                scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            client.scoring_passes.with_raw_response.get(
                scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scoring_pass_id` but received ''"):
            client.scoring_passes.with_raw_response.get(
                scoring_pass_id="",
                namespace="wandb",
                scope_id="scope_id",
            )

    @parametrize
    def test_method_list_items(self, client: Client) -> None:
        scoring_pass = client.scoring_passes.list_items(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(ScoringPassListItemsResponse, scoring_pass, path=["response"])

    @parametrize
    def test_method_list_items_with_all_params(self, client: Client) -> None:
        scoring_pass = client.scoring_passes.list_items(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            cursor="cursor",
            limit=1,
            state="pending",
        )
        assert_matches_type(ScoringPassListItemsResponse, scoring_pass, path=["response"])

    @parametrize
    def test_raw_response_list_items(self, client: Client) -> None:
        response = client.scoring_passes.with_raw_response.list_items(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        scoring_pass = response.parse()
        assert_matches_type(ScoringPassListItemsResponse, scoring_pass, path=["response"])

    @parametrize
    def test_streaming_response_list_items(self, client: Client) -> None:
        with client.scoring_passes.with_streaming_response.list_items(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            scoring_pass = response.parse()
            assert_matches_type(ScoringPassListItemsResponse, scoring_pass, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_list_items(self, client: Client) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            client.scoring_passes.with_raw_response.list_items(
                scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            client.scoring_passes.with_raw_response.list_items(
                scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scoring_pass_id` but received ''"):
            client.scoring_passes.with_raw_response.list_items(
                scoring_pass_id="",
                namespace="wandb",
                scope_id="scope_id",
            )

    @parametrize
    def test_method_record_results(self, client: Client) -> None:
        scoring_pass = client.scoring_passes.record_results(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            outcomes=[
                {
                    "case_id": "182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                    "state": "scored",
                }
            ],
        )
        assert_matches_type(ScoringPassRecordResultsResponse, scoring_pass, path=["response"])

    @parametrize
    def test_raw_response_record_results(self, client: Client) -> None:
        response = client.scoring_passes.with_raw_response.record_results(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            outcomes=[
                {
                    "case_id": "182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                    "state": "scored",
                }
            ],
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        scoring_pass = response.parse()
        assert_matches_type(ScoringPassRecordResultsResponse, scoring_pass, path=["response"])

    @parametrize
    def test_streaming_response_record_results(self, client: Client) -> None:
        with client.scoring_passes.with_streaming_response.record_results(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            outcomes=[
                {
                    "case_id": "182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                    "state": "scored",
                }
            ],
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            scoring_pass = response.parse()
            assert_matches_type(ScoringPassRecordResultsResponse, scoring_pass, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_record_results(self, client: Client) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            client.scoring_passes.with_raw_response.record_results(
                scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
                outcomes=[
                    {
                        "case_id": "182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                        "state": "scored",
                    }
                ],
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            client.scoring_passes.with_raw_response.record_results(
                scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
                outcomes=[
                    {
                        "case_id": "182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                        "state": "scored",
                    }
                ],
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scoring_pass_id` but received ''"):
            client.scoring_passes.with_raw_response.record_results(
                scoring_pass_id="",
                namespace="wandb",
                scope_id="scope_id",
                outcomes=[
                    {
                        "case_id": "182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                        "state": "scored",
                    }
                ],
            )

    @parametrize
    def test_method_seal(self, client: Client) -> None:
        scoring_pass = client.scoring_passes.seal(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(ScoringPassSealResponse, scoring_pass, path=["response"])

    @parametrize
    def test_raw_response_seal(self, client: Client) -> None:
        response = client.scoring_passes.with_raw_response.seal(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        scoring_pass = response.parse()
        assert_matches_type(ScoringPassSealResponse, scoring_pass, path=["response"])

    @parametrize
    def test_streaming_response_seal(self, client: Client) -> None:
        with client.scoring_passes.with_streaming_response.seal(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            scoring_pass = response.parse()
            assert_matches_type(ScoringPassSealResponse, scoring_pass, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    def test_path_params_seal(self, client: Client) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            client.scoring_passes.with_raw_response.seal(
                scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            client.scoring_passes.with_raw_response.seal(
                scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scoring_pass_id` but received ''"):
            client.scoring_passes.with_raw_response.seal(
                scoring_pass_id="",
                namespace="wandb",
                scope_id="scope_id",
            )


class TestAsyncScoringPasses:
    parametrize = pytest.mark.parametrize(
        "async_client", [False, True, {"http_client": "aiohttp"}], indirect=True, ids=["loose", "strict", "aiohttp"]
    )

    @parametrize
    async def test_method_create(self, async_client: AsyncClient) -> None:
        scoring_pass = await async_client.scoring_passes.create(
            evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            case_ids=["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
            scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            scorer_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
        )
        assert_matches_type(ScoringPassCreateResponse, scoring_pass, path=["response"])

    @parametrize
    async def test_method_create_with_all_params(self, async_client: AsyncClient) -> None:
        scoring_pass = await async_client.scoring_passes.create(
            evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            case_ids=["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
            scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            scorer_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            executor={"foo": "bar"},
            required_context=[["string"]],
        )
        assert_matches_type(ScoringPassCreateResponse, scoring_pass, path=["response"])

    @parametrize
    async def test_raw_response_create(self, async_client: AsyncClient) -> None:
        response = await async_client.scoring_passes.with_raw_response.create(
            evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            case_ids=["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
            scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            scorer_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        scoring_pass = await response.parse()
        assert_matches_type(ScoringPassCreateResponse, scoring_pass, path=["response"])

    @parametrize
    async def test_streaming_response_create(self, async_client: AsyncClient) -> None:
        async with async_client.scoring_passes.with_streaming_response.create(
            evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            case_ids=["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
            scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            scorer_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            scoring_pass = await response.parse()
            assert_matches_type(ScoringPassCreateResponse, scoring_pass, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_create(self, async_client: AsyncClient) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            await async_client.scoring_passes.with_raw_response.create(
                evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
                case_ids=["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
                scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                scorer_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            await async_client.scoring_passes.with_raw_response.create(
                evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
                case_ids=["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
                scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                scorer_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `evaluation_version_id` but received ''"):
            await async_client.scoring_passes.with_raw_response.create(
                evaluation_version_id="",
                namespace="wandb",
                scope_id="scope_id",
                case_ids=["182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e"],
                scorer_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                scorer_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            )

    @parametrize
    async def test_method_list(self, async_client: AsyncClient) -> None:
        scoring_pass = await async_client.scoring_passes.list(
            evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(ScoringPassListResponse, scoring_pass, path=["response"])

    @parametrize
    async def test_method_list_with_all_params(self, async_client: AsyncClient) -> None:
        scoring_pass = await async_client.scoring_passes.list(
            evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            cursor="cursor",
            limit=1,
        )
        assert_matches_type(ScoringPassListResponse, scoring_pass, path=["response"])

    @parametrize
    async def test_raw_response_list(self, async_client: AsyncClient) -> None:
        response = await async_client.scoring_passes.with_raw_response.list(
            evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        scoring_pass = await response.parse()
        assert_matches_type(ScoringPassListResponse, scoring_pass, path=["response"])

    @parametrize
    async def test_streaming_response_list(self, async_client: AsyncClient) -> None:
        async with async_client.scoring_passes.with_streaming_response.list(
            evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            scoring_pass = await response.parse()
            assert_matches_type(ScoringPassListResponse, scoring_pass, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_list(self, async_client: AsyncClient) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            await async_client.scoring_passes.with_raw_response.list(
                evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            await async_client.scoring_passes.with_raw_response.list(
                evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `evaluation_version_id` but received ''"):
            await async_client.scoring_passes.with_raw_response.list(
                evaluation_version_id="",
                namespace="wandb",
                scope_id="scope_id",
            )

    @parametrize
    async def test_method_cancel(self, async_client: AsyncClient) -> None:
        scoring_pass = await async_client.scoring_passes.cancel(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(ScoringPassCancelResponse, scoring_pass, path=["response"])

    @parametrize
    async def test_raw_response_cancel(self, async_client: AsyncClient) -> None:
        response = await async_client.scoring_passes.with_raw_response.cancel(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        scoring_pass = await response.parse()
        assert_matches_type(ScoringPassCancelResponse, scoring_pass, path=["response"])

    @parametrize
    async def test_streaming_response_cancel(self, async_client: AsyncClient) -> None:
        async with async_client.scoring_passes.with_streaming_response.cancel(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            scoring_pass = await response.parse()
            assert_matches_type(ScoringPassCancelResponse, scoring_pass, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_cancel(self, async_client: AsyncClient) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            await async_client.scoring_passes.with_raw_response.cancel(
                scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            await async_client.scoring_passes.with_raw_response.cancel(
                scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scoring_pass_id` but received ''"):
            await async_client.scoring_passes.with_raw_response.cancel(
                scoring_pass_id="",
                namespace="wandb",
                scope_id="scope_id",
            )

    @parametrize
    async def test_method_compare(self, async_client: AsyncClient) -> None:
        scoring_pass = await async_client.scoring_passes.compare(
            evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            left={},
            right={},
        )
        assert_matches_type(ScoringPassCompareResponse, scoring_pass, path=["response"])

    @parametrize
    async def test_method_compare_with_all_params(self, async_client: AsyncClient) -> None:
        scoring_pass = await async_client.scoring_passes.compare(
            evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            left={
                "scorer_version_id": "182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                "scoring_pass_id": "182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            },
            right={
                "scorer_version_id": "182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                "scoring_pass_id": "182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            },
            cursor="cursor",
            limit=1,
        )
        assert_matches_type(ScoringPassCompareResponse, scoring_pass, path=["response"])

    @parametrize
    async def test_raw_response_compare(self, async_client: AsyncClient) -> None:
        response = await async_client.scoring_passes.with_raw_response.compare(
            evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            left={},
            right={},
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        scoring_pass = await response.parse()
        assert_matches_type(ScoringPassCompareResponse, scoring_pass, path=["response"])

    @parametrize
    async def test_streaming_response_compare(self, async_client: AsyncClient) -> None:
        async with async_client.scoring_passes.with_streaming_response.compare(
            evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            left={},
            right={},
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            scoring_pass = await response.parse()
            assert_matches_type(ScoringPassCompareResponse, scoring_pass, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_compare(self, async_client: AsyncClient) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            await async_client.scoring_passes.with_raw_response.compare(
                evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
                left={},
                right={},
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            await async_client.scoring_passes.with_raw_response.compare(
                evaluation_version_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
                left={},
                right={},
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `evaluation_version_id` but received ''"):
            await async_client.scoring_passes.with_raw_response.compare(
                evaluation_version_id="",
                namespace="wandb",
                scope_id="scope_id",
                left={},
                right={},
            )

    @parametrize
    async def test_method_get(self, async_client: AsyncClient) -> None:
        scoring_pass = await async_client.scoring_passes.get(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(ScoringPassGetResponse, scoring_pass, path=["response"])

    @parametrize
    async def test_raw_response_get(self, async_client: AsyncClient) -> None:
        response = await async_client.scoring_passes.with_raw_response.get(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        scoring_pass = await response.parse()
        assert_matches_type(ScoringPassGetResponse, scoring_pass, path=["response"])

    @parametrize
    async def test_streaming_response_get(self, async_client: AsyncClient) -> None:
        async with async_client.scoring_passes.with_streaming_response.get(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            scoring_pass = await response.parse()
            assert_matches_type(ScoringPassGetResponse, scoring_pass, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_get(self, async_client: AsyncClient) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            await async_client.scoring_passes.with_raw_response.get(
                scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            await async_client.scoring_passes.with_raw_response.get(
                scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scoring_pass_id` but received ''"):
            await async_client.scoring_passes.with_raw_response.get(
                scoring_pass_id="",
                namespace="wandb",
                scope_id="scope_id",
            )

    @parametrize
    async def test_method_list_items(self, async_client: AsyncClient) -> None:
        scoring_pass = await async_client.scoring_passes.list_items(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(ScoringPassListItemsResponse, scoring_pass, path=["response"])

    @parametrize
    async def test_method_list_items_with_all_params(self, async_client: AsyncClient) -> None:
        scoring_pass = await async_client.scoring_passes.list_items(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            cursor="cursor",
            limit=1,
            state="pending",
        )
        assert_matches_type(ScoringPassListItemsResponse, scoring_pass, path=["response"])

    @parametrize
    async def test_raw_response_list_items(self, async_client: AsyncClient) -> None:
        response = await async_client.scoring_passes.with_raw_response.list_items(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        scoring_pass = await response.parse()
        assert_matches_type(ScoringPassListItemsResponse, scoring_pass, path=["response"])

    @parametrize
    async def test_streaming_response_list_items(self, async_client: AsyncClient) -> None:
        async with async_client.scoring_passes.with_streaming_response.list_items(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            scoring_pass = await response.parse()
            assert_matches_type(ScoringPassListItemsResponse, scoring_pass, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_list_items(self, async_client: AsyncClient) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            await async_client.scoring_passes.with_raw_response.list_items(
                scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            await async_client.scoring_passes.with_raw_response.list_items(
                scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scoring_pass_id` but received ''"):
            await async_client.scoring_passes.with_raw_response.list_items(
                scoring_pass_id="",
                namespace="wandb",
                scope_id="scope_id",
            )

    @parametrize
    async def test_method_record_results(self, async_client: AsyncClient) -> None:
        scoring_pass = await async_client.scoring_passes.record_results(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            outcomes=[
                {
                    "case_id": "182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                    "state": "scored",
                }
            ],
        )
        assert_matches_type(ScoringPassRecordResultsResponse, scoring_pass, path=["response"])

    @parametrize
    async def test_raw_response_record_results(self, async_client: AsyncClient) -> None:
        response = await async_client.scoring_passes.with_raw_response.record_results(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            outcomes=[
                {
                    "case_id": "182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                    "state": "scored",
                }
            ],
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        scoring_pass = await response.parse()
        assert_matches_type(ScoringPassRecordResultsResponse, scoring_pass, path=["response"])

    @parametrize
    async def test_streaming_response_record_results(self, async_client: AsyncClient) -> None:
        async with async_client.scoring_passes.with_streaming_response.record_results(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
            outcomes=[
                {
                    "case_id": "182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                    "state": "scored",
                }
            ],
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            scoring_pass = await response.parse()
            assert_matches_type(ScoringPassRecordResultsResponse, scoring_pass, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_record_results(self, async_client: AsyncClient) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            await async_client.scoring_passes.with_raw_response.record_results(
                scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
                outcomes=[
                    {
                        "case_id": "182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                        "state": "scored",
                    }
                ],
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            await async_client.scoring_passes.with_raw_response.record_results(
                scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
                outcomes=[
                    {
                        "case_id": "182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                        "state": "scored",
                    }
                ],
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scoring_pass_id` but received ''"):
            await async_client.scoring_passes.with_raw_response.record_results(
                scoring_pass_id="",
                namespace="wandb",
                scope_id="scope_id",
                outcomes=[
                    {
                        "case_id": "182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                        "state": "scored",
                    }
                ],
            )

    @parametrize
    async def test_method_seal(self, async_client: AsyncClient) -> None:
        scoring_pass = await async_client.scoring_passes.seal(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )
        assert_matches_type(ScoringPassSealResponse, scoring_pass, path=["response"])

    @parametrize
    async def test_raw_response_seal(self, async_client: AsyncClient) -> None:
        response = await async_client.scoring_passes.with_raw_response.seal(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        )

        assert response.is_closed is True
        assert response.http_request.headers.get("X-Stainless-Lang") == "python"
        scoring_pass = await response.parse()
        assert_matches_type(ScoringPassSealResponse, scoring_pass, path=["response"])

    @parametrize
    async def test_streaming_response_seal(self, async_client: AsyncClient) -> None:
        async with async_client.scoring_passes.with_streaming_response.seal(
            scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
            namespace="wandb",
            scope_id="scope_id",
        ) as response:
            assert not response.is_closed
            assert response.http_request.headers.get("X-Stainless-Lang") == "python"

            scoring_pass = await response.parse()
            assert_matches_type(ScoringPassSealResponse, scoring_pass, path=["response"])

        assert cast(Any, response.is_closed) is True

    @parametrize
    async def test_path_params_seal(self, async_client: AsyncClient) -> None:
        with pytest.raises(ValueError, match=r"Expected a non-empty value for `namespace` but received ''"):
            await async_client.scoring_passes.with_raw_response.seal(
                scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="",
                scope_id="scope_id",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scope_id` but received ''"):
            await async_client.scoring_passes.with_raw_response.seal(
                scoring_pass_id="182bd5e5-6e1a-4fe4-a799-aa6d9a6ab26e",
                namespace="wandb",
                scope_id="",
            )

        with pytest.raises(ValueError, match=r"Expected a non-empty value for `scoring_pass_id` but received ''"):
            await async_client.scoring_passes.with_raw_response.seal(
                scoring_pass_id="",
                namespace="wandb",
                scope_id="scope_id",
            )

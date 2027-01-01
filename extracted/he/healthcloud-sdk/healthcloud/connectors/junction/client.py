from __future__ import annotations

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    JunctionGetOrdersRequest,
    JunctionGetTestsRequest,
    JunctionOrderTestkitRequest,
    JunctionRegisterTestkitRequest,
)
from .models import (
    JunctionGetOrdersResponse,
    JunctionGetTestsResponse,
    JunctionOrderTestkitResponse,
    JunctionRegisterTestkitResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "junction"


class JunctionClient(ConnectorClient):
    """SDK client for the Junction connector."""

    def __init__(
        self,
        gateway_url: str,
        *,
        api_key: str,
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials("junction", api_key=api_key)
        self._creds: dict[str, JsonValue] = {"api_key": api_key}

    def order_testkit(self, request: JunctionOrderTestkitRequest) -> JunctionOrderTestkitResponse:
        user_id = request.user_id
        lab_test_id = request.lab_test_id
        shipping_details = request.shipping_details
        body = self._merge(
            self._creds, {"user_id": user_id, "lab_test_id": lab_test_id, "shipping_details": shipping_details}
        )
        raw = self._post_raw(self._make_path(_SLUG, "order-testkit"), body)
        return JunctionOrderTestkitResponse.from_dict(raw)

    def register_testkit(self, request: JunctionRegisterTestkitRequest) -> JunctionRegisterTestkitResponse:
        user_id = request.user_id
        sample_id = request.sample_id
        patient_details = request.patient_details
        patient_address = request.patient_address
        physician = request.physician
        body = self._merge(
            self._creds,
            {
                "user_id": user_id,
                "sample_id": sample_id,
                "patient_details": patient_details,
                "patient_address": patient_address,
                "physician": physician,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "register-testkit"), body)
        return JunctionRegisterTestkitResponse.from_dict(raw)

    def get_tests(self, request: JunctionGetTestsRequest) -> JunctionGetTestsResponse:
        collection_method = request.collection_method
        name = request.name
        body = self._merge(self._creds, {"collection_method": collection_method, "name": name})
        raw = self._post_raw(self._make_path(_SLUG, "get-tests"), body)
        return JunctionGetTestsResponse.from_dict(raw)

    def get_orders(self, request: JunctionGetOrdersRequest) -> JunctionGetOrdersResponse:
        search_input = request.search_input
        order_type = request.order_type
        body = self._merge(self._creds, {"search_input": search_input, "order_type": order_type})
        raw = self._post_raw(self._make_path(_SLUG, "get-orders"), body)
        return JunctionGetOrdersResponse.from_dict(raw)

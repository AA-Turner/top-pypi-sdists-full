from __future__ import annotations

from typing import Literal

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    UberCancelDeliveryRequest,
    UberCreateDeliveryRequest,
    UberCreateQuoteRequest,
    UberFindStoresRequest,
    UberGetDeliveriesRequest,
    UberGetDeliveryRequest,
    UberGetUndeliveredOrdersRequest,
    UberUpdateDeliveryRequest,
)
from .models import (
    UberCancelDeliveryResponse,
    UberCreateDeliveryResponse,
    UberCreateQuoteResponse,
    UberFindStoresResponse,
    UberGetDeliveriesResponse,
    UberGetDeliveryResponse,
    UberGetUndeliveredOrdersResponse,
    UberUpdateDeliveryResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "uber"


class UberClient(ConnectorClient):
    """SDK client for the Uber connector."""

    def __init__(
        self,
        gateway_url: str,
        *,
        client_id: str,
        client_secret: str,
        customer_id: str,
        mode: Literal["sandbox", "live"] = "sandbox",
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials("uber", client_id=client_id, client_secret=client_secret, customer_id=customer_id)
        self._validate_mode(mode)
        self._creds: dict[str, JsonValue] = {
            "client_id": client_id,
            "client_secret": client_secret,
            "customer_id": customer_id,
            "mode": mode,
        }

    def create_delivery(self, request: UberCreateDeliveryRequest) -> UberCreateDeliveryResponse:
        name = request.name
        phone = request.phone
        street_address = request.street_address
        zip = request.zip
        city = request.city
        state = request.state
        body = self._merge(
            self._creds,
            {"name": name, "phone": phone, "street_address": street_address, "zip": zip, "city": city, "state": state},
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-delivery"), body)
        return UberCreateDeliveryResponse.from_dict(raw)

    def create_quote(self, request: UberCreateQuoteRequest) -> UberCreateQuoteResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "create-quote"), body)
        return UberCreateQuoteResponse.from_dict(raw)

    def get_deliveries(self, request: UberGetDeliveriesRequest) -> UberGetDeliveriesResponse:
        status = request.status
        created_after = request.created_after
        created_before = request.created_before
        offset = request.offset
        limit = request.limit
        body = self._merge(
            self._creds,
            {
                "status": status,
                "created_after": created_after,
                "created_before": created_before,
                "offset": offset,
                "limit": limit,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-deliveries"), body)
        return UberGetDeliveriesResponse.from_dict(raw)

    def get_undelivered_orders(self, request: UberGetUndeliveredOrdersRequest) -> UberGetUndeliveredOrdersResponse:
        start_date = request.start_date
        end_date = request.end_date
        offset = request.offset
        limit = request.limit
        body = self._merge(
            self._creds, {"start_date": start_date, "end_date": end_date, "offset": offset, "limit": limit}
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-undelivered-orders"), body)
        return UberGetUndeliveredOrdersResponse.from_dict(raw)

    def get_delivery(self, request: UberGetDeliveryRequest) -> UberGetDeliveryResponse:
        delivery_id = request.delivery_id
        body = self._merge(self._creds, {"delivery_id": delivery_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-delivery"), body)
        return UberGetDeliveryResponse.from_dict(raw)

    def update_delivery(self, request: UberUpdateDeliveryRequest) -> UberUpdateDeliveryResponse:
        delivery_id = request.delivery_id
        updates = request.updates
        body = self._merge(self._creds, {"delivery_id": delivery_id, "updates": updates})
        raw = self._post_raw(self._make_path(_SLUG, "update-delivery"), body)
        return UberUpdateDeliveryResponse.from_dict(raw)

    def cancel_delivery(self, request: UberCancelDeliveryRequest) -> UberCancelDeliveryResponse:
        delivery_id = request.delivery_id
        body = self._merge(self._creds, {"delivery_id": delivery_id})
        raw = self._post_raw(self._make_path(_SLUG, "cancel-delivery"), body)
        return UberCancelDeliveryResponse.from_dict(raw)

    def find_stores(self, request: UberFindStoresRequest) -> UberFindStoresResponse:
        latitude = request.latitude
        longitude = request.longitude
        body = self._merge(self._creds, {"latitude": latitude, "longitude": longitude})
        raw = self._post_raw(self._make_path(_SLUG, "find-stores"), body)
        return UberFindStoresResponse.from_dict(raw)

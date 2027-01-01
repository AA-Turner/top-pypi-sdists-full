from __future__ import annotations

from typing import Literal

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    FedExCreateShipmentRequest,
    FedExTrackShipmentRequest,
)
from .models import (
    FedexCreateShipmentResponse,
    FedexTrackShipmentResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "fedex"


class FedexClient(ConnectorClient):
    """SDK client for the Fedex connector."""

    def __init__(
        self,
        gateway_url: str,
        *,
        client_id: str,
        client_secret: str,
        account_number: str,
        mode: Literal["sandbox", "live"] = "sandbox",
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials(
            "fedex", client_id=client_id, client_secret=client_secret, account_number=account_number
        )
        self._validate_mode(mode)
        self._creds: dict[str, JsonValue] = {
            "client_id": client_id,
            "client_secret": client_secret,
            "account_number": account_number,
            "mode": mode,
        }

    def create_shipment(self, request: FedExCreateShipmentRequest) -> FedexCreateShipmentResponse:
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
        raw = self._post_raw(self._make_path(_SLUG, "create-shipment"), body)
        return FedexCreateShipmentResponse.from_dict(raw)

    def track_shipment(self, request: FedExTrackShipmentRequest) -> FedexTrackShipmentResponse:
        tracking_number = request.tracking_number
        body = self._merge(self._creds, {"tracking_number": tracking_number})
        raw = self._post_raw(self._make_path(_SLUG, "track-shipment"), body)
        return FedexTrackShipmentResponse.from_dict(raw)

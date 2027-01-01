from __future__ import annotations

from ..config import Environment
from ..models.generated.telehealth import (
    CreateTelehealthTokenRequest,
    TelehealthChannelResponse,
    TelehealthTokenResponse,
)
from .base import TypedClient


class TelehealthClient(TypedClient):
    def __init__(
        self,
        environment: Environment,
        access_token: str | None = None,
        timeout: float = 30.0,
        *,
        base_url_override: str | None = None,
    ):
        super().__init__(environment, "telehealth", access_token, timeout, base_url_override=base_url_override)

    def connect(self) -> dict | None:
        return self.get("/connect", auth=False)

    def create_channel(self) -> TelehealthChannelResponse:
        return self.model(TelehealthChannelResponse, self.post("/telehealth/channels"))

    def create_patient_token(self, request: CreateTelehealthTokenRequest) -> TelehealthTokenResponse:
        return self.model(TelehealthTokenResponse, self.post("/telehealth/tokens/patient", json=request.to_dict()))

    def create_provider_token(self, request: CreateTelehealthTokenRequest) -> TelehealthTokenResponse:
        return self.model(TelehealthTokenResponse, self.post("/telehealth/tokens/provider", json=request.to_dict()))

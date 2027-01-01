from __future__ import annotations

from ..config import Environment
from ..models.generated.vitals import SubmitVitalsRequest, SubmitVitalsResponse, VitalsResponse
from .base import TypedClient


class VitalsClient(TypedClient):
    def __init__(
        self,
        environment: Environment,
        access_token: str | None = None,
        timeout: float = 30.0,
        *,
        base_url_override: str | None = None,
    ):
        super().__init__(environment, "vitals", access_token, timeout, base_url_override=base_url_override)

    def connect(self) -> dict:
        """Health-check — GET /connect (no auth)."""
        return self.get("/connect", auth=False)

    def submit(self, patient_id: str, request: SubmitVitalsRequest) -> SubmitVitalsResponse:
        return self.model(SubmitVitalsResponse, self.post(f"/patients/{patient_id}/vitals", json=request.to_dict()))

    def get_vitals(self, patient_id: str, type: str | None = None) -> VitalsResponse:
        return self.model(
            VitalsResponse, self.get(f"/patients/{patient_id}/vitals", params={"type": type} if type else None)
        )

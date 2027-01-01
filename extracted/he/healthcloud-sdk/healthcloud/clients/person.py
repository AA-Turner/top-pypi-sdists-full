from __future__ import annotations

from typing import Any

from ..config import Environment
from ..models.base import JsonValue
from ..models.generated.auth import VerifyOtpResponse
from ..models.generated.person import (
    Person,
    PersonPhoneUpdateRequest,
    PersonPhotoUploadUrlResponse,
    PersonSmsVerificationRequest,
    PhoneUpdateResponse,
    UpdatePersonRequest,
    UploadPersonPhotoRequest,
    UploadPersonPhotoResponse,
)
from .base import TypedClient


class PersonClient(TypedClient):
    def __init__(
        self,
        environment: Environment,
        tenant_id: str | None = None,
        access_token: str | None = None,
        timeout: float = 30.0,
        *,
        base_url_override: str | None = None,
    ):
        super().__init__(environment, "person", access_token, timeout, base_url_override=base_url_override)
        self.tenant_id = tenant_id

    def connect(self) -> dict:
        """Health-check — GET /connect (no auth)."""
        return self.get("/connect", auth=False)

    # ─── Person CRUD ──────────────────────────────────────────────

    def update_phone(self, fhir_person_id: str, request: PersonPhoneUpdateRequest) -> PhoneUpdateResponse:
        return self.model(PhoneUpdateResponse, self.post(f"/persons/{fhir_person_id}/phone", json=request.to_dict()))

    def verify_sms(self, fhir_person_id: str, request: PersonSmsVerificationRequest) -> VerifyOtpResponse:
        return self.model(VerifyOtpResponse, self.post(f"/persons/{fhir_person_id}/verify-sms", json=request.to_dict()))

    def get_person(self, fhir_person_id: str) -> Person:
        return self.model(Person, self.get(f"/persons/{fhir_person_id}"))

    def update_person(self, fhir_person_id: str, request: UpdatePersonRequest) -> Person:
        # mode="json" renders the generated `birth_date` (`date`) field as `YYYY-MM-DD`
        # instead of leaving a raw `date` object the JSON encoder can't serialize.
        payload = request.model_dump(mode="json", by_alias=True, exclude_none=True)
        return self.model(Person, self.patch(f"/persons/{fhir_person_id}", json=payload))

    def get_attributes(self, fhir_person_id: str) -> dict[str, JsonValue]:
        """Get a person's arbitrary JSON attributes."""
        return self.get(f"/persons/{fhir_person_id}/attributes")

    def update_attributes(self, fhir_person_id: str, attributes: dict[str, JsonValue]) -> dict[str, JsonValue]:
        """Merge arbitrary JSON attributes for a person."""
        return self.patch(f"/persons/{fhir_person_id}/attributes", json=attributes)

    # ─── Photo ────────────────────────────────────────────────────

    def get_photo_upload_url(self, fhir_person_id: str) -> PersonPhotoUploadUrlResponse:
        return self.model(PersonPhotoUploadUrlResponse, self.get(f"/persons/{fhir_person_id}/photo/upload-url"))

    def upload_photo(self, fhir_person_id: str, request: UploadPersonPhotoRequest) -> UploadPersonPhotoResponse:
        return self.model(
            UploadPersonPhotoResponse, self.post(f"/persons/{fhir_person_id}/photo", json=request.to_dict())
        )

    def get_photo(self, fhir_person_id: str, binary_id: str | None = None) -> dict[str, Any]:
        """Get a person's photo by binary_id, or the stored photo if binary_id is omitted.

        Args:
            fhir_person_id: The FHIR Person ID
            binary_id: Optional FHIR Binary resource ID; if omitted, fetches the stored/default photo
        """
        return self.get(f"/persons/{fhir_person_id}/photo", params={"binary_id": binary_id} if binary_id else None)

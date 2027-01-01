from __future__ import annotations

from ..config import Environment, with_tenant_id
from ..models.generated.fieldagent import (
    FieldAgent,
    FieldAgentDashboardResponse,
    ListAgentEncountersQuery,
    ListAgentEncountersResponse,
    ListAgentPatientsQuery,
    ListAgentPatientsResponse,
    OnboardPatientRequest,
    OnboardPatientResponse,
    UpdateFieldAgentRequest,
)
from ..models.generated.patient import GetPhotoResponse, PhotoUploadRequest, PhotoUploadResponse, PhotoUploadUrlResponse
from .base import TypedClient


class FieldAgentClient(TypedClient):
    def __init__(
        self,
        environment: Environment,
        tenant_id: str | None,
        access_token: str | None = None,
        timeout: float = 30.0,
        *,
        base_url_override: str | None = None,
    ):
        super().__init__(environment, "fieldagent", access_token, timeout, base_url_override=base_url_override)
        self.tenant_id = tenant_id

    def connect(self) -> dict:
        """Health-check — GET /connect (no auth)."""
        return self.get("/connect", auth=False)

    def get_agent(self, agent_sub: str) -> FieldAgent:
        return self.model(FieldAgent, self.get(f"/agents/{agent_sub}"))

    def update_agent(self, agent_sub: str, request: UpdateFieldAgentRequest) -> FieldAgent:
        return self.model(FieldAgent, self.patch(f"/agents/{agent_sub}", json=request.to_dict()))

    def dashboard(self, agent_sub: str, date: str | None = None) -> FieldAgentDashboardResponse:
        return self.model(
            FieldAgentDashboardResponse,
            self.get(f"/agents/{agent_sub}/dashboard", params={"date": date} if date else None),
        )

    def photo_upload_url(self, agent_sub: str) -> PhotoUploadUrlResponse:
        return self.model(PhotoUploadUrlResponse, self.get(f"/agents/{agent_sub}/photo/upload-url"))

    def upload_photo(self, agent_sub: str, request: PhotoUploadRequest) -> PhotoUploadResponse:
        return self.model(PhotoUploadResponse, self.post(f"/agents/{agent_sub}/photo", json=request.to_dict()))

    def get_photo(self, agent_sub: str, binary_id: str | None = None) -> GetPhotoResponse:
        """Get a field agent's photo by binary_id, or the stored photo if binary_id is omitted.

        Args:
            agent_sub: The FHIR Person ID of the agent
            binary_id: Optional FHIR Binary resource ID; if omitted, fetches the stored/default photo
        """
        return self.model(
            GetPhotoResponse,
            self.get(f"/agents/{agent_sub}/photo", params={"binary_id": binary_id} if binary_id else None),
        )

    def list_patients(self, query: ListAgentPatientsQuery | None = None) -> ListAgentPatientsResponse:
        return self.model(ListAgentPatientsResponse, self.get("/patients", params=query.to_dict() if query else None))

    def get_patient_photo_upload_url(self, patient_id: str) -> PhotoUploadUrlResponse:
        return self.model(PhotoUploadUrlResponse, self.get(f"/patients/{patient_id}/photo/upload-url"))

    def upload_patient_photo(self, patient_id: str, request: PhotoUploadRequest) -> PhotoUploadResponse:
        return self.model(PhotoUploadResponse, self.post(f"/patients/{patient_id}/photo", json=request.to_dict()))

    def get_patient_photo(self, patient_id: str, binary_id: str | None = None) -> GetPhotoResponse:
        """Get a patient's photo by binary_id, or the stored photo if binary_id is omitted.

        Args:
            patient_id: The FHIR Patient ID
            binary_id: Optional FHIR Binary resource ID; if omitted, fetches the stored/default photo
        """
        return self.model(
            GetPhotoResponse,
            self.get(f"/patients/{patient_id}/photo", params={"binary_id": binary_id} if binary_id else None),
        )

    def list_encounters(self, query: ListAgentEncountersQuery | None = None) -> ListAgentEncountersResponse:
        return self.model(
            ListAgentEncountersResponse, self.get("/encounters", params=query.to_dict() if query else None)
        )

    def onboard_patient(self, request: OnboardPatientRequest) -> OnboardPatientResponse:
        return self.model(
            OnboardPatientResponse,
            self.post("/onboardpatients", json=with_tenant_id(request.to_dict(), self.tenant_id)),
        )

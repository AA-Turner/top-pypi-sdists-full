from __future__ import annotations

from urllib.parse import quote

from ..config import Environment
from ..models.base import to_api_dict
from ..models.generated.diagnostics import (
    Gs1LookupResult,
    ListDiagnosticsResponse,
    RapidTestRequest,
    RapidTestResponse,
    ScanUploadUrlRequest,
    ScanUploadUrlResponse,
    TestResult,
)
from ..models.openapi_generated.diagnostics.models.captured_test_image_response import (
    CapturedTestImageResponse,
)
from ..models.openapi_generated.diagnostics.models.create_rapid_test_request import (
    CreateRapidTestRequest,
)
from ..models.openapi_generated.diagnostics.models.get_scan_upload_url_request import (
    GetScanUploadUrlRequest,
)
from .base import TypedClient


class DiagnosticsClient(TypedClient):
    """Client for the HC Diagnostics API.

    Canonical models (``healthcloud.models.openapi_generated.diagnostics``)
    are regenerated from immutable pinned backend contracts, not live Swagger.
    Canonical requests and the image response coexist with the retained public
    compatibility models imported from ``models.generated`` above. Those
    compatibility names are not a second generator input.

    Every method takes an explicit ``patient_id``. When the caller holds a
    PATIENT-pool token, the backend enforces server-side that ``patient_id``
    must be that patient's own FHIR id (403 otherwise) — the id is never
    trusted as-is for a patient caller, only used for routing. Provider and
    field-agent (PERSON-pool) callers are not restricted and may pass any
    patient id, e.g. to record a rapid test performed for someone else.
    """

    def __init__(
        self,
        environment: Environment,
        access_token: str | None = None,
        timeout: float = 30.0,
        *,
        base_url_override: str | None = None,
    ):
        super().__init__(environment, "diagnostics", access_token, timeout, base_url_override=base_url_override)

    def connect(self) -> dict:
        """Health-check — GET /connect (no auth)."""
        return self.get("/connect", auth=False)

    # ─── Diagnostics ───────────────────────────────────────────────────

    def list_diagnostics(self, patient_id: str) -> ListDiagnosticsResponse:
        return self.model(ListDiagnosticsResponse, self.get(f"/patients/{patient_id}/diagnostics"))

    # ─── GS1 Lookup ────────────────────────────────────────────────────

    def lookup_by_gs1(self, patient_id: str, gs1: str) -> Gs1LookupResult:
        """Look up test information by GS1 barcode.

        Returns the loose-typed ``Gs1LookupResult`` (not the OpenAPI-generated
        ``GS1LookupResponse``) because the mock ``product`` payload returned by
        the OraQuick lookup is still being normalized — the hand-maintained
        shape with ``product: Optional[dict]`` tolerates that churn without a
        contract regenerate on every mock iteration.
        """
        return self.model(Gs1LookupResult, self.get(f"/patients/{patient_id}/diagnostics/lookup", params={"gs1": gs1}))

    # ─── Scan Upload URL ───────────────────────────────────────────────

    def get_scan_upload_url(
        self,
        patient_id: str,
        request: ScanUploadUrlRequest | GetScanUploadUrlRequest,
    ) -> ScanUploadUrlResponse:
        payload = request.to_dict() if isinstance(request, ScanUploadUrlRequest) else to_api_dict(request)
        return self.model(
            ScanUploadUrlResponse,
            self.post(f"/patients/{patient_id}/diagnostics/scan-upload-url", json=payload),
        )

    # ─── Rapid Test ────────────────────────────────────────────────────

    def create_rapid_test(
        self,
        patient_id: str,
        request: RapidTestRequest | CreateRapidTestRequest,
    ) -> RapidTestResponse:
        """Create a rapid test result for a patient.
        POST /patients/{patient_id}/diagnostics/rapid-tests
        """
        payload = request.to_dict() if isinstance(request, RapidTestRequest) else to_api_dict(request)
        return self.model(
            RapidTestResponse,
            self.post(f"/patients/{patient_id}/diagnostics/rapid-tests", json=payload),
        )

    # ─── Test Result ───────────────────────────────────────────────────

    def get_test_result(self, patient_id: str, test_id: str) -> TestResult:
        return self.model(TestResult, self.get(f"/patients/{patient_id}/diagnostics/{test_id}"))

    # ─── Test Image (captured scan retrieval) ──────────────────────────

    def get_test_image(self, patient_id: str, test_id: str) -> CapturedTestImageResponse:
        """Get a short-lived presigned S3 GET URL for the image captured for a
        diagnostic test result — the retrieval counterpart to
        ``get_scan_upload_url``.

        GET /patients/{patient_id}/diagnostics/{test_id}/image
        """
        return CapturedTestImageResponse.model_validate(
            self.get(f"/patients/{patient_id}/diagnostics/{quote(str(test_id))}/image")
        )

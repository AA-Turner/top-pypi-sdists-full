from __future__ import annotations
from typing import Optional

from dataclasses import dataclass

from ..base import ApiModel


@dataclass
class DiagnosticObservation(ApiModel):
    observation_id: str
    loinc_code: str
    display: str
    status: str


@dataclass
class ListDiagnosticsResponse(ApiModel):
    observations: list[DiagnosticObservation]
    total: int


# ─── GS1 Lookup ────────────────────────────────────────────────────

@dataclass
class Gs1LookupRequest(ApiModel):
    gs1: str


@dataclass
class Gs1LookupResult(ApiModel):
    gs1_parsed: Optional[dict] = None
    product: Optional[dict] = None
    raw_gs1: Optional[str] = None
    # Present only when the parsed GTIN supports SAFE CDX image processing
    # (currently OraQuick HIV) — the backend generates the upload target
    # inline so callers don't need a separate get_scan_upload_url() round trip.
    scan_upload: Optional["ScanUploadUrlResponse"] = None


# ─── Scan Upload URL ───────────────────────────────────────────────

@dataclass
class ScanUploadUrlRequest(ApiModel):
    test_id: str
    filename: Optional[str] = "scan.jpg"
    content_type: Optional[str] = "image/jpeg"


@dataclass
class ScanUploadUrlResponse(ApiModel):
    test_id: Optional[str] = None
    upload_url: Optional[str] = None
    expires_in: Optional[int] = None
    storage_key: Optional[str] = None


# ─── Rapid Test ────────────────────────────────────────────────────

@dataclass
class RapidTestRequest(ApiModel):
    type: str  # RapidTestType: covid19, influenza_a, influenza_b, rsv, strep, hiv, pregnancy, mono, uti_dipstick, blood_glucose, other
    result: str  # RapidTestResult: positive, negative, invalid, inconclusive, not_detected, detected
    encounter_id: Optional[str] = None


@dataclass
class RapidTestResponse(ApiModel):
    test_id: str
    fhir_id: str
    type: str
    result: str
    status: str
    specimen_type: Optional[str] = None
    encounter_id: Optional[str] = None


# ─── Test Result ──────────────────────────────────────────────────

@dataclass
class TestResult(ApiModel):
    """Response for GET /patients/{patient_id}/diagnostics/{test_id}.

    Matches the SAFE CDX processed-result envelope the backend actually
    returns (`hc/apis/diagnostics/src/app.py::get_test_result` on
    healthcloud-services main) — the clinical/CVML fields live under
    `data`, not top-level. The backend's own OpenAPI contract does not
    declare a response schema for this operation yet, so this is authored
    from observed behavior rather than the (stale) pinned contract.
    """

    success: Optional[bool] = None
    data: Optional[dict] = None
    message: Optional[str] = None
    code: Optional[int] = None

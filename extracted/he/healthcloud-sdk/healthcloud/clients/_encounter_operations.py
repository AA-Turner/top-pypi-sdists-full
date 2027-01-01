"""Validate exact encounter terms and closed observations before generated conversion."""

import re

from ..models.openapi_generated.patient.models.encounter_operation_response import EncounterOperationResponse
from ..models.openapi_generated.patient.models.submit_encounter_operation_request import SubmitEncounterOperationRequest
from ._intake_operations import operation_key

_EFFECTS = {"athena_encounter", "athena_insurance", "openloop_encounter", "steadymd_encounter", "notes_fhir"}
_SECTIONS = {"reason_for_visit", "hpi", "ros", "assessment", "plan"}
_STATUSES = {
    "linked",
    "failed",
    "partial",
    "skipped_no_athena",
    "skipped_no_openloop",
    "skipped_no_steadymd",
    "skipped_no_notes",
    "skipped_no_content",
    "skipped_no_package_configured",
    "skipped_no_openai",
    "skipped_no_athena_integration",
    "skipped",
    "unknown",
}


def request_snapshot(request: SubmitEncounterOperationRequest) -> dict:
    invalid = ValueError("Valid bounded exact encounter notes are required")
    if not isinstance(request, SubmitEncounterOperationRequest):
        raise invalid
    key, notes = operation_key(request.idempotency_key), request.notes
    try:
        if type(notes) is not str or not notes.strip() or len(notes.encode("utf-8")) > 65_536:
            raise invalid
    except UnicodeError:
        raise invalid from None
    return {"idempotency_key": key, "notes": notes}


def operation_response(value: object, key: str) -> EncounterOperationResponse:
    invalid = ValueError("Invalid or mismatched encounter operation response; reconcile the original key")

    def closed(item, required, optional=frozenset()):
        if type(item) is not dict or not required <= item.keys() or item.keys() - required - optional:
            raise invalid

    def effect(item):
        closed(item, {"status", "error_present"})
        if (
            type(item["status"]) is not str
            or item["status"] not in _STATUSES
            or type(item["error_present"]) is not bool
        ):
            raise invalid

    def identifier(item):
        return type(item) is str and re.fullmatch(r"[A-Za-z0-9.\-]{1,64}", item) is not None

    closed(value, {"idempotency_key", "patient_id", "request_hash", "status"}, {"response_code", "response_body"})
    if (
        value["idempotency_key"] != key
        or not identifier(value["patient_id"])
        or type(value["request_hash"]) is not str
        or re.fullmatch(r"[0-9a-f]{64}", value["request_hash"]) is None
        or type(value["status"]) is not str
        or value["status"] not in {"reserved", "dispatching", "unknown", "recorded"}
    ):
        raise invalid
    code, body = value.get("response_code"), value.get("response_body")
    if value["status"] == "recorded":
        if type(code) is not int or not 100 <= code <= 599:
            raise invalid
        closed(
            body, {"clinical_outcome", "error_present"}, _EFFECTS | {"encounter_id", "created", "notes_athena_sections"}
        )
        if body["clinical_outcome"] != "unknown" or type(body["error_present"]) is not bool:
            raise invalid
        if body.get("encounter_id") is not None and not identifier(body["encounter_id"]):
            raise invalid
        if body.get("created") is not None and type(body["created"]) is not bool:
            raise invalid
        for name in _EFFECTS:
            if body.get(name) is not None:
                effect(body[name])
        sections = body.get("notes_athena_sections")
        if sections is not None:
            closed(sections, {"overall"}, _SECTIONS)
            effect(sections["overall"])
            for name in _SECTIONS:
                if sections.get(name) is not None:
                    effect(sections[name])
    elif code is not None or body is not None:
        raise invalid
    return EncounterOperationResponse.from_dict(value)


def clinical_state(value: object, key: str):
    """Reject extra/contradictory clinical claims before generated conversion."""
    from ..models.openapi_generated.patient.models.encounter_clinical_state import EncounterClinicalState

    invalid = ValueError("Invalid or mismatched encounter clinical state; no retry authorized")
    required = {
        "idempotency_key",
        "patient_id",
        "request_hash",
        "journal_status",
        "fhir_encounter",
        "notes_fhir",
        "ehr",
        "insurance",
        "ehr_notes",
        "clinical_outcome",
        "retry_allowed",
        "reason",
    }
    if (
        type(value) is not dict
        or not required <= value.keys()
        or value.keys() - required - {"response_code", "encounter_id", "resource_version"}
    ):
        raise invalid

    def identifier(item):
        return type(item) is str and re.fullmatch(r"[A-Za-z0-9.\-]{1,64}", item) is not None

    if (
        value["idempotency_key"] != key
        or not identifier(value["patient_id"])
        or type(value["request_hash"]) is not str
        or re.fullmatch(r"[0-9a-f]{64}", value["request_hash"]) is None
        or type(value["journal_status"]) is not str
        or value["journal_status"] not in {"reserved", "dispatching", "unknown", "recorded"}
        or type(value["fhir_encounter"]) is not str
        or value["fhir_encounter"] not in {"present", "unknown"}
        or type(value["notes_fhir"]) is not str
        or value["notes_fhir"] not in {"matches", "unknown"}
        or any(value[name] != "unknown" for name in ("ehr", "insurance", "ehr_notes", "clinical_outcome"))
        or value["retry_allowed"] is not False
        or type(value["reason"]) is not str
        or value["reason"]
        not in {
            "journal_unresolved",
            "no_recorded_encounter",
            "resource_unavailable",
            "resource_mismatch",
            "resource_unversioned",
            "resource_inactive",
            "notes_unverified",
            "notes_match",
        }
    ):
        raise invalid
    code = value.get("response_code")
    if value["journal_status"] == "recorded":
        if type(code) is not int or not 100 <= code <= 599:
            raise invalid
    elif code is not None:
        raise invalid
    if value["fhir_encounter"] == "present":
        if (
            value["journal_status"] != "recorded"
            or not identifier(value.get("encounter_id"))
            or not identifier(value.get("resource_version"))
            or value["reason"] != ("notes_match" if value["notes_fhir"] == "matches" else "notes_unverified")
        ):
            raise invalid
    elif (
        value.get("encounter_id") is not None
        or value.get("resource_version") is not None
        or value["notes_fhir"] != "unknown"
        or value["reason"] in {"notes_match", "notes_unverified"}
    ):
        raise invalid
    return EncounterClinicalState.from_dict(value)

"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import config_value, sdk_client, should_skip
except ImportError:
    from _runner import config_value, sdk_client, should_skip

if should_skip("steadymd"):
    raise SystemExit(0)
conn = sdk_client("steadymd")
connector = conn

"""SteadyMD live integration test for every public Python connector method.

The test follows the same chained vendor workflow as the TypeScript SDK test:
program discovery -> episode -> consult -> lab order -> intake -> identity ->
messages. IDs returned by one call are reused by dependent calls.
"""

import json
import os
import traceback
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import requests

HERE = Path(__file__).resolve()

for _verb in ("get", "post", "put", "patch", "delete"):
    _original = getattr(requests, _verb)

    def _with_timeout(fn):
        def wrapper(*args, **kwargs):
            kwargs.setdefault("timeout", 60)
            return fn(*args, **kwargs)

        return wrapper

    setattr(requests, _verb, _with_timeout(_original))

API_KEY = config_value("STEADYMD_API_KEY", "SteadyMDAPIKey")

API_URL = config_value("STEADYMD_API_URL", "SteadyMDAPIURL")

MODE = os.environ.get("STEADYMD_MODE", "sandbox")

US_STATE = os.environ.get("STEADYMD_US_STATE", "GA")

PATIENT_GUID = os.environ.get("STEADYMD_PATIENT_GUID", "")

EPISODE_GUID = os.environ.get("STEADYMD_EPISODE_GUID", "")

CONSULT_GUID = os.environ.get("STEADYMD_CONSULT_GUID", "")

PROGRAM_GUID = os.environ.get("STEADYMD_PROGRAM_GUID", "")

INTAKE_GUID = os.environ.get("STEADYMD_INTAKE_GUID", "")

LAB_ORDER_GUID = os.environ.get("STEADYMD_LAB_ORDER_GUID", "")

LAB_RESULT_GUID = os.environ.get("STEADYMD_LAB_RESULT_GUID", "")

MESSAGE_GUID = os.environ.get("STEADYMD_MESSAGE_GUID", "")

CLINICIAN_GUID = os.environ.get("STEADYMD_CLINICIAN_GUID", "")

REPORT_JSON = HERE.parent / "steadymd_live_test_report.json"

REPORT_MD = HERE.parent / "steadymd_live_test_report.md"

RESULTS = []


def _sanitize(value):
    if isinstance(value, dict):
        redacted = {}
        for key, item in value.items():
            lowered = str(key).lower().replace("_", "")
            if lowered in {
                "apikey",
                "accesstoken",
                "refreshtoken",
                "idtoken",
                "authorization",
            }:
                redacted[key] = "[REDACTED]"
            else:
                redacted[key] = _sanitize(item)
        return redacted
    if isinstance(value, (list, tuple)):
        return [_sanitize(item) for item in value]
    return value


def _serialize(value):
    if isinstance(value, str):
        return value
    return json.dumps(_sanitize(value), default=str)


def _write_json():
    REPORT_JSON.write_text(json.dumps(RESULTS, indent=2), encoding="utf-8")


def run(name, fn, *args, skip_http=None, **kwargs):
    entry = {
        "method": name,
        "args": _serialize({"args": args, "kwargs": kwargs}),
    }
    try:
        response = fn(*args, **kwargs)
        entry["status"] = "OK"
        entry["response"] = _serialize(response)
        RESULTS.append(entry)
        print(f"OK    {name}", flush=True)
        return response
    except Exception as exc:
        entry["status"] = "EXCEPTION"
        entry["response"] = f"{type(exc).__name__}: {exc}\n{traceback.format_exc()}"
        RESULTS.append(entry)
        print(f"ERR   {name} -> EXCEPTION", flush=True)
        return None
    finally:
        _write_json()


def skip(name, reason):
    RESULTS.append({"method": name, "args": "", "status": "SKIPPED", "response": reason})
    _write_json()
    print(f"SKIP  {name} -> {reason}", flush=True)


def _first_result(response):
    if isinstance(response, dict):
        rows = response.get("results")
        if isinstance(rows, list) and rows:
            return rows[0]
    return None


def _first_guid(response, *keys):
    if not isinstance(response, dict):
        return ""
    for key in keys:
        value = response.get(key)
        if value:
            return str(value)
    return ""


def _pick_consult_option(options):
    if not isinstance(options, list):
        return None
    preferences = (
        lambda row: row.get("is_scheduled") is True and row.get("interaction_mode") == "video_chat",
        lambda row: row.get("is_scheduled") is True,
        lambda row: row.get("interaction_mode") == "video_chat",
        lambda row: bool(row.get("consult_type")),
    )
    for predicate in preferences:
        match = next((row for row in options if predicate(row)), None)
        if match:
            return match
    return None


def _first_appointment_slot(availability):
    if not isinstance(availability, list):
        return ""
    for group in availability:
        slots = group.get("availability") if isinstance(group, dict) else None
        if isinstance(slots, list) and slots:
            return str(slots[0])
    return ""


def _write_markdown():
    ok = sum(item["status"] == "OK" for item in RESULTS)
    skipped = sum(item["status"] == "SKIPPED" for item in RESULTS)
    failed = len(RESULTS) - ok - skipped
    lines = [
        "# SteadyMD Live Test Report",
        "",
        f"- Run UTC: `{datetime.now(UTC).isoformat()}`",
        f"- Mode: `{MODE}`",
        f"- Result: **{ok} OK / {skipped} SKIPPED / {failed} FAIL**",
        "",
        "| # | Method | Status |",
        "| ---: | --- | --- |",
    ]
    for index, item in enumerate(RESULTS, 1):
        lines.append(f"| {index} | {item['method']} | {item['status']} |")
    for item in RESULTS:
        lines.extend(
            [
                "",
                f"## {item['method']}",
                "",
                f"- Status: **{item['status']}**",
                f"- Args: `{item['args']}`",
                "",
                "```text",
                str(item["response"]),
                "```",
            ]
        )
    REPORT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


if not API_KEY:
    raise SystemExit("STEADYMD_API_KEY is required.")

created_patient = run(
    "create_patient",
    connector.create_patient,
    firstName="LiveTest",
    lastName="Patient",
    email=f"steadymd-live-{uuid4().hex[:12]}@example.com",
    birthDate="1990-06-15",
    gender="male",
    usState=US_STATE,
    phone="+14045550123",
    address1="100 Peachtree Street",
    city="Atlanta",
    zipCode="30303",
)

patient_guid = _first_guid(created_patient, "guid") or PATIENT_GUID

if patient_guid:
    run("get_patient", connector.get_patient, patient_guid)
else:
    skip("get_patient", "create_patient did not return a patient GUID.")

programs = run("list_programs", connector.list_programs, limit=10)

program_guid = PROGRAM_GUID

if not program_guid:
    first_program = _first_result(programs)
    program_guid = _first_guid(first_program, "guid")

consult_options = None

selected_option = None

program_labs = None

clinicians = None

clinician_guid = CLINICIAN_GUID

if program_guid:
    run("get_program", connector.get_program, program_guid)
    consult_options = run(
        "get_program_consult_options",
        connector.get_program_consult_options,
        program_guid,
        us_state=US_STATE,
    )
    selected_option = _pick_consult_option(consult_options)
    selected_state = (selected_option.get("us_state") if isinstance(selected_option, dict) else None) or US_STATE
    selected_consult_type = selected_option.get("consult_type") if isinstance(selected_option, dict) else None
    if selected_consult_type:
        run(
            "get_program_appointments",
            connector.get_program_appointments,
            program_guid,
            consult_type=selected_consult_type,
            us_state=selected_state,
        )
    else:
        skip(
            "get_program_appointments",
            "get_program_consult_options returned no usable consult type.",
        )
    clinicians = run(
        "list_program_clinicians",
        connector.list_program_clinicians,
        program_guid,
        us_state=selected_state,
        limit=10,
    )
    if not clinician_guid:
        clinician_guid = _first_guid(_first_result(clinicians), "guid")
    program_labs = run("get_program_labs", connector.get_program_labs, program_guid)
else:
    for method in (
        "get_program",
        "get_program_consult_options",
        "get_program_appointments",
        "list_program_clinicians",
        "get_program_labs",
    ):
        skip(method, "list_programs returned no program GUID.")
    selected_state = US_STATE
    selected_consult_type = None

if clinician_guid:
    run("get_clinician", connector.get_clinician, clinician_guid)
else:
    skip("get_clinician", "list_program_clinicians returned no clinician GUID.")

run("list_pharmacies", connector.list_pharmacies, city="Atlanta", state="GA")

episode_guid = EPISODE_GUID

episode_uri = ""

if patient_guid and not episode_guid:
    created_episode = run("create_episode", connector.create_episode, patientGuid=patient_guid)
    episode_guid = _first_guid(created_episode, "episode_guid")
    if isinstance(created_episode, dict):
        episode_uri = created_episode.get("episode_uri") or ""
elif episode_guid:
    skip("create_episode", "Using STEADYMD_EPISODE_GUID from configuration.")
else:
    skip("create_episode", "No patient GUID is available.")

if episode_guid:
    episode_uri = episode_uri or f"steadymd://episode/{episode_guid}"
    run("get_episode", connector.get_episode, episode_guid)
else:
    skip("get_episode", "create_episode did not return an episode GUID.")

consult_guid = CONSULT_GUID

if episode_guid:
    run(
        "list_consults",
        connector.list_consults,
        episode_guid=episode_guid,
        limit=50,
    )
else:
    skip("list_consults", "No episode GUID is available.")

if not consult_guid and episode_guid and program_guid and selected_consult_type:
    created_consult = run(
        "create_consult",
        connector.create_consult,
        programGuid=program_guid,
        consultType=selected_consult_type,
        usState=selected_state,
        emrUri=episode_uri,
    )
    consult_guid = _first_guid(created_consult, "guid")
elif consult_guid:
    skip("create_consult", "Using STEADYMD_CONSULT_GUID from configuration.")
else:
    skip(
        "create_consult",
        "A real episode, program, and consult option are required.",
    )

appointment_slot = ""

if consult_guid:
    run("get_consult", connector.get_consult, consult_guid)
    availability = run(
        "get_consult_availability",
        connector.get_consult_availability,
        consult_guid,
        skip_http={400: "The vendor consult is not in waiting_to_schedule/scheduled state."},
    )
    appointment_slot = _first_appointment_slot(availability)
    if appointment_slot and clinician_guid:
        run(
            "schedule_consult_appointment",
            connector.schedule_consult_appointment,
            consult_guid,
            clinicianGuid=clinician_guid,
            startsAt=appointment_slot,
        )
    elif not appointment_slot:
        skip(
            "schedule_consult_appointment",
            "get_consult_availability returned no real appointment slot.",
        )
    else:
        skip(
            "schedule_consult_appointment",
            "list_program_clinicians returned no clinician GUID.",
        )

    interaction_mode = selected_option.get("interaction_mode") if isinstance(selected_option, dict) else ""
    if interaction_mode == "video_chat":
        run(
            "get_consult_patient_ui",
            connector.get_consult_patient_ui,
            consult_guid,
            element="video_visit",
            callbackUrl="https://example.com/consult-complete",
        )
    else:
        skip(
            "get_consult_patient_ui",
            f"Selected consult interaction mode is {interaction_mode or 'unknown'}, not video_chat.",
        )

    run(
        "send_consult_message",
        connector.send_consult_message,
        consult_guid,
        text="Hello, doctor.",
        recipient="clinician",
        skip_http={
            400: (
                "Vendor sandbox patient has an earlier consult outside RESOLVED_STATUS.",
                "previous consult is not in a RESOLVED_STATUS",
            )
        },
    )
    run(
        "create_consult_issue",
        connector.create_consult_issue,
        consult_guid,
        level="warning",
        description="Patient reports new symptom.",
        links=[],
    )
else:
    for method in (
        "get_consult",
        "get_consult_availability",
        "schedule_consult_appointment",
        "get_consult_patient_ui",
        "send_consult_message",
        "create_consult_issue",
    ):
        skip(method, "create_consult did not return a consult GUID.")

if episode_guid:
    run(
        "update_episode",
        connector.update_episode,
        episode_guid,
        parentsOrGuardians=[],
    )
    run(
        "patch_episode",
        connector.patch_episode,
        episode_guid,
        parentsOrGuardians=[],
        metadata={"source": "integration-test"},
    )
    run(
        "create_episode_lab_requisition",
        connector.create_episode_lab_requisition,
        episode_guid,
        laboratory="LABCORP",
        labOrderCode="001453",
        labOrderName="Hemoglobin A1c",
        icd10Codes=["E11.9"],
    )
    run(
        "get_episode_signed_documents",
        connector.get_episode_signed_documents,
        episode_guid,
    )
else:
    for method in (
        "update_episode",
        "patch_episode",
        "create_episode_lab_requisition",
        "get_episode_signed_documents",
    ):
        skip(method, "No episode GUID is available.")

lab_order_guid = LAB_ORDER_GUID

lab_requisition_guid = ""

if episode_guid:
    run(
        "list_lab_orders",
        connector.list_lab_orders,
        episode_guid=episode_guid,
        limit=10,
    )
else:
    skip("list_lab_orders", "No episode GUID is available.")

if episode_guid and not lab_order_guid:
    first_lab = program_labs[0] if isinstance(program_labs, list) and program_labs else {}
    laboratory = first_lab.get("laboratory") or "LABCORP"
    lab_code = first_lab.get("lab_order_code") or "001453"
    lab_name = first_lab.get("lab_order_name") or "Hemoglobin A1c"
    created_lab_order = run(
        "create_lab_order",
        connector.create_lab_order,
        episodeGuid=episode_guid,
        laboratory=laboratory,
        paymentResponsibility="patient",
        submissionMethod="SELF_SUBMISSION",
        labRequisitions=[{"labOrderCode": lab_code, "labOrderName": lab_name}],
    )
    lab_order_guid = _first_guid(created_lab_order, "guid")
    if isinstance(created_lab_order, dict):
        requisitions = created_lab_order.get("lab_requisitions") or []
        if requisitions:
            lab_requisition_guid = _first_guid(requisitions[0], "guid")
elif lab_order_guid:
    skip("create_lab_order", "Using STEADYMD_LAB_ORDER_GUID from configuration.")
else:
    skip("create_lab_order", "No episode GUID is available.")

lab_result_guid = LAB_RESULT_GUID

if lab_order_guid:
    lab_order = run("get_lab_order", connector.get_lab_order, lab_order_guid)
    if not lab_requisition_guid and isinstance(lab_order, dict):
        requisitions = lab_order.get("lab_requisitions") or []
        if requisitions:
            lab_requisition_guid = _first_guid(requisitions[0], "guid")
    run(
        "get_lab_order_pdf",
        connector.get_lab_order_pdf,
        lab_order_guid,
        skip_http={404: "Lab-order PDF is not available until vendor processing completes."},
    )
    listed_results = run(
        "list_lab_order_results",
        connector.list_lab_order_results,
        lab_order_guid,
        include_reference_ranges=True,
    )
    if not lab_result_guid:
        lab_result_guid = _first_guid(_first_result(listed_results), "guid")
    if not lab_result_guid:
        created_result = run(
            "create_lab_order_result",
            connector.create_lab_order_result,
            lab_order_guid,
            externalId=f"RESULT_{uuid4().hex[:12]}",
            version="1",
            status="final",
            observations=[],
        )
        lab_result_guid = _first_guid(created_result, "guid")
    else:
        skip(
            "create_lab_order_result",
            "Using an existing lab result returned by list_lab_order_results.",
        )
    if lab_result_guid:
        run(
            "get_lab_order_result",
            connector.get_lab_order_result,
            lab_order_guid,
            lab_result_guid,
        )
        run(
            "get_lab_result_pdf",
            connector.get_lab_result_pdf,
            lab_order_guid,
            lab_result_guid,
            skip_http={404: "Lab-result PDF is not available until vendor processing completes."},
        )
    else:
        skip("get_lab_order_result", "No lab result GUID is available.")
        skip("get_lab_result_pdf", "No lab result GUID is available.")
else:
    for method in (
        "get_lab_order",
        "get_lab_order_pdf",
        "list_lab_order_results",
        "create_lab_order_result",
        "get_lab_order_result",
        "get_lab_result_pdf",
    ):
        skip(method, "create_lab_order did not return a lab order GUID.")

if episode_guid and lab_requisition_guid:
    run(
        "get_episode_lab_requisition",
        connector.get_episode_lab_requisition,
        episode_guid,
        lab_requisition_guid,
    )
else:
    skip(
        "get_episode_lab_requisition",
        "No persistent lab requisition GUID was returned by create_lab_order.",
    )

if episode_guid:
    run(
        "list_intakes",
        connector.list_intakes,
        episode_guid=episode_guid,
        limit=10,
    )
else:
    skip("list_intakes", "No episode GUID is available.")

intake_guid = INTAKE_GUID

if episode_guid and not intake_guid:
    created_intake = run(
        "create_intake",
        connector.create_intake,
        episodeGuid=episode_guid,
        isDraft=True,
        observations=[
            {"name": "height", "value": 70, "unit": "in"},
            {"name": "weight", "value": 175, "unit": "lb"},
        ],
        questionnaire=[
            {
                "question": "Do you have any allergies?",
                "answer": ["None"],
                "type": "text",
                "answerType": "valueString",
                "answerOption": [],
            }
        ],
        skip_http={404: "Vendor requires an active episode/consult state for intake creation."},
    )
    intake_guid = _first_guid(created_intake, "intake_guid")
elif intake_guid:
    skip("create_intake", "Using STEADYMD_INTAKE_GUID from configuration.")
else:
    skip("create_intake", "No episode GUID is available.")

if intake_guid:
    run("get_intake", connector.get_intake, intake_guid)
    if lab_requisition_guid:
        run(
            "update_intake",
            connector.update_intake,
            intake_guid,
            episodeGuid=episode_guid,
            labRequisitionGuid=lab_requisition_guid,
            isDraft=False,
            observations=[],
            questionnaire=[],
        )
    else:
        skip(
            "update_intake",
            "Finalizing an intake requires the real lab requisition GUID from create_lab_order.",
        )
    run(
        "add_allergy_intolerance",
        connector.add_allergy_intolerance,
        intake_guid,
        allergies=[
            {
                "code": {
                    "coding": [
                        {
                            "system": "https://med.steadymd.com/not-specified",
                            "code": "not_specified",
                            "display": "Not specified",
                        }
                    ]
                }
            }
        ],
    )
else:
    for method in ("get_intake", "update_intake", "add_allergy_intolerance"):
        skip(method, "create_intake did not return an intake GUID.")

if episode_guid:
    run(
        "claim_identity_verification",
        connector.claim_identity_verification,
        episodeGuid=episode_guid,
        claimType="external",
        claimedByName="Test Patient",
        skip_http={
            400: "Optional vendor flow requires an external identity claim for this episode.",
            404: "Optional vendor flow is not enabled for this episode.",
            500: "SteadyMD failed the optional external identity claim in this sandbox.",
        },
    )
else:
    skip("claim_identity_verification", "No episode GUID is available.")

if consult_guid:
    run(
        "update_consult_status",
        connector.update_consult_status,
        consult_guid,
        status="canceled",
        skip_http={500: "SteadyMD full-integration consult status update is not supported in this sandbox."},
    )
else:
    skip("update_consult_status", "No consult GUID is available.")

if episode_guid:
    run(
        "list_messages",
        connector.list_messages,
        episode_guid=episode_guid,
        limit=10,
    )
else:
    skip("list_messages", "No episode GUID is available.")

message_guid = MESSAGE_GUID

if episode_guid and not message_guid:
    created_message = run(
        "create_message",
        connector.create_message,
        episodeGuid=episode_guid,
        text="Following up on my visit.",
        isSentDuringVideoChat=False,
        skip_http={
            400: (
                "Vendor requires the preceding consult to be in RESOLVED_STATUS.",
                "RESOLVED_STATUS",
            )
        },
    )
    message_guid = _first_guid(created_message, "guid")
elif message_guid:
    skip("create_message", "Using STEADYMD_MESSAGE_GUID from configuration.")
else:
    skip("create_message", "No episode GUID is available.")

if message_guid:
    run("get_message", connector.get_message, message_guid)
else:
    skip("get_message", "create_message did not return a message GUID.")

_write_markdown()

ok_count = sum(item["status"] == "OK" for item in RESULTS)

skip_count = sum(item["status"] == "SKIPPED" for item in RESULTS)

fail_count = len(RESULTS) - ok_count - skip_count

print(
    f"\nDONE: {ok_count} OK / {skip_count} SKIPPED / {fail_count} FAIL ({len(RESULTS)} methods)",
    flush=True,
)

print(f"Reports: {REPORT_JSON}  {REPORT_MD}", flush=True)

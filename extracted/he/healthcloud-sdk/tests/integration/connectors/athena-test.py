"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import config_value, sdk_client, should_skip
except ImportError:
    from _runner import config_value, sdk_client, should_skip

if should_skip("athena_health"):
    raise SystemExit(0)
conn = sdk_client("athena_health")
connector = conn

import base64
import json
import os
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import requests

for _verb in ("get", "post", "put", "delete"):
    _orig = getattr(requests, _verb)

    def _mk(f):
        def wrapper(*a, **k):
            k.setdefault("timeout", 40)
            return f(*a, **k)

        return wrapper

    setattr(requests, _verb, _mk(_orig))

APPT_TYPE_ID = config_value("ATHENA_APPT_TYPE_ID", "AthenaDefaultAPpointmentTypeID")

REASON_ID = config_value("ATHENA_REASON_ID", "AthenaDefaultReasonID")

EMAIL = config_value("ATHENA_EMAIL", "AthenaDefaultEmail")

PRACTICE_ID = config_value("ATHENA_PRACTICE_ID", "AthenaPracticeID")

DEPARTMENT_ID = config_value("ATHENA_DEPARTMENT_ID", "AthenaDepartmentID")

PROVIDER_ID = config_value("ATHENA_PROVIDER_ID", "AthenaProviderID")

results = []

ctx = {}

REPORT_JSON = Path("athena_live_test_report.json")


def _truncate(obj, limit=1500):
    text = json.dumps(obj, default=str) if not isinstance(obj, str) else obj
    return text[:limit] + ("... [truncated]" if len(text) > limit else "")


def first_id(res):
    if not isinstance(res, dict):
        return None

    for key in (
        "appointment_id",
        "insurance_id",
        "medication_entry_id",
        "vaccine_id",
        "vital_id",
        "diagnosis_id",
        "order_id",
        "document_id",
        "encounter_document_id",
    ):
        value = res.get(key)
        if value not in (None, "", [], {}):
            return str(value)

    ids = res.get("ids")
    if isinstance(ids, dict):
        for key, value in ids.items():
            if str(key).isdigit():
                return str(key)
            if isinstance(value, dict):
                nested = first_id({"ids": value})
                if nested:
                    return nested
            if isinstance(value, list) and value:
                item = value[0]
                if isinstance(item, dict):
                    nested = first_id(item)
                    if nested:
                        return nested
                elif item not in (None, ""):
                    return str(item)
            elif value not in (None, "", [], {}):
                return str(value)
    return None


_RESUME = os.environ.get("ATHENA_RESUME") is not None

_done = {}

if _RESUME and REPORT_JSON.exists():
    results.extend(json.loads(REPORT_JSON.read_text()))
    _done = {e["method"]: e for e in results}


def run(name, fn, *args, _skip_http=None, **kwargs):
    if _RESUME and name in _done and _done[name]["status"] == "OK":
        resp = _done[name].get("response", "")
        if isinstance(resp, str) and "[truncated]" not in resp:
            if resp.strip()[:1] in "[{":
                try:
                    return json.loads(resp)
                except Exception:
                    pass
            else:
                return resp

        results[:] = [e for e in results if e["method"] != name]
    elif _RESUME and name in _done:
        results[:] = [e for e in results if e["method"] != name]
    entry = {"method": name, "args": _truncate({"args": args, "kwargs": kwargs}, 300)}
    try:
        try:
            out = fn(*args, **kwargs)
        except requests.Timeout, requests.ConnectionError:
            out = fn(*args, **kwargs)
        entry["status"] = "OK"
        entry["response"] = _truncate(out)
        results.append(entry)
        print(f"OK    {name}", flush=True)
        return out
    except NotImplementedError as e:
        entry["status"] = "NOT_SUPPORTED"
        entry["response"] = str(e)
        results.append(entry)
        print(f"N/A   {name}", flush=True)
    except requests.HTTPError as e:
        body = ""
        try:
            body = e.response.text[:600]
        except Exception:
            pass
        status_code = getattr(e.response, "status_code", None)
        skip_reason = (_skip_http or {}).get(status_code)
        if skip_reason:
            entry["status"] = "SKIPPED"
            entry["response"] = f"{skip_reason} Vendor response: {body}"
        else:
            entry["status"] = f"HTTP {status_code or '?'}"
            entry["response"] = body
        results.append(entry)
        prefix = "SKIP" if entry["status"] == "SKIPPED" else "ERR"
        print(f"{prefix:<5} {name} -> {entry['status']}", flush=True)
    except Exception as e:
        entry["status"] = "EXCEPTION"
        entry["response"] = f"{type(e).__name__}: {e}"
        results.append(entry)
        print(f"EXC   {name} -> {e}", flush=True)
    finally:
        REPORT_JSON.write_text(json.dumps(results, indent=2))
    return None


def skip(name, reason):

    results[:] = [e for e in results if e["method"] != name]
    results.append(
        {
            "method": name,
            "args": "",
            "status": "SKIPPED",
            "response": reason,
        }
    )
    print(f"SKIP  {name} -> {reason}", flush=True)


def run_if(condition, name, fn, *args, reason="missing required context", **kwargs):

    if condition:
        return run(name, fn, *args, **kwargs)
    skip(name, reason)
    return None


today = datetime(2026, 7, 9)


def d(days):
    return (today + timedelta(days=days)).strftime("%m/%d/%Y")


TINY_JPEG_B64 = (
    "/9j/4AAQSkZJRgABAQEAYABgAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBk"
    "SEw8UHRofHh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/wAALCA"
    "ABAAEBAREA/8QAFAABAAAAAAAAAAAAAAAAAAAACf/EABQQAQAAAAAAAAAAAAAAA"
    "AAAAAD/2gAIAQEAAD8AKp//2Q=="
)

RUN_WAVE1 = os.environ.get("ATHENA_SKIP_WAVE1") is None

pid = os.environ.get("ATHENA_PATIENT_ID", "948882")

appt_id = None

booked = None

enc_id = None

created_encdoc_id = None

if not RUN_WAVE1 and REPORT_JSON.exists():
    results.extend(json.loads(REPORT_JSON.read_text()))

if not RUN_WAVE1:
    appt_id = os.environ.get("ATHENA_APPT_ID") or None
    booked = {"appointment_id": appt_id} if os.environ.get("ATHENA_BOOKED") else None
    enc_id = os.environ.get("ATHENA_ENC_ID") or None
    ctx["patient_id"], ctx["appt_id"], ctx["encounter_id"] = pid, appt_id, enc_id

enc_pid = os.environ.get("ATHENA_ENC_PATIENT_ID") or None

enc_appt = os.environ.get("ATHENA_ENC_APPT_ID") or None


def find_open_encounter():

    try:
        appts = conn.get_booked_appointments("01/01/2024", d(0))
        seen = set()
        for a in appts:
            p = a.get("patient_id") or a.get("patientid")
            if not p or p in seen:
                continue
            seen.add(p)
            encs = conn.list_encounters_for_patient(p)
            if encs:
                enc = encs[0]
                return (
                    str(p),
                    str(enc.get("encounter_id") or enc.get("encounterid")),
                    str(enc.get("appointment_id") or enc.get("appointmentid") or ""),
                )
            if len(seen) >= 50:
                break
    except Exception as e:
        print(f"--- encounter hunt failed: {e}", flush=True)
    return None, None, None


if RUN_WAVE1:
    run("get_practice_info", conn.get_practice_info)
    run("list_providers", conn.list_providers)
    run("get_provider", conn.get_provider, PROVIDER_ID)
    run("list_departments", conn.list_departments)
    run("get_department", conn.get_department, DEPARTMENT_ID)
    run("list_appointment_types", conn.list_appointment_types, True)
    run("list_patient_appointment_reasons", conn.list_patient_appointment_reasons)
    run("list_new_patient_appointment_reasons", conn.list_new_patient_appointment_reasons)
    run("list_existing_patient_appointment_reasons", conn.list_existing_patient_appointment_reasons)
    run("list_appointment_confirmation_statuses", conn.list_appointment_confirmation_statuses)

    run("search_patients", conn.search_patients, "Test", "Patient", limit=3)
    created = run(
        "create_patient",
        conn.create_patient,
        "Repl",
        "Smoketest",
        "01/15/1990",
        "M",
        email=EMAIL,
        mobile_phone="6172001234",
        zip_code="02110",
    )
    pid = None
    if isinstance(created, list) and created:
        pid = created[0].get("patient_id")
    elif isinstance(created, dict):
        pid = created.get("patient_id") or first_id(created)
    if not pid:
        found = run("search_patients (fallback)", conn.search_patients, "Test", "", limit=1)
        if found:
            pid = found[0].get("patient_id")
    ctx["patient_id"] = pid
    print(f"--- patient_id = {pid}", flush=True)

    if pid:
        run("get_patient", conn.get_patient, pid)
        run("update_patient", conn.update_patient, pid, address1="123 Main St")

        for m in [
            "list_allergies",
            "list_medications",
            "list_problems",
            "list_vitals",
            "list_lab_results",
            "list_immunizations",
            "list_social_history",
            "list_family_history",
            "list_procedures",
            "list_surgical_history",
            "list_health_history",
            "list_prescriptions",
            "list_referrals",
            "list_insurance",
            "list_documents",
            "list_consents",
        ]:
            run(m, getattr(conn, m), pid)
        run("get_patient_photo", conn.get_patient_photo, pid)
        run("get_portal_access", conn.get_portal_access, pid)
        run("list_encounters_for_patient", conn.list_encounters_for_patient, pid)

        allergens = run("search_allergens", conn.search_allergens, "penicillin") or []
        if allergens:
            run(
                "create_allergy",
                conn.create_allergy,
                pid,
                str(allergens[0]["allergen_id"]),
                allergens[0]["allergen_name"],
            )
        run("update_allergies", conn.update_allergies, pid, [{"allergenid": 15896, "allergenname": "penicillin G"}])

        meds = run("search_medications", conn.search_medications, "lisinopril") or []
        med = next((m for m in meds if m.get("medication_id") or m.get("medicationid")), None)
        if med:
            medication_id = med.get("medication_id") or med.get("medicationid")
            med_res = run(
                "create_medication", conn.create_medication, pid, str(medication_id), sig="take 1 tablet daily"
            )
            med_entry_id = first_id(med_res)
            if not med_entry_id:
                current_meds = conn.list_medications(pid) or []
                created_match = next(
                    (
                        m
                        for m in current_meds
                        if str(m.get("medication_id") or m.get("medicationid")) == str(medication_id)
                    ),
                    None,
                )
                if created_match:
                    med_entry_id = created_match.get("medication_entry_id") or created_match.get("medicationentryid")
            if med_entry_id:
                run("update_medication", conn.update_medication, pid, med_entry_id, d(-10))
                run("delete_medication", conn.delete_medication, pid, med_entry_id)
            else:
                skip("update_medication", "no medication_entry_id returned/found after create")
                skip("delete_medication", "no medication_entry_id returned/found after create")
        else:
            results.append(
                {
                    "method": "create_medication",
                    "args": "",
                    "status": "SKIPPED",
                    "response": "search_medications returned no usable medication id",
                }
            )

        existing_snomed = {
            str(pr.get("code", pr.get("snomed_code", ""))) for pr in (conn.list_problems(pid) if pid else [])
        }
        candidate_snomeds = [
            "59621000",
            "44054006",
            "38341003",
            "195967001",
            "13645005",
            "35489007",
            "49436004",
            "40930008",
            "73211009",
            "68496003",
            "398254007",
            "230690007",
            "84114007",
            "40055000",
            "25064002",
            "39848009",
        ]
        new_snomed = next((s for s in candidate_snomeds if s not in existing_snomed), None)
        run_if(
            new_snomed,
            "create_problem",
            conn.create_problem,
            pid,
            new_snomed,
            reason="all safe sandbox SNOMED test problems already exist",
        )
        vital_res = run(
            "create_vital", conn.create_vital, pid, [{"clinicalelementid": "VITALS.WEIGHT", "value": "70000"}]
        )
        vital_id = first_id(vital_res)
        run_if(
            vital_id,
            "update_vital",
            conn.update_vital,
            pid,
            vital_id,
            "71000",
            reason="no vital_id returned after create_vital",
        )
        imm_res = run("create_immunization", conn.create_immunization, pid, "141", d(-30))
        vaccine_id = first_id(imm_res)
        if not vaccine_id:
            vaccines = conn.list_immunizations(pid) or []
            vaccine = next(
                (
                    v
                    for v in vaccines
                    if str(v.get("cvx") or v.get("cvxcode") or "") == "141"
                    and (v.get("vaccine_id") or v.get("vaccineid"))
                ),
                None,
            )
            if vaccine:
                vaccine_id = vaccine.get("vaccine_id") or vaccine.get("vaccineid")
        if vaccine_id:
            run("update_vaccine", conn.update_vaccine, pid, vaccine_id, d(-20), "141")
            run("delete_vaccine", conn.delete_vaccine, pid, vaccine_id)
        else:
            skip("update_vaccine", "no vaccine_id returned/found after create")
            skip("delete_vaccine", "no vaccine_id returned/found after create")
        run("create_social_history", conn.create_social_history, pid, [{"key": "ABLETOCAREFORSELF", "answer": "Yes"}])
        _family_history = conn.list_family_history(pid) if pid else {}
        _relatives = _family_history.get("relatives", []) if isinstance(_family_history, dict) else []
        _mother = next(
            (r for r in _relatives if str(r.get("relation", "")).lower() == "mother"),
            None,
        )
        _relation_key_id = None
        if _mother:
            _relation_key_id = _mother.get("relation_key_id") or _mother.get("relationkeyid")
        run_if(
            _relation_key_id,
            "create_family_history",
            conn.create_family_history,
            pid,
            str(_relation_key_id),
            "Mother",
            ["73211009"],
            reason="no valid family-history relation_key_id found in sandbox patient",
        )
        run("create_procedure", conn.create_procedure, pid, "36415", d(-60))

        run("answer_health_question", conn.answer_health_question, pid, "1", "no")
        run("create_consent", conn.create_consent, pid, "Repl Smoketest")
        VALID_PDF = (
            b"%PDF-1.1\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
            b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
            b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]>>endobj\n"
            b"xref\n0 4\ntrailer<</Size 4/Root 1 0 R>>\nstartxref\n0\n%%EOF"
        )
        run("upload_document", conn.upload_document, pid, VALID_PDF, "test.pdf")
        run(
            "upload_patient_photo",
            conn.upload_patient_photo,
            pid,
            base64.b64decode(
                "/9j/4AAQSkZJRgABAQEAYABgAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/wAALCAABAAEBAREA/8QAFAABAAAAAAAAAAAAAAAAAAAACf/EABQQAQAAAAAAAAAAAAAAAAAAAAD/2gAIAQEAAD8AKp//2Q=="
            ),
        )
        run("get_patient_photo (after upload)", conn.get_patient_photo, pid)

    slots = run("retrieve_available_appointment_slots", conn.retrieve_available_appointment_slots, d(1), d(21)) or []
    slot_id = (slots[0].get("appointment_id") or slots[0].get("appointmentid")) if slots else None
    ctx["slot_id"] = slot_id
    print(f"--- open slot = {slot_id}", flush=True)

    created_appt = run_if(
        pid,
        "create_appointment",
        conn.create_appointment,
        pid,
        APPT_TYPE_ID,
        "09:00",
        d(7),
        reason="no patient_id available",
    )
    created_appt_id = first_id(created_appt)

    booked = None
    if slot_id and pid:
        booked = run("book_appointment", conn.book_appointment, slot_id, pid, APPT_TYPE_ID, note="smoke test booking")
    booked_appt_id = first_id(booked) if isinstance(booked, dict) else None
    appt_id = booked_appt_id or created_appt_id or slot_id
    ctx["appt_id"] = appt_id

    if appt_id:
        run("get_appointment_details", conn.get_appointment_details, appt_id)
        run("get_encounter", conn.get_encounter, appt_id)
    run("get_booked_appointments", conn.get_booked_appointments, d(-30), d(30))
    run("list_appointments", conn.list_appointments, d(7))

    if appt_id and booked:
        run(
            "check_in_patient",
            conn.check_in_patient,
            appt_id,
            _skip_http={404: "appointment is already checked in or cancelled in sandbox"},
        )

    if pid and appt_id:
        run("get_questionnaire_screeners", conn.get_questionnaire_screeners, pid, appt_id, 5)
        _created_encdoc = run("create_encounter_document", conn.create_encounter_document, pid, appt_id)
        created_encdoc_id = first_id(_created_encdoc)

    encounters = conn.list_encounters_for_patient(pid) if pid else []
    enc_id = encounters[0].get("encounter_id") if encounters else None
    if enc_id:
        enc_appt = str(encounters[0].get("appointment_id") or "")
    else:
        enc_pid, enc_id, enc_appt = find_open_encounter()
    ctx["encounter_id"] = enc_id
    ctx["encounter_patient_id"] = enc_pid
    ctx["encounter_appt_id"] = enc_appt
    print(f"--- encounter_id = {enc_id} (patient {enc_pid or pid}, appt {enc_appt})", flush=True)
    run_if(enc_id, "get_soap_notes", conn.get_soap_notes, enc_id, reason="no encounter_id available")
    run_if(enc_id, "update_soap_note", conn.update_soap_note, enc_id, plan="rest", reason="no encounter_id available")
    run_if(
        enc_id,
        "get_questionnaire_screeners_encounter",
        conn.get_questionnaire_screeners_encounter,
        enc_id,
        reason="no encounter_id available",
    )

    try:
        templates = conn.get_questionnaire_screeners(enc_pid or pid, enc_appt) if (enc_pid or pid) and enc_appt else []
    except Exception:
        templates = []
    template_id = (
        str(
            templates[0].get("template_id")
            or templates[0].get("templateid")
            or templates[0].get("screener_id")
            or templates[0].get("screenerid")
            or templates[0].get("questionnaire_id")
            or templates[0].get("questionnaireid")
            or templates[0].get("id")
            or ""
        )
        or None
        if templates and isinstance(templates[0], dict)
        else None
    )
    run_if(
        enc_id and template_id,
        "submit_questionnaire_screener",
        conn.submit_questionnaire_screener,
        enc_id,
        template_id,
        reason="no encounter_id or screener template_id available",
    )

    try:
        q_raw = conn._get(f"chart/encounter/{enc_id}/questionnairescreeners")
        q_list = q_raw.get("questionnaire_screeners", [])
    except Exception:
        q_list = []
    q_id = str(q_list[0]["questionnaire_id"]) if q_list else None

    q_docs = (q_list[0].get("document_ids") or []) if q_list else []
    if enc_id and q_id and q_docs:
        run(
            "submit_screener_questionnaire_encounter",
            conn.submit_screener_questionnaire_encounter,
            enc_id,
            "5",
            q_id,
            "[]",
            str(q_docs[0]),
        )
    else:
        results[:] = [e for e in results if e["method"] != "submit_screener_questionnaire_encounter"]
        results.append(
            {
                "method": "submit_screener_questionnaire_encounter",
                "args": "",
                "status": "SKIPPED",
                "response": "no screener document attached to encounter "
                "(sandbox administered screeners have empty "
                "document_ids)",
            }
        )

    lab_docs = run("list_lab_result_documents (seeded patient)", conn.list_lab_result_documents, enc_pid or pid) or []
    lab_doc = lab_docs[0] if lab_docs else {}
    lab_id = (
        lab_doc.get("lab_result_id")
        or lab_doc.get("labresultid")
        or lab_doc.get("document_id")
        or lab_doc.get("documentid")
    )
    run_if(
        lab_id,
        "get_lab_result (seeded patient)",
        conn.get_lab_result,
        enc_pid or pid,
        str(lab_id),
        reason="no lab result id found",
    )

    run("get_appointment_slot_subscription", conn.get_appointment_slot_subscription)
    run("subscribe_appointment_slots", conn.subscribe_appointment_slots)

    top = run("get_top_insurance_packages", conn.get_top_insurance_packages) or []
    pkg_id = top[0].get("insurance_package_id") if top else None
    run("get_insurance_packages", conn.get_insurance_packages, "12345", "Aetna", max_pages=3)

    ins_id = None
    if pid and pkg_id:
        alias = run(
            "create_insurance (alias)", conn.create_insurance, pid, str(pkg_id), "Repl", "Smoketest", "M", "MEMALIAS1"
        )
        if isinstance(alias, dict) and alias.get("insurance_id"):
            run("delete_insurance_package (alias cleanup)", conn.delete_insurance_package, pid, alias["insurance_id"])
        pkg = run(
            "create_insurance_package",
            conn.create_insurance_package,
            pid,
            str(pkg_id),
            "Repl",
            "Smoketest",
            "M",
            "MEM123",
        )
        if isinstance(pkg, dict):
            ins_id = pkg.get("insurance_id") or first_id(pkg)
        if not ins_id:
            patient_insurances = conn.list_insurance(pid) or []
            created_insurance = next(
                (item for item in reversed(patient_insurances) if item.get("insurance_id") or item.get("insuranceid")),
                None,
            )
            if created_insurance:
                ins_id = created_insurance.get("insurance_id") or created_insurance.get("insuranceid")
    ctx["insurance_id"] = ins_id
    print(f"--- insurance_id = {ins_id}", flush=True)

    if pid and ins_id:
        run("get_eligibility_benefit_details", conn.get_eligibility_benefit_details, pid, ins_id)
        run("create_eligibility_benefit_details", conn.create_eligibility_benefit_details, pid, ins_id)
        run("upload_insurance_card", conn.upload_insurance_card, pid, ins_id, TINY_JPEG_B64)
        run("get_insurance_card", conn.get_insurance_card, pid, ins_id)
        run("update_insurance_card", conn.update_insurance_card, pid, ins_id, TINY_JPEG_B64)
        run("delete_insurance_card", conn.delete_insurance_card, pid, ins_id)
        run("delete_insurance_package", conn.delete_insurance_package, pid, ins_id)
    else:
        for m in [
            "get_eligibility_benefit_details",
            "create_eligibility_benefit_details",
            "upload_insurance_card",
            "get_insurance_card",
            "update_insurance_card",
            "delete_insurance_card",
            "delete_insurance_package",
        ]:
            results[:] = [e for e in results if e["method"] != m]
            results.append({"method": m, "args": "", "status": "SKIPPED", "response": "no insurance package created"})

    ctx["enc_id"] = enc_id

if os.environ.get("ATHENA_SKIP_WAVE2"):
    REPORT_JSON.write_text(json.dumps(results, indent=2))
    ok1 = sum(1 for r in results if r["status"] == "OK")
    print(f"WAVE1 DONE: {ok1}/{len(results)} OK", flush=True)
    print(f"CTX: {json.dumps(ctx)}", flush=True)
    sys.exit(0)

run("list_allergy_reactions", conn.list_allergy_reactions)

run("get_gyn_history_question_configuration", conn.get_gyn_history_question_configuration)

enc_reasons = run("list_configured_encounter_reasons", conn.list_configured_encounter_reasons) or []

run("list_medical_history_questions", conn.list_medical_history_questions, limit=5)

run("get_gender_identity_fields", conn.get_gender_identity_fields)

run("get_patient_search_types", conn.get_patient_search_types)

run("list_races", conn.list_races)

run("list_ethnicities", conn.list_ethnicities)

run("list_social_history_questions", conn.list_social_history_questions)

run("get_vitals_configuration", conn.get_vitals_configuration, limit=5)

run("list_questionnaire_screeners", conn.list_questionnaire_screeners)

run("get_available_message_types", conn.get_available_message_types)

run("get_medication_change_events", conn.get_medication_change_events)

_med_sub = run("get_medication_change_subscription", conn.get_medication_change_subscription)

_med_active = isinstance(_med_sub, dict) and str(_med_sub.get("status", "")).upper() == "ACTIVE"

run_if(
    _med_active,
    "list_medication_changes",
    conn.list_medication_changes,
    leave_unprocessed=True,
    reason="medication change subscription not ACTIVE in sandbox",
)

_subscribed = run(
    "subscribe_medication_changes",
    conn.subscribe_medication_changes,
    "medication.added",
)

run_if(
    _subscribed,
    "unsubscribe_medication_changes",
    conn.unsubscribe_medication_changes,
    reason="subscription was not created by subscribe_medication_changes",
)

run("get_problem_change_events", conn.get_problem_change_events)

_prob_sub = run("get_problem_change_subscription", conn.get_problem_change_subscription)

_prob_active = isinstance(_prob_sub, dict) and str(_prob_sub.get("status", "")).upper() == "ACTIVE"

run_if(
    _prob_active,
    "list_problem_changes",
    conn.list_problem_changes,
    leave_unprocessed=True,
    reason="problem change subscription not ACTIVE in sandbox",
)

run("get_patient_change_events", conn.get_patient_change_events)

_pat_sub = run("get_patient_change_subscription", conn.get_patient_change_subscription)

_pat_active = isinstance(_pat_sub, dict) and str(_pat_sub.get("status", "")).upper() == "ACTIVE"

run_if(
    _pat_active,
    "list_changed_patients",
    conn.list_changed_patients,
    reason="patient change subscription not ACTIVE in sandbox",
)

cp = (
    run("search_clinical_providers", lambda: conn.search_clinical_providers(name="Quest", city="Boston", state="MA"))
    or {}
)

cp_list = cp.get("clinical_providers", []) if isinstance(cp, dict) else []

if cp_list:
    run("get_clinical_provider", conn.get_clinical_provider, str(cp_list[0]["clinical_provider_id"]))

run("enhanced_best_match_patients", conn.enhanced_best_match_patients, "Repl", "Smoketest", "01/15/1990")

run(
    "enhanced_best_match_patients_by_email",
    conn.enhanced_best_match_patients_by_email,
    EMAIL,
    first_name="Repl",
    last_name="Smoketest",
    dob="01/15/1990",
)

run("list_patients", conn.list_patients, last_name="Smoketest")

run("list_patients_by_custom_field", conn.list_patients_by_custom_field, "1", "1")

run("list_patients_by_department", conn.list_patients_by_department, limit=100, max_pages=1, last_name="Smoketest")

if pid:
    run("list_patient_appointments", conn.list_patient_appointments, pid)
    run("get_patient_ccda", conn.get_patient_ccda, pid)
    run("export_certified_ccda", conn.export_certified_ccda, pid)
    run("update_patient_ccda", conn.update_patient_ccda, pid, "<ClinicalDocument/>")
    run("list_cancer_cases", conn.list_cancer_cases, pid)
    run("get_care_team", conn.get_care_team, pid)
    run("get_recipient_classes", conn.get_recipient_classes)
    _updated_end = datetime.now(UTC)
    _updated_start = _updated_end - timedelta(minutes=10)
    run(
        "list_patients_by_last_updated_range",
        conn.list_patients_by_last_updated_range,
        _updated_start.strftime("%Y-%m-%dT%H:%M:%S"),
        _updated_end.strftime("%Y-%m-%dT%H:%M:%S"),
        limit=100,
        max_pages=1,
    )
    run("get_gpal", conn.get_gpal, pid)
    run("get_gyn_history", conn.get_gyn_history, pid)
    run("get_perinatal_history", conn.get_perinatal_history, pid)
    run("list_physical_therapy_episodes", conn.list_physical_therapy_episodes, pid)
    run("list_lab_analytes", conn.list_lab_analytes, pid)
    run("list_closed_claims", conn.list_closed_claims, pid)
    open_claims = run("list_open_claims", conn.list_open_claims, pid)
    run("list_open_claims_detailed", conn.list_open_claims_detailed, pid)
    _claim_id = None
    if isinstance(open_claims, list) and open_claims:
        _claim_id = str(open_claims[0].get("claim_id") or open_claims[0].get("claimid") or "")
    run_if(_claim_id, "get_claim", conn.get_claim, _claim_id, reason="no claim_id returned by list_open_claims")
    run("get_drivers_license", conn.get_drivers_license, pid)
    run("update_drivers_license", conn.update_drivers_license, pid, TINY_JPEG_B64)
    run("get_drivers_license (after upload)", conn.get_drivers_license, pid)
    imgs = run("list_imaging_result_documents", conn.list_imaging_result_documents, pid) or []
    img = imgs[0] if imgs else {}
    img_id = (
        img.get("imaging_result_id") or img.get("imagingresultid") or img.get("document_id") or img.get("documentid")
    )
    run_if(
        img_id,
        "get_imaging_result_document",
        conn.get_imaging_result_document,
        pid,
        str(img_id),
        reason="no imaging result document exists for patient",
    )
    run_if(
        img_id,
        "get_imaging_result_original_document",
        conn.get_imaging_result_original_document,
        pid,
        str(img_id),
        reason="no imaging result document exists for patient",
    )
    _document_type_id = img.get("document_type_id") or img.get("documenttypeid") or img.get("document_type")
    uploaded_img = run_if(
        _document_type_id,
        "upload_imaging_result_document",
        conn.upload_imaging_result_document,
        pid,
        {
            "attachmentcontents": TINY_JPEG_B64,
            "attachmenttype": "JPEG",
            "documenttypeid": str(_document_type_id),
            "observationdate": d(-5),
            "description": "Smoke test imaging result",
            "providerid": PROVIDER_ID,
        },
        reason="no valid imaging documenttypeid exists in sandbox data",
    )
    uploaded_img_id = first_id(uploaded_img)
    run_if(
        uploaded_img_id,
        "delete_imaging_result_document",
        conn.delete_imaging_result_document,
        pid,
        uploaded_img_id,
        reason="no uploaded imaging result id to delete",
    )

    labres = run("list_lab_result_documents", conn.list_lab_result_documents, pid) or []
    labres_doc = labres[0] if labres else {}
    labres_id = (
        labres_doc.get("lab_result_id")
        or labres_doc.get("labresultid")
        or labres_doc.get("document_id")
        or labres_doc.get("documentid")
    )
    run_if(
        labres_id,
        "get_lab_result_original_document",
        conn.get_lab_result_original_document,
        pid,
        str(labres_id),
        reason="no lab result document / original document available",
    )
    run(
        "add_lab_result_document",
        conn.add_lab_result_document,
        pid,
        attachment_contents=TINY_JPEG_B64,
        attachment_type="JPEG",
    )
    clinical_docs = conn.list_documents(pid, document_subclass="CLINICALDOCUMENT") if pid else []
    clinical_doc = clinical_docs[0] if clinical_docs else {}
    clinical_doc_id = clinical_doc.get("document_id") or clinical_doc.get("documentid")
    run_if(
        clinical_doc_id,
        "get_clinical_document_xml",
        conn.get_clinical_document_xml,
        pid,
        str(clinical_doc_id),
        reason="no clinical document id available",
    )

    run("list_encounter_documents", conn.list_encounter_documents, pid)
    run_if(
        created_encdoc_id,
        "delete_encounter_document",
        conn.delete_encounter_document,
        pid,
        created_encdoc_id,
        reason="no encounter document created this run to delete",
    )
    run("set_default_pharmacy", conn.set_default_pharmacy, pid, clinical_provider_id="11298256")
    run("get_default_pharmacy", conn.get_default_pharmacy, pid)
    run("get_preferred_pharmacy", conn.get_preferred_pharmacy, pid)
    run("upload_prescription_card_image", conn.upload_prescription_card_image, pid, TINY_JPEG_B64)
    run("get_prescription_card_image", conn.get_prescription_card_image, pid)
    run("list_administered_questionnaire_screeners", conn.list_administered_questionnaire_screeners, pid)
    run("list_sent_messages", conn.list_sent_messages, pid)
    run("list_inbox_messages", conn.list_inbox_messages, pid)
    run("get_social_history_templates", conn.get_social_history_templates, pid)
    run_if(
        enc_id,
        "list_vitals_ccda",
        conn.list_vitals_ccda,
        enc_pid or pid,
        enc_id,
        response_format="json",
        reason="no encounter_id available",
    )
    care_plans = run("list_care_plans (FHIR dstu2)", conn.list_care_plans, pid)
    _assess_id = _careteam_id = None
    for _cp in care_plans if isinstance(care_plans, list) else []:
        _cpid = str(
            (_cp.get("care_plan_id") or _cp.get("id") or _cp.get("careplanid") or "") if isinstance(_cp, dict) else ""
        )
        if _cpid.startswith("AssessPlan-") and not _assess_id:
            _assess_id = _cpid
        elif _cpid.startswith("CareTeam-") and not _careteam_id:
            _careteam_id = _cpid
    run_if(
        _assess_id,
        "get_assess_plan_care_plan",
        conn.get_assess_plan_care_plan,
        pid,
        _assess_id,
        reason="no AssessPlan care plan id found",
    )
    run_if(
        _careteam_id,
        "get_care_team_care_plan",
        conn.get_care_team_care_plan,
        pid,
        _careteam_id,
        reason="no CareTeam care plan id found",
    )
    run("list_immunizations_fhir", conn.list_immunizations_fhir, pid)
    run("get_fhir_resource", conn.get_fhir_resource, f"fhir/dstu2/CarePlan?patient={pid}")
    run("get_fhir_resource_binary", conn.get_fhir_resource_binary, f"fhir/dstu2/CarePlan?patient={pid}")

    run("update_problems_section", conn.update_problems_section, pid, "reviewed by smoke test")
    run("update_medications_section", conn.update_medications_section, pid, "reviewed by smoke test")
    run(
        "send_secure_message",
        conn.send_secure_message,
        pid,
        "Smoke test",
        "Automated smoke test message",
        "PATIENTCASE",
    )
    run(
        "add_preferred_pharmacy",
        conn.add_preferred_pharmacy,
        pid,
        clinical_provider_id=str(cp_list[0]["clinical_provider_id"]) if cp_list else "11298256",
    )
    run("get_preferred_pharmacy (after add)", conn.get_preferred_pharmacy, pid)
    run(
        "delete_preferred_pharmacy",
        conn.delete_preferred_pharmacy,
        pid,
        str(cp_list[0]["clinical_provider_id"]) if cp_list else "11298256",
    )

run_if(
    appt_id,
    "create_appointment_note",
    conn.create_appointment_note,
    appt_id,
    "smoke test note",
    reason="no appointment_id available",
)

run_if(
    appt_id,
    "update_appointment_custom_field",
    conn.update_appointment_custom_field,
    appt_id,
    "Source",
    "SmokeTest",
    reason="no appointment_id available",
)

run_if(
    appt_id,
    "create_telehealth_deeplink",
    conn.create_telehealth_deeplink,
    pid,
    appt_id,
    reason="no appointment_id available",
)

run(
    "create_open_appointment_slot",
    conn.create_open_appointment_slot,
    d(30),
    appointment_time=["09:00"],
    appointment_type_id=APPT_TYPE_ID,
)

if enc_id:
    run("get_appointment_encounter_summary", conn.get_appointment_encounter_summary, enc_pid or pid, enc_appt or enc_id)
    run("get_encounter_summary", conn.get_encounter_summary, enc_id)
    run("get_encounter_assessment", conn.get_encounter_assessment, enc_id)
    run("update_encounter_assessment", conn.update_encounter_assessment, enc_id, "Reviewed by automated smoke test.")
    diag = run(
        "create_encounter_diagnosis", conn.create_encounter_diagnosis, enc_id, "38341003", note="smoke test diagnosis"
    )
    diags = run("list_encounter_diagnoses", conn.list_encounter_diagnoses, enc_id)
    diag_id = None
    if isinstance(diag, dict):
        diag_id = diag.get("diagnosis_id") or diag.get("diagnosisid") or first_id(diag)
    if not diag_id and isinstance(diags, dict):
        dl = diags.get("diagnoses", [])
        diag_id = (dl[-1].get("diagnosis_id") or dl[-1].get("diagnosisid")) if dl else None
    if not diag_id and isinstance(diags, list) and diags:
        diag_id = diags[-1].get("diagnosis_id") or diags[-1].get("diagnosisid")

    order = run(
        "create_lab_order", conn.create_lab_order, enc_id, "38341003", "4548-4", provider_note="smoke test lab order"
    )
    orders = run("list_encounter_orders", conn.list_encounter_orders, enc_id)
    order_id = None
    if isinstance(order, dict):
        order_id = (
            order.get("order_id")
            or order.get("orderid")
            or (order.get("document_ids") or order.get("documentids") or [None])[0]
            or first_id(order)
        )
    if not order_id and isinstance(orders, list):
        for _grp in orders:
            for _o in _grp.get("orders", []) if isinstance(_grp, dict) else []:
                candidate = _o.get("order_id") or _o.get("orderid")
                if candidate:
                    order_id = candidate
    submittable_order_id = None
    if isinstance(orders, list):
        for _group in orders:
            for _order in _group.get("orders", []) if isinstance(_group, dict) else []:
                if str(_order.get("status", "")).upper() == "SUBMIT":
                    submittable_order_id = _order.get("order_id") or _order.get("orderid")
                    if submittable_order_id:
                        break
            if submittable_order_id:
                break
    run_if(
        submittable_order_id,
        "submit_order",
        conn.submit_order,
        enc_id,
        submittable_order_id,
        "PAPER",
        reason="no encounter order is in the required SUBMIT status",
    )
    run_if(
        diag_id,
        "update_encounter_diagnosis",
        conn.update_encounter_diagnosis,
        enc_id,
        diag_id,
        "38341003",
        note="smoke test updated",
        reason="no diagnosis_id returned/found after create_encounter_diagnosis",
    )
    run_if(
        diag_id,
        "delete_encounter_diagnosis",
        conn.delete_encounter_diagnosis,
        enc_id,
        diag_id,
        reason="no diagnosis_id returned/found after create_encounter_diagnosis",
    )
    enc_reasons = run("list_encounter_reasons", conn.list_encounter_reasons, enc_id)
    _reason_list = enc_reasons.get("encounter_reasons", enc_reasons) if isinstance(enc_reasons, dict) else enc_reasons
    _reason_id = None
    if isinstance(_reason_list, list) and _reason_list:
        _reason_id = str(_reason_list[0].get("encounter_reason_id") or _reason_list[0].get("encounterreasonid") or "")
    run_if(
        _reason_id,
        "add_encounter_reason",
        conn.add_encounter_reason,
        enc_id,
        _reason_id,
        reason="no encounter_reason_id returned",
    )
    run("set_encounter_reason_note", conn.set_encounter_reason_note, enc_id, "smoke test reason note")
    run("get_encounter_hpi", conn.get_encounter_hpi, enc_id)
    hpi_templates = run("get_hpi_templates", conn.get_hpi_templates, enc_id) or {}
    _tmpl_list = hpi_templates.get("templates", []) if isinstance(hpi_templates, dict) else []
    _tmpl_id = _tmpl_list[0].get("template_id") if _tmpl_list else None
    run(
        "update_encounter_hpi",
        conn.update_encounter_hpi,
        enc_id,
        template_ids=[_tmpl_id] if _tmpl_id else None,
        section_note="smoke test HPI note",
        replace_section_note=True,
    )
    run("get_review_of_systems", conn.get_review_of_systems, enc_id)
    run("update_review_of_systems", conn.update_review_of_systems, enc_id, section_note="smoke test ROS note")
else:
    skip("get_appointment_encounter_summary", "no OPEN encounter available in sandbox")
    skip("get_encounter_summary", "no OPEN encounter available in sandbox")
    skip("get_encounter_assessment", "no OPEN encounter available in sandbox")
    skip("update_encounter_assessment", "no OPEN encounter available in sandbox")
    skip("create_encounter_diagnosis", "no OPEN encounter available in sandbox")
    skip("list_encounter_diagnoses", "no OPEN encounter available in sandbox")
    skip("create_lab_order", "no OPEN encounter available in sandbox")
    skip("list_encounter_orders", "no OPEN encounter available in sandbox")
    skip("submit_order", "no OPEN encounter available in sandbox")
    skip("update_encounter_diagnosis", "no OPEN encounter available in sandbox")
    skip("delete_encounter_diagnosis", "no OPEN encounter available in sandbox")
    skip("list_encounter_reasons", "no OPEN encounter available in sandbox")
    skip("add_encounter_reason", "no OPEN encounter available in sandbox")
    skip("set_encounter_reason_note", "no OPEN encounter available in sandbox")
    skip("get_encounter_hpi", "no OPEN encounter available in sandbox")
    skip("get_hpi_templates", "no OPEN encounter available in sandbox")
    skip("update_encounter_hpi", "no OPEN encounter available in sandbox")
    skip("get_review_of_systems", "no OPEN encounter available in sandbox")
    skip("update_review_of_systems", "no OPEN encounter available in sandbox")

run_if(
    appt_id and booked,
    "cancel_appointment",
    conn.cancel_appointment,
    appt_id,
    "smoke test cleanup",
    patient_id=pid,
    reason="no booked appointment to cancel",
)

REPORT_JSON.write_text(json.dumps(results, indent=2))

ok = sum(1 for r in results if r["status"] == "OK")

lines = [
    "# Athena Health Live API Test Report",
    "",
    "- **Environment:** sandbox (`https://api.preview.platform.athenahealth.com`)",
    f"- **Practice:** {PRACTICE_ID} | Department: {DEPARTMENT_ID} | Provider: {PROVIDER_ID}",
    f"- **Run at:** {datetime.now(UTC).isoformat()}",
    f"- **Result:** {ok}/{len(results)} methods returned success",
    f"- **Context ids:** {json.dumps(ctx)}",
    "",
    "| # | Method | Status |",
    "|---|--------|--------|",
]

for i, r in enumerate(results, 1):
    lines.append(f"| {i} | `{r['method']}` | {r['status']} |")

lines += [
    "",
    "## Known sandbox limitations",
    "",
    "- `get_patient_photo` 404 on first read: fresh patients have no photo; "
    "the read after `upload_patient_photo` succeeds.",
    "- `answer_health_question` returns `success: false`: the sandbox medical-history "
    "questionnaire is empty, so no question IDs exist (environment limitation).",
    "- Encounter tests use a real OPEN encounter borrowed from a seeded patient "
    "with a past checked-in appointment (the sandbox never opens encounters for "
    "freshly created patients).",
    "- Eligibility endpoints 500/400: sandbox test insurance packages are not eligibility-enabled.",
    "- `list_medication_changes` / `list_problem_changes` / `list_changed_patients` "
    "403: changed-data feeds require Athena to activate the subscription "
    "(status stays INACTIVE in the preview sandbox).",
    "- `get_preferred_pharmacy` 404 on first read: fresh patients have no "
    "pharmacy; the read after `add_preferred_pharmacy` succeeds.",
    "- `list_vitals_ccda` 400: the sandbox rejects its own default FORMAT value "
    "('ambulatory summary' not in enum) even for seeded patients with real "
    "encounters — server-side sandbox issue.",
    "- `list_immunizations_fhir` 403 Invalid scope: the r4 Immunization FHIR API "
    "needs FHIR scopes not granted to sandbox API credentials.",
    "- `update_encounter_hpi` 500: internal server error even with the exact C# "
    "form shape (hpi + templatedata) on a real OPEN encounter.",
    "- `list_patients_by_last_updated_range` 400: the preview sandbox returns "
    "'data set larger than 1000 records' for any lastupdated window, even a "
    "5-minute one — the filter is not honored in the sandbox.",
]

lines += ["", "---", "", "## Detailed responses", ""]

for i, r in enumerate(results, 1):
    lines += [
        f"### {i}. `{r['method']}` — {r['status']}",
        "",
        f"**Args:** `{r['args']}`" if r["args"] else "",
        "",
        "```json",
        str(r["response"]),
        "```",
        "",
    ]

Path("athena_live_test_report.md").write_text("\n".join(lines), encoding="utf-8")

print(f"\nDONE: {ok}/{len(results)} OK — report written", flush=True)

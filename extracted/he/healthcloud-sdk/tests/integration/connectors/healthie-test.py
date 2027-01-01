"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import config_value, sdk_client, should_skip
except ImportError:
    from _runner import config_value, sdk_client, should_skip

if should_skip("healthie"):
    raise SystemExit(0)
conn = sdk_client("healthie")
connector = conn

import json
import os
import sys
import time
import traceback
from datetime import date, timedelta
from pathlib import Path

import requests

for _verb in ("get", "post", "put", "delete"):
    _orig = getattr(requests, _verb)

    def _mk(f):
        def wrapper(*a, **k):
            k.setdefault("timeout", 90)
            return f(*a, **k)

        return wrapper

    setattr(requests, _verb, _mk(_orig))

API_KEY = config_value("HEALTHIE_API_KEY", "HealthieAPIKey")

API_URL = config_value("HEALTHIE_API_URL", "HealthieAPIURL")

SHARD_ID = config_value("HEALTHIE_SHARD_ID", "HealthieShardId")

_configured_host = API_URL.lower()

MODE = os.environ.get(
    "HEALTHIE_MODE",
    "sandbox" if "staging" in _configured_host else "live",
)

if not API_KEY:
    print("HEALTHIE_API_KEY must be set (staging key).", flush=True)
    sys.exit(1)

results = []

REPORT_JSON = Path(__file__).resolve().parent / "healthie_live_test_report.json"

REPORT_MD = Path(__file__).resolve().parent / "healthie_live_test_report.md"

STAMP = time.strftime("%Y%m%d%H%M%S")


def _truncate(obj, limit=3000):
    text = json.dumps(obj, default=str) if not isinstance(obj, str) else obj
    return text[:limit] + ("... [truncated]" if len(text) > limit else "")


def run(label, fn, *args, **kwargs):
    entry = {"method": label, "args": _truncate({"args": args, "kwargs": kwargs}, 600)}
    try:
        out = fn(*args, **kwargs)
        entry["status"] = "OK"
        entry["response"] = _truncate(out)
        results.append(entry)
        print(f"OK    {label}", flush=True)
        return out
    except Exception as e:
        entry["status"] = "EXCEPTION"
        entry["response"] = f"{type(e).__name__}: {e}\n{traceback.format_exc()}"
        results.append(entry)
        print(f"EXC   {label} -> {e}", flush=True)
    finally:
        REPORT_JSON.write_text(json.dumps(results, indent=2))
    return None


def skip(name, reason):
    results.append({"method": name, "args": "", "status": "SKIPPED", "response": reason})
    print(f"skip  {name} ({reason})", flush=True)


me = run("get_current_user", conn.get_current_user) or {}

my_id = me.get("id") or run("get_current_user_id", conn.get_current_user_id)

org_id = (me.get("organization") or {}).get("id")

if my_id:
    keys = run("get_api_keys", conn.get_api_keys, my_id)
else:
    skip("get_api_keys", "no current user id")

run("get_organization", conn.get_organization)

run("get_organization_detailed", conn.get_organization_detailed)

members = run("get_organization_members", conn.get_organization_members) or []

run("list_organization_members", conn.list_organization_members, page_size=5)

dietitian_id = run("get_dietitian_id", conn.get_dietitian_id)

provider_id = dietitian_id or my_id or (members[0].get("id") if members else None)

if provider_id:
    run("get_provider", conn.get_provider, provider_id)
else:
    skip("get_provider", "no provider id")

groups = run("get_user_groups", conn.get_user_groups) or {}

group_list = groups.get("user_groups") or []

if group_list:
    run("get_user_group", conn.get_user_group, group_list[0]["id"])
else:
    skip("get_user_group", "no user groups")

new_group = run("create_user_group", conn.create_user_group, f"hc-smoke-{STAMP}")

if new_group and new_group.get("id"):
    run("update_user_group", conn.update_user_group, {"id": new_group["id"], "name": f"hc-smoke-{STAMP}-renamed"})
    run("delete_user_group", conn.delete_user_group, new_group["id"])

tags = run("get_tags", conn.get_tags) or []

new_tag = run("create_tag", conn.create_tag, f"hc-smoke-{STAMP}")

tag_id = (new_tag or {}).get("id")

if tag_id:
    run("update_tag", conn.update_tag, tag_id, f"hc-smoke-{STAMP}-renamed")

patients = run("list_patients", conn.list_patients, should_paginate=True, offset=0) or {}

patient_list = patients.get("users") or []

run("search_patients", conn.search_patients, keywords="test")

pid = run(
    "create_patient",
    conn.create_patient,
    {
        "first_name": "HcSmoke",
        "last_name": f"Test{STAMP}",
        "email": f"hc-smoke-{STAMP}@example.com",
        "skipped_email": True,
        "dont_send_welcome": True,
        **({"dietitian_id": provider_id} if provider_id else {}),
    },
)

if not pid and patient_list:
    pid = patient_list[0]["id"]

if pid:
    run("get_patient", conn.get_patient, pid)
    run("get_patient_json", conn.get_patient_json, pid)
    run("update_patient", conn.update_patient, {"id": pid, "legal_name": "Hc Smoke"})
    run("update_user", conn.update_user, {"id": pid, "gender": "Female"})
    run("get_patient_diagnoses", conn.get_patient_diagnoses, pid)
    run("get_patient_problems", conn.get_patient_problems, pid)
    run("get_patient_immunizations", conn.get_patient_immunizations, pid)
    run("get_patient_default_pharmacy", conn.get_patient_default_pharmacy, pid)
    run("get_patient_documents", conn.get_patient_documents, pid)
    run("get_patient_notes", conn.get_patient_notes, pid)
    if tag_id:
        run("bulk_apply_tags", conn.bulk_apply_tags, [tag_id], pid)
        run("remove_applied_tag", conn.remove_applied_tag, tag_id, pid)
else:
    for m in [
        "get_patient",
        "get_patient_json",
        "update_patient",
        "update_user",
        "get_patient_diagnoses",
        "get_patient_problems",
        "get_patient_immunizations",
        "get_patient_default_pharmacy",
        "get_patient_documents",
        "get_patient_notes",
    ]:
        skip(m, "no patient id")

if tag_id:
    run("delete_tag", conn.delete_tag, tag_id)

appt_types = run("get_appointment_types", conn.get_appointment_types, should_paginate=False) or []

appt_type_id = appt_types[0]["id"] if appt_types else None

if appt_type_id:
    run("get_appointment_type", conn.get_appointment_type, appt_type_id)
else:
    skip("get_appointment_type", "no appointment types")

appts = run("get_appointments", conn.get_appointments) or {}

appt_list = appts.get("appointments") or []

if appt_list:
    run("get_appointment", conn.get_appointment, appt_list[0]["id"])
else:
    skip("get_appointment", "no appointments")

run("get_appointment_setting", conn.get_appointment_setting)

run("get_availabilities", conn.get_availabilities, **({"provider_ids": [provider_id]} if provider_id else {}))

tomorrow = (date.today() + timedelta(days=1)).isoformat()

next_week = (date.today() + timedelta(days=8)).isoformat()

slot_list = []

if provider_id and appt_type_id:
    run(
        "get_days_available_for_range",
        conn.get_days_available_for_range,
        provider_id,
        appt_type_id,
        start_date=tomorrow,
        end_date=next_week,
        timezone="America/New_York",
    )
    available_slots = (
        run(
            "get_available_slots_for_range",
            conn.get_available_slots_for_range,
            provider_id,
            tomorrow,
            next_week,
            appt_type_id=appt_type_id,
            timezone="America/New_York",
        )
        or {}
    )
    slot_list = available_slots.get("available_slots_for_range") or []
    if slot_list:
        first_slot = slot_list[0]
        run(
            "get_appointment_booking_warnings",
            conn.get_appointment_booking_warnings,
            appointment_type_id=appt_type_id,
            provider_id=provider_id,
            date=first_slot.get("date") or tomorrow,
            time=first_slot.get("start") or first_slot.get("time"),
            timezone="America/New_York",
        )
    else:
        skip("get_appointment_booking_warnings", "no real vendor availability slot")
else:
    for m in ["get_days_available_for_range", "get_available_slots_for_range", "get_appointment_booking_warnings"]:
        skip(m, "no provider/appointment type")

if pid and appt_type_id and provider_id and slot_list:
    appt = run(
        "create_appointment",
        conn.create_appointment,
        {
            "appointment_type_id": appt_type_id,
            "contact_type": "Healthie Video Call",
            "datetime": f"{tomorrow} 10:00:00 -0400",
            "user_id": pid,
            "other_party_id": provider_id,
        },
    )
    if appt and appt.get("id"):
        run("update_appointment", conn.update_appointment, {"id": appt["id"], "pm_status": "Confirmed"})
        run("get_patient_encounter", conn.get_patient_encounter, appointment_id=appt["id"])
        run("delete_appointment", conn.delete_appointment, appt["id"])
else:
    skip("create_appointment", "missing patient/type/provider or vendor availability slot")

run("get_billing_items", conn.get_billing_items)

run("get_invoices", conn.get_invoices)

run("get_offerings", conn.get_offerings)

run("get_cms1500s", conn.get_cms1500s)

run("get_super_bills", conn.get_super_bills)

run("get_insurance_plans", conn.get_insurance_plans, keywords="aetna")

run("get_insurance_payments", conn.get_insurance_payments, first=5)

forms = run("get_forms", conn.get_forms) or []

if forms:
    run("get_form", conn.get_form, forms[0]["id"])
    run("get_form_answer_groups", conn.get_form_answer_groups, form_id=forms[0]["id"])
else:
    skip("get_form", "no forms")

new_form = run("create_form", conn.create_form, f"hc-smoke-form-{STAMP}")

if new_form and new_form.get("id"):
    run("update_form", conn.update_form, new_form["id"], name=f"hc-smoke-form-{STAMP}-renamed")
    run("delete_form", conn.delete_form, new_form["id"])

run("get_documents", conn.get_documents)

run("get_form_completion_requests", conn.get_form_completion_requests, user_id=pid)

convos = run("get_conversation_memberships", conn.get_conversation_memberships) or {}

convo_list = convos.get("conversation_memberships") or []

convo_id = None

for cm in convo_list:
    convo = cm.get("convo") or {}
    if convo.get("id"):
        convo_id = convo["id"]
        break

if convo_id:
    run("get_conversation", conn.get_conversation, convo_id)
else:
    skip("get_conversation", "no conversations")

run("get_sent_faxes", conn.get_sent_faxes)

run("get_received_faxes", conn.get_received_faxes)

run("get_entries", conn.get_entries, client_id=pid)

run("get_metric_entries", conn.get_metric_entries, client_id=pid)

if pid:
    me_entry = run("create_metric_entry", conn.create_metric_entry, pid, "Weight", "150")
    if me_entry and me_entry.get("id"):
        run("delete_entry", conn.delete_entry, me_entry["id"])

run("get_goals", conn.get_goals, user_id=pid)

if pid:
    goal = run("create_goal", conn.create_goal, {"name": f"hc-smoke-goal-{STAMP}", "user_id": pid, "repeat": "Once"})
    if goal and goal.get("id"):
        run("update_goal", conn.update_goal, {"id": goal["id"], "name": f"hc-smoke-goal-{STAMP}-renamed"})
        run("delete_goal", conn.delete_goal, goal["id"])

run("get_tasks", conn.get_tasks)

task = run(
    "create_task", conn.create_task, {"content": f"hc-smoke-task-{STAMP}", **({"client_id": pid} if pid else {})}
)

if task and task.get("id"):
    run("update_task", conn.update_task, {"id": task["id"], "content": f"hc-smoke-task-{STAMP}-renamed"})
    run("get_task", conn.get_task, task["id"])
    run("delete_task", conn.delete_task, task["id"])

run("mark_tasks_as_seen", conn.mark_tasks_as_seen)

run("get_care_plans", conn.get_care_plans, patient_id=pid)

run("get_programs", conn.get_programs)

run("get_onboarding_flows", conn.get_onboarding_flows)

run("get_available_item_types", conn.get_available_item_types)

run("get_episodes_of_care", conn.get_episodes_of_care, first=5, patient_id=pid)

if pid:
    run("get_medications", conn.get_medications, pid)
    med = run("create_medication", conn.create_medication, {"user_id": pid, "name": "hc-smoke-med", "active": True})
    if med and med.get("id"):
        run(
            "update_medication",
            conn.update_medication,
            {"id": med["id"], "user_id": pid, "name": "hc-smoke-med-renamed"},
        )
        run("delete_medication", conn.delete_medication, med["id"])
else:
    skip("get_medications", "no patient id")

run("get_lab_orders", conn.get_lab_orders, client_id=pid)

run("search_pharmacies", conn.search_pharmacies, state="NY", city="New York")

if pid and not patient_list or (pid and patient_list and pid not in [p.get("id") for p in patient_list]):
    run("update_patient (archive smoke patient)", conn.update_patient, {"id": pid, "active": False})

lines = [
    "# Healthie Live Test Report",
    "",
    f"Mode: `{MODE}` | Endpoint: `{conn._api_url}`",
    "",
    "| Method | Status |",
    "| --- | --- |",
]

for e in results:
    lines.append(f"| {e['method']} | {e['status']} |")

lines.append("")

for e in results:
    lines.append(f"## {e['method']}")
    lines.append(f"- **status:** {e['status']}")
    lines.append(f"- **args:** `{e['args']}`")
    lines.append("")
    lines.append("```json")
    lines.append(e["response"] if isinstance(e["response"], str) else json.dumps(e["response"], indent=2))
    lines.append("```")
    lines.append("")

REPORT_MD.write_text("\n".join(lines))

ok = sum(1 for e in results if e["status"] == "OK")

print(f"\n{ok}/{len(results)} OK — reports written to {REPORT_JSON} and {REPORT_MD}", flush=True)

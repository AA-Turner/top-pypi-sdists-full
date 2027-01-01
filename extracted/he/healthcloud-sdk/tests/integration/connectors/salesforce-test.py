"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import config_value, sdk_client, should_skip
except ImportError:
    from _runner import config_value, sdk_client, should_skip

if should_skip("salesforce"):
    raise SystemExit(0)
conn = sdk_client("salesforce")
connector = conn

import json
import os
import traceback
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import requests

CLIENT_ID = config_value("SALESFORCE_CLIENT_ID", "SFAPIKey")

CLIENT_SECRET = config_value("SALESFORCE_CLIENT_SECRET", "SFAPISecret")

USERNAME = config_value("SALESFORCE_USERNAME", "SFAPIEmail")

PASSWORD = config_value("SALESFORCE_PASSWORD", "SFAPIPass")

LOGIN_URL = config_value("SALESFORCE_LOGIN_URL", "SFAPIUrl")

ENVIRONMENT = os.environ.get("SALESFORCE_ENVIRONMENT", "dev")

MODE = os.environ.get("SALESFORCE_MODE", "live")

if not all((CLIENT_ID, CLIENT_SECRET, USERNAME, PASSWORD)):
    print("Salesforce credentials are missing from environment/info.txt.", flush=True)
    raise SystemExit(1)

REPORT_JSON = Path(__file__).resolve().parent / "salesforce_live_test_report.json"

REPORT_MD = Path(__file__).resolve().parent / "salesforce_live_test_report.md"

results: list[dict] = []

created: dict[str, str] = {}

tag = f"hc-live-{uuid.uuid4().hex[:10]}"

tenant_id = tag.replace("-", "")

email = f"{tag}@example.invalid"

phone = "+1555" + str(int(uuid.uuid4().int % 10_000_000)).zfill(7)

call_started = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S.000+0000")


def _compact(value: object, limit: int = 1400) -> str:
    text = value if isinstance(value, str) else json.dumps(value, default=str)
    return text[:limit] + ("... [truncated]" if len(text) > limit else "")


def run(name: str, function, *args, **kwargs):
    entry = {"method": name, "args": _compact({"args": args, "kwargs": kwargs}, 350)}
    try:
        result = function(*args, **kwargs)
        entry.update(status="OK", response=_compact(result))
        print(f"OK    {name}", flush=True)
        return result
    except requests.HTTPError as error:
        response = error.response
        entry.update(
            status=f"HTTP {getattr(response, 'status_code', '?')}", response=getattr(response, "text", "")[:1000]
        )
        print(f"ERR   {name} -> {entry['status']}", flush=True)
    except Exception as error:
        entry.update(status="EXCEPTION", response=f"{type(error).__name__}: {error}\n{traceback.format_exc()}")
        print(f"EXC   {name} -> {error}", flush=True)
    finally:
        results.append(entry)
        REPORT_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")
    return None


def skip(name: str, reason: str) -> None:
    results.append({"method": name, "args": "", "status": "SKIP", "response": reason})
    print(f"SKIP  {name} -> {reason}", flush=True)


def require(name: str) -> str | None:
    value = created.get(name)
    if not value:
        skip(name, "dependent create operation did not return an id")
    return value


def remember(name: str, result: object) -> str | None:
    if isinstance(result, dict) and result.get("id"):
        created[name] = str(result["id"])
        return created[name]
    return None


def cleanup() -> None:

    public_cleanup = (
        ("delete_event", "event_scheduled", connector.delete_event),
        ("delete_event", "event_available", connector.delete_event),
        ("delete_call_log", "call_log", connector.delete_call_log),
        ("delete_case", "case", connector.delete_case),
        ("delete_patient", "patient", connector.delete_patient),
        ("delete_segment", "segment", connector.delete_segment),
        ("delete_campaign", "campaign", connector.delete_campaign),
        ("delete_account", "account", connector.delete_account),
    )
    for method, key, function in public_cleanup:
        record_id = created.get(key)
        if record_id:
            run(f"cleanup {method}", function, record_id)

    for key in ("generic_contact", "contact"):
        record_id = created.get(key)
        if record_id:
            run(f"cleanup internal delete Contact ({key})", connector._delete_record, "Contact", record_id)


try:
    run("query", connector.query, "SELECT Id, Name FROM Account LIMIT 1")
    run("describe", connector.describe, "Account")
    generic_contact = run(
        "create",
        connector.create,
        "Contact",
        {
            "LastName": f"Generic {tag}",
            "Email": f"generic-{email}",
            "Environment__c": ENVIRONMENT,
        },
    )
    remember("generic_contact", generic_contact)
    generic_contact_id = require("generic_contact")
    if generic_contact_id:
        run("get", connector.get, "Contact", generic_contact_id)
        run("update", connector.update, "Contact", generic_contact_id, {"FirstName": "Updated"})

    account = run(
        "create_account",
        connector.create_account,
        {
            "name": f"HC Live Account {tag}",
            "tenant_id": tenant_id,
            "is_active": False,
            "address": {"city": "Belgrade", "country_code": "RS"},
        },
    )
    remember("account", account)
    account_id = require("account")
    if account_id:
        run("get_account", connector.get_account, account_id)
        run("get_account_by_tenant", connector.get_account_by_tenant, tenant_id)
        run("get_healthcare_org_id_by_tenant", connector.get_healthcare_org_id_by_tenant, tenant_id)
        run("get", connector.get, "Account", account_id)
        run("update", connector.update, "Account", account_id, {"Name": f"HC Live Account Updated {tag}"})
        run(
            "update_account",
            connector.update_account,
            {
                "id": account_id,
                "tenant_id": tenant_id,
                "name": f"HC Live Account Updated {tag}",
                "is_active": False,
            },
        )
        run(
            "update_account_assets",
            connector.update_account_assets,
            account_id,
            {"PrimeryColor": "#112233", "LogoURL": "https://example.invalid/logo.png"},
        )
        run("set_account_senaite_id", connector.set_account_senaite_id, account_id, f"SEN-{tag}")
    run("list_accounts", connector.list_accounts)

    if account_id:
        campaign = run(
            "create_campaign",
            connector.create_campaign,
            {
                "name": f"HC Live Campaign {tag}",
                "healthcare_organization": account_id,
            },
        )
        remember("campaign", campaign)
    campaign_id = require("campaign")
    if campaign_id:
        run("get_campaign", connector.get_campaign, campaign_id)
        run(
            "update_campaign",
            connector.update_campaign,
            {
                "id": campaign_id,
                "name": f"HC Live Campaign Updated {tag}",
                "healthcare_organization": account_id,
            },
        )
        segment = run(
            "create_segment",
            connector.create_segment,
            {
                "name": f"HC Live Segment {tag}",
                "campaign": campaign_id,
                "filters": {"IncludeFilters": {"Gender": ["Female"]}},
            },
        )
        remember("segment", segment)
    run("list_campaigns", connector.list_campaigns)
    segment_id = require("segment")
    if segment_id:
        run("get_segment", connector.get_segment, segment_id)
        run(
            "update_segment",
            connector.update_segment,
            {
                "id": segment_id,
                "name": f"HC Live Segment Updated {tag}",
                "campaign": campaign_id,
                "filters": {"IncludeFilters": {}},
            },
        )
    run("list_segments", connector.list_segments)

    contact = run(
        "create_contact",
        connector.create_contact,
        {
            "first_name": "HC",
            "last_name": f"Live {tag}",
            "email": email,
            "phone": phone,
            "gender_identity": "Not Listed",
        },
    )
    remember("contact", contact)
    contact_id = require("contact")
    if contact_id:
        run("get_contact", connector.get_contact, email=email)
    if account_id and contact_id:
        patient = run(
            "create_patient",
            connector.create_patient,
            {
                "contact": contact_id,
                "healthcare_organization": account_id,
                "phone": phone,
                "email": email,
                "ehr_id": tag,
                "summary": "Salesforce connector live test",
            },
        )
        remember("patient", patient)
    patient_id = require("patient")
    if patient_id:
        run("get_patient", connector.get_patient, patient_id)
        run("get_patient_by_email", connector.get_patient_by_email, email, account_id)
        run("get_patient_by_phone", connector.get_patient_by_phone, phone)
        run(
            "update_patient",
            connector.update_patient,
            {
                "id": patient_id,
                "contact": contact_id,
                "healthcare_organization": account_id,
                "phone": phone,
                "email": email,
                "ehr_id": f"{tag}-updated",
            },
        )
    run("list_patients", connector.list_patients)

    if account_id and contact_id:
        run(
            "build_case_description",
            connector.build_case_description,
            {
                "subject": f"HC live test {tag}",
                "tenant_id": tenant_id,
                "description": "Full Salesforce connector live test",
            },
        )
        case = run(
            "create_case",
            connector.create_case,
            {
                "subject": f"HC live test {tag}",
                "tenant_id": tenant_id,
                "contact_id": contact_id,
                "supplied_email": email,
                "description": "Full Salesforce connector live test",
            },
        )
        remember("case", case)
    case_id = require("case")
    if case_id:
        run("get_case", connector.get_case, case_id)
    run("list_cases", connector.list_cases)

    if campaign_id:
        call_log = run(
            "create_call_log",
            connector.create_call_log,
            {
                "vendor": "ElevenLabs",
                "status": "Complete",
                "type": "Outbound",
                "started": call_started,
                "caller": phone,
                "called": "+13102436556",
                "call_type": "Voice",
                "campaign": campaign_id,
                "patient_engagement_segment": segment_id,
            },
        )
        remember("call_log", call_log)
    call_log_id = require("call_log")
    if call_log_id:
        run("get_call_log", connector.get_call_log, call_log_id)
        run(
            "update_call_log",
            connector.update_call_log,
            {
                "id": call_log_id,
                "vendor": "ElevenLabs",
                "status": "Unanswered",
                "type": "Outbound",
                "started": call_started,
                "caller": phone,
                "called": "+13102436556",
                "call_type": "Voice",
                "campaign": campaign_id,
                "patient_engagement_segment": segment_id,
            },
        )
    run("list_call_logs", connector.list_call_logs)

    start = datetime.now(UTC) + timedelta(days=3)
    end = start + timedelta(minutes=30)
    event_available = run(
        "create_event",
        connector.create_event,
        {
            "subject": f"HC available slot {tag}",
            "start_date_time": start.isoformat(),
            "end_date_time": end.isoformat(),
            "campaign": campaign_id,
        },
    )
    remember("event_available", event_available)
    event_scheduled = run(
        "create_event",
        connector.create_event,
        {
            "subject": f"HC scheduled slot {tag}",
            "start_date_time": (start + timedelta(hours=1)).isoformat(),
            "end_date_time": (end + timedelta(hours=1)).isoformat(),
            "campaign": campaign_id,
        },
    )
    remember("event_scheduled", event_scheduled)
    event_available_id = require("event_available")
    event_scheduled_id = require("event_scheduled")
    if event_available_id:
        run("get_event", connector.get_event, event_available_id)
    if event_scheduled_id and patient_id:
        run("schedule_event", connector.schedule_event, event_scheduled_id, patient_id)
        run("get_event (scheduled)", connector.get_event, event_scheduled_id)
    run("list_events", connector.list_events)
    run("get_available_slots", connector.get_available_slots)
    run("get_not_scheduled_events", connector.get_not_scheduled_events)
    run("get_configuration", connector.get_configuration)
finally:
    cleanup()

ok = sum(item["status"] == "OK" for item in results)

skipped = sum(item["status"] == "SKIP" for item in results)

lines = [
    "# Salesforce Full Live Test Report",
    "",
    f"- Run at: {datetime.now(UTC).isoformat()}",
    f"- Environment: {ENVIRONMENT}",
    f"- Test tag: {tag}",
    f"- Result: {ok}/{len(results)} OK, {skipped} skipped",
    "- Created records are removed during cleanup.",
    "",
    "| Method | Status |",
    "| --- | --- |",
]

lines.extend(f"| {item['method']} | {item['status']} |" for item in results)

REPORT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

print(f"\nDONE: {ok}/{len(results)} OK, {skipped} skipped - reports written to {REPORT_JSON} and {REPORT_MD}")

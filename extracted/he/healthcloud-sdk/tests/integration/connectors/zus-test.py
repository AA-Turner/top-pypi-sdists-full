"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import config_value, sdk_client, should_skip
except ImportError:
    from _runner import config_value, sdk_client, should_skip

if should_skip("zus"):
    raise SystemExit(0)
conn = sdk_client("zus")
connector = conn

import json
import os
import sys
import traceback
import uuid
from pathlib import Path

import requests

for _verb in ("get", "post", "put", "delete"):
    _orig = getattr(requests, _verb)

    def _mk(f):
        def wrapper(*a, **k):
            k.setdefault("timeout", 60)
            return f(*a, **k)

        return wrapper

    setattr(requests, _verb, _mk(_orig))

CLIENT_ID = config_value("ZUS_CLIENT_ID", "ZusClientID")

CLIENT_SECRET = config_value("ZUS_CLIENT_SECRET", "ZusClientSecret")

MODE = os.environ.get("ZUS_MODE", "sandbox")

ACCOUNT_ID = config_value("ZUS_ACCOUNT_ID", "ZusAccountID")

SUBJECT_TOKEN = os.environ.get("ZUS_SUBJECT_TOKEN") or None

PRACTICE_ID = os.environ.get("ZUS_PRACTICE_ID", "1959418")

if not (CLIENT_ID and CLIENT_SECRET):
    print("ZUS_CLIENT_ID and ZUS_CLIENT_SECRET must be set (use SANDBOX credentials).", flush=True)
    sys.exit(1)

results = []

ctx = {}

REPORT_JSON = Path("zus_live_test_report.json")

REPORT_MD = Path("zus_live_test_report.md")


def _truncate(obj, limit=2000):
    text = json.dumps(obj, default=str) if not isinstance(obj, str) else obj
    return text[:limit] + ("... [truncated]" if len(text) > limit else "")


def run(name, fn, *args, **kwargs):
    entry = {"method": name, "args": _truncate({"args": args, "kwargs": kwargs}, 300)}
    try:
        out = fn(*args, **kwargs)
        entry["status"] = "OK"
        entry["response"] = _truncate(out)
        results.append(entry)
        print(f"OK    {name}", flush=True)
        return out
    except requests.HTTPError as e:
        body = ""
        try:
            body = e.response.text[:600]
        except Exception:
            pass
        entry["status"] = f"HTTP {getattr(e.response, 'status_code', '?')}"
        entry["response"] = body
        results.append(entry)
        print(f"ERR   {name} -> {entry['status']}", flush=True)
    except Exception as e:
        entry["status"] = "EXCEPTION"
        entry["response"] = f"{type(e).__name__}: {e}\n{traceback.format_exc()}"
        results.append(entry)
        print(f"EXC   {name} -> {e}", flush=True)
    finally:
        REPORT_JSON.write_text(json.dumps(results, indent=2))
    return None


def _skip(name, reason):
    results.append(
        {
            "method": name,
            "args": "",
            "status": "SKIPPED",
            "response": reason,
        }
    )
    REPORT_JSON.write_text(json.dumps(results, indent=2))
    print(f"SKIP  {name} -> {reason}", flush=True)


def _mask_token(tok):
    if not tok:
        return tok
    return f"<token len={len(tok)} prefix={tok[:8]}…>"


run("build_athena_identifier_system", conn.build_athena_identifier_system, PRACTICE_ID)

token = run("get_general_access_and_refresh_tokens", lambda: _mask_token(conn.get_general_access_and_refresh_tokens()))

if SUBJECT_TOKEN:
    run("get_access_and_refresh_tokens (token exchange)", lambda: _mask_token(conn.get_access_and_refresh_tokens()))
else:
    _skip(
        "get_access_and_refresh_tokens (token exchange)",
        "ZUS_SUBJECT_TOKEN not set; patient token exchange requires a valid id_token",
    )

run("patient_exists (nonexistent -> False)", conn.patient_exists, str(uuid.uuid4()))

ATHENA_PATIENT_ID = "948882"

smoke = {
    "first_name": "Repl",
    "last_name": "Smoketest",
    "birth_date": "1990-01-15",
    "gender": "male",
    "phone": "+16172001234",
    "email": "smoke-test@healthcloud.test",
    "address": {"street": "123 Main St", "city": "Boston", "state": "MA", "postal_code": "02110"},
}

patient_id = run(
    "create_patient", conn.create_patient, smoke, athena_patient_id=ATHENA_PATIENT_ID, athena_practice_id=PRACTICE_ID
)

ctx["patient_id"] = patient_id

print(f"--- patient_id = {patient_id}", flush=True)

if patient_id:
    run("patient_exists (created patient)", conn.patient_exists, patient_id)

run(
    "search_patient", conn.search_patient, smoke["first_name"], smoke["last_name"], smoke["birth_date"], smoke["gender"]
)

run("search_patient_by_athena_id", conn.search_patient_by_athena_id, ATHENA_PATIENT_ID, PRACTICE_ID)

run("search_patient (no match -> None)", conn.search_patient, "Nonexistent", "Nobody", "1900-01-01", "female")

CCDA = f"""<?xml version="1.0" encoding="UTF-8"?>
<ClinicalDocument xmlns="urn:hl7-org:v3">
  <realmCode code="US"/>
  <typeId root="2.16.840.1.113883.1.3" extension="POCD_HD000040"/>
  <templateId root="2.16.840.1.113883.10.20.22.1.1"/>
  <id root="{uuid.uuid4()}"/>
  <code code="34133-9" codeSystem="2.16.840.1.113883.6.1"
        displayName="Summarization of Episode Note"/>
  <title>Smoke Test CCD</title>
  <effectiveTime value="20260713000000"/>
  <confidentialityCode code="N" codeSystem="2.16.840.1.113883.5.25"/>
  <languageCode code="en-US"/>
  <recordTarget>
    <patientRole>
      <id root="2.16.840.1.113883.3.564.{PRACTICE_ID}"
          extension="{ATHENA_PATIENT_ID}"/>
      <patient>
        <name><given>Repl</given><family>Smoketest</family></name>
        <administrativeGenderCode code="M"
            codeSystem="2.16.840.1.113883.5.1"/>
        <birthTime value="19900115"/>
      </patient>
    </patientRole>
  </recordTarget>
  <component><structuredBody/></component>
</ClinicalDocument>"""

run("upload_ccd", conn.upload_ccd, CCDA, patient_id)

run("upload_ccd (empty -> None)", conn.upload_ccd, "")

lines = [
    "# Zus Live Test Report",
    "",
    f"Mode: `{MODE}` | Practice OID suffix: `{PRACTICE_ID}` | "
    f"Subject token provided: `{'yes' if SUBJECT_TOKEN else 'no'}`",
    "",
    "Note: ZusConnector methods are faithful to the C# in swallowing "
    "their own errors (returning None/False), so check each response "
    "value — a null response means the underlying API call failed.",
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

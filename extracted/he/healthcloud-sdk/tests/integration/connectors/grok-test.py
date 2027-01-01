"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import config_value, sdk_client, should_skip
except ImportError:
    from _runner import config_value, sdk_client, should_skip

if should_skip("grok"):
    raise SystemExit(0)
conn = sdk_client("grok")
connector = conn

import json
import os
import sys
import traceback
import xml.etree.ElementTree as ET
from pathlib import Path

import requests

for _verb in ("get", "post", "put", "delete"):
    _orig = getattr(requests, _verb)

    def _mk(f):
        def wrapper(*a, **k):
            k.setdefault("timeout", 120)
            return f(*a, **k)

        return wrapper

    setattr(requests, _verb, _mk(_orig))

API_KEY = config_value("GROK_API_KEY", "GrokAPIKey")

API_URL = config_value("GROK_API_URL", "GrokAPIURL", "https://api.x.ai")

MODEL = os.environ.get("GROK_MODEL", "")

if not API_KEY:
    print(
        "GROK_API_KEY must be set (xAI API key). GROK_API_URL is optional and defaults to https://api.x.ai.", flush=True
    )
    sys.exit(1)

REPORT_JSON = Path(__file__).resolve().parent / "grok_live_test_report.json"

REPORT_MD = Path(__file__).resolve().parent / "grok_live_test_report.md"

results = []

_already_ok = set()

if os.environ.get("GROK_RESUME") == "1" and REPORT_JSON.exists():
    try:
        results = [e for e in json.loads(REPORT_JSON.read_text()) if e.get("status") == "OK"]
        _already_ok = {e["method"] for e in results}
        if _already_ok:
            print(f"Resuming: skipping {len(_already_ok)} already-OK method(s)", flush=True)
    except Exception:
        results = []

_MODEL_KW = {"model": MODEL} if MODEL else {}

_ONLY = [s.strip() for s in os.environ.get("GROK_LIVE_ONLY", "").split(",") if s.strip()]


def _truncate(obj, limit=1500):
    text = json.dumps(obj, default=str) if not isinstance(obj, str) else obj
    return text[:limit] + ("... [truncated]" if len(text) > limit else "")


def run(name, fn, *args, **kwargs):
    if name in _already_ok:
        print(f"SKIP  {name} (already OK in existing report)", flush=True)
        return None
    if _ONLY and not any(s in name for s in _ONLY):
        print(f"SKIP  {name} (not in GROK_LIVE_ONLY)", flush=True)
        return None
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


CCDA_SNIPPET = (
    "<ClinicalDocument><recordTarget><patientRole><patient>"
    "<name><given>Jane</given><family>Doe</family></name>"
    "</patient></patientRole></recordTarget></ClinicalDocument>"
)

FHIR_BUNDLE = json.dumps(
    {
        "resourceType": "Bundle",
        "type": "collection",
        "entry": [
            {
                "resource": {
                    "resourceType": "Patient",
                    "id": "p1",
                    "name": [{"given": ["Jane"], "family": "Doe"}],
                    "gender": "female",
                }
            },
            {
                "resource": {
                    "resourceType": "Condition",
                    "id": "c1",
                    "code": {"text": "Knee pain"},
                    "subject": {"reference": "Patient/p1"},
                }
            },
        ],
    }
)

CONVERSATION = (
    "USER: I fell yesterday and my left knee hurts when I walk. "
    "No fever or chills.\n"
    "AI: How severe is the pain on a scale of 1 to 10?\n"
    "USER: About a 6, and it is a bit swollen."
)

SCREENING_TRANSCRIPT = (
    "Date of encounter: 2026-07-13\n"
    "Type of screening: depression\n"
    "Q: Little interest or pleasure in doing things? A: Several days\n"
    "Q: Feeling down, depressed, or hopeless? A: Not at all\n"
    "PHQ-9 score: 3"
)

ENCOUNTER_REASONS = json.dumps(
    [
        {"encounterreasonid": "101", "name": "Knee pain", "lateralityflag": "Y"},
        {"encounterreasonid": "102", "name": "Headache"},
    ]
)

REFERENCE_TEMPLATES = json.dumps(
    [
        {"templateid": 1602, "name": "Knee injury"},
        {"templateid": 1603, "name": "Migraine"},
    ]
)

HEALTH_SERVICES = json.dumps(
    [
        {"id": "91d9fb2d10664cecb9ae057265c52e33", "name": "Knee Pain Visit"},
        {"id": "5b2f1c7e9a884d21b7f3e6a0c4d5e6f7", "name": "Oral Herpes"},
    ]
)

PATIENT_DATA = json.dumps(
    {
        "patient": {"name": "Jane Doe", "age": 44},
        "conditions": ["knee pain"],
        "medications": ["ibuprofen"],
    }
)

run(
    "get_umls_codes",
    conn.get_umls_codes,
    "Return the UMLS CUI codes for: knee pain. Respond with codes only.",
    **_MODEL_KW,
)

run("convert_ccda_to_fhir", conn.convert_ccda_to_fhir, CCDA_SNIPPET, **_MODEL_KW)

run("convert_fhir_to_ccda", conn.convert_fhir_to_ccda, FHIR_BUNDLE, "19820504", **_MODEL_KW)

run("general_grok_request", conn.general_grok_request, "Reply with exactly the word: pong", **_MODEL_KW)

CHUNKING_BUNDLE = json.dumps(
    {
        "resourceType": "Bundle",
        "type": "collection",
        "patient": "Jane Doe",
        "condition": "Knee pain",
    }
)


def convert_and_validate_chunked_ccda(content, **kwargs):
    output = conn.convert_fhir_to_ccda_with_chunking(content, **kwargs)
    root = ET.fromstring(output)
    if root.tag != "Root" or not list(root):
        raise ValueError("Chunked CCDA response contains no XML documents")
    return output


run("convert_fhir_to_ccda_with_chunking", convert_and_validate_chunked_ccda, CHUNKING_BUNDLE, **_MODEL_KW)

run("create_clinical_notes", conn.create_clinical_notes, CONVERSATION, **_MODEL_KW)

run(
    "choose_encounter_reasons_from_list",
    conn.choose_encounter_reasons_from_list,
    "I fell and my left knee hurts.",
    ENCOUNTER_REASONS,
    **_MODEL_KW,
)

run(
    "choose_templates_from_list",
    conn.choose_templates_from_list,
    "I've fell and hurt left knee and it hurts. I have no fever or chills.",
    REFERENCE_TEMPLATES,
    **_MODEL_KW,
)

run("create_hpi_summary", conn.create_hpi_summary, CONVERSATION, **_MODEL_KW)

run("create_screening_summary", conn.create_screening_summary, SCREENING_TRANSCRIPT, **_MODEL_KW)

run(
    "choose_health_service_from_list",
    conn.choose_health_service_from_list,
    "Painful left knee after a fall.",
    HEALTH_SERVICES,
    **_MODEL_KW,
)

run("create_ehr_summary (bullets)", conn.create_ehr_summary, PATIENT_DATA, False, max_tokens=300, **_MODEL_KW)

run("create_ehr_summary (kg ttl)", conn.create_ehr_summary, PATIENT_DATA, True, max_tokens=300, **_MODEL_KW)

lines = [
    "# Grok Live Test Report",
    "",
    f"API URL: `{API_URL}` | Model: `{MODEL or 'grok-3-latest (default)'}`",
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

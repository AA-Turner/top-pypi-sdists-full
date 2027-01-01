"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import config_value, sdk_client, should_skip
except ImportError:
    from _runner import config_value, sdk_client, should_skip

if should_skip("carequality"):
    raise SystemExit(0)
conn = sdk_client("carequality")
connector = conn

import json
import os
import sys
import traceback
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

INITIATOR_URL = config_value("CQ_INITIATOR_URL", "CareQualityInitiatorURL").strip()

API_KEY = config_value("CQ_API_KEY", "CareQualityAPIKey").strip()

if not INITIATOR_URL or not API_KEY:
    print(
        "SKIP: CQ_INITIATOR_URL and CQ_API_KEY environment variables are required.\n"
        "Set them before running this script:\n"
        "  export CQ_INITIATOR_URL=https://sandbox.qvera.example.com\n"
        "  export CQ_API_KEY=<your-api-key>",
        file=sys.stderr,
    )
    sys.exit(0)

MEMBER_ID = os.environ.get("CQ_MEMBER_ID", "SMOKE-TEST-001")

FIRST_NAME = os.environ.get("CQ_FIRST_NAME", "Jane")

LAST_NAME = os.environ.get("CQ_LAST_NAME", "Doe")

BIRTH_DATE = os.environ.get("CQ_BIRTH_DATE", "1990-01-01")

SEX = os.environ.get("CQ_SEX", "female")

results = []

ctx = {}

REPORT_JSON = Path(__file__).resolve().parent / "carequality_live_test_report.json"

REPORT_MD = Path(__file__).resolve().parent / "carequality_live_test_report.md"


def _truncate(obj, limit=1500):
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
        entry["status"] = f"ERR HTTP {getattr(e.response, 'status_code', '?')}"
        entry["response"] = body
        results.append(entry)
        print(f"ERR   {name} -> {entry['status']}", flush=True)
    except Exception as e:
        entry["status"] = "EXC"
        entry["response"] = f"{type(e).__name__}: {e}\n{traceback.format_exc()[:800]}"
        results.append(entry)
        print(f"EXC   {name} -> {e}", flush=True)
    finally:
        REPORT_JSON.write_text(json.dumps(results, indent=2))
    return None


print(f"--- CareQuality live test: initiator={INITIATOR_URL}", flush=True)

print(f"--- patient: member_id={MEMBER_ID} name={FIRST_NAME} {LAST_NAME}", flush=True)

matches = run(
    "discover_patient",
    conn.discover_patient,
    member_id=MEMBER_ID,
    first_name=FIRST_NAME,
    last_name=LAST_NAME,
    birth_date=BIRTH_DATE,
    sex=SEX,
)

if matches:
    ctx["matches"] = matches
    print(f"--- {len(matches)} patient match(es) found", flush=True)

    for i, match in enumerate(matches[:3]):
        patient_id = match.get("patient_id")
        home_community_id = match.get("home_community_id")
        assigning_authority = match.get("assigning_authority")
        print(f"--- match[{i}]: patient_id={patient_id} community={home_community_id}", flush=True)

        doc_meta = run(
            f"query_documents[match={i}]",
            conn.query_documents,
            patient_id=patient_id,
            home_community_id=home_community_id,
            assigning_authority=assigning_authority,
        )

        if doc_meta:
            ctx[f"doc_meta_match_{i}"] = doc_meta
            print(f"--- {len(doc_meta)} document(s) found for match[{i}]", flush=True)

            run(
                f"retrieve_documents[match={i}]",
                conn.retrieve_documents,
                documents=doc_meta[:5],
            )
        else:
            print(f"--- no documents for match[{i}]", flush=True)
            results.append(
                {
                    "method": f"retrieve_documents[match={i}]",
                    "args": "",
                    "status": "SKIPPED",
                    "response": "no documents returned by query_documents",
                }
            )
else:
    print("--- no patient matches found; skipping query/retrieve", flush=True)
    for op in ["query_documents[match=0]", "retrieve_documents[match=0]"]:
        results.append(
            {
                "method": op,
                "args": "",
                "status": "SKIPPED",
                "response": "no patient matches returned by discover_patient",
            }
        )

run(
    "import_patient_documents",
    conn.import_patient_documents,
    member_id=MEMBER_ID,
    first_name=FIRST_NAME,
    last_name=LAST_NAME,
    birth_date=BIRTH_DATE,
    sex=SEX,
)

REPORT_JSON.write_text(json.dumps(results, indent=2))

ok = sum(1 for r in results if r["status"] == "OK")

err = sum(1 for r in results if r["status"].startswith("ERR"))

exc = sum(1 for r in results if r["status"] == "EXC")

skipped = sum(1 for r in results if r["status"] == "SKIPPED")

total = len(results)

md_lines = [
    "# CareQuality Live Test Report",
    "",
    f"**Initiator URL:** {INITIATOR_URL}",
    f"**Patient:** member_id={MEMBER_ID}, name={FIRST_NAME} {LAST_NAME}, dob={BIRTH_DATE}",
    "",
    f"**Summary:** {ok} OK / {err} ERR / {exc} EXC / {skipped} SKIPPED out of {total} operations",
    "",
    "| Operation | Status | Response (truncated) |",
    "|-----------|--------|----------------------|",
]

for r in results:
    resp = str(r.get("response", "")).replace("|", "\\|").replace("\n", " ")[:200]
    md_lines.append(f"| {r['method']} | {r['status']} | {resp} |")

REPORT_MD.write_text("\n".join(md_lines) + "\n")

print(f"\nDONE: {ok}/{total} OK, {err} ERR, {exc} EXC, {skipped} SKIPPED", flush=True)

print(f"Reports: {REPORT_JSON} / {REPORT_MD}", flush=True)

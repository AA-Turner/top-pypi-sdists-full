"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import config_value, sdk_client, should_skip
except ImportError:
    from _runner import config_value, sdk_client, should_skip

if should_skip("junction"):
    raise SystemExit(0)
conn = sdk_client("junction")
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
            k.setdefault("timeout", 40)
            return f(*a, **k)

        return wrapper

    setattr(requests, _verb, _mk(_orig))

API_KEY = config_value("JUNCTION_API_KEY", "JunctionApiKey")

MODE = os.environ.get("JUNCTION_MODE", "sandbox")

USER_ID = os.environ.get("JUNCTION_USER_ID", "")

if not API_KEY:
    print(
        "JUNCTION_API_KEY must be set.\n"
        "SECURITY: Do NOT reuse the key from JunctionService.cs — it is compromised.\n"
        "Rotate it at https://app.tryvital.io and set a fresh key.",
        flush=True,
    )
    sys.exit(1)

results = []

ctx = {}

REPORT_JSON = Path(__file__).resolve().parent / "junction_live_test_report.json"

REPORT_MD = Path(__file__).resolve().parent / "junction_live_test_report.md"


def _truncate(obj, limit=1500):
    text = json.dumps(obj, default=str) if not isinstance(obj, str) else obj
    return text[:limit] + ("... [truncated]" if len(text) > limit else "")


def _skip(name, reason):
    entry = {"method": name, "args": "", "status": "SKIPPED", "response": reason}
    results.append(entry)
    REPORT_JSON.write_text(json.dumps(results, indent=2))
    print(f"SKIP  {name} — {reason}", flush=True)


def run(name, fn, *args, **kwargs):
    entry = {"method": name, "args": _truncate({"args": args, "kwargs": kwargs}, 300)}
    try:
        out = fn(*args, **kwargs)
        entry["status"] = "OK"
        entry["response"] = _truncate(out)
        results.append(entry)
        REPORT_JSON.write_text(json.dumps(results, indent=2))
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
        REPORT_JSON.write_text(json.dumps(results, indent=2))
        print(f"ERR   {name} -> {entry['status']}", flush=True)
    except Exception as e:
        entry["status"] = "EXCEPTION"
        entry["response"] = f"{type(e).__name__}: {e}"
        entry["traceback"] = traceback.format_exc()[:1200]
        results.append(entry)
        REPORT_JSON.write_text(json.dumps(results, indent=2))
        print(f"EXC   {name} -> {e}", flush=True)
    return None


tests_list = run("get_tests", conn.get_tests) or []

lab_test_id = tests_list[0].get("id") if tests_list else None

ctx["lab_test_id"] = lab_test_id

print(f"--- lab_test_id = {lab_test_id}  (found {len(tests_list)} tests)", flush=True)

run("get_tests (with collection_method filter)", conn.get_tests, collection_method="testkit")

orders_list = run("get_orders", conn.get_orders) or []

ctx["order_count"] = len(orders_list)

print(f"--- found {len(orders_list)} existing orders", flush=True)

if not USER_ID:
    _skip(
        "order_testkit",
        "JUNCTION_USER_ID not set; a valid Vital user_id is required to place an "
        "order. Create a user first at https://app.tryvital.io and set JUNCTION_USER_ID.",
    )
else:
    if not lab_test_id:
        _skip("order_testkit", "no lab_test_id available from get_tests; cannot place order")
    else:
        shipping = {
            "receiver_name": "Junction Test",
            "first_line": "123 Main St",
            "city": "Boston",
            "state": "MA",
            "zip": "02110",
            "country": "US",
            "phone_number": "6175550000",
        }
        order_result = run("order_testkit", conn.order_testkit, USER_ID, lab_test_id, shipping_details=shipping)
        if order_result and order_result.get("order"):
            ctx["order_id"] = order_result["order"].get("id")
            ctx["sample_id"] = order_result["order"].get("sample_id")
            print(f"--- order_id = {ctx.get('order_id')}", flush=True)

sample_id = ctx.get("sample_id") or os.environ.get("JUNCTION_SAMPLE_ID", "")

if not sample_id or not USER_ID:
    _skip(
        "register_testkit",
        "register_testkit requires a sample_id from a real dispatched order "
        "(the kit must have been physically sent and activated). "
        "Set JUNCTION_USER_ID and JUNCTION_SAMPLE_ID or run order_testkit first.",
    )
else:
    patient_details = {
        "first_name": "Junction",
        "last_name": "Test",
        "dob": "1990-01-15",
        "gender": "male",
        "email": "test@example.com",
        "phone_number": "6175550000",
    }
    patient_address = {
        "receiver_name": "Junction Test",
        "street": "123 Main St",
        "city": "Boston",
        "state": "MA",
        "zip": "02110",
        "country": "US",
    }
    run(
        "register_testkit",
        conn.register_testkit,
        USER_ID,
        sample_id,
        patient_details=patient_details,
        patient_address=patient_address,
    )

ok = sum(1 for r in results if r["status"] == "OK")

skipped = sum(1 for r in results if r["status"] == "SKIPPED")

errors = len(results) - ok - skipped

REPORT_JSON.write_text(json.dumps(results, indent=2))

md_lines = [
    "# Junction (Vital) Live Test Report",
    "",
    f"**Mode:** {MODE}  |  **Methods tested:** {len(results)}  |  "
    f"**OK:** {ok}  |  **SKIPPED:** {skipped}  |  **ERR/EXC:** {errors}",
    "",
    "| Method | Status | Response (truncated) |",
    "|--------|--------|----------------------|",
]

for r in results:
    resp = str(r.get("response", ""))[:200].replace("|", "\\|")
    md_lines.append(f"| `{r['method']}` | {r['status']} | {resp} |")

md_lines += [
    "",
    "## Context captured",
    "```json",
    json.dumps(ctx, indent=2),
    "```",
]

REPORT_MD.write_text("\n".join(md_lines))

print(f"\nDONE: {ok}/{len(results)} OK, {skipped} SKIPPED, {errors} ERR", flush=True)

print(f"Reports: {REPORT_JSON}  {REPORT_MD}", flush=True)

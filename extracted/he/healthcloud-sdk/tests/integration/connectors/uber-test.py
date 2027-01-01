"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import config_value, sdk_client, should_skip
except ImportError:
    from _runner import config_value, sdk_client, should_skip

if should_skip("uber"):
    raise SystemExit(0)
conn = sdk_client("uber")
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
            k.setdefault("timeout", 60)
            return f(*a, **k)

        return wrapper

    setattr(requests, _verb, _mk(_orig))

CLIENT_ID = config_value("UBER_CLIENT_ID", "UberClientId")

CLIENT_SECRET = config_value("UBER_CLIENT_SECRET", "UberClientSecret")

CUSTOMER_ID = config_value("UBER_CUSTOMER_ID", "UberCustomerId")

MODE = os.environ.get("UBER_MODE", "sandbox")

DROP_NAME = os.environ.get("UBER_DROPOFF_NAME", "Repl Smoketest")

DROP_PHONE = os.environ.get("UBER_DROPOFF_PHONE", "+13105550100")

DROP_STREET = os.environ.get("UBER_DROPOFF_STREET", "5900 Wilshire Blvd")

DROP_CITY = os.environ.get("UBER_DROPOFF_CITY", "Los Angeles")

DROP_STATE = os.environ.get("UBER_DROPOFF_STATE", "CA")

DROP_ZIP = os.environ.get("UBER_DROPOFF_ZIP", "90036")

if not (CLIENT_ID and CLIENT_SECRET and CUSTOMER_ID):
    print(
        "UBER_CLIENT_ID, UBER_CLIENT_SECRET and UBER_CUSTOMER_ID must be set "
        "(use a TEST customer so RoboCourier handles the delivery).",
        flush=True,
    )
    sys.exit(1)

BASE_URL = os.environ.get("UBER_BASE_URL", "").strip().rstrip("/")

if BASE_URL:
    conn._api_url = BASE_URL
    print(f"--- base url override: {BASE_URL}", flush=True)

results = []

ctx = {}

REPORT_JSON = Path(__file__).resolve().parent / "uber_live_test_report.json"

REPORT_MD = Path(__file__).resolve().parent / "uber_live_test_report.md"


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


PICKUP_ADDRESS = (
    '{"street_address":["841 s Cloverdale Avenue"],"city":"Los Angeles","state":"CA","zip_code":"90036","country":"US"}'
)

DROPOFF_ADDRESS = (
    '{"street_address":["' + DROP_STREET + '"],'
    '"city":"' + DROP_CITY + '","state":"' + DROP_STATE + '",'
    '"zip_code":"' + DROP_ZIP + '","country":"US"}'
)

run("create_quote", conn.create_quote, PICKUP_ADDRESS, DROPOFF_ADDRESS)

delivery = run(
    "create_delivery", conn.create_delivery, DROP_NAME, DROP_PHONE, DROP_STREET, DROP_ZIP, DROP_CITY, DROP_STATE
)

delivery_id = (delivery or {}).get("id")

ctx["delivery_id"] = delivery_id

print(f"--- delivery_id = {delivery_id}", flush=True)

if delivery_id:
    run("get_delivery", conn.get_delivery, delivery_id)
    run("update_delivery", conn.update_delivery, delivery_id, {"dropoff_notes": "smoke test — leave at door"})

run("get_deliveries", conn.get_deliveries, limit=5)

run("get_deliveries (status filter)", conn.get_deliveries, "pending", limit=5)

run("get_undelivered_orders", conn.get_undelivered_orders, limit=5)

if delivery_id:
    run("cancel_delivery", conn.cancel_delivery, delivery_id)
    run("get_delivery (after cancel)", conn.get_delivery, delivery_id)
else:
    print("skip  update/cancel/get_delivery (no delivery id)", flush=True)

run("find_stores", conn.find_stores, 34.0625, -118.3505)

lines = [
    "# Uber Live Test Report",
    "",
    f"Mode: `{MODE}` | Customer: `{CUSTOMER_ID[:8]}…` | Dropoff: `{DROP_STREET}, {DROP_CITY}, {DROP_STATE} {DROP_ZIP}`",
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

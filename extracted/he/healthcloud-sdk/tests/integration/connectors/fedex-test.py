"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import config_value, sdk_client, should_skip
except ImportError:
    from _runner import config_value, sdk_client, should_skip

if should_skip("fedex"):
    raise SystemExit(0)
conn = sdk_client("fedex")
connector = conn

import json
import os
import sys
import traceback
from pathlib import Path

import requests

CLIENT_ID = config_value("FEDEX_CLIENT_ID", "FedexClientID")

CLIENT_SECRET = config_value("FEDEX_CLIENT_SECRET", "FedexClientSecret")

ACCOUNT_NUMBER = config_value("FEDEX_ACCOUNT_NUMBER", "FedexAccountNumber")

if not (CLIENT_ID and CLIENT_SECRET and ACCOUNT_NUMBER):
    print(
        "SKIP: FedEx sandbox credentials not present (set FEDEX_CLIENT_ID, FEDEX_CLIENT_SECRET, FEDEX_ACCOUNT_NUMBER).",
        flush=True,
    )
    sys.exit(0)

for _verb in ("get", "post", "put", "delete"):
    _orig = getattr(requests, _verb)

    def _mk(f):
        def wrapper(*a, **k):
            k.setdefault("timeout", 40)
            return f(*a, **k)

        return wrapper

    setattr(requests, _verb, _mk(_orig))

TRACKING_NUMBER = os.environ.get("FEDEX_TRACKING_NUMBER", "122816215025810")

results = []

REPORT_JSON = Path("fedex_live_test_report.json")

REPORT_MD = Path("fedex_live_test_report.md")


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


run("track_shipment", conn.track_shipment, TRACKING_NUMBER)

run("create_shipment", conn.create_shipment, "Repl Smoketest", "6175551212", "1 Main St", "02110", "Boston", "MA")

lines = [
    "# FedEx Live Test Report",
    "",
    f"Tracking number: `{TRACKING_NUMBER}` | mode: `sandbox`",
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

print(f"\n{ok}/{len(results)} OK - reports written to {REPORT_JSON} and {REPORT_MD}", flush=True)

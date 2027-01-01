"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import config_value, sdk_client, should_skip
except ImportError:
    from _runner import config_value, sdk_client, should_skip

if should_skip("twilio"):
    raise SystemExit(0)
conn = sdk_client("twilio")
connector = conn

import json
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

ACCOUNT_SID = config_value("TWILIO_ACCOUNT_SID", "TwilioAccountSid")

AUTH_TOKEN = config_value("TWILIO_AUTH_TOKEN", "TwilioAuthToken")

FROM = config_value("TWILIO_FROM_NUMBER", "TwilioFromPhoneNumber")

TO = "+15005550009"

MODE = "sandbox"

if not ACCOUNT_SID or not AUTH_TOKEN:
    print(
        "TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN must be set (use Twilio TEST credentials to avoid charges).",
        flush=True,
    )
    sys.exit(1)

results = []

REPORT_JSON = Path("twilio_live_test_report.json")

REPORT_MD = Path("twilio_live_test_report.md")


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


sent = run("send_sms", conn.send_sms, to=TO, body="HealthCloud Twilio smoke test")

sid = (sent or {}).get("sid")

if sid:
    run("get_message", conn.get_message, sid)
else:
    print("skip  get_message (no sid from send_sms)", flush=True)

run("list_messages", conn.list_messages, page_size=5)

lines = [
    "# Twilio Live Test Report",
    "",
    f"Mode: `{MODE}` | From: `{FROM}` | To: `{TO}`",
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

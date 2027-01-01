"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import config_value, sdk_client, should_skip
except ImportError:
    from _runner import config_value, sdk_client, should_skip

if should_skip("sendgrid"):
    raise SystemExit(0)
conn = sdk_client("sendgrid")
connector = conn

import json
import os
import traceback
from pathlib import Path

import requests

API_KEY = config_value("SENDGRID_API_KEY", "SendGridAPIKey")

FROM_EMAIL = config_value("SENDGRID_FROM_EMAIL", "SendGridFromEmail")

FROM_NAME = config_value("SENDGRID_FROM_NAME", "SendGridFromName")

TEST_TO = os.environ.get("SENDGRID_TEST_TO", "").strip()

TEMPLATE_ID = os.environ.get("SENDGRID_TEMPLATE_ID", "").strip()

REPORT_JSON = Path(__file__).resolve().parent / "sendgrid_live_test_report.json"

REPORT_MD = Path(__file__).resolve().parent / "sendgrid_live_test_report.md"

results: list[dict] = []


def record(method: str, status: str, response: object = "") -> None:
    results.append({"method": method, "status": status, "response": str(response)[:1200]})
    REPORT_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")


def run(method: str, fn, *args, **kwargs):
    try:
        value = fn(*args, **kwargs)
        record(method, "OK", json.dumps(value, default=str))
        print(f"OK    {method}", flush=True)
        return value
    except requests.HTTPError as exc:
        response = exc.response.text if exc.response is not None else str(exc)
        record(method, f"HTTP {getattr(exc.response, 'status_code', '?')}", response)
        print(f"ERR   {method} -> HTTP {getattr(exc.response, 'status_code', '?')}", flush=True)
    except Exception as exc:
        record(method, "EXCEPTION", f"{type(exc).__name__}: {exc}\n{traceback.format_exc()}")
        print(f"EXC   {method} -> {exc}", flush=True)
    return None


if not API_KEY or not FROM_EMAIL:
    for method in ("list_templates", "send_email"):
        record(method, "SKIPPED", "SendGrid credentials are missing from info.txt.")
else:
    connector = sdk_client("sendgrid")
    templates = run("list_templates", connector.list_templates)
    if not TEST_TO:
        record("send_email", "SKIPPED", "Set SENDGRID_TEST_TO to permit a sandbox test email.")
    else:
        run(
            "send_email",
            connector.send_email,
            TEST_TO,
            FROM_EMAIL,
            "HealthCloud SendGrid smoke test",
            "<p>HealthCloud SendGrid smoke test.</p>",
            "HealthCloud SendGrid smoke test.",
            FROM_NAME,
            template_id=TEMPLATE_ID or None,
            dynamic_template_data={} if TEMPLATE_ID else None,
        )

lines = ["# SendGrid Live Test Report", "", "| Method | Status | Response / reason |", "| --- | --- | --- |"]

for entry in results:
    lines.append(
        f"| {entry['method']} | {entry['status']} | {entry['response'].replace('|', '\\|').replace(chr(10), ' ')} |"
    )

REPORT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

print(f"{sum(item['status'] == 'OK' for item in results)}/{len(results)} OK - reports written to {REPORT_JSON.name}")

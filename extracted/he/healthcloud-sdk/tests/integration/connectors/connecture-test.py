"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import config_value, sdk_client, should_skip
except ImportError:
    from _runner import config_value, sdk_client, should_skip

if should_skip("connecture"):
    raise SystemExit(0)
conn = sdk_client("connecture")
connector = conn

import json
import os
import sys
import traceback
from datetime import date
from pathlib import Path

import requests

BASIC_TOKEN = config_value("CONNECTURE_BASIC_TOKEN", "ConnectureBasicToken")

CLIENT_KEY = config_value("CONNECTURE_CLIENT_KEY", "ConnectureClientKey")

CLIENT_SECRET = config_value("CONNECTURE_CLIENT_SECRET", "ConnectureClientSecret")

MODE = os.environ.get("CONNECTURE_MODE", "live")

if not (BASIC_TOKEN or (CLIENT_KEY and CLIENT_SECRET)):
    print(
        "SKIP: Connecture credentials not present "
        "(set CONNECTURE_BASIC_TOKEN, or CONNECTURE_CLIENT_KEY and "
        "CONNECTURE_CLIENT_SECRET).",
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

ZIP = os.environ.get("CONNECTURE_ZIP", "91377")

FIPS = os.environ.get("CONNECTURE_FIPS", "06111")

YEAR = date.today().year

EFFECTIVE_DATE = date.today().replace(day=1).isoformat()

results = []

REPORT_JSON = Path(__file__).resolve().parent / "connecture_live_test_report.json"

REPORT_MD = Path(__file__).resolve().parent / "connecture_live_test_report.md"


def skip(name, reason):
    entry = {"method": name, "args": "", "status": "SKIPPED", "response": reason}
    results.append(entry)
    REPORT_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"SKIP  {name} - {reason}", flush=True)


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


token = run("get_access_token", conn.get_access_token)

session_input = {
    "zip": ZIP,
    "fips": FIPS,
    "effective_date": EFFECTIVE_DATE,
    "profile": {
        "first_name": "Repl",
        "last_name": "Smoketest",
        "birthdate": "1950-01-01",
        "member_address": {"city": "Agoura Hills", "state": "CA", "zip": ZIP},
    },
}

created = run("create_session", conn.create_session, sessions=[session_input], token=token)

session_id = (created or [{}])[0].get("session_id") if created else None

if session_id:
    run("get_session", conn.get_session, session_id)
    run("update_session", conn.update_session, session_id, {**session_input, "health_status": 1})

    run("check_eligibility", conn.check_eligibility, session_id)

    run("plan_count", conn.plan_count, session_id, ZIP, FIPS, year=YEAR, effective_date=EFFECTIVE_DATE)
    plans = run("session_plans", conn.session_plans, session_id, ZIP, FIPS, year=YEAR)
    plan_id = None
    for family in ("medicare_plans", "medigap_plans", "commercial_plans", "ancillary_plans"):
        entries = (plans or {}).get(family) or []
        if entries and entries[0].get("id"):
            plan_id = entries[0]["id"]
            break
    if plan_id:
        run("session_plan_by_id", conn.session_plan_by_id, session_id, plan_id, ZIP, FIPS, token=token)
    else:
        print("SKIP  session_plan_by_id (no plan id from session_plans)", flush=True)
else:
    for method in (
        "get_session",
        "update_session",
        "check_eligibility",
        "plan_count",
        "session_plans",
        "session_plan_by_id",
    ):
        skip(method, "No session_id was returned by create_session.")

run("lookup_plans", conn.lookup_plans, ZIP, FIPS)

if os.environ.get("CONNECTURE_RUN_ENROLL") == "1" and session_id and plan_id:
    run(
        "enroll",
        conn.enroll,
        session_id,
        plan_id,
        enrollment={
            "enrollee": {
                "first_name": "Repl",
                "last_name": "Smoketest",
                "zip": ZIP,
                "county_fips": FIPS,
                "date_of_birth": "1950-01-01",
            }
        },
    )
else:
    skip("enroll", "Set CONNECTURE_RUN_ENROLL=1 and provide a valid session/plan to create an enrollment intent.")

lines = [
    "# Connecture Live Test Report",
    "",
    f"ZIP: `{ZIP}` | FIPS: `{FIPS}` | year: `{YEAR}` | mode: `{MODE}`",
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

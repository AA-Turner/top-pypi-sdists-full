"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import config_value, sdk_client, should_skip
except ImportError:
    from _runner import config_value, sdk_client, should_skip

if should_skip("cms"):
    raise SystemExit(0)
conn = sdk_client("cms")
connector = conn

import json
import sys
import traceback
from datetime import datetime
from pathlib import Path

import requests

API_KEY = config_value("CMS_API_KEY", "CMSAPIKey")

if not API_KEY:
    print("SKIP: CMS_API_KEY not set — skipping CMS live smoke test.", flush=True)
    sys.exit(0)

for _verb in ("get", "post", "put", "delete"):
    _orig = getattr(requests, _verb)

    def _mk(f):
        def wrapper(*a, **k):
            k.setdefault("timeout", 40)
            return f(*a, **k)

        return wrapper

    setattr(requests, _verb, _mk(_orig))

ZIP = "91377"

STATE = "CA"

YEAR = datetime.now().year

results = []

REPORT_JSON = Path("cms_live_test_report.json")

REPORT_MD = Path("cms_live_test_report.md")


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


county = run("get_county_fips", conn.get_county_fips, ZIP)

fips = (county or {}).get("fips") if isinstance(county, dict) else None

run("search_health_plans", conn.search_health_plans, state=STATE, zip_code=ZIP, year=YEAR, limit=5)

run(
    "search_health_plans_explicit_fips",
    conn.search_health_plans,
    state=STATE,
    zip_code=ZIP,
    county_fips=fips,
    year=YEAR,
    limit=5,
)

lines = [
    "# CMS Marketplace Live Test Report",
    "",
    f"Target ZIP: `{ZIP}` | State: `{STATE}` | Year: `{YEAR}`",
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

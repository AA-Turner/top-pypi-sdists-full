"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import sdk_client, should_skip
except ImportError:
    from _runner import sdk_client, should_skip

if should_skip("plaid"):
    raise SystemExit(0)
conn = sdk_client("plaid")
connector = conn

import json
import os
import sys
import time
import traceback
from pathlib import Path

import requests

for _verb in ("get", "post", "put", "delete"):
    _orig = getattr(requests, _verb)

    def _mk(f):
        def wrapper(*a, **k):
            k.setdefault("timeout", 45)
            return f(*a, **k)

        return wrapper

    setattr(requests, _verb, _mk(_orig))

CLIENT_ID = os.environ.get("PLAID_CLIENT_ID", "")

SECRET = os.environ.get("PLAID_SECRET", "")

TEMPLATE_ID = os.environ.get("PLAID_TEMPLATE_ID", "")

CLIENT_USER_ID = os.environ.get(
    "PLAID_CLIENT_USER_ID",
    f"smoke-test-{int(time.time())}@healthcloud.test",
)

MODE = os.environ.get("PLAID_MODE", "sandbox")

if not CLIENT_ID or not SECRET or not TEMPLATE_ID:
    print(
        "SKIP: PLAID_CLIENT_ID, PLAID_SECRET, and PLAID_TEMPLATE_ID must all be set.\n"
        "Run against Plaid sandbox credentials to avoid real identity checks.",
        flush=True,
    )
    sys.exit(0)

results = []

REPORT_JSON = Path(__file__).resolve().parent / "plaid_live_test_report.json"

REPORT_MD = Path(__file__).resolve().parent / "plaid_live_test_report.md"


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


created = run(
    "create_identity_verification",
    conn.create_identity_verification,
    CLIENT_USER_ID,
    email_address=CLIENT_USER_ID,
    phone_number="+13104023170",
    date_of_birth="1978-10-11",
    given_name="Smoke",
    family_name="Test",
    street="5520 Liverpool Ct",
    city="Oak Park",
    region="CA",
    postal_code="91377",
    country="US",
    is_shareable=True,
    gave_consent=True,
)

idv_id = (created or {}).get("id")

if idv_id:
    run("get_identity_verification", conn.get_identity_verification, idv_id)
else:
    print("skip  get_identity_verification (no id from create)", flush=True)

run(
    "list_identity_verifications",
    conn.list_identity_verifications,
    client_user_id=CLIENT_USER_ID,
)

lines = [
    "# Plaid Live Test Report",
    "",
    f"Mode: `{MODE}` | Template: `{TEMPLATE_ID}` | Client user: `{CLIENT_USER_ID}`",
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

print(
    f"\n{ok}/{len(results)} OK — reports written to {REPORT_JSON} and {REPORT_MD}",
    flush=True,
)

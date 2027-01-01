"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import config_value, sdk_client, should_skip
except ImportError:
    from _runner import config_value, sdk_client, should_skip

if should_skip("stedi"):
    raise SystemExit(0)
conn = sdk_client("stedi")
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

API_KEY = config_value("STEDI_API_KEY", "StediApiKey")

MODE = os.environ.get("STEDI_MODE", "sandbox")

TPSID = "00007"

NPI = "1999999984"

ORG_NAME = "ACME MEDICAL GROUP"

MEMBER_ID = "0000000000"

FIRST_NAME = "John"

LAST_NAME = "Doe"

DOB = "18800102"

if not API_KEY:
    print("STEDI_API_KEY must be set (use a Stedi TEST key + test payer).", flush=True)
    sys.exit(1)

TEST_MODE = MODE == "sandbox" or API_KEY.startswith("test_")

RUN_TEST_MODE_UNSUPPORTED = os.environ.get("STEDI_RUN_TEST_MODE_UNSUPPORTED") == "1"

TEST_MODE_UNSUPPORTED_REASON = (
    "Stedi Test Mode does not make this product/endpoint available. "
    "Use a production-enabled Stedi key, or set "
    "STEDI_RUN_TEST_MODE_UNSUPPORTED=1 to force the call anyway."
)

results = []

REPORT_JSON = Path("stedi_live_test_report.json")

REPORT_MD = Path("stedi_live_test_report.md")


def _truncate(obj, limit=4000):
    text = json.dumps(obj, default=str) if not isinstance(obj, str) else obj
    return text[:limit] + ("... [truncated]" if len(text) > limit else "")


def _is_test_mode_unavailable(body):
    return "not available in Test Mode" in (body or "")


def skip(name, reason, *args, **kwargs):
    entry = {
        "method": name,
        "args": _truncate({"args": args, "kwargs": kwargs}, 600),
        "status": "SKIP",
        "response": reason,
    }
    results.append(entry)
    REPORT_JSON.write_text(json.dumps(results, indent=2))
    print(f"skip  {name} ({reason})", flush=True)
    return None


def run(name, fn, *args, **kwargs):
    entry = {"method": name, "args": _truncate({"args": args, "kwargs": kwargs}, 600)}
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
            body = e.response.text[:1200]
        except Exception:
            pass
        status_code = getattr(e.response, "status_code", "?")
        if status_code == 403 and TEST_MODE and not RUN_TEST_MODE_UNSUPPORTED and _is_test_mode_unavailable(body):
            entry["status"] = "SKIP"
            entry["response"] = body or TEST_MODE_UNSUPPORTED_REASON
            results.append(entry)
            print(f"skip  {name} (not available in Stedi Test Mode)", flush=True)
            return None
        entry["status"] = f"HTTP {status_code}"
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


def run_test_mode_restricted(name, fn, *args, **kwargs):
    if TEST_MODE and not RUN_TEST_MODE_UNSUPPORTED:
        return skip(name, TEST_MODE_UNSUPPORTED_REASON, *args, **kwargs)
    return run(name, fn, *args, **kwargs)


provider = {"organization_name": ORG_NAME, "npi": NPI}

subscriber = {"member_id": MEMBER_ID, "first_name": FIRST_NAME, "last_name": LAST_NAME, "date_of_birth": DOB}

encounter = {"service_type_codes": ["30"]}

elig = run(
    "check_eligibility",
    conn.check_eligibility,
    control_number="123456789",
    trading_partner_service_id=TPSID,
    provider=provider,
    subscriber=subscriber,
    encounter=encounter,
)

run("verify_provider", conn.verify_provider, NPI, provider_type="1")

disc = run_test_mode_restricted(
    "discover_insurance",
    conn.discover_insurance,
    provider=provider,
    subscriber=subscriber,
    encounter={"date_of_service": DOB},
)

disc_id = None

if isinstance(disc, dict):
    disc_id = disc.get("discovery_id") or disc.get("id")

if disc_id:
    run("get_insurance_discovery_results", conn.get_insurance_discovery_results, disc_id)
else:
    skip(
        "get_insurance_discovery_results",
        "No discovery id was returned because discover_insurance did not run successfully.",
        None,
    )

run_test_mode_restricted(
    "check_coordination_of_benefits",
    conn.check_coordination_of_benefits,
    trading_partner_service_id=TPSID,
    provider=provider,
    subscriber=subscriber,
)

run_test_mode_restricted(
    "check_claim_status",
    conn.check_claim_status,
    trading_partner_service_id=TPSID,
    provider=provider,
    subscriber=subscriber,
)

run_test_mode_restricted(
    "submit_professional_claim",
    conn.submit_professional_claim,
    idempotency_key="hc-smoke-prof-1",
    trading_partner_service_id=TPSID,
    submitter={"organization_name": ORG_NAME},
    receiver={"organization_name": "PAYER"},
    subscriber=subscriber,
    providers=[{"provider_type": "BillingProvider", "npi": NPI, "organization_name": ORG_NAME}],
)

run_test_mode_restricted(
    "submit_institutional_claim",
    conn.submit_institutional_claim,
    idempotency_key="hc-smoke-inst-1",
    trading_partner_service_id=TPSID,
    submitter={"organization_name": ORG_NAME},
    receiver={"organization_name": "PAYER"},
    subscriber=subscriber,
    providers=[{"provider_type": "BillingProvider", "npi": NPI, "organization_name": ORG_NAME}],
)

run_test_mode_restricted("get_835_era_report", conn.get_835_era_report, "test-transaction-id")

lines = [
    "# Stedi Live Test Report",
    "",
    f"Mode: `{MODE}` | Trading Partner Service Id: `{TPSID}`",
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

skipped = sum(1 for e in results if e["status"] == "SKIP")

failed = len(results) - ok - skipped

print(
    f"\n{ok}/{len(results)} OK, {skipped} SKIP, {failed} failed - reports written to {REPORT_JSON} and {REPORT_MD}",
    flush=True,
)

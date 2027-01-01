"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import config_value, sdk_client, should_skip
except ImportError:
    from _runner import config_value, sdk_client, should_skip

if should_skip("senaite"):
    raise SystemExit(0)
conn = sdk_client("senaite")
connector = conn

import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlparse

import requests

BASE_URL = config_value("SENAITE_API_URL_BASE", "SenaiteAPIURL")

USERNAME = config_value("SENAITE_USERNAME", "SenaiteUsername")

PASSWORD = config_value("SENAITE_PASSWORD", "SenaitePassword")

if not BASE_URL or not USERNAME or not PASSWORD:
    print(
        "SKIP: SENAITE_API_URL_BASE, SENAITE_USERNAME, and SENAITE_PASSWORD "
        "must be set as environment variables.\n"
        "Provide an HTTPS API URL and valid account credentials."
    )
    sys.exit(0)

if urlparse(BASE_URL).scheme.lower() != "https":
    print(
        "SKIP: SENAITE_API_URL_BASE must use HTTPS; the configured URL uses "
        f"{urlparse(BASE_URL).scheme or 'no scheme'}."
    )
    sys.exit(0)

for _verb in ("get", "post", "put", "delete"):
    _orig = getattr(requests, _verb)

    def _mk(f):
        def wrapper(*a, **k):
            k.setdefault("timeout", 60)
            return f(*a, **k)

        return wrapper

    setattr(requests, _verb, _mk(_orig))

REPORT_JSON = Path(__file__).resolve().parent / "senaite_live_test_report.json"

REPORT_MD = Path(__file__).resolve().parent / "senaite_live_test_report.md"

results = []

ctx: dict = {}

RUN_WAVE1 = os.environ.get("SENAITE_SKIP_WAVE1") is None

_RESUME = os.environ.get("SENAITE_RESUME") is not None

_done: dict = {}

if _RESUME and REPORT_JSON.exists():
    results.extend(json.loads(REPORT_JSON.read_text()))
    _done = {e["method"]: e for e in results}


def _truncate(obj, limit=2000):
    text = json.dumps(obj, default=str) if not isinstance(obj, str) else obj
    return text[:limit] + ("... [truncated]" if len(text) > limit else "")


def _write_reports():
    REPORT_JSON.write_text(json.dumps(results, indent=2, default=str))
    lines = [
        "# SENAITE Live Test Report",
        f"\nGenerated: {datetime.now(tz=UTC).isoformat()}",
        f"Instance: `{BASE_URL}`\n",
        "| Method | Status | Response |",
        "|--------|--------|----------|",
    ]
    for e in results:
        status = e.get("status", "?")
        resp = str(e.get("response", ""))[:200].replace("|", "\\|").replace("\n", " ")
        lines.append(f"| `{e['method']}` | {status} | {resp} |")

    ok = sum(1 for e in results if e.get("status") == "OK")
    skip = sum(1 for e in results if e.get("status") == "SKIPPED")
    err = len(results) - ok - skip
    lines.append(f"\n**OK**: {ok} | **SKIPPED**: {skip} | **ERR**: {err}")
    REPORT_MD.write_text("\n".join(lines))


def run(name, fn, *args, **kwargs):
    if _RESUME and name in _done and _done[name].get("status") == "OK":
        resp = _done[name].get("response", "")
        if isinstance(resp, str) and "[truncated]" not in resp and resp.strip()[:1] in "[{":
            try:
                return json.loads(resp)
            except Exception:
                pass
        results[:] = [e for e in results if e["method"] != name]
    elif _RESUME and name in _done:
        results[:] = [e for e in results if e["method"] != name]

    entry = {
        "method": name,
        "args": _truncate({"args": args, "kwargs": kwargs}, 300),
    }
    try:
        out = fn(*args, **kwargs)
        entry["status"] = "OK"
        entry["response"] = _truncate(out)
        results.append(entry)
        print(f"OK    {name}", flush=True)
        _write_reports()
        return out
    except NotImplementedError as e:
        entry["status"] = "SKIPPED"
        entry["response"] = f"NotImplemented: {e}"
        results.append(entry)
        print(f"SKIP  {name}", flush=True)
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
        entry["response"] = f"{type(e).__name__}: {e}"
        results.append(entry)
        print(f"EXC   {name} -> {e}", flush=True)
    finally:
        _write_reports()
    return None


def skipped(name, reason):
    entry = {"method": name, "status": "SKIPPED", "response": reason, "args": ""}
    if _RESUME and name in _done:
        results[:] = [e for e in results if e["method"] != name]
    results.append(entry)
    print(f"SKIP  {name}: {reason}", flush=True)
    _write_reports()


print("\n=== Wave 0: Authentication ===")

login_result = run("login", conn.login)

if login_result is None:
    print("LOGIN FAILED — cannot proceed with authenticated endpoints.", flush=True)
    _write_reports()
    sys.exit(1)

run("get_current_user", conn.get_current_user)

if not RUN_WAVE1 and REPORT_JSON.exists():
    results.extend(json.loads(REPORT_JSON.read_text()))

if RUN_WAVE1:
    print("\n=== Wave 1: Clients ===")
    ts = datetime.now(tz=UTC).strftime("%Y%m%d%H%M%S")

    client = run(
        "create_client",
        conn.create_client,
        title=f"HC Live Test {ts}",
        name=f"HC Live Test {ts}",
        client_id=f"hc-live-{ts}",
        email_address="support@healthcheck.com",
        phone="",
    )
    if client:
        ctx["client_uid"] = client.get("uid")
        ctx["client_path"] = client.get("path") or f"/healthcheck/clients/hc-live-{ts}"
        ctx["client_id"] = client.get("ClientID") or client.get("client_id") or f"hc-live-{ts}"

    all_clients = run("get_all_clients", conn.get_all_clients)

    if ctx.get("client_id"):
        run("get_client_by_id", conn.get_client_by_id, ctx["client_id"])

    if ctx.get("client_uid"):
        run("get_client_by_uid", conn.get_client_by_uid, ctx["client_uid"], True)

    if ctx.get("client_uid"):
        run("update_client", conn.update_client, ctx["client_uid"], {"Phone": "555-TEST"})

    print("\n=== Wave 1: Department + Category (setup) ===")
    department = run(
        "create_department",
        conn.create_department,
        title=f"Dept Live {ts}",
        description="Live test department",
        manager_uid="",
        department_id=f"DEP{ts}",
    )
    if department:
        ctx["dept_uid"] = department.get("uid")

    category = run(
        "create_analysis_category",
        conn.create_analysis_category,
        title=f"Cat Live {ts}",
        description="Live test category",
        department_uid=ctx.get("dept_uid", ""),
    )
    if category:
        ctx["cat_uid"] = category.get("uid")

    print("\n=== Wave 1: SampleType + AnalysisService ===")
    sample_type = run(
        "create_sample_type",
        conn.create_sample_type,
        title=f"Blood Live {ts}",
        description="Live test blood sample",
        hazardous=False,
        prefix=f"BLD{ts[-4:]}",
        minimum_volume="5 mL",
        retention_period={"days": 7, "hours": 0, "minutes": 0},
    )
    if sample_type:
        ctx["sample_type_uid"] = sample_type.get("uid")

    analysis_service = run(
        "create_analysis_service",
        conn.create_analysis_service,
        title=f"Glucose Live {ts}",
        short_title="GLU",
        keyword=f"GLU{ts[-6:]}",
        point_of_capture="lab",
        category_uid=ctx.get("cat_uid", ""),
        department_uid=ctx.get("dept_uid", ""),
        unit="mmol/L",
        price="15.00",
        vat="0",
    )
    if analysis_service:
        ctx["analysis_service_uid"] = analysis_service.get("uid")

    print("\n=== Wave 1: Contact ===")
    if ctx.get("client_path"):
        contact = run(
            "create_contact",
            conn.create_contact,
            client_path=ctx["client_path"],
            firstname="HC",
            surname=f"Test {ts}",
            email_address="support@healthcheck.com",
            business_phone="",
            mobile_phone="",
            job_title="Test Contact",
            department="",
            username=f"hctest{ts}",
        )
        if contact:
            ctx["contact_uid"] = contact.get("uid")
    else:
        skipped("create_contact", "client_path not available (client create failed)")

    print("\n=== Wave 1: Sample ===")
    if ctx.get("client_uid") and ctx.get("contact_uid") and ctx.get("sample_type_uid"):
        today_str = datetime.now(tz=UTC).strftime("%Y-%m-%d")
        sample = run(
            "create_sample",
            conn.create_sample,
            client_uid=ctx["client_uid"],
            contact_uid=ctx["contact_uid"],
            sample_type_uid=ctx["sample_type_uid"],
            date_sampled=today_str,
            priority="Normal",
            analyses_uids=[ctx["analysis_service_uid"]] if ctx.get("analysis_service_uid") else [],
        )
        if sample:
            ctx["sample_uid"] = sample.get("uid")
            ctx["sample_id"] = sample.get("id")
    else:
        missing = []
        if not ctx.get("client_uid"):
            missing.append("client_uid")
        if not ctx.get("contact_uid"):
            missing.append("contact_uid")
        if not ctx.get("sample_type_uid"):
            missing.append("sample_type_uid")
        skipped("create_sample", f"Missing prerequisites: {', '.join(missing)}")

else:
    print("\n=== Wave 1: SKIPPED (SENAITE_SKIP_WAVE1 set) ===")
    ctx["client_uid"] = os.environ.get("SENAITE_CLIENT_UID")
    ctx["client_id"] = os.environ.get("SENAITE_CLIENT_ID")
    ctx["client_path"] = os.environ.get("SENAITE_CLIENT_PATH")
    ctx["sample_uid"] = os.environ.get("SENAITE_SAMPLE_UID")
    ctx["sample_id"] = os.environ.get("SENAITE_SAMPLE_ID")
    ctx["contact_uid"] = os.environ.get("SENAITE_CONTACT_UID")
    ctx["sample_type_uid"] = os.environ.get("SENAITE_SAMPLE_TYPE_UID")
    ctx["dept_uid"] = os.environ.get("SENAITE_DEPT_UID")
    ctx["cat_uid"] = os.environ.get("SENAITE_CAT_UID")
    ctx["analysis_service_uid"] = os.environ.get("SENAITE_ANALYSIS_SERVICE_UID")

print("\n=== Wave 2: Read operations ===")

run("get_sample_types", conn.get_sample_types)

run("get_analysis_services", conn.get_analysis_services)

run("get_all_samples", conn.get_all_samples)

run("get_catalogs", conn.get_catalogs)

if ctx.get("client_uid"):
    run("get_contacts_for_client", conn.get_contacts_for_client, ctx["client_uid"])
    run("get_samples_by_client_id", conn.get_samples_by_client_id, ctx.get("client_id", ""))
else:
    skipped("get_contacts_for_client", "client_uid not available")
    skipped("get_samples_by_client_id", "client_id not available")

if ctx.get("sample_uid"):
    run("get_sample_by_uid", conn.get_sample_by_uid, ctx["sample_uid"], False)
else:
    skipped("get_sample_by_uid", "sample_uid not available")

if ctx.get("sample_id"):
    run("get_sample_by_id", conn.get_sample_by_id, ctx["sample_id"])
else:
    skipped("get_sample_by_id", "sample_id not available")

run(
    "search",
    conn.search,
    {"portal_type": "Client", "limit": "5"},
)

print("\n=== Wave 3: Updates ===")

if ctx.get("sample_uid"):
    run("update_sample", conn.update_sample, ctx["sample_uid"], {"Priority": "High"})
    run("cancel_sample", conn.cancel_sample, ctx["sample_uid"])
else:
    skipped("update_sample", "sample_uid not available")
    skipped("cancel_sample", "sample_uid not available")

print("\n=== Wave 4: EnsureSenaiteClientForTenantAsync (stub callables) ===")

ts2 = datetime.now(tz=UTC).strftime("%Y%m%d%H%M%S")

_stub_account = {
    "id": "sf-acc-stub",
    "name": f"HC Stub Org {ts2}",
    "senaite_id": None,
}

_persisted_uid = []


def _get_account_stub(tenant_id):
    return _stub_account


def _set_senaite_id_stub(account_id, senaite_uid):
    _persisted_uid.append(senaite_uid)
    print(f"  [stub] set_account_senaite_id({account_id!r}, {senaite_uid!r})", flush=True)


run(
    "ensure_senaite_client_for_tenant",
    conn.ensure_senaite_client_for_tenant,
    f"stub-tenant-{ts2}",
    _get_account_stub,
    _set_senaite_id_stub,
)

print("\n=== Wave 5: Deactivate ===")

if ctx.get("client_uid") and RUN_WAVE1:
    run("deactivate_client", conn.deactivate_client, ctx["client_uid"])
else:
    skipped("deactivate_client", "client_uid not available or wave 1 skipped")

print("\n=== Logout ===")

run("logout", conn.logout)

_write_reports()

ok = sum(1 for e in results if e.get("status") == "OK")

skip = sum(1 for e in results if e.get("status") == "SKIPPED")

err = len(results) - ok - skip

print(f"\n{'=' * 50}")

print("SENAITE Live Test Complete")

print(f"  OK:      {ok}")

print(f"  SKIPPED: {skip}")

print(f"  ERR/EXC: {err}")

print(f"  Report:  {REPORT_JSON.resolve()}")

print(f"  Report:  {REPORT_MD.resolve()}")

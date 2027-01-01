"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import config_value, sdk_client, should_skip
except ImportError:
    from _runner import config_value, sdk_client, should_skip

if should_skip("whoop"):
    raise SystemExit(0)
conn = sdk_client("whoop")
connector = conn

import json
import os
import sys
import traceback
from pathlib import Path

import requests

CLIENT_ID = config_value("WHOOP_CLIENT_ID", "WHOOPClientID")

CLIENT_SECRET = config_value("WHOOP_CLIENT_SECRET", "WHOOPClientSecret")

REDIRECT_URI = config_value("WHOOP_REDIRECT_URI", "WHOOPTestRedirectUri", "http://localhost:3000/callback")

for _verb in ("get", "post", "patch", "delete"):
    _orig = getattr(requests, _verb)

    def _mk(f):
        def wrapper(*a, **k):
            k.setdefault("timeout", 40)
            return f(*a, **k)

        return wrapper

    setattr(requests, _verb, _mk(_orig))

results = []

ctx = {}

REPORT_JSON = Path(__file__).resolve().parent / "whoop_live_test_report.json"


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
    except NotImplementedError as e:
        entry["status"] = "NOT_SUPPORTED"
        entry["response"] = str(e)
        results.append(entry)
        print(f"N/A   {name}", flush=True)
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
        entry["response"] = f"{type(e).__name__}: {e}\n{traceback.format_exc()[:800]}"
        results.append(entry)
        print(f"EXC   {name} -> {e}", flush=True)
    finally:
        REPORT_JSON.write_text(json.dumps(results, indent=2))
    return None


def _skip(name, reason):
    entry = {"method": name, "args": "", "status": "SKIPPED", "response": reason}
    results.append(entry)
    REPORT_JSON.write_text(json.dumps(results, indent=2))
    print(f"SKIP  {name} — {reason}", flush=True)


SKIP_WAVE1 = os.environ.get("WHOOP_SKIP_WAVE1") is not None

partner_token = os.environ.get("WHOOP_PARTNER_TOKEN")

if not SKIP_WAVE1:
    if not partner_token:
        print("--- Wave 1: obtaining partner access token ...", flush=True)
        pt_result = run("get_partner_token", conn.get_partner_token)
        if pt_result:
            partner_token = pt_result.get("access_token")
            ctx["partner_token"] = partner_token
            print(f"--- partner_token obtained (expires_in={pt_result.get('expires_in')})", flush=True)
    else:
        print("--- Wave 1: using WHOOP_PARTNER_TOKEN from env", flush=True)
        ctx["partner_token"] = partner_token

    if partner_token:
        print("--- Wave 1: add test data (dev environment only) ...", flush=True)
        run("add_test_data", conn.add_test_data, partner_token)

        req_id = os.environ.get("WHOOP_REQUISITION_ID")
        if req_id:
            lab_result = run("get_lab_requisition", conn.get_lab_requisition, req_id, partner_token)
            if lab_result:
                srs = lab_result.get("service_requests") or []
                if srs:
                    sr_id = srs[0].get("id")
                    ctx["service_request_id"] = sr_id
                    if sr_id:
                        run("get_service_request", conn.get_service_request, sr_id, partner_token)
                        run(
                            "update_service_request_status",
                            conn.update_service_request_status,
                            sr_id,
                            "received",
                            partner_token,
                        )
                        run(
                            "upload_diagnostic_report_results",
                            conn.upload_diagnostic_report_results,
                            sr_id,
                            "final",
                            [{"value_numeric": 5.5, "unit": "mg/dL", "code": "CHOL", "status": "final"}],
                            partner_token,
                        )
        else:
            _skip("get_lab_requisition", "WHOOP_REQUISITION_ID not set — set env var after add_test_data")
            _skip("get_service_request", "WHOOP_REQUISITION_ID not set")
            _skip("update_service_request_status", "WHOOP_REQUISITION_ID not set")
            _skip("upload_diagnostic_report_results", "WHOOP_REQUISITION_ID not set")

        v1_id = os.environ.get("WHOOP_V1_ACTIVITY_ID")
        if v1_id:
            run("get_activity_mapping", conn.get_activity_mapping, int(v1_id), partner_token)
        else:
            _skip("get_activity_mapping", "WHOOP_V1_ACTIVITY_ID not set")
    else:
        for m in [
            "add_test_data",
            "get_lab_requisition",
            "get_service_request",
            "update_service_request_status",
            "upload_diagnostic_report_results",
            "get_activity_mapping",
        ]:
            _skip(m, "no partner token available")

if os.environ.get("WHOOP_SKIP_WAVE2"):
    REPORT_JSON.write_text(json.dumps(results, indent=2))
    ok1 = sum(1 for r in results if r["status"] == "OK")
    print(f"WAVE1 DONE: {ok1}/{len(results)} OK", flush=True)
    print(f"CTX: {json.dumps({k: v for k, v in ctx.items() if k != 'partner_token'})}", flush=True)
    sys.exit(0)

print("\n--- Wave 2: user token", flush=True)

user_token = os.environ.get("WHOOP_USER_TOKEN")

if not user_token:
    try:
        auth_url = conn.build_authorization_url(REDIRECT_URI)
        print("\n" + "=" * 70, flush=True)
        print("Open this URL in a browser and authorize the app:", flush=True)
        print(auth_url, flush=True)
        print("=" * 70 + "\n", flush=True)
        code = os.environ.get("WHOOP_AUTH_CODE", "").strip()
        if not code:
            code = input("Paste the 'code' query parameter from the redirect URL (or press Enter to SKIP): ").strip()
    except EOFError, KeyboardInterrupt:
        code = ""

    if code:
        tok_result = run("exchange_authorization_code", conn.exchange_authorization_code, code, REDIRECT_URI)
        if tok_result:
            user_token = tok_result.get("access_token")
            ctx["user_token"] = user_token
            ctx["refresh_token"] = tok_result.get("refresh_token")
            print("--- user_token obtained", flush=True)

            if tok_result.get("refresh_token"):
                run("refresh_access_token", conn.refresh_access_token, tok_result["refresh_token"])
    else:
        _skip(
            "exchange_authorization_code",
            "no fresh auth code provided; WHOOP authorization codes are single-use",
        )
else:
    print("--- Wave 2: using WHOOP_USER_TOKEN from env", flush=True)
    ctx["user_token"] = user_token

if user_token:
    run("get_user_profile", conn.get_user_profile, user_token)
    run("get_user_body_measurement", conn.get_user_body_measurement, user_token)

    run("get_cycles", conn.get_cycles, user_token, limit=5)
    cycles_all = run("get_all_cycles", conn.get_all_cycles, user_token)
    if cycles_all:
        first_cycle_id = cycles_all[0].get("id")
        if first_cycle_id:
            ctx["cycle_id"] = first_cycle_id
            run("get_cycle", conn.get_cycle, first_cycle_id, user_token)
            run("get_sleep_for_cycle", conn.get_sleep_for_cycle, first_cycle_id, user_token)
            run("get_recovery_for_cycle", conn.get_recovery_for_cycle, first_cycle_id, user_token)

    run("get_sleeps", conn.get_sleeps, user_token, limit=5)
    sleeps_all = run("get_all_sleeps", conn.get_all_sleeps, user_token)
    if sleeps_all:
        first_sleep_id = sleeps_all[0].get("id")
        if first_sleep_id:
            ctx["sleep_id"] = first_sleep_id
            run("get_sleep", conn.get_sleep, str(first_sleep_id), user_token)

    run("get_recoveries", conn.get_recoveries, user_token, limit=5)
    run("get_all_recoveries", conn.get_all_recoveries, user_token)

    run("get_workouts", conn.get_workouts, user_token, limit=5)
    workouts_all = run("get_all_workouts", conn.get_all_workouts, user_token)
    if workouts_all:
        first_workout_id = workouts_all[0].get("id")
        if first_workout_id:
            ctx["workout_id"] = first_workout_id
            run("get_workout", conn.get_workout, str(first_workout_id), user_token)

    if os.environ.get("WHOOP_REVOKE"):
        run("revoke_user_oauth_access", conn.revoke_user_oauth_access, user_token)
    else:
        _skip("revoke_user_oauth_access", "set WHOOP_REVOKE=1 to revoke user access (non-reversible in session)")

    code2 = os.environ.get("WHOOP_AUTH_CODE_FOR_VITALS")
    if code2:
        run(
            "submit_vitals_from_device",
            conn.submit_vitals_from_device,
            code2,
            REDIRECT_URI,
            user_email="test@example.com",
            tenant_id="tenant-001",
        )
    else:
        _skip(
            "submit_vitals_from_device",
            "set WHOOP_AUTH_CODE_FOR_VITALS=<code> to test vitals submission (needs fresh auth code)",
        )
else:
    for m in [
        "get_user_profile",
        "get_user_body_measurement",
        "get_cycles",
        "get_all_cycles",
        "get_cycle",
        "get_sleep_for_cycle",
        "get_recovery_for_cycle",
        "get_sleeps",
        "get_all_sleeps",
        "get_sleep",
        "get_recoveries",
        "get_all_recoveries",
        "get_workouts",
        "get_all_workouts",
        "get_workout",
        "revoke_user_oauth_access",
        "submit_vitals_from_device",
    ]:
        _skip(m, "no user access token available")

REPORT_JSON.write_text(json.dumps(results, indent=2))

ok = sum(1 for r in results if r["status"] == "OK")

skip = sum(1 for r in results if r["status"] == "SKIPPED")

fail = sum(1 for r in results if r["status"] not in ("OK", "SKIPPED", "NOT_SUPPORTED"))

print(f"\nDONE: {ok} OK  {skip} SKIPPED  {fail} FAILED  (total {len(results)})", flush=True)

print(f"Report written to {REPORT_JSON.resolve()}", flush=True)

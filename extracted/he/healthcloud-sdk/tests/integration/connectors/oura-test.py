"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import config_value, sdk_client, should_skip
except ImportError:
    from _runner import config_value, sdk_client, should_skip

if should_skip("oura"):
    raise SystemExit(0)
conn = sdk_client("oura")
connector = conn

import json
import os
import sys
import traceback
from pathlib import Path

PASS = "\033[92mPASS\033[0m"

FAIL = "\033[91mFAIL\033[0m"

SKIP = "\033[93mSKIP\033[0m"

results: list[dict] = []

REPORT_JSON = Path(__file__).resolve().parent / "oura_live_test_report.json"


def check(label: str, fn):
    try:
        output = fn()
        results.append({"method": label, "status": "OK", "response": str(output or "")})
        print(f"  {PASS}  {label}")
    except Exception as exc:
        tb = traceback.format_exc()
        results.append({"method": label, "status": "EXCEPTION", "response": str(exc)})
        print(f"  {FAIL}  {label}: {exc}")
        if os.getenv("VERBOSE"):
            print(tb)


def skip(label: str, reason: str):
    results.append({"method": label, "status": "SKIPPED", "response": reason})
    print(f"  {SKIP}  {label}: {reason}")


print("\n=== Oura Sandbox Endpoints ===")

sandbox = conn


def _sandbox_personal_info_unsupported():
    return sandbox.get_personal_info()


def _sandbox_daily_activity():
    r = sandbox.get_daily_activities(start_date="2024-01-01", end_date="2024-01-31")
    assert "data" in r, "missing data key"
    assert isinstance(r["data"], list), "data should be a list"


def _sandbox_daily_sleep():
    r = sandbox.get_daily_sleeps()
    assert "data" in r


def _sandbox_sleep():
    r = sandbox.get_sleeps()
    assert "data" in r


def _sandbox_sleep_pagination():
    items = sandbox.get_all_sleeps(start_date="2024-01-01", end_date="2024-12-31")
    assert isinstance(items, list)


def _sandbox_daily_readiness():
    r = sandbox.get_daily_readiness()
    assert "data" in r


def _sandbox_workouts():
    r = sandbox.get_workouts()
    assert "data" in r


def _sandbox_ring_config():
    r = sandbox.get_ring_configurations()
    assert "data" in r


def _sandbox_sessions():
    r = sandbox.get_sessions()
    assert "data" in r


def _sandbox_heartrate_raises():
    return sandbox.get_heart_rates()


def _sandbox_spo2_raises():
    return sandbox.get_daily_spo2()


check("get_personal_info", _sandbox_personal_info_unsupported)

check("get_daily_activities", _sandbox_daily_activity)

check("get_daily_sleeps", _sandbox_daily_sleep)

check("get_sleeps", _sandbox_sleep)

check("get_all_sleeps", _sandbox_sleep_pagination)

check("get_daily_readiness", _sandbox_daily_readiness)

check("get_workouts", _sandbox_workouts)

check("get_ring_configurations", _sandbox_ring_config)

check("get_sessions", _sandbox_sessions)

check("get_heart_rates", _sandbox_heartrate_raises)

check("get_daily_spo2", _sandbox_spo2_raises)

print("\n=== OAuth URL Builder ===")

builder = conn


def _auth_url_structure():
    url = builder.build_authorization_url("https://app.test/callback", scopes=["email", "daily"], state="csrf123")
    assert "response_type=code" in url
    assert "client_id=test_cid" in url
    assert "csrf123" in url
    assert url.startswith("https://cloud.ouraring.com/oauth/authorize")


check("build_authorization_url", _auth_url_structure)

access_token = os.getenv("OURA_ACCESS_TOKEN", "").strip()

client_id = config_value("OURA_CLIENT_ID", "OuraClientId").strip()

client_secret = config_value("OURA_CLIENT_SECRET", "OuraClientSecret").strip()

print("\n=== Oura Live Endpoints ===")

if not access_token:
    skip("get_personal_info", "OURA_ACCESS_TOKEN not set")
    skip("get_daily_activities", "OURA_ACCESS_TOKEN not set")
    skip("get_heart_rates", "OURA_ACCESS_TOKEN not set")
    skip("get_daily_spo2", "OURA_ACCESS_TOKEN not set")
    skip("get_daily_stress", "OURA_ACCESS_TOKEN not set")
else:
    live = conn

    def _live_personal_info():
        r = live.get_personal_info(access_token=access_token)
        assert isinstance(r, dict)
        assert "id" in r or "age" in r or "email" in r, f"unexpected shape: {r}"
        print(f"    personal_info keys: {list(r.keys())}")

    def _live_daily_activity():
        r = live.get_daily_activities(
            access_token=access_token,
            start_date="2024-01-01",
            end_date="2024-01-07",
        )
        assert "data" in r
        print(f"    daily_activity count: {len(r.get('data', []))}")

    def _live_heart_rates():
        r = live.get_heart_rates(
            access_token=access_token,
            start_datetime="2024-01-15T00:00:00+00:00",
            end_datetime="2024-01-15T23:59:59+00:00",
        )
        assert "data" in r
        print(f"    heart_rate samples: {len(r.get('data', []))}")

    def _live_spo2():
        r = live.get_daily_spo2(
            access_token=access_token,
            start_date="2024-01-01",
            end_date="2024-01-07",
        )
        assert "data" in r
        print(f"    daily_spo2 count: {len(r.get('data', []))}")

    def _live_daily_stress():
        r = live.get_daily_stress(
            access_token=access_token,
            start_date="2024-01-01",
            end_date="2024-01-07",
        )
        assert "data" in r
        print(f"    daily_stress count: {len(r.get('data', []))}")

    check("get_personal_info", _live_personal_info)
    check("get_daily_activities", _live_daily_activity)
    check("get_heart_rates", _live_heart_rates)
    check("get_daily_spo2", _live_spo2)
    check("get_daily_stress", _live_daily_stress)

print("\n=== Summary ===")

REPORT_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")

passed = sum(1 for item in results if item["status"] == "OK")

failed = sum(1 for item in results if item["status"] == "EXCEPTION")

skipped = sum(1 for item in results if item["status"] == "SKIPPED")

total = len(results)

print(f"  {passed}/{total} passed, {failed} failed, {skipped} skipped")

if failed:
    print("\nFailed:")
    for item in results:
        if item["status"] == "EXCEPTION":
            print(f"  {item['method']}: {item['response']}")
    sys.exit(1)

sys.exit(0)

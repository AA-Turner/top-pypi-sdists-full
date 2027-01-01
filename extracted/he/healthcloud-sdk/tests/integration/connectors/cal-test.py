"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import config_value, sdk_client, should_skip
except ImportError:
    from _runner import config_value, sdk_client, should_skip

if should_skip("cal"):
    raise SystemExit(0)
conn = sdk_client("cal")
connector = conn

import json
import traceback
from datetime import date, timedelta
from pathlib import Path
from uuid import uuid4

import requests

API_KEY = config_value("CAL_API_KEY", "CalAPIKey")

EVENT_TYPE_ID = config_value("CAL_EVENT_TYPE_ID", "CalTelehealthEventTypeId")

TEST_EMAIL = config_value("CAL_TEST_EMAIL", "SendGridFromEmail", "integration-test@health.cloud")

REPORT_JSON = Path(__file__).resolve().parent / "cal_live_test_report.json"

REPORT_MD = Path(__file__).resolve().parent / "cal_live_test_report.md"

results: list[dict] = []

for verb in ("get", "post", "put", "patch", "delete"):
    original = getattr(requests, verb)

    def with_timeout(function):
        def wrapper(*args, **kwargs):
            kwargs.setdefault("timeout", 40)
            return function(*args, **kwargs)

        return wrapper

    setattr(requests, verb, with_timeout(original))


def truncate(value, limit: int = 2000) -> str:
    text = json.dumps(value, default=str) if not isinstance(value, str) else value
    return text[:limit] + ("... [truncated]" if len(text) > limit else "")


def save_json() -> None:
    REPORT_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")


def run(method: str, function, *args, **kwargs):
    entry = {"method": method, "status": "", "response": ""}
    try:
        result = function(*args, **kwargs)
        failed_result = result is False or (isinstance(result, dict) and result.get("success") is False)
        entry["status"] = "ERR" if failed_result else "OK"
        entry["response"] = truncate(result)
        print(f"{entry['status']:<5} {method}", flush=True)
        return result
    except requests.HTTPError as exc:
        entry["status"] = f"HTTP {getattr(exc.response, 'status_code', '?')}"
        entry["response"] = (exc.response.text if exc.response is not None else str(exc))[:1000]
        print(f"ERR   {method} -> {entry['status']}", flush=True)
    except Exception as exc:
        entry["status"] = "EXCEPTION"
        entry["response"] = f"{type(exc).__name__}: {exc}\n{traceback.format_exc()[-1000:]}"
        print(f"EXC   {method} -> {exc}", flush=True)
    finally:
        results.append(entry)
        save_json()
    return None


def response_data(response):
    """Unwrap the SDK's typed response model before inspecting vendor data."""
    if hasattr(response, "to_dict"):
        response = response.to_dict()
    if isinstance(response, dict):
        return response.get("data", response)
    return response


def response_id(response) -> str | None:
    value = response_data(response)
    if isinstance(value, dict):
        for key in ("id", "schedule_id", "scheduleId"):
            if value.get(key) not in (None, ""):
                return str(value[key])
    if isinstance(value, (str, int)):
        return str(value)
    return None


def first_slot(response) -> str | None:
    slots = response_data(response)
    if not isinstance(slots, dict):
        return None
    for day in sorted(slots):
        for slot in slots[day] or []:
            start = slot.get("start") if isinstance(slot, dict) else None
            if start:
                return str(start)
    return None


if not API_KEY:
    raise RuntimeError("CalAPIKey is missing from info.txt")

today = date.today()

start_date = today + timedelta(days=2)

end_date = today + timedelta(days=23)

event_types_response = run("get_event_types", connector.get_event_types)
event_types = response_data(event_types_response) or []
if isinstance(event_types, dict):
    event_types = event_types.get("items") or event_types.get("event_types") or []
event_type_id = int(EVENT_TYPE_ID) if EVENT_TYPE_ID else int((event_types[0] or {}).get("id"))

run("get_all_bookings", connector.get_all_bookings)

original_schedule = run(
    "get_schedule_for_event_type",
    connector.get_schedule_for_event_type,
    event_type_id=event_type_id,
)

test_id = uuid4().hex[:10]

schedule_id = run(
    "create_schedule",
    connector.create_schedule,
    f"HealthCloud integration {test_id}",
)

schedule_id = response_id(schedule_id)
original_schedule_id = response_id(original_schedule)
schedule_to_read = int(schedule_id or original_schedule_id or 0)

run("get_schedule_by_id", connector.get_schedule_by_id, schedule_to_read)

availability = [
    {
        "days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
        "start_time": "09:00",
        "end_time": "17:00",
    }
]

if schedule_id:
    run("update_schedule", connector.update_schedule, schedule_id, availability)
    run(
        "assign_schedule_to_event_type",
        connector.assign_schedule_to_event_type,
        event_type_id,
        schedule_id,
    )
else:
    results.append(
        {"method": "update_schedule", "status": "SKIPPED", "response": "create_schedule returned no schedule ID"}
    )
    results.append(
        {
            "method": "assign_schedule_to_event_type",
            "status": "SKIPPED",
            "response": "create_schedule returned no schedule ID",
        }
    )

athena_slots = [
    {
        "date": (start_date + timedelta(days=offset)).isoformat(),
        "start_time": "09:00",
        "end_time": "17:00",
    }
    for offset in range((end_date - start_date).days + 1)
]

run(
    "update_availability_from_athena_slots",
    connector.update_availability_from_athena_slots,
    athena_slots,
    event_type_id=event_type_id,
)

run(
    "sync_with_athena",
    connector.sync_with_athena,
    athena_slots,
    start_date.isoformat(),
    end_date.isoformat(),
    event_type_id=event_type_id,
)

slots = run(
    "get_available_slots",
    connector.get_available_slots,
    start_date.isoformat(),
    end_date.isoformat(),
    event_type_id=event_type_id,
)

booking_start = first_slot(slots)

if booking_start:
    run(
        "create_booking",
        connector.create_booking,
        {
            "start": booking_start,
            "event_type_id": event_type_id,
            "attendee": {
                "name": f"HealthCloud Integration {test_id}",
                "email": TEST_EMAIL,
                "time_zone": "America/Los_Angeles",
                "language": "en",
            },
            "metadata": {"source": "healthcloud-integration", "test_id": test_id},
        },
    )
else:
    entry = {
        "method": "create_booking",
        "status": "SKIPPED",
        "response": "Cal returned no real available slot for the selected event type and date range.",
    }
    results.append(entry)
    save_json()
    print("SKIP  create_booking -> no real available slot", flush=True)

if original_schedule_id:
    run(
        "assign_schedule_to_event_type (restore)",
        connector.assign_schedule_to_event_type,
        event_type_id,
        str(original_schedule_id),
    )

lines = [
    "# Cal.com Live Test Report",
    "",
    "| Method | Status | Response |",
    "| --- | --- | --- |",
]

for entry in results:
    response = entry["response"].replace("|", "\\|").replace("\n", " ")[:300]
    lines.append(f"| {entry['method']} | {entry['status']} | {response} |")

REPORT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

ok = sum(entry["status"] == "OK" for entry in results)

skipped = sum(entry["status"] == "SKIPPED" for entry in results)

failed = len(results) - ok - skipped

print(f"\nDONE: PASS={ok}, SKIPPED={skipped}, FAIL={failed}; total={len(results)}", flush=True)

print(f"Reports: {REPORT_JSON}  {REPORT_MD}", flush=True)

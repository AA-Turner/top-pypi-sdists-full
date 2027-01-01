"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import config_value, sdk_client, should_skip
except ImportError:
    from _runner import config_value, sdk_client, should_skip

if should_skip("google-places"):
    raise SystemExit(0)
conn = sdk_client("google-places")
connector = conn

import json
import traceback
from pathlib import Path

import requests

API_KEY = config_value("GOOGLE_PLACES_API_KEY", "GooglePlacesAPIKey")

REPORT_JSON = Path(__file__).resolve().parent / "google_places_live_test_report.json"

REPORT_MD = Path(__file__).resolve().parent / "google_places_live_test_report.md"

results: list[dict] = []

if not API_KEY:
    raise SystemExit("GOOGLE_PLACES_API_KEY or info.txt GooglePlacesAPIKey is required.")


def run(name, function, *args, **kwargs):
    entry = {"method": name, "args": json.dumps({"args": args, "kwargs": kwargs}, default=str)}
    try:
        output = function(*args, **kwargs)
        entry.update(status="OK", response=json.dumps(output, default=str)[:1600])
        print(f"OK    {name}", flush=True)
        return output
    except requests.HTTPError as error:
        entry.update(
            status=f"HTTP {getattr(error.response, 'status_code', '?')}",
            response=getattr(error.response, "text", "")[:1000],
        )
        print(f"ERR   {name} -> {entry['status']}", flush=True)
    except Exception as error:
        entry.update(status="EXCEPTION", response=f"{type(error).__name__}: {error}\n{traceback.format_exc()}")
        print(f"EXC   {name} -> {error}", flush=True)
    finally:
        results.append(entry)
        REPORT_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")
    return None


nearby = run("nearby_search", connector.nearby_search, "44.7866,20.4489", max_results=1)

text = run("text_search", connector.text_search, "hospital in Belgrade", location="44.7866,20.4489", max_results=1)

place_id = next((item.get("id") for item in (nearby or text or []) if item.get("id")), None)

if place_id:
    run("place_details", connector.place_details, place_id)
else:
    results.append(
        {
            "method": "place_details",
            "args": "",
            "status": "SKIPPED",
            "response": "No place id returned by nearby_search/text_search.",
        }
    )
    REPORT_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")

lines = ["# Google Places Live Test Report", "", "| Method | Status |", "| --- | --- |"]

lines.extend(f"| {item['method']} | {item['status']} |" for item in results)

REPORT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

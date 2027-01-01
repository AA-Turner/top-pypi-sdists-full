"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import config_value, sdk_client, should_skip
except ImportError:
    from _runner import config_value, sdk_client, should_skip

if should_skip("anthropic"):
    raise SystemExit(0)
conn = sdk_client("anthropic")
connector = conn

import json
import traceback
from pathlib import Path

import requests

API_KEY = config_value("ANTHROPIC_API_KEY", "Anthropic_Key")

MODEL = __import__("os").environ.get("ANTHROPIC_MODEL", "")

REPORT_JSON = Path(__file__).resolve().parent / "anthropic_live_test_report.json"

REPORT_MD = Path(__file__).resolve().parent / "anthropic_live_test_report.md"

results: list[dict] = []

if not API_KEY:
    raise SystemExit("ANTHROPIC_API_KEY or info.txt Anthropic_Key is required.")


def run(name, function, *args, **kwargs):
    entry = {"method": name, "args": json.dumps({"args": args, "kwargs": kwargs}, default=str)}
    try:
        output = function(*args, **kwargs)
        entry.update(status="OK", response=str(output)[:1600])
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


run(
    "message",
    connector.message,
    [{"role": "user", "content": "Reply with exactly: ANTHROPIC_OK"}],
    model=MODEL or "claude-sonnet-4-6",
    max_tokens=64,
    temperature=0,
)

lines = ["# Anthropic Live Test Report", "", "| Method | Status |", "| --- | --- |"]

lines.extend(f"| {item['method']} | {item['status']} |" for item in results)

REPORT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

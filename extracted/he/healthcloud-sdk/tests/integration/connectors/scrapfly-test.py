"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import config_value, sdk_client, should_skip
except ImportError:
    from _runner import config_value, sdk_client, should_skip

if should_skip("scrapfly"):
    raise SystemExit(0)
conn = sdk_client("scrapfly")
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
            k.setdefault("timeout", 120)
            return f(*a, **k)

        return wrapper

    setattr(requests, _verb, _mk(_orig))

API_KEY = config_value("SCRAPFLY_API_KEY", "ScrapflyAPIKey")

SCRAPE_URL = os.environ.get("SCRAPFLY_URL", "https://example.com/")

PDF_URL = os.environ.get("SCRAPFLY_PDF_URL", "https://www.princexml.com/samples/")

if not API_KEY:
    print("SCRAPFLY_API_KEY must be set.", flush=True)
    sys.exit(1)

results = []

REPORT_JSON = Path(__file__).resolve().parent / "scrapfly_live_test_report.json"

REPORT_MD = Path(__file__).resolve().parent / "scrapfly_live_test_report.md"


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


run("scrape", conn.scrape, SCRAPE_URL)

run("scrape (no JS render)", conn.scrape, SCRAPE_URL, render_js=False, asp=False, rendering_wait=0)

run("get_document_links", conn.get_document_links, PDF_URL)

run("get_document_links (invalid protocol -> None)", conn.get_document_links, "ftp://example.com/docs")

lines = [
    "# Scrapfly Live Test Report",
    "",
    f"Scrape URL: `{SCRAPE_URL}` | PDF page: `{PDF_URL}`",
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

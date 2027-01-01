"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import config_value, sdk_client, should_skip
except ImportError:
    from _runner import config_value, sdk_client, should_skip

if should_skip("openai"):
    raise SystemExit(0)
conn = sdk_client("openai")
connector = conn

import json
import os
import sys
import traceback
from datetime import UTC, datetime
from pathlib import Path

import requests

for _verb in ("get", "post", "put", "delete"):
    _original = getattr(requests, _verb)

    def _with_timeout(function):
        def wrapper(*args, **kwargs):
            kwargs.setdefault("timeout", 60)
            return function(*args, **kwargs)

        return wrapper

    setattr(requests, _verb, _with_timeout(_original))

API_KEY = config_value("OPENAI_API_KEY", "OpenAI_Key")

MODE = os.environ.get("OPENAI_MODE", "sandbox")

CHAT_MODEL = os.environ.get("OPENAI_CHAT_MODEL", "gpt-4o-mini")

EMBEDDING_MODEL = os.environ.get("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")

if not API_KEY:
    print("OPENAI_API_KEY or info.txt OpenAI_Key must be configured.", flush=True)
    sys.exit(1)

results: list[dict] = []

REPORT_JSON = Path(__file__).resolve().parent / "openai_live_test_report.json"

REPORT_MD = Path(__file__).resolve().parent / "openai_live_test_report.md"


def _truncate(value, limit: int = 2000) -> str:
    text = value if isinstance(value, str) else json.dumps(value, default=str)
    return text[:limit] + ("... [truncated]" if len(text) > limit else "")


def run(name, function, *args, **kwargs):
    entry = {
        "method": name,
        "args": _truncate({"args": args, "kwargs": kwargs}, 400),
    }
    try:
        output = function(*args, **kwargs)
        entry["status"] = "OK"
        entry["response"] = _truncate(output)
        print(f"OK    {name}", flush=True)
        return output
    except requests.HTTPError as error:
        response = error.response
        entry["status"] = f"HTTP {getattr(response, 'status_code', '?')}"
        entry["response"] = getattr(response, "text", "")[:1000]
        print(f"ERR   {name} -> {entry['status']}", flush=True)
    except Exception as error:
        entry["status"] = "EXCEPTION"
        entry["response"] = f"{type(error).__name__}: {error}\n{traceback.format_exc()}"
        print(f"EXC   {name} -> {error}", flush=True)
    finally:
        results.append(entry)
        REPORT_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")
    return None


run(
    "chat",
    conn.chat,
    [{"role": "user", "content": "Reply with exactly: OpenAI connector OK"}],
    model=CHAT_MODEL,
    temperature=0,
    max_tokens=20,
    system="Follow the requested output format exactly.",
)

run(
    "chat_json",
    conn.chat_json,
    [{"role": "user", "content": "Return JSON with status set to ok."}],
    model=CHAT_MODEL,
    temperature=0,
    max_tokens=30,
)

run("embed (single)", conn.embed, "Health Cloud connector smoke test", model=EMBEDDING_MODEL)

run("embed (batch)", conn.embed, ["Health Cloud", "OpenAI connector"], model=EMBEDDING_MODEL)

run("moderate", conn.moderate, "This is a routine healthcare software test.")

ok = sum(1 for entry in results if entry["status"] == "OK")

lines = [
    "# OpenAI Live Test Report",
    "",
    f"- **Run at:** {datetime.now(UTC).isoformat()}",
    f"- **Mode:** {MODE}",
    f"- **Chat model:** {CHAT_MODEL}",
    f"- **Embedding model:** {EMBEDDING_MODEL}",
    f"- **Result:** {ok}/{len(results)} calls returned success",
    "",
    "| Method | Status |",
    "| --- | --- |",
]

for entry in results:
    lines.append(f"| `{entry['method']}` | {entry['status']} |")

lines.extend(["", "## Detailed responses", ""])

for entry in results:
    lines.extend(
        [
            f"### `{entry['method']}` — {entry['status']}",
            "",
            f"**Args:** `{entry['args']}`",
            "",
            "```json",
            entry["response"],
            "```",
            "",
        ]
    )

REPORT_MD.write_text("\n".join(lines), encoding="utf-8")

print(f"\nDONE: {ok}/{len(results)} OK — reports written", flush=True)

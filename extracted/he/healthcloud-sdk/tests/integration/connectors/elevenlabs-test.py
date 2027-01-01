"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import config_value, sdk_client, should_skip
except ImportError:
    from _runner import config_value, sdk_client, should_skip

if should_skip("elevenlabs"):
    raise SystemExit(0)
conn = sdk_client("elevenlabs")
connector = conn

import base64
import json
import os
import sys
import traceback
from pathlib import Path

import requests

for _verb in ("get", "post", "patch", "delete"):
    _orig = getattr(requests, _verb)

    def _mk(f):
        def wrapper(*a, **k):
            k.setdefault("timeout", 40)
            return f(*a, **k)

        return wrapper

    setattr(requests, _verb, _mk(_orig))

API_KEY = config_value("ELEVENLABS_API_KEY", "ElevenLabsAPIKey")

MODE = "sandbox"

VOICE_ID = ""

if not API_KEY:
    print("ELEVENLABS_API_KEY not set and ElevenLabsAPIKey missing from info.txt.", flush=True)
    sys.exit(1)

results = []

REPORT_JSON = Path("elevenlabs_live_test_report.json")

REPORT_MD = Path("elevenlabs_live_test_report.md")


def _redact_binary(obj):
    if isinstance(obj, dict):
        data = dict(obj)
        audio = data.get("audio_base64")
        if isinstance(audio, str):
            try:
                byte_count = len(base64.b64decode(audio))
            except Exception:  # noqa: BLE001
                byte_count = len(audio)
            data["audio_base64"] = f"<base64 audio: {byte_count} bytes>"
        return data
    return obj


def _truncate(obj, limit=2000):
    obj = _redact_binary(obj)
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
    except Exception as e:  # noqa: BLE001
        entry["status"] = "EXCEPTION"
        entry["response"] = f"{type(e).__name__}: {e}\n{traceback.format_exc()}"
        results.append(entry)
        print(f"EXC   {name} -> {e}", flush=True)
    finally:
        REPORT_JSON.write_text(json.dumps(results, indent=2))
    return None


run("get_user", conn.get_user)

voices = run("list_voices", conn.list_voices)

voice_id = VOICE_ID

if not voice_id and isinstance(voices, list) and voices:
    voice_id = voices[0].get("voice_id") or voices[0].get("id")

if voice_id:
    run("get_voice", conn.get_voice, voice_id)
else:
    print("skip  get_voice (no voice id)", flush=True)

run("get_all_agents", conn.get_all_agents)

run("get_all_tools", conn.get_all_tools)

run("get_all_conversations", conn.get_all_conversations)

if os.environ.get("ELEVENLABS_RUN_SYNTHESIZE") == "1" and voice_id:
    run(
        "synthesize",
        conn.synthesize,
        voice_id=voice_id,
        text="HealthCloud ElevenLabs smoke test.",
    )

lines = [
    "# ElevenLabs Live Test Report",
    "",
    f"Mode: `{MODE}`",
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

print(f"\n{ok}/{len(results)} OK - reports written to {REPORT_JSON} and {REPORT_MD}", flush=True)

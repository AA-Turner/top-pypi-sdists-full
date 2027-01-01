"""Package-method integration sequence migrated from HEALTH_CLOUD."""

from __future__ import annotations

try:
    from ._runner import config_value, sdk_client, should_skip
except ImportError:
    from _runner import config_value, sdk_client, should_skip

if should_skip("apple-auth"):
    raise SystemExit(0)
conn = sdk_client("apple-auth")
connector = conn

import json
import os
import secrets
import time
import traceback
import webbrowser
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse

import jwt

REPORT_JSON = Path(__file__).resolve().parent / "apple_auth_live_test_report.json"

REPORT_MD = Path(__file__).resolve().parent / "apple_auth_live_test_report.md"

TEAM_ID = config_value("APPLE_TEAM_ID", "AppleTeamId")

CLIENT_ID = config_value("APPLE_CLIENT_ID", "ApplePatientWebClientId")

KEY_ID = config_value("APPLE_KEY_ID", "ApplePatientWebKeyId")

REDIRECT_URI = config_value("APPLE_REDIRECT_URI", "ApplePatientWebRedirectUri")

PRIVATE_KEY = config_value("APPLE_PRIVATE_KEY", "ApplePatientWebPrivateKey")

AUTH_CODE = os.environ.get("APPLE_AUTH_CODE", "").strip()

CALLBACK_INPUT = os.environ.get("APPLE_CALLBACK_URL", "").strip()

results: list[dict] = []


def record(method: str, status: str, response: str) -> None:
    results.append({"method": method, "status": status, "response": response})
    label = {"OK": "OK  ", "SKIPPED": "SKIP", "ERR": "ERR ", "EXC": "EXC "}.get(status, status)
    print(f"{label}  {method}", flush=True)
    if status not in {"OK", "SKIPPED"}:
        print(f"      {response[:300]}", flush=True)


def save_reports() -> None:
    REPORT_JSON.write_text(json.dumps(results, indent=2), encoding="utf-8")
    lines = [
        "# Apple Auth Live Test Report",
        "",
        f"Run: {datetime.now(UTC).isoformat()}",
        "",
        "| Method | Status | Response |",
        "| --- | --- | --- |",
    ]
    for entry in results:
        response = entry["response"].replace("|", "\\|").replace("\n", " ")[:300]
        lines.append(f"| {entry['method']} | {entry['status']} | {response} |")
    REPORT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_callback(value: str, expected_state: str) -> tuple[str, str | None]:
    value = value.strip()
    if not value:
        return "", None
    if "://" not in value:
        return value, None
    parsed = urlparse(value)
    values = parse_qs(parsed.fragment or parsed.query)
    returned_state = (values.get("state") or [""])[0]
    if returned_state and returned_state != expected_state:
        raise ValueError("Apple callback state does not match the authorization request")
    error = (values.get("error") or [""])[0]
    if error:
        raise ValueError(f"Apple authorization failed: {error}")
    code = (values.get("code") or [""])[0]
    id_token = (values.get("id_token") or [None])[0]
    return code, id_token


def request_authorization() -> tuple[str, str | None]:
    state = secrets.token_urlsafe(24)
    params = {
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "response_type": "code id_token",
        "response_mode": "fragment",
        "state": state,
        "nonce": secrets.token_urlsafe(24),
    }
    authorization_url = "https://appleid.apple.com/auth/authorize?" + urlencode(params)
    print("\nApple login is opening in your browser.", flush=True)
    print("After login, copy the complete redirected URL from the address bar.", flush=True)
    print("If the browser does not open, use this URL:\n", authorization_url, "\n", flush=True)
    webbrowser.open(authorization_url, new=2)
    callback = CALLBACK_INPUT
    if not callback:
        try:
            callback = input("Paste the complete redirected URL here and press Enter:\n> ").strip()
        except EOFError:
            callback = ""
    return parse_callback(callback, state)


missing = [
    name
    for value, name in (
        (TEAM_ID, "AppleTeamId"),
        (CLIENT_ID, "ApplePatientWebClientId"),
        (KEY_ID, "ApplePatientWebKeyId"),
        (REDIRECT_URI, "ApplePatientWebRedirectUri"),
        (PRIVATE_KEY, "ApplePatientWebPrivateKey"),
    )
    if not value
]

if missing:
    reason = "Missing configuration: " + ", ".join(missing)
    for method in ("generate_client_secret", "exchange_code", "decode_id_token"):
        record(method, "SKIPPED", reason)
    save_reports()
    raise SystemExit(0)

print("\n=== generate_client_secret ===", flush=True)

try:
    started = time.time()
    client_secret = connector.generate_client_secret()
    header = jwt.get_unverified_header(client_secret)
    claims = jwt.decode(client_secret, options={"verify_signature": False}, algorithms=["ES256"])
    ttl = claims.get("exp", 0) - claims.get("iat", 0)
    record(
        "generate_client_secret",
        "OK",
        f"Generated in {time.time() - started:.3f}s; alg={header.get('alg')}; ttl={ttl}s",
    )
except Exception as exc:
    record(
        "generate_client_secret",
        "EXC",
        f"{type(exc).__name__}: {exc}\n{traceback.format_exc()[-500:]}",
    )

print("\n=== exchange_code ===", flush=True)

callback_id_token: str | None = None

authorization_code = AUTH_CODE

if not authorization_code:
    try:
        authorization_code, callback_id_token = request_authorization()
    except Exception as exc:
        record("exchange_code", "EXC", f"{type(exc).__name__}: {exc}")

exchange_result: dict | None = None

if authorization_code:
    try:
        started = time.time()
        exchange_result = connector.exchange_code(authorization_code)
        if exchange_result is None:
            record("exchange_code", "ERR", "Apple rejected the authorization code")
        else:
            record(
                "exchange_code",
                "OK",
                f"Completed in {time.time() - started:.3f}s; fields={sorted(exchange_result)}",
            )
    except Exception as exc:
        record("exchange_code", "EXC", f"{type(exc).__name__}: {exc}")
elif not any(entry["method"] == "exchange_code" for entry in results):
    record("exchange_code", "SKIPPED", "No authorization callback was provided")

print("\n=== decode_id_token ===", flush=True)

id_token = (exchange_result or {}).get("id_token") or callback_id_token

if id_token:
    try:
        decoded = connector.decode_id_token(id_token)
        record("decode_id_token", "OK", f"Decoded fields={sorted(decoded)}")
    except Exception as exc:
        record("decode_id_token", "EXC", f"{type(exc).__name__}: {exc}")
else:
    record("decode_id_token", "SKIPPED", "No id_token was returned by Apple")

save_reports()

ok = sum(entry["status"] == "OK" for entry in results)

failed = sum(entry["status"] in {"ERR", "EXC"} for entry in results)

skipped = len(results) - ok - failed

print(f"\nDONE: {ok}/{len(results)} OK  {skipped} SKIPPED  {failed} ERR/EXC", flush=True)

print(f"Reports: {REPORT_JSON}  {REPORT_MD}", flush=True)

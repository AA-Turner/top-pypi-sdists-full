"""
Shared helpers for SDK vendor integration test scripts.
"""

from __future__ import annotations

import json
import os
import sys
import traceback
from pathlib import Path

_PACKAGE_ROOT = Path(__file__).resolve().parents[3]
if str(_PACKAGE_ROOT) not in sys.path:
    sys.path.insert(0, str(_PACKAGE_ROOT))

from healthcloud import HCSDK


def _load_dotenv(path: Path) -> None:
    """Load the local PyCharm test configuration without another dependency."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.lstrip().startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] == '"':
            value = value[1:-1].replace("\\n", "\n").replace('\\"', '"').replace("\\\\", "\\")
        os.environ.setdefault(key.strip(), value)


_load_dotenv(_PACKAGE_ROOT / ".env")
_shared_env = os.environ.get("HC_CONNECTOR_TEST_SHARED_ENV")
if _shared_env:
    shared_path = Path(_shared_env)
    if not shared_path.is_absolute():
        shared_path = (_PACKAGE_ROOT / shared_path).resolve()
    _load_dotenv(shared_path)


_CREDENTIALS: dict[str, dict[str, str]] = {
    "anthropic": {"api_key": "HC_ANTHROPIC_API_KEY"},
    "apple_auth": {
        "team_id": "HC_APPLE_TEAM_ID",
        "client_id": "HC_APPLE_CLIENT_ID",
        "key_id": "HC_APPLE_KEY_ID",
        "redirect_uri": "HC_APPLE_REDIRECT_URI",
        "private_key": "HC_APPLE_PRIVATE_KEY",
    },
    "athena_health": {
        "secret_key": "HC_ATHENA_SECRET_KEY",
        "practice_id": "HC_ATHENA_PRACTICE_ID",
        "department_id": "HC_ATHENA_DEPARTMENT_ID",
        "provider_id": "HC_ATHENA_PROVIDER_ID",
        "mode": "HC_ATHENA_MODE",
    },
    "cal": {"api_key": "HC_CAL_API_KEY"},
    "carequality": {"api_key": "HC_CAREQUALITY_API_KEY", "initiator_url": "HC_CAREQUALITY_INITIATOR_URL"},
    "cms": {"api_key": "HC_CMS_API_KEY"},
    "connecture": {
        "basic_token": "HC_CONNECTURE_BASIC_TOKEN",
        "client_key": "HC_CONNECTURE_CLIENT_KEY",
        "client_secret": "HC_CONNECTURE_CLIENT_SECRET",
    },
    "elevenlabs": {"api_key": "HC_ELEVENLABS_API_KEY"},
    "fedex": {
        "client_id": "HC_FEDEX_CLIENT_ID",
        "client_secret": "HC_FEDEX_CLIENT_SECRET",
        "account_number": "HC_FEDEX_ACCOUNT_NUMBER",
        "mode": "HC_FEDEX_MODE",
    },
    "google_ai": {"api_key": "HC_GOOGLE_AI_API_KEY"},
    "google_places": {"api_key": "HC_GOOGLE_PLACES_API_KEY", "mode": "HC_GOOGLE_PLACES_MODE"},
    "grok": {"api_key": "HC_GROK_API_KEY"},
    "healthie": {
        "secret_key": "HC_HEALTHIE_API_KEY",
        "mode": "HC_HEALTHIE_MODE",
        "shard_id": "HC_HEALTHIE_AUTHORIZATION_SHARD",
    },
    "impilo": {"api_key": "HC_IMPILO_API_KEY"},
    "junction": {"api_key": "HC_JUNCTION_API_KEY"},
    "nppes": {},
    "openai": {"api_key": "HC_OPENAI_API_KEY"},
    "oura": {"client_id": "HC_OURA_CLIENT_ID", "client_secret": "HC_OURA_CLIENT_SECRET", "mode": "HC_OURA_MODE"},
    "plaid": {
        "client_id": "HC_PLAID_CLIENT_ID",
        "secret": "HC_PLAID_SECRET",
        "template_id": "HC_PLAID_TEMPLATE_ID",
        "mode": "HC_PLAID_MODE",
    },
    "quest": {"client_id": "HC_QUEST_CLIENT_ID", "client_secret": "HC_QUEST_CLIENT_SECRET", "mode": "HC_QUEST_MODE"},
    "salesforce": {
        "client_id": "HC_SALESFORCE_CLIENT_ID",
        "client_secret": "HC_SALESFORCE_CLIENT_SECRET",
        "username": "HC_SALESFORCE_USERNAME",
        "password": "HC_SALESFORCE_PASSWORD",
        "mode": "HC_SALESFORCE_MODE",
    },
    "scrapfly": {"api_key": "HC_SCRAPFLY_API_KEY"},
    "senaite": {
        "username": "HC_SENAITE_USERNAME",
        "password": "HC_SENAITE_PASSWORD",
        "base_url": "HC_SENAITE_BASE_URL",
    },
    "sendgrid": {"api_key": "HC_SENDGRID_API_KEY", "mode": "HC_SENDGRID_MODE"},
    "steadymd": {"api_key": "HC_STEADYMD_API_KEY", "mode": "HC_STEADYMD_MODE", "api_url": "HC_STEADYMD_API_URL"},
    "stedi": {"api_key": "HC_STEDI_API_KEY"},
    "stripe": {"api_key": "HC_STRIPE_API_KEY"},
    "twilio": {
        "account_sid": "HC_TWILIO_ACCOUNT_SID",
        "auth_token": "HC_TWILIO_AUTH_TOKEN",
        "from_number": "HC_TWILIO_FROM_NUMBER",
    },
    "uber": {
        "client_id": "HC_UBER_CLIENT_ID",
        "client_secret": "HC_UBER_CLIENT_SECRET",
        "customer_id": "HC_UBER_CUSTOMER_ID",
        "mode": "HC_UBER_MODE",
    },
    "whoop": {"client_id": "HC_WHOOP_CLIENT_ID", "client_secret": "HC_WHOOP_CLIENT_SECRET", "mode": "HC_WHOOP_MODE"},
    "zocdoc": {"api_key": "HC_ZOCDOC_API_KEY"},
    "zus": {"client_id": "HC_ZUS_CLIENT_ID", "client_secret": "HC_ZUS_CLIENT_SECRET", "mode": "HC_ZUS_MODE"},
}

_LEGACY_CONFIG = {
    "AthenaSecretKey": "HC_ATHENA_SECRET_KEY",
    "AthenaPracticeID": "HC_ATHENA_PRACTICE_ID",
    "AthenaDepartmentID": "HC_ATHENA_DEPARTMENT_ID",
    "AthenaProviderID": "HC_ATHENA_PROVIDER_ID",
    "CalAPIKey": "HC_CAL_API_KEY",
    "ConnectureBasicToken": "HC_CONNECTURE_BASIC_TOKEN",
    "ConnectureClientKey": "HC_CONNECTURE_CLIENT_KEY",
    "ConnectureClientSecret": "HC_CONNECTURE_CLIENT_SECRET",
    "ElevenLabsAPIKey": "HC_ELEVENLABS_API_KEY",
    "FedexClientID": "HC_FEDEX_CLIENT_ID",
    "FedexClientSecret": "HC_FEDEX_CLIENT_SECRET",
    "FedexAccountNumber": "HC_FEDEX_ACCOUNT_NUMBER",
    "Gemini_Key": "HC_GOOGLE_AI_API_KEY",
    "GooglePlacesAPIKey": "HC_GOOGLE_PLACES_API_KEY",
    "GrokAPIKey": "HC_GROK_API_KEY",
    "HealthieAPIKey": "HC_HEALTHIE_SECRET_KEY",
    "ImpiloAPIKey": "HC_IMPILO_API_KEY",
    "JunctionApiKey": "HC_JUNCTION_API_KEY",
    "OuraClientId": "HC_OURA_CLIENT_ID",
    "OuraClientSecret": "HC_OURA_CLIENT_SECRET",
    "SFAPIKey": "HC_SALESFORCE_CLIENT_ID",
    "SFAPISecret": "HC_SALESFORCE_CLIENT_SECRET",
    "SFAPIEmail": "HC_SALESFORCE_USERNAME",
    "SFAPIPass": "HC_SALESFORCE_PASSWORD",
    "SenaiteUsername": "HC_SENAITE_USERNAME",
    "SenaitePassword": "HC_SENAITE_PASSWORD",
    "SenaiteAPIURL": "HC_SENAITE_BASE_URL",
    "SteadyMDAPIKey": "HC_STEADYMD_API_KEY",
    "StediApiKey": "HC_STEDI_API_KEY",
    "UberClientId": "HC_UBER_CLIENT_ID",
    "UberClientSecret": "HC_UBER_CLIENT_SECRET",
    "UberCustomerId": "HC_UBER_CUSTOMER_ID",
    "WHOOPClientID": "HC_WHOOP_CLIENT_ID",
    "WHOOPClientSecret": "HC_WHOOP_CLIENT_SECRET",
    "ZusClientID": "HC_ZUS_CLIENT_ID",
    "ZusClientSecret": "HC_ZUS_CLIENT_SECRET",
}

_ENV_ALIASES = {
    "HC_APPLE_TEAM_ID": "HC_APPLE_AUTH_TEAM_ID",
    "HC_APPLE_CLIENT_ID": "HC_APPLE_AUTH_CLIENT_ID",
    "HC_APPLE_KEY_ID": "HC_APPLE_AUTH_KEY_ID",
    "HC_APPLE_REDIRECT_URI": "HC_APPLE_AUTH_REDIRECT_URI",
    "HC_APPLE_PRIVATE_KEY": "HC_APPLE_AUTH_PRIVATE_KEY",
    "HC_HEALTHIE_API_KEY": "HC_HEALTHIE_SECRET_KEY",
    "HC_STEADYMD_API_KEY": "HC_STEADYMD_TOKEN",
}
_CONFIG_VALUE_ALIASES = {
    # The migrated scripts originally used the HEALTH_CLOUD info.txt names.
    # Keep those scripts runnable from PyCharm while the package test .env
    # consistently uses the HC_* names below.
    "APPLE_TEAM_ID": "HC_APPLE_TEAM_ID",
    "APPLE_CLIENT_ID": "HC_APPLE_CLIENT_ID",
    "APPLE_KEY_ID": "HC_APPLE_KEY_ID",
    "APPLE_REDIRECT_URI": "HC_APPLE_REDIRECT_URI",
    "APPLE_PRIVATE_KEY": "HC_APPLE_PRIVATE_KEY",
    "CQ_API_KEY": "HC_CAREQUALITY_API_KEY",
    "CQ_INITIATOR_URL": "HC_CAREQUALITY_INITIATOR_URL",
    "STRIPE_SECRET_KEY": "HC_STRIPE_API_KEY",
}
for target, source in _ENV_ALIASES.items():
    if not os.environ.get(target) and os.environ.get(source):
        os.environ[target] = os.environ[source]
for legacy_name, env_name in _LEGACY_CONFIG.items():
    if not os.environ.get(env_name) and os.environ.get(legacy_name):
        os.environ[env_name] = os.environ[legacy_name]

_OPTIONAL_CREDENTIAL_ARGUMENTS = {"mode", "shard_id", "api_url"}


def config_value(env_name: str, info_name: str, default: str = "") -> str:
    return (
        os.environ.get(env_name)
        or os.environ.get(_CONFIG_VALUE_ALIASES.get(env_name, ""))
        or os.environ.get(f"HC_{env_name}")
        or os.environ.get(_LEGACY_CONFIG.get(info_name, ""), default)
    )


def should_skip(connector: str) -> bool:
    connector = connector.replace("-", "_")
    if os.environ.get(f"HC_{connector.upper()}_SKIP"):
        print(f"SKIP: HC_{connector.upper()}_SKIP is set.", flush=True)
        return True
    if connector not in _CREDENTIALS:
        print(f"SKIP: no package integration configuration for {connector}.", flush=True)
        return True
    missing = [
        env_name
        for argument, env_name in _CREDENTIALS[connector].items()
        if argument not in _OPTIONAL_CREDENTIAL_ARGUMENTS and not os.environ.get(env_name)
    ]
    if missing:
        print(f"SKIP: missing connector credentials: {', '.join(missing)}.", flush=True)
        return True
    return False


def sdk_client(connector_name: str):
    connector_name = connector_name.replace("-", "_")
    environment = os.environ.get("HC_ENVIRONMENT", "dev")
    sdk = HCSDK(
        environment=environment,
        tenant_id=os.environ.get("HC_TENANT_ID"),
        # OIDC access token passthrough; there is no email/password sign-in.
        access_token=os.environ.get("HC_ACCESS_TOKEN"),
        timeout=15,
        connectors_gateway_url=os.environ.get("HC_CONNECTORS_GATEWAY_URL") or None,
    )
    credentials = {
        argument: os.environ[env_name]
        for argument, env_name in _CREDENTIALS[connector_name].items()
        if os.environ.get(env_name)
    }
    if "mode" in _CREDENTIALS[connector_name] and "mode" not in credentials:
        credentials["mode"] = "sandbox"
    return getattr(sdk.connectors, connector_name).create_client(**credentials)


def truncate(obj, limit: int = 1500) -> str:
    text = json.dumps(obj, default=str) if not isinstance(obj, str) else obj
    return text[:limit] + ("... [truncated]" if len(text) > limit else "")


def save_json(results: list[dict], vendor: str) -> Path:
    reports_dir = Path(__file__).resolve().parent / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    path = reports_dir / f"{vendor}_sdk_test_report.json"
    path.write_text(json.dumps(results, indent=2))
    return path


def write_report(results: list[dict], vendor: str, extras: list[str] | None = None) -> tuple[Path, Path]:
    reports_dir = Path(__file__).resolve().parent / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    json_path = reports_dir / f"{vendor}_sdk_test_report.json"
    md_path = reports_dir / f"{vendor}_sdk_test_report.md"

    json_path.write_text(json.dumps(results, indent=2))

    env = os.environ.get("HC_ENVIRONMENT", "dev")
    lines = [
        f"# {vendor.title()} SDK Integration Test Report",
        f"Environment: `{env}`",
        "",
        "| Method | Status |",
        "| --- | --- |",
    ]
    for e in results:
        lines.append(f"| {e['method']} | {e['status']} |")
    if extras:
        lines.append("")
        lines.extend(extras)
    lines.append("")
    for e in results:
        lines.append(f"## {e['method']}")
        lines.append(f"- **status:** {e['status']}")
        lines.append(f"- **args:** `{e['args']}`")
        lines.append("")
        lines.append("```json")
        resp = e["response"] if isinstance(e["response"], str) else json.dumps(e["response"], indent=2)
        lines.append(resp)
        lines.append("```")
        lines.append("")
    md_path.write_text("\n".join(lines))

    ok = sum(1 for e in results if e["status"] == "OK")
    print(f"\n{ok}/{len(results)} OK — {json_path}  {md_path}", flush=True)
    return json_path, md_path


def run(results: list[dict], name: str, fn, *args, **kwargs):
    entry = {"method": name, "args": truncate({"args": args, "kwargs": kwargs}, 300)}
    try:
        out = fn(*args, **kwargs)
        entry["status"] = "OK"
        entry["response"] = truncate(out)
        results.append(entry)
        print(f"OK    {name}", flush=True)
        return out
    except Exception as exc:
        entry["status"] = "EXCEPTION"
        entry["response"] = f"{type(exc).__name__}: {exc}\n{traceback.format_exc()}"
        results.append(entry)
        print(f"EXC   {name} -> {type(exc).__name__}: {exc}", flush=True)
    finally:
        save_json(results, name.split("_")[0] if "_" in name else "partial")
    return None

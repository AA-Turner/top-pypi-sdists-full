"""Explicit live M2M lifecycle; selected only with --m2m-live."""

import json
import os
from pathlib import Path

import pytest
from m2m_scenario import owned_sdk, run_m2m_lifecycle

from healthcloud_tenantadmin import HCTenantAdminSDK


def _require(value, message):
    if not value:
        pytest.fail(message, pytrace=False)


def _configuration(request):
    _require(request.config.getoption("--m2m-live"), "Select --m2m-live explicitly")
    environment = os.environ.get("HC_M2M_ENVIRONMENT")
    _require(environment in {"dev", "uat"}, "Select an allowed M2M environment")
    try:
        fixture = json.loads(os.environ.get("HC_M2M_FIXTURE", ""))
    except ValueError:
        pytest.fail("HC_M2M_FIXTURE must be valid JSON", pytrace=False)
    _require(fixture.get("owned") is True and fixture.get("test_mode") is True, "Owned test-mode fixture is required")
    _require(fixture.get("cleanup_acknowledged") is True, "Revoked token metadata retention must be acknowledged")
    for key in ("tenant_id", "token_name_prefix", "run_tag"):
        _require(fixture.get(key), f"M2M fixture requires {key}")
    scopes = fixture.get("scopes")
    _require(isinstance(scopes, list) and scopes, "M2M fixture requires minimal non-empty scopes")
    creator_token = os.environ.get("HC_M2M_CREATOR_TOKEN")
    _require(creator_token, "HC_M2M_CREATOR_TOKEN is required")
    return environment, fixture, creator_token


def _journal(entry):
    target = Path(os.environ["HC_INTEGRATION_REPORT_DIR"]) / "m2m-cleanup.jsonl"
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(entry, sort_keys=True) + "\n")


def test_m2m_token_lifecycle(request):
    environment, fixture, creator_token = _configuration(request)
    with owned_sdk(
        lambda: HCTenantAdminSDK(
            environment=environment,
            tenant_id=fixture["tenant_id"],
            access_token=creator_token,
        )
    ) as sdk:
        run_m2m_lifecycle(
            sdk.tokens,
            name=f"{fixture['token_name_prefix']}-{fixture['run_tag']}",
            scopes=fixture["scopes"],
            environment=environment,
            journal=_journal,
        )

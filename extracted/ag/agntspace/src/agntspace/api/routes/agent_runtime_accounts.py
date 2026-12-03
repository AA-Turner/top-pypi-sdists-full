"""Owner-controlled subscription-runtime account connection routes."""

from __future__ import annotations

import asyncio
import webbrowser

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from agntspace.agent_execution.accounts import AccountStatus
from agntspace.agent_execution.activation import activate_qualified_runtimes
from agntspace.agent_execution.backends.claude_code import (
    ClaudeCodeAdapterUnavailable,
)
from agntspace.agent_execution.backends.claude_code_transport import (
    ClaudeCodeProbeError,
)
from agntspace.agent_execution.backends.codex_transport import CODEX_CREDENTIAL_SERVICE
from agntspace.agent_execution.claude_code_account import (
    ClaudeCodeVerificationError,
)
from agntspace.agent_execution.claude_code_isolation import (
    ClaudeCodeIsolationError,
)
from agntspace.agent_execution.feature import (
    subscription_agents_enabled,
    subscription_backend_enabled,
)
from agntspace.agent_execution.isolation_qualification import (
    IsolationQualificationError,
    persisted_edit_qualification_matches,
    persisted_qualification_matches,
)
from agntspace.agent_execution.runtime_inventory import (
    claude_code_runtime_inventory,
    codex_runtime_inventory,
)
from agntspace.agent_execution.service import ExecutionUnavailable
from agntspace.agent_execution.siwc import SiwcError

router = APIRouter(prefix="/agent-runtimes", tags=["agent-runtimes"])


class VerifySubscription(BaseModel):
    model: str = Field(min_length=1, max_length=200)


class SubscriptionAgentFeatureUpdate(BaseModel):
    enabled: bool
    backends: list[str] = Field(default_factory=lambda: ["codex"], max_length=8)


def _services(request: Request):  # noqa: ANN202
    accounts = getattr(request.app.state, "agent_execution_accounts", None)
    siwc = getattr(request.app.state, "codex_siwc", None)
    if accounts is None or siwc is None:
        raise HTTPException(status_code=503, detail={"code": "runtime_accounts_unavailable"})
    return accounts, siwc


def _codex_credential_ready(request: Request) -> bool:
    """Fail closed when a copied account row outlives its local SIWC token."""
    credential_store = getattr(request.app.state, "credential_store", None)
    get_credential = getattr(credential_store, "get", None)
    if not callable(get_credential):
        return False
    try:
        refresh = getattr(credential_store, "refresh_if_changed", None)
        if callable(refresh):
            refresh()
        credential = get_credential(CODEX_CREDENTIAL_SERVICE) or {}
    except Exception:  # noqa: BLE001 - unavailable credential storage must fail closed
        return False
    return (
        isinstance(credential, dict)
        and credential.get("auth_mode") == "siwc"
        and bool(credential.get("access_token"))
        and not bool(credential.get("api_key"))
    )


def _claude_probe_script(request: Request):  # noqa: ANN202
    qualifier = getattr(request.app.state, "claude_code_isolation_qualifier", None)
    return getattr(qualifier, "probe_script", None)


def _account_view(
    account,
    *,
    backend: str = "codex",
    isolation_qualified: bool = False,
    edit_isolation_qualified: bool = False,
    credential_ready: bool = True,
) -> dict:  # noqa: ANN001
    if account is None:
        return {
            "backend": backend,
            "status": AccountStatus.DISCONNECTED.value,
            "connected": False,
            "inference_verified": False,
            "isolation_qualified": False,
            "billing": "unknown",
            "account_label": "",
            "reason_code": "disconnected",
            "readiness_evidence": "not-connected",
            "model": "",
            "edit_isolation_qualified": False,
        }
    if backend == "codex" and not credential_ready:
        return {
            "backend": backend,
            "status": AccountStatus.LOGIN_REQUIRED.value,
            "connected": False,
            "inference_verified": False,
            "isolation_qualified": False,
            "billing": account.billing.value,
            "account_label": "",
            "reason_code": "auth_required",
            "readiness_evidence": "siwc-credential-missing; sign-in-required",
            "model": "",
            "verified_at": None,
            "quota": {},
            "edit_isolation_qualified": False,
        }
    return {
        "backend": account.backend,
        "status": account.status.value,
        "connected": account.status != AccountStatus.DISCONNECTED,
        "inference_verified": bool(account.verified_at and account.model),
        "isolation_qualified": isolation_qualified,
        "billing": account.billing.value,
        "account_label": account.account_ref,
        "reason_code": account.reason_code,
        "readiness_evidence": account.readiness_evidence,
        "model": account.model,
        "verified_at": account.verified_at,
        "quota": account.quota,
        "edit_isolation_qualified": edit_isolation_qualified,
    }


@router.get("/accounts")
async def runtime_accounts(request: Request) -> dict:
    accounts, _siwc = _services(request)
    account = await accounts.get("codex")
    claude_account = await accounts.get("claude_code")
    credential_ready = _codex_credential_ready(request)
    settings = getattr(request.app.state, "settings", None)
    read_qualified = bool(
        account is not None
        and settings is not None
        and persisted_qualification_matches(account, vault_dir=settings.vault_dir)
    )
    edit_qualified = bool(
        account is not None
        and settings is not None
        and persisted_edit_qualification_matches(
            account, vault_dir=settings.vault_dir
        )
    )
    service = request.app.state.agent_execution_service
    inventory = await codex_runtime_inventory(
        account,
        vault_dir=settings.vault_dir,
    )
    claude_inventory = await claude_code_runtime_inventory(
        claude_account,
        vault_dir=settings.vault_dir,
        probe_script=_claude_probe_script(request),
    )
    state_reader = getattr(service, "runtime_state", None)
    state = state_reader() if state_reader is not None else {
        "active_attempt_ids": (),
        "starting": 0,
    }
    return {
        "accounts": [
            _account_view(
                account,
                backend="codex",
                isolation_qualified=read_qualified,
                edit_isolation_qualified=edit_qualified,
                credential_ready=credential_ready,
            ),
            _account_view(
                claude_account,
                backend="claude_code",
                isolation_qualified=claude_inventory["read_isolation_qualified"],
                edit_isolation_qualified=False,
            ),
        ],
        "feature": {
            "enabled": subscription_agents_enabled(settings),
            "backends": list(getattr(settings, "subscription_agent_backends", [])),
            "active_attempts": len(state["active_attempt_ids"]),
            "change_ready": not state["active_attempt_ids"] and not state["starting"],
        },
        "runtimes": [inventory, claude_inventory],
    }


async def _activate_enabled_runtimes(request: Request) -> list[str]:
    settings = request.app.state.settings
    enabled_backends = tuple(
        backend
        for backend in ("codex", "claude_code")
        if subscription_backend_enabled(settings, backend)
    )
    if not enabled_backends:
        return []
    accounts, _siwc = _services(request)
    return await activate_qualified_runtimes(
        request.app.state.agent_execution_service,
        accounts,
        request.app.state.credential_store,
        profiles_root=settings.vault_dir / "runtime-profiles",
        tool_session_factory=getattr(
            request.app.state, "agent_execution_tool_session_factory", None
        ),
        supported_operations=("recall:read", "workspace:read", "workspace:write"),
        enabled_backends=enabled_backends,
        claude_probe_script=_claude_probe_script(request),
    )


@router.post("/feature")
async def update_subscription_agent_feature(
    request: Request,
    body: SubscriptionAgentFeatureUpdate,
) -> dict:
    normalized = sorted({value.strip().lower() for value in body.backends if value.strip()})
    if body.enabled and not set(normalized).issubset({"codex", "claude_code"}):
        raise HTTPException(
            status_code=422,
            detail={"code": "unsupported_subscription_backend"},
        )
    if not normalized:
        normalized = ["codex"]
    settings_service = getattr(request.app.state, "settings_service", None)
    if settings_service is None:
        raise HTTPException(status_code=503, detail={"code": "settings_unavailable"})
    service = request.app.state.agent_execution_service
    settings = request.app.state.settings

    if not body.enabled:
        settings_service.update_section(
            "subscription_agents", {"enabled": False, "backends": normalized}
        )
        settings.subscription_agents_enabled = False
        settings.subscription_agent_backends = normalized
        stopped = await service.emergency_stop()
        return {
            "enabled": False,
            "backends": normalized,
            "stopped_attempt_ids": list(stopped),
            "history_preserved": True,
            "artifacts_preserved": True,
        }

    state_reader = getattr(service, "runtime_state", None)
    state = state_reader() if state_reader is not None else {
        "active_attempt_ids": (),
        "starting": 0,
        "registered_backends": (),
    }
    if state["active_attempt_ids"] or state["starting"]:
        raise HTTPException(status_code=409, detail={"code": "backend_busy"})
    for backend in set(state.get("registered_backends", ())) - set(normalized):
        try:
            await service.quiesce_backend(backend)
        except ExecutionUnavailable as exc:
            raise HTTPException(
                status_code=409,
                detail={"code": exc.reason_code},
            ) from exc

    settings_service.update_section(
        "subscription_agents", {"enabled": True, "backends": normalized}
    )
    settings.subscription_agents_enabled = True
    settings.subscription_agent_backends = normalized
    service.resume_after_emergency()
    try:
        activated = await _activate_enabled_runtimes(request)
    except Exception:
        settings_service.update_section(
            "subscription_agents", {"enabled": False, "backends": normalized}
        )
        settings.subscription_agents_enabled = False
        await service.emergency_stop()
        raise
    return {
        "enabled": True,
        "backends": normalized,
        "activated": activated,
        "history_preserved": True,
        "artifacts_preserved": True,
    }


@router.get("/codex/models")
async def codex_subscription_models(request: Request) -> dict:
    verifier = getattr(request.app.state, "codex_subscription_verifier", None)
    if verifier is None:
        raise HTTPException(status_code=503, detail={"code": "subscription_verifier_unavailable"})
    try:
        models = await verifier.list_models()
    except Exception as exc:
        reason = getattr(exc, "reason_code", "subscription_catalog_failed")
        raise HTTPException(status_code=409, detail={"code": reason}) from exc
    return {"models": [model.__dict__ for model in models]}


@router.post("/codex/verify")
async def verify_codex_subscription(request: Request, body: VerifySubscription) -> dict:
    verifier = getattr(request.app.state, "codex_subscription_verifier", None)
    if verifier is None:
        raise HTTPException(status_code=503, detail={"code": "subscription_verifier_unavailable"})
    service = request.app.state.agent_execution_service
    try:
        await service.quiesce_backend("codex")
    except ExecutionUnavailable as exc:
        raise HTTPException(status_code=409, detail={"code": exc.reason_code}) from exc
    try:
        return await verifier.verify(body.model)
    except Exception as exc:
        reason = getattr(exc, "reason_code", "subscription_verification_failed")
        request_id = getattr(exc, "request_id", "")
        raise HTTPException(
            status_code=409,
            detail={"code": reason, "request_id": request_id},
        ) from exc
    finally:
        try:
            await _activate_enabled_runtimes(request)
        finally:
            service.end_backend_maintenance("codex")


@router.post("/codex/oauth/start")
async def start_codex_oauth(request: Request) -> dict:
    _accounts, siwc = _services(request)
    port = request.url.port or 8000
    redirect_uri = f"http://127.0.0.1:{port}/api/agent-runtimes/codex/auth/callback"
    try:
        authorization_url = siwc.begin(redirect_uri=redirect_uri)
    except SiwcError as exc:
        raise HTTPException(status_code=409, detail={"code": str(exc)}) from exc
    opened = await asyncio.to_thread(webbrowser.open, authorization_url)
    return {
        "started": True,
        "browser_opened": bool(opened),
        "message": "Continue in the system browser. Login does not verify inference access.",
    }


@router.post("/codex/qualify-isolation")
async def qualify_codex_isolation(request: Request) -> dict:
    qualifier = getattr(request.app.state, "codex_isolation_qualifier", None)
    if qualifier is None:
        raise HTTPException(status_code=503, detail={"code": "isolation_qualifier_unavailable"})
    service = request.app.state.agent_execution_service
    _accounts, _siwc = _services(request)
    try:
        await service.quiesce_backend("codex")
    except ExecutionUnavailable as exc:
        raise HTTPException(status_code=409, detail={"code": exc.reason_code}) from exc
    try:
        if not _codex_credential_ready(request):
            raise HTTPException(status_code=409, detail={"code": "auth_required"})
        result = await qualifier.qualify()
        activated = await _activate_enabled_runtimes(request)
        return {"accepted": result.accepted, "runtime_version": result.runtime_version,
                "runtime_profile": result.evidence["runtime_profile"],
                "activated": "codex" in activated, "evidence": result.evidence}
    except IsolationQualificationError as exc:
        raise HTTPException(status_code=409, detail={"code": exc.reason_code}) from exc
    finally:
        service.end_backend_maintenance("codex")


@router.post("/codex/qualify-edit-isolation")
async def qualify_codex_edit_isolation(request: Request) -> dict:
    qualifier = getattr(request.app.state, "codex_isolation_qualifier", None)
    if qualifier is None:
        raise HTTPException(status_code=503, detail={"code": "isolation_qualifier_unavailable"})
    service = request.app.state.agent_execution_service
    _accounts, _siwc = _services(request)
    try:
        await service.quiesce_backend("codex")
    except ExecutionUnavailable as exc:
        raise HTTPException(status_code=409, detail={"code": exc.reason_code}) from exc
    try:
        if not _codex_credential_ready(request):
            raise HTTPException(status_code=409, detail={"code": "auth_required"})
        result = await qualifier.qualify_edit()
        activated = await _activate_enabled_runtimes(request)
        return {
            "accepted": result.accepted,
            "runtime_version": result.runtime_version,
            "runtime_profile": result.evidence["runtime_profile"],
            "activated": "codex" in activated,
            "evidence": result.evidence,
        }
    except IsolationQualificationError as exc:
        await _activate_enabled_runtimes(request)
        raise HTTPException(status_code=409, detail={"code": exc.reason_code}) from exc
    finally:
        service.end_backend_maintenance("codex")


@router.post("/codex/refresh")
async def refresh_codex_account(request: Request) -> dict:
    _accounts, siwc = _services(request)
    service = request.app.state.agent_execution_service
    try:
        await service.quiesce_backend("codex")
    except ExecutionUnavailable as exc:
        raise HTTPException(status_code=409, detail={"code": exc.reason_code}) from exc
    try:
        refreshed = await siwc.refresh()
    except SiwcError as exc:
        raise HTTPException(status_code=409, detail={"code": str(exc)}) from exc
    finally:
        activated = await _activate_enabled_runtimes(request)
        if not activated:
            service.end_backend_maintenance("codex")
    return refreshed


@router.post("/codex/disconnect")
async def disconnect_codex_account(request: Request) -> dict:
    _accounts, siwc = _services(request)
    service = request.app.state.agent_execution_service
    try:
        await service.quiesce_backend("codex")
    except ExecutionUnavailable as exc:
        raise HTTPException(status_code=409, detail={"code": exc.reason_code}) from exc
    try:
        remote_confirmed = await siwc.disconnect()
    finally:
        service.end_backend_maintenance("codex")
    return {
        "disconnected": True,
        "remote_revocation_confirmed": remote_confirmed,
        "message": (
            "Signed out locally and revoked the renewable ChatGPT session."
            if remote_confirmed
            else "Signed out locally; remote revocation was not confirmed. Disconnect AgntSpace in ChatGPT Settings if needed."
        ),
    }


@router.post("/claude-code/refresh")
async def refresh_claude_code_account(request: Request) -> dict:
    """Detect the user's direct Claude login without handling its credentials."""
    probe = getattr(request.app.state, "claude_code_account_probe", None)
    if probe is None:
        raise HTTPException(
            status_code=503,
            detail={"code": "claude_account_probe_unavailable"},
        )
    service = request.app.state.agent_execution_service
    try:
        await service.quiesce_backend("claude_code")
    except ExecutionUnavailable as exc:
        raise HTTPException(
            status_code=409,
            detail={"code": exc.reason_code},
        ) from exc
    try:
        return await probe.refresh()
    except (ClaudeCodeAdapterUnavailable, ClaudeCodeProbeError) as exc:
        raise HTTPException(status_code=409, detail={"code": str(exc)}) from exc
    finally:
        service.end_backend_maintenance("claude_code")


@router.post("/claude-code/verify")
async def verify_claude_code_subscription(request: Request) -> dict:
    """Run one explicit, bounded turn through direct Claude-plan authentication."""
    verifier = getattr(request.app.state, "claude_code_subscription_verifier", None)
    if verifier is None:
        raise HTTPException(
            status_code=503,
            detail={"code": "claude_subscription_verifier_unavailable"},
        )
    service = request.app.state.agent_execution_service
    try:
        await service.quiesce_backend("claude_code")
    except ExecutionUnavailable as exc:
        raise HTTPException(
            status_code=409,
            detail={"code": exc.reason_code},
        ) from exc
    try:
        return await verifier.verify()
    except ClaudeCodeVerificationError as exc:
        raise HTTPException(
            status_code=409,
            detail={"code": exc.reason_code},
        ) from exc
    finally:
        service.end_backend_maintenance("claude_code")


@router.post("/claude-code/qualify-isolation")
async def qualify_claude_code_isolation(request: Request) -> dict:
    qualifier = getattr(request.app.state, "claude_code_isolation_qualifier", None)
    if qualifier is None:
        raise HTTPException(
            status_code=503,
            detail={"code": "claude_isolation_qualifier_unavailable"},
        )
    service = request.app.state.agent_execution_service
    try:
        await service.quiesce_backend("claude_code")
    except ExecutionUnavailable as exc:
        raise HTTPException(
            status_code=409,
            detail={"code": exc.reason_code},
        ) from exc
    try:
        result = await qualifier.qualify()
        activated = await _activate_enabled_runtimes(request)
        return {
            "accepted": result.accepted,
            "runtime_version": result.runtime_version,
            "runtime_profile": result.evidence["runtime_profile"],
            "activated": "claude_code" in activated,
            "evidence": result.evidence,
        }
    except ClaudeCodeIsolationError as exc:
        raise HTTPException(
            status_code=409,
            detail={"code": exc.reason_code},
        ) from exc
    finally:
        service.end_backend_maintenance("claude_code")


@router.get("/codex/auth/callback", response_class=HTMLResponse)
async def complete_codex_oauth(
    request: Request,
    state: str = Query(default=""),
    code: str = Query(default=""),
    client_id: str = Query(default=""),
    error: str = Query(default=""),
) -> HTMLResponse:
    _accounts, siwc = _services(request)
    if error or not state or not code:
        return HTMLResponse(
            "<h1>Codex was not connected</h1><p>Authorization was cancelled or incomplete. "
            '<a href="/llm">Return to My models</a>.</p>',
            status_code=400,
        )
    try:
        await siwc.complete(
            state=state,
            code=code,
            issued_client_id=client_id,
        )
    except SiwcError as exc:
        return HTMLResponse(
            "<h1>Codex was not connected</h1><p>The sign-in response could not be "
            f'verified ({str(exc)}). <a href="/llm">Return to My models</a>.</p>',
            status_code=400,
        )
    return HTMLResponse(
        "<h1>ChatGPT account connected</h1><p>Identity and permission were verified. "
        "AgntSpace will still verify a completed subscription inference before Codex can run. "
        '<a href="/llm">Return to My models</a>.</p>'
    )

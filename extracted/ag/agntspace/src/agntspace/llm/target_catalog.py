"""Provider-neutral model target catalogue.

The legacy model catalogue groups picker rows into ``cloud`` and ``local``.
MCA1 needs a stable identity for the *way* a model is reached as well: API,
subscription runtime, or a local endpoint.  This module adds that identity
without changing routing or probing providers.

Catalogue construction is deterministic and side-effect free.  Readiness is
derived only from already-observed configuration/health; it never spends
tokens, opens an OAuth flow, imports another application's credentials, or
claims that a successful login proves inference access.
"""

from __future__ import annotations

import json
from typing import Any

from agntspace.llm.ollama_discovery import is_chat_capable

CATALOG_SCHEMA_VERSION = 1

_RUNTIME_READINESS = frozenset({  # arch:deterministic — public target-readiness schema vocabulary, not routing strategy
    "ready",
    "login_required",
    "quota_limited",
    "offline",
    "not_installed",
    "unknown",
    "incompatible",
})
_RUNTIME_BILLING = frozenset({"subscription", "api", "free", "unknown"})  # arch:deterministic — public billing-class schema vocabulary, not routing strategy


def _public_runtime_evidence(value: object) -> str:
    """Project stored runtime evidence into a compact, secret-safe label.

    Isolation qualification records are intentionally detailed in the owning
    account store.  The shared model catalogue is consumed directly by UI
    cards and must not turn that machine record into a multi-kilobyte label.
    Keep the full record at its audit source and expose only the qualification
    result, profile and staged-edit result here.
    """
    text = str(value or "").strip()
    if not text:
        return "runtime-observation"
    try:
        record = json.loads(text)
    except (TypeError, ValueError):
        return text[:240]
    if not isinstance(record, dict):
        return text[:240]
    profile = str(record.get("runtime_profile") or "runtime-isolation").strip()
    accepted = bool(record.get("accepted"))
    if not accepted:
        reason = str(record.get("reason_code") or "qualification-failed").strip()
        return f"{profile} not qualified; {reason}"[:240]
    summary = [f"{profile} qualified", "hostile-canaries-passed"]
    edit = record.get("edit_qualification")
    if isinstance(edit, dict) and edit.get("accepted"):
        edit_profile = str(edit.get("runtime_profile") or "staged-edit").strip()
        summary.append(f"{edit_profile} qualified")
    return "; ".join(summary)[:240]


def model_from_target_id(target_id: str) -> str | None:
    """Return the native model encoded by an API/local target identity.

    Runtime targets are task-execution backends, not native provider model
    strings, and deliberately return ``None`` here.
    """
    if target_id.startswith("api:"):
        parts = target_id.split(":", 2)
        return parts[2] if len(parts) == 3 and parts[2] else None
    if target_id.startswith("subscription:"):
        parts = target_id.split(":", 2)
        return parts[2] if len(parts) == 3 and parts[2] else None
    if target_id.startswith("local:"):
        parts = target_id.split(":", 3)
        return parts[3] if len(parts) == 4 and parts[3] else None
    if target_id.startswith("node:"):
        parts = target_id.split(":", 3)
        return f"{parts[2]}/{parts[3]}" if len(parts) == 4 and all(parts[2:]) else None
    return None


def _capabilities(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "tool_calling": row.get("tool_calling", "unknown"),
        "vision": row.get("vision", "unknown"),
        "ctx_window": int(row.get("ctx_window") or 0),
        "evidence": "model-routing-config",
    }


def _provider_connected(credential_store: object | None, provider: str) -> bool:
    """Return only whether an exact provider credential record exists.

    Do not read or return credential values.  A record means ``configured``,
    not that entitlement or live inference has been verified.
    """
    if credential_store is None:
        return False
    try:
        has = getattr(credential_store, "has", None)
        if callable(has):
            return bool(has(provider))
        services = getattr(credential_store, "list_services", lambda: [])()
        return provider in services
    except Exception:
        return False


def build_native_model_catalog(
    model_router: object | None,
    installed_names: list[str],
) -> dict[str, Any]:
    """Build legacy cloud/local rows from one non-probing snapshot."""

    def capabilities(model: str) -> dict[str, Any]:
        if model_router is None:
            return {"tool_calling": "unknown", "vision": "unknown", "ctx_window": 0}
        try:
            return {
                "tool_calling": model_router.capability("tool_calling", model=model),
                "vision": model_router.capability("vision", model=model),
                "ctx_window": model_router.context_window(model=model),
            }
        except Exception:
            return {"tool_calling": "unknown", "vision": "unknown", "ctx_window": 0}

    cloud_names: set[str] = set()
    try:
        profiles = getattr(model_router, "_profiles", {}) or {}
        for profile_block in profiles.values():
            if not isinstance(profile_block, dict):
                continue
            for provider, tiers in profile_block.items():
                if provider in ("local", "ollama") or not isinstance(tiers, dict):
                    continue
                for model_name in tiers.values():
                    if isinstance(model_name, str) and model_name.strip():
                        name = model_name if "/" in model_name else f"{provider}/{model_name}"
                        if not name.startswith("ollama/"):
                            cloud_names.add(name)
    except Exception:
        pass
    cloud = [
        {
            "name": name,
            "provider": name.split("/", 1)[0],
            "kind": "cloud",
            "billing": "paid",
            **capabilities(name),
        }
        for name in sorted(cloud_names)
    ]

    auto_model: str | None = None
    suggest = ""
    local_rows: list[dict[str, Any]] = []
    if model_router is not None and hasattr(model_router, "catalog_for_installed"):
        try:
            view = model_router.catalog_for_installed(installed_names)
            if isinstance(view, dict):
                local_rows = list(view.get("local_rows") or [])
                auto = view.get("auto_model")
                auto_model = auto if isinstance(auto, str) and auto else None
                suggest = str(view.get("suggest_pull") or "")
        except Exception:
            local_rows = []
    if not local_rows:
        for raw in installed_names:
            name = raw if raw.startswith("ollama/") else f"ollama/{raw}"
            local_rows.append({
                "name": name,
                "installed": True,
                "billing": "free",
                "pull": "",
            })
    local = [
        {
            "name": row["name"],
            "provider": "ollama",
            "kind": "local",
            "installed": bool(row.get("installed")),
            "billing": row.get("billing") or "free",
            "pull": row.get("pull") or "",
            **capabilities(row["name"]),
        }
        for row in local_rows
        if isinstance(row, dict) and row.get("name")
    ]
    return {
        "cloud": cloud,
        "local": local,
        "auto_model": auto_model,
        "suggest_pull": suggest,
    }


def build_model_targets(
    *,
    cloud: list[dict[str, Any]],
    local: list[dict[str, Any]],
    active_provider: str = "",
    active_model: str = "",
    active_healthy: bool | None = None,
    credential_store: object | None = None,
    machine_id: str = "owner",
    runtimes: list[dict[str, Any]] | None = None,
    paired_nodes: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Create stable target rows from the existing picker catalogue.

    ``active_healthy`` is optional observed state.  It can make the configured
    active API target ready/offline. A saved-key inference diagnostic can
    also qualify its exact API model. Other configured targets remain unknown. Local targets
    use Ollama discovery's installed state and never imply cloud access.
    """
    targets: list[dict[str, Any]] = []
    active_provider = active_provider.strip().lower()
    active_model = active_model.strip()
    refresh = getattr(credential_store, "refresh_if_changed", None)
    if callable(refresh):
        refresh()
    probe = getattr(credential_store, "inference_probe_current", None)

    for row in cloud:
        name = str(row.get("name") or "").strip()
        provider = str(row.get("provider") or "").strip().lower()
        if not name or not provider:
            continue
        configured = _provider_connected(credential_store, provider)
        is_active = provider == active_provider and (
            name == active_model or name == f"{provider}/{active_model}"
        )
        if is_active and active_healthy is not None:
            readiness = "ready" if active_healthy else "offline"
            evidence = "observed-active-provider-health"
        elif configured and callable(probe) and probe(provider, name) is True:
            readiness = "ready"
            evidence = "observed-saved-key-inference"
        elif configured:
            readiness = "unknown"
            evidence = "credential-record-present; inference-not-probed"
        else:
            readiness = "login_required"
            evidence = "no-provider-credential-record"
        targets.append({
            "id": f"api:{provider}:{name}",
            "model": name,
            "provider": provider,
            "access": "api",
            "billing": "api",
            "location": "cloud",
            "machine": None,
            "account_ref": provider if configured else None,
            "readiness": readiness,
            "readiness_evidence": evidence,
            "capabilities": _capabilities(row),
            "selectable": readiness == "ready",
        })

    for row in local:
        name = str(row.get("name") or "").strip()
        provider = str(row.get("provider") or "ollama").strip().lower()
        if not name:
            continue
        installed = bool(row.get("installed", True))
        chat_capable = provider != "ollama" or is_chat_capable(name)
        readiness = ("ready" if installed else "not_installed") if chat_capable else "incompatible"
        paid_proxy = row.get("billing") == "paid"
        targets.append({
            "id": f"local:{machine_id}:{provider}:{name}",
            "model": name,
            "provider": provider,
            "access": "local_endpoint",
            "billing": "api" if paid_proxy else "free",
            "location": "cloud" if paid_proxy else "this_machine",
            "machine": None if paid_proxy else machine_id,
            "account_ref": None,
            "readiness": readiness,
            "readiness_evidence": (
                "installed-model-discovery" if installed else "catalogued-but-not-installed"
            ) if chat_capable else "model-not-chat-capable",
            "capabilities": _capabilities(row),
            "selectable": installed and chat_capable,
        })

    for machine in paired_nodes or []:
        machine_id_value = str(machine.get("id") or "").strip()
        machine_name = str(machine.get("name") or machine_id_value).strip()
        inference = machine.get("inference")
        if not machine_id_value or not isinstance(inference, dict):
            continue
        compatible = inference.get("schema_version") == 1 and inference.get("provider") == "ollama"
        online = bool(machine.get("online"))
        error = str(inference.get("error") or "").strip()
        models = inference.get("models") if isinstance(inference.get("models"), list) else []
        for raw_model in models:
            model = str(raw_model or "").strip()
            if not model:
                continue
            chat_capable = is_chat_capable(model)
            paid_proxy = model.endswith(":cloud")
            readiness = "ready" if compatible and online and not error else (
                "incompatible" if not compatible else "offline"
            )
            if compatible and not chat_capable:
                readiness = "incompatible"
            targets.append({
                "id": f"node:{machine_id_value}:ollama:{model}",
                # Keep the provider-qualified model vocabulary used by native
                # routing. The target ID still carries the node and raw Ollama
                # tag used by PairedNodeProvider.
                "model": f"ollama/{model}",
                "provider": "ollama",
                "access": "paired_node",
                "billing": "api" if paid_proxy else "free",
                "location": "cloud" if paid_proxy else "remote_node",
                "machine": machine_id_value,
                "machine_name": machine_name,
                "account_ref": machine_id_value,
                "readiness": readiness,
                "readiness_evidence": "model-not-chat-capable" if compatible and not chat_capable else error or (
                    "paired-agent-observed-installed-model"
                    if readiness == "ready"
                    else "paired-agent-offline"
                ),
                "capabilities": {
                    "tool_calling": "unknown",
                    "vision": "unknown",
                    "ctx_window": 0,
                    "evidence": "paired-agent-ollama-discovery",
                },
                "selectable": readiness == "ready",
            })

    for row in runtimes or []:
        backend = str(row.get("backend") or "").strip().lower()
        model = str(row.get("model") or "").strip()
        runtime_id = str(row.get("runtime_id") or "").strip()
        if not backend or not model or not runtime_id:
            continue
        readiness = str(row.get("readiness") or "unknown").strip().lower()
        if readiness not in _RUNTIME_READINESS:
            readiness = "unknown"
        billing = str(row.get("billing") or "unknown").strip().lower()
        if billing not in _RUNTIME_BILLING:
            billing = "unknown"
        account_ref = str(row.get("account_ref") or "").strip() or None
        machine = str(row.get("machine") or machine_id).strip() or machine_id
        quota = row.get("quota") if isinstance(row.get("quota"), dict) else {}
        quota_view = {
            key: quota.get(key)
            for key in ("status", "freshness", "resets_at")
            if quota.get(key) not in (None, "")
        }
        capabilities = row.get("capabilities")
        if not isinstance(capabilities, dict):
            capabilities = {}
        operations = capabilities.get("operations")
        if not isinstance(operations, (list, tuple)):
            operations = ()
        public_evidence = _public_runtime_evidence(row.get("readiness_evidence"))
        # A verified Codex/ChatGPT account exposes two intentionally distinct
        # choices: the isolated Codex agent runtime below, and native
        # Responses inference inside AgntSpace's existing memory/contract/tool
        # loop. They share account evidence but never share target identity.
        if backend == "codex" and billing == "subscription":
            direct_readiness = readiness
            if (
                row.get("verified_at")
                and row.get("readiness_evidence") != "subscription-agents-disabled"
                and direct_readiness not in {
                "login_required", "quota_limited", "offline"
                }
            ):
                direct_readiness = "ready"
            native_model = model if "/" in model else f"openai/{model}"
            targets.append({
                "id": f"subscription:openai:{native_model}",
                "model": native_model,
                "provider": "openai",
                "access": "subscription_inference",
                "billing": "subscription",
                "location": "cloud",
                "machine": machine,
                "account_ref": account_ref,
                "quota": quota_view,
                "readiness": direct_readiness,
                "readiness_evidence": (
                    "siwc-response.completed; selected-model-verified"
                    if direct_readiness == "ready"
                    else str(row.get("readiness_evidence") or "").strip()
                    or "subscription-inference-not-verified"
                ),
                "capabilities": {
                    "tool_calling": "supported",
                    "operations": ["native_inference"],
                    "vision": "account_model_dependent",
                    "ctx_window": 0,
                    "evidence": "siwc-responses-completed",
                },
                "selectable": direct_readiness == "ready",
            })
        targets.append({
            "id": f"runtime:{backend}:{runtime_id}:{model}",
            "model": model,
            "provider": str(row.get("provider") or backend).strip().lower(),
            "access": "subscription_runtime",
            "billing": billing,
            # The vendor runtime process is local, but subscription inference
            # is performed by the provider. ``machine`` separately identifies
            # where the isolated runtime is hosted.
            "location": "cloud",
            "machine": machine,
            "account_ref": account_ref,
            "runtime": {
                "backend": backend,
                "id": runtime_id,
                "version": str(row.get("version") or "").strip() or None,
                "profile": str(row.get("profile") or "").strip() or None,
            },
            "quota": quota_view,
            "readiness": readiness,
            "readiness_evidence": public_evidence,
            "capabilities": {
                "tool_calling": capabilities.get("tool_calling", "unknown"),
                "operations": sorted({
                    str(operation) for operation in operations if str(operation).strip()
                }),
                "vision": capabilities.get("vision", "unknown"),
                "ctx_window": int(capabilities.get("ctx_window") or 0),
                "evidence": _public_runtime_evidence(
                    capabilities.get("evidence") or public_evidence
                ),
            },
            "selectable": readiness == "ready",
        })

    return targets

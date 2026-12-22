"""Multi-provider registry + transparent routing facade (free-model slice 3).

The free-model feature lets a slot/agent/skill pin a task to ANY provider's
model. Today every service holds ONE provider (built by ``get_provider``). To
let, say, ``ingest`` run on local Ollama while ``vision`` runs on Gemini and
chat stays on Claude — all live at once — two pieces:

``ProviderRegistry`` lazily builds + caches ONE provider per provider-name
(``anthropic`` / ``openai`` / ``gemini`` / ``ollama`` / …), reusing the same
credential + config wiring as ``get_provider``. Missing key → a stub that
surfaces the actionable "set your key" message (never a raw 401); construction
never raises.

``RoutingProvider`` is the transparent facade every service holds as
``self._llm``. Its routing is deliberately minimal:

  * ``model=None``                       → the ACTIVE provider, unchanged.
  * ``model`` of the active provider     → the ACTIVE provider (its existing
                                           per-call ``model=`` override path —
                                           already correct + tested, and keeps
                                           the active provider's env key /
                                           vision routing / credential pool).
  * ``model`` of a DIFFERENT provider    → the registry's provider for it.

So when nothing is assigned (the default), or only same-provider model
overrides fire, behavior is byte-identical to today. The registry is reached
ONLY for genuine cross-provider routing — the smallest possible new surface.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from dataclasses import replace
from typing import Any

from agntspace.llm.attribution import InferenceAttribution
from agntspace.llm.base import (
    ImageContent,
    LLMError,
    LLMProvider,
    LLMResponse,
    Message,
    StreamChunk,
)
from agntspace.llm.factory import _StubProvider
from agntspace.llm.ollama_discovery import OLLAMA_BASE
from agntspace.llm.provider import UniversalProvider, _provider_key

log = logging.getLogger(__name__)


def assignments_enabled(skills_dir: Any) -> bool:
    """Read the free-model master flag from assignments.yaml.

    Used at provider-build time (before the ModelRouter exists) to decide
    whether to install the ``RoutingProvider`` facade. Fail-soft: a missing
    dir / absent file / malformed YAML / read error all return False — i.e.
    today's behavior. The ModelRouter reads the SAME flag independently for
    ``resolve_for``; both must agree, and both default off.
    """
    if not skills_dir:
        return False
    try:
        from pathlib import Path

        import yaml

        path = Path(skills_dir) / "_meta" / "model-routing" / "config" / "assignments.yaml"
        if not path.is_file():
            return False
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return bool(data.get("enabled", False))
    except Exception:
        log.debug("assignments_enabled: read failed, defaulting to False", exc_info=True)
        return False


class ProviderRegistry:
    """Lazily builds + caches one provider per provider-name.

    Construction is deferred to first use and NEVER raises — a missing key or
    a build failure yields a stub provider so a misconfigured slot surfaces a
    clear message at call time instead of crashing the registry.
    """

    def __init__(
        self,
        settings: Any,
        credential_store: object | None = None,
        credential_pool: object | None = None,
    ) -> None:
        self._settings = settings
        self._credential_store = credential_store
        self._credential_pool = credential_pool
        self._providers: dict[str, LLMProvider] = {}
        self._subscription_providers: dict[str, LLMProvider] = {}

    def provider_for(self, model: str | None) -> LLMProvider:
        """Return (building + caching on first use) the provider for ``model``'s
        provider-name. A bare/unknown model resolves to a stub."""
        key = _provider_key(model) if model else "unknown"
        prov = self._providers.get(key)
        if prov is None:
            prov = self._build(key, model)
            self._providers[key] = prov
        return prov

    def invalidate(self) -> None:
        """Drop all cached providers (call on hot-swap / settings change)."""
        self._providers.clear()
        self._subscription_providers.clear()

    def subscription_provider_for(self, model: str) -> LLMProvider:
        """Return the native SIWC provider without consulting API keys."""
        normalized = model if "/" in model else f"openai/{model}"
        provider = self._subscription_providers.get(normalized)
        if provider is None:
            if self._credential_store is None:
                return _StubProvider()
            from agntspace.llm.chatgpt_plan_provider import ChatGPTPlanProvider

            provider = ChatGPTPlanProvider(self._credential_store, model=normalized)
            self._subscription_providers[normalized] = provider
        return provider

    def health(self) -> dict[str, bool]:
        """Per-provider health snapshot of the providers built so far.

        Foundation for H2 (per-provider health so a down secondary doesn't
        mark the active one unhealthy). Stubs report False (no key = not usable).
        """
        out: dict[str, bool] = {}
        for key, prov in self._providers.items():
            out[key] = bool(getattr(prov, "healthy", False))
        return out

    def live_providers(self) -> dict[str, LLMProvider]:
        """Snapshot of the currently-built providers (for keep-warm / H2)."""
        return dict(self._providers)

    async def keep_warm_all(self, models) -> dict[str, str]:
        """H2 — keep-warm every ``ollama/*`` model in ``models`` (not just the
        active one), building its provider on first use. Returns ``{model:
        status}`` (``pinned`` / ``skipped`` / ``failed`` / ``error`` /
        ``unsupported``). Cloud models are skipped (warming is local-only). On a
        local warm result the provider's ``healthy`` flag is updated so
        ``health()`` reflects a secondary that was warmed but never otherwise
        used. Never raises — keep-warm is best-effort."""
        results: dict[str, str] = {}
        for model in models or []:
            m = str(model or "").strip()
            if not m.startswith("ollama/"):
                results[m] = "skipped"
                continue
            try:
                provider = self.provider_for(m)
                ping = getattr(provider, "keep_warm_ping", None)
                if ping is None:
                    results[m] = "unsupported"
                    continue
                res = await ping(model=m)
                status = res.get("status", "unknown") if isinstance(res, dict) else "unknown"
                results[m] = status
                if hasattr(provider, "healthy"):
                    if status == "pinned":
                        provider.healthy = True
                    elif status == "failed":
                        provider.healthy = False
            except Exception:
                results[m] = "error"
        return results

    def _resolve_api_key(self, provider: str) -> str:
        """Resolve a cloud provider's key from the credential store. Mirrors
        the store branch of ``get_provider`` (env keys belong to the ACTIVE
        provider and are handled there; the registry serves OTHER providers,
        whose keys live in the encrypted store)."""
        store = self._credential_store
        if store is None:
            return ""
        try:
            creds = getattr(store, "get", lambda _x: None)(provider)
        except Exception:
            log.debug("ProviderRegistry: credential lookup failed for %r", provider, exc_info=True)
            creds = None
        if isinstance(creds, dict):
            return str(creds.get("api_key", "") or "").strip()
        return ""

    def _build(self, key: str, model: str | None) -> LLMProvider:
        """Build one provider for ``key``. Reuses ``get_provider``'s config
        helpers so a registry-built provider behaves like the factory's. Never
        raises — any failure (including a broken factory helper import)
        degrades to a stub via the module-level ``_StubProvider``."""
        try:
            # Helper imports INSIDE the try so a future factory refactor that
            # renames/removes a helper degrades to a stub instead of crashing
            # the first service that triggers a build.
            from agntspace.llm.factory import (
                _load_ollama_context_policy,
                _load_ollama_keep_alive,
                _load_ollama_readiness_policy,
                _load_structured_outputs_config,
                _load_thinking_config,
                _resolve_ollama_model,
                _resolve_ollama_vision_model,
                _vision_unavailable_reason,
            )
            skills_dir = getattr(self._settings, "skills_dir", None)
            keep_alive = _load_ollama_keep_alive(skills_dir)
            thinking = _load_thinking_config(skills_dir)
            structured = _load_structured_outputs_config(skills_dir)
            ollama_context = _load_ollama_context_policy(skills_dir)
            ollama_readiness = _load_ollama_readiness_policy(skills_dir)
            llm_cfg = getattr(self._settings, "llm", None)
            fallback = (getattr(llm_cfg, "fallback_model", "") or None) if llm_cfg else None

            if key == "ollama":
                local_name = _resolve_ollama_model(getattr(llm_cfg, "local_model", "llama3"))
                default_model = f"ollama/{local_name}"
                vision_model = _resolve_ollama_vision_model(skills_dir, local_name)
                vision_reason = _vision_unavailable_reason(skills_dir, local_name, vision_model)
                return UniversalProvider(
                    model=default_model,
                    api_base=OLLAMA_BASE,
                    fallback_model=fallback,
                    keep_alive=keep_alive,
                    vision_model=vision_model,
                    vision_unavailable_reason=vision_reason,
                    thinking_config=thinking,
                    structured_outputs_config=structured,
                    ollama_context=ollama_context,
                    ollama_readiness=ollama_readiness,
                )

            # Cloud provider — key from the encrypted store.
            api_key = self._resolve_api_key(key)
            if not api_key or api_key == "ollama":
                log.warning(
                    "ProviderRegistry: no API key for provider %r — its calls will "
                    "surface the set-key message until a key is stored.", key,
                )
                return _StubProvider()
            return UniversalProvider(
                model=model or f"{key}/default",  # default; per-call model= always overrides
                api_key=api_key,
                fallback_model=fallback,
                credential_pool=self._credential_pool,
                provider_name=key,
                keep_alive=keep_alive,
                thinking_config=thinking,
                structured_outputs_config=structured,
                ollama_context=ollama_context,
                ollama_readiness=ollama_readiness,
            )
        except Exception:
            log.exception("ProviderRegistry: failed to build provider %r; using stub", key)
            return _StubProvider()


class RoutingProvider(LLMProvider):
    """Transparent facade routing each call to the right live provider.

    ``model=None`` and same-provider overrides go to the active provider
    (byte-identical to today); cross-provider models go to the registry.
    Lifecycle (health / keep-warm / prewarm) delegates to the active provider,
    which is what the keep-warm loop and health checks manage.
    """

    def __init__(self, active: LLMProvider, registry: ProviderRegistry) -> None:
        self._active = active
        self._registry = registry
        self._paired_node: LLMProvider | None = None
        self._budget_admission = None
        self._native_failover = None
        self._legacy_fallback_model = self._take_leaf_fallback(active)

    @staticmethod
    def _take_leaf_fallback(provider: LLMProvider) -> str:
        """Move UniversalProvider fallback above the attribution boundary.

        A delegate-level swap cannot be admitted, audited or attributed as a
        distinct attempt.  RoutingProvider therefore owns the same configured
        fallback while direct UniversalProvider users retain legacy behavior.
        """
        fallback = str(getattr(provider, "_fallback_model", "") or "").strip()
        if fallback:
            provider._fallback_model = None  # type: ignore[attr-defined]  # noqa: SLF001
        return fallback

    def configure_native_failover(
        self,
        *,
        targets_supplier,
        policy_supplier,
        constraints_supplier,
        activity_logger=None,
    ) -> None:
        """Install the default-off MCA1 native/API failover boundary.

        Suppliers are resolved at failure time so account readiness, owner
        authorization, contract privacy and settings changes are never cached
        across calls.  The provider remains independent of FastAPI/app state.
        """
        self._native_failover = {
            "targets": targets_supplier,
            "policy": policy_supplier,
            "constraints": constraints_supplier,
            "activity": activity_logger,
        }

    def configure_budget_admission(
        self,
        reservations: object,
        cost_tracker: object,
        policy_supplier=None,
    ) -> object:
        """Install send-time admission after audit services finish booting."""
        from agntspace.llm.budget_ownership import InferenceBudgetAdmission

        self._budget_admission = InferenceBudgetAdmission(
            reservations, cost_tracker, policy_supplier,
        )
        return self._budget_admission

    @staticmethod
    def _estimated_tokens(messages: list[Message], system: str | None) -> int:
        """Conservative dependency-free prompt estimate for pre-flight spend."""
        import json

        chars = len(system or "")
        for message in messages:
            content = message.content
            chars += len(content) if isinstance(content, str) else len(json.dumps(content, default=str))
        return max(1, (chars + 3) // 4)

    def _estimated_cost(
        self,
        *,
        model: str | None,
        delegate: LLMProvider,
        actual_target_id: str = "",
        messages: list[Message],
        system: str | None,
        max_tokens: int,
    ):
        from decimal import Decimal

        from agntspace.infra.cost_tracker import CostTracker
        from agntspace.llm.attribution import current_requested_target, current_selected_target

        requested = current_requested_target()
        resolved = model or getattr(delegate, "model_name", "") or ""
        billing = str(getattr(delegate, "billing_mode", "") or "").lower()
        effective_target = actual_target_id or current_selected_target() or requested
        if effective_target.startswith("subscription:") or (
            not actual_target_id and billing == "subscription"
        ):
            return Decimal("0")
        if effective_target.startswith(("local:", "node:")) or (
            not actual_target_id and "ollama" in resolved.lower()
        ):
            return Decimal("0")
        return Decimal(str(CostTracker._estimate_cost(
            resolved,
            self._estimated_tokens(messages, system),
            max(0, max_tokens),
        )))

    async def _reserve_call(self, **kwargs):
        admission = getattr(self, "_budget_admission", None)
        if admission is None:
            return None, kwargs["estimate"]
        estimate = kwargs["estimate"]
        return await admission.reserve(estimate), estimate

    async def _settle_call(self, reservation, estimate, response: LLMResponse | None) -> None:
        admission = getattr(self, "_budget_admission", None)
        if admission is None or reservation is None:
            return
        from decimal import Decimal

        from agntspace.infra.cost_tracker import CostTracker

        actual = estimate
        if response is not None:
            if response.provider_cost is not None:
                actual = Decimal(str(max(0.0, response.provider_cost)))
            else:
                actual = Decimal(str(CostTracker._estimate_cost(
                    response.model,
                    response.input_tokens,
                    response.output_tokens,
                    response.cache_read_tokens,
                    response.cache_write_tokens,
                )))
        await admission.settle(reservation, actual)

    # ── routing ──────────────────────────────────────────────────────────
    def set_active(self, active: LLMProvider) -> None:
        """Swap the inner active provider in place (hot-swap, H8). Keeps the
        facade identity stable so services' cached ``self._llm`` stays valid."""
        self._active = active
        self._legacy_fallback_model = self._take_leaf_fallback(active)

    def set_paired_node_provider(self, provider: LLMProvider) -> None:
        """Attach the authenticated machine-channel provider after startup."""
        self._paired_node = provider

    @property
    def active(self) -> LLMProvider:
        return self._active

    @property
    def registry(self) -> ProviderRegistry:
        return self._registry

    def _active_key(self) -> str:
        try:
            return _provider_key(getattr(self._active, "model_name", "") or "")
        except Exception:
            return "unknown"

    def _route(self, model: str | None, *, actual_target_id: str = "") -> LLMProvider:
        from agntspace.llm.attribution import current_requested_target, current_selected_target

        selected_target = (
            actual_target_id or current_selected_target() or current_requested_target()
        )
        if selected_target.startswith("runtime:"):
            raise LLMError(
                "Subscription runtimes require the governed Agent Runs execution path.",
                provider="runtime",
            )
        if selected_target.startswith("subscription:openai:"):
            from agntspace.llm.target_catalog import model_from_target_id

            selected = model_from_target_id(selected_target) or model or ""
            return self._registry.subscription_provider_for(selected)
        if selected_target.startswith("node:"):
            if self._paired_node is None:
                raise LLMError(
                    "Paired inference is not available on this server.",
                    provider="paired-node",
                )
            return self._paired_node
        if not model:
            return self._active
        key = _provider_key(model)
        # An unprefixed model (key "unknown") can't be a real cross-provider
        # route — serve it from the active provider's per-call model= path,
        # never a no-key registry stub. Same-provider models also stay on
        # active (preserves its env key / vision routing / credential pool).
        if key == "unknown" or key == self._active_key():
            return self._active
        provider = self._registry.provider_for(model)
        # Registry providers are lazy, so lift their leaf fallback on first use
        # as well. The owner-configured value is identical across providers.
        lifted = self._take_leaf_fallback(provider)
        if lifted and not self._legacy_fallback_model:
            self._legacy_fallback_model = lifted
        return provider

    @staticmethod
    def _attempt_attribution(
        requested_model: str | None,
        delegate: LLMProvider,
        call_kind: str,
        actual_target_id: str = "",
    ):
        from agntspace.llm.attribution import (
            current_requested_target,
            current_selected_target,
            native_inference_attribution,
        )
        from agntspace.llm.target_catalog import model_from_target_id

        requested_target = current_requested_target()
        decoded = model_from_target_id(requested_target) if requested_target else None
        selected_target = actual_target_id or current_selected_target()
        routed_model = (
            model_from_target_id(selected_target) or requested_model
            or getattr(delegate, "model_name", "") or ""
        )
        requested = decoded or requested_model or routed_model
        api_base = str(getattr(delegate, "_api_base", "") or "")
        local_endpoint = (
            (routed_model.startswith("ollama/") or "11434" in api_base)
            and not routed_model.endswith(":cloud")
        )
        attempt = native_inference_attribution(
            requested_target_id=requested_target,
            requested_model=requested,
            actual_model=routed_model,
            local_endpoint=local_endpoint,
            billing_mode=str(getattr(delegate, "billing_mode", "") or ""),
            call_kind=call_kind,
        )
        if selected_target:
            target = selected_target
            billing = "subscription" if target.startswith("subscription:") else (
                "free" if target.startswith(("local:", "node:")) else "api"
            )
            location = "this_machine" if target.startswith("local:") else (
                "remote_node" if target.startswith("node:") else "cloud"
            )
            attempt = replace(
                attempt,
                actual_target_id=target,
                actual_model=routed_model,
                billing_mode=billing,
                execution_location=location,
            ).normalized()
        return attempt

    @staticmethod
    def _attach_attribution(
        response: LLMResponse,
        attempt: InferenceAttribution,
    ) -> LLMResponse:
        # A few compatibility adapters/tests use opaque response objects even
        # though the typed provider contract returns LLMResponse. Preserve
        # those unchanged; attribution is additive, never a new hard cast.
        if not isinstance(response, LLMResponse):
            return response

        if response.attribution is not None:
            existing = response.attribution.normalized()
            existing = replace(
                existing,
                requested_target_id=(
                    attempt.requested_target_id or existing.requested_target_id
                ),
                requested_model=attempt.requested_model or existing.requested_model,
                actual_target_id=attempt.actual_target_id or existing.actual_target_id,
                actual_model=response.model or attempt.actual_model or existing.actual_model,
                billing_mode=attempt.billing_mode or existing.billing_mode,
                execution_location=(
                    attempt.execution_location or existing.execution_location
                ),
                call_id=existing.call_id or attempt.call_id,
                parent_call_id=existing.parent_call_id or attempt.parent_call_id,
                attempt_id=existing.attempt_id or attempt.attempt_id,
                call_kind=existing.call_kind or attempt.call_kind,
            ).normalized()
            response.attribution = existing
            return response
        response.attribution = replace(
            attempt, actual_model=response.model or attempt.actual_model,
        ).normalized()
        return response

    @staticmethod
    def _failure_reason(exc: Exception) -> str:
        """Map only canonical provider failures to governed recovery reasons."""
        if not isinstance(exc, LLMError):
            return "unknown"
        text = f"{exc} {getattr(exc, 'reason', '')}".lower()
        if "rate limit" in text or "429" in text:
            return "rate_limited"
        if "quota" in text or "credit" in text:
            return "quota_exhausted"
        if "api key" in text or "auth" in text or "unauthorized" in text:
            return "auth_required"
        if (
            "cannot reach" in text
            or "connection" in text
            or "unavailable" in text
            or "timeout" in text
            or "timed out" in text
        ):
            return "provider_outage"
        return "unknown"

    async def _governed_failover(
        self,
        *,
        current_target_id: str,
        attempted_target_ids: list[str],
        exc: Exception,
        required_capabilities: frozenset[str],
    ):
        config = self._native_failover
        if config is None:
            return None
        from agntspace.agent_execution.recovery import recovery_for_reason
        from agntspace.llm.selection_policy import SelectionRefused

        reason = self._failure_reason(exc)
        policy = config["policy"]()
        if not policy.enabled or not recovery_for_reason(reason).failover_eligible:
            return None
        activity = config.get("activity")
        cooldowns = ()
        if activity is not None and policy.cooldown_seconds > 0:
            try:
                cooldowns = await activity.native_failover_cooldowns(
                    current_target_id, policy.authorized_target_ids, policy.cooldown_seconds,
                )
            except Exception as exc:
                raise SelectionRefused("failover_audit_unavailable") from exc
        try:
            targets = config["targets"]()
            if hasattr(targets, "__await__"):
                targets = await targets
            if isinstance(targets, dict):
                targets = targets.get("targets") or []
            # Native inference can faithfully execute API, direct subscription,
            # local and paired-node identities only. Runtime identities require
            # a fresh governed Agent Runs attempt and must never degrade into a
            # model-matched API call.
            targets = [
                target for target in (targets or [])
                if not str(target.get("id") or "").startswith("runtime:")
            ]
            constraints = config["constraints"](required_capabilities)
            from agntspace.llm.jev_selection import JevSelectionCoordinator

            receipt = await JevSelectionCoordinator().failover(
                targets=list(targets or []),
                current_target_id=current_target_id,
                failure_reason=reason,
                attempted_target_ids=tuple(attempted_target_ids),
                constraints=constraints,
                policy=policy,
                cooldown_target_ids=cooldowns,
            )
        except Exception as refused:
            if not isinstance(refused, SelectionRefused):
                log.exception("Native failover evaluation failed closed")
            return None
        if activity is None:
            raise SelectionRefused("failover_audit_unavailable")
        try:
            await activity.log_durable(
                "llm",
                "model_failover",
                f"Alternate model selected after {reason.replace('_', ' ')}",
                details={
                    "requested_target_id": current_target_id,
                    "actual_target_id": receipt.actual_target_id,
                    "actual_model": receipt.actual_model,
                    "reason_code": receipt.reason_code,
                    "billing": receipt.billing,
                    "location": receipt.location,
                },
                importance="high",
            )
        except Exception as audit_error:
            raise SelectionRefused("failover_audit_unavailable") from audit_error
        return receipt

    @staticmethod
    def _candidates(
        model: str | None,
        fallback_models: list[str] | None,
        configured_fallback: str = "",
    ) -> list[str | None]:
        """Ordered models to try: ``[primary, *distinct fallbacks]``.

        The primary (possibly ``None`` = the active provider's configured
        model) always leads. Fallbacks duplicating the primary or each other
        are dropped, order preserved. Empty/blank fallbacks vanish, so the
        common case returns ``[model]`` — one try, byte-identical to before."""
        from agntspace.llm.attribution import current_requested_target, current_selected_target

        # A chosen target includes its account, location and billing path.
        # Only governed failover can authorize a different target on this turn.
        if current_requested_target() or current_selected_target():
            return [model]
        out: list[str | None] = [model]
        seen: set[str | None] = {model}
        for m in [*(fallback_models or []), configured_fallback]:
            if isinstance(m, str) and m.strip() and m not in seen:
                seen.add(m)
                out.append(m)
        return out

    # ── LLM interface (delegated) ────────────────────────────────────────
    async def complete(
        self,
        messages: list[Message],
        system: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        model: str | None = None,
        response_schema: dict | None = None,
        fallback_models: list[str] | None = None,
    ) -> LLMResponse:
        candidates: list[tuple[str | None, str]] = [
            (candidate, "") for candidate in self._candidates(
                model, fallback_models, self._legacy_fallback_model,
            )
        ]
        failover_attempted: list[str] = []
        i = 0
        while i < len(candidates):
            cand, actual_target_id = candidates[i]
            delegate = self._route(cand, actual_target_id=actual_target_id)
            attempt = self._attempt_attribution(
                cand, delegate, "complete", actual_target_id,
            )
            estimate = self._estimated_cost(
                model=cand, delegate=delegate, messages=messages,
                actual_target_id=actual_target_id, system=system, max_tokens=max_tokens,
            )
            reservation, estimate = await self._reserve_call(estimate=estimate)
            try:
                from agntspace.llm.attribution import inference_attribution_scope

                with inference_attribution_scope(attempt):
                    response = await delegate.complete(
                        messages, system=system, max_tokens=max_tokens,
                        temperature=temperature, model=cand, response_schema=response_schema,
                    )
            except Exception as exc:
                # The request crossed the disclosure boundary. Keep its hold
                # until lease expiry because an interrupted/failed provider
                # attempt may still be billable and reports no reliable usage.
                if (
                    i + 1 < len(candidates)
                    and self._failure_reason(exc)
                    in {"quota_exhausted", "rate_limited", "provider_outage"}
                ):
                    log.warning(
                        "RoutingProvider.complete: model %r failed (%s) — trying fallback %r",
                        cand, type(exc).__name__, candidates[i + 1][0],
                    )
                    i += 1
                    continue
                receipt = await self._governed_failover(
                    current_target_id=attempt.actual_target_id,
                    attempted_target_ids=failover_attempted,
                    exc=exc,
                    required_capabilities=frozenset(),
                )
                if receipt is not None:
                    failover_attempted.append(attempt.actual_target_id)
                    candidates.append((receipt.actual_model, receipt.actual_target_id))
                    i += 1
                    continue
                raise
            response = self._attach_attribution(response, attempt)
            # Settlement failures must never trigger a duplicate inference.
            await self._settle_call(reservation, estimate, response)
            return response
        raise RuntimeError("RoutingProvider.complete: no candidate models")  # pragma: no cover

    def stream(
        self,
        messages: list[Message],
        system: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        model: str | None = None,
        fallback_models: list[str] | None = None,
    ) -> AsyncIterator[StreamChunk]:
        return self._stream_attempts(messages, None, system, max_tokens, temperature, model)

    def stream_with_tools(
        self,
        messages: list[Message],
        tools: list[dict],
        system: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        model: str | None = None,
        fallback_models: list[str] | None = None,
    ) -> AsyncIterator[StreamChunk]:
        return self._stream_attempts(messages, tools, system, max_tokens, temperature, model)

    async def _stream_attempts(
        self,
        messages: list[Message],
        tools: list[dict] | None,
        system: str | None,
        max_tokens: int,
        temperature: float,
        model: str | None,
    ) -> AsyncIterator[StreamChunk]:
        from agntspace.llm.attribution import inference_attribution_scope

        call_kind = "stream" if tools is None else "stream_with_tools"
        required = frozenset() if tools is None else frozenset({"tool_calling"})
        target_id = ""
        failed: list[str] = []
        while True:
            delegate = self._route(model, actual_target_id=target_id)
            attempt = self._attempt_attribution(model, delegate, call_kind, target_id)
            estimate = self._estimated_cost(
                model=model, delegate=delegate, messages=messages,
                actual_target_id=target_id, system=system, max_tokens=max_tokens,
            )
            reservation, estimate = await self._reserve_call(estimate=estimate)
            terminal = None
            emitted = False
            try:
                with inference_attribution_scope(attempt):
                    if tools is None:
                        stream = delegate.stream(
                            messages, system=system, max_tokens=max_tokens,
                            temperature=temperature, model=model,
                        )
                    else:
                        stream = delegate.stream_with_tools(
                            messages, tools, system=system, max_tokens=max_tokens,
                            temperature=temperature, model=model,
                        )
                    async for chunk in stream:
                        emitted = True
                        if chunk.response is not None:
                            terminal = self._attach_attribution(chunk.response, attempt)
                        yield chunk
            except LLMError as exc:
                # A caller may already have displayed output or received a tool
                # call. Once a chunk escapes, this attempt cannot be replayed.
                if emitted:
                    raise
                receipt = await self._governed_failover(
                    current_target_id=attempt.actual_target_id,
                    attempted_target_ids=failed, exc=exc, required_capabilities=required,
                )
                if receipt is None:
                    raise
                failed.append(attempt.actual_target_id)
                target_id, model = receipt.actual_target_id, receipt.actual_model
                continue
            await self._settle_call(reservation, estimate, terminal)
            return

    async def complete_vision(
        self,
        prompt: str,
        images: list[ImageContent],
        system: str | None = None,
        max_tokens: int = 2048,
        temperature: float = 0.3,
        model: str | None = None,
    ) -> LLMResponse:
        delegate = self._route(model)
        attempt = self._attempt_attribution(model, delegate, "vision")
        messages = [Message(role="user", content=prompt)]
        estimate = self._estimated_cost(
            model=model, delegate=delegate, messages=messages,
            actual_target_id="", system=system, max_tokens=max_tokens,
        )
        reservation, estimate = await self._reserve_call(estimate=estimate)
        try:
            from agntspace.llm.attribution import inference_attribution_scope

            with inference_attribution_scope(attempt):
                response = await delegate.complete_vision(
                    prompt, images, system=system, max_tokens=max_tokens,
                    temperature=temperature, model=model,
                )
            response = self._attach_attribution(response, attempt)
            await self._settle_call(reservation, estimate, response)
            return response
        except BaseException:
            # Unknown-cost provider failures retain the bounded lease.
            raise

    async def complete_with_tools(
        self,
        messages: list[Message],
        tools: list[dict],
        system: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        model: str | None = None,
        fallback_models: list[str] | None = None,
    ) -> LLMResponse:
        candidates: list[tuple[str | None, str]] = [
            (candidate, "") for candidate in self._candidates(
                model, fallback_models, self._legacy_fallback_model,
            )
        ]
        failover_attempted: list[str] = []
        i = 0
        while i < len(candidates):
            cand, actual_target_id = candidates[i]
            delegate = self._route(cand, actual_target_id=actual_target_id)
            attempt = self._attempt_attribution(
                cand, delegate, "tools", actual_target_id,
            )
            estimate = self._estimated_cost(
                model=cand, delegate=delegate, messages=messages,
                actual_target_id=actual_target_id, system=system, max_tokens=max_tokens,
            )
            reservation, estimate = await self._reserve_call(estimate=estimate)
            try:
                from agntspace.llm.attribution import inference_attribution_scope

                with inference_attribution_scope(attempt):
                    response = await delegate.complete_with_tools(
                        messages, tools, system=system, max_tokens=max_tokens,
                        temperature=temperature, model=cand,
                    )
            except Exception as exc:
                # Unknown-cost failures retain the bounded reservation lease.
                if (
                    i + 1 < len(candidates)
                    and self._failure_reason(exc)
                    in {"quota_exhausted", "rate_limited", "provider_outage"}
                ):
                    log.warning(
                        "RoutingProvider.complete_with_tools: model %r failed (%s) — trying fallback %r",
                        cand, type(exc).__name__, candidates[i + 1][0],
                    )
                    i += 1
                    continue
                receipt = await self._governed_failover(
                    current_target_id=attempt.actual_target_id,
                    attempted_target_ids=failover_attempted,
                    exc=exc,
                    required_capabilities=frozenset({"tool_calling"}),
                )
                if receipt is not None:
                    failover_attempted.append(attempt.actual_target_id)
                    candidates.append((receipt.actual_model, receipt.actual_target_id))
                    i += 1
                    continue
                raise
            response = self._attach_attribution(response, attempt)
            await self._settle_call(reservation, estimate, response)
            return response
        raise RuntimeError(  # pragma: no cover
            "RoutingProvider.complete_with_tools: no candidate models"
        )

    # ── lifecycle (delegated to ACTIVE; defensive for stub providers) ────
    @property
    def model_name(self) -> str:
        return getattr(self._active, "model_name", "") or ""

    @property
    def healthy(self) -> bool:
        return bool(getattr(self._active, "healthy", True))

    @property
    def last_error(self) -> str:
        return getattr(self._active, "last_error", "") or ""

    async def prewarm_local_model(self, **kwargs: Any) -> dict:
        fn = getattr(self._active, "prewarm_local_model", None)
        if fn is None:
            return {}
        return await fn(**kwargs)

    async def keep_warm_ping(self, **kwargs: Any) -> dict:
        fn = getattr(self._active, "keep_warm_ping", None)
        if fn is None:
            return {}
        return await fn(**kwargs)

    async def check_health(self) -> tuple[bool, str]:
        fn = getattr(self._active, "check_health", None)
        if fn is None:
            return True, ""
        return await fn()

"""Typed decisions — the ONE router every call site goes through (2026-09-22).

The interface (:mod:`agntspace.llm.decisions`) says what a typed question IS;
the provider (:mod:`agntspace.llm.typesafe_provider`) says how TypeSafe's Jev
answers one. This module says whether a given subsystem MAY ask, with what
data, and what happens around the call — and it is the only place any
product code asks from, so those answers cannot drift between sites.

What the router does for a call to ``decide(site, state)``:

1. Looks the site up in the policy (``_meta/typed-decisions/config/policy.yaml``,
   Rule 12). An undeclared site is a programming error and raises.
2. Refuses — returning ``None`` — when there is no key, the site is ``off``
   or disabled by the owner, or the site's ``data_class`` is above the
   owner's data tier (config.toml ``[typed_decisions] data_tier``). A refusal
   is counted, never silent; it is the normal state of a site whose data the
   owner has not opted in.
3. Otherwise asks the provider under the policy's timeout, and records ONE
   ``typed_decision`` decision row (actor = the site's agent, the answers in
   ``details`` — never the state) and one cost row.
4. On a provider failure records a ``failed`` row, emits a throttled
   medium-importance activity event, and returns ``None``. The caller then
   runs its previous path: an LLM completion, a keyword heuristic. That is
   the documented alternative, not a guess (Rule 12/16).

``mode: shadow`` asks and records but ``applies`` is False, so the caller's
previous path still decides and can call :meth:`record_shadow_comparison`
with its own verdict — agreement becomes a query over the decision log.

Privacy: the state is what leaves the machine. Sites declare an honest
``data_class`` and truncate to ``excerpt_chars``; the router never logs the
state, only the answers and short identifiers the caller passes as
``context``.
"""

from __future__ import annotations

import asyncio
import logging
import time
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import timedelta
from typing import Any

from agntspace.llm.decisions import (
    MAX_CHOICE_OPTIONS,
    DecisionError,
    DecisionProvider,
    DecisionQuestion,
    DecisionResult,
)

log = logging.getLogger(__name__)

SKILL = "typed-decisions"
POLICY_FILE = "policy.yaml"
CONFIG_SECTION = "typed_decisions"
ACTION_TYPE = "typed_decision"
SHADOW_ACTION_TYPE = "typed_decision_shadow"
TRIGGERED_BY = "typed-decision-router"
MODES = ("primary", "shadow", "off")
DATA_CLASSES = ("public", "excerpts", "private")
# The model id a call is COSTED under — the configured alias, so the pricing
# table needs one entry per provider rather than one per resolved version.
# The resolved version (``jev-1.13.0``) is stamped on the decision row.
COST_MODEL_PREFIX = "typesafe/"

# arch:deterministic — the floor when the policy file is absent: one tier,
# no sites, so nothing can leave the machine. The strategy is policy.yaml.
_FALLBACK_POLICY: dict[str, Any] = {
    "data_tiers": [{"id": "public", "label": "Public web content only", "admits": ["public"]}],
    "default_data_tier": "public",
    "call": {"timeout_seconds": 20, "max_retries": 2},
    "events": {"failure_throttle_minutes": 60},
    "sites": {},
}
_POLICY_TTL_SECONDS = 60.0


class UndeclaredSiteError(LookupError):
    """A call site asked for a site the policy does not declare.

    Raised rather than refused: an undeclared site is a bug in the caller
    (the arch guard catches it statically), not a runtime condition.
    """


@dataclass(frozen=True)
class SitePolicy:
    name: str
    title: str
    what: str
    actor: str
    data_class: str
    mode: str
    excerpt_chars: int
    thresholds: dict[str, Any]
    question_specs: dict[str, dict[str, Any]]

    def threshold(self, key: str, default: float) -> float:
        try:
            return float(self.thresholds.get(key, default))
        except (TypeError, ValueError):
            return float(default)

    def excerpt(self, text: str) -> str:
        """The most content this site may put in a state."""
        return str(text or "")[: max(0, self.excerpt_chars)]


@dataclass(frozen=True)
class DecisionOutcome:
    """A typed answer plus whether the caller may ACT on it."""

    site: str
    mode: str
    applies: bool
    result: DecisionResult
    context: dict[str, Any] = field(default_factory=dict)

    @property
    def answers(self):  # noqa: ANN201 — dict[str, DecisionAnswer]
        return self.result.answers

    def probability(self, qid: str) -> float | None:
        ans = self.result.answers.get(qid)
        return None if ans is None else ans.probability

    def choice(self, qid: str) -> str | None:
        ans = self.result.answers.get(qid)
        return None if ans is None else ans.choice

    def choice_probability(self, qid: str) -> float | None:
        """P(the chosen option) — the provider's ``probabilities`` entry for
        the pick, else its reported ``confidence``, else None (Rule 16: never
        derived to fill a gap)."""
        ans = self.result.answers.get(qid)
        if ans is None or ans.choice is None:
            return None
        if ans.choice in ans.probabilities:
            return ans.probabilities[ans.choice]
        return ans.confidence

    def score(self, qid: str) -> float | None:
        ans = self.result.answers.get(qid)
        return None if ans is None else ans.score


def _as_float(value: Any, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _parse_site(name: str, raw: Any) -> SitePolicy | None:
    if not isinstance(raw, dict):
        log.warning("typed-decisions: site %r is not a mapping — ignored", name)
        return None
    mode = str(raw.get("mode") or "off").strip().lower()
    if mode not in MODES:
        log.warning("typed-decisions: site %r has unknown mode %r — treated as off", name, mode)
        mode = "off"
    data_class = str(raw.get("data_class") or "").strip().lower()
    if data_class not in DATA_CLASSES:
        # A site that does not say what it sends cannot be allowed to send it.
        log.warning("typed-decisions: site %r has no valid data_class — treated as off", name)
        mode = "off"
        data_class = data_class or "private"
    questions = raw.get("questions")
    if not isinstance(questions, dict) or not questions:
        log.warning("typed-decisions: site %r declares no questions — treated as off", name)
        mode = "off"
        questions = {}
    thresholds = raw.get("thresholds")
    return SitePolicy(
        name=name,
        title=str(raw.get("title") or name),
        what=str(raw.get("what") or "").strip(),
        actor=str(raw.get("actor") or "main"),
        data_class=data_class,
        mode=mode,
        excerpt_chars=int(_as_float(raw.get("excerpt_chars"), 2000)),
        thresholds=dict(thresholds) if isinstance(thresholds, dict) else {},
        question_specs={str(k): dict(v) for k, v in questions.items() if isinstance(v, dict)},
    )


def build_question(spec: dict[str, Any], runtime_criteria: Any = None) -> DecisionQuestion:
    """A :class:`DecisionQuestion` from a policy spec.

    ``criteria_from: runtime`` means the options are only known at call time
    (a taxonomy's nodes); the caller supplies them as ``runtime_criteria``.
    """
    qtype = str(spec.get("type") or "").strip()
    criteria = spec.get("criteria")
    if str(spec.get("criteria_from") or "").strip() == "runtime":
        if runtime_criteria is None:
            raise ValueError("this question takes its criteria at call time; none were given")
        criteria = runtime_criteria
    if qtype == "noul" and isinstance(criteria, dict):
        # YAML parses bare true/false keys as booleans; the interface wants
        # the strings "true" / "false".
        criteria = {str(k).lower(): str(v) for k, v in criteria.items()}
    return DecisionQuestion(type=qtype, instructions=str(spec.get("instructions") or ""), criteria=criteria)  # type: ignore[arg-type]


def summarize_answers(result: DecisionResult, *, top: int = 5) -> dict[str, dict[str, Any]]:
    """What goes on the decision row: the answers, never the state."""
    out: dict[str, dict[str, Any]] = {}
    for qid, ans in result.answers.items():
        row: dict[str, Any] = {"type": ans.type}
        if ans.type == "noul":
            row["probability"] = ans.probability
        elif ans.type == "choice":
            row["choice"] = ans.choice
            row["confidence"] = ans.confidence
            if ans.probabilities:
                ranked = sorted(ans.probabilities.items(), key=lambda kv: kv[1], reverse=True)
                row["top"] = dict(ranked[:top])
        else:
            row["score"] = ans.score
            row["confidence"] = ans.confidence
            if ans.probabilities:
                row["probabilities"] = dict(ans.probabilities)
        out[qid] = row
    return out


class DecisionRouter:
    """See the module docstring. Construct once per process (main.py)."""

    def __init__(
        self,
        *,
        credential_store: Any = None,
        settings_service: Any = None,
        skill_loader: Any = None,
        decision_logger: Any = None,
        activity_logger: Any = None,
        cost_tracker: Any = None,
        provider_factory: Callable[..., DecisionProvider] | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._store = credential_store
        self._settings = settings_service
        self._skills = skill_loader
        self._decisions = decision_logger
        self._activity = activity_logger
        self._costs = cost_tracker
        self._provider_factory = provider_factory
        self._clock = clock
        self._policy: dict[str, Any] | None = None
        self._policy_loaded_at = 0.0
        self._sites: dict[str, SitePolicy] = {}
        self._provider: DecisionProvider | None = None
        self._provider_key: tuple[Any, ...] | None = None
        self._last_event_at: dict[tuple[str, str], float] = {}
        # Per-process, since-start counters for the status card — labelled
        # as such there; the TRUE cross-process counts come from the decision
        # log (Rule 20).
        self.skips: Counter[tuple[str, str]] = Counter()
        self._catalog: Any = None

    # ── policy ─────────────────────────────────────────────────────────

    def reload_policy(self) -> None:
        raw: Any = None
        if self._skills is not None:
            try:
                raw = self._skills.load_skill_config_file(SKILL, POLICY_FILE)
            except Exception:
                log.warning("typed-decisions: %s could not be read — no site is active", POLICY_FILE, exc_info=True)
        policy = dict(_FALLBACK_POLICY)
        if isinstance(raw, dict):
            policy.update({k: v for k, v in raw.items() if v is not None})
        sites_raw = policy.get("sites")
        sites: dict[str, SitePolicy] = {}
        if isinstance(sites_raw, dict):
            for name, spec in sites_raw.items():
                parsed = _parse_site(str(name), spec)
                if parsed is not None:
                    sites[parsed.name] = parsed
        self._policy = policy
        self._sites = sites
        self._policy_loaded_at = self._clock()

    def policy(self) -> dict[str, Any]:
        if self._policy is None or (self._clock() - self._policy_loaded_at) > _POLICY_TTL_SECONDS:
            self.reload_policy()
        return self._policy or dict(_FALLBACK_POLICY)

    def sites(self) -> dict[str, SitePolicy]:
        self.policy()
        modes = self._site_overrides("site_modes")
        return {name: replace(site, mode=modes[name] if modes[name] in MODES else "off")
                if name in modes else site for name, site in self._sites.items()}

    def site(self, name: str) -> SitePolicy:
        sites = self.sites()
        try:
            return sites[name]
        except KeyError:
            raise UndeclaredSiteError(
                f"typed-decision site {name!r} is not declared in {SKILL}/config/{POLICY_FILE}"
            ) from None

    def tiers(self) -> list[dict[str, Any]]:
        raw = self.policy().get("data_tiers")
        out: list[dict[str, Any]] = []
        if isinstance(raw, list):
            for t in raw:
                if isinstance(t, dict) and t.get("id"):
                    admits = t.get("admits")
                    out.append({
                        "id": str(t["id"]),
                        "label": str(t.get("label") or t["id"]),
                        "description": str(t.get("description") or "").strip(),
                        "admits": [str(a) for a in admits] if isinstance(admits, list) else [str(t["id"])],
                    })
        return out or [dict(_FALLBACK_POLICY["data_tiers"][0])]

    def default_tier(self) -> str:
        default = str(self.policy().get("default_data_tier") or "public")
        ids = {t["id"] for t in self.tiers()}
        return default if default in ids else next(iter(ids))

    def _call_cfg(self, key: str, default: float) -> float:
        call = self.policy().get("call")
        return _as_float(call.get(key) if isinstance(call, dict) else None, default)

    def _throttle_minutes(self) -> float:
        events = self.policy().get("events")
        return _as_float(events.get("failure_throttle_minutes") if isinstance(events, dict) else None, 60.0)

    # ── owner settings (config.toml, live across processes) ────────────

    def _site_overrides(self, key: str) -> dict[str, str]:
        if self._settings is None:
            return {}
        raw = self._settings.get_value(CONFIG_SECTION, key, {})
        return raw if isinstance(raw, dict) else {}

    def site_data_tier(self, site: str) -> str:
        return self._site_overrides("site_data_tiers").get(site, self.data_tier())

    def set_site_override(self, site: str, *, kind: str, value: str | None) -> None:
        self.validate_site_override(site, kind=kind, value=value)
        if self._settings is None:
            raise RuntimeError("no settings service — cannot persist site policy")
        key = "site_modes" if kind == "mode" else "site_data_tiers"
        overrides = dict(self._site_overrides(key))
        if value is None:
            overrides.pop(site, None)
        else:
            overrides[site] = value
        self._settings.set_value(CONFIG_SECTION, key, overrides)

    def validate_site_override(self, site: str, *, kind: str, value: str | None) -> None:
        self.site(site)
        if kind not in {"mode", "data_tier"}:
            raise ValueError(f"unknown site setting {kind!r}")
        allowed = MODES if kind == "mode" else {t["id"] for t in self.tiers()}
        if value is not None and value not in allowed:
            raise ValueError(f"unknown {kind} {value!r}")

    def data_tier(self) -> str:
        default = self.default_tier()
        if self._settings is None:
            return default
        try:
            value = str(self._settings.get_value(CONFIG_SECTION, "data_tier", default) or default).strip().lower()
        except Exception:
            return default
        return value if value in {t["id"] for t in self.tiers()} else default

    def set_data_tier(self, tier: str) -> str:
        tier = str(tier or "").strip().lower()
        if tier not in {t["id"] for t in self.tiers()}:
            raise ValueError(f"unknown data tier {tier!r}")
        if self._settings is None:
            raise RuntimeError("no settings service — cannot persist the data tier")
        self._settings.set_value(CONFIG_SECTION, "data_tier", tier)
        return tier

    def disabled_sites(self) -> set[str]:
        if self._settings is None:
            return set()
        try:
            raw = self._settings.get_value(CONFIG_SECTION, "disabled_sites", []) or []
        except Exception:
            return set()
        return {str(s).strip() for s in raw if str(s).strip()} if isinstance(raw, list) else set()

    def set_site_enabled(self, site: str, enabled: bool) -> set[str]:
        self.site(site)  # undeclared → raises
        if self._settings is None:
            raise RuntimeError("no settings service — cannot persist the site switch")
        disabled = self.disabled_sites()
        if enabled:
            disabled.discard(site)
        else:
            disabled.add(site)
        self._settings.set_value(CONFIG_SECTION, "disabled_sites", sorted(disabled))
        return disabled

    def tier_admits(self, data_class: str, tier: str | None = None) -> bool:
        tier = self.data_tier() if tier is None else tier
        for t in self.tiers():
            if t["id"] == tier:
                return data_class in t["admits"]
        return False

    # ── the key + provider ─────────────────────────────────────────────

    def _credentials(self) -> dict[str, Any]:
        if self._store is None:
            return {}
        refresh = getattr(self._store, "refresh_if_changed", None)
        if callable(refresh):
            try:
                refresh()
            except Exception:
                log.debug("credential store refresh failed", exc_info=True)
        from agntspace.infra.credentials import load_typesafe_credentials

        return load_typesafe_credentials(credential_store=self._store)

    def configured(self) -> bool:
        return bool(str(self._credentials().get("api_key") or "").strip())

    def model(self) -> str:
        from agntspace.llm.typesafe_provider import DEFAULT_MODEL

        return str(self._credentials().get("model") or DEFAULT_MODEL)

    def _provider_for(self, creds: dict[str, Any]) -> DecisionProvider:
        from agntspace.llm.typesafe_provider import DEFAULT_MODEL, TypeSafeProvider

        api_key = str(creds.get("api_key") or "").strip()
        model = str(creds.get("model") or DEFAULT_MODEL)
        timeout = self._call_cfg("timeout_seconds", 20.0)
        retries = int(self._call_cfg("max_retries", 2))
        key = (api_key, model, timeout, retries)
        if self._provider is None or self._provider_key != key:
            factory = self._provider_factory or (
                lambda api_key, model, timeout, max_retries: TypeSafeProvider(
                    api_key, model=model, timeout=timeout, max_retries=max_retries,
                )
            )
            self._provider = factory(api_key=api_key, model=model, timeout=timeout, max_retries=retries)
            self._provider_key = key
        return self._provider

    # ── status ─────────────────────────────────────────────────────────

    def blocked_by(self, site: SitePolicy, *, configured: bool | None = None) -> str:
        """Why this site would NOT be asked right now; ``""`` when it would."""
        if site.mode == "off":
            return "mode_off"
        if site.name in self.disabled_sites():
            return "site_disabled"
        if not self.tier_admits(site.data_class, self.site_data_tier(site.name)):
            return f"tier_refused:{site.data_class}"
        if configured is None:
            configured = self.configured()
        if not configured:
            return "not_configured"
        return ""

    def site_status(self, site: SitePolicy, *, configured: bool | None = None) -> dict[str, Any]:
        blocked = self.blocked_by(site, configured=configured)
        return {
            "site": site.name,
            "title": site.title,
            "what": site.what,
            "actor": site.actor,
            "data_class": site.data_class,
            "mode": site.mode,
            "mode_override": self._site_overrides("site_modes").get(site.name),
            "data_tier": self.site_data_tier(site.name),
            "data_tier_override": self._site_overrides("site_data_tiers").get(site.name),
            "enabled": site.name not in self.disabled_sites(),
            "tier_admits": self.tier_admits(site.data_class, self.site_data_tier(site.name)),
            "active": blocked == "",
            "blocked_by": blocked,
            "skipped_since_start": {
                reason: n for (s, reason), n in self.skips.items() if s == site.name
            },
        }

    def status(self) -> dict[str, Any]:
        configured = self.configured()
        return {
            "configured": configured,
            "model": self.model(),
            "data_tier": self.data_tier(),
            "tiers": self.tiers(),
            "disabled_sites": sorted(self.disabled_sites()),
            "sites": [self.site_status(s, configured=configured) for s in self.sites().values()],
        }

    async def status_with_counts(self, *, window_days: int = 7) -> dict[str, Any]:
        """:meth:`status` plus TRUE per-site counts over a trailing window from
        the decision log (COUNT(*), never a slice) and each site's latest
        failure explained through the remediation catalog (Rule 26)."""
        out = self.status()
        out["window_days"] = window_days
        summary: dict[str, dict[str, Any]] = {}
        if self._decisions is not None:
            try:
                from agntspace.infra.timezone import now_local

                since = (now_local() - timedelta(days=window_days)).isoformat()
                summary = await self._decisions.summarize_targets(ACTION_TYPE, since=since)
                shadow = await self._decisions.summarize_targets(SHADOW_ACTION_TYPE, since=since)
            except Exception:
                log.debug("typed-decisions: decision-log summary failed", exc_info=True)
                shadow = {}
        else:
            shadow = {}
        for row in out["sites"]:
            s = summary.get(row["site"], {})
            counts = s.get("counts", {}) if isinstance(s, dict) else {}
            row["calls"] = int(counts.get("allowed", 0))
            row["failures"] = int(counts.get("failed", 0))
            sh = shadow.get(row["site"], {})
            row["shadow_comparisons"] = int(sum((sh.get("counts") or {}).values())) if isinstance(sh, dict) else 0
            last = s.get("last_failed") if isinstance(s, dict) else None
            row["last_failure"] = self._explain_row(last) if last else None
        return out

    def _explain_row(self, row: dict[str, Any]) -> dict[str, Any]:
        details = row.get("details") if isinstance(row.get("details"), dict) else {}
        reason = str(row.get("error_type") or details.get("reason") or "unknown")
        out = {
            "at": row.get("timestamp") or row.get("ts") or "",
            "reason": reason,
            "detail": str(details.get("detail") or ""),
        }
        out.update(self.explain_failure(reason, out["detail"]))
        return out

    def explain_failure(self, reason: str, detail: str = "") -> dict[str, Any]:
        """``{cause, remedies, remediation_rule}`` for a failure reason, from
        the ONE remediation catalog (Rule 26) — never a second wording. With
        no catalog to read (a bare router in a test app) every field is
        empty, and the caller shows the raw error rather than a guess."""
        try:
            from agntspace.automation.remediation import RemediationCatalog, annotate_remediation

            if self._catalog is None:
                self._catalog = RemediationCatalog(self._skills)
            row: dict[str, Any] = {"reason": f"{ACTION_TYPE}:{reason}", "detail": detail}
            annotate_remediation([row], self._catalog, signal_keys=("reason",), error_keys=("detail",))
            return {
                "cause": row.get("cause", ""),
                "remedies": row.get("remedies", []),
                "remediation_rule": row.get("remediation_rule", ""),
            }
        except Exception:
            log.debug("typed-decisions: explanation lookup failed", exc_info=True)
            return {"cause": "", "remedies": [], "remediation_rule": ""}

    # ── the call ───────────────────────────────────────────────────────

    def questions(self, site: SitePolicy, runtime_criteria: dict[str, Any] | None = None) -> dict[str, DecisionQuestion]:
        runtime_criteria = runtime_criteria or {}
        return {
            qid: build_question(spec, runtime_criteria.get(qid))
            for qid, spec in site.question_specs.items()
        }

    async def decide(
        self,
        site_name: str,
        state: str | dict[str, Any] | list[Any],
        *,
        questions: dict[str, DecisionQuestion] | None = None,
        runtime_criteria: dict[str, Any] | None = None,
        context: dict[str, Any] | None = None,
    ) -> DecisionOutcome | None:
        """Ask the site's questions about ``state``; ``None`` = not decided.

        ``None`` is a recorded refusal or a recorded failure, never an
        answer — the caller runs its previous path. ``context`` is a few short
        identifiers (a URL, a KB slug) for the decision row; never the state.
        """
        site = self.site(site_name)
        creds = self._credentials()
        configured = bool(str(creds.get("api_key") or "").strip())
        blocked = self.blocked_by(site, configured=configured)
        if blocked:
            self.skips[(site.name, blocked)] += 1
            log.debug("typed-decisions: %s not asked (%s)", site.name, blocked)
            return None
        ctx = dict(context or {})
        started = time.perf_counter()
        try:
            qs = questions or self.questions(site, runtime_criteria)
            provider = self._provider_for(creds)
            result = await asyncio.wait_for(
                provider.decide(state, qs), timeout=self._call_cfg("timeout_seconds", 20.0),
            )
        except DecisionError as exc:
            await self._record_failure(site, exc.reason, exc.detail, started, ctx)
            return None
        except TimeoutError:
            await self._record_failure(
                site, "timeout", f"no answer within {self._call_cfg('timeout_seconds', 20.0):.0f}s", started, ctx,
            )
            return None
        except (ValueError, TypeError) as exc:
            # A question that does not construct (a runtime criteria set the
            # provider cannot take) is the CALLER's defect: visible, recorded,
            # and the previous path runs.
            log.error("typed-decisions: %s asked an invalid question: %s", site.name, exc)
            await self._record_failure(site, "invalid_request", str(exc)[:200], started, ctx)
            return None
        await self._record_success(site, result, started, ctx)
        return DecisionOutcome(
            site=site.name, mode=site.mode, applies=(site.mode == "primary"), result=result, context=ctx,
        )

    async def record_shadow_comparison(
        self,
        outcome: DecisionOutcome,
        actual: dict[str, Any],
        *,
        agreed: bool | None,
    ) -> None:
        """One ``typed_decision_shadow`` row: the typed answers beside what the
        previous path decided, so agreement is a query, not a memory."""
        if self._decisions is None:
            return
        site = self.site(outcome.site)
        typed = summarize_answers(outcome.result)
        verdict = "agreed" if agreed else ("disagreed" if agreed is not None else "uncompared")
        try:
            await self._decisions.record(
                actor=site.actor,
                action_type=SHADOW_ACTION_TYPE,
                action_target=site.name,
                contract_result="allowed",
                triggered_by=TRIGGERED_BY,
                rationale=f"shadow comparison: {verdict}",
                details={"typed": typed, "actual": dict(actual), "agreed": agreed, **outcome.context},
                result_status="ok",
            )
        except Exception:
            log.debug("typed-decisions: shadow row not recorded", exc_info=True)

    # ── accounting ─────────────────────────────────────────────────────

    async def _record_success(
        self, site: SitePolicy, result: DecisionResult, started: float, ctx: dict[str, Any],
    ) -> None:
        duration_ms = int((time.perf_counter() - started) * 1000)
        answers = summarize_answers(result)
        rationale = "; ".join(_one_line(qid, row) for qid, row in answers.items())[:240]
        if self._decisions is not None:
            try:
                await self._decisions.record(
                    actor=site.actor,
                    action_type=ACTION_TYPE,
                    action_target=site.name,
                    contract_result="allowed",
                    triggered_by=TRIGGERED_BY,
                    rationale=rationale,
                    details={
                        "provider": result.provider,
                        "model": result.model,
                        "latency_ms": result.latency_ms,
                        "input_tokens": result.input_tokens,
                        "mode": site.mode,
                        "data_class": site.data_class,
                        "answers": answers,
                        **ctx,
                    },
                    result_status="shadow" if site.mode == "shadow" else "ok",
                    duration_ms=duration_ms,
                )
            except Exception:
                log.debug("typed-decisions: decision row not recorded", exc_info=True)
        if self._costs is not None:
            try:
                await self._costs.record(
                    model=f"{COST_MODEL_PREFIX}{self.model()}",
                    input_tokens=int(result.input_tokens or 0),
                    output_tokens=int(result.output_tokens or 0),
                    action=ACTION_TYPE,
                    caller=site.name,
                    data_categories=[site.data_class],
                )
            except Exception:
                log.debug("typed-decisions: cost row not recorded", exc_info=True)

    async def _record_failure(
        self, site: SitePolicy, reason: str, detail: str, started: float, ctx: dict[str, Any],
    ) -> None:
        duration_ms = int((time.perf_counter() - started) * 1000)
        log.warning("typed-decisions: %s failed (%s): %s", site.name, reason, detail)
        if self._decisions is not None:
            try:
                await self._decisions.record(
                    actor=site.actor,
                    action_type=ACTION_TYPE,
                    action_target=site.name,
                    contract_result="failed",
                    triggered_by=TRIGGERED_BY,
                    rationale=f"{reason}: {detail}"[:240],
                    details={"reason": reason, "detail": detail, "mode": site.mode, "data_class": site.data_class, **ctx},
                    result_status="failed",
                    duration_ms=duration_ms,
                    error_type=reason,
                )
            except Exception:
                log.debug("typed-decisions: failure row not recorded", exc_info=True)
        self._emit_failure_event(site, reason, detail)

    def _emit_failure_event(self, site: SitePolicy, reason: str, detail: str) -> None:
        if self._activity is None:
            return
        key = (site.name, reason)
        now = self._clock()
        last = self._last_event_at.get(key)
        if last is not None and (now - last) < self._throttle_minutes() * 60.0:
            return
        self._last_event_at[key] = now
        explanation = self.explain_failure(reason, detail)
        try:
            self._activity.log(
                category="llm",
                action="typed_decision_failed",
                summary=f"Typed decision for {site.title} failed ({reason}); the previous path was used instead",
                importance="medium",
                details={
                    "site": site.name,
                    "reason": reason,
                    "detail": detail,
                    "cause": explanation.get("cause", ""),
                    "model": f"{COST_MODEL_PREFIX}{self.model()}",
                },
            )
        except Exception:
            log.debug("typed-decisions: failure event not emitted", exc_info=True)


def _one_line(qid: str, row: dict[str, Any]) -> str:
    if "probability" in row:
        p = row["probability"]
        return f"{qid}={p:.2f}" if isinstance(p, (int, float)) else f"{qid}=?"
    if "choice" in row:
        return f"{qid}={row['choice']}"
    return f"{qid}={row.get('score')}"


def choice_criteria_from_nodes(nodes: list[dict[str, Any]]) -> dict[str, str]:
    """``{path: "Name — description"}`` for a taxonomy-shaped node list."""
    out: dict[str, str] = {}
    for n in nodes:
        path = str(n.get("path") or "").strip()
        if not path:
            continue
        name = str(n.get("name") or path.rsplit("/", 1)[-1])
        desc = str(n.get("description") or "").strip()
        out[path] = f"{name} — {desc}" if desc else name
    return out


def fits_one_stage(criteria: dict[str, Any]) -> bool:
    return 0 < len(criteria) <= MAX_CHOICE_OPTIONS


__all__ = [
    "ACTION_TYPE",
    "CONFIG_SECTION",
    "DATA_CLASSES",
    "MODES",
    "SHADOW_ACTION_TYPE",
    "DecisionOutcome",
    "DecisionRouter",
    "SitePolicy",
    "UndeclaredSiteError",
    "build_question",
    "choice_criteria_from_nodes",
    "fits_one_stage",
    "summarize_answers",
]

"""Cost control — track LLM token usage, enforce budgets, alert on limits.

Tracks:
- Tokens per conversation, task, and day (including cache read/write)
- Estimated cost based on provider pricing (YAML-driven, Rule #12)
- Configurable daily/monthly budgets
- Pre-flight budget gate via check_budget_or_raise()

Pricing loaded from defaults/skills/_meta/model-routing/config/pricing.yaml
with vault override support.  Cache-aware: Anthropic prompt caching (~90%
discount on cached input) and OpenAI auto-caching (~75% discount) are
reflected in real cost estimates.

No agent loop should be able to burn unlimited money.
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import aiosqlite

# ── provider / mode derivation ────────────────────────────────────────────
# Kept here (not YAML) because the mapping is structural: it decodes LiteLLM
# model-ID conventions, not a business policy. Users who add a new provider
# get an "unknown/cloud" row in the exposure log, not a missing row.

_LOCAL_PROVIDERS = frozenset({"ollama", "lmstudio", "localai", "local"})  # arch:deterministic — LiteLLM provider-ID convention, not user policy


def _derive_provider(model: str) -> str:  # arch:deterministic
    """Extract provider name from a LiteLLM-style model string.

    Conventions:
        "anthropic/claude-sonnet-4..."  -> "anthropic"
        "openai/gpt-5.4"                -> "openai"
        "ollama/qwen2.5:14b"            -> "ollama"
        "ollama_chat/llama3"            -> "ollama"
        "claude-sonnet-4..." (bare)     -> "anthropic" (known-name heuristic)
        "gpt-5.4" (bare)                -> "openai"    (known-name heuristic)
        "grok-4.5" (bare)               -> "xai"       (known-name heuristic)
        <unknown bare>                  -> "unknown"
    """
    if not model:
        return "unknown"
    model = model.strip().lower()
    if "/" in model:
        head = model.split("/", 1)[0]
        # Normalize `ollama_chat` and other underscore variants
        if head.startswith("ollama"):
            return "ollama"
        return head or "unknown"
    # Bare name — best-effort guess from the most common families
    if model.startswith("claude"):
        return "anthropic"
    if model.startswith("gpt") or model.startswith("o1") or model.startswith("o3"):
        return "openai"
    if model.startswith("gemini"):
        return "google"
    if model.startswith("grok"):
        return "xai"
    if model.startswith("mistral"):
        return "mistral"
    return "unknown"


def _derive_mode(provider: str) -> str:  # arch:deterministic
    """Return `local` when data never leaves the machine; `cloud` otherwise."""
    return "local" if provider in _LOCAL_PROVIDERS else "cloud"

log = logging.getLogger(__name__)

# ── pricing loader ───────────────────────────────────────────────────────

# Hardcoded fallback — used ONLY when YAML is missing (first boot, broken install).
_FALLBACK_PRICING: dict[str, dict[str, float]] = {  # arch:deterministic — safety net
    "claude-fable-5": {"input": 10.0, "output": 50.0},
    "claude-opus-4-8": {"input": 5.0, "output": 25.0},
    "claude-sonnet-5": {"input": 3.0, "output": 15.0},
    "claude-sonnet-4-6": {"input": 3.0, "output": 15.0},
    "claude-haiku-4-5": {"input": 1.0, "output": 5.0},
    "claude-sonnet-4-20250514": {"input": 3.0, "output": 15.0},
    "gpt-5.5": {"input": 5.0, "output": 30.0},
    "gpt-5.4": {"input": 2.5, "output": 15.0},
    "gpt-4o": {"input": 2.5, "output": 10.0},
    "ollama": {"input": 0, "output": 0},
    "_default": {"input": 3.0, "output": 15.0},
}

# Module-level cache — loaded once, reloaded on set_pricing().
_pricing: dict[str, dict[str, float]] = {}


def _load_pricing_yaml(skill_loader: Any = None) -> dict[str, dict[str, float]]:
    """Load pricing from YAML via skill config resolution (vault first, then defaults).

    Falls back to direct file read if no skill_loader is available (tests, early boot).
    """
    pricing: dict[str, dict[str, float]] = {}

    # Try skill loader first (standard resolution: vault override → bundled
    # default). MUST be load_skill_config_file — pricing lives in
    # config/pricing.yaml, NOT in SKILL.md frontmatter. The previous
    # get_skill_config("model-routing", "pricing") call read frontmatter
    # (which has no pricing: key), silently returned nothing, and fell
    # through to the defaults-only direct read — vault pricing.yaml
    # overrides NEVER loaded (the feedback_skill_loader_api bug class;
    # fixed 2026-06-10).
    if skill_loader:
        try:
            data = skill_loader.load_skill_config_file("model-routing", "pricing.yaml")
            if data and isinstance(data, dict):
                pricing = {str(k): v for k, v in data.items() if isinstance(v, dict)}
        except Exception:
            pass

    # Direct file fallback (no skill loader, or skill loader returned nothing)
    if not pricing:
        try:
            import yaml
            # parents: [0]=infra, [1]=agntspace, [2]=src, [3]=server, [4]=repo root
            repo_root = Path(__file__).resolve().parents[4]
            candidates = [
                repo_root / "defaults" / "skills" / "_meta" / "model-routing" / "config" / "pricing.yaml",
            ]
            # Also check importlib resources path (installed package)
            try:
                import importlib.resources
                pkg = importlib.resources.files("agntspace") / "defaults" / "skills" / "_meta" / "model-routing" / "config" / "pricing.yaml"
                candidates.append(Path(str(pkg)))
            except Exception:
                pass

            for p in candidates:
                if p.exists():
                    with open(p, encoding="utf-8") as f:
                        data = yaml.safe_load(f)
                    if data and isinstance(data, dict):
                        pricing = {str(k): v for k, v in data.items() if isinstance(v, dict)}
                    break
        except Exception as exc:
            log.warning("Failed to load pricing.yaml: %s — using fallback", exc)

    if not pricing:
        log.info("No pricing.yaml found — using hardcoded fallback pricing")
        pricing = dict(_FALLBACK_PRICING)

    return pricing


def get_pricing() -> dict[str, dict[str, float]]:
    """Return current pricing table (module-level cache)."""
    global _pricing
    if not _pricing:
        _pricing = _load_pricing_yaml()
    return _pricing


def set_pricing(pricing: dict[str, dict[str, float]] | None = None, skill_loader: Any = None) -> None:
    """Replace the pricing cache.  Called from main.py after skill_loader is ready."""
    global _pricing
    if pricing:
        _pricing = pricing
    else:
        _pricing = _load_pricing_yaml(skill_loader)
    log.info("Pricing loaded: %d models", len(_pricing))


class BudgetExceededError(Exception):
    """Raised when budget is exceeded and enforcement is enabled."""

    def __init__(self, message: str, daily_cost: float = 0, monthly_cost: float = 0):
        self.daily_cost = daily_cost
        self.monthly_cost = monthly_cost
        super().__init__(message)


class CostTracker:
    """Tracks LLM token usage and enforces budget limits."""

    def __init__(
        self,
        db: aiosqlite.Connection,
        daily_budget: float = 10.0,
        monthly_budget: float = 100.0,
        enforce_budget: bool = True,
        db_read: aiosqlite.Connection | None = None,
    ) -> None:
        self._db = db
        # P2.2 wave 2: pure-SELECT methods (get_*, check_*, list_*, exposure
        # summary/timeline/recent, cache_stats, bill aggregates) use the
        # read-replica when wired so dashboard polls don't queue behind a
        # CostTracker.record() insert on the writer. None → falls back to
        # ``db`` for backward compat with tests + in-memory mode.
        self._db_read = db_read if db_read is not None else db
        self._daily_budget = daily_budget
        self._monthly_budget = monthly_budget
        self._enforce_budget = enforce_budget
        # Budget-exceeded throttling: log WARNING on transition into the
        # exceeded state, then downgrade subsequent log lines to DEBUG so
        # overrun days don't fill the log with identical warnings.
        self._daily_exceeded_logged: str | None = None   # date string, or None
        self._monthly_exceeded_logged: str | None = None  # YYYY-MM, or None

    async def init_schema(self) -> None:
        """Create cost tracking tables + run migrations."""
        await self._db.executescript("""
            CREATE TABLE IF NOT EXISTS cost_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                model TEXT NOT NULL,
                input_tokens INTEGER NOT NULL,
                output_tokens INTEGER NOT NULL,
                estimated_cost REAL NOT NULL,
                conversation_id TEXT,
                action TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_cost_timestamp ON cost_log(timestamp);
        """)
        # Migration: add cache token columns (idempotent)
        for col, default in [
            ("cache_read_tokens", 0),
            ("cache_write_tokens", 0),
        ]:
            try:
                await self._db.execute(
                    f"ALTER TABLE cost_log ADD COLUMN {col} INTEGER NOT NULL DEFAULT {default}"
                )
            except Exception:
                pass  # column already exists
        # Migration: add goal_id column for per-goal budget tracking
        try:
            await self._db.execute(
                "ALTER TABLE cost_log ADD COLUMN goal_id TEXT DEFAULT NULL"
            )
        except Exception:
            pass  # column already exists
        try:
            await self._db.execute(
                "CREATE INDEX IF NOT EXISTS idx_cost_goal ON cost_log(goal_id)"
            )
        except Exception:
            pass

        # Migration (§9.5 cloud exposure dashboard): per-call provenance.
        # Pre-migration rows default to empty strings / `[]` so aggregate queries
        # still work — but they group under "Unknown" until new data accumulates.
        _exposure_cols = [
            ("provider", "TEXT DEFAULT ''"),
            ("mode", "TEXT DEFAULT ''"),
            ("caller", "TEXT DEFAULT ''"),
            ("correlation_id", "TEXT DEFAULT ''"),
            ("data_categories", "TEXT DEFAULT '[]'"),
            ("skill_names", "TEXT DEFAULT '[]'"),
        ]
        for col, coltype in _exposure_cols:
            try:
                await self._db.execute(
                    f"ALTER TABLE cost_log ADD COLUMN {col} {coltype}"
                )
            except Exception:
                pass  # column already exists
        for idx_sql in (
            "CREATE INDEX IF NOT EXISTS idx_cost_provider ON cost_log(provider)",
            "CREATE INDEX IF NOT EXISTS idx_cost_caller ON cost_log(caller)",
            "CREATE INDEX IF NOT EXISTS idx_cost_mode ON cost_log(mode)",
            "CREATE INDEX IF NOT EXISTS idx_cost_correlation ON cost_log(correlation_id)",
        ):
            try:
                await self._db.execute(idx_sql)
            except Exception:
                pass

        # MCA1-04: requested-versus-actual target and attempt attribution.
        # Empty defaults preserve pre-MCA1 rows and every existing caller.
        # These fields contain bounded identifiers only; never prompts,
        # credentials or private excerpts.
        _attribution_cols = [
            ("requested_target_id", "TEXT DEFAULT ''"),
            ("requested_model", "TEXT DEFAULT ''"),
            ("actual_target_id", "TEXT DEFAULT ''"),
            ("actual_model", "TEXT DEFAULT ''"),
            ("billing_mode", "TEXT DEFAULT 'unknown'"),
            ("execution_location", "TEXT DEFAULT 'unknown'"),
            ("runtime_id", "TEXT DEFAULT ''"),
            ("account_ref", "TEXT DEFAULT ''"),
            ("call_id", "TEXT DEFAULT ''"),
            ("parent_call_id", "TEXT DEFAULT ''"),
            ("attempt_id", "TEXT DEFAULT ''"),
            ("call_kind", "TEXT DEFAULT 'inference'"),
            ("provider_cash_cost", "REAL DEFAULT NULL"),
            ("api_equivalent_estimate", "REAL DEFAULT NULL"),
        ]
        for col, coltype in _attribution_cols:
            try:
                await self._db.execute(f"ALTER TABLE cost_log ADD COLUMN {col} {coltype}")
            except Exception:
                pass
        for idx_sql in (
            "CREATE INDEX IF NOT EXISTS idx_cost_actual_target ON cost_log(actual_target_id)",
            "CREATE INDEX IF NOT EXISTS idx_cost_call_id ON cost_log(call_id)",
            "CREATE INDEX IF NOT EXISTS idx_cost_attempt_id ON cost_log(attempt_id)",
        ):
            try:
                await self._db.execute(idx_sql)
            except Exception:
                pass

        # Migration (P4.3 cost-routing observability): tier_requested +
        # tier_resolved + cost_routing_rule. Pre-migration rows default to
        # empty strings — they predate cost_routing so legitimately have
        # no tier-resolution telemetry. New rows after this ship get
        # populated whenever ``current_routing_decision()`` returns non-None
        # at record time (which is every ModelRouter.resolve() callsite).
        _routing_cols = [
            ("tier_requested", "TEXT DEFAULT ''"),
            ("tier_resolved", "TEXT DEFAULT ''"),
            ("cost_routing_rule", "TEXT DEFAULT ''"),
            # WFL1-02: the stored workflow run step a row was spent on,
            # ``<run>/<step>/<turn>.<attempt>`` (infra/run_step_scope.py).
            ("run_step", "TEXT DEFAULT ''"),
        ]
        for col, coltype in _routing_cols:
            try:
                await self._db.execute(
                    f"ALTER TABLE cost_log ADD COLUMN {col} {coltype}"
                )
            except Exception:
                pass  # column already exists
        for idx_sql in (
            "CREATE INDEX IF NOT EXISTS idx_cost_tier_resolved ON cost_log(tier_resolved)",
            "CREATE INDEX IF NOT EXISTS idx_cost_routing_rule ON cost_log(cost_routing_rule)",
            "CREATE INDEX IF NOT EXISTS idx_cost_run_step ON cost_log(run_step)",
        ):
            try:
                await self._db.execute(idx_sql)
            except Exception:
                pass
        await self._db.commit()

    async def record(
        self,
        model: str,
        input_tokens: int,
        output_tokens: int,
        conversation_id: str | None = None,
        action: str | None = None,
        cache_read_tokens: int = 0,
        cache_write_tokens: int = 0,
        provider_cost: float | None = None,
        goal_id: str | None = None,
        caller: str | None = None,
        data_categories: list[str] | None = None,
        correlation_id: str | None = None,
        attribution=None,  # noqa: ANN001 - InferenceAttribution without import cycle
    ) -> dict:
        """Record token usage and check budget.

        When provider_cost is set (from LiteLLM's built-in cost calculator),
        it is used as-is — more accurate than any YAML because LiteLLM tracks
        price changes, tiered pricing, and provider-specific discounts.
        Falls back to YAML-based estimate when provider_cost is None.

        Cloud-exposure fields (§9.5):
            caller          — pipeline that triggered the call (e.g. "chat",
                              "daily-briefing", "wq-ingest"). If None, derived
                              from the current correlation_id in context.
            data_categories — free-form list of what data was in the prompt
                              (e.g. ["identity", "journal_today", "memory"]).
                              Callers that know what they sent should populate
                              this; otherwise it stays empty and the dashboard
                              falls back to caller-based inference.
            correlation_id  — causal chain this call belongs to. If None,
                              read from the current correlation_id contextvar.

        Returns dict with cost info and whether budget is exceeded.
        """
        from agntspace.llm.attribution import current_inference_attribution

        attribution = attribution or current_inference_attribution()
        if attribution is not None:
            attribution = attribution.normalized()
        billing_mode = attribution.billing_mode if attribution else "unknown"
        api_equivalent_estimate = self._estimate_cost(
            model, input_tokens, output_tokens,
            cache_read_tokens, cache_write_tokens,
        )
        if billing_mode == "subscription":
            # The provider reports usage, not a per-call cash charge. Keep the
            # comparison estimate separate and out of API-dollar budgets.
            cost = 0.0
            provider_cash_cost = None
        elif provider_cost is not None and provider_cost > 0:
            cost = provider_cost
            provider_cash_cost = provider_cost
        else:
            cost = api_equivalent_estimate
            provider_cash_cost = None
        now = datetime.now(UTC).isoformat()

        # Exposure metadata — auto-derive from context if not explicit.
        if correlation_id is None:
            try:
                from agntspace.activity.decisions import current_correlation_id
                correlation_id = current_correlation_id() or ""
            except Exception:
                correlation_id = ""
        if caller is None:
            try:
                from agntspace.activity.decisions import caller_from_correlation_id
                caller = caller_from_correlation_id(correlation_id or "")
            except Exception:
                caller = ""
        provider = _derive_provider(model)
        mode = _derive_mode(provider)
        categories_json = json.dumps(data_categories or [])
        from agntspace.infra.skill_cost_scope import current_skill_costs

        skill_names_json = json.dumps(current_skill_costs(), ensure_ascii=False)
        from agntspace.infra.run_step_scope import current_run_step

        run_step = current_run_step()

        requested_target_id = attribution.requested_target_id if attribution else ""
        requested_model = attribution.requested_model if attribution else ""
        actual_target_id = attribution.actual_target_id if attribution else ""
        actual_model = attribution.actual_model if attribution else model
        execution_location = attribution.execution_location if attribution else "unknown"
        runtime_id = attribution.runtime_id if attribution else ""
        account_ref = attribution.account_ref if attribution else ""
        call_id = attribution.call_id if attribution else ""
        parent_call_id = attribution.parent_call_id if attribution else ""
        attempt_id = attribution.attempt_id if attribution else ""
        call_kind = attribution.call_kind if attribution else "inference"

        # P4.3 cost-routing telemetry — pulled from contextvar set by the
        # most recent ModelRouter.resolve() call in this Task. Defaults to
        # empty strings when no resolve has run (e.g. tests / direct LLM
        # calls without router). NEVER raises — the cost_log row lands
        # regardless of telemetry state.
        tier_requested = ""
        tier_resolved = ""
        cost_routing_rule = ""
        try:
            from agntspace.llm.model_router import current_routing_decision
            _decision = current_routing_decision()
            if _decision is not None:
                tier_requested = _decision.tier_requested
                tier_resolved = _decision.tier_resolved
                cost_routing_rule = _decision.rule_name
        except Exception:
            log.debug("CostTracker.record: routing-decision lookup failed",
                      exc_info=True)

        await self._db.execute(
            "INSERT INTO cost_log (timestamp, model, input_tokens, output_tokens, "
            "cache_read_tokens, cache_write_tokens, estimated_cost, conversation_id, "
            "action, goal_id, provider, mode, caller, correlation_id, data_categories, "
            "tier_requested, tier_resolved, cost_routing_rule, skill_names, "
            "requested_target_id, requested_model, actual_target_id, actual_model, "
            "billing_mode, execution_location, runtime_id, account_ref, call_id, "
            "parent_call_id, attempt_id, call_kind, provider_cash_cost, "
            "api_equivalent_estimate, run_step) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, "
            "?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (now, model, input_tokens, output_tokens,
             cache_read_tokens, cache_write_tokens, cost, conversation_id,
             action, goal_id, provider, mode, caller or "",
             correlation_id or "", categories_json,
             tier_requested, tier_resolved, cost_routing_rule, skill_names_json,
             requested_target_id, requested_model, actual_target_id, actual_model,
             billing_mode, execution_location, runtime_id, account_ref, call_id,
             parent_call_id, attempt_id, call_kind, provider_cash_cost,
             api_equivalent_estimate, run_step),
        )
        await self._db.commit()

        # Check budgets
        daily = await self.get_daily_cost()
        monthly = await self.get_monthly_cost()

        budget_exceeded = False
        warning = None

        # Same LOCAL day/month key the budget windows above use
        # (get_daily_cost / get_monthly_cost). A naive _dt.now() here was a
        # third boundary: the dedup key could roll over hours away from the
        # bucket it dedups, re-warning or staying silent across the seam.
        from agntspace.infra.timezone import local_today, now_local
        today = local_today()
        this_month = now_local().strftime("%Y-%m")

        if self._daily_budget > 0 and daily >= self._daily_budget:
            budget_exceeded = True
            warning = f"Daily budget exceeded: ${daily:.2f} / ${self._daily_budget:.2f}"
            if self._daily_exceeded_logged != today:
                log.warning(warning)
                self._daily_exceeded_logged = today
            else:
                log.debug(warning)

        if self._monthly_budget > 0 and monthly >= self._monthly_budget:
            budget_exceeded = True
            warning = f"Monthly budget exceeded: ${monthly:.2f} / ${self._monthly_budget:.2f}"
            if self._monthly_exceeded_logged != this_month:
                log.warning(warning)
                self._monthly_exceeded_logged = this_month
            else:
                log.debug(warning)

        # Alert at 80%
        if not warning and self._daily_budget > 0 and daily >= self._daily_budget * 0.8:
            warning = f"Approaching daily budget: ${daily:.2f} / ${self._daily_budget:.2f}"

        return {
            "cost": cost,
            "provider_cash_cost": provider_cash_cost,
            "api_equivalent_estimate": api_equivalent_estimate,
            "daily_total": daily,
            "monthly_total": monthly,
            "budget_exceeded": budget_exceeded,
            "warning": warning,
        }

    # ── §9.5 cloud-exposure surface ──────────────────────────────────────
    #
    # Every agent action is already recorded in the decision log (what + why);
    # every LLM call is already in the cost log (how many tokens). These
    # helpers answer the third question users deserve the answer to: WHAT
    # left my machine, WHERE did it go, and through which pipeline.
    #
    # None of these methods write. Pure read surface over the existing log.

    async def get_exposure_summary(
        self,
        since_iso: str | None = None,
        until_iso: str | None = None,
        include_local: bool = False,
    ) -> dict:
        """Aggregate cloud-LLM exposure over a time window.

        Args:
            since_iso, until_iso: ISO-8601 timestamps bounding the window.
                `since_iso=None` → 30 days ago (default privacy-dashboard view).
                `until_iso=None` → now.
            include_local: if False (default), local-mode calls (Ollama et al.)
                are excluded entirely because they never leave the machine.
                A dashboard that wants a "total LLM spend" view can flip it on.

        Returns:
            {
                "window":  {"since": iso, "until": iso, "include_local": bool},
                "totals":  {cloud_calls, cloud_input_tokens, cloud_output_tokens,
                            cloud_cached_tokens, cloud_cost, local_calls,
                            local_input_tokens, local_output_tokens},
                "by_provider": [{"provider", "mode", "calls", "input_tokens",
                                 "output_tokens", "cached_tokens", "cost"}...],
                "by_caller":   [{"caller", "calls", "input_tokens", "output_tokens",
                                 "cost", "providers": [provider, ...]}...],
                "by_model":    [{"model", "provider", "mode", "calls",
                                 "input_tokens", "output_tokens", "cost"}...],
            }

        Sorted: providers by calls DESC, callers by input_tokens DESC.
        """
        from datetime import timedelta

        if since_iso is None:
            since_iso = (datetime.now(UTC) - timedelta(days=30)).isoformat()
        if until_iso is None:
            until_iso = datetime.now(UTC).isoformat()

        where = "WHERE timestamp >= ? AND timestamp <= ?"
        params: list[Any] = [since_iso, until_iso]
        if not include_local:
            where += " AND (mode != ? OR mode IS NULL)"
            params.append("local")

        # Totals (two rows: one for cloud, one for local — or just cloud if
        # include_local=False).
        # P2.2: pure SELECT — read-replica path.
        cursor = await self._db_read.execute(
            f"SELECT COALESCE(mode, '') as m, COUNT(*), "
            f"COALESCE(SUM(input_tokens), 0), COALESCE(SUM(output_tokens), 0), "
            f"COALESCE(SUM(cache_read_tokens + cache_write_tokens), 0), "
            f"COALESCE(SUM(estimated_cost), 0.0) "
            f"FROM cost_log {where} GROUP BY m",
            params,
        )
        total_rows = await cursor.fetchall()
        totals = {
            "cloud_calls": 0, "cloud_input_tokens": 0, "cloud_output_tokens": 0,
            "cloud_cached_tokens": 0, "cloud_cost": 0.0,
            "local_calls": 0, "local_input_tokens": 0, "local_output_tokens": 0,
        }
        for row in total_rows:
            m = (row[0] or "").lower()
            if m == "local":
                totals["local_calls"] += int(row[1])
                totals["local_input_tokens"] += int(row[2])
                totals["local_output_tokens"] += int(row[3])
            else:
                totals["cloud_calls"] += int(row[1])
                totals["cloud_input_tokens"] += int(row[2])
                totals["cloud_output_tokens"] += int(row[3])
                totals["cloud_cached_tokens"] += int(row[4])
                totals["cloud_cost"] += float(row[5])
        totals["cloud_cost"] = round(totals["cloud_cost"], 6)

        # By provider
        # P2.2: pure SELECT — read-replica path.
        cursor = await self._db_read.execute(
            f"SELECT COALESCE(provider, 'unknown'), COALESCE(mode, ''), COUNT(*), "
            f"COALESCE(SUM(input_tokens), 0), COALESCE(SUM(output_tokens), 0), "
            f"COALESCE(SUM(cache_read_tokens + cache_write_tokens), 0), "
            f"COALESCE(SUM(estimated_cost), 0.0) "
            f"FROM cost_log {where} "
            f"GROUP BY COALESCE(provider, 'unknown'), COALESCE(mode, '') "
            f"ORDER BY COUNT(*) DESC",
            params,
        )
        by_provider = [
            {
                "provider": row[0] or "unknown",
                "mode": row[1] or "unknown",
                "calls": int(row[2]),
                "input_tokens": int(row[3]),
                "output_tokens": int(row[4]),
                "cached_tokens": int(row[5]),
                "cost": round(float(row[6]), 6),
            }
            for row in await cursor.fetchall()
        ]

        # By caller
        # P2.2: pure SELECT — read-replica path.
        cursor = await self._db_read.execute(
            f"SELECT COALESCE(caller, ''), COUNT(*), "
            f"COALESCE(SUM(input_tokens), 0), COALESCE(SUM(output_tokens), 0), "
            f"COALESCE(SUM(estimated_cost), 0.0) "
            f"FROM cost_log {where} "
            f"GROUP BY COALESCE(caller, '') "
            f"ORDER BY SUM(input_tokens) DESC, COUNT(*) DESC",
            params,
        )
        caller_rows = await cursor.fetchall()

        # Secondary query: providers per caller (avoids an SQLite GROUP_CONCAT
        # dependency and keeps the result shape deterministic).
        # P2.2: pure SELECT — read-replica path.
        cursor = await self._db_read.execute(
            f"SELECT COALESCE(caller, ''), COALESCE(provider, 'unknown'), COUNT(*) "
            f"FROM cost_log {where} "
            f"GROUP BY COALESCE(caller, ''), COALESCE(provider, 'unknown')",
            params,
        )
        providers_per_caller: dict[str, list[str]] = {}
        for row in await cursor.fetchall():
            providers_per_caller.setdefault(row[0] or "", []).append(row[1] or "unknown")

        by_caller = [
            {
                "caller": row[0] or "(ad-hoc)",
                "calls": int(row[1]),
                "input_tokens": int(row[2]),
                "output_tokens": int(row[3]),
                "cost": round(float(row[4]), 6),
                "providers": sorted(set(providers_per_caller.get(row[0] or "", []))),
            }
            for row in caller_rows
        ]

        # By model (for the "which specific models received my data" drill-down)
        # P2.2: pure SELECT — read-replica path.
        cursor = await self._db_read.execute(
            f"SELECT model, COALESCE(provider, 'unknown'), COALESCE(mode, ''), COUNT(*), "
            f"COALESCE(SUM(input_tokens), 0), COALESCE(SUM(output_tokens), 0), "
            f"COALESCE(SUM(estimated_cost), 0.0) "
            f"FROM cost_log {where} GROUP BY model ORDER BY COUNT(*) DESC",
            params,
        )
        by_model = [
            {
                "model": row[0],
                "provider": row[1] or "unknown",
                "mode": row[2] or "unknown",
                "calls": int(row[3]),
                "input_tokens": int(row[4]),
                "output_tokens": int(row[5]),
                "cost": round(float(row[6]), 6),
            }
            for row in await cursor.fetchall()
        ]

        return {
            "window": {
                "since": since_iso,
                "until": until_iso,
                "include_local": include_local,
            },
            "totals": totals,
            "by_provider": by_provider,
            "by_caller": by_caller,
            "by_model": by_model,
        }

    async def get_exposure_timeline(
        self,
        since_iso: str | None = None,
        until_iso: str | None = None,
        bucket: str = "day",
        include_local: bool = False,
    ) -> list[dict]:
        """Return exposure bucketed over time for a sparkline/chart.

        bucket: "day" (default) | "hour".
        Rows: [{bucket: iso-prefix, cloud_calls, cloud_input_tokens,
                cloud_output_tokens, cloud_cost, local_calls}, ...] oldest first.
        """
        from datetime import timedelta

        if since_iso is None:
            since_iso = (datetime.now(UTC) - timedelta(days=30)).isoformat()
        if until_iso is None:
            until_iso = datetime.now(UTC).isoformat()
        bucket = bucket if bucket in ("day", "hour") else "day"
        slice_len = 10 if bucket == "day" else 13  # "2026-04-24" / "2026-04-24T12"

        where_mode = "" if include_local else " AND (mode != 'local' OR mode IS NULL)"
        # P2.2: pure SELECT — read-replica path.
        cursor = await self._db_read.execute(
            f"SELECT SUBSTR(timestamp, 1, {slice_len}) as b, COALESCE(mode, ''), "
            f"COUNT(*), COALESCE(SUM(input_tokens), 0), "
            f"COALESCE(SUM(output_tokens), 0), COALESCE(SUM(estimated_cost), 0.0) "
            f"FROM cost_log WHERE timestamp >= ? AND timestamp <= ?{where_mode} "
            f"GROUP BY b, COALESCE(mode, '') ORDER BY b ASC",
            (since_iso, until_iso),
        )
        raw = await cursor.fetchall()
        buckets: dict[str, dict] = {}
        for row in raw:
            b = row[0]
            m = (row[1] or "").lower()
            entry = buckets.setdefault(b, {
                "bucket": b,
                "cloud_calls": 0, "cloud_input_tokens": 0,
                "cloud_output_tokens": 0, "cloud_cost": 0.0,
                "local_calls": 0,
            })
            if m == "local":
                entry["local_calls"] += int(row[2])
            else:
                entry["cloud_calls"] += int(row[2])
                entry["cloud_input_tokens"] += int(row[3])
                entry["cloud_output_tokens"] += int(row[4])
                entry["cloud_cost"] += float(row[5])
        return [
            {**v, "cloud_cost": round(v["cloud_cost"], 6)}
            for v in sorted(buckets.values(), key=lambda x: x["bucket"])
        ]

    async def get_exposure_recent(
        self,
        limit: int = 50,
        include_local: bool = False,
    ) -> list[dict]:
        """Return the most recent exposure rows, newest first.

        Each row carries the cost/exposure facts plus identifier-only inference
        attribution.  Requested and actual targets let the UI make routing and
        failover visible without returning prompts, account secrets, or output.
        """
        limit = max(1, min(int(limit), 500))
        where = ""
        params: list[Any] = []
        if not include_local:
            where = "WHERE (mode != 'local' OR mode IS NULL)"

        # P2.2: pure SELECT — read-replica path.
        cursor = await self._db_read.execute(
            f"SELECT timestamp, COALESCE(provider, 'unknown'), COALESCE(mode, ''), "
            f"model, COALESCE(caller, ''), input_tokens, output_tokens, "
            f"cache_read_tokens, cache_write_tokens, estimated_cost, "
            f"COALESCE(correlation_id, ''), COALESCE(data_categories, '[]'), "
            f"COALESCE(action, ''), goal_id, provider_cash_cost, "
            f"api_equivalent_estimate, COALESCE(billing_mode, 'unknown'), "
            f"COALESCE(requested_target_id, ''), COALESCE(requested_model, ''), "
            f"COALESCE(actual_target_id, ''), COALESCE(actual_model, ''), "
            f"COALESCE(execution_location, ''), COALESCE(runtime_id, ''), "
            f"COALESCE(account_ref, ''), COALESCE(call_id, ''), "
            f"COALESCE(parent_call_id, ''), COALESCE(attempt_id, ''), "
            f"COALESCE(call_kind, '') "
            f"FROM cost_log {where} ORDER BY id DESC LIMIT ?",
            (*params, limit),
        )
        rows = await cursor.fetchall()
        out = []
        for row in rows:
            try:
                cats = json.loads(row[11]) if row[11] else []
                if not isinstance(cats, list):
                    cats = []
            except Exception:
                cats = []
            out.append({
                "timestamp": row[0],
                "provider": row[1] or "unknown",
                "mode": row[2] or "unknown",
                "model": row[3],
                "caller": row[4] or "(ad-hoc)",
                "input_tokens": int(row[5]),
                "output_tokens": int(row[6]),
                "cache_read_tokens": int(row[7] or 0),
                "cache_write_tokens": int(row[8] or 0),
                "estimated_cost": round(float(row[9]), 6),
                "correlation_id": row[10] or "",
                "data_categories": cats,
                "action": row[12] or "",
                "goal_id": row[13],
                "provider_cash_cost": (
                    round(float(row[14]), 6) if row[14] is not None else None
                ),
                "api_equivalent_estimate": (
                    round(float(row[15]), 6) if row[15] is not None else None
                ),
                "billing_mode": row[16] or "unknown",
                "requested_target_id": row[17] or "",
                "requested_model": row[18] or "",
                "actual_target_id": row[19] or "",
                "actual_model": row[20] or "",
                "execution_location": row[21] or "",
                "runtime_id": row[22] or "",
                "account_ref": row[23] or "",
                "call_id": row[24] or "",
                "parent_call_id": row[25] or "",
                "attempt_id": row[26] or "",
                "call_kind": row[27] or "",
            })
        return out

    async def get_skill_costs(self, since_iso: str) -> dict:
        """Exclusive totals per recorded skill set; shared calls are never split.

        Old rows remain unattributed. Caller and correlation still own routine
        budgets and causal totals, independently of this additional dimension.
        """
        cursor = await self._db_read.execute(
            "SELECT COALESCE(skill_names, '[]'), COUNT(*), SUM(estimated_cost), "
            "SUM(input_tokens), SUM(output_tokens), MIN(timestamp), MAX(timestamp) "
            "FROM cost_log WHERE timestamp >= ? GROUP BY COALESCE(skill_names, '[]')",
            (since_iso,),
        )
        items = []
        total = 0.0
        unattributed = 0.0
        unattributed_calls = 0
        for names_json, calls, cost, inputs, outputs, first, last in await cursor.fetchall():
            cost = float(cost or 0)
            total += cost
            try:
                names = json.loads(names_json)
                valid = isinstance(names, list) and names and all(isinstance(n, str) and n for n in names)
            except (ValueError, TypeError):
                valid = False
            if not valid:
                unattributed += cost
                unattributed_calls += calls
                continue
            items.append({"skills": sorted(set(names)), "cost_usd": cost, "calls": calls,
                          "input_tokens": inputs, "output_tokens": outputs,
                          "first_call_at": first, "last_call_at": last, "shared": len(set(names)) > 1})
        items.sort(key=lambda row: (-row["cost_usd"], row["skills"]))
        return {"items": items, "total": len(items), "total_cost_usd": total,
                "attributed_cost_usd": total - unattributed,
                "unattributed_cost_usd": unattributed, "unattributed_calls": unattributed_calls}

    async def get_correlation_cost(self, correlation_id: str) -> dict:
        """Spend of one causal chain (one cron run, one chat turn): true
        totals over every cost row carrying ``correlation_id``."""
        empty = {"cost_usd": 0.0, "calls": 0, "input_tokens": 0, "output_tokens": 0}
        if not correlation_id:
            return empty
        # P2.2: pure SELECT — read-replica path.
        cursor = await self._db_read.execute(
            "SELECT COALESCE(SUM(estimated_cost), 0), COUNT(*), COALESCE(SUM(input_tokens), 0), "
            "COALESCE(SUM(output_tokens), 0) FROM cost_log WHERE correlation_id = ?",
            (correlation_id,),
        )
        row = await cursor.fetchone()
        if not row:
            return empty
        return {"cost_usd": float(row[0] or 0.0), "calls": int(row[1] or 0),
                "input_tokens": int(row[2] or 0), "output_tokens": int(row[3] or 0)}

    async def get_run_step_costs(self, run_id: str) -> dict[str, float]:
        """Spend of one stored workflow run per step (WFL1-03): true totals over
        every cost row whose ``run_step`` names the run, summed over the step's
        turns and attempts. A step with no row is absent, not zero."""
        if not run_id:
            return {}
        pattern = run_id.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "/%"
        # P2.2: pure SELECT — read-replica path.
        cursor = await self._db_read.execute(
            "SELECT run_step, COALESCE(SUM(estimated_cost), 0) FROM cost_log "
            "WHERE run_step LIKE ? ESCAPE '\\' GROUP BY run_step",
            (pattern,),
        )
        out: dict[str, float] = {}
        for run_step, cost in await cursor.fetchall():
            parts = str(run_step or "").split("/")
            if len(parts) < 3 or parts[0] != run_id or not parts[1]:
                continue
            out[parts[1]] = out.get(parts[1], 0.0) + float(cost or 0.0)
        return out

    async def get_caller_costs(self, callers: list[str], since_iso: str) -> dict[str, dict]:
        """Spend per caller since ``since_iso``: ``{caller: {cost_usd, calls,
        input_tokens, output_tokens}}``, true totals, every requested caller
        present (zero when it spent nothing)."""
        out = {c: {"cost_usd": 0.0, "calls": 0, "input_tokens": 0, "output_tokens": 0} for c in callers}
        if not callers:
            return out
        marks = ",".join("?" for _ in callers)
        # P2.2: pure SELECT — read-replica path.
        cursor = await self._db_read.execute(
            f"SELECT caller, COALESCE(SUM(estimated_cost), 0), COUNT(*), COALESCE(SUM(input_tokens), 0), "
            f"COALESCE(SUM(output_tokens), 0) FROM cost_log WHERE caller IN ({marks}) AND timestamp >= ? "
            f"GROUP BY caller",
            (*callers, since_iso),
        )
        for row in await cursor.fetchall():
            out[row[0]] = {"cost_usd": float(row[1] or 0.0), "calls": int(row[2] or 0),
                           "input_tokens": int(row[3] or 0), "output_tokens": int(row[4] or 0)}
        return out

    async def conversation_calls(
        self, since_iso: str, *, conversation_id: str | None = None, callers: list[str] | None = None,
    ) -> list[dict]:
        """Calls tied to a conversation since ``since_iso``, oldest first: what
        the prompt-cache state and replay read (``llm/cache_status.py``)."""
        sql = (
            "SELECT timestamp, model, input_tokens, cache_read_tokens, cache_write_tokens, "
            "conversation_id, COALESCE(caller, '') FROM cost_log "
            "WHERE timestamp >= ? AND COALESCE(conversation_id, '') != ''"
        )
        args: list = [since_iso]
        if conversation_id:
            sql += " AND conversation_id = ?"
            args.append(conversation_id)
        if callers:
            sql += f" AND COALESCE(caller, '') IN ({','.join('?' * len(callers))})"
            args.extend(callers)
        cursor = await self._db_read.execute(sql + " ORDER BY timestamp ASC", tuple(args))
        keys = ("timestamp", "model", "input_tokens", "cache_read_tokens", "cache_write_tokens",
                "conversation_id", "caller")
        return [dict(zip(keys, row, strict=True)) for row in await cursor.fetchall()]

    async def get_goal_cost(self, goal_id: str) -> float:
        """Return total cost spent on a specific goal."""
        # P2.2: pure SELECT — read-replica path.
        cursor = await self._db_read.execute(
            "SELECT COALESCE(SUM(estimated_cost), 0) FROM cost_log WHERE goal_id = ?",
            (goal_id,),
        )
        row = await cursor.fetchone()
        return float(row[0]) if row else 0.0

    async def get_conversation_cost(
        self, conv_id: str, *, since_iso: str | None = None,
    ) -> float:
        """Return total cost spent on a conversation, optionally since
        an ISO timestamp.

        P2.4 (2026-05-11 night-5f) — primary consumer is the
        per-conversation arc consolidation budget gate, which uses
        ``since_iso = last_consolidated_at`` to ask "how much have we
        spent on this conversation SINCE we last summarized it?".

        Returns 0.0 on missing conv_id / no rows / any error so a broken
        CostTracker degrades the gate to "always allow" rather than
        locking out consolidation. Matches the get_goal_cost contract.
        """
        if not conv_id:
            return 0.0
        try:
            # P2.2: pure SELECT — read-replica path.
            if since_iso:
                cursor = await self._db_read.execute(
                    "SELECT COALESCE(SUM(estimated_cost), 0) FROM cost_log "
                    "WHERE conversation_id = ? AND timestamp >= ?",
                    (conv_id, since_iso),
                )
            else:
                cursor = await self._db_read.execute(
                    "SELECT COALESCE(SUM(estimated_cost), 0) FROM cost_log "
                    "WHERE conversation_id = ?",
                    (conv_id,),
                )
            row = await cursor.fetchone()
            return float(row[0]) if row else 0.0
        except Exception:
            log.debug(
                "get_conversation_cost failed for conv=%r since=%r",
                conv_id, since_iso, exc_info=True,
            )
            return 0.0

    async def get_goal_cost_breakdown(self, goal_id: str, limit: int = 100) -> list[dict]:
        """Return individual cost entries for a goal, newest first."""
        # P2.2: pure SELECT — read-replica path.
        cursor = await self._db_read.execute(
            "SELECT timestamp, model, input_tokens, output_tokens, "
            "cache_read_tokens, cache_write_tokens, estimated_cost, action "
            "FROM cost_log WHERE goal_id = ? ORDER BY timestamp DESC LIMIT ?",
            (goal_id, limit),
        )
        rows = await cursor.fetchall()
        return [
            {
                "timestamp": row[0],
                "model": row[1],
                "input_tokens": row[2],
                "output_tokens": row[3],
                "cache_read_tokens": row[4],
                "cache_write_tokens": row[5],
                "estimated_cost": row[6],
                "action": row[7] or "",
            }
            for row in rows
        ]

    async def check_goal_budget(self, goal_id: str, budget: float) -> dict:
        """Check if a goal's budget allows another dispatch.

        Returns {allowed, spent, budget, remaining}.
        """
        spent = await self.get_goal_cost(goal_id)
        remaining = max(0.0, budget - spent)
        return {
            "allowed": remaining > 0,
            "spent": spent,
            "budget": budget,
            "remaining": remaining,
        }

    async def check_budget(self) -> dict:
        """Check if budget allows another request."""
        daily = await self.get_daily_cost()
        monthly = await self.get_monthly_cost()

        exceeded = False
        if self._daily_budget > 0 and daily >= self._daily_budget:
            exceeded = True
        if self._monthly_budget > 0 and monthly >= self._monthly_budget:
            exceeded = True

        return {
            "allowed": not exceeded,
            "daily_cost": daily,
            "daily_budget": self._daily_budget,
            "monthly_cost": monthly,
            "monthly_budget": self._monthly_budget,
            "daily_remaining": max(0, self._daily_budget - daily),
            "monthly_remaining": max(0, self._monthly_budget - monthly),
            "enforce_budget": self._enforce_budget,
        }

    async def check_budget_or_raise(self) -> None:
        """Pre-flight budget gate.  Raises BudgetExceededError when over budget.

        Call this BEFORE making an LLM request.  When enforce_budget is False
        (user opted out), this is a no-op.
        """
        if not self._enforce_budget:
            return
        result = await self.check_budget()
        if not result["allowed"]:
            raise BudgetExceededError(
                f"Budget exceeded — daily ${result['daily_cost']:.2f}/${result['daily_budget']:.2f}, "
                f"monthly ${result['monthly_cost']:.2f}/${result['monthly_budget']:.2f}. "
                f"Increase your budget in Settings → Costs, or disable enforcement.",
                daily_cost=result["daily_cost"],
                monthly_cost=result["monthly_cost"],
            )

    async def get_daily_cost(self) -> float:
        """Get total cost for today — the USER's today.

        The window opens at local midnight expressed as a UTC instant, not at
        UTC midnight. This gates ``check_budget_or_raise`` and therefore blocks
        real requests, so the boundary is not cosmetic: on the old UTC-midnight
        bound a Stockholm user's 00:00-02:00 spend counted against YESTERDAY —
        so someone who exhausted the cap stayed hard-blocked past midnight
        instead of getting a fresh day. West of UTC it fails the other way: the
        reset landed ~19:00 local, allowing nearly two days of spend inside one
        local day.
        """
        from agntspace.infra.timezone import local_day_start_utc

        # P2.2: pure SELECT — read-replica path.
        cursor = await self._db_read.execute(
            "SELECT COALESCE(SUM(estimated_cost), 0) FROM cost_log WHERE timestamp >= ?",
            (local_day_start_utc().isoformat(),),
        )
        row = await cursor.fetchone()
        return row[0] if row else 0.0

    async def get_monthly_cost(self) -> float:
        """Get total cost for this month — the USER's month.

        Same boundary contract as :meth:`get_daily_cost`; this one is what the
        user checks their bill against, so it is wrong exactly at the month
        boundary where they look.
        """
        from agntspace.infra.timezone import local_month_start_utc

        # P2.2: pure SELECT — read-replica path.
        cursor = await self._db_read.execute(
            "SELECT COALESCE(SUM(estimated_cost), 0) FROM cost_log WHERE timestamp >= ?",
            (local_month_start_utc().isoformat(),),
        )
        row = await cursor.fetchone()
        return row[0] if row else 0.0

    async def get_usage_summary(self, days: int = 7) -> dict:
        """Get usage summary for the dashboard."""
        from datetime import timedelta

        cutoff = (datetime.now(UTC) - timedelta(days=days)).isoformat()
        # P2.2: pure SELECT — read-replica path.
        cursor = await self._db_read.execute(
            "SELECT model, SUM(input_tokens), SUM(output_tokens), "
            "SUM(estimated_cost), COUNT(*), "
            "SUM(cache_read_tokens), SUM(cache_write_tokens) "
            "FROM cost_log "
            "WHERE timestamp >= ? GROUP BY model",
            (cutoff,),
        )
        rows = await cursor.fetchall()

        models = {}
        total_cost = 0
        total_requests = 0
        total_cache_read = 0
        total_cache_write = 0
        for row in rows:
            cr = row[5] or 0
            cw = row[6] or 0
            models[row[0]] = {
                "input_tokens": row[1],
                "output_tokens": row[2],
                "cost": row[3],
                "requests": row[4],
                "cache_read_tokens": cr,
                "cache_write_tokens": cw,
            }
            total_cost += row[3]
            total_requests += row[4]
            total_cache_read += cr
            total_cache_write += cw

        return {
            "period_days": days,
            "total_cost": total_cost,
            "total_requests": total_requests,
            "total_cache_read_tokens": total_cache_read,
            "total_cache_write_tokens": total_cache_write,
            "by_model": models,
            "daily_budget": self._daily_budget,
            "monthly_budget": self._monthly_budget,
            "daily_cost": await self.get_daily_cost(),
            "monthly_cost": await self.get_monthly_cost(),
        }

    async def get_cache_stats(self, days: int = 7) -> dict:
        """P1.6 (2026-05-09): Anthropic prompt-cache effectiveness.

        Surfaces per-model breakdown of:
        - ``cache_read_tokens`` — input tokens served from the cache (~10%
          of full price on Anthropic).
        - ``cache_write_tokens`` — input tokens written to the cache
          (~125% of full price; one-time per prefix).
        - ``input_tokens`` — the WHOLE prompt. LiteLLM's ``prompt_tokens``
          already holds the cached part: OpenAI counts cached tokens inside
          it, and for Anthropic LiteLLM adds the cache reads and writes to it
          (``llms/anthropic/chat/transformation.py``). ``_estimate_cost``
          relies on the same fact (standard input = input − cache reads).
        - ``hit_ratio`` — ``cache_read / input``: the share of the prompt
          served from the cache. It used to divide by ``input + cache_read +
          cache_write``, counting the cached part twice, so it read low
          (15% for a day that was really 18%).
        - ``estimated_savings_usd`` — best-effort dollar estimate using
          Anthropic's published 0.9× discount on cached reads (input
          token cost we would have paid × 0.9, less cache_write
          surcharge of ~0.25× on the writes themselves).

        Pure read; never raises on missing data — empty cost log returns
        a zero-shaped dict.
        """
        from datetime import timedelta

        cutoff = (datetime.now(UTC) - timedelta(days=days)).isoformat()

        # Discriminate by provider: only Anthropic-family models produce
        # non-zero cache tokens. Others get zero counts (fine — the UI
        # filters or shows them grayed out). We don't filter here; the
        # caller can.
        # P2.2: pure SELECT — read-replica path.
        cursor = await self._db_read.execute(
            "SELECT model, "
            "COALESCE(SUM(input_tokens), 0), "
            "COALESCE(SUM(cache_read_tokens), 0), "
            "COALESCE(SUM(cache_write_tokens), 0), "
            "COALESCE(SUM(estimated_cost), 0), "
            "COUNT(*) "
            "FROM cost_log "
            "WHERE timestamp >= ? GROUP BY model",
            (cutoff,),
        )
        rows = await cursor.fetchall()

        by_model: dict[str, dict] = {}
        total_input = 0
        total_read = 0
        total_write = 0
        total_cost = 0.0
        total_calls = 0

        for row in rows:
            model = row[0] or "unknown"
            inp = int(row[1] or 0)
            cr = int(row[2] or 0)
            cw = int(row[3] or 0)
            cost = float(row[4] or 0.0)
            calls = int(row[5] or 0)

            # The prompt already contains its cached part (see the docstring).
            hit_ratio = min(1.0, cr / inp) if inp > 0 else 0.0
            # Best-effort savings: cached reads cost ~10% of input price.
            # Without per-model rates here, use a heuristic of $0.003 /
            # 1K read tokens × 0.9 saved = ~$2.7 / million read tokens
            # saved. Anthropic Sonnet input is $3/MTok; cached read is
            # $0.30/MTok → savings = $2.70/MTok cached. Cache writes
            # cost an extra ~25% over normal input (built into the cost
            # already), so we don't double-count that here.
            savings_usd = (cr / 1_000_000.0) * 2.70

            by_model[model] = {
                "input_tokens": inp,
                "cache_read_tokens": cr,
                "cache_write_tokens": cw,
                "cost_usd": cost,
                "requests": calls,
                "hit_ratio": round(hit_ratio, 4),
                "estimated_savings_usd": round(savings_usd, 4),
            }
            total_input += inp
            total_read += cr
            total_write += cw
            total_cost += cost
            total_calls += calls

        total_hit_ratio = min(1.0, total_read / total_input) if total_input > 0 else 0.0
        total_savings = (total_read / 1_000_000.0) * 2.70

        return {
            "period_days": days,
            "total_input_tokens": total_input,
            "total_cache_read_tokens": total_read,
            "total_cache_write_tokens": total_write,
            "total_hit_ratio": round(total_hit_ratio, 4),
            "total_estimated_savings_usd": round(total_savings, 4),
            "total_cost_usd": round(total_cost, 4),
            "total_requests": total_calls,
            "by_model": by_model,
        }

    # P4.3 cost-routing tier ordering (cheap → expensive). Used to classify
    # routing as `downgrade` (savings) vs `upgrade` (quality investment) vs
    # `noop` (no rule fired or tier unchanged). Tagged arch:deterministic
    # because the ladder mirrors ModelRouter._VALID_TIERS — same closed
    # enum, single source of truth.
    _TIER_RANK = {"fast": 0, "capable": 1, "reasoning": 2}  # arch:deterministic — mirrors ModelRouter._VALID_TIERS

    # Conservative savings heuristic for downgraded calls. Capable→Fast in
    # cloud mode is roughly 5× cheaper (e.g. Sonnet $3/MTok input vs Haiku
    # $0.25/MTok), so ~80% saved per call. We use 0.75 to stay conservative
    # against per-model price variation. Upgrades (fast→reasoning, etc.) are
    # quality investments and counted separately, not as "negative savings".
    _DOWNGRADE_SAVINGS_RATIO = 0.75  # arch:deterministic — conservative heuristic

    async def get_cost_routing_stats(self, days: int = 7) -> dict:
        """P4.3 (2026-05-16): cost-routing effectiveness dashboard.

        Reads the persisted ``tier_requested`` / ``tier_resolved`` /
        ``cost_routing_rule`` columns (added in the P4.3 observability ship)
        to answer the user-facing questions:

        - How many LLM calls were ACTUALLY downgraded by cost_routing?
        - Which rules fired most? Estimated $ saved per rule.
        - Which callers benefit most?
        - Tier-shift distribution (capable→fast, capable→reasoning, etc.).

        Pure read; never raises on missing data — empty cost log returns
        zero-shaped dict. Telemetry columns default to empty strings on
        pre-P4.3 rows, so legacy rows correctly classify as ``noop``
        (no rule fired).
        """
        from datetime import timedelta

        cutoff = (datetime.now(UTC) - timedelta(days=max(days, 1))).isoformat()

        # P2.2: pure SELECT — read-replica path. We pull row-level data so
        # we can classify per-row by tier shift. The total volume in the
        # period is bounded by chat + background dispatch rate; even a busy
        # week is well under 100K rows on a personal vault.
        cursor = await self._db_read.execute(
            "SELECT tier_requested, tier_resolved, cost_routing_rule, "
            "       caller, estimated_cost, input_tokens "
            "FROM cost_log "
            "WHERE timestamp >= ?",
            (cutoff,),
        )
        rows = await cursor.fetchall()

        # Aggregators
        total_calls = 0
        routed_calls = 0
        downgraded_calls = 0
        upgraded_calls = 0
        total_cost = 0.0
        savings_usd = 0.0
        upgrade_cost_usd = 0.0  # extra cost from upgrades (informational)

        # Per-rule: {rule_name: {fired, cost_usd, callers}}
        by_rule: dict[str, dict] = {}
        # Per-caller: {caller: {total, routed, cost_usd}}
        by_caller: dict[str, dict] = {}
        # Tier-shift counts: {"capable->fast": 245, "capable->capable": 1200}
        tier_shifts: dict[str, int] = {}

        for row in rows:
            tier_req = (row[0] or "").strip()
            tier_res = (row[1] or "").strip()
            rule_name = (row[2] or "").strip()
            caller = (row[3] or "unknown").strip() or "unknown"
            cost = float(row[4] or 0.0)
            # row[5] (input_tokens) reserved for future per-tier cost
            # heuristic. Selected in the query so the schema check
            # confirms the column exists; not consumed here.

            total_calls += 1
            total_cost += cost

            # Per-caller bucket created lazily
            cb = by_caller.setdefault(
                caller, {"total": 0, "routed": 0, "cost_usd": 0.0}
            )
            cb["total"] += 1
            cb["cost_usd"] += cost

            # Classify the routing decision. Empty requested/resolved =
            # pre-P4.3 row, treat as noop.
            shift_key = ""
            if tier_req and tier_res:
                shift_key = f"{tier_req}->{tier_res}"
                tier_shifts[shift_key] = tier_shifts.get(shift_key, 0) + 1

            # A rule fired = the row carries a rule_name. tier_req == tier_res
            # is possible if a rule matched but the override tier was the
            # same as caller's requested tier (defensive, rare). Count
            # routed_calls iff a rule actually fired.
            if rule_name:
                routed_calls += 1
                cb["routed"] += 1

                rb = by_rule.setdefault(
                    rule_name,
                    {"fired": 0, "cost_usd": 0.0, "callers": {}, "savings_usd": 0.0},
                )
                rb["fired"] += 1
                rb["cost_usd"] += cost
                rb["callers"][caller] = rb["callers"].get(caller, 0) + 1

                # Classify tier shift for savings math
                req_rank = self._TIER_RANK.get(tier_req)
                res_rank = self._TIER_RANK.get(tier_res)
                if req_rank is not None and res_rank is not None:
                    if res_rank < req_rank:
                        # Downgrade — would have cost ~4× more at requested
                        # tier; we paid `cost`. Savings ≈ (cost / (1 - ratio)) * ratio
                        # ≈ cost × 3 at ratio=0.75 (Anthropic Sonnet→Haiku
                        # input is roughly 12× cheaper). Conservative: cost
                        # × (ratio / (1 - ratio)) = cost × 3.
                        downgraded_calls += 1
                        # Saved = (what-it-would-have-cost) - (what-we-paid)
                        # what-we-paid is `cost`. Assume cost ratio of 0.25:
                        # would-have-cost ≈ cost / 0.25 = cost × 4. Savings
                        # ≈ cost × 3. With ratio=0.75:
                        # savings_per_call = cost * (ratio / (1 - ratio))
                        denom = 1.0 - self._DOWNGRADE_SAVINGS_RATIO
                        if denom > 0:
                            call_savings = cost * (
                                self._DOWNGRADE_SAVINGS_RATIO / denom
                            )
                            savings_usd += call_savings
                            rb["savings_usd"] += call_savings
                    elif res_rank > req_rank:
                        # Upgrade — paid extra. Track as informational.
                        upgraded_calls += 1
                        # Extra cost ≈ paid - (paid / ratio_inverse).
                        # Conservative: assume upgrade is ~3× more expensive
                        # than requested tier (capable→reasoning is roughly
                        # 5× Sonnet→Opus on Anthropic). Extra ≈ cost × (2/3).
                        upgrade_cost_usd += cost * (2.0 / 3.0)
                    # else: rule fired but tier unchanged — count as routed,
                    # zero savings.

        # Trim per-rule callers to top 5 (sorted by count desc) and per-caller
        # to top 10 callers overall.
        for rule_name, rb in by_rule.items():
            sorted_callers = sorted(
                rb["callers"].items(), key=lambda kv: kv[1], reverse=True
            )[:5]
            rb["callers"] = [
                {"caller": name, "count": cnt} for name, cnt in sorted_callers
            ]
            rb["cost_usd"] = round(rb["cost_usd"], 4)
            rb["savings_usd"] = round(rb["savings_usd"], 4)

        # Top callers by routed_calls desc (so the user sees who benefits most)
        sorted_callers = sorted(
            by_caller.items(),
            key=lambda kv: (kv[1]["routed"], kv[1]["total"]),
            reverse=True,
        )[:10]
        by_caller_list = [
            {
                "caller": name,
                "total": data["total"],
                "routed": data["routed"],
                "cost_usd": round(data["cost_usd"], 4),
                "routing_pct": (
                    round(100.0 * data["routed"] / data["total"], 1)
                    if data["total"] > 0
                    else 0.0
                ),
            }
            for name, data in sorted_callers
        ]

        # Tier shifts sorted by count desc
        sorted_shifts = sorted(
            tier_shifts.items(), key=lambda kv: kv[1], reverse=True
        )
        tier_shifts_list = [
            {"shift": k, "count": v} for k, v in sorted_shifts
        ]

        routing_pct = (
            100.0 * routed_calls / total_calls if total_calls > 0 else 0.0
        )

        return {
            "period_days": days,
            "total_calls": total_calls,
            "routed_calls": routed_calls,
            "downgraded_calls": downgraded_calls,
            "upgraded_calls": upgraded_calls,
            "routing_pct": round(routing_pct, 2),
            "total_cost_usd": round(total_cost, 4),
            "estimated_savings_usd": round(savings_usd, 4),
            "estimated_upgrade_cost_usd": round(upgrade_cost_usd, 4),
            "by_rule": by_rule,
            "by_caller": by_caller_list,
            "tier_shifts": tier_shifts_list,
        }

    def set_budgets(self, daily: float | None = None, monthly: float | None = None) -> None:
        """Update budget limits."""
        if daily is not None:
            self._daily_budget = daily
        if monthly is not None:
            self._monthly_budget = monthly
        log.info(
            "Budgets updated: daily=$%.2f, monthly=$%.2f",
            self._daily_budget, self._monthly_budget,
        )

    async def get_daily_bill(self, date: str | None = None) -> dict:
        """Get itemized daily bill — cost breakdown by action and model.

        Args:
            date: YYYY-MM-DD string. Defaults to today.

        Returns dict with:
        - date, total_cost, total_requests
        - by_action: {action: {model, requests, input_tokens, output_tokens, cost}}
        - by_model: {model: {requests, input_tokens, output_tokens, cost}}
        - items: chronological list of all calls
        """
        from datetime import timedelta

        from agntspace.infra.timezone import local_day_start_utc, local_today

        if not date:
            date = local_today()

        # Bound by the LOCAL day expressed as UTC instants. Two bugs died here:
        #  1. `{date}T00:00:00` pinned local midnight's DATE to UTC midnight's
        #     INSTANT, so "today" ran 02:00-02:00 in Stockholm.
        #  2. The old upper bound `< {date}T23:59:59` also dropped any call
        #     landing in that final second: rows are stored with an offset
        #     ("...T23:59:59.4+00:00"), which sorts AFTER the bare bound.
        # A half-open [start, next-day-start) interval fixes both at once.
        day = datetime.strptime(date, "%Y-%m-%d").date()
        start_iso = local_day_start_utc(day).isoformat()
        end_iso = local_day_start_utc(day + timedelta(days=1)).isoformat()

        # P2.2: pure SELECT — read-replica path.
        cursor = await self._db_read.execute(
            "SELECT timestamp, model, input_tokens, output_tokens, estimated_cost, "
            "conversation_id, action, cache_read_tokens, cache_write_tokens "
            "FROM cost_log "
            "WHERE timestamp >= ? AND timestamp < ? ORDER BY timestamp",
            (start_iso, end_iso),
        )
        rows = await cursor.fetchall()

        by_action: dict[str, dict] = {}
        by_model: dict[str, dict] = {}
        items = []
        total_cost = 0.0

        for row in rows:
            ts, model, inp, out, cost, conv_id, action, cr, cw = row
            action = action or "unknown"
            cr = cr or 0
            cw = cw or 0
            total_cost += cost

            items.append({
                "time": ts,
                "model": model,
                "input_tokens": inp,
                "output_tokens": out,
                "cache_read_tokens": cr,
                "cache_write_tokens": cw,
                "cost": round(cost, 6),
                "action": action,
                "conversation_id": conv_id,
            })

            # Aggregate by action
            a = by_action.setdefault(action, {
                "requests": 0, "input_tokens": 0, "output_tokens": 0,
                "cache_read_tokens": 0, "cache_write_tokens": 0,
                "cost": 0.0, "models": set(),
            })
            a["requests"] += 1
            a["input_tokens"] += inp
            a["output_tokens"] += out
            a["cache_read_tokens"] += cr
            a["cache_write_tokens"] += cw
            a["cost"] += cost
            a["models"].add(model)

            # Aggregate by model
            m = by_model.setdefault(model, {
                "requests": 0, "input_tokens": 0, "output_tokens": 0,
                "cache_read_tokens": 0, "cache_write_tokens": 0, "cost": 0.0,
            })
            m["requests"] += 1
            m["input_tokens"] += inp
            m["output_tokens"] += out
            m["cache_read_tokens"] += cr
            m["cache_write_tokens"] += cw
            m["cost"] += cost

        # Convert sets to lists for JSON serialization
        for a in by_action.values():
            a["models"] = sorted(a["models"])
            a["cost"] = round(a["cost"], 4)
        for m in by_model.values():
            m["cost"] = round(m["cost"], 4)

        return {
            "date": date,
            "total_cost": round(total_cost, 4),
            "total_requests": len(rows),
            "by_action": by_action,
            "by_model": by_model,
            "items": items,
        }

    async def get_monthly_bill(self, month: str | None = None) -> dict:
        """Get monthly bill — daily totals + model breakdown.

        Args:
            month: YYYY-MM string. Defaults to current month.

        Returns dict with:
        - month, total_cost, total_requests
        - daily_totals: [{date, cost, requests}]
        - by_model: {model: {requests, input_tokens, output_tokens, cost}}
        - by_action: {action: {requests, cost}}
        """
        from datetime import date as _date

        from agntspace.infra.timezone import local_day_start_utc, local_today, to_local

        if not month:
            month = local_today()[:7]

        # Bounds are the LOCAL month's edges expressed as UTC instants (the
        # bare "{month}-01T00:00:00" meant UTC's month, so the first and last
        # couple of hours of the user's month landed in the neighbouring one).
        year, mon = int(month[:4]), int(month[5:7])
        nxt = _date(year + 1, 1, 1) if mon == 12 else _date(year, mon + 1, 1)
        month_start = local_day_start_utc(_date(year, mon, 1)).isoformat()
        next_month = local_day_start_utc(nxt).isoformat()

        # Daily totals, bucketed on the USER's calendar. `SUBSTR(timestamp,1,10)`
        # grouped by the UTC day, so every call made between local midnight and
        # 02:00 (Stockholm) landed on the PREVIOUS day's bar of the spend chart.
        # Bucketed in Python rather than SQL for the reason focus/service.py
        # states: the row volume is small, and shifting a UTC-ISO text column by
        # a DST-varying offset inside SQL is not worth the fight.
        # P2.2: pure SELECT — read-replica path.
        cursor = await self._db_read.execute(
            "SELECT timestamp, estimated_cost FROM cost_log "
            "WHERE timestamp >= ? AND timestamp < ?",
            (month_start, next_month),
        )
        day_cost: dict[str, float] = {}
        day_count: dict[str, int] = {}
        for ts, cost in await cursor.fetchall():
            key = to_local(datetime.fromisoformat(ts)).date().isoformat()
            day_cost[key] = day_cost.get(key, 0.0) + (cost or 0.0)
            day_count[key] = day_count.get(key, 0) + 1

        daily_totals = [
            {"date": d, "cost": round(day_cost[d], 4), "requests": day_count[d]}
            for d in sorted(day_cost)
        ]

        # Model breakdown
        # P2.2: pure SELECT — read-replica path.
        cursor = await self._db_read.execute(
            "SELECT model, SUM(input_tokens), SUM(output_tokens), "
            "SUM(estimated_cost), COUNT(*), "
            "SUM(cache_read_tokens), SUM(cache_write_tokens) "
            "FROM cost_log "
            "WHERE timestamp >= ? AND timestamp < ? GROUP BY model",
            (month_start, next_month),
        )
        model_rows = await cursor.fetchall()

        by_model = {}
        for row in model_rows:
            by_model[row[0]] = {
                "input_tokens": row[1],
                "output_tokens": row[2],
                "cost": round(row[3], 4),
                "requests": row[4],
                "cache_read_tokens": row[5] or 0,
                "cache_write_tokens": row[6] or 0,
            }

        # Action breakdown
        # P2.2: pure SELECT — read-replica path.
        cursor = await self._db_read.execute(
            "SELECT action, SUM(estimated_cost), COUNT(*) FROM cost_log "
            "WHERE timestamp >= ? AND timestamp < ? GROUP BY action",
            (month_start, next_month),
        )
        action_rows = await cursor.fetchall()

        by_action = {}
        for row in action_rows:
            by_action[row[0] or "unknown"] = {
                "cost": round(row[1], 4),
                "requests": row[2],
            }

        total_cost = sum(d["cost"] for d in daily_totals)

        return {
            "month": month,
            "total_cost": round(total_cost, 4),
            "total_requests": sum(d["requests"] for d in daily_totals),
            "daily_totals": daily_totals,
            "by_model": by_model,
            "by_action": by_action,
            "budget": self._monthly_budget,
            "remaining": round(max(0, self._monthly_budget - total_cost), 4),
        }

    @staticmethod
    def _estimate_cost(
        model: str,
        input_tokens: int,
        output_tokens: int,
        cache_read_tokens: int = 0,
        cache_write_tokens: int = 0,
    ) -> float:
        """Estimate cost using YAML pricing with cache-aware calculation.

        Cost formula:
          standard_input = (input_tokens - cache_read - cache_write) * price_input
          cached_read    = cache_read_tokens * price_cache_read
          cached_write   = cache_write_tokens * price_cache_write
          output         = output_tokens * price_output
          total          = (standard_input + cached_read + cached_write + output) / 1M

        When cache_read/cache_write prices are not in the YAML, falls back to
        the full input price (safe overestimate).
        """
        pricing = get_pricing()
        model_pricing = pricing.get(model)

        # Handle Ollama/local (free) regardless of YAML
        if "ollama" in model:
            return 0.0

        if not model_pricing:
            model_pricing = pricing.get("_default", _FALLBACK_PRICING["_default"])

        price_input = model_pricing.get("input", 3.0)
        price_output = model_pricing.get("output", 15.0)
        # Cache prices: fall back to full input price when not specified
        price_cache_read = model_pricing.get("cache_read", price_input)
        price_cache_write = model_pricing.get("cache_write", price_input)

        # Standard (non-cached) input tokens = total input minus cached portions.
        # Anthropic reports input_tokens as the total INCLUDING cache_read,
        # but cache_write is separate (added on top).  OpenAI's prompt_tokens
        # includes cached_tokens.  So: standard = input - cache_read.
        standard_input = max(0, input_tokens - cache_read_tokens)

        cost = (
            standard_input * price_input
            + cache_read_tokens * price_cache_read
            + cache_write_tokens * price_cache_write
            + output_tokens * price_output
        ) / 1_000_000

        return cost

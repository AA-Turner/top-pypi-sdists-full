"""Per-model health — the evidence layer behind the user's model choices.

One aggregation helper serves the HTTP route (``GET /api/llm/models/health``),
the ``model_status`` agent tool, the /llm + agent-card UI chips and the
``ModelHealthDetector`` (Rule 25 shared-path: the number the agent quotes and
the number the UI shows come from the same query, so they can never disagree).

Sources, all in audit.db:

- ``cost_log`` — one row per completed LLM call, stamped with the RESOLVED
  model by the RoutingDecision contextvar. Calls / tokens / cost / last_used
  are exact counts (Rule 20: COUNT(*)/SUM, never len of a slice).
- ``activity_events`` — ``("llm","error")`` rows carry ``details.model``
  (provider retries exhausted), ``("llm","fallback")`` rows carry
  ``details.primary`` (the model that FAILED over), ``("llm","junk")`` rows
  carry ``details.model`` (the model whose output was junk-classified).
  Junk rows written before 2026-08-27 stamp the provider's ECHO form (bare
  "gpt-5.6-terra") while cost_log stamps the resolved routing form
  ("openai/gpt-5.6-terra") — two writers, two forms, so the comparison is
  made tolerant (the ``_same_model`` precedent): an event-only bucket
  (0 calls) folds into the single call-bearing bucket whose model-id part
  equals it exactly; zero or several candidates → left split, because an
  honest split beats a wrong merge.
- ``decision_log`` — ``result_status='zero_effect'`` rows join to models via
  ``correlation_id`` = ``cost_log.correlation_id``. A correlation can span
  several models, so this column is labeled INVOLVEMENT, not an exact
  per-model count — the UI copy must say so (Rule 20). Tool-level
  structured-empty rows (``action_type='tool'`` + ``error_type='empty_result'``
  — a search that honestly found nothing, a scrape whose URLs all failed)
  are EXCLUDED: an empty dataset is a property of the vault, not of the
  model that asked, and counting them blamed the chat model for every
  no-match ``query_knowledge`` call (2026-08-27). What remains counted is
  model-attributable: ``skill_invoke`` dispatches that claimed work with no
  mutations, and ``chat_turn``/``process_task`` turns that attempted tools
  to no observable effect.

Timestamp caveat (measured, not assumed): ``cost_log.timestamp`` is UTC-ISO;
``activity_events.ts`` and ``decision_log.ts`` are LOCAL-offset ISO. Two
window bounds are rendered accordingly — one shared bound would silently
shift the window by the UTC offset.
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime, timedelta
from typing import Any

log = logging.getLogger(__name__)


def _utc_bound(window_days: int) -> str:
    return (datetime.now(UTC) - timedelta(days=window_days)).isoformat()


def _local_bound(window_days: int) -> str:
    from agntspace.infra.timezone import now_local

    return (now_local() - timedelta(days=window_days)).isoformat()


async def build_model_health(db_read: Any, *, window_days: int = 7) -> dict[str, Any]:
    """Aggregate per-model outcomes over a trailing window.

    ``db_read`` is an audit.db read connection (``app.state.audit_db_read``).
    Returns::

        {
          "window_days": 7,
          "models": {
            "<model>": {
              "calls": int,            # exact — COUNT(*) of cost_log rows
              "input_tokens": int, "output_tokens": int, "cost": float,
              "last_used": str,        # max cost_log.timestamp (UTC ISO)
              "errors": int,           # exact — llm/error events
              "fallbacks": int,        # exact — llm/fallback events (as primary)
              "junk": int,             # exact — llm/junk events
              "zero_effect_involvement": int,  # correlation-joined, labeled
            }, ...
          },
          "totals": {"calls": int, "errors": int, "junk": int},
        }

    Never raises: a missing table (fresh vault) degrades to empty maps.
    """
    models: dict[str, dict[str, Any]] = {}

    def _bucket(model: str) -> dict[str, Any]:
        return models.setdefault(model, {
            "calls": 0, "input_tokens": 0, "output_tokens": 0, "cost": 0.0,
            "last_used": "", "errors": 0, "fallbacks": 0, "junk": 0,
            "zero_effect_involvement": 0,
        })

    if db_read is None:
        return {"window_days": window_days, "models": {}, "totals": {"calls": 0, "errors": 0, "junk": 0}}

    utc_since = _utc_bound(window_days)
    local_since = _local_bound(window_days)

    # ── calls / tokens / cost / last_used (exact) ────────────────────────
    try:
        q = (
            "SELECT model, COUNT(*), SUM(input_tokens), SUM(output_tokens), "
            "       SUM(estimated_cost), MAX(timestamp) "
            "FROM cost_log WHERE timestamp >= ? GROUP BY model"
        )
        async with db_read.execute(q, (utc_since,)) as cur:
            for model, calls, in_tok, out_tok, cost, last in await cur.fetchall():
                if not model:
                    continue
                b = _bucket(str(model))
                b["calls"] = int(calls or 0)
                b["input_tokens"] = int(in_tok or 0)
                b["output_tokens"] = int(out_tok or 0)
                b["cost"] = round(float(cost or 0.0), 6)
                b["last_used"] = str(last or "")
    except Exception:
        log.debug("model_health: cost_log aggregate failed", exc_info=True)

    # ── llm events: error / fallback / junk (exact) ──────────────────────
    # details is a JSON string; the model key differs per action (error+junk
    # carry `model`, fallback carries `primary` — the model that failed).
    try:
        q = (
            "SELECT action, details FROM activity_events "
            "WHERE category = 'llm' AND action IN ('error', 'fallback', 'junk') AND ts >= ?"
        )
        async with db_read.execute(q, (local_since,)) as cur:
            for action, details_raw in await cur.fetchall():
                try:
                    details = json.loads(details_raw) if details_raw else {}
                except Exception:
                    details = {}
                model = str(details.get("primary" if action == "fallback" else "model") or "")
                if not model:
                    continue
                b = _bucket(model)
                key = {"error": "errors", "fallback": "fallbacks", "junk": "junk"}[str(action)]
                b[key] += 1
    except Exception:
        log.debug("model_health: activity_events aggregate failed", exc_info=True)

    # ── zero-effect involvement (correlation join — labeled inexact) ─────
    # A zero-effect decision names a correlation, not a model; every model
    # that served a call in that correlation is "involved". DISTINCT pairs so
    # one noisy correlation with many calls counts once per model.
    # Tool-level structured-empty rows are excluded — a read tool honestly
    # returning "no matches" describes the dataset, not the model (see module
    # docstring). Every tool zero_effect the classifier can emit carries
    # error_type='empty_result'; the pair is spelled out so a future
    # model-attributable tool error_type would still count.
    try:
        q = (
            "SELECT c.model, COUNT(DISTINCT d.correlation_id) "
            "FROM decision_log d JOIN cost_log c ON c.correlation_id = d.correlation_id "
            "WHERE d.result_status = 'zero_effect' AND d.ts >= ? "
            "  AND d.correlation_id != '' AND c.model != '' "
            "  AND NOT (d.action_type = 'tool' AND d.error_type = 'empty_result') "
            "GROUP BY c.model"
        )
        async with db_read.execute(q, (local_since,)) as cur:
            for model, n in await cur.fetchall():
                _bucket(str(model))["zero_effect_involvement"] = int(n or 0)
    except Exception:
        log.debug("model_health: zero-effect join failed", exc_info=True)

    _fold_echo_buckets(models)

    totals = {
        "calls": sum(b["calls"] for b in models.values()),
        "errors": sum(b["errors"] for b in models.values()),
        "junk": sum(b["junk"] for b in models.values()),
    }
    return {"window_days": window_days, "models": models, "totals": totals}


def _fold_echo_buckets(models: dict[str, dict[str, Any]]) -> None:
    """Merge event-only echo-form buckets into their call-bearing bucket.

    Two writers, two forms (the ``_same_model`` precedent): cost_log stamps
    the resolved routing form ("openai/gpt-5.6-terra"); activity events
    written before 2026-08-27 stamp the provider's echo ("gpt-5.6-terra").
    Bucketing by exact string splits one model's evidence, and junk_rate =
    junk/calls can never fire from a bucket holding 0 calls.

    Fold rule, deliberately narrow: a bucket with 0 calls (event-only —
    cost_log never wrote its name) merges into a call-bearing bucket whose
    model-id part after the provider prefix equals it exactly, and ONLY
    when exactly one such bucket exists. Zero or several candidates → left
    split: an honest split beats a wrong merge (two providers can serve
    the same bare model id). Event-only buckets carry no calls/tokens/
    cost/last_used, and zero_effect_involvement joins through cost_log so
    it is structurally 0 for them — only the event counters move.
    """
    for name in [n for n, b in models.items() if b["calls"] == 0]:
        candidates = [
            c for c, b in models.items()
            if b["calls"] > 0 and "/" in c and c.split("/", 1)[1] == name
        ]
        if len(candidates) != 1:
            continue
        target = models[candidates[0]]
        source = models.pop(name)
        for key in ("errors", "fallbacks", "junk", "zero_effect_involvement"):
            target[key] += source[key]

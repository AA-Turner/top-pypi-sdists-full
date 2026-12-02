"""Draft a thesis and its falsifiers, for the user to approve or override.

The engine half of the `thesis-draft` skill. Every word the model receives
lives in `config/drafting.yaml`; this file assembles measured facts, makes the
call, and validates what comes back (Rule 12).

**Why this exists.** The dashboard used to meet an unanalysed holding with
"You have not recorded why you hold this. Nothing here can be checked until you
do." That is homework — handed out by a system that had just fetched the
filings, computed the position and loaded the policy. The division of labour is
not *user writes, agent checks*; it is **agent drafts, user decides**, which is
the same proposal shape as every other gap surface in the product (Rule 21).

Three properties carry it:

1. **The model only ever sees measured figures**, assembled here. It is not
   asked what it knows about the company — it is handed this company's numbers
   and their reporting period. Below `min_metrics` the draft is REFUSED, because
   a thesis written from a ticker and a price is the model recalling training
   data, which is precisely the fabrication Rule 16 forbids.

2. **A falsifier naming a metric we did not supply is DROPPED**, not stored.
   A check that reads a metric nobody publishes never fires, and the user
   believes it covers them — the quietest possible failure, and the one worth
   a validator rather than a prompt instruction.

3. **Nothing is saved here.** `draft_thesis` returns a proposal; persisting it
   is a separate, explicit user action. A draft that wrote itself into the
   journal would be the product putting words in the user's mouth and then
   quoting them back.
"""

from __future__ import annotations

import json
import logging
from typing import TYPE_CHECKING, Any, Final

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

log = logging.getLogger(__name__)

__all__ = ["SKILL_NAME", "DraftError", "draft_thesis", "load_drafting_config"]

SKILL_NAME: Final[str] = "thesis-draft"
CONFIG_FILE: Final[str] = "drafting.yaml"

# Handed to the provider, which ENFORCES it natively on families that support
# structured outputs and ignores it elsewhere. The parser below is not deleted
# on that path, only bypassed-by-success — it remains the enforcement layer for
# local mode and older families, which is exactly why both exist.
_RESPONSE_SCHEMA: Final[dict] = {  # arch:deterministic — wire format, not strategy
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "summary": {"type": "string"},
        "drivers": {"type": "array", "items": {"type": "string"}},
        "risks": {"type": "array", "items": {"type": "string"}},
        "falsifiers": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "statement": {"type": "string"},
                    "cadence_days": {"type": "integer"},
                    "metric": {"type": "string"},
                    "comparator": {"type": "string"},
                    "threshold": {"type": "string"},
                },
                "required": ["statement", "cadence_days"],
            },
        },
    },
    "required": ["title", "summary", "drivers", "risks", "falsifiers"],
}


class DraftError(RuntimeError):
    """Drafting could not produce something honest. Never a silent empty draft."""


def load_drafting_config(skill_loader: Any) -> dict:
    """Read `drafting.yaml`. Fail CLOSED — no config means no drafting.

    Degrading to a built-in prompt would put strategy back in Python and, worse,
    would produce drafts whose guardrails nobody can see or edit.
    """
    if skill_loader is None:
        return {}
    try:
        return dict(skill_loader.load_skill_config_file(SKILL_NAME, CONFIG_FILE) or {})
    except Exception:  # noqa: BLE001 — no config means refuse, never improvise
        log.debug("drafting config load failed (non-fatal)", exc_info=True)
        return {}


def _facts_block(
    *,
    instrument: Mapping[str, Any],
    fundamentals: Mapping[str, Any],
    position: Mapping[str, Any],
) -> str:
    """Everything the model is allowed to reason from, and nothing else.

    Deliberately verbose about PERIOD and UNITS. The two ways a drafted
    falsifier goes wrong are attributing a figure to the wrong quarter and
    confusing a fraction for a percentage, and both are cheap to prevent here
    and expensive to detect later.
    """
    lines = [
        f"Symbol: {instrument.get('symbol') or '(none)'}",
        f"Name: {instrument.get('name') or '(not recorded)'}",
        f"Currency: {instrument.get('currency') or '(not recorded)'}",
    ]

    as_of = str(fundamentals.get("as_of") or "")
    metrics: Mapping[str, Any] = dict(fundamentals.get("metrics") or {})
    if as_of:
        lines.append(f"\nReported figures, all from the report dated {as_of}:")
    for key, value in metrics.items():
        lines.append(f"  {key} = {value}")

    if position.get("held"):
        lines.append(
            f"\nThe user HOLDS this: {position.get('quantity')} units"
            + (f", {position.get('weight_pct')}% of the book"
               if position.get("weight_pct") else ", weight not computable")
        )
    else:
        lines.append("\nThe user does NOT hold this — it is on the watchlist.")
    return "\n".join(lines)


def _clean_falsifiers(
    raw: Sequence[Any],
    *,
    allowed_metrics: set[str],
    allowed_comparators: set[str],
    supplied_metrics: set[str],
    default_cadence: int,
) -> list[dict]:
    """Keep the prose, drop the unverifiable machinery.

    A falsifier whose `metric` we do not actually supply keeps its STATEMENT
    and loses its check — it degrades to a prose falsifier the user reviews by
    hand, which is honest, rather than being discarded (the thought may be the
    best one in the draft) or stored with a check that can never run.
    """
    out: list[dict] = []
    for item in raw or ():
        if not isinstance(item, dict):
            continue
        statement = str(item.get("statement") or "").strip()
        if not statement:
            continue

        metric = str(item.get("metric") or "").strip()
        comparator = str(item.get("comparator") or "").strip()
        threshold = str(item.get("threshold") or "").strip()

        checkable = (
            metric in allowed_metrics
            and metric in supplied_metrics
            and comparator in allowed_comparators
            and threshold != ""
        )
        if metric and not checkable:
            log.info(
                "thesis-draft: dropping unverifiable check on %r (supplied=%s)",
                metric, metric in supplied_metrics,
            )

        try:
            cadence = int(item.get("cadence_days") or default_cadence)
        except (TypeError, ValueError):
            cadence = default_cadence

        out.append({
            "statement": statement,
            "cadence_days": max(1, cadence),
            "metric": metric if checkable else "",
            "comparator": comparator if checkable else "",
            "threshold": threshold if checkable else "",
            "checkable": checkable,
        })
    return out


async def draft_thesis(
    *,
    llm: Any,
    config: Mapping[str, Any],
    instrument: Mapping[str, Any],
    fundamentals: Mapping[str, Any],
    position: Mapping[str, Any],
) -> dict:
    """Produce a proposal. Raises `DraftError` rather than returning a stub."""
    if not config:
        raise DraftError(
            "The thesis-draft skill config could not be read, so nothing was "
            "drafted. A draft written from a built-in fallback prompt would "
            "carry guardrails nobody can see or edit."
        )
    if llm is None:
        raise DraftError("No language model is available to draft with.")

    fal_cfg: Mapping[str, Any] = dict(config.get("falsifiers") or {})
    refusals: Mapping[str, Any] = dict(config.get("refusals") or {})
    metrics: Mapping[str, Any] = dict(fundamentals.get("metrics") or {})

    # Numeric metrics only: `period` and `fiscal_year` are context, not
    # measurements, and counting them toward the floor would let a draft
    # proceed on two facts and a date.
    measured = {k: v for k, v in metrics.items() if _is_number(v)}
    if len(measured) < int(refusals.get("min_metrics") or 0):
        raise DraftError(
            str(refusals.get("no_data") or "Not enough measured data to draft from.")
        )

    model_cfg: Mapping[str, Any] = dict(config.get("model") or {})
    facts = _facts_block(
        instrument=instrument, fundamentals=fundamentals, position=position
    )

    fractional = list(fal_cfg.get("fractional_metrics") or [])
    user_prompt = (
        f"{facts}\n\n"
        f"Draft the thesis as STRICT JSON with exactly these keys: "
        f"title, summary, drivers (array of strings), risks (array of strings), "
        f"falsifiers (array of objects).\n\n"
        f"Each falsifier object: statement (string), cadence_days (integer), and "
        f"— only when it can be checked against the figures above — metric, "
        f"comparator, threshold.\n"
        f"Allowed metric names: {sorted(fal_cfg.get('allowed_metrics') or [])}\n"
        f"Allowed comparators: {sorted(fal_cfg.get('allowed_comparators') or [])}\n"
        f"These metrics are FRACTIONS, not percentages — a 45% floor on one of "
        f"them is written 0.45, never 45: {sorted(fractional)}\n\n"
        f"{fal_cfg.get('guidance') or ''}\n\n"
        f"Return the JSON object and nothing else."
    )

    from agntspace.llm.provider import Message  # noqa: PLC0415

    try:
        response = await llm.complete(
            messages=[Message(role="user", content=user_prompt)],
            system=str(config.get("system") or ""),
            max_tokens=int(model_cfg.get("max_tokens") or 2400),
            temperature=float(model_cfg.get("temperature") or 0.3),
            response_schema=_RESPONSE_SCHEMA,
        )
    except Exception as exc:  # noqa: BLE001
        # Rule 6 — surfaced, never swallowed. The caller turns this into a
        # visible failure with a retry, not an empty draft that reads as
        # "there was nothing to say about this company".
        raise DraftError(f"The model could not be reached: {exc}") from exc

    reply = getattr(response, "content", "") or ""
    payload = _parse_json(reply)
    if not payload:
        # The previous message said only "not usable JSON", which threw away
        # the one thing needed to fix it. TRUNCATION and a prose-wrapped reply
        # both land here and need OPPOSITE responses — raise the ceiling versus
        # tighten the instruction — so the message distinguishes them, and the
        # raw reply is logged either way.
        log.warning(
            "thesis-draft: unparseable reply (%d chars, braces %d/%d): %.600s",
            len(reply), reply.count("{"), reply.count("}"), reply,
        )
        truncated = reply.count("{") > reply.count("}")
        raise DraftError(
            "The draft was cut off before it finished — the model ran out of "
            "room. Raising `model.max_tokens` in the thesis-draft skill config "
            "will fix it. Nothing was saved."
            if truncated else
            "The model did not reply with usable JSON, so nothing was drafted "
            "rather than salvaging half a thesis and presenting it as one. "
            "Trying again usually works; if it keeps happening the reply is in "
            "the server log."
        )

    falsifiers = _clean_falsifiers(
        payload.get("falsifiers") or [],
        allowed_metrics=set(fal_cfg.get("allowed_metrics") or []),
        allowed_comparators=set(fal_cfg.get("allowed_comparators") or []),
        supplied_metrics=set(measured),
        default_cadence=int(fal_cfg.get("default_cadence_days") or 90),
    )

    return {
        "title": str(payload.get("title") or "").strip(),
        "summary": str(payload.get("summary") or "").strip(),
        "drivers": [str(d).strip() for d in (payload.get("drivers") or []) if str(d).strip()],
        "risks": [str(r).strip() for r in (payload.get("risks") or []) if str(r).strip()],
        "falsifiers": falsifiers,
        # Travels with the draft so every surface can say WHICH report this was
        # reasoned from — a draft is only as current as the filing behind it.
        "based_on": {
            "as_of": str(fundamentals.get("as_of") or ""),
            "provider": str((fundamentals.get("provenance") or {}).get("provider") or ""),
            "metric_count": len(measured),
        },
        # Not yet saved, and not the user's words. Both facts are structural.
        "author": "agent",
        "status": "draft",
    }


def _is_number(value: Any) -> bool:
    try:
        float(str(value))
    except (TypeError, ValueError):
        return False
    return True


def _parse_json(text: str) -> dict | None:
    """Accept a bare object or one wrapped in a fenced block. Nothing looser.

    Models reliably wrap JSON in ```json fences and reliably do not add prose
    around it when told not to, so this handles the two real shapes rather than
    attempting to rescue arbitrary output — a salvage path is how malformed
    output becomes a plausible-looking draft.
    """
    body = text.strip()
    if body.startswith("```"):
        body = body.split("```")[1] if "```" in body[3:] else body[3:]
        if body.lstrip().lower().startswith("json"):
            body = body.lstrip()[4:]
    body = body.strip()
    start, end = body.find("{"), body.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        parsed = json.loads(body[start : end + 1])
    except (json.JSONDecodeError, ValueError):
        return None
    return parsed if isinstance(parsed, dict) else None

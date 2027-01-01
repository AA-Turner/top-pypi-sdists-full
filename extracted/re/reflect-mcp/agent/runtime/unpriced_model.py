# @scry.entry
# id: code.unpriced-model-notice~b77e9b28
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:wake-cost", "wake-cost", "topic:model-pricing",
#        "model-pricing", "topic:alerts", "alerts", "scope:reflect-runtime",
#        "reflect-runtime"]
# summary: >
#   Sends the originator one inbox message, per model per UTC day, when a
#   wake starts on a model that has no price in the price table: such
#   wakes record no cost and have no dollar cap. Also: unpriced model,
#   no pricing for model, blank cost_usd, wakes.tsv cost empty, new model
#   added without price, once per day marker, supervisor message.
# rationale: >
#   On 2026-12-24 the default model moved to one with no price and 88
#   wakes recorded no cost before anyone noticed; the only signal was a
#   line on the wake's stderr.
# applies: >
#   adding a model to DEFAULT_MODEL or a ladder, reading a "No price for"
#   message, changing what a wake does on an unpriced model
# seeded_questions:
#   - "What happens when a wake starts on a model with no price?"
#   - "Where does the 'No price for model' message come from?"
#   - "unpriced model notice once per day"
# @scry.entry.end
"""One message to the originator when a wake runs on a model with no price."""
from __future__ import annotations

import json
import os
import re
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

STATE_REL = Path("agent") / "runtime" / "state" / "unpriced-model"
INBOX_REL = Path("agent") / "runtime" / "tracks" / "originator" / "inbox"


def _slug(model: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "-", model).strip("-.")[:80] or "model"


def message_of(
    model: str, *, track: str, wake_id: str, at: datetime, msg_id: str
) -> str:
    """The whole inbox file: frontmatter and body."""
    subject = f"No price for {model}: its wakes record no cost and have no dollar cap"
    summary = (
        f"A {track} wake started on {model}, which has no price in "
        f"the price table. Wakes on it record no cost, have no dollar cap "
        f"and give no estimate analogs until a price is added. Ask "
        f"reflect-worker to add it."
    )[:500]
    body = (
        f"# No price for `{model}`\n\n"
        f"Wake `{wake_id}` of track `{track}` started on `{model}`. "
        f"`ANTHROPIC_LIST_RATES` in "
        f"`agent/runtime/cost_aggregator/pricing.py` has no entry for "
        f"it, so every wake on this model:\n\n"
        f"- records an empty cost in `agent/runtime/wakes.tsv`;\n"
        f"- has no dollar cap (only the turn cap ends it);\n"
        f"- gives its deliverables no actual cost and no estimate.\n\n"
        f"The wake runs on. To fix it, ask reflect-worker to add the "
        f"price from the pricing page, then fill in the blank wakes: run "
        f"`python -m agent.runtime.benchmark.cost_backfill --model "
        f"{model}` once to see the counts, then again with `--apply` to "
        f"write them. Run it once more after the wakes that started "
        f"before the price landed have ended: they record no cost "
        f"either.\n\n"
        f"This message is sent once per model per UTC day.\n"
    )
    return (
        f"---\n"
        f"from: supervisor\n"
        f"to: originator\n"
        f"at: {at.strftime('%Y-%m-%dT%H-%M-%SZ')}\n"
        f"kind: report\n"
        f"schema_version: 1\n"
        f"id: {msg_id}\n"
        f"subject: {json.dumps(subject)}\n"
        f"summary: {json.dumps(summary)}\n"
        f"---\n\n"
        f"{body}"
    )


def notify_unpriced_model(
    root: Path, model: str, *, track: str, wake_id: str,
    now: datetime | None = None,
) -> str:
    """Send today's message for *model* unless one went out. Never raises.

    Returns "sent", "already" or "failed". The day's marker is created
    with O_EXCL, so of several wakes starting together one sends. A send
    that fails removes the marker, so the next wake tries again.
    """
    marker: Path | None = None
    try:
        at = now or datetime.now(timezone.utc)
        state = Path(root) / STATE_REL
        state.mkdir(parents=True, exist_ok=True)
        claim = state / f"{_slug(model)}.{at.strftime('%Y-%m-%d')}"
        try:
            os.close(os.open(claim, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644))
        except FileExistsError:
            return "already"
        marker = claim
        inbox = Path(root) / INBOX_REL
        inbox.mkdir(parents=True, exist_ok=True)
        name = f"{at.strftime('%Y-%m-%dT%H-%M-%SZ')}-no-price-for-{_slug(model)}.md"
        tmp = inbox / f".{name}.tmp"
        tmp.write_text(
            message_of(model, track=track, wake_id=wake_id, at=at,
                       msg_id=str(uuid.uuid4())),
            encoding="utf-8",
        )
        tmp.replace(inbox / name)
        return "sent"
    except Exception as exc:  # noqa: BLE001 — a notice never stops a wake
        if marker is not None:
            try:
                marker.unlink()
            except OSError:
                pass
        print(f"⚠️  unpriced-model notice failed: {exc}", file=sys.stderr)
        return "failed"

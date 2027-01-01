# <!-- @scry.entry
# id: code.call-cost-ledger~bc626e44
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:wake-cost"
#   - "wake-cost"
#   - "topic:cost-accounting"
#   - "cost-accounting"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   Prices each API call of a wake once, with its final output tokens.
#   call_cost_delta dedupes the streamed AssistantMessage usage by API
#   message id (a call arrives as one record per content block, each
#   carrying the whole call's usage) and tops the charge up to the CLI
#   session file's per-call total, whose last line per id holds the final
#   output tokens the stream lacks. session_call_cost_usd prices every
#   API id of a session separately and sums, so long-context tiers are
#   chosen per call, not on the aggregate. Also: wake cost overcount,
#   once per call, dedupe usage, message id, call_cost_delta,
#   session_call_cost_usd, dollar cap real dollars, final output tokens.
# rationale: >
#   The wake loop priced every content-block record, so recorded cost
#   and the per-wake dollar cap ran 2 to 4 times too high
#   (lesson.wake-cost-counts-usage-once-per-content-block~bb988c5b).
# applies: >
#   changing wake.py cost accounting, pricing a wake from its session
#   file, debugging a dollar cap that binds early
# seeded_questions:
#   - "How is a wake's cost counted once per API call?"
#   - "call_cost_delta dedupe message id"
#   - "session_call_cost_usd per call pricing"
# @scry.entry.end -->
"""Price each API call of a wake once, with its final output tokens."""
from __future__ import annotations

from typing import Callable, Optional

from .session_usage import session_usage_by_message


def call_cost_delta(
    by_id: dict,
    message_id: "str | None",
    stream_cost: "float | None",
    session_total: "float | None",
    charged_usd: float,
) -> float:
    """USD to charge for one streamed AssistantMessage record.

    ``by_id`` maps API message id to the largest stream cost seen for it;
    a record charges only the growth over that, so one call is priced
    once (by its last, fullest record). Records with no id keep the old
    per-record count. ``stream_cost`` is None for an unknown model.
    ``session_total`` is the price of the session file's final per-call
    usage (None when unavailable); the charge tops up to it so the final
    output tokens are counted even though the stream's lag. Never
    negative.
    """
    if stream_cost is None:
        stream_delta = 0.0
    elif message_id:
        prev = by_id.get(message_id, 0.0)
        by_id[message_id] = max(prev, stream_cost)
        stream_delta = max(stream_cost - prev, 0.0)
    else:
        stream_delta = max(stream_cost, 0.0)
    if session_total is not None:
        return max(session_total - charged_usd, stream_delta, 0.0)
    return stream_delta


def session_call_cost_usd(
    session_id: "str | None",
    price_fn: Callable[[dict], Optional[float]],
    config_dir: "str | None" = None,
) -> "float | None":
    """Price every API call of a CLI session once, by its final usage.

    ``price_fn`` prices one usage dict (None for an unknown model). The
    last session-file line per message id holds that call's final usage.
    Returns None when the session is missing or any call has no price.
    """
    by_msg = session_usage_by_message(session_id, config_dir)
    if not by_msg:
        return None
    total = 0.0
    for usage in by_msg.values():
        cost = price_fn(usage)
        if cost is None:
            return None
        total += cost
    return total

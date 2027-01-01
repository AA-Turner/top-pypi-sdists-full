# @scry.entry
# id: code.cli-session-usage-totals~6021af14
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "topic:cost-tracking"
#   - "cost-tracking"
#   - "topic:non-claude-models"
#   - "non-claude-models"
#   - "topic:openrouter"
#   - "openrouter"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   Sums the real token usage of a wake from the Claude CLI's own
#   session file (~/.claude/projects/<project>/<session_id>.jsonl).
#   For non-Claude models the usage on the streamed AssistantMessage is
#   zero and a wake that ends at sleep has no ResultMessage, so the
#   session file is the only place the token counts are. Each model
#   reply appears several times in the file; the last line per message
#   id counts once. Also: session file usage, wake cost non-Claude,
#   openai/gpt-4o cost, zero cost wakes.tsv, session_usage_totals,
#   CLAUDE_CONFIG_DIR, cache_read_input_tokens.
# rationale: >
#   The 2026-12-21 live gpt-4o wake wrote cost 0.000000 to wakes.tsv
#   because the stream carried zero usage and no result message; the
#   session file held the real counts.
# applies: >
#   pricing a non-Claude wake, debugging a zero-cost wakes.tsv row,
#   changing how wake cost is computed
# seeded_questions:
#   - "Why is the cost of my gpt-4o wake zero?"
#   - "Where are the real token counts of a non-Claude wake?"
#   - "session_usage_totals"
# @scry.entry.end
"""Token totals of one wake, read from the Claude CLI's session file."""
from __future__ import annotations

import json
import os
from pathlib import Path

_KEYS = (
    "input_tokens",
    "output_tokens",
    "cache_creation_input_tokens",
    "cache_read_input_tokens",
)


def _projects_dir(config_dir: "str | Path | None") -> Path:
    base = config_dir or os.environ.get("CLAUDE_CONFIG_DIR")
    return Path(base) / "projects" if base else Path.home() / ".claude" / "projects"


def session_usage_by_message(
    session_id: "str | None", config_dir: "str | Path | None" = None,
) -> "dict[str, dict] | None":
    """Final usage per API message id of one CLI session.

    A message id that appears more than once counts once, by its last
    line (which holds the call's final output tokens). Returns None when
    the session id is missing, the file cannot be found or read, or it
    holds no assistant usage.
    """
    if not session_id:
        return None
    try:
        files = list(_projects_dir(config_dir).glob(f"*/{session_id}.jsonl"))
    except OSError:
        return None
    if not files:
        return None
    by_message: dict[str, dict] = {}
    try:
        with files[0].open() as fh:
            for line in fh:
                try:
                    rec = json.loads(line)
                except ValueError:
                    continue
                msg = rec.get("message") if isinstance(rec, dict) else None
                if not isinstance(msg, dict) or rec.get("type") != "assistant":
                    continue
                usage = msg.get("usage")
                mid = msg.get("id")
                if isinstance(usage, dict) and mid:
                    by_message[mid] = usage
    except OSError:
        return None
    return by_message or None


def session_usage_totals(
    session_id: "str | None", config_dir: "str | Path | None" = None,
) -> "dict[str, int] | None":
    """Token totals over the assistant messages of one CLI session.

    Sums the final usage of each API message id (see
    session_usage_by_message). Returns None when no usage is found.
    """
    by_message = session_usage_by_message(session_id, config_dir)
    if not by_message:
        return None
    totals = {k: 0 for k in _KEYS}
    for usage in by_message.values():
        for k in _KEYS:
            totals[k] += int(usage.get(k) or 0)
    return totals

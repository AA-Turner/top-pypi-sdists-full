"""Conversation compaction (ARMS plan, Phase 5).

Before this, ``ConversationMemory.get_context_messages`` kept the newest
messages that fit an 8,000-token window and older turns dropped out of the
agent's context without a trace. Compaction summarises the oldest messages
before they would drop, rolls the previous summary forward, and the context
then carries the summary followed by the recent messages verbatim.

This module is the engine: planning which messages a pass covers, building the
summarising input, calling the LLM, and rendering the summary for the context.
Every threshold, the prompt and the reply wording live in
``_meta/conversation-compaction/config/compaction.yaml`` (Rule 12). Storage is
on ``ConversationMemory`` (``get_compaction`` / ``save_compaction``).
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Any

from agntspace.llm.base import Message

log = logging.getLogger(__name__)

SKILL = "conversation-compaction"
# Provider stop reasons that mean the output hit its token ceiling.
_CUT_OFF = {"length", "max_tokens"}  # arch:deterministic — provider stop-reason identifiers
CONFIG_FILE = "compaction.yaml"


class CompactionError(RuntimeError):
    """A pass could not produce a summary. ``reason`` is a short sentence."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def load_config(skill_loader: Any) -> dict[str, Any]:
    """The compaction YAML, or {} when it cannot be read (compaction is then off)."""
    if skill_loader is None or not hasattr(skill_loader, "load_skill_config_file"):
        return {}
    try:
        cfg = skill_loader.load_skill_config_file(SKILL, CONFIG_FILE)
    except Exception:
        log.debug("compaction config unreadable", exc_info=True)
        return {}
    return cfg if isinstance(cfg, dict) else {}


def tokens_of(text: str) -> int:
    """The context window's own estimate: characters / 4."""
    return len(text or "") // 4


@dataclass(frozen=True)
class CompactCommand:
    keep: str  # "" when the user gave none


def parse_compact_command(text: str, cfg: dict[str, Any]) -> CompactCommand | None:
    """``/compact``, ``/compact keep: X`` or ``/compact X``; None for anything else."""
    command = cfg.get("command") if isinstance(cfg.get("command"), dict) else {}
    word = str(command.get("word") or "").strip()
    if not word:
        return None
    match = re.match(rf"^\s*/{re.escape(word)}(?:\s+(.*))?\s*$", text or "", flags=re.DOTALL | re.IGNORECASE)
    if not match:
        return None
    rest = (match.group(1) or "").strip()
    for prefix in command.get("keep_prefixes") or []:
        p = str(prefix)
        if p and rest.lower().startswith(p.lower()):
            rest = rest[len(p):].strip()
            break
    return CompactCommand(keep=rest)


def plan_pass(
    rows: list[dict[str, Any]], cfg: dict[str, Any], *, prior_tokens: int = 0, command: bool = False,
) -> list[dict[str, Any]]:
    """The rows (oldest first) one pass should cover, or [] when none should be.

    ``rows`` are the active messages after the last summary, oldest first, each
    with ``tokens``. An automatic pass starts once they reach ``trigger_ratio``
    of the window (less the previous summary) and covers the oldest until only
    ``keep_recent_tokens`` remain. ``/compact`` covers all but the newest
    ``command_keep_messages``.
    """
    min_messages = int(cfg.get("min_messages", 4))
    if command:
        keep = max(0, int(cfg.get("command_keep_messages", 2)))
        cover = rows[: len(rows) - keep] if keep else list(rows)
        return cover if cover else []
    window = int(cfg.get("window_tokens", 8000))
    trigger = window * float(cfg.get("trigger_ratio", 0.8)) - prior_tokens
    total = sum(int(r["tokens"]) for r in rows)
    if total < trigger:
        return []
    keep_recent = int(cfg.get("keep_recent_tokens", 4000))
    cover: list[dict[str, Any]] = []
    remaining = total
    for row in rows:
        if remaining <= keep_recent:
            break
        cover.append(row)
        remaining -= int(row["tokens"])
    return cover if len(cover) >= min_messages else []


def first_chunk(cover: list[dict[str, Any]], cfg: dict[str, Any]) -> list[dict[str, Any]]:
    """The oldest part of ``cover`` that fits ``max_input_tokens`` (at least one row).

    A long backlog is summarised oldest first, each chunk rolled into the
    summary of the one before, so nothing is ever left out."""
    budget = int(cfg.get("max_input_tokens", 24000))
    chunk: list[dict[str, Any]] = []
    used = 0
    for row in cover:
        t = int(row["tokens"])
        if chunk and used + t > budget:
            break
        chunk.append(row)
        used += t
    return chunk


def build_input(prior_summary: str, rows: list[dict[str, Any]], cfg: dict[str, Any]) -> str:
    """The summarising model's user message: the previous summary, then the transcript."""
    limit = int(cfg.get("max_message_chars", 6000))
    parts: list[str] = []
    if prior_summary.strip():
        parts.append("PREVIOUS SUMMARY\n" + prior_summary.strip())
    lines = []
    for row in rows:
        text = str(row.get("replay") or row.get("content") or "").strip()
        if len(text) > limit:
            text = text[:limit] + " […]"
        lines.append(f"[{row.get('created_at', '')}] {row.get('role', '')}: {text}")
    parts.append("NEW MESSAGES\n" + "\n\n".join(lines))
    return "\n\n".join(parts)


def system_prompt(cfg: dict[str, Any], keep: str) -> str:
    prompt = str(cfg.get("system_prompt") or "").strip().replace("{target_words}", str(cfg.get("summary_target_words", "")))
    if keep.strip() and cfg.get("keep_instruction"):
        prompt = f"{prompt}\n\n{str(cfg['keep_instruction']).replace('{keep}', keep.strip()).strip()}"
    return prompt


def render_summary(comp: dict[str, Any], cfg: dict[str, Any]) -> str:
    """The text the agent's context carries in place of the covered messages."""
    header = (
        str(cfg.get("header") or "")
        .replace("{count}", f"{int(comp.get('message_count') or 0):,}")
        .replace("{upto}", str(comp.get("upto_created_at") or "")[:16].replace("T", " "))
    )
    lines = [header] if header else []
    keep = str(comp.get("keep") or "").strip()
    if keep and cfg.get("keep_line"):
        lines.append(str(cfg["keep_line"]).replace("{keep}", keep))
    lines.append("")
    lines.append(str(comp.get("summary") or "").strip())
    return "\n".join(lines).strip()


def reply(cfg: dict[str, Any], key: str, **values: Any) -> str:
    """A /compact reply from the YAML, with ``{name}`` slots filled."""
    replies = (cfg.get("command") or {}).get("replies") or {}
    text = str(replies.get(key) or "")
    for name, value in values.items():
        text = text.replace("{" + name + "}", str(value))
    return text


async def compact(
    memory: Any,
    llm: Any,
    conversation_id: str,
    cfg: dict[str, Any],
    *,
    keep: str | None = None,
    source: str = "auto",
    model: str | None = None,
    record_cost: Any = None,
) -> dict[str, Any]:
    """Run one pass. Returns ``{compacted, message_count, recent, keep, ...}``.

    ``compacted`` is False when nothing needed covering (``reason`` says why).
    Raises ``CompactionError`` when a summary was needed and could not be made;
    nothing is saved then.
    """
    if not cfg or not cfg.get("enabled", True):
        return {"compacted": False, "reason": "disabled"}
    command = source == "user"
    passes = max(1, int(cfg.get("max_passes_per_run", 3)))
    covered = 0
    target = ""  # /compact fixes its cut once; later passes only finish it
    rows: list[dict[str, Any]] = []
    result: dict[str, Any] = {}
    for _ in range(passes):
        prior = await memory.get_compaction(conversation_id)
        if prior is not None and prior.get("stale"):
            prior = None
        rows = await memory.compaction_rows(
            conversation_id, after_created_at=prior["upto_created_at"] if prior else None,
        )
        prior_summary = str(prior.get("summary") or "") if prior else ""
        if command:
            if not target:
                planned = plan_pass(rows, cfg, command=True)
                if not planned:
                    break
                target = planned[-1]["created_at"]
            cover = [r for r in rows if r["created_at"] <= target]
        else:
            cover = plan_pass(rows, cfg, prior_tokens=tokens_of(prior_summary))
        if not cover:
            break
        if llm is None:
            raise CompactionError("no language model is available")
        if keep is None:
            keep = await memory.get_compaction_keep(conversation_id)
        keep = (keep or "").strip()
        chunk = first_chunk(cover, cfg)
        result = await _summarise(
            memory, llm, conversation_id, cfg, prior, prior_summary, chunk,
            keep=keep, source=source, model=model, record_cost=record_cost,
        )
        covered += len(chunk)
    if not covered:
        return {"compacted": False, "reason": "nothing_to_cover", "pending": len(rows)}
    remaining = await memory.compaction_rows(conversation_id, after_created_at=result["upto_created_at"])
    return {**result, "covered_now": covered, "recent": len(remaining)}


async def _summarise(
    memory: Any,
    llm: Any,
    conversation_id: str,
    cfg: dict[str, Any],
    prior: dict[str, Any] | None,
    prior_summary: str,
    chunk: list[dict[str, Any]],
    *,
    keep: str,
    source: str,
    model: str | None,
    record_cost: Any,
) -> dict[str, Any]:
    """One summarising call over the previous summary plus ``chunk``; saves the result."""
    try:
        response = await llm.complete(
            messages=[Message(role="user", content=build_input(prior_summary, chunk, cfg))],
            system=system_prompt(cfg, keep),
            max_tokens=int(cfg.get("summary_max_tokens", 4000)),
            temperature=float(cfg.get("temperature", 0.2)),
            **({"model": model} if model else {}),
        )
    except Exception as exc:
        raise CompactionError(f"the summarising call failed ({type(exc).__name__})") from exc
    summary = str(getattr(response, "content", "") or "").strip()
    if not summary:
        raise CompactionError("the model returned an empty summary")
    if str(getattr(response, "stop_reason", "") or "").lower() in _CUT_OFF:
        raise CompactionError("the summary was cut off at the length limit")
    if record_cost is not None:
        try:
            await record_cost(response)
        except Exception:
            log.debug("compaction cost not recorded", exc_info=True)
    last = chunk[-1]
    untrusted = (bool(prior.get("untrusted")) if prior else False) or any(r.get("untrusted") for r in chunk)
    count = await memory.save_compaction(
        conversation_id,
        upto_created_at=last["created_at"],
        upto_message_id=last["id"],
        summary=summary,
        keep=keep,
        source=source,
        model=str(getattr(response, "model", "") or model or ""),
        untrusted=untrusted,
    )
    return {
        "compacted": True,
        "message_count": count,
        "keep": keep,
        "upto_message_id": last["id"],
        "upto_created_at": last["created_at"],
    }

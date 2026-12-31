"""Subagent orchestration: dispatch subagents with role-scoped prompts."""

from __future__ import annotations

import asyncio
import contextlib
import logging
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING

import aiosqlite

from agntspace.agent.roster import load_roster, resolve_group, resolve_origin, shipped_agent_keys
from agntspace.infra.skill_cost_scope import skill_cost_dispatch
from agntspace.llm.base import LLMProvider, Message
from agntspace.vault.reader import VaultReader

if TYPE_CHECKING:
    from collections.abc import Callable
    from typing import Protocol

    from agntspace.security.contract import ActionResult, ContractEnforcer
    from agntspace.skills.loader import Skill, SkillLoader

    class _PermissionCheck(Protocol):
        def __call__(self, action: str, /, *, integration: str | None) -> ActionResult: ...

log = logging.getLogger(__name__)


def _orch_log_tool_crash(
    orch: object,
    agent_name: str,
    tool_name: str,
    tool_input: dict,
    exc: BaseException,
    branch: str,
) -> None:
    """Fix 8 (orchestrator): subagent tool exceptions reach ErrorLogger +
    high-importance activity event, identical contract to
    ``Agent._log_tool_crash``. Without this, a subagent tool crash becomes
    ``{"error": str(e)}`` and vanishes — the dispatch_log shows nothing,
    the activity log shows nothing, the LLM gets a poisoned tool result.
    """
    import asyncio as _asyncio
    import traceback as _tb

    from agntspace.infra.error_log_forwarder import RECORDED_ATTR

    # persisted below via log_exception — not forwarded a second time
    log.exception(
        "Subagent '%s' tool crash in %s (%s): %s", agent_name, tool_name, branch, exc,
        extra={RECORDED_ATTR: True},
    )

    err_logger = getattr(orch, "_error_logger", None)
    if err_logger is not None and hasattr(err_logger, "log_exception"):
        try:
            loop = _asyncio.get_running_loop()
            loop.create_task(err_logger.log_exception(
                exc,
                source=f"subagent:{agent_name}:{tool_name}",
                context={
                    "agent": agent_name,
                    "tool": tool_name,
                    "branch": branch,
                    "input_keys": sorted(tool_input.keys()) if isinstance(tool_input, dict) else [],
                },
                status_code=500,
            ))
        except RuntimeError:
            tb_text = "".join(_tb.format_exception(type(exc), exc, exc.__traceback__))[:4000]
            log.error("Subagent tool crash (no loop): %s\n%s", tool_name, tb_text)
        except Exception:
            log.debug("ErrorLogger scheduling failed", exc_info=True)

    activity = getattr(orch, "_activity", None)
    if activity is not None and hasattr(activity, "log"):
        try:
            activity.log(
                "tool", "crashed",
                f"Subagent {agent_name} tool {tool_name} crashed: "
                f"{type(exc).__name__}: {str(exc)[:160]}",
                {
                    "agent": agent_name,
                    "tool": tool_name,
                    "branch": branch,
                    "error_type": type(exc).__name__,
                    "input_keys": sorted(tool_input.keys()) if isinstance(tool_input, dict) else [],
                },
                importance="high",
            )
        except Exception:
            log.debug("activity log failed for orchestrator tool crash", exc_info=True)


def _load_orch_recovery_rules(orch: object) -> dict:
    """Read circuit-breaker thresholds from the chat-recovery skill.

    Subagent loops use the same thresholds as the agent loops (one
    YAML file, one source of truth). Returns the parsed YAML dict or
    an empty dict — caller is expected to apply hardcoded defaults.
    Mtime-gated cache is on the loader instance for symmetry; per-call
    file reads are cheap (~10 us in cache-hit case).
    """
    import yaml

    skill_loader = getattr(orch, "_skill_loader", None)
    if skill_loader is None:
        return {}
    try:
        skills_dir = skill_loader._skills_dir
    except AttributeError:
        return {}
    config_path = skills_dir / "_meta" / "chat-recovery" / "config" / "recovery.yaml"
    if not config_path.is_file():
        return {}
    try:
        with open(config_path, encoding="utf-8") as fh:
            loaded = yaml.safe_load(fh) or {}
        return loaded if isinstance(loaded, dict) else {}
    except Exception:
        return {}


def _last_user_text(messages: list[Message]) -> str:
    """Return the content of the last user message, empty string if none.

    Used by the orchestrator's namespace-narrowing pass to select tool
    filters based on the current turn's intent. Falls back to empty
    string on any shape mismatch so the narrowing degrades to "don't
    narrow" rather than crashing dispatch.
    """
    if not messages:
        return ""
    for msg in reversed(messages):
        role = getattr(msg, "role", None) if not isinstance(msg, dict) else msg.get("role")
        if role != "user":
            continue
        content = getattr(msg, "content", None) if not isinstance(msg, dict) else msg.get("content")
        if isinstance(content, str):
            return content
        # Multimodal content can be a list of blocks; extract text parts.
        if isinstance(content, list):
            parts = []
            for block in content:
                if isinstance(block, dict) and block.get("type") == "text":
                    parts.append(str(block.get("text", "")))
            return " ".join(parts)
        return ""
    return ""


def _as_routine_list(value: object) -> list[dict]:
    """Frontmatter ``routines:`` → well-formed entries only (name + schedule +
    task strings); anything else is dropped here and reported by the sync."""
    if not isinstance(value, list):
        return []
    out: list[dict] = []
    for item in value:
        if not isinstance(item, dict):
            continue
        out.append({
            "name": str(item.get("name") or "").strip(),
            "schedule": str(item.get("schedule") or "").strip(),
            "task": str(item.get("task") or "").strip(),
            "deliver_to": str(item.get("deliver_to") or "observations").strip() or "observations",
            # always | on_finding; blank = the routine-notify default at run time.
            "notify": str(item.get("notify") or "").strip(),
            # A shipped routine ships PAUSED (enabled: false) - a schedule that
            # spends the user's budget is theirs to switch on (opt-in by construction).
            "enabled": bool(item.get("enabled", True)),
        })
    return out


def _as_str_list(value: object) -> list[str]:
    """Normalize a frontmatter value to a list of non-empty strings.

    Agent files are user-editable YAML: `modules:` may arrive as a list, a
    bare string, or garbage. A bare string becomes a one-item list; anything
    non-string inside a list is dropped rather than crashing the loader.
    """
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return []
    return [v.strip() for v in value if isinstance(v, str) and v.strip()]


@dataclass
class SubagentDef:
    """Parsed subagent definition from vault/system/agents/*.md."""

    name: str
    role: str
    personality: str
    capabilities: str
    boundaries: str
    skills: list[str] = field(default_factory=list)
    access: str = "read-only"
    status: str = "active"
    allowed_tools: list[str] = field(default_factory=list)  # explicit override (empty = auto-infer)
    agent_type: str = "specialist"  # "specialist" or "supervisor"
    team: list[str] = field(default_factory=list)  # agent keys this supervisor manages
    workflows: list[str] = field(default_factory=list)  # workflow IDs this supervisor runs
    model_tier: str = "capable"  # "reasoning", "capable", or "fast"
    # Module memberships — which app modules (wiki, finance, journal, …) this
    # agent serves. Drives the per-module agent cards; an agent with no
    # modules simply appears on no module page. Membership lives WITH the
    # agent (frontmatter `modules:`), user-editable in the vault file.
    modules: list[str] = field(default_factory=list)
    # Roster identity (2026-09-02): where the definition came from and which
    # roster group it renders in. `origin` is the file's own frontmatter
    # (`user` stamped by the create path) or inferred from the shipped set;
    # `roster_group` is decided by `_meta/agent-roster/config/roster.yaml`.
    origin: str = "shipped"  # "user" | "shipped"
    roster_group: str = "teammate"  # "user" | "teammate" | "system"
    # Per-bot routines (A3, 2026-09-02): frontmatter ``routines:`` — a list of
    # {name, schedule, task, deliver_to?}; synced into cron jobs
    # ``rt-<bot>-<slug(name)>`` at boot and on agent save.
    routines: list[dict] = field(default_factory=list)
    # Opt-in execution backend. Existing and missing values stay native;
    # vendor runtimes use the shared governed execution coordinator.
    execution_backend: str = "native"


# ── Tool permission tiers ──
# Auto-inferred from access level. Each tier includes all tools from lower tiers.

_READ_TOOLS = frozenset({  # arch:deterministic — tool-registry classification (which built-in tools are structurally read-only); derived from the tool definitions themselves, not a user-tunable policy
    "search_vault", "read_vault_file", "list_tasks", "list_goals",
    "list_projects", "recall_memory", "query_memory_graph", "query_knowledge",
    "list_subagents",
    "read_inbox", "read_email", "get_inbox_count", "research_kb",
})

_DRAFT_TOOLS = _READ_TOOLS | frozenset({
    "save_draft", "journal_write", "create_task", "create_project",
    "add_project_milestone", "log_project_progress", "update_project",
})

_WRITE_TOOLS = _DRAFT_TOOLS | frozenset({
    "send_email", "correct_memory", "delegate_to_subagent",
})

ACCESS_TOOL_TIERS: dict[str, frozenset[str]] = {
    "read-only": _READ_TOOLS,
    "read-write-drafts": _DRAFT_TOOLS,
    "read-write": _WRITE_TOOLS,
}

# Skills that grant additional tools beyond the access tier.
# If a subagent has the skill, it gets these tools even if the tier
# wouldn't normally include them.
SKILL_TOOL_GRANTS: dict[str, list[str]] = {
    "email-drafter": ["save_draft", "email_style", "read_inbox", "read_email"],
    "triage": ["read_inbox", "read_email", "get_inbox_count"],
    "report-generator": ["search_vault", "read_vault_file", "research_kb"],
    "vault-manager": ["search_vault", "read_vault_file", "correct_memory"],
    "daily-briefing": ["read_inbox", "get_inbox_count", "list_tasks", "list_goals", "list_projects"],
    "knowledge-taxonomy": ["research_kb", "search_vault"],
    "meeting-prep": ["read_inbox", "read_email", "list_tasks", "search_vault"],
    "review": ["read_vault_file", "search_vault"],
    "ontology": ["update_ontology", "query_knowledge", "query_memory_graph"],
    "epistemic-audit": ["query_knowledge", "query_memory_graph", "search_vault"],
    "conceptual-analysis": ["query_knowledge", "query_memory_graph", "search_vault"],
    "presentation": ["create_presentation", "ingest_output", "search_vault", "query_knowledge"],
    # Infographics — three skills (data / process / comparison) all grant the
    # same tool; the SKILL.md tools_granted list is the canonical source,
    # this map is the back-compat fallback path.
    "infographic-data": ["create_infographic", "canvas_snapshot", "search_vault", "query_knowledge"],
    "infographic-process": ["create_infographic", "canvas_snapshot", "search_vault", "query_knowledge"],
    "infographic-comparison": ["create_infographic", "canvas_snapshot", "search_vault", "query_knowledge"],
    # News watcher — TEAM-cooperation skill. Curator never decides alone;
    # always delegates per-source review to fact-checker. Tool list is
    # intentionally minimal: dispatch + read tools only. Engine handles
    # search/scrape/persistence outside this scope.
    "news-watcher": ["delegate_to_subagent", "query_knowledge", "search_vault"],
    # Gap 14 fix — specialists carrying this skill get save_artifact so
    # delegated-task output persists across dispatches. Skill is also
    # declared in the skill's SKILL.md `tools_granted` as the canonical
    # source; this entry is the back-compat / fallback path.
    "delegated-artifact": ["save_artifact"],
}


@dataclass
class SubagentResult:
    """Result from a subagent dispatch."""

    agent_name: str
    content: str
    input_tokens: int = 0
    output_tokens: int = 0
    # "circuit_broken" when the tool loop stopped the run early; the sentence
    # saying why is ``stop_detail``. "" when the subagent finished.
    stop_reason: str = ""
    stop_detail: str = ""
    model: str = ""


def _as_acting_agent(fn):
    """Run a dispatch as the named agent (bots B2): the acting-agent ContextVar
    is what lets per-agent capabilities — the browser's per-site session
    allowlist — know who is calling. ``functools.wraps`` keeps
    ``inspect.getsource`` pointed at the real body (tests pin it)."""
    import functools

    from agntspace.agent.current_agent import agent_scope
    from agntspace.agent.group_thread import dispatch_level

    @functools.wraps(fn)
    async def wrapper(self, agent_name, *args, **kwargs):
        # B5: one nesting level deeper for the frame (depth bound in dispatch()).
        with agent_scope(agent_name), dispatch_level():
            return await fn(self, agent_name, *args, **kwargs)

    return wrapper


def _budget_unit(fn):
    """Give a dispatch made outside any turn its own per-turn budget.

    Inside a chat turn the dispatch counts against the turn; outside one (work
    queue, cron, watcher, workflow step) it is a unit of work of its own — see
    ``group_thread.dispatch_unit``. ``functools.wraps`` keeps
    ``inspect.getsource`` and ``inspect.signature`` on the real body."""
    import functools

    from agntspace.agent.group_thread import dispatch_unit

    @functools.wraps(fn)
    async def wrapper(self, *args, **kwargs):
        with dispatch_unit():
            return await fn(self, *args, **kwargs)

    return wrapper


class Orchestrator:
    """Loads subagent definitions and dispatches tasks to them."""

    def __init__(
        self,
        vault: VaultReader,
        llm: LLMProvider,
        skill_loader: SkillLoader | None = None,
        contract: ContractEnforcer | None = None,
        db: aiosqlite.Connection | None = None,
    ) -> None:
        self._vault = vault
        self._llm = llm
        self._skill_loader = skill_loader
        self._contract = contract
        self._db = db
        # Set by main.py. A subagent's LLM calls are spend like the main
        # agent's: without this they never reached the cost log, so budgets,
        # the usage bar and every per-routine or per-skill cost missed them.
        self._cost_tracker = None
        self._agents: dict[str, SubagentDef] = {}
        self._active_dispatches: dict[str, str] = {}  # agent_key → task
        self._dispatch_semaphores: dict[str, asyncio.Semaphore] = {}  # per-agent concurrency gate
        self._active_tasks: dict[str, str] = {}  # background activity: agent_key → task
        self._registry: object | None = None  # injected post-hoc for tool access
        self._model_router: object | None = None  # injected post-hoc for tier resolution
        self._external_execution_dispatcher: object | None = None
        self._tool_executor: object | None = None  # injected post-hoc for tool execution
        self._heartbeat: object | None = None  # injected post-hoc for pulse recording
        self._writer: object | None = None  # injected post-hoc — VaultWriter for trusted_scope
        # Injected by Agent._confirm_gate (2026-08-04): bound methods of the
        # Agent's confirmation gate + untrusted-content escalation, so
        # subagent tool calls enforce the contract's confirm tier and the
        # prompt-injection escalation identically to the main loop.
        # Un-wired (tests, embedded use) fails CLOSED for confirm-tier.
        self._confirmation_gate_fn: object | None = None
        self._untrusted_escalation_fn: object | None = None

    def load_agents(self) -> dict[str, SubagentDef]:
        """Load all subagent definitions from vault/system/agents/."""
        self._agents.clear()
        files = self._vault.list_files("system/agents", "*.md")
        roster = load_roster(self._skill_loader)
        shipped = shipped_agent_keys()

        for f in files:
            try:
                doc = self._vault.read(f"system/agents/{f.name}")
                meta = doc.metadata
                origin = resolve_origin(f.stem, meta.get("origin"), shipped)
                self._agents[f.stem] = SubagentDef(
                    name=meta.get("title", f.stem),
                    role=meta.get("role", ""),
                    personality=self._extract_section(doc.content, "Personality"),
                    capabilities=self._extract_section(doc.content, "Capabilities")
                        or self._extract_section(doc.content, "Domain Expertise"),
                    boundaries=self._extract_section(doc.content, "Boundaries"),
                    skills=meta.get("skills", []),
                    access=meta.get("access", "read-only"),
                    status=meta.get("status", "active"),
                    allowed_tools=meta.get("allowed_tools", []),
                    agent_type=meta.get("type", "specialist"),
                    team=meta.get("team", []),
                    workflows=meta.get("workflows", []),
                    model_tier=meta.get("model_tier", "capable"),
                    execution_backend=str(meta.get("execution_backend") or "native")
                        .strip().lower().replace("_", "-"),
                    modules=_as_str_list(meta.get("modules")),
                    routines=_as_routine_list(meta.get("routines")),
                    origin=origin,
                    roster_group=resolve_group(f.stem, origin, roster),
                )
            except Exception:
                log.warning("Failed to load agent: %s", f.name)

        log.debug("Loaded %d subagent definitions", len(self._agents))
        return self._agents

    @property
    def agents(self) -> dict[str, SubagentDef]:
        if not self._agents:
            self.load_agents()
        return self._agents

    def build_bot_thread_prompt(self, agent_key: str, *, context: str = "") -> str | None:
        """System prompt for a conversation BOUND to ``agent_key`` (A1).

        None when the key is unknown or the bot is not active — the caller
        then lets the main agent answer and stamps nothing (Rule 16: a reply
        is attributed to a bot only when that bot's persona produced it).
        """
        agent_def = self.agents.get(agent_key)
        if agent_def is None or agent_def.status != "active":
            return None
        return self._build_subagent_prompt(
            agent_key, agent_def, context, direct_to_human=True,
        )

    @property
    def skill_loader(self) -> SkillLoader | None:
        """The skill loader this orchestrator reads strategy through (roster
        defaults for `create_agent_definition`). None in embedded/test use."""
        return self._skill_loader

    def list_agents(self) -> list[dict]:
        """List available subagents for API/UI."""
        # A roster describes capabilities. It must not load skills, authorize
        # actions or append an audit event per tool. Refresh rules once per list.
        evaluate = self._contract.rules.evaluate if self._contract else None

        def lookup(name: str) -> Skill | None:
            return self._skill_loader.skills.get(name) if self._skill_loader else None

        return [
            {
                "key": key,
                "name": a.name,
                "role": a.role,
                "status": a.status,
                "skills": a.skills,
                "access": a.access,
                "effective_tools": sorted(self._resolve_tools(key, lookup, evaluate)),
                "type": a.agent_type,
                "team": a.team,
                "workflows": a.workflows,
                "modules": a.modules,
                "model_tier": a.model_tier,
                "origin": a.origin,
                "roster_group": a.roster_group,
                "execution_backend": a.execution_backend,
            }
            for key, a in self.agents.items()
        ]

    def get_allowed_tools(self, agent_key: str) -> set[str]:
        """Compute the effective tool set for a subagent.

        Resolution order:
        1. If allowed_tools is explicitly set → use that (power-user override)
        2. Otherwise → access tier tools + skill-granted tools
        3. Intersect with contract-allowed tools (global ceiling)
        """
        return self._resolve_tools(
            agent_key,
            self._skill_loader.get_skill if self._skill_loader else None,
            self._contract.check if self._contract else None,
        )

    def _resolve_tools(
        self,
        agent_key: str,
        lookup: Callable[[str], Skill | None] | None,
        check: _PermissionCheck | None,
    ) -> set[str]:
        agent_def = self.agents.get(agent_key)
        if not agent_def:
            return set()

        if agent_def.allowed_tools:
            # Explicit override
            tools = set(agent_def.allowed_tools)
        else:
            # Auto-infer from access tier
            tools = set(ACCESS_TOOL_TIERS.get(agent_def.access, _READ_TOOLS))

            # Add skill-granted tools (prefer skill's own tools_granted, fallback to hardcoded map)
            for skill_name in agent_def.skills:
                if lookup:
                    skill = lookup(skill_name)
                    if skill and skill.tools_granted:
                        tools.update(skill.tools_granted)
                        continue
                grants = SKILL_TOOL_GRANTS.get(skill_name, [])
                tools.update(grants)

        # Add external MCP tools for read-write agents
        # (MCP tools are opaque — we can't know if they read or write,
        # so only full-access agents get them unless explicitly listed)
        if agent_def.access == "read-write" and self._registry and self._registry._mcp_client:
            for ext in self._registry._mcp_client.get_external_tool_definitions():
                tools.add(ext["name"])

        # Contract ceiling: remove any tool whose contract action is blocked —
        # MCP tools included, under `call_mcp_tool` for their server (SEC-01).
        if check:
            blocked = set()
            for tool_name in tools:
                action, integration = self._tool_contract_target(tool_name, map_only=True)
                if action:
                    result = check(action, integration=integration)
                    if not result.allowed:
                        blocked.add(tool_name)
            tools -= blocked

        return tools

    def _tool_contract_target(
        self, tool_name: str, *, map_only: bool = False,
    ) -> tuple[str | None, str | None]:
        """``(contract_action, integration)`` a subagent's tool call is
        checked under. An MCP tool resolves to ``call_mcp_tool`` for its
        server, the same target the main agent's paths use
        (``mcp/contract_action.py``). A built-in tool keeps this loop's
        long-standing lookup: ``TOOL_CONTRACT_MAP``, then (unless
        ``map_only``, the tool-list ceiling's narrower lookup) the
        registered tool's declared action."""
        from agntspace.mcp.contract_action import is_mcp_tool, mcp_contract_target  # noqa: PLC0415

        if is_mcp_tool(tool_name):
            client = getattr(self._registry, "_mcp_client", None) if self._registry else None
            return mcp_contract_target(tool_name, client)
        from agntspace.agent.tools import TOOL_CONTRACT_MAP  # noqa: PLC0415

        tool_reg = self._registry._tools.get(tool_name) if self._registry else None
        action = TOOL_CONTRACT_MAP.get(tool_name)
        if not action and not map_only and tool_reg is not None:
            action = getattr(tool_reg, "contract_action", None)
        return action, getattr(tool_reg, "integration", None)

    def _get_semaphore(self, agent_key: str) -> asyncio.Semaphore:
        """Get or create a per-agent semaphore (max 1 concurrent dispatch)."""
        if agent_key not in self._dispatch_semaphores:
            self._dispatch_semaphores[agent_key] = asyncio.Semaphore(1)
        return self._dispatch_semaphores[agent_key]

    @_budget_unit
    async def dispatch(
        self,
        agent_name: str,
        task: str,
        context: str = "",
        *,
        skill_scope: str | None = None,
        policy_id: str = "",
        run_id: str = "",
        prefer_local: bool = False,
        workflow: str | None = None,      # named workflow this dispatch belongs to (model assignment layer)
        model_override: str | None = None,  # per-step model pin (WorkflowStep.model) — wins over assignments
        project_id: str = "",
    ) -> SubagentResult:
        """Dispatch a task to a specific subagent.

        Contract enforcement: the main agent's contract is always checked
        before dispatch and its rules are injected into the subagent's
        system prompt. Subagents inherit at least the same restrictions.

        Args:
            skill_scope: When set, constrains the tool definitions to
                ONLY the named skill's ``tools_granted`` + a minimal
                read-only base set (search_vault, query_knowledge). This
                prevents the access-tier's full tool set from confusing
                small local LLMs — they see 3 tools instead of 18 and
                are far more likely to call the right one. Used by
                ``Agent.invoke_skill()`` to focus the librarian on
                ``run_wiki_job`` instead of ``read_email``.
            policy_id: Forward-compat — the evolution layer passes the
                selected policy ID (Phase 3 activates real selection).
                Phase 1: received but unused; the run_id/policy_id
                contextvars set by ``Agent.invoke_skill`` already
                propagate to every decision record inside this dispatch.
            run_id: Forward-compat — evolution run identifier. Same
                propagation story as policy_id.
        """
        # Phase 1 note: policy_id + run_id come through the contextvars
        # already, so these kwargs are accepted for future tool-subset
        # narrowing (Phase 3) without requiring a signature change.
        _ = policy_id, run_id
        # When the explicit kwarg wasn't set, read the prefer_local
        # contextvar — set by ``Agent.invoke_skill(prefer_local=True)`` —
        # so nested dispatches inherit the parent's routing preference.
        # Closes the gap where news-curator (top-level invoke_skill, local)
        # would silently dispatch fact-checker (delegate_to_subagent tool,
        # cloud) because the kwarg wasn't propagated.
        if not prefer_local:
            try:
                from agntspace.activity.decisions import current_prefer_local
                prefer_local = current_prefer_local()
            except Exception:
                pass
        agent_def = self.agents.get(agent_name)
        if not agent_def:
            raise ValueError(f"Unknown subagent: {agent_name}")

        # B5 (2026-09-06): WHO dispatches and how deep. The actor is the CURRENT
        # acting agent (an agent inside a group thread, or main) — never a
        # constant; depth and per-turn volume are YAML-bounded (group-threads).
        from agntspace.agent.current_agent import MAIN_AGENT_KEY, current_agent_key
        from agntspace.agent.group_thread import (
            DispatchBoundExceeded,
            check_bounds,
            current_depth,
            load_policy,
            note_dispatch,
        )
        _caller = current_agent_key() or MAIN_AGENT_KEY
        _triggered_by = "chat_tool" if _caller == MAIN_AGENT_KEY else "agent_dispatch"
        _depth = current_depth() + 1
        try:
            check_bounds(load_policy(getattr(self, "_skill_loader", None)), agent_name, depth=_depth, count=note_dispatch())
        except DispatchBoundExceeded as exc:
            _decisions = getattr(self, "_decisions", None)
            if _decisions is not None:
                with contextlib.suppress(Exception):
                    await _decisions.record(
                        actor=_caller, action_type="dispatch", action_target=agent_name,
                        contract_action="delegate_task", contract_result="blocked",
                        triggered_by=_triggered_by, rationale=exc.rationale,
                        details={"reason": exc.reason, "bound": exc.bound, "value": exc.value, "caller": _caller, "depth": _depth},
                    )
            raise

        if agent_def.status != "active":
            raise ValueError(f"Subagent '{agent_name}' is not active")

        # Contract gate: check before any subagent runs
        if self._contract:
            result = self._contract.check("delegate_task")
            if not result.allowed:
                raise ValueError(f"Contract blocked delegation: {result.reason}")

        # Per-agent semaphore: second dispatch to the same agent waits
        # instead of silently overwriting the first in _active_dispatches.
        async with self._get_semaphore(agent_name):
            # Pass task + skill_scope through so _build_subagent_prompt
            # can optionally re-order/truncate the injected skill set by
            # semantic relevance (Voyager integration, 2026-04-24). Tool
            # grants remain computed from agent_def.skills in full.
            system = self._build_subagent_prompt(
                agent_name, agent_def, context, task=task, skill_scope=skill_scope,
            )
            messages = [Message(role="user", content=task)]

            # Track active dispatch
            self._active_dispatches[agent_name] = task
            started = datetime.now(UTC).isoformat()
            t0 = time.monotonic()

            # Record dispatch start pulse
            if self._heartbeat and hasattr(self._heartbeat, "record_pulse"):
                try:
                    await self._heartbeat.record_pulse(
                        "dispatch", details=f"{agent_name}: {task[:120]}"
                    )
                except Exception:
                    pass

            try:
                # Legacy fixtures and embedded callers may supply a duck-typed
                # agent definition from before this field existed. Missing is
                # the same safe, backward-compatible default as frontmatter.
                execution_backend = getattr(agent_def, "execution_backend", "native")
                if execution_backend != "native":
                    dispatcher = self._external_execution_dispatcher
                    if dispatcher is None:
                        raise ValueError("External specialist execution is unavailable")
                    if execution_backend not in {"codex", "claude-code"}:
                        raise ValueError(
                            f"Unknown specialist execution backend: {execution_backend}"
                        )
                    from agntspace.activity.decisions import current_correlation_id
                    from agntspace.agent_execution.bridge_tools import PROJECT_RECALL_OPERATION

                    allowed_tools = self.get_allowed_tools(agent_name)
                    operations = (
                        (PROJECT_RECALL_OPERATION,)
                        if allowed_tools.intersection({
                            "search_vault", "read_vault_file", "recall_memory",
                            "query_memory_graph", "query_knowledge", "research_kb",
                        })
                        else ()
                    )
                    trusted_instruction = "\n\n".join(
                        part for part in (
                            f"You are {agent_def.name}, the {agent_def.role}.".strip(),
                            agent_def.personality.strip(),
                            agent_def.capabilities.strip(),
                            f"Boundaries:\n{agent_def.boundaries.strip()}"
                            if agent_def.boundaries.strip() else "",
                            f"Task:\n{task.strip()}",
                        ) if part
                    )
                    response = await dispatcher.dispatch(
                        backend=execution_backend,
                        specialist_key=agent_name,
                        specialist_name=agent_def.name,
                        instruction=trusted_instruction,
                        project_id=project_id,
                        request_id=run_id or current_correlation_id() or "",
                        allowed_operations=operations,
                    )
                else:
                    response = await self._dispatch_with_tools(
                        agent_name, agent_def, messages, system,
                        skill_scope=skill_scope,
                        prefer_local=prefer_local,
                        workflow=workflow,
                        model_override=model_override,
                    )
            except Exception as exc:
                # G5 (2026-07-20): a raise used to skip _log_dispatch
                # entirely — the dispatch VANISHED from dispatch_log.
                # Record the honest failed row, then propagate unchanged
                # so every caller's failure handling stays as-is.
                await self._log_dispatch(
                    agent_key=agent_name,
                    agent_name=agent_def.name,
                    task=task,
                    context=context,
                    content=f"[EXCEPTION] {type(exc).__name__}: {exc}",
                    input_tokens=0,
                    output_tokens=0,
                    started_at=started,
                    duration_ms=int((time.monotonic() - t0) * 1000),
                    status="failed",
                )
                raise
            finally:
                self._active_dispatches.pop(agent_name, None)

            duration_ms = int((time.monotonic() - t0) * 1000)

            log.info(
                "Subagent '%s' completed: %d input, %d output tokens (%dms)",
                agent_name,
                response.input_tokens,
                response.output_tokens,
                duration_ms,
            )

            # Log to database. A run the circuit breaker stopped did not do
            # its task, so its row says failed, not completed.
            _stopped = getattr(response, "stop_reason", None) == "circuit_broken"
            await self._log_dispatch(
                agent_key=agent_name,
                agent_name=agent_def.name,
                task=task,
                context=context,
                content=response.content,
                input_tokens=response.input_tokens,
                output_tokens=response.output_tokens,
                started_at=started,
                duration_ms=duration_ms,
                status="failed" if _stopped else "completed",
            )

            # Log to activity logger
            if hasattr(self, "_activity") and self._activity:
                try:
                    self._activity.log("dispatch", "completed",
                                       f"'{agent_name}' completed in {duration_ms}ms: {task[:80]}",
                                       {"agent": agent_name, "task": task[:200],
                                        "duration_ms": duration_ms,
                                        "tokens": response.input_tokens + response.output_tokens})
                except Exception:
                    pass

            # Log to decision logger — record WHY this dispatch happened
            decisions = getattr(self, "_decisions", None)
            if decisions is not None:
                try:
                    await decisions.record(
                        actor=_caller,  # B5: the acting agent, never a constant
                        action_type="dispatch",
                        action_target=agent_name,
                        contract_action="delegate_task",
                        contract_result="allowed",
                        triggered_by=_triggered_by,
                        context_skills=list(agent_def.skills or []),
                        rationale=f"Dispatched {agent_name} ({agent_def.name}): {task[:120]}",
                        details={
                            "task_preview": task[:200],
                            "caller": _caller,
                            "depth": _depth,
                            "duration_ms": duration_ms,
                            "input_tokens": response.input_tokens,
                            "output_tokens": response.output_tokens,
                            "agent_type": agent_def.type if hasattr(agent_def, "type") else "specialist",
                        },
                    )
                except Exception:
                    log.debug("Decision log record failed for dispatch %s", agent_name, exc_info=True)

            return SubagentResult(
                agent_name=agent_name,
                content=response.content,
                input_tokens=response.input_tokens,
                output_tokens=response.output_tokens,
                stop_reason=getattr(response, "stop_reason", None) or "",
                stop_detail=getattr(response, "stop_detail", "") or "",
                model=getattr(response, "model", "") or "",
            )

    def _tool_round_max_tokens(self, model: str | None) -> int:
        """The output ceiling for a specialist's tool round — the router's
        ``tool_round_max_tokens`` (models.yaml), else the 4,096 this loop used
        before 2026-09-18. Fail-soft: a lookup error keeps the old number."""
        try:
            router = self._model_router
            ceiling = router.tool_round_max_tokens(model) if router is not None else None
        except Exception:
            ceiling = None
        return int(ceiling) if ceiling else 4096

    def _resolve_model(
        self,
        agent_def: SubagentDef,
        agent_name: str,
        *,
        workflow: str | None = None,
        model_override: str | None = None,
        prefer_local: bool = False,
        skill: str | None = None,
        tier_override: str | None = None,
    ) -> str | None:
        """Which model this agent's dispatch will actually run on.

        When the dispatch runs a SKILL (``skill``), the skill decides the
        default tier: its declared ``model_tier`` frontmatter wins over the
        agent's tier, and the skill's name feeds ``resolve_for``'s per-skill
        assignment layer. The user's own choices still outrank the skill
        author's default, by ``resolve_for``'s precedence: an explicit model,
        then a per-skill, workflow or per-agent assignment, then the tier.
        A skill that declares no tier (``""``, every shipped skill today)
        changes nothing (2026-10-28, ARMS plan Phase 3a).

        Honors the model-assignment system (free-model routing): routes
        through ``resolve_for()`` with this agent's key so per-agent (and
        therefore per-workflow-step) assignments apply. ``resolve_for`` is a
        backward-compatible superset of ``resolve()`` — byte-identical when
        assignments are off — so workflow STEPS + subagents, which used to
        bypass assignments by calling ``resolve()`` directly, respect the
        user's model choices (2026-06-25).

        Extracted 2026-09-12 so it has exactly ONE implementation: the
        WorkflowSupervisor sizes its step timeout from this answer, and a
        budget derived from a different model than the one that runs is a
        guess — the local/cloud gap is roughly 5x.
        """
        tier = tier_override or self.skill_model_tier(skill) or agent_def.model_tier
        if not (tier and self._model_router
                and hasattr(self._model_router, "resolve")):
            return None
        _resolve_for = getattr(self._model_router, "resolve_for", None)
        try:
            if callable(_resolve_for):
                return _resolve_for(
                    tier,
                    agent_key=agent_name,
                    skill=skill or None,
                    workflow=workflow,
                    model=model_override,
                    prefer_local=prefer_local,
                )
            return self._model_router.resolve(
                tier, prefer_local=prefer_local,
            )
        except TypeError:
            return self._model_router.resolve(tier)

    def uses_dynamic_skill_routing(self, agent_name: str, skill: str, model_override: str | None = None) -> bool:
        """A preview is a baseline when an unpinned skill may be routed later."""
        from agntspace.llm.model_router import current_routing_decision, routing_decision_scope

        router = getattr(self, "_decision_router", None)
        if router is None or model_override or not skill:
            return False
        policy = router.site("model_route")
        if policy.mode != "primary" or router.blocked_by(policy):
            return False
        with routing_decision_scope():
            model = self.resolve_model_for_agent(agent_name, skill=skill)
            decision = current_routing_decision()
            return bool(model and not (decision and decision.assignment_layer))

    def skill_model_tier(self, skill: str | None) -> str:
        """The ``model_tier`` a skill declares in its frontmatter, or ``""``
        when it declares none, is unknown, or no skill loader is wired."""
        if not skill or self._skill_loader is None:
            return ""
        try:
            found = self._skill_loader.get_skill(skill)
        except Exception:  # noqa: BLE001 — an unreadable skill falls back to the agent's tier
            return ""
        return str(getattr(found, "model_tier", "") or "").strip()

    def resolve_model_for_agent(
        self,
        agent_name: str,
        *,
        workflow: str | None = None,
        model_override: str | None = None,
        prefer_local: bool = False,
        skill: str | None = None,
    ) -> str | None:
        """Public read of :meth:`_resolve_model` for a named agent.

        Pass ``skill`` to ask which model a run of that skill would get.

        Never raises: an unknown agent, a missing router or a router that
        refuses the question all answer ``None``, which every caller reads as
        "not resolvable here" and handles with its own conservative default.
        """
        agent_def = self.agents.get(agent_name)
        if agent_def is None:
            return None
        try:
            return self._resolve_model(
                agent_def, agent_name, workflow=workflow,
                model_override=model_override, prefer_local=prefer_local,
                skill=skill,
            )
        except Exception:
            log.debug("resolve_model_for_agent(%s) failed", agent_name, exc_info=True)
            return None

    def _with_reference_images(self, messages: list[Message], skill_name: str, model: object) -> list[Message]:
        """``messages`` with the first user message carrying the skill's
        reference images, when there are any and ``model`` reads images."""
        loader = self._skill_loader
        router = self._model_router
        if loader is None or not messages or not isinstance(messages[0].content, str):
            return messages
        skill = loader.get_skill(skill_name)
        if skill is None or skill.reference_manifest is None:
            return messages
        try:
            images = loader.get_reference_report(skill).get("images") or []
        except Exception:  # noqa: BLE001 — a broken library never blocks the dispatch; the text report says why
            log.debug("reference images for %s unavailable", skill_name, exc_info=True)
            return messages
        if not images:
            return messages
        capable = getattr(router, "capability_ok", None)
        if capable is None or not capable("vision", model=model):
            log.info("dispatch %s: %d reference image(s) not shown; model %s does not read images",
                     skill_name, len(images), model)
            return messages
        import base64

        from agntspace.skills.references import reference_image_file

        skill_dir = (Path(loader.skills_dir) / Path(skill.path).parent).resolve()
        parts: list[dict] = [{"type": "text", "text": messages[0].content}]
        for img in images:
            full = reference_image_file(skill_dir, img["path"])
            if full is None:
                continue
            data = base64.b64encode(full.read_bytes()).decode("ascii")
            parts.append({"type": "text", "text": f"Reference image {img['path']} (from {img['reference']}):"})
            parts.append({"type": "image_url", "image_url": {"url": f"data:{img['media_type']};base64,{data}"}})
        if len(parts) == 1:
            return messages
        return [Message(role=messages[0].role, content=parts), *messages[1:]]

    @_as_acting_agent
    @skill_cost_dispatch
    async def _dispatch_with_tools(
        self,
        agent_name: str,
        agent_def: SubagentDef,
        messages: list[Message],
        system: str,
        *,
        skill_scope: str | None = None,
        prefer_local: bool = False,
        workflow: str | None = None,
        model_override: str | None = None,
    ) -> object:
        """Run a subagent dispatch with tool execution if tools are available.

        If the orchestrator has a registry and tool executor, subagents can
        call tools within their permission scope. Otherwise falls back to
        plain text completion.

        When ``skill_scope`` is set, the tool list is constrained to ONLY
        the named skill's ``tools_granted`` + a minimal read-only base
        (search_vault, query_knowledge, list_subagents). This dramatically
        reduces tool confusion on small local LLMs — the librarian sees 3
        relevant tools instead of 18 irrelevant ones.
        """
        import json as _json

        # Resolve model tier from agent definition (e.g., "fast" → "claude-haiku-4-5").
        # ``prefer_local`` is honored by ModelRouter when
        # ``routing.honor_prefer_local: true`` in models.yaml — used by
        # background tasks (e.g. news-watcher) that should stay local even
        # when the deployment mode is cloud and the agent's tier is
        # capable. Defensive: older ModelRouter without prefer_local kwarg
        # falls through to default routing.
        resolved_model = self._resolve_model(
            agent_def, agent_name, workflow=workflow,
            model_override=model_override, prefer_local=prefer_local,
            skill=skill_scope,
        )

        if skill_scope:
            from agntspace.llm.skill_routing import route_skill_model

            resolved_model = await route_skill_model(
                getattr(self, "_decision_router", None),
                task=_last_user_text(messages),
                skill=skill_scope, agent=agent_name, model=resolved_model,
                tier=self.skill_model_tier(skill_scope) or agent_def.model_tier,
                model_override=model_override, prefer_local=prefer_local,
                resolve=lambda tier: self._resolve_model(
                    agent_def, agent_name, workflow=workflow,
                    model_override=model_override, prefer_local=prefer_local,
                    skill=skill_scope, tier_override=tier,
                ),
            )

        # VID1-09: the skill's selected reference images reach the model with
        # the task when the resolved model reads images; otherwise the text
        # report alone stands (the images stay listed in it as file links).
        if skill_scope:
            messages = self._with_reference_images(messages, skill_scope, resolved_model)

        # Get filtered tool definitions for this agent.
        # When skill_scope is set (invoke_skill path), use ONLY the
        # skill's tools_granted instead of the full access tier — this
        # is the key fix for the librarian calling read_email instead
        # of run_wiki_job on small models. The minimal read base
        # ensures the agent can still search/query during the skill run.
        tool_defs = None
        if self._registry and self._tool_executor:
            if skill_scope and self._skill_loader:
                skill = self._skill_loader.get_skill(skill_scope)
                if skill and skill.tools_granted:
                    _MINIMAL_READ = {"search_vault", "query_knowledge", "list_subagents"}
                    # A2 parked (2026-09-02): if EVERY working tool the skill
                    # was granted needs an integration the user can connect
                    # but has not, refuse up front with ONE structured
                    # not_connected result — not N failing calls inside the
                    # loop. Policy (all/any/off) in preflight.yaml.
                    from agntspace.agent.preflight import (
                        IntegrationPrerequisiteMissing,
                        _resolve_config,
                        dispatch_prerequisite_verdict,
                    )
                    _verdict = dispatch_prerequisite_verdict(
                        list(skill.tools_granted), self._registry,
                        config=_resolve_config(self._skill_loader), minimal_base=sorted(_MINIMAL_READ),
                    )
                    if _verdict is not None:
                        raise IntegrationPrerequisiteMissing(
                            skill=skill_scope, integrations=_verdict["integrations"], tools=_verdict["tools"],
                        )
                    allowed = set(skill.tools_granted) | _MINIMAL_READ
                else:
                    allowed = self.get_allowed_tools(agent_name)
            else:
                allowed = self.get_allowed_tools(agent_name)
            if allowed:
                all_tools = self._registry.get_tool_definitions()
                tool_defs = [t for t in all_tools if t["name"] in allowed]

                # Namespace-based narrowing — second filter AFTER access tier
                # and skill_scope. Reduces small-model tool confusion on turns
                # where the agent doesn't need its full access tier. Runs only
                # when (a) skill_scope is NOT set (skill scope is already
                # tighter), (b) a namespace resolver is available, (c) the
                # allowed set is still broad enough to benefit (>= 6 tools).
                resolver = getattr(self, "_namespace_resolver", None)
                if resolver is not None and not skill_scope and tool_defs and len(tool_defs) >= 6:
                    turn_text = _last_user_text(messages)
                    if turn_text:
                        relevant = resolver.select_relevant(turn_text)
                        allowed_names = [t["name"] for t in tool_defs]
                        narrowed_names = set(resolver.filter_tool_names(allowed_names, relevant))
                        if narrowed_names and len(narrowed_names) < len(tool_defs):
                            tool_defs = [t for t in tool_defs if t["name"] in narrowed_names]
                            log.debug(
                                "Namespace-narrowed %s: %d → %d tools (relevant=%s)",
                                agent_name, len(allowed_names), len(tool_defs),
                                sorted(relevant),
                            )

        # The local tool budget, the third and last caller (2026-09-12). This is
        # the bots dispatch path: a group thread is N participants x up to
        # max_rounds calls, each pinnable to a local model by the /agents card,
        # and it sent the full 141-tool schema every round. Deliberately NOT
        # gated on ``prompt_profile_for(include_tools)`` the way the chat path
        # is: the main agent has a tool-less rescue and a user who can rephrase,
        # while a subagent with no tools is a guaranteed zero-effect dispatch —
        # worse than an unreliable attempt. Trim the payload, keep the tools.
        if tool_defs:
            from agntspace.llm.local_tools import budget_tools_for_local

            tool_defs = budget_tools_for_local(
                resolved_model, tool_defs,
                router=self._model_router,
                skill_loader=self._skill_loader,
            )

        if tool_defs and self._tool_executor:
            # Tool-enabled dispatch — same loop pattern as Agent.process_task()
            # Wrap the entire tool loop in trusted_scope so every vault
            # write from tool handlers passes the runtime guard. Without
            # this, tools like update_ontology, correct_memory,
            # journal_write — which call writer.write() without
            # contract_action — raise ContractBypassError when called
            # inside a correlation scope (invoke_skill, channel webhook).
            from contextlib import ExitStack
            _exit_stack = ExitStack()
            _writer = getattr(self, "_writer", None)
            if _writer and hasattr(_writer, "trusted_scope"):
                _exit_stack.enter_context(_writer.trusted_scope("subagent_tool"))

            valid_tools = {t["name"] for t in tool_defs}
            max_rounds = 5

            # Fix 4 + 5 + 1 — outcome tracking + circuit breaker + exhaustion
            # signal for the subagent loop. Mirrors Agent.chat_stream / chat /
            # process_task. We do NOT install a mutation_scope here because
            # invoke_skill installs one outside this call; the subagent's
            # tool calls flow through note_tool_call() which feeds whatever
            # scope is active. If no scope is active (direct dispatch from
            # chat tool / workflow), the counters are silently no-ops — the
            # counters live on the parent if there is one.
            _orch_tools_attempted: list[str] = []
            _orch_round_error_counts: list[int] = []
            _orch_round_total_counts: list[int] = []
            _orch_round_errors = 0
            _orch_round_total = 0
            # The most recent failed call, so a tripped breaker can say which
            # tool failed and why instead of only how many.
            _orch_last_failure = ""
            _orch_cb = _load_orch_recovery_rules(self).get("circuit_breaker") or {
                "min_rounds_before_break": 2,
                "error_rate_threshold": 0.6,
                "window_size_rounds": 2,
            }

            # Guards A + B (2026-06-10) — small-local-model loop discipline
            # for the SUBAGENT tool loop, mirroring the main agent's guards
            # #2 ("repeated tool call → summarize") and #3 ("empty response
            # after tool execution → summarize") which were never ported
            # here. Canonical failure: news-curator on qwen2.5:14b calls
            # delegate_to_subagent in EVERY round, never emits a final text
            # turn, exhausts max_rounds, and the dispatch returns EMPTY
            # content — the caller (news_watcher engine) parses '' as
            # malformed and rejects every candidate. Knobs live in the
            # chat-recovery skill YAML (subagent_loop block); literals here
            # are the deterministic engine fallback.
            _orch_sl = _load_orch_recovery_rules(self).get("subagent_loop") or {}
            try:
                _repeat_budget = int(_orch_sl.get("tool_repeat_budget", 2))
            except (TypeError, ValueError):
                _repeat_budget = 2  # arch:deterministic — fallback when YAML knob malformed
            _repeat_budget = max(1, _repeat_budget)
            _orch_name_counts: dict[str, int] = {}
            _orch_force_final = False
            _orch_blank_final = False

            with _exit_stack:
              for _ in range(max_rounds):
                response = await self._llm.complete_with_tools(
                    messages=messages,
                    tools=tool_defs,
                    system=system,
                    # A specialist writes documents too: the same ceiling as
                    # the chat path (models.yaml `tool_round_output`), 4096
                    # when there is no router or the model is local.
                    max_tokens=self._tool_round_max_tokens(resolved_model),
                    model=resolved_model,
                )
                await self._record_cost(response, resolved_model, agent_name)

                if response.tool_calls:
                    messages.append(Message(
                        role="assistant",
                        content=response.raw_content or response.content,
                    ))

                    for tc in response.tool_calls:
                        log.info("Subagent '%s' tool: %s", agent_name, tc.name)
                        _orch_tools_attempted.append(tc.name)  # Fix 4

                        # A name this agent was not offered. Answer it like
                        # any failed call, naming the tools it does have, so
                        # the model can correct itself; the circuit breaker
                        # stops one that keeps doing it. This used to `break`
                        # out of the loop and return the turn as it stood —
                        # nothing but the bad call, so an EMPTY reply
                        # (2026-10-28: qwen2.5 called the skill "memo-writer"
                        # as a tool on every run).
                        if tc.name not in valid_tools:
                            log.warning("Subagent '%s' tried invalid tool: %s", agent_name, tc.name)
                            _yours = ", ".join(sorted(valid_tools)) or "none (answer in text)"
                            _hint = (
                                f"'{tc.name}' is the skill you are running, not a tool: "
                                "follow its instructions using your tools, then answer. "
                                if skill_scope and tc.name == skill_scope else ""
                            )
                            _unknown = {"error": f"Unknown tool: {tc.name}. {_hint}Your tools: {_yours}."}
                            messages.append(Message(
                                role="tool", content=_json.dumps(_unknown), tool_call_id=tc.id,
                            ))
                            _orch_round_total += 1
                            _orch_round_errors += 1
                            _orch_last_failure = f"{tc.name}: not a tool this agent can call"
                            decisions = getattr(self, "_decisions", None)
                            if decisions is not None:
                                try:
                                    await decisions.record(
                                        actor=agent_name,
                                        action_type="tool",
                                        action_target=tc.name,
                                        contract_result="allowed",
                                        triggered_by="subagent",
                                        context_skills=list(agent_def.skills or []),
                                        rationale=f"Subagent {agent_name} called {tc.name}, which is not one of its tools",
                                        result_status="failed",
                                        error_type="unknown_tool",
                                    )
                                except Exception:
                                    log.debug("Subagent decision record failed for %s", tc.name, exc_info=True)
                            continue

                        # Guard A: per-name execution budget. Local models
                        # loop on the same tool instead of producing a final
                        # turn (canonical: news-curator re-delegating to
                        # fact-checker 5x, ~25s wasted per redundant round).
                        # On exceed: skip execution, inject a directive
                        # notice as the tool result, and break to Guard B's
                        # forced final answer after this round. Attempts
                        # count even when contract/trust would have blocked
                        # the execution below — bounds blocked-retry loops
                        # the same way.
                        _seen_n = _orch_name_counts.get(tc.name, 0)
                        if _seen_n >= _repeat_budget:
                            log.info(
                                "Subagent '%s' repeated tool '%s' beyond budget (%d) — forcing final answer",
                                agent_name, tc.name, _repeat_budget,
                            )
                            messages.append(Message(
                                role="tool",
                                content=_json.dumps({
                                    "notice": (
                                        f"Call blocked: you already called {tc.name} "
                                        f"{_seen_n} time(s) and its results are in the "
                                        "messages above. Do not call tools again — "
                                        "produce your final answer now in the exact "
                                        "format your instructions require."
                                    ),
                                }),
                                tool_call_id=tc.id,
                            ))
                            _orch_force_final = True
                            continue
                        _orch_name_counts[tc.name] = _seen_n + 1

                        # Initialise once per tool — contract_action is only
                        # populated below when self._contract is truthy. The
                        # decision-record block at the bottom of the loop
                        # references this even when no contract is wired
                        # (tests, embedded use), so default to "".
                        contract_action = ""
                        _contract_check = None

                        # Per-tool contract enforcement. An MCP tool resolves
                        # to `call_mcp_tool` for its server — before SEC-01
                        # (2026-12-27) it resolved to no action, so every gate
                        # below skipped it.
                        if self._contract:
                            contract_action, _integration = self._tool_contract_target(tc.name)
                            if contract_action:
                                check = self._contract.check(contract_action, integration=_integration)
                                if not check.allowed:
                                    log.warning("Contract blocked subagent '%s' tool '%s': %s",
                                                agent_name, tc.name, check.reason)
                                    messages.append(Message(
                                        role="tool",
                                        content=f'{{"error": "Contract blocked: {check.reason}"}}',
                                        tool_call_id=tc.id,
                                    ))
                                    # Decision log — record the block with full context
                                    decisions = getattr(self, "_decisions", None)
                                    if decisions is not None:
                                        try:
                                            await decisions.record(
                                                actor=agent_name,
                                                action_type="tool",
                                                action_target=tc.name,
                                                contract_action=contract_action,
                                                contract_result="blocked",
                                                triggered_by="subagent",
                                                context_skills=list(agent_def.skills or []),
                                                rationale=f"Contract blocked: {check.reason}",
                                            )
                                        except Exception:
                                            pass
                                    continue

                                _contract_check = check

                        # ── trust pre-check (subagent = always autonomous) ──
                        _trust_svc = getattr(self, "_trust_service", None)
                        _orch_trust_result = None
                        if _trust_svc and contract_action:
                            _proactivity = (
                                self._contract.rules.proactivity
                                if self._contract else "advisor"
                            )
                            # Autopilot feeds the same Rule-18 gate (see
                            # automation/autopilot.py) — no second gate.
                            from agntspace.automation.autopilot import (
                                effective_proactivity as _eff_pro,
                            )
                            _proactivity = await _eff_pro(
                                getattr(self, "_autopilot", None), _proactivity,
                            )
                            _orch_trust_result = _trust_svc.check_tool_trust(
                                contract_action, _proactivity, is_autonomous=True,
                                agent_key=agent_name,
                            )
                            if not _orch_trust_result.action_allowed:
                                log.warning(
                                    "Trust blocked subagent '%s' tool '%s': %s",
                                    agent_name, tc.name, _orch_trust_result.reason,
                                )
                                messages.append(Message(
                                    role="tool",
                                    content=f'{{"error": "Trust blocked: {_orch_trust_result.reason}"}}',
                                    tool_call_id=tc.id,
                                ))
                                decisions = getattr(self, "_decisions", None)
                                if decisions is not None:
                                    try:
                                        await decisions.record(
                                            actor=agent_name,
                                            action_type="tool",
                                            action_target=tc.name,
                                            contract_action=contract_action,
                                            contract_result="trust_blocked",
                                            triggered_by="subagent",
                                            context_skills=list(agent_def.skills or []),
                                            rationale=f"Trust blocked: {_orch_trust_result.reason}",
                                            trust_level=_orch_trust_result.effective_level,
                                            trust_domain=_orch_trust_result.domain,
                                        )
                                    except Exception:
                                        pass
                                continue

                        # Evaluate both absolute refusals before consuming approval.
                        # One existing gate covers this attempt: contract first,
                        # trust next, otherwise untrusted-content escalation.
                        # The same reviewed arguments must reach the gate and
                        # the dispatcher, even if an attachment changes on disk.
                        dispatch_input = tc.input
                        if contract_action:
                            _reason = ""
                            _reason_text = ""
                            if _contract_check and _contract_check.requires_confirmation:
                                _reason = "contract_confirm"
                                _reason_text = _contract_check.reason
                            elif _orch_trust_result and _orch_trust_result.requires_confirmation:
                                _reason = "trust_escalation"
                                _reason_text = _orch_trust_result.reason
                            _gated = None
                            if contract_action == "send_email" and tc.input.get("attachments"):
                                from agntspace.integrations.email_outbound import (
                                    prepare_attachment_review,
                                )

                                dispatch_input = dict(tc.input)
                                _gated = await asyncio.to_thread(
                                    prepare_attachment_review, self._tool_executor, dispatch_input,
                                )
                            if _gated is None and _reason:
                                _gate_fn = self._confirmation_gate_fn
                                if callable(_gate_fn):
                                    _gated = _gate_fn(
                                        contract_action, tc.name, dispatch_input,
                                        _reason, _reason_text,
                                    )
                                else:
                                    _gated = {
                                        "error": (
                                            f"Action '{contract_action}' requires user "
                                            "confirmation and no confirmation channel "
                                            "is wired on this dispatch path. The "
                                            "action was NOT performed."
                                        ),
                                        "needs_confirmation": True,
                                        "reason": _reason,
                                    }
                            elif _gated is None:
                                _esc_fn = self._untrusted_escalation_fn
                                if callable(_esc_fn):
                                    _gated = _esc_fn(contract_action, tc.name, dispatch_input)
                            if _gated is not None:
                                if _orch_trust_result:
                                    _gated = {
                                        **_gated,
                                        "trust_level": _orch_trust_result.effective_level,
                                        "trust_domain": _orch_trust_result.domain,
                                    }
                                messages.append(Message(
                                    role="tool", content=_json.dumps(_gated),
                                    tool_call_id=tc.id,
                                ))
                                decisions = getattr(self, "_decisions", None)
                                if decisions is not None:
                                    try:
                                        await decisions.record(
                                            actor=agent_name,
                                            action_type="tool",
                                            action_target=tc.name,
                                            contract_action=contract_action,
                                            # A precheck refusal (an MCP tool
                                            # the client refuses) asks nothing.
                                            contract_result=(
                                                "needs_confirmation"
                                                if _gated.get("needs_confirmation") else "blocked"
                                            ),
                                            triggered_by="subagent",
                                            context_skills=list(agent_def.skills or []),
                                            rationale=str(_gated.get("error", ""))[:300],
                                        )
                                    except Exception:
                                        pass
                                continue

                        # Fix 2 + 6: time the dispatch. Resolution is the ONE
                        # shared dispatcher the main agent uses (MCP > async
                        # handler > sync handler / executor in a worker
                        # thread). This loop used to call sync handlers on the
                        # event loop, where a handler bridging to async via
                        # ``_run_async`` blocked the loop for 30 s and came
                        # back as {"error": ""} (2026-10-28, memo-writer).
                        import time as _orch_time

                        from agntspace.agent.tool_dispatch import run_tool
                        _tool_started = _orch_time.perf_counter()

                        def _on_crash(name: str, inp: dict, exc: BaseException, branch: str) -> None:
                            _orch_log_tool_crash(self, agent_name, name, inp, exc, branch)

                        result = await run_tool(
                            tc.name, dispatch_input,
                            registry=self._registry,
                            tool_executor=self._tool_executor,
                            on_crash=_on_crash,
                        )

                        _tool_duration_ms = int((_orch_time.perf_counter() - _tool_started) * 1000)

                        messages.append(Message(
                            role="tool",
                            content=_json.dumps(result),
                            tool_call_id=tc.id,
                        ))

                        # Track outcome for circuit breaker + zero-effect —
                        # one judgement (``tool_call_failed``), the same one
                        # the decision row below records.
                        from agntspace.activity.decisions import note_tool_call, tool_call_failed
                        _orch_round_total += 1
                        if tool_call_failed(result):
                            _orch_round_errors += 1
                            _orch_last_failure = f"{tc.name}: {str(result.get('error') or 'failed')[:200]}"
                        elif isinstance(result, dict):
                            try:
                                note_tool_call()
                            except Exception:
                                pass

                        # Decision log — record subagent tool call WITH outcome (Fix 2)
                        decisions = getattr(self, "_decisions", None)
                        if decisions is not None:
                            try:
                                from agntspace.activity.decisions import classify_tool_result
                                _r_status, _r_err = classify_tool_result(result)
                                _r_details = {
                                    "input_keys": sorted(tc.input.keys()) if isinstance(tc.input, dict) else [],
                                }
                                if isinstance(result, dict):
                                    _r_details["result_keys"] = sorted(result.keys())[:12]
                                    if "error" in result and isinstance(result["error"], str):
                                        _r_details["error_preview"] = result["error"][:240]
                                if _r_status == "ok":
                                    _r_rationale = f"Subagent {agent_name} invoked {tc.name}"
                                else:
                                    _r_rationale = f"Subagent {agent_name} {tc.name} {_r_status} ({_r_err})"
                                await decisions.record(
                                    actor=agent_name,
                                    action_type="tool",
                                    action_target=tc.name,
                                    contract_action=contract_action or "",
                                    contract_result="allowed",
                                    triggered_by="subagent",
                                    context_skills=list(agent_def.skills or []),
                                    rationale=_r_rationale,
                                    details=_r_details,
                                    result_status=_r_status,
                                    duration_ms=_tool_duration_ms,
                                    error_type=_r_err,
                                )
                            except Exception:
                                log.debug("Subagent decision record failed for %s", tc.name, exc_info=True)

                    _orch_round_error_counts.append(_orch_round_errors)
                    _orch_round_total_counts.append(_orch_round_total)
                    _orch_round_errors = 0
                    _orch_round_total = 0

                    # Fix 5: error-fatigue circuit breaker for subagent loop.
                    # Same threshold semantics as agent.chat() — break out
                    # when error rate over the sliding window exceeds threshold.
                    # Subagent doesn't run a "recovery summary" via LLM (the
                    # caller — workflow / chat tool / invoke_skill — owns
                    # recovery semantics), but we DO break the loop and
                    # record the trip so the caller sees it.
                    if _orch_cb is not None:
                        _min_rounds = int(_orch_cb.get("min_rounds_before_break", 2))
                        _threshold = float(_orch_cb.get("error_rate_threshold", 0.6))
                        _window = int(_orch_cb.get("window_size_rounds", 2))
                        if (
                            len(_orch_round_error_counts) >= _min_rounds
                            and _threshold > 0.0
                        ):
                            _win_e = sum(_orch_round_error_counts[-_window:])
                            _win_t = sum(_orch_round_total_counts[-_window:])
                            if _win_t > 0 and (_win_e / _win_t) >= _threshold:
                                log.warning(
                                    "Subagent '%s' circuit breaker fired: %.2f error rate (%d/%d)",
                                    agent_name, _win_e / _win_t, _win_e, _win_t,
                                )
                                _activity = getattr(self, "_activity", None)
                                if _activity is not None and hasattr(_activity, "log"):
                                    try:
                                        _activity.log(
                                            "llm", "subagent_circuit_broken",
                                            (
                                                f"Subagent {agent_name} circuit broke: "
                                                f"{_win_e}/{_win_t} tool errors in window"
                                            ),
                                            {
                                                "agent": agent_name,
                                                "tools_attempted": list(_orch_tools_attempted),
                                                "error_rate": round(_win_e / _win_t, 3),
                                            },
                                            importance="high",
                                        )
                                    except Exception:
                                        pass
                                # Return the last response marked
                                # ``stop_reason="circuit_broken"`` so the
                                # caller can tell a stopped run from a
                                # finished one (invoke_skill raises
                                # SkillAborted on it). The sentence states
                                # the rule that fired — a failure RATE over
                                # the window, not a run of consecutive
                                # errors — and the failure that tipped it.
                                response.stop_reason = "circuit_broken"
                                response.stop_detail = (
                                    f"Subagent {agent_name} stopped: {_win_e} of its last "
                                    f"{_win_t} tool calls failed. Last failure: {_orch_last_failure}."
                                )
                                response.content = response.content or f"⚠ {response.stop_detail}"
                                return response

                    # Guard A trip: a repeated-beyond-budget call was
                    # skipped this round. Stop offering the model more
                    # rounds — it has demonstrated it won't settle. Fall
                    # through to Guard B's forced final answer.
                    if _orch_force_final:
                        break
                    continue

                # No tool calls — final response. Guard B precondition: a
                # BLANK final after real tool activity must NOT be returned
                # to the caller as-is (the news engine parses '' as
                # malformed). Fall through to the forced-final recovery.
                if (response.content or "").strip() or not _orch_tools_attempted:
                    return response
                _orch_blank_final = True
                break

            # Fix 1: exhausted rounds — emit a high-importance event so the
            # caller can see the subagent never settled. We still return the
            # last response (caller decides what to do with it) but the
            # event ensures it's not silent. Gated on NOT being a Guard A/B
            # early break — those paths didn't exhaust the rounds and get
            # their own log lines; firing "exhausted max_rounds" for them
            # would be a lie in the activity feed.
            if _orch_tools_attempted and not (_orch_blank_final or _orch_force_final):
                _activity = getattr(self, "_activity", None)
                if _activity is not None and hasattr(_activity, "log"):
                    try:
                        _activity.log(
                            "llm", "subagent_round_exhausted",
                            (
                                f"Subagent {agent_name} exhausted {max_rounds} rounds "
                                f"with {len(_orch_tools_attempted)} tool calls — "
                                f"never produced a 'no tool calls' response"
                            ),
                            {
                                "agent": agent_name,
                                "tools_attempted": list(_orch_tools_attempted),
                            },
                            importance="high",
                        )
                    except Exception:
                        pass

            # Guard B: forced final answer. The loop exited (forced break,
            # blank final, exhausted rounds, or invalid-tool break) with
            # tool activity but NO final text. Fire ONE tools-free
            # completion — with no tools offered, the model cannot emit
            # tool-call JSON and must produce text (qwen2.5:14b reliably
            # emits the skill's required format once it can't escape into
            # tool-calling). Fails open: if this call also fails or comes
            # back blank, return the original response unchanged so the
            # caller's existing malformed-handling still applies.
            if _orch_tools_attempted and not (response.content or "").strip():
                _directive = str(_orch_sl.get("force_final_directive") or "").strip() or (
                    # arch:deterministic — fallback directive when YAML knob missing
                    "Produce your FINAL ANSWER to the original task now, using the "
                    "tool results above. Reply with plain text only — do NOT call "
                    "any tools. Follow the exact response format your instructions "
                    "specify."
                )
                try:
                    _ff_max = int(_orch_sl.get("force_final_max_tokens", 600))
                except (TypeError, ValueError):
                    _ff_max = 600  # arch:deterministic — fallback when YAML knob malformed
                # The YAML value is a FLOOR. A reasoning model spends its
                # thinking from the same ceiling, so a flat 600 came back
                # with no text at all (LLM Ops routine, 2026-12-12: 374 + 600
                # output tokens, "done (0 chars)"). This call is one more tool
                # round, so it gets at least the tool-round ceiling.
                _ff_max = max(_ff_max, self._tool_round_max_tokens(resolved_model))
                try:
                    _final = await self._llm.complete(
                        messages=messages + [Message(role="user", content=_directive)],
                        system=system,
                        max_tokens=max(64, _ff_max),
                        model=resolved_model,
                    )
                    await self._record_cost(_final, resolved_model, agent_name)
                    if (_final.content or "").strip():
                        log.info(
                            "Subagent '%s' forced-final answer recovered %d chars after blank tool-loop exit",
                            agent_name, len(_final.content or ""),
                        )
                        return _final
                except Exception:
                    log.debug(
                        "Subagent '%s' forced-final completion failed — returning original response",
                        agent_name, exc_info=True,
                    )
            return response

        # Fallback: plain text completion (no tools available). Same output
        # ceiling as a tool round: a reasoning model thinks from it too.
        plain = await self._llm.complete(
            messages=messages,
            system=system,
            max_tokens=self._tool_round_max_tokens(resolved_model),
            model=resolved_model,
        )
        await self._record_cost(plain, resolved_model, agent_name)
        return plain

    async def _record_cost(self, response: object, model: str | None, agent_name: str) -> None:
        """One subagent LLM call in the cost log, as ``Agent._record_cost`` does
        for the main agent's. The caller comes from the current correlation id
        (a routine run's is ``cron-<job>``), so spend is attributed to the work
        that caused it. Never raises: accounting must not fail the work."""
        tracker = self._cost_tracker
        if tracker is None or response is None:
            return
        try:
            from agntspace.activity.decisions import current_goal_id

            await tracker.record(
                model=model or getattr(response, "model", "") or getattr(self._llm, "model_name", "") or "unknown",
                input_tokens=int(getattr(response, "input_tokens", 0) or 0),
                output_tokens=int(getattr(response, "output_tokens", 0) or 0),
                action=f"subagent:{agent_name}",
                cache_read_tokens=int(getattr(response, "cache_read_tokens", 0) or 0),
                cache_write_tokens=int(getattr(response, "cache_write_tokens", 0) or 0),
                provider_cost=getattr(response, "provider_cost", None),
                goal_id=current_goal_id() or None,
            )
        except Exception:
            log.debug("subagent cost record failed for %s", agent_name, exc_info=True)

    async def dispatch_parallel(
        self,
        dispatches: list[tuple[str, str]],
        context: str = "",
    ) -> list[SubagentResult]:
        """Dispatch tasks to multiple subagents concurrently.

        Args:
            dispatches: list of (agent_name, task) tuples.
            context: shared context for all subagents.
        """
        import asyncio

        tasks = [
            self.dispatch(agent_name, task, context)
            for agent_name, task in dispatches
        ]
        return list(await asyncio.gather(*tasks))

    def select_agent(self, task_description: str) -> str | None:
        """Select the best subagent for a task based on role matching."""
        lower = task_description.lower()
        scores: dict[str, int] = {}

        for key, agent_def in self.agents.items():
            if agent_def.status != "active":
                continue
            score = 0
            role_words = agent_def.role.lower().split()
            for word in role_words:
                if word in lower:
                    score += 2
            cap_words = agent_def.capabilities.lower().split()
            for word in cap_words:
                if len(word) > 3 and word in lower:
                    score += 1
            if score > 0:
                scores[key] = score

        if not scores:
            return None
        return max(scores, key=lambda k: scores[k])

    def get_active_dispatches(self) -> dict[str, str]:
        """Get all currently active work: dispatches + background tasks."""
        merged = dict(self._active_tasks)
        merged.update(self._active_dispatches)  # dispatches take priority
        return merged

    @contextlib.contextmanager
    def track_activity(self, agent_key: str, task: str):
        """Context manager to track background activity (non-dispatch work).

        Makes background tasks (daily cycle, channel messages, etc.)
        visible in the constellation and workflow views.
        """
        self._active_tasks[agent_key] = task
        try:
            yield
        finally:
            self._active_tasks.pop(agent_key, None)

    @contextlib.asynccontextmanager
    async def track_activity_async(self, agent_key: str, task: str):
        """Async context manager to track background activity."""
        self._active_tasks[agent_key] = task
        # Record background activity as a pulse
        if self._heartbeat and hasattr(self._heartbeat, "record_pulse"):
            try:
                await self._heartbeat.record_pulse(
                    "dispatch", details=f"{agent_key}: {task[:120]}"
                )
            except Exception:
                pass
        try:
            yield
        finally:
            self._active_tasks.pop(agent_key, None)

    async def log_background_task(
        self,
        agent_key: str,
        task: str,
        context: str = "",
        content: str = "",
        input_tokens: int = 0,
        output_tokens: int = 0,
        started_at: str = "",
        duration_ms: int = 0,
    ) -> None:
        """Log a background task to dispatch_log for timeline visibility."""
        if not self._db:
            return
        agent_def = self._agents.get(agent_key)
        agent_name = agent_def.name if agent_def else agent_key
        await self._log_dispatch(
            agent_key=agent_key,
            agent_name=agent_name,
            task=task,
            context=context,
            content=content[:500] if content else "",
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            started_at=started_at or datetime.now(UTC).isoformat(),
            duration_ms=duration_ms,
        )

    async def init_dispatch_log_schema(self) -> None:
        """Create the dispatch_log table + indexes on ``self._db``.

        As of 2026-05-05 (Stage B.2 round 4), dispatch_log lives on
        audit.db, not agntspace.db. The orchestrator owns the schema
        locally so the table exists on whatever DB connection the caller
        wires in. Idempotent — CREATE TABLE IF NOT EXISTS.

        Mirrors the canonical schema previously in
        infra/database.py:_SCHEMA, including the goal_id column that
        was previously added via ALTER TABLE migration. New audit.db
        installs get goal_id from day one; legacy agntspace.db rows
        already had it via the ALTER, so the column-intersection
        migration helper preserves it.
        """
        if not self._db:
            return
        try:
            await self._db.executescript("""
                CREATE TABLE IF NOT EXISTS dispatch_log (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    agent_key TEXT NOT NULL,
                    agent_name TEXT NOT NULL,
                    task TEXT NOT NULL,
                    context TEXT DEFAULT '',
                    project TEXT DEFAULT '',
                    status TEXT NOT NULL DEFAULT 'running',
                    content TEXT DEFAULT '',
                    input_tokens INTEGER DEFAULT 0,
                    output_tokens INTEGER DEFAULT 0,
                    started_at TEXT NOT NULL,
                    completed_at TEXT DEFAULT '',
                    duration_ms INTEGER DEFAULT 0,
                    goal_id TEXT DEFAULT ''
                );
                CREATE INDEX IF NOT EXISTS idx_dispatch_agent
                    ON dispatch_log(agent_key, started_at);
                CREATE INDEX IF NOT EXISTS idx_dispatch_goal
                    ON dispatch_log(goal_id);
            """)
            await self._db.commit()
            # B5: who dispatched (the acting agent) — a row with '' predates it.
            try:
                await self._db.execute("ALTER TABLE dispatch_log ADD COLUMN caller_key TEXT NOT NULL DEFAULT ''")
                await self._db.commit()
            except Exception:
                pass
        except Exception:
            log.warning("init_dispatch_log_schema failed", exc_info=True)

    async def get_dispatch_log(
        self, limit: int = 50, agent_key: str | None = None,
        goal_id: str | None = None,
    ) -> list[dict]:
        """Get recent dispatch history, optionally filtered by agent or goal."""
        if not self._db:
            return []
        query = "SELECT * FROM dispatch_log"
        clauses, params = self._build_dispatch_log_filter(agent_key, goal_id)
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        query += " ORDER BY started_at DESC LIMIT ?"
        params.append(limit)
        async with self._db.execute(query, params) as cursor:
            rows = await cursor.fetchall()
        return [dict(r) for r in rows]

    async def count_dispatch_log(
        self, agent_key: str | None = None, goal_id: str | None = None,
    ) -> int:
        """True total count for the same filter as ``get_dispatch_log``,
        independent of the LIMIT slice. Powers Rule 20 ``has_more`` on
        the /agents dispatch timeline.
        """
        if not self._db:
            return 0
        query = "SELECT COUNT(*) FROM dispatch_log"
        clauses, params = self._build_dispatch_log_filter(agent_key, goal_id)
        if clauses:
            query += " WHERE " + " AND ".join(clauses)
        async with self._db.execute(query, params) as cursor:
            row = await cursor.fetchone()
        return int(row[0]) if row else 0

    @staticmethod
    def _build_dispatch_log_filter(
        agent_key: str | None, goal_id: str | None,
    ) -> tuple[list[str], list]:
        """Pure helper — keeps list + count in lockstep so a future filter
        change never lands on one side without the other."""
        clauses: list[str] = []
        params: list = []
        if agent_key:
            clauses.append("agent_key = ?")
            params.append(agent_key)
        if goal_id:
            clauses.append("goal_id = ?")
            params.append(goal_id)
        return clauses, params

    async def get_agent_stats(self) -> list[dict]:
        """Get per-agent dispatch statistics."""
        if not self._db:
            return []
        query = """
            SELECT agent_key, agent_name,
                   COUNT(*) as total_dispatches,
                   SUM(input_tokens) as total_input_tokens,
                   SUM(output_tokens) as total_output_tokens,
                   AVG(duration_ms) as avg_duration_ms,
                   MAX(started_at) as last_dispatch
            FROM dispatch_log
            WHERE status = 'completed'
            GROUP BY agent_key
        """
        async with self._db.execute(query) as cursor:
            rows = await cursor.fetchall()
        return [dict(r) for r in rows]

    async def _log_dispatch(
        self,
        agent_key: str,
        agent_name: str,
        task: str,
        context: str,
        content: str,
        input_tokens: int,
        output_tokens: int,
        started_at: str,
        duration_ms: int,
        status: str = "completed",
    ) -> None:
        """Log a finished dispatch to the database.

        ``status`` is ``completed`` or ``failed`` (G5, 2026-07-20 — the
        INSERT used to hardcode 'completed' and a raise skipped logging
        entirely, so 4,787 rows showed 100% success while skill_invoke
        recorded 166 failures: a Rule 20 lie in the dispatch record).
        """
        if not self._db:
            return

        # Auto-inherit goal_id from contextvar (set by _wq_pursue_goal)
        goal_id = ""
        try:
            from agntspace.activity.decisions import current_goal_id
            goal_id = current_goal_id() or ""
        except Exception:
            pass

        # B5: the caller — the acting agent at log time (the callee's scope has
        # exited by the time a dispatch is logged).
        from agntspace.agent.current_agent import MAIN_AGENT_KEY, current_agent_key

        caller_key = current_agent_key() or MAIN_AGENT_KEY
        try:
            await self._db.execute(
                """INSERT INTO dispatch_log
                   (agent_key, agent_name, task, context, status, content,
                    input_tokens, output_tokens, started_at, completed_at, duration_ms,
                    goal_id, caller_key)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    agent_key, agent_name, task, context, status, content,
                    input_tokens, output_tokens, started_at,
                    datetime.now(UTC).isoformat(), duration_ms,
                    goal_id, caller_key,
                ),
            )
            await self._db.commit()
        except Exception:
            log.warning("Failed to log dispatch", exc_info=True)

    def _build_subagent_prompt(
        self,
        agent_key: str,
        agent_def: SubagentDef,
        context: str,
        task: str = "",
        *,
        skill_scope: str | None = None,
        direct_to_human: bool = False,
    ) -> str:
        """Build a role-scoped system prompt for a subagent.

        ``direct_to_human`` (A1, 2026-09-02): the bot-thread variant — the
        specialist is talking to the user in its own chat thread, so the
        "output goes to the main agent" rule is replaced, not appended.

        Injects:
        1. Tool permissions (auto-inferred from access + skills)
        2. The full body of each assigned skill (optionally re-ordered
           and/or truncated by semantic relevance to ``task``, when the
           ``_meta/skill-retrieval`` skill is enabled)
        3. The contract rules — subagents inherit the main agent's contract

        Semantic skill retrieval (2026-04-24, Voyager-inspired):
        When ``task`` is non-empty AND a SkillLoader with an embedder is
        wired AND ``skill-retrieval.enabled: true`` in YAML, assigned
        skills are re-ordered by cosine similarity of their descriptors
        to ``task`` and optionally truncated to ``top_k``. Tool-grants
        are computed from ALL ``agent_def.skills`` regardless of filter
        state (see ``get_allowed_tools``) — filtering the prompt never
        filters the tool set. When ``skill_scope`` is set (invoke_skill
        path) and ``bypass_skill_scope: true`` (default), the filter is
        skipped to preserve the caller's explicit narrowing.
        """
        # Compute effective tools for this subagent
        allowed = self.get_allowed_tools(agent_key)

        parts = [
            f"# Role: {agent_def.name}",
            f"You are the {agent_def.name}, a {agent_def.role}.",
            "",
            f"## Personality\n{agent_def.personality}",
            f"## Capabilities\n{agent_def.capabilities}",
            f"## Boundaries\n{agent_def.boundaries}",
            "",
            "## Rules",
            (
                "- You are talking DIRECTLY with the user in your own chat thread — "
                "answer them, in their language; nothing goes through the main agent."
                if direct_to_human else
                "- All output goes to the main agent, not directly to the human."
            ),
            *(["- When a request is outside your job, say so and suggest the user ask the "
               "main agent (mention @main) — never pretend to have done it."] if direct_to_human else []),
            "- Stay within your defined capabilities and boundaries.",
            f"- Access level: {agent_def.access}.",
        ]
        # Tool permissions — explicit about what this subagent can and cannot do
        if allowed:
            parts.extend([
                "",
                "## Permitted Tools",
                f"You may ONLY reference or request these tools: {', '.join(sorted(allowed))}",
                "Do NOT suggest or attempt any action that requires a tool not in this list.",
            ])
        else:
            parts.extend([
                "",
                "## Tool Restrictions",
                "You have NO tool access. Provide analysis, recommendations, and text only.",
            ])
        # Contract rules — subagents are bound by the same contract as the main agent
        contract_text = self._get_contract_rules_text()
        if contract_text:
            parts.extend(["", "## Contract (BINDING — inherited from main agent)", ""])
            parts.append(contract_text)
        # Inject assigned skill bodies — optionally re-ordered and/or
        # truncated by semantic relevance to ``task`` when the
        # ``_meta/skill-retrieval`` skill is enabled in its YAML.
        if agent_def.skills and self._skill_loader:
            ordered_skill_names = self._resolve_skill_injection_order(
                agent_def.skills, task, skill_scope,
            )
            skill_sections = []
            skill_bytes_total = 0
            for skill_name in ordered_skill_names:
                skill = self._skill_loader.get_skill(skill_name)
                if skill and skill.body.strip():
                    section = f"### {skill.title} ({skill.name})\n{skill.body.strip()}"
                    if skill.reference_manifest is not None or skill.reference_errors:
                        section += self._skill_loader.get_reference_report(skill)["rendered"]
                    skill_sections.append(section)
                    skill_bytes_total += len(section)
            if skill_sections:
                parts.extend(["", "## Skills", ""])
                parts.append("\n\n".join(skill_sections))

            # P1.1 telemetry (2026-05-08): per-dispatch skill-retrieval
            # log line. Single INFO emit so the user can verify the perf
            # claim in ``agntspace.log`` without enabling DEBUG.
            #
            # Emitted only when retrieval is active AND the assigned-skill
            # count differs from the injected count OR ordering changed —
            # i.e. there's something meaningful to report. When the legacy
            # path runs (config disabled, no embedder, skill_scope bypass),
            # we stay silent to avoid log noise.
            self._maybe_log_retrieval_telemetry(
                agent_key=agent_key,
                agent_name=agent_def.name,
                assigned=list(agent_def.skills),
                ordered=ordered_skill_names,
                skill_bytes=skill_bytes_total,
                task=task,
                skill_scope=skill_scope,
            )
        if context:
            parts.extend(["", f"## Context\n{context}"])
        # The time, last, so everything above stays a stable prefix — the
        # same line the chat prompt ends with. Without it a specialist asked
        # for a dated document invents the date (2026-10-28: memo-writer on a
        # local model dated its memo 2023-11-28).
        from agntspace.infra.timezone import now_local
        parts.extend(["", f"Current time: {now_local().strftime('%A, %Y-%m-%d %H:%M %Z')}"])
        return "\n".join(parts)

    def _resolve_skill_injection_order(
        self,
        assigned_skills: list[str],
        task: str,
        skill_scope: str | None,
    ) -> list[str]:
        """Decide which assigned skills (and in what order) get injected.

        Returns a list of skill names to inject into the subagent's
        system prompt. When semantic retrieval is disabled, the task is
        empty, the embedder is missing, or ``skill_scope`` is set and
        ``bypass_skill_scope`` is on, the input list is returned
        unchanged — legacy behavior.

        Tool-grants are computed independently in ``get_allowed_tools``
        from the FULL ``agent_def.skills`` list, so this filter never
        narrows the permitted tool set. See
        ``_meta/skill-retrieval/SKILL.md`` for the full invariant list.

        Fail-open: any error or missing config falls through to the
        legacy order so a broken retrieval layer can't break dispatch.
        """
        if not assigned_skills:
            return []
        if not self._skill_loader:
            return list(assigned_skills)

        cfg = self._load_skill_retrieval_config()
        if not cfg.get("enabled", False):
            return list(assigned_skills)

        # When invoke_skill narrowed dispatch to a single skill, skip
        # semantic re-ordering unless the user explicitly disabled the
        # bypass. The caller already knows which skill matters.
        if skill_scope and cfg.get("bypass_skill_scope", True):
            return list(assigned_skills)

        if not task or not task.strip():
            return list(assigned_skills)

        top_k = int(cfg.get("top_k", 0) or 0)
        min_score = float(cfg.get("min_score", 0.0) or 0.0)

        # Ask SkillLoader for a cosine-ranked list scoped to the
        # assigned skills. top_k=0 means "return all matches" — the
        # matcher already caps at the assigned-skills length.
        try:
            effective_top_k = top_k if top_k > 0 else len(assigned_skills)
            matches = self._skill_loader.find_matching_skills(
                task_text=task,
                top_k=effective_top_k,
                scope=list(assigned_skills),
                min_score=min_score,
            )
        except Exception:
            log.debug(
                "skill-retrieval: find_matching_skills raised — falling back to legacy order",
                exc_info=True,
            )
            return list(assigned_skills)

        if not matches:
            # Fail-open: no embedder, no matches, or all skills below
            # min_score. Preserve legacy behavior.
            return list(assigned_skills)

        ranked = [name for name, _score in matches]

        if top_k <= 0:
            # No truncation — append any assigned skills that weren't
            # ranked (e.g. had no embedding because descriptor was empty)
            # at the end so nothing disappears from the prompt.
            seen = set(ranked)
            tail = [s for s in assigned_skills if s not in seen]
            return ranked + tail

        # Truncation mode: return only the top_k ranked names.
        return ranked[:top_k]

    def _load_skill_retrieval_config(self) -> dict:
        """Load ``_meta/skill-retrieval`` config. Returns {} on any error."""
        if not self._skill_loader:
            return {}
        try:
            cfg = self._skill_loader.get_skill_config("skill-retrieval", "retrieval")
        except Exception:
            return {}
        return cfg if isinstance(cfg, dict) else {}

    def _maybe_log_retrieval_telemetry(
        self,
        *,
        agent_key: str,
        agent_name: str,
        assigned: list[str],
        ordered: list[str],
        skill_bytes: int,
        task: str,
        skill_scope: str | None,
    ) -> None:
        """Emit one consolidated INFO log line per active retrieval dispatch.

        P1.1 (2026-05-08) — proves the perf claim from
        ``plan-performance-roadmap.md`` is firing in production. The user
        greps ``agntspace.log`` for ``skill-retrieval``  to confirm.

        Stays silent when retrieval is disabled / bypassed / no-op so
        legacy-path dispatches don't spam logs. Never raises — telemetry
        MUST NOT break dispatch.
        """
        try:
            cfg = self._load_skill_retrieval_config()
            if not cfg.get("enabled", False):
                return
            # No-task or skill_scope-bypass paths run the legacy unordered
            # injection. Don't emit telemetry — there's nothing to report.
            if not task or not task.strip():
                return
            if skill_scope and cfg.get("bypass_skill_scope", True):
                return

            top_k = int(cfg.get("top_k", 0) or 0)
            mode = "truncate" if top_k > 0 and len(ordered) < len(assigned) else "reorder"
            top_skill = ordered[0] if ordered else ""
            log.info(
                "skill-retrieval: agent=%s assigned=%d injected=%d bytes=%d top=%s mode=%s",
                agent_key,
                len(assigned),
                len(ordered),
                skill_bytes,
                top_skill,
                mode,
            )
        except Exception:
            # Telemetry is best-effort. A broken log call must never affect
            # dispatch outcomes.
            log.debug("skill-retrieval telemetry emit failed", exc_info=True)

    def _get_contract_rules_text(self) -> str:
        """Build a human-readable summary of contract rules for subagent prompts."""
        if not self._contract:
            return ""
        rules = self._contract.rules
        lines = [
            f"Default policy: {rules.default}-deny (actions not listed below are forbidden).",
            "",
        ]
        if rules.block:
            lines.append("**Blocked actions** (NEVER do these):")
            for a in sorted(rules.block):
                lines.append(f"- {a}")
            lines.append("")
        if rules.confirm:
            lines.append("**Requires user confirmation** (do NOT proceed without approval):")
            for a in sorted(rules.confirm):
                lines.append(f"- {a}")
            lines.append("")
        if rules.allow:
            lines.append("**Allowed actions:**")
            for a in sorted(rules.allow):
                lines.append(f"- {a}")
            lines.append("")
        if rules.gated_dirs:
            # True since the gate is enforced (2026-11-10): there is no
            # confirmation step; in cloud mode the tools refuse.
            lines.append(
                "**Gated directories** (withheld from cloud models: in cloud privacy mode a tool "
                "that reads one refuses, and you say so instead of guessing):"
            )
            for d in rules.gated_dirs:
                lines.append(f"- {d}/")
            lines.append("")
        lines.append(f"Proactivity level: {rules.proactivity}")
        lines.append(f"Privacy mode: {rules.privacy_mode}")
        return "\n".join(lines)

    @staticmethod
    def _extract_section(content: str, heading: str) -> str:
        """Extract content under a markdown heading."""
        import re

        pattern = rf"## {re.escape(heading)}\s*\n(.*?)(?=\n## |\Z)"
        match = re.search(pattern, content, re.DOTALL)
        return match.group(1).strip() if match else ""

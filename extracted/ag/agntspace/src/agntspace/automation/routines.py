"""Routines that run as an agent (bots A3, 2026-09-02).

A routine is a cron job with ``action="routine_run"`` whose ``action_args``
name the bot (``agent_key``), the task, a label and the job name. On every
tick the ``RoutineRunner``:

1. resolves the bot (an unknown or inactive bot is a FAILED run that says so
   in the routine's thread — never a silent skip);
2. passes the budget gate (over budget = ``awaiting_user`` with the cause,
   Rule 26 — the critic's item: routines used to be the one path the budget
   lever could not reach);
3. binds the routine's own thread (``routine-<job>``, bound to the bot so it
   sits in the sidebar's Agents group) as the ACTIVE conversation, so a
   confirm-tier tool inside the run asks there through the A2 machinery
   (needs-you push, phone buttons, follow-up turn) instead of being refused
   as autonomous;
4. dispatches the bot inside ``scoped_operation`` (one correlation chain,
   ``routine_run_started/completed/failed`` events, a decision row);
5. posts the reply into the thread with ``provenance.kind = routine`` and
   nudges any open socket; if an ask is still pending the run parks as
   ``awaiting_user`` (the approval's follow-up turn IS the resume).

The cron engine reads the returned ``{cron_status, summary}`` for its
history row and delivers ``summary`` per the job's ``deliver_to`` (a channel
or a webhook — implemented in the engine since A3; before that only
``observations`` was honoured).
"""

from __future__ import annotations

import json
import logging
from hashlib import sha256
from typing import Any

from agntspace.automation.routine_notify import ALWAYS, ON_FINDING, read_verdict

log = logging.getLogger(__name__)

ACTION = "routine_run"
JOB_PREFIX = "rt"
BLUEPRINT = "bot-routine"

_STATUS_SUCCESS = "success"
# A routine's "week" is the last 7 days, rolling: what a weekly cap and the
# week's cost count. arch:deterministic — the user's unit, not a tuning knob.
WEEK_DAYS = 7
_STATUS_ERROR = "error"
_STATUS_AWAITING = "awaiting_user"


def validate_schedule(schedule: str) -> str:
    """'' when the cron engine accepts ``schedule``, else a one-line reason.
    The engine's own parser is the authority (croniter or 'every Nh/Nm');
    a bad expression used to surface as a 500 from deep inside add_job."""
    from datetime import UTC, datetime

    from agntspace.automation.cron import CronScheduler

    text = (schedule or "").strip()
    if not text:
        return "schedule is required"
    try:
        CronScheduler._compute_next_run(text, datetime.now(UTC).isoformat())
    except Exception as exc:  # croniter raises its own class; the message is the reason
        return f"{text!r} is not a valid schedule (cron expression or 'every 2h'): {exc}"
    return ""


def routine_conversation_id(job_name: str) -> str:
    """The thread a routine posts into — stable per routine."""
    return f"routine-{job_name}"


def is_routine_job(job: dict[str, Any]) -> bool:
    return str(job.get("action") or "") == ACTION


def _args(job: dict[str, Any]) -> dict[str, Any]:
    raw = job.get("action_args")
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str) and raw.strip():
        try:
            parsed = json.loads(raw)
            return parsed if isinstance(parsed, dict) else {}
        except ValueError:
            return {}
    return {}


def routine_view(job: dict[str, Any], orchestrator: Any = None) -> dict[str, Any]:
    """One routine as the UI / CLI / agent see it."""
    args = _args(job)
    agent_key = str(args.get("agent_key") or "")
    agent_name = agent_key
    if orchestrator is not None:
        try:
            agent_def = (orchestrator.agents or {}).get(agent_key)
            if agent_def is not None:
                agent_name = getattr(agent_def, "name", agent_key) or agent_key
        except Exception:
            pass
    name = str(job.get("name") or "")
    task = str(args.get("task") or args.get("prompt") or "")
    return {
        "name": name,
        "label": str(args.get("label") or "") or task[:60],
        "agent_key": agent_key,
        "agent_name": agent_name,
        "task": task,
        "schedule": str(job.get("schedule") or ""),
        "enabled": bool(job.get("enabled", True)),
        "last_run": job.get("last_run"),
        "next_run": job.get("next_run"),
        "last_result": job.get("last_result"),
        "deliver_to": str(job.get("deliver_to") or "observations"),
        # Passive (on_finding) or active (always); a routine made before modes existed posts every run.
        "notify": str(args.get("notify") or ALWAYS),
        # Dollars of LLM spend allowed in the last 7 days; 0 = no cap.
        "cap_week_usd": cap_value(args.get("cap_week_usd")),
        # Native is deliberately the compatibility/default path. Subscription
        # mode is an explicit per-routine opt-in and never changes old jobs.
        "execution_mode": str(args.get("execution_mode") or "native"),
        "target_id": str(args.get("target_id") or ""),
        "selection_mode": str(args.get("selection_mode") or "manual"),
        "project_id": str(args.get("project_id") or "general"),
        "share_project_memory": bool_value(args.get("share_project_memory", False)),
        "share_chat_memory": bool_value(args.get("share_chat_memory", False)),
        "allow_project_recall": bool_value(args.get("allow_project_recall", False)),
        "conversation_id": routine_conversation_id(name),
    }


def cap_value(value: Any) -> float:
    """A stored weekly cap as dollars; blank, unreadable or negative is no cap (0)."""
    try:
        cap = float(value or 0)
    except (TypeError, ValueError):
        return 0.0
    return cap if cap > 0 else 0.0


def bool_value(value: Any) -> bool:
    """Blueprint action args are rendered as strings; parse them fail-closed."""
    if isinstance(value, bool):
        return value
    return str(value or "").strip().lower() in {"1", "true", "yes", "on"}


def week_start_iso(now: Any = None) -> str:
    from datetime import UTC, datetime, timedelta

    return ((now or datetime.now(UTC)) - timedelta(days=WEEK_DAYS)).isoformat()


async def attach_week_costs(items: list[dict[str, Any]], cost_tracker: Any) -> list[dict[str, Any]]:
    """Each routine's spend over the last 7 days, from the cost log (true
    totals: every LLM call its runs made). ``week`` is None when the cost log
    cannot be read: unknown, never shown as zero. One shared read for the
    route, the CLI and the agent's tool."""
    from agntspace.automation.cron import cron_caller

    if not items:
        return items
    costs: dict[str, dict] | None = None
    if cost_tracker is not None:
        try:
            costs = await cost_tracker.get_caller_costs([cron_caller(r["name"]) for r in items], week_start_iso())
        except Exception:
            log.debug("routine week costs unavailable", exc_info=True)
            costs = None
    for item in items:
        item["week"] = ({**costs[cron_caller(item["name"])], "days": WEEK_DAYS} if costs is not None else None)
    return items


async def routines_with_costs(cron: Any, orchestrator: Any, cost_tracker: Any, *, by_cost: bool = False) -> list[dict[str, Any]]:
    """Every routine with its last 7 days' spend; most expensive first when
    ``by_cost`` (a routine whose cost is unknown sorts last)."""
    items = await attach_week_costs(list_routines(await cron.list_jobs(), orchestrator), cost_tracker)
    if by_cost:
        items.sort(key=lambda r: -(r["week"]["cost_usd"]) if r.get("week") else float("inf"))
    return items


def list_routines(jobs: list[dict[str, Any]], orchestrator: Any = None) -> list[dict[str, Any]]:
    return [routine_view(j, orchestrator) for j in jobs if isinstance(j, dict) and is_routine_job(j)]


def scheduled_job_label(name: str, routine: dict[str, Any] | None = None) -> str:
    """What a scheduled job is called on screen: a routine's own label, else
    the job's name with its separators as spaces ("memory_dream_light" →
    "Memory dream light"). The system map and the routines-today panel both
    read it, so a job has one name wherever the user meets it."""
    label = str((routine or {}).get("label") or "").strip()
    if label:
        return label
    words = " ".join(str(name or "").replace("_", " ").replace("-", " ").split())
    return words[:1].upper() + words[1:] if words else str(name or "")


class _RunProducedNothing(Exception):
    """Raised inside the run's scope when the agent finished without a result:
    its tool loop was stopped early, or it returned no text and is not waiting
    for the user. Raising inside the scope makes the decision row, the
    activity event and the routine history all say "failed"; returning
    normally recorded a success with ``chars: 0`` (LLM Ops, 2026-12-12)."""

    def __init__(self, reason: str, message: str) -> None:
        super().__init__(message)
        self.reason = reason
        self.message = message


class RoutineRunner:
    """The ``routine_run`` cron handler. Stateless; every collaborator is
    injected once at boot."""

    def __init__(
        self,
        *,
        orchestrator: Any,
        memory: Any,
        writer: Any,
        contract: Any,
        decisions: Any,
        activity: Any,
        cost_tracker: Any = None,
        gate: Any = None,
        learning: Any = None,
        handoffs: Any = None,
        notify: Any = None,
        external_launcher: Any = None,
    ) -> None:
        self._orchestrator = orchestrator
        self._memory = memory
        self._writer = writer
        self._contract = contract
        self._decisions = decisions
        self._activity = activity
        self._cost_tracker = cost_tracker
        self._gate = gate
        # B3: a browser handoff opened during the run parks it exactly like
        # an unanswered confirmation — the user has the screen, not the bot.
        self._handoffs = handoffs
        # Rule 27: the user's corrections to this bot's routines ride on
        # every run's task text (automation/routine_learning.py).
        self._learning = learning
        # Passive routines (_meta/routine-notify): a NotifyPolicy, or None when
        # notify.yaml is missing, in which case every run posts.
        self._notify = notify
        # Shared Agent Runs admission/dispatch callable. Keeping this injected
        # makes the routine scheduler an orchestration client, not a second
        # runtime implementation.
        self._external_launcher = external_launcher

    # ── cron entry point ────────────────────────────────────────────────

    async def run(
        self,
        *,
        agent_key: str = "",
        task: str = "",
        label: str = "",
        job_name: str = "",
        conversation_id: str = "",
        notify: str = "",
        cap_week_usd: Any = 0,
        execution_mode: str = "native",
        target_id: str = "",
        selection_mode: str = "manual",
        project_id: str = "general",
        share_project_memory: Any = False,
        share_chat_memory: Any = False,
        allow_project_recall: Any = False,
        _cron_started_at: str = "",
        _cron_correlation_id: str = "",
        _cron_deliver_to: str = "observations",
        **_ignored: Any,
    ) -> dict[str, Any]:
        agent_key = (agent_key or "").strip()
        passive = self._notify is not None and self._notify.mode(notify) == ON_FINDING
        # A routine set to passive while notify.yaml is unreadable posts every run, and says so.
        passive_unavailable = self._notify is None and (notify or "").strip() == ON_FINDING
        task = (task or "").strip()
        name = job_name or f"{JOB_PREFIX}-{agent_key or 'unknown'}"
        title = (label or "").strip() or task[:60] or name
        # A draft's "Try it" posts into the chat thread it came from.
        conv_id = (conversation_id or "").strip() or routine_conversation_id(name)

        agent_def = None
        try:
            agent_def = (self._orchestrator.agents or {}).get(agent_key) if self._orchestrator else None
        except Exception:
            agent_def = None
        if agent_def is None or getattr(agent_def, "status", "active") != "active":
            return await self._fail(
                conv_id, agent_key, name, title, "unknown_bot",
                f"The agent '{agent_key or '?'}' does not exist or is inactive, so this routine "
                "could not run. Edit the routine to point at an active agent, or delete it.",
            )
        if not task:
            return await self._fail(
                conv_id, agent_key, name, title, "empty_task",
                "This routine has no task text, so there is nothing for the agent to do. Edit or delete it.",
            )
        agent_name = getattr(agent_def, "name", agent_key) or agent_key

        await self._ensure_thread(conv_id, agent_key, title)

        if self._cost_tracker is not None:
            try:
                await self._cost_tracker.check_budget_or_raise()
            except Exception as exc:  # BudgetExceededError, or a tracker that cannot answer
                if type(exc).__name__ == "BudgetExceededError":
                    return await self._park(
                        conv_id, agent_key, name, title, "budget_exceeded",
                        f"{agent_name} did not run '{title}': the LLM budget is used up. {exc} "
                        "Raise the budget (Settings → Costs) or wait for the next period; "
                        "the routine runs again on its next schedule.",
                    )
                log.debug("routine %s: budget check unavailable, proceeding", name, exc_info=True)

        cap = cap_value(cap_week_usd)
        if cap and self._cost_tracker is not None and job_name:
            from agntspace.automation.cron import cron_caller

            spent = None
            try:
                week = await self._cost_tracker.get_caller_costs([cron_caller(name)], week_start_iso())
                spent = float(week[cron_caller(name)]["cost_usd"])
            except Exception:
                # The cap cannot be checked: run, and say so in the history.
                log.warning("routine %s: weekly cap could not be checked", name, exc_info=True)
            if spent is not None and spent >= cap:
                return await self._park(
                    conv_id, agent_key, name, title, "routine_cap_reached",
                    f"{agent_name} did not run '{title}': it has spent ${spent:.2f} on LLM calls in the last "
                    f"{WEEK_DAYS} days and its weekly cap is ${cap:.2f}. Raise the cap on the Routines page "
                    f"(or `agntspace routines edit {name} --cap <dollars>`), or wait: older runs leave the "
                    f"{WEEK_DAYS}-day window and it runs again on its next schedule.",
                )

        if (execution_mode or "native").strip().lower() == "subscription":
            return await self._run_subscription(
                agent_key=agent_key,
                agent_name=agent_name,
                task=task,
                title=title,
                name=name,
                conv_id=conv_id,
                target_id=target_id,
                selection_mode=selection_mode,
                project_id=project_id,
                share_project_memory=bool_value(share_project_memory),
                share_chat_memory=bool_value(share_chat_memory),
                allow_project_recall=bool_value(allow_project_recall),
                deliver_to=_cron_deliver_to,
                cron_started_at=_cron_started_at,
                correlation_id=_cron_correlation_id,
            )

        from agntspace.activity.scoped import ScopedOperationRefused, scoped_operation
        from agntspace.agent.agent import bind_active_conversation, reset_active_conversation

        token = bind_active_conversation(conv_id)
        content = ""
        try:
            async with scoped_operation(
                writer=self._writer,
                contract=self._contract,
                decisions=self._decisions,
                activity=self._activity,
                actor=agent_key,
                action_type="routine_run",
                action_target=name,
                reason="routine",
                scope_prefix=f"routine-{agent_key}",
                rationale=f"Routine '{title}' run by {agent_name}",
                caller="cron",
            ) as scope:
                guidance = ""
                if self._learning is not None:
                    try:
                        guidance = await self._learning.guidance(agent_key)
                    except Exception:
                        log.debug("routine learning guidance failed", exc_info=True)
                result = await self._orchestrator.dispatch(
                    agent_name=agent_key,
                    task=self._task_text(task, title, guidance, self._notify.on_finding_instruction if passive else ""),
                    context="",
                )
                content = str(getattr(result, "content", "") or "")
                scope.extra_details["chars"] = len(content)
                scope.extra_details["routine"] = name
                stop_reason = str(getattr(result, "stop_reason", "") or "")
                if stop_reason == "circuit_broken":
                    scope.extra_details["stop_reason"] = stop_reason
                    detail = str(getattr(result, "stop_detail", "") or "").strip()
                    raise _RunProducedNothing(
                        "stopped",
                        f"{agent_name} stopped before finishing '{title}'. "
                        + (detail or "Too many of its tool calls failed.")
                        + " Open the routine's history to see which tools failed, then run it again.",
                    )
                if not content.strip() and not any(self._pending(conv_id)):
                    scope.extra_details["stop_reason"] = "empty_reply"
                    raise _RunProducedNothing(
                        "empty_reply",
                        f"{agent_name} finished '{title}' without writing a result. "
                        "Its tool calls ran, but it returned no text, so nothing was delivered. "
                        "Run it again; if it repeats, give this agent a different model on its page.",
                    )
        except _RunProducedNothing as exc:
            return await self._fail(conv_id, agent_key, name, title, exc.reason, exc.message)
        except ScopedOperationRefused as exc:
            return await self._fail(
                conv_id, agent_key, name, title, "refused",
                f"{agent_name} could not run '{title}': the contract refuses background vault "
                f"writes right now ({exc}). Adjust the contract or run it from the chat.",
            )
        except Exception as exc:
            if type(exc).__name__ == "BudgetExceededError":
                return await self._park(
                    conv_id, agent_key, name, title, "budget_exceeded",
                    f"{agent_name} stopped '{title}': the LLM budget ran out mid-run. {exc}",
                )
            log.exception("routine %s dispatch failed", name)
            return await self._fail(
                conv_id, agent_key, name, title, "dispatch_failed",
                f"{agent_name} could not finish '{title}': {type(exc).__name__}: {exc}",
            )
        finally:
            reset_active_conversation(token)

        awaiting, handoffs = self._pending(conv_id)
        status = _STATUS_AWAITING if (awaiting or handoffs) else _STATUS_SUCCESS
        finding: bool | None = None
        if passive:
            finding, content = read_verdict(content)
        if finding is False and status == _STATUS_SUCCESS:
            # Passive and nothing found: no thread post, no delivery. The run and
            # what the agent checked stay in the routine's history.
            self._log(
                "routine_quiet", f"{agent_name} · {title}: nothing to report",
                {"routine": name, "agent_key": agent_key, "conversation_id": conv_id, "finding": False},
                "low",
            )
            return {
                "cron_status": _STATUS_SUCCESS,
                "summary": f"{agent_name} · {title}: nothing to report\n{content[:1500]}".rstrip(),
                "conversation_id": conv_id,
                "finding": False,
                "deliver": False,
            }
        if content:
            await self._post(conv_id, agent_key, content, name, status)

        if awaiting or handoffs:
            what = [p.contract_action for p in awaiting] + [f"handoff:{h.kind}@{h.host}" for h in handoffs]
            self._log(
                "routine_awaiting_user",
                f"{agent_name} · {title}: waiting for you ({', '.join(what)})",
                {"routine": name, "agent_key": agent_key, "conversation_id": conv_id,
                 "actions": [p.contract_action for p in awaiting],
                 "handoffs": [h.to_dict() for h in handoffs]},
                "high",
            )
            return {
                "cron_status": _STATUS_AWAITING,
                "summary": (f"{agent_name} · {title}: waiting for your approval in the thread" if awaiting
                            else f"{agent_name} · {title}: needs you on the browser screen ({handoffs[0].kind} on {handoffs[0].host})"),
                "conversation_id": conv_id,
            }
        note = ""
        if passive and finding is None:
            note = " [passive routine: the reply had no finding verdict, so it was posted]"
        elif passive_unavailable:
            note = " [passive routine: the routine-notify config is unreadable, so it was posted]"
        details: dict[str, Any] = {"routine": name, "agent_key": agent_key, "conversation_id": conv_id}
        if passive:
            details["finding"] = finding
        self._log(
            "routine_completed", f"{agent_name} · {title}: done ({len(content)} chars){note}",
            details, "medium",
        )
        outcome: dict[str, Any] = {
            "cron_status": _STATUS_SUCCESS,
            "summary": f"{agent_name} · {title}{note}\n{content[:1500]}",
            "conversation_id": conv_id,
        }
        if passive:
            outcome["finding"] = finding
        return outcome

    async def _run_subscription(
        self,
        *,
        agent_key: str,
        agent_name: str,
        task: str,
        title: str,
        name: str,
        conv_id: str,
        target_id: str,
        selection_mode: str,
        project_id: str,
        share_project_memory: bool,
        share_chat_memory: bool,
        allow_project_recall: bool,
        deliver_to: str,
        cron_started_at: str,
        correlation_id: str,
    ) -> dict[str, Any]:
        """Launch one governed, instruction-only Agent Runs attempt.

        The external lifecycle owns entitlement, qualification, isolation,
        account-slot admission, approvals, recovery, attribution and final
        result delivery. The cron row records only the accepted attempt; it
        never waits on or replays vendor work.
        """
        if self._external_launcher is None:
            return await self._park(
                conv_id, agent_key, name, title, "subscription_runtime_unavailable",
                f"{agent_name} did not start '{title}': subscription-agent execution is unavailable in this process.",
            )
        target_id = (target_id or "").strip()
        mode = (selection_mode or "manual").strip().lower()
        if mode not in {"manual", "jev"}:
            return await self._fail(
                conv_id, agent_key, name, title, "invalid_selection_mode",
                f"{agent_name} did not start '{title}': selection mode must be manual or Jev.",
            )
        if not target_id:
            return await self._park(
                conv_id, agent_key, name, title, "subscription_target_required",
                f"{agent_name} did not start '{title}': choose a verified subscription agent in the routine settings.",
            )
        run_key = f"{name}\0{cron_started_at or correlation_id or 'manual'}"
        request_id = f"routine-{sha256(run_key.encode('utf-8')).hexdigest()[:32]}"
        try:
            launched = await self._external_launcher(
                target_id=target_id,
                project_id=(project_id or "general").strip() or "general",
                instruction=self._task_text(task, title),
                request_id=request_id,
                conversation_id=conv_id,
                label=title,
                share_project_memory=share_project_memory,
                share_chat_memory=share_chat_memory,
                allow_project_recall=allow_project_recall,
                selection_mode=mode,
                deliver_to=(deliver_to or "observations").strip() or "observations",
            )
        except Exception as exc:
            detail = getattr(exc, "detail", None)
            if isinstance(detail, dict):
                reason = str(detail.get("code") or "subscription_start_refused")
                explanation = str(detail.get("message") or reason)
            else:
                reason = str(getattr(exc, "reason_code", "") or "subscription_start_refused")
                explanation = str(exc)
            return await self._park(
                conv_id, agent_key, name, title, reason,
                f"{agent_name} did not start '{title}': {explanation}. Reconnect or verify the agent in My models, or choose another ready agent.",
            )
        record = dict(launched.get("execution") or {})
        attempt_id = str(record.get("attempt_id") or "")
        actual_target = str(record.get("metadata", {}).get("actual_target_id") or target_id)
        summary = (
            f"{agent_name} · {title}: subscription agent started"
            f" ({actual_target}; attempt {attempt_id}). The audited result will appear in this thread;"
            " any approval waits for you in Agent Runs."
        )
        self._log(
            "routine_subscription_started", summary,
            {"routine": name, "agent_key": agent_key, "conversation_id": conv_id,
             "attempt_id": attempt_id, "requested_target_id": target_id,
             "actual_target_id": actual_target, "selection_mode": mode,
             "request_id": request_id},
            "medium",
        )
        return {
            "cron_status": _STATUS_SUCCESS,
            "summary": summary,
            "conversation_id": conv_id,
            "attempt_id": attempt_id,
            "requested_target_id": target_id,
            "actual_target_id": actual_target,
            # Result delivery is owned by the Agent Runs outbox, preventing a
            # second channel send of the launch acknowledgement.
            "deliver": False,
        }

    # ── helpers ─────────────────────────────────────────────────────────

    @staticmethod
    def _task_text(task: str, title: str, guidance: str = "", passive: str = "") -> str:
        text = (
            f"[Routine: {title}] {task}\n\n"
            "This is a scheduled routine run; your reply is posted to the routine's thread. "
            "Do the task now with the tools you have. If a part cannot be done, say exactly "
            "what and why — never describe work you did not do."
        )
        if passive:
            text = f"{text}\n\n{passive}"
        if guidance:
            text = f"{text}\n\n{guidance}"
        return text

    async def _ensure_thread(self, conv_id: str, agent_key: str, title: str) -> None:
        if self._memory is None:
            return
        try:
            current = await self._memory.get_conversation_agent(conv_id)
            if current != agent_key:
                await self._memory.set_conversation_agent(conv_id, agent_key)
            if hasattr(self._memory, "update_title"):
                await self._memory.update_title(conv_id, title, source="auto")
        except Exception:
            log.debug("routine thread binding failed for %s", conv_id, exc_info=True)

    async def _post(self, conv_id: str, agent_key: str, content: str, name: str, status: str) -> None:
        if self._memory is None:
            return
        try:
            await self._memory.upsert_assistant_message(
                conv_id, content, streaming=False,
                provenance={"kind": "routine", "agent_key": agent_key, "routine": name, "status": status},
            )
            await self._memory.signal_ws_push(conv_id)
        except Exception:
            log.debug("routine post failed for %s", conv_id, exc_info=True)

    def _pending(self, conv_id: str) -> tuple[list, list]:
        """The approvals and browser handoffs this routine's thread is waiting
        on. A run that ends waiting for the user may have written no text."""
        awaiting: list = []
        handoffs: list = []
        if self._gate is not None:
            try:
                awaiting = list(self._gate.awaiting(conv_id))
            except Exception:
                awaiting = []
        if self._handoffs is not None:
            try:
                handoffs = list(self._handoffs.awaiting(conv_id))
            except Exception:
                handoffs = []
        return awaiting, handoffs

    async def _fail(self, conv_id, agent_key, name, title, reason, message) -> dict[str, Any]:
        await self._ensure_thread(conv_id, agent_key, title)
        await self._post(conv_id, agent_key, message, name, _STATUS_ERROR)
        self._log("routine_failed", f"Routine '{title}' failed: {reason}",
                  {"routine": name, "agent_key": agent_key, "reason": reason, "conversation_id": conv_id}, "high")
        return {"cron_status": _STATUS_ERROR, "summary": message, "reason": reason, "conversation_id": conv_id}

    async def _park(self, conv_id, agent_key, name, title, reason, message) -> dict[str, Any]:
        await self._post(conv_id, agent_key, message, name, _STATUS_AWAITING)
        self._log("routine_awaiting_user", f"Routine '{title}' needs you: {reason}",
                  {"routine": name, "agent_key": agent_key, "reason": reason, "conversation_id": conv_id}, "high")
        return {"cron_status": _STATUS_AWAITING, "summary": message, "reason": reason, "conversation_id": conv_id}

    def _log(self, action: str, summary: str, details: dict, importance: str) -> None:
        if self._activity is None:
            return
        try:
            self._activity.log("automation", action, summary, details, importance=importance)
        except Exception:
            log.debug("routine activity log failed", exc_info=True)


# ── Per-bot routines from agent frontmatter (A3 pass 2) ──────────────────

FRONTMATTER_SOURCE = "frontmatter"


def frontmatter_job_name(agent_key: str, routine_name: str) -> str:
    from agntspace.text.slug import ascii_slug

    return f"{JOB_PREFIX}-{agent_key}-{ascii_slug(routine_name, max_len=40, empty_fallback='routine')}"


async def sync_agent_routines(orchestrator: Any, cron: Any, *, agent_keys: list[str] | None = None) -> dict[str, Any]:
    """Make the cron table match every bot's frontmatter ``routines:``.

    Declared entries are upserted as ``rt-<bot>-<slug>`` jobs tagged
    ``source: frontmatter``; a frontmatter-tagged job whose entry is gone is
    removed. A job the user made by hand (no ``source``) is never touched.
    Invalid entries are SKIPPED and reported, never silently dropped.
    Returns ``{upserted, removed, skipped}``.
    """
    report: dict[str, Any] = {"upserted": [], "removed": [], "skipped": []}
    if orchestrator is None or cron is None:
        return report
    try:
        agents = dict(orchestrator.agents or {})
    except Exception:
        return report
    keys = [k for k in (agent_keys or list(agents)) if k]
    try:
        existing = [j for j in await cron.list_jobs() if isinstance(j, dict) and is_routine_job(j)]
    except Exception:
        existing = []
    existing_by_name = {str(j.get("name")): j for j in existing}
    for key in keys:
        agent_def = agents.get(key)
        declared = list(getattr(agent_def, "routines", []) or []) if agent_def is not None else []
        wanted: set[str] = set()
        for entry in declared:
            name = str(entry.get("name") or "").strip()
            schedule = str(entry.get("schedule") or "").strip()
            task = str(entry.get("task") or "").strip()
            problem = ""
            if not name:
                problem = "missing name"
            elif not task:
                problem = "missing task"
            else:
                problem = validate_schedule(schedule)
            if problem:
                report["skipped"].append({"agent_key": key, "name": name or "?", "reason": problem})
                continue
            job_name = frontmatter_job_name(key, name)
            wanted.add(job_name)
            try:
                await cron.add_job(
                    name=job_name, schedule=schedule, action=ACTION,
                    action_args={"agent_key": key, "task": task, "label": name, "job_name": job_name,
                                 "blueprint": BLUEPRINT, "prompt": task, "source": FRONTMATTER_SOURCE,
                                 "notify": str(entry.get("notify") or "")},
                    deliver_to=str(entry.get("deliver_to") or "observations"),
                )
                # The cron upsert re-enables on every boot; the user's pause must
                # win over the re-sync, and a NEW routine takes the frontmatter's
                # enabled (shipped routines ship paused).
                prior = existing_by_name.get(job_name)
                enabled = bool(prior.get("enabled", True)) if prior is not None else bool(entry.get("enabled", True))
                if not enabled:
                    await cron.enable_job(job_name, False)
                report["upserted"].append(job_name)
            except Exception as exc:
                report["skipped"].append({"agent_key": key, "name": name, "reason": f"{type(exc).__name__}: {exc}"})
        for job in existing:
            args = _args(job)
            if args.get("source") != FRONTMATTER_SOURCE or args.get("agent_key") != key:
                continue
            if job.get("name") in wanted:
                continue
            try:
                if await cron.remove_job(job["name"]):
                    report["removed"].append(job["name"])
            except Exception:
                log.debug("routine sync: remove %s failed", job.get("name"), exc_info=True)
    if agent_keys is None:
        # A bot that no longer exists cannot keep its frontmatter routines.
        for job in existing:
            args = _args(job)
            if args.get("source") == FRONTMATTER_SOURCE and args.get("agent_key") not in agents:
                try:
                    if await cron.remove_job(job["name"]):
                        report["removed"].append(job["name"])
                except Exception:
                    log.debug("routine sync: remove orphan %s failed", job.get("name"), exc_info=True)
    if report["upserted"] or report["removed"] or report["skipped"]:
        log.info("routine sync: %d upserted, %d removed, %d skipped",
                 len(report["upserted"]), len(report["removed"]), len(report["skipped"]))
    return report


def resolve_goal_agent(orchestrator: Any, requested: str, default: str = "planner") -> tuple[str, str]:
    """Which bot pursues a goal: the goal's ``assigned_agents[0]`` when it is an
    active bot, else ``default`` with a one-line reason the caller logs —
    never a silent substitution (Rule 26)."""
    requested = (requested or "").strip()
    if not requested:
        return default, ""
    if orchestrator is None:
        return default, ""
    try:
        agent_def = (orchestrator.agents or {}).get(requested)
    except Exception:
        agent_def = None
    if agent_def is None:
        return default, f"assigned agent {requested!r} does not exist; using {default}"
    if getattr(agent_def, "status", "active") != "active":
        return default, f"assigned agent {requested!r} is inactive; using {default}"
    return requested, ""

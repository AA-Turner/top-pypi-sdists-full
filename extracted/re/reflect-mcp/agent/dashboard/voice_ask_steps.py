# @scry.entry
# id: code.voice-ask-steps~3f74ea3f
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:voice-asks", "voice-asks", "topic:tool-steps", "tool-steps",
#        "topic:secrets", "secrets", "scope:dashboard", "dashboard"]
# summary: >
#   The step rows of a voice ask: one row per tool call of the ask's fork
#   (name, short summary, failed or not), kept on the job as step_rows and
#   sent with GET /voice/job/{id}/history as steps, so the ask's "N steps"
#   line opens to them. Secrets are left out before the summary is cut.
#   Also: ask steps, step_rows, StepsFold, N steps, AskMeta, tool_failed
#   event, fork tool calls, ask state line.
# rationale: >
#   The ask kept only a count of its fork's tool calls, so the line could
#   not say what the fork did.
# applies: >
#   changing what an ask's step row says, changing what the ask history
#   sends, debugging an ask whose steps line does not open
# seeded_questions:
#   - "Where are a voice ask's tool steps kept?"
#   - "ask N steps line step rows"
# @scry.entry.end
"""The step rows of a voice ask: one per tool call of its fork, made like
the chat's rows (voice_steps.step, so secrets are left out)."""
from __future__ import annotations

import logging

from agent.dashboard import voice_steps

_log = logging.getLogger(__name__)

# What one job keeps; job["steps"] still counts every call.
MAX_ROWS = 500


def _summary(name: str, args: object) -> str:
    """The chat's short line for a call, "" when it would only repeat the
    name. Secrets come out of the whole arguments first, so none is cut
    in half by the line's length limit."""
    from agent.dashboard.control_loop import _tool_summary  # noqa: PLC0415
    try:
        said = str(_tool_summary(name, voice_steps.clean_args(args)))
    except Exception:  # noqa: BLE001 — an odd argument shape
        return ""
    return "" if said in (name, "?") else said


def add(job: dict, ev: dict) -> None:
    """Keep the row of a fork's ``tool`` event. Never raises."""
    try:
        rows = job.setdefault("step_rows", [])
        if len(rows) >= MAX_ROWS:
            return
        name = str(ev.get("name") or "")
        row = voice_steps.step(name, {"summary": _summary(name, ev.get("args"))})
        row["id"] = str(ev.get("tool_use_id") or "")
        rows.append(row)
    except Exception as exc:  # noqa: BLE001
        _log.warning("voice_ask_steps: step not kept: %s", type(exc).__name__)


def fail(job: dict, ev: dict) -> None:
    """Mark the row of the call a ``tool_failed`` event names. Never raises."""
    try:
        use_id = str(ev.get("tool_use_id") or "")
        rows = job.get("step_rows") or []
        for i, row in enumerate(rows):
            if use_id and row.get("id") == use_id:
                failed = voice_steps.step(row["name"], row.get("args"),
                                          str(ev.get("error") or "the tool did not work"))
                failed["error"] = " ".join(failed["error"].split())
                rows[i] = {**failed, "id": use_id}
                return
    except Exception as exc:  # noqa: BLE001
        _log.warning("voice_ask_steps: failure not kept: %s", type(exc).__name__)


def view(jobs: list[dict]) -> list[dict]:
    """The rows of an ask and its addenda, in the order given, as the ask
    view draws them: {name, summary, ok, error?}."""
    out = []
    for job in jobs:
        for row in job.get("step_rows") or []:
            item = {"name": row.get("name") or "",
                    "summary": (row.get("args") or {}).get("summary") or "",
                    "ok": row.get("ok") is not False}
            if row.get("error"):
                item["error"] = row["error"]
            out.append(item)
    return out

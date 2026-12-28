"""The work-queue handler behind the deliverable gate.

The gate (``agent/deliverable_gate.py``) decides that a chat message is a
commission and enqueues a ``deliverable`` job. This module is what the queue
runs: it executes the requested catalog workflow under its supervisor and
reports back into the conversation the request came from.

**Why a job and not a chat turn.** A chat turn ties the socket, the model call
and the deliverable to one fate — measured 2026-09-10, a 180-second provider
timeout took the whole request with it and the user was told the reply "did not
complete". A queue row survives the socket, the turn, and the process (Rule 10:
guaranteed completion, infinite retry), and it inherits the work queue's
existing surfaces — listed and retryable on ``/work-queue`` (Rule 24), through
``GET /api/work-queue`` and ``POST /api/work-queue/retry/{id}`` from the CLI
(Rule 8) — instead of growing a parallel set of its own.

**Reporting is over frames the chat already understands**: ``background_result``
for phase changes, and ``deck_preview`` for the finished artifact, which the
client opens on the side canvas. Nothing new was invented for either.

**Failure is a card, never a prose apology** (Rules 26/29): a terminal failure
renders through the shared remediation catalog with its cause and its options.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import time
import uuid
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from agntspace.agent.artifact_sink import ArtifactCollector
from agntspace.agent.mirror.scope import WEB_SURFACE, parse_surface
from agntspace.agent.supervisor import STEP_COMPLETED, STEP_FAILED
from agntspace.automation.work_queue import JobFailed
from agntspace.channels.destination import ChannelDestination, destination_from_conversation
from agntspace.channels.outbound import STATELESS_FILE_CHANNELS

log = logging.getLogger(__name__)


class _Blank(dict):
    """``format_map`` helper: an unknown placeholder renders empty.

    A template is user-editable strategy; a typo in one must not raise inside
    the report that says the job finished.
    """

    def __missing__(self, key: str) -> str:
        return ""

JOB_TYPE = "deliverable"
REPORT_JOB_TYPE = "deliverable_report"

# Wall clock, when the payload's budget carries none. Deliberately generous —
# a research pass plus a build is minutes of honest work — but never unbounded:
# a job that runs forever holds a queue slot forever.
_DEFAULT_WALL_CLOCK_S = 1800


def _commission_key(payload: dict) -> str:
    """Stable identity for one commission — retries must find the same checkpoint."""
    blob = json.dumps({
        "conversation_id": str(payload.get("conversation_id") or ""),
        "workflow_id": str(payload.get("workflow_id") or ""),
        "request": str(payload.get("request") or payload.get("topic") or ""),
        "kind": str(payload.get("kind") or ""),
    }, sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()


def _checkpoint_path(root: Path, payload: dict) -> Path:
    base = root.resolve() / "agntspace" / "cache" / "deliverable-generation"
    path = (base / f"{_commission_key(payload)}.json").resolve()
    if not path.is_relative_to(base.resolve()):
        raise ValueError("Generation checkpoint escaped the vault cache")
    return path


def load_generation_checkpoint(root: Path, payload: dict) -> dict | None:
    """Return a prior generation for this commission, or None."""
    path = _checkpoint_path(root, payload)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return None
    return data if isinstance(data, dict) and data.get("artifact") is not None else None


def save_generation_checkpoint(root: Path, payload: dict, data: dict) -> None:
    """Persist generation before report handoff so a crash cannot regenerate."""
    path = _checkpoint_path(root, payload)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, sort_keys=True), encoding="utf-8")
    temporary.replace(path)


def clear_generation_checkpoint(root: Path, payload: dict) -> None:
    """Drop the checkpoint once report jobs are durably enqueued."""
    path = _checkpoint_path(root, payload)
    path.unlink(missing_ok=True)


def _supervisor_note(execution: Any) -> str:
    """The supervisor's own last words about why it stopped.

    Recovered, never re-derived: the abort reason it logged is the most
    accurate thing anyone can tell the user, and inventing a friendlier one
    here would be a second, disagreeing explanation (Rule 26).
    """
    entries = getattr(execution, "supervisor_log", None) or []
    for entry in reversed(entries if isinstance(entries, list) else []):
        if not isinstance(entry, dict):
            continue
        for key in ("reason", "rationale", "why", "note"):
            text = str(entry.get(key) or "").strip()
            if text:
                return text[:400]
    return ""


def _completed(steps: list[str]) -> list[str]:
    """The steps that did their work, out of ``"<step>:<status>"`` entries."""
    return [s for s in steps if s.endswith(f":{STEP_COMPLETED}")]


def _effect_verdict(
    execution: Any, steps_done: list[str], deck: dict | None,
) -> tuple[str, str] | None:
    """``None`` when the run really produced something; else (reason, detail).

    Three ways a run comes back empty-handed, and the user is owed a different
    sentence for each:
      * the supervisor ABORTED (or ran out of iterations) — it knows why, and
        that reason is the detail;
      * no step completed at all — nothing to salvage and nothing to show;
      * every step ran but nothing was produced — the workflow's own steps are
        the place to look, not the queue.
    """
    status = str(getattr(execution, "status", "") or "").lower()
    note = _supervisor_note(execution)
    if status and status not in ("completed", "running"):
        detail = f"The supervisor stopped the workflow ({status})."
        if note:
            detail = f"{detail} {note}"
        return (f"workflow_{status}", detail)
    completed = _completed(steps_done)
    if not completed:
        return (
            "no_steps_completed",
            "The workflow finished without completing a single step, so nothing was produced."
            + (f" {note}" if note else ""),
        )
    if deck is None:
        return (
            "no_artifact",
            f"{len(completed)} step(s) ran but no document was produced."
            + (f" {note}" if note else ""),
        )
    return None

class DeliverableJobRunner:
    """Runs one deliverable job end to end. Constructed once at boot."""

    def __init__(
        self,
        *,
        supervisor: Any,
        workflows: Mapping[str, Any] | None,
        ws_push: Any = None,
        activity: Any = None,
        memory: Any = None,
        skill_loader: Any = None,
        report_queue: Any = None,
        credential_store: Any = None,
        settings_service: Any = None,
        vault_root: Path | None = None,
        text_delivery: Any = None,
    ) -> None:
        self._supervisor = supervisor
        # Kept as given: the catalog hands over a live view, and copying it
        # would freeze the list at boot.
        self._workflows: Mapping[str, Any] = workflows if isinstance(workflows, Mapping) else {}
        self._ws_push = ws_push
        self._activity = activity
        self._memory = memory
        self._skill_loader = skill_loader
        self._config_cache: Any = None
        self._report_queue = report_queue
        self._credential_store = credential_store
        self._settings_service = settings_service
        self._vault_root = vault_root.resolve() if vault_root is not None else None
        self._text_delivery = text_delivery

    # ── reporting ─────────────────────────────────────────────────────

    async def _push(self, conversation_id: str, payload: dict) -> None:
        """Fail-soft: nobody watching is normal (the user closed the tab), and
        the job's real output is the file on disk plus the queue row."""
        if not (self._ws_push and conversation_id):
            return
        try:
            await self._ws_push(conversation_id, payload)
        except Exception:
            log.debug("deliverable job: push failed (nobody listening?)", exc_info=True)

    async def _say(
        self,
        conversation_id: str,
        text: str,
        *,
        file_path: str = "",
        delivery_id: str = "",
        attachment: dict | None = None,
    ) -> None:
        """A line in the thread, PERSISTED.

        The caller pushes its structured browser frame separately. A channel
        report is queued as its own I/O job: network retries must never rerun
        the workflow that already produced the artifact. The destination is
        the originating conversation, never the owner's preferred channel.
        """
        if not text:
            return
        if not conversation_id:
            return
        if self._memory is not None:
            try:
                await self._memory.add_message(
                    conversation_id, "assistant", text,
                    provenance={"source": "deliverable_job"},
                )
            except Exception:
                log.debug("deliverable job: could not persist note", exc_info=True)
        surface, _chat_id = parse_surface(conversation_id)
        if surface != WEB_SURFACE and self._report_queue is not None:
            destination = destination_from_conversation(conversation_id)
            report = {
                "conversation_id": conversation_id, "text": text,
                "delivery_id": delivery_id or uuid.uuid4().hex,
            }
            if destination is not None:
                report["destination"] = destination.to_dict()
            await self._report_queue.enqueue(REPORT_JOB_TYPE, report, deduplicate=True)
            if surface in STATELESS_FILE_CHANNELS and (attachment is not None or file_path):
                if attachment is None:
                    from agntspace.automation.deliverable_files import prepare_attachment

                    try:
                        if self._vault_root is None:
                            raise ValueError("Vault root is unavailable")
                        attachment = await asyncio.to_thread(
                            prepare_attachment, self._vault_root, file_path,
                        )
                    except Exception as exc:
                        # Delivery failure belongs to the I/O queue, never a rerun
                        # of the workflow that already saved a document.
                        attachment = {"snapshot_error": str(exc), "source": file_path}
                await self._report_queue.enqueue(
                    REPORT_JOB_TYPE, {"conversation_id": conversation_id, "attachment": attachment},
                    deduplicate=True,
                )

    async def say(self, conversation_id: str, text: str) -> None:
        """A line in a conversation: persisted, and queued for its channel when
        the conversation came from one. Stored workflow runs report their end
        through this (WFL1-02), so both kinds of background work reach the
        person the same way."""
        await self._say(conversation_id, text)

    async def deliver_report(self, payload: dict) -> dict:
        """Send only the saved report; a failed send retries this I/O job.

        Unsupported/disconnected channels remain visible as retrying jobs,
        not falsely delivered results. The shared sender currently supports
        Telegram, Discord and Slack. Delivery is at least once: a
        process crash after remote acceptance can repeat a message.
        """
        from agntspace.channels.outbound import send_stateless, send_stateless_document

        conversation_id = str(payload.get("conversation_id") or "")
        surface, chat_id = parse_surface(conversation_id)
        destination = destination_from_conversation(conversation_id)
        if "destination" in payload:
            saved_destination = ChannelDestination.from_dict(payload["destination"])
            if saved_destination != destination:
                raise ValueError("Report destination does not match its conversation")
            destination = saved_destination
        if "attachment" in payload:
            from agntspace.automation.deliverable_files import read_attachment

            if (
                surface not in STATELESS_FILE_CHANNELS
                or not chat_id
                or self._vault_root is None
                or not isinstance(payload["attachment"], dict)
            ):
                raise ValueError("Invalid attachment destination or vault")
            filename, content = await asyncio.to_thread(read_attachment, self._vault_root, payload["attachment"])
            thread_id = destination.thread_id if destination else ""
            sent = await send_stateless_document(
                surface, chat_id, filename, content,
                credential_store=self._credential_store, settings_service=self._settings_service,
                thread_id=thread_id,
            )
            if not sent:
                raise RuntimeError("Attachment delivery failed; file retained for retry")
            return {"ok": True, "conversation_id": conversation_id, "channel": surface, "filename": filename}
        text = payload.get("text")
        if surface == WEB_SURFACE or not chat_id or not isinstance(text, str) or not text.strip():
            raise ValueError("Invalid deliverable report destination or text")
        if self._text_delivery is not None and payload.get("delivery_id"):
            await self._text_delivery.send(payload["delivery_id"], destination, text)
            sent = True
        else:
            context = {"thread_id": destination.thread_id} if destination and destination.thread_id else {}
            sent = await send_stateless(
                surface, chat_id, text,
                credential_store=self._credential_store,
                settings_service=self._settings_service, **context,
            )
        if not sent:
            raise RuntimeError(f"Deliverable report delivery failed for {surface}; report retained for retry")
        return {"ok": True, "conversation_id": conversation_id, "channel": surface}

    def _config(self) -> Any:
        """The deliverable-intent strategy, loaded once (Rule 12).

        The same file the gate reads, so the acknowledgement the user got and
        the report they get back speak with one vocabulary.
        """
        if self._config_cache is None:
            from agntspace.agent.deliverable_gate import load_config

            self._config_cache = load_config(self._skill_loader)
        return self._config_cache

    def _line(self, block: str, payload: dict, **values: Any) -> str:
        """Render one user-facing sentence in the requester's language.

        Falls back to English, then to "" — an empty string means the thread
        gets the structured frame and no prose, which is worse than a good
        sentence and much better than an English one for a Swedish user, or a
        KeyError for everyone (Rule 11).
        """
        try:
            cfg = self._config()
            templates = getattr(cfg, block, None) or {}
            language = str(payload.get("language") or "en")
            template = templates.get(language) or templates.get("en") or ""
            if not template:
                return ""
            kind = str(payload.get("kind") or "")
            labels = getattr(cfg, "deliverable_labels", None) or {}
            by_lang = labels.get(language) or labels.get("en") or {}
            fields = {
                "deliverable": by_lang.get(kind, kind),
                "topic": str(payload.get("topic") or payload.get("request") or ""),
            }
            for k, v in values.items():
                fields[k] = "" if v is None else str(v)
            return template.format_map(_Blank(fields))
        except Exception:
            log.debug("deliverable job: could not render %s", block, exc_info=True)
            return ""

    # ── the run ───────────────────────────────────────────────────────

    async def run_job(self, payload: dict) -> dict:
        """The work queue's handler: :meth:`run`, with a failure kept as one.

        ``run`` reports a run that delivered nothing and returns, because the
        thread has been told and repeating it unasked would cost another whole
        team run. Returned as it was, the queue stored it as ``completed`` and
        refused the Retry that the message in the thread offers.
        """
        report = await self.run(payload)
        if report.get("ok"):
            return report
        reason = str(report.get("reason") or "failed")
        raise JobFailed(f"deliverable:{reason}", str(report.get("detail") or ""), report=report)

    async def run(self, payload: dict) -> dict:
        """Execute the job and report into the thread.

        Returns a report with ``ok`` true or false. Raises when the run broke
        rather than ended, which the work queue retries by itself (Rule 10).
        """
        conversation_id = str(payload.get("conversation_id") or "")
        workflow_id = str(payload.get("workflow_id") or "")
        topic = str(payload.get("topic") or payload.get("request") or "").strip()
        budget = payload.get("budget") if isinstance(payload.get("budget"), dict) else {}
        try:
            wall_clock = float(budget.get("wall_clock_seconds") or _DEFAULT_WALL_CLOCK_S)
        except (TypeError, ValueError):
            wall_clock = float(_DEFAULT_WALL_CLOCK_S)

        workflow = self._workflows.get(workflow_id)
        if workflow is None:
            # Not retryable: a workflow that is not in the catalog will not be
            # there on the next attempt either. Say so instead of looping.
            detail = f"No workflow named {workflow_id!r} is installed."
            await self._report_failure(
                conversation_id, workflow_id,
                reason="workflow_not_found", detail=detail, payload=payload,
            )
            return {"ok": False, "reason": "workflow_not_found", "detail": detail, "workflow": workflow_id}

        # A prior crash after generation but before report handoff leaves a
        # checkpoint: reuse it so the parent never regenerates the artifact.
        checkpoint = (
            load_generation_checkpoint(self._vault_root, payload)
            if self._vault_root is not None else None
        )
        if checkpoint is not None:
            artifact = checkpoint.get("artifact") if isinstance(checkpoint.get("artifact"), dict) else None
            steps_done = list(checkpoint.get("steps") or [])
            elapsed = int(checkpoint.get("elapsed_s") or 0)
            delivery_id = str(checkpoint.get("delivery_id") or "")
            attachment = checkpoint.get("attachment") if isinstance(checkpoint.get("attachment"), dict) else None
        else:
            started = time.monotonic()
            # Latest outcome per step: a step that was run again is one step.
            outcomes: dict[str, str] = {}

            async def _on_step(step_id: str, status: str, _result: Any = None) -> None:
                if status not in (STEP_COMPLETED, STEP_FAILED):
                    return
                outcomes[step_id] = status
                await self._push(conversation_id, {
                    "type": "background_result",
                    "conversation_id": conversation_id,
                    "job": {"workflow": workflow_id, "step": step_id, "status": status},
                })

            # The artifact is announced from inside the run (artifact_sink) because
            # WorkflowExecution carries step TEXT, not tool results.
            collector = ArtifactCollector()
            try:
                with collector:
                    execution = await asyncio.wait_for(
                        self._supervisor.execute(
                            workflow, context=str(payload.get("request") or topic), on_step=_on_step,
                        ),
                        timeout=wall_clock,
                    )
            except TimeoutError:
                elapsed = int(time.monotonic() - started)
                steps_done = [f"{sid}:{status}" for sid, status in outcomes.items()]
                detail = (
                    f"The job passed its {int(wall_clock)}s budget after {elapsed}s "
                    f"({len(_completed(steps_done))} step(s) finished)."
                )
                await self._report_failure(
                    conversation_id, workflow_id,
                    reason="budget_exhausted", detail=detail, payload=payload,
                )
                return {"ok": False, "reason": "budget_exhausted", "detail": detail,
                        "elapsed_s": elapsed, "steps": steps_done}
            except Exception as exc:
                # DispatchBoundExceeded and friends: report it, then re-raise so
                # the queue's retry (Rule 10) still owns the recovery. Reporting
                # first is what makes it visible at all — the cron news runs hit
                # this bound on 2026-09-10 and nothing said so.
                await self._report_failure(
                    conversation_id, workflow_id,
                    reason=type(exc).__name__,
                    detail=str(exc)[:400],
                    payload=payload,
                )
                raise

            elapsed = int(time.monotonic() - started)
            steps_done = [f"{sid}:{status}" for sid, status in outcomes.items()]
            # The requested kind determines the required artifact. An incidental
            # deck must not satisfy a report commission. Old configs/jobs without
            # an artifact mapping retain their original deck-only behavior.
            cfg = self._config()
            artifact_kinds = getattr(cfg, "artifact_kinds", None) or {}
            kind = str(payload.get("kind") or "")
            if not kind:
                kind = next(
                    (key for key, value in (getattr(cfg, "kinds", None) or {}).items() if value == workflow_id),
                    "",
                )
            artifact_kind = artifact_kinds.get(kind, "deck")
            artifact = collector.latest(artifact_kind)

            # ── Did anything actually happen? ────────────────────────────────
            # The supervisor returns NORMALLY when it decides to abort — that is
            # its job, not an exception. Measured 2026-09-10 (job #365098): the
            # research step failed twice, the supervisor aborted, and this handler
            # returned ok=True with steps=[] and artifact='' while the queue logged
            # "completed". The owner asked where the presentation was and there was
            # nothing, and nothing had said so. A wrapper's success is not the
            # wrapped work's success — the oldest pinned lesson in this repo, and
            # the reason this block exists.
            verdict = _effect_verdict(execution, steps_done, artifact)
            if verdict is not None:
                reason, detail = verdict
                await self._report_failure(
                    conversation_id, workflow_id, reason=reason, detail=detail, payload=payload,
                )
                return {
                    "ok": False,
                    "reason": reason,
                    "detail": detail,
                    "workflow": workflow_id,
                    "elapsed_s": elapsed,
                    "steps": steps_done,
                }

            delivery_id = uuid.uuid4().hex
            attachment = None
            file_path = (artifact or {}).get("file_path", "")
            surface, _ = parse_surface(conversation_id)
            if (
                self._vault_root is not None
                and surface in STATELESS_FILE_CHANNELS
                and file_path
            ):
                from agntspace.automation.deliverable_files import prepare_attachment

                try:
                    attachment = await asyncio.to_thread(
                        prepare_attachment, self._vault_root, file_path,
                    )
                except Exception as exc:
                    attachment = {"snapshot_error": str(exc), "source": file_path}
            if self._vault_root is not None:
                save_generation_checkpoint(self._vault_root, payload, {
                    "artifact": artifact,
                    "steps": steps_done,
                    "elapsed_s": elapsed,
                    "delivery_id": delivery_id,
                    "attachment": attachment,
                })

        if artifact:
            # This shared frame already handles HTML decks and Markdown documents.
            await self._push(conversation_id, {"type": "deck_preview", "deck": artifact})
        # Persist BEFORE pushing: if the socket is gone (a closed tab, or a
        # channel thread that never had one) the report still reaches the user.
        await self._say(
            conversation_id,
            self._line(
                "report", payload,
                elapsed=elapsed, steps=len(_completed(steps_done)),
                artifact=(artifact or {}).get("file_path") or (artifact or {}).get("path", ""),
            ),
            file_path=(artifact or {}).get("file_path", ""),
            delivery_id=delivery_id,
            attachment=attachment,
        )
        if self._vault_root is not None:
            clear_generation_checkpoint(self._vault_root, payload)
        await self._push(conversation_id, {
            "type": "background_result",
            "conversation_id": conversation_id,
            "job": {"workflow": workflow_id, "status": "done", "elapsed_s": elapsed},
        })
        if self._activity is not None:
            try:
                self._activity.log(
                    "agent", "deliverable_finished",
                    f"Finished {workflow_id} in {elapsed}s",
                    {"workflow": workflow_id, "elapsed_s": elapsed,
                     "steps": steps_done, "artifact": (artifact or {}).get("path", "")},
                    importance="medium",
                )
            except Exception:
                log.debug("deliverable job: activity log failed", exc_info=True)
        return {
            "ok": True,
            "workflow": workflow_id,
            "elapsed_s": elapsed,
            "steps": steps_done,
            "artifact": (artifact or {}).get("path", ""),
        }

    async def _report_failure(
        self, conversation_id: str, workflow_id: str, *, reason: str, detail: str,
        payload: dict | None = None,
    ) -> None:
        """A Rule 26 card in the thread: what happened, and what can be done.

        The remedies are deliberately concrete and both available: the queue
        row is retryable from /work-queue, and the request can be re-sent.
        """
        await self._say(conversation_id, self._line(
            "report_failure", payload or {}, reason=reason, detail=detail,
        ))
        await self._push(conversation_id, {
            "type": "background_result",
            "conversation_id": conversation_id,
            "job": {
                "workflow": workflow_id,
                "status": "failed",
                "reason": reason,
                "detail": detail,
            },
        })
        if self._activity is not None:
            try:
                self._activity.log(
                    "agent", "deliverable_failed",
                    f"{workflow_id} failed: {reason}",
                    {"workflow": workflow_id, "reason": reason, "detail": detail},
                    importance="high",
                )
            except Exception:
                log.debug("deliverable job: activity log failed", exc_info=True)

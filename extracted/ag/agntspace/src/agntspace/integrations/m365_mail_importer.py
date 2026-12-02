"""Microsoft 365 (Graph) mail import orchestrator (Phase 3).

Wires together (all async — Graph is httpx, no worker thread needed):
    M365GraphClient (find category-tagged messages, fetch bodies)
      → m365_mail_converter (Graph message → Markdown + frontmatter)
      → VaultWriter (drop markdown into the global inbox/ → KB ingest)
      → ImportState (internetMessageId-keyed incremental skip)

Mirrors the COM ``outlook-import`` importer's shape (same ``ImportSummary``,
same per-message error tolerance, same observability discipline) but:
- async-native (no ``asyncio.to_thread`` — the Graph client is already async);
- an explicit auth **preflight** so a connect/refresh failure is distinguished
  from a genuinely-empty result (the Graph client is fail-soft → ``[]``, so
  without the preflight "auth failed" and "0 tagged emails" would look the
  same). NOTE: a transient post-preflight list failure is still reported as
  "0 imported" — acceptable; the preflight catches the common failure modes
  (not connected / token expired);
- NO category re-check — Graph's OData ``categories/any(c:c eq '...')`` is an
  exact server-side match (the COM DASL ``LIKE`` false-positive can't happen).

Emits ActivityLogger events + DecisionLogger records at every boundary
(Rule #13). Per-message exceptions never abort the run. ``run()`` NEVER
raises — it always returns an ``ImportSummary``.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from . import m365_mail_writer as fw
from .m365_graph_client import GraphMessageRef, M365GraphClient
from .m365_graph_oauth import M365GraphOAuth, M365GraphOAuthError
from .m365_mail_converter import graph_message_to_markdown

if TYPE_CHECKING:
    from agntspace.activity.decisions import DecisionLogger
    from agntspace.activity.logger import ActivityLogger

log = logging.getLogger(__name__)

# The Outlook category users tag messages with to mark them for ingestion.
# Owned here so the router + plugin + skill agree (mirrors the COM default).
DEFAULT_CATEGORY = "AgntSpace"


class ImportCancelled(Exception):
    """Cooperative cancellation signal from the job registry."""


class _Writer(Protocol):
    def write(self, path: str, content: str, *, trust_reason: str) -> object: ...


@dataclass
class ImportSummary:
    category: str = ""
    emails_imported: int = 0
    emails_skipped: int = 0
    errors: list[dict] = field(default_factory=list)
    duration_s: float = 0.0

    def to_dict(self) -> dict:
        return {
            "category": self.category,
            "emails_imported": self.emails_imported,
            "emails_skipped": self.emails_skipped,
            "errors": self.errors[:20],  # cap for response size
            "errors_count": len(self.errors),
            "duration_s": round(self.duration_s, 2),
        }


class M365MailImporter:
    """Single-run Graph mail import orchestrator. Re-instantiable per import —
    incremental state is persisted to ``state_path``, not the object."""

    def __init__(
        self,
        *,
        client: M365GraphClient,
        oauth: M365GraphOAuth,
        writer: _Writer,
        state_path: Path,
        category: str = DEFAULT_CATEGORY,
        inbox_prefix: str = fw.DEFAULT_INBOX_PREFIX,
        activity_logger: ActivityLogger | None = None,
        decisions: DecisionLogger | None = None,
        job_state: object | None = None,
    ) -> None:
        self._client = client
        self._oauth = oauth
        self._writer = writer
        self._state_path = Path(state_path)
        self._category = (category or DEFAULT_CATEGORY).strip() or DEFAULT_CATEGORY
        self._inbox_prefix = inbox_prefix
        self._activity = activity_logger
        self._decisions = decisions
        self._job = job_state

    # ── run ──────────────────────────────────────────────────────────

    async def run(self) -> ImportSummary:
        started = time.monotonic()
        summary = ImportSummary(category=self._category)
        if self._job is not None:
            self._job.mark_running()
        await self._activity_log(
            action="m365_mail_import_started",
            summary=f"Importing M365 emails tagged '{self._category}' into the main KB",
            importance="medium",
            details={"category": self._category},
        )

        try:
            await self._preflight()
            await self._run_inner(summary)
        except ImportCancelled:
            summary.duration_s = time.monotonic() - started
            await self._activity_log(
                action="m365_mail_import_cancelled",
                summary=(
                    f"Import cancelled after {summary.emails_imported} imported,"
                    f" {summary.emails_skipped} skipped"
                ),
                importance="medium",
                details=summary.to_dict(),
            )
            if self._job is not None:
                self._job.mark_cancelled(summary.to_dict())
            await self._record_decision(
                summary, contract_result="cancelled", rationale="user cancel"
            )
            return summary
        except M365GraphOAuthError as exc:
            summary.errors.append({"stage": "connect", "error": str(exc)})
            await self._activity_log(
                action="m365_mail_import_failed",
                summary=f"Microsoft 365 connect failed: {exc}",
                importance="high",
                details={"error": str(exc)},
            )
            summary.duration_s = time.monotonic() - started
            if self._job is not None:
                self._job.mark_failed(str(exc), summary.to_dict())
            await self._record_decision(summary, contract_result="failed", rationale=str(exc))
            return summary
        except Exception as exc:  # noqa: BLE001 — top-level safety net
            log.exception("m365-mail-import: unexpected failure")
            summary.errors.append({"stage": "run", "error": str(exc)})
            await self._activity_log(
                action="m365_mail_import_failed",
                summary=f"M365 import failed: {exc}",
                importance="high",
                details={"error": str(exc), "error_type": type(exc).__name__},
            )
            summary.duration_s = time.monotonic() - started
            if self._job is not None:
                self._job.mark_failed(str(exc), summary.to_dict())
            await self._record_decision(summary, contract_result="failed", rationale=str(exc))
            return summary

        summary.duration_s = time.monotonic() - started
        if summary.emails_imported == 0 and not summary.errors:
            completed_summary = (
                f"Microsoft 365 up to date — no new '{self._category}' emails "
                f"({summary.emails_skipped} already imported)"
            )
        else:
            completed_summary = (
                f"Imported {summary.emails_imported} new email(s) tagged "
                f"'{self._category}' ({summary.emails_skipped} already imported"
                f", {len(summary.errors)} errors)"
            )
        await self._activity_log(
            action="m365_mail_import_completed",
            summary=completed_summary,
            importance="medium",
            details=summary.to_dict(),
        )
        if self._job is not None:
            self._job.mark_completed(summary.to_dict())
        await self._record_decision(summary, contract_result="allowed")
        return summary

    async def _preflight(self) -> None:
        """Verify we can authenticate BEFORE listing — so a connect/refresh
        failure is raised (→ job failed) rather than swallowed by the
        fail-soft client into an empty list that looks like "0 tagged"."""
        if not self._oauth.is_connected():
            raise M365GraphOAuthError(
                "not connected — run the Microsoft 365 device-code flow first"
            )
        await self._oauth.ensure_access_token()  # raises on refresh failure

    async def _run_inner(self, summary: ImportSummary) -> None:
        state = fw.load_state(self._state_path)
        refs = await self._client.list_categorized(self._category)
        if not refs:
            return  # preflight passed → genuinely 0 tagged messages

        if self._job is not None:
            self._job.emails_total = len(refs)

        for i, ref in enumerate(refs):
            if self._job is not None and getattr(self._job, "cancel_requested", False):
                self._save_state_safe(state)
                raise ImportCancelled()

            if self._job is not None:
                self._job.set_current("", ref.subject)

            try:
                action = await self._process_message(ref, state)
            except Exception as exc:  # noqa: BLE001
                log.warning("m365-mail-import: message failed: %s: %s", ref.subject, exc)
                err_entry = {"subject": ref.subject, "error": str(exc)}
                summary.errors.append(err_entry)
                if self._job is not None:
                    self._job.record_error(err_entry)
                continue

            if action == "imported":
                summary.emails_imported += 1
                if self._job is not None:
                    self._job.inc_imported()
            else:  # "skipped"
                summary.emails_skipped += 1
                if self._job is not None:
                    self._job.inc_skipped()

            self._maybe_fire_progress_pulse()

            if (i + 1) % 10 == 0:
                self._save_state_safe(state)

        self._save_state_safe(state, summary=summary)

    async def _process_message(self, ref: GraphMessageRef, state: fw.ImportState) -> str:
        """Import one message. Returns "imported"/"skipped"; raises on an
        unrecoverable per-message error (caller logs + continues)."""
        # Incremental skip — emails are immutable, so presence in state means
        # already ingested. No category re-check (Graph filter is exact).
        if state.get(ref.uid) is not None:
            return "skipped"

        msg = await self._client.get_message(ref.id)
        if msg is None:
            raise RuntimeError(f"could not fetch message body (id={ref.id})")

        converted = graph_message_to_markdown(msg)
        subject = str(msg.get("subject") or ref.subject)
        received = str(msg.get("receivedDateTime") or ref.received)
        filename = fw.derive_email_filename(subject=subject, received=received, uid=ref.uid)
        target = fw.write_email_to_inbox(
            self._writer,
            filename=filename,
            markdown=converted.markdown,
            inbox_prefix=self._inbox_prefix,
        )
        state.put(ref.uid, filename=f"{filename}.md", received=received)

        if self._activity is not None:
            try:
                self._activity.log(
                    category="knowledge",
                    action="m365_email_imported",
                    summary=f"Imported email: {ref.subject}",
                    details={
                        "subject": ref.subject,
                        "target": target,
                        "warnings": converted.warnings,
                    },
                    importance="low",
                )
            except Exception:  # noqa: BLE001
                log.debug("m365-mail-import: activity log failed", exc_info=True)

        return "imported"

    # ── single-email pick ────────────────────────────────────────────

    async def ingest_one(self, message_id: str) -> dict:
        """Ingest a single message by Graph id. Idempotent (skips an
        already-imported email). Returns a small result dict; never raises."""
        if not message_id:
            return {"ingested": False, "error": "message_id is required"}
        try:
            await self._preflight()
        except M365GraphOAuthError as exc:
            return {"ingested": False, "error": str(exc)}

        msg = await self._client.get_message(message_id)
        if msg is None:
            return {"ingested": False, "error": "could not fetch message"}

        uid = str(msg.get("internetMessageId") or message_id)
        state = fw.load_state(self._state_path)
        if state.get(uid) is not None:
            return {"ingested": False, "skipped_reason": "already_imported"}

        converted = graph_message_to_markdown(msg)
        subject = str(msg.get("subject") or "(no subject)")
        received = str(msg.get("receivedDateTime") or "")
        filename = fw.derive_email_filename(subject=subject, received=received, uid=uid)
        try:
            target = fw.write_email_to_inbox(
                self._writer,
                filename=filename,
                markdown=converted.markdown,
                inbox_prefix=self._inbox_prefix,
            )
        except Exception as exc:  # noqa: BLE001
            log.warning("m365-mail-import: single ingest write failed: %s", exc)
            return {"ingested": False, "error": str(exc)}

        state.put(uid, filename=f"{filename}.md", received=received)
        try:
            fw.save_state(self._state_path, state)
        except OSError:
            log.debug("m365-mail-import: state save (single) failed", exc_info=True)

        if self._activity is not None:
            try:
                self._activity.log(
                    category="knowledge",
                    action="m365_email_imported",
                    summary=f"Imported email: {subject}",
                    details={"subject": subject, "target": target, "single": True},
                    importance="low",
                )
            except Exception:  # noqa: BLE001
                log.debug("m365-mail-import: activity log failed", exc_info=True)

        return {"ingested": True, "target": target, "subject": subject}

    # ── helpers ──────────────────────────────────────────────────────

    def _save_state_safe(
        self, state: fw.ImportState, *, summary: ImportSummary | None = None
    ) -> None:
        try:
            fw.save_state(self._state_path, state)
        except OSError as exc:
            log.warning("m365-mail-import: state save failed: %s", exc)
            if summary is not None:
                summary.errors.append({"stage": "state_save", "error": str(exc)})

    def _maybe_fire_progress_pulse(self) -> None:
        """Batched progress event (~20 pulses per import). Medium importance so
        the /activity toaster surfaces it."""
        if self._job is None or self._activity is None:
            return
        processed = getattr(self._job, "emails_processed", 0)
        total = getattr(self._job, "emails_total", 0)
        if total <= 0 or processed <= 0:
            return
        batch = max(5, total // 20)
        if processed % batch != 0 and processed != total:
            return
        try:
            self._activity.log(
                category="knowledge",
                action="m365_mail_import_progress",
                summary=(
                    f"M365: imported {self._job.emails_imported}/{total} emails "
                    f"({processed} processed, {len(self._job.errors)} errors)"
                ),
                details={
                    "category": self._category,
                    "emails_total": total,
                    "emails_processed": processed,
                    "emails_imported": self._job.emails_imported,
                    "emails_skipped": self._job.emails_skipped,
                    "errors_count": len(self._job.errors),
                    "progress_ratio": round(processed / total, 3),
                },
                importance="medium",
            )
        except Exception:  # noqa: BLE001
            log.debug("m365-mail-import: progress pulse log failed", exc_info=True)

    async def _activity_log(
        self, *, action: str, summary: str, importance: str, details: dict | None = None
    ) -> None:
        if self._activity is None:
            return
        try:
            self._activity.log(
                category="knowledge",
                action=action,
                summary=summary,
                details=details or {},
                importance=importance,
            )
        except Exception:  # noqa: BLE001
            log.debug("m365-mail-import: activity log failed", exc_info=True)

    async def _record_decision(
        self, summary: ImportSummary, *, contract_result: str, rationale: str = ""
    ) -> None:
        if self._decisions is None:
            return
        try:
            await self._decisions.record(
                actor="plugin:m365-mail-import",
                action_type="m365_mail_import",
                action_target=self._category,
                contract_action="write_vault",
                contract_result=contract_result,
                triggered_by="plugin",
                rationale=rationale or self._rationale(summary),
                details=summary.to_dict(),
            )
        except Exception:  # noqa: BLE001
            log.debug("m365-mail-import: decision record failed", exc_info=True)

    def _rationale(self, summary: ImportSummary) -> str:
        parts = [
            f"category={self._category}",
            f"imported {summary.emails_imported}",
            f"skipped {summary.emails_skipped}",
        ]
        if summary.errors:
            parts.append(f"errors {len(summary.errors)}")
        return "; ".join(parts)

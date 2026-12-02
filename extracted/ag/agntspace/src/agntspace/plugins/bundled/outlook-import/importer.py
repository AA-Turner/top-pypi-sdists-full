"""Outlook email import orchestrator.

Wires together:
    OutlookCOMClient (find category-tagged emails across all stores)
      → Converter (email HTML/plain body → Markdown + frontmatter)
      → VaultWriter (drop markdown into the global inbox/ → KB ingest)
      → ImportState (Message-ID keyed incremental skip)

Emits ActivityLogger events + DecisionLogger records at every meaningful
boundary (Rule #13). Per-email exceptions never abort the run — they're
logged and counted (a single malformed email shouldn't sink the batch).

Deliberately has NO meaningless-body filter (unlike the OneNote importer):
the user explicitly tagged each email with the category, so the tag IS the
intent signal — we respect it and never second-guess what to ingest.
"""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from . import file_writer as fw
from .com_client import EmailRef, OutlookCOMClient, OutlookCOMError
from .converter import convert_email, is_category_match
from .jobs import JobState

if TYPE_CHECKING:
    from agntspace.activity.decisions import DecisionLogger
    from agntspace.activity.logger import ActivityLogger

log = logging.getLogger(__name__)

# The Outlook category users tag emails with to mark them for ingestion.
# Config-overridable in a future phase (per-category → per-KB mapping);
# the Phase-1 default. Owned here so the router + plugin + skill agree.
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


class OutlookImporter:
    """Single-run import orchestrator.

    Construction captures all dependencies; ``run()`` does the work and
    returns an ``ImportSummary``. Safe to re-instantiate per import — the
    incremental state is persisted to ``state_path``, not the object.
    """

    def __init__(
        self,
        *,
        writer: _Writer,
        state_path: Path,
        category: str = "AgntSpace",
        inbox_prefix: str = fw.DEFAULT_INBOX_PREFIX,
        activity_logger: ActivityLogger | None = None,
        decisions: DecisionLogger | None = None,
        com_client_factory: object | None = None,
        job_state: JobState | None = None,
    ) -> None:
        self._writer = writer
        self._state_path = Path(state_path)
        self._category = category.strip() or "AgntSpace"
        self._inbox_prefix = inbox_prefix
        self._activity = activity_logger
        self._decisions = decisions
        # Production leaves ``com_client_factory`` unset → real OutlookCOMClient.
        # Tests inject a stub factory so they run on any platform.
        self._com_client_factory = com_client_factory or OutlookCOMClient
        self._job = job_state

    async def run(self) -> ImportSummary:
        """Run the import. All COM work happens in a worker thread so the
        event loop stays responsive (COM calls block for seconds)."""
        started = time.monotonic()
        summary = ImportSummary(category=self._category)
        if self._job is not None:
            self._job.mark_running()
        await self._activity_log(
            category="knowledge",
            action="outlook_import_started",
            summary=f"Importing Outlook emails tagged '{self._category}' into the main KB",
            importance="medium",
            details={"category": self._category},
        )

        try:
            summary = await asyncio.to_thread(self._run_sync, summary)
        except ImportCancelled:
            summary.duration_s = time.monotonic() - started
            await self._activity_log(
                category="knowledge",
                action="outlook_import_cancelled",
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
        except OutlookCOMError as exc:
            summary.errors.append({"stage": "connect", "error": str(exc)})
            await self._activity_log(
                category="knowledge",
                action="outlook_import_failed",
                summary=f"Outlook COM failed: {exc}",
                importance="high",
                details={"error": str(exc)},
            )
            summary.duration_s = time.monotonic() - started
            if self._job is not None:
                self._job.mark_failed(str(exc), summary.to_dict())
            await self._record_decision(summary, contract_result="failed", rationale=str(exc))
            return summary
        except Exception as exc:  # noqa: BLE001 — top-level safety net
            log.exception("outlook-import: unexpected failure")
            summary.errors.append({"stage": "run", "error": str(exc)})
            await self._activity_log(
                category="knowledge",
                action="outlook_import_failed",
                summary=f"Outlook import failed: {exc}",
                importance="high",
                details={"error": str(exc), "error_type": type(exc).__name__},
            )
            summary.duration_s = time.monotonic() - started
            if self._job is not None:
                self._job.mark_failed(str(exc), summary.to_dict())
            await self._record_decision(summary, contract_result="failed", rationale=str(exc))
            return summary

        summary.duration_s = time.monotonic() - started
        await self._activity_log(
            category="knowledge",
            action="outlook_import_completed",
            summary=(
                f"Imported {summary.emails_imported} emails"
                f" (skipped {summary.emails_skipped}, errors {len(summary.errors)})"
            ),
            importance="medium",
            details=summary.to_dict(),
        )
        if self._job is not None:
            self._job.mark_completed(summary.to_dict())
        await self._record_decision(summary, contract_result="allowed")
        return summary

    # ── sync body (runs in worker thread) ────────────────────────────

    def _run_sync(self, summary: ImportSummary) -> ImportSummary:
        state = fw.load_state(self._state_path)

        with self._com_client_factory() as client:
            refs: list[EmailRef] = client.list_categorized(self._category)
            if not refs:
                return summary

            if self._job is not None:
                self._job.emails_total = len(refs)

            for i, ref in enumerate(refs):
                if self._job is not None and self._job.cancel_requested:
                    try:
                        fw.save_state(self._state_path, state)
                    except OSError:
                        log.debug("outlook-import: state save at cancel failed", exc_info=True)
                    raise ImportCancelled()

                if self._job is not None:
                    self._job.set_current(ref.folder, ref.subject)

                try:
                    action = self._process_email(ref, state, client)
                except Exception as exc:  # noqa: BLE001
                    log.warning(
                        "outlook-import: email failed: %s / %s: %s",
                        ref.folder, ref.subject, exc,
                    )
                    err_entry = {
                        "folder": ref.folder,
                        "subject": ref.subject,
                        "error": str(exc),
                    }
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

                # Persist state every 10 emails so a mid-run crash costs at
                # most 10 emails of redo work.
                if (i + 1) % 10 == 0:
                    try:
                        fw.save_state(self._state_path, state)
                    except OSError:
                        log.debug("outlook-import: periodic state save failed", exc_info=True)

        # Final state write — best-effort, no-raise.
        try:
            fw.save_state(self._state_path, state)
        except OSError as exc:
            summary.errors.append({"stage": "state_save", "error": str(exc)})
            log.warning("outlook-import: state save failed: %s", exc)

        return summary

    def _process_email(
        self,
        ref: EmailRef,
        state: fw.ImportState,
        client: OutlookCOMClient,
    ) -> str:
        """Import a single email. Returns "imported" / "skipped".
        Raises on unrecoverable per-email errors (caller logs + continues)."""
        # Drop DASL LIKE false-positives: the COM search matched
        # ``Keywords LIKE '%category%'`` which can hit a category whose name
        # merely CONTAINS the target. Re-check exact membership.
        if ref.categories and not is_category_match(ref.categories, self._category):
            return "skipped"

        # Incremental skip: emails are immutable, so presence in state means
        # we already ingested this exact email. No last_modified compare.
        if state.get(ref.uid) is not None:
            return "skipped"

        raw = client.get_email(ref.entry_id, ref.store_id)
        converted = convert_email(raw)

        filename = fw.derive_email_filename(
            subject=raw.get("subject") or ref.subject,
            received=raw.get("received") or ref.received,
            uid=ref.uid,
        )
        target = fw.write_email_to_inbox(
            self._writer,
            filename=filename,
            markdown=converted.markdown,
            inbox_prefix=self._inbox_prefix,
        )
        state.put(
            ref.uid,
            filename=f"{filename}.md",
            received=raw.get("received") or ref.received,
        )

        if self._activity is not None:
            try:
                self._activity.log(
                    category="knowledge",
                    action="outlook_email_imported",
                    summary=f"Imported email: {ref.subject}",
                    details={
                        "subject": ref.subject,
                        "folder": ref.folder,
                        "target": target,
                        "warnings": converted.warnings,
                    },
                    importance="low",
                )
            except Exception:
                log.debug("outlook-import: activity log failed", exc_info=True)

        return "imported"

    def _maybe_fire_progress_pulse(self) -> None:
        """Fire a batched progress event at a batch boundary. Medium
        importance so the /activity toaster surfaces it. Adaptive batch keeps
        ~20 pulses per import regardless of size."""
        if self._job is None or self._activity is None:
            return
        processed = self._job.emails_processed
        total = self._job.emails_total
        if total <= 0 or processed <= 0:
            return
        batch = max(5, total // 20)
        if processed % batch != 0 and processed != total:
            return
        try:
            self._activity.log(
                category="knowledge",
                action="outlook_import_progress",
                summary=(
                    f"Outlook: imported {self._job.emails_imported}/{total} emails "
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
        except Exception:
            log.debug("outlook-import: progress pulse log failed", exc_info=True)

    # ── observability helpers ────────────────────────────────────────

    async def _activity_log(
        self,
        *,
        category: str,
        action: str,
        summary: str,
        importance: str,
        details: dict | None = None,
    ) -> None:
        if self._activity is None:
            return
        try:
            self._activity.log(
                category=category,
                action=action,
                summary=summary,
                details=details or {},
                importance=importance,
            )
        except Exception:
            log.debug("outlook-import: activity log failed", exc_info=True)

    async def _record_decision(
        self,
        summary: ImportSummary,
        *,
        contract_result: str,
        rationale: str = "",
    ) -> None:
        if self._decisions is None:
            return
        try:
            await self._decisions.record(
                actor="plugin:outlook-import",
                action_type="outlook_import",
                action_target=self._category,
                contract_action="write_vault",
                contract_result=contract_result,
                triggered_by="plugin",
                rationale=rationale or self._rationale(summary),
                details=summary.to_dict(),
            )
        except Exception:
            log.debug("outlook-import: decision record failed", exc_info=True)

    def _rationale(self, summary: ImportSummary) -> str:
        parts = [
            f"category={self._category}",
            f"imported {summary.emails_imported}",
            f"skipped {summary.emails_skipped}",
        ]
        if summary.errors:
            parts.append(f"errors {len(summary.errors)}")
        return "; ".join(parts)

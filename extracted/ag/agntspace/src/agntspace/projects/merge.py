"""Merge one project into another, including the ledger.

The survivor is the project the caller names as ``into``. Order is the
merchant-merge order: retag the ledger first, then the files. A failure
after the ledger move leaves rows pointing at the survivor, and a retry
is a no-op on rows that already moved.

Markdown under finance/ is the continuously materialized mirror. It is
patched when a file already exists. A missing mirror is not invented.
"""

from __future__ import annotations

import logging
from typing import Any

from agntspace.finance.storage import rewrite_project_mirrors
from agntspace.infra.sync_offload import run_sync_service
from agntspace.projects.service import ProjectMergeError, ProjectService

log = logging.getLogger(__name__)


async def merge_projects(
    *,
    projects: ProjectService,
    source: str,
    into: str,
    ledger: Any = None,
    merchants: Any = None,
    kanban: Any = None,
    focus: Any = None,
) -> dict:
    """Fold ``source`` into ``into``. Raises :class:`ProjectMergeError` when refused.

    Ledger, merchant defaults, kanban boards, project files, wiki pages,
    and focus sessions all move. ``project_source`` on ledger rows is left
    as it was. Returns measured counts.
    """
    source = (source or "").strip()
    into = (into or "").strip()
    if not source or not into or source == into:
        raise ProjectMergeError(
            "same_project",
            "Choose two different projects. Nothing was merged.",
        )

    source_doc = projects.get_project(source)
    into_doc = projects.get_project(into)
    if into_doc is None:
        raise ProjectMergeError(
            "not_found",
            f"No project '{into}'. Nothing was merged.",
            slug=into,
        )
    resuming = source_doc is None and projects.merge_recorded(into, source)
    if source_doc is None and not resuming:
        raise ProjectMergeError(
            "not_found",
            f"No project '{source}'. Nothing was merged.",
            slug=source,
        )

    ledger_counts = {
        "transactions": 0,
        "line_items": 0,
        "budgets": 0,
        "budgets_combined": 0,
        "budget_conflicts": [],
        "txn_ids": [],
        "txn_dates": {},
    }
    if ledger is not None:
        ledger_counts = await ledger.retag_project(source, into)

    merchant_slugs: list[str] = []
    if merchants is not None:
        merchant_slugs = list(await merchants.retag_default_project(source, into))

    mirrors = {"updated": 0, "failed": 0}
    if ledger_counts.get("txn_dates") or merchant_slugs:
        mirrors = await run_sync_service(
            rewrite_project_mirrors,
            projects._reader,  # noqa: SLF001 — the service's own reader
            projects._writer,  # noqa: SLF001
            txn_dates=dict(ledger_counts.get("txn_dates") or {}),
            merchant_slugs=merchant_slugs,
            old_slug=source,
            new_slug=into,
        )

    kanban_boards = 0
    if kanban is not None:
        kanban_boards = int(await kanban.retag_project(source, into))

    if resuming:
        file_result = {
            "source_title": source,
            "into_title": str(into_doc.metadata.get("title") or into),
            "folded": False,
            "files_moved": 0,
            "task_renames": {},
        }
    else:
        file_result = await run_sync_service(projects.merge_into, source, into)

    task_renames = dict(file_result.get("task_renames") or {})
    task_renames.update(await run_sync_service(projects.pending_task_renames, into))
    focus_counts = {"sessions": 0, "tasks_renamed": 0}
    if focus is not None:
        focus_counts = await focus.retag_project(source, into, task_renames)
    if task_renames:
        await run_sync_service(
            projects.clear_task_renames, into, list(task_renames.values()),
        )

    result = {
        "merged": True,
        "source": source,
        "into": into,
        "source_title": file_result.get("source_title") or source,
        "into_title": file_result.get("into_title") or str(into_doc.metadata.get("title") or into),
        "transactions": int(ledger_counts.get("transactions") or 0),
        "line_items": int(ledger_counts.get("line_items") or 0),
        "budgets": int(ledger_counts.get("budgets") or 0),
        "budgets_combined": int(ledger_counts.get("budgets_combined") or 0),
        "budget_conflicts": list(ledger_counts.get("budget_conflicts") or []),
        "merchants": len(merchant_slugs),
        "mirrors_updated": int(mirrors.get("updated") or 0),
        "mirrors_failed": int(mirrors.get("failed") or 0),
        "files_moved": int(file_result.get("files_moved") or 0),
        "tasks_renamed": len(task_renames),
        "kanban_boards": kanban_boards,
        "focus_sessions": int(focus_counts.get("sessions") or 0),
        "resumed": resuming,
    }
    log.info(
        "Merged project %s into %s (%s transactions, %s line items, %s files)",
        source, into, result["transactions"], result["line_items"], result["files_moved"],
    )
    return result

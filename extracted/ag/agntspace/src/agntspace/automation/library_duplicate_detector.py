"""Library files a base holds more than once (Rule 21, 2026-11-24).

Until the content index existed (``kb/library_index.py``) ingest filed a
returning file again whenever its name, its month or its modified time had
changed. Those copies are still on disk: on the owner's wiki, 29 files held 2
to 10 times in the main base, 70 extra copies, 94 MB.

This scan files ONE card per base, not one per file: the decision is the same
for every group ("keep one copy of each"), and seventy cards for one decision
is the babysitting Rule 12 exists to remove. Approving runs
``KnowledgeBaseService.fold_library_duplicates``: wiki pages and records that
point at a spare copy are pointed at the copy that stays, then the spare
copies are MOVED to the base's archive folder. Nothing is unlinked.

Deterministic: the index groups files by SHA-256. No model is asked.
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any

from agntspace.automation.capability_proposals import (
    list_pending,
    stable_proposal_id,
    write_proposal,
)

log = logging.getLogger(__name__)

LIBRARY_DUPLICATES_KIND = "library-duplicates"


def _megabytes(size: int) -> str:
    return f"{size / 1_000_000:.1f} MB"


def _count(number: int, one: str, many: str) -> str:
    return f"{number} {one if number == 1 else many}"


class LibraryDuplicateDetector:
    """Heartbeat-driven. One proposal per base that holds a file twice."""

    def __init__(self, vault_dir: Path, kb_service, *, config: dict | None = None):
        self._vault_dir = Path(vault_dir)
        self._kb = kb_service
        self._config = dict(config or {})
        self._activity = None

    @property
    def _own(self) -> dict:
        block = self._config.get("library_duplicates")
        return block if isinstance(block, dict) else {}

    @property
    def enabled(self) -> bool:
        return bool(self._own.get("enabled", True))

    @property
    def cadence_hours(self) -> int:
        return int(self._own.get("cadence_hours", self._config.get("cadence_hours", 24)))

    def find(self) -> list[dict[str, Any]]:
        """One summary per base with at least one spare copy."""
        out: list[dict[str, Any]] = []
        try:
            slugs = [kb["slug"] for kb in self._kb.list_kbs()]
        except Exception:
            log.debug("library-duplicates: could not list bases", exc_info=True)
            return out
        for slug in slugs:
            try:
                summary = self._kb.library_duplicates(slug)
            except Exception:
                log.debug("library-duplicates: scan failed for %s", slug, exc_info=True)
                continue
            if summary.get("extra_copies", 0) > 0:
                out.append(summary)
        return out

    async def detect_and_propose(self) -> dict[str, Any]:
        if not self.enabled:
            return {"skipped": "disabled", "bases_found": 0, "proposals_written": 0}
        found = await asyncio.to_thread(self.find)
        try:
            pending_ids = {p.proposal_id for p in list_pending(self._vault_dir, LIBRARY_DUPLICATES_KIND)}
        except OSError:
            log.debug("library-duplicates: could not read pending proposals", exc_info=True)
            pending_ids = set()
        written = skipped_dedup = 0
        for summary in found:
            pid = stable_proposal_id(LIBRARY_DUPLICATES_KIND, summary["kb"])
            if pid in pending_ids:
                skipped_dedup += 1
                continue
            proposal, err = write_proposal(
                self._vault_dir,
                LIBRARY_DUPLICATES_KIND,
                target=summary["kb"],
                title=(
                    f'{_count(summary["groups"], "file", "files")} in "{summary["kb"]}" '
                    f'{"is" if summary["groups"] == 1 else "are"} held more than once '
                    f'({_count(summary["extra_copies"], "spare copy", "spare copies")}, '
                    f'{_megabytes(summary["extra_bytes"])})'
                ),
                description=self._describe(summary),
                rationale=(
                    "Ingest filed a returning file again whenever its name, its month or its modified "
                    "time had changed. Since 2026-11-24 a file is recognised by its bytes, so no new "
                    "copy is made; these are the copies made before."
                ),
                proposed_by="library-duplicate-detect",
                examples=[" | ".join(group) for group in summary["examples"]],
                payload=summary,
            )
            if proposal is not None:
                written += 1
            else:
                log.debug("library-duplicates: proposal write failed: %s", err)
        return {"bases_found": len(found), "proposals_written": written, "skipped_dedup": skipped_dedup}

    def _describe(self, summary: dict[str, Any]) -> str:
        lines = [
            f'{_count(summary["groups"], "file", "files")} in the library of "{summary["kb"]}" '
            f'{"is" if summary["groups"] == 1 else "are"} held more than once: '
            f'{_count(summary["extra_copies"], "copy", "copies")} beyond one each, {_megabytes(summary["extra_bytes"])}.',
        ]
        links = summary.get("links_to_repoint", 0)
        if links:
            lines.append(
                f'{_count(links, "wiki page links", "wiki pages link")} to a copy that would move; '
                "each link would be changed to the copy that stays. The files are identical, so the pages show the same thing."
            )
        lines += ["", "Examples (each line is one file and where its copies are):"]
        lines += [f"- {' | '.join(group)}" for group in summary["examples"]]
        return "\n".join(lines)

"""Materialised markdown mirror of the judgement half of the Investor store.

SQL is the source of truth (Requirement 1); this is its always-fresh generated
mirror, so the vault stays browsable in Obsidian exactly like every other
subsystem. Only the **judgement, narrative, user-authored** rows get a mirror —
theses. Facts and timeseries (transactions, lots, prices, FX, valuation runs)
deliberately do not: they are machine-derived, they change constantly, and a
markdown copy of them would be a second truth that goes stale between writes.

Two constraints make this non-obvious, and both are binding:

**Mtime must be preserved.** Three readers key off file mtime — search
re-indexes on an mtime fast path, the knowledge-graph incremental build skips
unchanged-mtime files, and `/recent` sorts by it. A naive full regen resets
every mtime and produces a spurious full reindex, a full graph rebuild, and a
`/recent` in which everything looks just-edited. So the write is INCREMENTAL
(content-compared, skipped when identical) and stamps `os.utime` to the row's
own `updated_at`.

**Frontmatter is EMITTED, never interpolated.** A thesis title is free text the
user typed; an f-string breaks the moment it contains a quote, a colon-space, a
leading dash or a newline. Titles like `Yu-Ting "Alyssa" Peng` have already
corrupted three other subsystems this way. Everything goes through
``dump_frontmatter_block`` with real Python objects.
"""

from __future__ import annotations

import logging
import os
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from agntspace.vault.reader import dump_frontmatter_block

if TYPE_CHECKING:
    from collections.abc import Iterable

log = logging.getLogger(__name__)

__all__ = ["thesis_markdown", "materialize_theses"]

# Under the investor tree, alongside the rest of the user's money records.
_SUBDIR = "theses"


def _stamp(value: str) -> float | None:
    """`updated_at` -> a POSIX timestamp for os.utime, or None if unusable."""
    text = str(value or "").strip()
    if not text:
        return None
    try:
        return datetime.fromisoformat(text).timestamp()
    except ValueError:
        try:
            return datetime.fromisoformat(f"{text[:10]}T00:00:00+00:00").timestamp()
        except ValueError:
            return None


def thesis_markdown(thesis: Any, falsifiers: Iterable[Any], entries: Iterable[Any]) -> str:
    """One thesis as a markdown document.

    The journal renders as prose rather than a table because it is meant to be
    READ — years later, by someone deciding whether the reasoning still holds.
    """
    front = {
        "title": str(getattr(thesis, "title", "") or "") or "Investment thesis",
        "type": "investment-thesis",
        "thesis_id": str(getattr(thesis, "thesis_id", "") or ""),
        "instrument_id": str(getattr(thesis, "instrument_id", "") or ""),
        "status": str(getattr(thesis, "status", "") or ""),
        "opened_date": str(getattr(thesis, "opened_date", "") or ""),
        "closed_date": str(getattr(thesis, "closed_date", "") or ""),
        # Rule 4: agent-authored, and it says which agent.
        "author": "agent",
        "agent": "investor",
        "date": str(getattr(thesis, "opened_date", "") or ""),
        # The mirror is GENERATED. Saying so in the file itself is what stops
        # someone editing it and expecting the edit to survive.
        "generated": True,
        "source": "investor.db:investor_theses",
    }
    parts = [dump_frontmatter_block(front), ""]

    body = str(getattr(thesis, "body_md", "") or "").strip()
    if body:
        parts += ["## The case", "", body, ""]

    falsifier_rows = list(falsifiers)
    if falsifier_rows:
        parts += ["## What would prove this wrong", ""]
        for f in falsifier_rows:
            status = str(getattr(f, "status", "") or "open")
            mark = {"tripped": "**TRIPPED**", "retired": "_retired_"}.get(status, "open")
            checked = str(getattr(f, "last_checked", "") or "never checked")
            parts.append(
                f"- [{mark}] {getattr(f, 'statement', '')} "
                f"_(every {getattr(f, 'cadence_days', 90)}d; last checked {checked})_"
            )
        parts.append("")

    entry_rows = list(entries)
    if entry_rows:
        parts += [
            "## Journal",
            "",
            "_Append-only. A correction is a new entry, never an edit._",
            "",
        ]
        for e in entry_rows:
            verdict = str(getattr(e, "verdict", "") or "")
            head = f"### {getattr(e, 'entry_date', '')} — {getattr(e, 'kind', '')}"
            if verdict:
                head += f" ({verdict})"
            parts += [head, "", str(getattr(e, "rationale", "") or ""), ""]
            snapshot = getattr(e, "valuation_snapshot", None) or {}
            if isinstance(snapshot, dict) and snapshot.get("value"):
                # The snapshot is what stops a later reader judging with
                # hindsight, so it belongs in the readable document too.
                parts.append(
                    f"_Portfolio at the time: {snapshot.get('value')} "
                    f"{snapshot.get('currency', '')} as of {snapshot.get('as_of', '')}._"
                )
                parts.append("")
    return "\n".join(parts).rstrip() + "\n"


async def materialize_theses(store: Any, writer: Any, *, vault_dir: Path | str) -> dict:
    """Write every thesis to `finance/theses/<id>.md`, incrementally.

    Returns TRUE counts (Rule 20): how many were walked, written and skipped.
    ``skipped`` is the number whose content was byte-identical — the whole
    point of the incremental path, and the number that should dominate on a
    steady-state vault.
    """
    if store is None:
        return {"walked": 0, "written": 0, "skipped": 0}

    root = Path(vault_dir) / "agntspace-finance" / _SUBDIR
    walked = written = skipped = 0
    try:
        page = await store.list_theses(limit=500)
    except Exception:
        log.debug("investor-mirror: listing failed", exc_info=True)
        return {"walked": 0, "written": 0, "skipped": 0}

    for thesis in page.get("items") or []:
        walked += 1
        try:
            text = thesis_markdown(
                thesis,
                await store.list_falsifiers(thesis_id=thesis.thesis_id),
                await store.list_entries(thesis_id=thesis.thesis_id),
            )
        except Exception:
            log.debug("investor-mirror: render failed", exc_info=True)
            continue

        path = root / f"{thesis.thesis_id}.md"
        try:
            existing = path.read_text(encoding="utf-8") if path.is_file() else None
        except OSError:
            existing = None
        if existing == text:
            # Byte-identical: do NOT rewrite. Touching it would reset the
            # mtime and trigger a needless reindex + graph rebuild.
            skipped += 1
            continue

        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            if writer is not None:
                await writer.awrite(
                    f"finance/{_SUBDIR}/{thesis.thesis_id}.md",
                    text,
                    trust_reason="investor_thesis_mirror",
                )
            else:
                path.write_text(text, encoding="utf-8")
            written += 1
        except Exception:
            log.debug("investor-mirror: write failed for %s", path, exc_info=True)
            continue

        # Stamp the row's own updated_at so the three mtime readers see the
        # truth rather than "everything changed just now".
        stamp = _stamp(getattr(thesis, "updated_at", "")) or _stamp(
            getattr(thesis, "opened_date", "")
        )
        if stamp is not None:
            try:
                os.utime(path, (stamp, stamp))
            except OSError:
                log.debug("investor-mirror: utime failed for %s", path, exc_info=True)

    return {"walked": walked, "written": written, "skipped": skipped}

"""Pseudo-entity stub detector — wiki pages whose TITLE is a description, not
a thing.

**The gap this closes** (Rule 21). The compile pass creates a stub whenever a
source mentions an entity without describing it; a later source fills it. That
loop assumes the title names something a future source could talk ABOUT.

A meaningful minority of them do not. Sampled from the live vault 2026-07-29,
alongside real entities (``Skandia``, ``Vanguard``, ``Starship``,
``Anders Hammarbäck``)::

    What household maintenance tasks are about
    Explanation of plumbing system layout concepts
    Example of a compact timber cabin
    Implied role from the image
    Template for play button icons
    Bild av Räcke på Toholmsvägen 16

These come from image ingest, where the vision model described the picture
instead of naming an entity in it. No source will ever "describe" *Implied role
from the image*, because there is no referent — so the article can never be
filled, never leaves the stub backlog, and is re-offered on every sweep for the
life of the vault.

**This is the cont.-21 junk class in a costume its gate misses.** That session
deleted 15 articles titled with the prompt's own placeholder text (``Full name
and role``) and added those phrases to ``junk-patterns.yaml``. The titles here
are different: grammatical, plausible, and specific enough to look real. A
literal phrase list will not catch them; a shape will.

**Two signals, both required**, because either alone is wrong:

* the title reads as a DESCRIPTION (leading interrogative, or an "of/for"
  descriptor frame) — patterns live in YAML, per language (Rules 11, 12); and
* the article is still an unfilled stub after ``min_age_days``.

Age is what turns a suspicion into evidence. A descriptive title on a page that
later filled with real prose was simply an awkward name for a real subject —
not this bug. Only a title with no referent stays empty indefinitely.

**Approval is an acknowledgement, not a deletion.** Deleting is what the user
usually wants, but ``delete_article`` is a hard ``unlink()`` with no archive,
and a detector that silently destroys pages on a one-click approve is not a
trade this can make on the user's behalf (Rule 16 — do not imply a repair that
is not performed). The card names the paths and the manual step.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from agntspace.automation.capability_proposals import (
    list_pending,
    stable_proposal_id,
    write_proposal,
)
from agntspace.text.descriptive_titles import (
    merge_pattern_blocks,
    norm_title,
    title_looks_descriptive,
)

log = logging.getLogger(__name__)

KIND = "pseudo-entity-stub"


@dataclass
class PseudoEntityFinding:
    """One article whose title names no referent."""

    path: str
    title: str
    kb: str
    matched_rule: str
    age_days: float


# The classifier itself lives in ``text.descriptive_titles`` (2026-08-23) so the
# extraction-time gate in ``kb.service`` and this detector run ONE function
# over ONE YAML — re-exported here under the original names for callers/tests.
_norm = norm_title  # noqa: E305 — back-compat alias

def _age_days(value: Any, now: datetime) -> float | None:
    """Age in days from a frontmatter date, or None when unparseable."""
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, str) and value.strip():
        raw = value.strip().replace("Z", "+00:00")
        for candidate in (raw, raw[:19], raw[:10]):
            try:
                dt = datetime.fromisoformat(candidate)
                break
            except ValueError:
                continue
        else:
            return None
    else:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return max(0.0, (now - dt).total_seconds() / 86400.0)


def find_pseudo_entity_stubs(
    articles: list[dict[str, Any]],
    *,
    patterns: dict[str, list[str]],
    min_age_days: float,
    max_title_words: int = 7,
    now: datetime | None = None,
) -> list[PseudoEntityFinding]:
    """Pure analysis. ``articles`` carry ``path``, ``title``, ``kb``,
    ``is_stub`` and ``date_created``.

    An article with an UNPARSEABLE date is skipped rather than assumed old.
    Assuming old would flag every article whose frontmatter this code cannot
    read, which is a fabrication risk dressed as a default (Rule 16).
    """

    now = now or datetime.now(UTC)
    out: list[PseudoEntityFinding] = []
    for art in articles or []:
        if not art.get("is_stub"):
            continue
        title = str(art.get("title") or "")
        rule = title_looks_descriptive(title, patterns, max_words=max_title_words)
        if rule is None:
            continue
        age = _age_days(art.get("date_created"), now)
        if age is None or age < min_age_days:
            continue
        out.append(
            PseudoEntityFinding(
                path=str(art.get("path") or ""),
                title=title,
                kb=str(art.get("kb") or ""),
                matched_rule=rule,
                age_days=round(age, 1),
            )
        )
    # Oldest first: the longer a page has sat empty, the stronger the evidence
    # that nothing will ever fill it.
    out.sort(key=lambda f: (-f.age_days, f.path))
    return out


class PseudoEntityDetector:
    """Heartbeat-driven. Construct at boot, call ``detect_and_propose()``.

    **Stateless** — the proposal id is derived from the article path, so
    re-running on an unchanged vault rewrites the same entries and reports no
    new work.
    """

    def __init__(
        self,
        vault_dir: Path,
        article_provider,
        *,
        config: dict | None = None,
    ):
        self._vault_dir = Path(vault_dir)
        # Injected so the pure analysis above stays the whole contract.
        self._article_provider = article_provider
        self._config = dict(config or {})

    @property
    def enabled(self) -> bool:
        return bool(self._config.get("enabled", True))

    @property
    def cadence_hours(self) -> int:
        return int(self._config.get("cadence_hours", 24))

    @property
    def min_age_days(self) -> float:
        return float(self._config.get("min_age_days", 14))

    @property
    def max_proposals_per_run(self) -> int:
        return int(self._config.get("max_proposals_per_run", 10))

    @property
    def max_title_words(self) -> int:
        return int(self._config.get("max_title_words", 7))

    @property
    def patterns(self) -> dict[str, list[str]]:
        """The detector's FULL pattern set: the shared shape-only block plus
        ``detector_only_patterns`` — rules that are only safe WITH the age
        evidence this detector has (a title that is still a stub after
        ``min_age_days``). The extraction-time gate in ``kb.service`` runs
        the shared block alone; see text/descriptive_titles.py."""
        return merge_pattern_blocks(
            self._config.get("descriptive_title_patterns"),
            self._config.get("detector_only_patterns"),
        )

    def _fetch_articles(self) -> list[dict[str, Any]]:
        try:
            return list(self._article_provider() or [])
        except Exception:
            log.debug("pseudo-entity: article provider failed", exc_info=True)
            return []

    async def detect_and_propose(self) -> dict[str, Any]:
        if not self.enabled:
            return {
                "skipped": "disabled",
                "articles_scanned": 0,
                "found": 0,
                "proposals_written": 0,
                "suppressed_by_cap": 0,
            }
        if not self.patterns:
            # An empty pattern block would make every run report a clean vault.
            # Say so instead — a guard whose input can be empty is a no-op, and
            # silence here is indistinguishable from success.
            log.warning(
                "pseudo-entity: no descriptive_title_patterns configured — "
                "the scan cannot find anything; check the skill YAML",
            )
            return {
                "skipped": "no_patterns",
                "articles_scanned": 0,
                "found": 0,
                "proposals_written": 0,
                "suppressed_by_cap": 0,
            }

        articles = self._fetch_articles()
        findings = find_pseudo_entity_stubs(
            articles,
            patterns=self.patterns,
            min_age_days=self.min_age_days,
            max_title_words=self.max_title_words,
        )

        cap = max(0, self.max_proposals_per_run)
        selected = findings[:cap]
        # Rule 20: the cap bounds what is WRITTEN, never what is reported.
        suppressed = len(findings) - len(selected)

        try:
            pending_ids = {p.proposal_id for p in list_pending(self._vault_dir, KIND)}
        except OSError:
            log.debug("pseudo-entity: could not read pending proposals", exc_info=True)
            pending_ids = set()

        written = 0
        skipped_dedup = 0
        for finding in selected:
            pid = stable_proposal_id(KIND, finding.path)
            if pid in pending_ids:
                skipped_dedup += 1
                continue
            _proposal, err = write_proposal(
                self._vault_dir,
                KIND,
                target=finding.path,
                title=f'"{finding.title}" names a description, not a thing',
                description=(
                    f"This page has been an empty stub for {finding.age_days:.0f} days. "
                    "Its title describes what a source SAID about something rather than "
                    "naming the thing, so no future source can fill it — there is no "
                    "referent to describe."
                ),
                rationale=(
                    "Image ingest sometimes records the vision model's description of a "
                    "picture as if it were an entity name. The compile pass then creates "
                    "a stub for it and re-offers that stub on every sweep, forever, "
                    "because nothing can ever match it."
                ),
                proposed_by="pseudo-entity-detect",
                examples=[finding.path],
                payload={
                    "path": finding.path,
                    "title": finding.title,
                    "kb": finding.kb,
                    "age_days": finding.age_days,
                    "matched_rule": finding.matched_rule,
                },
            )
            if err:
                log.warning("pseudo-entity: could not write proposal for %s: %s",
                            finding.path, err)
                continue
            written += 1

        if suppressed:
            log.info(
                "pseudo-entity: %d found, %d written (cap %d), %d suppressed",
                len(findings), written, cap, suppressed,
            )
        return {
            "articles_scanned": len(articles),
            "found": len(findings),
            "proposals_written": written,
            "skipped_dedup": skipped_dedup,
            "suppressed_by_cap": suppressed,
        }

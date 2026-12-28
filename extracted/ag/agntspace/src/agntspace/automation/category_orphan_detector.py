"""Category-orphan detector — Rule 21 eyes for the finance taxonomy.

The ledger can carry category slugs the taxonomy doesn't own (bulk imports
are the canonical source: the ENTI historical import left ~160 such slugs,
some with 900+ line items). The /finance/categories orphan panel is the
pull-surface; this detector is the PUSH half of the eyes-mouth loop: it
scans on the heartbeat cadence and files the highest-usage orphans as
``category-orphan`` proposals in the unified /proposals inbox, so the gap
reaches the user instead of waiting to be noticed (Rule 21: no silent
gaps).

Approval adopts the slug through
``finance.category_service.adopt_orphan`` — the SAME orchestration the
UI and the ``manage_categories`` agent tool use — creating the category
with a draft description (and, for slugs whose raw ledger form differs
from the normalized form, retagging the ledger + knowledge graph like a
rename). Rejection dismisses the pending file; like its sibling
detectors, the orphan re-proposes at the next cadence while the gap
still exists (dismiss ≠ never-again — the honest semantics for a gap
that is still real).

Strategy (thresholds, cadence, caps, the draft-description template)
lives in ``defaults/skills/_meta/category-orphan-detect/config/detect.yaml``
(Rule 12); this module is the deterministic engine. No LLM anywhere.
"""

from __future__ import annotations

import logging
from typing import Any

from agntspace.automation.capability_proposals import (
    get_proposal,
    list_pending,
    reject_proposal,
    stable_proposal_id,
    write_proposal,
)
from agntspace.finance import categories as category_config
from agntspace.finance.categories import CategoryConfigError

log = logging.getLogger(__name__)

_KIND = "category-orphan"

_DEFAULT_DESCRIPTION_TEMPLATE = (
    "Historical ledger category '{slug}' ({line_items} line items). "
    "Refine this description so the classifier routes future receipts "
    "correctly."
)


class CategoryOrphanDetector:
    """Heartbeat-driven scan: orphan ledger slugs → capability proposals.

    Exposes ``enabled`` / ``cadence_hours`` for the heartbeat's shared
    cadence gate (the heartbeat owns the throttle, mirroring the sibling
    detectors).
    """

    def __init__(
        self,
        vault_dir,
        *,
        skills: Any,
        ledger: Any,
        config: dict | None = None,
    ) -> None:
        self._vault_dir = vault_dir
        self._skills = skills
        self._ledger = ledger
        self._config = config or {}
        self._activity = None  # set by main.py wiring

    # ── Config properties (heartbeat reads these; YAML is the strategy) ──

    @property
    def enabled(self) -> bool:
        return bool(self._config.get("enabled", True))

    @property
    def cadence_hours(self) -> float:
        return float(self._config.get("cadence_hours", 24))

    @property
    def skip_if_pending(self) -> bool:
        return bool(self._config.get("skip_if_pending", True))

    @property
    def min_line_items(self) -> int:
        return int(self._config.get("min_line_items", 20))

    @property
    def max_proposals_per_cycle(self) -> int:
        return int(self._config.get("max_proposals_per_cycle", 5))

    def _draft_description(self, slug: str, line_items: int) -> str:
        template = str(
            self._config.get("draft_description_template")
            or _DEFAULT_DESCRIPTION_TEMPLATE,
        )
        try:
            return template.format(slug=slug, line_items=line_items)
        except Exception:
            return _DEFAULT_DESCRIPTION_TEMPLATE.format(
                slug=slug, line_items=line_items,
            )

    async def detect_and_propose(self) -> dict:
        """One scan. Deterministic, never raises, returns a report dict."""
        report: dict[str, Any] = {
            "orphans_seen": 0,
            "proposals_written": 0,
            "skipped_dedup": 0,
            "skipped_below_threshold": 0,
            "skipped_invalid": 0,
            "capped": 0,
        }
        if not self.enabled:
            report["disabled"] = True
            return report
        if getattr(self._ledger, "privacy_withheld", False) is True:
            # No scan, proposal or retirement may be inferred from withheld rows.
            return {"skipped": "strictly_private", "proposals_written": 0}
        try:
            from agntspace.finance.category_service import (
                CategoryViewUnavailable,
                build_categories_view,
            )

            try:
                view = await build_categories_view(
                    self._skills, self._ledger, include_usage=True,
                )
            except CategoryViewUnavailable as exc:
                report["error"] = f"taxonomy_unavailable:{exc.reason}"
                return report

            orphans = list(view.get("orphans") or [])
            usage = view.get("usage") or {}
            taxonomy = {c["slug"] for c in view.get("categories", [])}
            report["orphans_seen"] = len(orphans)
            if not orphans:
                return report

            existing_ids = set()
            if self.skip_if_pending:
                existing_ids = {
                    p.proposal_id for p in list_pending(self._vault_dir, _KIND)
                }

            # Highest-usage first — the drip (max_proposals_per_cycle) should
            # spend itself on the orphans that matter most.
            orphans.sort(
                key=lambda s: -int((usage.get(s) or {}).get("line_items", 0)),
            )

            written = 0
            for slug in orphans:
                counts = usage.get(slug) or {}
                line_items = int(counts.get("line_items", 0))
                if line_items < self.min_line_items:
                    report["skipped_below_threshold"] += 1
                    continue
                try:
                    normalized = category_config.validate_slug(slug)
                except CategoryConfigError:
                    # Placeholder-ish / unnormalizable slugs ("n/a", reserved
                    # words) can never become categories — not a proposable gap.
                    report["skipped_invalid"] += 1
                    continue
                if self.skip_if_pending and (
                    stable_proposal_id(_KIND, slug) in existing_ids
                ):
                    report["skipped_dedup"] += 1
                    continue
                if written >= self.max_proposals_per_cycle:
                    report["capped"] += 1
                    continue

                retag_only = normalized in taxonomy
                if retag_only:
                    title = (
                        f"Reattach ledger category '{slug}' to "
                        f"'{normalized}' ({line_items} line items)"
                    )
                    description = (
                        f"The ledger tags {line_items} line item(s) with "
                        f"'{slug}', which is not in the taxonomy — but its "
                        f"normalized form '{normalized}' is. Approving "
                        "retags those rows (and the knowledge graph) onto "
                        f"'{normalized}'."
                    )
                else:
                    title = (
                        f"Add expense category '{normalized}' "
                        f"({line_items} line items)"
                    )
                    description = (
                        f"The ledger tags {line_items} line item(s) with "
                        f"'{slug}', but the taxonomy has no such category — "
                        "so the classifier can never route new receipts "
                        "there and reports group it under nothing. "
                        "Approving adds it with a draft description you "
                        "can refine at /finance/categories."
                    )

                proposal, err = write_proposal(
                    self._vault_dir, _KIND,
                    target=slug,
                    title=title,
                    description=description,
                    rationale=(
                        "Rule 21: ledger usage without a taxonomy entry is a "
                        "capability gap — surfaced as a proposal, never "
                        "silently routed around."
                    ),
                    proposed_by="category-orphan-detector",
                    payload={
                        "slug": slug,
                        "normalized_slug": normalized,
                        "already_in_taxonomy": retag_only,
                        "line_items": line_items,
                        "merchants": int(counts.get("merchants", 0)),
                        "budgets": int(counts.get("budgets", 0)),
                        "suggested_description": self._draft_description(
                            slug, line_items,
                        ),
                    },
                )
                if proposal is None:
                    log.debug("category-orphan: write failed for %s: %s", slug, err)
                    continue
                written += 1
                self._log_proposed(slug, normalized, line_items)

            report["proposals_written"] = written
            return report
        except Exception:
            log.exception("category-orphan detector scan failed")
            report["error"] = "scan_failed"
            return report

    def _log_proposed(self, slug: str, normalized: str, line_items: int) -> None:
        if self._activity is None:
            return
        try:
            self._activity.log(
                category="agent",
                action="category_orphan_proposed",
                summary=(
                    f"Proposed adopting orphan ledger category '{slug}' "
                    f"({line_items} line items)"
                ),
                details={"slug": slug, "normalized": normalized, "line_items": line_items},
                importance="medium",
            )
        except Exception:
            log.debug("activity log failed for category_orphan_proposed", exc_info=True)


async def approve_category_orphan_proposal(
    vault_dir,
    proposal_id: str,
    *,
    skills,
    ledger,
    graph=None,
    graph_ready: bool = True,
    activity=None,
    description_override: str | None = None,
) -> tuple[bool, str, dict]:
    """Apply a category-orphan proposal: adopt the slug into the taxonomy.

    Drives ``category_service.adopt_orphan`` — the same orchestration as the
    UI and the agent tool — then consumes the pending file. Payload fields
    are re-validated, never blindly trusted (store contract). Returns
    ``(ok, message, result)``; the route owns HTTP mapping only.
    """
    proposal = get_proposal(vault_dir, _KIND, proposal_id)
    if proposal is None:
        return False, "proposal_not_found", {}
    payload = proposal.payload or {}
    slug = str(payload.get("slug") or proposal.target or "").strip()
    if not slug:
        return False, "proposal_missing_slug", {}
    description = (description_override or "").strip() or str(
        payload.get("suggested_description") or "",
    ).strip()
    if not description:
        description = _DEFAULT_DESCRIPTION_TEMPLATE.format(
            slug=slug, line_items=int(payload.get("line_items", 0)),
        )

    from agntspace.finance import category_service

    try:
        result = await category_service.adopt_orphan(
            skills=skills,
            ledger=ledger,
            graph=graph,
            graph_ready=graph_ready,
            slug=slug,
            description=description,
            activity=activity,
            via="proposal-approve",
        )
    except CategoryConfigError as exc:
        return False, f"{exc.code}: {exc}", {}

    reject_proposal(vault_dir, _KIND, proposal_id)  # consume on success
    verb = "added to the taxonomy" if result.get("created") else "reattached"
    message = f"'{result['slug']}' {verb}"
    if result.get("retagged"):
        message += f" ({result['retagged']['line_items']} line items retagged)"
    return True, message, result

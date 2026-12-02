"""Contact-candidate detector — people you clearly know who have no card.

Rule 21 for the people layer (2026-08-27, people-manager v2): the contacts
collection only knows the people someone TOLD it about (chat upserts,
approved Google proposals). But the knowledge graph already knows who
matters — person entities accumulate mentions and facts from journal,
chat and ingest. A person with real evidence and no contact card is a
capability gap: ``find_contact`` honestly answers "no card" forever while
the graph proves the user talks about them weekly.

Deterministic — registry + collection reads, no LLM. Approve is a REAL
constructive action: it creates the contact card (name + entity link,
``source: agent``) for the user to fill in — creation is non-destructive,
which is what makes a one-click approve offerable at all (contrast
pseudo-entity-stub, whose only repair is a hard delete and therefore
acknowledges instead).

The OWNER is never proposed: the user is the viewpoint of this system,
not an entry in their own address book (user-identity-resolution).

Strategy (thresholds, cadence, flood cap, exclusions) lives in
``defaults/skills/_meta/contact-candidate-detect/config/detect.yaml``.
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

log = logging.getLogger(__name__)

_KIND = "contact-candidate"


class ContactCandidateDetector:
    """Heartbeat-driven scan: carded-evidence persons with no card →
    capability proposals. Exposes ``enabled`` / ``cadence_hours`` for the
    heartbeat's shared cadence gate, like every sibling detector."""

    def __init__(
        self,
        vault_dir,
        *,
        entity_registry: Any = None,
        graph: Any = None,
        people_service: Any = None,
        config: dict | None = None,
    ) -> None:
        self._vault_dir = vault_dir
        self._registry = entity_registry
        self._graph = graph
        self._people = people_service
        self._config = config or {}
        self._activity = None  # set by main.py wiring

    # ── Config properties (YAML is the strategy) ───────────────────────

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
    def min_mentions(self) -> int:
        return int(self._config.get("min_mentions", 5))

    @property
    def min_triples(self) -> int:
        return int(self._config.get("min_triples", 3))

    @property
    def max_proposals_per_cycle(self) -> int:
        return int(self._config.get("max_proposals_per_cycle", 3))

    @property
    def exclude_slugs(self) -> set[str]:
        return {str(s) for s in (self._config.get("exclude_slugs") or [])}

    # ── Scan ───────────────────────────────────────────────────────────

    def _mention_total(self, entity: dict) -> int:
        total = 0
        for bucket in (entity.get("aggregated_mentions") or {}).values():
            try:
                total += int(bucket.get("count") or 0)
            except Exception:  # noqa: BLE001
                continue
        return total

    def _triple_counts(self) -> dict[str, int]:
        """Per-slug triple counts from ONE snapshot (the entity-identity
        service's `_snapshot_triples` + `count_triples_per_slug` shape —
        never a per-candidate graph query)."""
        if self._graph is None:
            return {}
        try:
            from agntspace.memory.entity_identity import count_triples_per_slug
            triples = list(getattr(self._graph, "_triples", None) or [])
            return count_triples_per_slug(triples)
        except Exception:  # noqa: BLE001
            return {}

    def _carded_entities(self) -> set[str]:
        """Entity slugs that already have a contact card — the FULL set
        (PeopleService pages through the collection; a capped page here
        would re-propose carded people past the cap forever, Rule 20)."""
        if self._people is None:
            return set()
        try:
            return set(self._people.carded_entity_slugs())
        except Exception:  # noqa: BLE001
            return set()

    async def detect_and_propose(self) -> dict:
        """One scan. Deterministic, never raises, returns a report dict."""
        report: dict[str, Any] = {
            "persons_seen": 0,
            "candidates": 0,
            "proposals_written": 0,
            "skipped_dedup": 0,
        }
        if not self.enabled:
            report["skipped"] = "disabled"
            return report
        if self._registry is None or self._people is None:
            report["skipped"] = "not_wired"
            return report

        try:
            entities = self._registry.list_all()
        except Exception:  # noqa: BLE001
            log.debug("contact-candidate: registry list failed", exc_info=True)
            report["skipped"] = "registry_error"
            return report

        # ensure_user_identity records the owner's slug at boot; the owner
        # is the viewpoint, never a contact (user-identity-resolution).
        owner_slug = str(getattr(self._graph, "_owner_slug", "") or "")
        carded = self._carded_entities()
        existing_ids: set[str] = set()
        if self.skip_if_pending:
            try:
                existing_ids = {
                    p.proposal_id for p in list_pending(self._vault_dir, _KIND)
                }
            except Exception:  # noqa: BLE001
                existing_ids = set()

        # Strongest evidence first, flood-capped — a big vault surfaces
        # over days, not as one avalanche (category-orphan precedent).
        triple_counts = self._triple_counts()
        candidates: list[tuple[int, int, str, str]] = []
        for ent in entities or []:
            if not isinstance(ent, dict):
                continue
            slug = str(ent.get("slug") or "")
            if not slug or ent.get("entity_type") != "person":
                continue
            if ent.get("status", "active") != "active":
                continue
            report["persons_seen"] += 1
            if slug == owner_slug or slug in self.exclude_slugs or slug in carded:
                continue
            mentions = self._mention_total(ent)
            triples = int(triple_counts.get(slug, 0))
            if mentions < self.min_mentions and triples < self.min_triples:
                continue
            name = str(ent.get("canonical_name") or slug)
            candidates.append((mentions, triples, slug, name))
        report["candidates"] = len(candidates)
        candidates.sort(key=lambda c: (-c[0], -c[1], c[2]))

        for mentions, triples, slug, name in candidates:
            if report["proposals_written"] >= self.max_proposals_per_cycle:
                break
            if stable_proposal_id(_KIND, slug) in existing_ids:
                report["skipped_dedup"] += 1
                continue
            proposal, err = write_proposal(
                self._vault_dir, _KIND,
                target=slug,
                title=f"{name} has no contact card",
                description=(
                    f"\"{name}\" appears in your knowledge graph with real evidence "
                    f"({mentions} recorded mentions, {triples} stored facts) but has "
                    f"no card in the contacts collection — so \"how do I reach "
                    f"{name}?\" can only ever be answered with \"no card\"."
                ),
                rationale=(
                    "Approve creates the contact card (name + entity link, no "
                    "details yet) in the contacts collection for you to fill in "
                    "— creation is non-destructive and fully yours to edit or "
                    "delete. Rejecting dismisses this person; while the evidence "
                    "stays above threshold the detector re-proposes at its next "
                    "cadence."
                ),
                proposed_by="contact-candidate-detector",
                examples=[],
                payload={
                    "entity": slug,
                    "name": name,
                    "mentions": mentions,
                    "triples": triples,
                },
            )
            if proposal is None:
                log.debug("contact-candidate: write failed for %s: %s", slug, err)
                continue
            report["proposals_written"] += 1
            self._log_proposed(slug, name, mentions, triples)
        return report

    def _log_proposed(self, slug: str, name: str, mentions: int, triples: int) -> None:
        if self._activity is None:
            return
        try:
            self._activity.log(
                category="agent",
                action="contact_candidate_proposal",
                summary=f"\"{name}\" is well-evidenced but has no contact card — review at /proposals.",
                details={"entity": slug, "mentions": mentions, "triples": triples},
                importance="medium",
            )
        except Exception:  # noqa: BLE001
            pass


# ── Approval handler ──────────────────────────────────────────────────


def approve_contact_candidate_proposal(
    vault_dir, proposal_id: str, *, people_service: Any = None,
) -> tuple[bool, str, dict[str, Any]]:
    """Approve = CREATE the contact card (name + entity link, source
    ``agent``) via PeopleService. The proposal is consumed only when the
    card actually landed — a failed write leaves it pending rather than
    claiming a card that does not exist (Rule 16)."""
    proposal = get_proposal(vault_dir, _KIND, proposal_id)
    if proposal is None:
        return False, "proposal_not_found", {}
    if people_service is None:
        return False, "people_service_unavailable", {}

    name = str(proposal.payload.get("name") or proposal.target)
    try:
        card = people_service.upsert_contact(name, source="agent")
    except Exception as exc:  # noqa: BLE001
        log.warning("contact-candidate approve failed for %s", proposal_id, exc_info=True)
        return False, f"card_write_failed: {exc}", {}
    if not card.get("ok"):
        return False, f"card_write_refused: {card.get('error', '')}", {}

    reject_proposal(vault_dir, _KIND, proposal_id)  # consume on success
    return True, name, {
        "entity": proposal.payload.get("entity", ""),
        "item": (card.get("item") or {}).get("slug", ""),
        "collection": card.get("collection", ""),
        "created": card.get("created", False),
    }

"""Ontology-gap detector — the Rule 21 EYES the ontology row never had.

When the extractor emits a predicate the ontology doesn't define,
``ontology.validate_triple`` degrades it to ``related_to`` and counts it. That
count is the signal for "the ontology is missing a concept". Everything around
it existed — the counter, a manual report, an ``update_ontology(add_predicate)``
tool — and Rule 21's table listed the row as covered.

**It wasn't.** Nothing on any schedule ever READ the counter, so no proposal was
ever emitted; the gap only surfaced if the user thought to ask. Slice 1
(2026-07-25) made the signal durable and cross-process, which was the blocker:
extraction runs in the worker and scheduler while the read paths run in web, and
a per-process in-memory dict is wiped on restart, so a count could never
accumulate over the days a real pattern takes to emerge.

This module is the missing half. It reads the durable table on the heartbeat
cadence and files the most frequent unmapped predicates as ``ontology-predicate``
proposals in the unified /proposals inbox.

Approval drives ``memory.ontology_service.add_predicate`` — the SAME mutation
the agent tool uses (Rule 25 shared-path) — which inserts the predicate before
the ``related_to`` catch-all, reloads the ontology, and resolves the durable
fallback row so the gap stops being re-proposed.

Strategy (threshold, cadence, caps, which predicates are never proposable)
lives in ``defaults/skills/_meta/ontology-gap-detect/config/detect.yaml``
(Rule 12); this module is the deterministic engine. No LLM anywhere.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from agntspace.automation.capability_proposals import (
    get_proposal,
    list_pending,
    reject_proposal,
    stable_proposal_id,
    write_proposal,
)

log = logging.getLogger(__name__)

_KIND = "ontology-predicate"

# A predicate name that reaches ontology.yaml becomes a structural identifier
# (graph keys, inference rules, export column names), so it stays ASCII
# snake_case for the same reason slugs and frontmatter keys do — CLAUDE.md
# Rule 11: technical identifiers are not user text.
_NAME_RE = re.compile(r"^[a-z][a-z0-9_]{1,63}$")  # arch:deterministic — ontology identifier grammar

_DEFAULT_DESCRIPTION_TEMPLATE = (
    "Auto-detected from {count} extraction(s) that produced '{predicate}' "
    "before it was degraded to related_to. Refine this description — it is "
    "what future extractions match against."
)


# What is taken from a shipped predicate definition when it is adopted.
_SHIPPED_FIELDS = (  # arch:deterministic — the predicate schema's own field names
    "domain", "range", "inverse", "cardinality", "knowledge_type",
    "temporal", "aliases", "description",
)


def _shipped_definitions() -> dict[str, dict]:
    """The shipped ontology's predicates by name; empty when unreadable."""
    try:
        from agntspace.memory.ontology import shipped_predicate_definitions

        return shipped_predicate_definitions()
    except Exception:
        log.debug("shipped ontology definitions unavailable", exc_info=True)
        return {}


def is_proposable_predicate(name: str) -> bool:
    """True when ``name`` could legitimately become an ontology predicate.

    Rejects what can never be one, so the drip is not spent on noise: the
    catch-all itself, anything that isn't ASCII snake_case (the extractor
    occasionally emits a sentence fragment or a CJK phrase — real signal that
    something is wrong, but not a predicate definition), and single characters.
    """
    n = (name or "").strip()
    if not n or n == "related_to":
        return False
    return bool(_NAME_RE.match(n))


class OntologyGapDetector:
    """Heartbeat-driven scan: unmapped predicates → capability proposals.

    Exposes ``enabled`` / ``cadence_hours`` for the heartbeat's shared cadence
    gate, mirroring the sibling detectors (the heartbeat owns the throttle).
    """

    def __init__(
        self,
        vault_dir,
        *,
        automation_db: Any = None,
        config: dict | None = None,
    ) -> None:
        self._vault_dir = vault_dir
        self._automation_db = automation_db
        self._config = config or {}
        self._activity = None  # set by main.py wiring
        # Anything with ``embed(texts)``; set by main.py wiring. Without
        # one, wordings are grouped by spelling only.
        self._embedder = None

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
    def min_count(self) -> int:
        """How many degraded extractions make a predicate worth interrupting for."""
        return int(self._config.get("min_count", 5))

    @property
    def max_proposals_per_cycle(self) -> int:
        return int(self._config.get("max_proposals_per_cycle", 3))

    @property
    def grouping(self) -> dict:
        """How pending wordings are grouped by meaning (the ``grouping:``
        block). Empty = every wording counts on its own, as before."""
        raw = self._config.get("grouping")
        return dict(raw) if isinstance(raw, dict) else {}

    @property
    def never_propose(self) -> set[str]:
        """Predicates the user (or a prior decision) never wants proposed."""
        raw = self._config.get("never_propose") or []
        return {str(x).strip() for x in raw if str(x).strip()}

    def _defined_predicates(self) -> set[str]:
        """The predicates the ontology currently defines.

        ``ontology.PREDICATES`` is populated LAZILY — the module loads on the
        first ``validate_triple``, which in a process that has run no
        extraction has never happened. Reading it bare would hand back an
        empty set, and then ``predicate in defined`` is always False: the
        already-defined guard would look present and do nothing, and an
        adopted predicate could be re-proposed forever. Exactly the failure
        the guard exists to prevent, so it is loaded explicitly.

        Loaded from the VAULT's skills dir, not the shipped defaults — a
        user's adopted predicates live only in their copy, and checking
        against defaults would miss every predicate this detector's own
        approve path has ever added.

        Residual, stated rather than hidden: if some other code path already
        lazy-loaded the shipped defaults in this process, ``PREDICATES`` is
        non-empty and we inherit that narrower view. That is the ontology
        module's pre-existing behaviour, not something to silently override
        here.
        """
        from agntspace.memory.ontology import PREDICATES, load_ontology, refresh_if_changed

        # This runs in the scheduler; predicates are adopted in the web
        # process. Without this look at the file, one adopted there stayed
        # "undefined" here until a restart and could be proposed again.
        refresh_if_changed(force=True)
        if not PREDICATES:
            try:
                from agntspace.vault.paths import VaultPaths

                skills_dir = VaultPaths(self._vault_dir).resolve("system/skills")
                load_ontology(str(skills_dir))
            except Exception:
                log.debug("ontology load for gap detection failed", exc_info=True)
        return set(PREDICATES.keys())

    def _draft_description(self, predicate: str, count: int) -> str:
        template = str(
            self._config.get("draft_description_template")
            or _DEFAULT_DESCRIPTION_TEMPLATE,
        )
        try:
            return template.format(predicate=predicate, count=count)
        except Exception:
            return _DEFAULT_DESCRIPTION_TEMPLATE.format(
                predicate=predicate, count=count,
            )

    async def detect_and_propose(self) -> dict:
        """One scan. Deterministic, never raises, returns a report dict."""
        report: dict[str, Any] = {
            "candidates_seen": 0,
            "proposals_written": 0,
            "skipped_dedup": 0,
            "skipped_below_threshold": 0,
            "skipped_invalid": 0,
            "skipped_never_propose": 0,
            "skipped_already_defined": 0,
            "capped": 0,
            "groups_seen": 0,
            "grouped_by": "",
        }
        if not self.enabled:
            report["disabled"] = True
            return report
        try:
            from agntspace.memory.ontology_fallbacks import merged_fallback_report

            # The shared report (Rule 25): durable cross-process totals plus
            # this process's un-flushed deltas — the same numbers the route
            # and the agent tool quote.
            rows = await merged_fallback_report(self._automation_db, min_count=1)
            report["candidates_seen"] = len(rows)
            if not rows:
                return report

            row_dates = {str(r.get("predicate") or "").strip(): r for r in rows}
            defined = self._defined_predicates()
            shipped = _shipped_definitions()
            never = self.never_propose
            existing_ids = set()
            if self.skip_if_pending:
                existing_ids = {
                    p.proposal_id for p in list_pending(self._vault_dir, _KIND)
                }

            # Structural rejects first, per wording, so the counters stay
            # honest: `related_to` is technically "defined", but it is the
            # catch-all rather than a gap someone adopted, and counting it
            # under skipped_already_defined would pollute the one number that
            # signals a leaking resolve step.
            candidates: list[dict] = []
            for row in rows:
                predicate = str(row.get("predicate") or "").strip()
                if not is_proposable_predicate(predicate):
                    report["skipped_invalid"] += 1
                    continue
                if predicate in never:
                    report["skipped_never_propose"] += 1
                    continue
                if predicate in defined:
                    # Adopted since the row was written (or by another
                    # process). Not a gap, and resolve_predicates should
                    # have removed it: a nonzero value here means the
                    # resolve step is not firing somewhere.
                    report["skipped_already_defined"] += 1
                    continue
                candidates.append({**row, "predicate": predicate})

            # The same missing relationship is written many ways; counted one
            # wording at a time, none of 399 real signals reached the
            # threshold. A group is counted on its total. The grouping is the
            # shared one the Signals tab and the agent tool show.
            from agntspace.memory.ontology_service import build_signal_groups

            grouped = await build_signal_groups(
                config=self.grouping, embedder=self._embedder, signals=candidates,
            )
            groups = grouped.get("groups") or []
            report["groups_seen"] = len(groups)
            report["grouped_by"] = str(grouped.get("by") or "")

            written = 0
            for group in groups:  # already total-count descending
                predicate = str(group.get("key") or "")
                count = int(group.get("count") or 0)
                members = [
                    str(m.get("predicate")) for m in group.get("members") or []
                    if m.get("predicate") and m.get("predicate") != predicate
                ]
                alias_of = group.get("alias_of") or None

                if count < self.min_count:
                    report["skipped_below_threshold"] += 1
                    continue
                if self.skip_if_pending and any(
                    stable_proposal_id(_KIND, name) in existing_ids
                    for name in [predicate, *members]
                ):
                    report["skipped_dedup"] += 1
                    continue
                if written >= self.max_proposals_per_cycle:
                    report["capped"] += 1
                    continue

                has_shipped = predicate in shipped
                wordings = len(members) + 1
                title = f"Add ontology predicate '{predicate}' ({count} occurrences)"
                if members:
                    title = (
                        f"Add ontology predicate '{predicate}' "
                        f"({count} occurrences in {wordings} wordings)"
                    )
                description = (
                    f"Extraction produced '{predicate}' {count} time(s), but "
                    "the ontology has no such predicate, so every one of "
                    "those facts was stored as the generic 'related_to'. "
                )
                if members:
                    description = (
                        f"Extraction wrote this relationship {count} time(s) in "
                        f"{wordings} wordings ('{predicate}', "
                        + ", ".join(f"'{m}'" for m in members)
                        + "), but the ontology has no such predicate, so every "
                        "one of those facts was stored as the generic "
                        "'related_to'. Approving adds the other wordings as "
                        f"other names for '{predicate}'. "
                    )
                description += (
                    "AgntSpace ships a definition for it that your "
                    "ontology file does not have yet; approving adds "
                    "that definition."
                    if has_shipped else
                    "Approving adds the predicate with a draft "
                    "definition you can refine."
                )
                if alias_of:
                    description += (
                        f" It looks like another wording of '{alias_of.get('predicate')}', "
                        "which the ontology already has. If it is, reject this "
                        f"and add it as another name for '{alias_of.get('predicate')}' "
                        "on the Ontology page's Signals tab instead."
                    )
                proposal, err = write_proposal(
                    self._vault_dir, _KIND,
                    target=predicate,
                    title=title,
                    description=description,
                    rationale=(
                        "Rule 21: a predicate the extractor keeps producing and "
                        "the ontology cannot express is a capability gap — "
                        "surfaced as a proposal, never silently degraded forever."
                    ),
                    proposed_by="ontology-gap-detector",
                    payload={
                        "predicate": predicate,
                        "count": count,
                        "first_seen": row_dates.get(predicate, {}).get("first_seen"),
                        "last_seen": row_dates.get(predicate, {}).get("last_seen"),
                        "suggested_description": self._draft_description(
                            predicate, count,
                        ),
                        # Says so on the card. The definition itself is read
                        # from the shipped file again at approve time, never
                        # from this pending file.
                        "has_shipped_definition": has_shipped,
                        # The other wordings counted with it; approve adds
                        # them as other names (re-validated then).
                        "members": members,
                        # The existing predicate this looks like another
                        # wording of, or None. A suggestion, not a decision.
                        "likely_alias_of": alias_of,
                    },
                )
                if proposal is None:
                    log.debug("ontology-gap: write failed for %s: %s", predicate, err)
                    continue
                written += 1
                self._log_proposed(predicate, count)

            report["proposals_written"] = written
            return report
        except Exception:
            log.exception("ontology-gap detector scan failed")
            report["error"] = "scan_failed"
            return report

    def _log_proposed(self, predicate: str, count: int) -> None:
        if self._activity is None:
            return
        try:
            self._activity.log(
                category="agent",
                action="ontology_predicate_proposed",
                summary=(
                    f"Proposed ontology predicate '{predicate}' "
                    f"({count} degraded extractions)"
                ),
                details={"predicate": predicate, "count": count},
                importance="medium",
            )
        except Exception:
            log.debug("activity log failed for ontology_predicate_proposed", exc_info=True)


async def approve_ontology_predicate_proposal(
    vault_dir,
    proposal_id: str,
    *,
    vault,
    writer,
    automation_db=None,
    activity=None,
    definition_override: dict | None = None,
    graph=None,
) -> tuple[bool, str, dict]:
    """Apply an ontology-predicate proposal: define the predicate.

    Drives ``memory.ontology_service.add_predicate`` — the same mutation the
    ``update_ontology`` agent tool uses — then consumes the pending file.
    Payload fields are re-validated, never blindly trusted (store contract):
    a pending JSON file is on-disk state, and "it came from our own detector"
    stops being true the moment anything else can write there.

    Returns ``(ok, message, result)``; the route owns HTTP mapping only.
    """
    from agntspace.memory.ontology_service import OntologyUpdateError, add_predicate

    proposal = get_proposal(vault_dir, _KIND, proposal_id)
    if proposal is None:
        return False, "proposal_not_found", {}
    payload = proposal.payload or {}
    predicate = str(payload.get("predicate") or proposal.target or "").strip()
    if not predicate:
        return False, "proposal_missing_predicate", {}
    if not is_proposable_predicate(predicate):
        return False, f"invalid_predicate_name: {predicate!r}", {}

    definition: dict[str, Any] = {"name": predicate}
    # A predicate the shipped ontology defines is added AS DEFINED there
    # (subject and object types, description), not as a name-only stub: a
    # vault's file is never overwritten by an upgrade, so this is how a
    # shipped addition reaches an existing vault. Read from the shipped file
    # now; what the user typed on the card still wins.
    shipped = _shipped_definitions().get(predicate)
    if shipped:
        from agntspace.memory import ontology as onto

        definition.update({
            k: v for k, v in shipped.items()
            if k in _SHIPPED_FIELDS and v not in (None, "", [])
        })
        # Its inverse may not be in this vault yet; a predicate must not
        # point at one that does not exist.
        if definition.get("inverse") and definition["inverse"] not in onto.PREDICATES:
            definition.pop("inverse")
    # The wordings counted with it become its other names, so their facts
    # and their signals follow. Re-validated: a name that has since been
    # defined, or made another name of something, is left out.
    from agntspace.memory import ontology as _onto

    members = [
        str(m).strip() for m in (payload.get("members") or [])
        if isinstance(m, str) and is_proposable_predicate(str(m).strip())
        and str(m).strip() != predicate
        and str(m).strip() not in _onto.PREDICATES
        and str(m).strip() not in _onto.PREDICATE_ALIASES
    ]
    if members:
        definition["aliases"] = sorted({*members, *(definition.get("aliases") or [])})
    if isinstance(definition_override, dict):
        definition.update(
            {k: v for k, v in definition_override.items() if k != "name"},
        )
    definition.setdefault(
        "description",
        str(payload.get("suggested_description") or "").strip()
        or _DEFAULT_DESCRIPTION_TEMPLATE.format(
            predicate=predicate, count=int(payload.get("count", 0)),
        ),
    )

    try:
        result = await add_predicate(
            vault=vault,
            writer=writer,
            predicate=definition,
            automation_db=automation_db,
            # `write_vault`, NOT `modify_vault_file` — this string is checked
            # for EXACT membership in the scope's authorized set, so it must
            # match what the two authorizers actually grant: the route map
            # entry for /api/ontology-predicates/proposals (write_vault, the
            # same gate PUT /api/skills uses for the skill tree this file
            # lives in) and TOOL_CONTRACT_MAP["update_ontology"]
            # (write_vault). It named a third action nobody grants, so every
            # real approve — HTTP and agent alike — died in the VaultWriter
            # runtime guard with ContractBypassError.
            contract_action="write_vault",
            graph=graph,
        )
    except OntologyUpdateError as exc:
        if exc.code == "duplicate":
            # Already defined — the gap is closed either way, so consume the
            # proposal rather than stranding a pending file that can never
            # succeed. Reported honestly, not as a fresh add.
            reject_proposal(vault_dir, _KIND, proposal_id)
            return True, f"'{predicate}' was already defined; proposal cleared", {}
        return False, f"{exc.code}: {exc}", {}

    reject_proposal(vault_dir, _KIND, proposal_id)  # consume on success
    if activity is not None:
        try:
            activity.log(
                category="agent",
                action="ontology_predicate_added",
                summary=f"Added ontology predicate '{predicate}'",
                details={"predicate": predicate, "via": "proposal-approve"},
                importance="medium",
            )
        except Exception:
            log.debug("activity log failed for ontology_predicate_added", exc_info=True)
    retyped = int(result.get("retyped_facts", 0) or 0)
    note = f"; {retyped} stored fact(s) written with it were re-typed" if retyped else ""
    return True, f"Predicate '{predicate}' added to the ontology{note}", result

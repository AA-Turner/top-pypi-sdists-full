"""Model-catalog staleness detector — proactive proposal to refresh the
model-routing catalog when its freshness stamp exceeds a threshold.

**The gap this closes**: the model lineup in
``defaults/skills/_meta/model-routing/config/{models,pricing,capabilities}.yaml``
is a manually-refreshed snapshot of the LLM providers' catalogs. Nothing
re-verifies it — so newly released cloud models (a new Claude family, a
new GPT generation, a new Gemini) silently never appear in the profiles,
the model dropdown, or the pricing table until a human happens to
notice. That is exactly the "silently accept that a capability gap
exists" anti-pattern Rule 21 forbids.

This detector closes the gap PROACTIVELY at the bookkeeping layer: read
the machine-readable ``catalog.refreshed`` stamp from ``models.yaml``
(vault copy first, shipped defaults as fallback — standard skill config
resolution), compare its age against a threshold, and propose a catalog
refresh for user approval when it goes stale. A missing or unparsable
stamp is itself a staleness signal (pre-stamp-era catalog).

**What approval does NOT do**: it never edits the stamp or the catalog.
Stamping ``refreshed: today`` without actually re-verifying the lineup
would fabricate a verification that never happened (Rule 16). Approval
is acknowledgment — the actual refresh is a research task (check the
providers' current model lists, update the three YAMLs + code family
gates, bump the stamp) done by a developer or a chat-agent session.

**Engine vs strategy split** (Rule 12):

The threshold and cadence live in
``defaults/skills/_meta/model-catalog-detect/config/detect.yaml``. This
module is pure mechanics — the YAML decides when to fire.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from agntspace.automation.capability_proposals import (
    list_pending,
    stable_proposal_id,
    write_proposal,
)

log = logging.getLogger(__name__)


# The skill whose config carries the catalog + the config file holding
# the freshness stamp. arch:deterministic — structural identifiers, not
# strategy; the stamp lives next to the data it describes.
_CATALOG_SKILL = "model-routing"
_CATALOG_FILE = "models.yaml"


@dataclass
class CatalogStaleness:
    """The single staleness finding — the catalog is one unit; there is
    at most one finding per scan."""

    refreshed: str  # the raw stamp value, "" when missing/unparsable
    age_days: int | None  # None when the stamp is missing/unparsable
    reason: str  # "stale" | "missing_stamp"

    @property
    def target(self) -> str:
        """Stable-id key. Includes the stamp so a proposal approved after
        an actual refresh (stamp changed) gets a NEW id — while re-scans
        against the same stamp dedup to the same proposal."""
        return f"{_CATALOG_SKILL}/{_CATALOG_FILE}@{self.refreshed or 'unstamped'}"


# ── Pure helpers (testable in isolation) ──────────────────────────────


def parse_catalog_refreshed(models_cfg: dict | None) -> str:
    """Extract the ``catalog.refreshed`` stamp from a parsed models.yaml
    dict. Returns ``""`` when absent or not a string."""
    if not isinstance(models_cfg, dict):
        return ""
    catalog = models_cfg.get("catalog")
    if not isinstance(catalog, dict):
        return ""
    raw = catalog.get("refreshed")
    # YAML may parse an unquoted date as datetime.date — accept both.
    if isinstance(raw, date):
        return raw.isoformat()
    if isinstance(raw, str):
        return raw.strip()
    return ""


def catalog_age_days(refreshed: str, *, now: datetime | None = None) -> int | None:
    """Days elapsed since the stamp. ``None`` when the stamp doesn't
    parse as an ISO date (YYYY-MM-DD). Future-dated stamps clamp to 0
    (clock skew is not staleness)."""
    if not refreshed:
        return None
    try:
        stamp = date.fromisoformat(refreshed[:10])
    except ValueError:
        return None
    today = (now or datetime.now(UTC)).date()
    return max(0, (today - stamp).days)


def find_catalog_staleness(
    models_cfg: dict | None,
    *,
    max_age_days: int = 45,
    now: datetime | None = None,
) -> CatalogStaleness | None:
    """Pure analysis — return the staleness finding, or ``None`` when
    the catalog stamp is present and fresh."""
    refreshed = parse_catalog_refreshed(models_cfg)
    age = catalog_age_days(refreshed, now=now)
    if age is None:
        # No stamp / unparsable stamp — the catalog predates the
        # freshness mechanism or the stamp was mangled. Either way its
        # freshness is unverifiable, which IS the gap.
        return CatalogStaleness(refreshed=refreshed, age_days=None, reason="missing_stamp")
    if age > int(max_age_days):
        return CatalogStaleness(refreshed=refreshed, age_days=age, reason="stale")
    return None


# ── Service ─────────────────────────────────────────────────────────


class ModelCatalogStalenessDetector:
    """Heartbeat-driven detector. Construct once at boot, call
    ``detect_and_propose()`` periodically.

    Each call:

    1. Loads ``models.yaml`` via skill config resolution (vault copy
       wins over shipped defaults — the vault copy is the one that
       actually drives routing).
    2. Reads the ``catalog.refreshed`` stamp and computes its age.
    3. Proposes a catalog refresh when the age exceeds
       ``max_age_days`` (or the stamp is missing entirely).
    4. Skips writing if a pending proposal already exists with the
       same stable id AND ``skip_if_pending=True`` (default).

    **Stateless** — no in-process state. Re-running with no changes is
    a no-op (same stamp → same stable id → dedup).
    """

    def __init__(
        self,
        vault_dir: Path,
        skill_loader,
        *,
        config: dict | None = None,
    ):
        self._vault_dir = Path(vault_dir)
        self._skill_loader = skill_loader
        self._config = dict(config or {})
        self._activity = None
        self._decisions = None

    @property
    def enabled(self) -> bool:
        return bool(self._config.get("enabled", True))

    @property
    def max_age_days(self) -> int:
        return int(self._config.get("max_age_days", 45))

    @property
    def skip_if_pending(self) -> bool:
        return bool(self._config.get("skip_if_pending", True))

    @property
    def cadence_hours(self) -> int:
        return int(self._config.get("cadence_hours", 24))

    def _load_models_cfg(self) -> dict | None:
        """Load models.yaml through the standard vault-first skill
        config resolution. ``None`` on any failure — surfaces as a
        missing-stamp finding rather than a crash."""
        if self._skill_loader is None:
            return None
        try:
            return self._skill_loader.load_skill_config_file(_CATALOG_SKILL, _CATALOG_FILE)
        except Exception:
            log.debug("model-catalog: models.yaml load failed", exc_info=True)
            return None

    async def detect_and_propose(self) -> dict[str, Any]:
        """One-shot scan. Returns a structured report."""
        if not self.enabled:
            return {
                "skipped": "disabled",
                "stale": False,
                "proposals_written": 0,
                "skipped_dedup": 0,
            }

        models_cfg = self._load_models_cfg()
        finding = find_catalog_staleness(models_cfg, max_age_days=self.max_age_days)

        if finding is None:
            return {
                "stale": False,
                "refreshed": parse_catalog_refreshed(models_cfg),
                "proposals_written": 0,
                "skipped_dedup": 0,
            }

        stable_id = stable_proposal_id("model-catalog", finding.target)
        if self.skip_if_pending:
            try:
                if any(p.proposal_id == stable_id for p in list_pending(self._vault_dir, "model-catalog")):
                    return {
                        "stale": True,
                        "refreshed": finding.refreshed,
                        "age_days": finding.age_days,
                        "proposals_written": 0,
                        "skipped_dedup": 1,
                    }
            except Exception:
                pass

        if finding.reason == "missing_stamp":
            age_phrase = "has no machine-readable freshness stamp"
        else:
            age_phrase = (
                f"was last verified {finding.age_days} days ago "
                f"({finding.refreshed}) — past the {self.max_age_days}-day threshold"
            )
        title = "Refresh the model catalog (new provider models may be missing)"
        description = (
            f"The model-routing catalog (models/pricing/capabilities YAML) "
            f"{age_phrase}. Cloud providers ship new models frequently; a "
            f"stale catalog means new models never reach the profiles, the "
            f"model dropdown, or cost tracking."
        )
        rationale = (
            "The catalog is a manually-verified snapshot — nothing else "
            "re-checks it. Approve to acknowledge; then run a refresh: "
            "verify the current Anthropic / OpenAI / Gemini lineups, update "
            "models.yaml + pricing.yaml + capabilities.yaml (defaults AND "
            "the vault copies), extend the per-family gates in "
            "llm/provider.py if a new Anthropic family shipped, and bump "
            "catalog.refreshed to today. Asking the agent to 'refresh the "
            "model catalog' in a dev session is the intended path. "
            "Rejecting removes this proposal; it re-appears at the next "
            "detector cadence while the catalog stays stale."
        )
        payload = {
            "refreshed": finding.refreshed,
            "age_days": finding.age_days,
            "max_age_days": self.max_age_days,
            "reason": finding.reason,
            "catalog_skill": _CATALOG_SKILL,
            "catalog_file": _CATALOG_FILE,
        }
        proposal, err = write_proposal(
            self._vault_dir,
            "model-catalog",
            target=finding.target,
            title=title,
            description=description,
            rationale=rationale,
            proposed_by="model-catalog-staleness-detector",
            examples=[],
            payload=payload,
        )
        if proposal is None:
            return {
                "stale": True,
                "refreshed": finding.refreshed,
                "age_days": finding.age_days,
                "proposals_written": 0,
                "skipped_dedup": 0,
                "write_errors": [{"target": finding.target, "error": err}],
            }

        if self._activity is not None:
            try:
                self._activity.log(
                    category="agent",
                    action="model_catalog_stale_proposal",
                    summary=(
                        f"Model catalog {age_phrase}; proposed a refresh "
                        f"— review at /proposals."
                    ),
                    details={
                        "proposal_id": proposal.proposal_id,
                        **payload,
                    },
                    importance="medium",
                )
            except Exception:
                pass

        return {
            "stale": True,
            "refreshed": finding.refreshed,
            "age_days": finding.age_days,
            "proposals_written": 1,
            "skipped_dedup": 0,
            "proposal_id": proposal.proposal_id,
        }


# ── Approval handler ─────────────────────────────────────────────────


def approve_model_catalog_proposal(
    vault_dir: Path, proposal_id: str,
) -> tuple[bool, str, dict[str, Any]]:
    """Approve a model-catalog staleness proposal — acknowledgment only.

    Refreshing the catalog is a research + edit task (verify provider
    lineups, update three YAMLs + code family gates, bump the stamp) —
    it can NOT be automated here, and auto-bumping the stamp would
    fabricate a verification (Rule 16). Approval removes the pending
    file and returns the refresh instructions for the caller to
    surface.

    Returns ``(ok, status, details)``:

    * ``(True, "acknowledged", {refreshed, age_days})`` — pending
      proposal removed; details carry the staleness facts.
    * ``(False, "not_found", {})`` — proposal id doesn't match.
    """
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    proposal = get_proposal(vault_dir, "model-catalog", proposal_id)
    if proposal is None:
        return False, "not_found", {}

    reject_proposal(vault_dir, "model-catalog", proposal_id)
    return True, "acknowledged", {
        "refreshed": proposal.payload.get("refreshed", ""),
        "age_days": proposal.payload.get("age_days"),
        "reason": proposal.payload.get("reason", ""),
    }

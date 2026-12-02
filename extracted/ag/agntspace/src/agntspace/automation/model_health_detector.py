"""Model-health detector — proactive proposal when a model the user's
routing actually resolves to is measurably failing.

**The gap this closes**: failure evidence (provider errors, junk output,
zero-effect dispatches) lands in audit.db and stays there. Trust decays a
Bayesian score, SkillSchool proposes skill tunes, the dispatch state machine
parks a KB — but nothing tells the USER "the model your fast-tier work runs
on failed a quarter of its calls this week". The user learns it the way the
Renewcell misclassification was learned: by discovering wrong output later.
That is the silent gap Rule 21 forbids, applied to the model choice the
whole feature area exists to inform.

**The detector never flips routing** — the owner's directive is that the
user freely chooses local vs cloud, so the proposal INFORMS: here is the
evidence, here are the levers (the /llm Routing panel, a per-agent model
pin on a module card, `ollama pull` for a stronger local model). Approval
is acknowledgment.

**Scope honesty**: only models the CURRENT routing can actually reach are
judged — the three tier resolutions plus every concrete per-agent/slot/
skill/workflow assignment. A model that failed last week but is no longer
routed to is history, not a decision the user needs to make.

**Engine vs strategy split** (Rule 12): window, minimum sample size and
rate thresholds live in
``defaults/skills/_meta/model-health-detect/config/detect.yaml``.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from agntspace.automation.capability_proposals import (
    list_pending,
    stable_proposal_id,
    write_proposal,
)

log = logging.getLogger(__name__)

_KIND = "model-health"


@dataclass
class ModelHealthFinding:
    """One routed-to model over the failure threshold."""

    model: str
    calls: int
    errors: int
    junk: int
    zero_effect_involvement: int
    window_days: int
    signals: list[str]  # which thresholds fired, e.g. ["error_rate", "junk_rate"]

    @property
    def target(self) -> str:
        """Stable-id key — the model name alone: one open proposal per
        model, re-scans dedup onto it while it stays pending."""
        return self.model


# ── Pure analysis (testable in isolation) ─────────────────────────────


def find_unhealthy_models(
    health: dict[str, Any],
    routed_models: set[str],
    *,
    min_calls: int = 20,
    error_rate_threshold: float = 0.2,
    junk_rate_threshold: float = 0.2,
    zero_effect_threshold: int = 5,
) -> list[ModelHealthFinding]:
    """Judge the health aggregate against the thresholds, restricted to
    models the current routing resolves to. Pure — no I/O."""
    findings: list[ModelHealthFinding] = []
    window_days = int(health.get("window_days") or 0)
    for model, b in (health.get("models") or {}).items():
        if model not in routed_models:
            continue
        calls = int(b.get("calls") or 0)
        errors = int(b.get("errors") or 0)
        junk = int(b.get("junk") or 0)
        zero = int(b.get("zero_effect_involvement") or 0)
        signals: list[str] = []
        # Rate signals need a sample floor — 3 errors out of 4 calls is
        # noise; 30 out of 40 is a finding.
        if calls >= min_calls:
            if errors / calls >= error_rate_threshold:
                signals.append("error_rate")
            if junk / calls >= junk_rate_threshold:
                signals.append("junk_rate")
        if zero >= zero_effect_threshold:
            signals.append("zero_effect")
        if signals:
            findings.append(ModelHealthFinding(
                model=model, calls=calls, errors=errors, junk=junk,
                zero_effect_involvement=zero, window_days=window_days,
                signals=signals,
            ))
    return findings


def routed_model_set(model_router: Any) -> set[str]:
    """Every model the current routing can reach: the three tier
    resolutions + every concrete assignment value. Fail-soft to empty
    (no router → no findings, never a guess)."""
    out: set[str] = set()
    if model_router is None:
        return out
    try:
        for tier in ("reasoning", "capable", "fast"):
            model = str(model_router.explain(tier).get("model") or "")
            if model:
                out.add(model)
    except Exception:
        log.debug("model-health: tier resolution failed", exc_info=True)
    try:
        snap = model_router.assignments_snapshot() if hasattr(model_router, "assignments_snapshot") else {}
        for block in ("slots", "agents", "skills", "workflows"):
            for value in (snap.get(block) or {}).values():
                if isinstance(value, str) and "/" in value:
                    out.add(value.strip())
    except Exception:
        log.debug("model-health: assignments snapshot failed", exc_info=True)
    return out


# ── Service ─────────────────────────────────────────────────────────


class ModelHealthDetector:
    """Heartbeat-driven detector. Construct once at boot; inject
    ``_db_read`` (audit.db read connection), ``_model_router``,
    ``_activity`` post-hoc, then call ``detect_and_propose()`` on the
    configured cadence. Stateless."""

    def __init__(self, vault_dir: Path, *, config: dict | None = None):
        self._vault_dir = Path(vault_dir)
        self._config = dict(config or {})
        self._db_read = None
        self._model_router = None
        self._activity = None
        self._decisions = None

    @property
    def enabled(self) -> bool:
        return bool(self._config.get("enabled", True))

    @property
    def cadence_hours(self) -> int:
        return int(self._config.get("cadence_hours", 24))

    @property
    def window_days(self) -> int:
        return int(self._config.get("window_days", 7))

    @property
    def min_calls(self) -> int:
        return int(self._config.get("min_calls", 20))

    @property
    def error_rate_threshold(self) -> float:
        return float(self._config.get("error_rate_threshold", 0.2))

    @property
    def junk_rate_threshold(self) -> float:
        return float(self._config.get("junk_rate_threshold", 0.2))

    @property
    def zero_effect_threshold(self) -> int:
        return int(self._config.get("zero_effect_threshold", 5))

    @property
    def skip_if_pending(self) -> bool:
        return bool(self._config.get("skip_if_pending", True))

    async def detect_and_propose(self) -> dict[str, Any]:
        """One-shot scan. Returns a structured report; never raises."""
        if not self.enabled:
            return {"skipped": "disabled", "findings": 0, "proposals_written": 0, "skipped_dedup": 0}
        if self._db_read is None:
            return {"skipped": "no_db", "findings": 0, "proposals_written": 0, "skipped_dedup": 0}

        from agntspace.llm.model_health import build_model_health

        health = await build_model_health(self._db_read, window_days=self.window_days)
        routed = routed_model_set(self._model_router)
        findings = find_unhealthy_models(
            health, routed,
            min_calls=self.min_calls,
            error_rate_threshold=self.error_rate_threshold,
            junk_rate_threshold=self.junk_rate_threshold,
            zero_effect_threshold=self.zero_effect_threshold,
        )
        if not findings:
            return {"findings": 0, "proposals_written": 0, "skipped_dedup": 0, "routed_models": len(routed)}

        pending_ids: set[str] = set()
        if self.skip_if_pending:
            try:
                pending_ids = {p.proposal_id for p in list_pending(self._vault_dir, _KIND)}
            except Exception:
                pending_ids = set()

        written = 0
        deduped = 0
        for f in findings:
            stable_id = stable_proposal_id(_KIND, f.target)
            if stable_id in pending_ids:
                deduped += 1
                continue
            is_local = f.model.startswith("ollama/")
            signal_bits = []
            if "error_rate" in f.signals:
                signal_bits.append(f"{f.errors} provider errors in {f.calls} calls")
            if "junk_rate" in f.signals:
                signal_bits.append(f"{f.junk} junk responses in {f.calls} calls")
            if "zero_effect" in f.signals:
                signal_bits.append(
                    f"involved in {f.zero_effect_involvement} zero-effect dispatches "
                    f"(correlation-joined — involvement, not an exact count)"
                )
            title = f"Model {f.model} is failing work routed to it"
            description = (
                f"Over the last {f.window_days} days, {f.model} — a model your "
                f"current routing resolves to — recorded: " + "; ".join(signal_bits) + "."
            )
            levers = (
                "change what routes to it on the /llm Routing panel, pin the "
                "affected agents to a different model on their module cards, "
                + ("install a stronger local model (`ollama pull …`) and assign it, "
                   if is_local else "")
                + "or keep it and accept the failure rate"
            )
            rationale = (
                "This detector reports evidence; it NEVER changes routing — "
                "which model handles your work is your choice. Approve to "
                f"acknowledge the finding. Your levers: {levers}. Rejecting "
                "removes the proposal; it re-appears at the next cadence while "
                "the model keeps failing at threshold."
            )
            payload = {
                "model": f.model,
                "window_days": f.window_days,
                "calls": f.calls,
                "errors": f.errors,
                "junk": f.junk,
                "zero_effect_involvement": f.zero_effect_involvement,
                "signals": f.signals,
            }
            proposal, err = write_proposal(
                self._vault_dir, _KIND,
                target=f.target, title=title, description=description,
                rationale=rationale, proposed_by="model-health-detector",
                examples=[], payload=payload,
            )
            if proposal is None:
                log.debug("model-health: write failed for %s: %s", f.target, err)
                continue
            written += 1
            if self._activity is not None:
                try:
                    self._activity.log(
                        category="agent",
                        action="model_health_proposal",
                        summary=(
                            f"{f.model} is failing routed work "
                            f"({', '.join(f.signals)}) — review at /proposals."
                        ),
                        details={"proposal_id": proposal.proposal_id, **payload},
                        importance="medium",
                    )
                except Exception:
                    pass

        return {
            "findings": len(findings),
            "proposals_written": written,
            "skipped_dedup": deduped,
            "routed_models": len(routed),
        }


# ── Approval handler ─────────────────────────────────────────────────


def approve_model_health_proposal(
    vault_dir: Path, proposal_id: str,
) -> tuple[bool, str, dict[str, Any]]:
    """Approve a model-health proposal — acknowledgment only. Changing
    the routing is the user's move (the /llm panel, a module-card pin);
    doing it from an approve click would override the choice this whole
    feature exists to protect."""
    from agntspace.automation.capability_proposals import (
        get_proposal,
        reject_proposal,
    )

    proposal = get_proposal(vault_dir, _KIND, proposal_id)
    if proposal is None:
        return False, "not_found", {}
    reject_proposal(vault_dir, _KIND, proposal_id)
    return True, "acknowledged", {
        "model": proposal.payload.get("model", ""),
        "signals": proposal.payload.get("signals", []),
    }

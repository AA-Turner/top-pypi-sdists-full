"""Contract-drift detector — actions the template ships that a vault never got.

The chip-measured gap (2026-07-20): the live vault's CONTRACT.md predated
eight actions the shipped template carries — including the three privacy
right-to-erasure actions — and under ``default: deny`` every one of them is
refused wherever a real ``contract.check()`` runs (``/terminal`` was
provably dead). Features shipped, their contract actions silently never
arrived: the exact "silent gap" Rule 21 forbids, one layer deeper than the
missing-contract-action detector (which maps KNOWN actions to trust
domains; this one notices the action is missing from the CONTRACT itself).

The eyes-mouth loop, mirroring ``missing_contract_action_detector``:

  eyes   — diff the shipped template's fenced-yaml tier lists against the
           live contract's, using the SAME extraction ContractEnforcer uses.
           Only actions absent from EVERY live tier are drift. An action
           present at a DIFFERENT tier is a user choice — never proposed.
  mouth  — one proposal per missing action (kind ``contract-drift``) into
           the shared capability store → the unified /proposals inbox.
  action — user approves → the action is inserted into the live
           CONTRACT.md at the template's tier via targeted line insertion
           (comments + unknown keys preserved byte-for-byte; CONTRACT.md
           is the user's file, so the edit is minimal and user-approved).

Cadence + toggles live in ``_meta/contract-drift-detect/config/detect.yaml``
(Rule 12). The detector is pure engine. Never raises out of
``detect_and_propose``.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from agntspace.automation.capability_proposals import (
    get_proposal,
    list_pending,
    reject_proposal,
    stable_proposal_id,
    write_proposal,
)

log = logging.getLogger(__name__)

_TIERS = ("allow", "confirm", "block")  # arch:deterministic — the contract schema's structural tier keys (ContractRules fields), not a tunable vocabulary

# Same extraction semantics as ContractEnforcer._extract_yaml — the FIRST
# fenced ```yaml block is the permission document.
_YAML_BLOCK_RE = re.compile(r"```yaml\s*\n(.*?)```", re.DOTALL)


@dataclass(frozen=True)
class DriftEntry:
    """One action the template ships that the live contract lacks."""

    action: str
    template_tier: str  # allow | confirm | block


def _tier_sets(contract_text: str) -> dict[str, set[str]] | None:
    """Extract {tier: actions} from a CONTRACT.md's fenced yaml block.

    None when the block is absent/unparseable — callers fail open (a broken
    contract must surface through the enforcer, not through drift noise).
    """
    m = _YAML_BLOCK_RE.search(contract_text or "")
    if not m:
        return None
    try:
        data = yaml.safe_load(m.group(1))
    except yaml.YAMLError:
        return None
    if not isinstance(data, dict):
        return None
    return {t: set(data.get(t) or []) for t in _TIERS}


def find_missing_actions(
    template_text: str, live_text: str,
) -> list[DriftEntry] | None:
    """Actions present in the template but absent from EVERY live tier.

    Tier MOVES (present in both, different tier) are deliberate user
    choices and never reported. Live-only actions are ignored (custom /
    legacy — not drift). None when either document fails to parse.
    """
    tmpl = _tier_sets(template_text)
    live = _tier_sets(live_text)
    if tmpl is None or live is None:
        return None
    live_all: set[str] = set().union(*live.values()) if live else set()
    out: list[DriftEntry] = []
    for tier in _TIERS:
        for action in sorted(tmpl.get(tier, set()) - live_all):
            out.append(DriftEntry(action=action, template_tier=tier))
    return out


def insert_action_into_tier(
    contract_text: str, action: str, tier: str,
) -> tuple[str, str]:
    """Insert ``- action`` into *tier*'s list inside the fenced yaml block.

    Returns ``(new_text, status)`` where status is ``inserted`` /
    ``already_present`` (any tier — user may have added or re-tiered it
    since the proposal was written; that wins) / ``tier_not_found`` /
    ``no_yaml_block``. Targeted LINE insertion, alphabetical among the
    tier's existing items — everything else in the file (comments, unknown
    keys, spacing) is preserved byte-for-byte. This deliberately does NOT
    rebuild the block (the onboarding precedent rebuilds and would drop
    comments); CONTRACT.md is the user's file.
    """
    if tier not in _TIERS:
        return "", "tier_not_found"
    m = _YAML_BLOCK_RE.search(contract_text or "")
    if not m:
        return "", "no_yaml_block"
    block = m.group(1)
    sets = _tier_sets(contract_text)
    if sets is None:
        return "", "no_yaml_block"
    if any(action in s for s in sets.values()):
        return "", "already_present"

    lines = block.split("\n")
    tier_idx = None
    for i, line in enumerate(lines):
        if line.strip() == f"{tier}:":
            tier_idx = i
            break
    if tier_idx is None:
        return "", "tier_not_found"

    # Walk the tier's item block: item lines (`  - x`) + interleaved
    # comments; stop at the next top-level key. Track the last position
    # whose item sorts before ours so insertion stays alphabetical.
    insert_at = tier_idx + 1
    end = len(lines)
    for i in range(tier_idx + 1, len(lines)):
        stripped = lines[i].strip()
        if stripped and not lines[i].startswith((" ", "\t", "#")) and stripped.endswith(":"):
            end = i
            break
        item = re.match(r"\s*-\s+(\S+)", lines[i])
        if item:
            if item.group(1).strip("'\"") < action:
                insert_at = i + 1
            elif insert_at == tier_idx + 1:
                # First item already sorts after ours — insert before it.
                insert_at = i
                break
            else:
                break
    insert_at = min(insert_at, end)
    lines.insert(insert_at, f"  - {action}")
    new_block = "\n".join(lines)
    new_text = (
        contract_text[: m.start(1)] + new_block + contract_text[m.end(1):]
    )
    return new_text, "inserted"


class ContractDriftDetector:
    """Heartbeat-driven. Construct once at boot, call ``detect_and_propose``."""

    def __init__(
        self,
        vault_dir: Path,
        template_path: Path,
        live_contract_path: Path,
        *,
        config: dict[str, Any] | None = None,
    ) -> None:
        self._vault_dir = Path(vault_dir)
        self._template_path = Path(template_path)
        self._live_path = Path(live_contract_path)
        self._config = dict(config or {})
        self._activity: Any = None

    @property
    def enabled(self) -> bool:
        return bool(self._config.get("enabled", True))

    @property
    def cadence_hours(self) -> float:
        return float(self._config.get("cadence_hours", 24))

    @property
    def skip_if_pending(self) -> bool:
        return bool(self._config.get("skip_if_pending", True))

    async def detect_and_propose(self) -> dict[str, Any]:
        report: dict[str, Any] = {
            "missing_found": 0, "proposals_written": 0,
            "skipped_dedup": 0, "proposals": [], "write_errors": [],
        }
        if not self.enabled:
            report["skipped_reason"] = "disabled"
            return report
        try:
            template_text = self._template_path.read_text(encoding="utf-8")
            live_text = self._live_path.read_text(encoding="utf-8")
        except OSError as exc:
            report["skipped_reason"] = f"unreadable: {exc}"
            return report

        missing = find_missing_actions(template_text, live_text)
        if missing is None:
            report["skipped_reason"] = "unparseable_contract"
            return report
        report["missing_found"] = len(missing)

        existing_ids: set[str] = set()
        if self.skip_if_pending:
            try:
                existing_ids = {
                    p.proposal_id
                    for p in list_pending(self._vault_dir, "contract-drift")
                }
            except Exception:  # noqa: BLE001 — dedup is best-effort
                log.debug("contract-drift: list_pending failed", exc_info=True)

        for entry in missing:
            stable_id = stable_proposal_id("contract-drift", entry.action)
            if stable_id in existing_ids:
                report["skipped_dedup"] += 1
                continue
            proposal, err = write_proposal(
                self._vault_dir, "contract-drift",
                target=entry.action,
                title=f"Add contract action '{entry.action}' ({entry.template_tier})",
                description=(
                    f"The shipped contract template carries '{entry.action}' "
                    f"at the {entry.template_tier} tier, but this vault's "
                    f"CONTRACT.md predates it. Under default-deny the action "
                    f"is refused wherever it is checked — the feature that "
                    f"uses it silently never arrived here. Approving inserts "
                    f"it into your CONTRACT.md at the template's tier."
                ),
                rationale=(
                    "Contract drift: template action absent from every live "
                    "tier (a tier MOVE would be your choice and is never "
                    "proposed)."
                ),
                proposed_by="contract-drift-detector",
                payload={"template_tier": entry.template_tier},
            )
            if proposal is None:
                report["write_errors"].append({"action": entry.action, "error": err})
                continue
            report["proposals_written"] += 1
            report["proposals"].append(
                {"action": entry.action, "tier": entry.template_tier,
                 "proposal_id": proposal.proposal_id},
            )

        if report["proposals_written"] and self._activity is not None:
            try:
                self._activity.log(
                    "contract", "contract_drift_proposals",
                    f"{report['proposals_written']} contract action(s) from "
                    f"the shipped template are missing from your CONTRACT.md "
                    f"— review at /proposals",
                    {"actions": [p["action"] for p in report["proposals"]]},
                    importance="medium",
                )
            except Exception:  # noqa: BLE001
                log.debug("contract-drift activity emit failed", exc_info=True)
        return report


def approve_contract_drift_proposal(
    vault_dir: Path,
    live_contract_path: Path,
    proposal_id: str,
) -> tuple[bool, str, str]:
    """Apply an approved drift proposal to the live CONTRACT.md.

    Returns ``(ok, message, new_text)`` — the CALLER writes ``new_text``
    through the VaultWriter (contract-gated, Rule-13-logged) and reloads
    the enforcer; this function never touches the vault itself so route
    and engine responsibilities stay separated. ``already_present``
    consumes the proposal and succeeds with an empty new_text (nothing to
    write — the user beat us to it, possibly at a different tier, which
    wins).
    """
    proposal = get_proposal(vault_dir, "contract-drift", proposal_id)
    if proposal is None:
        return False, "proposal_not_found", ""
    action = proposal.target
    tier = str((proposal.payload or {}).get("template_tier") or "confirm")
    if tier not in _TIERS:
        tier = "confirm"
    try:
        live_text = Path(live_contract_path).read_text(encoding="utf-8")
    except OSError as exc:
        return False, f"contract_unreadable: {exc}", ""
    new_text, status = insert_action_into_tier(live_text, action, tier)
    if status == "already_present":
        reject_proposal(vault_dir, "contract-drift", proposal_id)
        return True, f"'{action}' already present — nothing to change", ""
    if status != "inserted":
        return False, status, ""
    reject_proposal(vault_dir, "contract-drift", proposal_id)
    return True, f"'{action}' added to the {tier} tier", new_text

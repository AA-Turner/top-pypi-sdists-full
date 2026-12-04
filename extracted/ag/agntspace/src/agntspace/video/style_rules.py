"""Video style rules (VID1-05): when the same correction keeps arriving, ask
whether to make it the default.

* **Detection** (:class:`VideoStyleRuleDetector`, heartbeat-driven) reads the
  person's correction rows (cuts, overlays, effects) and groups them into
  rule candidates:

  - ``avoid_template``: they removed suggested visuals of one template;
  - ``prefer_template``: they changed a suggested visual from one template
    to another;
  - ``avoid_effect``: they removed suggested effects of one type;
  - ``keep_reason``: they restored cuts the agent made for one reason.

  A candidate becomes a ``video-style-rule`` proposal only when it has at
  least ``min_count`` corrections and has held in at least ``min_projects``
  projects; both live in the ``style_rules`` YAML block.
* **Approval** writes the rule into the person's style overlay
  ``agntspace/system/video/style.yaml`` (never a shipped file), through one
  writer. **Rejection** cools the rule down for ``cooldown_days``.
* **Read back.** The cut and visuals drafts pass the active rules to their
  skills, and the engines refuse a suggestion an active rule forbids
  (:func:`active_rules`, :func:`forbidden`).
"""

from __future__ import annotations

import logging
from collections import defaultdict
from datetime import UTC, datetime, timedelta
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

__all__ = ["KIND", "OVERLAY_LOGICAL", "VideoStyleRuleDetector", "active_rules", "approve_video_style_rule_proposal",
           "find_candidates", "forbidden", "reject_video_style_rule_proposal"]

KIND = "video-style-rule"
OVERLAY_LOGICAL = "system/video/style.yaml"
RULE_KINDS = ("avoid_template", "prefer_template", "avoid_effect", "keep_reason")


def _overlay_path(vault_dir: Path) -> Path:
    from agntspace.vault.paths import VaultPaths

    return VaultPaths(Path(vault_dir)).resolve(OVERLAY_LOGICAL)


def load_overlay(vault_dir: Path | None) -> dict[str, Any]:
    if vault_dir is None:
        return {"rules": [], "declined": {}}
    path = _overlay_path(vault_dir)
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) if path.is_file() else {}
    except (OSError, yaml.YAMLError):
        log.warning("video style overlay %s is unreadable; no rules apply", path)
        data = {}
    data = data if isinstance(data, dict) else {}
    rules = [r for r in data.get("rules") or [] if isinstance(r, dict) and r.get("kind") in RULE_KINDS]
    declined = data.get("declined") if isinstance(data.get("declined"), dict) else {}
    return {"rules": rules, "declined": declined}


def active_rules(vault_dir: Path | None) -> list[dict[str, Any]]:
    return load_overlay(vault_dir)["rules"]


def forbidden(rules: list[dict[str, Any]]) -> dict[str, set[str]]:
    """What the active rules forbid, by kind: templates, effect types, cut
    reasons."""
    out: dict[str, set[str]] = {"template": set(), "effect": set(), "cut_reason": set()}
    for r in rules:
        if r["kind"] == "avoid_template":
            out["template"].add(str(r.get("template")))
        elif r["kind"] == "prefer_template":
            out["template"].add(str(r.get("from")))
        elif r["kind"] == "avoid_effect":
            out["effect"].add(str(r.get("effect")))
        elif r["kind"] == "keep_reason":
            out["cut_reason"].add(str(r.get("reason")))
    return out


async def _write_overlay(writer: Any, vault_dir: Path, data: dict[str, Any]) -> None:
    text = ("# Your video style rules (written when you approve a video-style-rule proposal).\n"
            "# Edit or delete a rule here; AgntSpace never ships this file.\n"
            + yaml.safe_dump({"rules": data["rules"], "declined": data["declined"]}, allow_unicode=True, sort_keys=False))
    if writer is not None:
        await writer.awrite(OVERLAY_LOGICAL, text, contract_action="edit_video")
    else:
        path = _overlay_path(vault_dir)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def _rule_text(cfg: dict[str, Any], kind: str, fields: dict[str, str]) -> str:
    template = str((cfg.get("texts") or {}).get(kind) or "")
    try:
        return template.format(**fields) if template else ""
    except (KeyError, IndexError):
        return ""


def find_candidates(rows: dict[str, list[dict[str, Any]]], cfg: dict[str, Any]) -> list[dict[str, Any]]:
    """Rule candidates from correction rows (``cut``, ``overlay``, ``effect``
    lists of dicts with ``project`` and the table's columns)."""
    groups: dict[tuple[str, ...], list[str]] = defaultdict(list)
    for r in rows.get("overlay") or []:
        if r["action"] == "removed":
            groups[("avoid_template", r["template"])].append(r["project"])
        elif r["action"] == "edited":
            before, after = r.get("before") or {}, r.get("after") or {}
            a, b = before.get("template"), after.get("template")
            if a and b and a != b:
                groups[("prefer_template", str(a), str(b))].append(r["project"])
    for r in rows.get("effect") or []:
        if r["action"] == "removed":
            groups[("avoid_effect", r["effect_type"])].append(r["project"])
    for r in rows.get("cut") or []:
        if r["action"] == "restored" and r.get("reason") and r.get("suggested_by") not in (None, "", "user"):
            groups[("keep_reason", str(r["reason"]))].append(r["project"])
    min_count, min_projects = int(cfg.get("min_count", 3)), int(cfg.get("min_projects", 2))
    out = []
    for key, projects in groups.items():
        if len(projects) < min_count or len(set(projects)) < min_projects:
            continue
        kind = key[0]
        fields = ({"template": key[1]} if kind == "avoid_template" else
                  {"from": key[1], "to": key[2]} if kind == "prefer_template" else
                  {"effect": key[1]} if kind == "avoid_effect" else {"reason": key[1]})
        text = _rule_text(cfg, kind, fields)
        if not text:
            log.warning("video-style-rule: no text template for %s", kind)
            continue
        out.append({"rule_id": ":".join(key), "kind": kind, **fields, "text": text, "count": len(projects),
                    "projects": len(set(projects))})
    out.sort(key=lambda c: (c["projects"], c["count"]), reverse=True)
    return out


class VideoStyleRuleDetector:
    """Heartbeat-driven: repeated video corrections → style-rule proposals."""

    def __init__(self, vault_dir: Path, store: Any, *, config: dict[str, Any] | None = None) -> None:
        self._vault_dir = Path(vault_dir)
        self._store = store
        self._cfg = dict(config or {})
        self._activity: Any = None

    @property
    def enabled(self) -> bool:
        return bool(self._cfg.get("enabled", True))

    @property
    def cadence_hours(self) -> float:
        return float(self._cfg.get("cadence_hours") or 24)

    async def _rows(self, since: str) -> dict[str, list[dict[str, Any]]]:
        import json

        cut = await self._store._all(
            "SELECT video_project_id, action, reason, suggested_by FROM video_cut_corrections WHERE created_at >= ?",
            (since,))
        ov = await self._store._all(
            "SELECT video_project_id, action, template, before_json, after_json FROM video_overlay_corrections "
            "WHERE created_at >= ?", (since,))
        fx = await self._store._all(
            "SELECT video_project_id, action, effect_type FROM video_effect_corrections WHERE created_at >= ?", (since,))
        return {
            "cut": [{"project": p, "action": a, "reason": r, "suggested_by": s} for p, a, r, s in cut],
            "overlay": [{"project": p, "action": a, "template": t, "before": json.loads(b) if b else None,
                         "after": json.loads(f) if f else None} for p, a, t, b, f in ov],
            "effect": [{"project": p, "action": a, "effect_type": t} for p, a, t in fx],
        }

    async def detect_and_propose(self, *, now: datetime | None = None) -> dict[str, Any]:
        report: dict[str, Any] = {"proposals_written": 0, "skipped_dedup": 0, "candidates": 0}
        if not self.enabled:
            report["disabled"] = True
            return report
        now = now or datetime.now(UTC)
        try:
            since = (now - timedelta(days=int(self._cfg.get("window_days", 180)))).isoformat(timespec="seconds")
            candidates = find_candidates(await self._rows(since), self._cfg)
            overlay = load_overlay(self._vault_dir)
            active = {r.get("id") for r in overlay["rules"]}
            declined = {k for k, until in overlay["declined"].items() if str(until) > now.isoformat()}
            pending = {p.proposal_id for p in list_pending(self._vault_dir, KIND)}
        except Exception:  # noqa: BLE001 — a detector never raises into the heartbeat; logged
            log.warning("video-style-rule: detection failed", exc_info=True)
            report["error"] = "detection_failed"
            return report
        report["candidates"] = len(candidates)
        cap = int(self._cfg.get("max_proposals_per_cycle", 3))
        for c in candidates:
            if report["proposals_written"] >= cap:
                break
            if c["rule_id"] in active or c["rule_id"] in declined or stable_proposal_id(KIND, c["rule_id"]) in pending:
                report["skipped_dedup"] += 1
                continue
            proposal, err = write_proposal(
                self._vault_dir, KIND, target=c["rule_id"], title=c["text"],
                description=f"You made this correction {c['count']} times in {c['projects']} video projects.",
                rationale="A correction that held in more than one project is a preference; as a rule, the next "
                          "drafts follow it.",
                payload={k: v for k, v in c.items()},
            )
            if proposal is None:
                log.warning("video-style-rule: proposal not written: %s", err)
                continue
            report["proposals_written"] += 1
            if self._activity is not None:
                try:
                    self._activity.log(category="agent", action="video_style_rule_proposed",
                                       summary=f"Proposed a video style rule: {c['text'][:100]}",
                                       details={"proposal_id": proposal.proposal_id, "rule_id": c["rule_id"],
                                                "count": c["count"], "projects": c["projects"]},
                                       importance="low")
                except Exception:  # noqa: BLE001 — activity is best effort; the card already exists
                    log.debug("video-style-rule: activity log failed", exc_info=True)
        return report


async def approve_video_style_rule_proposal(vault_dir: Path, proposal_id: str, *, writer: Any) -> tuple[bool, str, dict]:
    """Write the rule into the person's style overlay, then consume the card."""
    proposal = get_proposal(vault_dir, KIND, proposal_id)
    if proposal is None:
        return False, "proposal_not_found", {}
    p = dict(proposal.payload or {})
    if p.get("kind") not in RULE_KINDS or not p.get("rule_id"):
        return False, "proposal_missing_rule", {}
    data = load_overlay(vault_dir)
    if not any(r.get("id") == p["rule_id"] for r in data["rules"]):
        rule = {"id": p["rule_id"], "kind": p["kind"], "text": p.get("text") or proposal.title,
                "approved_at": datetime.now(UTC).isoformat(timespec="seconds")}
        rule.update({k: p[k] for k in ("template", "from", "to", "effect", "reason") if k in p})
        data["rules"].append(rule)
    data["declined"].pop(p["rule_id"], None)
    await _write_overlay(writer, vault_dir, data)
    reject_proposal(vault_dir, KIND, proposal_id)
    return True, str(p.get("text") or proposal.title), {"rule_id": p["rule_id"]}


async def reject_video_style_rule_proposal(vault_dir: Path, proposal_id: str, *, writer: Any, cooldown_days: int,
                                           now: datetime | None = None) -> tuple[bool, str, dict]:
    """Discard the rule and cool it down so it is not proposed again meanwhile."""
    proposal = get_proposal(vault_dir, KIND, proposal_id)
    if proposal is None:
        return False, "proposal_not_found", {}
    p = proposal.payload or {}
    rule_id = str(p.get("rule_id") or "")
    if rule_id:
        data = load_overlay(vault_dir)
        until = ((now or datetime.now(UTC)) + timedelta(days=cooldown_days)).isoformat(timespec="seconds")
        data["declined"][rule_id] = until
        await _write_overlay(writer, vault_dir, data)
    reject_proposal(vault_dir, KIND, proposal_id)
    return True, str(p.get("text") or proposal.title), {"rule_id": rule_id, "cooldown_days": cooldown_days}


async def remove_rule(vault_dir: Path, rule_id: str, *, writer: Any) -> bool:
    data = load_overlay(vault_dir)
    kept = [r for r in data["rules"] if r.get("id") != rule_id]
    if len(kept) == len(data["rules"]):
        return False
    data["rules"] = kept
    await _write_overlay(writer, vault_dir, data)
    return True

"""Entity type-plausibility detector — retype proposals for mistyped entities.

The DETECTION half of audit Phase 1b. The retype SURFACE ships
(``EntityRegistry.retype_entity`` / ``POST /api/graph/entity/{slug}/retype``,
reversible via ``retype_log``); this module decides WHICH entities are mistyped
and to WHAT, and surfaces the corrections as user-reviewable proposals.

The pre-2026-05-01 compile pipeline defaulted new entities to ``person`` and the
registry ``entity_type`` was write-once, freezing ~210 non-people as ``person``
(``1975-banqiao-dam-failure`` = event, ``beneteau-first-45`` = a sailboat,
``aktiebolag`` = a Swedish common noun, ``stoker-1957`` = a citation).

Design (mirrors ``EntityIdentityService`` — the LLM-driven
detector→proposal→inbox template):

1. **Proposal-gated, never auto-applied** (Rule 21). Approval routes through the
   EXISTING reversible retype (``registry.retype_entity`` + ``retype_log``).
2. **LLM-driven** (Rule 12). Mistype detection is a plausibility judgment, not a
   shape rule — a digit heuristic is a false lead (``alexn72`` is a real
   person). The LLM judges each ``person``-typed candidate against its name +
   graph evidence and, when implausible, suggests the correct type.
3. **Verdicts are remembered.** ``plausible`` / ``unsure`` verdicts and user
   rejections land in a cooldown file so the same entity isn't re-asked every
   scan. Cooldowns expire (configurable days).
4. **Strategy in YAML** (Rule 12): types, caps, prompt, cooldown in
   ``_meta/entity-type-plausibility/config/plausibility.yaml`` with a
   sync-surviving per-vault override at
   ``<vault>/agntspace/system/entity-type-plausibility.yaml``.
"""

from __future__ import annotations

import asyncio
import json
import logging
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from agntspace.memory.entity_identity import gather_evidence

log = logging.getLogger(__name__)

_KIND = "entity-retype"

# Fallback when the skill YAML is missing/malformed.
_FALLBACK_CONFIG: dict = {  # arch:deterministic — degraded-mode safety net; canonical copy in _meta/entity-type-plausibility/config/plausibility.yaml
    "enabled": True,
    "cadence_hours": 24,
    "source_type": "person",
    "valid_target_types": ["organization", "place", "event", "concept", "document", "thing"],
    "max_llm_entities_per_scan": 8,
    "llm_timeout_seconds": 90,
    "llm_max_tokens": 200,
    "cooldown_days": 30,
    "exclude_slugs": [],
    "prompt_template": (
        "You are auditing a personal knowledge graph. An entity was auto-typed "
        'as "{current_type}", but that default was often wrong. Judge whether '
        "this entity is PLAUSIBLY a {current_type}, and if not, its correct type.\n\n"
        'Entity: "{name}" (slug: {slug})\nCurrently typed: {current_type}\n'
        "Known facts:\n{evidence}\n\nValid types to choose from: {valid_types}\n\n"
        "Answer with ONE JSON object, nothing else:\n"
        '{{"verdict": "plausible" | "implausible" | "unsure", "suggested_type": '
        '"<one of the valid types, or empty>", "reason": "<one sentence>"}}\n'
        "Rules: a proper personal name with no contrary evidence is "
        '"plausible" (leave suggested_type empty). Clearly-not-a-{current_type} '
        '(a dam failure, a sailboat, a company, a place, a citation, a common '
        'noun) is "implausible" with a suggested_type. Genuinely ambiguous is '
        '"unsure". Never guess.'
    ),
}

_VAULT_OVERRIDE_REL = "agntspace/system/entity-type-plausibility.yaml"  # arch:deterministic — sync-surviving override, entity-identity convention
_COOLDOWN_REL = "agntspace/memory/graph/retype-plausibility-cooldowns.json"  # arch:deterministic — sibling to entities.json


# ---------------------------------------------------------------------------
# Pure helper
# ---------------------------------------------------------------------------

def parse_plausibility_verdict(raw: str, valid_types: set[str]) -> tuple[str, str, str]:
    """Extract (verdict, suggested_type, reason) from LLM output.

    Fail-soft to ``("unsure", "", ...)``. A suggested_type outside ``valid_types``
    is blanked (we skip rather than guess). ``implausible`` with no valid type
    is downgraded to ``unsure`` so it can't become a typeless proposal.
    """
    text = (raw or "").strip()
    if not text:
        return "unsure", "", "empty LLM response"
    candidate = text
    if "```" in candidate:
        parts = candidate.split("```")
        candidate = max(parts, key=len)
        if candidate.startswith("json"):
            candidate = candidate[4:]
    start = candidate.find("{")
    end = candidate.rfind("}")
    if start != -1 and end > start:
        try:
            obj = json.loads(candidate[start:end + 1])
            if isinstance(obj, dict):
                verdict = str(obj.get("verdict") or "").strip().lower()
                stype = str(obj.get("suggested_type") or "").strip().lower()
                reason = str(obj.get("reason") or "")[:300]
                if verdict not in ("plausible", "implausible", "unsure"):
                    verdict = "unsure"
                if stype not in valid_types:
                    stype = ""
                if verdict == "implausible" and not stype:
                    verdict = "unsure"  # can't propose a retype with no target type
                return verdict, stype, reason
        except Exception:  # noqa: BLE001
            pass
    return "unsure", "", "unparseable LLM response"


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------

class EntityRetypeDetector:
    """Scans ``person``-typed entities and writes retype proposals for mistypes.

    Heartbeat-driven (cadence in YAML) and manually triggerable via
    ``POST /api/graph/retype-proposals/scan`` / ``agntspace retype-scan``.
    ``scan`` is async (LLM verification); its file I/O is small JSON.
    """

    def __init__(
        self,
        graph: object,
        vault_root: Path,
        *,
        llm: object | None = None,
        model_router: object | None = None,
        skill_loader: object | None = None,
        activity_logger: object | None = None,
    ) -> None:
        self._graph = graph
        self._vault_root = Path(vault_root)
        self._llm = llm
        self._router = model_router
        self._skills = skill_loader
        self._activity = activity_logger

    # -- config -------------------------------------------------------------

    def config(self) -> dict:
        cfg = dict(_FALLBACK_CONFIG)
        loader = self._skills
        if loader is not None:
            try:
                raw = loader.load_skill_config_file("entity-type-plausibility", "plausibility.yaml")
                if isinstance(raw, dict):
                    block = raw.get("entity_type_plausibility", raw)
                    if isinstance(block, dict):
                        cfg.update({k: v for k, v in block.items() if v is not None})
            except Exception:  # noqa: BLE001
                log.debug("entity-type-plausibility config load failed; using fallback", exc_info=True)
        return self._apply_vault_override(cfg)

    def _apply_vault_override(self, cfg: dict) -> dict:
        path = self._vault_root / _VAULT_OVERRIDE_REL
        try:
            if not path.exists():
                return cfg
            import yaml

            raw = yaml.safe_load(path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                return cfg
            block = raw.get("entity_type_plausibility", raw)
            if not isinstance(block, dict):
                return cfg
            for key, value in block.items():
                if value is None:
                    continue
                if key == "exclude_slugs":
                    base = cfg.get("exclude_slugs") or []
                    extra = value if isinstance(value, list) else [value]
                    cfg["exclude_slugs"] = list(dict.fromkeys([*base, *[str(s) for s in extra]]))
                else:
                    cfg[key] = value
        except Exception:  # noqa: BLE001
            log.debug("entity-type-plausibility vault override ignored", exc_info=True)
        return cfg

    # -- cooldowns ----------------------------------------------------------

    def _cooldown_path(self) -> Path:
        return self._vault_root / _COOLDOWN_REL

    def load_cooldowns(self) -> dict[str, dict]:
        try:
            path = self._cooldown_path()
            if not path.exists():
                return {}
            raw = json.loads(path.read_text(encoding="utf-8"))
            return raw if isinstance(raw, dict) else {}
        except Exception:  # noqa: BLE001
            return {}

    def save_cooldowns(self, cooldowns: dict[str, dict]) -> None:
        try:
            path = self._cooldown_path()
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(cooldowns, indent=2), encoding="utf-8")
            tmp.replace(path)
        except Exception:  # noqa: BLE001
            log.debug("entity-type-plausibility cooldown save failed", exc_info=True)

    def record_cooldown(self, slug: str, verdict: str, *, days: float) -> None:
        cooldowns = self.load_cooldowns()
        until = datetime.now(UTC) + timedelta(days=max(0.0, days))
        cooldowns[slug] = {"until": until.isoformat(), "verdict": verdict}
        self.save_cooldowns(cooldowns)

    @staticmethod
    def _cooldown_active(entry: dict) -> bool:
        try:
            until = datetime.fromisoformat(str(entry.get("until")))
            if until.tzinfo is None:
                until = until.replace(tzinfo=UTC)
            return datetime.now(UTC) < until
        except Exception:  # noqa: BLE001
            return False

    # -- snapshots ----------------------------------------------------------

    def _snapshot_entities(self) -> dict[str, dict]:
        try:
            registry = getattr(self._graph, "registry", None)
            raw = getattr(registry, "_entities", None) or {}
            return dict(raw)
        except Exception:  # noqa: BLE001
            return {}

    def _snapshot_triples(self) -> list[dict]:
        try:
            raw = getattr(self._graph, "_triples", None) or []
            return list(raw)
        except Exception:  # noqa: BLE001
            return []

    # -- LLM verdict --------------------------------------------------------

    def _resolve_model(self) -> str | None:
        try:
            if self._router is not None:
                return self._router.resolve("capable")
        except Exception:  # noqa: BLE001
            pass
        return None

    async def _llm_verdict(
        self, cfg: dict, slug: str, ent: dict, triples: list[dict], valid_types: set[str],
    ) -> tuple[str, str, str]:
        """Returns (verdict, suggested_type, reason). NEVER raises → 'unsure'."""
        if self._llm is None:
            return "unsure", "", "llm_unavailable"
        try:
            from agntspace.llm.base import Message

            current = str(ent.get("entity_type") or cfg.get("source_type") or "person")
            prompt = str(cfg.get("prompt_template") or _FALLBACK_CONFIG["prompt_template"]).format(
                current_type=current,
                name=str(ent.get("canonical_name") or slug), slug=slug,
                evidence=gather_evidence(slug, triples),
                valid_types=", ".join(sorted(valid_types)),
            )
            response = await asyncio.wait_for(
                self._llm.complete(
                    messages=[Message(role="user", content=prompt)],
                    system="You audit knowledge-graph entity types. Answer with one JSON object only.",
                    max_tokens=int(cfg.get("llm_max_tokens", 200)),
                    temperature=0.0,
                    model=self._resolve_model(),
                ),
                timeout=float(cfg.get("llm_timeout_seconds", 90)),
            )
            return parse_plausibility_verdict(getattr(response, "content", "") or "", valid_types)
        except TimeoutError:
            return "unsure", "", "llm_timeout"
        except Exception as exc:  # noqa: BLE001
            log.debug("entity-type-plausibility LLM verdict failed", exc_info=True)
            return "unsure", "", f"llm_error: {str(exc)[:120]}"

    # -- scan ---------------------------------------------------------------

    async def scan(
        self, *, dry_run: bool = True, max_llm_entities: int | None = None,
        caller: str = "api",
    ) -> dict:
        cfg = self.config()
        if not bool(cfg.get("enabled", True)):
            return {"status": "disabled"}

        entities = self._snapshot_entities()
        triples = self._snapshot_triples()
        if not entities:
            return {"status": "no_entities"}

        source_type = str(cfg.get("source_type") or "person")
        valid_types = {str(t).lower() for t in (cfg.get("valid_target_types") or [])}
        exclude = {str(s) for s in (cfg.get("exclude_slugs") or [])}
        cooldowns = self.load_cooldowns()

        from agntspace.automation.capability_proposals import list_pending, write_proposal

        pending_targets: set[str] = set()
        try:
            for p in list_pending(self._vault_root, _KIND):
                pending_targets.add(str(p.target or ""))
        except Exception:  # noqa: BLE001
            pending_targets = set()

        def _active(ent: dict) -> bool:
            return str(ent.get("status") or "active").lower() in ("", "active")

        candidates: list[tuple[str, dict]] = []
        for slug, ent in entities.items():
            if not isinstance(ent, dict) or slug in exclude or not _active(ent):
                continue
            if str(ent.get("entity_type") or "") != source_type:
                continue
            if slug in pending_targets:
                continue
            entry = cooldowns.get(slug)
            if entry and self._cooldown_active(entry):
                continue
            candidates.append((slug, ent))

        llm_cap = int(max_llm_entities if max_llm_entities is not None
                      else cfg.get("max_llm_entities_per_scan", 8))
        batch = candidates[: max(0, llm_cap)]

        report: dict[str, Any] = {
            "status": "dry_run" if dry_run else "ok",
            "source_type": source_type,
            "candidates_total": len(candidates),
            "llm_checked": 0,
            "proposals_written": 0,
            "verdicts": [],
            "proposals": [],
        }

        if dry_run:
            report["candidates"] = [
                {"slug": s, "name": str(e.get("canonical_name") or s), "current_type": source_type}
                for s, e in batch
            ]
            return report

        cooldown_days = float(cfg.get("cooldown_days", 30))
        for slug, ent in batch:
            verdict, stype, reason = await self._llm_verdict(cfg, slug, ent, triples, valid_types)
            report["llm_checked"] += 1
            report["verdicts"].append({"slug": slug, "verdict": verdict, "suggested_type": stype, "reason": reason})
            if verdict == "implausible" and stype:
                name = str(ent.get("canonical_name") or slug)
                payload = {
                    "slug": slug, "name": name, "current_type": source_type,
                    "suggested_type": stype, "llm_reason": reason,
                }
                title = f"Retype '{name}': {source_type} → {stype}"
                # Distinct by role — one text in both slots printed the same
                # paragraph twice on the card (summary + Rule-26 cause).
                # description = what the wrong type costs, rationale = the
                # evidence the detector has.
                description = (
                    f"An entity's type is what groups it in the graph and files "
                    f"its page, so while '{name}' stays a '{source_type}' it sits "
                    f"among {source_type}s rather than the {stype}s it belongs with."
                )
                rationale = (
                    f"'{name}' is typed '{source_type}' (the pre-2026-05-01 compile "
                    f"person-default residue) but the LLM judges it a '{stype}'. "
                    f"Reason: {reason or '(none)'}. Approval retypes reversibly "
                    "(retype_log — undo by retyping back)."
                )
                proposal, err = write_proposal(
                    self._vault_root, _KIND,
                    target=slug, title=title,
                    description=description, rationale=rationale,
                    proposed_by="entity-type-plausibility-detector",
                    payload=payload,
                )
                if proposal is not None:
                    report["proposals_written"] += 1
                    report["proposals"].append(payload)
                elif err:
                    log.debug("entity-retype proposal write failed: %s", err)
            elif verdict in ("plausible", "unsure"):
                self.record_cooldown(slug, verdict, days=cooldown_days)

        self._log_activity(
            "entity_retype_scanned",
            f"Type-plausibility scan: {report['proposals_written']} retype proposal(s) "
            f"from {report['llm_checked']} LLM-checked {source_type} entities "
            f"({report['candidates_total']} candidates)",
            {k: v for k, v in report.items() if k not in ("proposals", "verdicts", "candidates")}
            | {"caller": caller},
            importance="medium" if report["proposals_written"] else "low",
        )
        return report

    # -- activity -----------------------------------------------------------

    def _log_activity(self, action: str, summary: str, details: dict, *, importance: str) -> None:
        if self._activity is None:
            return
        try:
            self._activity.log(
                category="memory", action=action, summary=summary,
                details=details, importance=importance,
            )
        except Exception:  # noqa: BLE001
            log.debug("entity-type-plausibility activity log failed", exc_info=True)

"""Entity identity resolution — split-brain merge proposals.

Closes the epistemic split-brain class surfaced 2026-06-11: the registry
holds BOTH ``johanna`` and ``johanna-sipola-ij``, BOTH ``granngarden`` and
``granng-rden`` (diacritics-vs-ASCII variants of GRANNGÅRDEN), BOTH
``anthropic-pbc`` and ``anthropics-pbc`` — facts about one real-world
entity scattered across two graph nodes. Everything downstream (entity
pages, dream consolidation, mentions, wiki joins) inherits the split.

Design commitments (read before changing):

1. **Proposal-gated, never auto-applied** (Rule 21 + the session-107
   lesson locked in ``project_entity_dedup``): every candidate lands in
   the unified ``/proposals`` inbox; the user approves. Approval routes
   through the EXISTING reversible merge (``KnowledgeGraph.
   merge_entities`` + ``entity_resolution_audit`` row) so every merge can
   be retracted from the Recent-merges panel.
2. **Two candidate tiers, two confidence levels.**
   - ``fold_equal``: ASCII-folded canonical names are equal or within
     edit-distance 1 (same entity_type, fold length ≥ ``min_fold_len``).
     Deterministic-high precision — proposed WITHOUT an LLM call.
   - ``first_name_containment``: a single-token person name equals the
     first token of EXACTLY ONE multi-token person name. Inherently
     ambiguous ("Maria" may be a different Maria), so it requires an LLM
     verdict over both sides' graph evidence. ≥2 full-name matches →
     skipped deterministically (can't merge a bare first name into one
     of two people).
3. **Verdicts are remembered.** ``different`` / ``unsure`` verdicts and
   user rejections land in a cooldown file so the same pair isn't
   re-asked every scan. Cooldowns expire (configurable days).
4. **NO graph.py / entity_registry.py edits** — this module only READS
   graph state (defensive snapshots) and calls the existing public merge
   API at approval time. (Those files carry parallel-session WIP as of
   2026-06-11; this module is deliberately collision-free.)
5. **Strategy in YAML** (Rule 12): thresholds, caps, prompt template,
   cooldown window in ``_meta/entity-identity/config/identity.yaml``,
   with a sync-surviving per-vault override at
   ``<vault>/agntspace/system/entity-identity.yaml`` (the ``_meta``
   boot-sync clobbers vault edits to skill configs — same pattern as
   entity-pages).
"""

from __future__ import annotations

import asyncio
import json
import logging
import unicodedata
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

_KIND = "entity-identity"

# Fallback when the skill YAML is missing/malformed.
_FALLBACK_CONFIG: dict = {  # arch:deterministic — degraded-mode safety net; canonical copy in _meta/entity-identity/config/identity.yaml
    "enabled": True,
    "cadence_hours": 24,
    "entity_types": ["person", "organization"],
    "min_fold_len": 5,
    "max_llm_pairs_per_scan": 5,
    "llm_timeout_seconds": 90,
    "llm_max_tokens": 250,
    "cooldown_days": 30,
    "exclude_slugs": [],
    "prompt_template": (
        "You are auditing a personal knowledge graph for duplicate entities.\n"
        "Decide whether these two entries refer to the SAME real-world "
        "{entity_type}.\n\n"
        "Entry A: \"{name_a}\" (slug: {slug_a})\nKnown facts:\n{evidence_a}\n\n"
        "Entry B: \"{name_b}\" (slug: {slug_b})\nKnown facts:\n{evidence_b}\n\n"
        "Answer with ONE JSON object, nothing else:\n"
        '{{"verdict": "same" | "different" | "unsure", "reason": "<one sentence>"}}\n'
        "Rules: only answer \"same\" when the evidence genuinely supports it "
        "(shared context, places, relations). A bare first name with no "
        "overlapping context is \"unsure\". Never guess."
    ),
}

_VAULT_OVERRIDE_REL = "agntspace/system/entity-identity.yaml"  # arch:deterministic — sync-surviving override path, entity_aliases.yaml convention
_COOLDOWN_REL = "agntspace/memory/graph/identity-cooldowns.json"  # arch:deterministic — sibling to entities.json/triples.json

_AUTHORITY_RANK = {"explicit": 3, "system": 2, "inferred": 1}  # arch:deterministic — mirrors the graph's authority hierarchy


# ---------------------------------------------------------------------------
# Pure helpers
# ---------------------------------------------------------------------------

def fold_name(name: str) -> str:
    """ASCII-fold + lowercase + collapse non-alnum runs to single dashes.

    "GRANNGÅRDEN" → "granngarden", "Granngarden" → "granngarden" — the two
    fold-EQUAL even though their canonical slugs diverge ("granng-rden" vs
    "granngarden"). This is deliberately DIFFERENT from the canonical slug
    derivation (which preserves non-ASCII positions as dashes): the fold is
    a COMPARISON key for identity, never a storage identifier.
    """
    if not isinstance(name, str) or not name:
        return ""
    decomposed = unicodedata.normalize("NFKD", name)
    ascii_only = decomposed.encode("ascii", "ignore").decode("ascii").lower()
    out: list[str] = []
    prev_dash = True  # suppress leading dash
    for ch in ascii_only:
        if ch.isalnum():
            out.append(ch)
            prev_dash = False
        elif not prev_dash:
            out.append("-")
            prev_dash = True
    return "".join(out).rstrip("-")


def edit_distance_le1(a: str, b: str) -> bool:
    """True iff Levenshtein(a, b) <= 1. One-pass, no DP table."""
    if a == b:
        return True
    la, lb = len(a), len(b)
    if abs(la - lb) > 1:
        return False
    if la > lb:
        a, b, la, lb = b, a, lb, la
    # la <= lb, diff in {0, 1}
    i = j = 0
    edited = False
    while i < la and j < lb:
        if a[i] == b[j]:
            i += 1
            j += 1
            continue
        if edited:
            return False
        edited = True
        if la == lb:
            i += 1  # substitution
        j += 1  # insertion into a / skip in b
    return True


def _is_active(ent: dict) -> bool:
    status = str(ent.get("status") or "active").lower()
    return status in ("", "active")


def choose_keep_side(
    slug_a: str, ent_a: dict, slug_b: str, ent_b: dict,
    triple_counts: dict[str, int] | None = None,
) -> tuple[str, str]:
    """Deterministic (keep, remove) ordering for a merge pair.

    Preference order: higher authority > more triples > more aliases >
    mixed-case canonical name (reads better than ALLCAPS) > shorter slug >
    lexicographic (stability tiebreak).
    """
    counts = triple_counts or {}

    def rank(slug: str, ent: dict) -> tuple:
        name = str(ent.get("canonical_name") or "")
        return (
            _AUTHORITY_RANK.get(str(ent.get("authority") or "inferred"), 1),
            counts.get(slug, 0),
            len(ent.get("aliases") or []),
            1 if (name and not name.isupper()) else 0,
            -len(slug),
            # final stability tiebreak handled below
        )

    ra, rb = rank(slug_a, ent_a), rank(slug_b, ent_b)
    if ra > rb:
        return slug_a, slug_b
    if rb > ra:
        return slug_b, slug_a
    return (slug_a, slug_b) if slug_a < slug_b else (slug_b, slug_a)


def pair_key(slug_a: str, slug_b: str) -> str:
    """Order-independent cooldown/dedup key for a pair."""
    lo, hi = sorted((slug_a, slug_b))
    return f"{lo}::{hi}"


def count_triples_per_slug(triples: list[dict]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for t in triples:
        if not isinstance(t, dict):
            continue
        if str(t.get("status") or "active") not in ("", "active"):
            continue
        for side in ("subject", "object"):
            s = t.get(side)
            if isinstance(s, str) and s:
                counts[s] = counts.get(s, 0) + 1
    return counts


def find_fold_equal_pairs(
    entities: dict[str, dict], *, entity_types: list[str], min_fold_len: int,
    exclude: set[str] | None = None,
) -> list[dict]:
    """Deterministic tier: fold-equal or fold-edit-distance-1 pairs.

    Same entity_type required (a person never merges into an org here).
    Distance-1 comparison is bucketed by (first 4 fold chars) so a 7000-
    entity registry doesn't go O(N²); pairs differing in their first 4
    folded chars are out of scope by design (documented precision
    tradeoff — the observed live classes all share long prefixes).
    """
    exclude = exclude or set()
    eligible: list[tuple[str, dict, str]] = []
    for slug, ent in entities.items():
        if not isinstance(ent, dict) or slug in exclude or not _is_active(ent):
            continue
        if str(ent.get("entity_type") or "") not in entity_types:
            continue
        fold = fold_name(str(ent.get("canonical_name") or slug))
        if len(fold) >= min_fold_len:
            eligible.append((slug, ent, fold))

    pairs: list[dict] = []
    seen: set[str] = set()
    # Exact fold collisions.
    by_fold: dict[tuple[str, str], list[int]] = {}
    for i, (slug, ent, fold) in enumerate(eligible):
        by_fold.setdefault((str(ent.get("entity_type")), fold), []).append(i)
    for (_etype, _fold), idxs in by_fold.items():
        for ai in range(len(idxs)):
            for bi in range(ai + 1, len(idxs)):
                a, b = eligible[idxs[ai]], eligible[idxs[bi]]
                key = pair_key(a[0], b[0])
                if key not in seen:
                    seen.add(key)
                    pairs.append({"a": a[0], "b": b[0], "rule": "fold_equal", "fold": _fold})
    # Distance-1 within 4-char-prefix buckets.
    by_prefix: dict[tuple[str, str], list[int]] = {}
    for i, (slug, ent, fold) in enumerate(eligible):
        by_prefix.setdefault((str(ent.get("entity_type")), fold[:4]), []).append(i)
    for idxs in by_prefix.values():
        for ai in range(len(idxs)):
            for bi in range(ai + 1, len(idxs)):
                a, b = eligible[idxs[ai]], eligible[idxs[bi]]
                if a[2] == b[2]:
                    continue  # exact handled above
                if edit_distance_le1(a[2], b[2]):
                    key = pair_key(a[0], b[0])
                    if key not in seen:
                        seen.add(key)
                        pairs.append({"a": a[0], "b": b[0], "rule": "fold_equal", "fold": a[2]})
    return pairs


def find_first_name_pairs(
    entities: dict[str, dict], *, exclude: set[str] | None = None,
) -> list[dict]:
    """LLM-verification tier: bare first name ⊂ exactly ONE full name.

    Persons only — single-token org names matching an org's first word
    ("Apple" vs "Apple Store Stockholm") are a different, riskier class.
    ≥2 full-name candidates → ambiguous → skipped (load-bearing precision
    rule: a bare "Johanna" matching two Johannas can't be merged into
    either).
    """
    exclude = exclude or set()
    singles: list[tuple[str, str]] = []   # (slug, fold)
    multis: list[tuple[str, str]] = []    # (slug, fold)
    for slug, ent in entities.items():
        if not isinstance(ent, dict) or slug in exclude or not _is_active(ent):
            continue
        if str(ent.get("entity_type") or "") != "person":
            continue
        fold = fold_name(str(ent.get("canonical_name") or slug))
        if not fold:
            continue
        if "-" in fold:
            multis.append((slug, fold))
        elif len(fold) >= 3:
            singles.append((slug, fold))

    pairs: list[dict] = []
    for s_slug, s_fold in singles:
        matches = [m_slug for m_slug, m_fold in multis if m_fold.startswith(s_fold + "-")]
        if len(matches) == 1:
            pairs.append({
                "a": s_slug, "b": matches[0],
                "rule": "first_name_containment",
            })
    return pairs


def gather_evidence(slug: str, triples: list[dict], *, max_items: int = 6) -> str:
    """Compact fact lines about a slug for the LLM verdict prompt."""
    lines: list[str] = []
    for t in triples:
        if not isinstance(t, dict):
            continue
        if str(t.get("status") or "active") not in ("", "active"):
            continue
        subj, obj = t.get("subject"), t.get("object")
        if slug not in (subj, obj):
            continue
        pred = str(t.get("predicate") or "related_to").replace("_", " ")
        other = obj if subj == slug else subj
        val = other or t.get("object_literal") or "?"
        ctx = t.get("situational_context") or {}
        quote = ""
        if isinstance(ctx, dict):
            raw = str(ctx.get("source_quote") or ctx.get("snippet") or "").strip()
            if raw:
                quote = f' — "{raw[:120]}"'
        lines.append(f"- {pred}: {val}{quote}")
        if len(lines) >= max_items:
            break
    return "\n".join(lines) if lines else "- (no recorded facts)"


def parse_verdict(raw: str) -> tuple[str, str]:
    """Extract (verdict, reason) from LLM output. Fail-soft to 'unsure'."""
    text = (raw or "").strip()
    if not text:
        return "unsure", "empty LLM response"
    # Try JSON (with fence tolerance).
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
                if verdict in ("same", "different", "unsure"):
                    return verdict, str(obj.get("reason") or "")[:300]
        except Exception:  # noqa: BLE001
            pass
    low = text.lower()
    for v in ("same", "different", "unsure"):
        if f'"{v}"' in low or f"verdict: {v}" in low:
            return v, text[:300]
    return "unsure", "unparseable LLM response"


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------

class EntityIdentityService:
    """Scans the registry for split-brain pairs and writes merge proposals.

    Heartbeat-driven (cadence in YAML) and manually triggerable via
    ``POST /api/graph/identity-proposals/scan`` /
    ``agntspace identity-scan``. ``scan`` is async (LLM verification);
    its file I/O is small JSON reads/writes.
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
                raw = loader.load_skill_config_file("entity-identity", "identity.yaml")
                if isinstance(raw, dict):
                    block = raw.get("entity_identity", raw)
                    if isinstance(block, dict):
                        cfg.update({k: v for k, v in block.items() if v is not None})
            except Exception:  # noqa: BLE001
                log.debug("entity-identity config load failed; using fallback", exc_info=True)
        return self._apply_vault_override(cfg)

    def _apply_vault_override(self, cfg: dict) -> dict:
        """Sync-surviving per-vault override (``_meta`` boot-sync clobbers
        vault edits to skill configs — see the entity-pages precedent)."""
        path = self._vault_root / _VAULT_OVERRIDE_REL
        try:
            if not path.exists():
                return cfg
            import yaml

            raw = yaml.safe_load(path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                return cfg
            block = raw.get("entity_identity", raw)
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
            log.debug("entity-identity vault override ignored", exc_info=True)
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
            log.debug("entity-identity cooldown save failed", exc_info=True)

    def record_cooldown(self, key: str, verdict: str, *, days: float) -> None:
        cooldowns = self.load_cooldowns()
        until = datetime.now(UTC) + timedelta(days=max(0.0, days))
        cooldowns[key] = {"until": until.isoformat(), "verdict": verdict}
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
        self, cfg: dict, pair: dict, entities: dict, triples: list[dict],
    ) -> tuple[str, str]:
        """Returns (verdict, reason). NEVER raises — failure is 'unsure'."""
        if self._llm is None:
            return "unsure", "llm_unavailable"
        try:
            from agntspace.llm.base import Message

            a, b = pair["a"], pair["b"]
            ent_a, ent_b = entities.get(a) or {}, entities.get(b) or {}
            prompt = str(cfg.get("prompt_template") or _FALLBACK_CONFIG["prompt_template"]).format(
                entity_type=str(ent_a.get("entity_type") or "entity"),
                name_a=str(ent_a.get("canonical_name") or a), slug_a=a,
                name_b=str(ent_b.get("canonical_name") or b), slug_b=b,
                evidence_a=gather_evidence(a, triples),
                evidence_b=gather_evidence(b, triples),
            )
            response = await asyncio.wait_for(
                self._llm.complete(
                    messages=[Message(role="user", content=prompt)],
                    system="You audit knowledge graphs for duplicate entities. Answer with one JSON object only.",
                    max_tokens=int(cfg.get("llm_max_tokens", 250)),
                    temperature=0.0,
                    model=self._resolve_model(),
                ),
                timeout=float(cfg.get("llm_timeout_seconds", 90)),
            )
            return parse_verdict(getattr(response, "content", "") or "")
        except TimeoutError:
            return "unsure", "llm_timeout"
        except Exception as exc:  # noqa: BLE001
            log.debug("entity-identity LLM verdict failed", exc_info=True)
            return "unsure", f"llm_error: {str(exc)[:120]}"

    # -- scan ---------------------------------------------------------------

    async def scan(
        self, *, dry_run: bool = True, max_llm_pairs: int | None = None,
        caller: str = "api",
    ) -> dict:
        cfg = self.config()
        if not bool(cfg.get("enabled", True)):
            return {"status": "disabled"}

        entities = self._snapshot_entities()
        triples = self._snapshot_triples()
        if not entities:
            return {"status": "no_entities"}

        exclude = {str(s) for s in (cfg.get("exclude_slugs") or [])}
        entity_types = [str(t) for t in (cfg.get("entity_types") or ["person", "organization"])]
        min_fold = int(cfg.get("min_fold_len", 5))
        cooldowns = self.load_cooldowns()
        counts = count_triples_per_slug(triples)

        from agntspace.automation.capability_proposals import list_pending, write_proposal

        # Pending dedup: proposal targets are "keep<-remove"; normalize
        # back into the order-independent pair key so a pair already in
        # the inbox isn't re-detected as fresh (idempotent re-scan).
        pending_targets: set[str] = set()
        try:
            for p in list_pending(self._vault_root, _KIND):
                t = str(p.target or "")
                if "<-" in t:
                    keep_t, remove_t = t.split("<-", 1)
                    pending_targets.add(pair_key(keep_t, remove_t))
        except Exception:  # noqa: BLE001
            pending_targets = set()

        fold_pairs = find_fold_equal_pairs(
            entities, entity_types=entity_types, min_fold_len=min_fold, exclude=exclude,
        )
        name_pairs = find_first_name_pairs(entities, exclude=exclude)

        def _fresh(pair: dict) -> bool:
            key = pair_key(pair["a"], pair["b"])
            entry = cooldowns.get(key)
            if entry and self._cooldown_active(entry):
                return False
            return key not in pending_targets

        fold_fresh = [p for p in fold_pairs if _fresh(p)]
        name_fresh = [p for p in name_pairs if _fresh(p)]

        llm_cap = int(max_llm_pairs if max_llm_pairs is not None
                      else cfg.get("max_llm_pairs_per_scan", 5))
        name_batch = name_fresh[: max(0, llm_cap)]

        report: dict[str, Any] = {
            "status": "dry_run" if dry_run else "ok",
            "fold_pairs_total": len(fold_pairs),
            "fold_pairs_fresh": len(fold_fresh),
            "name_pairs_total": len(name_pairs),
            "name_pairs_fresh": len(name_fresh),
            "name_pairs_llm_checked": 0,
            "proposals_written": 0,
            "verdicts": [],
            "candidates": [],
        }

        def _describe(pair: dict, extra: dict | None = None) -> dict:
            a, b = pair["a"], pair["b"]
            keep, remove = choose_keep_side(a, entities.get(a) or {}, b, entities.get(b) or {}, counts)
            d = {
                "keep_slug": keep, "remove_slug": remove,
                "keep_name": str((entities.get(keep) or {}).get("canonical_name") or keep),
                "remove_name": str((entities.get(remove) or {}).get("canonical_name") or remove),
                "entity_type": str((entities.get(keep) or {}).get("entity_type") or ""),
                "rule": pair["rule"],
            }
            d.update(extra or {})
            return d

        approved_candidates: list[dict] = [_describe(p) for p in fold_fresh]

        if dry_run:
            report["candidates"] = approved_candidates + [
                _describe(p, {"needs_llm": True}) for p in name_batch
            ]
            return report

        # LLM tier (apply mode only — verdicts cost money/time).
        cooldown_days = float(cfg.get("cooldown_days", 30))
        for pair in name_batch:
            verdict, reason = await self._llm_verdict(cfg, pair, entities, triples)
            report["name_pairs_llm_checked"] += 1
            report["verdicts"].append({
                "pair": pair_key(pair["a"], pair["b"]), "verdict": verdict, "reason": reason,
            })
            if verdict == "same":
                approved_candidates.append(_describe(pair, {"llm_reason": reason}))
            elif verdict in ("different", "unsure"):
                self.record_cooldown(pair_key(pair["a"], pair["b"]), verdict, days=cooldown_days)

        for cand in approved_candidates:
            target = f"{cand['keep_slug']}<-{cand['remove_slug']}"
            title = f"Merge '{cand['remove_name']}' into '{cand['keep_name']}'"
            # description and rationale feed DIFFERENT slots on the card —
            # the summary line and the Rule-26 cause block — so they must not
            # be the same string. Passing one text for both printed it twice,
            # one paragraph directly above the other. Split by role:
            # description = what this costs the user, rationale = what the
            # detector measured.
            description = (
                "Facts about one real-world entity are split across two graph "
                "nodes, so anything asking about it — entity page, dream "
                "consolidation, a chat question — sees only one half."
            )
            rationale = (
                f"Rule: {cand['rule']}. Both nodes are active "
                f"{cand['entity_type'] or 'entities'} whose names fold to the "
                "same string. Approval merges reversibly (entity_resolution_audit "
                "row — retract from the Recent merges panel)."
            )
            if cand.get("llm_reason"):
                rationale += f" LLM verdict: {cand['llm_reason']}"
            proposal, err = write_proposal(
                self._vault_root, _KIND,
                target=target, title=title,
                description=description,
                rationale=rationale,
                proposed_by="entity-identity-detector",
                payload=cand,
            )
            if proposal is not None:
                report["proposals_written"] += 1
            elif err:
                log.debug("entity-identity proposal write failed: %s", err)

        report["candidates"] = approved_candidates
        self._log_activity(
            "entity_identity_scanned",
            f"Identity scan: {report['proposals_written']} merge proposal(s) "
            f"from {len(fold_pairs)} fold-pair(s) + "
            f"{report['name_pairs_llm_checked']} LLM-checked name pair(s)",
            {k: v for k, v in report.items() if k not in ("candidates", "verdicts")}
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
            log.debug("entity-identity activity log failed", exc_info=True)

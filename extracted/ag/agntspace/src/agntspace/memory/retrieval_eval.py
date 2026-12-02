"""Retrieval-quality eval harness (Session C / P2).

Makes the P1 retrieval (fusion ranker + auto-injection) **measurable and
regression-proof** — audit gap G5. A LOCOMO / LongMemEval-style harness: a
fixed set of ``question → expected-memory`` cases run through the SAME
``gather_ranked_memories`` retriever the live agent uses, scored on whether
the right memory surfaced in the top-K.

Metrics (all true counts — Rule 20, never a sliced length):
  - ``hit_rate``    — fraction of cases whose expected memory appeared in top-K
  - ``mrr``         — mean reciprocal rank of the first matching candidate
  - ``recall_at_1`` — fraction whose expected memory was the #1 result

Cases come from (in priority order):
  1. ``memory-recall/config/eval-cases.yaml`` (vault-first; the user's own
     LOCOMO set — the only way to eval "on the user's own vault"),
  2. ``generate_cases_from_graph`` — auto-derived name-recall sanity cases so
     the harness is runnable on ANY vault with zero authoring.

Matching is content-based + language-agnostic (Rule 11): a case hits when any
of its ``expect`` substrings appears (case-insensitive) in a top-K candidate's
text. No graph-internal coupling, so it scores the tool path and the
auto-injection path identically.
"""

from __future__ import annotations

import logging
from dataclasses import asdict, dataclass, field

from agntspace.memory.retrieval import gather_ranked_memories

log = logging.getLogger(__name__)


@dataclass
class EvalCase:
    """One eval case. Two kinds (tightening C6):

    - ``recall`` (default): a question + the substring(s) that should appear
      in a retrieved memory for it to count as a hit.
    - ``abstain``: a should-abstain NEGATIVE — a query the vault has nothing
      relevant for. Passes when retrieval would inject NOTHING (``found``
      False, or ``abstain`` True under the caller's abstention floor).
      ``expect`` is unused for this kind.
    """

    question: str
    expect: list[str]
    note: str = ""
    kind: str = "recall"

    @staticmethod
    def from_raw(raw: dict) -> EvalCase | None:
        """Parse a YAML case dict, fail-soft (returns None if unusable)."""
        if not isinstance(raw, dict):
            return None
        q = raw.get("question")
        if not isinstance(q, str) or not q.strip():
            return None
        kind = str(raw.get("kind", "recall")).strip().lower()
        if kind not in ("recall", "abstain"):
            return None
        exp = raw.get("expect")
        if isinstance(exp, str):
            expects = [exp]
        elif isinstance(exp, list):
            expects = [str(e) for e in exp if isinstance(e, (str, int, float)) and str(e).strip()]
        else:
            expects = []
        if kind == "recall" and not expects:
            return None
        return EvalCase(question=q.strip(), expect=expects,
                        note=str(raw.get("note", "")), kind=kind)


@dataclass
class CaseResult:
    question: str
    hit: bool                   # recall: expected memory in top-K; abstain: correctly suppressed
    rank: int | None            # 1-based rank of first matching candidate; None on miss/abstain
    reciprocal_rank: float      # 1/rank, or 0.0 on miss/abstain
    matched_expect: str | None  # which expect substring matched (recall only)
    note: str = ""
    kind: str = "recall"
    # Best raw attention cosine in the pool for this query (None when the
    # rerank didn't run). THE number that tunes the abstention floor: abstain
    # cases should sit below it, recall cases above (C6).
    top_attention: float | None = None
    # Best cross-encoder score among the surviving top-K (None when the C7
    # rerank stage is disabled/unavailable) — proves the stage fired and
    # gives the same tuning visibility the attention column has.
    top_cross_score: float | None = None


@dataclass
class EvalReport:
    """Aggregate metrics. ``hit_rate``/``hits``/``total`` cover ALL cases
    (a pass = recall hit OR correct abstention); ``mrr``/``recall_at_1`` are
    computed over RECALL cases only (an abstain case has no rank, and letting
    its 0.0 drag MRR would misreport ranking quality — Rule 20); the
    ``abstain_*`` fields break out the negative set. All true counts.
    """

    top_k: int
    total: int
    hits: int
    hit_rate: float
    mrr: float
    recall_at_1: float
    recall_total: int = 0
    abstain_total: int = 0
    abstain_passed: int = 0
    abstain_pass_rate: float = 0.0
    results: list[CaseResult] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def _first_match_rank(ranked: list[dict], expects: list[str]) -> tuple[int | None, str | None]:
    """Return (1-based rank, matched-substring) of the first top-K candidate
    whose text contains any expect substring (case-insensitive), else (None, None)."""
    low_expects = [(e, e.lower()) for e in expects if e]
    for cand in ranked:
        text = str(cand.get("text", "")).lower()
        if not text:
            continue
        for original, low in low_expects:
            if low and low in text:
                rank = cand.get("rank")
                return (int(rank) if isinstance(rank, int) else None), original
    return None, None


async def run_eval(
    cases: list[EvalCase],
    *,
    knowledge_graph: object | None = None,
    vault_search: object | None = None,
    vault_embeddings: object | None = None,
    memory_engine: object | None = None,
    top_k: int = 5,
    scope: str = "all",
    include_daily: bool = True,
    abstention_floor: float | None = None,
    skill_loader: object | None = None,
    vault_root: object | None = None,
    path_mtime: object | None = None,
) -> EvalReport:
    """Run every case through ``gather_ranked_memories`` and score it.

    Pure measurement — no writes, fail-open per case (a case that raises is
    recorded as a miss, never aborts the run). ``abstention_floor`` should be
    the LIVE injection floor (auto-injection.yaml ``min_attention_score``) so
    ``abstain`` cases score exactly what production would have suppressed;
    ``skill_loader``/``vault_root``/``path_mtime`` (C7/C5) likewise make the
    eval rank through the SAME fusion profile + recency hook production uses.
    """
    results: list[CaseResult] = []
    for case in cases:
        found = False
        abstained = False
        top_attention: float | None = None
        ranked: list[dict] = []
        try:
            res = await gather_ranked_memories(
                knowledge_graph=knowledge_graph,
                vault_search=vault_search,
                vault_embeddings=vault_embeddings,
                memory_engine=memory_engine,
                query=case.question,
                top_k=top_k,
                scope=scope,
                include_daily=include_daily,
                abstention_floor=abstention_floor,
                skill_loader=skill_loader,
                vault_root=vault_root,
                path_mtime=path_mtime,
            )
            found = bool(res.get("found"))
            abstained = bool(res.get("abstain"))
            ta = res.get("top_attention")
            top_attention = round(float(ta), 4) if isinstance(ta, (int, float)) else None
            ranked = res.get("ranked") or []
            cross = [it.get("cross_score") for it in ranked
                     if isinstance(it.get("cross_score"), (int, float))]
            top_cross = round(max(cross), 4) if cross else None
        except Exception:
            log.debug("eval case failed: %s", case.question, exc_info=True)
            top_cross = None

        if case.kind == "abstain":
            # Pass = production would have injected NOTHING for this turn.
            results.append(CaseResult(
                question=case.question,
                hit=(not found) or abstained,
                rank=None,
                reciprocal_rank=0.0,
                matched_expect=None,
                note=case.note,
                kind="abstain",
                top_attention=top_attention,
                top_cross_score=top_cross,
            ))
            continue

        # recall: the block must NOT have been suppressed AND contain the memory.
        rank, matched = (None, None) if abstained else _first_match_rank(ranked, case.expect)
        results.append(CaseResult(
            question=case.question,
            hit=rank is not None,
            rank=rank,
            reciprocal_rank=(1.0 / rank) if rank else 0.0,
            matched_expect=matched,
            note=case.note,
            kind="recall",
            top_attention=top_attention,
            top_cross_score=top_cross,
        ))

    total = len(results)
    hits = sum(1 for r in results if r.hit)
    recall_results = [r for r in results if r.kind == "recall"]
    abstain_results = [r for r in results if r.kind == "abstain"]
    n_recall = len(recall_results)
    abstain_passed = sum(1 for r in abstain_results if r.hit)
    mrr = (sum(r.reciprocal_rank for r in recall_results) / n_recall) if n_recall else 0.0
    recall_at_1 = (sum(1 for r in recall_results if r.rank == 1) / n_recall) if n_recall else 0.0
    return EvalReport(
        top_k=top_k,
        total=total,
        hits=hits,
        hit_rate=(hits / total) if total else 0.0,
        mrr=round(mrr, 4),
        recall_at_1=round(recall_at_1, 4),
        recall_total=n_recall,
        abstain_total=len(abstain_results),
        abstain_passed=abstain_passed,
        abstain_pass_rate=(abstain_passed / len(abstain_results)) if abstain_results else 0.0,
        results=results,
    )


# Sync-surviving user override (entity-identity.yaml convention): the skills
# tree is VENDOR-SYNCED — a shipped change to eval-cases.yaml refreshes the
# vault copy, which would clobber user-authored cases stored there (it did,
# live, 2026-07-19). User cases therefore live OUTSIDE the synced tree.
_VAULT_OVERRIDE_REL = "agntspace/system/eval-cases.yaml"  # arch:deterministic — sync-surviving override path


def _load_override_raw(vault_root: object | None) -> dict:
    """Parse the sync-surviving override file. Fail-open to ``{}``."""
    if not vault_root:
        return {}
    try:
        from pathlib import Path

        path = Path(vault_root) / _VAULT_OVERRIDE_REL
        if not path.exists():
            return {}
        import yaml

        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except Exception:
        log.debug("eval-cases vault override ignored", exc_info=True)
        return {}


def _parse_cases(block: object) -> list[EvalCase]:
    if not isinstance(block, list):
        return []
    out: list[EvalCase] = []
    for raw_case in block:
        parsed = EvalCase.from_raw(raw_case)
        if parsed is not None:
            out.append(parsed)
    return out


def load_eval_cases(skill_loader: object | None, vault_root: object | None = None) -> list[EvalCase]:
    """Load user-authored eval cases.

    Priority: the sync-surviving override (``agntspace/system/eval-cases.yaml``,
    where a user's own cases belong) wins outright when it carries any; else
    the skill-tree ``memory-recall/config/eval-cases.yaml`` (which ships as an
    empty template and is refreshed by the defaults sync). Fail-open to ``[]``.
    """
    override = _parse_cases(_load_override_raw(vault_root).get("cases"))
    if override:
        return override
    if skill_loader is None or not hasattr(skill_loader, "load_skill_config_file"):
        return []
    try:
        raw = skill_loader.load_skill_config_file("memory-recall", "eval-cases.yaml")
    except Exception:
        log.debug("eval-cases.yaml load failed", exc_info=True)
        return []
    return _parse_cases(raw.get("cases") if isinstance(raw, dict) else None)


class RetrievalEvalMonitor:
    """Heartbeat-driven periodic retrieval-quality eval (tightening C6).

    Eyes for the retrieval layer: on a YAML-configured cadence, runs the
    user's eval cases (or the auto name-recall fallback) through the LIVE
    retriever with the LIVE injection abstention floor, records the metrics
    as a low-importance activity event, and escalates to a high-importance
    ``retrieval_quality_degraded`` event when ``hit_rate`` drops below the
    configured floor — so a silent retrieval regression becomes a visible
    signal instead of slowly-worse recall nobody can point at.

    Strategy (enabled / cadence_hours / top_k / max_cases / min_hit_rate /
    min_cases_for_alert) lives in the ``monitor:`` block of
    ``memory-recall/config/eval-cases.yaml`` (Rule 12); the abstention floor
    is read from ``auto-injection.yaml`` — the SAME key production injection
    reads, so the eval can never drift from live behavior. Read-only apart
    from activity events; every boundary fail-open.
    """

    _DEFAULTS: dict[str, object] = {  # arch:deterministic — degraded-mode fallback; canonical knobs in eval-cases.yaml `monitor:`
        "enabled": True,
        "cadence_hours": 24,
        "top_k": 8,  # matches the C4 injection depth — eval what production shows
        "max_cases": 40,
        "min_hit_rate": 0.6,
        "min_cases_for_alert": 5,
    }

    def __init__(
        self,
        *,
        knowledge_graph: object | None = None,
        vault_search: object | None = None,
        vault_embeddings: object | None = None,
        memory_engine: object | None = None,
        skill_loader: object | None = None,
        activity_logger: object | None = None,
        vault_root: object | None = None,
    ) -> None:
        self._graph = knowledge_graph
        self._search = vault_search
        self._embeddings = vault_embeddings
        self._memory_engine = memory_engine
        self._skill_loader = skill_loader
        self._activity = activity_logger
        self._vault_root = vault_root

    def _load_config(self) -> dict:
        cfg = dict(self._DEFAULTS)
        loader = self._skill_loader
        if loader is not None and hasattr(loader, "load_skill_config_file"):
            try:
                raw = loader.load_skill_config_file("memory-recall", "eval-cases.yaml")
                block = raw.get("monitor") if isinstance(raw, dict) else None
                if isinstance(block, dict):
                    cfg.update({k: block[k] for k in cfg if k in block})
            except Exception:
                log.debug("eval monitor config load failed", exc_info=True)
        # The sync-surviving override may also tune the monitor (same file
        # the user's cases live in) — it wins over the skill-tree block.
        ov = _load_override_raw(self._vault_root).get("monitor")
        if isinstance(ov, dict):
            cfg.update({k: ov[k] for k in cfg if k in ov})
        return cfg

    def _live_abstention_floor(self) -> float | None:
        """The production injection floor — one source of truth, no drift."""
        loader = self._skill_loader
        if loader is None or not hasattr(loader, "load_skill_config_file"):
            return None
        try:
            raw = loader.load_skill_config_file("memory-recall", "auto-injection.yaml")
            block = raw.get("auto_injection") if isinstance(raw, dict) else None
            floor = block.get("min_attention_score") if isinstance(block, dict) else None
            if isinstance(floor, (int, float)) and floor > 0:
                return float(floor)
        except Exception:
            log.debug("eval monitor floor load failed", exc_info=True)
        return None

    @property
    def enabled(self) -> bool:
        return bool(self._load_config().get("enabled", True))

    @property
    def cadence_hours(self) -> float:
        try:
            return float(self._load_config().get("cadence_hours", 24))
        except (TypeError, ValueError):
            return 24.0

    async def run(self) -> dict:
        """One eval sweep. Returns the metrics dict (also logged). Never raises."""
        try:
            cfg = self._load_config()
            cases = load_eval_cases(self._skill_loader, vault_root=self._vault_root)
            case_source = "user"
            if not cases:
                cases = generate_cases_from_graph(
                    self._graph, max_cases=int(cfg.get("max_cases", 40)))
                case_source = "auto:graph-name-recall"
            cases = cases[: int(cfg.get("max_cases", 40))]
            if not cases:
                return {"ran": False, "reason": "no cases available"}

            report = await run_eval(
                cases,
                knowledge_graph=self._graph,
                vault_search=self._search,
                vault_embeddings=self._embeddings,
                memory_engine=self._memory_engine,
                top_k=int(cfg.get("top_k", 5)),
                abstention_floor=self._live_abstention_floor(),
                skill_loader=self._skill_loader,
                vault_root=self._vault_root,
            )
            metrics = {
                "ran": True,
                "case_source": case_source,
                "total": report.total,
                "hit_rate": report.hit_rate,
                "mrr": report.mrr,
                "recall_at_1": report.recall_at_1,
                "recall_total": report.recall_total,
                "abstain_total": report.abstain_total,
                "abstain_passed": report.abstain_passed,
                "misses": [
                    {"question": r.question[:120], "kind": r.kind,
                     "note": r.note[:80], "top_attention": r.top_attention}
                    for r in report.results if not r.hit
                ][:10],
            }

            degraded = (
                report.total >= int(cfg.get("min_cases_for_alert", 5))
                and report.hit_rate < float(cfg.get("min_hit_rate", 0.6))
            )
            if self._activity is not None:
                try:
                    self._activity.log(
                        category="memory",
                        action="retrieval_eval_report",
                        summary=(
                            f"Retrieval eval: {report.hits}/{report.total} passed "
                            f"(hit_rate {report.hit_rate:.2f}, MRR {report.mrr:.2f}, "
                            f"{case_source})"
                        ),
                        details=metrics,
                        importance="low",
                    )
                    if degraded:
                        self._activity.log(
                            category="memory",
                            action="retrieval_quality_degraded",
                            summary=(
                                f"Retrieval quality below floor: hit_rate "
                                f"{report.hit_rate:.2f} < {cfg.get('min_hit_rate')} "
                                f"over {report.total} case(s) ({case_source})"
                            ),
                            details=metrics,
                            importance="high",
                        )
                except (TypeError, AttributeError):
                    # Programming errors SURFACE. A broad `except` here hid an
                    # `await` on the synchronous ActivityLogger.log for months:
                    # the first log fired, the await then raised, and the
                    # `retrieval_quality_degraded` alert below it was never
                    # reached — the quality alarm was dead and said nothing.
                    raise
                except Exception:
                    log.exception("eval monitor activity log failed")
            metrics["degraded"] = degraded
            return metrics
        except Exception:
            # VISIBLE (exception, not debug): this is the outer net for a
            # background monitor, so it must not crash the loop — but a
            # DEBUG line is invisible in /logs, which is how the dead
            # await above survived. Programming errors re-raised by the
            # inner handler land here and are now reported as errors.
            log.exception("retrieval eval monitor run failed")
            return {"ran": False, "reason": "error"}


def generate_cases_from_graph(knowledge_graph: object | None, *, max_cases: int = 20) -> list[EvalCase]:
    """Auto-derive name-recall sanity cases from the registry so the harness
    is runnable on ANY vault: ask for each entity by name, expect its name to
    surface. Picks the most-connected entities first (the ones that matter).

    A regression that breaks fusion/ranking makes these miss — a real signal,
    not a tautology, because the entity competes against every other layer's
    candidates in the fused top-K.
    """
    if knowledge_graph is None:
        return []
    registry = getattr(knowledge_graph, "_registry", None) or getattr(knowledge_graph, "registry", None)
    entities = getattr(registry, "entities", None)
    if not isinstance(entities, dict) or not entities:
        return []

    def _connections(item: tuple) -> int:
        ent = item[1] if isinstance(item[1], dict) else {}
        for key in ("connection_count", "connections", "access_count"):
            v = ent.get(key)
            if isinstance(v, int):
                return v
        return 0

    ordered = sorted(entities.items(), key=_connections, reverse=True)
    out: list[EvalCase] = []
    for _slug, ent in ordered:
        if len(out) >= max_cases:
            break
        if not isinstance(ent, dict):
            continue
        name = ent.get("canonical_name") or ent.get("name")
        if not isinstance(name, str) or not name.strip():
            continue
        out.append(EvalCase(question=name.strip(), expect=[name.strip()], note="auto:name-recall"))
    return out

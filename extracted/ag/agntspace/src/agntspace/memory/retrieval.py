"""Multi-signal memory retrieval — fuse + rerank across all layers.

This is the shared retrieval substrate behind BOTH:
  - the ``query_knowledge`` agent tool (Session A / P1a — sync, via ``_run_async``)
  - the per-turn auto-injection of a ``# Relevant Memories`` block into the
    chat prompt (Session B / P1b — async, awaited directly)

Before P1a, ``query_knowledge`` returned four side-by-side buckets (graph /
FTS5 / embeddings / daily-memory) with no cross-layer ranking — the agent had
to guess which bucket mattered.

Fusion is **weighted Reciprocal Rank Fusion** (tightening C1, 2026-07-19):
each signal column (attention / entity-match / keyword / semantic / salience
/ recency / graph-weight) contributes ``weight × (k+1)/(k + dense_rank)``
where the dense rank is computed *within that column only*. Only ORDER
within a column matters — raw scales never enter the arithmetic — so
heterogeneous scores (BM25 vs cosine vs effective_weight) can never poison
each other the way the old min-max-of-raw-scores fusion allowed (Cormack et
al. 2009: RRF outperforms score-based fusion on heterogeneous columns).
Before fusion, candidates are merged by canonical key (C2) so the same
document surfacing via FTS5 AND embeddings becomes ONE candidate with both
signals — cross-layer corroboration is real, not aspirational. After fusion,
an MMR pass (token-Jaccard) diversifies the top-K, and an optional
abstention floor on the raw attention score lets the auto-injection caller
suppress the whole block when nothing in the pool bears on the query (C3).

Everything is fail-open: a broken layer is skipped, a broken embedder falls
back to fusion without the attention signal, and an empty result set returns
``found=False`` — retrieval NEVER raises into a chat turn.

Strategy note (Rule 12): the *weights* below are a deterministic default
profile; eval-driven externalization to YAML is plan Session C. The
per-caller knobs (top_k, what to include, token budget) live in the caller's
skill config, not here.
"""

from __future__ import annotations

import asyncio
import logging
import re

from agntspace.text import extract_entity_candidates

log = logging.getLogger(__name__)


# Default fusion profile: weight per signal COLUMN (RRF contribution cap —
# a candidate ranked #1 in a column earns exactly its weight). Sums to 1.0
# so fused scores stay in [0, 1]. attention (query-conditioned embedding
# rerank — the headline signal) and entity_match (proper-noun overlap,
# Mem0's entity-linking trick) dominate; keyword (FTS5 BM25 order),
# semantic_doc (per-chunk cosine order), graph_weight (effective_weight
# order) and recency are corroborating columns.
FUSION_WEIGHTS: dict[str, float] = {  # arch:deterministic — default multi-signal fusion weights; eval-driven YAML externalization is tightening C7. Rebalanced 2026-06-24 after the recall-floor verify: a vague "what do I need to buy?" ranked ingested news + log.md + the user's own echoed question ABOVE the user's journal note. Added `salience` (path-derived author/source prior) and lifted `recency` 0.03→0.08 so recent user-authored content can compete.
    "attention": 0.30,
    "entity_match": 0.18,
    "keyword": 0.12,
    "semantic_doc": 0.10,
    "salience": 0.17,
    "recency": 0.08,
    "graph_weight": 0.05,
}

# Reciprocal-rank-fusion constant (Cormack et al. 2009). k=60 is the
# field-standard smoothing: rank 1 vs rank 2 differ by ~1.6%, so no single
# column can dominate on a hair-thin raw-score margin.
RRF_K = 60  # arch:deterministic — standard RRF smoothing constant; structural

# MMR diversity trade-off for top-K selection: λ·relevance − (1−λ)·max-sim.
MMR_LAMBDA = 0.75  # arch:deterministic — diversity/relevance balance for the MMR pass; structural default

# Recency half-life (days) for the cross-layer recency signal: content aged
# one half-life scores 0.5, two half-lives 0.25. Only ORDER enters the RRF,
# so the exact curve shape is a readability choice for the trace, not a
# ranking-strategy knob.
RECENCY_HALF_LIFE_DAYS = 30.0  # arch:deterministic — monotone age→score mapping; only order affects ranking

# How many graph facts (top by effective_weight) to flatten into the fused
# list. The entity-overview item carries the full neighbourhood; this caps
# the per-fact candidates so a hub entity can't flood the ranking.
GRAPH_FACTS_CAP = 8  # arch:deterministic — bound on flattened graph facts per query; structural anti-flood cap

# Map graph authority levels to a base relevance weight for the
# entity-overview candidate (specific facts carry their own effective_weight).
AUTHORITY_BASE_WEIGHT: dict[str, float] = {  # arch:deterministic — authority→base-weight mirror of the graph authority hierarchy; structural
    "explicit": 1.0,
    "system": 0.7,
    "inferred": 0.4,
}

# Salience prior: WHERE a candidate lives signals how much the USER authored it.
# The user's own journal + their chat outrank ingested news, digests, and
# operational logs — the 2026-06-24 recall-floor verify showed those drowning
# the user's journal note for a vague query. The canonical rule list lives in
# memory-recall/config/fusion.yaml (C7); these are the degraded-mode fallbacks.
_SALIENCE_DEFAULT = 0.55  # arch:deterministic — degraded-mode fallback; canonical value in fusion.yaml

# Ordered first-match-wins rules; each carries exactly ONE matcher —
# prefix/contains/suffix (on the candidate path) or source (exact).
_SALIENCE_RULES_FALLBACK: list[dict] = [  # arch:deterministic — degraded-mode fallback mirror of fusion.yaml `salience.rules`
    {"contains": "open-loops", "score": 0.97},   # distilled actionable intents (Layer C)
    {"prefix": "messages:", "score": 0.9},       # user/agent conversation — the recall floor
    {"prefix": "journal/user/", "score": 1.0},   # the user's own journal — highest
    {"prefix": "journal/agnt/", "score": 0.5},   # agent observations
    {"source": "daily_memory", "score": 0.6},    # agent daily memory
    {"prefix": "memory/", "score": 0.6},
    {"source": "activity_events", "score": 0.45},  # routine manual actions (GAP 4)
    {"prefix": "collections/", "score": 0.65},   # user-authored typed records (GAP 5)
    {"prefix": "finance/", "score": 0.5},        # factual transaction records (GAP 6)
    {"prefix": "system/extracted/", "score": 0.4},  # extracted binary shadow (GAP 7)
    {"contains": "/digests/", "score": 0.25},    # ingested news / sources — lowest
    {"contains": "/library/", "score": 0.25},
    {"contains": "/sources/", "score": 0.25},
    {"suffix": "log.md", "score": 0.2},          # operational log
    {"contains": "/wiki/", "score": 0.5},        # compiled knowledge
]


def _salience_for(
    candidate: dict,
    *,
    rules: list[dict] | None = None,
    default: float | None = None,
) -> float:
    """Author/source salience prior in [0,1] — a pure executor over ordered
    first-match-wins rules (strategy in fusion.yaml, Rule 12)."""
    if rules is None:
        rules = _SALIENCE_RULES_FALLBACK
    if not isinstance(default, (int, float)):
        default = _SALIENCE_DEFAULT
    detail = candidate.get("detail") or {}
    path = str(detail.get("path") or "")
    source = str(candidate.get("source") or "")
    for r in rules:
        try:
            if "prefix" in r:
                if path.startswith(str(r["prefix"])):
                    return float(r["score"])
            elif "contains" in r:
                if str(r["contains"]) in path:
                    return float(r["score"])
            elif "suffix" in r:
                if path.endswith(str(r["suffix"])):
                    return float(r["score"])
            elif "source" in r:
                if source == str(r["source"]):
                    return float(r["score"])
        except (TypeError, ValueError, KeyError):
            continue
    return float(default)


_QUESTION_MARKS = ("?", "？", "؟")  # arch:deterministic — Unicode interrogative terminators (Latin/fullwidth/Arabic), structural script coverage like the Unicode-aware \w convention, not content strategy
_BARE_QUESTION_MAX_TOKENS = 12  # arch:deterministic — structural bound: a bare question is short; question+answer docs run long
_MENTION_RESOLVE_LIMIT = 3  # arch:deterministic — structural bound on entity mentions resolved per query; a question naming 4+ entities is not an entity lookup


def _is_bare_question_message(candidate: dict) -> bool:
    """True for a message-mirror candidate whose content is a bare question.

    Sibling of :func:`_is_query_echo` (same self-noise class, 2026-07-19 C6
    live finding): the user's re-asked questions — "what do I need to buy?"
    in seven phrasings, mirrored 22 times — out-cosine the ANSWERS for any
    question-shaped query forever, because a question resembles a question
    more than an answer does. An utterance that only ASKS carries no recall
    payload, so it is dropped from the pool. Long question+answer messages
    survive via the token bound; only ``messages:`` docs are ever tested
    (files legitimately contain questions).
    """
    detail = candidate.get("detail") or {}
    if not str(detail.get("path") or "").startswith("messages:"):
        return False
    t = str(candidate.get("text") or "")
    tail = (t.split(". ", 1)[1] if ". " in t else t).strip()
    if not tail or not tail.endswith(_QUESTION_MARKS):
        return False
    return len(re.findall(r"\w+", tail, flags=re.UNICODE)) <= _BARE_QUESTION_MAX_TOKENS


def _candidate_is_muted(candidate: dict, topics: list[str]) -> bool:
    """True when the candidate touches a user-muted topic (E7 tail).

    Haystack = title + text + path + graph endpoints — every surface a topic
    identity lives on across the candidate kinds. Matching is word-boundary-
    aware (``mutes.is_muted_text``), so slug segments match and substrings
    inside words never do.
    """
    from agntspace.memory.mutes import is_muted_text

    detail = candidate.get("detail") or {}
    parts = [
        str(candidate.get("title") or ""),
        str(candidate.get("text") or ""),
        str(detail.get("path") or ""),
        str(detail.get("subject") or ""),
        str(detail.get("object") or ""),
        str(detail.get("name") or ""),
    ]
    return is_muted_text(" \n ".join(parts), topics)


# ── Fusion profile (C7 — strategy externalized to skill YAML) ──────────────

# Cross-encoder rerank defaults. Model choice is license-constrained (Rule 6):
# bge-reranker-v2-m3 (the plan's pick) is NOT in fastembed 0.8.0's registry;
# jina-reranker-v2-base-multilingual is CC-BY-NC (forbidden, commercial use);
# BAAI/bge-reranker-base is MIT (Tier 1) and the strongest licensed option.
# Swap the model in fusion.yaml when the runtime gains a licensed
# multilingual reranker.
_RERANK_FALLBACK: dict = {  # arch:deterministic — degraded-mode fallback; canonical knobs in fusion.yaml `rerank:`
    "enabled": False,
    "model": "BAAI/bge-reranker-base",
    "pool": 16,
    "max_text_chars": 512,
}

_FUSION_PROFILE_FALLBACK: dict = {  # arch:deterministic — degraded-mode fallback; canonical strategy in memory-recall/config/fusion.yaml
    "weights": FUSION_WEIGHTS,
    "rrf_k": RRF_K,
    "mmr_lambda": MMR_LAMBDA,
    "recency_half_life_days": RECENCY_HALF_LIFE_DAYS,
    "salience_default": _SALIENCE_DEFAULT,
    "salience_rules": _SALIENCE_RULES_FALLBACK,
    "rerank": _RERANK_FALLBACK,
    # J1 (2026-07-20): per-layer deadline (ms) on the embedding-dependent
    # retrieval stages (graph resolve, semantic fetch, attention rerank).
    # Bounds turn latency against the measured 8s worst-case Ollama call;
    # generous enough that a 2.2s cold embed still lands. 0 disables.
    "embed_budget_ms": 4000.0,
}

# Sync-surviving user override (same convention as eval-cases / entity-identity:
# the skills tree is vendor-synced; user TUNING must live outside it).
_FUSION_OVERRIDE_REL = "agntspace/system/retrieval-fusion.yaml"  # arch:deterministic — sync-surviving override path


def _valid_salience_rules(raw: object) -> list[dict] | None:
    """Validate a YAML rule list: each rule = exactly one matcher + a numeric
    score. Returns None when the list is unusable (fallback rules apply)."""
    if not isinstance(raw, list) or not raw:
        return None
    out: list[dict] = []
    for r in raw:
        if not isinstance(r, dict) or not isinstance(r.get("score"), (int, float)):
            continue
        matchers = [k for k in ("prefix", "contains", "suffix", "source") if k in r]
        if len(matchers) != 1:
            continue
        out.append({matchers[0]: str(r[matchers[0]]), "score": float(r["score"])})
    return out or None


def _merge_fusion_block(profile: dict, block: object) -> None:
    """Fold one YAML ``fusion:`` block into ``profile`` in place, validating
    every field — junk YAML can never break ranking (fail-open per key)."""
    if not isinstance(block, dict):
        return
    w = block.get("weights")
    if isinstance(w, dict):
        clean = {str(k): float(v) for k, v in w.items()
                 if isinstance(v, (int, float)) and v > 0}
        if clean:
            profile["weights"] = clean
    for key, cond in (
        ("rrf_k", lambda v: isinstance(v, (int, float)) and v >= 1),
        ("mmr_lambda", lambda v: isinstance(v, (int, float)) and 0.0 <= v <= 1.0),
        ("recency_half_life_days", lambda v: isinstance(v, (int, float)) and v > 0),
        ("embed_budget_ms", lambda v: isinstance(v, (int, float)) and v >= 0),
    ):
        v = block.get(key)
        if cond(v):
            profile[key] = float(v)
    sal = block.get("salience")
    if isinstance(sal, dict):
        d = sal.get("default")
        if isinstance(d, (int, float)):
            profile["salience_default"] = float(d)
        rules = _valid_salience_rules(sal.get("rules"))
        if rules is not None:
            profile["salience_rules"] = rules
    rr = block.get("rerank")
    if isinstance(rr, dict):
        merged = dict(profile.get("rerank") or _RERANK_FALLBACK)
        merged.update({k: rr[k] for k in _RERANK_FALLBACK if k in rr})
        profile["rerank"] = merged


def load_fusion_profile(
    skill_loader: object | None = None, vault_root: object | None = None,
) -> dict:
    """Resolve the fusion strategy profile (Rule 12): in-code fallback ←
    skill-tree ``fusion.yaml`` ← sync-surviving ``retrieval-fusion.yaml``
    override. Never raises; junk anywhere degrades to the shipped behavior.
    """
    profile = dict(_FUSION_PROFILE_FALLBACK)
    profile["rerank"] = dict(_RERANK_FALLBACK)
    if skill_loader is not None and hasattr(skill_loader, "load_skill_config_file"):
        try:
            raw = skill_loader.load_skill_config_file("memory-recall", "fusion.yaml")
            _merge_fusion_block(profile, raw.get("fusion") if isinstance(raw, dict) else None)
        except Exception:
            log.debug("fusion.yaml load failed", exc_info=True)
    if vault_root:
        try:
            from pathlib import Path

            path = Path(vault_root) / _FUSION_OVERRIDE_REL
            if path.exists():
                import yaml

                raw = yaml.safe_load(path.read_text(encoding="utf-8"))
                _merge_fusion_block(profile, raw.get("fusion") if isinstance(raw, dict) else None)
        except Exception:
            log.debug("retrieval-fusion override ignored", exc_info=True)
    return profile


# ── Cross-encoder rerank stage (C7) ─────────────────────────────────────────

# model name → loaded encoder, or the string "failed" (load is attempted once
# per process; a missing dep / failed download must not retry every turn).
_CROSS_ENCODERS: dict[str, object] = {}


def _cross_scores_sync(model_name: str, query: str, texts: list[str]) -> list[float] | None:
    """Score (query, text) pairs with a cross-encoder. Returns scores in
    input order, or ``None`` (unavailable / failed — callers fail open).
    Synchronous and heavyweight — call via ``asyncio.to_thread``."""
    if not model_name or not texts:
        return None
    enc = _CROSS_ENCODERS.get(model_name)
    if enc == "failed":
        return None
    if enc is None:
        try:
            from fastembed.rerank.cross_encoder import TextCrossEncoder

            enc = TextCrossEncoder(model_name=model_name)
            _CROSS_ENCODERS[model_name] = enc
        except Exception:
            log.warning(
                "cross-encoder %s unavailable — rerank stage fails open to "
                "fusion order for this process", model_name, exc_info=True,
            )
            _CROSS_ENCODERS[model_name] = "failed"
            return None
    try:
        scores = [float(s) for s in enc.rerank(query, texts)]
        return scores if len(scores) == len(texts) else None
    except Exception:
        log.debug("cross-encoder scoring failed", exc_info=True)
        return None


async def _apply_cross_rerank(
    ranked: list[dict], query: str, rerank_cfg: dict, top_k: int,
) -> list[dict]:
    """Reorder the fused pool by cross-encoder relevance, cut to ``top_k``,
    renumber ranks. Fail-open: any unavailability returns the fusion order
    cut to ``top_k``. Each surviving item carries ``cross_score``."""
    import asyncio

    limit = top_k if top_k and top_k > 0 else len(ranked)
    if not ranked or not query:
        return ranked[:limit]
    max_chars = int(rerank_cfg.get("max_text_chars", 512) or 512)
    texts = [str(it.get("text") or "")[:max_chars] for it in ranked]
    scores = await asyncio.to_thread(
        _cross_scores_sync, str(rerank_cfg.get("model") or ""), query, texts,
    )
    if not scores:
        return ranked[:limit]
    order = sorted(range(len(ranked)), key=lambda i: (-scores[i], i))
    out: list[dict] = []
    for rank, i in enumerate(order[:limit], start=1):
        item = dict(ranked[i])
        item["rank"] = rank
        item["cross_score"] = round(scores[i], 4)
        out.append(item)
    return out


def _is_query_echo(text: str, query_norm: str) -> bool:
    """True when a candidate is essentially the query echoed back — e.g. the
    user's own prior identical question indexed into the floor (self-match
    noise, not recall). Whitespace-normalized substring test (structural).

    Message candidates carry a ``"title. content"`` prefix, so the content
    tail is checked too; the 0.75 coverage threshold means a note that merely
    *contains* the question plus a real answer is NOT treated as an echo.
    """
    if len(query_norm) < 8:
        return False
    t = re.sub(r"\s+", " ", str(text).lower()).strip()
    if not t:
        return False
    tail = t.split(". ", 1)[1] if ". " in t else t  # drop a leading "title. " prefix
    return any(
        query_norm in cand and len(query_norm) >= 0.75 * len(cand)
        for cand in (t, tail)
    )


def query_proper_nouns(query: str) -> set[str]:
    """Salient proper-noun tokens from a query, for the entity-match fusion
    signal (Mem0's entity-linking trick: boost candidates that mention the
    entities the user is asking about).

    Language-agnostic by design (Rule 11): reuses the shared Unicode-aware
    Title-Case scanner for multi-word phrases, plus single Title/upper-case
    tokens. The sentence-initial token is skipped — its capitalization is
    grammatical, not a name signal. No stopword list (a stopword list would
    be English-specific and regress the language-agnostic property).
    """
    nouns: set[str] = set()
    if not query or not isinstance(query, str):
        return nouns
    # Multi-word Title Case phrases + their component words.
    for phrase in extract_entity_candidates(query):
        nouns.add(phrase.lower())
        for w in phrase.split():
            if len(w) >= 3:
                nouns.add(w.lower())
    # Single Title/upper-case tokens, skipping the sentence-initial one.
    tokens = re.findall(r"\w+", query, flags=re.UNICODE)
    for i, tok in enumerate(tokens):
        if i == 0 or len(tok) < 2:
            continue
        if tok[0].isupper():
            nouns.add(tok.lower())
    return nouns


def dense_ranks(values: list[float | None]) -> list[int | None]:
    """Dense 1-based ranks (descending) for a signal column.

    ``None`` entries (candidate lacks this signal) stay ``None`` — they
    contribute nothing to fusion, never a spurious mid-range value. Equal
    values share a rank with no gaps (dense), so a column where every
    present value ties gives every present candidate rank 1 — the signal
    fired equally, order is undisturbed. Only ORDER matters downstream:
    this is what makes the fusion immune to heterogeneous raw scales.
    """
    present = sorted({v for v in values if isinstance(v, (int, float))}, reverse=True)
    if not present:
        return [None] * len(values)
    rank_of = {v: i + 1 for i, v in enumerate(present)}
    return [rank_of[v] if isinstance(v, (int, float)) else None for v in values]


def _token_set(text: str) -> frozenset[str]:
    """Lowercased word-token set for the MMR Jaccard similarity."""
    return frozenset(re.findall(r"\w+", str(text).lower(), flags=re.UNICODE))


def _mmr_select(
    scored: list[tuple[float, int, dict, dict]],
    top_k: int,
    *,
    lambda_: float = MMR_LAMBDA,
) -> list[tuple[float, int, dict, dict]]:
    """Maximal-Marginal-Relevance selection over relevance-sorted candidates.

    ``scored`` is ``(fused, original_index, candidate, breakdown)`` sorted by
    relevance descending. Greedily picks the item maximizing
    ``λ·rel_norm − (1−λ)·max_jaccard(picked)`` so near-duplicate texts don't
    burn multiple top-K slots (C2). Deterministic (token-Jaccard, stable
    tie-break on relevance order), no embedder dependency, O(K·N) set ops on
    short texts — safe for the chat hot path.
    """
    if len(scored) <= 1:
        return list(scored)
    limit = min(top_k, len(scored)) if top_k and top_k > 0 else len(scored)
    max_rel = scored[0][0] or 1.0
    tokens = {id(item): _token_set(item[2].get("text", "")) for item in scored}
    remaining = list(scored)
    picked: list[tuple[float, int, dict, dict]] = []
    while remaining and len(picked) < limit:
        best_idx = 0
        best_val = float("-inf")
        for j, item in enumerate(remaining):
            rel = (item[0] / max_rel) if max_rel > 0 else 0.0
            sim = 0.0
            toks = tokens[id(item)]
            for p in picked:
                ptoks = tokens[id(p)]
                union = len(toks | ptoks)
                if union:
                    sim = max(sim, len(toks & ptoks) / union)
            val = lambda_ * rel - (1.0 - lambda_) * sim
            if val > best_val + 1e-12:
                best_val = val
                best_idx = j
        picked.append(remaining.pop(best_idx))
    return picked


def fuse_and_rank(
    candidates: list[dict],
    query_nouns: set[str],
    *,
    weights: dict[str, float],
    top_k: int,
    rrf_k: int = RRF_K,
    mmr_lambda: float = MMR_LAMBDA,
) -> list[dict]:
    """Fuse multi-signal candidates into ONE relevance-ranked list (weighted RRF).

    Pure function — no graph, no embedder, no I/O. Each candidate carries a
    ``_signals`` dict (raw per-layer scores) and may carry a top-level
    ``attention_score`` (from the embedding rerank pass). This function:
      1. computes the entity-match signal (count of query proper nouns
         appearing in the candidate's text — Mem0 entity-linking; absent
         when zero, so a dead column contributes nothing),
      2. folds the rerank ``attention_score`` in as the ``attention`` signal,
      3. dense-ranks each signal column independently (descending on the
         column's raw values — only ORDER survives, so BM25 vs cosine vs
         effective_weight scales can never poison each other),
      4. fuses via ``Σ weight × (k+1)/(k + rank)`` — scaled RRF, so a
         candidate ranked #1 in every column scores exactly ``Σ weights``
         (1.0 for the default profile) and corroboration across MORE
         columns genuinely raises the score,
      5. sorts descending (stable on original index), then applies an MMR
         diversity pass (token-Jaccard) to pick the top-K without
         near-duplicate texts, and assigns 1-based ranks in MMR order.

    Returns the top-K ranked items, each a clean dict with ``rank``/``score``/
    ``kind``/``source``/``title``/``text``/``signals`` (per-column RRF factor
    ``(k+1)/(k+rank)`` in (0, 1], for the per-turn retrieval trace)/``detail``.
    """
    if not candidates:
        return []

    # Signal 1: entity-match (count of query proper nouns in candidate text).
    # Zero matches = signal absent (None-equivalent), NOT a rank-worthy 0.0 —
    # otherwise an all-zero column would hand every candidate full weight.
    # Signal 2: attention (the embedding rerank score, if a rerank ran).
    for c in candidates:
        sig = c.setdefault("_signals", {})
        text_low = str(c.get("text", "")).lower()
        if query_nouns and text_low:
            matches = float(sum(1 for n in query_nouns if n and n in text_low))
            if matches > 0:
                sig["entity_match"] = matches
        att = c.get("attention_score")
        if isinstance(att, (int, float)):
            sig["attention"] = float(att)

    # Dense-rank each weighted signal column independently.
    column_ranks: dict[str, list[int | None]] = {
        name: dense_ranks([c["_signals"].get(name) for c in candidates])
        for name in weights
    }

    scored: list[tuple[float, int, dict, dict]] = []
    for i, c in enumerate(candidates):
        fused = 0.0
        breakdown: dict[str, float] = {}
        for name, weight in weights.items():
            rank = column_ranks[name][i]
            if rank is None:
                continue
            factor = (rrf_k + 1) / (rrf_k + rank)
            breakdown[name] = round(factor, 4)
            fused += weight * factor
        scored.append((fused, i, c, breakdown))

    scored.sort(key=lambda x: (-x[0], x[1]))
    selected = _mmr_select(scored, top_k, lambda_=mmr_lambda)

    ranked: list[dict] = []
    for rank, (fused, _i, c, breakdown) in enumerate(selected, start=1):
        item = {
            "rank": rank,
            "score": round(fused, 4),
            "kind": c.get("kind"),
            "source": c.get("source"),
            "title": c.get("title"),
            "text": c.get("text"),
            "signals": breakdown,
            "detail": c.get("detail", {}),
        }
        prov = _provenance_for(c)
        if prov:
            item["provenance"] = prov
        ranked.append(item)
    return ranked


def title_from_path(path: str) -> str:
    """Human-ish title from a vault path: last segment, no extension."""
    if not path:
        return ""
    stem = path.replace("\\", "/").rstrip("/").split("/")[-1]
    return stem.rsplit(".", 1)[0] if "." in stem else stem


def _recency_from_date(date_str: object, half_life: float = RECENCY_HALF_LIFE_DAYS) -> float | None:
    """Half-life recency score in (0, 1] from an ISO date/datetime string.

    ``None``/blank/unparseable → ``None`` (signal absent). Future dates clamp
    to age 0 (score 1.0). Only ORDER enters the RRF, so the exact curve is a
    trace-readability choice; 0.5 ** (age_days / half_life) keeps the number
    interpretable ("0.5 = one half-life old").
    """
    from datetime import UTC, datetime

    if not date_str or not isinstance(date_str, str):
        return None
    try:
        d = datetime.fromisoformat(date_str[:19])
        if d.tzinfo is None:
            d = d.replace(tzinfo=UTC)
        age_days = max(0.0, (datetime.now(UTC) - d).total_seconds() / 86400.0)
        return 0.5 ** (age_days / half_life)
    except (ValueError, OverflowError):
        return None


def _recency_from_mtime(mtime: object, half_life: float = RECENCY_HALF_LIFE_DAYS) -> float | None:
    """Half-life recency score from a POSIX mtime (seconds). None-safe."""
    import time

    if not isinstance(mtime, (int, float)) or mtime <= 0:
        return None
    age_days = max(0.0, (time.time() - float(mtime)) / 86400.0)
    return 0.5 ** (age_days / half_life)


def _resolve_embedder(knowledge_graph: object | None) -> object | None:
    """Resolve the embedding model for the attention rerank + description
    resolve. Prefers ``KnowledgeGraph.get_embedder()`` — the REAL resolution
    chain (explicit override → lazy BGE-M3 from VaultEmbeddings → None).

    C6 live finding (2026-07-19): reading the raw ``_embedder`` attribute
    returned None on the live stack (only tests set it explicitly), which
    silently killed the attention column, the abstention floor, and semantic
    entity resolution in production while every unit test passed. Never read
    the attribute directly again.
    """
    if knowledge_graph is None:
        return None
    get = getattr(knowledge_graph, "get_embedder", None)
    if callable(get):
        try:
            emb = get()
            if emb is not None:
                return emb
        except Exception:
            log.debug("retrieval: get_embedder() failed", exc_info=True)
    return getattr(knowledge_graph, "_embedder", None)


def _mtime_recency(
    path_mtime: object | None, path: object,
    half_life: float = RECENCY_HALF_LIFE_DAYS,
) -> float | None:
    """Recency via the caller-provided mtime hook. Fail-open on any error."""
    if path_mtime is None or not callable(path_mtime) or not path:
        return None
    try:
        return _recency_from_mtime(path_mtime(str(path)), half_life)
    except Exception:
        return None


_DATE_IN_PATH_RE = re.compile(r"(\d{4}-\d{2}-\d{2})")


def _provenance_for(candidate: dict) -> str | None:
    """Compact per-line provenance for the injected block (C4) — e.g.
    ``journal/user, 2026-07-04`` / ``knowledge graph, 2026-05-01`` /
    ``chat history``. Pure derivation from the candidate's detail; returns
    ``None`` when nothing better than the bare source name is known.
    """
    detail = candidate.get("detail") or {}
    path = str(detail.get("path") or "")
    source = str(candidate.get("source") or "")

    date = str(detail.get("date") or detail.get("source_date") or "")[:10]
    if not date and path:
        m = _DATE_IN_PATH_RE.search(path)
        date = m.group(1) if m else ""

    if path.startswith("messages:"):
        base = "chat history"
    elif path:
        parts = path.replace("\\", "/").strip("/").split("/")
        # Directory prefix (up to 2 segments), dropping the filename.
        base = "/".join(parts[:2]) if len(parts) > 1 else parts[0]
    elif source == "knowledge_graph":
        base = "knowledge graph"
    elif source == "daily_memory":
        base = "daily memory"
    elif source == "activity_events":
        base = "activity log"
    else:
        return None
    return f"{base}, {date}" if date else base


def _canonical_key(candidate: dict) -> tuple:
    """Canonical identity for cross-layer candidate merging (C2).

    File-backed candidates key on their PATH — an FTS5 hit and a semantic
    chunk of the same document are the same underlying evidence, and merging
    them is what makes cross-layer corroboration real. Graph facts key on
    their (subject, predicate, object) triple; entity overviews on the
    entity name; daily-memory excerpts on their date. Everything else keys
    on itself (never merged).
    """
    detail = candidate.get("detail") or {}
    path = detail.get("path")
    if path:
        path = str(path)
        # Message-mirror docs: the SAME utterance is often mirrored many
        # times (the user re-asking "what do I need to buy?" across weeks) —
        # distinct doc ids, identical payload. Key those on normalized TEXT
        # so duplicates collapse to one candidate instead of eating every
        # semantic slot (C6 live finding, 2026-07-19: the top-5 semantic
        # hits for a shopping query were five copies of the user's own
        # past question, crowding out the answers).
        if path.startswith("messages:"):
            # Message texts carry a "title. content" prefix (title holds the
            # doc id / date) — key on the content TAIL so the same utterance
            # mirrored on different days still collapses (same convention as
            # _is_query_echo).
            t = str(candidate.get("text", ""))
            tail = t.split(". ", 1)[1] if ". " in t else t
            norm = re.sub(r"\W+", " ", tail.lower()).strip()
            if norm:
                return ("msgtext", norm)
        return ("path", path)
    kind = candidate.get("kind")
    if kind == "graph_fact":
        return ("fact", detail.get("subject"), detail.get("predicate"), detail.get("object"))
    if kind == "graph_entity":
        ent = detail.get("entity") or {}
        name = ent.get("name") or detail.get("name") or candidate.get("title") or ""
        return ("entity", str(name).lower())
    if candidate.get("source") == "daily_memory":
        return ("daily", detail.get("date"))
    return ("misc", candidate.get("source"), candidate.get("title"),
            str(candidate.get("text", ""))[:120])


def _merge_by_canonical_key(candidates: list[dict]) -> list[dict]:
    """Merge candidates sharing a canonical key into ONE candidate each.

    Signals union with max-per-name (each column later dense-ranks on the
    strongest evidence), the longest text wins (a semantic chunk carries more
    content than an ellipsized FTS snippet), ``detail.corroborated_by``
    records the contributing sources when more than one layer agreed, and
    ``source_gated`` ORs defensively (a gated variant gates the merged item —
    §9.12 must never weaken through a merge). Order-preserving on first
    occurrence.
    """
    merged: dict[tuple, dict] = {}
    order: list[tuple] = []
    for c in candidates:
        key = _canonical_key(c)
        base = merged.get(key)
        if base is None:
            merged[key] = c
            order.append(key)
            continue
        base_sig = base.setdefault("_signals", {})
        for name, value in (c.get("_signals") or {}).items():
            if isinstance(value, (int, float)):
                prev = base_sig.get(name)
                if not isinstance(prev, (int, float)) or value > prev:
                    base_sig[name] = value
        if len(str(c.get("text") or "")) > len(str(base.get("text") or "")):
            base["text"] = c.get("text")
        base_detail = base.setdefault("detail", {})
        if (c.get("detail") or {}).get("source_gated"):
            base_detail["source_gated"] = True
        # Same defensive OR as source_gated above: if ANY merged variant of
        # this fact came from agent-authored prose, the merged item carries
        # the tag. Merging must never launder provenance away.
        if (c.get("detail") or {}).get("agent_authored"):
            base_detail["agent_authored"] = True
        seen = base_detail.setdefault(
            "corroborated_by", [base.get("source")] if base.get("source") else [])
        src = c.get("source")
        if src and src not in seen:
            seen.append(src)
    for key in order:
        detail = merged[key].get("detail") or {}
        cb = detail.get("corroborated_by")
        if isinstance(cb, list) and len(cb) <= 1:
            detail.pop("corroborated_by", None)
    return [merged[k] for k in order]


# ── Candidate assembly ──────────────────────────────────────────────────────


def _entity_facts_to_candidates(
    knowledge_graph: object,
    graph_result: dict,
    candidates: list[dict],
    *,
    resolved_by: str | None = None,
    recency_half_life: float = RECENCY_HALF_LIFE_DAYS,
) -> None:
    """Turn a ``query_entity`` result into an entity-overview candidate plus
    its strongest flattened facts (both directions). Mutates ``candidates``.

    ``resolved_by`` (e.g. ``"description"``) is stamped into ``detail`` so a
    trace can tell symbol-resolved facts from semantically-resolved ones.
    """
    ent = graph_result.get("entity", {}) or {}
    ent_name = ent.get("name") or ""
    connected = graph_result.get("connected", []) or []
    base_w = AUTHORITY_BASE_WEIGHT.get(ent.get("authority", ""), 0.5)
    candidates.append({
        "kind": "graph_entity",
        "source": "knowledge_graph",
        "title": ent_name,
        "text": f"{ent_name} ({ent.get('type', 'thing')})",
        "_signals": {"graph_weight": base_w},
        "detail": {"entity": ent, "connected": connected[:10], "resolved_by": resolved_by},
    })
    # Flatten facts (both directions) and keep the strongest by weight.
    flat: list[tuple[str, str, dict]] = []
    for direction, key in (("fact", "facts"), ("referenced_by", "referenced_by")):
        for pred, items in (graph_result.get(key) or {}).items():
            for f in items:
                flat.append((direction, pred, f))
    flat.sort(
        key=lambda x: (x[2].get("effective_weight") if x[2].get("effective_weight") is not None
                       else x[2].get("confidence", 0.0)) or 0.0,
        reverse=True,
    )
    for direction, pred, f in flat[:GRAPH_FACTS_CAP]:
        value = f.get("value", "?")
        pred_readable = (pred or "").replace("_", " ")
        text = (f"{ent_name} {pred_readable} {value}" if direction == "fact"
                else f"{value} {pred_readable} {ent_name}")
        ew = f.get("effective_weight")
        gw = float(ew) if ew is not None else float(f.get("confidence") or 0.5)
        sig: dict[str, float] = {"graph_weight": gw}
        # C5 — graph-layer recency from the fact's source date.
        rec = _recency_from_date(f.get("source_date"), recency_half_life)
        if rec is not None:
            sig["recency"] = rec
        candidates.append({
            "kind": "graph_fact",
            "source": "knowledge_graph",
            "title": text,
            "text": text,
            "_signals": sig,
            "detail": {
                "subject": ent_name if direction == "fact" else value,
                "predicate": pred,
                "object": value if direction == "fact" else ent_name,
                "confidence": f.get("confidence"),
                "authority": f.get("authority"),
                "epistemic_status": f.get("epistemic_status"),
                "effective_weight": ew,
                "source_date": f.get("source_date") or None,
                "direction": direction,
                "resolved_by": resolved_by,
                # §9.12: source file was gated → the query-time filter drops
                # this derived fact from cloud-LLM context (in cloud mode).
                "source_gated": bool(f.get("source_gated", False)),
                # RC3: fact extracted from prose the AGENT wrote. Withheld
                # from the auto-injected "# Relevant Memories" block so the
                # agent's own narrative cannot become its own evidence.
                "agent_authored": bool(f.get("agent_authored", False)),
            },
        })


def _collect_graph_candidates(
    knowledge_graph: object,
    query: str,
    candidates: list[dict],
    sources: list[str],
    *,
    description_top_k: int,
    description_min_score: float,
    recency_half_life: float = RECENCY_HALF_LIFE_DAYS,
) -> None:
    """Graph layer: exact entity → its facts; else semantic resolve → facts;
    else fuzzy name matches. Mutates ``candidates`` / ``sources``.

    The semantic-resolve step (``resolve_by_description``) is the Session B
    wiring of audit gap G3/G4 — a natural-language question ("what did we
    decide about the dam budget") doesn't resolve to a slug via the exact
    name path, but DOES resolve by content. Used only when the exact path
    misses, so queries that already resolve are unchanged.
    """
    withhold = getattr(knowledge_graph, "gated_facts_withheld", lambda: False)() is True
    options = {"exclude_gated": True} if withhold else {}
    graph_result = None
    try:
        graph_result = knowledge_graph.query_entity(query, **options)
    except Exception:
        log.debug("retrieval: query_entity failed", exc_info=True)

    if graph_result:
        sources.append("knowledge_graph")
        _entity_facts_to_candidates(
            knowledge_graph, graph_result, candidates,
            recency_half_life=recency_half_life,
        )
        return

    # No exact entity for the WHOLE query — resolve entity MENTIONS inside it.
    #
    # Every tier above and below treats the entire query string as one atomic
    # entity name: `EntityRegistry.resolve` is exact-dict then two similarity
    # thresholds over the full string, and `search_entities` asks whether the
    # QUERY is a substring of the ENTITY NAME (a prefix search — correct for a
    # search box, but it means a query longer than the name can never match).
    # So one extra word took retrieval from 8 candidates to 0:
    #
    #     "Northwind Energy"                         -> 8 candidates
    #     "Northwind Energy headquartered"           -> 0
    #     "Where is Northwind Energy headquartered?" -> 0
    #
    # ...which made every graph fact unreachable by natural-language question.
    # That matters most for facts with no backing document (dream-phase and
    # prediction writes carry no source_files, and neither FTS nor embeddings
    # index triple text — they index `**/*.md` and chat messages), because for
    # those the graph is the ONLY route.
    #
    # The scanner that fixes this was already imported here and already run on
    # this exact string — but only at fusion time, ~350 lines downstream, as a
    # signal that boosts candidates some layer already found. With an empty
    # pool it had nothing to boost. This runs it where it can resolve.
    #
    # Deliberately exact-name lookups on extracted phrases: strictly cheaper
    # than the embedding tier below, and additive (it only ever contributes
    # candidates when the pool would otherwise be empty), so abstention is
    # unaffected for queries the corpus genuinely has nothing for.
    mention_resolved = False
    try:
        mentions = [m for m in extract_entity_candidates(query) if m.strip().lower() != query.strip().lower()]
    except Exception:
        log.debug("retrieval: entity-mention extraction failed", exc_info=True)
        mentions = []
    seen_mentions: set[str] = set()
    for mention in mentions[:_MENTION_RESOLVE_LIMIT]:
        key = mention.strip().lower()
        if not key or key in seen_mentions:
            continue
        seen_mentions.add(key)
        try:
            res = knowledge_graph.query_entity(mention, **options)
        except Exception:
            log.debug("retrieval: query_entity(mention) failed", exc_info=True)
            continue
        if res:
            if not mention_resolved:
                sources.append("knowledge_graph")
                mention_resolved = True
            _entity_facts_to_candidates(
                knowledge_graph, res, candidates, resolved_by="mention",
                recency_half_life=recency_half_life,
            )
    if mention_resolved:
        return

    # No exact entity — try semantic resolution by description (G3/G4 fix).
    embedder = _resolve_embedder(knowledge_graph)
    resolved_any = False
    if embedder is not None:
        matches = []
        try:
            matches = knowledge_graph.resolve_by_description(
                query, embedder, top_k=description_top_k, min_score=description_min_score,
            ) or []
        except Exception:
            log.debug("retrieval: resolve_by_description failed", exc_info=True)
        seen_slugs: set[str] = set()
        for m in matches:
            slug = m.get("slug")
            if not slug or slug in seen_slugs:
                continue
            seen_slugs.add(slug)
            try:
                res = knowledge_graph.query_entity(slug, **options)
            except Exception:
                log.debug("retrieval: query_entity(slug) failed", exc_info=True)
                continue
            if res:
                if not resolved_any:
                    sources.append("knowledge_graph")
                    resolved_any = True
                _entity_facts_to_candidates(
                    knowledge_graph, res, candidates, resolved_by="description",
                    recency_half_life=recency_half_life,
                )
    if resolved_any:
        return

    # Last resort — fuzzy name matches as weak candidates.
    fuzzy = []
    try:
        fuzzy = (knowledge_graph.search_entities_ungated(query) if withhold else
                 knowledge_graph.search_entities(query)) or []
    except Exception:
        log.debug("retrieval: search_entities failed", exc_info=True)
    if fuzzy:
        sources.append("knowledge_graph")
        for m in fuzzy[:5]:
            name = m.get("entity") or m.get("name") or ""
            if not name:
                continue
            conn = int(m.get("connections", 0) or 0)
            candidates.append({
                "kind": "graph_entity",
                "source": "knowledge_graph",
                "title": name,
                "text": name,
                "_signals": {"graph_weight": min(0.5, 0.2 + conn * 0.02)},
                "detail": {"name": name, "connections": conn, "fuzzy": True},
            })


async def gather_ranked_memories(
    *,
    knowledge_graph: object | None = None,
    vault_search: object | None = None,
    vault_embeddings: object | None = None,
    memory_engine: object | None = None,
    activity_logger: object | None = None,
    query: str,
    top_k: int = 10,
    scope: str = "all",
    days_back: int = 30,
    include_daily: bool = True,
    activity_hours: int = 168,
    activity_limit: int = 4,
    vault_limit: int = 5,
    semantic_limit: int = 5,
    semantic_min_score: float = 0.5,
    description_top_k: int = 3,
    # NB (2026-07-20, measured): bumping this 0.3→0.5 changed NOTHING in the
    # abstention eval — the borderline abstain residuals (att 0.527-0.589)
    # do not enter via description-resolve. They are the C6-documented
    # overlap-zone class from the graph layer generally, visible again
    # because J4 revived the layer J1's budget had silently killed. Kept at
    # the C6-era value; re-tune only with per-layer provenance in hand.
    description_min_score: float = 0.3,
    path_mtime: object | None = None,
    abstention_floor: float | None = None,
    skill_loader: object | None = None,
    vault_root: object | None = None,
    mute_topics: list[str] | None = None,
) -> dict:
    """Assemble candidates from every layer, merge, rerank, fuse → ONE list.

    Returns ``{"found": bool, "sources": [...], "ranked": [...],
    "abstain": bool, "top_attention": float | None}``. Shared by the
    ``query_knowledge`` tool (sync wrapper) and the chat auto-injection
    (awaited). Fail-open per layer — a broken layer is skipped, never fatal.

    ``path_mtime`` (C5): optional callable ``(logical_path) -> float | None``
    (e.g. ``VaultReader.file_mtime``) giving file-backed candidates a recency
    signal. ``abstention_floor`` (C3): when set and the embedding rerank ran,
    ``abstain=True`` iff the best raw attention (cosine) in the pool is below
    the floor — the auto-injection caller suppresses the whole block; the
    explicit-query tool passes ``None`` and always gets its results. When no
    attention signal exists (embedder down), abstention never fires
    (fail-open, same as every other layer).

    ``skill_loader``/``vault_root`` (C7): resolve the fusion strategy profile
    (weights / salience rules / RRF k / MMR λ / recency half-life / optional
    cross-encoder rerank) from fusion.yaml + the sync-surviving override.
    Both ``None`` → the shipped in-code defaults, so callers that can't
    provide them rank identically to the pre-C7 behavior.

    ``mute_topics`` (E7 tail): lowercased topics the AMBIENT injection must
    not surface — candidates matching a topic (word-boundary, on title +
    graph endpoints + path + text) are dropped before merge/fuse. The
    explicit-query tool path passes ``None`` and is never muted: mute means
    "stop bringing it up", not "refuse to answer when asked".
    """
    from datetime import UTC, datetime, timedelta

    profile = load_fusion_profile(skill_loader, vault_root)
    half_life = float(profile.get("recency_half_life_days", RECENCY_HALF_LIFE_DAYS))
    # J1: deadline (seconds) for the embedding-dependent stages; 0 → no
    # deadline. The stages run in worker threads either way (the loop never
    # blocks) — the budget only bounds how long a TURN waits for them.
    _budget_ms = float(profile.get("embed_budget_ms", 4000.0) or 0.0)
    embed_budget: float | None = (_budget_ms / 1000.0) if _budget_ms > 0 else None

    async def _bounded(awaitable):
        if embed_budget is None:
            return await awaitable
        return await asyncio.wait_for(awaitable, timeout=embed_budget)

    candidates: list[dict] = []
    sources: list[str] = []

    # ── Layer 1: Knowledge graph (exact → semantic resolve → fuzzy) ──────
    if scope in ("all", "graph") and knowledge_graph:
        # J1: the resolve step embeds (blocking Ollama HTTP) — worker thread
        # + deadline. Private lists so a timed-out zombie thread appends into
        # abandoned buffers, never into the live pool.
        graph_cands: list[dict] = []
        graph_sources: list[str] = []
        try:
            await _bounded(asyncio.to_thread(
                _collect_graph_candidates,
                knowledge_graph, query, graph_cands, graph_sources,
                description_top_k=description_top_k,
                description_min_score=description_min_score,
                recency_half_life=half_life,
            ))
            candidates.extend(graph_cands)
            sources.extend(graph_sources)
        except TimeoutError:
            log.debug("retrieval: graph layer exceeded embed budget — skipped")
        except Exception:
            log.debug("retrieval: graph layer failed", exc_info=True)

    # ── Layer 2: Vault search (FTS5 keyword) ─────────────────────────────
    if scope in ("all", "vault") and vault_search:
        vault_results = []
        try:
            vault_results = await vault_search.search(query, limit=vault_limit) or []
        except Exception:
            log.debug("retrieval: vault search failed", exc_info=True)
        if vault_results:
            sources.append("vault_search")
            for r in vault_results:
                snippet = (r.get("snippet") or "").replace("**", "")
                title = r.get("title") or r.get("path", "")
                rank = r.get("score")
                # FTS5 BM25 rank: MORE NEGATIVE = better → negate so higher =
                # better. Only the ORDER survives into the RRF fusion (C1).
                kw = -float(rank) if isinstance(rank, (int, float)) else 0.0
                sig: dict[str, float] = {"keyword": kw}
                rec = _mtime_recency(path_mtime, r.get("path"), half_life)
                if rec is not None:
                    sig["recency"] = rec
                candidates.append({
                    "kind": "vault",
                    "source": "vault_search",
                    "title": title,
                    "text": f"{title}. {snippet}".strip(),
                    "_signals": sig,
                    "detail": r,
                })

    # ── Layer 2.5: Semantic search (embedding-similar chunks) ────────────
    if scope in ("all", "vault") and vault_embeddings:
        semantic_results = []
        try:
            # Overfetch ×5: near-duplicate mirrors (the user's own re-asked
            # question — measured 22 copies in 7 phrasings on the live vault)
            # fill a bare `semantic_limit` fetch and starve the pool of the
            # ANSWER docs, which sit just past the wall (open-loops.md at
            # raw rank ~15). The bare-question drop + canonical merge below
            # prune the wall; overfetching is what gives them survivors to
            # keep. ANN fetch is cheap; the pool is re-capped by fusion.
            # (C6 live finding, 2026-07-19.)
            semantic_results = await _bounded(vault_embeddings.search(
                query, limit=semantic_limit * 5)) or []
        except TimeoutError:
            log.debug("retrieval: semantic layer exceeded embed budget — skipped")
        except Exception:
            log.debug("retrieval: semantic search failed", exc_info=True)
        good = [r for r in semantic_results if r.get("score", 0) > semantic_min_score]
        if good:
            sources.append("semantic_search")
            for r in good:
                path = r.get("path", "")
                chunk = (r.get("text") or "")[:400]
                title = title_from_path(path)
                sig = {"semantic_doc": float(r.get("score", 0.0))}
                rec = _mtime_recency(path_mtime, path, half_life)
                if rec is not None:
                    sig["recency"] = rec
                candidates.append({
                    "kind": "semantic",
                    "source": "semantic_search",
                    "title": title,
                    "text": f"{title}. {chunk}".strip(),
                    "_signals": sig,
                    "detail": {"path": path, "chunk_index": r.get("chunk_index"),
                               "score": r.get("score")},
                })

    # ── Layer 3: Daily memory files ──────────────────────────────────────
    if include_daily and scope in ("all", "memory") and memory_engine:
        query_lower = query.lower()
        now = datetime.now(UTC)
        hits = 0
        for days_ago in range(days_back):
            d = (now - timedelta(days=days_ago)).strftime("%Y-%m-%d")
            try:
                content = memory_engine.read_daily_memory(d)
            except Exception:
                log.debug("retrieval: read_daily_memory failed", exc_info=True)
                content = None
            if content and query_lower in content.lower():
                idx = content.lower().index(query_lower)
                start = max(0, idx - 200)
                end = min(len(content), idx + 200)
                excerpt = content[start:end].strip()
                recency = (days_back - days_ago) / days_back if days_back else 1.0
                # C1: NO fabricated keyword constant — the substring match is
                # what admitted the candidate; ranking rests on the honest
                # signals (recency here, attention/entity_match cross-layer).
                candidates.append({
                    "kind": "memory",
                    "source": "daily_memory",
                    "title": f"Daily memory {d}",
                    "text": excerpt,
                    "_signals": {"recency": recency},
                    "detail": {"date": d, "excerpt": f"...{excerpt}..."},
                })
                hits += 1
            if hits >= 5:
                break
        if hits:
            sources.append("daily_memory")

    # ── Layer 3.5: Activity events (recent low-importance — Recall Floor GAP 4)
    # Low-importance manual actions (approvals, link toggles, routine signals)
    # never reach the indexed observations markdown — only medium/high do — so
    # they're invisible to every layer above. Pull recent low events matching
    # the query so "did I approve X" / "what did I change" surfaces. Medium/high
    # already arrive via vault_search (the observations file), so we take only
    # low here to avoid double-surfacing.
    if scope in ("all", "activity") and activity_logger is not None:
        ev = []
        try:
            ev = await activity_logger.query_recent_events(
                hours=activity_hours, importance="low", limit=activity_limit, query=query,
            ) or []
        except Exception:
            log.debug("retrieval: activity query failed", exc_info=True)
        if ev:
            sources.append("activity_events")
            for e in ev:
                summary = str(e.get("summary") or "")
                label = f"{e.get('category', '')}/{e.get('action', '')}".strip("/")
                # C1: NO fabricated keyword constant (was 0.5) — the query
                # filter admitted the event; recency + cross-layer signals rank it.
                candidates.append({
                    "kind": "activity",
                    "source": "activity_events",
                    "title": f"Activity: {label}",
                    "text": f"{label}. {summary}".strip(". "),
                    "_signals": {"recency": float(e.get("_recency", 0.7))},
                    "detail": e,
                })

    if not candidates:
        return {"found": False, "sources": [], "ranked": [],
                "abstain": False, "top_attention": None}

    # Drop self-query echoes — a candidate that IS the user's own question back
    # at them (e.g. a prior identical chat turn indexed into the floor) is
    # noise, not recall. (2026-06-24 recall-floor verify.) Likewise bare-
    # question message mirrors: the user's own PAST questions, in any
    # phrasing, answer nothing. (2026-07-19 C6 live finding.)
    _qnorm = re.sub(r"\s+", " ", query.lower()).strip()
    candidates = [
        c for c in candidates
        if not _is_query_echo(c.get("text", ""), _qnorm)
        and not _is_bare_question_message(c)
    ]

    # E7 tail — topic mute: drop candidates the user asked the agent to stop
    # bringing up ambiently. Applied before merge/fuse so muted content never
    # consumes budget; the facts stay in the graph and explicit queries
    # (mute_topics=None) still see them.
    if mute_topics:
        candidates = [c for c in candidates if not _candidate_is_muted(c, mute_topics)]

    if not candidates:
        return {"found": False, "sources": [], "ranked": [],
                "abstain": False, "top_attention": None}

    # C2 — merge cross-layer duplicates by canonical key BEFORE scoring, so
    # the same document surfacing via FTS5 AND embeddings is ONE candidate
    # carrying both signals (real corroboration), not two half-scored rows.
    candidates = _merge_by_canonical_key(candidates)

    # Salience prior (WHERE content lives → how much the user authored it).
    for c in candidates:
        c.setdefault("_signals", {})["salience"] = _salience_for(
            c, rules=profile.get("salience_rules"),
            default=profile.get("salience_default"),
        )

    # ── Final pass: embedding rerank against the query (the live wiring of
    # rerank_by_attention) — one comparable query-relevance score per
    # candidate regardless of source layer.
    embedder = _resolve_embedder(knowledge_graph)
    if embedder is not None:
        try:
            # J1: batch-embeds the query + EVERY candidate text (the heaviest
            # per-turn embed) — worker thread + deadline. rerank never mutates
            # its input, so a timed-out zombie thread is harmless and the
            # unranked pool proceeds (abstention already fail-opens without
            # attention scores).
            candidates = await _bounded(asyncio.to_thread(
                knowledge_graph.rerank_texts_by_attention,
                candidates, query, embedder, text_key="text",
            ))
        except TimeoutError:
            log.debug("retrieval: attention rerank exceeded embed budget — skipped")
        except Exception:
            log.debug("retrieval: attention rerank failed", exc_info=True)

    # C3 — abstention: when the caller set a floor and the rerank produced
    # raw attention (cosine) scores, judge whether ANYTHING in the pool
    # bears on the query. Max-across-pool (≈ top item by attention) is
    # robust to fusion reordering; no attention → never abstain (fail-open).
    top_attention: float | None = None
    for c in candidates:
        att = c.get("attention_score")
        if isinstance(att, (int, float)) and (top_attention is None or att > top_attention):
            top_attention = float(att)
    abstain = bool(
        abstention_floor is not None
        and top_attention is not None
        and top_attention < abstention_floor
    )

    # C7 — optional cross-encoder stage: fuse a wider pool, let the
    # cross-encoder (which scores query↔text PAIRS jointly, immune to the
    # question-resembles-question cosine bias) reorder it, cut to top_k.
    rerank_cfg = profile.get("rerank") or {}
    use_cross = bool(rerank_cfg.get("enabled"))
    pool_k = top_k
    if use_cross and top_k and top_k > 0:
        try:
            pool_k = max(top_k, int(rerank_cfg.get("pool", 16) or 16))
        except (TypeError, ValueError):
            pool_k = top_k

    ranked = fuse_and_rank(
        candidates, query_proper_nouns(query),
        weights=profile.get("weights") or FUSION_WEIGHTS,
        top_k=pool_k,
        rrf_k=int(profile.get("rrf_k", RRF_K)),
        mmr_lambda=float(profile.get("mmr_lambda", MMR_LAMBDA)),
    )
    if use_cross:
        ranked = await _apply_cross_rerank(ranked, query, rerank_cfg, top_k)
    return {"found": True, "sources": list(dict.fromkeys(sources)), "ranked": ranked,
            "abstain": abstain, "top_attention": top_attention}

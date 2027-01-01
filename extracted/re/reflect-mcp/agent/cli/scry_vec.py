# @scry.entry
# id: code.cli-scry-vec~b92f6e38
# kind: code
# status: active
# weight: 0.7
# tags: ["scope:cli", "cli", "topic:scry-vec", "scry-vec", "vector-search", "reflect-scry-vec"]
# summary: >
#   CLI for the scry vector sidecar: `reflect scry-vec sync` (build or update the index,
#   --max-seconds/--limit, safe to interrupt), `status` (rows and pending work, no model
#   loaded), `search "<question>"` (vectors fused with keywords, weights as options) and
#   `eval` (scores the gap-v1 questions, vectors only and hybrid, with a keyword-weight sweep).
#   Also: reflect scry-vec, scry-vec sync, scry-vec search, scry-vec eval, fusion weight sweep, G16 G19.
# rationale: >
#   Gives a shell command for building, checking and scoring the vector sidecar without
#   importing the library.
# applies: >
#   running the first vector build, searching scry by meaning from a shell, scoring a question file against the sidecar, tuning fusion weights
# seeded_questions:
#   - "How do I build the scry vector index?"
#   - "reflect scry-vec eval"
#   - "reflect scry-vec search usage"
# @scry.entry.end
"""`reflect scry-vec sync | search | status | eval`: the vector sidecar for
scry marker text (agent/lib/scry_vec.py). Local model, CPU, no network after
the model file is downloaded once."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Optional

import typer

scry_vec_app = typer.Typer(
    help=(
        "Vector search over scry marker text (BAAI/bge-small-en-v1.5, local, "
        "CPU). sync builds or updates agent/runtime/state/scry-vec.db; search "
        "ranks documents by meaning, fused with keywords; status shows the "
        "index; eval scores a question file and sweeps the fusion weights. "
        "Reads scry's project.db read-only."
    ),
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)

BENCH = "agent/research/scry-retrieval-benchmark/data/"


def _embedder():
    from agent.lib import scry_vec as sv  # noqa: PLC0415
    return sv.FastEmbedder()


@scry_vec_app.command("sync")
def sync_cmd(
    max_seconds: Optional[float] = typer.Option(
        None, "--max-seconds", help="Stop after this many seconds (resume later)."),
    limit: Optional[int] = typer.Option(
        None, "--limit", help="Embed at most this many documents."),
    as_json: bool = typer.Option(False, "--json"),
) -> None:
    """Embed new and changed documents and drop deleted ones. Safe to
    interrupt: every batch of 64 is committed, and a rerun continues."""
    from agent.lib import scry_vec as sv  # noqa: PLC0415

    def prog(done: int, total: int, secs: float) -> None:
        rate = done / secs if secs else 0
        eta = (total - done) / rate if rate else 0
        print(f"embedded {done}/{total}  {secs:.0f}s  eta {eta:.0f}s",
              file=sys.stderr, flush=True)

    res = sv.sync(_embedder(), max_seconds=max_seconds, limit=limit,
                  progress=None if as_json else prog)
    if as_json:
        print(json.dumps(res.__dict__, sort_keys=True))
    elif res.skipped_locked:
        print("another sync is running; nothing done")
    else:
        print(f"embedded {res.embedded}, dropped {res.dropped}, path updates "
              f"{res.moved}, remaining {res.remaining}, documents {res.total}")


@scry_vec_app.command("status")
def status_cmd(as_json: bool = typer.Option(False, "--json")) -> None:
    """Rows, what a sync would do, model, last sync. Loads no model."""
    from agent.lib import scry_vec as sv  # noqa: PLC0415
    st = sv.status()
    if as_json:
        print(json.dumps(st, sort_keys=True, default=str))
        return
    for k, v in st.items():
        print(f"{k}: {v}")


@scry_vec_app.command("search")
def search_cmd(
    question: str = typer.Argument(..., help="The need, in plain words."),
    k: int = typer.Option(10, "-k"),
    vector_only: bool = typer.Option(False, "--vector-only"),
    vec_weight: float = typer.Option(1.0, "--vec-weight"),
    kw_weight: float = typer.Option(1.0, "--kw-weight"),
    as_json: bool = typer.Option(False, "--json"),
) -> None:
    """Top k paths for a question (vectors fused with keyword search)."""
    from agent.lib import scry_vec as sv  # noqa: PLC0415
    paths = sv.search(question, k, embedder=_embedder(), vector_only=vector_only,
                      vec_weight=vec_weight, kw_weight=kw_weight)
    if as_json:
        print(json.dumps(paths))
    else:
        for i, p in enumerate(paths, 1):
            print(f"{i:2}. {p}")


def _score(ranked: dict[str, list[str]], qs: dict[str, dict], top: int) -> tuple[int, dict]:
    hits = {qid: any(p in ranked.get(qid, [])[:top] for p in q["relevant_paths"])
            for qid, q in qs.items()}
    return sum(hits.values()), hits


@scry_vec_app.command("eval")
def eval_cmd(
    questions: Path = typer.Option(
        Path(BENCH + "questions-gap-v1.jsonl"), "--questions"),
    keyword_runs: Optional[Path] = typer.Option(
        Path(BENCH + "runs-gap-v1.jsonl"), "--keyword-runs",
        help="Recorded scry_grep results (system scry_grep). Use --live to "
             "run the keyword search on today's scry index instead."),
    live: bool = typer.Option(False, "--live"),
    top: int = typer.Option(10, "--top"),
    sweep: bool = typer.Option(False, "--sweep", help="Try keyword weights."),
    watch: str = typer.Option("G16,G19", "--watch",
                              help="Question ids to print per weight."),
    as_json: bool = typer.Option(False, "--json"),
) -> None:
    """Score vectors-only and hybrid top-N on a question file (default: the
    30 gap-v1 questions) against each question's relevant_paths."""
    from agent.lib import scry_vec as sv  # noqa: PLC0415
    qs = {q["qid"]: q for q in map(json.loads, open(questions))}
    emb = _embedder()
    vec = sv.open_vec()
    try:
        _, paths, M = sv.load_index(vec)
    finally:
        vec.close()
    vrank = {qid: sv.rank_vectors(emb.embed_query(q["text"]), paths, M)
             for qid, q in qs.items()}
    krank: dict[str, list[str]] = {}
    if live or not keyword_runs or not Path(keyword_runs).exists():
        scry = sv.open_scry()
        krank = {qid: sv.keyword_hits(scry, q.get("terms") or sv.question_terms(q["text"]))
                 for qid, q in qs.items()}
        scry.close()
    else:
        for r in map(json.loads, open(keyword_runs)):
            if r["system"] == "scry_grep" and r["qid"] in qs:
                krank[r["qid"]] = r["results"]
    n_vec, vhits = _score(vrank, qs, top)
    n_kw, _ = _score(krank, qs, top)
    weights = [0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0] if sweep else [1.0]
    watch_ids = [w for w in watch.split(",") if w in qs]
    rows = []
    for kw in weights:
        fused = {qid: sv.fuse(vrank[qid], krank.get(qid, []), vec_weight=1.0,
                              kw_weight=kw) for qid in qs}
        n, h = _score(fused, qs, top)
        lost = [q for q in qs if vhits[q] and not h[q]]
        rows.append({"kw_weight": kw, "hybrid_top": n, "watch": {w: h[w] for w in watch_ids},
                     "vector_hits_lost": lost})
    out = {"questions": len(qs), "top": top, "vectors_only": n_vec,
           "keyword_only": n_kw, "hybrid": rows,
           "vector_hit_ids": sorted(q for q, v in vhits.items() if v)}
    if as_json:
        print(json.dumps(out, sort_keys=True))
        return
    print(f"questions {len(qs)}  top {top}")
    print(f"vectors only: {n_vec}   keyword only: {n_kw}")
    for r in rows:
        print(f"hybrid kw_weight={r['kw_weight']}: {r['hybrid_top']}  "
              f"watch={r['watch']}  vector hits lost={r['vector_hits_lost']}")

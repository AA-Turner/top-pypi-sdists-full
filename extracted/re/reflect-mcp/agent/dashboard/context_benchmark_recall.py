# @scry.entry
# id: code.context-benchmark-recall~8b2d98e1
# kind: code
# status: active
# weight: 0.7
# extras:
#   lifecycle: implemented
# tags: ["topic:context-benchmark", "context-benchmark", "topic:running-context", "running-context", "topic:spend-guard", "spend-guard", "scope:dashboard", "dashboard", "R11", "topic:weblab", "weblab"]
# summary: >
#   The context-size benchmark, part two (unit R11 of the running context page design): recall by a
#   model. run_recall(run_dir) reads a run folder that part one wrote (frozen ledger, registry and
#   summary store per cut, the probe set, coverage), builds each treatment's page at each cut again,
#   starts one fresh session per cut and treatment, asks every probe, scores each answer by exact
#   match, and appends one line per probe to probes.jsonl with tokens, seconds and cost. Every call
#   passes agent/lib/spend_guard.py first (provider anthropic-context-benchmark, counted per run);
#   a refusal stops the run before the call. Finished probes are never asked again, so a stopped or
#   interrupted run is resumed in its own folder. Writes recall.json and adds part two to
#   summary.md. Also: context benchmark recall, part two, model recall, probe scoring, exact match,
#   truth_answer, spend guard per run, resume a benchmark run, recall over all probes and on the
#   page, reflect bench context-size --treatments C,T1 --repeats 1.
# rationale: >
#   Part two spends money on every call, so the guard, the resume and the scoring live in one
#   module with no model import, and tests run it with a stub.
# applies: >
#   running or changing the paid part of the context-size benchmark, changing how a probe is asked
#   or scored, changing its spend guard or its resume
# seeded_questions:
#   - "How does the context-size benchmark ask a model the probes?"
#   - "How is a benchmark probe scored?"
#   - "How does the benchmark's spend guard stop a run?"
#   - "context benchmark part two recall resume"
# implements: ["design.running-context-page-final~5c45e304#R11"]
# @scry.entry.end
"""The context-size benchmark, part two: recall by a model (unit R11)."""
from __future__ import annotations

import json
import os
import re
import statistics
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

from agent.dashboard import context_benchmark_probes as P
from agent.dashboard.context_benchmark_probes import AGE_BANDS, BenchmarkError

# The spend guard's provider. The originator adds its cap to
# agent/runtime/spend-caps.yaml (question 139: 300 US dollars per run);
# the guard refuses a provider that is not listed.
SPEND_PROVIDER = "anthropic-context-benchmark"
ESTIMATE_FACTOR = 1.25          # a call's context at the base price, times this
CACHE_WRITE_FACTOR = 1.25       # cached input when no price for it is given:
CACHE_READ_FACTOR = 0.1         # written at 1.25 of the input price, read at 0.1
PROMPT_ALLOWANCE_TOKENS = 500   # the probe's own words, in the estimate
OUTPUT_ALLOWANCE_TOKENS = 1000  # the answer and any thinking, in the estimate
STOP_EXIT_CODE = 3

FRAME = ("[BENCHMARK PROBE] This is a recall check, not a task. Answer from "
         "the page above and from nothing else. \"The cut\" is the time the "
         "page was built. Reply with the answer alone, in the format asked, "
         "with no other words. If the page does not say, reply: unknown.")
FORMATS = {
    "open questions": "Format: the question numbers, separated by commas. Example: 12, 15",
    "decision": "Format: the option key or keys chosen, separated by commas. Example: ad",
    "recommendation": "Format: the one option key. Example: ad",
    "directive": ("Format: the track's name, a comma, and the day as "
                  "YYYY-MM-DD. Example: scry-worker, 2026-12-20"),
}


@dataclass
class Reply:
    """One answer of a session: the text and what the call read and wrote."""
    text: str
    input_tokens: int = 0          # input read at the full price
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    seconds: float = 0.0
    model: str = ""

    @property
    def tokens_read(self) -> int:
        return self.input_tokens + self.cache_read_tokens + self.cache_write_tokens


# ---- asking and scoring --------------------------------------------------------

def prompt(probe: dict) -> str:
    """What is sent for one probe: the frame, the question, the format."""
    return f"{FRAME}\n\n{probe['question']}\n{FORMATS[probe['type']]}"


def truth_answer(probe: dict) -> str:
    """The right answer in the format the prompt asks for."""
    truth, kind = probe["truth"], probe["type"]
    if kind == "open questions":
        return ", ".join(str(n) for n in truth["numbers"])
    if kind == "decision":
        return ", ".join(truth["keys"])
    if kind == "recommendation":
        return str(truth["key"])
    if kind == "directive":
        return f"{truth['track']}, {truth['day']}"
    raise BenchmarkError(f"no scorer for probe type {kind!r}")


def _items(answer: str) -> Optional[list[str]]:
    """The answer as its items, or None when it is not a bare list. Only
    wrapping is forgiven: spaces, backticks, one final full stop, case."""
    text = (answer or "").strip()
    if text.endswith("."):
        text = text[:-1]
    items = [i.strip().strip("`").strip().lower()
             for i in re.split(r"[,\s]+", text.strip()) if i.strip()]
    if not items or any(not re.fullmatch(r"[a-z0-9][a-z0-9_.:-]*", i) for i in items):
        return None
    return items


def score(probe: dict, answer: str) -> bool:
    """Exact match: the answer's items are the truth's items and nothing
    else, in any order. An answer with any other word fails."""
    want = [i.strip().lower() for i in re.split(r"[,\s]+", truth_answer(probe)) if i.strip()]
    got = _items(answer)
    return got is not None and len(got) == len(set(got)) and sorted(got) == sorted(want)


# ---- money ------------------------------------------------------------------------

def check_prices(prices: Optional[dict]) -> dict:
    """The run's prices, in US dollars per million tokens, or an error
    that says how to give them. The track finds the price of the model the
    run uses and says where it came from; the code holds no price table."""
    try:
        out = {"input": float(prices["input"]), "output": float(prices["output"]),
               "source": str(prices.get("source") or "").strip()}
        # A model's cached-input prices differ by model (a read is 0.025 to
        # 0.1 of the input price), so they can be given; the defaults are
        # the highest ratios, which never understate a call.
        for key, factor in (("cache_read", CACHE_READ_FACTOR),
                            ("cache_write", CACHE_WRITE_FACTOR)):
            given = prices.get(key)
            out[key] = float(given) if given is not None else out["input"] * factor
    except (TypeError, KeyError, ValueError):
        out = None
    if (not out or out["input"] <= 0 or out["output"] < 0
            or out["cache_read"] < 0 or out["cache_write"] < 0):
        raise BenchmarkError(
            "part two needs the model's price for its spend guard: pass "
            "--input-price and --output-price (US dollars per million "
            "tokens) and --price-source (where the price was read)")
    return out


def estimate_usd(context_tokens: int, prices: dict) -> float:
    """The most a call can cost: its context read at the base input price,
    times 1.25 (the design's rule), plus an allowance for the answer at
    the output price."""
    return (max(1, int(context_tokens)) * prices["input"] * ESTIMATE_FACTOR
            + OUTPUT_ALLOWANCE_TOKENS * prices["output"]) / 1_000_000


def cost_usd(reply: Reply, prices: dict) -> float:
    """What a call cost at the list price: full-price input, cached input
    at its read and write prices, and output."""
    read = prices.get("cache_read", prices["input"] * CACHE_READ_FACTOR)
    write = prices.get("cache_write", prices["input"] * CACHE_WRITE_FACTOR)
    return (reply.input_tokens * prices["input"]
            + reply.cache_read_tokens * read
            + reply.cache_write_tokens * write
            + reply.output_tokens * prices["output"]) / 1_000_000


def check_cap(spend_root=None) -> dict:
    """The provider's entry in the caps file, or an error naming what the
    originator has to add. Called before a run writes anything."""
    from agent.lib import spend_guard  # noqa: PLC0415
    cfg = spend_guard.load_caps(spend_root).get(SPEND_PROVIDER)
    if cfg is None:
        raise BenchmarkError(
            f"the spend guard has no cap for provider {SPEND_PROVIDER!r} in "
            f"{spend_guard.caps_path(spend_root)}. The originator adds it "
            "(unit: usd, per_wake_cap: the cap per run); the benchmark "
            "counts one run as one wake.")
    return cfg


def default_session_factory(model: Optional[str] = None) -> Callable[[dict], object]:
    """Sessions on the real model, through the chat's own options with
    tools switched off (agent/dashboard/context_benchmark_session.py)."""
    from agent.dashboard import context_benchmark_session as SS  # noqa: PLC0415
    return lambda job: SS.SdkSession(job, model=model)


# ---- the run folder ---------------------------------------------------------------

def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_lines(run_dir: Path) -> list[dict]:
    out = []
    for ln in (run_dir / "probes.jsonl").read_text(encoding="utf-8").splitlines():
        if ln.strip():
            out.append(json.loads(ln))
    return out


def _append(run_dir: Path, line: dict) -> None:
    with (run_dir / "probes.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(line, sort_keys=True) + "\n")
        f.flush()
        os.fsync(f.fileno())


def config_path(run_dir: Path) -> Path:
    return run_dir / "inputs" / "recall.json"


def write_config(run_dir: Path, repeats: int, prices: dict, model: Optional[str]) -> dict:
    cfg = {"repeats": int(repeats), "prices": prices, "model": model,
           "provider": SPEND_PROVIDER,
           "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    config_path(run_dir).write_text(json.dumps(cfg, indent=2, sort_keys=True) + "\n",
                                    encoding="utf-8")
    return cfg


def _frozen(run_dir: Path) -> dict:
    """What part one froze in the run folder, read back."""
    inputs = run_dir / "inputs"
    try:
        run, probe_set = _load(inputs / "run.json"), _load(inputs / "probe-set.json")
        coverage = _load(run_dir / "coverage.json")
    except (OSError, ValueError) as exc:
        raise BenchmarkError(f"{run_dir} is not a finished part-one run: {exc}")
    offsets = run["cut_offsets"]
    # The newest cut's copy of the ledger holds every row of every cut.
    last = max((d for d in inputs.glob("cut-*") if d.is_dir()),
               key=lambda d: int(d.name.split("-")[1]), default=None)
    if last is None:
        raise BenchmarkError(f"{run_dir} has no frozen cut under inputs/")
    cuts = P.cut_points(P.read_lines(last / "ask-ledger.jsonl"), offsets)
    return {"run": run, "probe_set": probe_set, "coverage": coverage, "cuts": cuts,
            "treatments": [t["treatment"] for t in run["treatments"]]}


# ---- the run ------------------------------------------------------------------------

def _ask_all(session_factory, job: dict, todo: list, ctx: dict) -> Optional[dict]:
    """One session: every probe still to ask of one cut and treatment, each
    call through the guard first. Returns the stop record when the guard
    refuses, else None. A call that fails ends the session and is listed
    in ``ctx["errors"]``; its probes stay unasked for a resumed run."""
    from agent.lib import spend_guard  # noqa: PLC0415
    prices, run_dir = ctx["prices"], ctx["run_dir"]
    context = job["page_tokens"] + PROMPT_ALLOWANCE_TOKENS   # the preface and the page
    session = None
    try:
        for probe, repeat in todo:
            where = {"cut": job["cut"], "treatment": job["treatment"],
                     "probe_id": probe["probe_id"], "repeat": repeat}
            estimate = estimate_usd(context + PROMPT_ALLOWANCE_TOKENS, prices)
            try:
                grant = spend_guard.authorize(
                    SPEND_PROVIDER, estimate, root=ctx["spend_root"],
                    identity=ctx["identity"],
                    what=(f"context-size benchmark {job['run_id']}: cut {job['cut']} "
                          f"{job['treatment']} {probe['probe_id']} repeat {repeat}"))
            except spend_guard.SpendRefused as exc:
                return {"reason": exc.reason, "message": exc.message, "before": where,
                        "estimate_usd": round(estimate, 6)}
            if session is None:
                session = session_factory(job)
            try:
                reply = session.ask(prompt(probe))
            except Exception as exc:  # noqa: BLE001 - one bad session must not end the run
                # Not settled: the guard goes on counting this call at its estimate.
                ctx["errors"].append({**where, "error": f"{type(exc).__name__}: {exc}"[:500]})
                return None
            cost = cost_usd(reply, prices)
            spend_guard.settle(grant.call_id, cost, root=ctx["spend_root"])
            _append(run_dir, {
                "run_id": job["run_id"], "part": "recall", **probe,
                "treatment": job["treatment"], "repeat": repeat,
                "answer": reply.text, "correct": score(probe, reply.text),
                "on_page": bool(ctx["on_page"].get((probe["probe_id"], job["treatment"]))),
                "page_tokens": job["page_tokens"], "page_shrunk": job["page_shrunk"],
                "page_checks_failed": job["page_checks_failed"],
                "input_tokens": reply.input_tokens, "output_tokens": reply.output_tokens,
                "cache_read_tokens": reply.cache_read_tokens,
                "cache_write_tokens": reply.cache_write_tokens,
                "tokens_read": reply.tokens_read, "seconds": round(reply.seconds, 3),
                "cost_usd": round(cost, 6), "model": reply.model,
                "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
            if ctx.get("progress"):
                ctx["progress"](where, reply)
            context = max(context, reply.tokens_read) + reply.output_tokens + PROMPT_ALLOWANCE_TOKENS
    finally:
        if session is not None:
            try:
                session.close()
            except Exception:  # noqa: BLE001 - closing must not hide the result
                pass
    return None


def run_recall(run_dir, session_factory=None, spend_root=None, progress=None) -> dict:
    """Ask every probe of the run that has no answer yet, then write
    recall.json and summary.md. Returns the recall record. The run folder
    must hold part one's files and inputs/recall.json (write_config)."""
    from agent.dashboard import context_benchmark as cb  # noqa: PLC0415
    from agent.dashboard import voice_ask_page as vap  # noqa: PLC0415
    run_dir = Path(run_dir)
    fr = _frozen(run_dir)
    try:
        cfg = _load(config_path(run_dir))
    except (OSError, ValueError):
        raise BenchmarkError(f"{run_dir.name} has no part-two settings "
                             "(inputs/recall.json): it was a coverage-only run")
    prices = check_prices(cfg.get("prices"))
    repeats = int(cfg.get("repeats") or 0)
    if repeats < 1:
        raise BenchmarkError("repeats must be 1 or more")
    check_cap(spend_root)
    probes = fr["probe_set"]["probes"]
    for kind in fr["probe_set"]["probe_types"]:
        if kind not in FORMATS:
            raise BenchmarkError(f"no prompt and scorer for probe type {kind!r}")
    factory = session_factory or default_session_factory(cfg.get("model"))
    lines = read_lines(run_dir)
    run_id = fr["run"]["run_id"]
    ctx = {"run_dir": run_dir, "prices": prices, "spend_root": spend_root,
           "errors": [], "progress": progress,
           # one run counts as one wake, so the provider's cap is a cap per run
           "identity": {"track": "bench-context-size", "instance": 0, "wake": run_id},
           "on_page": {(ln["probe_id"], ln["treatment"]): ln["covered"]
                       for ln in lines if ln.get("part") == "coverage"}}
    done = {(ln["probe_id"], ln["treatment"], ln["repeat"])
            for ln in lines if ln.get("part") == "recall"}
    pages = {(p["cut"], p["treatment"]): p for p in fr["coverage"]["pages"]}
    stopped = None
    try:
        with tempfile.TemporaryDirectory(prefix="context-bench-") as tmp:
            for cut in fr["cuts"]:
                mine = [p for p in probes if p["cut"] == cut["cut"]]
                todo = {t: [(p, r) for p in mine for r in range(1, repeats + 1)
                            if (p["probe_id"], t, r) not in done]
                        for t in fr["treatments"]}
                if stopped or not any(todo.values()):
                    continue
                cdir = run_dir / "inputs" / f"cut-{cut['cut']}"
                rows = P.ledger_rows(P.read_lines(cdir / "ask-ledger.jsonl"))
                root = Path(tmp) / f"registry-{cut['cut']}"
                cb._views_at(P.read_lines(cdir / "questions.jsonl"), root)
                with cb._env({"REFLECT_ASK_QUESTIONS_ROOT": str(root),
                              "REFLECT_RUNNING_CONTEXT_FILE":
                                  str(cdir / "running-context.jsonl"),
                              "REFLECT_ASK_PAGE_FILE": str(Path(tmp) / "ask-page.md")}):
                    for t in fr["treatments"]:
                        if stopped or not todo[t]:
                            continue
                        text, _logged = cb.page_at(rows, cut["epoch"], t)
                        failing = vap.page_invariants(text, rows=rows,
                                                      settings=vap.settings_for(t))
                        page = pages.get((cut["cut"], t)) or {}
                        job = {"run_id": run_id, "run_dir": str(run_dir),
                               "cut": cut["cut"], "treatment": t, "page": text,
                               "page_tokens": len(text) // 4,
                               "page_shrunk": bool(page.get("shrink")),
                               "page_checks_failed":
                                   sorted({f["check"] for f in failing})}
                        stopped = _ask_all(factory, job, todo[t], ctx)
    finally:
        # Also on an interrupt: what was answered is on disk, and the
        # record and the summary say where the run stands.
        rec = aggregate(run_dir, fr, cfg, stopped, ctx["errors"])
        write_results(run_dir, rec, fr["coverage"])
    return rec


def _tally() -> dict:
    return {"correct": 0, "total": 0}


def _table(types: list[str]) -> dict:
    return {**_tally(), "by_type": {k: _tally() for k in types},
            "by_age": {b[0]: _tally() for b in AGE_BANDS}}


def _count(table: dict, line: dict) -> None:
    for bucket in (table, table["by_type"][line["type"]], table["by_age"][line["age_band"]]):
        bucket["total"] += 1
        bucket["correct"] += 1 if line["correct"] else 0


def _p90(values: list[float]) -> Optional[float]:
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, -(-9 * len(ordered) // 10) - 1)]


def aggregate(run_dir: Path, fr: dict, cfg: dict, stopped, errors: list) -> dict:
    """The recall record, counted from the lines on disk."""
    types = list(fr["probe_set"]["probe_types"])
    names = list(fr["treatments"])
    probes = fr["probe_set"]["probes"]
    lines = [ln for ln in read_lines(run_dir) if ln.get("part") == "recall"]
    pages = {(p["cut"], p["treatment"]): p for p in fr["coverage"]["pages"]}
    cuts = [c["cut"] for c in fr["cuts"]]
    by_t: dict = {}
    for t in names:
        mine = [ln for ln in lines if ln["treatment"] == t]
        seconds = [float(ln["seconds"]) for ln in mine]
        asked = {(ln["cut"], tuple(ln["page_checks_failed"])) for ln in mine}
        entry = {
            "all": _table(types), "on_page": _table(types), "calls": len(mine),
            "tokens_read_mean": round(statistics.mean(ln["tokens_read"] for ln in mine)) if mine else None,
            "output_tokens_mean": round(statistics.mean(ln["output_tokens"] for ln in mine), 1) if mine else None,
            "seconds_median": round(statistics.median(seconds), 3) if seconds else None,
            "seconds_p90": _p90(seconds),
            "cost_usd": round(sum(ln["cost_usd"] for ln in mine), 6),
            "shrunk_cuts": [c for c in cuts if (pages.get((c, t)) or {}).get("shrink")],
            "invariants": {"pages": len(asked),
                           "open_questions_whole": sum(1 for _c, f in asked if "a" not in f),
                           "newest_whole": sum(1 for _c, f in asked if "b" not in f)}}
        for ln in mine:
            _count(entry["all"], ln)
            if ln["on_page"]:
                _count(entry["on_page"], ln)
        by_t[t] = entry
    by_cut: dict = {}
    for c in cuts:
        by_cut[str(c)] = {}
        for t in names:
            mine = [ln for ln in lines if ln["cut"] == c and ln["treatment"] == t]
            held = [ln for ln in mine if ln["on_page"]]
            page = pages.get((c, t)) or {}
            by_cut[str(c)][t] = {
                "correct": sum(1 for ln in mine if ln["correct"]), "total": len(mine),
                "on_page_correct": sum(1 for ln in held if ln["correct"]),
                "on_page_total": len(held), "shrunk": bool(page.get("shrink")),
                "page_tokens": page.get("tokens")}
    verdicts: dict = {}
    for ln in lines:
        verdicts.setdefault((ln["probe_id"], ln["treatment"]), set()).add(bool(ln["correct"]))
    repeats = int(cfg["repeats"])
    expected = len(probes) * len(names) * repeats
    return {
        "run_id": fr["run"]["run_id"], "part": "recall", "provider": SPEND_PROVIDER,
        "prices": cfg["prices"], "repeats": repeats,
        "models": sorted({ln["model"] for ln in lines if ln.get("model")}),
        "treatments": names, "probe_types": types,
        "age_bands": [b[0] for b in AGE_BANDS], "probes": len(probes),
        "expected_calls": expected, "calls": len(lines),
        "finished": len(lines) >= expected and not stopped and not errors,
        "stopped": stopped, "errors": list(errors),
        "cost_usd": round(sum(ln["cost_usd"] for ln in lines), 6),
        "by_treatment": by_t, "by_cut": by_cut,
        "agreement": {"probes": len(verdicts),
                      "same": sum(1 for v in verdicts.values() if len(v) == 1)}}


def write_results(run_dir: Path, rec: dict, coverage: dict) -> None:
    from agent.dashboard import context_benchmark_recall_summary as RS  # noqa: PLC0415
    from agent.dashboard import context_benchmark_summary as S  # noqa: PLC0415
    (run_dir / "recall.json").write_text(
        json.dumps(rec, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (run_dir / "summary.md").write_text(
        S.render(coverage) + "\n" + RS.render(rec, coverage), encoding="utf-8")

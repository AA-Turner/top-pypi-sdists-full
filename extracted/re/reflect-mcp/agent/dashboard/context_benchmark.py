# @scry.entry
# id: code.context-benchmark~b0622cf3
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:context-size-benchmark", "context-size-benchmark", "topic:running-context", "running-context", "topic:page-size-weblab", "page-size-weblab", "scope:dashboard", "dashboard", "R10", "benchmark"]
# summary: >
#   The context-size benchmark, part one (unit R10 of the running context
#   page design): `reflect bench context-size --coverage-only`. run() reads
#   the ask ledger, the question registry log and the summary store, takes
#   five cut points, freezes a copy of each input up to each cut under
#   agent/runtime/benchmarks/context-size/<run-id>/inputs/, folds the
#   registry as it was at each cut, draws the seeded probe set, builds the
#   page each page-size treatment (C, T1, T2, T3) would have built at each
#   cut with voice_ask_page.build_page, tests whether each probe's evidence
#   is on it, and writes probes.jsonl (one line per probe and treatment),
#   coverage.json and summary.md. It calls no model and costs nothing. A run
#   never writes into an earlier run's folder. Without --coverage-only the
#   run goes on to part two in the same folder (unit R11,
#   code.context-benchmark-recall~8b2d98e1: a model is asked the probes,
#   every call through the spend guard), and resume() continues a run that
#   stopped. Also: reflect bench context-size, coverage-only, run folder,
#   run id, frozen inputs, probe-set.json, page at a cut,
#   reflect-chat-page-size, part two, resume a run.
# rationale: >
#   Coverage is the ceiling of recall for each page size: it shows where a
#   size starts to lose things before any money is spent on model recall.
# applies: >
#   running the context-size benchmark, reading a run folder, building part
#   two (R11) on the stored probe set, repeating a run from its cut offsets
# seeded_questions:
#   - "How do I run the context-size benchmark?"
#   - "Where do context-size benchmark results go?"
#   - "How is a page rebuilt as it was at a past cut point?"
#   - "reflect bench context-size coverage-only"
# depends_on:
#   - "design.running-context-page-final~5c45e304"
#   - "code.context-benchmark-probes~59675ddc"
#   - "code.voice-ask-page~fcc31bb6"
# @scry.entry.end
"""Context-size benchmark, part one: the coverage run (no model)."""

from __future__ import annotations

import contextlib
import dataclasses
import hashlib
import json
import logging
import os
import tempfile
import time
from pathlib import Path
from typing import Optional

from agent.dashboard import context_benchmark_probes as P
from agent.dashboard.context_benchmark_probes import (  # noqa: F401 - re-exported
    AGE_BANDS, DEFAULT_SEED, PROBE_TYPES, TREATMENTS, BenchmarkError,
    evidence, evidence_in_page)

# What the page builder reads besides the ledger rows it is handed. A run
# points each at the frozen copy of a cut and puts the values back after.
ENV_NAMES = ("REFLECT_ASK_QUESTIONS_ROOT", "REFLECT_RUNNING_CONTEXT_FILE",
             "REFLECT_ASK_PAGE_FILE")
NOTES = (
    "T1 differs from C in two ways, the page size and the result cap "
    "(8,000 characters against 4,000), so C against T1 is not a comparison "
    "of size alone.",
    "A recommendation probe draws a question that was no longer open at "
    "the cut when one exists, because an open question is pinned whole at "
    "every page size. Each probe line says the question's state at the cut.",
    "The whole record is the text of every ledger row up to the cut, "
    "uncut, with the block of every question open at the cut. A probe "
    "whose evidence is not in it cannot be covered by a page of any size: "
    "the answer was given in words the text test does not match (a bare "
    "letter, a spoken phrase) or outside the ledger.",
    "Each page is built from the first rows of the ledger up to the cut, "
    "the registry log up to the cut's time and the summaries the store "
    "held by then. The line that names the previous chat session is not on "
    "these pages.",
)


def default_paths() -> dict[str, Path]:
    """The live inputs and the results folder, in the main checkout. The
    ledger is read where it is; the voice state is never claimed."""
    from agent.lib import questions as Q  # noqa: PLC0415
    root = Q.main_root()
    ledger = Path(os.environ.get("REFLECT_ASK_LEDGER_FILE")
                  or root / "agent" / "runtime" / "state" / "ask-ledger.jsonl")
    return {
        "ledger": ledger,
        "store": Path(os.environ.get("REFLECT_RUNNING_CONTEXT_FILE")
                      or ledger.with_name("running-context.jsonl")),
        "registry": Q.log_path(os.environ.get("REFLECT_ASK_QUESTIONS_ROOT") or None),
        "out": root / "agent" / "runtime" / "benchmarks" / "context-size",
    }


@contextlib.contextmanager
def _env(values: dict[str, str]):
    before = {k: os.environ.get(k) for k in values}
    os.environ.update(values)
    try:
        yield
    finally:
        for k, v in before.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


class _Capture(logging.Handler):
    def __init__(self) -> None:
        super().__init__(logging.WARNING)
        self.lines: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(record.getMessage())


def page_at(rows: list[dict], cut_epoch: float, treatment: str) -> tuple[str, list[str]]:
    """The page the treatment builds from these rows at this time, and what
    the builder logged (a shrink step). The caller has pointed the registry
    and the summary store at the cut's copies."""
    from agent.dashboard import voice_ask_page as vap  # noqa: PLC0415
    log = logging.getLogger(vap.__name__)
    cap, propagate = _Capture(), log.propagate
    log.addHandler(cap)
    log.propagate = False
    try:
        # A page of a past time has no current voice call (design, "The
        # call summary"): the section is left out, whatever the voice log
        # holds while the benchmark runs.
        text = vap.build_page(rows=rows, now=cut_epoch,
                              settings=vap.settings_for(treatment),
                              with_call=False)
    finally:
        log.removeHandler(cap)
        log.propagate = propagate
    return text, cap.lines


def _views_at(lines: list[str], root: Path) -> list[dict]:
    """The registry's questions folded from these log lines, by the
    registry's own code, in a root of its own."""
    (root / "agent").mkdir(parents=True, exist_ok=True)
    (root / "agent" / "questions.jsonl").write_text(
        "".join(ln + "\n" for ln in lines), encoding="utf-8")
    if not lines:
        return []
    from agent.lib import questions as Q  # noqa: PLC0415
    return list(Q.list_questions("all", root=root)["questions"])


def _new_run_dir(out_root: Path, now: float) -> Path:
    """A folder no run has used: the UTC start time, with -2, -3 ... when a
    run already started in that second. An existing folder is never reused."""
    rid = time.strftime("%Y-%m-%dT%H-%M-%SZ", time.gmtime(now))
    for i in range(1, 1000):
        d = out_root / (rid if i == 1 else f"{rid}-{i}")
        try:
            d.mkdir(parents=True, exist_ok=False)
            return d
        except FileExistsError:
            continue
    raise BenchmarkError(f"no free run folder under {out_root} for {rid}")


def _sha(lines: list[str]) -> str:
    return hashlib.sha256("".join(ln + "\n" for ln in lines).encode("utf-8")).hexdigest()


def _write_lines(path: Path, lines: list[str]) -> None:
    path.write_text("".join(ln + "\n" for ln in lines), encoding="utf-8")


def _dump(path: Path, data) -> None:
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8")


def _tally() -> dict:
    return {"covered": 0, "total": 0}


def run(coverage_only: bool = True, treatments: Optional[list[str]] = None,
        ledger_path: Optional[Path] = None, registry_path: Optional[Path] = None,
        store_path: Optional[Path] = None, out_root: Optional[Path] = None,
        seed: int = DEFAULT_SEED, offsets: Optional[list[int]] = None,
        now: Optional[float] = None, repeats: int = 3,
        prices: Optional[dict] = None, model: Optional[str] = None,
        session_factory=None, spend_root=None, progress=None) -> dict:
    """Run part one and write the run folder. Returns ``{run_id, run_dir,
    coverage}``. Raises BenchmarkError before anything is written when the
    run cannot start.

    With ``coverage_only=False`` part two follows in the same folder, on
    the same cuts and probes (unit R11, context_benchmark_recall): each
    probe is asked of a model ``repeats`` times per treatment, every call
    through the spend guard, and the result gains ``recall``. ``prices``
    is ``{input, output, source}`` in US dollars per million tokens;
    ``session_factory`` replaces the model (tests); ``spend_root`` is the
    project whose caps file and spend log the guard uses."""
    if not coverage_only:
        from agent.dashboard import context_benchmark_recall as R  # noqa: PLC0415
        prices = R.check_prices(prices)
        if int(repeats) < 1:
            raise BenchmarkError("repeats must be 1 or more")
        R.check_cap(spend_root)
    names = [t for t in TREATMENTS if t in (treatments or TREATMENTS)]
    unknown = [t for t in (treatments or []) if t not in TREATMENTS]
    if unknown or not names:
        raise BenchmarkError(f"unknown treatment {', '.join(unknown) or '(none)'}; "
                             f"the treatments are {', '.join(TREATMENTS)}")
    from agent.dashboard import voice_ask_page as vap  # noqa: PLC0415
    paths = default_paths()
    src = {"ledger": Path(ledger_path or paths["ledger"]),
           "registry": Path(registry_path or paths["registry"]),
           "store": Path(store_path or paths["store"])}
    lines = {k: P.read_lines(p) for k, p in src.items()}
    cuts = P.cut_points(lines["ledger"], offsets)
    check = P.registry_check(P.parse(lines["registry"]))
    types, dropped = P.computable_types(
        check, P.ledger_rows(lines["ledger"][:cuts[-1]["offset"]]))
    now = time.time() if now is None else now
    run_dir = _new_run_dir(Path(out_root or paths["out"]), now)
    run_id = run_dir.name
    inputs = run_dir / "inputs"
    inputs.mkdir()
    settings = [dataclasses.asdict(vap.settings_for(t)) for t in names]
    _dump(inputs / "run.json", {
        "run_id": run_id, "part": "coverage" if coverage_only else "recall",
        "seed": seed,
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)),
        "cut_offsets": [c["offset"] for c in cuts], "treatments": settings,
        "sources": {k: {"path": str(src[k]), "lines": len(lines[k]),
                        "sha256": _sha(lines[k])} for k in src}})

    probes: list[dict] = []
    missing: list[dict] = []
    frozen: list[dict] = []
    out_lines: list[str] = []
    pages: list[dict] = []
    def _table() -> dict:
        return {**_tally(), "by_type": {k: _tally() for k in types},
                "by_age": {b[0]: _tally() for b in AGE_BANDS}}

    def _count(table: dict, probe: dict, hit: bool) -> None:
        for bucket in (table, table["by_type"][probe["type"]],
                       table["by_age"][probe["age_band"]]):
            bucket["total"] += 1
            bucket["covered"] += 1 if hit else 0

    by_t = {t: _table() for t in names}
    record = _table()
    with tempfile.TemporaryDirectory(prefix="context-bench-") as tmp:
        for cut in cuts:
            cdir = inputs / f"cut-{cut['cut']}"
            cdir.mkdir()
            part = {"ledger": lines["ledger"][:cut["offset"]],
                    "registry": P.registry_lines_at(lines["registry"], cut["at"]),
                    "store": P.store_lines_at(lines["store"], cut["at"])}
            _write_lines(cdir / "ask-ledger.jsonl", part["ledger"])
            _write_lines(cdir / "questions.jsonl", part["registry"])
            _write_lines(cdir / "running-context.jsonl", part["store"])
            root = Path(tmp) / f"registry-{cut['cut']}"
            views = _views_at(part["registry"], root)
            rows = P.ledger_rows(part["ledger"])
            mine, gaps = P.probes_at(cut, views, rows, types, seed)
            whole = P.record_text(rows, views)
            for p in mine:
                p["in_record"] = P.evidence_in_page(p, whole)
                _count(record, p, p["in_record"])
            probes += mine
            missing += gaps
            cut.update(probes=len(mine), registry_questions=len(views),
                       open_questions=sum(1 for v in views if v.get("state") == "open"),
                       summaries=len(part["store"]))
            frozen.append({"cut": cut, "rows": rows, "root": root, "dir": cdir,
                           "probes": mine})
        _dump(inputs / "probe-set.json", {
            "seed": seed, "probe_types": types, "dropped_types": dropped,
            "age_bands": [b[0] for b in AGE_BANDS], "probes": probes})
        for f in frozen:
            cut = f["cut"]
            with _env({"REFLECT_ASK_QUESTIONS_ROOT": str(f["root"]),
                       "REFLECT_RUNNING_CONTEXT_FILE":
                           str(f["dir"] / "running-context.jsonl"),
                       "REFLECT_ASK_PAGE_FILE": str(Path(tmp) / "ask-page.md")}):
                for t in names:
                    text, logged = page_at(f["rows"], cut["epoch"], t)
                    tokens = len(text) // 4
                    pages.append({
                        "cut": cut["cut"], "treatment": t, "tokens": tokens,
                        "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                        "shrink": logged[-1] if logged else None})
                    for p in f["probes"]:
                        ev = P.evidence(p, text)
                        out_lines.append(json.dumps({
                            "run_id": run_id, "part": "coverage", **p,
                            "treatment": t, "repeat": None, **ev,
                            "page_tokens": tokens}, sort_keys=True))
                        _count(by_t[t], p, ev["covered"])
    coverage = {
        "run_id": run_id, "part": "coverage", "seed": seed, "model_calls": 0,
        "cost_usd": 0, "treatments": settings,
        "cuts": [{k: v for k, v in c.items() if k != "epoch"} for c in cuts],
        "registry_check": check, "probe_types": types, "dropped_types": dropped,
        "age_bands": [b[0] for b in AGE_BANDS], "probes": len(probes),
        "missing": missing, "pages": pages, "by_treatment": by_t,
        "record": record,
        "notes": list(NOTES)}
    from agent.dashboard import context_benchmark_summary as S  # noqa: PLC0415
    _write_lines(run_dir / "probes.jsonl", out_lines)
    _dump(run_dir / "coverage.json", coverage)
    (run_dir / "summary.md").write_text(S.render(coverage), encoding="utf-8")
    out = {"run_id": run_id, "run_dir": str(run_dir), "coverage": coverage}
    if not coverage_only:
        R.write_config(run_dir, int(repeats), prices, model)
        out["recall"] = R.run_recall(run_dir, session_factory=session_factory,
                                     spend_root=spend_root, progress=progress)
    return out


def resume(run_dir, session_factory=None, spend_root=None, progress=None) -> dict:
    """Go on with part two of a run that stopped: ask the probes that have
    no answer yet, in the run's own folder, with the repeats, prices and
    model it was started with. Part one is not run again and no finished
    probe is asked again."""
    from agent.dashboard import context_benchmark_recall as R  # noqa: PLC0415
    run_dir = Path(run_dir)
    if not (run_dir / "coverage.json").exists():
        raise BenchmarkError(f"no run at {run_dir}")
    rec = R.run_recall(run_dir, session_factory=session_factory,
                       spend_root=spend_root, progress=progress)
    return {"run_id": run_dir.name, "run_dir": str(run_dir),
            "coverage": json.loads((run_dir / "coverage.json").read_text(encoding="utf-8")),
            "recall": rec}

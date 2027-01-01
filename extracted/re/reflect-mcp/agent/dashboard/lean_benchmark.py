# @scry.entry
# id: code.lean-ask-benchmark~f6acdca6
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:lean-ask", "lean-ask", "topic:benchmark", "benchmark", "topic:ask-page", "ask-page", "scope:dashboard", "dashboard", "lean-ask-start", "L2"]
# summary: >
#   `reflect bench lean-ask --coverage-only` (unit L2 of design lean-ask-start): for every past ask
#   that started from the page it rebuilds the page and the lean start as of the ask's moment and
#   classes each specific of the recorded answer (number, id, hash, path, URL, track, question) as
#   ask, lean, page only, ledger or outside; says which page section held the page-only ones,
#   whether `reflect ask search` finds them, and the lean start's size by section, at five
#   transcript limits with and without Recent exchanges. No model, no cost. Writes a new folder
#   under agent/runtime/benchmarks/lean-ask/. Also: coverage run, page only specifics, lean bench.
# rationale: >
#   Whether a lean start loses anything is what gate G2 turns on; this counts it over every past
#   ask for nothing, where the replay of question 158 sampled 30.
# applies: running the lean ask benchmark again, changing how a specific is classed, judging the transcript limit
# seeded_questions:
#   - "How often does an ask's answer use something only the page held?"
#   - "reflect bench lean-ask coverage-only"
#   - "Where do lean ask benchmark results go?"
# implements:
#   - "design.lean-ask-start~eae35911"
# depends_on:
#   - "design.lean-ask-start~eae35911"
#   - "code.voice-ask-lean~7555e8b9"
#   - "code.context-benchmark-probes~59675ddc"
# @scry.entry.end
"""Lean ask benchmark, part one: where each specific of a past answer could
have come from (design lean-ask-start). Plain code: no model, no network.

The freezing of the inputs at a moment is the context-size benchmark's
(``context_benchmark_probes``); what counts as a specific is check 4 of the
summary writer (``running_summary.specifics``)."""
from __future__ import annotations

import contextlib
import json
import logging
import math
import os
import tempfile
import time
from collections import Counter
from pathlib import Path
from typing import Callable, Optional

from agent.dashboard import ask_search, call_summary
from agent.dashboard import context_benchmark as cb
from agent.dashboard import context_benchmark_probes as P
from agent.dashboard import lean_benchmark_summary as summary
from agent.dashboard import running_context as rc
from agent.dashboard import running_summary as rs
from agent.dashboard import voice_ask_lean as lean
from agent.dashboard import voice_ask_page as vap
from agent.dashboard import voice_ask_pins
from agent.dashboard import voice_ledger

CLASSES = ("ask", "lean", "page only", "ledger", "outside")
TRANSCRIPT_LIMITS = (4_500, 8_000, 16_000, 32_000, 80_000)
SEARCH_CHARS = 8_000
NO_EXCHANGES = " no exchanges"
# Where a page-only specific is said to be, first match wins.
SECTION_ORDER = ("Recent asks", "reflect chat", "bridge lines", "Segments",
                 "day lines")
SIZE_LIMITS = {"Preamble": lean.PREAMBLE_CHARS, "Pinned": lean.PINNED_CHARS,
               "Recent exchanges": lean.EXCHANGES_CHARS,
               "Call transcript": lean.TRANSCRIPT_CHARS,
               "total": lean.TOTAL_CHARS}


def default_paths() -> dict[str, Path]:
    """The live inputs and the results folder; the context-size benchmark's
    ledger, registry and summary store."""
    paths = cb.default_paths()
    from agent.lib import questions as Q  # noqa: PLC0415
    state = Q.main_root() / "agent" / "runtime" / "state"
    return {**paths, "events": state,
            "voice": Path(os.environ.get("REFLECT_VOICE_LOG_DIR") or state),
            "out": paths["out"].parent / "lean-ask"}


# ---- inputs ------------------------------------------------------------------

def spoken_lines(voice_dir: Path) -> list[str]:
    """The spoken lines and corrections of every day of the voice log, as
    written, oldest first. The level readings are left out."""
    dated = sorted(voice_dir.glob("voice-turns-*.jsonl"))
    out = []
    for path in [*dated, voice_dir / call_summary.LOG_NAME]:
        try:
            f = open(path, "rb")
        except OSError:
            continue
        with f:
            out += [raw.rstrip(b"\n").decode("utf-8", "replace") for raw in f
                    if raw.endswith(b"\n") and call_summary._event(raw.rstrip(b"\n"))]
    return out


def page_starts(events_dir: Path) -> dict[str, int]:
    """``{ask id: page characters}`` of the forks the control sessions'
    event logs say started from the page."""
    out: dict[str, int] = {}
    for path in sorted(events_dir.glob("ctrl-*.jsonl")):
        with path.open(encoding="utf-8", errors="replace") as f:
            for line in f:
                if '"page_chars"' not in line:
                    continue
                ev = P._loads(line)
                if ev and ev.get("t") == "user" and ev.get("fork"):
                    out.setdefault(str(ev["fork"]), int(ev.get("page_chars") or 0))
    return out


def _strings(value) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, list):
        return [s for v in value for s in _strings(v)]
    return []


def answer_specifics(text: str, tracks: list[str]) -> list[str]:
    """The specifics of a recorded answer, each once. A question number and
    a ``~hash`` are not counted a second time as a bare number or hex id."""
    found = list(dict.fromkeys(rs.specifics(text, tracks)))
    twice = {rs.probe_of(t) for t in found if t.startswith("question ")}
    twice |= {t[1:] for t in found if t.startswith("~")}
    return [t for t in found if t not in twice]


# ---- one ask -----------------------------------------------------------------

@contextlib.contextmanager
def _quiet():
    """Without the page's and Pinned's size warnings: one run builds them
    hundreds of times, and the sizes are a figure of the report."""
    logs = [logging.getLogger(m.__name__) for m in (vap, voice_ask_pins)]
    levels = [log.level for log in logs]
    for log in logs:
        log.setLevel(logging.ERROR)
    try:
        yield
    finally:
        for log, level in zip(logs, levels):
            log.setLevel(level)


def _back(exchanges: list[dict], kind: str, probe: str) -> Optional[int]:
    """1 for the newest exchange of ``kind``, 2 for the one before it: the
    newest one whose words hold ``probe``."""
    same = [e for e in exchanges if e["kind"] == kind]
    for i, ex in enumerate(reversed(same), 1):
        if rs._has(ask_search.searched_text(ex), probe):
            return i
    return None


def _search(rows: list[dict], probe: str, now: float) -> tuple[bool, bool]:
    """Whether ``reflect ask search PROBE --max-chars 8000`` over ``rows``
    prints it in its first 8,000 characters, and anywhere. The first line of
    the output, which repeats the words searched for, does not count."""
    if not rows:
        return False, False
    result = ask_search.search([probe], max_chars=SEARCH_CHARS, now=now, rows=rows)
    if not result["matched"]:
        return False, False
    body = ask_search.as_text(result).partition("\n")[2]
    return rs._has(body[:SEARCH_CHARS], probe), rs._has(body, probe)


def _variants(limits: tuple[int, ...]) -> list[str]:
    return [f"{n}{tail}" for tail in ("", NO_EXCHANGES) for n in limits]


def one_ask(ask: dict, rows: list[dict], running: list[dict], call: list[dict],
            tracks: list[str], limits: tuple[int, ...]) -> dict:
    """The classes of one ask's specifics. ``rows`` are the ledger rows
    before its moment; the caller has pointed the registry and the summary
    store at copies cut to that moment."""
    now = P.epoch(ask["started_at"])
    session = ask.get("call") or None
    with _quiet():
        page = vap.build_sections(rows, session, now,
                                  settings=vap.settings_for("C"), with_call=False)
        start = lean.sections(rows, session, now, running, ask["ask_id"], call, limits)
    fixed = start["preamble"] + start["pinned"]
    end = vap.END_OF_PAGE + "\n"
    texts = {}
    for n in limits:
        texts[str(n)] = fixed + start["exchanges"] + start["transcript"][n] + end
        texts[f"{n}{NO_EXCHANGES}"] = fixed + start["transcript"][n] + end
    whole_page = vap._join(page)
    ledger = "\n".join(_strings(rows))
    exchanges = rc.exchanges(rows)
    answer = [str(ask.get("result") or "")]
    for ad in ask.get("addenda") or []:
        answer += [str(ad.get("text") or ""), str(ad.get("result") or "")]

    found = []
    for tok in answer_specifics("\n".join(answer), tracks):
        probe = rs.probe_of(tok)
        cls = {}
        for name, text in texts.items():
            if rs._has(str(ask.get("text") or ""), probe):
                cls[name] = "ask"
            elif rs._has(text, probe):
                cls[name] = "lean"
            elif rs._has(whole_page, probe):
                cls[name] = "page only"
            elif rs._has(ledger, probe):
                cls[name] = "ledger"
            else:
                cls[name] = "outside"
        item = {"s": tok, "class": cls}
        if "page only" in cls.values():
            by_name = dict(page)
            order = [*SECTION_ORDER,
                     *(n for n, _t in page if n not in SECTION_ORDER)]
            item["section"] = next((n for n in order
                                    if rs._has(by_name.get(n, ""), probe)), "?")
            kind = {"Recent asks": "ask", "reflect chat": "chat"}.get(item["section"])
            item["back"] = _back(exchanges, kind, probe) if kind else None
            item["search_found"], item["search_printed"] = _search(rows, probe, now)
        found.append(item)

    base = start["transcript"].get(lean.TRANSCRIPT_CHARS) or start["transcript"][limits[-1]]
    sizes = {"Preamble": len(start["preamble"]), "Pinned": len(start["pinned"]),
             "Recent exchanges": len(start["exchanges"]),
             "Call transcript": len(base)}
    sizes["total"] = sum(sizes.values())
    return {"ask_id": ask["ask_id"], "at": ask["started_at"], "sizes": sizes,
            "page_chars": len(whole_page), "specifics": found}


# ---- the figures -------------------------------------------------------------

def figures(asks: list[dict], limits: tuple[int, ...]) -> dict:
    base = str(lean.TRANSCRIPT_CHARS if lean.TRANSCRIPT_CHARS in limits else limits[-1])
    variants = {}
    for name in _variants(limits):
        classes = Counter({c: 0 for c in CLASSES})
        sections: Counter = Counter()
        back: dict[str, Counter] = {}
        hit = with_one = found = printed = 0
        for a in asks:
            mine = [s for s in a["specifics"] if s["class"][name] == "page only"]
            classes.update(s["class"][name] for s in a["specifics"])
            with_one += bool(mine)
            for s in mine:
                hit += 1
                sections[s["section"]] += 1
                found += s["search_found"]
                printed += s["search_printed"]
                if s["section"] in ("Recent asks", "reflect chat"):
                    back.setdefault(s["section"], Counter())[str(s["back"] or "?")] += 1
        variants[name] = {
            "classes": dict(classes), "asks_with_a_page_only_specific": with_one,
            "page_only_sections": dict(sections),
            "page_only_back": {k: dict(v) for k, v in back.items()},
            "search": {"page_only_specifics": hit, "found": found,
                       "printed": printed}}
    sizes = {}
    for part, limit in SIZE_LIMITS.items():
        values = sorted(a["sizes"][part] for a in asks)
        sizes[part] = {
            "limit": limit, "max": values[-1] if values else 0,
            "p90": values[math.ceil(0.9 * len(values)) - 1] if values else 0,
            "median": values[len(values) // 2] if values else 0,
            "over": sum(v > limit for v in values)}
    main = variants[base]
    return {"part": "coverage", "model_calls": 0, "cost_usd": 0, "base": base,
            "transcript_limits": list(limits), "asks": len(asks),
            "specifics": sum(len(a["specifics"]) for a in asks),
            "asks_with_a_specific": sum(bool(a["specifics"]) for a in asks),
            "asks_with_a_page_only_specific": main["asks_with_a_page_only_specific"],
            "page_only_sections": main["page_only_sections"],
            "page_only_back": main["page_only_back"], "search": main["search"],
            "sizes": sizes, "variants": variants}


# ---- the run -----------------------------------------------------------------

def run(ledger_path: Optional[Path] = None, registry_path: Optional[Path] = None,
        store_path: Optional[Path] = None, voice_dir: Optional[Path] = None,
        events_dir: Optional[Path] = None, out_root: Optional[Path] = None,
        transcript_limits: tuple[int, ...] = TRANSCRIPT_LIMITS,
        now: Optional[float] = None,
        progress: Optional[Callable[[int, int], None]] = None) -> dict:
    """Run part one and write a new run folder: inputs/ (the copies the run
    reads; not committed), asks.jsonl, coverage.json, summary.md. Returns
    ``{run_id, run_dir, coverage}``. Reads the live files once and writes
    only under the run folder and a temporary directory."""
    paths = default_paths()
    src = {"ask-ledger.jsonl": Path(ledger_path or paths["ledger"]),
           "questions.jsonl": Path(registry_path or paths["registry"]),
           "running-context.jsonl": Path(store_path or paths["store"])}
    lines = {name: P.read_lines(p) for name, p in src.items()}
    lines["voice-turns.jsonl"] = spoken_lines(Path(voice_dir or paths["voice"]))
    starts = page_starts(Path(events_dir or paths["events"]))
    posed = sorted(e["ts"] for e in P.parse(lines["questions.jsonl"])
                   if e.get("ev") == "posed" and e.get("ts"))
    rows = P.ledger_rows(lines["ask-ledger.jsonl"])
    if not rows or not posed:
        raise cb.BenchmarkError("the ask ledger or the question registry is empty")
    folded = voice_ledger.fold(rows)
    chosen = sorted((a for a in folded
                     if a.get("status") == "done" and a.get("ask_id") in starts
                     and (a.get("started_at") or "") > posed[0]),
                    key=lambda a: (a["started_at"], a["ask_id"]))

    now = time.time() if now is None else now
    run_dir = cb._new_run_dir(Path(out_root or paths["out"]), now)
    inputs = run_dir / "inputs"
    inputs.mkdir()
    for name, content in lines.items():
        cb._write_lines(inputs / name, content)
    cb._dump(inputs / "page-starts.json", starts)
    cb._dump(inputs / "run.json", {
        "run_id": run_dir.name, "started_at": rc._iso(now),
        "registry_since": posed[0], "transcript_limits": list(transcript_limits),
        "sources": {n: {"lines": len(v), "sha256": cb._sha(v)} for n, v in lines.items()}})

    tracks = sorted(rc.track_folders())
    done: list[dict] = []
    with tempfile.TemporaryDirectory(prefix="lean-bench-") as tmp:
        for i, ask in enumerate(chosen):
            moment = ask["started_at"]
            before = [r for r in rows if (r.get("at") or "") < moment]
            running = [{"ask_id": a["ask_id"], "at": a["started_at"],
                        "text": a.get("text") or "", "directives": []}
                       for a in folded
                       if (a.get("started_at") or moment) < moment <= (a.get("at") or "")]
            with tempfile.TemporaryDirectory(dir=tmp) as cut:
                cut = Path(cut)
                (cut / "agent").mkdir()
                cb._write_lines(cut / "agent" / "questions.jsonl",
                                P.registry_lines_at(lines["questions.jsonl"], moment))
                cb._write_lines(cut / "running-context.jsonl",
                                P.store_lines_at(lines["running-context.jsonl"], moment))
                call_summary.forget()
                with cb._env({"REFLECT_VOICE_LOG_DIR": str(inputs)}):
                    call = call_summary.call_lines(P.epoch(moment))
                with cb._env({
                        "REFLECT_ASK_QUESTIONS_ROOT": str(cut),
                        "REFLECT_RUNNING_CONTEXT_FILE": str(cut / "running-context.jsonl"),
                        "REFLECT_ASK_PAGE_FILE": str(Path(tmp) / "ask-page.md")}):
                    done.append(one_ask(ask, before, running, call, tracks,
                                        tuple(transcript_limits)))
            if progress:
                progress(i + 1, len(chosen))
    call_summary.forget()

    coverage = figures(done, tuple(transcript_limits))
    cb._write_lines(run_dir / "asks.jsonl",
                    [json.dumps(a, sort_keys=True) for a in done])
    cb._dump(run_dir / "coverage.json", coverage)
    (run_dir / "summary.md").write_text(summary.render(coverage, run_dir.name),
                                        encoding="utf-8")
    return {"run_id": run_dir.name, "run_dir": str(run_dir), "coverage": coverage}

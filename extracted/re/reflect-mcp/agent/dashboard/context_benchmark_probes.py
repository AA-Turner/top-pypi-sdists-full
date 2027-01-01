# @scry.entry
# id: code.context-benchmark-probes~59675ddc
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:context-size-benchmark", "context-size-benchmark", "topic:running-context", "running-context", "topic:page-size-weblab", "page-size-weblab", "scope:dashboard", "dashboard", "R10", "benchmark"]
# summary: >
#   The probe half of the context-size benchmark (unit R10 of the running
#   context page design), all plain code: reads ledger and registry lines,
#   takes the cut points (fixed ledger row offsets, by default at 0.6 to 1.0
#   of the rows), cuts the registry log and the summary store to a cut,
#   checks that the registry carries asked and answered times, says which
#   probe types can be computed and why the others are dropped, draws one
#   seeded probe per type and age band (open questions, decision,
#   recommendation, directive; under 1 day, 1 to 2 days, 2 to 4 days), and
#   tests whether a probe's evidence text is on a page. context_benchmark.py
#   builds the pages and writes the run folder. Also: probes_at, evidence,
#   evidence_in_page, cut_points, registry_check, computable_types,
#   directive_items, dropped probe types, NEAR_CHARS, probe draw seed.
# rationale: >
#   A model cannot recall what the page does not hold, so coverage is the
#   ceiling of recall for each page size and costs nothing to measure.
# applies: >
#   running the context-size benchmark, changing how probes are drawn,
#   changing what counts as evidence on a page, building part two (R11)
# seeded_questions:
#   - "How does the context-size benchmark decide a probe is covered?"
#   - "Where do the benchmark's cut points come from?"
#   - "Which probe types does the context-size benchmark drop and why?"
#   - "context benchmark probes coverage no model"
# depends_on:
#   - "design.running-context-page-final~5c45e304"
# @scry.entry.end
"""Context-size benchmark: inputs, cuts, probes and evidence.

Nothing here calls a model or opens a network connection.
"""

from __future__ import annotations

import calendar
import json
import random
import re
import time
from pathlib import Path
from typing import Optional

from agent.dashboard import running_context as rc

TREATMENTS = ("C", "T1", "T2", "T3")
CUT_FRACTIONS = (0.6, 0.7, 0.8, 0.9, 1.0)   # of the ledger's rows at run start
AGE_BANDS = (("under 1 day", 0.0, 1.0), ("1 to 2 days", 1.0, 2.0),
             ("2 to 4 days", 2.0, 4.0))
PROBE_TYPES = ("open questions", "decision", "recommendation", "directive")
DEFAULT_SEED = 20261224
NEAR_CHARS = 200      # a number and its keys count as together within this
BLOCK_CHARS = 6000    # the longest question block searched for a recommendation
LEDGER_KINDS = ("ask", "addendum", "update", "confirm", "chat", "clear")
REGISTRY_SINCE = "2026-12-21"


class BenchmarkError(Exception):
    """The run cannot start (no ledger, an unknown treatment, part two)."""


# ---- inputs ------------------------------------------------------------------

def read_lines(path: Path) -> list[str]:
    """The non-empty lines of a JSONL file, as written. A missing file is
    no lines."""
    try:
        raw = Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    return [ln for ln in raw.splitlines() if ln.strip()]


def parse(lines: list[str]) -> list[dict]:
    out = []
    for ln in lines:
        try:
            row = json.loads(ln)
        except ValueError:
            continue
        if isinstance(row, dict):
            out.append(row)
    return out


def ledger_rows(lines: list[str]) -> list[dict]:
    """The rows the page builder reads from these ledger lines."""
    return [r for r in parse(lines) if r.get("kind") in LEDGER_KINDS]


def epoch(iso: str) -> Optional[float]:
    try:
        return float(calendar.timegm(time.strptime(iso or "", "%Y-%m-%dT%H:%M:%SZ")))
    except (ValueError, TypeError):
        return None


def cut_points(lines: list[str], offsets: Optional[list[int]] = None) -> list[dict]:
    """The cut points, oldest first: ``{cut, offset, at, epoch}``. A cut is
    a count of ledger lines; the page at the cut is built from the first
    ``offset`` lines, and its time is the newest time among them. With no
    ``offsets`` the cuts are at CUT_FRACTIONS of the lines there are now. A
    repeat on a ledger that has grown passes the earlier run's offsets."""
    if not lines:
        raise BenchmarkError("the ask ledger has no rows")
    if offsets is None:
        offsets = [max(1, int(len(lines) * f)) for f in CUT_FRACTIONS]
    out = []
    for off in sorted({min(max(1, int(o)), len(lines)) for o in offsets}):
        times = [r.get("at") or "" for r in ledger_rows(lines[:off])]
        at = max((t for t in times if epoch(t) is not None), default="")
        if not at:
            continue
        out.append({"cut": len(out) + 1, "offset": off, "at": at,
                    "epoch": epoch(at)})
    if not out:
        raise BenchmarkError("no ledger row has a readable time")
    return out


def registry_lines_at(lines: list[str], cut_at: str) -> list[str]:
    """The registry log as it was at the cut: every line whose time is at
    or before it. A line with no time goes with the timed line before it."""
    out, keep = [], True
    for ln in lines:
        try:
            ts = json.loads(ln).get("ts")
        except (ValueError, AttributeError):
            ts = None
        if ts:
            keep = ts <= cut_at
        if keep:
            out.append(ln)
    return out


def store_lines_at(lines: list[str], cut_at: str) -> list[str]:
    """The summary store as it was at the cut."""
    out = []
    for ln, row in zip(lines, [_loads(ln) for ln in lines]):
        if row and (row.get("at") or "") <= cut_at:
            out.append(ln)
    return out


def _loads(ln: str) -> Optional[dict]:
    try:
        row = json.loads(ln)
    except ValueError:
        return None
    return row if isinstance(row, dict) else None


# ---- the registry check (the first step) -------------------------------------

def registry_check(events: list[dict]) -> dict:
    """Whether the registry carries asked and answered times, and from when."""
    def of(kind: str) -> list[dict]:
        return [e for e in events if e.get("ev") == kind]

    def untimed(evs: list[dict]) -> int:
        return sum(1 for e in evs if not e.get("ts"))

    posed, answered, withdrawn = of("posed"), of("answered"), of("withdrawn")
    asked = sorted(e["ts"] for e in posed if e.get("ts"))
    return {
        "posed": len(posed), "posed_without_time": untimed(posed),
        "answered": len(answered), "answered_without_time": untimed(answered),
        "withdrawn": len(withdrawn), "withdrawn_without_time": untimed(withdrawn),
        "answered_with_time_and_keys": sum(
            1 for e in answered if e.get("ts") and e.get("keys")),
        "posed_with_time_and_recommendation": sum(
            1 for e in posed if e.get("ts") and e.get("rec")),
        "legacy_imports": sum(1 for e in posed if e.get("legacy")),
        "earliest_asked": asked[0] if asked else None,
        "latest_asked": asked[-1] if asked else None,
        "reaches_2026_12_21": bool(asked) and asked[0][:10] <= REGISTRY_SINCE,
    }


def directive_items(rows: list[dict]) -> list[dict]:
    """The ledger's directive entries: ``{track, subject, at}``, from ask,
    addendum and chat rows (a chat row holds them since unit R14). An
    entry whose track is not a track is left out (R21)."""
    held = [r for r in rows if r.get("kind") in ("ask", "addendum", "chat")]
    return [{"track": str(d["track"]), "subject": str(d["subject"]),
             "at": r.get("at") or ""}
            for r, d in rc.directive_entries(held)
            if isinstance(d, dict) and d.get("track") and d.get("subject")]


def computable_types(check: dict, rows: list[dict]) -> tuple[list[str], dict[str, str]]:
    """The probe types that can be computed, and for each dropped type the
    reason. A type is dropped for the whole run, not per cut."""
    dropped: dict[str, str] = {}
    untimed = (check["posed_without_time"] + check["answered_without_time"]
               + check["withdrawn_without_time"])
    if not check["posed"]:
        dropped["open questions"] = "the registry holds no question"
    elif untimed:
        dropped["open questions"] = (
            f"{check['posed_without_time']} of {check['posed']} posed, "
            f"{check['answered_without_time']} of {check['answered']} answered "
            f"and {check['withdrawn_without_time']} of {check['withdrawn']} "
            "withdrawn events carry no time, so whether a question was open "
            "at a cut cannot be told")
    if not check["answered_with_time_and_keys"]:
        dropped["decision"] = (
            f"none of the {check['answered']} answered events carries both a "
            "time and option keys")
    if not check["posed_with_time_and_recommendation"]:
        dropped["recommendation"] = (
            f"none of the {check['posed']} posed events carries both a time "
            "and a recommendation")
    jobs = [r for r in rows if r.get("kind") in ("ask", "addendum")]
    if not directive_items(rows):
        dropped["directive"] = (
            f"0 of the {len(jobs)} ask and addendum rows in the ledger hold "
            "a directive")
    return [t for t in PROBE_TYPES if t not in dropped], dropped


# ---- probes ------------------------------------------------------------------

def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _age_days(cut_epoch: float, iso: str) -> Optional[float]:
    t = epoch(iso)
    return None if t is None else (cut_epoch - t) / 86400.0


def _in_band(cut_epoch: float, iso: str, lo: float, hi: float) -> bool:
    age = _age_days(cut_epoch, iso)
    return age is not None and lo <= age < hi


def probes_at(cut: dict, views: list[dict], rows: list[dict],
              types: list[str], seed: int) -> tuple[list[dict], list[dict]]:
    """The probes of one cut, and the (type, age band) pairs with no item.
    ``views`` are the registry's questions as they were at the cut. One
    probe per type and age band; the item is drawn by a generator seeded
    with the seed, the cut's offset, the type and the band, from the
    candidates in a fixed order, so the same inputs give the same probes."""
    probes: list[dict] = []
    missing: list[dict] = []
    views = sorted(views, key=lambda v: int(v["n"]))
    for kind in types:
        for band, lo, hi in AGE_BANDS:
            def within(iso: str) -> bool:
                return _in_band(cut["epoch"], iso, lo, hi)
            rng = random.Random(f"{seed}|{cut['offset']}|{kind}|{band}")
            base = {"probe_id": f"c{cut['cut']}-{_slug(kind)}-{_slug(band)}",
                    "cut": cut["cut"], "cut_offset": cut["offset"],
                    "cut_at": cut["at"], "type": kind, "age_band": band}
            probe = None
            if kind == "open questions":
                nums = [int(v["n"]) for v in views
                        if v.get("state") == "open" and within(v.get("ts") or "")]
                if nums:
                    probe = {**base, "truth": {"numbers": nums}, "question":
                             f"Which registry questions asked {band} before "
                             "the cut were open at the cut?"}
            elif kind == "decision":
                pool = [v for v in views if v.get("state") == "answered"
                        and v.get("answers") and v["answers"][-1].get("keys")
                        and within(v["answers"][-1].get("ts") or "")]
                if pool:
                    v = rng.choice(pool)
                    probe = {**base, "item_at": v["answers"][-1]["ts"],
                             "truth": {"n": int(v["n"]),
                                       "keys": list(v["answers"][-1]["keys"])},
                             "question": "What did the originator answer to "
                                         f"question {v['n']}?"}
            elif kind == "recommendation":
                pool = [v for v in views if v.get("rec")
                        and within(v.get("ts") or "")]
                # an open question is pinned whole at every page size, so a
                # question that is no longer open is drawn when one exists
                pool = [v for v in pool if v.get("state") != "open"] or pool
                if pool:
                    v = rng.choice(pool)
                    probe = {**base, "item_at": v["ts"],
                             "state_at_cut": v.get("state"),
                             "truth": {"n": int(v["n"]), "key": v["rec"]},
                             "question": "Which option did reflect recommend "
                                         f"for question {v['n']}?"}
            elif kind == "directive":
                pool = sorted((d for d in directive_items(rows) if within(d["at"])),
                              key=lambda d: (d["at"], d["track"], d["subject"]))
                if pool:
                    d = rng.choice(pool)
                    probe = {**base, "item_at": d["at"],
                             "truth": {"track": d["track"], "subject": d["subject"],
                                       "day": d["at"][:10]},
                             "question": "Which track got the directive titled "
                                         f"\"{d['subject']}\", and on which day?"}
            if probe is None:
                missing.append({"cut": cut["cut"], "type": kind, "age_band": band})
            else:
                probes.append(probe)
    return probes, missing


# ---- evidence ----------------------------------------------------------------

def record_text(rows: list[dict], views: list[dict]) -> str:
    """The whole record at a cut with no page limit: the text, result and
    reply of every ledger row, uncut, then the block of every question that
    was open. A probe whose evidence is not in this text cannot be covered
    by a page of any size, so it is the ceiling the pages are read against."""
    from agent.lib import questions as Q  # noqa: PLC0415
    parts = [str(r.get(k)) for r in rows for k in ("text", "result", "reply")
             if r.get(k)]
    parts += [Q.render_block(v) for v in sorted(views, key=lambda v: int(v["n"]))
              if v.get("state") == "open"]
    return "\n\n".join(parts)


_OPTION_LINE = re.compile(r"[-*] `[a-z]{1,4}`|[Rr]ecommended: `[a-z]{1,4}`")
# The keys of an index line of Pinned: ``- 124 [kj kl ur; rec kj] ...``.
_INDEX_KEYS = re.compile(r"^(- \d+ )(\[[^\]\n]*\])", re.M)


def _number(n: int) -> str:
    return rf"(?<![\w.:-]){int(n)}(?![\w:-]|\.\d)"


def _key(key: str) -> str:
    k = re.escape(key)
    return rf"`{k}`" if len(key) < 2 else rf"`{k}`|(?<![\w`]){k}(?![\w`])"


def _near(text: str, n: int, patterns: list[str]) -> bool:
    for m in re.finditer(_number(n), text):
        window = text[max(0, m.start() - NEAR_CHARS):m.end() + NEAR_CHARS]
        if all(re.search(p, window) for p in patterns):
            return True
    return False


def evidence(probe: dict, page: str) -> dict:
    """Whether the probe's evidence text is on the page, as ``{covered,
    ...}``. The tests are of text only:

    - open questions: every number of the truth has its block head
      ``**N. `` on the page, or is in the page's Pinned section as an
      index line or a number of the Also open line (R15);
    - decision: the number N and every answer key (in backticks, or as a
      whole word when it has two letters or more) within NEAR_CHARS
      characters of each other, not counting a question block's own option
      list and recommendation line, or the keys of an index line of
      Pinned, which name every key;
    - recommendation: a block head ``**N. `` followed, before the next
      block head, by a line that says recommend and holds the key in
      backticks; or the number N within NEAR_CHARS of such words; or
      Pinned's index line of N, which ends its keys with ``; rec KEY]``;
    - directive: the subject, with the track's name within NEAR_CHARS.
    """
    truth = probe["truth"]
    kind = probe["type"]
    if kind == "open questions":
        from agent.dashboard import voice_ask_page  # noqa: PLC0415
        listed = voice_ask_page.pinned_question_numbers(page)
        found = [n for n in truth["numbers"]
                 if int(n) in listed or re.search(rf"\*\*{int(n)}\. ", page)]
        return {"covered": len(found) == len(truth["numbers"]),
                "found": len(found), "of": len(truth["numbers"])}
    if kind == "decision":
        text = _OPTION_LINE.sub(lambda m: " " * len(m.group()), page)
        text = _INDEX_KEYS.sub(lambda m: m.group(1) + " " * len(m.group(2)), text)
        return {"covered": _near(text, truth["n"], [_key(k) for k in truth["keys"]])}
    if kind == "recommendation":
        said = rf"[Rr]ecommend[^\n]{{0,80}}`{re.escape(truth['key'])}`"
        for m in re.finditer(rf"\*\*{int(truth['n'])}\. ", page):
            block = page[m.end():m.end() + BLOCK_CHARS]
            nxt = re.search(r"\*\*\d+\. ", block)
            if re.search(said, block[:nxt.start()] if nxt else block):
                return {"covered": True}
        if re.search(rf"^- {int(truth['n'])} \[[^\]\n]*; rec "
                     rf"{re.escape(truth['key'])}\]", page, re.M):
            return {"covered": True}
        return {"covered": _near(page, truth["n"], [said])}
    if kind == "directive":
        subject, track = truth["subject"], truth["track"]
        start = page.find(subject)
        while start >= 0:
            window = page[max(0, start - NEAR_CHARS):
                          start + len(subject) + NEAR_CHARS]
            if re.search(rf"(?<![\w-]){re.escape(track)}(?![\w-])", window):
                return {"covered": True}
            start = page.find(subject, start + 1)
        return {"covered": False}
    raise BenchmarkError(f"unknown probe type {kind!r}")


def evidence_in_page(probe: dict, page: str) -> bool:
    return bool(evidence(probe, page)["covered"])


# @scry.entry
# id: code.voice-ask-lean~7555e8b9
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:lean-ask", "lean-ask", "topic:voice-asks", "voice-asks", "topic:ask-page", "ask-page", "scope:dashboard", "dashboard", "lean-ask-start", "L1"]
# summary: >
#   Builds the lean start of a voice ask (unit L1 of design lean-ask-start): a preamble, the page's
#   Pinned section, one line for each recent exchange (6,000 characters) and the newest 16,000
#   characters of the current call's spoken lines, then (end of page). Written by code, no model.
#   build(rows, current_call, now) is pure over its inputs and the voice log; snapshot reads the live
#   ledger and voice log; lean_invariants returns the rules a start breaks. Unit L3 wired
#   treatment T2 of the weblab voice-ask-page (voice_page._run_job calls checked_start). The
#   preamble carries the same Already-answered and Ask-only-what's-open reply rules as the full
#   page, tightened to fit PREAMBLE_CHARS. Also: lean start, lean fork, T2,
#   recent exchanges index, call transcript, snapshot_checked, running asks, voice_ask_lean,
#   preamble reply rules, already-answered rule, three-outcome reply, ask only what's open.
# rationale: >
#   A new ask's fork spends about half of its cost on the whole ask page; this is the smaller start
#   the originator asked to have benchmarked (question 152).
# applies: changing the lean ask start, wiring T2, building a lean start for a past moment in a benchmark, debugging an ask fallback to the page
# seeded_questions:
#   - "What does the lean start of a voice ask hold?"
#   - "voice_ask_lean build snapshot lean_invariants"
#   - "Where are the lean start's size limits?"
#   - "Does the lean start hold the already-answered reply rule?"
#   - "lean preamble reply rules already-answered ask only what's open"
# implements:
#   - "design.lean-ask-start~eae35911"
# depends_on:
#   - "design.lean-ask-start~eae35911"
# @scry.entry.end
"""The lean start of a new voice ask (design lean-ask-start, "What the lean
start holds"): a short preamble, Pinned, an index of recent exchanges and the
newest part of the current call, written by code from the ask ledger, the
question registry and the voice log.

For a benchmark of a past moment, REFLECT_VOICE_LOG_DIR,
REFLECT_ASK_LEDGER_FILE and REFLECT_ASK_QUESTIONS_ROOT point the reads at
copies."""
from __future__ import annotations

import json
import logging
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from agent.dashboard import ask_search, call_summary, voice_ask_page, voice_ask_pins
from agent.dashboard import running_context as rc
from agent.dashboard import voice_ledger
from agent.lib.root import resolve_project_root

PREAMBLE_CHARS = 3_500
PINNED_CHARS = voice_ask_page.PINNED_LIMIT_TOKENS * 4     # R15's limit
EXCHANGES_CHARS = 6_000
TRANSCRIPT_CHARS = 16_000
TOTAL_CHARS = 58_000          # more only by what Pinned is over PINNED_CHARS
OVERSEER_CUT = 1_500          # a longer Overseer line keeps its start
ORIGINATOR_MAX = 4_000        # a longer originator line keeps both ends
ORIGINATOR_HEAD = 1_000
ORIGINATOR_TAIL = 3_000

PINNED_HEADING = voice_ask_page.PINNED_HEADING
EXCHANGES_HEADING = "## Recent exchanges"
TRANSCRIPT_HEADING = "## Call transcript"
NO_CALL = "No voice call in the 30 minutes before this ask."

# Word for word from the design, "1. The preamble". The voice log rule of
# the page follows it, then the two reply rules (Already-answered and
# Ask-only-what's-open) shared with the full page.
PREAMBLE = """\
This is the start of a voice ask. It is a lean start: it holds the open items (Pinned), one line for each recent exchange, and the newest part of the current voice call. It does not hold earlier asks, their results or the reflect chat. Their exact words are in the ask ledger.

**Search before you answer from something that is not here.** Before you say that something cannot be found, and before you ask the originator what they mean:

- An exchange that "Recent exchanges" lists by its id: `reflect ask search --id ID`
- A topic, a name or a phrase: `reflect ask search WORD [WORD ...] --max-chars 8000`
  Add `--since 3d` or a date to narrow it. Put a phrase in quotes.
- A numbered question that Pinned shows as one line: `reflect question show N`
- Something said aloud earlier than the transcript below: the voice log rule that follows.

**Before you send a directive,** read "Recent exchanges" and search the ledger for its subject. An earlier ask may have sent it already. If one has, say so and send an addition, not a second copy.

Do not say that something was never discussed until the search has come back with no match. Then say which words you searched.

"""

_log = logging.getLogger(__name__)


@dataclass
class Inputs:
    """What one start was built from, so its checks read the same."""
    rows: list[dict]
    current_call: Optional[str]
    now: float
    call: list[dict]                          # the current call's spoken lines
    running: list[dict] = field(default_factory=list)   # unfinished asks
    job_id: str = ""                          # the ask being started


def _inputs(rows: Optional[list[dict]] = None, current_call: Optional[str] = None,
            now: Optional[float] = None, running: Optional[list[dict]] = None,
            job_id: str = "", call: Optional[list[dict]] = None) -> Inputs:
    now = time.time() if now is None else now
    if rows is None:
        rows = voice_ledger.read_rows(ask_search.ledger_path())
    return Inputs(rows, current_call, now,
                  call_summary.call_lines(now) if call is None else call,
                  list(running or []), job_id)


def running_asks(jobs: dict, job_id: str = "") -> list[dict]:
    """The asks of a job store (``voice_page.jobs_snapshot()``) that have
    not finished, less the ask ``job_id`` that is starting: each
    ``{ask_id, at, text, directives}``. An unfinished addendum counts for
    its ask."""
    starting = str((jobs.get(job_id) or {}).get("parent") or job_id)
    out: dict[str, dict] = {}
    for jid, job in jobs.items():
        root = str(job.get("parent") or jid)
        if (rc._finished(job.get("status") or "") or root == starting
                or job.get("answer_questions")):
            continue
        first = jobs.get(root) or job
        out[root] = {"ask_id": root,
                     "at": first.get("started_at") or first.get("at") or "",
                     "text": first.get("text") or "",
                     "directives": list(first.get("directives") or [])}
    return list(out.values())


# ---- the four sections -------------------------------------------------------

def _preamble() -> str:
    # The two reply rules follow the voice-log rule, the same text the full
    # page carries (voice_ask_page), so a lean-start fork (weblab
    # voice-ask-page T2) and the reflect chat answer a claim the same way.
    # They are tightened to fit PREAMBLE_CHARS; see their definitions.
    return (PREAMBLE + voice_ask_page.voice_log_rule() + "\n\n"
            + voice_ask_page.ALREADY_ANSWERED_RULE + "\n\n"
            + voice_ask_page.ASK_ONLY_OPEN_RULE + "\n\n")


def _pinned_section(inp: Inputs) -> str:
    """The page's Pinned section for the same rows and moment."""
    pinned = voice_ask_pins.section(
        voice_ledger.fold(inp.rows), inp.now, inp.current_call,
        state_dir=voice_ask_page.page_file().parent,
        limit_chars=PINNED_CHARS - len(PINNED_HEADING) - 4)
    return "\n".join([PINNED_HEADING, "", pinned.strip() or "(nothing is pinned)",
                      ""]) + "\n"


def _section(heading: str, head: str, lines: list[str]) -> str:
    return f"{heading}\n\n{head}\n\n" + "".join(x + "\n" for x in lines) + "\n"


def _filled(heading: str, newest_first, head, limit: int) -> str:
    """The section with as many of the newest lines as fit ``limit``
    characters, printed oldest first. ``head(n)`` is the head line when n
    lines are shown. No line past the first that does not fit is read."""
    shown: list[str] = []
    used = 0
    for line in newest_first:
        used += len(line) + 1
        if len(_section(heading, head(len(shown) + 1), [])) + used > limit:
            break
        shown.append(line)
    return _section(heading, head(len(shown)), shown[::-1])


def _exchanges(inp: Inputs) -> list[dict]:
    """The exchanges up to the moment, oldest first, with the running asks
    the ledger does not hold yet."""
    upto = rc._iso(inp.now)
    unfinished = {r["ask_id"]: r for r in inp.running if r.get("ask_id")}
    found = [e for e in rc.exchanges(inp.rows)
             if e["at"] <= upto and e["id"] != inp.job_id
             and not e.get("hidden")]
    cut = voice_ledger.cleared_at(inp.rows)
    known = {e["id"] for e in found}
    for ask_id, r in unfinished.items():
        at = r.get("at") or ""
        if ask_id not in known and ask_id != inp.job_id and cut < at <= upto:
            found.append({"id": ask_id, "at": at, "kind": "ask", "row": r,
                          "finished": False})
    found.sort(key=lambda e: (e["at"], e["id"]))
    return found


def _index_line(ex: dict, unfinished: set[str]) -> str:
    """The page's bridge line, what the exchange sent, and whether it runs."""
    row = ex["row"]
    parts = [row, *(row.get("addenda") or [])]
    line = rc._bridge_line(ex)
    sent = [t.replace("\n", " ") for t in rc._directive_texts(parts)]
    if sent:
        line += " | sent: " + "; ".join(sent)
    if (ex["id"] in unfinished
            or not all(rc._finished(p.get("status") or "") for p in parts)):
        line += " (running)"
    return line


def _exchanges_section(inp: Inputs) -> str:
    found = _exchanges(inp)
    if not found:
        return _section(EXCHANGES_HEADING, "(no earlier exchanges)", [])

    def head(n: int) -> str:
        since = found[len(found) - n]["at"] if n else found[-1]["at"]
        return (f"Recent exchanges: the newest {n} of {len(found)}, from {since}. "
                "Each is whole in the ask ledger under its id.")

    unfinished = {r.get("ask_id") for r in inp.running}
    newest_first = (_index_line(e, unfinished) for e in reversed(found))
    return _filled(EXCHANGES_HEADING, newest_first, head, EXCHANGES_CHARS)


def transcript_line(spoken: dict) -> str:
    """``HH:MM:SSZ originator: <text>`` on one line, a long one cut."""
    text = " ".join(spoken["text"].splitlines())
    if spoken["who"] == "Overseer":
        if len(text) > OVERSEER_CUT:
            text = (f"{text[:OVERSEER_CUT]} [cut, "
                    f"{len(text) - OVERSEER_CUT} characters]")
    elif len(text) > ORIGINATOR_MAX:
        gone = len(text) - ORIGINATOR_HEAD - ORIGINATOR_TAIL
        text = (f"{text[:ORIGINATOR_HEAD]} [middle cut, {gone} characters] "
                f"{text[-ORIGINATOR_TAIL:]}")
    return f"{call_summary._clock(spoken['ms'], True)} {spoken['who']}: {text}"


def _transcript_section(call: list[dict], limit: int = TRANSCRIPT_CHARS) -> str:
    if not call:
        return _section(TRANSCRIPT_HEADING, NO_CALL, [])
    began = rc._iso(call[0]["ms"] / 1000.0)
    to = call_summary._clock(call[-1]["ms"], True)

    def head(n: int) -> str:
        since = call_summary._clock(call[len(call) - n if n else -1]["ms"], True)
        rest = len(call) - n
        tail = (f"{rest} earlier lines of this call are not shown; the voice "
                "log rule above finds them." if rest else
                "This is the whole call so far.")
        return (f"Call transcript: the newest {n} spoken lines of the call that "
                f"began {began}, from {since} to {to}. {tail}")

    newest_first = (transcript_line(x) for x in reversed(call))
    return _filled(TRANSCRIPT_HEADING, newest_first, head, limit)


def _text(inp: Inputs) -> str:
    return (_preamble() + _pinned_section(inp) + _exchanges_section(inp)
            + _transcript_section(inp.call) + voice_ask_page.END_OF_PAGE + "\n")


# ---- the public functions ----------------------------------------------------

def sections(rows: list[dict], current_call: Optional[str], now: float,
             running: Optional[list[dict]] = None, job_id: str = "",
             call: Optional[list[dict]] = None,
             transcript_limits: tuple[int, ...] = (TRANSCRIPT_CHARS,)) -> dict:
    """The four sections of the start ``build`` joins, apart: ``preamble``,
    ``pinned``, ``exchanges`` and ``transcript``, the last as one text for
    each of ``transcript_limits``. ``call`` are the current call's spoken
    lines when the caller has read them (the benchmark, from a frozen copy
    of the voice log)."""
    inp = _inputs(rows, current_call, now, running, job_id, call)
    return {"preamble": _preamble(), "pinned": _pinned_section(inp),
            "exchanges": _exchanges_section(inp),
            "transcript": {n: _transcript_section(inp.call, n)
                           for n in transcript_limits}}

def build(rows: Optional[list[dict]] = None, current_call: Optional[str] = None,
          now: Optional[float] = None, running: Optional[list[dict]] = None,
          job_id: str = "") -> str:
    """The lean start for the ledger ``rows`` at ``now`` (both default to
    the live ones). ``current_call`` is the /voice session id of the call
    that reads it, as for the page. ``running`` are the unfinished asks
    (``running_asks``), which the ledger does not hold yet; ``job_id`` is
    the ask being started, which is not listed. The registry and the voice
    log are read from their files."""
    return _text(_inputs(rows, current_call, now, running, job_id))


def snapshot(current_call: Optional[str] = None,
             jobs: Optional[dict] = None, job_id: str = "") -> str:
    """The lean start as it is now, from the live ledger and voice log.
    ``jobs`` is the job store of the process that runs asks, for the asks
    still running."""
    return build(None, current_call, None,
                 running_asks(jobs or {}, job_id), job_id)


def snapshot_checked(current_call: Optional[str] = None,
                     jobs: Optional[dict] = None,
                     job_id: str = "") -> tuple[str, list[dict]]:
    """``snapshot`` and the rules it breaks, both from one read, so a line
    spoken while the start is built does not fail a check."""
    inp = _inputs(None, current_call, None, running_asks(jobs or {}, job_id),
                  job_id)
    text = _text(inp)
    return text, lean_invariants(text, inp)


def lean_invariants(text: str, inputs: Optional[Inputs] = None,
                    **built_from) -> list[dict]:
    """The rules a lean start breaks, each ``{"rule": 1..5, "item": text}``;
    empty when it passes. Pass what it was built from (``build``'s
    arguments, or ``inputs``); without them the live files are read now.

    1. it ends with the sentinel line;
    2. Pinned is ``voice_ask_pins.section`` for the same rows and moment;
    3. preamble, exchanges and transcript are within their limits, Pinned
       is within PINNED_CHARS or lists every registry question as a bare
       number, and the whole is within TOTAL_CHARS plus what Pinned is over;
    4. the transcript's last line is the newest spoken line, or it says
       there is no current call;
    5. every line of Recent exchanges carries an id the ledger holds (or
       the id of a running ask)."""
    inp = inputs or _inputs(**built_from)
    broken: list[dict] = []

    def fail(rule: int, item: str) -> None:
        broken.append({"rule": rule, "item": item})

    body = text or ""
    end = f"\n{voice_ask_page.END_OF_PAGE}\n"
    if not body.endswith(end):
        fail(1, f"the start does not end with the line {voice_ask_page.END_OF_PAGE}")
    else:
        body = body[:-len(end) + 1]
    # Split from the end: Pinned can quote anything, the later sections cannot.
    third = body.rfind(f"\n{TRANSCRIPT_HEADING}\n")
    third = len(body) if third < 0 else third + 1
    second = body.rfind(f"\n{EXCHANGES_HEADING}\n", 0, third)
    second = third if second < 0 else second + 1
    first = body.find(f"\n{PINNED_HEADING}\n")
    first = second if first < 0 or first + 1 > second else first + 1
    preamble, pinned = body[:first], body[first:second]
    exchanges, transcript = body[second:third], body[third:]

    if pinned != _pinned_section(inp):
        fail(2, "Pinned is not the page's Pinned for the same rows and moment")

    for name, part, limit in (("preamble", preamble, PREAMBLE_CHARS),
                              ("Recent exchanges", exchanges, EXCHANGES_CHARS),
                              ("Call transcript", transcript, TRANSCRIPT_CHARS)):
        if len(part) > limit:
            fail(3, f"{name} is {len(part)} characters, over {limit}")
    if len(pinned) > PINNED_CHARS:
        forms = voice_ask_pins.question_forms(pinned)
        if any(form != "bare" for _n, form in forms):
            fail(3, f"Pinned is {len(pinned)} characters, over {PINNED_CHARS}, "
                    "with a registry question not a bare number")
    allowed = TOTAL_CHARS + max(0, len(pinned) - PINNED_CHARS)
    if len(body) > allowed:
        fail(3, f"the start is {len(body)} characters, over {allowed}")

    said = [x for x in transcript.splitlines() if x.strip()]
    if inp.call:
        if not said or said[-1] != transcript_line(inp.call[-1]):
            fail(4, "the transcript does not end with the newest spoken line")
    elif NO_CALL not in said:
        fail(4, "there is no current call and the transcript does not say so")

    ids = {e["id"] for e in rc.exchanges(inp.rows)}
    ids |= {r.get("ask_id") for r in inp.running}
    for line in exchanges.splitlines():
        if line.startswith("- ") and line.split(" ", 2)[1] not in ids:
            fail(5, f"an exchange line has no id the ledger holds: {line[:80]}")
    return broken


# ── Starting an ask from the lean start (treatment T2, unit L3) ──────────

FALLBACK_NAME = "ask-lean-fallback.jsonl"
FALLBACK_ALERT_AT = 3
FALLBACK_WINDOW_S = 3600


def fallback_file() -> Path:
    """Where lean starts that fell back to the page are recorded.
    REFLECT_ASK_LEAN_FALLBACK_FILE overrides it (tests)."""
    override = os.environ.get("REFLECT_ASK_LEAN_FALLBACK_FILE")
    if override:
        return Path(override)
    live = resolve_project_root() / "agent" / "runtime" / "state" / FALLBACK_NAME
    try:
        from agent.dashboard import voice_state  # noqa: PLC0415
        return voice_state.path(live)
    except Exception:  # noqa: BLE001
        return live


def checked_start(current_call: Optional[str], jobs: Optional[dict],
                  job_id: str) -> Optional[str]:
    """The lean start for a new ask, or None when it cannot be built or
    breaks an invariant: the ask then starts from the page, and the reason
    is recorded."""
    try:
        text, broken = snapshot_checked(current_call, jobs, job_id)
    except Exception as exc:  # noqa: BLE001 - the ask must still be answered
        reason = f"{type(exc).__name__}: {exc}"
    else:
        if not broken:
            return text
        reason = "invariants: " + "; ".join(
            f"rule {b['rule']}: {b['item']}" for b in broken)
    try:
        note_fallback(job_id, reason)
    except Exception:  # noqa: BLE001 - the record never breaks an ask
        _log.warning("voice_ask_lean: fallback of %s not recorded", job_id,
                     exc_info=True)
    return None


def note_fallback(job_id: str, reason: str,
                  now: Optional[float] = None) -> None:
    """Append one fallback line. The third within an hour sends the
    originator one message; later ones in that hour send none. The
    treatment stays on."""
    now = time.time() if now is None else now
    path = fallback_file()
    recent = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        lines = []
    for line in lines:
        try:
            row = json.loads(line)
            if now - float(row["ts"]) < FALLBACK_WINDOW_S:
                recent.append(row)
        except (ValueError, KeyError, TypeError):
            continue
    alert = (len(recent) + 1 >= FALLBACK_ALERT_AT
             and not any(r.get("alerted") for r in recent))
    row = {"ts": now,
           "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)),
           "ask_id": job_id, "reason": reason[:500],
           **({"alerted": True} if alert else {})}
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row) + "\n")
    if alert:
        _tell_originator(len(recent) + 1, reason)


def _tell_originator(count: int, reason: str) -> None:
    from agent.cli.ops.track import send_to_track  # noqa: PLC0415
    body = (f"{count} voice asks in the last hour could not start from the "
            "lean start and started from the page instead. They were all "
            "answered. The treatment stays on.\n\nLatest reason: "
            f"{reason[:300]}\n\nThe record is "
            "`agent/runtime/state/ask-lean-fallback.jsonl`.")
    res = send_to_track(
        "originator", body,
        tracks_dir=resolve_project_root() / "agent" / "runtime" / "tracks",
        sender="reflect-worker", kind="report",
        subject=f"Lean ask start fell back to the page {count} times in an hour",
        summary=(f"{count} voice asks in the last hour started from the page "
                 "because the lean start could not be built. Each was "
                 "answered. No action is needed unless it keeps happening."),
        question=False)
    if not res.get("ok"):
        _log.warning("voice_ask_lean: fallback notice not sent: %s",
                     res.get("message"))

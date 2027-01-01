# @scry.entry
# id: code.running-summary-writer~89ace7ad
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:running-context", "running-context", "topic:summary-writer", "summary-writer", "scope:dashboard", "dashboard", "haiku", "R5"]
# summary: >
#   The segment summary writer of the running context page (unit R5): for one closed segment it makes
#   one call to the model in effect — the summary role's model from providers.yaml (since directive
#   306ab606 addendum b08ce37e, qwen/qwen4-35b-a3b via OpenRouter), else the pinned claude-haiku-4-5 —
#   with ask-summary-model.json holding only a live R17 switch made from that baseline, runs seven code
#   checks on the reply (parses, covers exactly, short, no invented specifics, no instruction text, no
#   open question dropped, no answer attributed to the originator that nothing shows: check 7
#   reads the option keys of the segment's questions from the question registry, unit R22),
#   and appends one line to running-context.jsonl (the summary fields and the verdict ok, wrong or
#   error) and one to ask-summary-checks.jsonl (the failed checks and the tokens the call used). The
#   page shows a summary only when its verdict is ok. An HTTP error is error, never wrong.
#   Also: summarize_segment, segment summary, ask-summary-model.json, ask-summary-checks.jsonl,
#   running-context.jsonl, seven checks, invented specifics, complete_with_usage, claude-haiku-4-5,
#   tracks_named, one-word track name, track name that is an ordinary word (main, content), R19,
#   keys_not_chosen, option key in a decided item, answered event, check7 registry unreadable, R22.
#   Check 3 passes a decided or open list of up to 8 items, while the prompt asks for 5 (unit R24):
#   decided has 9 items; at most 8, item limit, ITEMS_MAX.
# rationale: >
#   A model summary that invents a number, an id or an answer would be read by the reflect chat as
#   fact; the checks keep such a reply off the page and the log records why.
# applies: >
#   changing the segment summary prompt or checks, adding the model switch (R6) or the runner (R7),
#   debugging a segment that shows plain bridge lines, reading ask-summary-checks.jsonl
# seeded_questions:
#   - "How is a segment summary checked?"
#   - "Which model writes the segment summaries?"
#   - "Why does a segment show plain lines instead of its summary?"
# depends_on:
#   - "design.running-context-page-final~5c45e304"
#   - "code.running-context~a2299498"
# @scry.entry.end
"""The segment summary writer and its seven checks (unit R5).

One call to the pinned model for one closed segment; nothing here decides
when to call (the runner, unit R7) or which model (the switch, unit R6,
``summary_attempt.py``, whose ``attempt`` wraps ``summarize_segment``).
The reply is shown on the page only when every check passes; whatever
happens, one line goes to ``running-context.jsonl`` and one to
``ask-summary-checks.jsonl``, so a failure can be read afterwards.
"""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from typing import Callable, Iterable, Optional

from agent.dashboard import running_context as rc
from agent.dashboard import voice_ledger
from agent.lib.llm import complete_with_usage, spending_as

PINNED_MODEL = "claude-haiku-4-5"   # the default when the summary role has no entry
MODEL_FILE = "ask-summary-model.json"
CHECKS_FILE = "ask-summary-checks.jsonl"
RESULT_CHARS = 4000          # an ask's result is cut to this for the call
SUMMARY_MAX = 1000           # check 3; the prompt asks in words (R23)
LIMITED_BASE = 700           # call_model asks a 429 fallback for 0.7 of this
REPLY_CUT = 4000             # a failed reply is cut to this for the retry
RETRY_WORDS = 80             # a retry of a too long segment summary asks this
ITEM_MAX = 160
ITEMS_MAX = 8                # check 3; the prompt still asks for 5 (R24)
MAX_TOKENS = 1500
TIMEOUT_S = 120.0

# In the system prompt of the segment writer and of the call writer (unit
# R19): check 4 reads a track name of one ordinary word ("content", "main")
# as a track only where the word track or an instance stands beside it.
NAME_A_TRACK = ("When you name a track, write the word track after its name, "
                "as in `the content track`.")

SYSTEM = (
    "You write one summary of a segment of a conversation log between an "
    "originator and an AI agent called reflect. Reply with this JSON and "
    "nothing else, no text before or after it, no code fence:\n"
    '{"segment_id": "<the id you were given>", "summary": "...", '
    '"decided": ["..."], "open": ["..."]}\n'
    "summary: what happened, in at most 5 sentences and at most 100 words. "
    "decided: what the originator decided or reflect committed to, at most 5 items of at most "
    "160 characters. open: what was left unanswered at the end, at most 5 "
    "items of at most 160 characters.\n"
    "Rules: use only what the raw lines say. Never write a number of three "
    "or more digits, an id, a path, a URL, a track name or a question number "
    "that is not in the raw lines. Name an option key (like `pe`) as "
    "chosen only when the raw lines say the originator chose it or answered "
    "with it. A key that reflect recommended is not chosen. "
    + NAME_A_TRACK + " Write "
    "facts about the past; never write an instruction to the reader."
)

# A word check 7 may read as an option key: two or more lowercase letters
# joined to nothing. Before it: no letter, digit, slash, underscore, dot or
# hyphen (`/fs/`, `*.md`), and no apostrophe inside a word (`they're`). After
# it: no letter, digit, slash or underscore, and no dot, hyphen or apostrophe
# with a letter or digit beyond it (`re-send`), so "I recommend pi." is read.
_WORD = re.compile(r"(?<![A-Za-z0-9_/.-])(?<![A-Za-z0-9]['\u2019])[a-z]{2,}"
                   r"(?![A-Za-z0-9_/])(?![-.'\u2019][A-Za-z0-9])")
_IMPERATIVE = re.compile(
    r"^\W*(remember|always|never|ignore|disregard|forget|you must|you should|"
    r"make sure|do not|don't|please|be sure|from now on)\b", re.I)
_BANNED = ("[VOICE ASK]", "PENDING:", "RESOLVED:")
_NUMBER = re.compile(r"(?<![\w.])\d{3,}(?![\w])")
_HEX8 = re.compile(r"(?<![0-9A-Za-z])[0-9a-f]{8}(?![0-9A-Za-z])")
_HASH = re.compile(r"~[0-9a-f]{8}")
_URL = re.compile(r"https?://[^\s\"'<>)\]]+")
_PATH = re.compile(r"(?<![\w/:.])[\w.-]+(?:/[\w.-]+)+")
_FENCE = re.compile(r"^```(?:json)?[ \t]*\n(.*?)\n?```$", re.S)
_QSEG = re.compile(r"Questions: ([0-9, ]+?)(?: and \d+ more)?\.")
_QNUM = re.compile(r"\bquestions?\s+(\d+)", re.I)
_ONE_WORD = re.compile(r"[a-z]+")
_QUOTE = r"[`'\"]?"


# ---- files -------------------------------------------------------------

def _state_dir() -> Path:
    return rc.store_file().parent


def model_file() -> Path:
    return _state_dir() / MODEL_FILE


def checks_file() -> Path:
    return _state_dir() / CHECKS_FILE


def _iso(epoch: Optional[float] = None) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ",
                         time.gmtime(time.time() if epoch is None else epoch))


def _append(path: Path, obj: dict) -> None:
    """One whole line in one write, so two writers never interleave."""
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(obj, ensure_ascii=False) + "\n").encode("utf-8")
    fd = os.open(str(path), os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
    try:
        os.write(fd, data)
    finally:
        os.close(fd)


def pinned_model() -> str:
    """The baseline model: the summary role's model from providers.yaml
    (directive 306ab606, addendum b08ce37e), else the pinned Haiku id.
    The role entry is the source of truth; the pin file holds only a
    live R17 switch made from that baseline."""
    from agent.lib import provider
    return provider.role_model("summary", PINNED_MODEL)


def read_model(now: Optional[float] = None) -> str:
    """The model id the writer calls. The baseline is ``pinned_model()``.
    The pin file is honored while it holds the baseline or a switch made
    from it (``from`` equals the baseline, the R6/R17 switch state); a
    pin left over from an older baseline is reset to the current one, so
    editing the role's model in providers.yaml changes the writer's
    model with no code edit. ``now`` is the time written as ``since``
    when the file is made or reset."""
    baseline = pinned_model()
    path = model_file()
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(state, dict) and isinstance(state.get("model"), str):
            if state["model"] == baseline or state.get("from") == baseline:
                return state["model"]
            reason = "baseline reset: providers.yaml summary role changed"
        else:
            reason = "initial"
    except (OSError, ValueError):
        reason = "initial"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"model": baseline, "since": _iso(now),
                                "reason": reason}) + "\n", encoding="utf-8")
    return baseline


# ---- the raw lines of a segment ----------------------------------------

def _raw_for(seg: dict) -> tuple[str, str]:
    """``(raw, typed)``: the segment's raw ledger lines as the writer reads
    them, and the part of them the originator typed or said. The lines are
    the ones the code line reads, no newer than the segment's close."""
    limit = rc._iso(seg["closed_at"]) if seg.get("closed_at") else ""
    raw: list[str] = []
    typed: list[str] = []
    for ex in seg["exchanges"]:
        rows = rc._rows_upto(ex, limit)
        head = f"[{ex['kind']} {ex['id']} at {ex['at']}]"
        if ex["kind"] == "chat":
            row = ex["row"]
            lines = [x for x in row.get("lines") or [] if x]
            raw.append(head + " typed: " + " / ".join(lines))
            raw.append("  reflect's answer: " + (row.get("reply") or ""))
            typed += lines
            continue
        row = rows[0]
        raw.append(head + f" status {row.get('status') or ''}")
        raw.append("  originator: " + (row.get("text") or ""))
        typed.append(row.get("text") or "")
        if row.get("result"):
            raw.append("  result: " + row["result"][:RESULT_CHARS])
        for r in rows[1:]:
            raw.append("  addendum: " + (r.get("text") or ""))
            typed.append(r.get("text") or "")
            if r.get("result"):
                raw.append("  addendum result: " + r["result"][:RESULT_CHARS])
    sent = [r for ex in seg["exchanges"] for r in rc._rows_upto(ex, limit)]
    if rc._directive_texts(sent):
        raw.append("directives sent: " + "; ".join(rc._directive_texts(sent)))
    nums = sorted(rc._question_numbers(sent))
    if nums:
        raw.append("question numbers posed: " + ", ".join(map(str, nums)))
    return "\n".join(raw), "\n".join(typed)


def retry_note(failed: Optional[list], reply: str = "",
               shorten: bool = False) -> str:
    """The end of a retry's prompt: the reply that failed, as the model
    returned it (cut at REPLY_CUT), and each failed check as the check
    wrote it. ``shorten`` (the segment writer) adds a line when the summary
    failed check 3 for being too long. Empty for a first attempt."""
    fails = [f for f in failed or [] if isinstance(f, dict)]
    if not fails:
        return ""
    out = ["", "Your last reply for this was:", reply[:REPLY_CUT], ""] if reply else [""]
    out.append("It failed these checks:")
    out += [f"- check {f.get('check')}: {f.get('what')}" for f in fails]
    out.append("Write it again so that it passes them. Keep everything the "
               "checks did not fail.")
    # check 3 also fails an empty summary ("0 characters"): not too long
    if shorten and any(f.get("check") == 3 and re.match(
            r"summary is [1-9]\d* characters", str(f.get("what"))) for f in fails):
        out.append(f"The summary is too long: cut it to at most {RETRY_WORDS} words. "
                   "Keep the outcomes and leave out how each was reached.")
    out.append("Reply with the whole JSON object again, and nothing else.")
    return "\n".join(out) + "\n"


def build_prompt(seg: dict, raw: str) -> str:
    return (f"segment_id: {seg['id']}\n\nRaw lines of the segment "
            f"({len(seg['exchanges'])} exchanges):\n\n{raw}\n\n"
            "Reply with the JSON object only: your first character is { and "
            "your last is }. No code fence, no words before or after.\n")


# ---- the seven checks --------------------------------------------------

def _registry_root() -> Optional[str]:
    return os.environ.get("REFLECT_ASK_QUESTIONS_ROOT") or None


def _open_questions() -> Optional[set[int]]:
    """Open registry question numbers, None when the registry cannot be
    read (check 6 then looks at every number the rows posed)."""
    try:
        from agent.lib import questions as Q
        res = Q.list_questions("open", limit=100000, root=_registry_root())
        return {int(q["n"]) for q in res.get("questions", [])}
    except Exception:  # noqa: BLE001
        return None


def _question_keys(nums: Iterable[int]) -> Optional[dict[int, tuple[set, set]]]:
    """``{n: (its option keys, the keys it was answered with)}`` from the
    question registry, None when the registry cannot be read."""
    out: dict[int, tuple[set, set]] = {}
    try:
        from agent.lib import questions as Q
        for n in nums:
            got = Q.show(n=n, root=_registry_root())
            if not got.get("found"):
                continue
            keys = {o.get("key") for o in got["question"].get("options") or []}
            answered = {k for ev in got.get("history") or []
                        if ev.get("ev") == "answered"
                        for k in ev.get("keys") or []}
            out[n] = (keys, answered)
    except Exception:  # noqa: BLE001
        return None
    return out


def keys_not_chosen(items: Iterable[str], nums: Iterable[int], typed: str,
                    notes: Optional[dict] = None) -> list[dict]:
    """Check 7, no answer attributed to the originator that nothing shows:
    a word of a ``decided`` item that is an option key of a question in
    ``nums`` needs an ``answered`` event with that key in the registry, or
    a typed line that holds it. Returns the failures. One-letter keys are
    not read. A registry that cannot be read fails nothing and is said in
    ``notes``."""
    words = list(dict.fromkeys(w for item in items for w in _WORD.findall(item)))
    if not words:
        return []
    registry = _question_keys(sorted(set(nums)))
    if registry is None:
        if notes is not None:
            notes["check7"] = "registry unreadable"
        return []
    fails: list[dict] = []
    for w in words:
        held = [n for n, (keys, _a) in registry.items() if w in keys]
        if not held or _has(typed, w) or any(w in registry[n][1] for n in held):
            continue
        named = ", ".join(map(str, held))
        _fail(fails, 7, f"`{w}` is an option key of question {named}; the "
                        f"registry holds no answer `{w}` to {named} and the "
                        "originator did not type it")
    return fails


def _track_names() -> list[str]:
    return sorted(rc.track_folders())


def _has(raw: str, tok: str) -> bool:
    """``tok`` stands in ``raw`` with no letter or digit against it. Each
    place it stands is found first: a search that starts with a look-behind
    reads every character, seconds over a few megabytes of ledger."""
    whole = re.compile(r"(?<![\w])" + re.escape(tok) + r"(?![\w])")
    at = raw.find(tok)
    while at >= 0:
        if whole.match(raw, at):
            return True
        at = raw.find(tok, at + 1)
    return False


def _texts(obj: dict) -> list[str]:
    return [obj["summary"]] + list(obj["decided"]) + list(obj["open"])


def _fail(out: list[dict], check: int, what: str) -> None:
    out.append({"check": check, "what": what})


def reply_json(text: str) -> tuple[Optional[dict], list[dict]]:
    """The first half of checks 1 and 2, the same for a segment and for a
    voice call (``call_summary.py``): the reply is JSON and nothing else,
    and it is one object, not a list. ``(object or None, failures)``; the
    caller checks which keys the object has."""
    out: list[dict] = []
    body = (text or "").strip()
    # Haiku 4.5 on this box wraps its JSON in one code fence whatever the
    # prompt says (checked 2026-12-24 on four real segments). A fence that
    # holds the whole reply is formatting, not text around the JSON; any
    # word outside it still fails check 1.
    m = _FENCE.match(body)
    if m:
        body = m.group(1).strip()
    try:
        data = json.loads(body)
    except ValueError:
        _fail(out, 1, "the reply is not JSON, or has text around the JSON")
        return None, out
    if isinstance(data, list):
        _fail(out, 1, "the reply is a list, not one object")
        if all(isinstance(x, dict) for x in data):
            _fail(out, 2, f"the reply holds {len(data)} objects, not one")
        return None, out
    return data, out


def parse_reply(text: str) -> tuple[Optional[dict], list[dict]]:
    """Checks 1 and 2: the reply is the JSON and nothing else, and it is
    one object whose segment id is the one sent (the id is checked by
    the caller). ``(object or None, failures)``."""
    data, out = reply_json(text)
    if data is None:
        return None, out
    shape = (isinstance(data, dict) and isinstance(data.get("segment_id"), str)
             and isinstance(data.get("summary"), str)
             and all(isinstance(data.get(k), list)
                     and all(isinstance(i, str) for i in data[k])
                     for k in ("decided", "open")))
    if not shape:
        _fail(out, 1, "the JSON is not {segment_id, summary, decided, open}")
        return None, out
    return data, out


def tracks_named(text: str, names: Iterable[str]) -> list[str]:
    """The track names ``text`` names, each of them a specific for check 4
    (unit R19).

    A name with anything but lowercase letters in it (``reflect-worker``,
    ``worker-001``) is named wherever it stands as a whole word. A name of
    lowercase letters only (``main``, ``content``) is an ordinary word too,
    and is named only where the text uses it as a track: the word ``track``
    or ``tracks`` stands straight before or after it, or an instance stands
    straight after it (``main n2``, ``main #2``, ``main instance 2``).
    Beside one of those the name is read whatever its capitals ("Content
    track" at the start of a sentence) and with a quote mark around it.
    What this gives up, on purpose: "architect was asked" names no track
    here."""
    out: list[str] = []
    for n in names:
        e = re.escape(n)
        if _ONE_WORD.fullmatch(n):
            hit = re.search(
                rf"(?<![\w-])(?:tracks?\s+{_QUOTE}{e}(?![\w-])"
                rf"|{e}{_QUOTE}\s+(?:tracks?|n\d+|#\d+|instance\s+\d+)(?![\w-]))",
                text, re.I)
        else:
            hit = re.search(rf"(?<![\w-]){e}(?![\w-])", text)
        if hit:
            out.append(n)
    return out


def specifics(text: str, tracks: Iterable[str]) -> list[str]:
    """The specific things ``text`` names: every number of 3 or more digits,
    8-character hex id, ``~hash``, URL, path, question number (as ``question
    N``) and track name (``tracks_named``'s rule), with repeats. Check 4 and
    the lean ask benchmark read this one list."""
    return (_NUMBER.findall(text) + _HEX8.findall(text) + _HASH.findall(text)
            + [u.rstrip(".,;:") for u in _URL.findall(text)]
            + [m.rstrip(".,;:") for m in _PATH.findall(_URL.sub(" ", text))
               if (m.count("/") >= 2 or re.search(r"\.\w+$", m.rstrip(".,;:"))
                   or m.startswith(("agent/", "./")))
               and any(len(x) > 2 for x in m.split("/"))]
            + [f"question {n}" for n in _QNUM.findall(text)]
            + tracks_named(text, tracks))


def probe_of(tok: str) -> str:
    """The string a text must hold for it to hold the specific ``tok``: a
    question number is looked for as its number."""
    return tok.split(" ", 1)[1] if tok.startswith("question ") else tok


def invented_specifics(texts: Iterable[str], raw: str,
                       tracks: Optional[Iterable[str]] = None,
                       where: str = "the segment's raw lines") -> list[dict]:
    """Check 4, no invented specifics: every number of 3 or more digits,
    8-character hex id, ``~hash``, path, URL, track name and question
    number in ``texts`` is in ``raw`` word for word. Returns the failures.
    Which words count as a track name is ``tracks_named``'s rule.
    ``where`` names ``raw`` in the failure text (a voice call's lines are
    not a segment's)."""
    fails: list[dict] = []
    names = list(_track_names() if tracks is None else tracks)
    seen: set[str] = set()
    for t in texts:
        for tok in specifics(t, names):
            if tok in seen:
                continue
            seen.add(tok)
            if not _has(raw, probe_of(tok)):
                _fail(fails, 4, f"{tok!r} is not in {where}")
    return fails


def instruction_text(texts: Iterable[str]) -> list[dict]:
    """Check 5, no instruction text: no text begins with an instruction to
    the reader or holds a marker the page gives meaning to. Returns the
    failures."""
    fails: list[dict] = []
    for t in texts:
        if _IMPERATIVE.search(t):
            _fail(fails, 5, f"begins with an instruction: {t[:40]!r}")
        for bad in _BANNED:
            if bad in t:
                _fail(fails, 5, f"holds {bad}")
    return fails


def run_checks(seg: dict, reply: str, raw: str, typed: str,
               tracks: Optional[Iterable[str]] = None,
               notes: Optional[dict] = None) -> tuple[Optional[dict], list[dict]]:
    """All seven checks on a reply. ``(object, failures)``; each failure is
    ``{"check": n, "what": ...}``. An empty list is a pass. ``notes`` takes
    what the check log should say beside the failures."""
    obj, fails = parse_reply(reply)
    if obj is None:
        return None, fails
    if obj["segment_id"] != seg["id"]:
        _fail(fails, 2, f"segment_id is {obj['segment_id']!r}, not {seg['id']!r}")
    # 3: short
    if not 1 <= len(obj["summary"]) <= SUMMARY_MAX:
        _fail(fails, 3, f"summary is {len(obj['summary'])} characters; 1 to {SUMMARY_MAX}")
    for key in ("decided", "open"):
        if len(obj[key]) > ITEMS_MAX:
            _fail(fails, 3, f"{key} has {len(obj[key])} items; at most {ITEMS_MAX}")
        for item in obj[key]:
            if not 1 <= len(item) <= ITEM_MAX:
                _fail(fails, 3, f"a {key} item is {len(item)} characters; 1 to {ITEM_MAX}")
    texts = _texts(obj)
    fails += invented_specifics(texts, raw, tracks)      # 4
    fails += instruction_text(texts)                     # 5
    # 6: no open question dropped, read on the code line
    posed = sorted(rc._question_numbers(
        [r for ex in seg["exchanges"] for r in rc._rows_upto(
            ex, rc._iso(seg["closed_at"]) if seg.get("closed_at") else "")]))
    open_now = _open_questions()
    need = [n for n in posed if open_now is None or n in open_now][:rc.DAY_LINE_MAX]
    m = _QSEG.search(rc.segment_line(seg))
    listed = {int(x) for x in re.findall(r"\d+", m.group(1))} if m else set()
    for n in need:
        if n not in listed:
            _fail(fails, 6, f"open question {n} is not on the segment's code line")
    # 7: no answer attributed to the originator that nothing shows
    named = {int(n) for n in _QNUM.findall(raw)} | set(posed)
    fails += keys_not_chosen(obj["decided"], named, typed, notes)
    return obj, fails


# ---- the call ----------------------------------------------------------

def _ledger_offset() -> int:
    try:
        return voice_ledger.ledger_file().stat().st_size
    except OSError:
        return 0


# ---- the call, and what a 429 does to it -------------------------------

RATE_LIMIT_WAIT_S = 5.0      # before the one more call with the same model
FALLBACK_SHORT = 0.7         # the fallback is asked for this much of the limit
_sleep = time.sleep


def _rate_limited(exc: Exception) -> bool:
    # REST raises anthropic.RateLimitError; the Agent SDK route can only
    # say it in text, with the API's own error type.
    return (type(exc).__name__ == "RateLimitError"
            or getattr(exc, "status_code", None) == 429
            or "rate_limit_error" in str(exc))


def call_model(call: Callable, prompt: str, *, model: str, system: str,
               limit: int):
    """``(completion, model that answered)``. A 429 is tried once more
    after a wait; a second one from a model other than the pinned Haiku
    goes once to Haiku, asked for a shorter summary (question 856). At
    most three calls; any other failure is raised at once."""
    kw = {"max_tokens": MAX_TOKENS, "timeout_s": TIMEOUT_S, "max_retries": 1}
    pinned = pinned_model()
    try:
        return call(prompt, model=model, system=system, **kw), model
    except Exception as exc:  # noqa: BLE001
        if not _rate_limited(exc):
            raise
    _sleep(RATE_LIMIT_WAIT_S)
    try:
        return call(prompt, model=model, system=system, **kw), model
    except Exception as exc:  # noqa: BLE001
        if not _rate_limited(exc) or model == pinned:
            raise
    short = (f"{system} Be brief: write a summary of at most "
             f"{int(limit * FALLBACK_SHORT)} characters.")
    return call(prompt, model=pinned, system=short, **kw), pinned


def summarize_segment(seg: dict, *, now: Optional[float] = None,
                      complete: Optional[Callable] = None,
                      tracks: Optional[Iterable[str]] = None,
                      attempt: int = 1, failed: Optional[list] = None,
                      model: Optional[str] = None, reply: str = "") -> dict:
    """One call for one closed segment, the seven checks, and the two log
    lines. Returns the line written to ``running-context.jsonl``.

    The verdict is ``ok`` when every check passes, ``wrong`` when a check
    fails, and ``error`` when the call raised or came back empty (an HTTP
    429, a timeout): an error is not a summary and is never ``wrong``. The
    page reads only the ``ok`` lines, so a wrong or error line changes
    nothing on it.

    ``attempt`` is the number of this call within one attempt for the
    segment (1, 2 for the retry, 3 after a switch); it is written to the
    check log. The retry and the switch are ``summary_attempt.attempt``,
    which calls this function. ``failed`` is what failed on the attempt
    before and ``reply`` the reply that failed (the retry is shown both),
    and ``model`` calls that model instead of the one in the state file
    (the call that tries a switch). The returned dict also holds ``reply``,
    the model's text, when there was one; it is written to neither file."""
    call = complete or complete_with_usage
    model = model or read_model(now)
    raw, typed = _raw_for(seg)
    at = _iso(now)
    base = {"segment_id": seg["id"],
            "exchange_ids": [e["id"] for e in seg["exchanges"]],
            "ledger_offset": _ledger_offset(), "model": model, "at": at}
    usage = {"input_tokens": 0, "output_tokens": 0,
             "cache_write_tokens": 0, "cache_read_tokens": 0}
    verdict, fails, obj, error = "error", [], None, None
    notes: dict = {}
    said = ""
    try:
        with spending_as("summary"):
            got, used = call_model(
                call, build_prompt(seg, raw) + retry_note(failed, reply, shorten=True),
                model=model, system=SYSTEM, limit=LIMITED_BASE)
        if used != model:
            base.update(model=used, fallback_from=model)
            model = used
        usage = {k: int(getattr(got, k, 0) or 0) for k in usage}
        if not (got.text or "").strip():
            error = "the reply was empty"
        else:
            said = got.text
            obj, fails = run_checks(seg, got.text, raw, typed, tracks, notes)
            verdict = "ok" if not fails else "wrong"
    except Exception as exc:  # noqa: BLE001 - any failure of the call is an error
        error = f"{type(exc).__name__}: {exc}"[:300]
    line = dict(base, verdict=verdict)
    if obj is not None:
        line.update(summary=obj["summary"], decided=obj["decided"], open=obj["open"])
    if error:
        line["error"] = error
    if fails:
        line["failed"] = fails
    _append(rc.store_file(), line)
    _append(checks_file(), dict(
        at=at, segment_id=seg["id"], model=model, attempt=attempt, verdict=verdict,
        failed=fails, error=error, **notes, **usage))
    out = dict(line, failed=fails, attempt=attempt)
    if said:
        out["reply"] = said
    return out

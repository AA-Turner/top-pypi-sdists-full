# @scry.entry
# id: code.question-lint~edab9e41
# kind: code
# status: active
# weight: 0.7
# tags: ["scope:lib", "lib", "topic:question-registry", "question-registry",
#        "topic:question-lint", "question-lint", "unregistered_question",
#        "adoption", "B7"]
# summary: >
#   The question lint (unit B7 of the question registry): finds question
#   blocks in the Entry 0010 / Entry 0024 shape (a line ending in ? and
#   lettered option lines) in a text and checks each against the registry:
#   the number exists, is open, and its keys equal the options shown. It is
#   used by `reflect question lint <file>`, by the send-time check that
#   gives a message to the originator the warning `unregistered_question`
#   (or refuses it when the switch is on), by the ask-result processor that
#   marks a PENDING block `not_registered`, and by the daily weekly-rate
#   log that `reflect doctor` shows. The switch is the env var
#   REFLECT_QUESTION_LINT (warn, refuse, off) or the one-word file
#   agent/runtime/state/question-lint-mode; it ships as warn. Also:
#   unregistered_question, question lint, lint question blocks, unregistered
#   question warning, refuse unregistered question, question-lint-mode,
#   weekly share of unregistered questions, question-lint-weekly.jsonl,
#   flag_pins, not_registered, keys_differ, no_number, not_open. It also
#   holds the three checks mint refuses on: an order of sending for a plan
#   (sequencing); a context that cannot stand alone (bare_context,
#   no_context, MIN_CONTEXT_WORDS 8, --no-context-needed); and a mock,
#   gallery, variation, draft, screenshot, prototype, page, preview, docs,
#   design, report, file, video, image, scry id or URL with no link in the
#   context (missing_link, no_link, --no-link-needed).
# rationale: >
#   Nothing forces an agent to call `reflect question mint`; the registry
#   only removes number and letter collisions if questions pass through
#   it. The lint puts one check at each place a question leaves the system
#   (design.question-registry~9b310be9 section 9), warn-only first so its
#   false-positive rate can be measured before any refusal.
# applies: >
#   changing what counts as a question block, switching the send check to
#   refusal, reading the weekly unregistered share, adding another place
#   that checks questions
# seeded_questions:
#   - "How do I turn the unregistered_question warning into a refusal?"
#   - "What counts as a question block for the lint?"
#   - "Where is the weekly share of unregistered questions logged?"
#   - "reflect question lint"
#   - "Which words make question mint require a link?"
#   - "What context does question mint refuse as too short?"
# implements:
#   - "design.question-registry~9b310be9"
# depends_on:
#   - "code.questions-registry-lib~ac049a52"
# @scry.entry.end
"""Question lint: do the question blocks in a text come from the registry."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

from agent.lib import questions as Q

MODES = ("warn", "refuse", "off")
CHECKED_KINDS = ("report", "request")
LOOKBACK_LINES = 30
WINDOW_DAYS = 7
MESSAGE = ("a question block has no valid registry number. Mint it with "
           "`reflect question mint` and paste the returned numbers and "
           "option keys into the message, then send again.")

_FENCE = re.compile(r"^\s*(```|~~~)")
_OPT_TICK = re.compile(
    r"^\s*(?:[-*+]\s+|\d+[.)]\s+)?`([a-z]{1,4})`\s*[-—:.)]?\s*\S")
_OPT_PAREN = re.compile(
    r"^\s*(?:[-*+]\s+)?(?:\*\*)?\(?([a-z]{1,4})\)?(?:\*\*)?[).:](?:\*\*)?\s+\S")
_OPT_BOLD = re.compile(
    r"^\s*(?:[-*+]\s+)?\*\*\(?([a-z]{1,4})[).:]?\*\*\s*\S")
_OPT_PAREN_LEAD = re.compile(
    r"^\s*(?:[-*+]\s+)?\(([a-z]{1,4})\)\s+\S")
_LEAD_MD = re.compile(r"^[\s#>*_`-]+")
_TRAIL_MD = re.compile(r"[\s*_`]+$")
_NUM = re.compile(r"^(?:question\s+|q\s*)?#?(\d+)\s*(?:[.):—-]|$|\s)",
                  re.IGNORECASE)
_NUM_LABEL = re.compile(r"^\W*(?:question|q)\s*#?(\d+)\W*$", re.IGNORECASE)


# A question that names one of these is about something the reader has
# to open, so its context carries a link. A feature word such as "page"
# or "preview" is in the list on purpose: q1169 asked about a "docs page"
# and its preview and was recorded with no link. A question about a
# feature links the page it is about, or says why it has no link.
_FILE_WORD = re.compile(
    r"\b(?:(?:mock(?:-?up)?|gallery|galleries|variation|draft|screenshot|"
    r"prototype|page|homepage|doc|docs|document|design|report|file|video|"
    r"image)s?|preview(?:s|ed)?)\b", re.IGNORECASE)
_LINK = re.compile(r"https?://[^\s)\]>]", re.IGNORECASE)
_URL = re.compile(r"https?://[^\s)\]>]+", re.IGNORECASE)
_SCRY_ID = re.compile(
    r"\b(?:audit|code|deliverable|design|goal|internal|lesson|milestone|"
    r"opinion|pattern|report|research|spec|task|wake)\."
    r"[a-z0-9][a-z0-9-]*~[0-9a-f]{8}\b")
# The fewest words, links aside, a context needs to be read on its own.
MIN_CONTEXT_WORDS = 8
_WORD = re.compile(r"[^\W_][\w'’.-]*")
_LINK_LABEL = re.compile(r"\blinks?\s*(?:in the reply)?\s*:", re.IGNORECASE)


def bare_context(question: str, context: str) -> str | None:
    """Why ``context`` cannot stand alone beside ``question``, or None
    when it may be minted. The check is on its size and on repeating the
    question; code cannot judge whether the words explain enough."""
    text = _LINK_LABEL.sub(" ", _URL.sub(" ", context or ""))
    words = _WORD.findall(text)
    if not (context or "").strip():
        return "it is empty"
    if not words:
        return "it holds only links"
    if Q._squash(text) == Q._squash(question):
        return "it only repeats the question"
    if len(words) < MIN_CONTEXT_WORDS:
        return (f"it has {len(words)} words besides links, under "
                f"{MIN_CONTEXT_WORDS}")
    return None


def bare_context_message(why: str, question: str) -> str:
    return (f"This question's context cannot stand alone ({why}): "
            f"{question[:80]!r}. The reader sees only the question, its "
            "context and its options. Say in --context what is being "
            "decided, what happens on each answer and why it is asked, with "
            "a link to what it is about (MCP: context; with --followup: "
            "--body, or body in --from). If the question needs no context, "
            "pass --no-context-needed \"<why>\" (MCP: no_context_needed).")


def missing_link(question: str, context: str,
                 options: Iterable[str]) -> str | None:
    """The word, scry id or URL that names something to open in a question
    whose context holds no link, or None when the question may be minted."""
    if _LINK.search(context or ""):
        return None
    texts = [t or "" for t in (question, context, *options)]
    for rx in (_SCRY_ID, _URL, _FILE_WORD):
        for text in texts:
            m = rx.search(text)
            if m:
                return m.group(0).lower()
    return None


def missing_link_message(word: str, question: str, *, root=None) -> str:
    from agent.lib.dashboard_url import dashboard_url  # noqa: PLC0415
    base = dashboard_url(root)
    return (f"This question names {word!r} but its context has no link: "
            f"{question[:80]!r}. Add the dashboard link ({base}/scry/<id>, or "
            f"{base}/fs/<path>) to --context (MCP: context; action-item "
            "create: --link). If nothing exists to link, pass "
            "--no-link-needed \"<why>\" (MCP: no_link_needed).")


def _blank_fences(lines: list[str]) -> list[str]:
    out, inside = [], False
    for ln in lines:
        if _FENCE.match(ln):
            inside = not inside
            out.append("")
        else:
            out.append("" if inside else ln)
    return out


def _option_key(line: str) -> str | None:
    for rx in (_OPT_TICK, _OPT_BOLD, _OPT_PAREN_LEAD, _OPT_PAREN):
        m = rx.match(line)
        if m and Q.is_key(m.group(1)):
            return m.group(1)
    return None


def _question_text(line: str) -> str | None:
    s = _TRAIL_MD.sub("", _LEAD_MD.sub("", line))
    return s if s.endswith("?") else None


def _number_of(text: str) -> int | None:
    m = _NUM.match(_LEAD_MD.sub("", text))
    return int(m.group(1)) if m and len(m.group(1)) <= 9 else None


def _groups(lines: list[str]) -> list[tuple[int, int, list[str]]]:
    """Runs of option lines: (first line index, last, keys)."""
    out, i, n = [], 0, len(lines)
    while i < n:
        k = _option_key(lines[i])
        if k is None:
            i += 1
            continue
        keys, last, j = [k], i, i + 1
        while j < n:
            ln = lines[j]
            k2 = _option_key(ln)
            if k2 is not None:
                keys.append(k2)
                last = j
            elif ln.strip() == "":
                nxt = j + 1
                while nxt < n and lines[nxt].strip() == "":
                    nxt += 1
                if not (nxt < n and nxt - j <= 2 and _option_key(lines[nxt])):
                    break
            elif not ln[:1].isspace():
                break
            j += 1
        if len(set(keys)) >= 2:
            out.append((i, last, keys))
        i = last + 1
    return out


def _line_number(lines: list[str], i: int) -> int | None:
    """The question number line ``i`` carries, or the label line above it."""
    n = _number_of(lines[i])
    if n is None and i > 0:
        m = _NUM_LABEL.match(lines[i - 1])
        n = int(m.group(1)) if m else None
    return n


def find_blocks(text: str, *, skip_fences: bool = True) -> list[dict]:
    """Question blocks: ``{line, question, n, keys}``. A block is a line
    ending in ``?`` with a run of at least two lettered options after it."""
    lines = (text or "").splitlines()
    if skip_fences:
        lines = _blank_fences(lines)
    blocks, floor = [], 0
    for first, last, keys in _groups(lines):
        qi = None
        for i in range(first - 1, max(floor, first - LOOKBACK_LINES) - 1, -1):
            if _question_text(lines[i]) is not None:
                qi = i
                break
        floor = last + 1
        if qi is None:
            continue
        n = _line_number(lines, qi)
        blocks.append({"line": qi + 1, "question": _question_text(lines[qi]),
                       "n": n, "keys": keys})
    return blocks


def _violation(code: str, b: dict, message: str) -> dict:
    return {"code": code, "n": b["n"], "line": b["line"],
            "question": b["question"][:120], "message": message}


def lint(text: str, *, root=None, skip_fences: bool = True) -> dict:
    """Check every question block in ``text`` against the registry.
    Returns ``{blocks, violations, ok}``. A violation is one of
    ``no_number``, ``unknown_number``, ``not_open``, ``keys_differ``."""
    found = find_blocks(text, skip_fences=skip_fences)
    bad: list[dict] = []
    for b in found:
        if b["n"] is None:
            bad.append(_violation("no_number", b, "no number"))
            continue
        try:
            got = Q.show(b["n"], root=root)
        except Exception:  # noqa: BLE001 - an unreadable registry is not a finding
            continue
        if not got.get("found"):
            bad.append(_violation("unknown_number", b,
                                  f"question {b['n']} is not in the registry"))
            continue
        view = got["question"]
        if view["state"] != "open":
            bad.append(_violation("not_open", b, f"question {b['n']} is "
                                  f"{view['state']}, not open"))
        elif set(b["keys"]) != set(view["keys"]):
            bad.append(_violation(
                "keys_differ", b,
                f"question {b['n']} has keys {', '.join(view['keys'])} in "
                f"the registry; the block shows {', '.join(b['keys'])}"))
    return {"blocks": len(found), "violations": bad, "ok": not bad}


def describe(v: dict) -> str:
    who = f"question {v['n']}" if v["n"] is not None else "no number"
    return f"line {v['line']}: {who}: {v['message']} ({v['question']!r})"


# --------------------------------------------------------------------
# An order of sending for a plan (plan design section 10, unit P9)
# --------------------------------------------------------------------
SEQUENCING_MESSAGE = ("A plan with written dependencies is sent whole. "
                      "Offer accept or revise.")
_STAGE = ("To see one unit before the rest start, add a gate unit that the "
          "later units are blocked by.")
_UNIT = r"[A-Z]{1,3}[0-9]{1,3}"
# A plain phrase also turns up in sentences about something else, so it
# counts only in a question line or an option. A phrase that names the act
# of sending counts in the context too.
_PLAIN_ORDER = re.compile(
    r"\bone at a time\b|\bone by one\b|\bfirst,? then\b|\bafter each\b",
    re.IGNORECASE)
_SEND_ORDER = re.compile(
    r"\bas each(?: one)? (?:lands|is accepted)\b"
    r"|\bsend " + _UNIT + r" first\b", re.IGNORECASE)
_PLAN_ID = re.compile(r"\bdesign\.[a-z0-9][a-z0-9.-]*~[0-9a-f]{8}\b")
_SENDS = re.compile(r"(?:send|dispatch|accept|start|queue|build)s?",
                    re.IGNORECASE)
_WORD = re.compile(r"(?:[^\W_]|['\u2019-])+")
_REACH = 4  # words after a sending word within which a unit id is its object
_RANGE = re.compile(r"\b([A-Z]{1,3})(\d{1,3})\s*(?:to|through|-|\u2013)\s*"
                    r"\1(\d{1,3})\b")


def _load_plan(plan_id: str, root):
    from agent.lib import plan as P  # noqa: PLC0415
    try:
        path = P.resolve_design(plan_id, root)
        return None if path is None else P.parse_plan(path)
    except Exception:  # noqa: BLE001 - an unreadable plan: no unit checks
        return None


def _units_named(text: str) -> set[str]:
    named = set(re.findall(r"\b" + _UNIT + r"\b", text))
    for letters, a, b in _RANGE.findall(text):
        named |= {f"{letters}{n}" for n in range(int(a), int(b) + 1)}
    return named


def _sends_some(option: str, whole: set[str]) -> bool:
    """Whether an option sends part of a plan whose units are ``whole``: a
    sending word is followed closely by a unit id, the option names some
    units but not all, and no sending word says it sends all of them."""
    words = _WORD.findall(option)
    at = [i for i, w in enumerate(words) if _SENDS.fullmatch(w)]
    for i in at:
        after = [w.lower() for w in words[i + 1:i + 3]]
        if after[:1] in (["all"], ["every"]) or after == ["the", "whole"]:
            return False
    some = _units_named(option) & whole
    if not some or some == whole:
        return False
    return any(set(re.findall(r"\b" + _UNIT + r"\b", w)) & whole
               for i in at for w in words[i + 1:i + 1 + _REACH])


def sequencing(question: str, context: str, options: list[str],
               refs: list | None = None, *, around: str = "",
               root=None) -> dict | None:
    """Whether a question offers an order of sending: a phrase such as
    "as each lands" anywhere in it, a plain one such as "one at a time"
    in the question or an option, or an option that sends only some units
    of a declared plan (``_sends_some``). A plan is declared by a ``plan``
    ref, or by its design id in the text when its block has a
    ``blocked_by``.
    ``around`` is the message the question sits in: a plan linked there
    (shared context above the question) counts as linked.
    Returns ``{declared, plan, why}``, or None when nothing is offered."""
    asked = " ".join([question or "", *options])
    said = " ".join([asked, context or ""])
    named = [str(r["id"]) for r in refs or []
             if isinstance(r, dict) and r.get("kind") == "plan" and r.get("id")]
    linked = [p for p in dict.fromkeys(_PLAN_ID.findall(f"{said} {around}"))
              if p not in named]
    phrase = _SEND_ORDER.search(said) or _PLAIN_ORDER.search(asked)
    if not (named or linked):
        return ({"declared": False, "plan": None,
                 "why": f'It says "{phrase.group(0)}".'} if phrase else None)
    root = Q.main_root(root)
    plans = {p: _load_plan(p, root) for p in named + linked}
    declared = named + [p for p in linked if plans[p] is not None
                        and any(u.blocked_by for u in plans[p].units)]
    why = f'It says "{phrase.group(0)}".' if phrase else None
    for pid in declared if why is None else []:
        plan = plans[pid]
        if plan is None:
            continue
        whole = {u.id for u in plan.units if u.track and not u.dropped}
        for opt in options:
            if _sends_some(opt, whole):
                why = f"The option {opt!r} sends only part of {pid}."
                break
        if why:
            break
    if why is None:
        return None
    return {"declared": bool(declared),
            "plan": declared[0] if declared else None,
            "why": f"{why} {_STAGE}" if declared else why}


def _run_options(lines: list[str], first: int, last: int
                 ) -> tuple[list[str], int]:
    """The options of the run ``first``..``last``, each with its wrapped
    lines joined to it, and the index of the run's last line."""
    options: list[str] = []
    end = first
    for i in range(first, len(lines)):
        ln = lines[i]
        if _option_key(ln) is not None and i <= last:
            options.append(ln.strip())
        elif ln.strip() and ln[:1].isspace():
            options[-1] += " " + ln.strip()
        elif i > last:
            break
        else:
            continue
        end = i
    return options, end


def _run_question(lines: list[str], floor: int, first: int
                  ) -> tuple[int | None, int | None]:
    """(line index, number) of the question line of the run that starts at
    ``first``: the nearest line from ``floor`` on that ends in ``?`` and
    carries a number, else the nearest that ends in ``?``."""
    plain = None
    for i in range(first - 1, floor - 1, -1):
        if _question_text(lines[i]) is None:
            continue
        n = _line_number(lines, i)
        if n is not None:
            return i, n
        if plain is None:
            plain = i
    return plain, None


def _posted_accept(view: dict, options: list[str]) -> bool:
    """Whether a run is the posted block of a plan's accept question, which
    code wrote and whose context quotes unit titles."""
    if not any(isinstance(r, dict) and r.get("kind") == "plan"
               and r.get("accept") for r in view.get("refs") or []):
        return False
    shown = [" ".join(o.split()) for o in options]
    labels = [" ".join(str(o.get("label") or "").split())
              for o in view.get("options") or []]
    return bool(labels) and all(any(lb in o for o in shown) for lb in labels)


def sequencing_blocks(text: str, *, root=None) -> list[dict]:
    """``sequencing`` for every run of options in a message, however far
    above it the question is or with none, as violations:
    ``plan_sequencing`` for a declared plan (refused whatever the mode),
    ``sequencing_phrase`` otherwise."""
    out = []
    raw = (text or "").splitlines()
    lines = _blank_fences(raw)
    floor = 0
    for first, last, keys in _groups(lines):
        options, end = _run_options(lines, first, last)
        qi, n = _run_question(lines, floor, first)
        floor = end + 1
        view: dict = {}
        if n is not None:
            try:
                view = Q.show(n, root=root).get("question") or {}
            except Exception:  # noqa: BLE001
                pass
        if _posted_accept(view, options):
            continue
        question = "" if qi is None else _question_text(lines[qi])
        context = "\n".join(options if qi is None else raw[qi:end + 1])
        said = sequencing(question, context, options, view.get("refs") or [],
                          around=text, root=root)
        if said:
            b = {"n": n, "line": (first if qi is None else qi) + 1,
                 "question": question or options[0], "keys": keys}
            out.append(_violation(
                "plan_sequencing" if said["declared"] else "sequencing_phrase",
                b, said["why"]))
    return out


# --------------------------------------------------------------------
# The switch and the send check
# --------------------------------------------------------------------
def state_dir(root) -> Path:
    return Path(root) / "agent" / "runtime" / "state"


def mode(tracks_dir=None) -> str:
    """warn (default), refuse or off: the env var REFLECT_QUESTION_LINT,
    else the one word in agent/runtime/state/question-lint-mode."""
    v = os.environ.get("REFLECT_QUESTION_LINT", "").strip().lower()
    if v not in MODES and tracks_dir is not None:
        try:
            v = (Path(tracks_dir).parent / "state" / "question-lint-mode"
                 ).read_text().strip().lower()
        except OSError:
            v = ""
    return v if v in MODES else "warn"


def check_send(to: str, kind: str, body: str, tracks_dir=None) -> dict | None:
    """The send-time check: None when nothing is wrong or the check does
    not apply; else ``{mode, violations}``. Never raises."""
    if to != "originator" or kind not in CHECKED_KINDS:
        return None
    root = os.environ.get("REFLECT_ASK_QUESTIONS_ROOT") or None
    try:
        order = sequencing_blocks(body, root=root)
    except Exception:  # noqa: BLE001
        order = []
    declared = [v for v in order if v["code"] == "plan_sequencing"]
    if declared:
        # Refused whatever the switch says (plan design section 10).
        return {"mode": "refuse", "violations": declared}
    m = mode(tracks_dir)
    if m == "off":
        return None
    try:
        res = lint(body, root=root)
    except Exception:  # noqa: BLE001
        return None
    violations = res["violations"] + order
    if not violations:
        return None
    return {"mode": m, "violations": violations}


def send_issue(found: dict) -> dict:
    detail = "; ".join(describe(v) for v in found["violations"][:5])
    if found["violations"][0]["code"] == "plan_sequencing":
        return {"code": "plan_sequencing", "field": "message",
                "message": f"{SEQUENCING_MESSAGE} Found: {detail}"}
    return {"code": "unregistered_question", "field": "message",
            "message": f"{MESSAGE} Found: {detail}"}


def flag_pins(pins: list[dict], *, root=None) -> list[dict]:
    """Mark the PENDING question blocks of an ask result that the registry
    does not hold: ``not_registered`` and ``not_registered_why``. Only the
    data flag; the ask page decides how to show it. Never raises."""
    for p in pins or []:
        try:
            if (p.get("head") or "").lower().startswith("directive to"):
                continue
            if p.get("kind") == "RESOLVED":
                continue
            res = lint(f"{p.get('head') or ''}\n{p.get('body') or ''}",
                       root=root, skip_fences=False)
            if res["violations"]:
                p["not_registered"] = True
                p["not_registered_why"] = [v["code"]
                                           for v in res["violations"]]
        except Exception:  # noqa: BLE001
            continue
    return pins


# --------------------------------------------------------------------
# The weekly rate
# --------------------------------------------------------------------
_TS = re.compile(r"^(\d{4}-\d\d-\d\d)T(\d\d)-(\d\d)-(\d\d)Z")
_FM_AT = re.compile(r"^at:\s*['\"]?(\S+?)['\"]?\s*$", re.MULTILINE)
_FM_KIND = re.compile(r"^kind:\s*['\"]?([\w-]+)", re.MULTILINE)


def _parse_ts(s: str) -> datetime | None:
    m = _TS.match(s or "")
    if not m:
        return None
    try:
        return datetime.strptime(f"{m.group(1)}T{m.group(2)}-{m.group(3)}-"
                                 f"{m.group(4)}", "%Y-%m-%dT%H-%M-%S"
                                 ).replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def _now(now) -> datetime:
    if now is None:
        return datetime.now(timezone.utc)
    if isinstance(now, datetime):
        return now
    return _parse_ts(now) or datetime.now(timezone.utc)


def _inbox_files(root) -> Iterable[Path]:
    box = Path(root) / "agent" / "runtime" / "tracks" / "originator" / "inbox"
    for d in (box, box / ".consumed"):
        if d.is_dir():
            yield from sorted(d.glob("*.md"))


def weekly_rate(*, root=None, now=None) -> dict:
    """Of the report and request messages to the originator in the last 7
    days: how many held a question block, and how many held a block with no
    valid registry number. ``share`` is unregistered / messages."""
    root = Q.main_root(root)
    end = _now(now)
    start = end - timedelta(days=WINDOW_DAYS)
    total = with_block = bad = 0
    for f in _inbox_files(root):
        stamp = _parse_ts(f.name)
        if stamp is not None and stamp < start:
            continue
        try:
            text = f.read_text(errors="replace")
        except OSError:
            continue
        head = text[:2000]
        at = _FM_AT.search(head)
        at_dt = stamp or (_parse_ts(at.group(1)) if at else None)
        if at_dt is None or not (start <= at_dt <= end):
            continue
        k = _FM_KIND.search(head)
        if not k or k.group(1) not in CHECKED_KINDS:
            continue
        total += 1
        res = lint(text, root=root)
        if res["blocks"]:
            with_block += 1
        if res["violations"]:
            bad += 1
    return {"window_days": WINDOW_DAYS, "messages": total,
            "with_block": with_block, "unregistered": bad,
            "share": round(bad / total, 4) if total else 0.0,
            "share_of_blocks": round(bad / with_block, 4) if with_block
            else 0.0}


def weekly_log_path(root) -> Path:
    return state_dir(root) / "question-lint-weekly.jsonl"


def latest_weekly(*, root=None) -> dict | None:
    p = weekly_log_path(Q.main_root(root))
    try:
        lines = [ln for ln in p.read_text().splitlines() if ln.strip()]
        return json.loads(lines[-1]) if lines else None
    except (OSError, ValueError):
        return None


def log_weekly(*, root=None, now=None) -> dict | None:
    """Append today's weekly rate to the log, once per UTC day. Returns the
    line written, or None when today's line is already there."""
    root = Q.main_root(root)
    end = _now(now)
    day = end.strftime("%Y-%m-%d")
    last = latest_weekly(root=root)
    if last and last.get("day") == day:
        return None
    line = {"day": day, "at": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
            **weekly_rate(root=root, now=end)}
    p = weekly_log_path(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a") as fh:
        fh.write(json.dumps(line, sort_keys=True) + "\n")
    return line


def start_daily(root) -> bool:
    """The dispatcher's daily step: start one detached run of
    ``log_weekly`` when today's line is missing. Never raises."""
    try:
        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        last = latest_weekly(root=root)
        if last and last.get("day") == day:
            return False
        subprocess.Popen(
            [sys.executable, "-m", "agent.lib.question_lint", "--log-weekly",
             "--root", str(root)], cwd=str(root), start_new_session=True,
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL)
        return True
    except Exception:  # noqa: BLE001
        return False


# --------------------------------------------------------------------
# reflect doctor
# --------------------------------------------------------------------
def doctor_rows(*, root=None) -> list[dict]:
    """Doctor rows: the registry log's health and the weekly share."""
    rows: list[dict] = []
    try:
        log = Q.check_log(root)
        bad = []
        if log["invalid"]:
            bad.append(f"{len(log['invalid'])} invalid line(s)")
        if log["torn_tail"]:
            bad.append("torn tail")
        if log["key_conflicts"]:
            bad.append(f"{len(log['key_conflicts'])} key conflict(s)")
        rows.append({"check": "question-log",
                     "status": "WARN" if bad else "PASS",
                     "message": ("question log: " + ", ".join(bad)) if bad
                     else f"question log: {log['events']} events, clean"})
    except Exception as exc:  # noqa: BLE001
        rows.append({"check": "question-log", "status": "WARN",
                     "message": f"question log could not be read: {exc}"})
    try:
        stale = Q.replaced_but_open(root)
        rows.append({
            "check": "question-replaced",
            "status": "WARN" if stale else "PASS",
            "message": ("open questions a newer one says it replaces: "
                        + "; ".join(
                            f"{s['n']} (replaced by {s['by']}): run `reflect "
                            f"question withdraw {s['n']} --reason superseded "
                            f"--superseded-by {s['by']}`" for s in stale))
            if stale else "no open question is named as replaced"})
    except Exception as exc:  # noqa: BLE001
        rows.append({"check": "question-replaced", "status": "WARN",
                     "message": f"replaced questions could not be read: {exc}"})
    try:
        w = latest_weekly(root=root)
        if w is None:
            w = {**weekly_rate(root=root), "day": "now"}
        rows.append({
            "check": "question-lint-weekly", "status": "PASS",
            "message": (f"unregistered questions: {w['unregistered']} of "
                        f"{w['messages']} originator messages in 7 days "
                        f"({w['share'] * 100:.1f}%; {w['with_block']} held a "
                        f"question block), as of {w['day']}; switch: "
                        f"{mode(Path(Q.main_root(root)) / 'agent/runtime/tracks')}")})
    except Exception as exc:  # noqa: BLE001
        rows.append({"check": "question-lint-weekly", "status": "WARN",
                     "message": f"weekly share could not be read: {exc}"})
    return rows


def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="question_lint")
    ap.add_argument("--log-weekly", action="store_true")
    ap.add_argument("--root")
    a = ap.parse_args(argv)
    if a.log_weekly:
        print(json.dumps(log_weekly(root=a.root)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

# @scry.entry
# id: code.voice-questions~1f1a04cf
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:voice-tools", "voice-tools",
#        "topic:question-registry", "question-registry", "questions",
#        "scope:dashboard", "dashboard", "overseer"]
# summary: >
#   The Overseer's four question tools, which read and write the question
#   registry (agent/lib/questions.py) directly, the same code `reflect
#   question` runs, so "what questions are open?" and "what is question
#   104?" are answered in a moment instead of through an ask to reflect.
#   list_open_questions (newest first, a limit and a text filter),
#   show_question (by number or option letter), answer_question (letters
#   or free text with a number; NATO words in a row are one key and
#   "stop" separates keys) and withdraw_question (frees the letters).
#   answer_question is two steps held by the tool: unconfirmed it checks
#   every token and returns "Read ak (Alfa Kilo). Confirm?" and records
#   nothing; called again with confirmed true and the same tokens it
#   records and delivers (releases waiting followups, sends the posing
#   track its decision, B3). Minting stays with reflect. Also: list_open_questions, show_question,
#   answer_question, withdraw_question, voice question tools, open
#   questions by voice, what is question 104, answer by voice, via voice,
#   question registry voice, free letters, waiting followups.
# rationale: >
#   The Overseer started a full ask for every question lookup because it
#   had no tool that touched the registry (originator bug, 2026-12-23).
#   One module calls agent/lib/questions.py, so the registry's rules for
#   ambiguous tokens, closed questions and key freeing apply unchanged.
# applies: >
#   changing what the Overseer says about open questions, adding a field
#   to a question tool, debugging a wrong voice answer to a question,
#   changing the read-back or confirm step, deciding whether a voice answer should release parked work
# seeded_questions:
#   - "How does the Overseer read the open questions?"
#   - "Does a voice answer to a question release the parked followup?"
#   - "How does the Overseer read an answer back and confirm?"
#   - "list_open_questions show_question answer_question withdraw_question"
#   - "Is Victor Romeo one key or two answers?"
# @scry.entry.end
"""The Overseer's question tools: list, show, answer and withdraw.

Every function calls ``agent.lib.questions`` and returns a dict with a
``text`` the Overseer can say, or ``{error, text}``. Nothing here keeps
a second copy of the registry's rules. Minting is not offered: the
Overseer does not pose numbered questions.
"""
from __future__ import annotations

import importlib
import re
import threading
import time
from pathlib import Path
from typing import Any, Optional

from agent.dashboard import voice_nato
from agent.lib import questions as Q

# This module is imported on first use, so a dashboard started before the
# "stop" rule already holds the older voice_nato: read it again from disk.
if not hasattr(voice_nato, "is_spoken"):
    voice_nato = importlib.reload(voice_nato)

DEFAULT_LIMIT = 3
MAX_LIMIT = 20
VIA = "voice"


def _err(code: str, text: str) -> dict:
    return {"error": code, "text": text}


def _option_rows(view: dict) -> list[dict]:
    return [{"key": o["key"], "label": o["label"],
             "recommended": o["key"] == view.get("rec")}
            for o in view.get("options") or []]


def _spoken(view: dict, root: Optional[Path] = None) -> str:
    """``Q.render_spoken``, with an open request to do something said as a
    request: it asks the originator to act, not to decide."""
    said = Q.render_spoken(view)
    if view.get("kind") == "do" and view.get("state") == "open":
        said = said.replace(f"Question {view['n']}:",
                            f"Request {view['n']}, something to do:", 1)
    return " ".join(filter(None, [said, Q.waits_said(view, root)]))


_DONE_WORDS = re.compile(r"(?:(?:i am|i'm|it is|it's|that is|that's) )?done(?: it)?\.?", re.I)


def _done_key(n: int, words: str, root: Optional[Path]) -> Optional[str]:
    """The Done letter of request ``n`` when the originator's words are
    "done": it is recorded as done, not as a free-text answer."""
    if not _DONE_WORDS.fullmatch(words.strip()):
        return None
    try:
        view = Q.show(n=n, root=root).get("question") or {}
    except Q.QuestionError:
        return None
    if view.get("kind") != "do":
        return None
    return next((o["key"] for o in view.get("options") or [] if o["label"] == "Done"), None)


def _summary(view: dict, root: Optional[Path] = None) -> dict:
    """One question as the tools return it."""
    return {"n": view["n"], "state": view["state"], "q": view["q"],
            "context": view.get("context") or "",
            "options": _option_rows(view), "rec": view.get("rec"),
            "answers": view.get("answers") or [],
            "kind": view.get("kind") or "decide",
            "text": _spoken(view, root)}


def _limit(raw: Any) -> int:
    try:
        n = int(raw)
    except (TypeError, ValueError):
        return DEFAULT_LIMIT
    return max(1, min(MAX_LIMIT, n))


def _matches(view: dict, needle: str) -> bool:
    hay = " ".join([view.get("q") or "", view.get("context") or "",
                    view.get("topic") or ""]
                   + [o["label"] for o in view.get("options") or []])
    return needle in hay.lower()


def list_open(root: Optional[Path] = None, limit: Any = None,
              text: Any = None) -> dict:
    """Open questions, newest first: {text, count, shown, questions}.

    ``count`` is every open question that matches; ``questions`` holds
    the first ``limit`` (3 unless given, at most 20). ``text`` keeps the
    questions whose text, context or option labels contain it."""
    lim = _limit(limit)
    needle = str(text or "").strip().lower()
    out = Q.list_questions("open", root=root)
    views = [v for v in out["questions"] if not needle or _matches(v, needle)]
    shown = views[:lim]
    qs = [_summary(v, root) for v in shown]
    if not views:
        say = (f"No open question mentions {needle!r}." if needle
               else "No questions are open.")
    else:
        head = f"{len(views)} open question{'s' if len(views) != 1 else ''}"
        if needle:
            head += f" matching {needle!r}"
        more = (f" {len(views) - len(shown)} more are not shown."
                if len(views) > len(shown) else "")
        say = head + f", newest first.{more} " + " ".join(
            q["text"] for q in qs)
    return {"text": say.strip(), "count": len(views), "shown": len(qs),
            "total_open": out["count"], "questions": qs}


def show(root: Optional[Path] = None, question: Any = None) -> dict:
    """One question by number ("104", "one oh four") or option letter
    ("kd", "Kilo Delta"): {text, found, question, history}."""
    raw = str(question if question is not None else "").strip()
    if not raw:
        return _err("bad_call", "Give a question number or an option letter.")
    parsed = Q.parse_ref(voice_nato.nato_to_letter(raw)
                         if voice_nato.is_spoken(raw) else raw)
    if parsed is None:
        return _err("bad_ref", f"{raw!r} is not a question number or an "
                    "option letter.")
    kind, val = parsed
    if kind == "n":
        out = Q.show(n=val, root=root)
        if not out.get("found"):
            return {"found": False, "n": val,
                    "text": f"There is no question {val}."}
        v = out["question"]
        return {"found": True, "question": _summary(v, root), "text": _spoken(v, root),
                "history": out["history"]}
    out = Q.show(key=val, root=root)
    v = out.get("open") or out.get("last_holder")
    if v is None:
        return {"found": False, "key": val,
                "text": f"No question has ever used the letters {val}."}
    held = out.get("open") is not None
    lead = (f"The letters {val} belong to open question {v['n']}. "
            if held else
            f"The letters {val} are free. They last belonged to "
            f"question {v['n']}, which is {v['state']}. ")
    return {"found": True, "key": val, "open": held, "question": _summary(v, root),
            "text": lead + _spoken(v, root)}


# Typed keys with the spoken separator between them: "vr stop a".
_STOPPED = re.compile(r"[a-z]{1,3}(?:[\s,.]+stop[\s,.]+[a-z]{1,3})+\.?")


def _clean_answer(s: str) -> str:
    """The keys of an answer, ";" between them: "Lima Delta" -> "ld",
    "Victor stop Romeo" -> "v;r", "a; Delta;" -> "a;d"; other text is
    kept."""
    out = []
    for part in s.split(";"):
        p = part.strip()
        if voice_nato.is_spoken(p):
            p = voice_nato.nato_to_letter(p)
        elif _STOPPED.fullmatch(p.lower()):
            p = ";".join(re.findall(r"[a-z]+", re.sub(r"\bstop\b", " ",
                                                       p.lower())))
        else:
            p = p.lower()
        if p:
            out.append(p)
    return ";".join(out)


def _tokens(ans: str, spoken: bool, root: Optional[Path]) -> str:
    """``ans`` as the registry's answer tokens. A run with no ";" is one
    key, never split into letters, when it was said in NATO words
    (originator, 2026-12-24) or when an open question holds it. Another
    typed run keeps the compact reading of single letters ("adk")."""
    if ";" in ans or len(ans) < 2 or not ans.isalpha():
        return ans
    if spoken or _holder_of(ans, root) is not None:
        return ans + ";"  # the delimited form: one whole key
    return ans


# The read-back state lives here, not in the prompt (lesson
# overseer-acts-instead-of-asking): a recorded answer needs a read-back
# of the same tokens first, in the same conversation, within PENDING_TTL.
PENDING_TTL = 180.0
_PENDING: dict[str, dict] = {}
_PENDING_LOCK = threading.Lock()


def _pending_take(conv: str, key: tuple, now: float) -> bool:
    """True when ``conv`` has a fresh read-back of exactly ``key``; the
    record is removed either way a confirmed call arrives."""
    with _PENDING_LOCK:
        rec = _PENDING.pop(conv, None)
    return bool(rec and rec["key"] == key and now - rec["at"] <= PENDING_TTL)


def _pending_put(conv: str, key: tuple, now: float) -> None:
    with _PENDING_LOCK:
        for c in [c for c, r in _PENDING.items()
                  if now - r["at"] > PENDING_TTL]:
            del _PENDING[c]
        _PENDING[conv] = {"key": key, "at": now}


def _truthy(v: Any) -> bool:
    return v is True or str(v).strip().lower() in ("true", "yes", "1")


def _read_back_text(res: dict) -> str:
    """"Question 780, read ta (Tango Alfa). Confirm?" as the radio
    read-back. Every answer carries its question number, so the
    originator hears which question the letters were recorded against."""
    bits = []
    for a in res["answered"]:
        if a["text"] and not a["keys"]:
            bits.append(f"question {a['n']}: {a['text']}")
        else:
            bits.append(f"question {a['n']}, read "
                        + ", stop, ".join(f"{k} ({voice_nato.spell(k)})"
                                    for k in a["keys"])
                        + (f", and the words: {a['text']}" if a["text"] else ""))
    out = "; ".join(bits)
    return out[:1].upper() + out[1:] + ". Confirm?"


def _picked(res: dict) -> list[dict]:
    """Per answer, the question and the option each key is: lets the
    Overseer say what was picked when asked."""
    out = []
    for a in res["answered"]:
        out.append({"n": a["n"], "q": a["q"], "keys": a["keys"],
                    "options": [{"key": k, "label": lab} for k, lab in
                                zip(a["keys"], a["labels"])],
                    "text": a["text"]})
    return out


def _refusal(res: dict) -> str:
    parts = []
    for u in res["unresolved"]:
        # letters no question ever held are read as free text by the
        # registry: on a call that is still "no open question holds them"
        if u.get("reason") == "no_open_holder" or (
                u.get("reason") == "free_text" and u["token"].isalpha()
                and len(u["token"]) <= 3):
            lh = u.get("last_holder")
            tail = (f" It last belonged to question {lh['n']}, which is "
                    f"{lh['state']}." if lh else "")
            parts.append(f"No open question holds the letter{'s' if len(u['token']) > 1 else ''} "
                         f"{u['token']}.{tail}")
        elif u.get("reason") == "explain":
            parts.append("The originator wants a question explained: use "
                         "show_question.")
        else:
            parts.append(f"{u['token']}: {u.get('message') or u['reason']}.")
    for r in res["rejected"]:
        parts.append(f"Question {r['n']} cannot take it: "
                     f"{r.get('message') or r['reason']}.")
    return (" ".join(parts) + " Nothing was recorded, and there is no "
            "read-back to confirm. Say so; do not guess a letter.")


def _holder_of(key: str, root: Optional[Path]) -> Optional[int]:
    """The open question that holds ``key``, or None."""
    try:
        out = Q.show(key=key, root=root)
    except Q.QuestionError:
        return None
    v = out.get("open")
    return v["n"] if v else None


def _by_holder(res: dict, tokens: str, dry: bool,
               root: Optional[Path]) -> dict:
    """A question number from the model that does not hold the key it
    came with (the model filled the number in from the conversation):
    when the letters resolve on their own, to the open questions that
    hold them, answer those. Otherwise keep the refusal and name the
    question that does hold each key."""
    alt = Q.answer(tokens, via=VIA, deliver=True, dry_run=dry, root=root)
    if alt["answered"] and not alt["unresolved"] and not alt["rejected"]:
        return alt
    for r in res["rejected"]:
        if r.get("reason") != "not_an_option":
            continue
        notes = []
        for k in r.get("keys") or []:
            h = _holder_of(k, root)
            if h is not None and h != r["n"]:
                notes.append(f"{k} belongs to open question {h}")
        base = "that is not one of its options"
        r["message"] = base + (": " + "; ".join(notes) if notes else "")
    return res


def _only_acknowledged(conv: str) -> bool:
    """True when the originator's latest spoken line is a bare "roger" or
    "received" (radio procedure, q1010). The line may not be logged yet,
    and then this is False."""
    from agent.dashboard import voice_send_guard as guard  # noqa: PLC0415
    line = guard.latest(conv) if conv else None
    return bool(line) and guard.classify(line) == guard.ACK


def answer(root: Optional[Path] = None, answer: Any = None,
           question: Any = None, text: Any = None,
           confirmed: Any = None, conv: Any = None,
           now: Optional[float] = None) -> dict:
    """Read the originator's answer back, then record it on "confirm".

    ``answer`` is option letters ("kd", "a;d" or NATO words) and
    ``question`` the number when known; ``text`` is a free-text answer
    and needs ``question``. Called without ``confirmed``, every token is
    checked against the registry and nothing is recorded: the result
    holds the read-back to say ({recorded: False, awaiting_confirmation:
    True, text: "Read ak (Alfa Kilo). Confirm?", picked}). Called again
    with ``confirmed`` true and the same arguments in the same
    conversation, it records, releases the followups that wait on the
    question and sends the track that posed it a decision. A confirmed
    call whose arguments differ from the read-back starts a new
    read-back. A token no open question holds comes back refused, with
    no read-back."""
    t0 = time.time() if now is None else now
    cid = str(conv or "")
    ans = _clean_answer(str(answer or "")) or None
    spoken = any(voice_nato.is_spoken(p)
                 for p in str(answer or "").split(";"))
    free = str(text or "").strip() or None
    n: Optional[int] = None
    if question not in (None, ""):
        parsed = Q.parse_ref(str(question))
        if parsed is None or parsed[0] != "n":
            return _err("bad_ref", f"{question!r} is not a question number.")
        n = parsed[1]
    if n is not None and ans and not free and not spoken:
        # a model sometimes puts the spoken words in `answer` (seen in
        # the 2026-12-24 tool-choice check): with a number, words that
        # are not the shape of an option key are the free-text answer
        toks = [t for t in ans.split(";") if t.strip()]
        if toks and not all(re.fullmatch(r"[a-z]{1,3}", t.strip())
                            for t in toks):
            free, ans = str(answer).strip(), None
    if n is not None and not ans and free:
        done_key = _done_key(n, free, root)
        if done_key:
            ans, free = done_key, None
    if not ans and not free:
        return _err("bad_call", "Give the option letters or the free text.")
    if n is None and free and not ans:
        return _err("needs_number", "A free-text answer needs the "
                    "question number. Ask which question it answers.")
    key = (ans, n, free)

    def run(dry: bool) -> dict:
        if n is not None:
            keys = [k for k in (ans or "").split(";") if k] or None
            res = Q.answer(n=n, keys=keys, text=free, via=VIA, deliver=True,
                           dry_run=dry, root=root)
            if keys and not free and any(
                    r.get("reason") == "not_an_option"
                    for r in res["rejected"]):
                res = _by_holder(res, _tokens(ans, spoken, root), dry, root)
            return res
        return Q.answer(_tokens(ans, spoken, root), via=VIA, deliver=True,
                        dry_run=dry, root=root)

    if _truthy(confirmed) and _only_acknowledged(cid):
        # "roger" at a read-back is not "confirm": the read-back stays up
        return {"ok": False, "recorded": False,
                "awaiting_confirmation": True, "answered": [],
                "unresolved": [], "rejected": [], "waiting": [],
                "text": "Nothing is recorded: that only says they heard "
                "you. Ask \"Affirmative or negative?\" and record when "
                "they say affirmative, yes or confirm."}
    held = _truthy(confirmed) and _pending_take(cid, key, t0)
    try:
        res = run(dry=not held)
    except Q.QuestionError as exc:
        return _err(getattr(exc, "code", "error"), str(exc))
    if not res["answered"] or res["unresolved"] or res["rejected"]:
        return {"ok": False, "recorded": False,
                "awaiting_confirmation": False,
                "answered": [], "unresolved": res["unresolved"],
                "rejected": res["rejected"], "waiting": [],
                "text": _refusal(res)}
    if not held:
        mismatch = _truthy(confirmed)
        _pending_put(cid, key, t0)
        lead = ("That is not what was read back, so nothing is recorded. "
                if mismatch else "")
        return {"ok": True, "recorded": False, "awaiting_confirmation": True,
                "picked": _picked(res), "answered": [], "unresolved": [],
                "rejected": [], "waiting": [],
                "text": lead + _read_back_text(res)
                + " Say it, wait for the originator to say confirm, then "
                "call answer_question again with the same arguments and "
                "confirmed true. Silence, a correction or a different "
                "answer records nothing."}
    return {"ok": True, "recorded": True, "awaiting_confirmation": False,
            "answered": res["answered"], "unresolved": [], "rejected": [],
            "waiting": _released(res), "text": _answer_text(res)}


def _released(res: dict) -> list[dict]:
    """Followups the delivery touched, one row each."""
    out = []
    for a in res["answered"]:
        for st in a.get("delivered") or []:
            for t in st.get("touched") or []:
                out.append({"question": a["n"], "track": t.get("track"),
                            "name": t.get("name"), "action": t.get("action")})
    return out


def _answer_text(res: dict) -> str:
    parts = []
    for a in res["answered"]:
        what = ", ".join(f"{k} ({lab})" for k, lab in
                         zip(a["keys"], a["labels"]))
        extra = f" {a['text']}" if a["text"] else ""
        parts.append(f"Recorded for question {a['n']}: {what}{extra}.")
        failed = [st for st in a.get("delivered") or []
                  if not st.get("ok")]
        for st in a.get("delivered") or []:
            if not st.get("ok"):
                continue
            if st["id"] == "followups":
                t = st.get("touched") or []
                if t:
                    names = ", ".join(f"{x['name']} ({x['track']})"
                                      for x in t)
                    parts.append(f"{len(t)} waiting followup"
                                 f"{'s' if len(t) != 1 else ''} "
                                 f"{'released' if t[0]['action'] == 'released' else t[0]['action']}: {names}.")
                else:
                    parts.append("No followup was waiting on it.")
            else:
                parts.append(f"The decision was sent to {st['to']}.")
        for st in failed:
            parts.append(f"The delivery step {st['id']} failed: "
                         f"{st.get('error') or 'unknown error'}.")
        if failed:
            parts.append(f"The answer is recorded. `reflect question answer "
                         f"--redeliver {a['n']}` repeats the delivery; tell "
                         "the originator it did not finish.")
    return " ".join(parts)


def withdraw(root: Optional[Path] = None, question: Any = None,
             reason: Any = None, why: Any = None) -> dict:
    """Close an open question with no answer and free its letters."""
    parsed = Q.parse_ref(str(question if question is not None else ""))
    if parsed is None or parsed[0] != "n":
        return _err("bad_ref", f"{question!r} is not a question number.")
    n = parsed[1]
    try:
        res = Q.withdraw(n, reason=str(reason or "withdrawn"),
                         why=str(why).strip() if why else None, root=root)
    except Q.QuestionError as exc:
        return _err(getattr(exc, "code", "error"), str(exc))
    freed = ", ".join(res["freed_keys"]) or "no letters"
    return {"ok": True, "n": n, "reason": res["reason"],
            "freed_keys": res["freed_keys"],
            "text": f"Question {n} is closed as {res['reason']}; "
                    f"the letters {freed} are free."}

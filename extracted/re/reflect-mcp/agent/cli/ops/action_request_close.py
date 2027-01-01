# @scry.entry
# id: code.action-request-close~3f69db52
# kind: code
# status: active
# weight: 0.7
# tags: ["scope:cli", "cli", "topic:action-items", "action-items",
#        "topic:question-registry", "question-registry", "requests"]
# summary: >
#   Completing an action item that is a registry request (action-items
#   plan unit U2): `reflect action-item complete` and the card's buttons
#   write one registry event (answered, withdrawn or deferred), the
#   followup gets its outcome line, and the released state is reported in
#   the shape the item code returns. Also: verified, didn't work, drop,
#   defer, bring back, done, button note, work field.
# rationale: >
#   The commands and buttons keep their names and results while the
#   registry is the store.
# applies: >
#   changing what completing, dropping or deferring a request writes
# seeded_questions:
#   - "What does action-item complete write when the switch is on?"
#   - "How is Verified recorded in the question registry?"
# depends_on:
#   - "code.action-requests-read~5c45cc4c"
# implements:
#   - "design.action-items-into-question-registry~9a50d987#5"
# @scry.entry.end
"""Complete, defer and bring back a registry request as an action item."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from agent.cli.ops import action_item as ai
from agent.cli.ops import action_requests as reg
from agent.cli.ops import followup as fu
from agent.cli.ops.action_request_file import label, ref_name
from agent.cli.ops.followup import link_header
from agent.lib import acceptance as _acceptance
from agent.lib import question_requests as REQ
from agent.lib import questions as Q

_VERB_KIND = {"done": ("text", "done"), "verified": ("verified", ""),
              "failed": ("failed", ""), "drop": ("dropped", "")}


def _root(td: Path, questions_root) -> Path:
    return Path(questions_root) if questions_root else reg.root_of(td)


def _found_followups(td: Path, doc: dict, hdr: dict) -> list[tuple[Path, str, Optional[int], str]]:
    """Where each followup of the request is now."""
    refs = [w["followup"] for w in REQ.active_waiters(doc)] or [hdr.get("followup")]
    out = []
    for ref in dict.fromkeys(r for r in refs if r):
        hit = ai._find_followup_file(td, ref)
        if hit:
            out.append(hit)
    return out


def _decide_outcome(doc: dict, hdr: dict, outcome, text, withdrawn) -> tuple[str, str]:
    """(kind, words or letters) of a `complete` call, in the item's terms."""
    keys = [o["key"] for o in doc["options"]]
    if outcome and not withdrawn and not text:          # `item:121 a` keeps its meaning
        typed = [k.strip().lower() for k in str(outcome).split(",") if k.strip()]
        mapped = Q._old_letters(doc, typed)
        if typed and all(k in keys for k in mapped):
            outcome = ",".join(mapped)
    hidden = reg.fixed_options(doc)
    letters = keys
    if hidden:          # the card lists no options, so a word is a word
        parts = [k.strip().lower() for k in str(outcome or "").split(",") if k.strip()]
        letters = keys if parts and all(p in keys for p in parts) else []
    view = {**hdr, "options": [{"key": k, "text": ""} for k in letters]}
    kind, out = ai._resolve_outcome(view, outcome, text, withdrawn)
    if kind == "letter" and hidden:
        verb = REQ.verb_of(doc, out.split(","))
        if verb == "defer":
            return "defer", ""
        if verb:
            return _VERB_KIND[verb]
    return kind, out


def _record(doc: dict, kind: str, out: str, note: str, via: str, root: Path,
            tracks_dir) -> list[dict]:
    """Write the registry event; return the release rows it touched."""
    n = int(doc["n"])
    said_via = "dashboard" if via == "dash" else via
    if kind == "withdrawn":
        Q.withdraw(n, why=out or None, root=root)
        res = fu.answered_question(n, mode="release", outcome="withdrawn",
                                   tracks_dir=tracks_dir,
                                   note=f"question {n} withdrawn" + (f": {out}" if out else ""))
        return res.get("touched") or []
    if kind == "dropped":
        res = Q.withdraw(n, reason="dropped", why=out or None, root=root)
        steps = res.get("delivered") or []
    else:
        kw: dict = {"n": n, "via": said_via, "root": root}
        test = doc.get("need_type") == "test" and REQ.kind_of(doc) == "do"
        if kind in ("verified", "failed"):
            kw["note"] = reg.BUTTON_NOTE + kind
            if test:
                kw.update(outcome=kind, text=out or None)
            else:
                kw["text"] = out or ("verified" if kind == "verified" else "didn't work")
        elif kind == "letter":
            kw.update(keys=out.split(","), text=note or None)
        elif out == "done" and doc.get("done_by_evidence"):
            kw.update(outcome="done", text=note or None)
        else:
            kw.update(text=out, note=note or None)
        res = Q.answer(**kw)
        if res.get("rejected"):
            raise ai.ItemError("argument", str(res["rejected"][0].get("message")
                                               or res["rejected"][0].get("reason")))
        steps = (res["answered"][0].get("delivered") or []) if res.get("answered") else []
    return [t for s in steps if s.get("id") == "followups" for t in s.get("touched") or []]


def _finish_release(td: Path, doc: dict, hdr: dict, tracks_dir) -> list[dict]:
    """A rerun releases a followup that a stop part way left blocked."""
    n = int(doc["n"])
    rows = []
    for path, state, instance, track in _found_followups(td, doc, hdr):
        if state != "blocked":
            continue
        fm = link_header(path.read_text(errors="replace"))
        waits = fu.question_numbers(fm.get(fu.QUESTIONS_KEY))
        if n in waits:
            res = fu.answered_question(n, mode="release", note=f"question {n} already closed",
                                       tracks_dir=tracks_dir)
            rows += res.get("touched") or []
        elif not waits and n in fu.question_numbers(fm.get(fu.ANSWERED_KEY)):
            rel = fu.release(path, track=track, instance=instance, tracks_dir=td,
                             condition=f"question {n} answered", evidence="rerun of complete")
            if rel.get("ok"):
                rows.append({"track": track, "instance": instance, "name": path.name,
                             "action": "released"})
    return rows


def complete(td: Path, doc: dict, *, outcome=None, text=None, withdrawn: bool = False,
             via: str = "chat", forced: Optional[str] = None, note: str = "",
             tracks_dir=None, questions_root=None) -> dict:
    """The registry side of ``action_item._complete``; same result shape."""
    root = _root(td, questions_root)
    hdr = reg.header(td, doc)
    n, num = int(doc["n"]), hdr["item"]
    note = " ".join(str(note or "").split())
    if forced:                                          # a button; `note` is its words
        kind, out, note = forced, note, ""
    else:
        kind, out = _decide_outcome(doc, hdr, outcome, text, withdrawn)
    done = doc["state"] != "open"
    result = {"ok": True, "item": ref_name(num), "path": str(Q.log_path(root)),
              "followup": hdr.get("followup"), "warnings": []}
    if kind == "defer":
        until = REQ.until_from_words(note)
        return {**result, **defer(td, doc, until, questions_root=questions_root),
                "outcome": "deferred", "outcome_kind": "defer", "already": False,
                "released": False, "release": None}
    if done:
        rk, ro, _ = reg.outcome_of(doc)
        if rk != kind or (kind != "withdrawn" and ro != out):
            shown = "withdrawn" if rk == "withdrawn" else ai._describe(hdr, rk, ro)
            raise ai.ItemError("already_completed",
                               f"item:{num} is already completed with outcome {shown!r}; "
                               "the outcome cannot be changed", recorded=shown)
        rows = _finish_release(td, doc, hdr, tracks_dir or td)
    else:
        found = _found_followups(td, doc, hdr)
        line_hdr = {**hdr, "outcome_note": note} if note else hdr
        line = ai._followup_line(line_hdr, kind, out).replace(f"item:{num}", label(num, n), 1)
        for path, state, _inst, _track in found:        # 1. the followup
            ai._append_outcome_line(path, num, line, label(num, n))
            if state != "blocked":                      # no release will mark its box
                mark = {"failed": fu.FAILED_MARK,
                        "dropped": _acceptance.DROPPED_MARK}.get(kind, "")
                if mark or kind == "verified":
                    fu.mark_item_box(path, num, tick=not mark, mark=mark,
                                     stamp=fu._utc_now(), question=n)
        rows = _record(doc, kind, out, note, via, root, tracks_dir or td)  # 2. the registry
        ai._emit("action_item.withdrawn" if kind == "withdrawn" else "action_item.completed",
                 td, {**hdr, ai.NEED_TYPE_KEY: doc.get("need_type")},
                 outcome=out or kind, via=via)
    released = next((t for t in rows if t.get("action") == "released"), None)
    for t in rows:
        if t.get("action") == "error":
            result["warnings"].append(f"release failed: {t.get('message')}")
    return {**result, "outcome": out or kind, "outcome_kind": kind, "already": done,
            "released": bool(released), "release": released}


def defer(td: Path, doc: dict, until, *, questions_root=None) -> dict:
    hdr = reg.header(td, doc)
    if doc["state"] != "open":
        raise ai.ItemError("already_completed", f"item:{hdr['item']} is already closed")
    res = REQ.defer(int(doc["n"]), until, root=_root(td, questions_root))
    ai._emit("action_item.deferred", td, hdr, until=res["deferred_until"])
    return {"ok": True, "item": ref_name(hdr["item"]), "deferred_until": res["deferred_until"]}


def undefer(td: Path, doc: dict, *, questions_root=None) -> dict:
    hdr = reg.header(td, doc)
    if doc["state"] == "open" and doc.get("deferred_until"):
        REQ.undefer(int(doc["n"]), root=_root(td, questions_root))
        ai._emit("action_item.undeferred", td, hdr)
    return {"ok": True, "item": ref_name(hdr["item"]), "deferred_until": None}


def set_work(td: Path, doc: dict, work: str, *, questions_root=None) -> dict:
    hdr = reg.header(td, doc)
    waiters = REQ.active_waiters(doc)
    if doc["state"] != "open" or not waiters:
        raise ai.ItemError("argument", f"item:{hdr['item']} is closed or blocks no followup")
    for w in waiters:
        REQ.add_waiter(int(doc["n"]), {**w, "work": work}, root=_root(td, questions_root))
    return {"ok": True, "item": ref_name(hdr["item"]), ai.WORK_KEY: work}

# @scry.entry
# id: code.action-requests-read~5c45cc4c
# kind: code
# status: active
# weight: 0.7
# tags: ["scope:cli", "cli", "topic:action-items", "action-items",
#        "topic:question-registry", "question-registry", "requests"]
# summary: >
#   Action items as requests in the question registry, the reading side
#   (action-items plan unit U2): the switch file that says which store is
#   in use, and the item shapes (list, show, the thread's rows, the ETag
#   inputs) built from registry records. Also:
#   requests-in-registry, moved item, moved_to, item number, shown
#   options, outcome_kind, item_view, thread_items.
# rationale: >
#   The Action Items page and the thread page keep their code: the
#   functions they call return the same shapes from the new store.
# applies: >
#   changing what an action item looks like when the registry switch is
#   on, finding why an item is or is not listed, resolving item:<n>
# seeded_questions:
#   - "What is the requests-in-registry switch file?"
#   - "How is an action item built from a registry record?"
# depends_on:
#   - "code.question-requests~f982dc20"
# implements:
#   - "design.action-items-into-question-registry~9a50d987"
# @scry.entry.end
"""Action items as registry requests: the switch and the reading side.

An id resolves in this order: a moved item (its file, marked ``moved``,
names the registry number), an item file that was closed before the move,
a registry number. A moved item keeps its item number; a new request's item number
is its registry number.
"""
from __future__ import annotations

import marshal
from pathlib import Path
from typing import Optional

from agent.lib import question_requests as REQ
from agent.lib import questions as Q

MOVED = "moved"
BUTTON_NOTE = "button:"
_FIXED = (set(REQ.DO_VERBS), set(REQ.TEST_VERBS))


def root_of(td: Path) -> Path:
    """The project root of ``<root>/agent/runtime/tracks``."""
    return Path(td).parents[2]


# ── registry records ─────────────────────────────────────────────────────────

def docs(root: Path) -> dict[int, dict]:
    """Every registry record by number."""
    with Q._reader(root) as c:
        return {n: marshal.loads(d) for n, d in c.execute("SELECT n, doc FROM question")}


def doc_of(root: Path, n: int) -> Optional[dict]:
    with Q._reader(root) as c:
        return Q._row_doc(c, int(n))


def is_request(doc: Optional[dict]) -> bool:
    return bool(doc) and bool(doc.get("need_type"))


def fixed_options(doc: dict) -> bool:
    """A do-request whose options are the fixed verbs: the card draws its
    own buttons for those, so they are not listed as the item's options."""
    return REQ.kind_of(doc) == "do" and {o["label"] for o in doc.get("options") or []} in _FIXED


def shown_options(doc: dict) -> list[dict]:
    if fixed_options(doc):
        return []
    return [{"key": o["key"], "text": o["label"]} for o in doc.get("options") or []]


def outcome_of(doc: dict) -> tuple[str, str, str]:
    """(outcome_kind, words or letters, note) of a closed request, in the
    item's terms. ("", "", "") while it is open."""
    if doc.get("state") == "withdrawn":
        kind = "dropped" if doc.get("reason") == "dropped" else "withdrawn"
        return kind, str((doc.get("closed") or {}).get("why") or ""), ""
    if doc.get("state") != "answered" or not doc.get("answers"):
        return "", "", ""
    ans = doc["answers"][-1]
    words = str(ans.get("text") or "")
    note = str(ans.get("note") or "")
    button = note[len(BUTTON_NOTE):] if note.startswith(BUTTON_NOTE) else ""
    keys = ans.get("keys") or []
    said = ans.get("outcome")
    if button or said in ("verified", "failed"):
        kind = button or said
        return kind, "" if words in (kind, "didn't work") else words, ""
    if said == "done":
        return "text", "done", words
    if keys:
        return "letter", ",".join(keys), words
    return "text", words, ""


def filed_followup(doc: dict) -> tuple[Optional[str], Optional[str], Optional[int]]:
    """(followup ref, work, instance) of the request's first waiter, one
    that still waits when there is one. Stopped work wins over finished."""
    active = REQ.active_waiters(doc)
    all_ = active or list(doc.get("waiters") or [])
    if not all_:
        return None, None, None
    works = [w.get("work") for w in all_]
    work = "stopped" if "stopped" in works else next((w for w in works if w), None)
    return all_[0]["followup"], work, all_[0].get("instance")


# ── moved item files ─────────────────────────────────────────────────────────

def moved_files(td: Path) -> dict[int, tuple[Path, dict]]:
    """Registry number -> (file, header) of the item that moved to it."""
    from agent.cli.ops import action_item as ai
    out: dict[int, tuple[Path, dict]] = {}
    for p, hdr, done in ai._scan(td, completed=True):
        if done and hdr.get("outcome_kind") == MOVED and str(hdr.get("moved_to", "")).isdigit():
            out[int(hdr["moved_to"])] = (p, hdr)
    return out


def number_of(doc: dict, moved: Optional[dict] = None) -> int:
    """The item number a command and a page show for ``doc``."""
    if moved is not None:
        return int(moved["item"])
    item = REQ.item_of(doc)
    return item if (doc.get("legacy") or {}).get("item") is not None and item else int(doc["n"])


def resolve(td: Path, n: int) -> Optional[dict]:
    """The registry record that ``item:<n>`` names, else None when an item
    file holds it. Raises ItemError when neither knows it."""
    from agent.cli.ops import action_item as ai
    root = root_of(td)
    try:
        _p, hdr, _done = ai.find_item(td, n)
    except ai.ItemError:
        doc = doc_of(root, n)
        if not is_request(doc):
            with Q._reader(root) as c:
                num = Q._number(c, f"item:{n}")
                doc = Q._row_doc(c, num) if num else None
        if not is_request(doc):
            raise ai.ItemError("not_found", f"no action item item:{n}")
        return doc
    if hdr.get("outcome_kind") != MOVED:
        return None
    doc = doc_of(root, int(hdr["moved_to"]))
    if doc is None:
        raise ai.ItemError("not_found", f"item:{n} moved to question {hdr['moved_to']}, "
                                        "which the registry does not hold")
    return doc


def header(td: Path, doc: dict) -> dict:
    """``doc`` as the header the item code and the buttons read."""
    hit = moved_files(td).get(int(doc["n"]))
    moved = hit[1] if hit else None
    fu_ref, work, _inst = filed_followup(doc)
    if moved is not None:
        fu_ref = moved.get("followup") or fu_ref
        work = work or moved.get("work")
    track = (moved or {}).get("track") or _track_of(doc, fu_ref)
    return {"item": number_of(doc, moved), "need": doc["q"], "need_type": doc.get("need_type"),
            "options": shown_options(doc), "followup": fu_ref, "work": work,
            "track": track, "question": int(doc["n"])}


def _track_of(doc: dict, fu_ref: Optional[str]) -> Optional[str]:
    by = doc.get("by") or {}
    if by.get("track"):
        return by["track"]
    if fu_ref and fu_ref.startswith("fu:"):
        return fu_ref[3:].split("/", 1)[0]
    return None


# ── the shapes the pages and commands read ───────────────────────────────────

def _request_rows(td: Path, plain: bool = False
                  ) -> list[tuple[dict, Optional[Path], Optional[dict]]]:
    """(record, moved file, moved header) of every action item, and with
    ``plain`` of every question too."""
    root = root_of(td)
    moved = moved_files(td)
    out = []
    for n, doc in sorted(docs(root).items()):
        if not (plain or is_request(doc)):
            continue
        path, hdr = moved.get(n, (None, None))
        out.append((doc, path, hdr))
    return out


def detail(td: Path, doc: dict, moved_path: Optional[Path] = None,
           moved: Optional[dict] = None) -> dict:
    """One request with every field ``list_details`` gives for an item."""
    from agent.cli.ops import action_item as ai
    root = root_of(td)
    fu_ref, work, _inst = filed_followup(doc)
    from agent.cli.ops.action_request_lines import strip_promise
    body = strip_promise(doc.get("body") or ("" if is_request(doc) else doc.get("context") or ""))
    links = [str(r.get("id")) for r in doc.get("refs") or []
             if isinstance(r, dict) and r.get("kind") == "link"]
    created = doc.get("ts")
    due = doc.get("due")
    if moved is not None:
        fu_ref = moved.get("followup") or fu_ref
        work = work or moved.get("work")
        links = [str(x) for x in moved.get("links") or []] or links
        created = moved.get("created_at") or created
        due = due or moved.get("due")
        if not body and moved_path is not None:
            body = ai._read_fm(moved_path)[1].split("\n## Outcome\n")[0].strip()
    state = "open" if doc["state"] == "open" else "completed"
    kind, out, note = outcome_of(doc)
    closed_at = via = None
    if state == "completed":
        if doc["state"] == "answered":
            ans = doc["answers"][-1]
            closed_at, via = ans.get("ts"), ans.get("via")
        else:
            closed_at = (doc.get("closed") or {}).get("ts")
    num = number_of(doc, moved)
    options = shown_options(doc)
    return {
        "id": f"item:{num}", "number": num, "age": ai._age(created),
        "created_at": ai._utc_text(created), "need": doc["q"],
        ai.NEED_TYPE_KEY: doc.get("need_type"),
        "track": (moved or {}).get("track") or _track_of(doc, fu_ref),
        "followup": fu_ref, "due": str(due) if due else None, "state": state,
        "outcome": (out or kind) if state == "completed" else None,
        "path": str(Q.log_path(root)), ai.WORK_KEY: work,
        "deferred_until": (doc.get("deferred_until") or None) if state == "open" else None,
        "options": options, "recommended": doc.get("rec") if options else None,
        "links": links, "question": int(doc["n"]) if options else None,
        "outcome_kind": kind or None, "outcome_note": note or None,
        "completed_at": ai._utc_text(closed_at) or None,
        "completed_via": ("dash" if via == "dashboard" else via) or None,
        "followup_state": ai._followup_where(td, fu_ref),
        "body": (body or doc["q"]).strip(),
    }


def details(td: Path) -> list[dict]:
    return [detail(td, d, p, h) for d, p, h in _request_rows(td)]


ROW_KEYS = ("id", "age", "created_at", "need", "need_type", "track", "followup", "due",
            "state", "outcome", "path", "work", "deferred_until")


def rows(td: Path) -> list[dict]:
    return [{k: d[k] for k in ROW_KEYS} for d in details(td)]


def show(td: Path, doc: dict) -> dict:
    hit = moved_files(td).get(int(doc["n"]))
    d = detail(td, doc, *(hit or (None, None)))
    d.pop("number")
    body = d.pop("body")
    return {"ok": True, **d, "notified_in": None, "text": body}


def thread_rows(td: Path) -> list[tuple[str, dict, str]]:
    """(followup ref, the thread's item row, cache part) of every request
    that is not withdrawn, once per waiter."""
    from agent.cli.ops import action_item as ai
    out = []
    for doc, _path, moved in _request_rows(td):
        if doc["state"] == "withdrawn" and doc.get("reason") != "dropped":
            continue
        is_open = doc["state"] == "open"
        deferred = is_open and REQ.is_deferred(doc)
        waiters = REQ.active_waiters(doc) if is_open else list(doc.get("waiters") or [])
        if not waiters and moved and moved.get("followup"):
            waiters = [{"followup": moved["followup"], "work": moved.get("work")}]
        num = number_of(doc, moved)
        part = f"req:{doc['n']}:{doc.get('updated_ts')}:{len(doc.get('hist') or [])}:{int(deferred)}"
        for w in waiters:
            out.append((str(w["followup"]), {
                "number": num, "open": is_open, "deferred": deferred,
                "work": w.get("work") or None,
                "at": ai._utc_text((moved or {}).get("created_at") or doc.get("ts"))}, part))
    return out


# ── every request, as the Action Items page lists it ──────────────────────────

WAITS = ("stopped", "finished", "nothing", "own")


def waiters_of(doc: dict, moved: Optional[dict] = None) -> list[dict]:
    """Every waiter of the record, each with its track and whether it still
    waits. A moved item whose followup was already closed has no waiter
    event: its header names the followup."""
    found = list(doc.get("waiters") or [])
    if not found and moved and moved.get("followup"):
        found = [{"followup": moved["followup"], "work": moved.get("work"), "left": True}]
    out = []
    for w in found:
        ref = str(w.get("followup") or "").removeprefix("fu:")
        out.append({"track": ref.partition("/")[0] if "/" in ref else "", "followup": ref,
                    "work": w.get("work") or "", "criteria": w.get("criteria") or "",
                    "ask_id": w.get("ask_id") or "",
                    # "moved": the synthetic waiter of an item moved after its followup closed.
                    "left": bool(w.get("left")), "moved": not doc.get("waiters"),
                    "waiting": doc.get("state") == "open" and not w.get("left")})
    return out


def waits_of(doc: dict, waiters: list[dict]) -> str:
    """What waits on the record. Stopped work wins over finished; a waiter
    that recorded neither counts as stopped, since its followup is blocked."""
    live = [w for w in waiters if w["waiting"]] if doc.get("state") == "open" else waiters
    if live:
        return "finished" if all(w["work"] == "finished" for w in live) else "stopped"
    return "own" if doc.get("need_type") == "reminder" else "nothing"


def posed_by(doc: dict, waits: str) -> str:
    """Who asked: a track, an ask, a session, or "you" for your own to-do."""
    if waits == "own":
        return "you"
    by = doc.get("by") or {}
    if by.get("track"):
        return str(by["track"])
    if by.get("ask_id"):
        return f"ask {by['ask_id']}"
    return "a session" if by.get("kind") == "session" else ""


def page_row(td: Path, doc: dict, moved_path: Optional[Path] = None,
             moved: Optional[dict] = None) -> dict:
    """``detail`` of any record, with what the page adds: the reference its
    buttons post, what waits on it and who asked."""
    d = detail(td, doc, moved_path, moved)
    n = int(doc["n"])
    num = d["number"]
    item = num if moved is not None or (doc.get("legacy") or {}).get("item") is not None else None
    waiters = waiters_of(doc, moved)
    waits = waits_of(doc, waiters)
    options = [{"key": o["key"], "text": o["label"]} for o in doc.get("options") or []]
    verbs = []
    if fixed_options(doc):
        verbs = [{**o, "action": REQ.VERB_OF[o["text"].strip().lower()]} for o in options]
    first = next((w for w in waiters if w["waiting"]), waiters[0] if waiters else None)
    return {**d, "ref": f"item:{item}" if item is not None else f"question:{n}",
            "item": item, "question_number": n, "kind": REQ.kind_of(doc),
            "need_type": doc.get("need_type") or "",
            "track": (moved or {}).get("track") or (doc.get("by") or {}).get("track")
                     or (first["track"] if first else ""),
            "options": d["options"] if is_request(doc) else options,
            "recommended": doc.get("rec") if options and not verbs else None,
            "question": n if options and not verbs else None, "verbs": verbs,
            "waiters": waiters, "waits": waits, "posed_by": posed_by(doc, waits)}


def page_rows(td: Path, wanted: Optional[set[str]] = None) -> list[dict]:
    """Every record of the registry, open and closed. A closed question
    whose action item file was closed before the move is that item, which
    the file reader lists, so it is left out. ``wanted`` keeps only the
    records one of those followups ("<track>/<name>") waits on."""
    from agent.cli.ops import action_item as ai
    closed_files = {int(h["item"]) for _p, h, done in ai._scan(td, completed=True)
                    if done and h.get("outcome_kind") != MOVED and str(h.get("item")).isdigit()}
    out = []
    for doc, path, moved in _request_rows(td, plain=True):
        if (doc.get("state") != "open" and moved is None
                and REQ.item_of(doc) in closed_files):
            continue
        if wanted is not None and not any(
                w["followup"] in wanted and (w["waiting"] or doc.get("state") != "open"
                                             or not doc.get("waiters"))
                for w in waiters_of(doc, moved)):
            continue
        out.append(page_row(td, doc, path, moved))
    return out


def open_tracks(td: Path) -> list[set[str]]:
    """For each open request that is not deferred, the tracks that wait on
    it (empty when none does): what the tab badge counts."""
    moved = moved_files(td)
    return [{w["track"] for w in waiters_of(d, moved.get(n, (None, None))[1])}
            for n, d in docs(root_of(td)).items()
            if d["state"] == "open" and not REQ.is_deferred(d)]


def deferred_numbers(td: Path) -> list[str]:
    moved = moved_files(td)
    return [str(number_of(d, moved.get(n, (None, None))[1]))
            for n, d in sorted(docs(root_of(td)).items())
            if d["state"] == "open" and REQ.is_deferred(d)]

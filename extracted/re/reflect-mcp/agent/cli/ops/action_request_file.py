# @scry.entry
# id: code.action-request-file~a75dd5c2
# kind: code
# status: active
# weight: 0.7
# tags: ["scope:cli", "cli", "topic:action-items", "action-items",
#        "topic:question-registry", "question-registry", "requests"]
# summary: >
#   `reflect action-item create` when the registry switch is on
#   (action-items plan unit U2): each need is filed as a registry request
#   with its waiter, the followup is blocked on the request's number, one
#   message is sent, and a create that fails leaves nothing open. Also:
#   what `reflect followup close` does to a followup's requests
#   (waiter_left, withdrawn as moot). Also: go-ahead warnings, no_link
#   waived, answered between mint and block, still_open.
# rationale: >
#   Filing is one operation, so no followup is left blocked on a request
#   that was never recorded or is already closed.
# applies: >
#   changing how an action item is filed with the switch on, the message
#   the originator gets, or what a followup close does to its requests
# seeded_questions:
#   - "What does action-item create write in the registry?"
#   - "Why did create warn about a missing link or body?"
#   - "What happens to a request when its followup is closed?"
# depends_on:
#   - "code.action-requests-read~5c45cc4c"
#   - "code.question-requests~f982dc20"
# implements:
#   - "design.action-items-into-question-registry~9a50d987"
# @scry.entry.end
"""File action items as requests in the question registry.

The writes of a create, in order, and what an error after each undoes:
the request with its waiter (withdrawn when this call minted it, else the
waiter leaves), the block on the followup (the followup is restored), the
message (nothing to undo).
"""
from __future__ import annotations

import re
import uuid
from pathlib import Path
from typing import Optional

from agent.cli.ops import action_item as ai
from agent.cli.ops import action_requests as reg
from agent.cli.ops import followup as fu
from agent.cli.ops.followup import _parse_yaml_fm, link_header
from agent.lib import question_requests as REQ
from agent.lib import questions as Q

DECIDE_TYPES = ("pick", "go-ahead", "info")
_ASK_ID_RE = re.compile(r'^ask_id:\s*"?([0-9A-Za-z-]{6,40})"?\s*$', re.M)


def ref_name(n: int) -> str:
    return f"item:{n}"


def ask_id_of(text: str) -> Optional[str]:
    """The ask a followup's directive came from. The line is in the second
    frontmatter block, the copy of the message's header."""
    m = _ASK_ID_RE.search(text[:3000])
    return m.group(1) if m else None


def _request(spec: dict, track: Optional[str]) -> tuple[dict, list[str]]:
    """(the mint item, warnings) for one need. The link and context rules
    refuse a pick only; a go-ahead or info they would refuse is filed with
    the rule waived and a warning that names the flag."""
    from agent.lib import question_lint
    if spec.get("act"):
        # One request for everyone who needs the act: the registry gives it
        # Done, Drop and Defer, and whoever saw it done may close it.
        links = spec["links"]
        # No word here about who waits: that list is drawn from the registry's
        # waiters (action_request_lines), which join after this is written.
        body = "\n".join([spec["body"] or "One request for everyone who needs this.",
                          *[u for u in links if u not in spec["body"]]])
        return {"q": spec["need"], "context": body, "body": body, "kind": "do",
                "need_type": spec["need_type"], "act": spec["act"], "options": [],
                "done_by_evidence": True,
                "refs": [{"kind": "link", "id": u} for u in links]}, []
    ntype = spec["need_type"]
    kind = "decide" if ntype in DECIDE_TYPES else "do"
    body = spec["body"] if spec["body"] != spec["need"] else ""
    links = spec["links"]
    missing = [u for u in links if u not in body]
    context = f"Links: {' '.join(missing)}\n\n{body}".strip() if missing else body
    labels = [o["text"] for o in spec["options"]]
    rec = next((i for i, o in enumerate(spec["options"]) if o["key"] == spec["recommend"]), None)
    item = {"q": spec["need"], "context": context, "options": labels, "rec": rec,
            "kind": kind, "need_type": ntype, "body": body, "due": spec["due"],
            "refs": [{"kind": "link", "id": u} for u in links],
            "done_by_evidence": kind == "do" and ntype != "test" and not labels,
            "no_link_needed": spec.get("no_link_needed"),
            "no_context_needed": spec.get("no_context_needed")}
    warnings: list[str] = []
    if ntype in ("go-ahead", "info"):
        seen = labels or (list(REQ.GO_AHEAD_OPTIONS) if ntype == "go-ahead" else [])
        ctx = context[:Q.CONTEXT_MAX]
        waived = "filed by `reflect action-item create` without it"
        if not item["no_link_needed"]:
            word = question_lint.missing_link(spec["need"], ctx, seen)
            if word:
                item["no_link_needed"] = waived
                warnings.append(f"the card names a {word} and links nothing: pass --link "
                                f"(MCP: link) with the {word}'s dashboard link")
        if not item["no_context_needed"] and question_lint.bare_context(spec["need"], ctx):
            item["no_context_needed"] = waived
            warnings.append("the card says nothing beyond the title: pass --body (MCP: body) "
                            "with what is decided, what each answer does and why")
    return item, warnings


def _hints(spec: dict, root: Path) -> list[str]:
    """A need that reads like a shared act but names none is told of it.
    It is filed as asked: it is never joined for its words."""
    if spec.get("act"):
        return []
    from agent.cli.ops import action_request_waiters as waiters
    from agent.lib import shared_acts
    said = []
    for act in shared_acts.hinted(spec["need"]):
        n = waiters.open_act(root, act)
        how = f"join question {n}" if n else "file it"
        said.append(f"this reads like {act}: {how} with `--act {act}` (MCP: act), so one "
                    "request serves everyone who waits")
    return said


def _numbers_for(rid: str, root: Path) -> list[int]:
    with Q._reader(root) as c:
        return [r[0] for r in c.execute("SELECT n FROM question WHERE rid=?", (rid,))]


def _file_one(entry: dict, root: Path, waiter: Optional[dict]) -> None:
    """Mint or join the request of ``entry`` and record its waiter."""
    spec, rid = entry["spec"], f"action-item-create:{uuid.uuid4().hex}"
    entry["rid"] = rid
    if waiter:
        res = REQ.file(entry["item"], waiter, request_id=rid, root=root)
    else:
        res = Q.mint(entry["item"], request_id=rid, root=root)[0]
    n = int(res["n"])
    entry.update(n=n, minted=not (res.get("existing") or res.get("replayed")))
    doc = reg.doc_of(root, n)
    if not reg.is_request(doc):         # joined a question posed on its own
        Q.link(n, {"need_type": spec["need_type"], "body": entry["item"]["body"],
                   "refs": entry["item"]["refs"]}, root=root)
        doc = reg.doc_of(root, n)
    entry["doc"] = doc
    spec["options"] = [{"key": o["key"], "text": o["label"]} for o in doc["options"]]
    spec["recommend"] = doc.get("rec")


def _message_for(entries: list[dict]) -> tuple[str, str, str]:
    blocks = []
    for e in entries:
        s, n = e["spec"], e["n"]
        lines = [f"### question {n} — {s['need']}", "", s["body"] or s["need"], ""]
        if s["options"]:
            lines += [f"Question {n}: answer with an option letter, or in words.", ""]
        else:
            lines += [f"Question {n}: answer in words.", ""]
        lines += ai._options_block(s["options"], s["recommend"])
        if s["links"]:
            lines += ["Links:"] + [f"- {u}" for u in s["links"]]
        if e.get("followup_ref"):
            lines += ["", f"Blocks: {e['followup_ref']}"]
        blocks.append("\n".join(lines).rstrip() + "\n")
    names = ", ".join(f"question {e['n']}" for e in entries)
    if len(entries) == 1:
        subject = f"Action item question {entries[0]['n']}: {entries[0]['spec']['need']}"
    else:
        subject = f"{len(entries)} action items: {names}"
    from agent.lib.subject_fit import fit_subject
    summary = (f"{len(entries)} action item(s) need you: {names}. Answer on the Action Items "
               "page, or say the letters; the blocked track is released by your answer.")
    return fit_subject(subject), summary, "\n".join(blocks)


def create(needs: list[dict], track: Optional[str], followup: Optional[str],
           followup_track: Optional[str], instance: Optional[int], tracks_dir,
           questions_root) -> dict:
    td = ai._tracks(tracks_dir)
    root = Path(questions_root) if questions_root else reg.root_of(td)
    specs = []
    for raw in needs:
        spec = ai._normalise_need(raw, followup)
        spec["criteria"] = " ".join(str(raw.get("criteria") or "").split())
        specs.append(spec)
    owner = followup_track or track
    fu_inst = fu_path = fu_ref = None
    fu_hdr: dict = {}
    ask_id = None
    if followup:
        if not owner:
            raise ai.ItemError("argument", "--followup needs --track (or $REFLECT_TRACK)")
        fu_inst, fu_path = ai._resolve_followup(owner, followup, instance, tracks_dir)
        fu_ref = f"fu:{owner}/{followup}"
        text = fu_path.read_text(errors="replace")
        fu_hdr = link_header(text)
        ask_id = ask_id_of(text)
    entries: list[dict] = []
    warnings: list[str] = []
    for spec in specs:
        warnings += _hints(spec, root)
        item, warned = _request(spec, track)
        warnings += [f"{spec['need']}: {w}" for w in warned]
        entries.append({"spec": spec, "item": item, "followup_ref": fu_ref})
    held = None
    msg = None
    try:
        for e in entries:                           # 1. the requests and waiters
            waiter = fu_ref and {"followup": fu_ref, "instance": fu_inst,
                                 "work": e["spec"]["work"], "criteria": e["spec"]["criteria"],
                                 "ask_id": ask_id}
            e["waiter"] = waiter
            try:
                _file_one(e, root, waiter)
            except Exception as exc:  # noqa: BLE001 - whatever the registry raises
                raise ai.ItemError("question_registry",
                                   f"could not register the request: {exc}") from exc
        ids = [ref_name(e["n"]) for e in entries]
        if followup:                                # 2. the block
            blocked_path = (fu_path if fu_path.parent.name == fu.BLOCKED_SUBDIR_NAME
                            else fu_path.parent / fu.BLOCKED_SUBDIR_NAME / followup)
            waiting = fu.waiting_on_entries(fu_hdr.get("waiting_on"))
            numbers = fu.question_numbers(fu_hdr.get(fu.QUESTIONS_KEY))
            numbers += [e["n"] for e in entries if e["n"] not in numbers]
            held = {"path": fu_path, "before": fu_path.read_bytes(), "left": None,
                    "blocked": False, "blocked_path": blocked_path, "track": owner,
                    "instance": fu_inst, "waiting_on": waiting, "ids": ids}
            blocked = fu.block_followup(
                followup, track=owner, instance=fu_inst, tracks_dir=tracks_dir,
                questions=numbers, record_waiter=False,
                waiting_on=waiting + ([ai.ORIGINATOR] if ai.ORIGINATOR not in waiting else []),
                needs=[f"question {e['n']}: {e['spec']['need']}" for e in entries])
            if not blocked.get("ok"):
                held["left"] = held["before"]
                raise ai.ItemError(blocked.get("error", "io_error"),
                                   f"the followup was not blocked: {blocked.get('message')}")
            held["blocked"] = True
            held["left"] = blocked_path.read_bytes()
        sendable = [e for e in entries if e["spec"]["need_type"] != "reminder"
                    and not (e["spec"].get("act") and not e["minted"])]
        if sendable:                                # 3. the message
            subject, summary, body = _message_for(sendable)
            from agent.cli.ops.track import send_to_track
            try:
                msg = send_to_track(
                    ai.ORIGINATOR, body, tracks_dir=tracks_dir, sender=track or "reflect",
                    kind="request", subject=subject, summary=summary, question=False,
                    extra_frontmatter={"action_items": [ref_name(e["n"]) for e in sendable]})
            except Exception as exc:  # noqa: BLE001 - a raise is a send that failed
                msg = {"ok": False, "message": f"{type(exc).__name__}: {exc}"}
            if not msg.get("ok"):
                raise ai.ItemError("send_failed",
                                   str(msg.get("message") or msg.get("error") or "no reason given"))
    except Exception as exc:  # noqa: BLE001 - every failure here is undone
        raise _undone(exc, entries, held, root, tracks_dir) from exc
    if msg:
        msg["msg_id"] = str(_parse_yaml_fm(
            Path(msg["inbox_path"]).read_text(errors="replace"))[0].get("id") or "")
    for e in entries:
        ai._emit("action_item.created", td, {
            "item": e["n"], "need": e["spec"]["need"], ai.NEED_TYPE_KEY: e["spec"]["need_type"],
            "track": track, "followup": fu_ref}, question=e["n"])
    joined = {ref_name(e["n"]): len(REQ.active_waiters(reg.doc_of(root, e["n"]) or {}))
              for e in entries if e["spec"].get("act") and not e["minted"]}
    if followup:                                    # closed while we were filing
        warnings += _release_if_closed(entries, root, tracks_dir)
    return {
        "ok": True, "items": [ref_name(e["n"]) for e in entries], "followup": fu_ref,
        "paths": [str(Q.log_path(root))] * len(entries),
        "questions": {ref_name(e["n"]): e["n"] for e in entries},
        "options": {ref_name(e["n"]): e["spec"]["options"] for e in entries},
        "message_id": (msg or {}).get("msg_id"),
        "message_path": (msg or {}).get("inbox_path"),
        **({"warnings": warnings} if warnings else {}),
        **({"existing": True, "waiting": joined} if joined else {}),
    }


def _release_if_closed(entries: list[dict], root: Path, tracks_dir) -> list[str]:
    """A request answered or withdrawn between its mint and the block was
    delivered to nothing: release the followup with what it holds."""
    from agent.lib import question_delivery as QD
    said = []
    for e in entries:
        doc = reg.doc_of(root, e["n"])
        if doc is None or doc["state"] == "open":
            continue
        kind, out, _note = reg.outcome_of(doc)
        res = fu.answered_question(
            e["n"], mode="release", tracks_dir=ai._tracks(tracks_dir),
            note=f"question {e['n']} closed while it was filed: {kind} {out}".strip(),
            outcome=kind if kind in ("failed", "dropped", "withdrawn") else None)
        if doc["state"] == "answered":
            QD._add_step(e["n"], {"id": "followups", "to": "followup", "mode": "release",
                                  "ok": bool(res.get("ok")), "touched": [
                                      {k: t.get(k) for k in ("track", "instance", "name", "action")}
                                      for t in res.get("touched") or []]}, root)
        said.append(f"question {e['n']} was already closed ({kind}): the followup was released")
    return said


# ── undo ─────────────────────────────────────────────────────────────────────

def _undone(exc: Exception, entries: list[dict], held: Optional[dict], root: Path,
            tracks_dir) -> "ai.ItemError":
    code = exc.code if isinstance(exc, ai.ItemError) else "io_error"
    reason = exc.message if isinstance(exc, ai.ItemError) else f"{type(exc).__name__}: {exc}"
    unsent = code == "send_failed"
    why = f"{'notice not sent' if unsent else 'create not finished'}: {reason}"
    still: list[str] = []
    if held:            # first, so a stop part way leaves no track parked
        try:
            ai._restore_followup(held, why, tracks_dir, unsent=unsent)
        except Exception as err:  # noqa: BLE001
            where = held["blocked_path"] if held["blocked_path"].exists() else held["path"]
            still.append(f"followup {held['path'].name} at {where} ({err}): "
                         f"{ai._followup_by_hand(held, unsent=unsent)}")
    undone: list[str] = []
    for e in entries:
        if "rid" not in e:
            continue
        n = e.get("n")
        try:
            if n is None:       # the mint raised: it may have recorded first
                for left in _numbers_for(e["rid"], root):
                    Q.withdraw(left, why=why, root=root)
                    undone.append(f"question {left}")
            elif e["minted"]:
                Q.withdraw(n, why=why, root=root)
                undone.append(f"question {n}")
            elif e.get("waiter"):
                REQ.waiter_left(n, e["waiter"]["followup"], why,
                                instance=e["waiter"]["instance"], root=root)
        except Exception as err:  # noqa: BLE001
            still.append(f"question {n} ({err}): run `reflect question withdraw {n}`"
                         if n is not None else
                         f"a question may be open (the registry could not be read: {err}): "
                         "run `reflect question show --open`")
    text = f"the message was not sent: {reason}\n" if unsent else f"{reason}\n"
    fix = "Change the words" if code in ("send_failed", "question_registry") else "Fix the cause"
    if still:
        text += ("The undo did not finish. Still open: " + "; ".join(still)
                 + f". Close these by hand, then {fix.lower()} and run create again.")
    else:
        done = f"{', '.join(undone)} withdrawn" if undone else "no request was recorded"
        text += f"Nothing is left open ({done}). {fix} and run create again."
    return ai.ItemError(code, text, still_open=still,
                        items=[ref_name(int(u.split()[1])) for u in undone])


# ── a followup that is closed ────────────────────────────────────────────────

def followup_closed(td: Path, track: str, name: str, *, instance: Optional[int],
                    reason: str) -> list[str]:
    """Record that the closed followup no longer waits. A request with no
    waiter left is withdrawn as moot; returns those as ``item:<n>``."""
    root = reg.root_of(td)
    ref = f"fu:{track}/{name}"
    moved = reg.moved_files(td)
    withdrawn = []
    for n, doc in sorted(reg.docs(root).items()):
        if doc["state"] != "open":
            continue
        mine = [w for w in REQ.active_waiters(doc) if w["followup"] == ref
                and (instance is None or (w.get("instance") or 0) == (instance or 0))]
        if not mine:
            continue
        for w in mine:
            REQ.waiter_left(n, ref, reason, instance=w.get("instance"), root=root)
        doc = reg.doc_of(root, n)
        if REQ.active_waiters(doc) or not reg.is_request(doc):
            continue
        # A record posed on its own stays open when a hand block leaves it.
        if all(w.get("by_hand") for w in doc.get("waiters") or []):
            continue
        Q.withdraw(n, reason="moot", why=reason, root=root)
        num = reg.number_of(doc, moved.get(n, (None, None))[1])
        found = ai._find_followup_file(td, ref)
        if found:
            line = f"- {label(num, n)}: withdrawn ({reason})"
            ai._append_outcome_line(found[0], num, line, label(num, n))
        ai._emit("action_item.withdrawn", td, {
            "item": num, "need": doc["q"], ai.NEED_TYPE_KEY: doc.get("need_type"),
            "track": track, "followup": ref}, outcome=reason, via="system")
        withdrawn.append(ref_name(num))
    return withdrawn


def label(num: int, n: int) -> str:
    """How a followup names a request: a moved item keeps ``item:<n>``."""
    return f"question {n}" if num == n else f"item:{num}"

# @scry.entry
# id: code.action-migrate~a3c37c6a
# kind: code
# status: active
# weight: 0.6
# tags: ["scope:cli", "cli", "topic:action-items", "action-items",
#        "topic:question-registry", "question-registry", "migration"]
# summary: >
#   `reflect action-item migrate [--dry-run]` (action-items plan unit U2):
#   moves every open item file left from before action items became
#   registry requests into the question registry, oldest first. A pick keeps its question; any other item is
#   minted and keeps item:<n>. The item file is marked moved. Safe to run
#   twice. Also: moved_to, outcome_kind moved, legacy keys, upgrading.
# rationale: >
#   One run moves the open items without renumbering anything the
#   originator has been shown.
# applies: >
#   upgrading an install that still has open item files, finding what
#   happened to an item file marked moved
# seeded_questions:
#   - "How are open action items moved into the question registry?"
#   - "reflect action-item migrate dry run"
# depends_on:
#   - "code.action-requests-read~5c45cc4c"
# implements:
#   - "design.action-items-into-question-registry~9a50d987#4"
# @scry.entry.end
"""Move the open action items into the question registry."""
from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Optional

from agent.cli.ops import action_item as ai
from agent.cli.ops import action_requests as reg
from agent.cli.ops import followup as fu
from agent.cli.ops.action_request_file import ask_id_of
from agent.cli.ops.followup import link_header
from agent.lib import question_requests as REQ
from agent.lib import questions as Q

_KIND = {"test": "do", "key": "do", "drop": "do", "reminder": "do"}


def _open_items(td: Path) -> list[tuple[Path, dict]]:
    rows = [(p, h) for p, h, done in ai._scan(td, completed=False)
            if str(h.get("item")).isdigit()]
    rows.sort(key=lambda r: int(r[1]["item"]))
    return rows


def _fields(path: Path, hdr: dict) -> dict:
    _fm, body = ai._read_fm(path)
    body = body.strip()
    need = str(hdr.get("need") or "")
    links = [str(x) for x in hdr.get("links") or []]
    ntype = hdr.get(ai.NEED_TYPE_KEY)
    return {"need": need, "need_type": ntype, "kind": _KIND.get(ntype, "decide"),
            "body": "" if body == need else body,
            "refs": [{"kind": "link", "id": u} for u in links],
            "options": [o for o in hdr.get("options") or [] if isinstance(o, dict)],
            "recommended": hdr.get("recommended"), "links": links}


def _mint(n: int, hdr: dict, f: dict, root: Path) -> int:
    """The record of an item that has none, under the filing track's name."""
    labels = [o["text"] for o in f["options"]]
    rec = next((i for i, o in enumerate(f["options"]) if o["key"] == f["recommended"]), None)
    missing = [u for u in f["links"] if u not in f["body"]]
    context = f"Links: {' '.join(missing)}\n\n{f['body']}".strip() if missing else f["body"]
    track = hdr.get("track")
    item = {"q": f["need"], "context": context, "options": labels, "rec": rec,
            "kind": f["kind"], "need_type": f["need_type"], "body": f["body"],
            "due": str(hdr["due"]) if hdr.get("due") else None, "refs": f["refs"],
            "done_by_evidence": f["kind"] == "do" and f["need_type"] != "test" and not labels,
            "by": {"kind": "track", "track": track} if track else None,
            # a registry key is never one of the item's typed letters, so a
            # typed letter and a card's button stay two different things
            "avoid": [o["key"] for o in f["options"]]}
    return int(Q.mint(item, request_id=f"migrate-item:{n}", importing=True, root=root)[0]["n"])


def _followup(td: Path, ref: Optional[str]):
    return ai._find_followup_file(td, ref) if ref else None


def _close_file(td: Path, path: Path, hdr: dict, *, kind: str, out: str, why: str) -> None:
    """Close an item file whose question was answered or withdrawn before
    the move: the followup gets its line and is released, the file moves to
    ``.completed/``."""
    found = _followup(td, hdr.get("followup"))
    n = int(hdr["item"])
    if found:
        ai._append_outcome_line(found[0], n, ai._followup_line(hdr, kind, out))
    now = fu._utc_now()
    fu._write_frontmatter_field(path, "outcome", ai._q(out or kind))
    fu._write_frontmatter_field(path, "outcome_kind", kind)
    fu._write_frontmatter_field(path, "completed_at", now)
    fu._write_frontmatter_field(path, "completed_via", "system")
    dst = ai._done_dir(td) / path.name
    dst.parent.mkdir(parents=True, exist_ok=True)
    path.replace(dst)
    if found and found[1] == "blocked":
        fu.release(found[0], track=found[3], instance=found[2], condition=why,
                   evidence=f"item:{n}", tracks_dir=td)


def _move_one(td: Path, root: Path, path: Path, hdr: dict) -> str:
    """Move one open item; returns what was done with it."""
    n = int(hdr["item"])
    f = _fields(path, hdr)
    asked = hdr.get("question")
    doc = reg.doc_of(root, int(asked)) if asked else None
    if doc is not None and doc["state"] == "withdrawn":
        _close_file(td, path, hdr, kind="withdrawn", out="its question was withdrawn",
                    why="action items withdrawn")
        return f"question {asked} was withdrawn: the item is withdrawn, not moved"
    if doc is not None and doc["state"] == "answered":
        ans = (doc.get("answers") or [{}])[-1]
        keys = ans.get("keys") or []
        kind = "letter" if keys else "text"
        out = ",".join(keys) if keys else str(ans.get("text") or f"question {asked} answered")
        _close_file(td, path, hdr, kind=kind, out=out, why="action items complete")
        return f"question {asked} is already answered: the item is completed ({out})"
    if doc is not None:
        qn, said = int(doc["n"]), f"keeps question {doc['n']}"
    else:
        qn = _mint(n, hdr, f, root)
        said = f"minted as question {qn}"
        doc = reg.doc_of(root, qn)
    # The letters a track typed stay readable: {typed: the registry's}.
    keys = {o["key"]: d["key"] for o, d in zip(f["options"], doc.get("options") or [])
            if o["key"] != d["key"]}
    legacy = {"item": n, **({"keys": keys} if keys else {})}
    Q.link(qn, {"need_type": f["need_type"], "body": f["body"], "refs": f["refs"],
                "legacy": legacy}, root=root)
    found = _followup(td, hdr.get("followup"))
    if found and found[1] != "done":
        fu_path, _state, instance, _track = found
        text = fu_path.read_text(errors="replace")
        REQ.add_waiter(qn, {"followup": hdr["followup"], "instance": instance,
                            "work": hdr.get(ai.WORK_KEY), "ask_id": ask_id_of(text)}, root=root)
        fm = link_header(text)
        numbers = fu.question_numbers(fm.get(fu.QUESTIONS_KEY))
        if qn not in numbers:
            fu._write_frontmatter_field(fu_path, fu.QUESTIONS_KEY,
                                        fu.format_questions(numbers + [qn]))
    until = hdr.get("deferred_until")
    if until:
        try:
            REQ.defer(qn, ai._utc_text(until), root=root)
            said += f", deferred until {ai._utc_text(until)}"
        except Q.QuestionError:
            pass                        # the time has passed: it shows now
    fu._write_frontmatter_field(path, "moved_to", str(qn))
    fu._write_frontmatter_field(path, "outcome", "moved")
    fu._write_frontmatter_field(path, "outcome_kind", reg.MOVED)
    fu._write_frontmatter_field(path, "completed_at", fu._utc_now())
    dst = ai._done_dir(td) / path.name
    dst.parent.mkdir(parents=True, exist_ok=True)
    path.replace(dst)
    return said


def migrate(*, dry_run: bool = False, tracks_dir=None, questions_root=None) -> dict:
    td = ai._tracks(tracks_dir)
    root = Path(questions_root) if questions_root else reg.root_of(td)
    items, warnings = [], []
    for path, hdr in _open_items(td):
        n, ntype = int(hdr["item"]), str(hdr.get(ai.NEED_TYPE_KEY) or "")
        if dry_run:
            said = (f"keeps question {hdr['question']}" if hdr.get("question")
                    else "would be minted")
        else:
            try:
                said = _move_one(td, root, path, hdr)
            except Exception as exc:  # noqa: BLE001 - one bad item does not stop the rest
                warnings.append(f"item:{n} was not moved: {type(exc).__name__}: {exc}")
                continue
        items.append({"id": f"item:{n}", "need_type": ntype, "said": said})
    # Followups blocked before a block recorded its waiter.
    from agent.cli.ops import action_request_waiters
    try:
        waiters = action_request_waiters.backfill(td, root, dry_run=dry_run)
    except Exception as exc:  # noqa: BLE001
        waiters = []
        warnings.append(f"waiters were not backfilled: {type(exc).__name__}: {exc}")
    return {"ok": not warnings, "dry_run": dry_run, "items": items, "total": len(items),
            "waiters": waiters,
            "by_need_type": dict(Counter(x["need_type"] for x in items)),
            "warnings": warnings,
            **({"error": "io_error", "message": "; ".join(warnings)} if warnings else {})}

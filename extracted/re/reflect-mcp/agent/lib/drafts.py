# @scry.entry
# id: code.directive-drafts~6e3a9c15
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:directive-draft", "directive-draft", "topic:track-send", "track-send",
#        "topic:voice", "voice", "scope:lib", "lib", "reflect-draft"]
# summary: >
#   Directive drafts as files the originator can open on the dashboard before they are sent. Each draft
#   is agent/drafts/directives/<timestamp>-<slug>.md: a scry marker (status draft, the target track,
#   subject, summary and question numbers in extras), a header block, then the directive body under
#   a "***" rule. send() sends the body the file holds at that moment through
#   send_to_track and marks the file sent with the message's /msg/<id> link; drop() marks it dropped
#   with a reason; nothing is deleted. send() also withdraws, as moot, an open
#   "Should I send ...?" question whose only linked draft is the one sent. Used by `reflect draft` and the MCP tool `draft`. Also: draft
#   directive file, save draft, send draft, unsent drafts, drop draft, read-back link, /scry draft page,
#   question 945.
# rationale: >
#   A draft lived only inside an ask's answer and a cut PENDING block, so the originator could not read
#   the whole directive on a phone before saying "send it" (question 945, 2026-12-26).
# applies: >
#   saving a directive draft, sending or dropping a draft, changing the draft file format, listing
#   unsent drafts
# seeded_questions:
#   - "Where are directive drafts saved?"
#   - "How does `reflect draft send` send a draft?"
#   - "What marks a draft as sent?"
#   - "Why was a send question withdrawn as moot?"
# @scry.entry.end
"""Directive drafts as files under agent/drafts/directives/."""
from __future__ import annotations

import fcntl
import logging
import os
import re
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator, Optional

import yaml

from agent.lib.dashboard_url import dashboard_url
from agent.lib.root import resolve_project_root

_log = logging.getLogger(__name__)

# A rule the page draws between the header and the directive. Not an HTML
# comment: the dashboard's renderer shows one as text.
BODY_MARK = "***"
ID_PREFIX = "internal.directive-draft-"
_SEND_OFFER = re.compile(r"\s*(?:should i|shall i|do you want me to|want me to) send\b", re.I)
_DRAFT_IN_TEXT = re.compile(r"internal\.directive-draft-[A-Za-z0-9_.-]+?~[0-9a-f]{8}")
_MARKER = re.compile(r"\A<!-- @scry\.entry\n(.*?)\n@scry\.entry\.end -->\n", re.S)


class DraftError(Exception):
    """A draft could not be saved, sent or dropped. ``code`` names why."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def drafts_dir(root: Optional[Path] = None) -> Path:
    return (root or resolve_project_root()) / "agent" / "drafts" / "directives"


def link(draft_id: str) -> str:
    """The draft's page on the dashboard."""
    return f"{dashboard_url()}/scry/{draft_id}"


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _slug(subject: str, limit: int = 40) -> str:
    words = re.sub(r"[^a-z0-9]+", "-", subject.lower()).strip("-")
    return words[:limit].rstrip("-") or "directive"


def _write(path: Path, text: str) -> None:
    """Write whole, so a reader never sees half a draft."""
    tmp = path.with_name(f".{path.name}.{os.getpid()}-{secrets.token_hex(4)}.tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _taken(root: Path, draft_id: str) -> bool:
    db = root / ".scry" / "data" / "project.db"
    if not db.is_file():
        return False
    try:
        conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=2.0)
        try:
            return conn.execute("SELECT 1 FROM scry__doc WHERE id = ?", (draft_id,)).fetchone() is not None
        finally:
            conn.close()
    except sqlite3.Error:
        return False


def _mint(root: Path, slug: str) -> str:
    """A scry id as scry mints one (prefix~8 hex), checked against the index."""
    while True:
        draft_id = f"{ID_PREFIX}{slug}~{secrets.token_hex(4)}"
        if not _taken(root, draft_id):
            return draft_id


def _clean(value: Any) -> str:
    """One line of marker text that cannot close the comment or the marker."""
    text = " ".join(str(value or "").split())
    return text.replace("-->", "- >").replace("@scry.", "@ scry.")


def _render(meta: dict, body: str) -> str:
    x = meta["extras"]
    state = x["lifecycle"]
    to = x["draft_to"]
    head = {
        "draft": f"**Directive draft to {to}, not sent.**",
        "sent": f"**Directive sent to {to}** at {x.get('sent_at', '')}: [the message]({x.get('sent_link', '')})",
        "dropped": f"**Directive draft to {to}, dropped** at {x.get('dropped_at', '')}: {x.get('dropped_reason', '')}",
    }[state]
    lines = [head, f"Subject: {x['draft_subject']}"]
    if x.get("draft_summary"):
        lines.append(f"Summary: {x['draft_summary']}")
    if x.get("draft_questions"):
        lines.append(f"Answers question {x['draft_questions']}.")
    header = "\n".join(f"> {ln}  " for ln in lines)
    marker = yaml.safe_dump(meta, sort_keys=False, allow_unicode=True, width=100)
    return f"<!-- @scry.entry\n{marker}@scry.entry.end -->\n\n{header}\n\n{BODY_MARK}\n\n{body.strip()}\n"


def _meta(draft_id: str, x: dict) -> dict:
    state, to, subject = x["lifecycle"], x["draft_to"], x["draft_subject"]
    said = {"draft": "not sent", "sent": "sent", "dropped": "dropped"}[state]
    return {
        "id": draft_id,
        "kind": "internal",
        # status says whether the document is current; lifecycle where the draft is.
        "status": {"draft": "draft", "sent": "active", "dropped": "deprecated"}[state],
        "weight": 0.4,
        "tags": ["topic:directive-draft", "directive-draft", f"to:{to}", to],
        "summary": _clean(f"Directive draft to {to}, {said}: {subject}. {x.get('draft_summary', '')} "
                          "Also: directive draft, read-back, unsent directive."),
        "applies": "reading, sending or dropping this directive draft",
        "extras": x,
    }


def read(path: Path) -> Optional[dict]:
    """{id, path, extras, body} of a draft file; None when it is not one."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return None
    m = _MARKER.match(text)
    parts = text[m.end():].split(f"\n{BODY_MARK}\n", 1) if m else []
    if len(parts) != 2:
        return None
    try:
        meta = yaml.safe_load(m.group(1))
        x = dict(meta["extras"])
        draft_id = str(meta["id"])
        if not (x.get("draft_to") and x.get("lifecycle")):
            return None
    except (yaml.YAMLError, KeyError, TypeError, ValueError):
        return None
    return {"id": draft_id, "path": path, "extras": x, "body": parts[1].strip()}


def _all(root: Optional[Path]) -> list[dict]:
    d = drafts_dir(root)
    if not d.is_dir():
        return []
    return [x for x in (read(p) for p in sorted(d.glob("*.md"))) if x]


def find(ref: str, root: Optional[Path] = None) -> dict:
    """A draft by its scry id, the id's 8 hex digits or its file name."""
    want = str(ref or "").strip().rsplit("/", 1)[-1]
    hits = [d for d in _all(root)
            if want and (d["id"] == want or d["id"].endswith(f"~{want}") or d["path"].name in (want, f"{want}.md"))]
    if len(hits) != 1:
        raise DraftError("draft_not_found", f"no draft named {ref!r}; see `reflect draft list --all`")
    return hits[0]


def _public(d: dict) -> dict:
    x = d["extras"]
    return {
        "id": d["id"], "to": x["draft_to"], "subject": x["draft_subject"], "summary": x.get("draft_summary", ""),
        "state": x["lifecycle"], "created": x.get("draft_created", ""), "path": str(d["path"]),
        "link": link(d["id"]), "href": f"/scry/{d['id']}", "sent_link": x.get("sent_link"),
        "closed_at": x.get("sent_at") or x.get("dropped_at") or "",
        "questions": x.get("draft_questions", ""),
    }


def list_drafts(include_closed: bool = False, root: Optional[Path] = None) -> list[dict]:
    """Unsent drafts, newest first; with ``include_closed`` the sent and dropped ones too."""
    rows = [_public(d) for d in _all(root) if include_closed or d["extras"]["lifecycle"] == "draft"]
    rows.sort(key=lambda r: (r["created"], r["id"]), reverse=True)
    return rows


@contextmanager
def _locked(root: Optional[Path]) -> Iterator[None]:
    """One writer at a time, so two "send it"s cannot send a draft twice."""
    d = drafts_dir(root)
    d.mkdir(parents=True, exist_ok=True)
    with open(d / ".lock", "w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        yield


def _open_draft(ref: str, root: Optional[Path]) -> dict:
    d = find(ref, root)
    state = d["extras"]["lifecycle"]
    if state != "draft":
        raise DraftError(f"draft_{state}", f"{d['id']} is already {state}; it takes no change")
    return d


def _refuse_secrets(*texts: str) -> None:
    from agent.cli.ops.track import _secret_names_in  # noqa: PLC0415
    leaked = _secret_names_in(*texts)
    if leaked:
        raise DraftError("secret_value_in_draft",
                         f"the draft holds the value of secret(s) {', '.join(leaked)}; name the secret instead")


def save(to: str, body: str, subject: str, summary: str = "", *, kind: str = "request",
         sender: str = "originator", questions: Optional[list[int]] = None, ask_id: str = "",
         replace: str = "", root: Optional[Path] = None) -> dict:
    """Write a draft (or, with ``replace``, write new text into an unsent one)."""
    to, subject, body = (to or "").strip(), _clean(subject), (body or "").strip()
    if not (re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", to) and subject and body):
        raise DraftError("draft_incomplete", "a draft needs a track, a subject and a body")
    _refuse_secrets(subject, summary or "", body)
    base = root or resolve_project_root()
    if not (base / "agent" / "runtime" / "tracks" / to).is_dir():
        raise DraftError("unknown_track", f"there is no track named {to!r}")
    with _locked(base):
        if replace:
            old = _open_draft(replace, base)
            draft_id, path, created = old["id"], old["path"], old["extras"].get("draft_created", "")
        else:
            slug, created = _slug(subject), _now()
            draft_id = _mint(base, slug)
            path = drafts_dir(base) / f"{created.replace(':', '-')}-{slug}.md"
            if path.exists():
                path = path.with_name(f"{path.stem}-{draft_id.rsplit('~', 1)[1]}.md")
        x = {
            "lifecycle": "draft", "draft_to": to, "draft_from": _clean(sender) or "originator",
            "draft_kind": kind, "draft_subject": subject, "draft_summary": _clean(summary),
            "draft_questions": ", ".join(str(int(n)) for n in questions or ()),
            "draft_ask_id": _clean(ask_id), "draft_created": created,
        }
        _write(path, _render(_meta(draft_id, x), body))
    return {"ok": True, **_public({"id": draft_id, "path": path, "extras": x})}


def send(ref: str, *, ask_id: str = "", root: Optional[Path] = None) -> dict:
    """Send the draft file's body as it is now, then mark the file sent."""
    from agent.cli.ops.track import send_to_track  # noqa: PLC0415
    base = root or resolve_project_root()
    with _locked(base):
        d = _open_draft(ref, base)
        x, body = d["extras"], d["body"]
        if not body:
            raise DraftError("draft_incomplete", f"{d['id']} has no text under its {BODY_MARK} line")
        questions = [int(n) for n in re.findall(r"\d+", str(x.get("draft_questions") or ""))]
        res = send_to_track(
            x["draft_to"], body, tracks_dir=base / "agent" / "runtime" / "tracks",
            sender=x.get("draft_from") or "originator", kind=x.get("draft_kind") or "request",
            subject=x["draft_subject"], summary=x.get("draft_summary") or None,
            ask_id=ask_id or x.get("draft_ask_id") or None, question=questions or None)
        if not res.get("ok"):
            why = res.get("violations") or res.get("error") or res.get("message")
            raise DraftError("send_refused", f"not sent: {why}")
        x.update(lifecycle="sent", sent_at=_now(), sent_link=res.get("dashboard_link") or "",
                 sent_file=Path(str(res.get("inbox_path") or "")).name)
        _write(d["path"], _render(_meta(d["id"], x), body))
    closed = _close_offer_questions(d["id"], x, base)
    return {**res, "draft": _public(d), "closed_questions": closed}


def _close_offer_questions(draft_id: str, x: dict, root: Path) -> list[int]:
    """Withdraw, as moot, each open question that only offered to send this
    draft: its sentence starts "Should I send" and the one draft it links is
    this one. No answer is recorded for the originator. Never fails the send."""
    closed: list[int] = []
    try:
        from agent.lib import questions as Q  # noqa: PLC0415
        for v in Q.list_questions("open", kind="decide", root=root)["questions"]:
            text = " ".join(str(v.get(k) or "") for k in ("q", "context", "body"))
            if not _SEND_OFFER.match(v.get("q") or "") or set(_DRAFT_IN_TEXT.findall(text)) != {draft_id}:
                continue
            why = f"the draft it offered to send was sent at {x.get('sent_at')}: {x.get('sent_link')}"
            Q.withdraw(int(v["n"]), reason="moot", why=why, root=root)
            closed.append(int(v["n"]))
    except Exception:  # noqa: BLE001 - the message is sent; a registry fault does not undo it
        _log.warning("drafts: questions offering to send %s not closed", draft_id, exc_info=True)
    return closed


def drop(ref: str, reason: str, *, root: Optional[Path] = None) -> dict:
    """Mark an unsent draft dropped; the file stays."""
    reason = _clean(reason)
    if not reason:
        raise DraftError("reason_required", "say why the draft is dropped")
    base = root or resolve_project_root()
    with _locked(base):
        d = _open_draft(ref, base)
        d["extras"].update(lifecycle="dropped", dropped_at=_now(), dropped_reason=reason)
        _write(d["path"], _render(_meta(d["id"], d["extras"]), d["body"]))
    return {"ok": True, **_public(d)}

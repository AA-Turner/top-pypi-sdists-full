# @scry.entry
# id: code.dashboard-core-inbox-thread~994480f0
# kind: code
# status: active
# weight: 0.65
# tags: ["topic:dashboard", "dashboard", "topic:inbox", "inbox",
#        "topic:reply", "reply", "topic:thread", "thread",
#        "conversation", "in_reply_to", "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   Finds the conversation around one originator-inbox message for the
#   inbox message view. conversation(root, name) reads the frontmatter
#   heads (id, from, to, at, kind, subject, in_reply_to, in_reply_to_file)
#   of every message in the originator inbox and in the inboxes of the
#   tracks the conversation touches, each with its .consumed, .read and
#   other dot folders and each track's .instances/<n>/inbox folders, so a
#   reply a track has already consumed still shows. A message's parent is
#   the message whose id, file name or file stem its in_reply_to names;
#   in_reply_to_file (written by the dashboard reply route when the
#   original has no UUID id) names a file; an originator reply with no
#   link at all and a "Re: <subject>" subject falls back to the latest
#   earlier message from that track with the same subject and no UUID id.
#   The answer is the whole tree from the root, flat and in time order,
#   with the opened message marked; only messages that are from or to the
#   originator are listed. Heads are cached by path, mtime and size.
#   Also: inbox thread, reply chain, in_reply_to walk, conversation view,
#   consumed reply lookup, in_reply_to_file, subject fallback, id-less
#   legacy messages.
# rationale: >
#   A reply written to a track's inbox is consumed and moved within
#   minutes, and the opened message reads one file, so the reply vanished
#   from the view; this finds the chain wherever the files now are.
# applies: >
#   changing how replies are found, adding a field to a conversation
#   entry, debugging a reply missing from the inbox message view,
#   changing where consumed messages are kept
# seeded_questions:
#   - "How does the inbox message view find replies?"
#   - "Why is my reply missing under the inbox message?"
#   - "What happens to a reply to a message with no id?"
#   - "inbox conversation in_reply_to lookup"
# @scry.entry.end
"""The conversation around one inbox message: the original and its replies."""
from __future__ import annotations

import os
import re
import threading
from dataclasses import dataclass
from pathlib import Path

from agent.dashboard.core import inbox as core
from agent.dashboard.core import reports as docs
from agent.lib.inbox_protocol import read_kind

ORIGINATOR = "originator"
HEAD_BYTES = 4096
MAX_ROUNDS = 6
KEYS = ("id", "from", "to", "at", "kind", "subject", "in_reply_to", "in_reply_to_file")
_LINE = re.compile(r"^(%s):[ \t]*(.*?)[ \t]*$" % "|".join(KEYS), re.M)
_UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$", re.I)
_RE_PREFIX = re.compile(r"^(?:re:\s*)+", re.I)


@dataclass(frozen=True)
class Head:
    path: Path
    name: str
    id: str
    sender: str
    to: str
    at: str
    kind: str
    subject: str
    in_reply_to: str
    in_reply_to_file: str

    @property
    def has_uuid(self) -> bool:
        return bool(_UUID.match(self.id))


_cache: dict[str, tuple[int, int, Head | None]] = {}
_lock = threading.Lock()


def _unquote(v: str) -> str:
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        inner = v[1:-1]
        return inner.replace('\\"', '"').replace("\\\\", "\\") if v[0] == '"' else inner.replace("''", "'")
    return v


def _head(path: Path, mtime: int, size: int) -> Head | None:
    key = str(path)
    with _lock:
        hit = _cache.get(key)
    if hit and hit[0] == mtime and hit[1] == size:
        return hit[2]
    head: Head | None = None
    try:
        with open(path, "rb") as f:
            text = f.read(HEAD_BYTES).decode("utf-8", "replace")
        if text.startswith("---"):
            end = text.find("\n---", 3)
            block = text[3:end] if end > 0 else text[3:]
            got = {m.group(1): _unquote(m.group(2)) for m in _LINE.finditer(block)}
            head = Head(path=path, name=path.name, id=got.get("id", ""), sender=got.get("from", ""),
                        to=got.get("to", ""), at=got.get("at", ""), kind=read_kind(got.get("kind")),
                        subject=got.get("subject", ""), in_reply_to=got.get("in_reply_to", ""),
                        in_reply_to_file=got.get("in_reply_to_file", ""))
    except OSError:
        head = None
    with _lock:
        _cache[key] = (mtime, size, head)
    return head


def _inbox_dirs(root: Path, track: str) -> list[Path]:
    """A track's inbox folders: the inbox, every dot folder in it, and the
    same for each instance's inbox."""
    base = root / "agent" / "runtime" / "tracks" / track
    inboxes = [base / "inbox"]
    inst = base / ".instances"
    try:
        inboxes += [d / "inbox" for d in sorted(inst.iterdir()) if d.is_dir()]
    except OSError:
        pass
    out: list[Path] = []
    for ib in inboxes:
        if not ib.is_dir():
            continue
        out.append(ib)
        try:
            out += [d for d in sorted(ib.iterdir()) if d.is_dir() and d.name.startswith(".")]
        except OSError:
            pass
    return out


def _scan(root: Path, tracks: set[str]) -> list[Head]:
    heads: list[Head] = []
    seen: set[str] = set()
    for t in sorted(tracks):
        for d in _inbox_dirs(root, t):
            try:
                it = os.scandir(d)
            except OSError:
                continue
            with it:
                for e in it:
                    if not e.name.endswith(".md") or e.name.startswith(".") or not e.is_file():
                        continue
                    if e.path in seen:
                        continue
                    seen.add(e.path)
                    try:
                        st = e.stat()
                    except OSError:
                        continue
                    h = _head(Path(e.path), st.st_mtime_ns, st.st_size)
                    if h is not None:
                        heads.append(h)
    return heads


def _norm_subject(s: str) -> str:
    return _RE_PREFIX.sub("", s.strip()).strip().lower()


def _sort_key(h: Head) -> tuple[str, str]:
    when = docs.parse_when(h.at)
    return (when.strftime("%Y-%m-%dT%H:%M:%S") if when else h.at, h.name)


class Index:
    """The heads of one scan, and how they link."""

    def __init__(self, heads: list[Head]):
        # The originator's messages and replies to it are the conversation;
        # mail between two tracks is not shown.
        self.heads = [h for h in heads if ORIGINATOR in (h.sender, h.to)]
        self.by_id: dict[str, Head] = {}
        self.by_file: dict[str, Head] = {}
        for h in self.heads:
            if h.id:
                self.by_id.setdefault(h.id, h)
            self.by_file.setdefault(h.name, h)
            self.by_file.setdefault(h.name[:-3], h)
        self.parent: dict[str, Head | None] = {}

    def parent_of(self, h: Head) -> Head | None:
        key = str(h.path)
        if key in self.parent:
            return self.parent[key]
        p: Head | None = None
        if h.in_reply_to:
            p = self.by_id.get(h.in_reply_to) or self.by_file.get(h.in_reply_to)
        if p is None and h.in_reply_to_file:
            p = self.by_file.get(h.in_reply_to_file)
        if p is None and not h.in_reply_to and not h.in_reply_to_file:
            p = self._by_subject(h)
        if p is not None and p.path == h.path:
            p = None
        self.parent[key] = p
        return p

    def _by_subject(self, h: Head) -> Head | None:
        """An originator reply "Re: X" sent with no link: the latest earlier
        message from the track it went to, about X, with no UUID id (the
        replies to a message that has an id carry its id)."""
        if h.sender != ORIGINATOR or h.subject[:3].lower() != "re:":
            return None
        want = _norm_subject(h.subject)
        best: Head | None = None
        for c in self.heads:
            if c.sender != h.to or c.to != ORIGINATOR or c.has_uuid:
                continue
            if _norm_subject(c.subject) != want or _sort_key(c) > _sort_key(h):
                continue
            if best is None or _sort_key(c) > _sort_key(best):
                best = c
        return best


def conversation(root: Path, name: str) -> list[dict] | None:
    """The conversation around the originator-inbox message ``name``, flat in
    time order, each entry ``{head, current, link}``; None when the message
    is not found. One entry (the message itself) when nothing links to it."""
    p = core.find_message(core.inbox_dir(root), name)
    if p is None:
        return None
    st = p.stat()
    opened = _head(p, st.st_mtime_ns, st.st_size)
    if opened is None:
        return []
    tracks = {ORIGINATOR} | {t for t in (opened.sender, opened.to) if t}
    idx = Index([])
    for _ in range(MAX_ROUNDS):
        idx = Index(_scan(root, tracks))
        cur = idx.by_file.get(opened.name) or opened
        chain = [cur]
        while (par := idx.parent_of(chain[-1])) is not None and par not in chain and len(chain) < 200:
            chain.append(par)
        found = {t for h in chain for t in (h.sender, h.to) if t}
        # Track names come from file text: keep only plain folder names.
        found = {t for t in found if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", t)}
        if found <= tracks:
            break
        tracks |= found
    top = chain[-1]
    kids: dict[str, list[Head]] = {}
    for h in idx.heads:
        par = idx.parent_of(h)
        if par is not None:
            kids.setdefault(str(par.path), []).append(h)
    tree: list[Head] = []
    stack = [top]
    while stack and len(tree) < 500:
        h = stack.pop()
        if h in tree:
            continue
        tree.append(h)
        stack += kids.get(str(h.path), [])
    tree.sort(key=_sort_key)
    return [{"head": h, "current": h.name == cur.name and h.path == cur.path,
             "link": _link(h, idx)} for h in tree]


def _link(h: Head, idx: Index) -> str:
    """How the entry is tied to its parent: id, file, subject, or root."""
    if idx.parent_of(h) is None:
        return "root"
    if h.in_reply_to:
        return "id"
    return "file" if h.in_reply_to_file else "subject"

# @scry.entry
# id: code.dashboard-thread-search~e2dfb327
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:threads", "threads", "topic:search", "search",
#        "topic:dashboard-react", "dashboard-react", "scope:dashboard", "dashboard"]
# summary: >
#   The Threads list's text search (?q= of GET /api/v1/threads). search()
#   keeps the thread rows whose title, owning track, or one of whose
#   linked messages' subject or body holds the text, case-insensitive
#   substring, before the state filters, counts and pager. A message's
#   front matter other than the subject is not searched. Message text is
#   kept in memory by file stamp (about 9 MB for 2,500 messages). Also:
#   thread search, search threads, q parameter, body search, casefold.
# rationale: >
#   The search runs on the server so the pager and the counts follow it
#   across every page, not only the rows the browser has.
# applies: >
#   changing what the Threads search matches, making it faster
# seeded_questions:
#   - "What does the Threads search match?"
#   - "threads ?q= message body search"
# @scry.entry.end
"""Text search over the Threads list."""
from __future__ import annotations

from agent.dashboard.core import followups as fups
from agent.dashboard.core import threads as core
from agent.dashboard.core.fs import FM_RE
from agent.runtime.holders import first_frontmatter

# path -> (stamp, the subject and body of the message, casefolded)
_texts: dict[str, tuple[tuple[int, int], str]] = {}


def _text(path: str) -> str:
    """A message's subject and body, casefolded; "" when unreadable."""
    stamp = fups._stamp(path)
    if stamp is None:
        _texts.pop(path, None)
        return ""
    hit = _texts.get(path)
    if hit is None or hit[0] != stamp:
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                raw = fh.read()
        except OSError:
            return ""
        subject = str(first_frontmatter(raw).get("subject", "")).strip().strip("'\"")
        front = FM_RE.match(raw)
        body = raw[front.end():] if front else raw
        hit = _texts[path] = (stamp, f"{subject}\n{body}".casefold())
    return hit[1]


def _holds(snap: core.Snapshot, row: dict, needle: str) -> bool:
    if needle in row["title"].casefold() or needle in row["track"].casefold():
        return True
    files = snap.messages.get(row["track"], {})
    for m in core.messages_of(snap.ledger[row["id"]]["extras"]):
        hit = files.get(m["stem"])
        if hit and needle in _text(hit[0]):
            return True
    return False


def search(snap: core.Snapshot, q: str) -> list[dict]:
    """The rows that hold ``q``; every row when it is blank."""
    needle = q.strip().casefold()
    if not needle:
        return snap.rows
    return [r for r in snap.rows if _holds(snap, r, needle)]

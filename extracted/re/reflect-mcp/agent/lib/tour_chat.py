# @scry.entry
# id: code.tour-chat-read~f701a7dc
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:tour-mode", "tour-mode", "topic:chat", "chat", "scope:owner-only", "owner-only"]
# summary: >
#   The originator's chat lines behind one wake, for the signed-in /tour
#   only: the wake's messages and followups are followed to the ask,
#   typed line, answered question or parent message they came from, at
#   most 3 entries, newest first. Imported by agent/dashboard/api/tour.py
#   and by nothing else; it writes nothing and never touches the air log.
#   Also: entries_for, GET /api/v1/tour/chat, chat lines on the tour.
# rationale: >
#   These lines quote the originator about matters that must not reach a
#   stream, so they stay off every public path.
# applies: >
#   changing what /tour shows of the chat behind a wake, adding a way a
#   message links to what was typed or asked
# seeded_questions:
#   - "Which chat lines led to this wake?"
#   - "tour chat panel read"
# depends_on:
#   - "design.tour-chat-lines~d8405976"
# @scry.entry.end
"""The chat lines behind a wake (design.tour-chat-lines~d8405976).

Owner only. Nothing outside ``agent/dashboard/api/tour.py`` may import
this module: the public page, the publisher and the render server must
never carry these lines (tests/test_tour_chat.py checks it).
"""
from __future__ import annotations

import datetime as dt
import glob
import json
import re
from pathlib import Path

import yaml

from agent.lib import secret_redact, tour_air

#: How many days back a wake of the air log is answered for.
AIR_DAYS = 7
MAX_ENTRIES = 3
#: in_reply_to and followup links followed at most this deep.
MAX_DEPTH = 3
_LEAD = re.compile(r"^\s*The originator says:\s*", re.I)
_MESSAGE_DIRS = ("inbox", "inbox/*", "inbox/*/*", ".instances/*/inbox", ".instances/*/inbox/*")
_FOLLOWUP_DIRS = ("followup", "followup/*")


def _front(path: Path) -> dict:
    """The first frontmatter block of a file, {} when it has none."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")[:16384]
    except OSError:
        return {}
    if not text.startswith("---"):
        return {}
    try:
        data = yaml.safe_load(text[3:].split("\n---", 1)[0])
    except yaml.YAMLError:
        return {}
    return data if isinstance(data, dict) else {}


def _find(track_dir: Path, patterns: tuple[str, ...], name: str) -> Path | None:
    for pattern in patterns:
        hits = sorted(track_dir.glob(f"{pattern}/{glob.escape(name)}"))
        if hits:
            return hits[0]
    return None


def _when(value: object) -> float:
    """Seconds since the epoch of a stamp in either of the two forms."""
    if isinstance(value, dt.datetime):
        return (value if value.tzinfo else value.replace(tzinfo=dt.timezone.utc)).timestamp()
    text = re.sub(r"T(\d\d)-(\d\d)-(\d\d)", r"T\1:\2:\3", str(value or ""))
    try:
        return _when(dt.datetime.fromisoformat(text.replace("Z", "+00:00")))
    except ValueError:
        return 0.0


def _stamp(value: object) -> str:
    at = _when(value)
    return dt.datetime.fromtimestamp(at, dt.timezone.utc).strftime(tour_air.STAMP) if at else ""


def _paragraph(text: object) -> str:
    return str(text or "").strip().split("\n\n", 1)[0].strip()


class _Links:
    def __init__(self, root: Path):
        self.root = root
        self.tracks = root / "agent" / "runtime" / "tracks"
        self.state = root / "agent" / "runtime" / "state"
        self._rows: list[dict] | None = None

    def rows(self) -> list[dict]:
        if self._rows is None:
            from agent.dashboard import voice_ledger
            self._rows = voice_ledger.read_rows(self.state / voice_ledger.LEDGER_NAME)
        return self._rows

    def _sent_in(self, row: dict, to: str, subject: str) -> bool:
        return any(isinstance(d, dict) and d.get("track") == to and d.get("subject") == subject
                   for d in row.get("directives") or [])

    def _line(self, kind: str, row: dict) -> dict:
        text = str(row.get("text") or "")
        return {"kind": kind, "at": _stamp(row.get("typed_at") or row.get("started_at") or row.get("at")),
                "text": _LEAD.sub("", text) if kind == "asked" else text,
                "reply": _paragraph(row.get("reply") if kind == "typed" else row.get("result"))}

    def ask(self, ask_id: str, to: str, subject: str, at: float) -> dict | None:
        rows = [r for r in self.rows() if r.get("kind") in ("ask", "addendum")
                and r.get("ask_id") == ask_id]
        if rows:
            sent = [r for r in rows if self._sent_in(r, to, subject)]
            before = [r for r in rows if _when(r.get("started_at") or r.get("at")) <= at]
            return self._line("asked", (sent or before or rows)[-1])
        # A running ask has no ledger row yet.
        try:
            jobs = json.loads((self.state / "voice-jobs.json").read_text())
            job = jobs.get(ask_id)
        except (OSError, ValueError, AttributeError):
            return None
        if not isinstance(job, dict) or not job.get("text"):
            return None
        return {"kind": "asked", "at": _stamp(at and dt.datetime.fromtimestamp(at, dt.timezone.utc)),
                "text": _LEAD.sub("", str(job["text"])), "reply": _paragraph(job.get("result"))}

    def typed(self, to: str, subject: str, at: float) -> dict | None:
        rows = [r for r in self.rows() if r.get("kind") == "chat" and self._sent_in(r, to, subject)]
        if not rows:
            return None
        return self._line("typed", min(rows, key=lambda r: abs(_when(r.get("at")) - at)))

    def question(self, n: object) -> dict | None:
        from agent.lib import questions
        try:
            view = questions.show(n=int(str(n)), root=self.root).get("question")
        except (ValueError, TypeError, questions.QuestionError):
            return None
        answers = (view or {}).get("answers") or []
        if not answers:
            return None
        last = answers[-1]
        labels = {o.get("key"): o.get("label") for o in view.get("options") or []}
        said = [str(labels.get(k) or k) for k in last.get("keys") or []]
        if last.get("text"):
            said.append(str(last["text"]))
        return {"kind": "answered", "at": _stamp(last.get("ts")), "text": "; ".join(said),
                "number": int(view["n"]), "question": str(view.get("q") or "")}

    def plan(self, plan_id: str) -> dict | None:
        from agent.lib import questions
        try:
            found = questions.list_questions("answered", root=self.root)
        except questions.QuestionError:
            return None
        for row in found.get("questions") or []:
            if any(r.get("kind") == "plan" and r.get("id") == plan_id
                   for r in row.get("refs") or []):
                return self.question(row.get("n"))
        return None

    def parent(self, msg_id: str) -> Path | None:
        from agent.lib import message_index
        if not message_index.db_path(self.tracks).is_file():
            return None  # reading must not make the index
        try:
            rows = message_index.entries(self.tracks, msg_id)
        except Exception:  # noqa: BLE001 — no index, no parent line
            return None
        for track, name in rows:
            found = _find(self.tracks / track, _MESSAGE_DIRS, name)
            if found:
                return found
        return None

    def message(self, path: Path, depth: int = 0) -> dict:
        """The entry for one delivered message, ``kind`` none when nothing
        the originator typed, asked or answered leads to it."""
        fm = _front(path)
        to, subject = str(fm.get("to") or ""), str(fm.get("subject") or "")
        at = _when(fm.get("at"))
        entry = None
        if fm.get("ask_id"):
            entry = self.ask(str(fm["ask_id"]), to, subject, at)
        entry = entry or self.typed(to, subject, at)
        if entry is None and fm.get("answers_question"):
            entry = self.question(fm["answers_question"])
        if entry is None and fm.get("plan"):
            entry = self.plan(str(fm["plan"]))
        if entry is None and fm.get("in_reply_to") and depth < MAX_DEPTH:
            above = self.parent(str(fm["in_reply_to"]))
            if above is not None:
                found = self.message(above, depth + 1)
                entry = found if found["kind"] != "none" else None
        if entry is None:
            return {"kind": "none", "at": _stamp(fm.get("at")), "subject": subject,
                    "sender": str(fm.get("from") or ""), "to": to,
                    "reason": "No chat line for this message"}
        return {**entry, "to": to, "subject": subject}


def _in_air_log(root: Path, wake: str, now: dt.datetime) -> tuple[str, int] | None:
    """(track, instance) of a wake the air log holds; a dropped one is not."""
    days = [(now - dt.timedelta(days=n)).strftime("%Y-%m-%d") for n in range(AIR_DAYS - 1, -1, -1)]
    for event in tour_air.read_span(root, days):
        if event.get("wake") == wake and event.get("type") != "drop":
            return str(event.get("track")), int(event.get("instance") or 0)
    return None


def _wake_names(root: Path, track: str, instance: int, wake: str) -> list[str]:
    """What started the wake and what it worked on: message stems and
    followup file names, from its record, or its status while it runs."""
    try:
        record = json.loads((root / "agent" / "runtime" / "wakes" / track / wake
                             / "context.json").read_text())
    except (OSError, ValueError):
        record = None
    if not isinstance(record, dict):
        base = root / "agent" / "runtime" / "tracks" / track
        if instance:
            base = base / ".instances" / str(instance)
        try:
            record = yaml.safe_load((base / "status.yaml").read_text())
        except (OSError, yaml.YAMLError):
            record = None
        if not isinstance(record, dict) or record.get("wake_id") != wake:
            return []
    names = [*(record.get("initiating_messages") or []), *(record.get("working_on") or [])]
    return list(dict.fromkeys(str(n) for n in names))


def _clean(value, secrets: Path):
    return secret_redact.redact(value, secrets)[0] if isinstance(value, str) else value


def entries_for(project_root: Path, wake: str, now: dt.datetime | None = None) -> list[dict] | None:
    """At most three entries for ``wake``, newest first; None when the air
    log does not hold the wake."""
    root = Path(project_root)
    held = _in_air_log(root, wake, now or dt.datetime.now(dt.timezone.utc))
    if held is None:
        return None
    track, instance = held
    links = _Links(root)
    track_dir = links.tracks / track
    found: list[dict] = []
    for name in _wake_names(root, track, instance, wake):
        if "/" in name:
            continue
        file = name if name.endswith(".md") else f"{name}.md"
        followup = _find(track_dir, _FOLLOWUP_DIRS + tuple(
            f".instances/*/{d}" for d in _FOLLOWUP_DIRS), file)
        if followup is not None:  # its msg_id is the message's file stem
            file = f"{_front(followup).get('msg_id')}.md"
        path = _find(track_dir, _MESSAGE_DIRS, file)
        if path is not None:
            found.append(links.message(path))
    if not found:
        found = [{"kind": "none", "at": "", "reason": "Scheduled wake"}]
    lines = [e for e in found if e["kind"] != "none"] or found
    unique = {(e["kind"], e.get("at"), e.get("text"), e.get("subject") if e["kind"] == "none" else ""): e
              for e in lines}
    newest = sorted(unique.values(), key=lambda e: e.get("at") or "", reverse=True)[:MAX_ENTRIES]
    secrets = secret_redact.secrets_dir()
    return [{k: _clean(v, secrets) for k, v in e.items()} for e in newest]

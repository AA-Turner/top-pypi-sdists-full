# @scry.entry
# id: code.tour-replay-queue~5b339674
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:tour-mode", "tour-mode", "topic:replay", "replay", "topic:redaction", "redaction"]
# summary: >
#   The /tour replay queue, worked out from the air log alone: ended wakes
#   oldest end first, the air time waiting, and the wakes to rerun, with
#   the public marks and the redactor applied again when a wake is served.
#   Nothing is stored. Also: replay, rerun candidates, queue, 24 hours,
#   10 minute age, skip short wakes, read_queue, GET /api/v1/tour/queue.
# rationale: >
#   A replay publishes a wake again later, so what was marked public or
#   not yet a saved secret when it was logged is checked a second time.
# applies: >
#   changing which wakes /tour replays or reruns, changing the replay
#   pacing numbers on the server, debugging a wake that does not replay
# seeded_questions:
#   - "Why does a wake not show in the tour replay?"
#   - "tour replay queue rerun candidates"
# depends_on:
#   - "design.tour-mode-stream~125687f0"
# @scry.entry.end
"""The /tour replay queue (design.tour-mode-stream~125687f0, "The queue").

``read_queue`` is worked out from the air log on each read; the page
remembers the ``seq`` of the last ``end`` it played and passes it back.
"""
from __future__ import annotations

import datetime as dt
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

from agent.lib import secret_redact, tour_air
from agent.lib.tour_marks import Marks
from agent.lib.tour_private import CONFIG_REL

#: A wake is queued once its end event is this old: time to pull it first.
MIN_AGE_S = 600
#: A wake that ended longer ago is not queued (it can still rerun).
MAX_AGE_S = 24 * 3600
#: The days of the air log a rerun is picked from, today included.
RERUN_DAYS = 7
RERUN_LIMIT = 500
#: Screen seconds a step stays at the normal and the fast pace.
NORMAL_STEP_S, FAST_STEP_S = 4, 2
#: The title card and the end card, together.
CARDS_S = 8
#: Over this much air waiting at the fast pace, short wakes are skipped.
SKIP_OVER_S = 3600
SHORT_STEPS = 3

STEPS = ("edit", "write", "command", "call", "commit")
_HELD = "[held back: names private or instance data]"


@dataclass
class Wake:
    wake: str
    track: str
    instance: int
    end_seq: int
    ended_at: str
    steps: int
    #: Activity words shown between steps (at most two in each gap).
    words: int
    events: list[dict]

    def air_s(self, step_s: int) -> int:
        return CARDS_S + self.steps * step_s + self.words


@dataclass
class Queue:
    enabled: bool
    next: Wake | None
    #: Air time of the queued wakes at the normal pace, in seconds.
    waiting_s: int
    reruns: list[Wake]


class _Check:
    """The marks as they are now, applied to one event."""

    def __init__(self, marks: Marks, seen: dict):
        self.marks = marks
        self.seen = seen
        self.root = str(marks.project_root)
        self.repos = {os.path.basename(r.root): r.root for r in marks.public_repos}
        self.private_names = {os.path.basename(p.rstrip("/")) for p in marks.private_repos}
        self._paths: dict[tuple, bool] = {}

    def prefetch(self, events: list[dict]) -> None:
        """Ask git once per public repo which of the events' files it
        ignores. One process a file takes minutes over a few days' log."""
        asked: dict[str, set[str]] = {}
        for e in events:
            root = self.repos.get(str(e.get("repo")))
            path = str(e.get("path") or "")
            # git refuses a whole batch for one path through a symlink;
            # such a path is left to be asked about alone.
            if root and path and e.get("type") != "commit" \
                    and os.path.realpath(os.path.join(root, path)) == os.path.join(root, path):
                asked.setdefault(root, set()).add(path)
        known: dict[tuple[str, str], bool] = {}
        for root, paths in asked.items():
            try:
                done = subprocess.run(
                    ["git", "-C", root, "check-ignore", "-z", "--stdin"],
                    input="".join(f"{p}\0" for p in paths), capture_output=True,
                    text=True, timeout=20)
            except (OSError, subprocess.SubprocessError):
                continue
            if done.returncode in (0, 1):
                ignored = set(done.stdout.split("\0"))
                known.update({(root, p): p in ignored for p in paths})
        alone = type(self.marks)._ignored
        self.marks._ignored = lambda checkout, rel: (
            known[(checkout, rel)] if (checkout, rel) in known else alone(checkout, rel))

    def _path_airs(self, repo: str, path: str, track_public: bool) -> bool:
        if repo in self.private_names:
            return False
        root = self.repos.get(repo)
        if root is None:  # a repo aired only because its track was public
            return (track_public and repo != os.path.basename(self.root)
                    and not self.marks.private.path_is_private(path, cwd=self.root))
        key = (root, path, track_public)
        if key not in self._paths:
            full = os.path.join(root, path) if path else root
            self._paths[key] = self.marks.path_airs(
                full, root, track_public, folder=os.path.isdir(full)) is not None
        return self._paths[key]

    def event(self, e: dict) -> dict | None:
        """The event as it may air now, or None."""
        kind = e.get("type")
        if kind in ("focus", "plan"):  # read_span checks their words afresh
            return self._event(e)
        seq = e.get("seq")
        if seq not in self.seen:
            self.seen[seq] = self._event(e)
        return self.seen[seq]

    def _event(self, e: dict) -> dict | None:
        kind = e.get("type")
        if kind in ("start", "stats", "end"):
            return e
        public = e.get("track") in self.marks.public_tracks
        if kind == "activity":
            return e if public else {k: v for k, v in e.items() if k != "name"}
        if kind in ("focus", "plan"):
            return e if public else None
        if kind == "commit":
            repo = str(e.get("repo"))
            listed = repo in self.repos or (public and repo not in self.private_names)
            return e if listed else None
        if e.get("repo") is not None:
            if not self._path_airs(str(e["repo"]), str(e.get("path") or ""), public):
                return None
        elif kind == "command":
            # It names no repo, so for a track no longer public there is
            # nothing to check it against: it is left out.
            command = str(e.get("command") or "")
            if (not public or self.marks.mentions_data(command)
                    or self.marks.private.command_is_private(command, self.root)):
                return None
        elif not public:
            return None
        output = e.get("output")
        if output and (self.marks.mentions_data(output)
                       or self.marks.private.text_mentions_private(output)):
            return {**e, "output": _HELD}
        return e


def _words_between_steps(events: list[dict]) -> int:
    total = gap = 0
    seen = False
    for e in events:
        if e.get("type") in STEPS:
            total += min(gap, 2) if seen else 0
            gap, seen = 0, True
        elif e.get("type") == "activity":
            gap += 1
    return total


def _wake(events: list[dict], check: _Check) -> Wake | None:
    """One ended wake from its logged events, as it may air now."""
    end = next((e for e in reversed(events) if e.get("type") == "end"), None)
    if end is None:
        return None
    kept = [out for e in events if (out := check.event(e)) is not None]
    # A track no longer public, with nothing from a public repo left: the
    # wake itself is not shown.
    if end.get("track") not in check.marks.public_tracks \
            and not any(e.get("type") in STEPS for e in kept):
        return None
    return Wake(wake=str(end.get("wake")), track=str(end.get("track")),
                instance=int(end.get("instance") or 0), end_seq=int(end.get("seq") or 0),
                ended_at=str(end.get("at")), words=_words_between_steps(kept),
                steps=sum(e.get("type") in STEPS for e in kept), events=kept)


_cache: dict[str, tuple[tuple, list[Wake]]] = {}
#: Each logged event as screened, by seq: a line of the log never changes,
#: so only new ones are checked until the config or .gitignore does.
_screened: dict[str, tuple[tuple, dict]] = {}


def _stamp(root: Path, days: list[str]) -> tuple:
    stamp: list = [*days]
    for path in (root / CONFIG_REL, *(tour_air.air_dir(root) / f"{d}.jsonl" for d in days)):
        try:
            st = path.stat()
            stamp.append((st.st_mtime_ns, st.st_size))
        except OSError:
            stamp.append(None)
    return tuple(stamp)


def _ended(root: Path, marks: Marks, now: dt.datetime) -> list[Wake]:
    """Every ended wake of the last days, oldest end first. Read again
    only when a day's file or the config changed."""
    days = [(now - dt.timedelta(days=n)).strftime("%Y-%m-%d")
            for n in range(RERUN_DAYS - 1, -1, -1)]
    stamp = _stamp(root, days)
    held = _cache.get(str(root))
    if held is None or held[0] != stamp:
        by_wake: dict[str, list[dict]] = {}
        for e in tour_air.read_span(root, days):
            if e.get("type") not in ("drop", "hush"):
                by_wake.setdefault(str(e.get("wake")), []).append(e)
        config = _stamp(root, [])
        try:
            config += (os.stat(root / ".gitignore").st_mtime_ns,)
        except OSError:
            pass
        seen = _screened.get(str(root))
        if seen is None or seen[0] != config:
            seen = _screened[str(root)] = (config, {})
        check = _Check(marks, seen[1])
        check.prefetch([e for events in by_wake.values() for e in events
                        if e.get("seq") not in check.seen])
        wakes = [w for events in by_wake.values() if (w := _wake(events, check))]
        held = _cache[str(root)] = (stamp, sorted(wakes, key=lambda w: w.end_seq))
    return held[1]


def _skip_short(queued: list[Wake]) -> list[Wake]:
    """Drop short wakes, oldest first, while too much air is waiting."""
    total = sum(w.air_s(FAST_STEP_S) for w in queued)
    kept = []
    for w in queued:
        if total > SKIP_OVER_S and w.steps < SHORT_STEPS:
            total -= w.air_s(FAST_STEP_S)
            continue
        kept.append(w)
    return kept


def _redacted(value, secrets: Path):
    if isinstance(value, str):
        return secret_redact.redact(value, secrets)[0]
    if isinstance(value, dict):
        return {k: _redacted(v, secrets) for k, v in value.items()}
    return value


def read_queue(project_root: Path, after: int = 0, wake: str = "",
               now: dt.datetime | None = None) -> Queue:
    """The next wake to replay after the ``end`` with seq ``after``, or,
    with ``wake``, that ended wake again (a rerun)."""
    root = Path(project_root)
    now = now or dt.datetime.now(dt.timezone.utc)
    try:
        marks = Marks.load(root)
    except Exception:  # noqa: BLE001 — cannot check, so air nothing
        marks = None
    if marks is None or not marks.enabled:
        return Queue(enabled=False, next=None, waiting_s=0, reruns=[])

    def ago(seconds: int) -> str:
        return (now - dt.timedelta(seconds=seconds)).strftime(tour_air.STAMP)

    old_enough = [w for w in _ended(root, marks, now) if w.ended_at <= ago(MIN_AGE_S)]
    queued = _skip_short([w for w in old_enough
                          if w.ended_at >= ago(MAX_AGE_S) and w.end_seq > after])
    if wake:
        chosen = next((w for w in old_enough if w.wake == wake), None)
    else:
        chosen = queued[0] if queued else None
    if chosen is not None:
        secrets = secret_redact.secrets_dir()
        chosen = Wake(**{**chosen.__dict__,
                         "events": [_redacted(e, secrets) for e in chosen.events]})
    reruns = sorted((w for w in old_enough if w.steps), key=lambda w: (-w.steps, w.end_seq))
    return Queue(enabled=True, next=chosen, reruns=reruns[:RERUN_LIMIT],
                 waiting_s=sum(w.air_s(NORMAL_STEP_S) for w in queued))

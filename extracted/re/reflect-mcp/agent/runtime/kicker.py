# @scry.entry
# id: code.reflect-kicker~a3d2e6e7
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:dispatch"
#   - "dispatch"
#   - "topic:event-driven"
#   - "event-driven"
#   - "topic:latency"
#   - "latency"
#   - "scope:runtime"
#   - "runtime"
#   - "kicker"
# summary: >
#   reflect-kicker polls every track's inbox folders once a second and
#   runs `reflect-dispatch --track <name>` when a new finished message
#   file appears, so a message to an idle track starts its wake in
#   seconds instead of waiting for the once-a-minute cron tick. The cron
#   stays as the backup. Controls: halt.flag and panic.flag stop it, a
#   20 s per-track floor since last-wake-start.timestamp, a 3 s
#   debounce, a mail loop guard, and no global ceiling (originator
#   question 442). The guard reads each message's id and in_reply_to: a
#   pair of tracks is paused when one thread between them changes
#   direction more than 6 times with no report in between, and frozen
#   for 10 minutes when it reaches 60 kicks in 10 minutes (originator
#   question 847); each tells the originator once.
#   Kicks are keyed on the arrival of a file name, remembered in
#   agent/runtime/locks/kicker-state.json. Log: /tmp/reflect-kicker.log.
#   Miss rate: /tmp/reflect-kick-miss.log. Also: wake kicker, event
#   driven wake, inbox poller, reflect-kicker.service, kick, chain guard,
#   mail loop guard, chain detection, thread, bounce, rate freeze, ping
#   pong, per-track floor, wake latency, dispatch --track, G4.
# rationale: >
#   A message waited about 56 s for a wake, 30 s of it for the next cron
#   tick; the kicker removes the cron wait without replacing the cron.
# applies: >
#   changing how wakes are triggered, tuning the kick floor or chain
#   guard, debugging a message that did not wake a track fast, stopping
#   the kicker
# seeded_questions:
#   - "How does a message start a wake without waiting for cron?"
#   - "How do I stop the kicker?"
#   - "Where is the kicker miss rate logged?"
#   - "reflect-kicker chain guard"
#   - "Why did the kicker pause two tracks?"
#   - "When do kicks resume after a chain pause or a freeze?"
# depends_on:
#   - "research.event-driven-wake~52065923"
# @scry.entry.end
"""reflect-kicker: starts a track's wake within about a second of its mail.

A message to an idle track used to wait for the next once-a-minute
reflect-dispatch cron tick (about 30 s on average) before work started.
The kicker watches every track's inbox folders once a second and, when
a new finished message file appears, runs ``reflect-dispatch --track
<name>``: the same routing, planning check and fire-if-signal the cron
tick runs, for that one track.  The cron tick is unchanged and is the
backup: a kick the controls below hold back, or lose, is picked up by
the next tick, and nothing is dropped.

Controls (originator decision 2026-12-21, question 442: no global
hourly ceiling; the per-track floor and the mail loop guard are the
only spend controls of this path, so both are required):

* halt.flag and panic.flag stop every kick (check_halt, before each).
* A track is not kicked within FLOOR_S of its last-wake-start.timestamp.
* A track is not kicked again within DEBOUNCE_S of its last kick, and
  not while its previous kick process is still running.
* The mail loop guard (originator decision 2026-12-24, question 847),
  described below: a chain pause and a rate freeze.  Mail it holds back
  is left in the inbox; the cron picks it up.
* A kick is for the arrival of a message file name, not for the
  presence of mail: a file the dispatcher will not consume (a track
  with manual.flag, an unfinished frontmatter) is kicked for once.

The mail loop guard.  Two tracks can answer each other for ever: a
readback, an answer to the readback, a readback of the answer.  The
guard stops kicking for such a pair, so the loop runs at the cron's
pace, and tells the originator.  It does not count kicks to find a
loop, because a pair that is working sends a lot of mail too: on
2026-12-24 architect and reflect-worker traded readbacks and addenda
for about twenty plan units and a count of 6 kicks in 10 minutes
paused them twice.

* Threads.  A sent message has an ``id:`` and, when it answers
  another, an ``in_reply_to:`` with that message's id.  A message's
  thread is the thread of the message it answers, or its own id when
  it answers none.  When the answered message was never seen by the
  kicker, that message's id is the thread.  A message with no
  ``in_reply_to`` is always its own thread, so a loop of messages with
  no reply links is not a chain; only the freeze stops it.
* Chain pause.  For each thread and pair of tracks the kicker keeps
  the run of messages since the thread's last reset.  A bounce is a
  message that goes the other way from the one before it.  When a run
  has more than CHAIN_THRESHOLD bounces, kicks for all mail between
  the pair stop.  A run is reset, and a pause it caused ends, when the
  thread gets a ``kind: report``, when it gets a message from outside
  the pair that is not from a track (the originator), or when the
  thread has had no mail between the two tracks for CHAIN_WINDOW_S.
  A request or decision that answers inside a thread (an addendum) is
  a bounce, not a reset: readback, addendum, readback is the loop.
* Why CHAIN_THRESHOLD is 6.  In the 368 threads between pairs of
  tracks from 2026-12-10 to 2026-12-24, 289 had no bounce, 73 had one,
  5 had two and 1 had three.  A full exchange (directive, readback,
  correction, readback, second correction, readback) is five.  Six is
  twice the most seen and one more than that exchange, and a loop is
  held after eight messages.
* Rate freeze.  When the kicks for one pair's mail reach FREEZE_KICKS
  in FREEZE_WINDOW_S, whatever the threads, kicks for the pair stop
  for FREEZE_HOLD_S from that kick, and the count then starts from
  zero.
* Each chain pause and each freeze sends the originator one message.
  Mail from the originator, and mail between other pairs, is kicked
  for throughout.
* All of this is in memory.  A restart of the kicker forgets the runs,
  the pauses and the freezes.

Tracks have no way to call the kicker: it has no socket, no command
and no inbox of its own; its only input is the inbox files that
tracks already write.  reflect-dispatch --track refuses to run inside
a wake (authority.md G4).
"""

from __future__ import annotations

import fcntl
import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from agent.lib.inbox_protocol import read_kind
from agent.lib.killswitch import HaltMode, check_halt
from agent.lib.root import resolve_project_root
from agent.runtime import inbox_ready
from agent.runtime.track_flags import is_human, is_manual

POLL_S = 1.0
FLOOR_S = 20.0
DEBOUNCE_S = 3.0
# A thread may change direction this many times between two tracks
# with no report in between; one more pauses the pair.  See "Why
# CHAIN_THRESHOLD is 6" in the module docstring.
CHAIN_THRESHOLD = 6
# A thread with no mail between the pair for this long starts again
# from zero, and a pause it caused ends.
CHAIN_WINDOW_S = 600.0
# This many kicks for one pair's mail in FREEZE_WINDOW_S freeze the
# pair for FREEZE_HOLD_S (originator, question 847).
FREEZE_KICKS = 60
FREEZE_WINDOW_S = 600.0
FREEZE_HOLD_S = 600.0
# How long a message id is remembered, so a late answer finds its thread.
THREAD_MEMORY_S = 86400.0
# A name that is no longer in any inbox is forgotten after this long.
FORGET_AFTER_S = 3600.0

LOCK_PATH = Path(os.environ.get("REFLECT_KICKER_LOCK", "/tmp/reflect-kicker.lock"))
LOG_PATH = Path(os.environ.get("REFLECT_KICKER_LOG", "/tmp/reflect-kicker.log"))
KICK_OUT_PATH = Path(
    os.environ.get("REFLECT_KICKER_DISPATCH_LOG", "/tmp/reflect-kick-dispatch.log")
)


_HEAD_KEYS = ("from", "id", "in_reply_to", "kind", "subject")


def _head_of(path: Path) -> dict[str, str]:
    """The frontmatter fields of a message file that the kicker reads
    (``from``, ``id``, ``in_reply_to``, ``kind``, ``subject``); a field
    the file does not have is absent."""
    out: dict[str, str] = {}
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            head = fh.read(8192)
    except OSError:
        return out
    lines = head.lstrip("\ufeff").lstrip().splitlines()
    if not lines or lines[0].strip() != "---":
        return out
    for line in lines[1:]:
        if line.strip() == "---":
            break
        key, sep, value = line.partition(":")
        if sep and key in _HEAD_KEYS and key not in out:
            out[key] = value.strip().strip("'\"")
    return out


def _sender_of(path: Path) -> str:
    """The ``from:`` of a message file, or '' when it has none."""
    return _head_of(path).get("from", "")


def _bounces(run: list) -> int:
    """How many messages of a run go the other way from the one before."""
    return sum(1 for i in range(1, len(run)) if run[i][1] != run[i - 1][1])


def _read_ts(path: Path) -> float:
    try:
        return float(path.read_text().strip())
    except (OSError, ValueError):
        return 0.0


@dataclass
class Kicker:
    """One kicker.  ``step()`` is one poll pass; ``run()`` loops on it."""

    root: Path
    spawn: Callable[[str], object] | None = None
    clock: Callable[[], float] = time.time
    floor_s: float = FLOOR_S
    debounce_s: float = DEBOUNCE_S
    chain_threshold: int = CHAIN_THRESHOLD
    chain_window_s: float = CHAIN_WINDOW_S
    freeze_kicks: int = FREEZE_KICKS
    freeze_window_s: float = FREEZE_WINDOW_S
    freeze_hold_s: float = FREEZE_HOLD_S
    log_path: Path = LOG_PATH
    notify: Callable[[str, str], None] | None = None
    state_path: Path | None = None

    # track -> {file name: time first seen}; every name here has been
    # kicked for, or deliberately left to the cron.
    seen: dict[str, dict[str, float]] = field(default_factory=dict)
    last_kick: dict[str, float] = field(default_factory=dict)
    procs: dict[str, object] = field(default_factory=dict)
    # The mail loop guard's memory (not saved; a restart forgets it).
    # message id -> (thread id, time seen)
    thread_of: dict[str, tuple[str, float]] = field(default_factory=dict)
    # (thread id, frozenset({a, b})) -> [(time, sender)] since the reset
    runs: dict[tuple, list] = field(default_factory=dict)
    # the (thread id, pair) keys whose run has paused the pair
    tripped: set = field(default_factory=set)
    # frozenset({a, b}) -> kick times inside the freeze window
    pairs: dict[frozenset, list[float]] = field(default_factory=dict)
    # frozenset({a, b}) -> the time its freeze ends
    frozen: dict[frozenset, float] = field(default_factory=dict)
    # Counts for the summary line and for tests.
    kicks: int = 0

    def __post_init__(self) -> None:
        self.tracks_dir = self.root / "agent" / "runtime" / "tracks"
        if self.state_path is None:
            self.state_path = self.root / "agent" / "runtime" / "locks" / "kicker-state.json"
        self._loaded_state = False

    # -- state ---------------------------------------------------------

    def load_state(self) -> bool:
        """Read what was kicked for.  False when there is no state file
        (the first start)."""
        self._loaded_state = True
        try:
            data = json.loads(Path(self.state_path).read_text())
        except (OSError, ValueError):
            return False
        seen = data.get("seen", {})
        if isinstance(seen, dict):
            self.seen = {
                t: {n: float(ts) for n, ts in names.items()}
                for t, names in seen.items()
                if isinstance(names, dict)
            }
        lk = data.get("last_kick", {})
        if isinstance(lk, dict):
            self.last_kick = {t: float(v) for t, v in lk.items()}
        return True

    def save_state(self) -> None:
        tmp = Path(str(self.state_path) + ".tmp")
        try:
            tmp.parent.mkdir(parents=True, exist_ok=True)
            tmp.write_text(json.dumps(
                {"seen": self.seen, "last_kick": self.last_kick}, indent=0
            ))
            os.replace(tmp, self.state_path)
        except OSError as exc:
            self.log(f"kicker-state-write-failed {exc}")

    # -- logging -------------------------------------------------------

    def log(self, msg: str) -> None:
        ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(self.clock()))
        line = f"{ts} {msg}"
        print(line, flush=True)
        try:
            with open(self.log_path, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except OSError:
            pass

    # -- scanning ------------------------------------------------------

    def _kickable_tracks(self) -> list[Path]:
        out: list[Path] = []
        try:
            names = sorted(os.listdir(self.tracks_dir))
        except OSError:
            return out
        for name in names:
            if name.startswith("."):
                continue
            td = self.tracks_dir / name
            if td.is_symlink() or not (td / "wake.md").is_file():
                continue
            if (td / "human.flag").exists():
                continue
            out.append(td)
        return out

    def _ready_names(self, track_dir: Path) -> dict[str, Path]:
        """Finished message names across the track's inbox folders."""
        out: dict[str, Path] = {}
        for d in inbox_ready.inbox_dirs(track_dir):
            for p in inbox_ready.ready_md_files(d, self.clock()):
                out.setdefault(p.name, p)
        return out

    def _last_start(self, track_dir: Path) -> float:
        best = _read_ts(track_dir / "last-wake-start.timestamp")
        inst = track_dir / ".instances"
        try:
            kids = os.listdir(inst)
        except OSError:
            kids = []
        for k in kids:
            if k.isdigit():
                best = max(best, _read_ts(inst / k / "last-wake-start.timestamp"))
        return best

    # -- the controls --------------------------------------------------

    def _guard(self, track: str, heads: list[dict], now: float) -> bool:
        """The mail loop guard for one pass over ``track``'s new mail.
        Notes each message in its thread, then says whether a kick may
        be made: True unless every new message is from a track whose
        pair with ``track`` is paused or frozen."""
        tracks = {t.name for t in self._kickable_tracks()}
        self._forget(now)
        for h in heads:
            self._chain_check(track, h, tracks, now)
        free = False
        for h in heads:
            s = h.get("from", "")
            if s == track or s not in tracks:
                free = True
                continue
            pair = frozenset((track, s))
            why = self._held_reason(pair, now)
            if why is None:
                free = True
            else:
                a, b = sorted(pair)
                self.log(f"held track={track} pair={a},{b} reason={why} "
                         f"file={h.get('name', '-')}")
        return free or not heads

    def _held_reason(self, pair: frozenset, now: float) -> str | None:
        if self.frozen.get(pair, 0.0) > now:
            return "freeze"
        for thread, p in self.tripped:
            if p == pair:
                return f"chain:{thread[:8]}"
        return None

    def _forget(self, now: float) -> None:
        """End what has run out: a thread with no mail for the window
        (and the pause it caused), a freeze past its time, and message
        ids older than THREAD_MEMORY_S."""
        for key in [k for k, run in self.runs.items()
                    if now - run[-1][0] >= self.chain_window_s]:
            self._reset(key, "quiet")
        for pair in [p for p, until in self.frozen.items() if until <= now]:
            del self.frozen[pair]
            a, b = sorted(pair)
            self.log(f"freeze-ended pair={a},{b}")
        for mid in [m for m, (_, t) in self.thread_of.items()
                    if now - t > THREAD_MEMORY_S]:
            del self.thread_of[mid]

    def _reset(self, key: tuple, why: str) -> None:
        """Start a thread's run between a pair again from nothing."""
        self.runs.pop(key, None)
        if key in self.tripped:
            self.tripped.discard(key)
            a, b = sorted(key[1])
            self.log(f"chain-pause-ended pair={a},{b} thread={key[0][:8]} "
                     f"reason={why}")

    def _chain_check(self, track: str, head: dict, tracks: set[str],
                     now: float) -> None:
        """Note one new message to ``track`` in its thread, and pause
        the pair when the thread's run has become a chain.  This looks
        at the message and its reply link; it does not count kicks."""
        mid = head.get("id") or head.get("name", "")
        parent = head.get("in_reply_to", "")
        if parent:
            thread = self.thread_of.get(parent, (parent, now))[0]
        else:
            thread = mid
        if mid:
            self.thread_of[mid] = (thread, now)
        sender = head.get("from", "")
        if not thread or not sender or sender == track:
            return
        if sender not in tracks:
            # The originator (or anything that is not a track) spoke in
            # the thread: whatever follows is not a loop of two tracks.
            for key in [k for k in self.runs if k[0] == thread]:
                self._reset(key, "outside-mail")
            return
        pair = frozenset((track, sender))
        key = (thread, pair)
        if read_kind(head.get("kind")) == "report":
            self._reset(key, "report")
            return
        run = self.runs.setdefault(key, [])
        if key in self.tripped:
            # Still bouncing while paused: keep the time of its last
            # message, which is what the quiet window is measured from.
            run[-1] = (now, sender)
            return
        run.append((now, sender))
        if self._chain_detect(thread, pair):
            self.tripped.add(key)
            a, b = sorted(pair)
            n = _bounces(run)
            self.log(f"chain-guard-tripped pair={a},{b} thread={thread[:8]} "
                     f"bounces={n}")
            self._tell_originator(*self._chain_notice(
                a, b, thread, n, sender, track, head.get("subject", "")))

    def _chain_detect(self, thread: str, pair: frozenset) -> bool:
        """True when ``thread`` has gone back and forth between the two
        tracks of ``pair`` more than chain_threshold times since its
        last reset (a report, mail from outside the pair, or a quiet
        window)."""
        return _bounces(self.runs.get((thread, pair), [])) > self.chain_threshold

    def _rate_freeze(self, track: str, senders: set[str], now: float) -> None:
        """Count a kick that was made against each pair it was for, and
        freeze a pair that has reached freeze_kicks in the window.  This
        is the backstop: it does not look at threads."""
        tracks = {t.name for t in self._kickable_tracks()}
        for s in senders:
            if s == track or s not in tracks:
                continue
            pair = frozenset((track, s))
            if self._held_reason(pair, now) is not None:
                continue  # the kick was for other mail in the same pass
            times = [t for t in self.pairs.get(pair, [])
                     if now - t < self.freeze_window_s]
            times.append(now)
            if len(times) < self.freeze_kicks:
                self.pairs[pair] = times
                continue
            self.pairs[pair] = []
            until = now + self.freeze_hold_s
            self.frozen[pair] = until
            a, b = sorted(pair)
            self.log(f"rate-freeze pair={a},{b} kicks={len(times)} "
                     f"until={time.strftime('%H:%M:%SZ', time.gmtime(until))}")
            self._tell_originator(*self._freeze_notice(a, b, len(times), until))

    # -- the notices ---------------------------------------------------

    def _chain_notice(self, a: str, b: str, thread: str, n: int,
                      frm: str, to: str, last_subject: str) -> tuple[str, str]:
        mins = int(self.chain_window_s // 60)
        last = f' The last message was "{last_subject}", from {frm} to {to}.' \
            if last_subject else f" The last message went from {frm} to {to}."
        text = (
            f"reflect-kicker stopped kicking mail between tracks {a} and {b}. "
            f"One thread between them (thread {thread[:8]}) went back and forth "
            f"{n} times in a row with no report in between; the limit is "
            f"{self.chain_threshold}.{last} Their mail still arrives: the "
            f"once-a-minute dispatch picks it up. Kicks for the pair resume "
            f"when that thread gets a report or a message from you, or has "
            f"had no mail between the two tracks for {mins} minutes."
        )
        subject = f"Kicker paused for {a} and {b} (chain loop detected, thread {thread[:8]})"
        return subject, text

    def _freeze_notice(self, a: str, b: str, n: int, until: float) -> tuple[str, str]:
        win = int(self.freeze_window_s // 60)
        hold = int(self.freeze_hold_s // 60)
        at = time.strftime("%H:%M:%S UTC on %Y-%m-%d", time.gmtime(until))
        text = (
            f"reflect-kicker froze kicks for mail between tracks {a} and {b}: "
            f"it made {n} kicks for their mail in {win} minutes, whatever the "
            f"threads. Their mail still arrives: the once-a-minute dispatch "
            f"picks it up. Kicks for the pair resume at {at}, {hold} minutes "
            f"after kick number {n}, and the count then starts from zero."
        )
        subject = f"Kicker paused for {a} and {b} (rate freeze, {n} kicks in {win} minutes)"
        return subject, text

    def _tell_originator(self, subject: str, text: str) -> None:
        subject = subject[:120]
        try:
            if self.notify is not None:
                self.notify(subject, text)
                return
            from agent.cli.ops.track import send_to_track  # noqa: PLC0415

            send_to_track(
                "originator",
                text,
                tracks_dir=self.tracks_dir,
                sender="reflect-kicker",
                kind="report",
                subject=subject,
                summary=text[:480],
            )
        except Exception as exc:  # noqa: BLE001
            self.log(f"originator-notice-failed {type(exc).__name__}: {exc}")

    # -- kick ----------------------------------------------------------

    def _spawn(self, track: str):
        if self.spawn is not None:
            return self.spawn(track)
        env = {k: v for k, v in os.environ.items() if not k.startswith("REFLECT_TRACK")}
        env.pop("REFLECT_INSTANCE", None)
        env.pop("REFLECT_WAKE_ID", None)
        env.pop("REFLECT_ASK_ID", None)
        env["REFLECT_PROJECT_ROOT"] = str(self.root)
        try:
            out = open(KICK_OUT_PATH, "a")
        except OSError:
            out = subprocess.DEVNULL
        exe = os.environ.get("REFLECT_DISPATCH_BIN") or str(
            Path.home() / ".local" / "bin" / "reflect-dispatch"
        )
        return subprocess.Popen(
            [exe, "--track", track],
            cwd=str(self.root),
            env=env,
            stdout=out,
            stderr=out,
            start_new_session=True,
        )

    def _busy(self, track: str) -> bool:
        p = self.procs.get(track)
        if p is None:
            return False
        poll = getattr(p, "poll", None)
        if poll is None or poll() is not None:
            self.procs.pop(track, None)
            return False
        return True

    def step(self) -> list[str]:
        """One poll pass.  Returns the tracks kicked."""
        now = self.clock()
        if not self._loaded_state and not self.load_state():
            # First start ever: the mail already waiting is the cron's.
            # Kicking all of it at once would start a pass for every
            # track that has an old unread file.
            for td in self._kickable_tracks():
                self.seen[td.name] = {n: now for n in self._ready_names(td)}
            self.save_state()
            self.log("first start: existing mail left to the cron tick")
        mode = check_halt(self.root)
        if mode is not HaltMode.NORMAL:
            # Nothing is kicked and nothing is marked as seen: the mail
            # is new again when the halt is lifted.
            return []
        kicked: list[str] = []
        changed = False
        present: dict[str, set[str]] = {}
        for td in self._kickable_tracks():
            track = td.name
            names = self._ready_names(td)
            present[track] = set(names)
            seen = self.seen.setdefault(track, {})
            new = {n: p for n, p in names.items() if n not in seen}
            if not new:
                continue
            if is_manual(td):
                # The dispatcher will not wake it; note the names so a
                # stuck file is not looked at again every second.
                for n in new:
                    seen[n] = now
                changed = True
                continue
            if self._busy(track):
                continue
            if now - self.last_kick.get(track, 0.0) < self.debounce_s:
                continue
            if now - self._last_start(td) < self.floor_s:
                continue
            heads = [dict(_head_of(p), name=n) for n, p in sorted(new.items())]
            senders = {h.get("from", "") for h in heads} - {""}
            allowed = self._guard(track, heads, now)
            for n in new:
                seen[n] = now
            changed = True
            if not allowed:
                continue
            if check_halt(self.root) is not HaltMode.NORMAL:
                for n in new:
                    seen.pop(n, None)
                continue
            self.procs[track] = self._spawn(track)
            self.last_kick[track] = now
            self.kicks += 1
            kicked.append(track)
            self._rate_freeze(track, senders, now)
            self.log(
                f"kick track={track} files={len(new)} "
                f"first={sorted(new)[0]} from={','.join(sorted(senders)) or '-'}"
            )
        # Forget names that left every inbox long ago.
        for track, seen in self.seen.items():
            here = present.get(track, set())
            for n in [n for n, t in seen.items()
                      if n not in here and now - t > FORGET_AFTER_S]:
                del seen[n]
                changed = True
        if changed:
            self.save_state()
        return kicked

    def run(self) -> None:
        self.log(f"reflect-kicker started root={self.root} poll={POLL_S}s "
                 f"floor={self.floor_s}s debounce={self.debounce_s}s "
                 f"chain={self.chain_threshold} bounces a thread "
                 f"(quiet {int(self.chain_window_s)}s) "
                 f"freeze={self.freeze_kicks}/{int(self.freeze_window_s)}s "
                 f"for {int(self.freeze_hold_s)}s")
        # The state file is the only memory across a restart: mail that
        # arrived while the kicker was down is new to it and is kicked.
        while True:
            t0 = time.monotonic()
            try:
                self.step()
            except Exception as exc:  # noqa: BLE001
                self.log(f"kicker-pass-error {type(exc).__name__}: {exc}")
            time.sleep(max(0.0, POLL_S - (time.monotonic() - t0)))


def _singleton() -> object | None:
    fh = open(LOCK_PATH, "a+")
    try:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fh.close()
        return None
    return fh


def main() -> None:
    if any(a in ("-h", "--help") for a in sys.argv[1:]):
        print(__doc__)
        raise SystemExit(0)
    if os.environ.get("REFLECT_TRACK"):
        print("reflect-kicker: refused inside a wake (authority.md G4)",
              file=sys.stderr)
        raise SystemExit(4)
    lock = _singleton()
    if lock is None:
        print("reflect-kicker: another kicker is running", file=sys.stderr)
        raise SystemExit(1)
    Kicker(root=resolve_project_root()).run()


if __name__ == "__main__":
    main()

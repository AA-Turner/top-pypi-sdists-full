# @scry.entry
# id: code.tour-render-push~d0c1dd64
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:tour", "tour", "topic:twitch", "twitch", "topic:render-server", "render-server", "topic:publisher", "publisher"]
# summary: >
#   The box's publisher for the Twitch tour: sends the air log to the
#   render server over SSH as one snapshot file, feed/air.json. Events are
#   held 10 minutes on the box, dropped and hushed wakes never leave, the
#   saved secrets are redacted once more, and anything that fails sends
#   "off" or nothing, so the server shows its holding card. reflect tour
#   on, off and status read and write its state file; reflect-dispatch
#   starts one pass loop a minute. Also: reflect tour off, outbound push,
#   delayed feed, stream.json, kill switch, U3, question 1503.
# rationale: >
#   The stream is public, so what leaves the box is decided on the box and
#   nothing outside connects in.
# applies: >
#   changing what the render server receives, turning the feed to the
#   stream off, debugging a holding card on the stream
# seeded_questions:
#   - "How does the tour feed reach the render server?"
#   - "How do I stop the tour stream feed?"
#   - "Why does the Twitch stream show the holding card?"
# depends_on:
#   - "design.tour-mode-stream~125687f0"
# @scry.entry.end
"""Send the held, redacted air feed from the box to the render server.

    python -m agent.lib.tour_render.push          push for about a minute

The box connects out over SSH; nothing connects into it. The stream is off
until ``reflect tour on``.
"""
from __future__ import annotations

import datetime as dt
import fcntl
import hashlib
import json
import os
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Callable, Iterator

from agent.lib import secret_redact, tour_air
from agent.lib.tour_marks import Marks

#: Seconds an event stays on the box before it may leave.
DELAY_S = 600
#: The newest events a snapshot holds, and the most bytes of them.
MAX_ITEMS = 1500
MAX_BYTES = 3_000_000
#: One run of the publisher lasts this long; the next dispatcher tick starts
#: another.
RUN_S = 55
EVERY_S = 5
#: An unchanged feed is stamped again after this long (the server shows the
#: holding card when the stamp is 45 s old).
BEAT_S = 10
REMOTE = "/var/lib/tour-render/feed/air.json"
LOG = "/tmp/reflect-tour-push.log"

#: Run on the server: replace the file whole, so a reader never sees half.
WRITE = f"cat > {REMOTE}.tmp && chmod 0644 {REMOTE}.tmp && mv -f {REMOTE}.tmp {REMOTE}"
#: Run on the server: new pushed_at, same items. The time comes on stdin.
TOUCH = (
    "python3 -c 'import json,os,sys; p=sys.argv[1]; d=json.load(open(p)); "
    "d[\"pushed_at\"]=sys.stdin.read().strip(); json.dump(d, open(p+\".tmp\",\"w\")); "
    f"os.chmod(p+\".tmp\", 0o644); os.replace(p+\".tmp\", p)' {REMOTE}"
)

Send = Callable[[str, str], None]


def _folder(root: Path) -> Path:
    return Path(root) / tour_air.STATE_REL


def read_state(root: Path) -> dict:
    """{"on", "off_at", "pushed_at", "items", "error", "ip"}; off when unreadable."""
    try:
        data = json.loads((_folder(root) / "stream.json").read_text())
    except (OSError, ValueError):
        return {"on": False}
    return data if isinstance(data, dict) else {"on": False}


def write_state(root: Path, **changes) -> dict:
    folder = _folder(root)
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "stream.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = {**read_state(root), **changes}
        tmp = folder / f"stream.json.{os.getpid()}.tmp"
        tmp.write_text(json.dumps(state))
        os.replace(tmp, folder / "stream.json")
    return state


def _stamp(now: dt.datetime) -> str:
    return now.strftime(tour_air.STAMP)


def _redactor(secrets: Path) -> Callable:
    """Cut every saved secret from a string. The secrets are read once a
    feed: secret_redact.redact looks at the folder again on every call."""
    values, pattern = secret_redact.known(secrets)
    names = dict(values)

    def cut(value):
        if pattern is None or not isinstance(value, str):
            return value
        return pattern.sub(lambda m: f"[secret:{names.get(m.group(0), 'unknown')}]", value)

    return cut


def _markdown(text: str) -> str:
    from markdown_it import MarkdownIt
    # No raw HTML: the text is a track's own focus or plan.
    return MarkdownIt("commonmark", {"html": False}).enable(["table"]).render(text)


def feed_items(root: Path, now: dt.datetime, off_at: str = "") -> list[dict]:
    """What may leave the box now, oldest first. ``off_at`` is when the
    stream was last turned off: nothing logged until then ever leaves."""
    days = [(now - dt.timedelta(days=1)).strftime("%Y-%m-%d"), now.strftime("%Y-%m-%d")]
    events = [e for day in days
              for e in tour_air.read_events(root, day, older_than_s=DELAY_S, now=now)]
    newest = _stamp(now - dt.timedelta(seconds=DELAY_S))
    cut = _redactor(secret_redact.secrets_dir())
    items: list[dict] = []
    size = 0
    for event in reversed(events):
        # read_events already left out a dropped wake's content and a hushed
        # wake's focus and plan; the markers themselves stay on the box.
        if event.get("type") in ("drop", "hush"):
            continue
        at = str(event.get("at") or "")
        if not at or at > newest or (off_at and at <= off_at):
            continue
        item = {k: cut(v) for k, v in event.items() if k != "full"}
        if item.get("type") in ("focus", "plan") and item.get("text"):
            item["html"] = _markdown(item["text"].replace("\n", "  \n"))
        size += len(json.dumps(item))
        if len(items) >= MAX_ITEMS or size > MAX_BYTES:
            break
        items.append(item)
    return items[::-1]


def build_feed(root: Path, now: dt.datetime | None = None) -> dict:
    """The snapshot to send. Off, with no items, unless the stream is on, the
    config can be read and turns the exporter on, and the log can be read."""
    now = now or dt.datetime.now(dt.timezone.utc)
    off = {"pushed_at": _stamp(now), "on": False, "delay_s": DELAY_S, "items": []}
    state = read_state(root)
    if state.get("on") is not True:
        return off
    try:
        marks = Marks.load(root)
        if marks is None or not marks.enabled:
            return off
        items = feed_items(root, now, str(state.get("off_at") or ""))
    except Exception as exc:  # noqa: BLE001 — fail closed
        _say(f"feed not built, sending off: {type(exc).__name__}")
        return off
    return {**off, "on": True, "items": items}


def _say(message: str) -> None:
    print(f"{_stamp(dt.datetime.now(dt.timezone.utc))} [tour-push] {message}", flush=True)


@contextmanager
def sender(root: Path) -> Iterator[Send]:
    """A send(command, stdin) to the render server, over one SSH key file."""
    from agent.lib.tour_render import droplet

    # private_key() would make a new key where there is none; only the
    # server's commands may do that.
    if not (Path(root) / "agent" / "secrets" / droplet.SSH_SECRET).exists():
        raise droplet.RenderError("there is no SSH key for the render server")
    ip = read_state(root).get("ip")
    if not ip:
        found = droplet.find()
        if not found or not found.get("ip"):
            raise droplet.RenderError("there is no render server")
        ip = write_state(root, ip=found["ip"])["ip"]
    with droplet.private_key() as key:
        server = droplet.Server(ip, key)
        yield lambda command, data: server.run(command, stdin=data, timeout=30)


class Pusher:
    """Sends the feed when it changed, and its time when it did not."""

    def __init__(self, root: Path, send: Send) -> None:
        self.root, self.send = root, send
        self.digest = ""
        self.sent_at = float("-inf")

    def push(self, now: dt.datetime | None = None, clock: float | None = None) -> str:
        """"sent", "touched" or "waited"."""
        folder = _folder(self.root)
        folder.mkdir(parents=True, exist_ok=True)
        with (folder / "push.lock").open("w") as lock:
            # The feed is built inside the lock, so a push that began before
            # "reflect tour off" cannot land after it.
            fcntl.flock(lock, fcntl.LOCK_EX)
            feed = build_feed(self.root, now)
            digest = hashlib.sha256(
                json.dumps([feed["on"], feed["items"]]).encode()).hexdigest()
            clock = time.monotonic() if clock is None else clock
            if digest != self.digest:
                done = "sent"
                self.send(WRITE, json.dumps(feed))
            elif clock - self.sent_at >= BEAT_S:
                done = "touched"
                self.send(TOUCH, feed["pushed_at"])
            else:
                return "waited"
        self.digest, self.sent_at = digest, clock
        write_state(self.root, pushed_at=feed["pushed_at"], items=len(feed["items"]), error=None)
        return done


def turn_off(root: Path, send: Send | None = None) -> str | None:
    """Stop the publisher and put the holding card up. None when the server
    was told; else why not (it shows the card anyway once the feed is 45 s
    old, since nothing more is sent)."""
    write_state(root, on=False, off_at=_stamp(dt.datetime.now(dt.timezone.utc)))
    try:
        if send is not None:
            Pusher(root, send).push()
        else:
            with sender(root) as live:
                Pusher(root, live).push()
    except Exception as exc:  # noqa: BLE001 — off has already happened here
        return str(exc)[:300]
    return None


def launch(root: Path) -> None:
    """Start one detached run when the stream is on."""
    if read_state(root).get("on") is not True:
        return
    with open(LOG, "a") as log:
        subprocess.Popen([sys.executable, "-m", "agent.lib.tour_render.push"],
                         cwd=str(root), start_new_session=True, stdout=log, stderr=log)


def run(root: Path, seconds: float = RUN_S, sleep=time.sleep) -> int:
    """Push every EVERY_S until ``seconds`` are up or the stream is off."""
    folder = _folder(root)
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "publisher.lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return 0  # the run before this one is still going
        end = time.monotonic() + seconds
        try:
            with sender(root) as send:
                pusher = Pusher(root, send)
                while read_state(root).get("on") is True:
                    pusher.push()
                    if time.monotonic() + EVERY_S >= end:
                        break
                    sleep(EVERY_S)
        except Exception as exc:  # noqa: BLE001 — the server's card covers it
            _say(f"push failed: {str(exc)[:300]}")
            # Look the server up again next time: it may have been rebuilt.
            write_state(root, error=str(exc)[:300], ip=None)
            return 1
    return 0


if __name__ == "__main__":
    from agent.lib.root import resolve_project_root

    raise SystemExit(run(resolve_project_root()))

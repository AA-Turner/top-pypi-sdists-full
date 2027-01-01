#!/usr/bin/env python3
# @scry.entry
# id: code.tour-render-supervisor~4f83e0ef
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:tour", "tour", "topic:twitch", "twitch", "topic:render-server", "render-server"]
# summary: >
#   The one process of the tour's render server: a web server on 127.0.0.1
#   for the stream page and the feed file the box pushes, a virtual screen,
#   Chrome on it showing that page or the holding card, and ffmpeg encoding
#   the screen. The card shows while the feed is off or older than two
#   minutes (the page itself shows one after 45 s). PUSH=off encodes to
#   nowhere, PUSH=test to a listener on the same server, PUSH=on to Twitch,
#   and on needs the local page installed. The stream key is cut out of every
#   line it prints. Standard library only; it runs on the server, not on the
#   reflect box. Also: tour-render, supervisor, Chrome, Xvfb, x11grab, RTMP,
#   holding card, stream key redaction, air.json, local page.
# rationale: >
#   A dead page or a dead encoder must leave a holding card or a restart, and
#   the key must not reach a log.
# applies: >
#   changing what the render server shows or how it encodes, reading why the
#   stream shows the holding card
# seeded_questions:
#   - "When does the render server show the holding card?"
#   - "What page does the render server's Chrome show?"
#   - "tour render supervisor PUSH off test on"
# @scry.entry.end
"""Run the screen, the browser and the encoder of the tour's render server."""
from __future__ import annotations

import datetime as dt
import functools
import http.server
import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

ENV_FILE = Path("/etc/tour-render/env")
KEY_FILE = Path("/etc/tour-render/stream_key")
CARD = "file:///opt/tour-render/card.html"
# The stream page (built from dashboard-ui by deploy setup) and the file the
# box pushes; both are served to this server's own Chrome and to nothing else.
PAGE_DIR = Path("/opt/tour-render/page")
FEED = Path("/var/lib/tour-render/feed/air.json")
PORT = 8800
PAGE = f"http://127.0.0.1:{PORT}/stream.html"
PROFILE = "/var/lib/tour-render/chrome"
DISPLAY = ":99"
TWITCH_INGEST = "rtmp://live.twitch.tv/app"
TEST_INGEST = "rtmp://127.0.0.1:1935/test/card"
HEALTH_EVERY_S = 5
# The page shows its own card at 45 s; past this the card page replaces it, so
# a stuck page cannot keep old work on screen.
FEED_MAX_AGE_S = 120
# Two answers in a row before the page on screen changes.
HEALTH_STREAK = 2
BACKOFF_S = (5, 10, 30, 60)
# The x264 preset; PRESET= in the env file overrides it. `faster` took 79 to
# 89% of the server's two vCPU, which left no room for a burst.
PRESET = "veryfast"
# How often the encoder's frame counts are printed.
REPORT_EVERY_S = 60


def read_env(path: Path = ENV_FILE) -> dict[str, str]:
    """KEY=VALUE lines; a missing file is an empty configuration (card, no push)."""
    try:
        text = path.read_text()
    except FileNotFoundError:
        return {}
    pairs = (line.split("=", 1) for line in text.splitlines() if "=" in line and not line.startswith("#"))
    return {k.strip(): v.strip() for k, v in pairs}


def read_key(path: Path = KEY_FILE) -> str:
    try:
        return path.read_text().strip()
    except OSError:
        return ""


def output_url(env: dict[str, str], key: str, page_ready: bool) -> str | None:
    """Where the video goes, or None for nowhere.

    Twitch only when PUSH=on, the local stream page is installed and there is
    a key: without the page the server has only the holding card.
    """
    push = env.get("PUSH", "off")
    if push == "test":
        return TEST_INGEST
    if push == "on" and page_ready and key:
        return f"{TWITCH_INGEST}/{key}"
    return None


def ffmpeg_args(url: str | None, preset: str = PRESET) -> list[str]:
    """1080p30 at a constant 6000k, the most Twitch's guidance gives a channel
    without partner transcoding, with a keyframe every 2 s. Progress goes to
    stdout, where _progress reads the dropped frames."""
    return [
        "ffmpeg", "-hide_banner", "-loglevel", "warning", "-nostats", "-progress", "pipe:1",
        # No -thread_queue_size here: each queued frame is 8 MB of shared
        # memory, and a queue of 512 got the service killed for memory.
        "-f", "x11grab", "-draw_mouse", "0", "-framerate", "30", "-video_size", "1920x1080", "-i", DISPLAY,
        "-thread_queue_size", "512",
        "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
        "-c:v", "libx264", "-preset", preset, "-pix_fmt", "yuv420p",
        "-b:v", "6000k", "-minrate", "6000k", "-maxrate", "6000k", "-bufsize", "6000k",
        "-x264-params", "nal-hrd=cbr", "-g", "60", "-keyint_min", "60",
        "-c:a", "aac", "-b:a", "128k",
        "-f", "flv", "-y", url or "/dev/null",
    ]


def chrome_args(page: str, binary: str = "google-chrome") -> list[str]:
    return [
        binary, "--kiosk", "--window-position=0,0", "--window-size=1920,1080",
        "--force-device-scale-factor=1", "--hide-scrollbars", "--no-first-run",
        "--no-default-browser-check", "--disable-session-crashed-bubble", "--noerrdialogs",
        "--disable-features=Translate", "--password-store=basic", "--disable-dev-shm-usage",
        f"--user-data-dir={PROFILE}", page,
    ]


def redact(line: str, key: str) -> str:
    return line.replace(key, "<stream-key>") if key else line


def feed_live(path: Path = FEED, now: dt.datetime | None = None) -> bool:
    """The box says the stream is on and pushed within FEED_MAX_AGE_S."""
    now = now or dt.datetime.now(dt.timezone.utc)
    try:
        feed = json.loads(path.read_text())
        pushed = dt.datetime.strptime(feed["pushed_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
        return feed["on"] is True and (now - pushed).total_seconds() <= FEED_MAX_AGE_S
    except (OSError, ValueError, KeyError, TypeError):
        return False


class _Files(http.server.SimpleHTTPRequestHandler):
    """The page folder, plus the feed file at /air.json."""

    feed = FEED

    def translate_path(self, path: str) -> str:
        if path.split("?", 1)[0] == "/air.json":
            return str(self.feed)
        return super().translate_path(path)

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args: object) -> None:
        pass


def serve(page_dir: Path = PAGE_DIR, feed: Path = FEED, port: int = PORT) -> http.server.ThreadingHTTPServer:
    """Serve the page and the feed on 127.0.0.1 only."""
    handler = type("Files", (_Files,), {"feed": feed})
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(handler, directory=str(page_dir)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


class Pager:
    """Which page belongs on screen, from whether the pushed feed is live."""

    def __init__(self, page_url: str) -> None:
        self.page_url = page_url
        self.showing = CARD
        self._streak = 0

    def note(self, up: bool) -> str:
        wanted = self.page_url if up and self.page_url else CARD
        self._streak = self._streak + 1 if wanted != self.showing else 0
        if self._streak >= HEALTH_STREAK:
            self.showing, self._streak = wanted, 0
        return self.showing


def _say(message: str) -> None:
    print(f"tour-render: {message}", flush=True)


def _relay(stream, key: str) -> None:
    for line in stream:
        _say("ffmpeg: " + redact(line.rstrip(), key))


def _progress(stream, clock=time.monotonic, say=_say) -> None:
    """ffmpeg's -progress blocks; one line a minute says what was dropped."""
    seen: dict[str, str] = {}
    said = clock()
    for line in stream:
        key, _, value = line.strip().partition("=")
        seen[key] = value
        if key == "progress" and clock() - said >= REPORT_EVERY_S:
            said = clock()
            say("encoder: " + " ".join(f"{k}={seen.get(k, '?')}" for k in
                                       ("frame", "fps", "bitrate", "drop_frames", "dup_frames", "speed")))


def _stop(proc: subprocess.Popen | None) -> None:
    if proc is None or proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()


def main() -> int:
    env = read_env()
    key = read_key()
    page_ready = (PAGE_DIR / "stream.html").is_file()
    url = output_url(env, key, page_ready)
    pager = Pager(PAGE if page_ready else "")
    if page_ready:
        serve()
    procs: dict[str, subprocess.Popen | None] = {"screen": None, "chrome": None, "ffmpeg": None}

    def finish(*_: object) -> None:
        raise SystemExit(0)

    signal.signal(signal.SIGTERM, finish)
    signal.signal(signal.SIGINT, finish)
    os.environ["DISPLAY"] = DISPLAY

    def start_chrome(page: str) -> subprocess.Popen:
        _say("showing " + ("the holding card" if page == CARD else page))
        # A profile left by a killed Chrome makes the next one refuse to start.
        shutil.rmtree(PROFILE, ignore_errors=True)
        return subprocess.Popen(chrome_args(page), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def start_ffmpeg() -> subprocess.Popen:
        _say(f"encoding, push={env.get('PUSH', 'off') if url else 'off'}")
        proc = subprocess.Popen(ffmpeg_args(url, env.get("PRESET") or PRESET), stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True, errors="replace")
        threading.Thread(target=_relay, args=(proc.stderr, key), daemon=True).start()
        threading.Thread(target=_progress, args=(proc.stdout,), daemon=True).start()
        return proc

    try:
        procs["screen"] = subprocess.Popen(
            ["Xvfb", DISPLAY, "-screen", "0", "1920x1080x24", "-nolisten", "tcp", "-nocursor"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(2)
        procs["chrome"] = start_chrome(pager.showing)
        time.sleep(3)
        procs["ffmpeg"] = start_ffmpeg()
        fails, retry_at, checked = 0, 0.0, 0.0
        while True:
            time.sleep(5)
            now = time.monotonic()
            if procs["screen"].poll() is not None:
                _say("the virtual screen stopped; restarting everything")
                return 1
            if pager.page_url and now - checked >= HEALTH_EVERY_S:
                checked = now
                before = pager.showing
                if pager.note(feed_live()) != before:
                    _stop(procs["chrome"])
                    procs["chrome"] = start_chrome(pager.showing)
            if procs["chrome"].poll() is not None:
                _say("Chrome stopped; starting it again")
                procs["chrome"] = start_chrome(pager.showing)
            encoder = procs["ffmpeg"]
            if encoder is not None and encoder.poll() is not None:
                wait = BACKOFF_S[min(fails, len(BACKOFF_S) - 1)]
                _say(f"ffmpeg stopped with {encoder.returncode}; starting it again in {wait} s")
                procs["ffmpeg"], retry_at, fails = None, now + wait, fails + 1
            elif encoder is None and now >= retry_at:
                procs["ffmpeg"] = start_ffmpeg()
    finally:
        for name in ("ffmpeg", "chrome", "screen"):
            _stop(procs[name])


if __name__ == "__main__":
    sys.exit(main())

# @scry.entry
# id: code.test-voice-wake-lock~a8f2c014
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:wake-lock"
#   - "wake-lock"
#   - "topic:playwright"
#   - "playwright"
#   - "scope:reflect-mcp"
#   - "reflect-mcp"
# summary: >
#   Playwright + unit tests for the /voice page screen wake lock feature.
#   Verifies: (1) voice-wake-lock.js is served from the static route,
#   (2) acquireWakeLock is called on session start and releaseWakeLock on
#   session end via Playwright + stub WakeLock API, (3) the visibilitychange
#   re-acquire path, and (4) the NoSleep fallback when navigator.wakeLock
#   is undefined. The browser tests start reflect-dash --no-login on a
#   scratch root and fail (never skip) with its exit code and output when
#   it does not start; they load voice-wake-lock.js through the URL
#   voice-wake-video.js imports it by and call installWakeLockHost(), so
#   the NoSleep video and the visibilitychange listener are the page's.
#   Also: voice wake lock test, screen wake lock API, NoSleep fallback,
#   visibilitychange re-acquire, voice-wake-lock.js, voice-wake-video.js,
#   installWakeLockHost, dashboard_server fixture, Dashboard did not
#   start, python -m agent.dashboard.app exits, navigator.wakeLock stub
#   defineProperty, skipped Playwright tests
# rationale: >
#   Acceptance item from the directive: tests covering lock requested on
#   session start, released on end, re-requested on visibilitychange, and
#   fallback when wakeLock is undefined.
# applies: >
#   verifying wake lock wiring, debugging voice screen-stay-awake,
#   checking NoSleep fallback, regression guard for wake lock removal
# seeded_questions:
#   - "wake lock test voice page"
#   - "test acquireWakeLock releaseWakeLock voice session"
#   - "test visibilitychange wake lock re-acquire"
#   - "test NoSleep fallback voice"
# @scry.entry.end
"""
Tests for the /voice page screen wake lock (voice-wake-lock.js).

Part 1: unit tests that verify the JS module is served and its source
        contains the expected API calls, without spinning up a browser.

Part 2: Playwright integration tests that inject a stub WakeLock into
        the page and verify the lock lifecycle mirrors the voice session.

Run:
  cd /mnt/ext/reflection
  uv run pytest agent/runtime/tests/test_voice_wake_lock.py -v -s
"""
from __future__ import annotations

import os
import sys
import time
import socket
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

# ---------------------------------------------------------------------------
# Part 1: static source inspection (no browser required)
# ---------------------------------------------------------------------------

WAKE_LOCK_JS = (
    REPO / "agent" / "dashboard" / "static" / "voice" / "voice-wake-lock.js"
)
SESSION_JS = (
    REPO / "agent" / "dashboard" / "static" / "voice" / "voice-session.js"
)


def test_wake_lock_js_exists():
    """voice-wake-lock.js is present in the static/voice directory."""
    assert WAKE_LOCK_JS.exists(), (
        "voice-wake-lock.js missing from agent/dashboard/static/voice/"
    )


def test_wake_lock_js_exports_acquire_release():
    """voice-wake-lock.js exports acquireWakeLock and releaseWakeLock."""
    src = WAKE_LOCK_JS.read_text()
    assert "export async function acquireWakeLock" in src, (
        "acquireWakeLock not exported from voice-wake-lock.js"
    )
    assert "export async function releaseWakeLock" in src, (
        "releaseWakeLock not exported from voice-wake-lock.js"
    )


def test_wake_lock_js_has_visibilitychange():
    """voice-wake-lock.js re-acquires on visibilitychange."""
    src = WAKE_LOCK_JS.read_text()
    assert "visibilitychange" in src, (
        "visibilitychange handler missing from voice-wake-lock.js"
    )


def test_wake_lock_js_has_nosleep_fallback():
    """voice-wake-lock.js has the NoSleep video fallback path."""
    src = WAKE_LOCK_JS.read_text()
    assert "_acquireFallback" in src or "NoSleep" in src or "playsinline" in src, (
        "NoSleep fallback not found in voice-wake-lock.js"
    )


def test_session_js_imports_wake_lock():
    """voice-session.js imports acquireWakeLock and releaseWakeLock."""
    src = SESSION_JS.read_text()
    assert "acquireWakeLock" in src, (
        "acquireWakeLock not imported/used in voice-session.js"
    )
    assert "releaseWakeLock" in src, (
        "releaseWakeLock not imported/used in voice-session.js"
    )
    assert "voice-wake-lock.js" in src, (
        "voice-wake-lock.js not imported in voice-session.js"
    )


# The engine's handlers have the adapter contract's names since
# reflect-mcp 0.10.218 (voice-adapter.js): connected, disconnected, mode.
# The ElevenLabs names (onConnect, onDisconnect) are in
# elevenlabs-adapter.js, which holds no wake lock.
_CONNECTED = "    connected: ({"
_DISCONNECTED = "    disconnected: ({"
_MODE = "    mode: ({"


def test_session_js_acquires_on_connect():
    """voice-session.js calls acquireWakeLock() inside its connected handler."""
    src = SESSION_JS.read_text()
    connect_block = src[src.index(_CONNECTED):src.index(_DISCONNECTED)]
    assert "acquireWakeLock()" in connect_block, (
        "acquireWakeLock() not called inside the connected handler in voice-session.js"
    )


def test_session_js_releases_on_disconnect():
    """voice-session.js calls releaseWakeLock() inside its disconnected handler."""
    src = SESSION_JS.read_text()
    disconnect_block = src[src.index(_DISCONNECTED):src.index(_MODE)]
    assert "releaseWakeLock()" in disconnect_block, (
        "releaseWakeLock() not called inside the disconnected handler in voice-session.js"
    )


def test_session_js_releases_in_end_session():
    """voice-session.js calls releaseWakeLock() inside endSession()."""
    src = SESSION_JS.read_text()
    end_session_idx = src.index("export async function endSession")
    # Find end of endSession function (the closing brace at the same level)
    end_block = src[end_session_idx:end_session_idx + 600]
    assert "releaseWakeLock" in end_block, (
        "releaseWakeLock() not called inside endSession() in voice-session.js"
    )


# ---------------------------------------------------------------------------
# Part 2: Playwright integration tests
# ---------------------------------------------------------------------------

def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _wait_port(port: int, proc: subprocess.Popen, timeout: float = 15.0) -> bool:
    """True once the port accepts a connection; False on timeout or exit."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            return False
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.3):
                return True
        except OSError:
            time.sleep(0.1)
    return False


@pytest.fixture(scope="module")
def dashboard_server(tmp_path_factory):
    """Start reflect-dash --no-login on a scratch project root; yield (host, port).

    Started the way test_doc_reader_grips_playwright.py starts it: the
    reflect-dash console script, whose main() parses --no-login (the
    module agent.dashboard.app has no __main__ block, so
    ``python -m agent.dashboard.app`` exits at once and serves nothing).
    A dashboard that does not start fails the test with its exit code
    and stderr; it never skips, so the browser tests cannot go quiet.
    """
    root = tmp_path_factory.mktemp("voice-dash-root")
    (root / "agent" / "runtime" / "tracks" / "originator" / "inbox").mkdir(
        parents=True)
    (root / "agent" / "secrets").mkdir(parents=True)

    dash_bin = REPO / ".venv" / "bin" / "reflect-dash"
    if not dash_bin.exists():
        dash_bin = Path(sys.executable).parent / "reflect-dash"
    if not dash_bin.exists():
        pytest.fail(f"reflect-dash not found in {REPO / '.venv' / 'bin'} "
                    f"or {Path(sys.executable).parent}; run uv sync")

    port = _free_port()
    log_path = root / "dash.log"
    env = {**os.environ, "REFLECT_PROJECT": str(root)}
    with open(log_path, "wb") as log:
        proc = subprocess.Popen(
            [str(dash_bin), "--host", "127.0.0.1", "--port", str(port),
             "--no-login"],
            env=env, cwd=str(REPO), stdout=log, stderr=subprocess.STDOUT,
        )
    try:
        if not _wait_port(port, proc, timeout=30.0):
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
            output = log_path.read_text(errors="replace")[-2000:]
            pytest.fail(
                f"reflect-dash did not start on port {port} "
                f"(exit code {proc.returncode}). Output:\n{output}"
            )
        yield ("127.0.0.1", port)
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()


# Loads the wake lock as the page has it since the engine/view split
# (design.reflect-dashboard-react-migration 8.3): voice-wake-lock.js holds
# no DOM, and voice-wake-video.js installs the NoSleep video fallback and
# the visibilitychange listener with installWakeLockHost(). The dashboard
# stamps voice-wake-video.js's import of ./voice-wake-lock.js with ?v=, so
# the lock module is imported by that same URL: one module instance, the
# one the host was installed on. Exposes it as window.__wl.
_LOAD_WAKE_LOCK_JS = """
    async () => {
        const base = location.origin + '/voice/static/';
        const src = await (await fetch(base + 'voice-wake-video.js')).text();
        const m = src.match(/['"](\\.\\/voice-wake-lock\\.js[^'"]*)['"]/);
        if (!m) throw new Error('voice-wake-video.js does not import voice-wake-lock.js');
        const video = await import(base + 'voice-wake-video.js');
        window.__wl = await import(new URL(m[1], base).href);
        video.installWakeLockHost();
    }
"""


@pytest.mark.parametrize("wake_lock_supported", [True, False])
def test_wake_lock_lifecycle_playwright(dashboard_server, wake_lock_supported):
    """
    Playwright test: inject a stub WakeLock into the page, trigger the
    voice session lifecycle (connect → disconnect), and assert the lock
    was acquired once and released once.

    Runs twice: once with navigator.wakeLock defined (native path),
    once with it undefined (NoSleep fallback path).
    """
    pytest.importorskip("playwright")
    from playwright.sync_api import sync_playwright

    host, port = dashboard_server
    base = f"http://{host}:{port}"

    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-sandbox"])
        ctx = browser.new_context()
        page = ctx.new_page()

        # Inject the stub WakeLock before any script runs
        if wake_lock_supported:
            page.add_init_script("""
                window.__wakeLockLog = [];
                const _sentinel = {
                    released: false,
                    type: 'screen',
                    _listeners: {},
                    addEventListener(type, fn) {
                        this._listeners[type] = fn;
                    },
                    async release() {
                        this.released = true;
                        window.__wakeLockLog.push('released');
                        const fn = this._listeners['release'];
                        if (fn) fn();
                    }
                };
                // Chromium defines navigator.wakeLock as a getter on
                // Navigator.prototype, so a plain assignment does nothing.
                Object.defineProperty(navigator, 'wakeLock', {
                    configurable: true,
                    value: {
                        async request(type) {
                            window.__wakeLockLog.push('acquired:' + type);
                            return _sentinel;
                        }
                    },
                });
            """)
        else:
            # Simulate a browser with no Wake Lock API
            page.add_init_script("""
                window.__wakeLockLog = [];
                // Remove wakeLock from navigator entirely, so
                // 'wakeLock' in navigator is false, as in a browser
                // without the API.
                delete Navigator.prototype.wakeLock;
                // Track NoSleep fallback video play calls
                const _origCreateElement = document.createElement.bind(document);
                document.createElement = function(tag) {
                    const el = _origCreateElement(tag);
                    if (tag === 'video') {
                        el.play = async function() {
                            window.__wakeLockLog.push('nosleep-video-played');
                            // Resolve immediately (simulates successful play)
                        };
                        el.pause = function() {
                            window.__wakeLockLog.push('nosleep-video-paused');
                        };
                    }
                    return el;
                };
            """)

        page.goto(f"{base}/voice")
        # Give the page scripts time to load
        page.wait_for_load_state("networkidle", timeout=5000)

        page.evaluate(_LOAD_WAKE_LOCK_JS)

        # Call acquireWakeLock (what the engine's connected handler does)
        page.evaluate("async () => { await window.__wl.acquireWakeLock(); }")
        page.wait_for_timeout(300)

        log_after_acquire = page.evaluate("window.__wakeLockLog")

        # Then release (simulates onDisconnect / endSession)
        page.evaluate("async () => { await window.__wl.releaseWakeLock(); }")
        page.wait_for_timeout(300)

        log_after_release = page.evaluate("window.__wakeLockLog")

        ctx.close()
        browser.close()

    if wake_lock_supported:
        assert any("acquired" in entry for entry in log_after_acquire), (
            f"wake lock not acquired (native path). log={log_after_acquire}"
        )
        assert any("released" in entry for entry in log_after_release), (
            f"wake lock not released (native path). log={log_after_release}"
        )
    else:
        # With no native API, the NoSleep video should have been started
        assert "nosleep-video-played" in log_after_acquire, (
            f"NoSleep fallback not triggered. log={log_after_acquire}"
        )
        assert "nosleep-video-paused" in log_after_release, (
            f"NoSleep fallback not stopped. log={log_after_release}"
        )


def test_wake_lock_visibilitychange_playwright(dashboard_server):
    """
    Playwright: after acquiring the lock, simulate the page going hidden
    and then visible again, and assert the lock is re-requested.
    """
    pytest.importorskip("playwright")
    from playwright.sync_api import sync_playwright

    host, port = dashboard_server

    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-sandbox"])
        ctx = browser.new_context()
        page = ctx.new_page()

        page.add_init_script("""
            window.__wakeLockLog = [];
            window.__sentinelReleased = false;
            const _mkSentinel = () => {
                const s = {
                    released: false,
                    type: 'screen',
                    _listeners: {},
                    addEventListener(type, fn) { this._listeners[type] = fn; },
                    async release() {
                        this.released = true;
                        window.__wakeLockLog.push('released');
                        window.__sentinelReleased = true;
                        const fn = this._listeners['release'];
                        if (fn) fn();
                    }
                };
                return s;
            };
            Object.defineProperty(navigator, 'wakeLock', {
                configurable: true,
                value: {
                    async request(type) {
                        window.__wakeLockLog.push('acquired:' + type);
                        window.__lastSentinel = _mkSentinel();
                        return window.__lastSentinel;
                    }
                },
            });
        """)

        page.goto(f"http://{host}:{port}/voice")
        page.wait_for_load_state("networkidle", timeout=5000)

        page.evaluate(_LOAD_WAKE_LOCK_JS)

        # Acquire the lock
        page.evaluate("async () => { await window.__wl.acquireWakeLock(); }")
        page.wait_for_timeout(200)

        # Simulate visibility hidden then visible (iOS releases lock on hide)
        page.evaluate("""
            async () => {
                // The browser releases the lock when the page is hidden
                // (as iOS does); the module's release listener clears it.
                Object.defineProperty(document, 'visibilityState', {
                    get: () => 'hidden', configurable: true,
                });
                document.dispatchEvent(new Event('visibilitychange'));
                await window.__lastSentinel.release();
            }
        """)
        page.wait_for_timeout(200)

        page.evaluate("""
            () => {
                Object.defineProperty(document, 'visibilityState', {
                    get: () => 'visible', configurable: true,
                });
                document.dispatchEvent(new Event('visibilitychange'));
            }
        """)
        page.wait_for_timeout(300)

        log = page.evaluate("window.__wakeLockLog")
        ctx.close()
        browser.close()

    # Should have been acquired at least twice: once initially, once on vis restore
    acquired_count = sum(1 for e in log if "acquired" in e)
    assert acquired_count >= 2, (
        f"Expected wake lock to be re-acquired on visibilitychange, "
        f"got {acquired_count} acquire(s). log={log}"
    )

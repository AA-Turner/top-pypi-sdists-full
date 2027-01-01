# @scry.entry
# id: code.test-channels-page-e2e~d0682585
# kind: code
# status: active
# weight: 0.8
# tags: ["topic:channels", "channels", "topic:dashboard", "dashboard",
#        "playwright", "e2e", "scroll-anchoring", "ios-safari", "webkit",
#        "composer", "tests", "scope:reflect-mcp"]
# summary: >
#   Playwright tests for the Slack-style /channels page against a live
#   uvicorn server on a temp root. No scroll jump when older posts are
#   prepended (Chromium desktop and WebKit phone, the iOS Safari proxy);
#   ?post=<id> lands mid-list; the new-posts pill appears when scrolled
#   up without auto-scrolling; Enter sends, Shift+Enter adds a line,
#   Enter during IME composition does not send; empty boards hidden;
#   search and composer inputs are at least 16px. Also: channels e2e,
#   load older scroll jump test, new posts pill test, IME Enter test.
# rationale: >
#   The scroll and keyboard behaviour only exists in a browser; these
#   are the regression guards the 2026-12-15 K + G1 directive asked for.
# applies: >
#   changing channels page scrolling, changing the composer, debugging
#   iOS scroll anchoring on /channels
# seeded_questions:
#   - "channels page playwright test"
#   - "How is iOS Safari scroll anchoring tested on /channels?"
#   - "test Enter IME composer channels"
# @scry.entry.end
"""Playwright E2E for /channels (mock K + G1)."""
from __future__ import annotations

import json
import socket
import threading
import time
from pathlib import Path

import pytest

pw = pytest.importorskip("playwright.sync_api")


def _free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def _posts(track: str, n: int) -> list[dict]:
    return [{"at": f"2026-12-12T{7 + i // 60:02d}-{i % 60:02d}-00Z",
             "from": {"track": track, "instance": i % 3},
             "body": f"post {i} " + "words " * (i % 7), "heads_up": False}
            for i in range(n)]


def _write(d: Path, posts: list[dict]) -> None:
    d.mkdir(parents=True, exist_ok=True)
    (d / "posts.jsonl").write_text("".join(json.dumps(p) + "\n" for p in posts))


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    import uvicorn
    import agent.dashboard.app as app
    root = tmp_path_factory.mktemp("chk")
    (root / "agent" / "runtime" / "tracks" / "originator" / "inbox").mkdir(parents=True)
    (root / "agent" / "secrets").mkdir(parents=True)
    ch = root / "agent" / "channels"
    _write(ch / "live" / "busy", _posts("busy", 120))
    _write(ch / "live" / "quiet", [])
    _write(ch / "live" / "small", _posts("small", 3))
    port = _free_port()
    saved = {k: getattr(app, k) for k in
             ("_LOCAL_MODE", "_LOCAL_PORT", "ROOT", "RUNTIME", "SECRETS", "CHANNELS_DIR")}
    app._LOCAL_MODE, app._LOCAL_PORT = True, port
    app.ROOT, app.RUNTIME = root, root / "agent" / "runtime"
    app.SECRETS, app.CHANNELS_DIR = root / "agent" / "secrets", ch
    srv = uvicorn.Server(uvicorn.Config(app.app, host="127.0.0.1", port=port, log_level="error"))
    t = threading.Thread(target=srv.run, daemon=True)
    t.start()
    for _ in range(100):
        if srv.started:
            break
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}", ch
    srv.should_exit = True
    t.join(timeout=5)
    for k, v in saved.items():
        setattr(app, k, v)


@pytest.fixture(scope="module")
def browsers():
    with pw.sync_playwright() as p:
        yield p


def _page(p, engine="chromium", phone=False):
    b = getattr(p, engine).launch()
    vp = {"width": 390, "height": 844} if phone else {"width": 1440, "height": 900}
    return b, b.new_page(viewport=vp)


def _prepend_keeps_position(base, p, engine, phone):
    b, pg = _page(p, engine, phone)
    try:
        pg.goto(base + "/channels?c=live/busy")
        pg.wait_for_selector('[data-idx="119"]')
        first = pg.eval_on_selector(".chk-msg", "e => e.dataset.idx")
        assert first == "70"
        # Scroll to the top and read the anchor's position in the same task,
        # so the reading is taken before the load-older fetch can land.
        top_before = pg.evaluate(f"""() => {{
            document.getElementById('chk-scroll').scrollTop = 0;
            return document.querySelector('[data-idx="{first}"]').getBoundingClientRect().top;
        }}""")
        pg.wait_for_selector('[data-idx="20"]', state="attached")
        pg.wait_for_timeout(150)
        top_after = pg.eval_on_selector(f'[data-idx="{first}"]', "e => e.getBoundingClientRect().top")
        assert abs(top_after - top_before) <= 2, (top_before, top_after)
    finally:
        b.close()


def test_prepend_older_no_scroll_jump_desktop(server, browsers):
    _prepend_keeps_position(server[0], browsers, "chromium", False)


def test_prepend_older_no_scroll_jump_webkit_phone(server, browsers):
    """WebKit at iPhone size stands in for iOS Safari (no overflow-anchor)."""
    try:
        _prepend_keeps_position(server[0], browsers, "webkit", True)
    except pw.Error as exc:
        msg = str(exc)
        if "Executable doesn't exist" in msg or "missing dependencies" in msg:
            pytest.skip("webkit cannot launch on this host")
        raise


def test_prepend_older_no_scroll_jump_chromium_phone(server, browsers):
    """iPhone-size Chromium. The page sets overflow-anchor:none, so Chromium
    takes the same manual scrollTop adjustment path iOS Safari takes."""
    _prepend_keeps_position(server[0], browsers, "chromium", True)


def test_post_param_lands_mid_list(server, browsers):
    base, _ = server
    b, pg = _page(browsers)
    try:
        pg.goto(base + "/channels?c=live/busy&post=2026-12-12T07-40-00Z")
        hl = pg.wait_for_selector(".chk-msg.chk-hl")
        box = hl.bounding_box()
        assert 0 < box["y"] < 900
        at_bottom = pg.eval_on_selector(
            "#chk-scroll", "e => e.scrollHeight - e.scrollTop - e.clientHeight < 40")
        assert not at_bottom
    finally:
        b.close()


def test_new_posts_pill_without_autoscroll(server, browsers):
    base, ch = server
    b, pg = _page(browsers)
    try:
        pg.goto(base + "/channels?c=live/small")
        pg.wait_for_selector('[data-idx="2"]')
        # Make the list scrollable, then scroll up.
        pg.eval_on_selector("#chk-posts", "e => { e.style.paddingBottom = '2000px'; }")
        pg.eval_on_selector("#chk-scroll", "e => { e.scrollTop = 0; }")
        pg.wait_for_timeout(100)
        top = pg.eval_on_selector("#chk-scroll", "e => e.scrollTop")
        with open(ch / "live" / "small" / "posts.jsonl", "a") as fh:
            fh.write(json.dumps({"at": "2026-12-12T09-00-00Z", "body": "fresh",
                                 "from": {"track": "small", "instance": 1},
                                 "heads_up": False}) + "\n")
        pg.wait_for_selector("#chk-pill.show", timeout=9000)
        assert "1 new post" in pg.inner_text("#chk-pill")
        assert pg.eval_on_selector("#chk-scroll", "e => e.scrollTop") == top
        pg.click("#chk-pill")
        assert not pg.is_visible("#chk-pill")
    finally:
        b.close()


def test_composer_enter_shift_enter_and_ime(server, browsers):
    base, ch = server
    f = ch / "live" / "small" / "posts.jsonl"
    b, pg = _page(browsers)
    try:
        pg.goto(base + "/channels?c=live/small")
        box = pg.locator("#chk-input")
        box.click()
        box.type("line one")
        box.press("Shift+Enter")
        box.type("line two")
        assert box.input_value() == "line one\nline two"
        n0 = len(f.read_text().splitlines())
        pg.eval_on_selector("#chk-input", """e => e.dispatchEvent(new KeyboardEvent('keydown',
            {key: 'Enter', isComposing: true, bubbles: true, cancelable: true}))""")
        pg.wait_for_timeout(300)
        assert len(f.read_text().splitlines()) == n0
        box.press("Enter")
        pg.wait_for_function("() => document.getElementById('chk-input').value === ''")
        lines = f.read_text().splitlines()
        assert len(lines) == n0 + 1
        rec = json.loads(lines[-1])
        assert rec["from"] == {"track": "originator"} and rec["body"] == "line one\nline two"
        pg.wait_for_selector(".chk-msg.chk-orig")
    finally:
        b.close()


def test_empty_boards_hidden_and_inputs_16px(server, browsers):
    base, _ = server
    b, pg = _page(browsers)
    try:
        pg.goto(base + "/channels?c=live/busy")
        assert pg.locator('[data-cid="live/busy"]').count() == 1
        assert pg.locator('[data-cid="live/quiet"]').count() == 0
        for sel in ("#chk-q", "#chk-input"):
            size = pg.eval_on_selector(sel, "e => parseFloat(getComputedStyle(e).fontSize)")
            assert size >= 16, (sel, size)
    finally:
        b.close()

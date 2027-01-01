# @scry.entry
# id: code.test-doc-reader-grips-playwright~9addeaf3
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "topic:dashboard"
#   - "dashboard"
#   - "topic:doc-reader"
#   - "doc-reader"
#   - "topic:playwright"
#   - "playwright"
#   - "scope:reflect-mcp"
#   - "reflect-mcp"
# summary: >
#   Playwright integration test for the doc-reader two-edge width control
#   grips on the reflect dashboard. Starts a --no-login instance, loads a
#   doc page at 1600px viewport width, and asserts: (a) the visible
#   .dr-stage has non-zero clientWidth, (b) both .dr-hl and .dr-hr grips
#   are within the viewport, (c) dragging a pill does not scroll the page
#   (preventScroll:true regression guard), (d) pills clamp to stage top
#   and do not float over the metadata card at scroll 0. Regression guard
#   against the mobile-body duplicate-ID bug (commit 80e50e14b, fixed in
#   grips-fix) and the scroll-jump + pill-top bugs (grip-scroll-jump fix).
#   Also: doc-reader playwright, dr-stage visible width, dr-hl dr-hr grips
#   on screen, desktop grips regression, 1600px viewport, --no-login dash,
#   mobile-body duplicate ID fix, preventScroll, pill top clamp, metadata
#   card overlap, scroll jump on grip grab.
# rationale: >
#   The FastAPI unit tests verify HTML structure and JS source; this test
#   exercises the actual browser rendering path at a wide viewport to
#   confirm the visible stage gets non-zero layout and both grips appear
#   on screen.  Without it, a future regression that re-introduces
#   hidden-stage binding could pass all unit tests but break in browser.
# applies: >
#   debugging doc-reader grips, verifying desktop layout at wide viewport,
#   checking dr-stage clientWidth non-zero, confirming grips are visible
# seeded_questions:
#   - "Playwright test for doc reader grips"
#   - "dr-stage clientWidth 0 desktop regression test"
#   - "grips not visible at 1600px playwright test"
#   - "mobile-body duplicate ID playwright regression"
# @scry.entry.end
"""
Playwright integration test: doc-reader grips at 1600px viewport.

Starts the dashboard in --no-login mode, navigates to /doc/<id> at 1600px
wide, and asserts the visible .dr-stage has non-zero clientWidth and both
visible grips (.dr-hl, .dr-hr) are within the viewport.

Run (requires playwright chromium + a running python venv):
  cd /mnt/ext/reflection
  uv run pytest agent/runtime/tests/test_doc_reader_grips_playwright.py -v -s
"""
from __future__ import annotations

import os
import sys
import time
import signal
import socket
import tempfile
import subprocess
from pathlib import Path

import pytest

# Every test here starts Chromium: a land's runtime set leaves them out
# (bin/reflect-land, run_runtime_tests).
pytestmark = pytest.mark.browser

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _free_port() -> int:
    """Return a free TCP port on localhost."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _wait_port(port: int, timeout: float = 10.0) -> bool:
    """Block until a TCP listener appears on port, up to timeout seconds."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.3):
                return True
        except OSError:
            time.sleep(0.2)
    return False


# ---------------------------------------------------------------------------
# Fixture: minimal project + running --no-login dash
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def _dash_url(tmp_path_factory):
    """
    Start a reflect-dash --no-login instance against a minimal project
    directory.  Yields the base URL.  Tears down the process on exit.
    """
    root = tmp_path_factory.mktemp("dash-root")
    # Minimal project skeleton that app.py needs at startup
    inbox = root / "agent" / "runtime" / "tracks" / "originator" / "inbox"
    inbox.mkdir(parents=True)
    # A real inbox message so /m/<name> renders the doc-reader layout
    msg_name = "2026-12-12T23-00-00Z-grips-test.md"
    (inbox / msg_name).write_text(
        "---\nfrom: reflect-worker\nto: originator\nat: 2026-12-12T23-00-00Z\n"
        "kind: btw\nsubject: Grips regression test\n---\n\n"
        "## Test paragraph\n\nSome **content** to render.\n"
    )
    (root / "agent" / "secrets").mkdir(parents=True)
    # The legacy doc reader: since the cutover (design 11.1) a box that
    # sets nothing serves React, and this module-scoped server starts
    # before the root conftest's per-test pin applies, so the box sets C.
    (root / "agent" / "runtime" / "reflect.env").write_text("REFLECT_WL_DASH_REACT=C\n")

    port = _free_port()
    env = {**os.environ, "REFLECT_PROJECT": str(root)}
    python = Path(REPO) / ".venv" / "bin" / "python"
    if not python.exists():
        python = sys.executable

    # Use reflect-dash with --no-login so _LOCAL_MODE is set.
    # Bare uvicorn bypasses main() flag parsing and leaves auth enabled.
    dash_bin = Path(REPO) / ".venv" / "bin" / "reflect-dash"
    if not dash_bin.exists():
        dash_bin = Path(sys.executable).parent / "reflect-dash"
    if not dash_bin.exists():
        pytest.skip("reflect-dash not installed in venv")

    proc = subprocess.Popen(
        [
            str(dash_bin),
            "--host", "127.0.0.1",
            "--port", str(port),
            "--no-login",
        ],
        env=env,
        cwd=str(REPO),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        ok = _wait_port(port, timeout=15.0)
        if not ok:
            proc.terminate()
            pytest.skip("Dashboard server did not start in time")
        yield f"http://127.0.0.1:{port}"
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


# ---------------------------------------------------------------------------
# Test: visible stage has non-zero width at 1600px; grips are on screen
# ---------------------------------------------------------------------------

@pytest.mark.integration
def test_doc_reader_grips_at_1600px(_dash_url: str) -> None:
    """
    At 1600px viewport width:
    - At least one .dr-stage element has clientWidth > 0 (the visible one)
    - The .dr-hl and .dr-hr grips inside that stage are within the viewport
      (their bounding box is not clipped to the left edge)

    Regression guard: before the grips-fix, the JS bound to the first
    .dr-stage (inside .mobile-body, hidden on desktop).  That stage had
    clientWidth=0 so the grips landed at left=0px, overlapping each other
    on the left edge.  After the fix, the JS finds the visible stage and
    sets both grips at the correct symmetric positions.
    """
    from playwright.sync_api import sync_playwright, expect

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1600, "height": 900})

        # Navigate to an inbox message page — it always renders _doc_reader_html
        # on the full page layout (mobile-body hidden on desktop, d-main visible).
        url = f"{_dash_url}/m/2026-12-12T23-00-00Z-grips-test.md"
        resp = page.goto(url, wait_until="domcontentloaded", timeout=10_000)
        assert resp is not None and resp.status == 200, (
            f"Expected HTTP 200 from {url}, got {resp and resp.status}"
        )

        # -------------------------------------------------------------------
        # (a) At least one .dr-stage must be visible (clientWidth > 0)
        # -------------------------------------------------------------------
        stage_widths = page.evaluate("""
            () => Array.from(document.querySelectorAll('.dr-stage'))
                       .map(s => s.clientWidth)
        """)
        assert any(w > 0 for w in stage_widths), (
            f"No .dr-stage element has clientWidth > 0 at 1600px. "
            f"Widths found: {stage_widths}.  "
            f"The JS may have been bound to the hidden mobile-body stage."
        )

        # Find the visible stage (first with clientWidth > 0)
        visible_idx = next(i for i, w in enumerate(stage_widths) if w > 0)

        # -------------------------------------------------------------------
        # (b) Both grips inside the visible stage must be on screen
        # -------------------------------------------------------------------
        grips_info = page.evaluate(f"""
            () => {{
                const stages = document.querySelectorAll('.dr-stage');
                const S = stages[{visible_idx}];
                if (!S) return null;
                const HL = S.querySelector('.dr-hl');
                const HR = S.querySelector('.dr-hr');
                if (!HL || !HR) return null;
                const vw = window.innerWidth;
                return {{
                    hl_left: parseFloat(HL.style.left || '0'),
                    hr_left: parseFloat(HR.style.left || '0'),
                    stage_width: S.clientWidth,
                    viewport_width: vw,
                }};
            }}
        """)
        assert grips_info is not None, (
            "Could not locate .dr-hl / .dr-hr inside the visible .dr-stage."
        )

        sw = grips_info["stage_width"]
        hl_left = grips_info["hl_left"]
        hr_left = grips_info["hr_left"]

        # Both grips should be positioned somewhere in [0, stage_width]
        # (they sit just outside the text column, so small negative or
        # large-positive means something went wrong)
        assert hl_left > -50, (
            f"Left grip (.dr-hl) has left={hl_left}px — far off-screen left. "
            f"Stage width={sw}px. The JS may be computing from a 0-width stage."
        )
        assert hr_left > 0, (
            f"Right grip (.dr-hr) has left={hr_left}px — at or before the "
            f"left edge.  Stage width={sw}px. Right grip was not placed."
        )
        assert hr_left < sw + 50, (
            f"Right grip (.dr-hr) has left={hr_left}px — far off-screen right. "
            f"Stage width={sw}px."
        )

        browser.close()


# ---------------------------------------------------------------------------
# Test: dragging a grip pill does not scroll the page (preventScroll fix)
# ---------------------------------------------------------------------------

@pytest.mark.integration
def test_grip_drag_no_scroll_jump(_dash_url: str) -> None:
    """
    At 1600px, scroll to mid-document, drag a grip pill 100px.
    window.scrollY must be unchanged during and after the drag — the
    h.focus({preventScroll:true}) fix stops the browser from scrolling
    the focused .dr-edge strip into view.

    Also verifies the edge moves ~100px (+-5) so we know the drag itself
    still works.
    """
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        # Tall viewport so there is room to scroll into mid-document
        page = browser.new_page(viewport={"width": 1600, "height": 900})

        url = f"{_dash_url}/m/2026-12-12T23-00-00Z-grips-test.md"
        resp = page.goto(url, wait_until="networkidle", timeout=15_000)
        assert resp is not None and resp.status == 200

        # Wait for visible stage
        page.wait_for_function("""
            () => Array.from(document.querySelectorAll('.dr-stage')).some(s => s.clientWidth > 0)
        """, timeout=5000)

        # Inject content into visible stage's .dr-col to make .d-scroll scrollable
        page.evaluate("""
            () => {
                const stages = document.querySelectorAll('.dr-stage');
                for (const S of stages) {
                    if (S.clientWidth > 0) {
                        const col = S.querySelector('.dr-col');
                        if (col) {
                            col.style.minHeight = '3000px';
                            for (let i = 0; i < 40; i++) {
                                const p = document.createElement('p');
                                p.textContent = 'Filler paragraph ' + i + ' for scroll room.';
                                col.appendChild(p);
                            }
                        }
                        break;
                    }
                }
            }
        """)
        page.wait_for_timeout(200)

        # Scroll the .d-scroll container (dashboard uses overflow:auto on .d-scroll)
        page.evaluate("""
            () => {
                const sc = document.querySelector('.d-scroll');
                if (sc) sc.scrollTop = 500;
            }
        """)
        page.wait_for_timeout(200)

        scroll_before = page.evaluate("""
            () => {
                const sc = document.querySelector('.d-scroll');
                return sc ? sc.scrollTop : window.scrollY;
            }
        """)
        if scroll_before < 50:
            pytest.skip("Page is not scrollable in this test environment")

        # Dispatch a 100px drag on the left pill via synthetic pointer events.
        # We use dispatchEvent rather than page.mouse because the pill's z-index
        # may be below the content column in some layout configurations.
        drag_result = page.evaluate("""
            () => {
                const stages = document.querySelectorAll('.dr-stage');
                for (const S of stages) {
                    if (S.clientWidth > 0) {
                        const pill = S.querySelector('.dr-hl .dr-pill');
                        const hl = S.querySelector('.dr-hl');
                        if (!pill || !hl) return null;
                        const r = pill.getBoundingClientRect();
                        const cx = r.x + r.width / 2;
                        const cy = r.y + r.height / 2;
                        const hlBefore = parseFloat(hl.style.left || '0');
                        const opts = {bubbles: true, cancelable: true, pointerId: 1};
                        pill.dispatchEvent(new PointerEvent('pointerdown',
                            {...opts, clientX: cx, clientY: cy}));
                        pill.dispatchEvent(new PointerEvent('pointermove',
                            {...opts, clientX: cx + 50, clientY: cy}));
                        pill.dispatchEvent(new PointerEvent('pointermove',
                            {...opts, clientX: cx + 100, clientY: cy}));
                        pill.dispatchEvent(new PointerEvent('pointerup',
                            {...opts, clientX: cx + 100, clientY: cy}));
                        return {
                            hl_left_before: hlBefore,
                            hl_left_after: parseFloat(hl.style.left || '0'),
                        };
                    }
                }
                return null;
            }
        """)
        page.wait_for_timeout(100)

        scroll_after = page.evaluate("""
            () => { const sc = document.querySelector('.d-scroll'); return sc ? sc.scrollTop : window.scrollY; }
        """)

        assert drag_result is not None, "Could not find pill/hl on visible stage"
        hl_left_before = drag_result["hl_left_before"]
        hl_left_after = drag_result["hl_left_after"]

        assert abs(scroll_after - scroll_before) < 5, (
            f"Scroll jumped: before={scroll_before}px, after={scroll_after}px. "
            f"h.focus() may be missing preventScroll:true."
        )
        assert hl_left_after is not None and hl_left_before is not None
        edge_delta = hl_left_after - hl_left_before
        assert abs(edge_delta - 100) < 10, (
            f"Left edge moved {edge_delta:.1f}px; expected ~100px. Drag math broken?"
        )

        browser.close()


# ---------------------------------------------------------------------------
# Test: pills clamp to stage visible region (not over metadata card at top)
# ---------------------------------------------------------------------------

@pytest.mark.integration
def test_grip_pills_clamp_to_stage_top(_dash_url: str) -> None:
    """
    At scroll 0 and 1600px wide, each pill's top (px value from style.top)
    must be >= the stage's getBoundingClientRect().top.
    Pills must not float above the stage and over the title/metadata card.
    """
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1600, "height": 900})

        url = f"{_dash_url}/m/2026-12-12T23-00-00Z-grips-test.md"
        resp = page.goto(url, wait_until="networkidle", timeout=15_000)
        assert resp is not None and resp.status == 200

        # Wait for visible stage
        page.wait_for_function("""
            () => Array.from(document.querySelectorAll('.dr-stage')).some(s => s.clientWidth > 0)
        """, timeout=5000)

        # Scroll to top (via .d-scroll — dashboard scrolls that, not window)
        page.evaluate("""
            () => {
                const sc = document.querySelector('.d-scroll');
                if (sc) sc.scrollTop = 0; else window.scrollTo(0, 0);
            }
        """)
        page.wait_for_timeout(200)

        result = page.evaluate("""
            () => {
                const stages = document.querySelectorAll('.dr-stage');
                for (const S of stages) {
                    if (S.clientWidth > 0) {
                        const rect = S.getBoundingClientRect();
                        const phl = S.querySelector('.dr-hl .dr-pill');
                        const phr = S.querySelector('.dr-hr .dr-pill');
                        return {
                            stage_top: rect.top,
                            stage_bottom: rect.bottom,
                            phl_top: phl ? parseFloat(phl.style.top || '-1') : null,
                            phr_top: phr ? parseFloat(phr.style.top || '-1') : null,
                            phl_vis: phl ? phl.style.visibility : null,
                            phr_vis: phr ? phr.style.visibility : null,
                        };
                    }
                }
                return null;
            }
        """)
        assert result is not None, "Could not find visible .dr-stage"

        stage_top = result["stage_top"]
        phl_top = result["phl_top"]
        phr_top = result["phr_top"]

        assert phl_top is not None and phl_top >= 0, (
            f"Left pill top={phl_top}px — JS did not set a valid top."
        )
        assert phr_top is not None and phr_top >= 0, (
            f"Right pill top={phr_top}px — JS did not set a valid top."
        )
        assert phl_top >= stage_top - 2, (
            f"Left pill top={phl_top}px is above stage top={stage_top}px "
            f"— pill floats over the metadata card."
        )
        assert phr_top >= stage_top - 2, (
            f"Right pill top={phr_top}px is above stage top={stage_top}px "
            f"— pill floats over the metadata card."
        )
        # Pills must not be hidden at scroll 0 when stage is visible
        assert result["phl_vis"] != "hidden", (
            "Left pill is hidden at scroll 0 — stage should be on screen."
        )
        assert result["phr_vis"] != "hidden", (
            "Right pill is hidden at scroll 0 — stage should be on screen."
        )

        browser.close()

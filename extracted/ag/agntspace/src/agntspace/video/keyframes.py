"""Draw overlay keyframes and measure their text (VID1-08 spec 3, step 2).

Each composition is loaded in a fresh headless Chromium under the same
sandbox as the renderer (``render_html``: no profile, every request aborted
but the synthetic document, the composition CSP as a header). At each
requested moment it is seeked through ``window.__agnt.seek``, a probe script
measures every element that holds text, and two transparent frames are
captured: as drawn, and with the text made transparent (shadows, panels and
everything else kept), which is the background the text is read against.

Like ``render_html``, the browser runs on its own event loop in a worker
thread (Playwright needs a Proactor loop on Windows).
"""

from __future__ import annotations

import asyncio
import base64
import threading
from typing import Any

from agntspace.video.composition import CSP
from agntspace.video.render_html import _DOC_URL

__all__ = ["KeyframeError", "PROBE_SCRIPT", "draw_keyframes"]


class KeyframeError(RuntimeError):
    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


# Every element with its own text: the glyphs' box (a Range over its text
# nodes, so padding does not count), the computed font size and colour, the
# opacity it really has (ancestors multiplied), whether a clipping ancestor
# or the canvas cuts it off, and whether it overflows its own box.
PROBE_SCRIPT = r"""() => {
  const root = document.getElementById('agnt-root');
  if (!root) { return []; }
  const rr = root.getBoundingClientRect();
  const out = [];
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
  let el;
  while ((el = walker.nextNode())) {
    if (el.tagName === 'STYLE' || el.tagName === 'SCRIPT' || el.tagName === 'TEMPLATE') { continue; }
    const texts = Array.from(el.childNodes).filter(n => n.nodeType === 3 && n.textContent.trim());
    if (!texts.length) { continue; }
    const range = document.createRange();
    range.setStartBefore(texts[0]);
    range.setEndAfter(texts[texts.length - 1]);
    const b = range.getBoundingClientRect();
    const cs = getComputedStyle(el);
    let opacity = 1;
    for (let a = el; a && a !== document.documentElement; a = a.parentElement) {
      const s = getComputedStyle(a);
      opacity *= parseFloat(s.opacity || '1');
      if (s.visibility === 'hidden' || s.display === 'none') { opacity = 0; }
    }
    const outside = (r) => b.left < r.left - 1 || b.top < r.top - 1 || b.right > r.right + 1 || b.bottom > r.bottom + 1;
    let clipped = outside(rr);
    for (let a = el.parentElement; !clipped && a && a !== root.parentElement; a = a.parentElement) {
      const s = getComputedStyle(a);
      if (s.overflowX !== 'visible' || s.overflowY !== 'visible') {
        if (outside(a.getBoundingClientRect())) { clipped = true; }
      }
    }
    const own = cs.overflowX !== 'visible' || cs.overflowY !== 'visible' || cs.textOverflow === 'ellipsis';
    const overflow = own && (el.scrollWidth > el.clientWidth + 2 || el.scrollHeight > el.clientHeight + 2);
    const roleEl = el.closest('[data-role]');
    const m = (cs.color.match(/[\d.]+/g) || ['0', '0', '0']).map(Number);
    out.push({
      text: texts.map(t => t.textContent).join(' ').replace(/\s+/g, ' ').trim(),
      role: roleEl ? roleEl.getAttribute('data-role') : '',
      box: {x: b.left - rr.left, y: b.top - rr.top, w: b.width, h: b.height},
      font_px: parseFloat(cs.fontSize) || 0,
      font_weight: parseInt(cs.fontWeight, 10) || 400,
      color: [m[0], m[1], m[2], m.length > 3 ? m[3] : 1],
      opacity: opacity,
      overflow: overflow,
      clipped: clipped,
    });
  }
  return out;
}"""

_HIDE_TEXT = "#agnt-root, #agnt-root * { color: transparent !important; -webkit-text-fill-color: transparent !important; }"


def _router(document: str) -> Any:
    async def route(r: Any, *_args: Any) -> None:
        if r.request.url == _DOC_URL and r.request.is_navigation_request():
            await r.fulfill(status=200, content_type="text/html; charset=utf-8", body=document,
                            headers={"Content-Security-Policy": CSP})
        else:
            await r.abort()

    return route


async def _draw(items: list[dict[str, Any]], *, width: int, height: int, stop: threading.Event) -> list[dict[str, Any]]:
    from playwright.async_api import async_playwright

    results: list[dict[str, Any]] = []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        try:
            for item in items:
                if stop.is_set():
                    raise KeyframeError("cancelled")
                ctx = await browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=1,
                                                service_workers="block", accept_downloads=False)
                try:
                    # Playwright calls a handler with (route, request), so the
                    # document is bound by a factory, never a default parameter.
                    await ctx.route("**/*", _router(item["document"]))
                    page = await ctx.new_page()
                    await page.goto(_DOC_URL, wait_until="load", timeout=15000)
                    await page.evaluate("document.fonts.ready.then(() => 1)")
                    cdp = await ctx.new_cdp_session(page)
                    await cdp.send("Emulation.setDefaultBackgroundColorOverride",
                                   {"color": {"r": 0, "g": 0, "b": 0, "a": 0}})
                    frames = []
                    for moment in item["moments"]:
                        await page.evaluate("t => window.__agnt.seek(t)", moment["at_s"])
                        elements = await page.evaluate(PROBE_SCRIPT)
                        shot = await cdp.send("Page.captureScreenshot", {"format": "png", "fromSurface": True})
                        handle = await page.add_style_tag(content=_HIDE_TEXT)
                        bare = await cdp.send("Page.captureScreenshot", {"format": "png", "fromSurface": True})
                        await handle.evaluate("n => n.remove()")
                        frames.append({**moment, "elements": elements, "png": base64.b64decode(shot["data"]),
                                       "png_bare": base64.b64decode(bare["data"])})
                    results.append({"id": item["id"], "frames": frames})
                finally:
                    await ctx.close()
        finally:
            await browser.close()
    return results


async def draw_keyframes(items: list[dict[str, Any]], *, width: int, height: int, timeout_s: float = 600,
                         cancelled: Any = None, poll: float = 0.5) -> list[dict[str, Any]]:
    """``items``: ``{id, document, moments: [{moment, at_s, at_ms}]}``.
    Returns, per item, its frames with ``elements`` (probe output), ``png``
    and ``png_bare``. Raises :class:`KeyframeError` naming the cause."""
    stop = threading.Event()

    def work() -> list[dict[str, Any]]:
        try:
            return asyncio.run(asyncio.wait_for(_draw(items, width=width, height=height, stop=stop), timeout=timeout_s))
        except TimeoutError:
            raise KeyframeError(f"Drawing the keyframes took longer than {int(timeout_s)} s.") from None
        except KeyframeError:
            raise
        except ImportError:
            raise KeyframeError("The browser engine (Playwright) is not installed in this AgntSpace.") from None
        except Exception as exc:  # noqa: BLE001 — the browser's own failure, named for the person
            raise KeyframeError(f"The browser could not draw the overlays: {type(exc).__name__}: {exc}") from exc

    task = asyncio.ensure_future(asyncio.to_thread(work))
    try:
        while not task.done():
            if cancelled is not None:
                flag = cancelled()
                if asyncio.iscoroutine(flag):
                    flag = await flag
                if flag:
                    stop.set()
            await asyncio.wait({task}, timeout=poll)
        return task.result()
    except BaseException:
        stop.set()
        raise

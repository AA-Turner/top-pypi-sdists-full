"""Render one composition to a transparent video clip (VID1-03 spec 8).

The composition is loaded in a fresh headless Chromium with no profile, no
cookies and every request aborted except the synthetic document, which is
delivered with the composition CSP as a response header (spec 3.4). Each
frame is seeked through ``window.__agnt.seek`` and captured with CDP
``Page.captureScreenshot`` on a transparent background, several pages in
parallel; the PNGs are piped in order to FFmpeg, which writes an alpha clip.
Footage never enters the browser.

Playwright's async driver needs a Proactor event loop on Windows, which the
server's loop may not be, so the browser work runs on its own loop in a
worker thread (the same shape as ``artifacts._render_html_pdf``). Cancel is a
``threading.Event`` the caller sets; the FFmpeg child is reported to the
caller's process observer so a cancel can stop its tree.
"""

from __future__ import annotations

import asyncio
import base64
import logging
import subprocess
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from agntspace.infra.process_flags import no_window_kwargs
from agntspace.video.composition import CSP

log = logging.getLogger(__name__)

__all__ = ["OverlayRenderError", "OverlayCancelled", "render_clip", "pick_encoder"]

_DOC_URL = "https://composition.invalid/index.html"


class OverlayRenderError(RuntimeError):
    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class OverlayCancelled(Exception):
    pass


def pick_encoder(cfg: dict[str, Any], available: dict[str, bool]) -> dict[str, Any]:
    """The first configured alpha encoder this FFmpeg has. ``png`` is part of
    every build that can read the frames at all, so it counts as present
    when the resolver did not probe it."""
    for enc in cfg.get("encoders") or []:
        name = str(enc.get("name") or "")
        if available.get(name, name == "png"):
            return enc
    raise OverlayRenderError("This FFmpeg has none of the encoders that can keep an overlay's transparency.")


async def _frames(document: str, *, width: int, height: int, fps: int, frames: int, workers: int,
                  stop: threading.Event) -> list[bytes]:
    from playwright.async_api import async_playwright

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        try:
            async def open_page() -> Any:
                ctx = await browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=1,
                                                service_workers="block", accept_downloads=False)

                async def route(r: Any) -> None:
                    if r.request.url == _DOC_URL and r.request.is_navigation_request():
                        await r.fulfill(status=200, content_type="text/html; charset=utf-8", body=document,
                                        headers={"Content-Security-Policy": CSP})
                    else:
                        await r.abort()

                await ctx.route("**/*", route)
                page = await ctx.new_page()
                await page.goto(_DOC_URL, wait_until="load", timeout=15000)
                await page.evaluate("document.fonts.ready.then(() => 1)")
                cdp = await ctx.new_cdp_session(page)
                await cdp.send("Emulation.setDefaultBackgroundColorOverride",
                               {"color": {"r": 0, "g": 0, "b": 0, "a": 0}})
                return ctx, page, cdp

            n = max(1, min(workers, frames))
            pages = [await open_page() for _ in range(n)]
            out: dict[int, bytes] = {}

            async def run(slot: int) -> None:
                _ctx, page, cdp = pages[slot]
                for i in range(slot, frames, n):
                    if stop.is_set():
                        raise OverlayCancelled()
                    await page.evaluate("t => window.__agnt.seek(t)", i / fps)
                    shot = await cdp.send("Page.captureScreenshot",
                                          {"format": "png", "optimizeForSpeed": True, "fromSurface": True})
                    out[i] = base64.b64decode(shot["data"])

            await asyncio.gather(*(run(s) for s in range(n)))
            for ctx, _page, _cdp in pages:
                await ctx.close()
            return [out[i] for i in range(frames)]
        finally:
            await browser.close()


def _encode(frames: list[bytes], *, ffmpeg: str, fps: int, encoder: dict[str, Any], out: Path,
            stop: threading.Event, observe: Callable[[Any], None] | None) -> None:
    argv = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "image2pipe", "-c:v", "png",
            "-framerate", str(fps), "-i", "-", "-c:v", str(encoder["name"]),
            *[str(a) for a in encoder.get("args") or []], str(out)]
    proc = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                            **no_window_kwargs())
    if observe:
        observe(proc)
    try:
        assert proc.stdin is not None
        for png in frames:
            if stop.is_set():
                proc.kill()
                raise OverlayCancelled()
            proc.stdin.write(png)
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", "replace") if proc.stderr else ""
        rc = proc.wait()
    except BrokenPipeError:
        err = proc.stderr.read().decode("utf-8", "replace") if proc.stderr else ""
        rc = proc.wait()
    finally:
        if observe:
            observe(None)
    if stop.is_set():
        raise OverlayCancelled()
    if rc != 0 or not out.is_file():
        raise OverlayRenderError(f"FFmpeg could not write the overlay clip: {err.strip()[-400:]}")


async def render_clip(document: str, *, out: Path, width: int, height: int, fps: int, duration_ms: int,
                      ffmpeg: str, encoder: dict[str, Any], workers: int = 4, timeout_s: float = 300,
                      cancelled: Callable[[], Any] | None = None, observe: Callable[[Any], None] | None = None,
                      poll: float = 0.5) -> dict[str, Any]:
    """Render ``document`` to ``out`` (an alpha clip of ``duration_ms``).
    Writes a temporary sibling and renames it, so a cancel or a failure
    leaves nothing at ``out``. Raises :class:`OverlayCancelled` or
    :class:`OverlayRenderError`."""
    frames = max(1, round(duration_ms * fps / 1000))
    tmp = out.with_name(f".{out.stem}.part{out.suffix}")
    stop = threading.Event()
    started = time.monotonic()

    def work() -> int:
        try:
            shots = asyncio.run(asyncio.wait_for(
                _frames(document, width=width, height=height, fps=fps, frames=frames, workers=workers, stop=stop),
                timeout=timeout_s))
        except TimeoutError:
            raise OverlayRenderError(f"Drawing the overlay took longer than {int(timeout_s)} s.") from None
        except OverlayCancelled:
            raise
        except Exception as exc:  # noqa: BLE001 — the browser's own failure, named for the person
            raise OverlayRenderError(f"The browser could not draw the overlay: {type(exc).__name__}: {exc}") from exc
        _encode(shots, ffmpeg=ffmpeg, fps=fps, encoder=encoder, out=tmp, stop=stop, observe=observe)
        return len(shots)

    out.parent.mkdir(parents=True, exist_ok=True)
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
        count = task.result()
    except BaseException:
        stop.set()
        tmp.unlink(missing_ok=True)
        raise
    tmp.replace(out)
    return {"frames": count, "seconds": round(time.monotonic() - started, 2), "encoder": encoder["name"]}

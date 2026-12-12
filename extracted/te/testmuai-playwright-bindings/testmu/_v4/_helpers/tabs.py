from __future__ import annotations

import asyncio
import logging
from typing import Optional

_log = logging.getLogger("testmu")

# One budget per tab step (open / switch / close): waiting for a tab a previous
# action is still opening AND for that tab to load share these 30s.
_NEW_TAB_WAIT_MS = 30000

__all__ = ["new_tab", "switch_tab", "close_tab", "ensure_active_page"]


def _deadline() -> float:
    return asyncio.get_running_loop().time() + _NEW_TAB_WAIT_MS / 1000


def _remaining_ms(deadline: float) -> int:
    return int((deadline - asyncio.get_running_loop().time()) * 1000)


async def _wait_for_tabs(context, count: int, deadline: float) -> None:
    """Caller saw fewer than *count* tabs: wait for page events until *count*
    tabs are open or *deadline* passes. A slow app can open a tab seconds after
    the click, and a page event can be another popup, so keep waiting until the
    count is reached or the budget runs out."""
    while True:
        remaining_ms = _remaining_ms(deadline)
        if remaining_ms <= 0:
            return
        try:
            await context.wait_for_event("page", timeout=remaining_ms)
        except Exception:
            # Playwright TimeoutError isn't Python's built-in TimeoutError
            return
        if len(context.pages) >= count:
            return


async def _ready(page, deadline: float):
    """Wait (best effort, until *deadline*) for *page* to load, then bring it to
    front. A tab that is still loading at the deadline is used as is: the next
    action fails with its own timeout if the page is really broken."""
    remaining_ms = max(_remaining_ms(deadline), 1)
    try:
        await page.wait_for_load_state("domcontentloaded", timeout=remaining_ms)
    except Exception:
        _log.warning("    [tab] not ready within %dms, continuing (url=%s)",
                     remaining_ms, getattr(page, "url", "<unknown>"))
    await page.bring_to_front()
    return page


async def new_tab(context, url: Optional[str] = None):
    """Open a new browser tab, navigate, and return the Page.

    Navigates only when *url* is given; with no *url* the tab stays blank.
    """
    page = await context.new_page()
    from testmu._v4._session import _apply_page_timeouts
    _apply_page_timeouts(page)
    target = url
    if target is not None:
        await page.goto(target)
    await page.bring_to_front()
    _log.info("    [new_tab] opened tab (url=%s)", target or "<none>")
    return page


async def switch_tab(context, tab_index, *, title=None, description=None):
    """Switch to a browser tab by 0-based index, or by title.

    If *title* is given, switches to the tab whose title matches it exactly and
    ignores *tab_index*. Otherwise switches by 0-based *tab_index*, waiting up to
    30s for CDP page-creation events if the tab isn't in the list yet (e.g. a
    click opened target="_blank").

    *description* is accepted for call compatibility and ignored.
    """

    deadline = _deadline()
    if title is not None:
        for page in context.pages:
            if await page.title() == title:
                await _ready(page, deadline)
                _log.info("    [switch_tab] switched to tab title=%r (url=%s)", title, page.url)
                return page
        raise ValueError(f"No tab with title {title!r}")
    pages = context.pages
    _log.info("    [switch_tab] target_index=%d current_tabs=%d", tab_index, len(pages))
    if tab_index >= len(pages):
        # Tab not in list yet: wait for the page event (CDP Target.targetCreated).
        await _wait_for_tabs(context, tab_index + 1, deadline)
        pages = context.pages
    if tab_index >= len(pages):
        raise ValueError(f"Tab {tab_index} does not exist ({len(pages)} tabs open)")
    page = await _ready(pages[tab_index], deadline)
    _log.info("    [switch_tab] switched to tab %d (url=%s)", tab_index, page.url)
    return page


async def close_tab(
    context,
    *,
    index: Optional[int] = None,
    title: Optional[str] = None,
    description: Optional[str] = None,
):
    """Close a browser tab and return the most-recent remaining tab.

    Resolution order: *index*, then exact-title match, then the most-recent tab.
    *description* is accepted for call compatibility and ignored.

    A previous action may still be opening a tab (e.g. a click whose app opens
    it after a slow server reply), so within one 30s budget this waits for tab
    *index* to exist (ValueError if it never does, as switch_tab) and, when the
    target is the only open tab, for another tab. Closing the last open tab is
    still allowed once the wait runs out: a warning is logged and None returned.

    After closing, waits (best effort) for the last still-open tab to load,
    brings it to front and returns it.
    """

    async def _exact_title_match():
        for page in context.pages:
            if await page.title() == title:
                return page
        raise ValueError(f"No tab with title {title!r}")

    deadline = _deadline()
    if index is not None:
        if index >= len(context.pages):
            await _wait_for_tabs(context, index + 1, deadline)
        if index >= len(context.pages):
            raise ValueError(f"Tab {index} does not exist ({len(context.pages)} tabs open)")
        target = context.pages[index]
    elif title is not None:
        target = await _exact_title_match()
    else:
        target = context.pages[-1]

    if len(context.pages) <= 1:
        _log.info("    [close_tab] only 1 tab open, waiting up to %dms for another tab",
                  _NEW_TAB_WAIT_MS)
        await _wait_for_tabs(context, 2, deadline)

    _log.info("    [close_tab] closing tab (url=%s)", getattr(target, "url", "<unknown>"))
    await target.close()

    # Skip a popup that opened and closed on its own (e.g. a download tab).
    survivors = [p for p in context.pages if not p.is_closed()]
    if not survivors:
        _log.warning("    [close_tab] no other tab opened within %dms; closed the last tab",
                     _NEW_TAB_WAIT_MS)
        return None
    return await _ready(survivors[-1], deadline)


async def ensure_active_page(page):
    """Return *page* if still open, else re-point to the last surviving tab.

    The Playwright analog of the selenium-python binding's per-action
    ``_heal_stale_window``.  Generated V3 code threads the active tab as a local
    ``page`` handle that is only rebound on explicit tab ops, so a tab closed as
    a side effect of an action (e.g. a click firing ``window.close()``) leaves
    that handle pointing at a dead page.  V3 export calls this before each op
    that follows a tab op, re-pointing to the surviving tab — mirroring the
    runtime's last-surviving-page rule and selenium's stale-window heal.

    - *page* still open: returned untouched — the common, no-tab-close path; no
      ``bring_to_front`` so focus is never stolen needlessly.
    - *page* closed: re-point to the last non-closed page in its context, bring
      it to front, and return it.
    - no surviving tab: raise ``RuntimeError`` (rather than an opaque IndexError).
    """
    if not page.is_closed():
        return page
    survivors = [p for p in page.context.pages if not p.is_closed()]
    if not survivors:
        raise RuntimeError(
            "ensure_active_page: the active tab was closed and no surviving tab "
            "remains in the browser context"
        )
    page = await _ready(survivors[-1], _deadline())
    _log.info(
        "    [ensure_active_page] active tab closed; re-pointed to surviving tab (url=%s)",
        getattr(page, "url", "<unknown>"),
    )
    return page

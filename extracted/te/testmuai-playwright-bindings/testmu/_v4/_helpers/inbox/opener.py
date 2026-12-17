"""Open one email as a page: the same page on every host.

A port of v16-runner's ``EmailRenderer.open`` (``v16_runner/inbox/render.py``), which authoring
used when the read's locators were recorded. Either way:

- a fresh browser context, at the given viewport;
- ``context.route("**/*")`` fulfils only the email's own URL, aborts any other top-level
  navigation, and lets sub-resources through (images load, the email's JS runs);
- ``goto(wait_until="commit")``, then ``document.readyState === 'complete'`` (not the load event,
  which an aborted navigation blocks); a timeout is logged, not fatal;
- then ``STAMP_TEST_IDS_JS``; a failure is logged, not fatal.

New: sub-resources whose host is, or resolves to, a loopback, private or link-local address are
aborted, and so is every WebSocket. A sub-resource that is let through is fetched here and its
redirects followed one hop at a time, each ``Location`` getting the same host check (the browser
would follow a redirect to a private address without asking the route). Email JS runs on shared
hosts (as root on virtual-device Macs). Best effort: each host is resolved once per open, a
failed or slow lookup blocks, and DNS rebinding is not covered.

Two ways to open:

- **In the test's own browser** (``page`` given): a new context of that page's browser, local
  or a remote grid browser. Nothing uses it by default (``ExportInboxProvider(use_test_browser=
  True)`` does). The route runs in this process, so hosts resolve from here, not from where a
  grid browser fetches.
- **In a local headless Chromium** (no ``page``): launched from ``executable`` or Playwright's
  installed Chromium, closed with the email. Auteur and exported tests (Playwright and Appium)
  use this. When Playwright's own build is not installed, the newest Chromium already in
  Playwright's browser folder is used instead (HyperExecute runners have an older build, and
  Playwright 1.57 cannot install its own there).
"""

from __future__ import annotations

import asyncio
import ipaddress
import logging
import os
import re
import socket
import sys
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlsplit

from playwright.async_api import Error as PlaywrightError
from playwright.async_api import Page, Route, WebSocketRoute, async_playwright

from .document import STAMP_TEST_IDS_JS, build_email_document, email_url
from .session import Email

logger = logging.getLogger("testmu")

LOAD_TIMEOUT_MS = 10_000
RESOLVE_TIMEOUT_S = 2.0

Resolver = Callable[[str], Awaitable[list[str]]]


def _launch_kwargs(executable: str | None) -> dict[str, Any]:
    kwargs: dict[str, Any] = {"headless": True}
    if executable:
        kwargs["executable_path"] = executable
    return kwargs


# Executable names in Playwright's Chromium builds, old and new layouts, on Linux, macOS and Windows.
_CHROMIUM_NAMES = frozenset({
    "chrome-headless-shell", "headless_shell", "chrome", "Chromium", "Google Chrome for Testing",
    "chrome-headless-shell.exe", "headless_shell.exe", "chrome.exe",
})
_BUILD_DIR = re.compile(r"^(chromium_headless_shell|chromium)-(\d+)$")


def _browsers_root() -> Path:
    """Playwright's browser folder, found the way Playwright finds it."""
    env = os.environ.get("PLAYWRIGHT_BROWSERS_PATH")
    if env and env != "0":
        return Path(env)
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Caches" / "ms-playwright"
    if sys.platform.startswith("win"):
        return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "ms-playwright"
    return Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "ms-playwright"


def _executable_in(build_dir: Path) -> str | None:
    for dirpath, dirnames, filenames in os.walk(build_dir):
        if len(Path(dirpath).relative_to(build_dir).parts) >= 4:
            dirnames.clear()
        for name in filenames:
            path = Path(dirpath) / name
            if name in _CHROMIUM_NAMES and os.access(path, os.X_OK):
                return str(path)
    return None


def installed_chromium(root: Path | None = None) -> str | None:
    """The newest headless shell in Playwright's browser folder, else the newest full Chromium."""
    root = _browsers_root() if root is None else root
    try:
        entries = list(root.iterdir())
    except OSError:
        return None
    builds = []
    for entry in entries:
        match = _BUILD_DIR.match(entry.name)
        if match and entry.is_dir():
            builds.append((match.group(1) == "chromium_headless_shell", int(match.group(2)), entry))
    for _, _, build_dir in sorted(builds, reverse=True):
        found = _executable_in(build_dir)
        if found:
            return found
    return None


async def _launch(playwright: Any, executable: str | None) -> Any:
    """Launch headless Chromium; with no ``executable`` and Playwright's own build missing, the
    newest Chromium installed in Playwright's browser folder."""
    try:
        return await playwright.chromium.launch(**_launch_kwargs(executable))
    except PlaywrightError as exc:
        if executable or "Executable doesn't exist" not in str(exc):
            raise
        fallback = installed_chromium()
        if fallback is None:
            raise
    logger.info("email page: Playwright's own Chromium is not installed here; using %s", fallback)
    return await playwright.chromium.launch(**_launch_kwargs(fallback))


async def can_launch(playwright: Any, executable: str | None) -> tuple[bool, str]:
    """Launch and close headless Chromium once; the reason when it cannot launch.
    (v16-runner probes with it; auteur launches on first open instead.)"""
    try:
        browser = await _launch(playwright, executable)
    except Exception as exc:  # noqa: BLE001 - every launch failure means "no email page"
        first_line = (str(exc).strip().splitlines() or [""])[0]
        return False, f"{type(exc).__name__}: {first_line}"
    try:
        await browser.close()
    except Exception:  # noqa: BLE001
        logger.debug("email page probe: close failed", exc_info=True)
    return True, ""


# Addresses a sub-resource must not load from: loopback, private, link-local, shared (CGNAT),
# documentation, benchmarking, multicast, reserved and transition ranges. One explicit list, the
# same in the TypeScript binding (``src/inbox/opener.ts``); ``inbox_parity_vectors.json`` checks both.
BLOCKED_V4 = (
    "0.0.0.0/8", "10.0.0.0/8", "100.64.0.0/10", "127.0.0.0/8", "169.254.0.0/16", "172.16.0.0/12",
    "192.0.0.0/24", "192.0.2.0/24", "192.88.99.0/24", "192.168.0.0/16", "198.18.0.0/15",
    "198.51.100.0/24", "203.0.113.0/24", "224.0.0.0/3",
)
BLOCKED_V6 = (
    "::/96", "64:ff9b::/96", "64:ff9b:1::/48", "100::/64", "2001::/23", "2001:db8::/32",
    "2002::/16", "fc00::/7", "fe80::/10", "fec0::/10", "ff00::/8",
)
# An IPv4-mapped IPv6 address (::ffff:a.b.c.d) is judged as its IPv4 address.
_BLOCKED_V4 = tuple(ipaddress.IPv4Network(c) for c in BLOCKED_V4)
_BLOCKED_V6 = tuple(ipaddress.IPv6Network(c) for c in BLOCKED_V6)


def _blocked_ip(text: str) -> bool:
    ip = ipaddress.ip_address(text.split("%", 1)[0])
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    networks = _BLOCKED_V4 if isinstance(ip, ipaddress.IPv4Address) else _BLOCKED_V6
    return any(ip in network for network in networks)


async def _system_resolve(host: str) -> list[str]:
    infos = await asyncio.get_running_loop().getaddrinfo(host, None, type=socket.SOCK_STREAM)
    return [str(info[4][0]) for info in infos]


async def is_blocked_host(host: str, resolve: Resolver = _system_resolve, *,
                          timeout_s: float = RESOLVE_TIMEOUT_S) -> bool:
    """Whether a sub-resource on ``host`` must not load: an address in ``BLOCKED_V4`` /
    ``BLOCKED_V6``, ``localhost``, or a name that resolves to one. A failed, empty or slow lookup
    blocks (fail closed)."""
    if not host:
        return False
    name = host.strip("[]").lower()
    if name == "localhost" or name.endswith(".localhost"):
        return True
    try:
        return _blocked_ip(name)
    except ValueError:
        pass  # a name, not an IP literal
    try:
        addresses = await asyncio.wait_for(resolve(name), timeout_s)
    except Exception:  # noqa: BLE001 - timeout, OSError, anything: fail closed
        return True
    if not addresses:
        return True
    try:
        return any(_blocked_ip(a) for a in addresses)
    except ValueError:
        return True


class OpenedEmail:
    """An open email page. ``close`` closes its context (own-browser) or its Chromium."""

    def __init__(self, page: Page, closer: Callable[[], Awaitable[None]]):
        self.page = page
        self._closer: Callable[[], Awaitable[None]] | None = closer

    async def close(self) -> None:
        closer, self._closer = self._closer, None
        if closer is None:
            return
        try:
            await closer()
        except Exception:  # noqa: BLE001
            logger.debug("email page: close failed", exc_info=True)


MAX_REDIRECTS = 10
_REDIRECT_STATUSES = frozenset({301, 302, 303, 307, 308})


def _router(url: str, document: str, block_private: bool, resolve: Resolver):
    decided: dict[str, bool] = {}  # host → blocked, once per open

    async def blocked(target: str) -> bool:
        host = urlsplit(target).hostname or ""
        if host not in decided:
            decided[host] = await is_blocked_host(host, resolve)
        if decided[host]:
            logger.info("email page: blocked a request to %s (private network)", host)
        return decided[host]

    async def fetch_following(r: Route) -> None:
        """Fetch the request here and follow redirects one hop at a time, running the host
        check on every Location before fetching it: the browser would follow a redirect to a
        private address without asking the route again."""
        target = r.request.url
        method = r.request.method
        response = await r.fetch(max_redirects=0)
        for _ in range(MAX_REDIRECTS):
            location = response.headers.get("location")
            if response.status not in _REDIRECT_STATUSES or not location:
                await r.fulfill(response=response)
                return
            target = urljoin(target, location)
            if urlsplit(target).scheme not in ("http", "https") or await blocked(target):
                await r.abort("blockedbyclient")
                return
            if method not in ("GET", "HEAD") and response.status in (301, 302, 303):
                method = "GET"  # as a browser does; the body is dropped
                response = await r.fetch(url=target, method="GET", post_data=b"", max_redirects=0)
            else:
                response = await r.fetch(url=target, max_redirects=0)
        await r.abort("failed")  # too many redirects

    async def route(r: Route) -> None:
        request = r.request
        if request.url == url:  # first: the page's own host (inbox.kane.local) is never looked up
            await r.fulfill(status=200, content_type="text/html; charset=utf-8", body=document)
            return
        try:
            top_level = request.is_navigation_request() and request.frame.parent_frame is None
        except PlaywrightError:
            top_level = False
        if top_level:
            await r.abort("aborted")
            return
        if block_private:
            if await blocked(request.url):
                await r.abort("blockedbyclient")
                return
            try:
                await fetch_following(r)
            except PlaywrightError as exc:
                logger.info("email page: a request to %s failed (%s)", request.url,
                            (str(exc).splitlines() or [""])[0])
                await r.abort("failed")
            return
        await r.continue_()

    return route


async def _block_web_socket(ws: WebSocketRoute) -> None:
    """Email JS has no use for a WebSocket, and one could reach a private host: close every
    one without connecting it to the server."""
    logger.info("email page: blocked a WebSocket to %s", ws.url)
    await ws.close()


async def _load(page: Page, url: str, email_id: str) -> None:
    await page.goto(url, wait_until="commit", timeout=LOAD_TIMEOUT_MS)
    try:
        await page.wait_for_function("document.readyState === 'complete'",
                                     polling=100, timeout=LOAD_TIMEOUT_MS)
    except PlaywrightError as exc:
        logger.info("email %s: load did not finish (%s); reading it as it is",
                    email_id, (str(exc).splitlines() or [""])[0])
    try:
        await page.evaluate(STAMP_TEST_IDS_JS)
    except PlaywrightError as exc:
        logger.info("email %s: element ids not set (%s)", email_id,
                    (str(exc).splitlines() or [""])[0])


async def open_email(email: Email, *, viewport: dict[str, int], page: Page | None = None,
                     executable: str | None = None, playwright: Any = None,
                     block_private: bool = True,
                     resolve: Resolver = _system_resolve) -> OpenedEmail:
    """Open ``email`` at ``EMAIL_ORIGIN/email/<id>`` in a page of ``viewport`` size.

    With no ``page``, Chromium is launched from ``playwright`` when given (a host that already
    runs Playwright, such as v16-runner: it is not stopped on close), else from a Playwright
    started for this email and stopped on close."""
    url = email_url(email.id)
    route = _router(url, build_email_document(email), block_private, resolve)

    if page is not None:
        browser = page.context.browser
        if browser is None:
            raise RuntimeError("the test's page has no browser to open the email in")
        context = await browser.new_context(viewport=dict(viewport))
        closer = context.close
    else:
        owned = playwright is None
        driver = await async_playwright().start() if owned else playwright
        try:
            local = await _launch(driver, executable)
        except BaseException:
            if owned:
                await driver.stop()
            raise

        async def closer() -> None:
            try:
                await local.close()
            finally:
                if owned:
                    await driver.stop()

        try:
            context = await local.new_context(viewport=dict(viewport))
        except BaseException:
            await closer()
            raise

    opened: OpenedEmail | None = None
    try:
        await context.route("**/*", route)
        if block_private:
            await context.route_web_socket("**/*", _block_web_socket)
        email_page = await context.new_page()
        opened = OpenedEmail(email_page, closer)
        await _load(email_page, url, email.id)
        return opened
    except BaseException:
        if opened is not None:
            await opened.close()
        else:
            await closer()
        raise

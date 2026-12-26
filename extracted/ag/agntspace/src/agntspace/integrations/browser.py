"""Browser automation integration via Playwright + httpx fallback.

Provides headless Chromium for web research, content extraction,
and screenshot capture. Exposed as agent tools via the registry.

Also provides ``scrape_page_sync()`` — a synchronous helper used by
the agent scrape tools (scrape_url, research_scrape) that tries
agent-browser first then falls back to httpx + HTML text extraction
so scraping works even when agent-browser returns empty (common
for JS-rendered or protected pages).
"""

from __future__ import annotations

import html
import logging
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import suppress
from dataclasses import dataclass, field

from agntspace.infra.process_flags import no_window_kwargs
from agntspace.text.html import extract_main_text

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Scraping strategy (skill-driven, Rule #12)
# ---------------------------------------------------------------------------
#
# Values are seeded with safe defaults. At server startup, main.py calls
# ``set_scraping_config()`` with the ``scraping:`` block from the
# ``browser-automation`` skill, letting users tune timeouts / concurrency /
# backend preference without editing code.
#
# Sticky health for agent-browser: Device Guard and corporate EDR tools
# sometimes block the agent-browser subprocess entirely. The FIRST failing
# call flips ``_agent_browser_healthy`` to False for the process lifetime,
# so we don't burn 30-120s on every subsequent URL probing a blocked binary.
# Restart the server to re-probe.


@dataclass
class ScrapingConfig:
    backend_preference: list[str] = field(default_factory=lambda: ["agent-browser", "httpx"])
    agent_browser_timeout: int = 8
    httpx_timeout: int = 15
    concurrency: int = 5
    min_content_length: int = 200
    retry_with_alternate_user_agent: bool = True
    # §9.20 TLS posture: fetches VERIFY certificates first, always. When a
    # fetch fails specifically on certificate verification (long-tail sites
    # with broken/self-signed certs), one unverified retry is allowed and
    # LOGGED — content fetched without TLS verification has no integrity
    # guarantee. Set false to forbid the unverified retry entirely
    # (security-maxed setups: a broken-cert site simply fails).
    unverified_tls_fallback: bool = True
    # Per-request page limits for research_scrape batches. These are the
    # last-line fallbacks for when the skill YAML is missing or broken —
    # canonical values live in browser-automation/SKILL.md.
    default_pages: int = 5
    max_pages: int = 30
    # ── Scrape-hostility strategy (Rule 12: tunable in the skill YAML) ──
    # URL path extensions that are never articles — images, media, archives,
    # binaries. Skipped BEFORE fetching so the clipper/news pipeline never
    # feeds a downloaded image to the ingest LLM (the 2026-07-08 fal.media +
    # substack-image failures). Fallback list mirrors browser-automation/SKILL.md.
    skip_url_extensions: frozenset[str] = field(default_factory=lambda: frozenset({
        ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp", ".ico",
        ".tiff", ".tif", ".mp4", ".webm", ".mov", ".avi", ".mkv", ".mp3",
        ".wav", ".ogg", ".flac", ".zip", ".gz", ".tar", ".rar", ".7z",
        ".exe", ".dmg", ".iso", ".woff", ".woff2", ".ttf",
    }))
    # Hostnames (matched on the registrable suffix) that reliably serve a
    # bot-wall / consent shell to scrapers, so a fetch wastes the whole
    # per-URL timeout and yields garbage that stalls the ingest LLM. Skipped
    # fast with a clear reason. User-tunable — remove one to re-enable it.
    blocked_domains: frozenset[str] = field(default_factory=lambda: frozenset({
        "yahoo.com", "tradingview.com", "businessinsider.com",
        "markets.businessinsider.com", "tmcnet.com",
    }))
    # Lowercase substrings that mark a page as a bot-wall / consent /
    # anti-bot interstitial rather than real content. If the scraped text
    # matches AND is short, we reject it as a failed scrape instead of
    # saving boilerplate that later times out the ingest LLM. English
    # defaults; users add localized markers in the skill YAML (Rule 11).
    bot_wall_markers: tuple[str, ...] = (
        "enable javascript and cookies to continue",
        "please enable javascript",
        "verify you are human",
        "checking your browser before accessing",
        "access denied",
        "are you a robot",
        "unusual traffic from your computer",
        "to continue, please confirm",
    )
    # A page shorter than this that ALSO matches a bot-wall marker is
    # rejected. Long pages that happen to mention a marker in body copy are
    # kept — the marker signal is only trusted on short interstitials.
    bot_wall_max_chars: int = 1200
    # Where a page keeps its story, tried in this order on fetched HTML, and
    # the share of the page's running text a block must hold to be used. See
    # ``extract_main_text``. An empty list always takes the whole page.
    content_selectors: tuple[str, ...] = (
        "article", "main", "[role=main]", "[itemprop=articleBody]", ".entry-content",
    )
    content_min_share: float = 0.6


_CONFIG = ScrapingConfig()
_agent_browser_healthy: bool | None = None  # None=unprobed, True=ok, False=blocked


def set_scraping_config(cfg: dict | None) -> None:
    """Install the scraping strategy from the browser-automation skill.

    Called once at startup from main.py. Missing keys keep their defaults.
    Passing ``None`` or ``{}`` is a no-op so the module works even without
    a skill loader wired up (tests, CLI tools).
    """
    global _CONFIG
    if not cfg:
        return
    def _norm_ext(values, fallback):
        if not values:
            return fallback
        return frozenset(
            (e if e.startswith(".") else f".{e}").lower() for e in values
        )

    def _flatten_markers(value, fallback):
        """Accept a flat list OR a ``{lang: [markers]}`` map (the canonical
        multilingual keyword shape) and return a lowercase tuple — blanks
        dropped, dupes removed, order preserved. Matches the flatten
        convention of ``infra/language_patterns.py``."""
        if not value:
            return tuple(fallback)
        if isinstance(value, dict):
            raw = [m for markers in value.values() for m in (markers or [])]
        else:
            raw = list(value)
        seen: dict[str, None] = {}
        for m in raw:
            m2 = str(m).strip().lower()
            if m2:
                seen.setdefault(m2, None)
        return tuple(seen) or tuple(fallback)

    _CONFIG = ScrapingConfig(
        backend_preference=list(cfg.get("backend_preference", _CONFIG.backend_preference)),
        agent_browser_timeout=int(cfg.get("agent_browser_timeout", _CONFIG.agent_browser_timeout)),
        httpx_timeout=int(cfg.get("httpx_timeout", _CONFIG.httpx_timeout)),
        concurrency=int(cfg.get("concurrency", _CONFIG.concurrency)),
        min_content_length=int(cfg.get("min_content_length", _CONFIG.min_content_length)),
        retry_with_alternate_user_agent=bool(
            cfg.get("retry_with_alternate_user_agent", _CONFIG.retry_with_alternate_user_agent)
        ),
        unverified_tls_fallback=bool(
            cfg.get("unverified_tls_fallback", _CONFIG.unverified_tls_fallback)
        ),
        default_pages=int(cfg.get("default_pages", _CONFIG.default_pages)),
        max_pages=int(cfg.get("max_pages", _CONFIG.max_pages)),
        skip_url_extensions=_norm_ext(
            cfg.get("skip_url_extensions"), _CONFIG.skip_url_extensions
        ),
        blocked_domains=frozenset(
            d.lower().lstrip(".") for d in cfg.get("blocked_domains", _CONFIG.blocked_domains)
        ),
        bot_wall_markers=_flatten_markers(
            cfg.get("bot_wall_markers"), _CONFIG.bot_wall_markers
        ),
        bot_wall_max_chars=int(cfg.get("bot_wall_max_chars", _CONFIG.bot_wall_max_chars)),
        content_selectors=tuple(
            str(s) for s in (cfg.get("content_selectors", _CONFIG.content_selectors) or ())
        ),
        content_min_share=float(cfg.get("content_min_share", _CONFIG.content_min_share)),
    )
    log.info(
        "Scraping config: backends=%s agent_browser=%ss httpx=%ss conc=%d min_len=%d pages=%d/%d",
        _CONFIG.backend_preference,
        _CONFIG.agent_browser_timeout,
        _CONFIG.httpx_timeout,
        _CONFIG.concurrency,
        _CONFIG.min_content_length,
        _CONFIG.default_pages,
        _CONFIG.max_pages,
    )


def get_scraping_config() -> ScrapingConfig:
    return _CONFIG


def agent_browser_health() -> str:
    """Return 'healthy', 'blocked', 'missing', or 'unprobed' for diagnostics."""
    if _resolve_agent_browser() is None:
        return "missing"
    if _agent_browser_healthy is None:
        return "unprobed"
    return "healthy" if _agent_browser_healthy else "blocked"


def _resolve_agent_browser() -> str | None:
    """Locate the ``agent-browser`` CLI. ``shutil.which`` honours PATHEXT on
    Windows, so npm-installed ``.cmd`` wrappers resolve to a full path that
    can be invoked directly without ``shell=True``."""
    return shutil.which("agent-browser")


def _run_agent_browser(exe: str, args: list[str], *, timeout: float) -> subprocess.CompletedProcess | None:
    """Run one ``agent-browser`` command with a HARD wall-clock cap.

    Not ``subprocess.run(timeout=…)``: on Windows ``agent-browser`` is a
    ``.cmd`` shim that spawns node, and ``run()`` handles a timeout by
    killing the SHIM and then calling ``communicate()`` — which blocks until
    the stdout pipe closes, i.e. until the node grandchild exits, i.e.
    possibly never (measured 2026-08-16: a first ``open`` after the daemon
    was closed hung a caller for minutes past its 8 s cap). This runner
    kills the whole process TREE on timeout (``taskkill /T`` on Windows,
    the process group elsewhere) and returns ``None`` — the caller treats
    it as "agent-browser did not answer", which is what it was.
    """
    kwargs: dict = {"stdin": subprocess.DEVNULL, "stdout": subprocess.PIPE, "stderr": subprocess.PIPE}
    kwargs.update(no_window_kwargs())
    if sys.platform != "win32":
        kwargs["start_new_session"] = True
    try:
        proc = subprocess.Popen([exe, *args], **kwargs)
    except Exception as exc:  # noqa: BLE001 — missing binary / EDR block
        log.debug("agent-browser spawn failed: %s", exc)
        return None
    try:
        out, err = proc.communicate(timeout=timeout)
        return subprocess.CompletedProcess([exe, *args], proc.returncode, out, err)
    except subprocess.TimeoutExpired:
        try:
            if sys.platform == "win32":
                subprocess.run(
                    ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                    capture_output=True, timeout=10, **no_window_kwargs(),
                )
            else:
                os.killpg(proc.pid, 9)
        except Exception:  # noqa: BLE001
            with suppress(Exception):
                proc.kill()
        # Reap without blocking on the (now closed) pipes.
        with suppress(Exception):
            proc.communicate(timeout=5)
        raise


def _try_agent_browser(url: str, *, min_len: int = 0) -> str | None:
    """Try scraping *url* via ``agent-browser`` CLI. Returns text or None.

    Honours the sticky health flag: once agent-browser has failed in this
    process, every subsequent call short-circuits to None so httpx can run
    immediately. No more 30s-per-URL-times-10-URLs death spirals.
    """
    page = _try_agent_browser_page(url, min_len=min_len)
    return page[0] if page else None


def _try_agent_browser_page(url: str, *, min_len: int = 0) -> tuple[str, str, str] | None:
    """Same as ``_try_agent_browser`` but also returns the page ``<title>``
    and the RENDERED HTML.

    Returns ``(text, title, html)`` or ``None``. Title and HTML are fetched
    with two extra calls (``get title`` / ``get html``) only after the text
    succeeded, and a failure of either never fails the scrape (empty
    string) — callers that only need text (``_try_agent_browser``) pay
    nothing for them beyond those calls. The rendered HTML is what lets a
    caller pick the content container of a JavaScript-rendered page.
    """
    global _agent_browser_healthy
    if _agent_browser_healthy is False:
        return None
    if "agent-browser" not in _CONFIG.backend_preference:
        return None

    exe = _resolve_agent_browser()
    if not exe:
        _agent_browser_healthy = False
        return None

    timeout = _CONFIG.agent_browser_timeout
    try:
        open_res = _run_agent_browser(exe, ["open", url], timeout=timeout)
        if open_res is None:
            _agent_browser_healthy = False
            return None
        if open_res.returncode != 0:
            stderr = open_res.stderr.decode("utf-8", errors="replace").strip()
            log.warning("agent-browser open failed (rc=%d): %s", open_res.returncode, stderr[:300])
            # Device Guard / EDR block produces non-zero on every call — flip sticky.
            if _agent_browser_healthy is None:
                _agent_browser_healthy = False
                log.warning("agent-browser marked unhealthy for this session — using httpx only")
            return None

        for selector in ("article", "main", "body"):
            result = _run_agent_browser(exe, ["get", "text", selector], timeout=timeout)
            if result is None:
                continue
            if result.returncode == 0 and result.stdout:
                text = result.stdout.decode("utf-8", errors="replace").strip()
                if text and len(text) > min_len:
                    _agent_browser_healthy = True
                    title = ""
                    rendered_html = ""
                    try:
                        title_res = _run_agent_browser(exe, ["get", "title"], timeout=timeout)
                        if title_res is not None and title_res.returncode == 0 and title_res.stdout:
                            title = _clean_title(
                                title_res.stdout.decode("utf-8", errors="replace"),
                            )
                    except Exception:
                        log.debug("agent-browser get title failed for %s", url, exc_info=True)
                    try:
                        # ``get html`` REQUIRES a selector (measured 2026-08-16:
                        # without one it exits 1 "Missing arguments"); ``html``
                        # is the document root → the whole rendered DOM.
                        html_res = _run_agent_browser(exe, ["get", "html", "html"], timeout=timeout)
                        if html_res is not None and html_res.returncode == 0 and html_res.stdout:
                            rendered_html = html_res.stdout.decode("utf-8", errors="replace")
                    except Exception:
                        log.debug("agent-browser get html failed for %s", url, exc_info=True)
                    return text, title, rendered_html
            elif result.returncode != 0:
                stderr = result.stderr.decode("utf-8", errors="replace").strip()
                if stderr:
                    log.debug("agent-browser get text %s failed: %s", selector, stderr[:200])
    except subprocess.TimeoutExpired:
        log.warning("agent-browser timed out (%ss) for %s — marking unhealthy", timeout, url)
        _agent_browser_healthy = False
    except Exception as exc:
        log.warning("agent-browser error for %s: %s", url, exc)
        _agent_browser_healthy = False
    return None


_TITLE_TAG_RE = re.compile(  # arch:deterministic — HTML <title> extraction (structural parse, not content policy)
    r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL,
)


def _clean_title(raw: str) -> str:
    """Whitespace-collapse + HTML-unescape a page title. Bounded length."""
    if not raw:
        return ""
    text = html.unescape(raw)
    text = " ".join(text.split())
    return text[:300]


def _extract_html_title(raw_html: str) -> str:
    """Return the document ``<title>`` text of *raw_html*, or ``""``.

    Structural extraction only — no content decisions. Used so the httpx
    backend can report a title the same way agent-browser's ``get title``
    does, giving callers (career listing scrape) ONE title regardless of
    which backend produced the text.
    """
    if not raw_html:
        return ""
    m = _TITLE_TAG_RE.search(raw_html)
    return _clean_title(m.group(1)) if m else ""


def _page_text(raw_html: str, title: str, *, min_len: int) -> str:
    """The page's story when its markup says where that is, else all of it.

    The whole page's text opens with the document title, and many sites put
    the headline outside the story's own block, so the title stays the first
    line either way.
    """
    text, matched = extract_main_text(
        raw_html, _CONFIG.content_selectors,
        min_share=_CONFIG.content_min_share, min_chars=min_len,
    )
    if matched and title and not text.startswith(title):
        return f"{title}\n\n{text}"
    return text


_UA_POOL = [  # arch:deterministic — realistic browser User-Agent strings for HTTP-fallback scraping; technical rotation pool, not user-tunable content policy
    # Chrome on Windows
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    # Firefox on Windows
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:127.0) Gecko/20100101 Firefox/127.0",
    # Safari on macOS
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15",
]


@dataclass
class _HttpxPage:
    """One httpx fetch outcome. ``text`` is None on failure (see ``error``)."""

    text: str | None
    error: str | None
    image_urls: list[str] | None
    title: str = ""
    html: str = ""


def _httpx_fetch(
    url: str, ua: str, *, min_len: int = 0, extract_images: bool = False,
) -> tuple[str | None, str | None, list[str] | None]:
    """Single httpx fetch attempt.

    Returns ``(text, error, image_urls)``. When *extract_images* is False
    the third element is always None (backward compat for callers that
    don't care about images). ``_httpx_fetch_page`` is the same fetch with
    the page title kept.
    """
    page = _httpx_fetch_page(url, ua, min_len=min_len, extract_images=extract_images)
    return page.text, page.error, page.image_urls


def _httpx_fetch_page(
    url: str, ua: str, *, min_len: int = 0, extract_images: bool = False,
) -> _HttpxPage:
    """Single httpx fetch attempt, returning text + title + images.

    TLS posture (§9.20): certificates are VERIFIED first, always — a MITM
    that can inject page content injects straight into the LLM/KB (§9.1).
    Only a certificate-verification failure earns ONE unverified retry
    (config-gated, on by default for the broken-cert long tail), and that
    retry is logged as a warning because the fetched content then has no
    integrity guarantee.
    """
    try:
        import httpx
    except ImportError:
        return _HttpxPage(None, "httpx not installed", None)

    from agntspace.infra.i18n import get_locale

    user_locale = (get_locale() or "en").split("_")[0]
    accept_language = "en;q=0.9" if user_locale == "en" else f"{user_locale},en;q=0.5"

    headers = {
        "User-Agent": ua,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": accept_language,
    }

    def _attempt(verify: bool) -> _HttpxPage:
        with httpx.Client(
            timeout=_CONFIG.httpx_timeout, follow_redirects=True, verify=verify,
        ) as client:
            resp = client.get(url, headers=headers)
            if resp.status_code >= 400:
                return _HttpxPage(None, f"HTTP {resp.status_code}", None)
            ct = resp.headers.get("content-type", "")
            if "html" not in ct and "text" not in ct:
                return _HttpxPage(None, f"non-HTML content-type: {ct}", None)

            raw_html = resp.text
            title = _extract_html_title(raw_html)

            # Extract image URLs from raw HTML before stripping tags.
            image_urls: list[str] | None = None
            if extract_images:
                try:
                    from agntspace.kb.image_resolver import extract_image_urls_from_html
                    image_urls = extract_image_urls_from_html(raw_html, base_url=url)
                except Exception:
                    image_urls = []

            text = _page_text(raw_html, title, min_len=min_len)
            if text and len(text) > min_len:
                return _HttpxPage(text, None, image_urls, title, raw_html)
            return _HttpxPage(
                None,
                f"extracted {len(text) if text else 0} chars (below min {min_len})",
                image_urls,
                title,
                raw_html,
            )

    try:
        return _attempt(True)
    except Exception as exc:
        from agntspace.infra.tls_fallback import is_tls_cert_error

        if _CONFIG.unverified_tls_fallback and is_tls_cert_error(exc):
            log.warning(
                "TLS certificate verification failed for %s — retrying WITHOUT "
                "verification (content integrity not guaranteed): %s", url, exc,
            )
            try:
                return _attempt(False)
            except Exception as exc2:
                return _HttpxPage(None, f"{type(exc2).__name__}: {exc2}", None)
        return _HttpxPage(None, f"{type(exc).__name__}: {exc}", None)


def _try_httpx(
    url: str, *, min_len: int = 0, extract_images: bool = False,
) -> tuple[str | None, str | None, list[str] | None]:
    """Fallback: fetch page via httpx. Retries once with an alternate UA if the
    first attempt hits an anti-bot 403/429. Returns (text, error, image_urls)."""
    page = _try_httpx_page(url, min_len=min_len, extract_images=extract_images)
    return page.text, page.error, page.image_urls


def _try_httpx_page(
    url: str, *, min_len: int = 0, extract_images: bool = False,
) -> _HttpxPage:
    """``_try_httpx`` with the page title kept — one retry policy, one place."""
    if "httpx" not in _CONFIG.backend_preference:
        return _HttpxPage(None, "httpx disabled by config", None)

    page = _httpx_fetch_page(url, _UA_POOL[0], min_len=min_len, extract_images=extract_images)
    if page.text:
        return _HttpxPage(page.text, None, page.image_urls, page.title, page.html)

    err = page.error
    if _CONFIG.retry_with_alternate_user_agent and err and any(
        s in err for s in ("403", "429", "blocked", "forbidden")
    ):
        log.info("httpx retrying %s with alternate UA after: %s", url, err)
        retry = _httpx_fetch_page(url, _UA_POOL[1], min_len=min_len, extract_images=extract_images)
        if retry.text:
            return _HttpxPage(retry.text, None, retry.image_urls, retry.title, retry.html)
        err = f"{err} → retry: {retry.error}"

    return _HttpxPage(None, err, None, page.title, page.html)


def _should_skip_url(url: str) -> str | None:
    """Return a skip-reason string if *url* must never be scraped, else None.

    Two deterministic, config-driven gates (Rule 12 — tunable in the
    browser-automation skill): (1) media/binary path extensions that are
    never articles, (2) hostnames known to serve a bot-wall to scrapers.
    Skipping BEFORE any fetch keeps downloaded images out of the ingest LLM
    and stops a blocked host from burning the whole per-URL timeout on
    garbage. Registrable-suffix match so ``finance.yahoo.com`` is caught by
    ``yahoo.com``.
    """
    from urllib.parse import urlparse

    # SSRF gate (§9.20): a URL that must never be scraped includes any
    # private/loopback/link-local host or non-http(s) scheme. Scrape targets
    # come from attacker-influenceable sources (DDG search results in the news
    # watcher, agent-supplied URLs), so the safety floor belongs in this
    # "never scrape this" gate — every public entry point already routes
    # through it. Always-on floor; no config needed. The RESOLVED variant
    # also blocks a hostname that DNS-resolves to a private-side address
    # (DNS-rebinding SSRF); this function runs in sync fetch contexts where
    # the fetch itself does DNS a moment later, so the extra lookup is free
    # in practice (OS-cached).
    from agntspace.infra.url_safety import classify_url_resolved

    _verdict = classify_url_resolved(url)
    if not _verdict.allowed:
        return f"skipped unsafe URL ({_verdict.reason})"

    try:
        parsed = urlparse(url)
    except Exception:
        return None
    path = (parsed.path or "").lower()
    for ext in _CONFIG.skip_url_extensions:
        if path.endswith(ext):
            return f"skipped non-article URL (media/binary {ext})"
    host = (parsed.netloc or "").lower().split("@")[-1].split(":")[0].lstrip(".")
    if host:
        for blocked in _CONFIG.blocked_domains:
            if host == blocked or host.endswith("." + blocked):
                return f"skipped scrape-hostile domain ({blocked})"
    return None


def _looks_like_bot_wall(text: str) -> bool:
    """True if *text* is a bot-wall / consent interstitial, not real content.

    Only trusted on SHORT pages (``bot_wall_max_chars``): a long article that
    merely mentions a marker phrase in its body copy is kept. Markers are
    tunable lowercase substrings from the skill YAML. Rejecting these here
    means the news / research pipeline never saves boilerplate that later
    times out the ingest LLM (the 2026-07-08 yahoo/tradingview timeouts).
    """
    if not text:
        return False
    if len(text) > _CONFIG.bot_wall_max_chars:
        return False
    low = text.lower()
    return any(marker in low for marker in _CONFIG.bot_wall_markers)


def scrape_page_sync(url: str, *, min_len: int | None = None) -> str:
    """Scrape a URL and return its text content. Empty string on total failure.

    Backend order is dictated by the scraping config loaded from the
    browser-automation skill. Once agent-browser has been marked unhealthy
    in this process it's skipped entirely — no 30-second probes against a
    blocked binary on every URL in a batch.
    """
    if _should_skip_url(url):
        return ""
    effective_min = _CONFIG.min_content_length if min_len is None else min_len

    for backend in _CONFIG.backend_preference:
        if backend == "agent-browser":
            text = _try_agent_browser(url, min_len=effective_min)
            if text and not _looks_like_bot_wall(text):
                return text
        elif backend == "httpx":
            text, err, _imgs = _try_httpx(url, min_len=effective_min)
            if text and not _looks_like_bot_wall(text):
                return text
            log.info("httpx failed for %s: %s", url, err)
    return ""


def scrape_page_detailed(url: str, *, min_len: int | None = None) -> tuple[str, str | None]:
    """Same as ``scrape_page_sync`` but returns a ``(text, last_error)`` tuple
    so callers (research_scrape) can surface WHY a scrape failed instead of
    silently returning empty strings."""
    skip = _should_skip_url(url)
    if skip:
        return "", skip
    effective_min = _CONFIG.min_content_length if min_len is None else min_len
    last_error: str | None = None

    for backend in _CONFIG.backend_preference:
        if backend == "agent-browser":
            text = _try_agent_browser(url, min_len=effective_min)
            if text and _looks_like_bot_wall(text):
                last_error = "bot_wall (agent-browser)"
                text = ""
            if text:
                return text, None
            if not last_error:
                health = agent_browser_health()
                if health != "healthy":
                    last_error = f"agent-browser {health}"
        elif backend == "httpx":
            text, err, _imgs = _try_httpx(url, min_len=effective_min)
            if text and _looks_like_bot_wall(text):
                last_error = "bot_wall (httpx)"
                text = ""
            if text:
                return text, None
            if err:
                last_error = f"httpx: {err}"
    return "", last_error


@dataclass(frozen=True)
class ScrapeOutcome:
    """Result of ``scrape_page_full``.

    ``text`` is the page's readable text VERBATIM as extracted (no LLM, no
    summarisation) — empty on failure, in which case ``error`` names the
    reason the same way ``scrape_page_detailed`` does. ``title`` is the
    document ``<title>`` (agent-browser ``get title`` / httpx ``<title>``),
    empty when the backend could not read one. ``backend`` names which
    backend produced the text (``"agent-browser"`` / ``"httpx"`` / ``""``).
    """

    text: str
    title: str
    backend: str
    error: str | None
    # The document the text came from — the HTTP body (httpx) or the
    # rendered DOM (agent-browser ``get html``). Lets a caller re-extract
    # from a specific content container without a second fetch. Empty when
    # the backend could not provide it.
    html: str = ""


def scrape_page_full(url: str, *, min_len: int | None = None) -> ScrapeOutcome:
    """``scrape_page_detailed`` plus the page title and the backend used.

    Same gates, same backend order, same bot-wall rejection — this is the
    one implementation, not a second scraper. Built for callers that need
    the DOCUMENT rather than an excerpt: the career listing importer stores
    ``text`` 1:1 as the JD body and derives the role from ``title``.
    """
    skip = _should_skip_url(url)
    if skip:
        return ScrapeOutcome("", "", "", skip)
    effective_min = _CONFIG.min_content_length if min_len is None else min_len
    last_error: str | None = None

    for backend in _CONFIG.backend_preference:
        if backend == "agent-browser":
            page = _try_agent_browser_page(url, min_len=effective_min)
            text, title, rendered = page if page else ("", "", "")
            if text and _looks_like_bot_wall(text):
                last_error = "bot_wall (agent-browser)"
                text = ""
            if text:
                return ScrapeOutcome(text, title, "agent-browser", None, rendered)
            if not last_error:
                health = agent_browser_health()
                if health != "healthy":
                    last_error = f"agent-browser {health}"
        elif backend == "httpx":
            page = _try_httpx_page(url, min_len=effective_min)
            text = page.text or ""
            if text and _looks_like_bot_wall(text):
                last_error = "bot_wall (httpx)"
                text = ""
            if text:
                return ScrapeOutcome(text, page.title, "httpx", None, page.html or "")
            if page.error:
                last_error = f"httpx: {page.error}"
    return ScrapeOutcome("", "", "", last_error)


def scrape_with_images(
    url: str, *, min_len: int | None = None, max_images: int = 10,
) -> tuple[str, str | None, list[str]]:
    """Scrape a URL and also extract image URLs from the page.

    Returns ``(text, last_error, image_urls)``. Image URLs are extracted
    from the raw HTML ``<img>`` tags before the HTML is stripped to text.
    The caller is responsible for downloading the images (via
    ``kb.image_resolver.download_images``).

    Only the httpx backend supports image extraction — agent-browser
    returns text only and image_urls will be empty if agent-browser
    succeeds first.
    """
    skip = _should_skip_url(url)
    if skip:
        return "", skip, []
    effective_min = _CONFIG.min_content_length if min_len is None else min_len
    last_error: str | None = None
    all_image_urls: list[str] = []

    for backend in _CONFIG.backend_preference:
        if backend == "agent-browser":
            text = _try_agent_browser(url, min_len=effective_min)
            if text and _looks_like_bot_wall(text):
                last_error = "bot_wall (agent-browser)"
                text = ""
            if text:
                return text, None, []
            if not last_error:
                health = agent_browser_health()
                if health != "healthy":
                    last_error = f"agent-browser {health}"
        elif backend == "httpx":
            text, err, imgs = _try_httpx(
                url, min_len=effective_min, extract_images=True,
            )
            if imgs:
                all_image_urls = imgs[:max_images]
            if text and _looks_like_bot_wall(text):
                last_error = "bot_wall (httpx)"
                text = ""
            if text:
                return text, None, all_image_urls
            if err:
                last_error = f"httpx: {err}"

    return "", last_error, all_image_urls


def scrape_many(urls: list[str], *, min_len: int | None = None) -> list[dict]:
    """Scrape multiple URLs in parallel.

    Returns a list of ``{url, text, error}`` dicts in the SAME order as the
    input. Concurrency is governed by the skill config. The thread pool is
    created per-call so a lingering batch can't leak threads into the
    event loop.
    """
    if not urls:
        return []
    effective_min = _CONFIG.min_content_length if min_len is None else min_len
    concurrency = max(1, min(_CONFIG.concurrency, len(urls)))

    results: list[dict] = [{"url": u, "text": "", "error": None} for u in urls]
    with ThreadPoolExecutor(max_workers=concurrency, thread_name_prefix="scrape") as pool:
        future_to_idx = {
            pool.submit(scrape_page_detailed, u, min_len=effective_min): i
            for i, u in enumerate(urls)
        }
        for fut in as_completed(future_to_idx):
            idx = future_to_idx[fut]
            try:
                text, err = fut.result()
            except Exception as exc:
                text, err = "", f"{type(exc).__name__}: {exc}"
            results[idx]["text"] = text
            results[idx]["error"] = err
    return results


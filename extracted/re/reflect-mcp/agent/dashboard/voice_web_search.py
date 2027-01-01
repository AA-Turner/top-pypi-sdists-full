# @scry.entry
# id: code.voice-web-search~b4edfbe7
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:web-search"
#   - "web-search"
#   - "topic:brave-search"
#   - "brave-search"
#   - "scope:dashboard"
#   - "dashboard"
# summary: >
#   Quick-fact web search for the /voice Overseer. POST /voice/search
#   (behind the dashboard login) takes {query}, calls the Brave Search
#   API with the key from agent/secrets/brave-search-api-key (never sent
#   to the browser), and returns up to five results as title, source and
#   one-line snippet, short enough to speak. Caps: 30 searches an hour,
#   200 a day. Every call, capped or not, appends one JSONL line (query,
#   provider, latency, result count, status, error) to
#   agent/runtime/state/voice-web-search.jsonl. Brave allows 1 request a
#   second, so calls are serialised and one 429 is retried. The provider
#   sits behind provider_search() so a Tavily switch is one function.
#   Also: voice_web_search, web_search client tool, /voice/search, Brave
#   Search API, X-Subscription-Token, search cap, search log, quick facts,
#   weather in Phoenix, Overseer search, snippets for speech.
# rationale: >
#   Lets the Overseer answer quick public facts in a second or two
#   instead of a 30-60 s ask_reflect hand-off, with the API key, the
#   limits and the usage log kept on our server.
# applies: >
#   changing the /voice web search provider, debugging a web_search
#   error, checking web search usage or cost, raising the search cap
# seeded_questions:
#   - "How does the /voice Overseer search the web?"
#   - "Where is the /voice web search log?"
#   - "voice web_search Brave key cap log"
#   - "How do I switch the Overseer search provider to Tavily?"
# @scry.entry.end
"""/voice web search: Brave Search API behind a login-only route."""
from __future__ import annotations

import html
import json
import logging
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Callable, Optional

from fastapi import Request

from agent.lib.root import resolve_project_root

_log = logging.getLogger(__name__)

_ROOT = resolve_project_root()
KEY_FILE = _ROOT / "agent" / "secrets" / "brave-search-api-key"
LOG_FILE = _ROOT / "agent" / "runtime" / "state" / "voice-web-search.jsonl"

PROVIDER = "brave"
BRAVE_URL = "https://api.search.brave.com/res/v1/web/search"
MAX_RESULTS = 5
MAX_QUERY = 200
SNIPPET_CHARS = 220
HOUR_CAP = 30
DAY_CAP = 200
TIMEOUT_S = 6.0
MIN_GAP_S = 1.05  # Brave's per-second limit is 1 request

_lock = threading.Lock()
_last_call = 0.0


class ProviderError(Exception):
    """The provider did not answer (HTTP error, timeout, bad JSON)."""

    def __init__(self, message: str, status: Optional[int] = None):
        super().__init__(message)
        self.status = status


def _read_key() -> str:
    return KEY_FILE.read_text().strip()


def brave_fetch(query: str, key: str) -> dict:
    """One Brave web search call. Raises ProviderError on any failure."""
    params = urllib.parse.urlencode({
        "q": query, "count": MAX_RESULTS, "text_decorations": "false",
    })
    req = urllib.request.Request(BRAVE_URL + "?" + params, headers={
        "Accept": "application/json",
        "X-Subscription-Token": key,
    })
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as exc:
        raise ProviderError(f"HTTP {exc.code}", status=exc.code) from exc
    except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc:
        raise ProviderError(type(exc).__name__) from exc


def _clean(text: str) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", "", text or ""))
    return re.sub(r"\s+", " ", text).strip()


def _source(item: dict) -> str:
    host = ((item.get("meta_url") or {}).get("hostname")
            or urllib.parse.urlsplit(item.get("url") or "").hostname or "")
    return host[4:] if host.startswith("www.") else host


def brave_results(data: dict) -> list:
    """Brave JSON -> [{title, source, snippet, url}], at most MAX_RESULTS."""
    out = []
    for item in ((data.get("web") or {}).get("results") or [])[:MAX_RESULTS]:
        snippet = _clean(item.get("description", ""))
        if len(snippet) < 60:
            extra = [_clean(s) for s in item.get("extra_snippets") or []]
            snippet = " ".join([snippet] + extra[:1]).strip()
        if len(snippet) > SNIPPET_CHARS:
            snippet = snippet[:SNIPPET_CHARS].rsplit(" ", 1)[0] + " ..."
        out.append({
            "title": _clean(item.get("title", "")),
            "source": _source(item),
            "snippet": snippet,
            "url": item.get("url", ""),
        })
    return out


def provider_search(query: str,
                    fetch: Optional[Callable[[str, str], dict]] = None) -> list:
    """Run one search at the provider, serialised to 1 call a second.

    The single place that knows the provider: swap this (and
    brave_results) to change providers."""
    global _last_call
    fetch = fetch or brave_fetch
    key = _read_key()
    with _lock:
        wait = MIN_GAP_S - (time.monotonic() - _last_call)
        if wait > 0:
            time.sleep(wait)
        try:
            data = fetch(query, key)
        except ProviderError as exc:
            if exc.status != 429:
                raise
            time.sleep(MIN_GAP_S)
            data = fetch(query, key)
        finally:
            _last_call = time.monotonic()
    return brave_results(data)


def _append_log(evt: dict) -> None:
    try:
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with LOG_FILE.open("a") as fh:
            fh.write(json.dumps(evt) + "\n")
    except OSError:
        _log.warning("voice_web_search: could not write log", exc_info=True)


def _counts(now: float) -> tuple:
    """(searches in the last hour, in the last day) that reached the
    provider, from the log."""
    hour = day = 0
    if not LOG_FILE.exists():
        return 0, 0
    for raw in LOG_FILE.read_text().splitlines()[-2000:]:
        try:
            evt = json.loads(raw)
        except ValueError:
            continue
        if evt.get("status") == "capped":
            continue
        age = now - float(evt.get("ts", 0))
        if age < 86400:
            day += 1
            if age < 3600:
                hour += 1
    return hour, day


def search(query: str, fetch: Optional[Callable[[str, str], dict]] = None,
           now: Optional[float] = None) -> dict:
    """The web_search tool result. Never raises; never carries the key."""
    query = re.sub(r"\s+", " ", query or "").strip()[:MAX_QUERY]
    if not query:
        return {"status": "error", "message": "No search words were given."}
    now = time.time() if now is None else now
    evt = {"ts": now,
           "at": datetime.fromtimestamp(now, timezone.utc).isoformat(),
           "query": query, "provider": PROVIDER}
    hour, day = _counts(now)
    if hour >= HOUR_CAP or day >= DAY_CAP:
        evt.update(status="capped", latency_ms=0, result_count=0,
                   error=f"cap: {hour}/h {day}/d")
        _append_log(evt)
        return {"status": "capped",
                "message": "The web search limit for now is used up."}
    t0 = time.monotonic()
    try:
        results = provider_search(query, fetch)
    except (ProviderError, OSError) as exc:
        evt.update(status="error", result_count=0, error=str(exc)[:200],
                   latency_ms=int((time.monotonic() - t0) * 1000))
        _append_log(evt)
        return {"status": "error", "message": "The web search did not answer."}
    evt.update(status="ok" if results else "no_results",
               result_count=len(results), error=None,
               latency_ms=int((time.monotonic() - t0) * 1000))
    _append_log(evt)
    if not results:
        return {"status": "no_results", "query": query, "results": []}
    return {"status": "ok", "query": query, "results": results}


def register_routes(app, authed_fn, denied_fn) -> None:
    """POST /voice/search {query} -> search() result."""
    import asyncio
    from fastapi.responses import JSONResponse

    @app.post("/voice/search")
    async def voice_web_search(request: Request):
        if not authed_fn(request):
            return denied_fn(request)
        try:
            body = await request.json()
        except ValueError:
            body = {}
        query = body.get("query", "") if isinstance(body, dict) else ""
        result = await asyncio.to_thread(search, str(query))
        return JSONResponse(result, headers={"Cache-Control": "no-store"})

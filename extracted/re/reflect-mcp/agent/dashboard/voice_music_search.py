# @scry.entry
# id: code.voice-music-search~cc0c3b71
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:music"
#   - "music"
#   - "topic:wikimedia-commons"
#   - "wikimedia-commons"
#   - "topic:internet-archive"
#   - "internet-archive"
#   - "scope:dashboard"
#   - "dashboard"
# summary: >
#   Named-piece music search and same-origin stream proxy for /voice
#   (unit M1 of design.voice-named-music~02b3c082). GET
#   /voice/music/search?q= tries the local catalogue ("some music"),
#   then Wikimedia Commons, then the Internet Archive; keeps only
#   public domain, CC0, CC BY and CC BY-SA recordings whose composer and
#   work number match; returns one ordered movement list plus up to
#   three near misses. Results are cached 24 h in
#   agent/runtime/state/voice-music-search-cache.json. GET
#   /voice/music/stream/<id> proxies the upstream MP3 with Range, and
#   the first fetch of a track appends to voice-music-played.jsonl.
#   Also: voice_music_search, /voice/music/search, /voice/music/stream,
#   play named piece, Rachmaninoff, Musopen, Commons videoinfo mp3
#   derivative, archive advancedsearch, music proxy Range 206, played
#   log, not_found near_misses.
# rationale: >
#   Lets the Overseer play a piece the originator names instead of one
#   fixed ambient loop, using only recordings we may stream, and keeps
#   upstream hosts and CORS out of the page.
# applies: >
#   changing /voice music providers, debugging a music search miss,
#   adding a paid music provider, checking which recording /voice played
# seeded_questions:
#   - "How does /voice find a recording of a named piece?"
#   - "Where is the log of music /voice played?"
#   - "voice music search Commons Archive provider"
#   - "voice music stream proxy Range"
# @scry.entry.end
"""/voice named-piece music: search providers, cache, stream proxy."""
from __future__ import annotations

import hashlib
import html
import json
import logging
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Callable, Optional

from agent.dashboard.voice_music_match import (
    content_tokens, is_generic_query, licence_label, match_candidate,
    normalise_tokens, split_title,
)
from fastapi import Request

from agent.dashboard import voice_state as _voice_state
from agent.lib.root import resolve_project_root

_log = logging.getLogger(__name__)

_STATE_DIR = resolve_project_root() / "agent" / "runtime" / "state"
CACHE_FILE = _STATE_DIR / "voice-music-search-cache.json"
PLAYED_FILE = _STATE_DIR / "voice-music-played.jsonl"
CACHE_TTL_S = 24 * 3600
PLAYED_DEDUPE_S = 30 * 60
MAX_QUERY = 200

UA = ("reflect-voice-music/1.0 (https://reflecttech.ai; "
      "music search for a private dashboard)")
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
ARCHIVE_SEARCH = "https://archive.org/advancedsearch.php"
ARCHIVE_META = "https://archive.org/metadata/"
_ARCHIVE_MP3_FORMATS = ("VBR MP3", "MP3", "128Kbps MP3", "64Kbps MP3")
_ARCHIVE_META_MAX = 3

LOCAL_TRACK = {
    "file": "ambient-ck61.mp3",
    "title": "Ambient music test, Yamaha CK61",
    "performer": "Wilfredo Rodríguez",
    "licence": "CC0",
    "source_url": ("https://commons.wikimedia.org/wiki/"
                   "File:Ambient_music_test,_Yamaha_CK61.flac"),
    "duration_s": 198,
}


class ProviderError(Exception):
    """A provider could not answer (HTTP error, busy, bad JSON)."""


def fetch_json(url: str, timeout: float = 8.0) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.load(resp)
    except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc:
        raise ProviderError(str(exc)) from exc
    if isinstance(data, dict) and "error" in data:
        raise ProviderError(str(data["error"])[:200])
    return data


def _strip_html(text: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", text or "")).strip()


def _plain_url(url: str) -> str:
    return url.split("?", 1)[0]


def track_id(file_url: str) -> str:
    return hashlib.sha1(file_url.encode()).hexdigest()[:16]


def _search_terms(query: str) -> str:
    return " ".join(content_tokens(normalise_tokens(query)))


# ---------------------------------------------------------------- Commons

BUSY_RETRIES = 2
BUSY_DELAY_S = 1.5


def _fetch_retry_busy(url: str, fetch: Callable[[str], dict]) -> dict:
    """Commons search often answers cirrussearch-too-busy-error for a
    moment; retry that error only, at most BUSY_RETRIES times."""
    for attempt in range(BUSY_RETRIES + 1):
        try:
            return fetch(url)
        except ProviderError as exc:
            if "too-busy" not in str(exc) or attempt == BUSY_RETRIES:
                raise
            time.sleep(BUSY_DELAY_S)
    raise ProviderError("unreachable")

def commons_candidates(query: str, fetch: Callable[[str], dict]):
    """Return (candidates, near_miss_titles) from Wikimedia Commons."""
    params = {"action": "query", "list": "search", "format": "json",
              "srsearch": _search_terms(query) + " filetype:audio",
              "srnamespace": "6", "srlimit": "30"}
    data = _fetch_retry_busy(COMMONS_API + "?" + urllib.parse.urlencode(params), fetch)
    hits = (data.get("query") or {}).get("search") or []
    wanted, misses = {}, []
    for rank, hit in enumerate(hits):
        title = hit.get("title", "")
        if re.search(r"\.(midi?|mid)$", title, re.I):
            continue
        parts = split_title(title)
        m = match_candidate(query, parts["work_text"])
        if m["ok"]:
            wanted[title] = (rank, parts, m["score"])
        elif m["reason"] == "different_work_number":
            misses.append({"title": parts["work_text"], "source": "commons",
                           "reason": "different_work_number"})
    if not wanted:
        return [], misses
    titles = list(wanted)
    params = {"action": "query", "format": "json", "prop": "videoinfo",
              "viprop": "url|mime|size|extmetadata|derivatives",
              "titles": "|".join(titles[:50])}
    info = fetch(COMMONS_API + "?" + urllib.parse.urlencode(params))
    out = []
    for page in ((info.get("query") or {}).get("pages") or {}).values():
        title = page.get("title", "")
        if title not in wanted or not page.get("videoinfo"):
            continue
        rank, parts, score = wanted[title]
        vi = page["videoinfo"][0]
        mp3 = vi.get("url") if vi.get("mime") == "audio/mpeg" else None
        for d in vi.get("derivatives") or []:
            if not mp3 and (d.get("transcodekey") == "mp3"
                            or d.get("type") == "audio/mpeg"):
                mp3 = d.get("src")
        if not mp3:
            continue
        em = vi.get("extmetadata") or {}
        raw = (em.get("LicenseShortName") or {}).get("value")
        out.append({
            "source": "commons", "rank": rank, "score": score,
            "group": parts["work_key"] + "|" + parts["performer"],
            "work": parts["work_text"], "movement": parts["movement"],
            "performer": parts["performer"],
            "credit": _strip_html((em.get("Credit") or {}).get("value", ""))[:120],
            "track_title": re.sub(r"^File:|\.[A-Za-z0-9]{2,5}$", "", title),
            "licence": licence_label(raw), "licence_raw": raw,
            "source_url": vi.get("descriptionurl", ""),
            "file_url": _plain_url(mp3),
            "duration_s": round(vi["duration"]) if vi.get("duration") else None,
        })
    return out, misses


# ---------------------------------------------------------------- Archive

def archive_candidates(query: str, fetch: Callable[[str], dict]):
    """Return (candidates, near_misses) from the Internet Archive."""
    params = [("q", _search_terms(query) + " AND mediatype:audio"),
              ("fl[]", "identifier"), ("fl[]", "title"),
              ("fl[]", "creator"), ("fl[]", "licenseurl"),
              ("rows", "30"), ("output", "json")]
    data = fetch(ARCHIVE_SEARCH + "?" + urllib.parse.urlencode(params))
    docs = (data.get("response") or {}).get("docs") or []
    out, misses, fetched = [], [], 0
    for rank, doc in enumerate(docs):
        title = str(doc.get("title") or "")
        m = match_candidate(query, title)
        if not m["ok"]:
            if m["reason"] == "different_work_number":
                misses.append({"title": title, "source": "archive",
                               "reason": "different_work_number"})
            continue
        licence = licence_label(doc.get("licenseurl"))
        if not licence:
            misses.append({"title": title, "source": "archive",
                           "reason": "no_usable_licence"})
            continue
        if fetched >= _ARCHIVE_META_MAX:
            continue
        fetched += 1
        ident = doc["identifier"]
        meta = fetch(ARCHIVE_META + urllib.parse.quote(ident))
        creator = doc.get("creator") or ""
        if isinstance(creator, list):
            creator = ", ".join(creator)
        files = [f for f in meta.get("files") or []
                 if f.get("format") in _ARCHIVE_MP3_FORMATS]
        best = next((fmt for fmt in _ARCHIVE_MP3_FORMATS
                     if any(f.get("format") == fmt for f in files)), None)
        for f in files:
            if f.get("format") != best:
                continue
            track = str(f.get("track") or "").split("/")[0]
            out.append({
                "source": "archive", "rank": rank, "score": m["score"],
                "group": "ia:" + ident, "work": title,
                "movement": int(track) if track.isdigit() else None,
                "performer": creator, "credit": "Internet Archive",
                "track_title": f.get("title") or f.get("name"),
                "licence": licence, "licence_raw": doc.get("licenseurl"),
                "source_url": "https://archive.org/details/" + ident,
                "file_url": ("https://archive.org/download/" + ident + "/"
                             + urllib.parse.quote(f["name"])),
                "duration_s": round(float(f["length"])) if _num(f.get("length")) else None,
            })
    return out, misses


def _num(v) -> bool:
    try:
        float(v)
        return True
    except (TypeError, ValueError):
        return False


# ---------------------------------------------------------------- search

def _groups(cands: list) -> list:
    """Group per-file candidates into sets, best first.

    Within a set, files are ordered by movement; a second file for the
    same movement is dropped. Unlicensed files are removed; a set left
    empty becomes a near miss (reason no_usable_licence).
    """
    by = {}
    for c in cands:
        by.setdefault(c["group"], []).append(c)
    groups = []
    for members in by.values():
        members.sort(key=lambda c: (c["movement"] is None,
                                    c["movement"] or 0, c["rank"]))
        seen, tracks = set(), []
        for c in members:
            if c["movement"] is not None and c["movement"] in seen:
                continue
            seen.add(c["movement"])
            tracks.append(c)
        groups.append({
            "tracks": [t for t in tracks if t["licence"]],
            "all": tracks,
            "score": max(t["score"] for t in tracks),
            "rank": min(t["rank"] for t in tracks),
        })
    groups.sort(key=lambda g: (-round(g["score"], 3), -len(g["all"]), g["rank"]))
    return groups


def _result_from_group(query: str, g: dict, provider: str, tried: list) -> tuple:
    first = g["tracks"][0]
    tracks, registry = [], {}
    for n, t in enumerate(g["tracks"], 1):
        tid = track_id(t["file_url"])
        tracks.append({"id": tid, "n": n, "title": t["track_title"],
                       "duration_s": t["duration_s"],
                       "url": f"/voice/music/stream/{tid}",
                       "licence": t["licence"], "source_url": t["source_url"]})
        registry[tid] = {"file_url": t["file_url"], "source_url": t["source_url"],
                         "title": t["track_title"], "work": t["work"],
                         "performer": t["performer"] or t["credit"],
                         "licence": t["licence"], "query": query,
                         "source": provider}
    licences = sorted({t["licence"] for t in g["tracks"]})
    result = {
        "status": "ok", "query": query, "source": provider,
        "title": first["work"], "performer": first["performer"],
        "credit": first["credit"], "licence": ", ".join(licences),
        "source_url": first["source_url"], "tracks": tracks,
        "near_misses": [], "tried": tried,
    }
    return result, registry


def _local_result(query: str) -> tuple:
    t = LOCAL_TRACK
    result = {
        "status": "ok", "query": query, "source": "local",
        "title": t["title"], "performer": t["performer"], "credit": "",
        "licence": t["licence"], "source_url": t["source_url"],
        "tracks": [{"id": "local-" + t["file"][:-4], "n": 1,
                    "title": t["title"], "duration_s": t["duration_s"],
                    "url": "/voice/music/file/" + t["file"],
                    "licence": t["licence"], "source_url": t["source_url"]}],
        "near_misses": [], "tried": ["local"],
    }
    return result, {}


PROVIDERS = (("commons", commons_candidates), ("archive", archive_candidates))


def run_search(query: str, fetch: Callable[[str], dict] = fetch_json) -> tuple:
    """Search all providers in order. Returns (result, registry, cacheable)."""
    if is_generic_query(query):
        r, reg = _local_result(query)
        return r, reg, True
    tried, failed, misses = [], [], []
    for name, provider in PROVIDERS:
        try:
            cands, prov_misses = provider(query, fetch)
        except (ProviderError, KeyError, TypeError) as exc:
            _log.warning("voice_music: %s failed for %r: %s", name, query, exc)
            failed.append(name)
            continue
        tried.append(name)
        misses += prov_misses
        for g in _groups(cands):
            if g["tracks"]:
                r, reg = _result_from_group(query, g, name, tried)
                return r, reg, True
            misses.append({"title": g["all"][0]["work"], "source": name,
                           "reason": "no_usable_licence"})
    seen, near = set(), []
    for m in misses:
        key = " ".join(normalise_tokens(m["title"]))
        if key not in seen:
            seen.add(key)
            near.append(m)
    result = {"status": "not_found", "query": query, "tracks": [],
              "near_misses": near[:3], "tried": tried, "failed": failed}
    return result, {}, not failed


# ---------------------------------------------------------------- cache

_lock = threading.Lock()
_registry: dict = {}
_played_at: dict = {}


def _load_cache() -> dict:
    try:
        return json.loads(_voice_state.path(CACHE_FILE).read_text())
    except (OSError, ValueError):
        return {}


def _save_cache(cache: dict) -> None:
    now = time.time()
    cache = {k: v for k, v in cache.items() if now - v.get("at", 0) < CACHE_TTL_S}
    # voice_state.path(): a second dashboard process keeps its own cache.
    path = _voice_state.path(CACHE_FILE)
    tmp = path.with_suffix(".tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_text(json.dumps(cache))
        os.replace(tmp, path)
    except OSError as exc:
        _log.warning("voice_music: cache write failed: %s", exc)


def search(query: str, fetch: Callable[[str], dict] = fetch_json) -> dict:
    """Cached search. Same normalised query within 24 h -> same answer."""
    query = (query or "").strip()[:MAX_QUERY]
    key = " ".join(normalise_tokens(query))
    if is_generic_query(query):
        # Answered locally, never from the cache: an earlier build cached
        # "not_found" for phrasings such as "one more music thing".
        result, registry, _ = run_search(query, fetch)
        return {**result, "cached": False}
    with _lock:
        hit = _load_cache().get(key)
    if hit and time.time() - hit.get("at", 0) < CACHE_TTL_S:
        with _lock:
            _registry.update(hit.get("registry") or {})
        return {**hit["result"], "cached": True}
    result, registry, cacheable = run_search(query, fetch)
    with _lock:
        _registry.update(registry)
        if cacheable:
            cache = _load_cache()
            cache[key] = {"at": time.time(), "result": result, "registry": registry}
            _save_cache(cache)
    return {**result, "cached": False}


def lookup_track(tid: str) -> Optional[dict]:
    with _lock:
        if tid in _registry:
            return _registry[tid]
        for entry in _load_cache().values():
            reg = entry.get("registry") or {}
            if tid in reg:
                _registry[tid] = reg[tid]
                return reg[tid]
    return None


def log_played(tid: str, entry: dict) -> bool:
    """Append one line per recording that starts playing (deduped 30 min)."""
    now = time.time()
    with _lock:
        if now - _played_at.get(tid, 0) < PLAYED_DEDUPE_S:
            return False
        _played_at[tid] = now
    rec = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)),
           "query": entry.get("query"), "title": entry.get("title"),
           "work": entry.get("work"), "performer": entry.get("performer"),
           "licence": entry.get("licence"), "source": entry.get("source"),
           "source_url": entry.get("source_url"), "file_url": entry.get("file_url")}
    try:
        path = _voice_state.path(PLAYED_FILE)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except OSError as exc:
        _log.warning("voice_music: played log write failed: %s", exc)
    return True


# ---------------------------------------------------------------- stream

_ALLOWED_HOSTS = ("upload.wikimedia.org", "archive.org")
_PASS_HEADERS = ("content-length", "content-range", "accept-ranges",
                 "last-modified", "etag")


def _host_allowed(url: str) -> bool:
    host = urllib.parse.urlsplit(url).hostname or ""
    return any(host == h or host.endswith("." + h) for h in _ALLOWED_HOSTS)


class _Upstream:
    """One open upstream response: status, headers, chunks(), close()."""

    def __init__(self, session, resp):
        self._session, self._resp = session, resp
        self.status = resp.status
        self.headers = {k.lower(): v for k, v in resp.headers.items()}

    async def chunks(self):
        async for chunk in self._resp.content.iter_chunked(64 * 1024):
            yield chunk

    async def close(self):
        self._resp.release()
        await self._session.close()


async def open_upstream(url: str, headers: dict) -> _Upstream:
    import aiohttp
    timeout = aiohttp.ClientTimeout(total=None, sock_connect=10, sock_read=30)
    session = aiohttp.ClientSession(timeout=timeout)
    try:
        resp = await session.get(url, headers=headers, allow_redirects=True)
    except Exception:
        await session.close()
        raise
    return _Upstream(session, resp)


def _starts_at_zero(range_header: Optional[str]) -> bool:
    if not range_header:
        return True
    m = re.match(r"bytes=(\d+)-", range_header.strip())
    return bool(m) and int(m.group(1)) == 0


async def stream_response(tid: str, range_header: Optional[str]):
    """Proxy one registered track, passing Range through."""
    from fastapi.responses import JSONResponse, StreamingResponse

    entry = lookup_track(tid)
    if not entry or not _host_allowed(entry["file_url"]):
        return JSONResponse({"error": "unknown track"}, status_code=404)
    headers = {"User-Agent": UA}
    if range_header:
        headers["Range"] = range_header
    try:
        up = await open_upstream(entry["file_url"], headers)
    except Exception as exc:
        _log.warning("voice_music: upstream open failed %s: %s", tid, exc)
        return JSONResponse({"error": "upstream unavailable"}, status_code=502)
    if up.status not in (200, 206):
        status = up.status
        await up.close()
        code = 416 if status == 416 else 502
        return JSONResponse({"error": f"upstream {status}"}, status_code=code)
    if _starts_at_zero(range_header):
        log_played(tid, entry)
    out = {k: v for k, v in up.headers.items() if k in _PASS_HEADERS}
    out.setdefault("accept-ranges", "bytes")
    out["cache-control"] = "no-store"

    async def body():
        try:
            async for chunk in up.chunks():
                yield chunk
        finally:
            await up.close()

    return StreamingResponse(body(), status_code=up.status,
                             media_type="audio/mpeg", headers=out)


def register_routes(app, authed_fn, denied_fn) -> None:
    """GET /voice/music/search and GET /voice/music/stream/<id>."""
    import asyncio
    from fastapi.responses import JSONResponse

    @app.get("/voice/music/search")
    async def voice_music_search(request: Request, q: str = ""):
        if not authed_fn(request):
            return denied_fn(request)
        result = await asyncio.to_thread(search, q)
        return JSONResponse(result, headers={"Cache-Control": "no-store"})

    @app.get("/voice/music/stream/{tid}")
    async def voice_music_stream(request: Request, tid: str):
        if not authed_fn(request):
            return denied_fn(request)
        if not re.fullmatch(r"[0-9a-f]{16}", tid):
            return JSONResponse({"error": "unknown track"}, status_code=404)
        return await stream_response(tid, request.headers.get("range"))

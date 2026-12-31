"""URL → media acquisition via yt-dlp: probe metadata, fetch captions or audio.

Every function here is SYNCHRONOUS and blocking (yt-dlp is a sync library) —
callers run them through ``asyncio.to_thread`` with their own ``wait_for``
budget. yt-dlp is an optional dependency (``pip install 'agntspace[media]'``);
its absence raises a terminal :class:`MediaFetchError` with the install hint,
never an ImportError that a broad except would bury.

Outbound-URL safety: :func:`check_url_safe` runs
:func:`agntspace.infra.url_safety.classify_url_resolved` (scheme allowlist,
hostname block/allow lists, private-IP + DNS-rebind refusal) before yt-dlp
ever sees the URL.

# robots-exempt: robots.txt is deliberately NOT consulted on this path.
# robots governs CRAWLERS — automated discovery across many pages. This
# module fetches exactly ONE video the user personally named, the moral
# equivalent of the user pressing play in their browser; youtube.com's
# robots.txt disallows /watch wholesale, so applying it here would deny the
# entire feature while defending nobody. The research/scrape pipelines
# (crawl-shaped) keep their WebsitePolicy gate unchanged. ADR in
# tasks/decisions.md (2026-08-12); guard coverage in
# tests/arch/test_scrape_safety_enforced.py::TestMediaFetcherGuards.

Subprocess note (pythonw daemon): the download path selects a SINGLE
``bestaudio``/``best`` format and configures no postprocessors, so yt-dlp
never spawns an ffmpeg merge/convert subprocess — which matters because
yt-dlp exposes no ``creationflags`` hook and a console child would flash a
window under the headless daemon (see infra/process_flags.py).
"""

from __future__ import annotations

import logging
import os
import shutil
import urllib.parse
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

MEDIA_DEPS_MISSING_MSG = (
    "Media transcription requires the optional 'media' extra. "
    "Install with: pip install 'agntspace[media]'"
)

# Stable reason-kind id shared with media.yaml `error_patterns` and the
# failure-remediation catalog. The fetch rotates user agents only for this
# kind; the message needles that map onto it are strategy in the YAML.
TIKTOK_WEBPAGE_UNEXPECTED = "tiktok_webpage_unexpected"

# Error-message classification fallback. The live vocabulary is strategy and
# lives in media-transcribe/config/media.yaml (`error_patterns:`) so users can
# extend it as platforms change their wording; this floor keeps the module
# functional when the YAML is unreadable.
_DEFAULT_ERROR_PATTERNS: dict[str, list[str]] = {  # arch:deterministic — degraded-mode floor for YAML-absent boots
    "needs_cookies": [
        "login required", "sign in to confirm your age", "requested content is not available",
        "use --cookies", "account has been", "log in", "logged-in", "private video",
        "this video is only available for registered users",
    ],
    "bot_challenge": [
        # Challenge-page wording only. A CDN 403 is a failed download;
        # listing it here made every such failure a terminal "bot challenge"
        # (measured 2026-10-27: YouTube HTTP 403 on a video the probe had
        # already described).
        "sign in to confirm you're not a bot", "not a bot", "captcha",
    ],
    TIKTOK_WEBPAGE_UNEXPECTED: [
        "unexpected response from webpage request",
    ],
    "geo_blocked": [
        "not available in your country", "geo restricted", "geo-restricted",
        "not made this video available in your country",
    ],
    "drm": ["drm", "protected by widevine", "this video is drm protected"],
    "unavailable": [
        "video unavailable", "has been removed", "does not exist", "no longer available",
        "account terminated", "video is not available", "http error 404",
    ],
    "unsupported_platform": ["unsupported url", "no suitable extractor"],
}


@dataclass(frozen=True)
class MediaProbe:
    """Metadata for one probed media URL — everything filing + gating needs."""

    url: str                     # canonical webpage_url
    video_id: str
    platform: str                # extractor_key, lowercased ("youtube", "tiktok")
    title: str
    uploader: str
    published: str               # ISO date "YYYY-MM-DD", or ""
    duration_seconds: float      # 0.0 when the platform doesn't report it
    language: str                # platform-declared language code, or ""
    chapters: list[dict] = field(default_factory=list)   # {start_time, end_time, title}
    manual_caption_langs: list[str] = field(default_factory=list)
    auto_caption_langs: list[str] = field(default_factory=list)
    is_live: bool = False
    kind: str = "video"          # yt-dlp _type: "video" | "playlist" | ...

    @property
    def media_key(self) -> str:
        return f"{self.platform}:{self.video_id}"


class MediaFetchError(Exception):
    """A classified acquisition failure.

    ``reason_kind`` is the stable key that remediation text, activity events
    and the jobs UI all share (Rule 26 — one error, one explanation).
    ``retryable`` decides work-queue semantics: True → raise through to the
    queue's backoff; False → the handler returns a terminal skip.
    """

    def __init__(self, message: str, *, reason_kind: str, retryable: bool = False):
        super().__init__(message)
        self.reason_kind = reason_kind
        self.retryable = retryable


def _require_yt_dlp():
    try:
        import yt_dlp  # noqa: PLC0415 — optional dep, lazy by design

        return yt_dlp
    except ImportError as exc:
        raise MediaFetchError(
            MEDIA_DEPS_MISSING_MSG, reason_kind="deps_missing", retryable=False
        ) from exc


def yt_dlp_available() -> bool:
    """True when the optional yt-dlp dependency is importable."""
    try:
        import yt_dlp  # noqa: F401, PLC0415

        return True
    except ImportError:
        return False


def check_url_safe(url: str, safety_cfg: dict) -> None:
    """SSRF/scheme/hostname gate — raises a terminal MediaFetchError on refusal.

    Blocking (does DNS resolution) — call via ``asyncio.to_thread``. Uses the
    same url-safety skill config vocabulary as the scrape tools.
    """
    from agntspace.infra.url_safety import classify_url_resolved

    if not safety_cfg.get("enabled", True):
        return
    verdict = classify_url_resolved(
        url,
        scheme_allowlist=safety_cfg.get("scheme_allowlist") or ("http", "https"),
        hostname_blocklist=safety_cfg.get("hostname_blocklist") or (),
        hostname_allowlist=safety_cfg.get("hostname_allowlist") or (),
        block_private_ips=bool(safety_cfg.get("block_private_ips", True)),
    )
    if not verdict.allowed:
        raise MediaFetchError(
            f"URL refused by safety policy ({verdict.reason}): {verdict.detail or url}",
            reason_kind="unsafe_url",
            retryable=False,
        )


def _which_js_runtime(name: str) -> str | None:
    """Path to a JS runtime binary, or None.

    ``shutil.which`` first. On Windows a user-level Node install lives in
    ``Program Files\\nodejs`` even when the service process has a PATH that
    does not include it.
    """
    found = shutil.which(name)
    if found:
        return found
    if os.name != "nt" or name != "node":
        return None
    for env in ("ProgramFiles", "ProgramFiles(x86)"):
        root = os.environ.get(env)
        if not root:
            continue
        candidate = os.path.join(root, "nodejs", "node.exe")
        if os.path.isfile(candidate):
            return candidate
    return None


def discover_js_runtimes(
    which: Callable[[str], str | None] | None = None,
) -> dict[str, dict[str, str]]:
    """Local runtimes yt-dlp may use to execute a site's own player script.

    The script builds the media URL (signature / n parameter). It is the
    same script the site's player runs. An empty result leaves yt-dlp's
    default, which enables deno only — a Node install is then ignored and
    YouTube answers the resulting media URL with HTTP 403.
    """
    find = which or _which_js_runtime
    found: dict[str, dict[str, str]] = {}
    for name in _JS_RUNTIMES:
        path = find(name)
        if path:
            found[name] = {"path": path}
    return found


def player_js_ready() -> bool:
    """True when a runtime binary AND the solver scripts are importable.

    ``yt-dlp-ejs`` ships the scripts. The runtime executes them. Either
    one alone still yields a CDN 403 on current YouTube player clients.
    """
    if not discover_js_runtimes():
        return False
    try:
        import yt_dlp_ejs  # noqa: F401, PLC0415 — optional media extra
    except ImportError:
        return False
    return True


def classify_download_error(
    message: str,
    error_patterns: dict | None = None,
    *,
    js_runtime_ready: bool | None = None,
) -> str:
    """Map a yt-dlp error message onto a stable reason kind.

    First matching kind wins, in the vocabulary's declared order. Unknown
    messages return ``"download_failed"`` — the retryable catch-all — so an
    unrecognized transient error keeps its retry budget instead of being
    misfiled as permanent.

    A challenge page (``not a bot``, ``captcha``) stays ``bot_challenge``.
    A CDN 403 filed under that kind by a stale pattern list is a download
    failure, or ``player_js_missing`` when no local runtime can run the
    player script.
    """
    text = (message or "").lower()
    patterns = error_patterns if isinstance(error_patterns, dict) else _DEFAULT_ERROR_PATTERNS
    kind = "download_failed"
    for candidate, needles in patterns.items():
        if not isinstance(needles, (list, tuple)):
            continue
        if any(str(n).lower() in text for n in needles):
            kind = str(candidate)
            break
    transport = any(needle in text for needle in _TRANSPORT_MISLABELS)
    challenge = any(marker in text for marker in _CHALLENGE_MARKERS)
    if kind == "bot_challenge" and transport and not challenge:
        kind = "download_failed"
    if kind == "download_failed" and "http error 403" in text and not challenge:
        ready = player_js_ready() if js_runtime_ready is None else js_runtime_ready
        if not ready:
            return "player_js_missing"
    return kind


_TERMINAL_REASONS = frozenset(  # arch:deterministic — work-queue retry-semantics table (which reason KINDS are permanent), not content strategy; the message→kind vocabulary that feeds it IS strategy and lives in media.yaml error_patterns
    {"needs_cookies", "bot_challenge", "player_js_missing", "geo_blocked", "drm",
     "unavailable", "unsupported_platform", "unsafe_url", "deps_missing",
     "no_audio_stream", TIKTOK_WEBPAGE_UNEXPECTED}
)

# Needles that are transport failures. A stale media.yaml may still file
# them under bot_challenge; they are not a challenge page.
_TRANSPORT_MISLABELS = ("http error 403", "unable to extract", "blocked")  # arch:deterministic — yt-dlp's English transport errors, not a content vocabulary
_CHALLENGE_MARKERS = ("not a bot", "captcha")

# yt-dlp's supported runtimes, highest priority first. Only deno is enabled
# unless the caller passes js_runtimes. This machine has Node and no Deno.
_JS_RUNTIMES = ("deno", "node", "bun", "quickjs")  # arch:deterministic — yt-dlp runtime names, not content strategy


def _raise_classified(message: str, error_patterns: dict | None) -> None:
    kind = classify_download_error(message, error_patterns)
    raise MediaFetchError(
        message, reason_kind=kind, retryable=kind not in _TERMINAL_REASONS
    )


def _hostname(url: str) -> str:
    try:
        return (urllib.parse.urlparse(url).hostname or "").lower().rstrip(".")
    except ValueError:
        return ""


def _host_matches(host: str, suffix: str) -> bool:
    """True when ``host`` is ``suffix`` or a subdomain of it.

    ``tiktok.com.evil.example`` does not match ``tiktok.com``. The suffix
    itself is strategy; this comparison is the deterministic host check.
    """
    suffix = str(suffix or "").lower().strip().lstrip(".")
    if not host or not suffix or "/" in suffix:
        return False
    return host == suffix or host.endswith("." + suffix)


def user_agents_for_url(url: str, overrides: list | None) -> list[str]:
    """User-Agent attempts for this URL, in order.

    ``[""]`` means one attempt with yt-dlp's own identity. A matching
    override contributes only the configured agents: yt-dlp 2026.10.21's
    default is a random Chrome 145-151, and TikTok answers that whole
    range with a short error page, so the default is not a last resort.
    Host suffixes and agent strings come from
    ``acquisition.user_agent_overrides`` in media.yaml.
    """
    host = _hostname(url)
    if not host or not isinstance(overrides, list):
        return [""]
    for entry in overrides:
        if not isinstance(entry, dict):
            continue
        hosts = entry.get("hosts") or []
        if not any(_host_matches(host, host_suffix) for host_suffix in hosts):
            continue
        agents = [
            str(agent).strip()
            for agent in (entry.get("user_agents") or [])
            if str(agent).strip()
        ]
        return agents or [""]
    return [""]


def _opts_for_attempt(opts: dict[str, Any], user_agent: str) -> dict[str, Any]:
    if not user_agent:
        return opts
    headers = dict(opts.get("http_headers") or {})
    headers["User-Agent"] = user_agent
    return {**opts, "http_headers": headers}


def _guarded(yt_dlp, opts: dict, error_patterns: dict | None, what: str, fn):
    """Run one YoutubeDL call. DownloadError is classified; anything else
    stays the retryable ``download_failed`` the callers already used."""
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            return fn(ydl)
    except yt_dlp.utils.DownloadError as exc:
        _raise_classified(str(exc), error_patterns)
    except MediaFetchError:
        raise
    except Exception as exc:
        raise MediaFetchError(
            f"{what}: {exc}", reason_kind="download_failed", retryable=True
        ) from exc


def _over_user_agents(url: str, overrides: list | None, attempt):
    """Call ``attempt(user_agent)``. Rotate only on the TikTok webpage refusal.

    A login wall, DRM block, or missing video is not an identity problem —
    the next user agent would get the same answer.
    """
    agents = user_agents_for_url(url, overrides)
    last: MediaFetchError | None = None
    for index, user_agent in enumerate(agents):
        try:
            return attempt(user_agent)
        except MediaFetchError as exc:
            last = exc
            if exc.reason_kind != TIKTOK_WEBPAGE_UNEXPECTED or index == len(agents) - 1:
                raise
            log.info(
                "media fetch: TikTok refused user agent %d of %d; trying the next",
                index + 1, len(agents),
            )
    raise last  # pragma: no cover — the loop returns or raises


def _base_opts(cookies_file: str = "") -> dict[str, Any]:
    opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "socket_timeout": 30,
        "retries": 2,
        "color": "never",
        # DASH m4a from YouTube is readable without the ffmpeg remux yt-dlp
        # would otherwise run. That remux is a console subprocess, which
        # flashes a window under the headless daemon. Measured 2026-10-27:
        # the unfixed file still probes as an audio stream.
        "fixup": "never",
    }
    if cookies_file:
        opts["cookiefile"] = cookies_file
    # A found runtime executes the site's player script so the media URL
    # is one the CDN will serve. Omitting this leaves yt-dlp's deno-only
    # default, and a Node-only machine gets HTTP 403.
    runtimes = discover_js_runtimes()
    if runtimes:
        opts["js_runtimes"] = runtimes
    return opts


def _iso_date(upload_date: str) -> str:
    """yt-dlp's YYYYMMDD → ISO YYYY-MM-DD; anything malformed → ""."""
    s = str(upload_date or "").strip()
    if len(s) == 8 and s.isdigit():
        return f"{s[0:4]}-{s[4:6]}-{s[6:8]}"
    return ""


def probe_url(
    url: str,
    *,
    cookies_file: str = "",
    error_patterns: dict | None = None,
    user_agent_overrides: list | None = None,
) -> MediaProbe:
    """Fetch metadata only (no media download). Blocking — run in a thread."""
    yt_dlp = _require_yt_dlp()
    base = {**_base_opts(cookies_file), "skip_download": True}

    def once(user_agent: str) -> dict:
        opts = _opts_for_attempt(base, user_agent)
        return _guarded(
            yt_dlp, opts, error_patterns, "probe failed",
            lambda ydl: ydl.extract_info(url, download=False) or {},
        )

    info = _over_user_agents(url, user_agent_overrides, once) or {}
    kind = str(info.get("_type") or "video")
    subtitles = info.get("subtitles") or {}
    auto_caps = info.get("automatic_captions") or {}
    return MediaProbe(
        url=str(info.get("webpage_url") or url),
        video_id=str(info.get("id") or ""),
        platform=str(info.get("extractor_key") or "web").lower(),
        title=str(info.get("title") or ""),
        uploader=str(info.get("uploader") or info.get("channel") or ""),
        published=_iso_date(info.get("upload_date", "")),
        duration_seconds=float(info.get("duration") or 0.0),
        language=str(info.get("language") or ""),
        chapters=[
            {
                "start_time": float(c.get("start_time") or 0.0),
                "end_time": float(c.get("end_time") or 0.0),
                "title": str(c.get("title") or ""),
            }
            for c in (info.get("chapters") or [])
            if isinstance(c, dict)
        ],
        manual_caption_langs=sorted(subtitles.keys()),
        auto_caption_langs=sorted(auto_caps.keys()),
        is_live=bool(info.get("is_live")),
        kind=kind,
    )


def download_captions(
    url: str,
    lang: str,
    dest_dir: Path,
    *,
    auto: bool = False,
    cookies_file: str = "",
    error_patterns: dict | None = None,
    user_agent_overrides: list | None = None,
) -> Path:
    """Download ONE caption track as VTT/SRT; returns the file path.

    ``auto=False`` fetches only human-authored tracks; ``auto=True`` accepts
    the platform's machine captions (config-gated — quality varies). Blocking —
    run in a thread. Raises MediaFetchError when the track can't be fetched
    (callers fall back to the audio+whisper path, so a caption failure is
    never fatal to the transcription).
    """
    yt_dlp = _require_yt_dlp()
    dest_dir.mkdir(parents=True, exist_ok=True)
    base = {
        **_base_opts(cookies_file),
        "skip_download": True,
        "writesubtitles": not auto,
        "writeautomaticsub": auto,
        "subtitleslangs": [lang],
        "subtitlesformat": "vtt/srt/best",
        "outtmpl": str(dest_dir / "%(id)s.%(ext)s"),
    }

    def once(user_agent: str) -> None:
        opts = _opts_for_attempt(base, user_agent)
        _guarded(
            yt_dlp, opts, error_patterns, "caption download failed",
            lambda ydl: ydl.download([url]),
        )

    _over_user_agents(url, user_agent_overrides, once)

    for pattern in (f"*.{lang}.vtt", f"*.{lang}*.vtt", f"*.{lang}.srt", f"*.{lang}*.srt", "*.vtt", "*.srt"):
        hits = sorted(dest_dir.glob(pattern))
        if hits:
            return hits[0]
    raise MediaFetchError(
        f"caption track '{lang}' produced no subtitle file",
        reason_kind="download_failed",
        retryable=True,
    )


def probe_media_streams(path: Path) -> set[str] | None:
    """Which stream types does this FILE actually contain? None = unknowable.

    PyAV first (ships with faster-whisper — the same decoder that will read
    the file); ffprobe subprocess as the fallback (windowless per
    infra/process_flags). Returns None when neither prober is available, so
    callers can distinguish "verified no audio" from "could not verify".
    """
    try:
        import av  # noqa: PLC0415 — optional (arrives with faster-whisper)

        container = av.open(str(path))
        try:
            return {str(s.type) for s in container.streams}
        finally:
            container.close()
    except ImportError:
        pass
    except Exception:
        log.debug("PyAV stream probe failed for %s", path, exc_info=True)
        return None  # the file opened weird — don't guess, don't block

    import json as _json
    import subprocess

    from agntspace.infra.ffmpeg import ffprobe_bin
    from agntspace.infra.process_flags import no_window_kwargs

    ffprobe = ffprobe_bin()
    if not ffprobe:
        return None
    try:
        proc = subprocess.run(
            [ffprobe, "-v", "quiet", "-print_format", "json", "-show_streams", str(path)],
            capture_output=True, timeout=20, **no_window_kwargs(),
        )
        data = _json.loads(proc.stdout or b"{}")
        return {str(s.get("codec_type", "")) for s in data.get("streams", [])}
    except Exception:
        log.debug("ffprobe stream probe failed for %s", path, exc_info=True)
        return None


def _list_formats(
    url: str,
    yt_dlp,
    cookies_file: str,
    error_patterns: dict | None = None,
    user_agent_overrides: list | None = None,
) -> list[dict]:
    """The URL's format table (metadata claims only — files can still lie)."""
    base = {**_base_opts(cookies_file), "skip_download": True}
    agents = user_agents_for_url(url, user_agent_overrides)
    for index, user_agent in enumerate(agents):
        opts = _opts_for_attempt(base, user_agent)
        try:
            info = _guarded(
                yt_dlp, opts, error_patterns, "format listing failed",
                lambda ydl: ydl.extract_info(url, download=False) or {},
            )
        except MediaFetchError as exc:
            if exc.reason_kind == TIKTOK_WEBPAGE_UNEXPECTED and index < len(agents) - 1:
                continue
            log.debug("format listing failed for %s", url, exc_info=True)
            return []
        return [fmt for fmt in (info.get("formats") or []) if isinstance(fmt, dict)]
    return []


def _audio_claiming_candidates(formats: list[dict]) -> list[str]:
    """Concrete format_ids whose METADATA claims an audio codec, ordered by
    how likely the claim is to be TRUE.

    Measured on TikTok 2026-08-12: every format claimed ``acodec=aac``, but
    the h265/bytevc1 files contained ONLY a video stream while the h264 and
    progressive ``download`` files were genuinely muxed. So: h264-family
    first, everything else after; smaller files first within a group (they
    transcribe the same audio); CDN-mirror twins (identical vcodec + height +
    size) deduplicated so retries spend attempts on genuinely different
    encodes, not the same bytes from another host.
    """
    seen_sigs: set[tuple] = set()
    ranked: list[tuple[tuple, str]] = []
    for f in formats:
        fid = str(f.get("format_id") or "")
        acodec = str(f.get("acodec") or "none")
        if not fid or acodec in ("none", "None"):
            continue
        vcodec = str(f.get("vcodec") or "none")
        sig = (vcodec, f.get("height"), f.get("filesize") or f.get("filesize_approx"))
        if sig in seen_sigs:
            continue
        seen_sigs.add(sig)
        audio_only = vcodec in ("none", "None")
        h264ish = vcodec.startswith(("h264", "avc"))
        size = f.get("filesize") or f.get("filesize_approx") or float("inf")
        ranked.append(((0 if audio_only else 1, 0 if h264ish else 1, size), fid))
    return [fid for _, fid in sorted(ranked, key=lambda t: t[0])]


def _download_one(
    url: str,
    fmt: str,
    dest_dir: Path,
    yt_dlp,
    *,
    cookies_file: str,
    progress_hook: Callable[[dict], None] | None,
    error_patterns: dict | None,
    user_agent_overrides: list | None = None,
) -> Path:
    """One download attempt with one format selector; returns the file."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    base = {
        **_base_opts(cookies_file),
        "format": fmt,
        "outtmpl": str(dest_dir / "media.%(ext)s"),
        "postprocessors": [],
    }
    if progress_hook is not None:
        base["progress_hooks"] = [progress_hook]

    def once(user_agent: str) -> None:
        opts = _opts_for_attempt(base, user_agent)
        _guarded(
            yt_dlp, opts, error_patterns, "audio download failed",
            lambda ydl: ydl.download([url]),
        )

    _over_user_agents(url, user_agent_overrides, once)

    files = [p for p in sorted(dest_dir.iterdir()) if p.is_file() and p.stem == "media"]
    if not files:
        raise MediaFetchError(
            "download reported success but produced no media file",
            reason_kind="download_failed",
            retryable=True,
        )
    # Largest file wins if an extractor wrote several (e.g. a thumbnail sidecar).
    return max(files, key=lambda p: p.stat().st_size)


def playback_video(
    url: str, dest_dir: Path, existing: Path | None, *, cookies_file: str,
    error_patterns: dict | None, user_agent_overrides: list | None,
) -> Path | None:
    """Reuse a muxed STT input, or try one progressive format for an opted-in job."""
    def usable(path: Path) -> bool:
        return (
            path.suffix.lower() in {".mp4", ".webm"}
            and 0 < path.stat().st_size <= 50 * 1024 * 1024
            and {"audio", "video"} <= (probe_media_streams(path) or set())
        )

    if existing and usable(existing):
        return existing
    video = _download_one(
        url, "best[ext=mp4][filesize<=?50M]/best[ext=webm][filesize<=?50M]",
        dest_dir, _require_yt_dlp(), cookies_file=cookies_file, progress_hook=None,
        error_patterns=error_patterns, user_agent_overrides=user_agent_overrides,
    )
    return video if usable(video) else None


def download_audio(
    url: str,
    dest_dir: Path,
    *,
    cookies_file: str = "",
    progress_hook: Callable[[dict], None] | None = None,
    error_patterns: dict | None = None,
    verify_audio: bool = True,
    max_download_attempts: int = 4,
    user_agent_overrides: list | None = None,
) -> Path:
    """Download a file that VERIFIABLY contains an audio stream.

    Blocking — run in a thread. Single-format selection + zero postprocessors
    means no ffmpeg subprocess ever spawns for the download itself (see
    module docstring).

    A format's metadata is a CLAIM, not a fact — TikTok stamps ``acodec=aac``
    on files that carry no audio stream at all (measured 2026-08-12; the
    symptom downstream was faster-whisper dying with ``tuple index out of
    range`` and the pipeline mislabeling it "no STT backend"). So each
    downloaded file is stream-probed, and files without audio are discarded
    while the ladder walks on: ``bestaudio`` → ``best`` → concrete formats
    claiming audio, most-credible first (:func:`_audio_claiming_candidates`),
    capped at ``max_download_attempts`` real downloads. When no prober is
    available (no PyAV, no ffprobe) the first successful download is accepted
    as before — verification degrades open, never blocks.

    Raises a terminal ``no_audio_stream`` MediaFetchError when every candidate
    verifiably lacked audio — there is nothing to transcribe, and retrying
    the queue against that fact would be the infinite-retry failure mode.
    """
    yt_dlp = _require_yt_dlp()
    dest_dir.mkdir(parents=True, exist_ok=True)

    selectors: list[str] = ["bestaudio[ext=m4a]/bestaudio", "best"]
    concrete: list[str] | None = None  # fetched lazily, only if the ladder needs it
    attempts = 0
    audio_less_seen = 0
    last_error: MediaFetchError | None = None

    while attempts < max(1, int(max_download_attempts)):
        if selectors:
            fmt = selectors.pop(0)
        else:
            if concrete is None:
                concrete = _audio_claiming_candidates(
                    _list_formats(
                        url, yt_dlp, cookies_file, error_patterns, user_agent_overrides,
                    )
                )
            if not concrete:
                break
            fmt = concrete.pop(0)

        attempt_dir = dest_dir / f"attempt-{attempts}"
        attempts += 1
        try:
            media = _download_one(
                url, fmt, attempt_dir, yt_dlp,
                cookies_file=cookies_file,
                progress_hook=progress_hook if attempts == 1 else None,
                error_patterns=error_patterns,
                user_agent_overrides=user_agent_overrides,
            )
        except MediaFetchError as exc:
            if not exc.retryable:
                raise  # login wall / DRM / geo — no ladder walks around those
            last_error = exc  # selector had no match / transient — try the next rung
            continue

        if not verify_audio:
            return media
        streams = probe_media_streams(media)
        if streams is None or "audio" in streams:
            return media  # verified, or unverifiable → accept (degrade open)
        audio_less_seen += 1
        log.info(
            "download_audio: %s format %r contains no audio stream — trying next",
            url, fmt,
        )

    if audio_less_seen:
        raise MediaFetchError(
            f"every downloadable format ({audio_less_seen} tried) contains no audio stream",
            reason_kind="no_audio_stream",
            retryable=False,
        )
    if last_error is not None:
        raise last_error
    raise MediaFetchError(
        "no downloadable format claims an audio stream",
        reason_kind="no_audio_stream",
        retryable=False,
    )

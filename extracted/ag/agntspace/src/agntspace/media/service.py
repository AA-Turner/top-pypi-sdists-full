"""MediaTranscribeService — orchestrates URL → transcript → KB inbox.

The pipeline (each stage's strategy in media-transcribe/config/media.yaml,
Rule 12): safety gate → probe → terminal-skip screens (playlist / live /
too-long / dedup) → captions-or-audio acquisition → transcription →
deterministic formatting → optional LLM polish (best-effort, visibly
degraded on failure, never blocking) → file into ``knowledge/{kb}/inbox/`` →
enqueue the standard ``ingest`` job. Filing through the existing inbox+ingest
chain is the point: compile/synthesize/reflect/lint, provenance, graph
population and observability all come for free, and no parallel ingest entry
point exists (CLAUDE.md dev-notes rule).

Error contract (work-queue semantics): raising = retryable (network,
timeouts, transient extractor failures — the queue's backoff owns the
schedule); returning ``{"status": "skipped", "reason_kind": ...}`` = terminal
(DRM, login walls, playlists, over-cap duration, dedup hits) — retrying those
would hammer a wall forever.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
import tempfile
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from agntspace.llm.transcribe import (
    NO_BACKEND_AVAILABLE,
    TranscriptionResult,
    transcribe_file_segments,
)

from . import captions as captions_mod
from . import fetcher, formatter
from .fetcher import MediaFetchError, MediaProbe
from .jobs import MediaPhaseRegistry, get_media_registry
from .polish import PolishUnavailable, polish_body

log = logging.getLogger(__name__)

_DEFAULT_CONFIG: dict = {  # arch:deterministic — degraded-mode floor when media.yaml is unreadable
    "kb_default": "",
    # When several KBs exist and none was named: the canonical primary-base
    # names (knowledge architecture v3: `main` is the vault's main base;
    # `general` is the legacy default) resolve "automatic" instead of
    # skipping. Strategy — override per vault in media.yaml.
    "kb_default_candidates": ["main", "general"],
    "limits": {
        "max_duration_minutes": 240,
        "reject_live_streams": True,
        "reject_playlists": True,
        "unknown_duration_budget_minutes": 60,
    },
    "captions": {"prefer_captions": True, "accept_auto_captions": False, "languages": []},
    "formatting": {
        "paragraph_gap_seconds": 2.5,
        "max_paragraph_chars": 900,
        "include_timestamps": True,
        "chapter_headings": True,
        # Sentence-final punctuation is language strategy (Rule 11) — the
        # live list is media.yaml's; this floor mirrors the formatter's.
        "sentence_end_marks": [".", "!", "?", "…", "。", "！", "？", "।", "։", "።"],
    },
    "polish": {
        "default": False,
        "chunk_chars": 3000,
        "max_length_ratio": 1.3,
        "min_length_ratio": 0.6,
        "max_tokens": 16384,
        "prompt": "",
    },
    "media": {"keep_default": False, "library_subdir": "media"},
    # Floor carries structure only — prompts are strategy and live in
    # media.yaml; an empty prompt makes derive refuse visibly (Rule 12:
    # no silent hardcoded fallback for a content decision).
    "derive": {
        "max_transcript_chars": 60000,
        "max_tokens": 16384,
        "kinds": {
            "summary": {"heading": "Summary", "prompt": ""},
            "quotes": {"heading": "Key quotes", "prompt": "", "verify_verbatim": True},
        },
    },
    "acquisition": {
        "verify_audio_stream": True,
        "max_download_attempts": 4,
        # Degraded-mode mirror of media.yaml `user_agent_overrides`. A vault
        # copy of that file from before the key still deep-merges, so TikTok
        # keeps a working identity when the shipped YAML is not what loads.
        # Measured 2026-10-26: yt-dlp 2026.10.21's Chrome 145-151 range is
        # refused; these three identities are not.
        "user_agent_overrides": [
            {
                "hosts": ["tiktok.com", "tiktokv.com"],
                "user_agents": [
                    "Mozilla/5.0",
                    (
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/131.0.0.0 Safari/537.36"
                    ),
                    (
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:155.0) "
                        "Gecko/20100101 Firefox/155.0"
                    ),
                ],
            }
        ],
    },
    "auth": {"cookies_file": ""},
    "timeouts": {
        "probe_seconds": 90,
        "download_base_seconds": 120,
        "download_per_minute_seconds": 4,
        "transcribe_per_minute_seconds": 20,
        "transcribe_floor_seconds": 300,
    },
    "queue": {"max_attempts": 8, "wall_clock_floor_seconds": 900},
    "remediation": {
        "needs_cookies": (
            "This platform requires a logged-in session. Export a cookies.txt from "
            "your browser and set auth.cookies_file in the media-transcribe skill config."
        ),
        "bot_challenge": (
            "The platform served a bot challenge. AgntSpace will not bypass bot "
            "detection — try again later, or provide auth.cookies_file from a real "
            "browser session."
        ),
        "player_js_missing": (
            "The site refused the media file because its player script has to run "
            "in a local JavaScript runtime before the audio address is valid. "
            "Install Node.js or Deno, then retry."
        ),
        "geo_blocked": "This video is not available from your region.",
        "drm": "This content is DRM-protected and cannot be transcribed.",
        "unavailable": "The video is private, removed, or otherwise unavailable.",
        "unsupported_platform": "yt-dlp has no extractor for this URL.",
        "unsafe_url": "The URL was refused by the outbound-URL safety policy.",
        "deps_missing": fetcher.MEDIA_DEPS_MISSING_MSG,
        "is_live": "Live streams cannot be transcribed — wait until the stream ends.",
        "is_playlist": "This is a playlist URL — give the link to one specific video.",
        "too_long": "The video exceeds the configured duration cap.",
        "no_kb": (
            "No knowledge base could be resolved. Create one, or name the target "
            "KB explicitly."
        ),
        "already_transcribed": "This video already has a transcript in the knowledge base.",
        "no_stt_backend": (
            "No transcription backend is available and the video has no usable "
            "captions. Install one with: pip install 'agntspace[voice]' — or "
            "configure a cloud STT model."
        ),
        "no_audio_stream": (
            "Every downloadable version of this video verifiably contains no "
            "audio stream — there is nothing to transcribe. If the platform "
            "recently changed its delivery, updating yt-dlp may expose a "
            "format that carries the audio."
        ),
        "tiktok_webpage_unexpected": (
            "TikTok returned a short error page instead of the video. "
            "yt-dlp's default browser identity (Chrome 145-151) is refused, "
            "so the page is neither the video nor a challenge the extractor "
            "can solve."
        ),
    },
    "error_patterns": fetcher._DEFAULT_ERROR_PATTERNS,
}


def _user_agent_overrides(cfg: dict) -> list | None:
    raw = (cfg.get("acquisition") or {}).get("user_agent_overrides")
    return raw if isinstance(raw, list) else None


def _deep_merge(base: dict, override: dict) -> dict:
    out = dict(base)
    for key, val in override.items():
        if isinstance(val, dict) and isinstance(out.get(key), dict):
            out[key] = _deep_merge(out[key], val)
        elif val is not None:
            out[key] = val
    return out


class MediaTranscribeService:
    """One service instance per process; stateless between jobs."""

    def __init__(
        self,
        *,
        vault_paths,
        writer,
        skill_loader=None,
        llm=None,
        llm_label: str = "",
        activity=None,
        work_queue=None,
        phase_registry: MediaPhaseRegistry | None = None,
        gated_for_cloud=None,
    ):
        self._paths = vault_paths
        self._writer = writer
        self._skill_loader = skill_loader
        self._llm = llm
        self._llm_label = llm_label
        self._activity = activity
        self._work_queue = work_queue
        self._registry = phase_registry or get_media_registry()
        # ContractEnforcer.is_gated_for_cloud: True when a vault path's
        # content must stay out of a cloud model (no-op in local mode).
        # Every model call over a transcript asks it first.
        self._gated_for_cloud = gated_for_cloud

    def is_gated_for_cloud(self, logical: str) -> bool:
        """True when this transcript must not reach the current model.

        Fails CLOSED: a gate that errors withholds (same rule as
        ``read_vault_file``). No gate wired = nothing is gated.
        """
        if self._gated_for_cloud is None or not logical:
            return False
        try:
            return bool(self._gated_for_cloud(logical))
        except Exception:
            return True

    # ── config ────────────────────────────────────────────────────────────

    def config(self) -> dict:
        loader = self._skill_loader
        if loader is None or not hasattr(loader, "load_skill_config_file"):
            return dict(_DEFAULT_CONFIG)
        try:
            cfg = loader.load_skill_config_file("media-transcribe", "media.yaml")
        except Exception:
            return dict(_DEFAULT_CONFIG)
        if not isinstance(cfg, dict):
            return dict(_DEFAULT_CONFIG)
        return _deep_merge(_DEFAULT_CONFIG, cfg)

    def _url_safety_config(self) -> dict:
        """Same url-safety skill vocabulary the scrape tools consume."""
        defaults = {  # arch:deterministic — fallback floor when skill YAML absent
            "enabled": True,
            "scheme_allowlist": ("http", "https"),
            "hostname_blocklist": (),
            "hostname_allowlist": (),
            "block_private_ips": True,
        }
        loader = self._skill_loader
        if loader is None or not hasattr(loader, "load_skill_config_file"):
            return defaults
        try:
            cfg = loader.load_skill_config_file("url-safety", "safety.yaml")
        except Exception:
            return defaults
        if not isinstance(cfg, dict):
            return defaults
        if not cfg.get("enabled", True):
            return {**defaults, "enabled": False}
        url_block = cfg.get("url_classification") or {}
        return {
            "enabled": True,
            "scheme_allowlist": tuple(url_block.get("scheme_allowlist") or ("http", "https")),
            "hostname_blocklist": tuple(url_block.get("extra_blocklist") or ()),
            "hostname_allowlist": tuple(url_block.get("allowlist") or ()),
            "block_private_ips": bool(url_block.get("block_private_ips", True)),
        }

    # ── KB + dedup ────────────────────────────────────────────────────────

    def known_kbs(self) -> list[str]:
        """Public view of the resolvable KB slugs (route error messages)."""
        return self._known_kbs()

    def _known_kbs(self) -> list[str]:
        """KB slugs = directories under the knowledge root that carry an inbox."""
        try:
            root = self._paths.resolve("knowledge")
        except Exception:
            return []
        if not root.is_dir():
            return []
        return sorted(
            d.name
            for d in root.iterdir()
            if d.is_dir() and (d / "inbox").is_dir() and not d.name.startswith(".")
        )

    def resolve_kb(self, kb: str | None, cfg: dict) -> str | None:
        """Pick the target KB, or None when nothing is honestly resolvable.

        Ladder: explicit name → the single KB → configured ``kb_default`` →
        the first ``kb_default_candidates`` entry that exists (canonical
        primary-base names — the live 2026-08-12 failure was "Automatic" on
        a four-KB vault resolving to NOTHING and skipping a job the user
        watched fail).
        """
        slugs = self._known_kbs()
        if kb:
            return kb if kb in slugs else None
        if len(slugs) == 1:
            return slugs[0]
        default = str(cfg.get("kb_default") or "")
        if default and default in slugs:
            return default
        for candidate in cfg.get("kb_default_candidates") or []:
            if str(candidate) in slugs:
                return str(candidate)
        return None

    def find_existing_transcript(self, kb: str, filename: str) -> Path | None:
        """Dedup: the filename IS the index — check inbox, then library.

        Ingest verifiably preserves inbox filenames into
        ``library/{taxonomy}/``, so a name hit in either place means this
        exact video is already in (or on its way into) the KB.
        """
        try:
            inbox = self._paths.resolve(f"knowledge/{kb}/inbox")
            candidate = inbox / filename
            if candidate.is_file():
                return candidate
            library = self._paths.resolve(f"knowledge/{kb}/library")
            if library.is_dir():
                for hit in library.rglob(filename):
                    return hit
        except Exception:
            log.debug("dedup scan failed for %s/%s", kb, filename, exc_info=True)
        return None

    def video_attachment(self, kb: str, filename: str) -> dict[str, str]:
        """Bind sidecars to the stable dedup name, never to editable Markdown paths."""
        if not re.fullmatch(r"transcript-tiktok-[0-9]{1,20}(?:-v[0-9]+)?[.]md", filename):
            return {}
        logical = f"knowledge/{kb}/library"
        library = self._paths.resolve(logical)
        prefix = filename[:-3] + ".video-"
        result = {
            "video_prefix": f"{logical}/{prefix}",
            "video_destination": library.relative_to(self._paths.root_dir).as_posix(),
        }
        try:
            copies = (
                path for path in library.glob(prefix + "*")
                if path.suffix.lower() in {".mp4", ".webm", ".mov", ".m4v"}
                and not path.is_symlink() and path.is_file() and path.stat().st_size
            )
            newest = max(copies, key=lambda p: (p.stat().st_mtime_ns, p.name), default=None)
            if newest:
                result["video_path"] = f"{logical}/{newest.name}"
        except OSError:
            log.warning("Cannot resolve video for %s", filename, exc_info=True)
        return result

    def logical_transcript_path(self, kb: str, path: Path) -> str:
        """Absolute transcript path → its logical vault form ('' if outside).

        Ingest MOVES transcripts (inbox → library/{taxonomy}/), so the filed
        path stored in a job result goes stale; displays re-resolve via
        find_existing_transcript and convert back here so the user sees
        where the file lives NOW (Rule 20 — a shown path must be true).
        """
        try:
            base = self._paths.resolve(f"knowledge/{kb}")
            return f"knowledge/{kb}/{path.relative_to(base).as_posix()}"
        except Exception:
            return ""

    async def derive_transcript(self, kb: str, filename: str, kind: str) -> dict:
        """Run one on-demand derivative (summary / quotes) over a transcript.

        Work-queue semantics mirror ``transcribe_url``: raising = retryable
        (LLM down/garbage — the queue's needs_llm gating owns the schedule);
        a ``{"status": "skipped"}`` return = terminal (transcript gone,
        unknown kind, unconfigured prompt).
        """
        from . import derive as derive_mod

        cfg = self.config()
        derive_cfg = dict(cfg.get("derive") or {})
        kind_cfg = dict((derive_cfg.get("kinds") or {}).get(kind) or {})
        if kind not in derive_mod.KNOWN_KINDS or not kind_cfg:
            return {"status": "skipped", "reason_kind": "unknown_derive_kind",
                    "message": f"No such derivative kind: {kind}", "kind": kind}
        prompt = str(kind_cfg.get("prompt") or "").strip()
        if not prompt:
            # Rule 12: an unreadable/unset skill prompt refuses visibly —
            # never a hardcoded fallback prompt in Python.
            return {"status": "skipped", "reason_kind": "derive_unconfigured",
                    "message": "The media-transcribe skill config carries no "
                               f"prompt for '{kind}' — media.yaml is missing or stale.",
                    "kind": kind}

        current = self.find_existing_transcript(kb, filename)
        if current is None:
            return {"status": "skipped", "reason_kind": "transcript_missing",
                    "message": f"No transcript named {filename} exists in {kb} anymore.",
                    "kind": kind}
        logical = self.logical_transcript_path(kb, current)
        if self.is_gated_for_cloud(logical):
            return {"status": "skipped", "reason_kind": "gated_for_cloud",
                    "message": (f"{filename} is in a gated folder, so it is not sent to a "
                                "cloud model. Switch to local mode to run this."),
                    "kind": kind}

        import frontmatter as frontmatter_mod

        raw = current.read_text(encoding="utf-8")
        post = frontmatter_mod.loads(raw)
        meta = dict(post.metadata or {})
        new_body, info = await self._derive_body(kind, post.content, meta, cfg=cfg)
        from agntspace.vault.reader import dump_frontmatter

        doc = dump_frontmatter(meta, new_body)
        with self._writer.trusted_scope("media_derive"):
            await self._writer.awrite(logical, doc, versioned=False)
        # The wiki page and the graph facts are built by ingest from this
        # file. A derivative added after ingest reaches them only if the file
        # goes through ingest again (2026-11-10: before, a summary or quotes
        # run on the transcript page never reached the wiki).
        reingest = await self._reingest_transcript(kb, logical)
        return {"status": "derived", "kind": kind, "path": logical, **info,
                "reingest": reingest}

    async def _derive_body(self, kind: str, body: str, meta: dict, *, cfg: dict) -> tuple[str, dict]:
        """Run derivative ``kind`` over ``body``; return the new body + info.

        Updates ``meta`` in place (``{kind}_model``, ``{kind}_at``). Raises
        on a failed or unusable completion, which the work queue retries.
        """
        from . import derive as derive_mod
        from . import mentions as mentions_mod

        derive_cfg = dict(cfg.get("derive") or {})
        kind_cfg = dict((derive_cfg.get("kinds") or {}).get(kind) or {})
        prompt = str(kind_cfg.get("prompt") or "").strip()
        # Derive from the transcript itself — never from earlier derivatives.
        source_body = derive_mod.strip_derived_sections(body)
        max_chars = int(
            kind_cfg.get("max_transcript_chars") or derive_cfg.get("max_transcript_chars") or 60000
        )
        truncated = len(source_body) > max_chars
        prompt_body = source_body[:max_chars]

        extra = ""
        corrections: list[dict] = []
        if kind == "mentions":
            corrections = self.load_name_corrections()
            if corrections:
                lines = "\n".join(
                    f"- \"{c['heard']}\" -> "
                    + (f"\"{c['name']}\"" if c.get("name") else "not a name")
                    for c in corrections[:200]
                )
                extra = "\n\nThe owner corrected these names before; apply them:\n" + lines

        payload = (
            f"{prompt}{extra}\n\nTranscript language: {meta.get('language') or 'unknown'}"
            f"\n\n---\n{prompt_body}"
        )
        from agntspace.llm.base import Message

        if self._llm is None:
            raise RuntimeError("media_derive: no LLM is configured")
        response = await self._llm.complete(
            messages=[Message(role="user", content=payload)],
            max_tokens=int(kind_cfg.get("max_tokens") or derive_cfg.get("max_tokens") or 16384),
        )
        content = str(getattr(response, "content", "") or "").strip()
        if not content:
            # Empty completion = starved/failed model — retryable, never
            # filed as an empty section (never-fail-silently law).
            raise RuntimeError(f"media_derive: empty {kind} completion")
        measured_model = str(getattr(response, "model", "") or "") or self._llm_label

        info: dict = {"model": measured_model, "dropped_quotes": 0}
        data_line = ""
        if kind == "mentions":
            try:
                answer = mentions_mod.parse_model_json(content)
            except ValueError as exc:
                raise RuntimeError(f"media_derive: unreadable mentions answer ({exc})") from exc
            categories = list(kind_cfg.get("categories") or [])
            data = mentions_mod.verify(
                answer, source_body, categories,
                corrections=corrections,
                max_items=int(kind_cfg.get("max_items_per_category") or 25),
                max_times=int(kind_cfg.get("max_times_per_entry") or 3),
            )
            data["model"] = measured_model
            # What ingest records in the graph, decided here where the
            # category config is (ingest then needs no media config).
            data["graph_entities"] = [list(pair) for pair in mentions_mod.graph_entities(data, categories)]
            content = mentions_mod.render(data, categories, dict(kind_cfg.get("labels") or {}))
            if not data["kept"]:
                raise RuntimeError(
                    "media_derive: nothing in the mentions answer appears in the transcript"
                )
            data_line = mentions_mod.encode_data(data)
            info["kept"] = data["kept"]
            info["dropped"] = sum(int(v) for v in data["dropped"].values())
        elif bool(kind_cfg.get("verify_verbatim")):
            content, kept, dropped = derive_mod.verify_quotes(content, source_body)
            if kept == 0:
                raise RuntimeError(
                    f"media_derive: all {dropped} extracted quotes failed "
                    "verbatim verification — refusing to file fabrications"
                )
            if dropped:
                log.info("media_derive: dropped %d non-verbatim quotes", dropped)
            info["dropped_quotes"] = dropped
        if truncated:
            # Rule 20: a derivative over a cut transcript says so.
            content += f"\n\n*Derived from the first {max_chars:,} characters of a longer transcript.*"

        stamp = datetime.now(UTC).isoformat().replace("+00:00", "Z")
        # Visible attribution INSIDE the section (owner rule: what model did
        # the job is always displayed) — language-neutral, pure data.
        content += f"\n\n*{measured_model} · {stamp[:10]}*"
        if data_line:
            content += f"\n\n{data_line}"

        heading = str(kind_cfg.get("heading") or kind.title())
        new_body = derive_mod.replace_derived_section(body, kind, heading, content)
        meta[f"{kind}_model"] = measured_model
        meta[f"{kind}_at"] = stamp
        return new_body, info

    async def _reingest_transcript(self, kb: str, logical: str) -> str:
        """Put a filed transcript through ingest again; say what happened.

        A transcript still in the inbox is picked up by the ingest job
        already queued for it. One in the library is copied back into the
        inbox and an ingest job is queued — the route
        ``reingest_drifted_sources`` uses. Ingest then rewrites the same
        source page; it does not add a second one.
        """
        if "/inbox/" in logical:
            return "pending_ingest"
        import shutil

        try:
            src = self._paths.resolve(logical)
            dest = self._paths.resolve(f"knowledge/{kb}/inbox") / src.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            await asyncio.to_thread(shutil.copy2, str(src), str(dest))
        except OSError:
            log.warning("media: could not requeue %s for ingest", logical, exc_info=True)
            return "requeue_failed"
        if self._work_queue is None:
            return "no_work_queue"
        try:
            await self._work_queue.enqueue(
                "ingest", {"slug": kb, "retry_reason": "media_derivative_added"},
                deduplicate=True,
            )
        except Exception:
            log.warning("media: could not enqueue ingest for %s", logical, exc_info=True)
            return "enqueue_failed"
        return "queued"

    # ── Name corrections: the Mentions correction loop (Rule 27) ──

    _CORRECTIONS_PATH = "system/media/name-corrections.json"

    def load_name_corrections(self) -> list[dict]:
        """The owner's name corrections, newest first."""
        try:
            path = self._paths.resolve(self._CORRECTIONS_PATH)
            if not path.is_file():
                return []
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            log.warning("media: name corrections unreadable", exc_info=True)
            return []
        rows = data.get("corrections") if isinstance(data, dict) else None
        return [r for r in (rows or []) if isinstance(r, dict) and r.get("heard")]

    async def _save_name_corrections(self, rows: list[dict]) -> None:
        with self._writer.trusted_scope("media_name_correction"):
            await self._writer.awrite(
                self._CORRECTIONS_PATH,
                json.dumps({"corrections": rows}, ensure_ascii=False, indent=2),
                versioned=False,
            )

    async def add_name_correction(self, heard: str, name: str) -> dict:
        """Record that ``heard`` is ``name``; an empty ``name`` = not a name.

        The next Mentions run reads it back twice: the prompt carries it and
        the verifier applies it, so one correction changes every later run.
        """
        heard = str(heard or "").strip()
        name = str(name or "").strip()
        if not heard:
            raise ValueError("Say which spelling to correct.")
        rows = [r for r in self.load_name_corrections()
                if str(r.get("heard", "")).casefold() != heard.casefold()]
        row = {"heard": heard, "name": name,
               "at": datetime.now(UTC).isoformat().replace("+00:00", "Z")}
        rows.insert(0, row)
        await self._save_name_corrections(rows)
        self._record_event(
            action="media_name_corrected",
            summary=(f"User corrected \"{heard}\" to \"{name}\" in transcripts" if name
                     else f"User marked \"{heard}\" as not a name in transcripts"),
            details={"heard": heard, "name": name},
            importance="medium",
        )
        return row

    async def remove_name_correction(self, heard: str) -> bool:
        """Forget one correction. ``False`` when there was none."""
        rows = self.load_name_corrections()
        keep = [r for r in rows if str(r.get("heard", "")).casefold() != str(heard).casefold()]
        if len(keep) == len(rows):
            return False
        await self._save_name_corrections(keep)
        self._record_event(
            action="media_name_correction_removed",
            summary=f"User removed the transcript name correction for \"{heard}\"",
            details={"heard": heard},
            importance="low",
        )
        return True

    # ── Mentions across transcripts: search + backfill ──

    def iter_transcripts(self) -> list[tuple[str, Path]]:
        """Every live transcript file, as ``(kb, path)``: inbox + library.

        Archived and version-history copies are not transcripts the user
        has; they are skipped.
        """
        out: list[tuple[str, Path]] = []
        for kb in self._known_kbs():
            for sub in ("inbox", "library"):
                try:
                    root = self._paths.resolve(f"knowledge/{kb}/{sub}")
                except Exception:
                    continue
                if not root.is_dir():
                    continue
                for path in sorted(root.rglob("transcript-*.md")):
                    if any(part.startswith(".") for part in path.relative_to(root).parts):
                        continue
                    out.append((kb, path))
        return out

    def _read_mentions(self, path: Path) -> tuple[dict, dict | None]:
        """``(frontmatter, verified mentions data or None)`` for one file."""
        import frontmatter as frontmatter_mod

        from . import mentions as mentions_mod

        try:
            raw = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return {}, None
        try:
            meta = dict(frontmatter_mod.loads(raw).metadata or {})
        except Exception:
            meta = {}
        return meta, mentions_mod.decode_data(raw)

    def search_mentions(
        self, query: str = "", category: str = "", *, limit: int = 50, offset: int = 0,
        withhold=None,
    ) -> dict:
        """Verified mentions matching ``query`` (any text field, casefolded).

        ``total`` counts every match before paging (Rule 20). An empty
        query lists everything in ``category``. ``transcripts_without``
        says how many transcripts have no Mentions yet, so an empty answer
        can say whether it is complete.

        ``withhold`` is a predicate over a transcript's logical path; a
        transcript it returns True for is skipped BEFORE counting and
        reported as ``withheld`` (the gated-folder rule for cloud models).
        """
        from . import mentions as mentions_mod

        q = str(query or "").casefold().strip()
        rows: list[dict] = []
        without = 0
        withheld = 0
        for kb, path in self.iter_transcripts():
            logical = self.logical_transcript_path(kb, path)
            if withhold is not None and withhold(logical):
                withheld += 1
                continue
            meta, data = self._read_mentions(path)
            if data is None:
                without += 1
                continue
            # ``all_names`` only yields well-formed entries, so one bad
            # file can never fail the search for every other one.
            for entry in mentions_mod.all_names(data):
                if category and entry.get("category") != category:
                    continue
                if q:
                    hay = " ".join(
                        str(entry.get(k) or "")
                        for k in ("name", "heard", "note", "text", "quote", "url", "value", "author", "role")
                    ).casefold()
                    if q not in hay:
                        continue
                rows.append({
                    **entry,
                    "kb": kb,
                    "filename": path.name,
                    "title": str(meta.get("title") or path.stem),
                    "source_url": str(meta.get("source_url") or ""),
                    "uploader": str(meta.get("uploader") or ""),
                    "path": logical,
                })
        page = rows[offset:offset + limit]
        return {"items": page, "total": len(rows), "has_more": offset + len(page) < len(rows),
                "transcripts_without": without, "withheld": withheld}

    def mentions_backfill_plan(self) -> dict:
        """Which transcripts have no Mentions yet, and what a run would cost.

        Tokens are estimated at 4 characters each, plus the prompt; the
        estimate is labelled as one. Read-only.
        """
        from . import derive as derive_mod

        cfg = self.config()
        kind_cfg = dict(((cfg.get("derive") or {}).get("kinds") or {}).get("mentions") or {})
        max_chars = int(kind_cfg.get("max_transcript_chars") or 60000)
        prompt_chars = len(str(kind_cfg.get("prompt") or ""))
        todo: list[dict] = []
        total = 0
        gated = 0
        for kb, path in self.iter_transcripts():
            total += 1
            meta, data = self._read_mentions(path)
            if data is not None:
                continue
            if self.is_gated_for_cloud(self.logical_transcript_path(kb, path)):
                gated += 1
                continue
            try:
                body = derive_mod.strip_derived_sections(path.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError):
                continue
            todo.append({"kb": kb, "filename": path.name,
                         "title": str(meta.get("title") or path.stem),
                         "chars": min(len(body), max_chars)})
        input_tokens = sum((t["chars"] + prompt_chars) // 4 for t in todo)
        return {
            "transcripts": total,
            "missing": len(todo),
            # Without Mentions but in a gated folder: not sent to a cloud
            # model, so not queued while one is in use.
            "gated": gated,
            "estimated_input_tokens": input_tokens,
            "estimated_output_tokens": len(todo) * 2500,
            "items": todo,
        }

    async def queue_mentions_backfill(self) -> dict:
        """Queue a Mentions run for every transcript that has none."""
        plan = self.mentions_backfill_plan()
        if self._work_queue is None:
            raise RuntimeError("The work queue is not running")
        cfg = self.config()
        queued = 0
        for item in plan["items"]:
            await self._work_queue.enqueue(
                "media_derive",
                {"kb": item["kb"], "filename": item["filename"], "kind": "mentions"},
                max_attempts=int((cfg.get("queue") or {}).get("max_attempts") or 8),
                deduplicate=True,
            )
            queued += 1
        self._record_event(
            action="media_mentions_backfill_queued",
            summary=f"User queued Mentions for {queued} existing transcripts",
            details={"queued": queued, "estimated_input_tokens": plan["estimated_input_tokens"]},
            importance="medium",
        )
        return {"queued": queued, **{k: plan[k] for k in ("transcripts", "missing", "gated", "estimated_input_tokens", "estimated_output_tokens")}}

    def _next_duplicate_filename(self, kb: str, platform: str, video_id: str) -> str:
        """First free ``transcript-{platform}-{id}-vN.md`` (N from 2).

        Bounded scan — a hundred duplicates of one video is a misuse this
        module should not silently enable; past that the LAST slot is reused
        (visible, never an unbounded loop).
        """
        base = formatter.transcript_filename(platform, video_id)
        stem = base[: -len(".md")]
        for n in range(2, 100):
            candidate = f"{stem}-v{n}.md"
            if self.find_existing_transcript(kb, candidate) is None:
                return candidate
        return f"{stem}-v99.md"

    def archive_transcript(self, kb: str, filename: str) -> list[str]:
        """Move every copy of a transcript into the KB's ``.archives`` tree.

        The vault's soft-delete convention (the pipeline's own snapshots live
        there too): reversible by moving the file back, invisible to the
        watcher/graph scanners. Returns the archived source paths — empty
        means nothing existed to archive.
        """
        import shutil

        moved: list[str] = []
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
        try:
            candidates: list[Path] = []
            inbox = self._paths.resolve(f"knowledge/{kb}/inbox") / filename
            if inbox.is_file():
                candidates.append(inbox)
            library = self._paths.resolve(f"knowledge/{kb}/library")
            if library.is_dir():
                candidates.extend(library.rglob(filename))
            if not candidates:
                return []
            dest_dir = self._paths.resolve(f"knowledge/{kb}/.archives") / f"media-{stamp}"
            dest_dir.mkdir(parents=True, exist_ok=True)
            for idx, source in enumerate(candidates):
                dest = dest_dir / (filename if idx == 0 else f"{idx}-{filename}")
                shutil.move(str(source), str(dest))
                moved.append(str(source))
        except Exception:
            log.warning("archive_transcript failed for %s/%s", kb, filename, exc_info=True)
        if moved:
            self._record_event(
                action="media_transcript_archived",
                summary=f"Archived transcript {filename} from {kb} (user-requested)",
                details={"kb": kb, "filename": filename, "moved": moved},
                importance="medium",
            )
        return moved

    def _remove_existing_transcripts(self, kb: str, filename: str) -> list[str]:
        """Delete every copy of a transcript ahead of a user-requested replace.

        The transcript is AGENT-authored (this module wrote it), so removing
        it on an explicit Replace is cleaning up our own artifact, not
        editing a user record (Rule 28 exception a). Removing the library
        copy BEFORE filing the new inbox copy is what keeps re-ingest from
        landing a collision-suffixed duplicate; the wiki source page is NOT
        removed — compile regenerates it under the same slug from the new
        content.
        """
        removed: list[str] = []
        try:
            inbox = self._paths.resolve(f"knowledge/{kb}/inbox") / filename
            if inbox.is_file():
                inbox.unlink()
                removed.append(str(inbox))
            library = self._paths.resolve(f"knowledge/{kb}/library")
            if library.is_dir():
                for hit in list(library.rglob(filename)):
                    hit.unlink()
                    removed.append(str(hit))
        except Exception:
            log.warning("replace: could not remove an existing transcript copy", exc_info=True)
        return removed

    # ── result + event helpers ────────────────────────────────────────────

    def _skip(self, reason_kind: str, cfg: dict, url: str, **extra) -> dict:
        message = str((cfg.get("remediation") or {}).get(reason_kind) or reason_kind)
        # Same key the failure catalog uses, so a translated cause and this
        # message stay one sentence. Missing keys keep the YAML text.
        from agntspace.automation.remediation import localize_text

        message = localize_text(f"media.failure.{reason_kind}", message)
        result = {
            "status": "skipped",
            "reason_kind": reason_kind,
            "message": message,
            "url": url,
            **extra,
        }
        self._record_event(
            action="media_transcribe_skipped",
            summary=f"Transcription skipped ({reason_kind})",
            details=result,
            importance="medium",
        )
        return result

    def _record_event(self, *, action: str, summary: str, details: dict, importance: str) -> None:
        activity = self._activity
        if activity is None:
            return
        try:
            activity.log(
                category="media",
                action=action,
                summary=summary,
                details=details,
                importance=importance,
            )
        except Exception:
            log.debug("activity record failed for %s", action, exc_info=True)

    def _phase(self, job_key: str | None, phase: str, progress: float = 0.0, **fields) -> None:
        if not job_key:
            return
        self._registry.update(job_key, phase=phase, progress=progress, **fields)

    # ── the pipeline ──────────────────────────────────────────────────────

    async def transcribe_url(
        self,
        url: str,
        *,
        kb: str | None = None,
        polish: bool | None = None,
        keep_media: bool | None = None,
        keep_video: bool = False,
        overwrite: bool = False,
        on_conflict: str = "",
        job_key: str | None = None,
    ) -> dict:
        cfg = self.config()
        timeouts = cfg.get("timeouts") or {}
        cookies = str((cfg.get("auth") or {}).get("cookies_file") or "")
        error_patterns = cfg.get("error_patterns")

        try:
            return await self._run(
                url,
                kb=kb,
                polish=polish,
                keep_media=keep_media,
                keep_video=keep_video,
                on_conflict=(on_conflict or ("replace" if overwrite else "skip")),
                job_key=job_key,
                cfg=cfg,
                timeouts=timeouts,
                cookies=cookies,
                error_patterns=error_patterns,
            )
        except MediaFetchError as exc:
            if exc.retryable:
                raise  # work-queue backoff owns the schedule
            return self._skip(exc.reason_kind, cfg, url, detail=str(exc))
        finally:
            if job_key:
                self._registry.clear(job_key)

    async def _run(
        self,
        url: str,
        *,
        kb: str | None,
        polish: bool | None,
        keep_media: bool | None,
        keep_video: bool,
        on_conflict: str,
        job_key: str | None,
        cfg: dict,
        timeouts: dict,
        cookies: str,
        error_patterns: dict | None,
    ) -> dict:
        limits = cfg.get("limits") or {}

        # 1. Safety gate (SSRF/scheme/hostname; blocking DNS → thread).
        await asyncio.to_thread(fetcher.check_url_safe, url, self._url_safety_config())

        # 2. Probe.
        self._phase(job_key, "probing")
        probe: MediaProbe = await asyncio.wait_for(
            asyncio.to_thread(
                fetcher.probe_url,
                url,
                cookies_file=cookies,
                error_patterns=error_patterns,
                user_agent_overrides=_user_agent_overrides(cfg),
            ),
            timeout=float(timeouts.get("probe_seconds") or 90),
        )
        self._phase(job_key, "probing", 1.0, title=probe.title)

        # 3. Terminal screens.
        if probe.kind != "video" and bool(limits.get("reject_playlists", True)):
            return self._skip("is_playlist", cfg, url)
        if probe.is_live and bool(limits.get("reject_live_streams", True)):
            return self._skip("is_live", cfg, url)
        max_minutes = float(limits.get("max_duration_minutes") or 240)
        if probe.duration_seconds and probe.duration_seconds > max_minutes * 60:
            return self._skip(
                "too_long", cfg, url,
                detail=f"{probe.duration_seconds / 60:.0f} min > cap {max_minutes:.0f} min",
            )

        target_kb = self.resolve_kb(kb, cfg)
        if not target_kb:
            return self._skip("no_kb", cfg, url, known_kbs=self._known_kbs())

        # The standard conflict options (Rule 29): skip (default — the honest
        # no-op), replace (delete ours + redo), duplicate (a NEW document
        # beside the old one, -v2/-v3 suffixed).
        filename = formatter.transcript_filename(probe.platform, probe.video_id)
        existing = self.find_existing_transcript(target_kb, filename)
        if existing is not None:
            if on_conflict == "replace":
                removed = self._remove_existing_transcripts(target_kb, filename)
                if removed:
                    self._record_event(
                        action="media_transcript_replaced",
                        summary=f"Replacing transcript for '{probe.title or probe.video_id}' (user-requested)",
                        details={"url": url, "kb": target_kb, "removed": removed},
                        importance="medium",
                    )
            elif on_conflict == "duplicate":
                filename = self._next_duplicate_filename(target_kb, probe.platform, probe.video_id)
            else:
                return self._skip(
                    "already_transcribed", cfg, url,
                    existing_path=str(existing), kb=target_kb, title=probe.title,
                )

        # 4-6. Acquire + transcribe (inside one temp dir).
        duration_min = probe.duration_seconds / 60 if probe.duration_seconds else float(
            limits.get("unknown_duration_budget_minutes") or 60
        )
        with tempfile.TemporaryDirectory(
            prefix="agnt-media-", ignore_cleanup_errors=True
        ) as tmp:
            tmp_dir = Path(tmp)
            segments, language, transcript_source, backend, backend_detail, timed, media_file = (
                await self._acquire_and_transcribe(
                    probe, url, tmp_dir,
                    cfg=cfg, timeouts=timeouts, cookies=cookies,
                    error_patterns=error_patterns, duration_min=duration_min,
                    job_key=job_key,
                )
            )
            if segments is None:
                return self._skip("no_stt_backend", cfg, url, kb=target_kb, title=probe.title)

            # 7. Deterministic formatting.
            fmt_cfg = cfg.get("formatting") or {}
            body = formatter.format_body(
                segments,
                probe=probe,
                timed=timed,
                transcript_source=transcript_source,
                gap_seconds=float(fmt_cfg.get("paragraph_gap_seconds") or 2.5),
                max_paragraph_chars=int(fmt_cfg.get("max_paragraph_chars") or 900),
                include_timestamps=bool(fmt_cfg.get("include_timestamps", True)),
                chapter_headings=bool(fmt_cfg.get("chapter_headings", True)),
                sentence_end_marks=tuple(
                    str(m) for m in (fmt_cfg.get("sentence_end_marks") or [])
                ),
            )

            # 8. Optional polish — best-effort, visibly degraded, never blocking.
            polish_cfg = cfg.get("polish") or {}
            want_polish = bool(polish_cfg.get("default", False)) if polish is None else bool(polish)
            polish_status = "none"
            if want_polish and self._llm is not None:
                self._phase(job_key, "polishing")
                try:
                    body, polish_status = await polish_body(
                        body, llm=self._llm, cfg=polish_cfg, model_label=self._llm_label
                    )
                except PolishUnavailable as exc:
                    polish_status = "skipped: llm unavailable"
                    log.warning("polish unavailable, filing deterministic transcript: %s", exc)
                    self._record_event(
                        action="media_polish_skipped",
                        summary="Transcript filed unpolished — LLM unavailable",
                        details={"url": url, "error": str(exc)[:300]},
                        importance="medium",
                    )
            elif want_polish:
                polish_status = "skipped: no llm wired"

            # 9. Optionally keep the media file in the KB library.
            media_cfg = cfg.get("media") or {}
            keep = bool(media_cfg.get("keep_default", False)) if keep_media is None else bool(keep_media)
            media_logical = ""
            if keep and media_file is not None and media_file.is_file():
                subdir = str(media_cfg.get("library_subdir") or "media")
                media_logical = (
                    f"knowledge/{target_kb}/library/{subdir}/{probe.platform}/"
                    f"{probe.video_id}{media_file.suffix}"
                )
                with self._writer.trusted_scope("media_transcribe"):
                    await self._writer.awrite_bytes(media_logical, media_file.read_bytes())

            video_failed = False
            if keep_video and probe.platform == "tiktok":
                try:
                    target = self.video_attachment(target_kb, filename)
                    if not target.get("video_path"):
                        video = await asyncio.wait_for(asyncio.to_thread(
                            fetcher.playback_video, url, tmp_dir / "video", media_file,
                            cookies_file=cookies, error_patterns=error_patterns,
                            user_agent_overrides=_user_agent_overrides(cfg),
                        ), timeout=float(timeouts.get("download_base_seconds") or 120))
                        if video is None:
                            video_failed = True
                        else:
                            name = target["video_prefix"] + uuid.uuid4().hex + video.suffix.lower()
                            data = await asyncio.to_thread(video.read_bytes)
                            with self._writer.trusted_scope("media_transcribe"):
                                await self._writer.awrite_bytes(name, data)
                except Exception:
                    video_failed = True
                    log.warning("Optional video unavailable for %s", filename, exc_info=True)

            # 10. File the transcript into the KB inbox.
            self._phase(job_key, "filing")
            frontmatter = formatter.build_frontmatter(
                probe,
                transcript_source=transcript_source,
                transcript_backend=backend,
                transcript_model=backend_detail,
                polish=polish_status,
                language=language,
                transcribed_at=datetime.now(UTC).isoformat().replace("+00:00", "Z"),
                media_path=media_logical,
                media_kept=bool(media_logical),
                dedup_exempt=("user_requested" if on_conflict == "duplicate" else ""),
            )
            # 10a. Mentions, BEFORE filing (2026-11-10). Ingest then builds the
            # wiki page and the graph facts from them once, instead of a
            # second extraction later. A failure never blocks filing: the
            # transcript is filed without them and a retry is queued.
            mentions_status = "off"
            m_cfg = ((cfg.get("derive") or {}).get("kinds") or {}).get("mentions") or {}
            if m_cfg.get("auto_on_new_transcript") and self.is_gated_for_cloud(
                f"knowledge/{target_kb}/inbox/{filename}"
            ):
                mentions_status = "skipped: gated folder"
            elif m_cfg.get("auto_on_new_transcript") and self._llm is not None:
                self._phase(job_key, "mentions")
                try:
                    body, m_info = await self._derive_body("mentions", body, frontmatter, cfg=cfg)
                    mentions_status = f"kept {m_info.get('kept', 0)}, dropped {m_info.get('dropped', 0)}"
                except Exception as exc:
                    mentions_status = "failed"
                    log.warning("media: mentions failed before filing: %s", exc)
                    self._record_event(
                        action="media_mentions_failed",
                        summary=f"'{probe.title or probe.video_id}' was filed without Mentions; a retry is queued",
                        details={"url": url, "error": str(exc)[:300]},
                        importance="medium",
                    )
            doc = formatter.render_transcript_doc(frontmatter, body)
            logical_path = f"knowledge/{target_kb}/inbox/{filename}"
            with self._writer.trusted_scope("media_transcribe"):
                await self._writer.awrite(logical_path, doc, versioned=False)

        # Hand off to the standard ingest chain.
        if self._work_queue is not None:
            try:
                await self._work_queue.enqueue(
                    "ingest",
                    {"slug": target_kb, "retry_reason": "media_transcript_filed"},
                    deduplicate=True,
                )
            except Exception:
                log.warning("could not enqueue ingest after filing transcript", exc_info=True)
            if mentions_status == "failed":
                # Never fail silently (Rule 10 / PRD P9): the derive job
                # retries with backoff, then puts the file through ingest.
                try:
                    await self._work_queue.enqueue(
                        "media_derive",
                        {"kb": target_kb, "filename": filename, "kind": "mentions"},
                        max_attempts=int((cfg.get("queue") or {}).get("max_attempts") or 8),
                        deduplicate=True,
                    )
                except Exception:
                    log.warning("could not enqueue the mentions retry", exc_info=True)

        result = {
            "status": "filed",
            "path": logical_path,
            "kb": target_kb,
            "title": probe.title,
            "url": probe.url,
            "media_id": probe.media_key,
            "transcript_source": transcript_source,
            "backend": backend,
            "backend_detail": backend_detail,
            "polish": polish_status,
            "mentions": mentions_status,
            "language": language,
            "duration_seconds": int(probe.duration_seconds),
            "media_path": media_logical,
            "media_kept": bool(media_logical),
            "video_failed": video_failed,
        }
        self._record_event(
            action="media_transcribe_completed",
            summary=f"Transcribed '{probe.title or probe.video_id}' into {target_kb}",
            details=result,
            importance="medium",
        )
        return result

    async def _acquire_and_transcribe(
        self,
        probe: MediaProbe,
        url: str,
        tmp_dir: Path,
        *,
        cfg: dict,
        timeouts: dict,
        cookies: str,
        error_patterns: dict | None,
        duration_min: float,
        job_key: str | None,
    ) -> tuple[list | None, str, str, str, str, bool, Path | None]:
        """Returns (segments, language, transcript_source, backend, backend_detail, timed, media_file).

        ``segments is None`` means: no captions AND no STT backend — the one
        case the caller turns into a terminal ``no_stt_backend`` skip.
        """
        cap_cfg = cfg.get("captions") or {}

        # Captions first, when preferred and present.
        if bool(cap_cfg.get("prefer_captions", True)):
            lang, auto = self._pick_caption_track(probe, cap_cfg)
            if lang:
                self._phase(job_key, "captions", title=probe.title)
                try:
                    cap_path = await asyncio.wait_for(
                        asyncio.to_thread(
                            fetcher.download_captions,
                            url, lang, tmp_dir / "captions",
                            auto=auto, cookies_file=cookies, error_patterns=error_patterns,
                            user_agent_overrides=_user_agent_overrides(cfg),
                        ),
                        timeout=float(timeouts.get("probe_seconds") or 90),
                    )
                    segs = captions_mod.parse_captions(
                        cap_path.read_text(encoding="utf-8", errors="replace")
                    )
                    if segs:
                        source = "captions" if not auto else "captions_auto"
                        return segs, lang, source, f"vtt:{lang}", f"platform captions ({lang})", True, None
                    log.info("caption track %s parsed to zero cues — falling back to STT", lang)
                except (MediaFetchError, TimeoutError) as exc:
                    log.info("caption fetch failed (%s) — falling back to STT", exc)

        # Audio download + whisper.
        self._phase(job_key, "downloading", title=probe.title)

        def _hook(d: dict) -> None:  # runs on the download worker thread
            if d.get("status") == "downloading" and job_key:
                total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
                done = d.get("downloaded_bytes") or 0
                if total:
                    self._registry.update(job_key, phase="downloading", progress=done / total)

        download_timeout = float(timeouts.get("download_base_seconds") or 120) + float(
            timeouts.get("download_per_minute_seconds") or 4
        ) * duration_min
        acq_cfg = cfg.get("acquisition") or {}
        media_file = await asyncio.wait_for(
            asyncio.to_thread(
                fetcher.download_audio,
                url, tmp_dir / "audio",
                cookies_file=cookies,
                progress_hook=_hook if job_key else None,
                error_patterns=error_patterns,
                verify_audio=bool(acq_cfg.get("verify_audio_stream", True)),
                max_download_attempts=int(acq_cfg.get("max_download_attempts") or 4),
                user_agent_overrides=_user_agent_overrides(cfg),
            ),
            timeout=download_timeout,
        )

        self._phase(job_key, "transcribing", title=probe.title)
        transcribe_timeout = max(
            float(timeouts.get("transcribe_floor_seconds") or 300),
            float(timeouts.get("transcribe_per_minute_seconds") or 20) * duration_min,
        )
        result: TranscriptionResult = await asyncio.wait_for(
            transcribe_file_segments(media_file), timeout=transcribe_timeout
        )
        if result.backend == "none" or result.text == NO_BACKEND_AVAILABLE:
            return None, "", "", "", "", False, media_file
        source = "whisper" if result.timed else "whisper_untimed"
        language = result.language or probe.language
        detail = result.backend_detail or result.backend
        return result.segments, language, source, result.backend, detail, result.timed, media_file

    @staticmethod
    def _pick_caption_track(probe: MediaProbe, cap_cfg: dict) -> tuple[str, bool]:
        """Choose (lang, is_auto) — or ("", False) when nothing acceptable.

        A track is only picked when the choice is UNAMBIGUOUS: a configured
        language matches, the platform-declared original language matches, or
        exactly one track exists. Several tracks + no language signal means
        the pool is mostly community TRANSLATIONS and any deterministic
        tiebreak is a language guess (Rule 11) — measured live 2026-08-12:
        alphabetical-first served the GERMAN track for "Me at the zoo"
        (English original, no declared language). Returning ("", False)
        falls through to the audio+whisper path, which transcribes the
        ORIGINAL soundtrack in whatever language it actually is.
        """
        preferred: list[str] = [str(x) for x in (cap_cfg.get("languages") or [])]

        def _match(pool: list[str]) -> str:
            for want in preferred:
                for have in pool:
                    if have == want or have.startswith(f"{want}-"):
                        return have
            if preferred:
                return ""  # user constrained the languages; don't pick another
            if probe.language:
                for have in pool:
                    if have == probe.language or have.startswith(f"{probe.language}-"):
                        return have
                return ""  # declared original absent from the pool → translations only
            return pool[0] if len(pool) == 1 else ""

        lang = _match(probe.manual_caption_langs)
        if lang:
            return lang, False
        if bool(cap_cfg.get("accept_auto_captions", False)):
            lang = _match(probe.auto_caption_langs)
            if lang:
                return lang, True
        return "", False


def compute_wall_clock_seconds(cfg: dict) -> int:
    """The per-job-type work-queue wall clock: generous enough for the
    duration cap's worst case, never below the queue's own floor."""
    timeouts = cfg.get("timeouts") or {}
    limits = cfg.get("limits") or {}
    queue = cfg.get("queue") or {}
    max_minutes = float(limits.get("max_duration_minutes") or 240)
    scaled = (
        float(timeouts.get("probe_seconds") or 90)
        + float(timeouts.get("download_base_seconds") or 120)
        + float(timeouts.get("download_per_minute_seconds") or 4) * max_minutes
        + float(timeouts.get("transcribe_per_minute_seconds") or 20) * max_minutes
        + 300  # polish + filing headroom
    )
    return int(max(float(queue.get("wall_clock_floor_seconds") or 900), scaled))


def default_config() -> dict[str, Any]:
    """A copy of the engine floor — for tests and capability probes."""
    return dict(_DEFAULT_CONFIG)

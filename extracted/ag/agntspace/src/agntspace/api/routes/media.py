"""Media transcription routes — queue a video/audio URL, watch its jobs.

POST /api/media/transcribe   {url, kb?, polish?, keep_media?, keep_video?} → {job_id, status_url}
GET  /api/media/jobs         {items, total, has_more, available}

The POST only validates + enqueues (fast, resilient — the probe happens in
the work-queue job, so a slow platform can't hang the request). The durable
job record is the WorkQueue row; the in-process phase registry decorates
running rows with live phase/progress. Failing rows are annotated through
the shared remediation catalog (Rule 26 — one error, one explanation,
same as /logs and /work-queue).
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

log = logging.getLogger(__name__)

router = APIRouter(prefix="/media", tags=["media"])


class TranscribeRequest(BaseModel):
    url: str = Field(..., min_length=8, max_length=4096)
    kb: str = Field("", max_length=128)
    polish: bool | None = None       # None = skill-config default
    keep_media: bool | None = None   # None = skill-config default
    keep_video: bool = False
    overwrite: bool = False          # Back-compat alias for on_conflict="replace"
    # The standard conflict answers: "" = detect-and-ask (409 with options),
    # "skip" = queue anyway (the job records the skip), "replace", "duplicate".
    on_conflict: str = Field("", pattern="^(|skip|replace|duplicate)$")


@router.post("/transcribe")
async def queue_transcription(request: Request, body: TranscribeRequest) -> dict:
    """Queue a URL for transcription. Returns immediately with the job id."""
    from agntspace.media import MEDIA_DEPS_MISSING_MSG, media_available

    if not media_available():
        raise HTTPException(status_code=503, detail=MEDIA_DEPS_MISSING_MSG)
    work_queue = getattr(request.app.state, "work_queue", None)
    if work_queue is None:
        raise HTTPException(status_code=503, detail="Work queue is not running")

    # Cheap syntactic gate for an honest 400 on garbage input; the full
    # DNS-resolved safety gate runs inside the job (fetcher.check_url_safe).
    from agntspace.infra.url_safety import classify_url

    verdict = classify_url(body.url)
    if not verdict.allowed:
        raise HTTPException(
            status_code=400,
            detail=f"URL refused ({verdict.reason}): {verdict.detail or body.url}",
        )

    service = getattr(request.app.state, "media_service", None)
    cfg = service.config() if service is not None else {}
    max_attempts = int((cfg.get("queue") or {}).get("max_attempts") or 8)

    # Fail fast where the user still is: a KB that can't resolve NOW won't
    # resolve in the queue either — queueing a job destined for a terminal
    # skip is a delayed error nobody is watching for (live 2026-08-12:
    # "Automatic" on a four-KB vault skipped minutes after the user left).
    if service is not None:
        resolved = service.resolve_kb(body.kb or None, cfg)
        if resolved is None:
            known = ", ".join(service.known_kbs()) or "none exist yet"
            raise HTTPException(
                status_code=400,
                detail=(
                    f"No knowledge base could be resolved for this transcript — "
                    f"pick one explicitly (available: {known})."
                ),
            )

    # INTERACTIVE conflict detection (Rule 29): when the caller has not
    # already answered the conflict question, probe quickly and — if this
    # video is already transcribed — return 409 WITH the options instead of
    # queueing a job destined to record a skip. Probe failure/timeout falls
    # through to normal queueing: the queue path handles every error
    # honestly, and the submit must never hang on a slow platform.
    on_conflict = body.on_conflict or ("replace" if body.overwrite else "")
    if service is not None and not on_conflict:
        conflict = await _detect_conflict(service, body.url, body.kb or None, cfg)
        if conflict is not None:
            raise HTTPException(status_code=409, detail=conflict)

    payload: dict = {"url": body.url}
    if body.kb:
        payload["kb"] = body.kb
    if body.polish is not None:
        payload["polish"] = body.polish
    if body.keep_media is not None:
        payload["keep_media"] = body.keep_media
    if body.keep_video:
        payload["keep_video"] = True
    if on_conflict and on_conflict != "skip":
        payload["on_conflict"] = on_conflict

    job_id = await work_queue.enqueue(
        "media_transcribe", payload, max_attempts=max_attempts, deduplicate=True
    )
    return {
        "job_id": job_id,
        "status_url": "/api/media/jobs",
        "queued": True,
    }


@router.get("/jobs")
async def list_media_jobs(request: Request, limit: int = 50) -> dict:
    """Media transcription jobs, newest first — durable queue rows merged
    with live phase for running jobs. ``total`` is a true COUNT(*) (Rule 20)."""
    from agntspace.media import media_available
    from agntspace.media.jobs import MediaPhaseRegistry

    available = media_available()
    work_queue = getattr(request.app.state, "work_queue", None)
    if work_queue is None:
        return {"items": [], "total": 0, "has_more": False, "available": available}

    rows, total = await work_queue.list_jobs_of_type("media_transcribe", limit=limit)
    registry = getattr(request.app.state, "media_registry", None)

    # Latest derive job per (filename, kind) — the card renders per-kind
    # state (queued/running/failed) and the frontmatter stamps say "done".
    derive_map: dict[tuple[str, str], dict] = {}
    derive_rows, _derive_total = await work_queue.list_jobs_of_type("media_derive", limit=200)
    for dr in derive_rows:
        dp = dr.get("payload") or {}
        key = (str(dp.get("filename", "")), str(dp.get("kind", "")))
        if key[0] and key[1] and key not in derive_map:  # rows are newest-first
            derive_map[key] = {
                "status": str(dr.get("status", "")),
                "error": str(dr.get("error") or ""),
            }

    for row in rows:
        url = str((row.get("payload") or {}).get("url", ""))
        row["url"] = url
        result = row.get("result")
        if isinstance(result, dict):
            row["result_status"] = str(result.get("status", ""))
            row["title"] = str(result.get("title", ""))
            row["path"] = str(result.get("path") or result.get("existing_path") or "")
            row["message"] = str(result.get("message", ""))
            # Job metadata is always displayed with the job (owner rule):
            # which engine did the work, was it polished, was audio kept.
            row["kb"] = str(result.get("kb", ""))
            row["transcript_source"] = str(result.get("transcript_source", ""))
            row["backend_detail"] = str(
                result.get("backend_detail") or result.get("backend") or ""
            )
            row["polish"] = str(result.get("polish", ""))
            row["language"] = str(result.get("language", ""))
            row["duration_seconds"] = int(result.get("duration_seconds") or 0)
            row["media_kept"] = bool(result.get("media_kept", False))
            row["media_path"] = str(result.get("media_path", ""))
            row["video_failed"] = bool(result.get("video_failed"))
            if result.get("status") == "skipped":
                # Lift the terminal reason so the shared catalog can annotate.
                row["reason_code"] = str(result.get("reason_kind", ""))
                # The raw extractor error is the evidence under the cause.
                # The remediation sentence is `message`; repeating it in the
                # technical slot hides the HTTP status that was actually returned.
                detail = str(result.get("detail") or "").strip()
                if detail and detail != row.get("message"):
                    row["error"] = detail
            # Ingest MOVES the transcript (inbox -> library), so the filed
            # path goes stale; resolve where it lives NOW so View/Open work
            # AND so the card shows the true current location (owner ask
            # 2026-08-12: "shouldn't we show where they reside after they
            # are taken out from the inbox?").
            current = _resolve_transcript(request, result)
            row["transcript_exists"] = current is not None
            if current is not None:
                service = getattr(request.app.state, "media_service", None)
                if service is not None:
                    row["current_path"] = service.logical_transcript_path(
                        row["kb"], current
                    )
                # Derivative presence = the frontmatter stamps the derive
                # write sets; in-flight/failed state = the latest
                # media_derive row for this transcript.
                head = current.read_text(encoding="utf-8", errors="replace")[:8192]
                fm = head[: head.find("\n---", 3)] if head.startswith("---") else ""
                row["has_summary"] = "\nsummary_at:" in fm
                row["has_quotes"] = "\nquotes_at:" in fm
                row["has_mentions"] = "\nmentions_at:" in fm
                # Which model produced each derivative — displayed on the
                # card (owner rule: the model that did the job is shown).
                for _kind in ("summary", "quotes", "mentions"):
                    m = re.search(rf"^{_kind}_model:\s*(.+)$", fm, flags=re.MULTILINE)
                    if m:
                        row[f"{_kind}_model"] = m.group(1).strip().strip("'\"")
                derive_state = {
                    kind: derive_map[(current.name, kind)]
                    for kind in ("summary", "quotes", "mentions")
                    if (current.name, kind) in derive_map
                }
                if derive_state:
                    row["derive"] = derive_state
        if row.get("status") == "running" and registry is not None:
            live = registry.get(url)
            if live:
                phase = str(live.get("phase", ""))
                row["phase"] = phase
                row["phase_progress"] = float(live.get("progress", 0.0) or 0.0)
                row["progress_ratio"] = MediaPhaseRegistry.progress_ratio(
                    phase, row["phase_progress"]
                )
                if not row.get("title"):
                    row["title"] = str(live.get("title", ""))

    # Two surfaces must never tell different stories (owner decision
    # 2026-08-12): a row that says "filed" whose transcript later vanished
    # gets a disposition — folded by the KB dedup (looked up in the decision
    # log) or plainly "missing" when the log holds no answer.
    vanished = [
        r for r in rows
        if r.get("result_status") == "filed" and r.get("transcript_exists") is False
    ]
    if vanished:
        fold_map = await _ingest_skip_map(request)
        for r in vanished:
            fname = str(r.get("path", "")).replace("\\", "/").rsplit("/", 1)[-1]
            reason = fold_map.get(fname, "")
            if reason in ("duplicate", "cross_kb_duplicate"):
                r["transcript_disposition"] = "folded_duplicate"
            else:
                r["transcript_disposition"] = "missing"

    # Rule 26: annotate only rows that are actually failing (queue errors,
    # dead letters, terminal skips) — a cause on a healthy row is worse
    # than none.
    catalog = getattr(request.app.state, "remediation_catalog", None)
    if catalog is not None:
        failing = [
            r for r in rows
            if r.get("status") in ("failed", "dead_letter") or r.get("reason_code")
        ]
        if failing:
            from agntspace.automation.remediation import annotate_remediation

            annotate_remediation(failing, catalog)

    return {
        "items": rows,
        "total": total,
        "has_more": total > len(rows),
        "available": available,
    }


async def _detect_conflict(service, url: str, kb: str | None, cfg: dict) -> dict | None:
    """Fast best-effort dedup check at submit time. None = no conflict
    detected (including "could not probe in time" — the queue path stays
    authoritative; this exists only to make the CHOICE interactive)."""
    import asyncio

    from agntspace.media import fetcher as fetcher_mod
    from agntspace.media import formatter as formatter_mod

    try:
        probe = await asyncio.wait_for(
            asyncio.to_thread(
                fetcher_mod.probe_url,
                url,
                cookies_file=str((cfg.get("auth") or {}).get("cookies_file") or ""),
                error_patterns=cfg.get("error_patterns"),
                user_agent_overrides=(cfg.get("acquisition") or {}).get("user_agent_overrides"),
            ),
            timeout=8.0,
        )
    except Exception:
        return None  # probe trouble → queue normally; the job explains itself
    target_kb = service.resolve_kb(kb, cfg)
    if not target_kb:
        return None  # the kb fail-fast above already covers this
    filename = formatter_mod.transcript_filename(probe.platform, probe.video_id)
    if service.find_existing_transcript(target_kb, filename) is None:
        return None
    return {
        "reason": "already_transcribed",
        "message": str((cfg.get("remediation") or {}).get("already_transcribed", "")),
        "title": probe.title,
        "kb": target_kb,
        "filename": filename,
        "options": ["replace", "duplicate", "skip"],
    }


_TRANSCRIPT_NAME_RE = None


def _transcript_document(path: Path, service, kb: str) -> dict:
    from agntspace.vault.reader import load_frontmatter

    content = path.read_text(encoding="utf-8", errors="replace")
    meta, _ = load_frontmatter(content)
    playback = {
        key: meta[key] for key in ("source_url", "media_path")
        if isinstance(meta.get(key), str)
    }
    if path.name.startswith("transcript-tiktok-"):
        playback.update(service.video_attachment(kb, path.name))
    return {"path": str(path), "content": content, "playback": playback}


@router.get("/transcripts/{kb}/{filename}")
async def get_transcript_by_name(request: Request, kb: str, filename: str) -> dict:
    """A transcript document by KB + dedup filename (the conflict dialog's
    View). Safe by construction: kb must be a known KB, filename must match
    the module's own transcript naming, and resolution goes through
    find_existing_transcript (exact-name join under the KB's dirs only) —
    no client path ever reaches the filesystem (§9.9)."""
    import re

    service = getattr(request.app.state, "media_service", None)
    if service is None:
        raise HTTPException(status_code=503, detail="Media service is not running")
    if kb not in service.known_kbs():
        raise HTTPException(status_code=404, detail="No such knowledge base")
    if not re.fullmatch(r"transcript-[A-Za-z0-9_-]+\.md", filename):
        raise HTTPException(status_code=400, detail="Not a transcript filename")
    path = service.find_existing_transcript(kb, filename)
    if path is None or not path.is_file():
        raise HTTPException(status_code=404, detail="No such transcript on disk")
    return {
        "kb": kb,
        "filename": filename,
        **_transcript_document(path, service, kb),
    }


async def _ingest_skip_map(request: Request) -> dict[str, str]:
    """filename → skip_reason from recent ingest decisions (newest wins)."""
    decisions = getattr(request.app.state, "decisions", None)
    if decisions is None:
        return {}
    out: dict[str, str] = {}
    try:
        for d in await decisions.query(action_type="ingest_file", limit=300):
            if d.get("contract_result") != "skipped":
                continue
            details = d.get("details") or {}
            if isinstance(details, str):
                import json as _json

                try:
                    details = _json.loads(details)
                except ValueError:
                    continue
            fname = str(details.get("file", ""))
            if fname and fname not in out:
                out[fname] = str(details.get("skip_reason", ""))
    except Exception:
        log.debug("ingest skip-map lookup failed", exc_info=True)
    return out


def _resolve_transcript(request: Request, result: dict):
    """Current on-disk location of a job's transcript, or None.

    Derived ONLY from the job's own stored result (kb + the dedup-bearing
    filename) — no client-supplied path ever reaches the filesystem, so this
    cannot become an arbitrary-file-read primitive (threat-model §9.9).
    """
    service = getattr(request.app.state, "media_service", None)
    if service is None or not isinstance(result, dict):
        return None
    raw_path = str(result.get("path") or result.get("existing_path") or "")
    if not raw_path:
        return None
    filename = raw_path.replace("\\", "/").rsplit("/", 1)[-1]
    kb = str(result.get("kb", ""))
    if not kb or not filename.endswith(".md") or not filename.startswith("transcript-"):
        return None
    return service.find_existing_transcript(kb, filename)


@router.post("/jobs/clear-finished")
async def clear_finished_jobs(request: Request) -> dict:
    """Delete every finished (completed/dead_letter) media job row.

    History management only — pending/failed/running rows are live work and
    stay; transcripts already filed in the KB are untouched (they are the
    artifact, the row is the bookkeeping)."""
    work_queue = getattr(request.app.state, "work_queue", None)
    if work_queue is None:
        raise HTTPException(status_code=503, detail="Work queue is not running")
    count = await work_queue.clear_terminal_of_type("media_transcribe")
    return {"status": "cleared", "count": count}


@router.delete("/jobs/{job_id}")
async def delete_media_job(request: Request, job_id: int) -> dict:
    """Delete ONE media job row (any non-running state). The transcript in
    the KB — when one was filed — is untouched; archive/replace manage it."""
    work_queue = getattr(request.app.state, "work_queue", None)
    if work_queue is None:
        raise HTTPException(status_code=503, detail="Work queue is not running")
    rows, _total = await work_queue.list_jobs_of_type("media_transcribe", limit=500)
    row = next((r for r in rows if r.get("id") == job_id), None)
    if row is None:
        raise HTTPException(status_code=404, detail="No such media job")
    if row.get("status") == "running":
        raise HTTPException(
            status_code=409,
            detail="This job is running — it can be deleted once it finishes.",
        )
    if not await work_queue.delete_job(job_id):
        raise HTTPException(status_code=404, detail="No such media job")
    return {"status": "deleted", "job_id": job_id}


@router.post("/jobs/{job_id}/transcript/archive")
async def archive_job_transcript(request: Request, job_id: int) -> dict:
    """Move the job's transcript into the KB's .archives tree (soft delete —
    reversible by moving the file back). The job row stays as history."""
    work_queue = getattr(request.app.state, "work_queue", None)
    service = getattr(request.app.state, "media_service", None)
    if work_queue is None or service is None:
        raise HTTPException(status_code=503, detail="Media service is not running")
    rows, _total = await work_queue.list_jobs_of_type("media_transcribe", limit=500)
    row = next((r for r in rows if r.get("id") == job_id), None)
    if row is None:
        raise HTTPException(status_code=404, detail="No such media job")
    result = row.get("result") or {}
    current = _resolve_transcript(request, result)
    if current is None:
        raise HTTPException(
            status_code=404,
            detail="This job has no transcript on disk (not filed, or already archived).",
        )
    kb = str(result.get("kb", ""))
    moved = service.archive_transcript(kb, current.name)
    if not moved:
        raise HTTPException(status_code=404, detail="Nothing was archived")
    return {"status": "archived", "job_id": job_id, "moved": moved}


class DeriveRequest(BaseModel):
    kind: str = Field(..., pattern="^(summary|quotes|mentions)$")


@router.post("/jobs/{job_id}/derive")
async def derive_job_transcript(request: Request, job_id: int, body: DeriveRequest) -> dict:
    """Queue an on-demand derivative (summary / key quotes) for a job's
    transcript — written INTO the document as a marker-bounded section, so
    search/chat/wiki all see it. kb + filename come from the job's own
    stored result, never from the client (threat-model §9.9)."""
    work_queue = getattr(request.app.state, "work_queue", None)
    service = getattr(request.app.state, "media_service", None)
    if work_queue is None or service is None:
        raise HTTPException(status_code=503, detail="Media service is not running")
    rows, _total = await work_queue.list_jobs_of_type("media_transcribe", limit=500)
    row = next((r for r in rows if r.get("id") == job_id), None)
    if row is None:
        raise HTTPException(status_code=404, detail="No such media job")
    result = row.get("result") or {}
    current = _resolve_transcript(request, result)
    if current is None:
        raise HTTPException(
            status_code=404,
            detail="This job has no transcript on disk (not filed, or archived).",
        )
    cfg = service.config()
    derive_job_id = await work_queue.enqueue(
        "media_derive",
        {"kb": str(result.get("kb", "")), "filename": current.name, "kind": body.kind},
        max_attempts=int((cfg.get("queue") or {}).get("max_attempts") or 8),
        deduplicate=True,
    )
    return {"status": "queued", "derive_job_id": derive_job_id, "kind": body.kind}


@router.get("/jobs/{job_id}/transcript")
async def get_job_transcript(request: Request, job_id: int) -> dict:
    """The transcript document a media job produced (or dedup-matched) —
    resolved to its CURRENT location, served for in-module viewing."""
    work_queue = getattr(request.app.state, "work_queue", None)
    if work_queue is None:
        raise HTTPException(status_code=503, detail="Work queue is not running")
    rows, _total = await work_queue.list_jobs_of_type("media_transcribe", limit=200)
    row = next((r for r in rows if r.get("id") == job_id), None)
    if row is None:
        raise HTTPException(status_code=404, detail="No such media job")
    path = _resolve_transcript(request, row.get("result") or {})
    if path is None or not path.is_file():
        raise HTTPException(
            status_code=404,
            detail="This job has no transcript on disk (not filed, or since removed).",
        )
    return {
        "job_id": job_id,
        **_transcript_document(path, request.app.state.media_service, row["result"]["kb"]),
    }


# ── Mentions: who and what transcripts name (2026-11-10) ──


def _media_service(request: Request):
    service = getattr(request.app.state, "media_service", None)
    if service is None:
        raise HTTPException(status_code=503, detail="Media service is not running")
    return service


@router.get("/mentions")
async def search_transcript_mentions(
    request: Request, q: str = "", category: str = "", limit: int = 50, offset: int = 0,
) -> dict:
    """Verified mentions across every transcript (people, products, books…).

    ``total`` is the true match count; ``transcripts_without`` counts the
    transcripts that have no Mentions yet, so a short answer says whether
    it is complete.
    """
    import asyncio

    service = _media_service(request)
    limit = max(1, min(int(limit), 500))
    return await asyncio.to_thread(
        service.search_mentions, q, category, limit=limit, offset=max(0, int(offset)),
    )


@router.get("/mentions/backfill")
async def mentions_backfill_plan(request: Request) -> dict:
    """Transcripts without Mentions, and the estimated cost of running them."""
    import asyncio

    service = _media_service(request)
    plan = await asyncio.to_thread(service.mentions_backfill_plan)
    plan["total"] = plan["missing"]
    plan["has_more"] = False
    return plan


@router.post("/mentions/backfill")
async def queue_mentions_backfill(request: Request) -> dict:
    """Queue a Mentions run for every transcript that has none."""
    service = _media_service(request)
    try:
        result = await service.queue_mentions_backfill()
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    request.state.activity_recorded = True
    return result


class NameCorrectionRequest(BaseModel):
    heard: str = Field(..., min_length=1, max_length=120)
    # Empty = "this is not a name": the next run leaves it out.
    name: str = Field("", max_length=120)


@router.get("/name-corrections")
async def list_name_corrections(request: Request) -> dict:  # arch:bounded-by-domain — the owner's own corrections
    """The owner's transcript name corrections, newest first."""
    service = _media_service(request)
    items = service.load_name_corrections()
    return {"items": items, "total": len(items), "has_more": False}


@router.post("/name-corrections")
async def add_name_correction(request: Request, body: NameCorrectionRequest) -> dict:
    """Record a correction; every later Mentions run applies it."""
    service = _media_service(request)
    try:
        row = await service.add_name_correction(body.heard, body.name)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    request.state.activity_recorded = True
    return {"status": "saved", "correction": row}


@router.delete("/name-corrections/{heard}")
async def delete_name_correction(request: Request, heard: str) -> dict:
    """Forget one correction."""
    service = _media_service(request)
    if not await service.remove_name_correction(heard):
        raise HTTPException(status_code=404, detail="No correction for that spelling")
    request.state.activity_recorded = True
    return {"status": "removed", "heard": heard}

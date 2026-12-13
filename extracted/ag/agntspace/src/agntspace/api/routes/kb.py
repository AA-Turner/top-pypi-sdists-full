"""Knowledge Base API — create, ingest, compile, research, lint."""

from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from agntspace.api.routes.wiki import invalidate_article_cache
from agntspace.infra.path_security import PathEscape, safe_filename
from agntspace.infra.sync_offload import run_sync_service
from agntspace.vault.reader import dump_frontmatter

log = logging.getLogger(__name__)

router = APIRouter(prefix="/kb", tags=["knowledge-base"])


class CreateKBRequest(BaseModel):
    topic: str
    description: str = ""
    focus_questions: list[str] = []
    source_types: list[str] = []
    notes: str = ""


class ScrapeRequest(BaseModel):
    url: str
    filename: str = ""


class ResearchScrapeRequest(BaseModel):
    topic: str
    max_pages: int = 5


class ResearchRequest(BaseModel):
    query: str
    save_output: bool = False
    file_to_wiki: bool = False
    output_format: str = "markdown"  # markdown | comparison | slides | briefing


class AddSourceRequest(BaseModel):
    title: str = ""
    content: str
    filename: str = ""


class LibraryLayoutRequest(BaseModel):
    layout: str  # flat | type-date | thematic


class ReorganizeLibraryRequest(BaseModel):
    dry_run: bool = True


@router.get("")
async def list_kbs(request: Request) -> list[dict]:
    """List all knowledge bases.

    Body runs in a worker thread because ``kb_service.list_kbs()`` walks
    every KB folder + reads index frontmatter (~1 s on a 3-KB vault).
    Without the thread hop this blocks the asyncio event loop for the
    whole call, starving concurrent requests during the wiki page boot.
    """
    import asyncio  # noqa: PLC0415

    kb_service = request.app.state.kb_service
    return await asyncio.to_thread(kb_service.list_kbs)


@router.post("")
async def create_kb(request: Request, body: CreateKBRequest) -> dict:
    """Create a new knowledge base."""
    return await run_sync_service(request.app.state.kb_service.create_kb, 
        body.topic,
        description=body.description,
        focus_questions=body.focus_questions,
        source_types=body.source_types,
        notes=body.notes,
    )


class RenameKBRequest(BaseModel):
    title: str


# ── Global inbox/ drop zone (MUST be before /{slug} routes) ──


@router.get("/inbox/pending")
async def global_raw_pending(request: Request) -> dict:
    """List files in the global inbox/ drop zone (vault root)."""
    vault = request.app.state.vault
    try:
        files = vault.list_files("inbox", "**/*")
        names = [f.name for f in files if f.name != ".gitkeep"]
        return {"files": names, "count": len(names)}
    except Exception:
        return {"files": [], "count": 0}


@router.post("/inbox/ingest")
async def global_raw_ingest(request: Request, target_kb: str | None = None) -> dict:
    """Ingest files from the global inbox/ drop zone into a specific KB.

    target_kb is required when multiple KBs exist. If only one KB exists,
    files are auto-routed there. No catch-all KB is created.
    """
    import shutil

    vault = request.app.state.vault
    kb = request.app.state.kb_service
    inbox_dir = vault.paths.resolve("inbox")
    if not inbox_dir.is_dir():
        return {"error": "No inbox/ directory found"}

    files = [f for f in inbox_dir.iterdir() if f.is_file() and f.name != ".gitkeep"]
    if not files:
        return {"message": "inbox/ is empty", "count": 0}

    kbs = kb.list_kbs()
    slugs = {k["slug"] for k in kbs}
    # Default-route always targets `main` (canonical catch-all). The
    # previous "if len(kbs) == 1: pick it" shortcut leaked content into
    # dedicated KBs whose SCHEMA.md described unrelated topics. Same
    # architectural rule the watcher follows: dedicated bases never
    # receive auto-routed content; only files dropped into their own
    # `<kb>/inbox/` belong there.
    if target_kb:
        slug = target_kb
    elif "main" in slugs:
        slug = "main"
    elif "general" in slugs:
        slug = "general"  # legacy vaults that haven't migrated yet
    elif not kbs:
        raise HTTPException(
            status_code=400,
            detail="No knowledge bases exist. Create `main` first via `POST /api/kb` with topic='Main'.",
        )
    else:
        raise HTTPException(
            status_code=400,
            detail=(
                "Default KB `main` does not exist. Either create it "
                "(`POST /api/kb` topic='Main') or specify target_kb explicitly."
            ),
        )

    if not any(k["slug"] == slug for k in kbs):
        raise HTTPException(status_code=404, detail=f"KB not found: {slug}")

    kb_inbox = vault.paths.resolve(f"knowledge/{slug}/inbox")
    kb_inbox.mkdir(parents=True, exist_ok=True)
    moved = []
    for f in files:
        shutil.move(str(f), str(kb_inbox / f.name))
        moved.append(f.name)

    result = await kb.ingest(slug)
    return {
        "target_kb": slug,
        "moved": moved,
        "ingested": result.get("count", 0),
        "wiki_updates": result.get("wiki_updates", []),
    }


# ── Per-KB routes ──


@router.delete("/{slug}")
async def delete_kb(request: Request, slug: str) -> dict:
    """Delete a knowledge base and clean up all references."""
    try:
        result = await run_sync_service(request.app.state.kb_service.delete_kb, slug)
        invalidate_article_cache()
        return result
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.put("/{slug}")
async def rename_kb(request: Request, slug: str, body: RenameKBRequest) -> dict:
    """Rename a knowledge base."""
    try:
        result = await run_sync_service(request.app.state.kb_service.rename_kb, slug, body.title)
        invalidate_article_cache()
        return result
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/{slug}")
async def get_kb_status(request: Request, slug: str) -> dict:
    """Get detailed status of a knowledge base."""
    result = request.app.state.kb_service.get_kb_status(slug)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.get("/language-drift")
async def language_drift(request: Request, slug: str | None = None) -> dict:
    """List source pages whose recorded language policy differs from the
    currently effective policy (spec §19 item 3). Dry-run only.
    """
    kb = request.app.state.kb_service
    return await kb.find_drifted_sources(slug)


class ReextractRequest(BaseModel):
    extractor_id: str = ""   # empty → ExtractionSelector picks highest-fidelity binding


@router.post("/extraction/upgrade/{kb_slug}/{source_slug}")
async def upgrade_extraction(
    request: Request,
    kb_slug: str,
    source_slug: str,
    body: ReextractRequest | None = None,
    wait: bool = True,
) -> dict:
    """Re-extract one source with a higher-fidelity tier.

    Phase 4.75 of decisions.md §2026-04-18. Invokes
    ``KnowledgeBaseService.reextract_source`` which resolves the original
    file from ``library_path`` frontmatter, runs the target extractor,
    and rewrites the source page (updates provenance + appends a new
    ``## Re-extracted Content`` section). The ingest pipeline's LLM
    classify + entity/concept extraction is NOT re-run — users who want
    a full re-ingest trigger that via ``POST /api/kb/{slug}/reingest``.

    Phase 2 of the process split (2026-05-15 Session 7 follow-up): this
    route now routes through the shared work queue. Two response shapes:

    * ``?wait=true`` (DEFAULT, legacy behavior): the route enqueues an
      ``extraction_upgrade`` job, blocks until terminal via
      ``WorkQueue.await_job``, and returns the resolved result inline
      — same shape callers got before.
    * ``?wait=false`` (NEW, opt-in): the route enqueues and returns
      ``{job_id, status_url, queued: true}`` immediately. Caller polls
      ``/api/work-queue/{job_id}`` for progress. The UI's
      ``trackWorkQueueJob`` helper consumes this shape directly.

    Re-extraction can take seconds (tiny PDF) to minutes (large PDF
    with OCR or vision); the async path is what unblocks the wiki UI
    while heavy extractors run.

    404 when the source page doesn't exist. 400 when the extractor_id
    is unknown or the library file is missing on disk.
    """
    extractor_id = (body.extractor_id if body else "") or ""

    work_queue = getattr(request.app.state, "work_queue", None)
    if work_queue is None:
        # Bare test app — no work queue wired. Fall back to direct
        # service call so unit tests using ``TestClient`` against an
        # app missing the work queue keep working.
        svc = request.app.state.kb_service
        result = await svc.reextract_source(
            kb_slug=kb_slug,
            source_slug=source_slug,
            extractor_id=extractor_id,
        )
        if not result.get("ok"):
            err = str(result.get("error") or "Re-extraction failed")
            if "not found" in err.lower() and "source page" in err.lower():
                raise HTTPException(status_code=404, detail=err)
            raise HTTPException(status_code=400, detail=err)
        invalidate_article_cache()
        return result

    payload = {
        "kb_slug": kb_slug,
        "source_slug": source_slug,
        "extractor_id": extractor_id,
    }
    job_id = await work_queue.enqueue(
        "extraction_upgrade",
        payload,
        deduplicate=True,
    )

    if not wait:
        return {
            "job_id": job_id,
            "status_url": f"/api/work-queue/{job_id}",
            "queued": True,
        }

    # Legacy ``wait=true``: block up to 15 minutes for the worker
    # (or this process in singleton mode) to drain the job, then
    # return the resolved result inline.
    try:
        outcome = await work_queue.await_job(job_id, timeout=900)
    except TimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail=(
                f"extraction_upgrade timed out after 900s — poll "
                f"/api/work-queue/{job_id} for progress"
            ),
        ) from exc
    except KeyError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"work queue lost track of job {job_id}",
        ) from exc

    if outcome["status"] == "completed":
        result = outcome["result"]
        if not isinstance(result, dict):
            return {"ok": True, "result": result}
        if not result.get("ok"):
            err = str(result.get("error") or "Re-extraction failed")
            if "not found" in err.lower() and "source page" in err.lower():
                raise HTTPException(status_code=404, detail=err)
            raise HTTPException(status_code=400, detail=err)
        invalidate_article_cache()
        return result

    # dead_letter — worker exhausted retries.
    raise HTTPException(
        status_code=500,
        detail=(outcome.get("error") or "extraction_upgrade failed").strip()[:500],
    )


@router.get("/extraction/upgrades")
async def list_extraction_upgrades(request: Request, kb: str | None = None) -> dict:
    """List upgrade proposals — source pages whose recorded extractor is
    now superseded by a higher-fidelity tier available in the registry
    (Phase 4.5 of decisions.md §2026-04-18 revised).

    Walks ``wiki/sources/*.md`` across KBs (or a single KB when ``kb=slug``
    is passed), reads each page's ``extractor_id`` + ``type_name``
    frontmatter, and runs ``propose_extractor_upgrades`` against the live
    registry. Read-only — does NOT re-ingest anything. The UI uses the
    returned proposals to offer explicit "re-ingest with {tier}" buttons;
    actual re-ingest lands in Phase 4.75 as an explicit POST endpoint.

    Response shape::

        {
          "scanned": <int>,       # source pages walked
          "proposals": [
            {"source_path": "...", "type_name": "paper_pdf",
             "current_extractor": "pdf_pdfplumber",
             "proposed_extractor": "pdf_pdfplumber_ocr",
             "proposed_tier": "capable", "proposed_fidelity": "high",
             "reason": "..."},
            ...
          ]
        }
    """
    from dataclasses import asdict as _asdict

    from agntspace.kb.file_types import propose_extractor_upgrades
    svc = request.app.state.kb_service

    def _scan() -> tuple[list[dict], list]:
        # Reads every source page: in a worker thread, never on the event
        # loop (8.7 s stall on the owner's vault, audit 2026-12-13).
        recs = svc.list_source_records(slug=kb)
        return recs, propose_extractor_upgrades(recs, svc._file_types)

    records, proposals = await asyncio.to_thread(_scan)
    return {
        "scanned": len(records),
        "proposals": [_asdict(p) for p in proposals],
    }


@router.post("/language-drift/reingest")
async def reingest_drifted(request: Request, slug: str | None = None) -> dict:
    """Re-ingest every source page that drifted under the current policy
    (spec §19 item 3). Optionally scoped to a single KB slug.
    """
    kb = request.app.state.kb_service
    result = await kb.reingest_drifted_sources(slug)
    # Scoped when the caller named a KB; `slug=None` means "every KB", and
    # a None kb_slug is exactly the full invalidation that needs.
    invalidate_article_cache(kb_slug=slug)
    return result


@router.post("/{slug}/ingest")
async def ingest(request: Request, slug: str) -> dict:
    """Ingest new/changed files from raw/ — summarize, index, then compile wiki articles."""
    kb = request.app.state.kb_service
    result = await kb.ingest(slug)
    # Scoped: ingest writes only into THIS KB's wiki, so only its cached
    # file-reads need dropping — the other KBs' records survive instead of
    # every KB being re-read. This is the hot path (every watcher-driven
    # ingest lands here), and the one the partitioning exists for.
    invalidate_article_cache(kb_slug=slug)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    # Auto-compile after ingest so source summaries become wiki articles
    if result.get("ingested"):
        try:
            compile_result = await kb.compile_wiki(slug)
            result["compiled"] = compile_result.get("count", 0)
            result["compiled_articles"] = compile_result.get("articles", [])
            invalidate_article_cache()
        except Exception:
            log.exception("Post-ingest compile failed for KB %s", slug)
    return result


@router.post("/{slug}/add-source")
async def add_source(request: Request, slug: str, body: AddSourceRequest) -> dict:
    """Add source content directly to KB inbox, then ingest + compile."""
    # Use ``local_today()`` so default titles + frontmatter ``date:`` stamps
    # respect the configured ``schedule.timezone`` instead of OS local time
    # (which silently diverges when the user travels or the OS clock disagrees
    # with the configured tz). See the 2026-05-31 journal/today incident.
    from agntspace.infra.timezone import local_today

    vault = request.app.state.vault
    kb = request.app.state.kb_service

    inbox_dir = vault.paths.resolve(f"knowledge/{slug}/inbox")
    if not inbox_dir.parent.exists():
        raise HTTPException(status_code=404, detail=f"Knowledge base '{slug}' does not exist.")
    inbox_dir.mkdir(parents=True, exist_ok=True)

    today_str = local_today()
    title = body.title.strip() or f"Source {today_str}"
    filename = body.filename.strip() if body.filename else ""
    if not filename:
        import re
        filename = re.sub(r"[^a-zA-Z0-9]+", "-", title).strip("-")[:80] or "source"

    # The filename lands inside THIS kb's inbox and nowhere else. Without this
    # a body.filename of `../../agntspace/system/identity/CONTRACT.md` wrote
    # over CONTRACT.md (measured 2026-09-25). A bare name is the contract.
    try:
        filename = safe_filename(filename)
    except PathEscape as exc:
        raise HTTPException(status_code=400, detail="filename must be a bare name (no path separators)") from exc

    # Write to inbox with frontmatter. title is user free text off the
    # request body — the emitter escapes it.
    out_path = inbox_dir / f"{filename}.md"
    out_path.write_text(
        dump_frontmatter(
            {"title": title, "author": "user", "date": today_str}, body.content
        ),
        encoding="utf-8",
    )

    result: dict = {"title": title, "filename": f"{filename}.md", "kb": slug}

    # Ingest + compile
    try:
        ingest_result = await kb.ingest(slug)
        result["ingested"] = ingest_result.get("ingested", 0)
        if ingest_result.get("ingested"):
            compile_result = await kb.compile_wiki(slug)
            result["compiled"] = compile_result.get("articles_written", 0)
            invalidate_article_cache()
    except Exception:
        log.exception("Post-add-source ingest/compile failed for KB %s", slug)

    return result


@router.post("/{slug}/reingest")
async def reingest(request: Request, slug: str) -> dict:
    """Re-ingest all library files back through the pipeline.

    Re-copies files from library/ back to inbox/, clears processed hashes,
    and runs a full ingest.
    """
    import shutil

    kb = request.app.state.kb_service
    vault = request.app.state.vault

    base = vault.paths.resolve(f"knowledge/{slug}")
    if not (base / "wiki" / ".index.md").exists():
        raise HTTPException(status_code=404, detail=f"KB not found: {slug}")

    inbox = base / "inbox"
    inbox.mkdir(parents=True, exist_ok=True)
    library = base / "library"

    copied = 0
    if library.is_dir():
        for f in library.rglob("*"):
            if not f.is_file() or f.name == ".gitkeep":
                continue
            dest = inbox / f.name
            if not dest.exists():
                shutil.copy2(str(f), str(dest))
                copied += 1

    # Clear processed hashes so ingest treats everything as new
    # Preserve compiled_articles so compile dedup still works
    old_state = kb._read_compile_state(slug)
    await run_sync_service(kb._write_compile_state, slug, {
        "last_ingest": None,
        "last_compile": None,
        "processed_hashes": {},
        "sources": {},
        "compiled_articles": old_state.get("compiled_articles", {}),
    })

    # Run ingest
    result = await kb.ingest(slug)
    invalidate_article_cache()
    result["recopied"] = copied
    return result


@router.post("/{slug}/compile")
async def compile_wiki(
    request: Request,
    slug: str,
    full: bool = False,
    wait: bool = True,
) -> dict:
    """Compile sources into wiki articles.

    Phase 2 of the process split (2026-05-12): this route now routes
    through the shared work queue. Two response shapes:

    * ``?wait=true`` (DEFAULT, legacy behavior): the route enqueues
      a ``compile`` job, blocks until terminal via
      ``WorkQueue.await_job``, and returns the resolved
      ``compile_wiki`` result inline — same shape callers got before.
    * ``?wait=false`` (NEW, opt-in): the route enqueues and returns
      ``{job_id, status_url, queued: true}`` immediately. Caller
      polls ``/api/work-queue/{job_id}`` for progress + completion.

    In the future split deployment (web + worker), this route runs
    in the ``web`` process but the work happens on ``worker``. The
    legacy ``wait=true`` path still works — web blocks waiting for
    worker's completion signal via the shared SQLite event loop.

    A future PR will flip the default to ``wait=False`` once UI / CLI
    consumers explicitly request the legacy shape; for now we preserve
    backward compat by default.

    ``full=true`` triggers a full recompile (vs incremental).
    """


    work_queue = getattr(request.app.state, "work_queue", None)
    if work_queue is None:
        # Bare test app — no work queue wired. Fall back to direct
        # service call so unit tests using ``TestClient`` against an
        # app missing the work queue keep working.
        result = await request.app.state.kb_service.compile_wiki(slug, full=full)
        invalidate_article_cache()
        if "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        return result

    payload: dict = {"slug": slug}
    if full:
        payload["full"] = True
    job_id = await work_queue.enqueue(
        "compile",
        payload,
        deduplicate=True,
    )

    if not wait:
        # New async-job shape. Caller polls /api/work-queue/{job_id}
        # for progress + the final result. This is the path that
        # delivers the split's actual user-facing benefit — web stays
        # unblocked while worker churns.
        return {
            "job_id": job_id,
            "status_url": f"/api/work-queue/{job_id}",
            "queued": True,
        }

    # Legacy ``wait=true``: block up to 15 minutes for the worker
    # (or this process in singleton mode) to drain the job, then
    # return the resolved compile result inline.
    try:
        outcome = await work_queue.await_job(job_id, timeout=900)
    except TimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail=(
                f"compile timed out after 900s — poll "
                f"/api/work-queue/{job_id} for progress"
            ),
        ) from exc
    except KeyError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"work queue lost track of job {job_id}",
        ) from exc

    if outcome["status"] == "completed":
        result = outcome["result"]
        invalidate_article_cache()
        if isinstance(result, dict) and "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        # ``result`` may be None when the handler returned None on success;
        # preserve dict shape for clients expecting at least an empty body.
        return result if isinstance(result, dict) else {"ok": True, "result": result}

    # dead_letter — worker exhausted retries. Surface as 500 so the
    # legacy contract (failed compile = HTTP error) is preserved.
    raise HTTPException(
        status_code=500,
        detail=(outcome.get("error") or "compile failed").strip()[:500],
    )


def _scrape_url_sync(url: str, inbox_dir, filename: str) -> dict:
    """Blocking scrape — runs in thread pool to avoid blocking the event loop."""
    from pathlib import Path

    from agntspace.integrations.browser import scrape_page_sync

    content = scrape_page_sync(url)

    if not content:
        return {"error": "Could not extract content from page. It may require JavaScript rendering or login."}

    # filename is the caller's unvalidated body.filename when supplied (only
    # the fallback branch slugifies), and it was interpolated UNQUOTED.
    out_path = Path(inbox_dir) / f"{filename}.md"
    out_path.write_text(
        dump_frontmatter(
            {
                "title": filename,
                "source_url": url,
                "author": "agent",
                "agent": "researcher",
            },
            content,
        ),
        encoding="utf-8",
    )

    return {"scraped": True, "url": url, "filename": f"{filename}.md", "size": len(content)}


@router.post("/{slug}/scrape")
async def scrape_url(request: Request, slug: str, body: ScrapeRequest) -> dict:
    """Scrape a URL and save to KB inbox (agent-browser → httpx fallback)."""
    import asyncio
    import re
    from urllib.parse import urlparse

    vault = request.app.state.vault

    inbox_dir = vault.paths.resolve(f"knowledge/{slug}/inbox")
    if not inbox_dir.parent.exists():
        raise HTTPException(status_code=404, detail=f"Knowledge base '{slug}' does not exist.")
    inbox_dir.mkdir(parents=True, exist_ok=True)

    filename = body.filename
    if not filename:
        parsed = urlparse(body.url)
        fname_slug = parsed.netloc.replace("www.", "") + parsed.path
        filename = re.sub(r"[^a-zA-Z0-9]+", "-", fname_slug).strip("-")[:80] or "scraped-page"

    # Confine the saved file to this kb's inbox (see add_source above).
    try:
        filename = safe_filename(filename)
    except PathEscape as exc:
        raise HTTPException(status_code=400, detail="filename must be a bare name (no path separators)") from exc

    try:
        result = await asyncio.to_thread(_scrape_url_sync, body.url, str(inbox_dir), filename)
        if "error" in result:
            raise HTTPException(status_code=422, detail=result["error"])
        result["kb"] = slug

        # Auto-ingest + compile so scraped source becomes a wiki article immediately
        kb = request.app.state.kb_service
        try:
            ingest_result = await kb.ingest(slug)
            result["ingested"] = ingest_result.get("ingested", 0)
            if ingest_result.get("ingested"):
                compile_result = await kb.compile_wiki(slug)
                result["compiled"] = compile_result.get("count", 0)
                result["compiled_articles"] = compile_result.get("articles", [])
                invalidate_article_cache()
        except Exception:
            log.exception("Post-scrape ingest/compile failed for KB %s", slug)

        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Scrape failed: {e}") from e


def _research_scrape_sync(topic: str, max_pages: int, inbox_dir: str, tool_executor: object) -> dict:
    """Search + scrape — delegates to the agent-tool executor so the API route
    and the chat-tool path share ONE implementation (and thus ONE quality
    gate, ONE relevance gate, ONE image policy).

    Previously this route had its own copy of the search-filter-scrape-save
    loop with no quality/relevance gates. After the 2026-04-19 redesign that
    introduced both gates in `_exec_research_scrape`, the API route would
    have silently kept the old behaviour — saving every result regardless of
    word count or topic match. Routing through the executor is the
    architectural fix: there is now exactly one place where scraping
    decisions are made.

    The `inbox_dir` arg is preserved for backward compatibility with the
    route signature but the executor resolves the path itself from `kb`,
    so the two paths must match (the route already validates KB existence
    before calling).
    """
    # Re-derive the kb slug from the inbox_dir path so we can pass it
    # through. The route gives us .../knowledge/<slug>/inbox.
    from pathlib import Path
    inbox_path = Path(inbox_dir)
    kb_slug = inbox_path.parent.name

    return tool_executor._exec_research_scrape({  # noqa: SLF001
        "topic": topic, "kb": kb_slug, "max_pages": max_pages,
    })


@router.post("/{slug}/research-scrape")
async def research_scrape(request: Request, slug: str, body: ResearchScrapeRequest) -> dict:
    """Search the web for a topic and scrape top results into KB inbox."""
    import asyncio

    vault = request.app.state.vault

    inbox_dir = vault.paths.resolve(f"knowledge/{slug}/inbox")
    if not inbox_dir.parent.exists():
        raise HTTPException(status_code=404, detail=f"Knowledge base '{slug}' does not exist.")
    inbox_dir.mkdir(parents=True, exist_ok=True)

    try:
        # Delegate to the agent-tool executor so quality + relevance gates
        # apply to UI-initiated scrapes too (single source of truth, see
        # _research_scrape_sync docstring for the architectural rationale).
        tool_executor = request.app.state.tool_executor
        result = await asyncio.to_thread(
            _research_scrape_sync, body.topic, body.max_pages, str(inbox_dir), tool_executor,
        )
        if "error" in result:
            raise HTTPException(status_code=422, detail=result["error"])
        result["kb"] = slug

        # Auto-ingest + compile so scraped sources become wiki articles immediately
        if result.get("scraped", 0) > 0:
            kb = request.app.state.kb_service
            try:
                ingest_result = await kb.ingest(slug)
                result["ingested"] = ingest_result.get("ingested", 0)
                if ingest_result.get("ingested"):
                    compile_result = await kb.compile_wiki(slug)
                    result["compiled"] = compile_result.get("articles_written", 0)
                    invalidate_article_cache()
            except Exception:
                log.exception("Post-scrape ingest/compile failed for KB %s", slug)

        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Research scrape failed: {e}") from e


@router.post("/{slug}/synthesize")
async def synthesize(
    request: Request,
    slug: str,
    wait: bool = True,
) -> dict:
    """Generate cross-source synthesis pages — insights no single source contains alone.

    Phase 2 of the process split (2026-05-12): routes through the
    shared work queue. ``?wait=true`` (default) blocks until the
    worker dispatches + returns the resolved result. ``?wait=false``
    returns ``{job_id, status_url}`` immediately for clients ready
    to poll. Same shape as ``compile`` + ``lint``.
    """


    work_queue = getattr(request.app.state, "work_queue", None)
    if work_queue is None:
        result = await request.app.state.kb_service.synthesize(slug)
        if "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        return result

    job_id = await work_queue.enqueue(
        "synthesize", {"slug": slug}, deduplicate=True,
    )
    if not wait:
        return {
            "job_id": job_id,
            "status_url": f"/api/work-queue/{job_id}",
            "queued": True,
        }

    try:
        outcome = await work_queue.await_job(job_id, timeout=900)
    except TimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail=f"synthesize timed out after 900s — poll /api/work-queue/{job_id}",
        ) from exc
    except KeyError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"work queue lost track of job {job_id}",
        ) from exc

    if outcome["status"] == "completed":
        result = outcome["result"]
        if isinstance(result, dict) and "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        return result if isinstance(result, dict) else {"ok": True, "result": result}
    raise HTTPException(
        status_code=500,
        detail=(outcome.get("error") or "synthesize failed").strip()[:500],
    )


@router.post("/{slug}/cross-link")
async def cross_link(request: Request, slug: str) -> dict:
    """Scan wiki for unlinked mentions of existing articles and add [[wikilinks]]."""
    result = await run_sync_service(request.app.state.kb_service.cross_link, slug)
    invalidate_article_cache()
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.post("/{slug}/research")
async def research(
    request: Request,
    slug: str,
    body: ResearchRequest,
    wait: bool = True,
) -> dict:
    """Research a question against the knowledge base.

    Phase 2 of the process split (2026-05-12): routes through the
    shared work queue. ``?wait=true`` (default) blocks until the
    worker returns the resolved result inline — same shape as
    callers got before. ``?wait=false`` returns
    ``{job_id, status_url, queued: true}`` immediately for clients
    ready to poll. Same pattern as compile / lint / synthesize /
    consolidate.

    Body params (query / save_output / file_to_wiki / output_format)
    flow through the work-queue payload to ``_wq_research`` and on
    to ``kb_service.research``.
    """


    work_queue = getattr(request.app.state, "work_queue", None)
    if work_queue is None:
        return await request.app.state.kb_service.research(
            slug, body.query, body.save_output, body.file_to_wiki,
            output_format=body.output_format,
        )

    payload = {
        "slug": slug,
        "query": body.query,
        "save_output": body.save_output,
        "file_to_wiki": body.file_to_wiki,
        "output_format": body.output_format,
    }
    job_id = await work_queue.enqueue("research", payload, deduplicate=True)
    if not wait:
        return {
            "job_id": job_id,
            "status_url": f"/api/work-queue/{job_id}",
            "queued": True,
        }

    try:
        outcome = await work_queue.await_job(job_id, timeout=900)
    except TimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail=f"research timed out after 900s — poll /api/work-queue/{job_id}",
        ) from exc
    except KeyError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"work queue lost track of job {job_id}",
        ) from exc

    if outcome["status"] == "completed":
        result = outcome["result"]
        if isinstance(result, dict) and "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        return result if isinstance(result, dict) else {"ok": True, "result": result}
    raise HTTPException(
        status_code=500,
        detail=(outcome.get("error") or "research failed").strip()[:500],
    )


@router.post("/{slug}/lint")
async def lint(
    request: Request,
    slug: str,
    wait: bool = True,
) -> dict:
    """Run health check — find inconsistencies, missing links, suggest improvements.

    Phase 2 of the process split (2026-05-12): same shape as
    ``POST /api/kb/{slug}/compile`` — routes through the shared
    work queue. Two response shapes:

    * ``?wait=true`` (DEFAULT, legacy): enqueues a ``lint`` job and
      blocks on ``await_job`` until terminal. Returns the resolved
      ``lint()`` result inline.
    * ``?wait=false`` (NEW, opt-in): returns ``{job_id, status_url,
      queued: true}`` immediately. Caller polls
      ``/api/work-queue/{job_id}`` for progress.

    Bare apps without a wired work queue fall back to the legacy
    direct-call path so unit tests against minimal apps keep working.
    """


    work_queue = getattr(request.app.state, "work_queue", None)
    if work_queue is None:
        # Bare test app — direct call.
        result = await request.app.state.kb_service.lint(slug)
        if "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        return result

    job_id = await work_queue.enqueue(
        "lint",
        {"slug": slug},
        deduplicate=True,
    )

    if not wait:
        return {
            "job_id": job_id,
            "status_url": f"/api/work-queue/{job_id}",
            "queued": True,
        }

    try:
        outcome = await work_queue.await_job(job_id, timeout=900)
    except TimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail=(
                f"lint timed out after 900s — poll "
                f"/api/work-queue/{job_id} for progress"
            ),
        ) from exc
    except KeyError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"work queue lost track of job {job_id}",
        ) from exc

    if outcome["status"] == "completed":
        result = outcome["result"]
        if isinstance(result, dict) and "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        return result if isinstance(result, dict) else {"ok": True, "result": result}

    raise HTTPException(
        status_code=500,
        detail=(outcome.get("error") or "lint failed").strip()[:500],
    )


@router.get("/{slug}/schema")
async def get_schema(request: Request, slug: str) -> dict:
    """Get the KB schema file."""
    vault = request.app.state.vault
    path = f"knowledge/{slug}/SCHEMA.md"
    if not vault.exists(path):
        raise HTTPException(status_code=404, detail=f"Schema not found for {slug}")
    doc = vault.read(path)
    return {"slug": slug, "content": doc.content, "metadata": doc.metadata}


@router.get("/{slug}/log")
async def get_log(request: Request, slug: str) -> dict:
    """Get the KB operation log."""
    vault = request.app.state.vault
    path = f"knowledge/{slug}/log.md"
    if not vault.exists(path):
        return {"slug": slug, "content": "", "entries": 0}
    doc = vault.read(path)
    entries = doc.content.count("## [")
    return {"slug": slug, "content": doc.content, "entries": entries}


@router.post("/{slug}/build")
async def full_build(request: Request, slug: str) -> dict:
    """Full pipeline: ingest + compile in one call."""
    kb = request.app.state.kb_service
    ingest_result = await kb.ingest(slug)
    if "error" in ingest_result:
        raise HTTPException(status_code=404, detail=ingest_result["error"])
    compile_result = await kb.compile_wiki(slug)
    return {
        "ingested": ingest_result.get("count", 0),
        "compiled": compile_result.get("count", 0),
        "articles": compile_result.get("articles", []),
    }


@router.post("/{slug}/reflect")
async def reflect(
    request: Request,
    slug: str,
    wait: bool = True,
) -> dict:
    """Run structural reflection on recent wiki changes.

    Phase 2 of the process split (2026-05-12): same async-job shape as
    compile / lint / synthesize / consolidate / research. ``?wait=true``
    (default) returns the resolved result inline; ``?wait=false``
    returns ``{job_id, status_url}`` for clients ready to poll.

    Reads compile state at the route layer to determine which
    articles were recently created (last 10) and passes them through
    the work-queue payload to ``_wq_reflect``. The worker calls
    ``kb_service.reflect(slug, articles_created=...)`` — same chain
    callers got pre-conversion.
    """


    kb_service = request.app.state.kb_service

    # Read compile state on the route layer. The state file is small
    # (per-KB JSON), so this is cheap and doesn't justify offloading
    # to the worker. Same semantic as pre-conversion.
    state = kb_service._read_compile_state(slug)  # noqa: SLF001
    compiled = list(state.get("compiled_articles", {}).keys())
    articles_created = compiled[-10:]

    work_queue = getattr(request.app.state, "work_queue", None)
    if work_queue is None:
        result = await kb_service.reflect(slug, articles_created=articles_created)
        if "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        return result

    job_id = await work_queue.enqueue(
        "reflect",
        {"slug": slug, "articles_created": articles_created},
        deduplicate=True,
    )
    if not wait:
        return {
            "job_id": job_id,
            "status_url": f"/api/work-queue/{job_id}",
            "queued": True,
        }

    try:
        outcome = await work_queue.await_job(job_id, timeout=900)
    except TimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail=f"reflect timed out after 900s — poll /api/work-queue/{job_id}",
        ) from exc
    except KeyError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"work queue lost track of job {job_id}",
        ) from exc

    if outcome["status"] == "completed":
        result = outcome["result"]
        if isinstance(result, dict) and "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        return result if isinstance(result, dict) else {"ok": True, "result": result}
    raise HTTPException(
        status_code=500,
        detail=(outcome.get("error") or "reflect failed").strip()[:500],
    )


@router.post("/{slug}/repair")
async def repair_wiki(
    request: Request,
    slug: str,
    wait: bool = True,
) -> dict:
    """Auto-fix wiki issues: delete orphans, duplicates, empty articles, clean history.

    Phase 2 of the process split (2026-05-12): routes through the
    shared work queue. ``?wait=true`` (default) returns the resolved
    result inline; ``?wait=false`` returns ``{job_id, status_url}``
    immediately. Same shape as the other six KB conversions.
    """


    work_queue = getattr(request.app.state, "work_queue", None)
    if work_queue is None:
        result = await request.app.state.kb_service.repair(slug)
        if "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        return result

    job_id = await work_queue.enqueue(
        "repair", {"slug": slug}, deduplicate=True,
    )
    if not wait:
        return {
            "job_id": job_id,
            "status_url": f"/api/work-queue/{job_id}",
            "queued": True,
        }

    try:
        outcome = await work_queue.await_job(job_id, timeout=300)
    except TimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail=f"repair timed out — poll /api/work-queue/{job_id}",
        ) from exc
    except KeyError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"work queue lost track of job {job_id}",
        ) from exc

    if outcome["status"] == "completed":
        result = outcome["result"]
        if isinstance(result, dict) and "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        return result if isinstance(result, dict) else {"ok": True, "result": result}
    raise HTTPException(
        status_code=500,
        detail=(outcome.get("error") or "repair failed").strip()[:500],
    )


async def _run_repair_citations_job(
    request: Request,
    *,
    slug: str | None,
    dry_run: bool,
    wait: bool,
) -> dict:
    """Shared helper for both repair-citations routes (all-KBs +
    single-KB). Phase 2 of the process split — same async-job shape
    as the prior 6 conversions, factored out because two routes
    share it.
    """


    work_queue = getattr(request.app.state, "work_queue", None)
    if work_queue is None:
        result = await request.app.state.kb_service.repair_citations(
            slug, dry_run=dry_run,
        )
        if isinstance(result, dict) and "error" in result and slug is not None:
            raise HTTPException(status_code=404, detail=result["error"])
        return result

    job_id = await work_queue.enqueue(
        "repair_citations",
        {"slug": slug, "dry_run": dry_run},
        deduplicate=True,
    )
    if not wait:
        return {
            "job_id": job_id,
            "status_url": f"/api/work-queue/{job_id}",
            "queued": True,
        }

    try:
        outcome = await work_queue.await_job(job_id, timeout=1800)
    except TimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail=f"repair_citations timed out — poll /api/work-queue/{job_id}",
        ) from exc
    except KeyError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"work queue lost track of job {job_id}",
        ) from exc

    if outcome["status"] == "completed":
        result = outcome["result"]
        if isinstance(result, dict) and "error" in result and slug is not None:
            raise HTTPException(status_code=404, detail=result["error"])
        return result if isinstance(result, dict) else {"ok": True, "result": result}
    raise HTTPException(
        status_code=500,
        detail=(outcome.get("error") or "repair_citations failed").strip()[:500],
    )


@router.post("/entity-pages/sweep")
async def entity_pages_sweep(
    request: Request,
    dry_run: bool = True,
    max_per_run: int | None = None,
) -> dict:
    """Create wiki stub pages for graph-known people/orgs with
    personal-source evidence (journal/memory/chat) and no existing
    article. Deterministic — no LLM. ``dry_run`` defaults True so the
    user previews candidates before any page is written. Strategy knobs
    in _meta/entity-pages/config/pages.yaml.
    """
    import asyncio

    svc = getattr(request.app.state, "entity_page_service", None)
    if svc is None:
        raise HTTPException(status_code=503, detail="Entity page service not available")
    return await asyncio.to_thread(
        svc.create_missing_pages,
        dry_run=dry_run, max_per_run=max_per_run, caller="api",
    )


@router.post("/repair-citations")
async def repair_citations_all(
    request: Request,
    dry_run: bool = False,
    wait: bool = True,
) -> dict:
    """Backfill numberified `[N]` references on wiki articles that still have
    raw `[Source: filename]` markers across every KB. Idempotent.

    Phase 2 of the process split (2026-05-12): routes through the
    shared work queue. ``?wait=true`` (default) returns the resolved
    result inline; ``?wait=false`` returns ``{job_id, status_url}``.
    Use ``?dry_run=true`` to preview candidate articles without
    mutating the vault.
    """

    return await _run_repair_citations_job(
        request, slug=None, dry_run=dry_run, wait=wait,
    )


@router.post("/{slug}/repair-citations")
async def repair_citations_one(
    request: Request,
    slug: str,
    dry_run: bool = False,
    wait: bool = True,
) -> dict:
    """Backfill numberified `[N]` references for a single KB's wiki articles.

    Phase 2 of the process split (2026-05-12): same async-job shape
    as the all-KBs variant. Use ``?dry_run=true`` to preview.
    """

    return await _run_repair_citations_job(
        request, slug=slug, dry_run=dry_run, wait=wait,
    )


async def _run_repair_classifications_job(
    request: Request,
    *,
    slug: str | None,
    dry_run: bool,
    use_llm: bool,
    limit: int | None,
    wait: bool,
) -> dict:
    """Shared helper for both repair-classifications routes. Same
    pattern as ``_run_repair_citations_job`` — Phase 2 async-job
    shape.
    """


    work_queue = getattr(request.app.state, "work_queue", None)
    if work_queue is None:
        result = await request.app.state.kb_service.repair_classifications(
            slug, dry_run=dry_run, use_llm=use_llm, limit=limit,
        )
        if isinstance(result, dict) and "error" in result and slug is not None:
            raise HTTPException(status_code=404, detail=result["error"])
        return result

    job_id = await work_queue.enqueue(
        "repair_classifications",
        {
            "slug": slug,
            "dry_run": dry_run,
            "use_llm": use_llm,
            "limit": limit,
        },
        deduplicate=True,
    )
    if not wait:
        return {
            "job_id": job_id,
            "status_url": f"/api/work-queue/{job_id}",
            "queued": True,
        }

    try:
        outcome = await work_queue.await_job(job_id, timeout=1800)
    except TimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail=f"repair_classifications timed out — poll /api/work-queue/{job_id}",
        ) from exc
    except KeyError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"work queue lost track of job {job_id}",
        ) from exc

    if outcome["status"] == "completed":
        result = outcome["result"]
        if isinstance(result, dict) and "error" in result and slug is not None:
            raise HTTPException(status_code=404, detail=result["error"])
        return result if isinstance(result, dict) else {"ok": True, "result": result}
    raise HTTPException(
        status_code=500,
        detail=(outcome.get("error") or "repair_classifications failed").strip()[:500],
    )


@router.post("/repair-classifications")
async def repair_classifications_all(
    request: Request,
    dry_run: bool = True,
    use_llm: bool = True,
    limit: int | None = None,
    wait: bool = True,
) -> dict:
    """Walk every KB's wiki and repair classification bugs across 6 classes:
    empty/L1-only/mismatched taxonomy_path, person-default in entities/ for
    non-personal-name titles (LLM reclassify, capable tier), subdir/etype
    mismatch (flagged), junk titles (email, sentence-fragment — flagged).

    Phase 2 of the process split (2026-05-12): routes through the
    shared work queue. ``?wait=true`` (default) returns the resolved
    result inline; ``?wait=false`` returns ``{job_id, status_url}``.

    Idempotent. Defaults to ``dry_run=true`` so the user always previews first.
    Pass ``?dry_run=false`` to apply through ``update_article``
    (contract-gated, auto-versioned). ``?use_llm=false`` skips LLM
    reclassification (fast deterministic pass only). ``?limit=N``
    caps LLM-requiring articles per run for incremental sweeps.
    """

    return await _run_repair_classifications_job(
        request,
        slug=None,
        dry_run=dry_run,
        use_llm=use_llm,
        limit=limit,
        wait=wait,
    )


@router.post("/{slug}/repair-classifications")
async def repair_classifications_one(
    request: Request,
    slug: str,
    dry_run: bool = True,
    use_llm: bool = True,
    limit: int | None = None,
    wait: bool = True,
) -> dict:
    """Repair classification bugs for one KB's wiki articles. See
    `/api/kb/repair-classifications` for the bug-class catalog and parameters.
    """

    return await _run_repair_classifications_job(
        request,
        slug=slug,
        dry_run=dry_run,
        use_llm=use_llm,
        limit=limit,
        wait=wait,
    )


@router.post("/repair-library-paths")
async def repair_library_paths_all(
    request: Request,
    dry_run: bool = True,
) -> dict:
    """Walk every KB's wiki/sources/ and repair phantom or non-canonical
    ``library_path`` frontmatter — Problem C from the 2026-04-27 wiki
    classification overhaul.

    Frontmatter that points at a non-existent path (e.g. legacy type-date
    layout `../../library/article/2026-04/foo.pdf`) is rewritten to
    vault-relative absolute form pointing at the actual on-disk file
    (e.g. `library/sources/articles/news/foo.pdf`). Resolution by filename
    lookup against the live library/ tree; first occurrence wins on
    collisions.

    Idempotent — re-running on already-canonical frontmatter is a no-op.
    Defaults to dry_run=true; pass `?dry_run=false` to apply through
    `update_article` (contract-gated, auto-versioned).
    """
    return await request.app.state.kb_service.repair_library_paths(
        None, dry_run=dry_run,
    )


@router.post("/{slug}/repair-library-paths")
async def repair_library_paths_one(
    request: Request,
    slug: str,
    dry_run: bool = True,
) -> dict:
    """Repair phantom library_path frontmatter for one KB's wiki/sources/.
    See `/api/kb/repair-library-paths` for full description.
    """
    result = await request.app.state.kb_service.repair_library_paths(
        slug, dry_run=dry_run,
    )
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.post("/repair-digest-titles")
async def repair_digest_titles_all(
    request: Request,
    dry_run: bool = True,
) -> dict:
    """Recover REAL headlines for digest wiki pages across every KB.

    Ingest before 2026-07-07 titled digests ``"Digest: <url-slug>.md"`` — a
    filename that's unsearchable + unrecognizable. This walks every digest
    page with a placeholder title, reads the real headline from its library
    source file, and rewrites the wiki ``title``. The 2026-07-07 ingest fix
    stops NEW captures inheriting the bad title; this is the re-runnable
    backfill for older pages. Idempotent. Defaults to dry_run=true; pass
    ``?dry_run=false`` to apply through ``update_article`` (contract-gated,
    auto-versioned).
    """
    return await request.app.state.kb_service.repair_digest_titles(
        None, dry_run=dry_run,
    )


@router.post("/{slug}/repair-digest-titles")
async def repair_digest_titles_one(
    request: Request,
    slug: str,
    dry_run: bool = True,
) -> dict:
    """Recover real digest headlines for one KB.
    See ``/api/kb/repair-digest-titles`` for the full description.
    """
    result = await request.app.state.kb_service.repair_digest_titles(
        slug, dry_run=dry_run,
    )
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.post("/migrate-wiki-articles")
async def migrate_wiki_articles_all(
    request: Request,
    dry_run: bool = True,
) -> dict:
    """Walk every KB's wiki and move articles to ``wiki/{taxonomy_path}/{title}.md``
    based on frontmatter — the scope-2 structure refactor from the
    2026-04-27 wiki classification overhaul.

    Run AFTER ``repair-classifications --apply`` (taxonomy_path correct),
    ``library/reorganize --execute`` (library files match), and
    ``repair-library-paths --apply`` (wiki source pages point at correct
    library locations).

    Skips synthesis/, decisions/, projects/{slug}/ deliberate flat-exception
    subdirs. Backlinks (``[[Title]]``) are unaffected — filenames stay
    title-based regardless of folder location. Idempotent.
    """
    return await request.app.state.kb_service.migrate_wiki_articles(
        None, dry_run=dry_run,
    )


@router.post("/{slug}/migrate-wiki-articles")
async def migrate_wiki_articles_one(
    request: Request,
    slug: str,
    dry_run: bool = True,
) -> dict:
    """Migrate one KB's wiki articles to the taxonomy-driven layout. See
    `/api/kb/migrate-wiki-articles` for full description.
    """
    result = await request.app.state.kb_service.migrate_wiki_articles(
        slug, dry_run=dry_run,
    )
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


async def _run_migrate_in_background(
    registry,
    job,
    kb_service,
    *,
    slug: str | None,
    use_llm: bool,
    limit: int | None,
) -> None:
    """Background worker for ``migrate_to_taxonomy --apply``. Drives the
    progress handle, marks terminal state on completion. Failures are
    captured into the job's ``error`` field — they never propagate
    (asyncio.create_task swallows uncaught exceptions silently
    otherwise)."""
    handle = registry.handle(job.job_id)
    handle.mark_running()
    try:
        result = await kb_service.migrate_to_taxonomy(
            slug,
            dry_run=False,
            use_llm=use_llm,
            limit=limit,
            progress=handle,
        )
        if result.get("cancelled"):
            handle.mark_cancelled(result)
        elif "error" in result:
            handle.mark_failed(result["error"], result)
        else:
            handle.mark_completed(result)
    except Exception as exc:  # noqa: BLE001
        log.exception("migrate_to_taxonomy background job failed: %s", exc)
        handle.mark_failed(str(exc))


@router.post("/migrate-to-taxonomy")
async def migrate_to_taxonomy_all(
    request: Request,
    dry_run: bool = True,
    use_llm: bool = True,
    limit: int | None = None,
) -> dict:
    """Single-command orchestrator for the full scope-2 taxonomy migration.

    Runs all four phases sequentially and returns a combined report:
      1. ``repair-classifications`` (Problems A + B)
      2. ``library/reorganize`` (library file moves)
      3. ``repair-library-paths`` (Problem C)
      4. ``migrate-wiki-articles`` (wiki physical moves)

    Idempotent — re-running is safe. Defaults to dry_run=true so the
    user always previews first. Pass `?dry_run=false` to apply.

    **Apply mode runs as a background job.** When ``dry_run=false`` this
    route returns ``{job_id, progress_url}`` in <100ms and runs the full
    migration in a background asyncio task — the server stays responsive
    throughout. Poll ``GET /api/jobs/{job_id}`` for progress / result.
    Cancel with ``DELETE /api/jobs/{job_id}``. Dry-run mode stays
    synchronous because the preview is fast and the caller wants the
    plan in the response.
    """
    if dry_run:
        return await request.app.state.kb_service.migrate_to_taxonomy(
            None, dry_run=True, use_llm=use_llm, limit=limit,
        )
    import asyncio
    registry = request.app.state.job_registry
    job = await registry.create(
        kind="kb_migrate_to_taxonomy",
        details={"slug": None, "use_llm": use_llm, "limit": limit},
    )
    asyncio.create_task(_run_migrate_in_background(
        registry, job, request.app.state.kb_service,
        slug=None, use_llm=use_llm, limit=limit,
    ))
    return {
        "job_id": job.job_id,
        "kind": job.kind,
        "state": job.state,
        "progress_url": f"/api/jobs/{job.job_id}",
    }


@router.post("/{slug}/migrate-to-taxonomy")
async def migrate_to_taxonomy_one(
    request: Request,
    slug: str,
    dry_run: bool = True,
    use_llm: bool = True,
    limit: int | None = None,
) -> dict:
    """Run the full scope-2 taxonomy migration for one KB. See
    `/api/kb/migrate-to-taxonomy` for full description.

    **Apply mode runs as a background job** — same shape as the all-KBs
    endpoint. ``dry_run=true`` (default) returns the synchronous preview;
    ``dry_run=false`` returns ``{job_id, progress_url}`` in <100ms and
    runs the migration in a background task.
    """
    if dry_run:
        result = await request.app.state.kb_service.migrate_to_taxonomy(
            slug, dry_run=True, use_llm=use_llm, limit=limit,
        )
        if "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        return result
    import asyncio
    # Reject unknown KB up-front so the caller gets a 404 instead of a
    # job that fails on the first phase. Cheap check — list_kbs() is
    # in-memory.
    known_slugs = {kb["slug"] for kb in request.app.state.kb_service.list_kbs()}
    if slug not in known_slugs:
        raise HTTPException(status_code=404, detail=f"KB not found: {slug}")
    registry = request.app.state.job_registry
    job = await registry.create(
        kind="kb_migrate_to_taxonomy",
        details={"slug": slug, "use_llm": use_llm, "limit": limit},
    )
    asyncio.create_task(_run_migrate_in_background(
        registry, job, request.app.state.kb_service,
        slug=slug, use_llm=use_llm, limit=limit,
    ))
    return {
        "job_id": job.job_id,
        "kind": job.kind,
        "state": job.state,
        "progress_url": f"/api/jobs/{job.job_id}",
    }


@router.post("/{slug}/sync-projects")
async def sync_projects(request: Request, slug: str) -> dict:
    """Sync vault projects into this KB's wiki."""
    result = await request.app.state.kb_service.sync_projects_to_wiki(slug)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.get("/{slug}/library/layout")
async def get_library_layout(request: Request, slug: str) -> dict:
    """Return the current library_layout for a KB (flat | type-date | thematic)."""
    svc = request.app.state.kb_service
    from pathlib import Path as _P  # noqa: F401 — defensive, not strictly needed
    if not svc._reader.exists(f"knowledge/{slug}/SCHEMA.md"):
        raise HTTPException(status_code=404, detail=f"KB {slug} not found")
    return {"slug": slug, "layout": svc._kb_library_layout(slug)}


@router.put("/{slug}/library/layout")
async def set_library_layout_route(request: Request, slug: str, body: LibraryLayoutRequest) -> dict:
    """Change a KB's library_layout. Does NOT move existing files —
    call POST /library/reorganize to rearrange the library to match."""
    result = await run_sync_service(request.app.state.kb_service.set_library_layout, slug, body.layout)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.post("/{slug}/library/reorganize")
async def reorganize_library_route(
    request: Request, slug: str, body: ReorganizeLibraryRequest | None = None,
) -> dict:
    """Reorganize library/ to match the KB's current layout.

    Defaults to dry_run=True — returns the proposed moves without
    touching disk. POST with {"dry_run": false} to execute.
    """
    dry_run = True if body is None else bool(body.dry_run)
    result = await request.app.state.kb_service.reorganize_library(slug, dry_run=dry_run)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.post("/{slug}/consolidate")
async def consolidate(
    request: Request,
    slug: str,
    min_updates: int = 3,
    wait: bool = True,
) -> dict:
    """Consolidate append-only articles into coherent single articles.

    Phase 2 of the process split (2026-05-12): same async-job shape
    as ``compile`` / ``lint`` / ``synthesize``. ``?wait=true`` default
    returns the resolved result inline; ``?wait=false`` returns
    ``{job_id, status_url}`` immediately.

    ``min_updates`` (default 3) is the minimum number of
    ``## Updated from compile`` markers an article needs before
    consolidation triggers. Forwarded through the worker payload so
    the chained value reaches ``consolidate_articles``.
    """


    work_queue = getattr(request.app.state, "work_queue", None)
    if work_queue is None:
        result = await request.app.state.kb_service.consolidate_articles(
            slug, min_updates=min_updates,
        )
        if "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        return result

    job_id = await work_queue.enqueue(
        "consolidate",
        {"slug": slug, "min_updates": min_updates},
        deduplicate=True,
    )
    if not wait:
        return {
            "job_id": job_id,
            "status_url": f"/api/work-queue/{job_id}",
            "queued": True,
        }

    try:
        outcome = await work_queue.await_job(job_id, timeout=900)
    except TimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail=f"consolidate timed out after 900s — poll /api/work-queue/{job_id}",
        ) from exc
    except KeyError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"work queue lost track of job {job_id}",
        ) from exc

    if outcome["status"] == "completed":
        result = outcome["result"]
        if isinstance(result, dict) and "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        return result if isinstance(result, dict) else {"ok": True, "result": result}
    raise HTTPException(
        status_code=500,
        detail=(outcome.get("error") or "consolidate failed").strip()[:500],
    )


@router.post("/{slug}/evolve-schema")
async def evolve_schema(request: Request, slug: str) -> dict:
    """Analyze KB patterns and propose SCHEMA.md updates."""
    result = await request.app.state.kb_service.evolve_schema(slug)
    if "error" in result and "not found" in str(result.get("error", "")):
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.post("/{slug}/job")
async def run_wiki_job(
    request: Request, slug: str,
    skip_lint: bool = False, skip_reflect: bool = False,
    force_end_of_queue_passes: bool = False,
) -> dict:
    """Full wiki pipeline: snapshot → ingest → compile → reflect → lint.

    The complete wiki processing cycle. Safe to run anytime — snapshots first.

    Throughput contract (2026-04-28): when ``ingest`` yields 0 new files,
    the LLM-heavy end-of-queue passes (compile, lint, etc.) are skipped
    to keep agent dispatches fast. Callers needing a forced full pass —
    e.g. UI "Compile now" button on /wiki, or an explicit user request to
    re-process existing sources — pass ``force_end_of_queue_passes=true``.
    """
    result = await request.app.state.kb_service.run_wiki_job(
        slug,
        skip_lint=skip_lint,
        skip_reflect=skip_reflect,
        force_end_of_queue_passes=force_end_of_queue_passes,
    )
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.post("/job/all")
async def run_all_wiki_jobs(
    request: Request, skip_lint: bool = False, skip_reflect: bool = False,
    force_end_of_queue_passes: bool = False,
) -> dict:
    """Run the full wiki pipeline across ALL knowledge bases."""
    kb = request.app.state.kb_service
    kbs = kb.list_kbs()
    results = []
    for kb_info in kbs:
        result = await kb.run_wiki_job(
            kb_info["slug"],
            skip_lint=skip_lint,
            skip_reflect=skip_reflect,
            force_end_of_queue_passes=force_end_of_queue_passes,
        )
        results.append(result)
    total_ingested = sum(r.get("ingested", 0) for r in results)
    total_compiled = sum(r.get("compiled", 0) for r in results)
    total_issues = sum(r.get("issues", 0) for r in results)
    return {
        "kbs_processed": len(results),
        "total_ingested": total_ingested,
        "total_compiled": total_compiled,
        "total_issues": total_issues,
        "details": results,
    }


@router.post("/{slug}/snapshot")
async def snapshot(request: Request, slug: str, reason: str = "manual") -> dict:
    """Create a timestamped archive of the wiki before destructive operations."""
    result = await run_sync_service(request.app.state.kb_service.snapshot, slug, reason=reason)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.get("/{slug}/snapshots")
async def list_snapshots(request: Request, slug: str) -> list[dict]:
    """List available wiki snapshots."""
    return request.app.state.kb_service.list_snapshots(slug)


@router.post("/{slug}/restore/{archive_id}")
async def restore_snapshot(request: Request, slug: str, archive_id: str) -> dict:
    """Restore wiki from a previous snapshot. Auto-snapshots current state first."""
    result = await run_sync_service(request.app.state.kb_service.restore_snapshot, slug, archive_id)
    invalidate_article_cache()
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


class ProjectWikiRequest(BaseModel):
    project_slug: str
    project_title: str


# The boot-time auto-sync in main.py is what actually drives this: for every
# project × linked_kb it creates the namespace when absent and refills it when
# the overview still holds the TODO placeholders. This route is the manual/debug
# entry to the same code path, so a button would be actively harmful — a page
# created here is rewritten by the next restart.
@router.post("/{slug}/project")  # ui-exempt:background — driven by the boot auto-sync, not a user
async def create_project_wiki(request: Request, slug: str, body: ProjectWikiRequest) -> dict:
    """Create a project namespace within a KB wiki.

    Populates from the real project record. Without ``project_data`` the
    generator writes ``[TODO: project description]`` / ``[TODO: link to goals]``
    placeholders — this route omitted it, so every manual call produced a page
    of TODOs even when the project existed with a description, goals, agents and
    milestones already recorded. The boot auto-sync has always passed it; the
    route is now consistent with the caller it duplicates.
    """
    detail = None
    try:
        detail = await run_sync_service(
            request.app.state.project_service.get_project_detail, body.project_slug,
        )
    except Exception:
        # A namespace for a project that isn't in the Projects module is still a
        # legitimate request — it just falls back to placeholders, as before.
        log.debug("No project record for %s; creating a placeholder wiki namespace",
                  body.project_slug, exc_info=True)

    path = await run_sync_service(
        request.app.state.kb_service.create_project_wiki,
        slug, body.project_slug, body.project_title, project_data=detail,
    )
    return {"path": path, "project_slug": body.project_slug, "populated": detail is not None}



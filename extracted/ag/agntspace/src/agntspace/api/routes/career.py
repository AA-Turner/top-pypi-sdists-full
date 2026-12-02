"""Career API — Phase 1: facts CRUD.

Surfaces the ``CareerService`` over HTTP. The UI's FactsPage drives every
mutating call through ``PUT /api/career/facts/{category}``; reads come
through ``GET /api/career/facts`` (list) and ``GET /api/career/facts/{category}``
(full body).

Phase 2+ will add listings + applications + CV generation routes to this
same router. Phase 1 deliberately keeps the surface small.

Activity middleware classifications live in
[api/activity_middleware.py](../activity_middleware.py). Per Rule 19 the
mutating PUT route ships with a workflow test from day one
(``tests/e2e/workflows/test_career_facts_workflow.py``).
"""
from __future__ import annotations

import asyncio
import logging
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, HTTPException, Request, UploadFile
from pydantic import BaseModel, Field

# The deterministic listing-identity heuristics live in ``career/jd_extract``
# (moved 2026-08-16) so the scrape route, the fast-save route and the
# ``import_career_listing`` agent tool share ONE derivation (Rule 25 shared-
# path corollary). Kept under their old private names for callers + tests
# that import them from this module.
from agntspace.career.jd_extract import (
    derive_company_from_url as _derive_company_from_url,
)
from agntspace.career.jd_extract import (
    derive_role_from_title as _derive_role_from_title,
)
from agntspace.infra.sync_offload import run_sync_service

log = logging.getLogger(__name__)

router = APIRouter(prefix="/career", tags=["career"])


def _service(request: Request):
    svc = getattr(request.app.state, "career", None)
    if svc is None:
        raise HTTPException(
            status_code=503,
            detail={
                "error": "career_service_not_wired",
                "message": (
                    "CareerService is not attached to the running app. "
                    "This is a server-config issue, not a user error."
                ),
            },
        )
    return svc


# ────────────────────────────────────────────────────────────────────
# Request models
# ────────────────────────────────────────────────────────────────────
# ────────────────────────────────────────────────────────────────────
# Legacy facts files — status + preview for the one-time import
# ────────────────────────────────────────────────────────────────────
#
# Facts are per-item files (``/api/career/items``) — consolidated 2026-08-16.
# The six-file model these two routes look at is retired: nothing scaffolds
# it, nothing edits it (``PUT /facts/{category}`` is gone), and the engines
# read it only as a last resort for a vault that wrote into it before the
# consolidation and has not imported yet. These routes exist so the Facts
# page can SHOW such a vault its old files and offer the import.


@router.get("/facts")
async def list_legacy_facts(request: Request) -> dict[str, Any]:
    """Status of legacy facts files still on disk (normally none).

    Each row: ``category``, ``path``, ``size_bytes``, ``last_updated``,
    ``has_user_content`` (not a pristine template), ``migrated_at`` (set
    once imported into items), ``is_empty`` (template heuristic).
    ``pending_import`` counts files with user content not yet imported —
    the number the Facts page's import banner shows.
    """
    svc = _service(request)
    rows = svc.legacy_facts_status()
    items = [
        {
            "category": fm.category,
            "path": fm.path,
            "exists": fm.exists,
            "size_bytes": fm.size_bytes,
            "last_updated": fm.last_updated,
            "is_empty": fm.is_empty,
            "has_user_content": fm.has_user_content,
            "migrated_at": fm.migrated_at,
        }
        for fm in rows
    ]
    return {
        "items": items,
        "total": len(items),
        # arch:bounded-by-domain — FACT_CATEGORIES is a closed enum of 6;
        # the list is exhaustive by construction, never paginated.
        "has_more": False,
        "pending_import": sum(1 for r in items if r["has_user_content"] and not r["migrated_at"]),
    }


@router.get("/facts/{category}")
async def get_legacy_fact(category: str, request: Request) -> dict[str, Any]:
    """Full body + frontmatter of one legacy facts file — the import
    preview. 404 on an unknown category (path-injection guard) or when the
    file is not on disk."""
    svc = _service(request)
    try:
        return await run_sync_service(svc.get_fact, category)
    except KeyError as exc:
        raise HTTPException(
            status_code=404,
            detail={"error": "unknown_career_fact_category", "message": str(exc)},
        ) from exc
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail={"error": "career_fact_not_found",
                    "message": f"No legacy facts file for {category!r} — nothing to import."},
        ) from exc


# ════════════════════════════════════════════════════════════════════
# Phase 2 — Listings (job announcements) routes
# ════════════════════════════════════════════════════════════════════


class ListingCreateRequest(BaseModel):
    """Body for POST /api/career/listings.

    company + role are required. Everything else is optional — paste-JD-text
    workflow fills `raw_jd_text`; URL-paste flow fills `url` + uses the
    extracted page title for `role`. Phase 2.5 will add URL fetch + parse;
    for now the user fills fields manually.
    """
    company: str = Field(..., min_length=1)
    role: str = Field(..., min_length=1)
    url: str = ""
    raw_jd_text: str = ""
    status: str = "saved"
    source: str = "manual"  # manual | linkedin | indeed | direct | referral | screenshot
    location: str = ""
    salary_range: str = ""
    deadline: str = ""
    tech_stack: list[str] | str | None = None
    recruiter: str = ""
    posted_at: str = ""


class ListingPatchRequest(BaseModel):
    """Body for PATCH /api/career/listings/{slug}.

    Subset of LISTING_FRONTMATTER_FIELDS — status MUST go through the
    dedicated /status route so the timeline log stays append-only.
    All fields optional; the route patches whatever is present.
    """
    company: str | None = None
    role: str | None = None
    url: str | None = None
    source: str | None = None
    location: str | None = None
    salary_range: str | None = None
    deadline: str | None = None
    tech_stack: list[str] | str | None = None
    recruiter: str | None = None
    posted_at: str | None = None
    # `notes` is deliberately NOT patchable here — notes are dated entries
    # with their own add/delete routes, and a second write path is how
    # substrates drift apart (the service rejects the key too).


class ListingNoteRequest(BaseModel):
    """Body for POST /api/career/listings/{slug}/notes."""
    text: str


class ListingStatusRequest(BaseModel):
    """Body for PATCH /api/career/listings/{slug}/status."""
    new_status: str = Field(..., min_length=1)
    note: str = ""


# ── Read routes ────────────────────────────────────────────────────


@router.get("/listings")
async def list_listings(
    request: Request,
    status: str | None = None,
    verdict: str | None = None,
    screened: bool | None = None,
    limit: int = 100,
    offset: int = 0,
) -> dict[str, Any]:
    """List job listings. Rule 20 shape: {items, total, has_more}.

    Query params:
        status: optional filter (saved | applied | interviewing | offer |
            rejected | declined | withdrawn). 400 on unknown status.
        verdict: optional screening filter (strong | possible | weak) on
            the EFFECTIVE verdict — the user's override wins. 400 on unknown.
        screened: true = only screened listings, false = only unscreened.
        limit: max items per page. Clamped server-side to [1, 500].
        offset: pagination offset.
    """
    svc = _service(request)
    try:
        return svc.list_listings(
            status=status, verdict=verdict, screened=screened, limit=limit, offset=offset,
        )
    except KeyError as exc:
        # `unknown_listing_status` is the pre-2026-08-16 contract for a bad
        # status (pinned by tests + the UI); the verdict filter gets its own.
        code = "unknown_listing_status" if "listing status" in str(exc) else "unknown_listing_filter"
        raise HTTPException(
            status_code=400,
            detail={"error": code, "message": str(exc)},
        ) from exc


@router.get("/listings/{slug}")
async def get_listing(slug: str, request: Request) -> dict[str, Any]:
    """Return full body + parsed frontmatter for one listing.

    404 on unknown slug shape (path-injection guard) OR on missing file.
    """
    svc = _service(request)
    try:
        return svc.get_listing(slug)
    except KeyError as exc:
        raise HTTPException(
            status_code=404,
            detail={"error": "invalid_listing_slug", "message": str(exc)},
        ) from exc
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail={
                "error": "listing_not_found",
                "slug": slug,
                "message": str(exc),
            },
        ) from exc


# ── Write routes ───────────────────────────────────────────────────


@router.post("/listings")
async def create_listing(
    payload: ListingCreateRequest, request: Request
) -> dict[str, Any]:
    """Create a new job listing. Returns slug + path for UI navigation.

    400 on invalid status / missing company / missing role.
    """
    svc = _service(request)
    try:
        return await run_sync_service(svc.create_listing, 
            company=payload.company,
            role=payload.role,
            url=payload.url,
            raw_jd_text=payload.raw_jd_text,
            status=payload.status,
            source=payload.source,
            location=payload.location,
            salary_range=payload.salary_range,
            deadline=payload.deadline,
            tech_stack=payload.tech_stack,
            recruiter=payload.recruiter,
            posted_at=payload.posted_at,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_listing_input", "message": str(exc)},
        ) from exc


@router.post("/listings/{slug}/notes")
async def add_listing_note(
    slug: str, payload: ListingNoteRequest, request: Request
) -> dict[str, Any]:
    """Add a dated note entry to the listing (owner request 2026-08-21).

    Notes are the user's own annotations — a LIST of ``{at, text}``
    entries in frontmatter, the ``at`` timestamp doubling as the delete
    id. 400 on empty text; 404 on unknown slug.
    """
    svc = _service(request)
    try:
        return await run_sync_service(svc.add_listing_note, slug, payload.text)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={
            "error": "empty_note", "message": str(exc),
        }) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail={
            "error": "unknown_listing", "message": str(exc),
        }) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail={
            "error": "unknown_listing", "message": f"No listing {slug!r}.",
        }) from exc


@router.delete("/listings/{slug}/notes/{note_at:path}")
async def delete_listing_note(
    slug: str, note_at: str, request: Request
) -> dict[str, Any]:
    """Remove ONE note entry by its ``at`` id.

    ``:path`` because the id is an ISO timestamp — colons survive, and an
    encoded one decodes before matching. 404 names the surviving ids so
    the caller can see what exists (Rule 26: an error you can act on).
    """
    svc = _service(request)
    try:
        return await run_sync_service(svc.delete_listing_note, slug, note_at)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail={
            "error": "unknown_note", "message": str(exc),
        }) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail={
            "error": "unknown_listing", "message": f"No listing {slug!r}.",
        }) from exc


@router.patch("/listings/{slug}/status")
async def update_listing_status(
    slug: str, payload: ListingStatusRequest, request: Request
) -> dict[str, Any]:
    """Move a listing through the pipeline.

    Body: ``{new_status, note?}``. Appends to the status_history timeline
    so every transition is preserved for audit. Same-status transitions
    are no-ops with ``changed: false`` so accidental re-clicks don't
    pollute the timeline.

    400 on unknown status. 404 on unknown slug.
    """
    svc = _service(request)
    try:
        return await run_sync_service(svc.update_listing_status, slug, payload.new_status, payload.note)
    except KeyError as exc:
        # Two cases collapse here: invalid slug shape OR invalid status.
        # The error message distinguishes them; route returns 400 either
        # way since both are user-supplied input violations.
        msg = str(exc)
        if "slug" in msg.lower():
            raise HTTPException(
                status_code=404,
                detail={"error": "invalid_listing_slug", "message": msg},
            ) from exc
        raise HTTPException(
            status_code=400,
            detail={"error": "unknown_listing_status", "message": msg},
        ) from exc
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail={
                "error": "listing_not_found",
                "slug": slug,
                "message": str(exc),
            },
        ) from exc


@router.patch("/listings/{slug}")
async def update_listing(
    slug: str, payload: ListingPatchRequest, request: Request
) -> dict[str, Any]:
    """Patch listing frontmatter fields. Status uses /status route.

    Only fields present in the body (non-None) are patched — undefined
    fields are preserved. 400 on unknown field keys (shouldn't reach the
    service since Pydantic validates the body shape, but the service has
    its own defence). 404 on unknown slug.
    """
    svc = _service(request)
    # Filter to only fields the user set — Pydantic returns None for
    # absent fields, but we don't want to overwrite frontmatter with None.
    fields = {
        k: v
        for k, v in payload.model_dump(exclude_unset=True).items()
        if v is not None
    }
    if not fields:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "no_fields_to_patch",
                "message": "PATCH body must include at least one non-null field.",
            },
        )
    try:
        return await run_sync_service(svc.update_listing, slug, **fields)
    except KeyError as exc:
        msg = str(exc)
        if "slug" in msg.lower():
            raise HTTPException(
                status_code=404,
                detail={"error": "invalid_listing_slug", "message": msg},
            ) from exc
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_listing_field", "message": msg},
        ) from exc
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail={
                "error": "listing_not_found",
                "slug": slug,
                "message": str(exc),
            },
        ) from exc


@router.delete("/listings/{slug}")
async def delete_listing(slug: str, request: Request) -> dict[str, Any]:
    """Idempotent delete. Returns ``{deleted, slug}`` where ``deleted``
    is False if the file was already gone (Rule 18 phantom-cleanup shape)."""
    svc = _service(request)
    try:
        return await run_sync_service(svc.delete_listing, slug)
    except KeyError as exc:
        raise HTTPException(
            status_code=404,
            detail={"error": "invalid_listing_slug", "message": str(exc)},
        ) from exc


# ── URL → listing import (Phase 2.5) ─────────────────────────────────────


class ListingFromUrlRequest(BaseModel):
    """Body for ``POST /api/career/listings/from-url``.

    Two modes:

    1. ``raw_jd_text`` empty: server-side anonymous fetch via ``extract_job_from_url``.
       Works for public job posts but fails on auth-walled / iframe-CSR boards
       (LinkedIn, Workday, Matrareach-style EU boards like cv.unikresurs.se).
    2. ``raw_jd_text`` non-empty: skip the fetch, hand the text straight to the
       LLM extractor. This is the path the Chrome extension uses — it captures
       the JD body from the user's authenticated DOM and ships it as plain text.

    ``force_draft=true`` saves a partial draft listing using URL hostname as a
    company fallback when the LLM can't extract enough fields. Lets the user
    fill in the blanks manually instead of refusing entirely.
    """

    url: str = Field(..., min_length=1, description="The JD URL to fetch.")
    status: str = Field("saved", description="Initial pipeline status.")
    raw_jd_text: str = Field(
        "", description="JD body captured client-side; skips server fetch when set."
    )
    force_draft: bool = Field(
        False,
        description="Save a partial draft even when company/role extraction is thin.",
    )


@router.post("/listings/from-url")
async def create_listing_from_url(
    payload: ListingFromUrlRequest, request: Request,
) -> dict[str, Any]:
    """Fetch ``payload.url`` + LLM-extract a structured JD + create a listing.

    Phase 2.5 — the user-facing surface for the "I have a JD URL, save it"
    workflow. Backend chain:

    1. ``fetch_url_text`` — URL safety gate + 30s timeout + 4 MB cap +
       content-type check. Failures return empty text; route raises 502.
    2. ``extract_job_via_llm`` — capable-tier LLM extraction into a
       structured ``ExtractedJob``. JSON-output, anti-fabrication rules
       baked into the prompt.
    3. ``CareerService.create_listing`` — writes the listing markdown +
       seeds status_history.

    Returns the same shape as ``POST /api/career/listings`` so the UI
    can navigate directly to the created listing.

    HTTP codes:
    - 200: listing created. Body includes ``slug``, ``path``, ``status``,
      ``created_at``, ``extracted`` (the structured fields populated by
      the LLM — UI can render a preview of what was extracted).
    - 422 (Pydantic): ``url`` missing or empty.
    - 502: URL safety reject / unreachable / oversized / wrong content
      type / empty text after HTML strip.
    - 503: extraction insufficient (company OR role missing from LLM
      output). Returns a structured detail so the UI can offer the user
      a chance to paste the JD body manually instead.
    - 503: career service / agent / skill loader not wired.
    """
    svc = _service(request)
    agent = getattr(request.app.state, "agent", None)
    if agent is None:
        raise HTTPException(
            status_code=503,
            detail={"error": "agent_unavailable",
                    "message": "Agent service is not wired."},
        )
    skill_loader = getattr(request.app.state, "skills", None)

    try:
        from agntspace.career.jd_extract import (
            extract_job_from_url,
            extract_job_via_llm,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail={"error": "jd_extract_unavailable",
                    "message": f"JD extractor unavailable: {exc}"},
        ) from exc

    url = payload.url.strip()
    if not url:
        raise HTTPException(
            status_code=422,
            detail={"error": "empty_url", "message": "url is required"},
        )

    # ── Pick extraction path ────────────────────────────────────────────
    # When the client (Chrome extension) supplied raw_jd_text from the
    # user's authenticated DOM, skip the server-side fetch entirely —
    # most job boards block anonymous fetches anyway, and the user's
    # browser already has the rendered JD body.
    raw_jd_text = (payload.raw_jd_text or "").strip()
    if raw_jd_text:
        try:
            job = await extract_job_via_llm(
                raw_jd_text,
                source_url=url,
                agent=agent,
                skill_loader=skill_loader,
            )
        except Exception as exc:
            from agntspace.llm.base import log_llm_failure

            log_llm_failure(
                log,
                "create_listing_from_url: LLM extraction crashed (raw_jd_text=%d chars)",
                len(raw_jd_text),
                exc=exc,
            )
            raise HTTPException(
                status_code=502,
                detail={"error": "extraction_crashed", "message": str(exc)},
            ) from exc
    else:
        try:
            job = await extract_job_from_url(
                url, agent=agent, skill_loader=skill_loader,
            )
        except Exception as exc:
            from agntspace.llm.base import log_llm_failure

            log_llm_failure(
                log, "create_listing_from_url: extraction crashed for %s", url, exc=exc,
            )
            raise HTTPException(
                status_code=502,
                detail={"error": "extraction_crashed", "message": str(exc)},
            ) from exc

    if not job.has_minimum_fields:
        # Pipeline ran cleanly but produced too little to act on. Two paths:
        # (a) force_draft=true → save a partial listing using URL hostname
        #     as a company fallback so the user can fill the blanks manually
        #     in /career/listings. Strongly preferred for the "I'm looking
        #     at the page, just save SOMETHING" UX.
        # (b) force_draft=false (legacy) → 502 with structured detail so
        #     the UI can offer the user a chance to retry / paste manually.
        if payload.force_draft:
            from urllib.parse import urlparse

            hostname = ""
            try:
                raw_host = (urlparse(url).hostname or "")
                # Strip the literal "www." prefix only — NOT .lstrip("www.")
                # which would strip each of {w, .} individually and mangle
                # "wwww.test.com" or any host starting with one of those chars.
                hostname = raw_host[4:] if raw_host.startswith("www.") else raw_host
            except Exception:
                hostname = ""
            fallback_company = job.company or hostname or "Unknown company"
            fallback_role = job.role or "(role TBD)"
            kwargs = job.to_listing_kwargs()
            kwargs["company"] = fallback_company
            kwargs["role"] = fallback_role
            if payload.status and isinstance(payload.status, str):
                kwargs["status"] = payload.status.strip() or "saved"
            try:
                result = await run_sync_service(svc.create_listing, **kwargs)
            except ValueError as exc:
                raise HTTPException(
                    status_code=400,
                    detail={"error": "invalid_listing_input", "message": str(exc)},
                ) from exc
            if isinstance(result, dict):
                # Surface the values ACTUALLY used (post-fallback) at the
                # top level so the extension's success banner reads
                # "Saved {company} — {role} as draft" without digging into
                # `extracted` (which holds the LLM's raw output, possibly
                # empty on the company/role fields).
                result["company"] = fallback_company
                result["role"] = fallback_role
                result["extracted"] = {
                    "company": job.company,
                    "role": job.role,
                    "location": job.location,
                    "salary_range": job.salary_range,
                    "deadline": job.deadline,
                    "tech_stack": list(job.tech_stack),
                    "recruiter": job.recruiter,
                    "posted_at": job.posted_at,
                    "source_url": job.source_url,
                    "body_chars": len(job.body),
                }
                result["draft_reason"] = "extraction_insufficient_force_draft"
                result["draft_fallback"] = {
                    "company_fallback": not job.company,
                    "role_fallback": not job.role,
                }
            return result

        raise HTTPException(
            status_code=502,
            detail={
                "error": "extraction_insufficient",
                "message": (
                    "Could not extract company AND role. Retry with "
                    "raw_jd_text from your browser, or send force_draft=true "
                    "to save a partial listing you can fill in manually."
                ),
                "url": url,
                "extracted": {
                    "company": job.company,
                    "role": job.role,
                    "location": job.location,
                    "body_chars": len(job.body),
                },
            },
        )

    kwargs = job.to_listing_kwargs()
    # Caller-supplied status override (default `saved` is correct for
    # most imports; some flows want `applied` straight away).
    if payload.status and isinstance(payload.status, str):
        kwargs["status"] = payload.status.strip() or "saved"

    try:
        result = await run_sync_service(svc.create_listing, **kwargs)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_listing_input", "message": str(exc)},
        ) from exc

    # Augment the response with the LLM-extracted preview so the UI can
    # show what fields were captured.
    if isinstance(result, dict):
        # Top-level company/role for consistency with the force_draft
        # branch — extension uses these for the success banner without
        # branching on which path the response came from.
        result["company"] = job.company
        result["role"] = job.role
        result["extracted"] = {
            "company": job.company,
            "role": job.role,
            "location": job.location,
            "salary_range": job.salary_range,
            "deadline": job.deadline,
            "tech_stack": list(job.tech_stack),
            "recruiter": job.recruiter,
            "posted_at": job.posted_at,
            "source_url": job.source_url,
        }
    return result


# ── Fast save (no LLM in critical path — extension's hot path) ────────────


class ListingFromUrlFastRequest(BaseModel):
    """Body for ``POST /api/career/listings/from-url-fast``.

    Architectural commitment: this route NEVER calls the LLM. It derives
    company from the URL hostname and role from the page title, then
    creates the listing in ~200ms. The raw_jd_text is preserved in
    frontmatter for an async enrichment job to consume later — the user
    sees the listing instantly, structured fields fill in over the next
    30s as the LLM completes asynchronously.

    Mirrors the architecture every working web clipper uses (Pocket /
    Raindrop / Notion Web Clipper): cheap save, async enrich, never
    block the popup on a slow process.
    """

    url: str = Field(..., min_length=1, description="The JD URL (used as source_url).")
    page_title: str = Field("", description="Browser tab title — best signal for the role.")
    raw_jd_text: str = Field("", description="JD body text from the user's authenticated DOM.")
    status: str = Field("saved", description="Initial pipeline status.")
    enrich: bool = Field(
        True,
        description="Enqueue async LLM enrichment after save (default true).",
    )


@router.post("/listings/from-url-fast")
async def create_listing_from_url_fast(
    payload: ListingFromUrlFastRequest, request: Request,
) -> dict[str, Any]:
    """Instant save. NO LLM in the critical path.

    Returns the created listing in ~200ms. ``raw_jd_text`` is preserved
    in the listing frontmatter so an async LLM enrichment job can fill
    in company / role / location / tech_stack accurately later.

    Status codes:
    - 200: listing created with derived fields. Body includes ``slug``,
      ``path``, ``company`` (derived from hostname), ``role`` (derived
      from page_title), ``enrichment_status`` ("pending" iff the
      enrichment job was enqueued).
    - 400: ``url`` empty after strip (Pydantic 422 catches the empty
      input shape; this catches all-whitespace).
    - 503: career service unavailable.
    """
    svc = _service(request)
    url = payload.url.strip()
    if not url:
        raise HTTPException(
            status_code=400,
            detail={"error": "empty_url", "message": "url is required"},
        )

    company = _derive_company_from_url(url) or "Unknown"
    role = _derive_role_from_title(payload.page_title)

    create_kwargs: dict[str, Any] = {
        "company": company,
        "role": role,
        "url": url,
        "raw_jd_text": payload.raw_jd_text or "",
        "status": (payload.status or "saved").strip() or "saved",
        "source": "imported",
    }

    try:
        result = await run_sync_service(svc.create_listing, **create_kwargs)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_listing_input", "message": str(exc)},
        ) from exc

    enrichment_status = "skipped"
    enqueued_job_id: str | int | None = None
    if payload.enrich and payload.raw_jd_text and result and isinstance(result, dict):
        # Try to enqueue async LLM enrichment. Best-effort — if the work
        # queue isn't wired, the listing still exists with derived fields.
        slug = result.get("slug")
        if slug:
            work_queue = getattr(request.app.state, "work_queue", None)
            if work_queue is not None:
                try:
                    enqueued_job_id = await work_queue.enqueue(
                        "career_enrich_listing",
                        {"slug": slug, "url": url},
                        deduplicate=True,
                    )
                    enrichment_status = "pending"
                except Exception:  # noqa: BLE001
                    log.exception("from-url-fast: enrichment enqueue failed")
                    enrichment_status = "enqueue_failed"
            else:
                enrichment_status = "no_queue"

    if isinstance(result, dict):
        result["company"] = company
        result["role"] = role
        result["enrichment_status"] = enrichment_status
        if enqueued_job_id is not None:
            result["enrichment_job_id"] = enqueued_job_id
        result["derived"] = {
            "company_from_hostname": True,
            "role_from_title": bool(payload.page_title),
        }

        # Persist the enrichment marker to the listing's frontmatter so
        # the UI can render an "Enriching…" pill without re-querying the
        # work queue. Best-effort — failure to stamp doesn't undo the
        # save.
        slug = result.get("slug")
        if slug and enrichment_status in {"pending", "enqueue_failed", "no_queue", "skipped"}:
            try:
                await run_sync_service(svc.update_listing, slug, enrichment_status=enrichment_status)
            except Exception:  # noqa: BLE001
                log.debug("from-url-fast: enrichment_status stamp failed", exc_info=True)
    return result


# ── Deterministic 1:1 import from a link (2026-08-16) ────────────────────


class ListingScrapeRequest(BaseModel):
    """Body for ``POST /api/career/listings/scrape``.

    The web-UI "Add from link" path. Architectural commitments:

    - **No LLM in the critical path.** The page is fetched with the shared
      robust scraper (agent-browser → httpx, bot-wall detection) and its
      readable text becomes the JD body VERBATIM — 1:1 with the source,
      the same result every time for the same page. Company is derived
      from the hostname and role from the document ``<title>``, both
      deterministic; the async ``career_enrich_listing`` job fills the
      structured fields from that verbatim body afterwards (and never
      rewrites the body).
    - **Honest failure.** A bot wall, a login wall, an unreachable host and
      an empty page are DIFFERENT problems with different next steps; the
      502 detail carries the catalog cause + remedies (Rule 26), not a
      generic "scrape failed".
    """

    url: str = Field(..., min_length=1, description="The posting URL to fetch 1:1.")
    status: str = Field("saved", description="Initial pipeline status.")
    enrich: bool = Field(True, description="Enqueue async field enrichment after save.")


# The scraper's own error vocabulary → a stable reason code the remediation
# catalog explains. Structural mapping (which words the scraper emits), not
# strategy: the CAUSE + REMEDY text lives in the catalog YAML (Rule 26).
_SCRAPE_REASON_RULES: tuple[tuple[tuple[str, ...], str], ...] = (  # arch:deterministic — maps scraper error tokens to catalog reason codes
    (("skipped unsafe URL", "unsafe"), "career_scrape_unsafe_url"),
    (("bot_wall",), "career_scrape_bot_wall"),
    (("HTTP 401", "HTTP 403", "HTTP 429", "scrape-hostile", "forbidden", "blocked"), "career_scrape_blocked"),
    (("below min", "extracted 0 chars", "no_text", "pdf_no_text"), "career_scrape_no_text"),
    (("scraper_unavailable", "agent-browser missing", "agent-browser blocked"), "career_scrape_browser_missing"),
)


def _scrape_reason_code(error: str) -> str:
    """Classify a ``ScrapedListing.error`` string into a catalog reason code.

    Anything not recognised (connect errors, timeouts, HTTP 5xx, 404,
    ``scrape_crashed``) is ``career_scrape_unreachable`` — the honest
    generic for "the page could not be fetched", which still names a
    concrete next step (open it in a browser, retry, or paste).
    """
    err = (error or "").strip()
    for needles, code in _SCRAPE_REASON_RULES:
        if any(n.lower() in err.lower() for n in needles):
            return code
    return "career_scrape_unreachable"


@router.post("/listings/scrape")
async def scrape_listing_from_link(
    payload: ListingScrapeRequest, request: Request,
) -> dict[str, Any]:
    """Fetch a posting URL and create a listing whose JD body is the page 1:1.

    Chain: ``scrape_listing_page`` (robust scraper, no LLM) →
    ``create_listing`` (verbatim body, hostname company, ``<title>`` role)
    → enqueue ``career_enrich_listing`` (fills structured fields
    asynchronously; never touches the body).

    HTTP codes:
    - 200: listing created. Body: ``slug``, ``path``, ``status``,
      ``created_at``, ``company``, ``role``, ``enrichment_status``,
      ``scrape`` (``backend``, ``chars``, ``title``, ``content_type``),
      ``derived`` (which fields came from which deterministic source).
    - 400: empty URL / invalid listing input.
    - 502: page could not be read. ``detail`` carries ``reason``
      (catalog reason code), ``scraper_error`` (the scraper's own words),
      ``cause`` + ``remedies`` (Rule 26).
    - 503: career service not wired.
    """
    svc = _service(request)
    url = payload.url.strip()
    if not url:
        raise HTTPException(
            status_code=400,
            detail={"error": "empty_url", "message": "url is required"},
        )

    try:
        from agntspace.career.jd_extract import resolve_config, scrape_listing_page
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail={"error": "jd_extract_unavailable",
                    "message": f"JD extractor unavailable: {exc}"},
        ) from exc

    skill_loader = getattr(request.app.state, "skills", None)
    cfg = resolve_config(skill_loader)
    page = await scrape_listing_page(url, cfg=cfg)

    if not page.ok:
        reason = _scrape_reason_code(page.error)
        detail: dict[str, Any] = {
            "error": "scrape_failed",
            "reason": reason,
            "scraper_error": page.error,
            "url": url,
            "message": "The posting could not be read from that link.",
        }
        catalog = getattr(request.app.state, "remediation_catalog", None)
        if catalog is not None:
            try:
                from agntspace.automation.remediation import annotate_remediation

                # Signal ONLY — the scraper's raw words ("HTTP 403", "429")
                # would be claimed by the generic LLM rules' error_contains
                # (auth_failed / rate_limited) that sit above the career
                # rules in the first-match-wins catalog. The reason code is
                # exact and unique; the raw text travels in ``scraper_error``.
                row = {"reason_code": reason}
                annotate_remediation([row], catalog)
                if row.get("cause"):
                    detail["cause"] = row["cause"]
                    detail["remedies"] = row.get("remedies", [])
                    detail["remediation_rule"] = row.get("remediation_rule", "")
            except Exception:  # noqa: BLE001 — explanation must never mask the failure
                log.debug("scrape_listing: remediation annotate failed", exc_info=True)
        raise HTTPException(status_code=502, detail=detail)

    from agntspace.career.jd_extract import derive_listing_fields

    fields = derive_listing_fields(page, url, cfg=cfg)
    company = fields["company"]
    role = fields["role"]
    jd_text = page.text.strip()

    try:
        result = await run_sync_service(
            svc.create_listing,
            company=company,
            role=role,
            url=url,
            raw_jd_text=jd_text,
            status=(payload.status or "saved").strip() or "saved",
            source="imported",
            location=fields["location"],
            salary_range=fields["salary_range"],
            deadline=fields["deadline"],
            posted_at=fields["posted_at"],
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_listing_input", "message": str(exc)},
        ) from exc

    enrichment_status = "skipped"
    enqueued_job_id: str | int | None = None
    slug = result.get("slug") if isinstance(result, dict) else None
    if payload.enrich and slug:
        work_queue = getattr(request.app.state, "work_queue", None)
        if work_queue is not None:
            try:
                enqueued_job_id = await work_queue.enqueue(
                    "career_enrich_listing",
                    {"slug": slug, "url": url},
                    deduplicate=True,
                )
                enrichment_status = "pending"
            except Exception:  # noqa: BLE001
                log.exception("scrape_listing: enrichment enqueue failed")
                enrichment_status = "enqueue_failed"
        else:
            enrichment_status = "no_queue"

    if isinstance(result, dict):
        result["company"] = company
        result["role"] = role
        result["enrichment_status"] = enrichment_status
        if enqueued_job_id is not None:
            result["enrichment_job_id"] = enqueued_job_id
        result["scrape"] = {
            "backend": page.backend,
            "chars": len(jd_text),
            "title": page.title,
            "content_type": page.content_type,
            # ldjson | selector:<sel> | page | pdf — which part of the page
            # became the body (Rule 20: say what was captured, not "the page")
            "extraction": page.extraction or "page",
        }
        result["derived"] = {
            # legacy booleans kept for the extension + older UI
            "company_from_hostname": fields["sources"]["company"] == "hostname",
            "role_from_title": fields["sources"]["role"] == "title",
            "body_verbatim": True,
            # the honest per-field provenance
            "sources": fields["sources"],
        }
        if slug:
            try:
                await run_sync_service(svc.update_listing, slug, enrichment_status=enrichment_status)
            except Exception:  # noqa: BLE001
                log.debug("scrape_listing: enrichment_status stamp failed", exc_info=True)
    return result


# ── Screening — the career coach's verdict on a listing (2026-08-16) ────────


def _listing_404(exc: Exception) -> HTTPException:
    return HTTPException(
        status_code=404,
        detail={"error": "listing_not_found", "message": str(exc)},
    )


class ListingRefetchRequest(BaseModel):
    """Body for ``POST /api/career/listings/{slug}/refetch``."""

    enrich: bool = Field(True, description="Re-run the async field enrichment (and its screen chain) afterwards.")


@router.post("/listings/{slug}/refetch")
async def refetch_listing_from_link(
    slug: str, payload: ListingRefetchRequest, request: Request,
) -> dict[str, Any]:
    """Re-fetch a listing's job description from its source URL (Rule 29 —
    an imported listing whose body came out badly must have an exit that
    is not "delete and paste").

    Same deterministic chain as ``POST /listings/scrape`` (robust scraper →
    JSON-LD / content selectors / page → verbatim body), applied to an
    EXISTING listing: the ``## Job Description`` body is replaced 1:1 and the
    listing's frontmatter is kept — company/role/etc. are the user's record
    now (enriched, possibly hand-edited), so structured fields from the page
    fill only what is currently EMPTY, never overwrite. ``jd_extraction`` /
    ``jd_refetched_at`` are stamped. Enrichment is re-queued by default; its
    handler chains a fresh screen, and a user verdict override survives.

    HTTP codes: 200 (``slug``, ``chars``, ``previous_chars``, ``scrape``,
    ``filled_fields``, ``enrichment_status``); 400 when the listing has no
    URL; 404 unknown listing; 502 page could not be read (same Rule-26
    detail as the scrape route: ``reason`` + ``cause`` + ``remedies``).
    """
    svc = _service(request)
    try:
        listing = svc.get_listing(slug)
    except (KeyError, FileNotFoundError) as exc:
        raise _listing_404(exc) from exc
    meta = listing.get("metadata") or {}
    url = str(meta.get("url") or "").strip()
    if not url:
        raise HTTPException(
            status_code=400,
            detail={"error": "no_source_url",
                    "message": "This listing has no source link to re-fetch from — paste the description instead."},
        )
    try:
        from agntspace.career.jd_extract import (
            derive_listing_fields,
            resolve_config,
            scrape_listing_page,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail={"error": "jd_extract_unavailable", "message": f"JD extractor unavailable: {exc}"},
        ) from exc

    cfg = resolve_config(getattr(request.app.state, "skills", None))
    page = await scrape_listing_page(url, cfg=cfg)
    if not page.ok:
        reason = _scrape_reason_code(page.error)
        detail: dict[str, Any] = {
            "error": "scrape_failed",
            "reason": reason,
            "scraper_error": page.error,
            "url": url,
            "message": "The posting could not be re-read from its link; the listing is unchanged.",
        }
        catalog = getattr(request.app.state, "remediation_catalog", None)
        if catalog is not None:
            try:
                from agntspace.automation.remediation import annotate_remediation

                row = {"reason_code": reason}
                annotate_remediation([row], catalog)
                if row.get("cause"):
                    detail["cause"] = row["cause"]
                    detail["remedies"] = row.get("remedies", [])
                    detail["remediation_rule"] = row.get("remediation_rule", "")
            except Exception:  # noqa: BLE001
                log.debug("refetch_listing: remediation annotate failed", exc_info=True)
        raise HTTPException(status_code=502, detail=detail)

    jd_text = page.text.strip()
    try:
        replaced = await run_sync_service(
            svc.replace_jd_body, slug, jd_text, extraction=page.extraction or "page",
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"error": "empty_body", "message": str(exc)}) from exc

    # Structured page data fills only what is currently empty — the listing's
    # fields are the user's record now (enriched / hand-edited).
    fields = derive_listing_fields(page, url, cfg=cfg)
    fill: dict[str, Any] = {}
    for key in ("location", "salary_range", "deadline", "posted_at"):
        if fields.get(key) and not str(meta.get(key) or "").strip():
            fill[key] = fields[key]
    if fields["sources"]["company"] == "ldjson" and not str(meta.get("company") or "").strip():
        fill["company"] = fields["company"]
    if fields["sources"]["role"] == "ldjson" and str(meta.get("role") or "").strip() in {"", "(role TBD)"}:
        fill["role"] = fields["role"]

    enrichment_status = "skipped"
    if payload.enrich:
        work_queue = getattr(request.app.state, "work_queue", None)
        if work_queue is not None:
            try:
                await work_queue.enqueue(
                    "career_enrich_listing", {"slug": slug, "url": url}, deduplicate=True,
                )
                enrichment_status = "pending"
            except Exception:  # noqa: BLE001
                log.exception("refetch_listing: enrichment enqueue failed")
                enrichment_status = "enqueue_failed"
        else:
            enrichment_status = "no_queue"
    try:
        await run_sync_service(
            svc.update_listing, slug, enrichment_status=enrichment_status, **fill,
        )
    except Exception:  # noqa: BLE001
        log.debug("refetch_listing: post-refetch stamp failed", exc_info=True)

    return {
        "slug": slug,
        "chars": replaced["chars"],
        "previous_chars": replaced["previous_chars"],
        "scrape": {
            "backend": page.backend,
            "chars": len(jd_text),
            "title": page.title,
            "content_type": page.content_type,
            "extraction": page.extraction or "page",
        },
        "filled_fields": sorted(fill),
        "enrichment_status": enrichment_status,
    }


@router.post("/listings/{slug}/screen")
async def screen_listing(slug: str, request: Request) -> dict[str, Any]:
    """Screen ONE listing against the user's career items, now, in-request.

    ONE LLM call (``career-screener`` skill). Returns the verdict and stamps
    it on the listing (``screen_*`` frontmatter). A failed screen is ALSO
    stamped (``screen_status=failed`` + ``screen_error``) and returned as
    200 ``ok: false`` with the reason — the button gets an answer either
    way, never a hung spinner (Rule 26).

    404 on unknown slug; 503 when the career service is not wired.
    """
    svc = _service(request)
    try:
        return await svc.screen_listing(slug)
    except (KeyError, FileNotFoundError) as exc:
        raise _listing_404(exc) from exc


class ScreenListingsRequest(BaseModel):
    """Body for ``POST /api/career/listings/screen`` (bulk, async)."""

    slugs: list[str] = Field(
        default_factory=list,
        description="Specific listings to screen. Empty = every unscreened listing.",
    )
    limit: int = Field(20, ge=1, le=200, description="Cap on how many are queued.")
    statuses: list[str] = Field(
        default_factory=list,
        description="Restrict the unscreened sweep to these pipeline statuses (empty = all).",
    )


@router.post("/listings/screen")
async def screen_listings(payload: ScreenListingsRequest, request: Request) -> dict[str, Any]:
    """Queue screening for many listings (the ``Screen all`` button).

    Each listing becomes ONE ``career_screen_listing`` work-queue job (the
    same handler the heartbeat runner uses), stamped ``screen_status=pending``
    so the card shows it. Returns ``{queued, slugs, skipped, total_unscreened}``
    — ``total_unscreened`` is the TRUE count before the ``limit`` cap (Rule 20).
    503 when no work queue is wired (nothing is silently dropped).
    """
    svc = _service(request)
    work_queue = getattr(request.app.state, "work_queue", None)
    if work_queue is None:
        raise HTTPException(
            status_code=503,
            detail={"error": "work_queue_unavailable",
                    "message": "Background work queue is not wired — bulk screening needs it. "
                               "Screen listings one at a time instead."},
        )
    if payload.slugs:
        targets = [s.strip() for s in payload.slugs if s and s.strip()]
        total_unscreened = len(targets)
    else:
        rows = await run_sync_service(
            svc.unscreened_listings, statuses=payload.statuses or None, limit=500,
        )
        total_unscreened = len(rows)
        targets = [r["slug"] for r in rows]
    targets = targets[: payload.limit]

    queued: list[str] = []
    skipped: list[dict[str, str]] = []
    for slug in targets:
        try:
            svc.get_listing(slug)
        except (KeyError, FileNotFoundError) as exc:
            skipped.append({"slug": slug, "reason": f"not_found: {exc}"})
            continue
        try:
            await work_queue.enqueue(
                "career_screen_listing", {"slug": slug}, deduplicate=True,
            )
        except Exception as exc:  # noqa: BLE001
            log.exception("screen_listings: enqueue failed for %s", slug)
            skipped.append({"slug": slug, "reason": f"enqueue_failed: {exc}"})
            continue
        try:
            await run_sync_service(svc.update_listing, slug, screen_status="pending")
        except Exception:  # noqa: BLE001
            log.debug("screen_listings: pending stamp failed for %s", slug, exc_info=True)
        queued.append(slug)
    return {
        "queued": len(queued),
        "slugs": queued,
        "skipped": skipped,
        "total_unscreened": total_unscreened,
        "capped": total_unscreened > len(targets),
    }


class ScreenVerdictOverrideRequest(BaseModel):
    """Body for ``PATCH /api/career/listings/{slug}/screen-verdict``."""

    verdict: str = Field(
        "", description="strong | possible | weak to override; empty string clears the override.",
    )
    note: str = Field("", max_length=500, description="Why — fed back to the coach as calibration.")


@router.patch("/listings/{slug}/screen-verdict")
async def override_screen_verdict(
    slug: str, payload: ScreenVerdictOverrideRequest, request: Request,
) -> dict[str, Any]:
    """Record the USER's verdict on a listing (Rule 27 correction).

    The override becomes the effective verdict everywhere (list filter,
    badges, the coach's own view) and is read back into future screening
    prompts as a calibration example. Empty ``verdict`` clears it.
    400 on an unknown verdict; 404 on an unknown listing.
    """
    svc = _service(request)
    try:
        return await run_sync_service(
            svc.set_screen_verdict_override, slug, payload.verdict, payload.note,
        )
    except FileNotFoundError as exc:
        raise _listing_404(exc) from exc
    except KeyError as exc:
        msg = str(exc)
        if "unknown verdict" in msg:
            raise HTTPException(
                status_code=400,
                detail={"error": "invalid_verdict", "message": msg},
            ) from exc
        raise _listing_404(exc) from exc


# ── Applications routes (Phase 3 Slice B) ────────────────────────────────


class ApplicationCreateRequest(BaseModel):
    """Body for ``POST /api/career/applications``."""

    listing_slug: str = Field(..., min_length=1, description="The listing slug this application targets.")
    status: str = Field("draft", description="Initial preparation-pipeline status.")


class ApplicationStatusRequest(BaseModel):
    """Body for ``PATCH /api/career/applications/{slug}/status``."""

    new_status: str = Field(..., min_length=1, description="One of APPLICATION_STATUSES.")
    note: str = Field("", description="Optional note for the status_history entry.")


class ApplicationUpdateRequest(BaseModel):
    """Body for ``PATCH /api/career/applications/{slug}``.

    Free-form dict; the service validates against APPLICATION_FRONTMATTER_FIELDS
    and rejects unknown / immutable fields with 400.
    """

    generated_assets: list[str] | None = Field(
        default=None,
        description="Append to the list of generated deliverables (cv.docx, jd_analysis.md, etc.).",
    )


@router.post("/applications")
async def create_application(
    payload: ApplicationCreateRequest, request: Request,
) -> dict[str, Any]:
    """Create a new application folder + metadata.md for a listing.

    The slug is derived as ``<listing_slug>-app-<NN>`` with auto-
    incremented attempt counter so multiple applications to the same
    listing get distinct folders (retries / revisions).

    Returns the standard ``{slug, path, folder, listing_slug, status,
    created_at, attempt}`` shape so the UI can navigate to the
    application detail view without a second round-trip.

    400 codes:
    - missing listing_slug, invalid status, or listing_slug doesn't
      match an existing listing on disk.
    """
    svc = _service(request)
    try:
        return await run_sync_service(svc.create_application, 
            listing_slug=payload.listing_slug,
            status=payload.status,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_application_input", "message": str(exc)},
        ) from exc


@router.get("/applications")
async def list_applications(
    request: Request,
    status: str | None = None,
    listing_slug: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> dict[str, Any]:
    """Rule-20 paged list of applications.

    Query params:
    - ``status``: optional pipeline-status filter (one of
      APPLICATION_STATUSES). Invalid → 400.
    - ``listing_slug``: optional filter — "how many CV versions have I
      made for X?" — return only applications targeting this listing.
    - ``limit``, ``offset``: pagination (limit clamped to [1, 500]).
    """
    svc = _service(request)
    try:
        return svc.list_applications(
            status=status,
            listing_slug=listing_slug,
            limit=limit,
            offset=offset,
        )
    except KeyError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_application_filter", "message": str(exc)},
        ) from exc


@router.get("/applications/{slug}")
async def get_application(slug: str, request: Request) -> dict[str, Any]:
    """Return the full application metadata + body."""
    svc = _service(request)
    try:
        return svc.get_application(slug)
    except KeyError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_application_slug", "message": str(exc)},
        ) from exc
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail={"error": "application_not_found", "message": str(exc)},
        ) from exc


@router.patch("/applications/{slug}/status")
async def update_application_status(
    slug: str, payload: ApplicationStatusRequest, request: Request,
) -> dict[str, Any]:
    """Move an application through the preparation pipeline (draft →
    preparing → submitted → withdrawn). The status_history list in
    frontmatter gets a new append-only entry on every transition.
    """
    svc = _service(request)
    try:
        return await run_sync_service(svc.update_application_status, slug, payload.new_status, note=payload.note)
    except KeyError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_application_status", "message": str(exc)},
        ) from exc
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail={"error": "application_not_found", "message": str(exc)},
        ) from exc


@router.patch("/applications/{slug}")
async def update_application(
    slug: str, payload: ApplicationUpdateRequest, request: Request,
) -> dict[str, Any]:
    """Patch application frontmatter fields (status uses the dedicated
    ``/status`` route — patching ``status`` here is rejected by the
    service-level allowlist with 400).

    Only fields in ``APPLICATION_FRONTMATTER_FIELDS`` are accepted —
    today that's only ``generated_assets``. Immutable fields (slug,
    listing_slug, status, created_at, status_history) are not patchable
    through this route.
    """
    svc = _service(request)
    # Build kwargs from the Pydantic body — only include explicitly-set fields.
    fields: dict[str, Any] = {}
    if payload.generated_assets is not None:
        fields["generated_assets"] = payload.generated_assets
    if not fields:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "empty_application_patch",
                "message": "PATCH body must include at least one allowed field. "
                           "Use /status route for status changes.",
            },
        )
    try:
        return await run_sync_service(svc.update_application, slug, **fields)
    except KeyError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_application_slug", "message": str(exc)},
        ) from exc
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail={"error": "application_not_found", "message": str(exc)},
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_application_field", "message": str(exc)},
        ) from exc


@router.delete("/applications/{slug}")
async def delete_application(slug: str, request: Request) -> dict[str, Any]:
    """Idempotent delete of an application folder (Rule 18
    phantom-cleanup shape).

    Wipes the entire ``applications/{slug}/`` directory including all
    generated deliverables. Returns ``{deleted: False, slug, reason:
    "not_found"}`` for a folder that's already gone — safe to retry.
    """
    svc = _service(request)
    try:
        return await run_sync_service(svc.delete_application, slug)
    except KeyError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_application_slug", "message": str(exc)},
        ) from exc


# ── Application JD gap analysis (Phase 3 Slice B Part 2) ──────────────────


class AnalyzeGapsRequest(BaseModel):
    """Body for ``POST /api/career/applications/{slug}/analyze-gaps``.

    ``force_refresh`` defaults True so a click reliably re-runs the
    analysis against the latest facts/. Set False to short-circuit when
    a prior ``jd_analysis.md`` already exists on disk.
    """

    force_refresh: bool = Field(
        True,
        description=(
            "When False AND jd_analysis.md already exists on disk, return "
            "the cached path without re-running the LLM."
        ),
    )


@router.post("/applications/{slug}/analyze-gaps")
async def analyze_application_gaps(
    slug: str,
    request: Request,
    payload: AnalyzeGapsRequest | None = None,
) -> dict[str, Any]:
    """Run JD gap analysis for an application.

    Reads the linked listing's JD body + the candidate's
    ``career/facts/`` files; calls the LLM at capable tier (configurable
    via ``_meta/career-jd-analyzer/config/analyze.yaml``); writes
    ``applications/{slug}/jd_analysis.md`` and appends ``jd_analysis.md``
    to ``generated_assets``. Promotes ``draft`` → ``preparing`` so the
    pipeline reflects forward motion.

    The rendered analysis is the anti-fabrication ground truth for
    Slice C's CV builder + cover letter generator. They read the same
    file and refuse to claim a missing requirement as covered.

    Response (success):

    .. code-block:: json

        {
          "ok": true,
          "slug": "<app-slug>",
          "listing_slug": "<listing-slug>",
          "path": "career/applications/<slug>/jd_analysis.md",
          "covered_count": 3,
          "partial_count": 2,
          "missing_count": 4,
          "total_requirements": 9,
          "coverage_ratio": 0.333,
          "honest_summary": "...",
          "status_promoted": true,
          "previous_status": "draft"
        }

    Response (non-fatal failure — returns 200 with diagnostic shape so
    the UI can show a friendly toast instead of an opaque 500):

    .. code-block:: json

        {"ok": false, "reason": "<closed-enum>", "slug": "...", "message": "..."}

    Closed enum of ``reason`` values:

    - ``analyzer_disabled`` — YAML kill switch flipped to false.
    - ``agent_not_wired`` — server config issue.
    - ``application_missing_listing_slug`` — vault integrity issue.
    - ``listing_jd_empty`` — listing exists but body is empty.
    - ``no_usable_signal`` — LLM produced no usable JSON.
    - ``analyzer_crashed`` — belt-and-braces; analyzer never raises.
    """
    svc = _service(request)
    force_refresh = True if payload is None else payload.force_refresh
    try:
        return await svc.analyze_application_gaps(slug, force_refresh=force_refresh)
    except KeyError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_application_slug", "message": str(exc)},
        ) from exc
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail={"error": "application_not_found", "message": str(exc)},
        ) from exc


# ── Application CV builder (Phase 3 Slice C) ──────────────────────────────


class BuildCvRequest(BaseModel):
    """Body for ``POST /api/career/applications/{slug}/build-cv``."""

    force_refresh: bool = Field(
        True,
        description=(
            "When False AND cv.docx already exists, return the cached "
            "path without re-running the LLM."
        ),
    )


@router.post("/applications/{slug}/build-cv")
async def build_application_cv(
    slug: str,
    request: Request,
    payload: BuildCvRequest | None = None,
) -> dict[str, Any]:
    """Build a tailored CV .docx for an application.

    Reads the application's metadata, the parent listing's JD, the
    previously-generated ``jd_analysis.md`` (REQUIRED — the gap report
    is the anti-fabrication ground truth), and the candidate's
    ``career/facts/`` files. Calls the LLM at capable tier, parses
    structured CV sections, runs the anti-fabrication post-lint (strips
    any MISSING-list terms that leaked through the prompt), renders the
    result to ``applications/{slug}/cv.docx``.

    Appends ``cv.docx`` to ``generated_assets``. Promotes
    ``draft → preparing`` so the pipeline reflects forward motion.

    Closed enum of non-fatal ``reason`` values (200 response):

    - ``builder_disabled`` — YAML kill switch.
    - ``agent_not_wired`` — server config.
    - ``application_missing_listing_slug`` — vault integrity.
    - ``missing_gap_report`` — user must run analyze-gaps first.
    - ``listing_jd_empty`` — listing has no JD body.
    - ``no_facts_on_file`` — career/facts/ is empty.
    - ``no_usable_content`` — LLM produced no usable CV.
    - ``docx_render_failed`` — python-docx not installed or IO error.
    - ``builder_crashed`` — belt-and-braces.
    """
    svc = _service(request)
    force_refresh = True if payload is None else payload.force_refresh
    try:
        return await svc.build_application_cv(slug, force_refresh=force_refresh)
    except KeyError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_application_slug", "message": str(exc)},
        ) from exc
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail={"error": "application_not_found", "message": str(exc)},
        ) from exc


# ── AI relevance scoring (2026-06-01 quality rework) ─────────────────────


@router.post("/applications/{slug}/score-relevance")
async def score_application_relevance(
    slug: str,
    request: Request,
) -> dict[str, Any]:
    """Semantic AI relevance scoring of the candidate's items vs this JD.

    ONE LLM call (strong local model) scores each item 0-100 with a
    one-line reason. Replaces the keyword scorer for users who want real
    relevance judgement. Results are cached on the application metadata so
    the selection panel reads them without re-running the LLM.

    Closed enum of non-fatal ``reason`` values (200 response):
    ``items_service_not_wired`` / ``agent_not_wired`` / ``scoring_disabled``
    / ``listing_jd_empty`` / ``no_items_on_file`` / ``no_usable_scores``.
    """
    svc = _service(request)
    try:
        return await svc.score_items_relevance(slug)
    except KeyError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_application_slug", "message": str(exc)},
        ) from exc
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail={"error": "application_not_found", "message": str(exc)},
        ) from exc


# ── Application cover letter builder (Phase 3 Slice C) ────────────────────


class BuildCoverLetterRequest(BaseModel):
    """Body for ``POST /api/career/applications/{slug}/build-cover-letter``."""

    force_refresh: bool = Field(
        True,
        description=(
            "When False AND cover_letter.docx already exists, return "
            "the cached path without re-running the LLM."
        ),
    )


@router.post("/applications/{slug}/build-cover-letter")
async def build_application_cover_letter(
    slug: str,
    request: Request,
    payload: BuildCoverLetterRequest | None = None,
) -> dict[str, Any]:
    """Build a tailored cover letter .docx for an application.

    Mirrors ``build-cv`` shape — reads metadata + listing + gap report
    + facts/, LLM at capable tier, anti-fabrication post-lint
    (paragraph-grained drop instead of CV's line-grained strip), renders
    to ``applications/{slug}/cover_letter.docx``.

    Requires a prior ``jd_analysis.md`` — the gap report is the
    anti-fabrication ground truth.

    Closed enum of non-fatal ``reason`` values mirrors ``build-cv``.
    """
    svc = _service(request)
    force_refresh = True if payload is None else payload.force_refresh
    try:
        return await svc.build_application_cover_letter(
            slug, force_refresh=force_refresh,
        )
    except KeyError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_application_slug", "message": str(exc)},
        ) from exc
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail={"error": "application_not_found", "message": str(exc)},
        ) from exc


# ── Privacy — forget-all (Phase 4) ─────────────────────────────────────────


class ForgetAllRequest(BaseModel):
    """Body for ``POST /api/career/forget-all``.

    The ``confirm`` field is required — defaults to False so an empty
    POST is a dry-run inventory, not an accidental wipe.
    """

    confirm: bool = Field(
        False,
        description=(
            "When False (default) returns inventory without deleting. "
            "When True, wipes every file under "
            "career/{facts,listings,applications,library,inbox}/. "
            "Destructive + irreversible — UI MUST surface a confirm dialog."
        ),
    )


@router.post("/forget-all")
async def forget_all_career_data(
    request: Request,
    payload: ForgetAllRequest | None = None,
) -> dict[str, Any]:
    """GDPR-aligned wipe of all career data.

    Two-step UX:
      1. ``{confirm: false}`` (default) returns the inventory without
         deleting. The UI shows the user what would be wiped.
      2. ``{confirm: true}`` actually wipes + emits a single
         high-importance ``career_forget_all`` activity event.

    Returns the canonical ``forget_all`` result dict (see service
    docstring). Idempotent on empty vaults.

    Per Rule 14, this is destructive + irreversible. The route does
    NOT echo back the body to the user (the activity event carries
    the audit trail).
    """
    svc = _service(request)
    confirm = False if payload is None else payload.confirm
    return await run_sync_service(svc.forget_all, confirm=confirm)


# ────────────────────────────────────────────────────────────────────
# Phase 4 — Item-based facts (modular per-item career data)
# ────────────────────────────────────────────────────────────────────
#
# Replaces the legacy single-file-per-category model with one file per
# item (work experience, skill, project, cert, etc.). The legacy fact
# routes above (``/facts/*``) stay read-only for back-compat with
# existing vault data; new writes go through these item routes.

def _items_service(request: Request):
    svc = getattr(request.app.state, "career_items", None)
    if svc is None:
        raise HTTPException(
            status_code=503,
            detail={
                "error": "career_items_service_not_wired",
                "message": "CareerItemsService is not attached. Server-config issue.",
            },
        )
    return svc


class ItemCreateRequest(BaseModel):
    category: str = Field(..., description="Category slug (default or user-extension).")
    title: str = Field(..., min_length=1, description="Item title — slug is derived from this.")
    body: str = Field(default="", description="Optional markdown body (sections, bullets, prose).")
    frontmatter: dict[str, Any] | None = Field(
        default=None,
        description=(
            "Optional structured fields (tags, relevance_hints, dates, etc.). "
            "Structural keys (category, slug, created_at) are protected."
        ),
    )


class ItemUpdateRequest(BaseModel):
    title: str | None = None
    body: str | None = None
    frontmatter: dict[str, Any] | None = None
    merge: bool = Field(
        default=True,
        description="When True (default), patches frontmatter. When False, replaces entirely.",
    )


class CategoryCreateRequest(BaseModel):
    slug: str = Field(..., description="ASCII lowercase + hyphens, 2-50 chars.")
    label: str = Field(..., min_length=1, description="Human-readable label.")
    description: str = Field(default="", description="What this category is for.")
    suggested_fields: list[str] | None = Field(
        default=None,
        description="Hint fields shown in the UI for items of this category.",
    )


@router.get("/categories")
async def list_categories(request: Request) -> dict[str, Any]:
    """List all categories (12 defaults + user extensions, defaults first)."""
    svc = _items_service(request)
    cats = svc.list_categories()
    return {
        "items": [
            {
                "slug": c.slug,
                "label": c.label,
                "description": c.description,
                "is_default": c.is_default,
                "suggested_fields": list(c.suggested_fields),
            }
            for c in cats
        ],
        "total": len(cats),
        "has_more": False,  # arch:bounded-by-domain — list is exhaustive per call
    }


@router.post("/categories")
async def register_category(payload: CategoryCreateRequest, request: Request) -> dict[str, Any]:
    """Register a user-extension category."""
    svc = _items_service(request)
    try:
        cat = await run_sync_service(svc.register_user_category, 
            slug=payload.slug,
            label=payload.label,
            description=payload.description,
            suggested_fields=payload.suggested_fields,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_category", "message": str(exc)},
        ) from exc
    return {
        "slug": cat.slug,
        "label": cat.label,
        "description": cat.description,
        "is_default": cat.is_default,
        "suggested_fields": list(cat.suggested_fields),
    }


@router.delete("/categories/{slug}")
async def unregister_category(slug: str, request: Request) -> dict[str, Any]:
    """Remove a user-extension category. Default categories cannot be removed.

    Items in the category stay on disk (no destructive cascade); user can
    re-register or move items via PATCH /api/career/items/{cat}/{slug}.
    """
    svc = _items_service(request)
    try:
        return await run_sync_service(svc.unregister_user_category, slug)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "cannot_remove_default", "message": str(exc)},
        ) from exc


@router.get("/items")
async def list_items(
    request: Request,
    category: str | None = None,
    tags: str = "",
    search: str = "",
    limit: int = 200,
    offset: int = 0,
) -> dict[str, Any]:
    """List items with optional filters.

    Query params:
        category: filter to one category (omit for all).
        tags: comma-separated tag list. Items must carry ALL of these tags.
        search: case-insensitive substring match against item title.
        limit: max items per page (clamped [1, 1000]).
        offset: pagination offset (clamped >= 0).

    Returns Rule-20 shape with extra ``by_category`` count map for the UI.
    """
    svc = _items_service(request)
    tag_list = [t.strip() for t in tags.split(",")] if tags.strip() else []
    try:
        return svc.list_items(
            category=category,
            tags=tag_list,
            search=search,
            limit=limit,
            offset=offset,
        )
    except KeyError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "unknown_category", "message": str(exc)},
        ) from exc


@router.get("/items/{category}/{slug}")
async def get_item(category: str, slug: str, request: Request) -> dict[str, Any]:
    svc = _items_service(request)
    try:
        return svc.get_item(category, slug)
    except KeyError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_category_or_slug", "message": str(exc)},
        ) from exc
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail={
                "error": "item_not_found",
                "category": category,
                "slug": slug,
                "message": str(exc),
            },
        ) from exc


@router.post("/items")
async def create_item(payload: ItemCreateRequest, request: Request) -> dict[str, Any]:
    svc = _items_service(request)
    try:
        return await run_sync_service(svc.create_item, 
            category=payload.category,
            title=payload.title,
            body=payload.body,
            frontmatter_fields=payload.frontmatter,
        )
    except KeyError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "unknown_category", "message": str(exc)},
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_item", "message": str(exc)},
        ) from exc


@router.patch("/items/{category}/{slug}")
async def update_item(
    category: str,
    slug: str,
    payload: ItemUpdateRequest,
    request: Request,
) -> dict[str, Any]:
    svc = _items_service(request)
    if payload.title is None and payload.body is None and not payload.frontmatter:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "empty_item_patch",
                "message": "PATCH body must include at least one of: title, body, frontmatter.",
            },
        )
    try:
        return await run_sync_service(svc.update_item, 
            category,
            slug,
            title=payload.title,
            body=payload.body,
            frontmatter_fields=payload.frontmatter,
            merge=payload.merge,
        )
    except KeyError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_category_or_slug", "message": str(exc)},
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_item", "message": str(exc)},
        ) from exc
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail={
                "error": "item_not_found",
                "category": category,
                "slug": slug,
                "message": str(exc),
            },
        ) from exc


@router.delete("/items/{category}/{slug}")
async def delete_item(category: str, slug: str, request: Request) -> dict[str, Any]:
    svc = _items_service(request)
    try:
        return await run_sync_service(svc.delete_item, category, slug)
    except KeyError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_category", "message": str(exc)},
        ) from exc


# ────────────────────────────────────────────────────────────────────
# Phase 4 Slice 2 — Application item selection
# ────────────────────────────────────────────────────────────────────


class SelectedItemEntry(BaseModel):
    category: str = Field(..., description="Category slug.")
    slug: str = Field(..., description="Item slug.")


class SelectedItemsRequest(BaseModel):
    items: list[SelectedItemEntry] = Field(
        default_factory=list,
        description=(
            "Replaces the application's selected_items. Empty list = "
            "fall back to legacy facts blob for CV / cover-letter builds."
        ),
    )


@router.put("/applications/{slug}/selected-items")
async def set_application_selected_items(
    slug: str,
    payload: SelectedItemsRequest,
    request: Request,
) -> dict[str, Any]:
    """Replace an application's selected_items list.

    Each entry is ``{category, slug}``. The CV / cover-letter builders
    consume this list when composing facts text. Empty list reverts to
    legacy facts-blob behavior so existing vaults work unchanged.
    """
    svc = _service(request)
    selected = [{"category": e.category, "slug": e.slug} for e in payload.items]
    try:
        return await run_sync_service(svc.set_application_selected_items, slug, selected)
    except KeyError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_application_slug", "message": str(exc)},
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_selection", "message": str(exc)},
        ) from exc
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail={"error": "application_not_found", "slug": slug, "message": str(exc)},
        ) from exc


class MigrateLegacyRequest(BaseModel):
    confirm: bool = Field(
        default=False,
        description="When False (default) returns the plan without writing.",
    )
    force: bool = Field(
        default=False,
        description="Re-import a file already stamped migrated_to_items_at (default: skipped).",
    )
    categories: list[str] | None = Field(
        default=None,
        description=(
            "Optional subset of legacy categories to migrate "
            "(e.g. ['work-history']). None = all 6."
        ),
    )


@router.post("/items/migrate-from-facts")
async def migrate_legacy_facts_to_items(
    payload: MigrateLegacyRequest,
    request: Request,
) -> dict[str, Any]:
    """Import a pre-consolidation vault's old facts files into per-item
    facts (the Facts page's "Import" panel; ``agntspace career import-legacy``).

    Defaults to dry-run (confirm=False) so the UI can preview the plan
    before writing. When confirm=True, creates items via the standard
    create_item path — items carry ``imported_from_legacy: true``; each
    source file is stamped ``migrated_to_items_at`` so a re-run is a no-op
    unless ``force``.
    """
    svc = _items_service(request)
    try:
        return await run_sync_service(
            svc.migrate_legacy_facts_to_items,
            confirm=payload.confirm,
            categories=payload.categories,
            force=payload.force,
        )
    except Exception as exc:  # noqa: BLE001 — service is fail-soft, this is belt-and-braces
        raise HTTPException(
            status_code=500,
            detail={"error": "migration_failed", "message": str(exc)},
        ) from exc


@router.get("/applications/{slug}/items/suggest")
async def suggest_items_for_application(slug: str, request: Request) -> dict[str, Any]:
    """Score items by relevance to the application's JD + gap report.

    Pure-function scoring (no LLM call). Returns suggestions sorted by
    score desc. ``gap_present`` indicates whether a jd_analysis.md was
    available (without it, scoring relies only on JD tokens).

    Used by the UI's item-picker tab to pre-select the most relevant
    items; the user manually adjusts before saving with PUT
    ``/applications/{slug}/selected-items``.
    """
    svc = _service(request)
    try:
        return svc.suggest_items_for_application(slug)
    except KeyError as exc:
        raise HTTPException(
            status_code=400,
            detail={"error": "invalid_application_slug", "message": str(exc)},
        ) from exc


# ────────────────────────────────────────────────────────────────────
# CV import — Word/PDF → per-item preview → user-curated commit
# ────────────────────────────────────────────────────────────────────
#
# Two-phase shape mirrors the JD analyzer + CV builder preview/commit
# pattern: preview is a READ-ONLY peek at what the LLM extracted; commit
# accepts the user-curated subset and creates items via the existing
# single-item write path. No new write surface — just a thin loop over
# CareerItemsService.create_item.


class CVImportItemEntry(BaseModel):
    """One item the user accepted from the CV preview."""
    category: str = Field(..., description="Target category slug (must be one of the 12 defaults or a registered extension).")
    title: str = Field(..., description="Item title — short headline.")
    body: str = Field(default="", description="Optional body content.")
    frontmatter: dict[str, Any] | None = Field(default=None, description="Optional category-specific structured fields.")


class CVImportCommitRequest(BaseModel):
    """Body for POST /api/career/items/import-cv/commit."""
    items: list[CVImportItemEntry] = Field(
        ...,
        description="User-approved items to create. The preview's output is filtered + edited by the UI before being POSTed here.",
    )


async def _run_cv_import_job(
    *,
    job_id: str,
    tmp_path: Path,
    filename: str,
    agent: Any,
    skill_loader: Any,
    registry: Any,
    activity: Any,
) -> None:
    """Background worker: deterministic structure parse (+ LLM fallback).

    Tries ``parse_cv_structured`` FIRST — a deterministic, complete walk of
    the CV's own structure (DOCX paragraph styles / heuristic text structure)
    that captures every item + its dates with no LLM, no token budget, no
    under-extraction. Only when that finds NO structure (``no_structure_found``)
    does it fall back to the LLM ``parse_cv_per_category`` path for genuinely
    unstructured CVs. Reports progress through the job's ProgressHandle, marks
    the job completed with the CVImportResult dict, emits a Rule-13 activity
    event on a failure reason, and ALWAYS cleans up the temp file. Never raises
    (a crash is captured as ``mark_failed`` so the UI shows an error instead of
    a silently-stuck spinner).
    """
    import asyncio

    from agntspace.career.cv_import import (
        parse_cv_per_category,
        parse_cv_structured,
    )

    handle = registry.handle(job_id)
    try:
        handle.mark_running()
    except Exception:  # noqa: BLE001
        pass
    try:
        try:
            handle.set_phase("Reading CV structure")
        except Exception:  # noqa: BLE001
            pass
        # Deterministic first — off the event loop (python-docx / pdfplumber
        # do real file I/O). Sub-second; the job completes near-instantly for
        # the structured-CV case.
        result = await asyncio.to_thread(
            parse_cv_structured, tmp_path, skill_loader=skill_loader,
        )
        # Fallback to the LLM path ONLY for genuinely unstructured CVs where
        # the deterministic walk found nothing to anchor on.
        if result.reason == "no_structure_found" and agent is not None:
            try:
                handle.set_phase("No clear structure — asking the AI")
            except Exception:  # noqa: BLE001
                pass
            result = await parse_cv_per_category(
                tmp_path,
                agent=agent,
                skill_loader=skill_loader,
                progress=handle,
            )
        payload_out = result.to_dict()
        # Rule 13 observability: a failed extraction is a signal the user
        # (and the agent's world model) should see in /activity, not just
        # in DEBUG logs.
        reason = payload_out.get("reason") or ""
        if reason and activity is not None:
            try:
                activity.log(
                    category="career",
                    action="career_cv_import_parse_failed",
                    summary=f"CV import could not be parsed ({reason})",
                    importance="medium",
                    details={
                        "reason": reason,
                        "filename": filename,
                        "raw_output_length": payload_out.get("raw_output_length", 0),
                        "raw_output_preview": payload_out.get("raw_output_preview", "")[:500],
                        "raw_text_length": payload_out.get("raw_text_length", 0),
                    },
                )
            except Exception:  # noqa: BLE001 — observability must never break the job
                log.debug("career-cv-import: activity log failed", exc_info=True)
        try:
            handle.mark_completed(payload_out)
        except Exception:  # noqa: BLE001
            log.debug("career-cv-import: mark_completed failed", exc_info=True)
    except Exception as exc:  # noqa: BLE001 — capture as job failure, never crash the loop
        log.warning("career-cv-import: background job crashed: %s", exc, exc_info=True)
        try:
            handle.mark_failed(f"CV extraction crashed: {exc}")
        except Exception:  # noqa: BLE001
            pass
    finally:
        # Clean up the ephemeral temp file. Never raises.
        try:
            os.unlink(tmp_path)
        except OSError:
            log.debug("career-cv-import: could not unlink temp %s", tmp_path, exc_info=True)


@router.post("/items/import-cv/preview")
async def cv_import_preview(request: Request, file: UploadFile = File(...)) -> dict[str, Any]:
    """Kick off a CV → per-item extraction job. Returns a ``job_id``.

    The user reviews the preview, picks per-section append / skip, edits
    titles, and posts the accepted subset to ``/items/import-cv/commit``.

    Body: multipart/form-data with a single ``file`` field (PDF, DOCX,
    TXT, or MD).

    Returns ``{job_id}`` immediately. Per-category extraction takes
    multiple LLM calls (minutes on a local model), so this is an ASYNC
    JOB — a synchronous response would risk HTTP timeouts and give no
    progress signal. The client polls ``GET /api/jobs/{job_id}`` (via the
    AsyncJobProgress component) for live per-category progress; the job's
    terminal ``result`` is the CVImportResult dict the preview UI renders.
    The CV is NOT saved to the vault — extraction reads an ephemeral temp
    file that's deleted when the job finishes.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="filename is required")

    # Service availability up front so we fail fast (before spawning a job).
    _ = _items_service(request)  # 503 if items service not wired
    agent = getattr(request.app.state, "agent", None)
    skill_loader = getattr(request.app.state, "skills", None)
    registry = getattr(request.app.state, "job_registry", None)
    activity = getattr(request.app.state, "activity_logger", None)
    if agent is None:
        raise HTTPException(
            status_code=503,
            detail={"error": "agent_unavailable", "message": "Agent service is not wired."},
        )
    if registry is None:
        raise HTTPException(
            status_code=503,
            detail={"error": "job_registry_unavailable", "message": "Job registry is not wired."},
        )

    try:
        from agntspace.career.cv_import import parse_cv_per_category  # noqa: F401 — import-check
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=503,
            detail={"error": "cv_import_unavailable", "message": f"CV importer unavailable: {exc}"},
        ) from exc

    # Persist the upload to an ephemeral temp file the background job reads.
    suffix = Path(file.filename).suffix.lower() or ".bin"
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", delete=False, suffix=suffix, prefix="cv-import-",
        ) as tmp:
            shutil.copyfileobj(file.file, tmp)
            tmp_path = Path(tmp.name)
    finally:
        await file.close()

    job = await registry.create(
        kind="cv_import_preview",
        details={"filename": file.filename},
    )
    # Fire-and-forget; the worker owns the temp-file lifecycle + result.
    asyncio.create_task(
        _run_cv_import_job(
            job_id=job.job_id,
            tmp_path=tmp_path,
            filename=file.filename,
            agent=agent,
            skill_loader=skill_loader,
            registry=registry,
            activity=activity,
        )
    )
    return {"job_id": job.job_id, "kind": "cv_import_preview"}


@router.post("/items/import-cv/commit")
async def cv_import_commit(
    payload: CVImportCommitRequest,
    request: Request,
) -> dict[str, Any]:
    """Create items from the user-approved preview subset.

    Each entry becomes one ``career/items/<category>/<slug>.md`` file via
    ``CareerItemsService.create_item``. Slug collisions get numeric
    suffixes per the existing item-creation contract.

    Per-item failures are captured in ``errors`` and never abort the
    batch. The user sees a per-row outcome in the UI: created (with the
    new slug), failed (with reason). Mirrors the bulk-categorize batch
    pattern from finance.
    """
    from agntspace.career.items import derive_item_slug

    svc = _items_service(request)
    if not payload.items:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "empty_import",
                "message": "items[] is required and must contain at least one entry.",
            },
        )

    # Dedup re-imports: an item whose derived slug already exists on disk is
    # SKIPPED, not re-created. Without this, create_item's collision-suffix
    # turns every re-import of the same CV into foo / foo-2 / foo-3 dupes.
    # The existing-slug set is snapshotted ONCE per category BEFORE the batch
    # so intra-batch same-title items still get create_item's -2 suffix
    # (two genuinely-distinct projects sharing a title stay distinct).
    existing_cache: dict[str, set[str]] = {}

    def _existing(cat: str) -> set[str]:
        if cat not in existing_cache:
            try:
                existing_cache[cat] = svc.existing_slugs(cat)
            except Exception:  # noqa: BLE001
                existing_cache[cat] = set()
        return existing_cache[cat]

    created: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    for entry in payload.items:
        # Pre-check: does an item with this slug already exist? (Cheap glob.)
        try:
            slug = derive_item_slug(entry.title)
        except ValueError:
            slug = ""
        if slug and slug in _existing(entry.category):
            skipped.append({
                "title": entry.title,
                "category": entry.category,
                "slug": slug,
                "reason": "already_exists",
            })
            continue
        try:
            result = await run_sync_service(svc.create_item, 
                category=entry.category,
                title=entry.title,
                body=entry.body,
                frontmatter_fields=entry.frontmatter,
            )
            created.append(result)
        except KeyError as exc:
            errors.append({
                "title": entry.title,
                "category": entry.category,
                "reason": "unknown_category",
                "message": str(exc),
            })
        except ValueError as exc:
            errors.append({
                "title": entry.title,
                "category": entry.category,
                "reason": "invalid_item",
                "message": str(exc),
            })
        except Exception as exc:  # noqa: BLE001 — fail-soft per architectural rule
            errors.append({
                "title": entry.title,
                "category": entry.category,
                "reason": "write_failed",
                "message": str(exc),
            })

    return {
        "created": created,
        "errors": errors,
        "skipped": skipped,
        "created_count": len(created),
        "error_count": len(errors),
        "skipped_count": len(skipped),
        "total_requested": len(payload.items),
    }


# ── Summary (2026-07-02, Rule-25 agent parity) ──────────────────────


@router.get("/summary")
async def career_summary(request: Request) -> dict:
    """Pipeline aggregation — listings/applications by status, coverage
    dates, recent activity, item counts.

    Thin wrapper over ``build_career_summary`` — the SAME helper the
    ``career_summary`` agent tool uses, so the number the agent quotes in
    chat and the number this route serves can never disagree (Rule 20 /
    Rule 25 shared-path corollary).
    """
    from agntspace.career.summary import build_career_summary

    return build_career_summary(
        getattr(request.app.state, "career", None),
        getattr(request.app.state, "career_items", None),
    )

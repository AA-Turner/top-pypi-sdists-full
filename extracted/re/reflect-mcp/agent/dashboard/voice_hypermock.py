# @scry.entry
# id: code.voice-hypermock~fbc3a1d2
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:hypermock", "hypermock", "topic:voice", "voice", "topic:overseer", "overseer", "scope:dashboard", "dashboard"]
# summary: >
#   The dashboard's side of reflect hypermock: the Overseer's hypermock tool
#   (starts the mock the way `reflect hypermock --detach` does and answers at
#   once), and the routes the Overseer chat draws mock cards from. GET
#   /voice/hypermock/recent?page= lists the originator side's mocks and notes
#   the page their browser has open (the theme's third guess); GET
#   /voice/hypermock/job/{id} adds the finished HTML for the sandboxed frame;
#   POST /voice/hypermock runs the tool for calls whose tools run in the page.
#   Also: hypermock tool, inline widget, chat card, still making it, open page.
# rationale: >
#   The Overseer and the chat call the command and add nothing of their own
#   (question 944); a voice turn cannot wait 30 seconds, so the tool detaches.
# applies: changing the Overseer's hypermock tool or the chat's mock cards
# seeded_questions:
#   - "How does the Overseer make a hypermock?"
#   - "Where does the chat's hypermock card get its HTML?"
# @scry.entry.end
"""Hypermock for the Overseer and the chat."""
from __future__ import annotations

import logging

from fastapi import Request
from fastapi.responses import JSONResponse

from agent.lib import hypermock as hm
from agent.lib.root import resolve_project_root

_log = logging.getLogger(__name__)

_PUBLIC = ("id", "request", "size", "status", "theme", "seconds", "error", "note",
           "scry_path", "preview_path", "created", "created_ts")

TOOL = {
    "name": "hypermock",
    "description": (
        "Makes a rough UI mock in about half a minute with one fast model call, "
        "drawn in the product's colours. Use THIS tool, never ask_reflect, when "
        "the originator asks for a quick mock, a hypermock, or to see roughly "
        "what a button, card, panel or page would look like. For careful mocks "
        "or several options use ask_reflect. It answers at once, while the mock "
        "is still being made: say only the say text."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "request": {"type": "string",
                        "description": "What to mock, in the originator's words."},
            "product": {"type": "string",
                        "description": "Only when they name the product, e.g. iris or stagebase."},
            "size": {"type": "string", "enum": ["widget", "page"],
                     "description": "Only when they say a small piece or a whole page."},
        },
        "required": ["request"],
    },
}


def public(job: dict) -> dict:
    return {k: job.get(k) for k in _PUBLIC}


def tool(root, args: dict, spawn=None) -> dict:
    """Start a mock for the Overseer and answer while it is being made."""
    args = args if isinstance(args, dict) else {}
    request = str(args.get("request") or "").strip()
    size = str(args.get("size") or "").strip().lower() or None
    product = str(args.get("product") or "").strip() or None
    if not request:
        return {"status": "refused", "say": "Say what to mock."}
    try:
        try:
            job = hm.start(root, request, product=product, size=size, caller="overseer")
        except hm.ht.UnknownProduct:
            # A product name heard wrong: let the order of guesses decide.
            job = hm.start(root, request, size=size, caller="overseer")
        (spawn or hm.spawn)(root, job["id"])
    except Exception as exc:  # noqa: BLE001 — a tool must answer in words
        _log.exception("hypermock tool failed")
        return {"status": "failed", "say": f"I could not start the mock: {type(exc).__name__}."}
    where = ("It will show here in the chat." if job["size"] == "widget"
             else "It is a full page, so its link will also land in your inbox.")
    return {"status": "making", "mock_id": job["id"], "size": job["size"], "theme": job["theme"],
            "say": f"Making it now. {where}"}


def register_routes(app, authed_fn, denied_fn) -> None:
    @app.get("/voice/hypermock/recent")
    def voice_hypermock_recent(request: Request):
        if not authed_fn(request):
            return denied_fn(request)
        root = resolve_project_root()
        page = request.query_params.get("page") or ""
        if page and not page.startswith("/voice"):
            hm.note_open_page(root, page)
        return JSONResponse({"mocks": [public(j) for j in hm.recent_jobs(root)]},
                            headers={"Cache-Control": "no-store"})

    @app.get("/voice/hypermock/job/{job_id}")
    def voice_hypermock_job(request: Request, job_id: str):
        if not authed_fn(request):
            return denied_fn(request)
        root = resolve_project_root()
        job = hm.get_job(root, job_id)
        if job is None:
            return JSONResponse({"error": "no such mock"}, status_code=404)
        html = hm.read_html(root, job_id) if job.get("status") == "done" else ""
        return JSONResponse({**public(job), "html": html}, headers={"Cache-Control": "no-store"})

    @app.post("/voice/hypermock")
    async def voice_hypermock_tool(request: Request):
        """The hypermock tool for a call whose tools run in the page."""
        if not authed_fn(request):
            return denied_fn(request)
        try:
            body = await request.json()
        except ValueError:
            body = {}
        import asyncio
        return JSONResponse(await asyncio.to_thread(tool, resolve_project_root(), body))

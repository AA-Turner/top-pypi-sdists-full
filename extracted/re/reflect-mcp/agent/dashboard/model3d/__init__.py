# @scry.entry
# id: code.model3d-routes~83756528
# kind: code
# status: active
# weight: 0.6
# tags: ["scope:dashboard", "dashboard", "topic:3d-models", "3d-models",
#        "stl", "3d-printing", "route:/api/model3d"]
# summary: >
#   The dashboard routes of the text-to-3D model maker: POST
#   /api/model3d/generate writes the code, GET /api/model3d/models lists
#   what was made, GET /api/model3d/worker.js serves the geometry worker
#   under a Content-Security-Policy that blocks all network access, so
#   generated code cannot use the reader's session. The page is static, in
#   agent/design/mocks/model3d/. All routes need a dashboard sign-in. Also:
#   model3d, 3D model maker, sandbox, web worker, STL.
# rationale: >
#   The routes are the only part of the maker that needs a dashboard
#   restart, and the worker's header is what contains the generated code.
# applies: >
#   changing the 3D model maker's API, its sandbox or where models are kept
# seeded_questions:
#   - "Where do the 3D model maker's routes live?"
#   - "How is generated 3D code sandboxed?"
# depends_on: ["code.model3d-generate~f9a885e1"]
# @scry.entry.end
"""Routes of the text-to-3D model maker."""
from __future__ import annotations

import asyncio
import json
import re
import secrets
import time
from pathlib import Path

from fastapi import Request
from fastapi.responses import FileResponse, JSONResponse

from agent.dashboard.model3d import generate as gen

WORKER = Path(__file__).with_name("worker.bundle.js")
# No 'self' and no connect-src: the code the worker runs can compute and post
# a mesh back, and nothing else.
WORKER_CSP = ("default-src 'none'; script-src 'unsafe-eval' "
              "'wasm-unsafe-eval'; connect-src 'none'")
STORE = Path("agent/runtime/state/model3d")
MAX_DESCRIPTION = 1000
MAX_CODE = 20000
MAX_LISTED = 20
_ID = re.compile(r"^\d{8}T\d{6}Z-[0-9a-f]{6}$")


def _error(status: int, text: str) -> JSONResponse:
    return JSONResponse({"error": text}, status_code=status)


def _save(root: Path, record: dict) -> str:
    ident = (time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
             + "-" + secrets.token_hex(3))
    folder = root / STORE
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{ident}.json").write_text(json.dumps({"id": ident, **record}))
    return ident


def _read(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def register_routes(app, authed, denied, root_fn) -> None:
    """authed(request) and denied(request) are the dashboard's own."""
    busy = asyncio.Semaphore(2)

    @app.get("/api/model3d/health")
    async def model3d_health(request: Request):
        if not authed(request):
            return denied(request)
        return JSONResponse({"ok": True})

    @app.get("/api/model3d/worker.js")
    async def model3d_worker(request: Request):
        if not authed(request):
            return denied(request)
        return FileResponse(WORKER, media_type="text/javascript", headers={
            "Content-Security-Policy": WORKER_CSP,
            "Cache-Control": "no-cache"})

    @app.post("/api/model3d/generate")
    async def model3d_generate(request: Request):
        if not authed(request):
            return denied(request)
        # A cross-site form cannot send this content type.
        if not request.headers.get("content-type", "").startswith(
                "application/json"):
            return _error(415, "Send JSON.")
        try:
            body = await request.json()
            description = str(body.get("description") or "").strip()
            code = str(body.get("code") or "")
            error = str(body.get("error") or "")[:600]
        except (ValueError, AttributeError):
            return _error(400, "Send JSON.")
        if not description:
            return _error(400, "Describe the part first.")
        if len(description) > MAX_DESCRIPTION or len(code) > MAX_CODE:
            return _error(400, "That is too long. Shorten the description.")
        if busy.locked():
            return _error(429, "Two models are already being made. Try again "
                               "in a moment.")
        root = Path(root_fn())
        async with busy:
            try:
                made = await asyncio.to_thread(
                    gen.generate, description, code, error, root=root)
            except gen.GenerateError as exc:
                return _error(502, str(exc))
        record = {"description": description, **made}
        record["id"] = _save(root, record)
        return JSONResponse(record)

    @app.get("/api/model3d/models")
    async def model3d_models(request: Request):
        if not authed(request):
            return denied(request)
        folder = Path(root_fn()) / STORE
        rows = []
        for path in sorted(folder.glob("*.json"), reverse=True)[:MAX_LISTED]:
            doc = _read(path)
            if doc:
                rows.append({"id": doc.get("id"),
                             "description": doc.get("description")})
        return JSONResponse({"models": rows})

    @app.get("/api/model3d/models/{ident}")
    async def model3d_model(request: Request, ident: str):
        if not authed(request):
            return denied(request)
        doc = (_read(Path(root_fn()) / STORE / f"{ident}.json")
               if _ID.match(ident) else None)
        return JSONResponse(doc) if doc else _error(404, "No such model.")

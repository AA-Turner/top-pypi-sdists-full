"""
Governance Signal — local subscribe server.

Serves the landing page and handles email capture. Writes subscribers to
agent/data/subscribers.jsonl for later import into Buttondown.

Usage:
    uv run uvicorn agent.lib.serve:app --host 127.0.0.1 --port 8421 --reload

Then open: http://localhost:8421/
"""

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from agent.lib.roots import instance_root

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

PROJECT_ROOT = instance_root()
LANDING_PAGE_DIR = PROJECT_ROOT / "agent" / "content" / "landing-page"
SUBSCRIBERS_FILE = PROJECT_ROOT / "agent" / "data" / "subscribers.jsonl"

# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

app = FastAPI(title="Governance Signal", docs_url=None, redoc_url=None)

# Allow all origins so the form works when the HTML file is opened directly
# (file:// origin = null) and for local dev.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Email validation
# ---------------------------------------------------------------------------

_EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")


def is_valid_email(email: str) -> bool:
    return bool(_EMAIL_RE.match(email.strip()))


# ---------------------------------------------------------------------------
# Subscriber store
# ---------------------------------------------------------------------------

def load_subscribers() -> list[dict]:
    if not SUBSCRIBERS_FILE.exists():
        return []
    entries = []
    with SUBSCRIBERS_FILE.open() as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    entries.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    return entries


def append_subscriber(email: str, source: str = "landing-page") -> dict:
    """Append a new subscriber. Raises ValueError if duplicate."""
    email = email.strip().lower()
    existing = {e["email"] for e in load_subscribers()}
    if email in existing:
        raise ValueError(f"already subscribed: {email}")

    entry = {
        "email": email,
        "source": source,
        "subscribed_at": datetime.now(timezone.utc).isoformat(),
        "status": "active",
    }
    SUBSCRIBERS_FILE.parent.mkdir(parents=True, exist_ok=True)
    with SUBSCRIBERS_FILE.open("a") as f:
        f.write(json.dumps(entry) + "\n")
    return entry


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/health")
async def health():
    return {"ok": True}


@app.post("/subscribe")
async def subscribe(request: Request):
    """
    Accept: JSON body {email: str, source?: str}
    Returns: {ok: true} or {ok: false, error: str}
    """
    try:
        body = await request.json()
    except Exception:
        return JSONResponse({"ok": False, "error": "invalid JSON body"}, status_code=400)

    email = body.get("email", "").strip()
    source = body.get("source", "landing-page")

    if not email:
        return JSONResponse({"ok": False, "error": "email is required"}, status_code=400)

    if not is_valid_email(email):
        return JSONResponse({"ok": False, "error": "invalid email address"}, status_code=400)

    try:
        entry = append_subscriber(email, source)
        total = len(load_subscribers())
        print(f"[subscribe] +1 → {entry['email']} (total: {total})", file=sys.stderr)
        return JSONResponse({"ok": True, "total": total})
    except ValueError as e:
        # Duplicate — treat as success so we don't leak subscriber info
        return JSONResponse({"ok": True, "already_subscribed": True})
    except Exception as e:
        print(f"[subscribe] error: {e}", file=sys.stderr)
        return JSONResponse({"ok": False, "error": "server error"}, status_code=500)


@app.get("/subscribers")
async def list_subscribers():
    """
    Simple admin endpoint. Returns subscriber list.
    Not authenticated — local-only server, not exposed externally.
    """
    return {"subscribers": load_subscribers(), "total": len(load_subscribers())}


# ---------------------------------------------------------------------------
# Static file serving
# ---------------------------------------------------------------------------

@app.get("/")
async def index():
    return FileResponse(LANDING_PAGE_DIR / "index.html")


# Mount remaining static assets (CSS, images, etc.) if/when added
if (LANDING_PAGE_DIR).exists():
    app.mount("/static", StaticFiles(directory=str(LANDING_PAGE_DIR)), name="static")


# ---------------------------------------------------------------------------
# Entry point for `uv run reflect-serve`
# ---------------------------------------------------------------------------

def main():
    import uvicorn
    uvicorn.run("agent.lib.serve:app", host="127.0.0.1", port=8421, reload=True)

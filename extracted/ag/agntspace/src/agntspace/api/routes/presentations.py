"""Open an existing presentation on the canvas.

Owner, 2026-09-11: *"the model is not even capable to display a presentation on
the right side in the canvas module as many other softwares do."* Six .pptx
files were in the vault and none could be opened: the deck preview built the
day before only covers a deck the agent creates in that moment.

One GET returns the same self-contained HTML the created-deck preview uses, so
the /files and project surfaces can hand it straight to
``showResultInDock({language: "html"})`` and the reader sees the deck beside
their chat. Read-only by construction — it opens a file, it never writes one.
"""
from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Request

from agntspace.agent.deck_reader import DeckReadError, read_deck

log = logging.getLogger(__name__)

router = APIRouter(prefix="/presentations", tags=["presentations"])

# What the reason codes mean to a caller, so the UI renders a sentence rather
# than a status number (Rule 26). 404 for "there is nothing there", 415 for
# "this is not a deck", 422 for "it is a deck and it is broken".
# The SENTENCE the user reads is strategy and comes from the reader's detail;
# only the protocol number is decided here.
_STATUS = {"not_found": 404, "unsupported_type": 415, "unreadable": 422, "reader_missing": 501}  # arch:deterministic — reason code to HTTP status is protocol mechanics


@router.get("/preview/{logical_path:path}")
async def preview_presentation(request: Request, logical_path: str) -> dict:
    """Render one vault .pptx as slide HTML for the canvas.

    ``logical_path`` is a vault logical path (``projects/<slug>/output/x.pptx``).
    Confinement is VaultPaths' job — ``resolve`` refuses anything outside the
    vault and ``PathEscape`` is mapped to 400 app-wide, so a traversal attempt
    is answered by the same handler every other route uses.
    """
    paths = getattr(request.app.state, "vault_paths", None)
    if paths is None:
        raise HTTPException(status_code=503, detail="Vault paths not wired")

    resolved = paths.resolve(logical_path)
    try:
        deck = read_deck(resolved)
    except DeckReadError as exc:
        raise HTTPException(
            status_code=_STATUS.get(exc.reason, 422),
            detail=exc.detail or exc.reason,
        ) from exc

    executor = getattr(request.app.state, "tool_executor", None)
    if executor is None or not hasattr(executor, "_render_deck_html"):
        # The renderer lives with the writer so a deck the agent MADE and a deck
        # it merely opened cannot drift into two different-looking things. With
        # no executor there is no second renderer to fall back on, and inventing
        # one here is exactly that drift.
        raise HTTPException(status_code=503, detail="The slide renderer is not available")

    html = executor._render_deck_html(  # noqa: SLF001
        None, deck["title"], deck["subtitle"], deck["slides"],
    )
    return {
        "id": f"deck:{logical_path}",
        "title": deck["title"],
        "path": logical_path,
        "slides": deck["slide_count"],
        "truncated": deck["truncated"],
        "html": html,
    }

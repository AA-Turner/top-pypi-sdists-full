"""Confined preview of a channel-filed attachment.

``GET /api/attachment/preview/{logical_path:path}`` — the bytes of ONE
image or PDF a channel filed into the vault, addressed by logical path.

Why a second file-serving route beside ``/api/finance/photo/{filename}``:
that one resolves a bare filename inside ``finance/`` only, so a photo the
attachment router filed under ``projects/<slug>/inbox`` or
``memory/open-loop-attachments`` had no URL the web chat could load, and
the Telegram mirror fell back to naming the file as text. This route
serves the same kind of file from every root a channel files into, through
one resolver (``vault/attachment_preview.py``) that allowlists the roots
and confines every branch (threat-model §9.9). The finance route is
untouched; the finance roots are in the allowlist as well.

Status vocabulary: 404 = unknown root OR no such file (the endpoint never
confirms what exists outside the allowlist); 400 = traversal
(``PathEscape``, mapped app-wide in ``create_app``); 415 = not an image /
PDF; 503 = vault not wired.

A GET with no side effects: not contract-gated (the middleware gates write
methods), no Rule-13 event (a bubble loading its image is rendering, not a
user action), no UI button (Rule 24 covers mutations — the chat bubble IS
the consumer, via the ``attachments`` rows ``memory/conversation.py``
serializes).
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse

from agntspace.vault.attachment_preview import (
    PreviewNotAllowed,
    PreviewNotFound,
    UnsupportedPreviewType,
    resolve_attachment_preview,
)

log = logging.getLogger(__name__)

router = APIRouter(prefix="/attachment", tags=["attachment"])


@router.get("/preview/{logical_path:path}")
async def preview_attachment(request: Request, logical_path: str) -> FileResponse:
    """Serve one image / PDF a channel filed into the vault, by logical path."""
    paths = getattr(request.app.state, "vault_paths", None)
    if paths is None:
        raise HTTPException(status_code=503, detail="Vault paths not wired")
    try:
        resolved = resolve_attachment_preview(paths, logical_path)
    except UnsupportedPreviewType as exc:
        raise HTTPException(
            status_code=415,
            detail=f"Only images and PDFs can be previewed, not {exc.suffix or 'a file with no extension'}",
        ) from exc
    except (PreviewNotAllowed, PreviewNotFound) as exc:
        # One answer for "not an allowed root" and "no such file" — the
        # endpoint must not confirm what exists outside the allowlist.
        raise HTTPException(status_code=404, detail="Attachment not found") from exc
    # ``PathEscape`` is deliberately NOT caught here: ``create_app`` maps it
    # to 400 app-wide, and catching it per route is how that handler goes
    # unexercised (and how one route ends up answering 500 while another
    # answers 403 for the same probe).
    from agntspace.api.private_access import require_visible_file
    require_visible_file(request, resolved.path)
    return FileResponse(
        path=str(resolved.path),
        media_type=resolved.media_type,
        headers={
            "Cache-Control": "private, max-age=300",
            # The media type comes from the closed suffix table; never let
            # the browser second-guess it from the bytes.
            "X-Content-Type-Options": "nosniff",
        },
    )

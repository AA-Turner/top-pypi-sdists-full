"""Materialize web-chat attachments onto the vault delivery path.

Telegram files bytes to a destination inbox and calls
``AttachmentRouter.record_delivery`` before the agent ever sees the turn.
Web chat historically only kept base64 in message provenance and ran a
vision describe — so ``route_attachment(when="last")`` always returned
``no_recent_attachment``, and a ``when="next"`` directive was never
consumed when the image arrived in the same conversation.

This module is the shared delivery half for the websocket path: decode,
resolve route (directive → caption → default; no LLM intent tier here —
the chat agent still owns judgment calls), write bytes, record delivery.
Same conversation id the tool loop uses, so ``when="last"`` can re-file.
"""

from __future__ import annotations

import base64
import logging
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

# Closed MIME → extension map — mirrors Telegram's receipt/document set so
# a web upload of the same bytes lands with a recognisable suffix.
_MIME_EXT = {  # arch:deterministic — MIME → extension for the closed attachment set
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/heic": ".heic",
    "image/heif": ".heic",
    "image/webp": ".webp",
    "image/gif": ".gif",
    "application/pdf": ".pdf",
}

_DEFAULT_EXT = ".bin"  # arch:deterministic — unknown MIME still gets a file on disk


def web_delivery_id(conversation_id: str) -> str:
    """Compact alnum id used in web attachment filenames.

    Must stay in lockstep with
    :meth:`AttachmentRouter._delivery_filename_prefix` so disk recovery
    finds what this module wrote after a restart.
    """
    compact = re.sub(r"[^a-zA-Z0-9]", "", str(conversation_id or ""))
    return compact[:16] if compact else ""


def ext_for_media_type(media_type: str) -> str:
    mt = str(media_type or "").strip().lower().split(";")[0].strip()
    return _MIME_EXT.get(mt, _DEFAULT_EXT)


@dataclass(frozen=True)
class MaterializedAttachment:
    """One web attachment written to a vault inbox + recorded for re-file."""

    filename: str
    logical_path: str
    destination: str
    target: str
    target_label: str
    source: str  # directive | lock | caption | caption_name | default


def resolve_web_route(
    router: Any,
    *,
    conversation_id: str,
    caption: str,
    candidates: dict[str, list[dict]] | None = None,
) -> tuple[str, str, str, str]:
    """``(destination, target, target_label, source)`` for a web attachment.

    Walks the router's ``resolution_order`` but skips the LLM ``intent``
    tier — web chat already has the agent in-loop for judgment. Consuming
    a directive here is what makes ``when="next"`` one-shot on web the
    same way Telegram's ``_resolve_route`` does.
    """
    conv = str(conversation_id or "").strip()
    if router is None:
        return ("finance", "", "", "default")
    try:
        for step in router.resolution_order():
            if step == "directive":
                directive = router.consume_directive(conv)
                if directive is not None:
                    return (
                        directive.destination,
                        directive.target,
                        directive.target_label,
                        "lock" if directive.sticky else "directive",
                    )
            elif step == "caption" and str(caption or "").strip():
                hit = router.classify_caption(
                    caption, conversation_id=conv, candidates=candidates or {},
                )
                if hit is not None:
                    return (
                        hit.destination,
                        hit.target,
                        hit.target_label,
                        hit.source or "caption",
                    )
            elif step == "intent":
                # Deliberately skipped on the websocket path — the chat
                # agent + route_attachment(when="last") own corrections.
                continue
            elif step == "default":
                break
        return (router.default_destination(), "", "", "default")
    except Exception:
        log.exception("Web attachment route resolution failed — defaulting to finance")
        return ("finance", "", "", "default")


def materialize_web_attachments(
    *,
    conversation_id: str,
    caption: str,
    attachments: list[dict],
    router: Any,
    vault_paths: Any,
    candidates: dict[str, list[dict]] | None = None,
    max_attachments: int = 6,
) -> list[MaterializedAttachment]:
    """Decode web WS attachments, file them, record each delivery.

    Best-effort per attachment: a single decode/write failure is logged and
    skipped so the chat turn still proceeds. An unwired router or vault
    paths returns an empty list (vision-only path unchanged).
    """
    if router is None or vault_paths is None:
        return []
    conv = str(conversation_id or "").strip()
    if not conv:
        return []
    compact = web_delivery_id(conv)
    if not compact:
        return []

    destination, target, target_label, source = resolve_web_route(
        router,
        conversation_id=conv,
        caption=caption,
        candidates=candidates,
    )
    # open_loop needs reader/writer capture wiring the WS path does not
    # have — refuse up front the way Telegram does, fall to default.
    if destination == "open_loop":
        destination = router.default_destination()
        target, target_label, source = "", "", "default"

    if destination == "finance":
        logical_dir = "finance/inbox"
    else:
        logical_dir = router.inbox_path(destination, target)

    try:
        inbox_path: Path = Path(vault_paths.resolve(logical_dir))
    except Exception:
        log.exception("Could not resolve web attachment inbox %s", logical_dir)
        return []
    try:
        inbox_path.mkdir(parents=True, exist_ok=True)
    except OSError:
        log.exception("Could not create web attachment inbox %s", inbox_path)
        return []

    out: list[MaterializedAttachment] = []
    timestamp = datetime.now(UTC).strftime("%Y-%m-%d_%H%M%S")
    for idx, raw in enumerate(attachments[: max(0, int(max_attachments))]):
        if not isinstance(raw, dict):
            continue
        b64 = str(raw.get("data") or "").strip()
        if not b64:
            continue
        try:
            data = base64.b64decode(b64, validate=False)
        except Exception:
            log.warning("web attachment #%s: base64 decode failed", idx)
            continue
        if not data:
            continue
        ext = ext_for_media_type(str(raw.get("media_type") or ""))
        stem = f"web-{compact}-{timestamp}"
        if idx:
            stem = f"{stem}-{idx}"
        target_file = inbox_path / f"{stem}{ext}"
        seq = 1
        while target_file.exists():
            target_file = inbox_path / f"{stem}-{seq}{ext}"
            seq += 1
        try:
            target_file.write_bytes(data)
        except OSError:
            log.exception("Failed to write web attachment to %s", target_file)
            continue
        filename = target_file.name
        logical_path = f"{logical_dir}/{filename}"
        try:
            router.record_delivery(
                conv,
                filename=filename,
                logical_path=logical_path,
                destination=destination,
                target=target,
                draft_id="",
                caption=str(caption or ""),
            )
        except Exception:
            log.debug("Failed to record web attachment delivery", exc_info=True)
        log.info(
            "Web attachment %s → %s (destination=%s target=%s via %s)",
            filename, logical_dir, destination, target or "-", source,
        )
        out.append(MaterializedAttachment(
            filename=filename,
            logical_path=logical_path,
            destination=destination,
            target=target,
            target_label=target_label,
            source=source,
        ))
    return out


def file_web_attachments_to(
    *,
    conversation_id: str,
    attachments: list[dict],
    router: Any,
    vault_paths: Any,
    destination: str,
    target: str = "",
    target_label: str = "",
    caption: str = "",
    max_attachments: int = 6,
) -> list[MaterializedAttachment]:
    """File web attachment bytes to an explicit destination (tool recovery).

    Used when ``route_attachment(when="last")`` has no delivery ledger row
    but the turn still carries base64 in message provenance — the pre-fix
    and ledger-miss failure mode. Does not re-run caption/directive
    resolution; the tool already chose the destination.
    """
    if router is None or vault_paths is None:
        return []
    conv = str(conversation_id or "").strip()
    dest = str(destination or "").strip().lower()
    if not conv or not dest:
        return []
    compact = web_delivery_id(conv)
    if not compact:
        return []
    if dest == "finance":
        logical_dir = "finance/inbox"
    else:
        logical_dir = router.inbox_path(dest, target)
    try:
        inbox_path = Path(vault_paths.resolve(logical_dir))
    except Exception:
        log.exception("Could not resolve explicit web attachment inbox %s", logical_dir)
        return []
    try:
        inbox_path.mkdir(parents=True, exist_ok=True)
    except OSError:
        log.exception("Could not create explicit web attachment inbox %s", inbox_path)
        return []

    out: list[MaterializedAttachment] = []
    timestamp = datetime.now(UTC).strftime("%Y-%m-%d_%H%M%S")
    for idx, raw in enumerate(attachments[: max(0, int(max_attachments))]):
        if not isinstance(raw, dict):
            continue
        b64 = str(raw.get("data") or "").strip()
        if not b64:
            continue
        try:
            data = base64.b64decode(b64, validate=False)
        except Exception:
            log.warning("web attachment recovery #%s: base64 decode failed", idx)
            continue
        if not data:
            continue
        ext = ext_for_media_type(str(raw.get("media_type") or ""))
        stem = f"web-{compact}-{timestamp}"
        if idx:
            stem = f"{stem}-{idx}"
        target_file = inbox_path / f"{stem}{ext}"
        seq = 1
        while target_file.exists():
            target_file = inbox_path / f"{stem}-{seq}{ext}"
            seq += 1
        try:
            target_file.write_bytes(data)
        except OSError:
            log.exception("Failed to write recovered web attachment to %s", target_file)
            continue
        filename = target_file.name
        logical_path = f"{logical_dir}/{filename}"
        try:
            router.record_delivery(
                conv,
                filename=filename,
                logical_path=logical_path,
                destination=dest,
                target=str(target or ""),
                draft_id="",
                caption=str(caption or ""),
            )
        except Exception:
            log.debug("Failed to record recovered web attachment delivery", exc_info=True)
        out.append(MaterializedAttachment(
            filename=filename,
            logical_path=logical_path,
            destination=dest,
            target=str(target or ""),
            target_label=str(target_label or ""),
            source="tool_recovery",
        ))
    return out

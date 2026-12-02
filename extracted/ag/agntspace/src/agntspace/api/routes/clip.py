"""POST /api/clip — receive web clips from the AgntSpace web-clipper browser
extension and write them into ``agntspace-inbox/clip-<timestamp>.md``.

Captured payload (all optional except url):
    url:         the page URL (required)
    title:       the page title
    note:        user-supplied annotation
    selection:   the text the user had selected when clipping
    content:     the readable body extracted in-page (markdown-ish)
    captured_at: ISO-8601 timestamp from the extension

Output frontmatter:
    title, source_url, clipped_at, clipper, note

The file lands in the global vault inbox; the inbox watcher picks it up
within ~30s and routes it through the standard ingest pipeline → main
KB by default.

Screenshots (2026-09-10): the extension's *Screenshot an area* sends the
same payload plus ``screenshot`` — a base64 PNG of the region the user
dragged out, with its size and the rectangle. The route writes the PNG as
``inbox/clip-<timestamp>.png`` and the markdown beside it EMBEDS the image
(``![…](clip-<timestamp>.png)``) — that is the inbox watcher's convention
for images (a markdown that references an image carries the context, and
the image travels with it; a bare PNG is described by the vision model
alone). The bytes are untrusted: decoded with validation, capped, and
accepted only with the PNG signature; the file name is the server's, never
the client's. Same shape as the Outlook add-in's attachments.

Stage E4 (v3.5 — 2026-04-27 night).
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import logging
import re
from asyncio import Lock
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

import frontmatter
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from agntspace.skills.references import parse_manifest
from agntspace.vault.reader import dump_frontmatter

log = logging.getLogger(__name__)

router = APIRouter(prefix="/clip", tags=["web-clipper"])
_reference_write_lock = Lock()


# Regex pulled out of the request body so a malicious page can't smuggle
# YAML frontmatter into the file via title/note injection.
_FRONTMATTER_BREAK_RE = re.compile(r"^[\s]*---[\s]*$", re.MULTILINE)


# A cropped region PNG above this is refused with the limit in the message;
# the extension refuses the same figure before uploading. 12 MB covers a full
# 4K viewport at 2× in practice.
MAX_SCREENSHOT_BYTES = 12 * 1024 * 1024
_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


class ScreenshotPayload(BaseModel):
    """The region the user dragged out, as the extension captured it."""

    png_base64: str = Field(..., min_length=1, max_length=17_000_000)  # base64 of ≤ 12 MB + slack
    width: int = Field(..., ge=1, le=20_000)   # device pixels of the cropped image
    height: int = Field(..., ge=1, le=20_000)
    rect: dict = Field(default_factory=dict)   # {x, y, width, height} in CSS px — informational
    device_pixel_ratio: float = Field(1.0, ge=0.1, le=10.0)
    viewport: dict | None = None


class ClipRequest(BaseModel):
    url: str = Field(..., min_length=1, max_length=4096)
    title: str = Field("", max_length=512)
    note: str = Field("", max_length=4096)
    selection: str = Field("", max_length=20_000)
    content: str = Field("", max_length=200_000)
    captured_at: str = Field("", max_length=64)
    screenshot: ScreenshotPayload | None = None
    reference_skill: str = Field("", max_length=200)


def decode_screenshot(shot: ScreenshotPayload) -> bytes:
    """The PNG bytes of a screenshot payload, or an HTTPException that says
    exactly why not — bad base64 (400), over the cap (413, the limit named),
    not a PNG (415). Nothing is written before this passes."""
    try:
        data = base64.b64decode(shot.png_base64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise HTTPException(status_code=400, detail="screenshot is not valid base64") from exc
    if not data:
        raise HTTPException(status_code=400, detail="screenshot is empty")
    if len(data) > MAX_SCREENSHOT_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"screenshot is {len(data) / 1048576:.1f} MB; the limit is {MAX_SCREENSHOT_BYTES // 1048576} MB — select a smaller area",
        )
    if not data.startswith(_PNG_SIGNATURE):
        raise HTTPException(status_code=415, detail="screenshot is not a PNG")
    return data


def _strip_frontmatter_breaks(text: str) -> str:
    """Defang any inline ``---`` lines in clipped content so they can't
    accidentally close the file's frontmatter block.

    Replaces standalone ``---`` lines with ``— —`` (em-dashes) — visually
    similar but unambiguous to the YAML parser. Conservative: only
    matches lines that are EXACTLY ``---`` (with optional whitespace).
    """
    return _FRONTMATTER_BREAK_RE.sub("— —", text)


def _format_clip(body: ClipRequest, image_name: str = "") -> tuple[str, str]:
    """Return ``(filename, file_content)`` for a clip.

    Filename: ``clip-<YYYYmmdd-HHMMSS>.md`` in UTC. Stable, sortable,
    timezone-agnostic. With ``image_name`` (a screenshot saved beside the
    markdown) the body embeds the image and the frontmatter says so.
    """
    now_utc = datetime.now(UTC)
    timestamp_compact = now_utc.strftime("%Y%m%d-%H%M%S")
    filename = f"clip-{timestamp_compact}.md"

    # Frontmatter — every field gets the safe-yaml-string treatment.
    title = body.title or _hostname_fallback(body.url)
    captured = body.captured_at.strip() or now_utc.isoformat().replace("+00:00", "Z")

    # Web-clipper input is untrusted. title/note used to be hardened by a
    # local _safe_yaml_string() while source_url and clipped_at were
    # interpolated RAW and unquoted — and ClipRequest types both as plain str
    # (no HttpUrl, no format validator), so a hostile payload could smuggle a
    # '\n---\n' through either. Per-field hand-escaping is the bug: it only
    # protects the fields someone remembered. The emitter covers all of them.
    fm: dict = {
        "title": title,
        "source_url": body.url,
        "clipped_at": captured,
        "clipper": "web-extension",
    }
    if body.note:
        fm["note"] = body.note
    shot = body.screenshot if image_name else None
    if shot is not None:
        fm["kind"] = "screenshot"
        fm["image"] = image_name
        fm["screenshot"] = {
            "width": shot.width,
            "height": shot.height,
            "device_pixel_ratio": shot.device_pixel_ratio,
            "rect": {k: shot.rect.get(k) for k in ("x", "y", "width", "height") if k in shot.rect},
        }

    # Body — note first (user's intent for saving), then the screenshot
    # (embedded — the watcher carries a referenced image with its markdown),
    # then full content, then selection block. Each section is a
    # clearly-labeled markdown heading so downstream parsers / users can
    # navigate.
    body_parts: list[str] = []
    if body.note:
        body_parts.append(_strip_frontmatter_breaks(body.note))
        body_parts.append("")
    if shot is not None:
        alt = _strip_frontmatter_breaks(title).replace("]", "").replace("[", "")
        body_parts.append(f"![Screenshot of {alt}]({image_name})")
        body_parts.append("")
        body_parts.append(f"_Screenshot of an area of <{body.url}>, {shot.width} × {shot.height} px, captured {captured}._")
        body_parts.append("")
    if body.content:
        body_parts.append(_strip_frontmatter_breaks(body.content))
        body_parts.append("")
    if body.selection:
        body_parts.append("## Selection")
        body_parts.append("")
        body_parts.append(
            "> "
            + _strip_frontmatter_breaks(body.selection).replace("\n", "\n> ")
        )
        body_parts.append("")
    if not body_parts:
        # No content captured — the link itself is still useful.
        body_parts.append(f"_Saved {captured} from <{body.url}>._")
        body_parts.append("")

    return filename, dump_frontmatter(fm, "\n".join(body_parts))


def _hostname_fallback(url: str) -> str:
    """Cheap title fallback when the page didn't supply one — uses the
    URL's hostname + path so the user can see where it came from in the
    inbox listing."""
    m = re.match(r"https?://([^/]+)(/[^?#]*)?", url)
    if not m:
        return url[:120]
    host = m.group(1)
    path = (m.group(2) or "").rstrip("/")
    return f"{host}{path}"[:120] or host


# The web-clipper popup (extensions/web-clipper/popup.html) is this route's
# user-facing surface, installed from the /extension page. Previously
# allowlisted as "webhook: external service callback", which was wrong in both
# halves: no external service calls this, and the caller is a button the user
# clicks.
@router.post("")  # ui-exempt:external-client — web-clipper popup
async def clip(body: ClipRequest, request: Request) -> dict:
    """Receive a clip and write it to the vault inbox.

    Idempotent within a second resolution: re-posting the same clip
    inside one second produces a filename collision; we add a numeric
    suffix to keep both. Re-clipping after a second naturally produces
    a new file.
    """
    if body.reference_skill:
        return await _save_reference_clip(body, request)

    # Resolve the inbox path via VaultPaths so this works whether vault
    # is at ``~/Vault1`` or any user-chosen location.
    writer = getattr(request.app.state, "vault_writer", None)
    reader = getattr(request.app.state, "vault_reader", None)
    if writer is None or reader is None:
        raise HTTPException(status_code=503, detail="Vault not configured")

    # Decode + validate the screenshot BEFORE anything is named or written.
    image_bytes = decode_screenshot(body.screenshot) if body.screenshot is not None else b""

    filename, _ = _format_clip(body)
    stem = filename[:-3]  # strip .md
    exts = (".md", ".png") if image_bytes else (".md",)

    # Collision-safe — append numeric suffix if a same-second clip lands. A
    # screenshot needs BOTH names free, or two clips share one image.
    stem = _free_stem(reader, stem, exts)
    target_path = f"inbox/{stem}.md"
    image_path = f"inbox/{stem}.png" if image_bytes else ""
    if image_bytes:
        _, content = _format_clip(body, image_name=f"{stem}.png")
    else:
        _, content = _format_clip(body)

    try:
        if image_bytes:
            await writer.awrite_bytes(image_path, image_bytes, trust_reason="web_clipper")
        await writer.awrite(
            target_path, content, trust_reason="web_clipper",
        )
    except Exception as exc:  # noqa: BLE001
        log.exception("clip write failed: %s", exc)
        raise HTTPException(
            status_code=500, detail=f"Failed to save clip: {exc}",
        ) from exc

    # Activity event for Rule #13 — agent sees that a user clipped a
    # page in its world model.
    try:
        activity = getattr(request.app.state, "activity_logger", None)
        if activity is not None:
            label = body.title or _hostname_fallback(body.url)
            activity.log(
                category="user",
                action="web_clipped",
                summary=(f"Clipped a screenshot of: {label}" if image_bytes else f"Clipped: {label}"),
                details={
                    "url": body.url,
                    "path": target_path,
                    "kind": "screenshot" if image_bytes else "page",
                    "image_path": image_path,
                    "image_bytes": len(image_bytes),
                    "note_length": len(body.note),
                    "content_length": len(body.content),
                    "selection_length": len(body.selection),
                },
                importance="low",
            )
    except Exception:  # noqa: BLE001
        pass  # never break the clip path on a broken activity logger

    return {
        "ok": True,
        "path": target_path,
        "filename": target_path.split("/")[-1],
        "image_path": image_path,
    }


@router.get("/reference-skills")
async def reference_skills(request: Request) -> dict:
    """List mutable active skills that can own clipper references."""
    loader = getattr(request.app.state, "skills", None)
    if loader is None:
        raise HTTPException(status_code=503, detail="Skills not configured")
    items = []
    for skill in loader.skills.values():
        if not _reference_target_allowed(skill):
            continue
        manifest = skill.reference_manifest
        items.append({
            "name": skill.name,
            "title": skill.title or skill.name,
            "category": skill.category,
            "reference_count": len(manifest.files) if manifest else 0,
        })
    items.sort(key=lambda row: (row["title"].casefold(), row["name"]))
    return {"items": items}


def _reference_target_allowed(skill) -> bool:
    return bool(
        skill.status == "active"
        and skill.execution != "engine"
        and skill.category != "_meta"
        and not skill.signature
        and not skill.reference_errors
    )


def _safe_reference_slug(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")
    return (slug[:60].rstrip("-") or "web-clip")


def _format_reference_clip(body: ClipRequest, image_name: str = "") -> str:
    """Build the bounded source excerpt stored inside a skill library."""
    now_utc = datetime.now(UTC)
    captured = body.captured_at.strip() or now_utc.isoformat().replace("+00:00", "Z")
    title = body.title or _hostname_fallback(body.url)
    fm: dict = {
        "title": title,
        "source_url": body.url,
        "clipped_at": captured,
        "clipper": "web-extension",
        "kind": "reference",
    }
    if body.note:
        fm["note"] = body.note
    if image_name and body.screenshot is not None:
        fm["image"] = image_name
        fm["screenshot"] = {"width": body.screenshot.width, "height": body.screenshot.height}
    parts = [f"# {_strip_frontmatter_breaks(title)}", ""]
    if body.note:
        parts.extend([_strip_frontmatter_breaks(body.note), ""])
    if image_name:
        alt = _strip_frontmatter_breaks(title).replace("[", "").replace("]", "")
        parts.extend([f"![Screenshot of {alt}]({image_name})", ""])
    snippet = (body.selection.strip() or body.content.strip())[:20_000]
    if snippet:
        parts.extend(["## Snippet", "", _strip_frontmatter_breaks(snippet), ""])
    else:
        parts.extend([f"_Saved from <{body.url}>._", ""])
    return dump_frontmatter(fm, "\n".join(parts))


async def _save_reference_clip(body: ClipRequest, request: Request) -> dict:
    loader = getattr(request.app.state, "skills", None)
    writer = getattr(request.app.state, "vault_writer", None)
    if loader is None or writer is None:
        raise HTTPException(status_code=503, detail="Skills or vault not configured")
    image_bytes = decode_screenshot(body.screenshot) if body.screenshot is not None else b""

    async with _reference_write_lock:
        skill = loader.get_skill(body.reference_skill)
        if skill is None:
            raise HTTPException(status_code=404, detail="Reference skill not found")
        if not _reference_target_allowed(skill):
            raise HTTPException(status_code=409, detail="Skill cannot accept clipper references")

        skills_root = Path(loader.skills_dir).resolve()
        skill_md = (skills_root / skill.path).resolve()
        skill_dir = skill_md.parent
        try:
            if not skill_md.is_file() or not skill_md.is_relative_to(skills_root):
                raise ValueError
        except (OSError, ValueError):
            raise HTTPException(status_code=409, detail="Skill path is not contained") from None

        try:
            post = frontmatter.loads(skill_md.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError) as exc:
            raise HTTPException(status_code=409, detail=f"Skill manifest is unreadable: {exc}") from exc
        manifest, errors = parse_manifest(post.metadata)
        if errors:
            raise HTTPException(status_code=409, detail={"message": "Skill reference manifest is invalid", "errors": errors})
        rows = [] if manifest is None else [
            {
                "path": ref.path, "title": ref.title, "description": ref.description,
                "source": ref.source, "tags": list(ref.tags), "wildcard": ref.wildcard,
            }
            for ref in manifest.files
        ]
        if len(rows) >= 256:
            raise HTTPException(status_code=409, detail="Skill reference library has reached 256 items")

        stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S-%f")
        digest = hashlib.sha256(body.url.encode("utf-8")).hexdigest()[:8]
        stem = f"{stamp}-{_safe_reference_slug(body.title or urlsplit(body.url).hostname or 'web-clip')}-{digest}"
        ref_rel = f"references/clips/{stem}.md"
        image_rel = f"references/clips/{stem}.png" if image_bytes else ""
        row = {
            "path": ref_rel,
            "title": body.title or _hostname_fallback(body.url),
            "description": (body.note.strip() or f"Clipped excerpt from {urlsplit(body.url).hostname or 'the web'}")[:2000],
            "source": body.url[:2000],
            "tags": ["web-clipper", "screenshot" if image_bytes else ("selection" if body.selection else "page")],
            "wildcard": False,
        }

        raw_refs = post.metadata.get("references")
        nested = post.metadata.get("metadata")
        uses_flat = isinstance(raw_refs, dict)
        target_meta = post.metadata if uses_flat else (nested if isinstance(nested, dict) else {})
        existing_max = manifest.max_items if manifest is not None else 12
        target_meta["references"] = {"max_items": existing_max, "files": [row, *rows]}
        if not uses_flat:
            post.metadata["metadata"] = target_meta
        updated = frontmatter.dumps(post)
        _, validation_errors = parse_manifest(post.metadata)
        if validation_errors:
            raise HTTPException(status_code=500, detail={"message": "Generated reference manifest is invalid", "errors": validation_errors})

        skill_rel_dir = skill_dir.relative_to(skills_root).as_posix()
        vault_skill_root = f"system/skills/{skill_rel_dir}"
        written: list[Path] = []
        try:
            if image_bytes:
                written.append(await writer.awrite_bytes(f"{vault_skill_root}/{image_rel}", image_bytes, trust_reason="web_clipper_reference"))
            content = _format_reference_clip(body, Path(image_rel).name if image_rel else "")
            written.append(await writer.awrite(f"{vault_skill_root}/{ref_rel}", content, trust_reason="web_clipper_reference"))
            await writer.awrite(f"system/skills/{skill.path}", updated, trust_reason="web_clipper_reference")
        except Exception as exc:  # noqa: BLE001
            for path in written:
                try:
                    resolved = path.resolve()
                    if resolved.is_relative_to(skill_dir / "references"):
                        resolved.unlink(missing_ok=True)
                except OSError:
                    pass
            log.exception("reference clip write failed: %s", exc)
            raise HTTPException(status_code=500, detail=f"Failed to save reference clip: {exc}") from exc
        loader.load_all()

        try:
            activity = getattr(request.app.state, "activity_logger", None)
            if activity is not None:
                activity.log(
                    category="user",
                    action="web_clipped_reference",
                    summary=f"Clipped a reference into {skill.title or skill.name}",
                    details={
                        "url": body.url,
                        "skill": skill.name,
                        "path": ref_rel,
                        "image_path": image_rel,
                        "selection_length": len(body.selection),
                        "content_length": len(body.content),
                    },
                    importance="low",
                )
        except Exception:  # noqa: BLE001
            pass

    return {
        "ok": True,
        "destination": "reference",
        "skill": body.reference_skill,
        "path": ref_rel,
        "image_path": image_rel,
    }


def _free_stem(reader, stem: str, exts: tuple[str, ...]) -> str:
    """The first of ``stem``, ``stem-1``, ``stem-2``… whose every ``ext`` is
    free in the inbox; 409 after a hundred — pathological, never a spin."""
    if not any(reader.exists(f"inbox/{stem}{ext}") for ext in exts):
        return stem
    for suffix in range(1, 101):
        candidate = f"{stem}-{suffix}"
        if not any(reader.exists(f"inbox/{candidate}{ext}") for ext in exts):
            return candidate
    raise HTTPException(status_code=409, detail="Inbox collision suffix exhausted")

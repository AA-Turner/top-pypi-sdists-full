"""Add a reference to a skill's reference library (the ``references:``
manifest in its SKILL.md frontmatter).

One writer for every surface that adopts something as a reference: the web
clipper (``api/routes/clip.py``) and adopted video wild cards
(``video/approved.py``, VID1-05). The file goes under the vault copy of the
skill's ``references/<folder>/`` and a row is prepended to the manifest;
both are validated by :func:`agntspace.skills.references.parse_manifest`
before anything is written, and a failed write removes the files it made.
"""

from __future__ import annotations

import logging
import re
from asyncio import Lock
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import frontmatter

from agntspace.skills.references import parse_manifest

log = logging.getLogger(__name__)

__all__ = ["MAX_REFERENCES", "ReferenceLibraryError", "add_reference", "reference_target_allowed", "safe_slug"]

MAX_REFERENCES = 256
_write_lock = Lock()


class ReferenceLibraryError(Exception):
    def __init__(self, status: int, detail: Any) -> None:
        super().__init__(str(detail))
        self.status = status
        self.detail = detail


def reference_target_allowed(skill: Any) -> bool:
    """Whether a skill may take references: active, dispatched or
    instructional, not a harness skill, not signed, with a valid manifest."""
    return bool(
        skill.status == "active"
        and skill.execution != "engine"
        and skill.category != "_meta"
        and not skill.signature
        and not skill.reference_errors
    )


def safe_slug(value: str, fallback: str = "reference") -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")
    return slug[:60].rstrip("-") or fallback


async def add_reference(loader: Any, writer: Any, skill_name: str, *, folder: str, stem: str, title: str,
                        description: str, source: str, tags: list[str], content: str, image: bytes = b"",
                        image_ext: str = ".png", trust_reason: str) -> dict[str, str]:
    """Write ``references/<folder>/<stem>.md`` (and an image beside it) into
    the vault copy of ``skill_name`` and prepend it to the manifest.

    ``content`` is the reference file's full text; when ``image`` is given,
    ``{image}`` in it is replaced by the image's file name."""
    async with _write_lock:
        skill = loader.get_skill(skill_name)
        if skill is None:
            raise ReferenceLibraryError(404, "Reference skill not found")
        if not reference_target_allowed(skill):
            raise ReferenceLibraryError(409, "Skill cannot accept references")

        skills_root = Path(loader.skills_dir).resolve()
        skill_md = (skills_root / skill.path).resolve()
        skill_dir = skill_md.parent
        try:
            if not skill_md.is_file() or not skill_md.is_relative_to(skills_root):
                raise ValueError
        except (OSError, ValueError):
            raise ReferenceLibraryError(409, "Skill path is not contained") from None
        try:
            post = frontmatter.loads(skill_md.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, ValueError) as exc:
            raise ReferenceLibraryError(409, f"Skill manifest is unreadable: {exc}") from exc
        manifest, errors = parse_manifest(post.metadata)
        if errors:
            raise ReferenceLibraryError(409, {"message": "Skill reference manifest is invalid", "errors": errors})
        rows = [] if manifest is None else [
            {"path": ref.path, "title": ref.title, "description": ref.description, "source": ref.source,
             "tags": list(ref.tags), "wildcard": ref.wildcard}
            for ref in manifest.files
        ]
        if len(rows) >= MAX_REFERENCES:
            raise ReferenceLibraryError(409, f"Skill reference library has reached {MAX_REFERENCES} items")

        ref_rel = f"references/{folder}/{stem}.md"
        image_rel = f"references/{folder}/{stem}{image_ext}" if image else ""
        if any(r["path"] == ref_rel for r in rows):
            return {"skill": skill.name, "path": ref_rel, "image_path": image_rel, "added": "no"}
        row = {"path": ref_rel, "title": title[:200], "description": description[:2000], "source": source[:2000],
               "tags": tags, "wildcard": False}
        raw_refs = post.metadata.get("references")
        nested = post.metadata.get("metadata")
        uses_flat = isinstance(raw_refs, dict)
        target_meta = post.metadata if uses_flat else (nested if isinstance(nested, dict) else {})
        existing_max = manifest.max_items if manifest is not None else 12
        target_meta["references"] = {"max_items": existing_max, "files": [row, *rows]}
        if not uses_flat:
            post.metadata["metadata"] = target_meta
        _, validation_errors = parse_manifest(post.metadata)
        if validation_errors:
            raise ReferenceLibraryError(500, {"message": "Generated reference manifest is invalid",
                                              "errors": validation_errors})
        updated = frontmatter.dumps(post)

        vault_skill_root = f"system/skills/{skill_dir.relative_to(skills_root).as_posix()}"
        written: list[Path] = []
        try:
            if image:
                written.append(await writer.awrite_bytes(f"{vault_skill_root}/{image_rel}", image,
                                                         trust_reason=trust_reason))
            body = content.replace("{image}", Path(image_rel).name) if image else content
            written.append(await writer.awrite(f"{vault_skill_root}/{ref_rel}", body, trust_reason=trust_reason))
            await writer.awrite(f"system/skills/{skill.path}", updated, trust_reason=trust_reason)
        except Exception as exc:
            for path in written:
                try:
                    resolved = Path(path).resolve()
                    if resolved.is_relative_to(skill_dir / "references"):
                        resolved.unlink(missing_ok=True)
                except OSError:
                    pass
            log.exception("reference write into %s failed: %s", skill_name, exc)
            raise ReferenceLibraryError(500, f"Failed to save the reference: {exc}") from exc
        loader.load_all()
        return {"skill": skill.name, "path": ref_rel, "image_path": image_rel, "added": "yes",
                "stamp": datetime.now(UTC).isoformat(timespec="seconds")}

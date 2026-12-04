"""Approved work (VID1-05): visuals and effects the person kept, saved with
their spec, a still and the words they sat on, and retrieved for similar
passages in later drafts.

* **What counts as approved.** An overlay or effect still in the edit when a
  render passes verification. A suggestion the person kept is an approval of
  it; one they made or changed is their own work. Both are saved, marked
  ``kept`` or ``made`` so the difference stays visible. Nothing that failed a
  render is saved, and a render with a cropped frame saves nothing (its
  stills would not show the work as drawn).
* **The still** is the verified render's frame at the item's middle, so it
  shows the work as the viewer saw it.
* **Retrieval** (:func:`examples`) scores each saved item by how many of its
  words occur in the new transcript, in the same language, from other
  projects; thresholds live in the ``approved_work`` block of the video-edit
  YAML.
* **Adopted wild cards** (VID1-05 "wild cards"): a wild-card suggestion the
  person kept becomes a reference of the visuals skill, through the same
  reference library the web clipper writes (``skills/reference_library``).
* Removing a saved item forgets it and trashes its still; an adopted
  reference stays in the skill's library, where the person manages it.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import re
import secrets
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from agntspace.infra.process_flags import no_window_kwargs

log = logging.getLogger(__name__)

__all__ = ["ApprovedWorkService", "tokens"]

_COLS = ("id, video_project_id, kind, name, spec_json, words, language, accepted, wild_card, still_path, "
         "reference_path, render_id, fingerprint, created_at")
_WORD = re.compile(r"\w+", re.UNICODE)  # arch:deterministic — Unicode-aware tokenizer, not a content pattern


def tokens(text: str) -> set[str]:
    return {w.casefold() for w in _WORD.findall(text or "")}


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _row(r: Any) -> dict[str, Any]:
    keys = [k.strip() for k in _COLS.split(",")]
    out = dict(zip(keys, r, strict=True))
    out["project"] = out.pop("video_project_id")
    out["spec"] = json.loads(out.pop("spec_json") or "{}")
    out["wild_card"] = bool(out["wild_card"])
    out.pop("fingerprint", None)
    return out


class ApprovedWorkService:
    def __init__(self, svc: Any) -> None:
        self.svc = svc
        self.store = svc.store

    def cfg(self) -> dict[str, Any]:
        block = self.svc.edit_list.config().get("approved_work")
        return block if isinstance(block, dict) else {}

    async def get(self, aid: str) -> dict[str, Any] | None:
        r = await self.store._one(f"SELECT {_COLS} FROM video_approved_work WHERE id = ?", (aid,))
        return _row(r) if r else None

    async def page(self, *, project: str | None = None, limit: int = 100, offset: int = 0) -> dict[str, Any]:
        where, args = ("WHERE video_project_id = ?", (project,)) if project else ("", ())
        total = (await self.store._one(f"SELECT COUNT(*) FROM video_approved_work {where}", args))[0]  # noqa: S608
        rows = await self.store._all(f"SELECT {_COLS} FROM video_approved_work {where} "  # noqa: S608
                                     "ORDER BY created_at DESC LIMIT ? OFFSET ?", (*args, int(limit), int(offset)))
        items = [_row(r) for r in rows]
        return {"items": items, "total": int(total), "has_more": offset + len(items) < int(total)}

    # ---- capture -----------------------------------------------------------

    async def capture(self, pid: str, *, render_id: str, document: dict[str, Any], language: str,
                      drawn: list[dict[str, Any]], effects: list[dict[str, Any]], final: Path, ff: str) -> dict[str, Any]:
        """Save what a verified render shows. ``drawn``/``effects`` are the
        render's plan items (id, start_ms, end_ms, words)."""
        project = await self.store.get_project(pid)
        if project is None:
            return {"saved": 0, "adopted": 0}
        by_id = {o["id"]: ("overlay", o) for o in document.get("overlays") or []}
        by_id.update({e["id"]: ("effect", e) for e in document.get("effects") or []})
        saved = adopted = 0
        for item in [*drawn, *effects]:
            kind, src = by_id.get(item["id"], (None, None))
            if src is None:
                continue
            name = src.get("template") if kind == "overlay" else src.get("type")
            spec = {k: src.get(k) for k in ("template", "params", "type", "region", "lead_ms", "hold_ms", "transform",
                                            "why") if src.get(k) is not None}
            words = str(item.get("words") or "")
            fingerprint = hashlib.sha256(json.dumps([kind, name, spec, words], sort_keys=True,
                                                    default=str).encode()).hexdigest()[:32]
            exists = await self.store._one("SELECT id FROM video_approved_work WHERE fingerprint = ?", (fingerprint,))
            if exists:
                continue
            accepted = "kept" if src.get("author") == "agent" else "made"
            wild = bool(src.get("wild_card")) and accepted == "kept"
            aid = f"vw_{secrets.token_hex(5)}"
            mid = (int(item["start_ms"]) + int(item["end_ms"])) // 2
            still = await self._still(project, aid, final, ff, mid)
            await self.store._exec(
                f"INSERT INTO video_approved_work ({_COLS}) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",  # noqa: S608
                (aid, pid, kind, name or "", json.dumps(spec, default=str), words[:2000], language or "und", accepted,
                 int(wild), still, "", render_id, fingerprint, _now()))
            saved += 1
            if wild and kind == "overlay":
                ref = await self._adopt_wild_card(aid, name or "", spec, words, still)
                if ref:
                    await self.store._exec("UPDATE video_approved_work SET reference_path = ? WHERE id = ?", (ref, aid))
                    adopted += 1
        return {"saved": saved, "adopted": adopted}

    async def _still(self, project: dict[str, Any], aid: str, final: Path, ff: str, at_ms: int) -> str:
        width = int(self.cfg().get("still_width") or 640)
        logical = f"projects/{project['project']}/downloads/video/approved/{aid}.jpg"
        try:
            proc = await asyncio.to_thread(
                subprocess.run,
                [ff, "-hide_banner", "-loglevel", "error", "-ss", f"{at_ms / 1000:.3f}", "-i", str(final),
                 "-frames:v", "1", "-vf", f"scale={width}:-2", "-f", "image2", "-c:v", "mjpeg", "-"],
                capture_output=True, timeout=60, check=False, **no_window_kwargs())
        except (OSError, subprocess.SubprocessError) as exc:
            log.warning("approved-work still for %s failed: %s", aid, exc)
            return ""
        if proc.returncode != 0 or not proc.stdout:
            return ""
        writer = self.svc._writer
        if writer is not None:
            await writer.awrite_bytes(logical, proc.stdout, trust_reason="video_render")  # written by the render job
        else:
            from agntspace.projects.workspace import resolve_logical

            target = resolve_logical(self.svc._paths, logical)
            await asyncio.to_thread(target.parent.mkdir, parents=True, exist_ok=True)
            await asyncio.to_thread(target.write_bytes, proc.stdout)
        return logical

    async def _adopt_wild_card(self, aid: str, template: str, spec: dict[str, Any], words: str, still: str) -> str:
        skill = str(self.cfg().get("wild_card_reference_skill") or "")
        loader = getattr(self.svc, "_skills", None)
        writer = self.svc._writer
        if not skill or loader is None or writer is None:
            return ""
        from agntspace.skills.reference_library import ReferenceLibraryError, add_reference
        from agntspace.vault.reader import dump_frontmatter

        image = b""
        if still:
            from agntspace.projects.workspace import resolve_logical

            path = resolve_logical(self.svc._paths, still)
            if path.is_file():
                image = await asyncio.to_thread(path.read_bytes)
        body = "\n".join([
            f"# Adopted wild card: {template}", "",
            f"Words it sat on: {words}", "",
            "Spec:", "", "```json", json.dumps(spec, indent=2, ensure_ascii=False, default=str), "```", "",
            *(["![Still from the verified render]({image})", ""] if image else []),
        ])
        content = dump_frontmatter({"title": f"Adopted wild card: {template}", "kind": "reference",
                                    "source": f"video approved work {aid}", "author": "user"}, body)
        try:
            out = await add_reference(
                loader, writer, skill, folder="approved", stem=aid, title=f"Adopted wild card: {template}",
                description=f"A wild-card visual the person kept, over: {words[:200]}",
                source=f"video approved work {aid}", tags=["video", "wild-card", template],
                content=content, image=image, image_ext=".jpg", trust_reason="video_wild_card_adopted")
        except ReferenceLibraryError as exc:
            log.warning("adopting wild card %s as a reference failed: %s", aid, exc.detail)
            return ""
        return out["path"]

    # ---- retrieval ---------------------------------------------------------

    async def examples(self, language: str, text: str, *, exclude_project: str) -> list[dict[str, Any]]:
        """Saved items whose words most overlap ``text``, best first."""
        cfg = self.cfg()
        limit = int(cfg.get("max_examples") or 4)
        floor = float(cfg.get("min_overlap") or 0.5)
        have = tokens(text)
        rows = await self.store._all(
            f"SELECT {_COLS} FROM video_approved_work WHERE language = ? AND video_project_id != ? "  # noqa: S608
            "ORDER BY created_at DESC LIMIT 500", (language or "und", exclude_project))
        scored = []
        for r in rows:
            item = _row(r)
            mine = tokens(item["words"])
            if not mine:
                continue
            score = len(mine & have) / len(mine)
            if score >= floor:
                scored.append((score, item["created_at"], item))
        scored.sort(key=lambda t: (t[0], t[1]), reverse=True)
        return [{"kind": i["kind"], "name": i["name"], "spec": i["spec"], "words": i["words"],
                 "accepted": i["accepted"], "match": round(s, 2)} for s, _c, i in scored[:limit]]

    async def remove(self, aid: str) -> dict[str, Any]:
        row = await self.get(aid)
        if row is None:
            return {"removed": None}
        if row["still_path"]:
            project = await self.store.get_project(row["project"])
            from agntspace.projects.workspace import resolve_logical
            from agntspace.vault.file_ops import FileOpError, trash_managed_path

            path = resolve_logical(self.svc._paths, row["still_path"])
            if project is not None and path.exists():
                root = Path(self.svc._paths.root_dir)
                within = self.svc._workspace.area_root(project["project"], "downloads").relative_to(root).as_posix()
                try:
                    await asyncio.to_thread(trash_managed_path, root, path.relative_to(root).as_posix(), within=within)
                except FileOpError:
                    pass
        await self.store._exec("DELETE FROM video_approved_work WHERE id = ?", (aid,))
        return {"removed": aid}

    def still_file(self, row: dict[str, Any]) -> Path | None:
        if not row.get("still_path"):
            return None
        from agntspace.projects.workspace import resolve_logical

        path = resolve_logical(self.svc._paths, row["still_path"])
        return path if path.is_file() else None

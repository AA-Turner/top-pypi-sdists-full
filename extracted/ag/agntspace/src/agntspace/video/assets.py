"""Assets and rights (VID1-17): images a video shows, with where they came
from and the terms they may be used under.

* An asset is a file in the vault the person brought in (uploaded into the
  project's ``downloads/video/assets/``) or chose from their knowledge bases
  (referenced where it lies, never copied, never modified — Rule 1). Every
  asset records its ``origin`` and its ``terms``; ``unknown`` is a valid
  answer and is what gets flagged.
* Knowledge-base images are offered first (:meth:`AssetService.candidates`),
  because the person's own material is the one they are most likely allowed
  to use.
* An overlay shows an asset through the ``asset`` template parameter. The
  composition gets the picture as a ``data:`` URI (the sandbox allows images
  only that way), so a template still cannot reach the network or the disk.
* Every render lists what it used — the assets with their terms and the
  brand kit's fonts — and flags each asset whose terms are unknown
  (:func:`rights_manifest`). Fonts are drawn into the picture from what is
  installed on the computer, so they are listed and not flagged.
"""

from __future__ import annotations

import base64
import mimetypes
import secrets
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

__all__ = ["ASSET_KINDS", "AssetError", "AssetService", "asset_ids_in", "rights_manifest"]

# arch:deterministic — what an asset is, as a stored identifier (not content policy).
ASSET_KINDS = ("image", "icon", "logo", "screenshot", "chart", "music")
# Raster and vector types a browser draws without running code.
_IMAGE_TYPES = {  # arch:deterministic — file extension to MIME type, a technical mapping
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp",
    ".gif": "image/gif", ".svg": "image/svg+xml",
}
# Audio types FFmpeg decodes, for music assets (VID1-11).
_AUDIO_TYPES = {  # arch:deterministic — file extension to MIME type, a technical mapping
   ".mp3": "audio/mpeg", ".wav": "audio/wav", ".m4a": "audio/mp4", ".ogg": "audio/ogg", ".flac": "audio/flac"}
_COLS = "id, video_project_id, kind, logical_path, name, origin, terms, attribution, source, created_at"


class AssetError(ValueError):
    def __init__(self, reason: str, detail: str, status: int = 400) -> None:
        super().__init__(detail)
        self.reason = reason
        self.detail = detail
        self.status = status


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _row(r: Any) -> dict[str, Any]:
    keys = [k.strip() for k in _COLS.split(",")]
    out = dict(zip(keys, r, strict=True))
    out["project"] = out.pop("video_project_id")
    out["terms_known"] = (out.get("terms") or "unknown").strip().lower() != "unknown"
    return out


def asset_ids_in(overlays: list[dict[str, Any]], templates: dict[str, Any]) -> list[str]:
    """The asset ids the given overlays show, in order, each once."""
    seen: list[str] = []
    for ov in overlays:
        spec = templates.get(ov.get("template"))
        for name, rule in (getattr(spec, "params", None) or {}).items():
            if rule.get("type") == "asset":
                v = (ov.get("params") or {}).get(name)
                if isinstance(v, str) and v and v not in seen:
                    seen.append(v)
    return seen


class AssetService:
    def __init__(self, svc: Any) -> None:
        self.svc = svc
        self.store = svc.store

    def cfg(self) -> dict[str, Any]:
        block = self.svc.edit_list.config().get("assets")
        return block if isinstance(block, dict) else {}

    def _path(self, row: dict[str, Any]) -> Path:
        from agntspace.projects.workspace import resolve_logical

        return resolve_logical(self.svc._paths, row["logical_path"])

    async def get(self, aid: str) -> dict[str, Any] | None:
        r = await self.store._one(f"SELECT {_COLS} FROM video_assets WHERE id = ?", (aid,))
        return _row(r) if r else None

    async def page(self, pid: str, *, limit: int = 200, offset: int = 0) -> dict[str, Any]:
        total = (await self.store._one("SELECT COUNT(*) FROM video_assets WHERE video_project_id = ?", (pid,)))[0]
        rows = await self.store._all(f"SELECT {_COLS} FROM video_assets WHERE video_project_id = ? "
                                     "ORDER BY created_at DESC LIMIT ? OFFSET ?", (pid, int(limit), int(offset)))
        items = [_row(r) for r in rows]
        return {"items": items, "total": int(total), "has_more": offset + len(items) < int(total),
                "unknown_terms": sum(1 for a in items if not a["terms_known"])}

    def _check(self, name: str, size: int, kind: str = "image") -> str:
        ext = Path(name).suffix.lower()
        types = _AUDIO_TYPES if kind == "music" else _IMAGE_TYPES
        if ext not in types:
            what = "A music asset" if kind == "music" else "An image asset"
            raise AssetError("video_asset_bad_type", f"{what} is one of {', '.join(sorted(types))}.")
        cap = int(self.cfg().get("max_bytes") or 8_000_000)
        if size > cap:
            raise AssetError("video_asset_too_large", f"An image asset can be at most {cap // 1_000_000} MB.")
        return ext

    async def _insert(self, pid: str, *, kind: str, logical: str, name: str, origin: str, terms: str,
                      attribution: str, source: str) -> dict[str, Any]:
        if kind not in ASSET_KINDS:
            raise AssetError("video_asset_bad_kind", f"An asset is one of {', '.join(ASSET_KINDS)}.")
        aid = f"va_{secrets.token_hex(5)}"
        await self.store._exec(
            f"INSERT INTO video_assets ({_COLS}) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",  # noqa: S608
            (aid, pid, kind, logical, name[:200], origin[:500] or "local file", (terms or "unknown")[:200],
             attribution[:500], source, _now()))
        out = await self.get(aid)
        assert out is not None
        return out

    async def upload(self, pid: str, *, filename: str, data: bytes, kind: str, origin: str, terms: str,
                     attribution: str = "") -> dict[str, Any]:
        """A file the person brought in, copied into the project's downloads."""
        project = await self.store.get_project(pid)
        if project is None:
            raise AssetError("video_asset_unknown_project", f"No video project {pid!r}.", 404)
        ext = self._check(filename, len(data), kind)
        logical = f"projects/{project['project']}/downloads/video/assets/{secrets.token_hex(6)}{ext}"
        writer = self.svc._writer
        if writer is not None:
            await writer.awrite_bytes(logical, data, contract_action="edit_video")
        else:
            await self._write_plain(logical, data)
        return await self._insert(pid, kind=kind, logical=logical, name=Path(filename).name, origin=origin or "local file",
                                  terms=terms, attribution=attribution, source="upload")

    async def _write_plain(self, logical: str, data: bytes) -> None:
        import asyncio

        from agntspace.projects.workspace import resolve_logical

        target = resolve_logical(self.svc._paths, logical)
        await asyncio.to_thread(target.parent.mkdir, parents=True, exist_ok=True)
        await asyncio.to_thread(target.write_bytes, data)

    async def add_from_vault(self, pid: str, *, logical: str, kind: str, terms: str, attribution: str = "") -> dict[str, Any]:
        """An image already in the person's knowledge bases, referenced where
        it lies (never copied, never changed)."""
        if not logical.startswith("knowledge/"):
            raise AssetError("video_asset_not_in_knowledge", "Pick an image from a knowledge base.")
        from agntspace.projects.workspace import resolve_logical

        path = resolve_logical(self.svc._paths, logical)
        if not path.is_file():
            raise AssetError("video_asset_missing", f"There is no file {logical!r}.", 404)
        self._check(path.name, path.stat().st_size, kind)
        return await self._insert(pid, kind=kind, logical=logical, name=path.name, origin=f"knowledge base: {logical}",
                                  terms=terms, attribution=attribution, source="knowledge")

    async def update(self, aid: str, *, terms: str | None = None, attribution: str | None = None,
                     origin: str | None = None) -> dict[str, Any]:
        row = await self.get(aid)
        if row is None:
            raise AssetError("video_asset_unknown", f"There is no asset {aid!r}.", 404)
        fields = {k: v.strip()[:500] for k, v in (("terms", terms), ("attribution", attribution), ("origin", origin))
                  if v is not None}
        if fields.get("terms") == "":
            fields["terms"] = "unknown"
        if fields:
            sets = ", ".join(f"{k} = ?" for k in fields)
            await self.store._exec(f"UPDATE video_assets SET {sets} WHERE id = ?", (*fields.values(), aid))  # noqa: S608
        out = await self.get(aid)
        assert out is not None
        return out

    async def remove(self, aid: str) -> dict[str, Any]:
        """Forget an asset. An uploaded file goes to the vault trash; a
        knowledge-base image stays where it is."""
        row = await self.get(aid)
        if row is None:
            raise AssetError("video_asset_unknown", f"There is no asset {aid!r}.", 404)
        if row["source"] == "upload":
            import asyncio

            from agntspace.vault.file_ops import FileOpError, trash_managed_path

            project = await self.store.get_project(row["project"])
            physical = self._path(row)
            if project is not None and physical.exists():
                root = Path(self.svc._paths.root_dir)
                within = self.svc._workspace.area_root(project["project"], "downloads").relative_to(root).as_posix()
                try:
                    await asyncio.to_thread(trash_managed_path, root, physical.relative_to(root).as_posix(),
                                            within=within)
                except FileOpError:
                    pass  # an already-moved file is not a reason to keep the record
        await self.store._exec("DELETE FROM video_assets WHERE id = ?", (aid,))
        return {"removed": aid}

    async def candidates(self, query: str, *, limit: int = 40) -> dict[str, Any]:
        """Images in the person's knowledge bases whose path matches ``query``
        (every word), newest first — offered before any upload."""
        import asyncio

        root = self.svc._paths.resolve("knowledge") if self.svc._paths is not None else None
        words = [w.casefold() for w in (query or "").split() if w]

        def scan() -> list[dict[str, Any]]:
            if root is None or not Path(root).is_dir():
                return []
            found = []
            for p in Path(root).rglob("*"):
                if p.suffix.lower() in _IMAGE_TYPES and p.is_file():
                    rel = p.relative_to(root).as_posix()
                    if all(w in rel.casefold() for w in words):
                        found.append((p.stat().st_mtime, f"knowledge/{rel}", p.name))
            found.sort(reverse=True)
            return [{"logical_path": lp, "name": n} for _, lp, n in found]

        items = await asyncio.to_thread(scan)
        return {"items": items[:limit], "total": len(items), "has_more": len(items) > limit}

    async def data_uris(self, ids: list[str]) -> dict[str, str]:
        """``{asset id: data URI}`` for the composition; missing ones are left out."""
        import asyncio

        out: dict[str, str] = {}
        for aid in ids:
            row = await self.get(aid)
            if row is None:
                continue
            path = self._path(row)
            if not path.is_file():
                continue
            mime = _IMAGE_TYPES.get(path.suffix.lower()) or mimetypes.guess_type(path.name)[0] or "image/png"
            data = await asyncio.to_thread(path.read_bytes)
            out[aid] = f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}"
        return out


async def rights_manifest(svc: Any, overlays: list[dict[str, Any]], templates: dict[str, Any],
                          kit: dict[str, Any]) -> dict[str, Any]:
    """What a video uses and on what terms: its assets and its fonts, and the
    assets whose terms are unknown."""
    service = AssetService(svc)
    assets = []
    for aid in asset_ids_in(overlays, templates):
        row = await service.get(aid)
        if row is None:
            assets.append({"id": aid, "name": None, "origin": None, "terms": "unknown", "terms_known": False,
                           "missing": True})
            continue
        assets.append({k: row[k] for k in ("id", "name", "kind", "origin", "terms", "attribution", "terms_known")})
    fonts = sorted({f.strip().strip('"') for role in ("display", "body")
                    for f in str((kit.get("fonts") or {}).get(role) or "").split(",") if f.strip()})
    return {"assets": assets, "fonts": [{"family": f, "origin": "installed on this computer"} for f in fonts],
            "unknown_terms": [a["id"] for a in assets if not a["terms_known"]]}

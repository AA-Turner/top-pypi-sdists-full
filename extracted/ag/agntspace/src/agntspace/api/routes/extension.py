"""GET /api/extension/{web-clipper,outlook-addin}/… — serve the two in-repo
clients to users who want to install them.

Two modes, both handled by ``_find_extension_dir(name)``:

1. **Repo install** — the user cloned the repo, so the directory is
   ``<repo>/extensions/<name>/``. The /info endpoint returns this path so the
   UI can show it in a copy-able field; users paste it straight into Chrome's
   "Load unpacked" picker (web-clipper) or browse to the manifest (add-in).

2. **Wheel install** — the user installed via ``pip install agntspace``, so the
   directory is ``importlib.resources.files("agntspace") / "extensions" /
   <name>``. The /download endpoint zips it on the fly.

   ⚠️ Until 2026-08-05 the wheel path could never resolve, because
   ``extensions/`` was absent from ``force-include`` in ``server/pyproject.toml``
   — so every pip user got a 503 from a download button the /extension page
   showed them unconditionally. Both extension dirs are now bundled. If you add
   a third client, add it to ``_EXTENSIONS`` here AND to force-include, or you
   ship the same dead button again.

The Outlook add-in additionally needs its ``manifest.xml`` served with the
server's REAL base URL substituted for the ``{{BASE_URL}}`` placeholders:
Outlook resolves every add-in resource from absolute URLs in the manifest, and
a manifest shipped with a hardcoded host would only work for whoever had that
host. ``GET /api/extension/outlook-addin/manifest.xml`` does that substitution
per-request, deriving the origin from the request itself.

All endpoints are read-only — no contract gate, no activity event.
Mirrors the resolver pattern in ``setup/init._find_defaults_dir`` so
the dev-vs-wheel boundary stays uniform across the codebase.
"""
from __future__ import annotations

import importlib.resources
import io
import json
import logging
import zipfile
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import StreamingResponse

from agntspace.infra.safe_xml import parse_xml_safely

log = logging.getLogger(__name__)

router = APIRouter(prefix="/extension", tags=["extension"])


# ── Extension directory resolution ─────────────────────────────────────────

_EXTENSIONS: dict[str, tuple[str, ...]] = {  # arch:deterministic — file inventories of fixed directories we ship, not strategy
    "web-clipper": (
        "manifest.json",
        "background.js",
        "popup.html",
        "popup.js",
        "region-select.js",
        "options.html",
        "options.js",
        "README.md",
        "icons/icon16.png",
        "icons/icon32.png",
        "icons/icon48.png",
        "icons/icon128.png",
    ),
    "outlook-addin": (
        "manifest.xml",
        "taskpane.html",
        "taskpane.css",
        "taskpane.js",
        "commands.html",
        "commands.js",
        "README.md",
        "icons/icon16.png",
        "icons/icon32.png",
        "icons/icon64.png",
        "icons/icon80.png",
        "icons/icon128.png",
    ),
}
# ^^ Files copied into the .zip download. Anything not on this list is
# excluded — defends against accidental .git / __pycache__ / .DS_Store
# pollution if a maintainer ever runs an extension dir through a dev
# tool that leaves artifacts behind. Lock the inline marker on the
# constant's own line so the arch:no-hardcoded-strategy scanner sees it.

# Back-compat alias: the web-clipper inventory was a module-level constant
# before the add-in arrived and is imported by name elsewhere.
_EXTENSION_FILES = _EXTENSIONS["web-clipper"]

# Placeholder the add-in manifest ships with. Substituted per-request with the
# origin the manifest was fetched from — see ``outlook_addin_manifest``.
_BASE_URL_PLACEHOLDER = "{{BASE_URL}}"


def _find_extension_dir(name: str = "web-clipper") -> Path | None:
    """Locate ``extensions/<name>/`` — repo path first, then wheel.

    Returns ``None`` when neither path exists (which means the install is
    broken — extension files weren't bundled or weren't checked out).
    The route caller turns this into a 503.
    """
    if name not in _EXTENSIONS:
        return None

    # 1. Repo path. server/src/agntspace/api/routes/extension.py →
    #    parents[5] is the repo root.
    repo_path = (
        Path(__file__).parent.parent.parent.parent.parent.parent
        / "extensions"
        / name
    )
    if repo_path.is_dir():
        return repo_path

    # 2. Wheel-bundled path. Force-included in pyproject.toml under
    #    agntspace/extensions/<name>/.
    try:
        ref = importlib.resources.files("agntspace") / "extensions" / name
        pkg_path = Path(str(ref))
        if pkg_path.is_dir():
            return pkg_path
    except (TypeError, FileNotFoundError, ModuleNotFoundError):
        pass

    return None


def _read_manifest_version(ext_dir: Path) -> str:
    """Read manifest.json and return its version string.

    Returns empty string on any failure. Never raises — the /info
    endpoint shouldn't 500 because a stray manifest.json is malformed.
    """
    try:
        manifest_path = ext_dir / "manifest.json"
        if not manifest_path.is_file():
            return ""
        with manifest_path.open(encoding="utf-8") as fh:
            data = json.load(fh)
        version = data.get("version", "")
        return str(version) if version else ""
    except Exception:
        log.debug("extension: failed to read manifest.json", exc_info=True)
        return ""


def _build_extension_zip(ext_dir: Path, name: str = "web-clipper") -> bytes:
    """Build an in-memory zip of the extension files.

    Returns bytes — bounded by the small file set (~30-50 KB total).
    Each file is read separately so a missing optional file (e.g. a
    future-added file that isn't on every install) doesn't kill the zip.
    """
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel in _EXTENSIONS.get(name, ()):
            src = ext_dir / rel
            if not src.is_file():
                # Missing optional file. Log + skip rather than 500 — the
                # remaining files still produce a usable extension.
                log.debug("extension: missing file %s", rel)
                continue
            zf.write(src, arcname=rel)
    return buffer.getvalue()


def _origin_of(request: Request) -> str:
    """The absolute origin this request arrived on, e.g. ``https://localhost:8443``.

    Derived from the request rather than from config, because the manifest must
    point at whatever address the USER reached us on — a config value would be
    wrong the moment someone runs behind a tunnel, a reverse proxy, or the
    local HTTPS listener rather than the plain HTTP one.
    """
    return str(request.base_url).rstrip("/")


# ── Routes ─────────────────────────────────────────────────────────────────


@router.get("/web-clipper/info")
async def web_clipper_info() -> dict[str, Any]:
    """Return install-time facts about the web-clipper extension.

    Used by the /extension UI page to render the install guide:
    - ``available``: whether the extension dir was found at all.
    - ``version``: manifest.json's version (e.g. "1.1.0").
    - ``path``: absolute filesystem path users can paste into Chrome's
      "Load unpacked" dialog. Empty when ``available`` is False.
    - ``file_count``: how many of the canonical files were found on disk.
    """
    ext_dir = _find_extension_dir()
    if ext_dir is None:
        return {
            "available": False,
            "version": "",
            "path": "",
            "file_count": 0,
        }

    file_count = sum(1 for rel in _EXTENSION_FILES if (ext_dir / rel).is_file())
    return {
        "available": True,
        "version": _read_manifest_version(ext_dir),
        "path": str(ext_dir),
        "file_count": file_count,
    }


@router.get("/web-clipper/download")
async def web_clipper_download() -> StreamingResponse:
    """Stream a zip of the extension files.

    User downloads, unzips somewhere, then in chrome://extensions clicks
    "Load unpacked" against the unzipped folder.
    """
    ext_dir = _find_extension_dir()
    if ext_dir is None:
        raise HTTPException(
            status_code=503,
            detail={
                "error": "extension_not_found",
                "message": (
                    "AgntSpace web-clipper extension files not found. "
                    "Reinstall AgntSpace or clone the repository."
                ),
            },
        )

    try:
        zip_bytes = _build_extension_zip(ext_dir)
    except Exception as exc:
        log.exception("extension: failed to build zip")
        raise HTTPException(
            status_code=500,
            detail={"error": "zip_build_failed", "message": str(exc)},
        ) from exc

    # An "empty" zip still has ~22 bytes of central-directory header, so
    # `not zip_bytes` is False even when no files were packaged. Verify
    # by reading the namelist — that's the structural emptiness check.
    try:
        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
            packaged_names = zf.namelist()
    except zipfile.BadZipFile:
        packaged_names = []

    if not packaged_names:
        raise HTTPException(
            status_code=503,
            detail={
                "error": "extension_empty",
                "message": "Extension directory exists but no files were packaged.",
            },
        )

    version = _read_manifest_version(ext_dir) or "latest"
    filename = f"agntspace-web-clipper-{version}.zip"

    return StreamingResponse(
        io.BytesIO(zip_bytes),
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Length": str(len(zip_bytes)),
        },
    )


# ── Outlook add-in ─────────────────────────────────────────────────────────


def _read_addin_version(ext_dir: Path) -> str:
    """Read ``<Version>`` out of the add-in's manifest.xml.

    Parsed rather than regexed: the value ends up in a filename and in the UI,
    and a regex over XML is the kind of shortcut that works until someone adds
    an attribute. Returns "" on any failure — the /info endpoint must not 500
    over a malformed manifest.

    Goes through ``parse_xml_safely`` even though this file ships with the
    product. It is a file on the user's disk that they can edit, so "we wrote
    it" is a claim about provenance that stops being true the moment anyone
    opens it — and the safe parser costs nothing here.
    """
    try:
        manifest_path = ext_dir / "manifest.xml"
        if not manifest_path.is_file():
            return ""
        root = parse_xml_safely(manifest_path.read_bytes())
        for child in root:
            if child.tag.rpartition("}")[2] == "Version":
                return (child.text or "").strip()
    except Exception:
        log.debug("extension: failed to read add-in manifest.xml", exc_info=True)
    return ""


@router.get("/outlook-addin/info")
async def outlook_addin_info(request: Request) -> dict[str, Any]:
    """Install-time facts for the Outlook add-in, used by the /extension page.

    ``https`` is the load-bearing field. Outlook REFUSES to load an add-in whose
    manifest points at a non-HTTPS URL, so an install guide that does not tell
    the user their current origin is plain HTTP would send them into a silent
    failure inside Outlook, with no error surfaced anywhere.
    """
    ext_dir = _find_extension_dir("outlook-addin")
    origin = _origin_of(request)
    if ext_dir is None:
        return {
            "available": False,
            "version": "",
            "path": "",
            "file_count": 0,
            "manifest_url": "",
            "origin": origin,
            "https": origin.startswith("https://"),
        }

    files = _EXTENSIONS["outlook-addin"]
    return {
        "available": True,
        "version": _read_addin_version(ext_dir),
        "path": str(ext_dir),
        "file_count": sum(1 for rel in files if (ext_dir / rel).is_file()),
        "manifest_url": f"{origin}/api/extension/outlook-addin/manifest.xml",
        "origin": origin,
        "https": origin.startswith("https://"),
    }


@router.get("/outlook-addin/manifest.xml")
async def outlook_addin_manifest(request: Request) -> Response:
    """Serve manifest.xml with ``{{BASE_URL}}`` replaced by this request's origin.

    This is the file the user sideloads. Outlook resolves every add-in resource
    (task pane, icons, function file) from ABSOLUTE urls in the manifest, so the
    substitution has to happen per-install — a manifest with a baked-in host
    only ever works for the machine that baked it.

    Deliberately NOT cached: the same server can legitimately be reached on
    http://127.0.0.1:8000 and https://localhost:8443, and each must produce a
    manifest pointing back at itself.
    """
    ext_dir = _find_extension_dir("outlook-addin")
    if ext_dir is None:
        raise HTTPException(
            status_code=503,
            detail={
                "error": "addin_not_found",
                "message": (
                    "AgntSpace Outlook add-in files not found. "
                    "Reinstall AgntSpace or clone the repository."
                ),
            },
        )

    manifest_path = ext_dir / "manifest.xml"
    try:
        template = manifest_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise HTTPException(
            status_code=503,
            detail={"error": "addin_manifest_unreadable", "message": str(exc)},
        ) from exc

    origin = _origin_of(request)
    rendered = template.replace(_BASE_URL_PLACEHOLDER, origin)

    # Fail loudly rather than hand Outlook a manifest it will reject with a
    # generic "we couldn't load this add-in". A leftover placeholder means the
    # template and this substitution have drifted apart.
    if _BASE_URL_PLACEHOLDER in rendered:
        raise HTTPException(
            status_code=500,
            detail={
                "error": "addin_manifest_unsubstituted",
                "message": "Manifest still contains unsubstituted placeholders.",
            },
        )

    return Response(
        content=rendered,
        media_type="application/xml",
        headers={
            "Content-Disposition": 'attachment; filename="agntspace-outlook-addin.xml"',
            "Cache-Control": "no-store",
        },
    )


@router.get("/outlook-addin/download")
async def outlook_addin_download(request: Request) -> StreamingResponse:
    """Zip of the add-in's source files, for self-hosting the static assets.

    The manifest inside the zip is the RENDERED one (placeholders substituted),
    so a user who unzips it and sideloads directly gets a working add-in rather
    than the template.
    """
    ext_dir = _find_extension_dir("outlook-addin")
    if ext_dir is None:
        raise HTTPException(
            status_code=503,
            detail={
                "error": "addin_not_found",
                "message": (
                    "AgntSpace Outlook add-in files not found. "
                    "Reinstall AgntSpace or clone the repository."
                ),
            },
        )

    try:
        zip_bytes = _build_extension_zip(ext_dir, "outlook-addin")
    except Exception as exc:
        log.exception("extension: failed to build add-in zip")
        raise HTTPException(
            status_code=500,
            detail={"error": "zip_build_failed", "message": str(exc)},
        ) from exc

    # Re-write the manifest entry with the substituted copy.
    origin = _origin_of(request)
    try:
        rendered = (ext_dir / "manifest.xml").read_text(encoding="utf-8").replace(
            _BASE_URL_PLACEHOLDER, origin,
        )
        rebuilt = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as src, zipfile.ZipFile(
            rebuilt, mode="w", compression=zipfile.ZIP_DEFLATED,
        ) as dst:
            for info in src.infolist():
                if info.filename == "manifest.xml":
                    dst.writestr(info.filename, rendered)
                else:
                    dst.writestr(info.filename, src.read(info.filename))
        zip_bytes = rebuilt.getvalue()
    except (OSError, zipfile.BadZipFile) as exc:
        log.warning("extension: add-in manifest substitution in zip failed: %s", exc)

    try:
        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
            packaged_names = zf.namelist()
    except zipfile.BadZipFile:
        packaged_names = []

    if not packaged_names:
        raise HTTPException(
            status_code=503,
            detail={
                "error": "addin_empty",
                "message": "Add-in directory exists but no files were packaged.",
            },
        )

    version = _read_addin_version(ext_dir) or "latest"
    filename = f"agntspace-outlook-addin-{version}.zip"

    return StreamingResponse(
        io.BytesIO(zip_bytes),
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Content-Length": str(len(zip_bytes)),
        },
    )

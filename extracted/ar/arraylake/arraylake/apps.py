"""Arraylake Apps: static web apps an org deploys, served at ``https://<app>--<org>.<apps domain>``.

The logic behind ``al apps``: the apps API, and deploying a built folder in two steps, so
``--dry-run`` can stop after the first. ``plan`` works out what would change (create the app or
update its settings, and which files differ from the current deploy), then ``apply`` does it.
The API stores the files in the org's bucket itself, so deploying needs no bucket credentials:
it sends a manifest (path, size, sha256 per file), the API copies files unchanged from the
current deploy, this uploads the rest, then finalizes.

Failures are :class:`AppsError` with a stable ``error`` code (``apps_not_enabled``,
``not_signed_in``, ``no_index``, ...), so scripts and agents can branch on them.
"""

from __future__ import annotations

import asyncio
import hashlib
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import quote

import httpx

from arraylake.api_utils import ArraylakeHttpClient
from arraylake.token import AuthException

# Never deployed: OS litter, and hidden files and folders (``.env``, ``.git``), which are rarely
# meant for the public, except ``.well-known``.
SKIP_NAMES = {"Thumbs.db"}
KEEP_HIDDEN = {".well-known"}
# What the API takes as an app thumbnail (AssetKind.APP_THUMBNAIL), checked here before anything uploads.
THUMBNAIL_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".mp4": "video/mp4",
    ".webm": "video/webm",
}
MAX_THUMBNAIL_BYTES = 10 * 1024 * 1024
UPLOAD_CONCURRENCY = 8
PAGE_SIZE = 100
LABEL = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
ENROLLMENT = "not enrolled in Arraylake Apps"


# ------------------------------------------------------------------ errors


class AppsError(Exception):
    def __init__(self, error: str, detail: str, *, status: int | None = None) -> None:
        super().__init__(f"{error}: {detail}")
        self.error = error
        self.detail = detail
        self.status = status

    def to_json(self) -> dict[str, Any]:
        return {"error": self.error, "detail": self.detail, **({"status": self.status} if self.status else {})}


def from_response(r: httpx.Response) -> AppsError:
    """An API error response as a stable code."""
    detail = _detail(r)
    code = {401: "not_signed_in", 403: "forbidden", 404: "not_found", 409: "conflict"}.get(r.status_code)
    if r.status_code == 401:
        detail = f"{detail} (run `al auth login`, or set ARRAYLAKE_TOKEN)"
    elif r.status_code == 403 and ENROLLMENT in detail:
        code = "apps_not_enabled"
        detail = f"{detail} Arraylake Apps is in closed beta: contact support@earthmover.io to join."
    elif r.status_code in (400, 413, 422):
        code = "invalid"
    return AppsError(code or "api_error", detail, status=r.status_code)


def _detail(r: httpx.Response) -> str:
    try:
        body = r.json()
    except ValueError:
        return r.text[:300] or r.reason_phrase
    detail = body.get("detail", body) if isinstance(body, dict) else body
    if isinstance(detail, list):  # FastAPI validation errors
        return "; ".join(f"{'.'.join(str(p) for p in e.get('loc', [])[1:])}: {e.get('msg')}" for e in detail if isinstance(e, dict))
    if isinstance(detail, dict):
        return str(detail.get("message") or detail.get("detail") or detail)
    return str(detail)


# --------------------------------------------------------------------- api


class AppsHttpClient(ArraylakeHttpClient):
    """The API's apps routes, with the client's usual auth (``token``, else the login)."""

    async def call(self, method: str, path: str, *, allow_404: bool = False, **kwargs: Any) -> httpx.Response:
        """The response, or an AppsError for a failure (a 404 is returned when ``allow_404``)."""
        try:
            r = await self._request(method, path, **kwargs)
        except AuthException as e:
            raise AppsError(
                "not_signed_in",
                f"{e} Run `al auth login`, or, where no browser can sign in (CI, agents), set ARRAYLAKE_TOKEN to an API key.",
            ) from e
        except httpx.HTTPError as e:
            raise AppsError("api_unreachable", f"{self.api_url}: {e}") from e
        if r.is_error and not (allow_404 and r.status_code == 404):
            raise from_response(r)
        return r

    async def json(self, method: str, path: str, **kwargs: Any) -> Any:
        return (await self.call(method, path, **kwargs)).json()

    async def pages(self, path: str) -> list[dict[str, Any]]:
        """Every item of a paginated list."""
        items: list[dict[str, Any]] = []
        page = 1
        while True:
            body = await self.json("GET", path, params={"page": page, "size": PAGE_SIZE})
            items.extend(body["items"])
            if page >= (body.get("pages") or 1):
                return items
            page += 1

    async def app(self, org: str, app: str) -> dict[str, Any] | None:
        r = await self.call("GET", f"/orgs/{org}/apps/{app}", allow_404=True)
        return None if r.status_code == 404 else dict(r.json())

    async def deploys(self, org: str, app: str) -> list[dict[str, Any]]:
        """Newest first."""
        return await self.pages(f"/orgs/{org}/apps/{app}/deploys")


# -------------------------------------------------------------------- names


def parse_app_name(name: str) -> tuple[str, str]:
    """``ORG/APP`` as ``(org, app)``, when ``<app>--<org>`` is a valid hostname label."""
    org, slash, app = name.partition("/")
    if not slash or not LABEL.fullmatch(org) or not LABEL.fullmatch(app) or len(f"{app}--{org}") > 63:
        raise AppsError(
            "invalid",
            f"{name!r} is not ORG/APP: each part is lowercase letters and digits, joined by single '-', "
            "and <app>--<org> fits in 63 characters",
        )
    return org, app


# ------------------------------------------------------------------- deploy


@dataclass(frozen=True)
class LocalFile:
    path: str  # relative, "/"-separated
    source: Path
    size: int
    sha256: str


def collect(folder: Path) -> list[LocalFile]:
    """The files to deploy. Symlinks may point only inside ``folder``, since everything deployed
    is public to the app's viewers."""
    if not folder.is_dir():
        raise AppsError("no_dir", f"{folder} is not a folder")
    root = folder.resolve()
    files = []
    for source in sorted(folder.rglob("*")):
        rel = source.relative_to(folder)
        hidden = any(part.startswith(".") and part not in KEEP_HIDDEN for part in rel.parts)
        if hidden or source.name in SKIP_NAMES or not source.is_file():
            continue
        if not source.resolve().is_relative_to(root):
            raise AppsError("invalid", f"{rel.as_posix()} links outside {folder}; deploy only the folder's own files")
        data = source.read_bytes()
        files.append(LocalFile(rel.as_posix(), source, len(data), hashlib.sha256(data).hexdigest()))
    if not any(f.path == "index.html" for f in files):
        raise AppsError("no_index", f"{folder} has no index.html")
    return files


def check_thumbnail(source: Path) -> Path:
    """``source`` if the API will take it as an app thumbnail."""
    if not source.is_file():
        raise AppsError("invalid", f"{source} is not a file")
    if source.suffix.lower() not in THUMBNAIL_TYPES:
        raise AppsError("invalid", f"--thumbnail takes a {', '.join(t.lstrip('.') for t in THUMBNAIL_TYPES)} file")
    if source.stat().st_size > MAX_THUMBNAIL_BYTES:
        raise AppsError("invalid", f"{source} is over {MAX_THUMBNAIL_BYTES // (1024 * 1024)} MiB")
    return source


async def set_thumbnail(api: AppsHttpClient, org: str, app: str, source: Path) -> dict[str, Any]:
    """Upload ``source`` and make it the app's thumbnail. Returns the app."""
    files = {"file": (source.name, source.read_bytes(), THUMBNAIL_TYPES[source.suffix.lower()])}
    uploaded = await api.json("POST", "/public-assets/uploads", data={"kind": "app_thumbnail"}, files=files)
    return dict(await api.json("PATCH", f"/orgs/{org}/apps/{app}", json={"thumbnail_url": uploaded["url"]}))


# What an app's pages may do as the viewer. write:data: commit to repos the viewer can write;
# read:compute: find the org's compute services; run:compute: use them, which reading from its Flux
# services (EDR, tiles, ..., with read:compute) and running zax queries take. Both through the gateway.
APP_SCOPES = ("read:data", "write:data", "read:compute", "run:compute")


def parse_scopes(value: str | None) -> dict[str, Any]:
    """``read:data``, plus ``write:data``, ``read:compute`` and ``run:compute``, as the API's scopes field."""
    if value is None:
        return {}
    scopes = sorted({s.strip() for s in value.split(",") if s.strip()} | {"read:data"})
    unknown = set(scopes) - set(APP_SCOPES)
    if unknown:
        raise AppsError("invalid", f"--scopes takes {', '.join(APP_SCOPES)}, not {', '.join(sorted(unknown))}")
    return {"scopes": scopes}


def _choice(field: str, value: str | None, allowed: tuple[str, ...]) -> dict[str, Any]:
    """``--field VALUE`` as the API's field, when VALUE is one of ``allowed``."""
    if value is None:
        return {}
    if value not in allowed:
        raise AppsError("invalid", f"--{field} is {' or '.join(allowed)}, not {value!r}")
    return {field: value}


def parse_kind(value: str | None) -> dict[str, Any]:
    """``oauth`` (reads as each visitor) or ``owned`` (reads as the app's own account, for anyone)."""
    return _choice("kind", value, ("oauth", "owned"))


def parse_reads(value: str | None) -> dict[str, Any]:
    """What an owned app reads: ``org`` (every repo in the org), ``REPO[,REPO...]``, or ``public``
    (only fully public repos, with no account at all)."""
    if value is None:
        return {}
    if value.strip() in ("org", "public"):
        return {"reads": value.strip()}
    repos = sorted({r.strip() for r in value.split(",") if r.strip()})
    if not repos:
        raise AppsError("invalid", "--reads is org, public, or a comma-separated list of the org's repos")
    return {"reads": repos}


def parse_visibility(value: str | None) -> dict[str, Any]:
    """As for repos: ``PRIVATE`` (the org's members who read its repos, and anyone
    granted it), ``AUTHENTICATED_PUBLIC`` (anyone signed in to Arraylake) or ``PUBLIC`` (anyone,
    with no sign-in; owned apps only)."""
    if value is not None and value in _OLD_VISIBILITIES:
        raise AppsError("invalid", f"--visibility {value!r} is gone; {_OLD_VISIBILITIES[value]}")
    return _choice("visibility", value, ("PRIVATE", "AUTHENTICATED_PUBLIC", "PUBLIC"))


# Apps used to have their own visibilities; these now mean something else, or nothing.
_OLD_VISIBILITIES = {
    "org": "use PRIVATE (the org's members who read its repos)",
    "private": "use PRIVATE, which now opens for the org's members who read its repos, and share it to add others",
    "public": "use AUTHENTICATED_PUBLIC (anyone signed in) or, for an owned app, PUBLIC (anyone, no sign-in)",
}


@dataclass
class Plan:
    org: str
    app: str
    files: list[LocalFile]
    # The app as it is, or None if this deploy creates it.
    existing: dict[str, Any] | None
    # The app to create, or the settings to change on an existing app.
    create: dict[str, Any] | None = None
    changes: dict[str, Any] = field(default_factory=dict)
    # Paths identical (same sha256) to a file of the current deploy, which the API copies over.
    unchanged: list[str] = field(default_factory=list)
    # For an owned app: the org's repos, which anyone can read through it. None for an OAuth app.
    readable_by_anyone: list[str] | None = None
    # For an owned app: the virtual chunk prefixes behind those repos. The gateway serves anything
    # under them, not only the repos' chunks, so a whole-bucket prefix publishes the bucket.
    virtual_prefixes_readable_by_anyone: list[dict[str, Any]] | None = None
    thumbnail: Path | None = None

    @property
    def upload(self) -> list[str]:
        same = set(self.unchanged)
        return [f.path for f in self.files if f.path not in same]

    def to_json(self) -> dict[str, Any]:
        return {
            "org": self.org,
            "app": self.app,
            "create": self.create is not None,
            "app_settings": self.create or self.changes,
            "url": (self.existing or {}).get("url"),
            "files": len(self.files),
            "bytes": sum(f.size for f in self.files),
            "unchanged": self.unchanged,
            "upload": self.upload,
            "thumbnail": str(self.thumbnail) if self.thumbnail else None,
            **({"readable_by_anyone": self.readable_by_anyone} if self.readable_by_anyone is not None else {}),
            **(
                {"virtual_prefixes_readable_by_anyone": self.virtual_prefixes_readable_by_anyone}
                if self.virtual_prefixes_readable_by_anyone is not None
                else {}
            ),
        }


async def plan(
    api: AppsHttpClient,
    org: str,
    app: str,
    folder: Path,
    *,
    bucket: str | None = None,
    visibility: str | None = None,
    scopes: str | None = None,
    kind: str | None = None,
    reads: str | None = None,
    thumbnail: Path | None = None,
) -> Plan:
    """What deploying ``folder`` would do. Reads only."""
    files = collect(folder)
    if thumbnail is not None:
        check_thumbnail(thumbnail)
    settings = {**parse_visibility(visibility), **parse_scopes(scopes), **parse_reads(reads)}
    kind_setting = parse_kind(kind)
    existing = await api.app(org, app)
    app_kind = existing.get("kind", "oauth") if existing else kind_setting.get("kind", "oauth")
    if existing and kind_setting and kind_setting["kind"] != app_kind:
        raise AppsError("invalid", f"{org}/{app} is an {app_kind} app; an app's kind is fixed when it is created")
    owned = app_kind == "owned"
    if "reads" in settings and not owned:
        raise AppsError("invalid", "--reads is for owned apps (--kind owned); an OAuth app reads as each visitor")
    reads_now = settings.get("reads", (existing or {}).get("reads"))
    if owned and reads_now is None:
        raise AppsError("invalid", "an owned app needs --reads: org (every repo in the org), REPO[,REPO...], or public")
    readable = await _readable(api, org, reads_now) if owned and reads_now is not None else None
    # Reading as nobody gets only public access policies, which already let anyone read.
    prefixes = await _virtual_prefixes(api, org, readable) if readable is not None and reads_now != "public" else None
    if existing is None:
        create = {"name": app, **({"bucket": bucket} if bucket else {}), **kind_setting, **settings}
        return Plan(
            org,
            app,
            files,
            None,
            create=create,
            readable_by_anyone=readable,
            virtual_prefixes_readable_by_anyone=prefixes,
            thumbnail=thumbnail,
        )
    changes = {k: v for k, v in settings.items() if existing.get(k) != v}
    unchanged: list[str] = []
    if existing.get("current_deploy_id"):
        manifest = await api.json("GET", f"/orgs/{org}/apps/{app}/deploys/{existing['current_deploy_id']}/manifest")
        current = {(e["sha256"], e["size"]) for e in manifest["files"].values()}
        unchanged = [f.path for f in files if (f.sha256, f.size) in current]
    return Plan(
        org,
        app,
        files,
        existing,
        changes=changes,
        unchanged=unchanged,
        readable_by_anyone=readable,
        virtual_prefixes_readable_by_anyone=prefixes,
        thumbnail=thumbnail,
    )


async def _readable(api: AppsHttpClient, org: str, reads: str | list[str]) -> list[str]:
    """The org's repos an owned app reads, so anyone can through it: the org's repos today for
    "org" (and any made later), its fully public ones for "public" (which anyone could read
    anyway), or the listed ones."""
    if reads not in ("org", "public"):
        return list(reads)
    repos = await api.json("GET", f"/orgs/{org}/repos")
    return sorted(r["name"] for r in repos if reads == "org" or r.get("visibility") == "PUBLIC")


async def _virtual_prefixes(api: AppsHttpClient, org: str, repos: list[str]) -> list[dict[str, Any]]:
    """Each virtual chunk prefix behind ``repos``, the repos using it, and whether its bucket is read
    anonymously (so already public)."""
    try:
        buckets = await api.json("GET", f"/orgs/{org}/buckets")
        anonymous = {b["nickname"] for b in buckets if (b.get("auth_config") or {}).get("method") == "anonymous"}
    except AppsError:
        anonymous = set()
    found: dict[str, dict[str, Any]] = {}
    for repo in repos:
        r = await api.call("GET", f"/repos/icechunk/{org}/{repo}/virtual-chunk-containers", allow_404=True)
        for prefix, nickname in (r.json() if r.status_code == 200 else {}).items():
            if prefix.startswith("vcc://"):
                continue
            entry = found.setdefault(prefix, {"prefix": prefix, "repos": [], "public_bucket": nickname in anonymous})
            entry["repos"].append(repo)
    return sorted(found.values(), key=lambda e: e["prefix"])


def describe_virtual_prefixes(prefixes: list[dict[str, Any]]) -> list[str]:
    """Lines warning what an owned app publishes beyond its repos' chunks."""
    if not prefixes:
        return []
    width = max(len(p["prefix"]) for p in prefixes)
    lines = ["Anyone can also read everything under these virtual chunk prefixes, not just the repos' chunks:"]
    for p in prefixes:
        state = "anonymous bucket: already public" if p["public_bucket"] else "private bucket: all of it readable"
        lines.append(f"  {p['prefix']:<{width}}  ({', '.join(p['repos'])})  {state}")
    if not all(p["public_bucket"] for p in prefixes):
        lines.append("Narrow a repo's virtual chunk containers to its data to limit this.")
    return lines


async def apply(api: AppsHttpClient, plan: Plan, *, activate: bool, log: Callable[[str], Any]) -> dict[str, Any]:
    """Deploy as planned. Returns the app, the deploy, and how many files were uploaded."""
    base = f"/orgs/{plan.org}/apps/{plan.app}"
    if plan.create is not None:
        created = await api.json("POST", f"/orgs/{plan.org}/apps", json=plan.create)
        log(f"Created app {plan.app} in {plan.org} ({describe_settings(created)}, bucket {created['bucket']})")
        if plan.readable_by_anyone is not None:
            log(f"Anyone can read these repos through it: {', '.join(plan.readable_by_anyone) or 'none yet'}")
        for line in describe_virtual_prefixes(plan.virtual_prefixes_readable_by_anyone or []):
            log(line)
    elif plan.changes:
        await api.json("PATCH", base, json=plan.changes)
        log(f"Updated app {plan.app}: {', '.join(sorted(plan.changes))}")

    manifest = [{"path": f.path, "size": f.size, "sha256": f.sha256} for f in plan.files]
    started = await api.json("POST", f"{base}/deploys", json={"files": manifest})
    deploy_id = started["id"]
    to_upload = set(started.get("upload", [f.path for f in plan.files]))
    uploads = [f for f in plan.files if f.path in to_upload]
    size = sum(f.size for f in uploads)
    log(f"Deploy {deploy_id}: uploading {len(uploads)} of {len(plan.files)} files ({size / 1024:.0f} KiB)")

    limit = asyncio.Semaphore(UPLOAD_CONCURRENCY)

    async def upload(f: LocalFile) -> None:
        async with limit:
            await api.call("PUT", f"{base}/deploys/{deploy_id}/files/{quote(f.path)}", content=f.source.read_bytes())

    await asyncio.gather(*(upload(f) for f in uploads))
    done = await api.json("POST", f"{base}/deploys/{deploy_id}/finalize", params={"activate": str(activate).lower()})
    log(f"Deploy {deploy_id} is ready" + (" and current" if activate else " (not activated)"))
    if plan.thumbnail is not None:
        await set_thumbnail(api, plan.org, plan.app, plan.thumbnail)
        log(f"Set the thumbnail from {plan.thumbnail.name} (public to anyone with its URL)")
    app = await api.json("GET", base)
    return {
        "app": app,
        "deploy": done,
        # Where people open and share it.
        "url": app.get("url"),
        "created": plan.create is not None,
        "uploaded": len(uploads),
        "unchanged": len(plan.files) - len(uploads),
    }


def describe_settings(app: dict[str, Any]) -> str:
    described = f"{app.get('kind', 'oauth')} app, visibility {app.get('visibility', 'PRIVATE')}, scopes {','.join(app.get('scopes', []))}"
    reads = app.get("reads")
    if reads is not None:
        described += f", reads {reads if isinstance(reads, str) else ','.join(reads)}"
    return described

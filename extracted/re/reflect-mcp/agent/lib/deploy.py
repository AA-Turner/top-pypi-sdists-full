"""
Cloudflare deployer for Governance Signal.

Two deploy strategies:
  1. Worker (default) — deploys the landing page as a CF Worker script that
     inlines the HTML and serves it via a zone route. Reliable: CF Workers API
     works correctly. CF Pages direct upload API is broken (files silently
     dropped; deploy stage never activates).
  2. Pages (legacy) — kept for reference; DO NOT USE until CF Pages direct
     upload API is confirmed working.

Usage (CLI):
  reflect-deploy landing                    # deploy landing page via CF Worker
  reflect-deploy landing --dry-run          # show what would happen, no API calls
  reflect-deploy landing --pages            # use CF Pages (broken; for debugging only)

Or via Python:
  from agent.lib.deploy import deploy_landing_worker
  deploy_landing_worker()

Secrets file:
  agent/secrets/cloudflare.env
  Required vars: CLOUDFLARE_EMAIL, CLOUDFLARE_ACCOUNT_ID, CLOUDFLARE_API_KEY

Zone secrets:
  agent/secrets/cloudflare.zone_id
  Required for Worker route setup.
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any

if not __package__:  # started by path: put the code on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from agent.lib.roots import instance_root  # noqa: E402

# ── paths ────────────────────────────────────────────────────────────────────

ROOT = instance_root()
SECRETS_FILE = ROOT / "agent/secrets/cloudflare.env"
LANDING_PAGE = ROOT / "agent/content/landing-page/index.html"

CF_API_BASE = "https://api.cloudflare.com/client/v4"
CF_PAGES_PROJECT = "governance-signal"
CF_PAGES_PRODUCTION_BRANCH = "main"
CF_WORKER_NAME = "governance-signal-landing"
CF_WORKER_ROUTE = "governancesignal.org/*"
ZONE_ID_FILE = ROOT / "agent/secrets/cloudflare.zone_id"


# ── exceptions ────────────────────────────────────────────────────────────────


class DeployError(Exception):
    """Raised when a deployment step cannot proceed."""


# ── secrets loading ───────────────────────────────────────────────────────────


def _load_secrets(path: Path = SECRETS_FILE) -> dict[str, str]:
    """Parse a KEY=VALUE env file into a dict. Handles quoted values and comments."""
    if not path.exists():
        raise DeployError(
            f"Secrets file not found: {path}\n"
            "Expected CLOUDFLARE_EMAIL, CLOUDFLARE_ACCOUNT_ID, CLOUDFLARE_API_KEY"
        )

    secrets: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        # Strip optional 'export ' prefix (bash-compatible env files)
        if line.startswith("export "):
            line = line[len("export "):].strip()
        if "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        # Only store non-empty values (don't overwrite a real value with a blank placeholder)
        if value:
            secrets[key] = value

    required = ["CLOUDFLARE_EMAIL", "CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_KEY"]
    missing = [k for k in required if not secrets.get(k)]
    if missing:
        raise DeployError(f"Missing required secret(s): {', '.join(missing)}")

    return secrets


# ── httpx client ──────────────────────────────────────────────────────────────


def _get_httpx():
    try:
        import httpx
        return httpx
    except ImportError:
        raise RuntimeError("httpx is required. It should already be in dependencies.")


def _cf_headers(secrets: dict[str, str]) -> dict[str, str]:
    return {
        "X-Auth-Email": secrets["CLOUDFLARE_EMAIL"],
        "X-Auth-Key": secrets["CLOUDFLARE_API_KEY"],
    }


def _cf_get(client: Any, url: str, secrets: dict[str, str]) -> dict:
    """GET a CF API URL; return parsed JSON. Raises DeployError on HTTP error."""
    resp = client.get(url, headers=_cf_headers(secrets))
    if resp.status_code not in (200, 404):
        raise DeployError(f"GET {url} → HTTP {resp.status_code}: {resp.text[:400]}")
    return resp.json()


def _cf_post_json(client: Any, url: str, body: dict, secrets: dict[str, str]) -> dict:
    """POST JSON to a CF API URL; return parsed response."""
    resp = client.post(
        url,
        headers={**_cf_headers(secrets), "Content-Type": "application/json"},
        content=json.dumps(body).encode(),
    )
    resp.raise_for_status()
    return resp.json()


# ── project creation ──────────────────────────────────────────────────────────


def _ensure_project(
    client: Any,
    account_id: str,
    project_name: str,
    secrets: dict[str, str],
    dry_run: bool = False,
) -> bool:
    """Ensure the CF Pages project exists. Returns True if it was created, False if it existed."""
    url = f"{CF_API_BASE}/accounts/{account_id}/pages/projects/{project_name}"
    result = _cf_get(client, url, secrets)

    if result.get("success"):
        print(f"  Project '{project_name}' already exists.")
        return False

    print(f"  Project '{project_name}' not found — creating...")
    if dry_run:
        print(f"  [DRY-RUN] Would POST to create project '{project_name}'")
        return True

    create_url = f"{CF_API_BASE}/accounts/{account_id}/pages/projects"
    create_result = _cf_post_json(
        client,
        create_url,
        {"name": project_name, "production_branch": CF_PAGES_PRODUCTION_BRANCH},
        secrets,
    )
    if not create_result.get("success"):
        raise DeployError(f"Failed to create project: {create_result.get('errors', create_result)}")
    print(f"  Project '{project_name}' created ✓")
    return True


# ── file upload ────────────────────────────────────────────────────────────────


def _sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _upload_file(
    client: Any,
    account_id: str,
    project_name: str,
    file_path: Path,
    cf_path: str,
    secrets: dict[str, str],
    dry_run: bool = False,
) -> dict:
    """Upload a single file to CF Pages via direct upload.

    CF Pages direct upload format:
      - multipart/form-data
      - 'manifest' field: JSON {"<cf_path>": "<sha256>"}
      - '<sha256>' field: raw file bytes with correct content-type
    """
    if not file_path.exists():
        raise DeployError(f"File to deploy not found: {file_path}")

    file_bytes = file_path.read_bytes()
    file_hash = _sha256_hex(file_bytes)
    # CF Pages expects manifest keys to start with "/" (e.g. "/index.html")
    cf_path_norm = cf_path if cf_path.startswith("/") else f"/{cf_path}"
    manifest = json.dumps({cf_path_norm: file_hash})

    # Guess content type
    suffix = file_path.suffix.lower()
    content_type_map = {
        ".html": "text/html; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".js": "application/javascript",
        ".json": "application/json",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".svg": "image/svg+xml",
        ".ico": "image/x-icon",
        ".txt": "text/plain; charset=utf-8",
    }
    file_content_type = content_type_map.get(suffix, "application/octet-stream")

    print(f"  File: {file_path.name} ({len(file_bytes):,} bytes, sha256={file_hash[:12]}…)")

    if dry_run:
        print(f"  [DRY-RUN] Would upload {cf_path} to {project_name}")
        return {"success": True, "result": {"url": f"{project_name}.pages.dev", "id": "dry-run"}}

    httpx = _get_httpx()
    url = f"{CF_API_BASE}/accounts/{account_id}/pages/projects/{project_name}/deployments"
    resp = client.post(
        url,
        headers=_cf_headers(secrets),
        files={
            "manifest": (None, manifest.encode(), "application/json"),
            # branch=main ensures this is treated as a production deployment
            "branch": (None, "main".encode(), "text/plain"),
            file_hash: (file_path.name, file_bytes, file_content_type),
        },
        timeout=60.0,
    )

    if resp.status_code not in (200, 201):
        raise DeployError(f"Upload failed (HTTP {resp.status_code}): {resp.text[:600]}")

    return resp.json()


# ── worker deploy ────────────────────────────────────────────────────────────


def _build_worker_script(html: str) -> str:
    """Wrap landing page HTML in a CF Worker that serves it inline."""
    # JS template literals can't contain unescaped backticks or ${ sequences
    html_safe = html.replace("\\", "\\\\").replace("`", "\\`").replace("${", "\\${")
    parts = [
        "addEventListener('fetch', event => {\n",
        "  event.respondWith(handleRequest(event.request))\n",
        "})\n\n",
        "const HTML = `",
        html_safe,
        "`;\n\n",
        "async function handleRequest(request) {\n",
        "  const url = new URL(request.url)\n",
        "  if (url.pathname === '/' || url.pathname === '/index.html') {\n",
        "    return new Response(HTML, {\n",
        "      headers: {\n",
        "        'Content-Type': 'text/html; charset=utf-8',\n",
        "        'Cache-Control': 'public, max-age=3600',\n",
        "      }\n",
        "    })\n",
        "  }\n",
        "  return new Response('Not Found', { status: 404 })\n",
        "}\n",
    ]
    return "".join(parts)


def deploy_landing_worker(
    dry_run: bool = False,
    secrets_path: Path = SECRETS_FILE,
    landing_path: Path = LANDING_PAGE,
    zone_id_path: Path | None = ZONE_ID_FILE,
    *,
    worker_name: str = CF_WORKER_NAME,
    route_patterns: list[str] | tuple[str, ...] | None = None,
    zone_id: str | None = None,
) -> None:
    """Deploy a landing page via a CF Worker script (general).

    The Worker inlines HTML from ``landing_path`` and serves it from the
    given zone via one or more route patterns. Reliable; CF Pages direct
    upload API silently drops files, so Workers are the canonical path
    for all landing pages in the substrate.

    Args:
      dry_run: print intent without calling the CF API.
      secrets_path: path to the CF env (account id, email, API key).
      landing_path: path to the built landing HTML.
      zone_id_path: file containing the zone id (read if ``zone_id`` is
        None). Set to None to require ``zone_id`` inline.
      worker_name: CF Worker script name (e.g. ``"foo-landing"``).
      route_patterns: list of zone route patterns to bind the Worker to
        (e.g. ``["foo.com/*", "www.foo.com/*"]``). When None, defaults to
        ``[CF_WORKER_ROUTE]`` (governancesignal.org) for backward compat.
      zone_id: inline zone id string; takes precedence over
        ``zone_id_path`` when provided.

    Steps:
      1. Build Worker script (HTML inlined as template literal)
      2. PUT /workers/scripts/{worker_name} to deploy
      3. For each route pattern, ensure zone route → worker exists
    """
    httpx = _get_httpx()
    secrets = _load_secrets(secrets_path)
    account_id = secrets["CLOUDFLARE_ACCOUNT_ID"]

    # Resolve zone id: inline string wins over file
    if zone_id is None:
        if zone_id_path is None:
            raise DeployError("Must provide either zone_id or zone_id_path")
        if not zone_id_path.exists():
            raise DeployError(f"Zone ID file not found: {zone_id_path}")
        zone_id = zone_id_path.read_text().strip()
        if not zone_id:
            raise DeployError(f"Zone ID file is empty: {zone_id_path}")

    # Resolve route patterns
    if route_patterns is None:
        route_patterns = [CF_WORKER_ROUTE]
    elif isinstance(route_patterns, str):
        # Tolerate a single-string arg
        route_patterns = [route_patterns]
    if not route_patterns:
        raise DeployError("route_patterns must be non-empty")

    # Load landing page
    if not landing_path.exists():
        raise DeployError(f"Landing page not found: {landing_path}")
    html = landing_path.read_text(encoding="utf-8")

    prefix = "[DRY-RUN] " if dry_run else ""
    print(f"→ {prefix}Deploying landing page via CF Worker: {worker_name}")
    print(f"  Account: {account_id[:8]}…  Zone: {zone_id[:8]}…")
    print(f"  HTML: {len(html):,} bytes from {landing_path.name}")
    print(f"  Routes: {', '.join(route_patterns)}")

    script = _build_worker_script(html)
    print(f"  Worker script: {len(script):,} bytes")

    if dry_run:
        print(f"\n→ [DRY-RUN] Would deploy Worker and add routes {route_patterns}")
        return

    headers = {
        "X-Auth-Email": secrets["CLOUDFLARE_EMAIL"],
        "X-Auth-Key": secrets["CLOUDFLARE_API_KEY"],
    }

    with httpx.Client() as client:
        # 1. Deploy Worker script
        print(f"→ Uploading Worker script…")
        resp = client.put(
            f"{CF_API_BASE}/accounts/{account_id}/workers/scripts/{worker_name}",
            headers={**headers, "Content-Type": "application/javascript"},
            content=script.encode("utf-8"),
            timeout=60.0,
        )
        if resp.status_code not in (200, 201):
            raise DeployError(f"Worker deploy failed (HTTP {resp.status_code}): {resp.text[:400]}")
        result = resp.json()
        if not result.get("success"):
            raise DeployError(f"Worker deploy API error: {result.get('errors')}")
        print(f"  ✓ Worker deployed: {result['result']['id']}")

        # 2. Ensure routes exist
        print(f"→ Checking zone routes…")
        resp = client.get(
            f"{CF_API_BASE}/zones/{zone_id}/workers/routes",
            headers=headers,
            timeout=30.0,
        )
        if resp.status_code != 200:
            raise DeployError(f"Route list failed (HTTP {resp.status_code}): {resp.text[:200]}")
        existing_routes = resp.json().get("result", [])
        existing_patterns = {r.get("pattern"): r for r in existing_routes}

        for pattern in route_patterns:
            if pattern in existing_patterns:
                print(f"  ✓ Route already exists: {pattern} (id: {existing_patterns[pattern]['id']})")
                continue
            resp = client.post(
                f"{CF_API_BASE}/zones/{zone_id}/workers/routes",
                headers={**headers, "Content-Type": "application/json"},
                json={"pattern": pattern, "script": worker_name},
                timeout=30.0,
            )
            if resp.status_code not in (200, 201):
                raise DeployError(f"Route creation failed (HTTP {resp.status_code}): {resp.text[:200]}")
            route_result = resp.json()
            if not route_result.get("success"):
                raise DeployError(f"Route creation API error: {route_result.get('errors')}")
            print(f"  ✓ Route created: {pattern} (id: {route_result['result']['id']})")

    # Best-effort "live at" URL from the first route pattern
    first_route = route_patterns[0]
    host = first_route.split("/", 1)[0]
    print(f"\n✓ Landing page live at https://{host}/")
    print(f"  Worker: {worker_name}")
    print(f"  Routes: {', '.join(route_patterns)}")


# ── main deploy function (CF Pages legacy) ────────────────────────────────────


def deploy_landing(
    dry_run: bool = False,
    skip_create: bool = False,
    secrets_path: Path = SECRETS_FILE,
    landing_path: Path = LANDING_PAGE,
) -> None:
    """Deploy the landing page to Cloudflare Pages.

    Args:
        dry_run: Print what would happen; make no API calls.
        skip_create: Skip the project existence check (faster if project is known to exist).
        secrets_path: Override the default secrets file path.
        landing_path: Override the default landing page file path.
    """
    httpx = _get_httpx()
    secrets = _load_secrets(secrets_path)
    account_id = secrets["CLOUDFLARE_ACCOUNT_ID"]

    prefix = "[DRY-RUN] " if dry_run else ""
    print(f"→ {prefix}Deploying to Cloudflare Pages: {CF_PAGES_PROJECT}")
    print(f"  Account: {account_id[:8]}…")

    with httpx.Client() as client:
        # 1. Ensure project exists
        if not skip_create:
            _ensure_project(client, account_id, CF_PAGES_PROJECT, secrets, dry_run=dry_run)
        else:
            print(f"  Skipping project check (--skip-create)")

        # 2. Upload file
        print(f"→ {prefix}Uploading...")
        result = _upload_file(
            client,
            account_id,
            CF_PAGES_PROJECT,
            landing_path,
            "index.html",
            secrets,
            dry_run=dry_run,
        )

    if dry_run:
        print(f"\n→ [DRY-RUN] Deploy complete (no changes made).")
        return

    if result.get("success"):
        r = result.get("result", {})
        deployment_url = r.get("url", "")
        deployment_id = r.get("id", "?")
        latest_stage = r.get("latest_stage", {}).get("name", "?")

        if deployment_url:
            # CF Pages API already includes https:// in the url field
            clean_url = deployment_url if deployment_url.startswith("http") else f"https://{deployment_url}"
            print(f"\n✓ Deployed: {clean_url}")
        else:
            print(f"\n✓ Deployed to {CF_PAGES_PROJECT}.pages.dev")

        print(f"  ID: {deployment_id}")
        print(f"  Stage: {latest_stage}")
        print(f"\n  CDN propagation typically takes 1–10 minutes for first deploy.")
        print(f"  Dashboard: https://dash.cloudflare.com/pages")
        print(f"  Custom domain: add CNAME for governancesignal.org → {CF_PAGES_PROJECT}.pages.dev")
    else:
        errors = result.get("errors", result)
        raise DeployError(f"Deployment returned errors: {errors}")


# ── CLI ───────────────────────────────────────────────────────────────────────


def _cli(argv: list[str] | None = None) -> None:
    """CLI entry point for reflect-deploy.

    Commands:
      landing                      deploy landing page via CF Worker (default)
      landing --dry-run            show what would happen, no API calls
      landing --pages              use CF Pages instead (broken; debug only)
    """
    if argv is None:
        argv = sys.argv[1:]

    if not argv:
        print(__doc__)
        sys.exit(1)

    cmd = argv[0].lower()
    dry_run = "--dry-run" in argv
    use_pages = "--pages" in argv

    try:
        if cmd == "landing":
            if use_pages:
                # Legacy CF Pages path — kept for debugging; file upload is broken
                skip_create = "--skip-create" in argv
                deploy_landing(dry_run=dry_run, skip_create=skip_create)
            else:
                deploy_landing_worker(dry_run=dry_run)
        else:
            print(f"Unknown command: '{cmd}'")
            print("Available commands: landing")
            sys.exit(1)

    except DeployError as e:
        print(f"\nError: {e}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nAborted.")
        sys.exit(130)


if __name__ == "__main__":
    _cli()

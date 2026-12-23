"""Health check and self-update endpoints."""

from __future__ import annotations

import asyncio
import logging
import re
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request

from agntspace.infra.bind import is_loopback_host
from agntspace.infra.editable_update import (
    auto_apply_blocked,
    commits_behind_main,
    origin_main_version,
    read_project_version,
    rebuild_served_ui,
    update_editable_checkout,
)
from agntspace.infra.install_kind import (
    PIP,
    SOURCE,
    InstallInfo,
    blocked_reason,
    detect_install,
    installed_from_file,
    probe_loaded_install,
    running_package_dir,
    running_version,
    source_checkout_root,
    upgrade_landed,
)
from agntspace.infra.process_flags import console_python, no_window_kwargs

router = APIRouter(tags=["health"])
log = logging.getLogger(__name__)

# Cached PyPI version check (refreshed at most every 6 hours)
_pypi_cache: dict[str, object] = {"version": None, "checked_at": 0.0, "failed": False}
_PYPI_CHECK_INTERVAL = 6 * 3600  # seconds
# A check the person asked for ("Check for updates", the Update button) does
# not wait out the six hours: on 2026-11-19 a release published 40 minutes
# earlier was invisible, and Update answered "Already up to date" from the
# same cached answer. The floor only stops a held-down button from asking
# PyPI on every click.
_PYPI_FORCED_INTERVAL = 30.0  # arch:deterministic — request courtesy floor, not content strategy
# Editable installs update from origin/main. Cache the fetch briefly so a
# dashboard remount does not fetch twice, without hiding a merge for hours.
_git_version_cache: dict[str, object] = {"version": None, "checked_at": 0.0}
_GIT_VERSION_INTERVAL = 60.0
_git_behind_cache: dict[str, object] = {"behind": None, "checked_at": 0.0}
# pip downloads the wheel and any changed dependency. 120 s was too short on
# a slow link, and the failure read as a broken update.
_PIP_TIMEOUT_S = 300  # arch:deterministic — subprocess ceiling, not content strategy


def _install() -> InstallInfo:
    """How this server was installed. One answer for the banner, the Update
    button and the version line; see ``infra/install_kind.py``."""
    return detect_install()


def _is_editable_install() -> bool:
    """True for a git checkout of AgntSpace that this process runs from."""
    try:
        return _install().kind == SOURCE
    except Exception:
        return False


def _source_root() -> Path | None:
    """The checkout a source install updates with git, or None."""
    try:
        return source_checkout_root(running_package_dir())
    except Exception:
        return None


def _get_version() -> str:
    """The running version. One reader, shared with the boot shell, which
    must answer ``/api/health`` before this module can be imported."""
    try:
        return running_version()
    except Exception:
        return "dev"


def _parse_version(v: str) -> tuple[int, ...]:
    """Parse '1.12.0' into (1, 12, 0) for comparison."""
    try:
        return tuple(int(x) for x in v.split("."))
    except (ValueError, AttributeError):
        return (0,)


async def _check_pypi_latest(*, force: bool = False) -> str | None:
    """The latest agntspace version on PyPI.

    Cached for six hours for the background callers (the sidebar's hourly
    poll, the heartbeat). ``force=True`` is a check the person asked for: it
    asks PyPI again unless the last answer is under 30 seconds old. When PyPI
    cannot be reached the last known version is returned and
    ``_pypi_check_failed()`` says so, so a caller never reports "up to date"
    for a check that did not happen.
    """
    now = time.time()
    fresh_for = _PYPI_FORCED_INTERVAL if force else _PYPI_CHECK_INTERVAL
    if (
        _pypi_cache["version"] is not None
        and now - float(_pypi_cache["checked_at"]) < fresh_for
    ):
        return _pypi_cache["version"]  # type: ignore[return-value]

    try:
        import httpx
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get("https://pypi.org/pypi/agntspace/json")
            if resp.status_code == 200:
                data = resp.json()
                latest = data.get("info", {}).get("version")
                if latest:
                    _pypi_cache["version"] = latest
                    _pypi_cache["checked_at"] = now
                    _pypi_cache["failed"] = False
                    return latest
    except Exception:
        pass
    _pypi_cache["failed"] = True
    return _pypi_cache.get("version")  # type: ignore[return-value]


def _pypi_check_failed() -> bool:
    """True when the most recent attempt to ask PyPI got no answer."""
    return bool(_pypi_cache.get("failed"))


def _pypi_checked_at() -> str | None:
    """When PyPI last answered, as an ISO timestamp, or None when it never has."""
    stamp = float(_pypi_cache.get("checked_at") or 0.0)
    if stamp <= 0:
        return None
    return datetime.fromtimestamp(stamp, tz=UTC).isoformat(timespec="seconds")


async def _check_origin_main_version(start: Path) -> str | None:
    """Version on origin/main, or None when git cannot answer."""
    now = time.time()
    if now - float(_git_version_cache["checked_at"]) < _GIT_VERSION_INTERVAL:
        cached = _git_version_cache["version"]
        return cached if isinstance(cached, str) else None
    version = await asyncio.to_thread(origin_main_version, start)
    _git_version_cache["version"] = version
    _git_version_cache["checked_at"] = now
    return version


async def _check_commits_behind(start: Path) -> int | None:
    """Commits on origin/main this checkout lacks, or None when git cannot answer."""
    now = time.time()
    if now - float(_git_behind_cache["checked_at"]) < _GIT_VERSION_INTERVAL:
        cached = _git_behind_cache["behind"]
        return cached if isinstance(cached, int) else None
    behind = await asyncio.to_thread(commits_behind_main, start)
    _git_behind_cache["behind"] = behind
    _git_behind_cache["checked_at"] = now
    return behind


_UI_ENTRY_RE = re.compile(r"assets/(index-[A-Za-z0-9_-]+\.js)")
_ui_entry_cache: dict[str, object] = {"key": None, "entry": ""}


def served_ui_entry(ui_dist: Path | None) -> str:
    """The entry chunk the served ``index.html`` loads (``index-<hash>.js``) —
    the one fact a RUNNING page can compare with its own to learn that the
    UI was rebuilt under it. A rebuild replaces every hashed chunk on disk,
    so an open tab's next lazy import fails; before 2026-09-10 its single
    guarded reload could fall inside a restart window and leave a white
    page with a composer that said "reconnecting". Re-read when index.html's
    mtime changes (a rebuild while the server runs); ``""`` with no served
    UI. Never raises.

    The cache is keyed on the file's path, mtime and size, never the mtime
    alone: Linux stamps file times from a coarse clock (about 4 ms), so two
    different ``index.html`` files written within one tick share an mtime,
    and an mtime-only key answered for the wrong file (seen 2026-11-12 on a
    fast CI runner, where two tests wrote their dists in the same tick)."""
    if ui_dist is None:
        return ""
    index = Path(ui_dist) / "index.html"
    try:
        stat = index.stat()
    except OSError:
        return ""
    key = (str(index), stat.st_mtime_ns, stat.st_size)
    if _ui_entry_cache["key"] == key:
        return str(_ui_entry_cache["entry"])
    try:
        match = _UI_ENTRY_RE.search(index.read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return ""
    entry = match.group(1) if match else ""
    _ui_entry_cache.update({"key": key, "entry": entry})
    return entry


@router.get("/health")
async def health(request: Request) -> dict:
    """Liveness + readiness probe.

    Always returns 200 ``status: "ok"`` as long as the HTTP server can
    respond — that's liveness. Readiness is reported alongside so ops
    tools (systemd, scheduled-task supervisors, healthcheck dashboards)
    can distinguish "still booting" from "dead":

    - ``ready: false`` + ``boot_phase: "building_graph"`` → knowledge
      graph still scanning the vault; chat/journal/settings work, graph
      queries return empty results until the build completes.
    - ``ready: true`` + ``boot_phase: "ready"`` → all subsystems up.
    - ``ready: false`` + ``boot_phase: "graph_build_failed"`` → the
      background build raised; server continues to serve everything
      else, but graph queries are permanently empty until the next boot.
    """
    setup_mode = getattr(request.app.state, "setup_mode", False)
    ready = bool(getattr(request.app.state, "ready", False))
    boot_phase = str(getattr(request.app.state, "boot_phase", "unknown"))
    graph_progress = getattr(request.app.state, "graph_progress", None)
    # Phase 2 of the process split (2026-05-11): surface the resolved
    # process_mode so an external supervisor / multi-process integration
    # test can verify the right kind is running. ``ProcessMode`` is a
    # str-valued enum; ``.value`` gives the canonical lowercase string.
    # Falls back to ``"singleton"`` when the field hasn't been wired
    # (setup mode, tests with a bare app object).
    _mode = getattr(request.app.state, "process_mode", None)
    process_mode = _mode.value if _mode is not None else "singleton"
    from agntspace.infra.timezone import get_tz_name
    _settings_state = getattr(request.app.state, "settings", None)
    return {
        "status": "ok",
        "version": _get_version(),
        "setup_mode": setup_mode,
        "timezone": get_tz_name(),
        "ready": ready,
        "boot_phase": boot_phase,
        "graph_progress": graph_progress,
        "process_mode": process_mode,
        # Remote-node N2: parked = the vault moved to `moved_to`; the Shell's banner reads these.
        "parked": bool(getattr(_settings_state, "parked", False)),
        "moved_to": str(getattr(_settings_state, "moved_to", "") or ""),
        "moved_at": str(getattr(_settings_state, "moved_at", "") or ""),
        # The entry chunk this server serves; a page whose own differs was
        # rebuilt under (the Shell's banner says so and offers Reload).
        "ui_entry": served_ui_entry(getattr(request.app.state, "ui_dist", None)),
    }


@router.get("/stats")
async def stats() -> dict:
    """PyPI downloads (total, summed over all tracked days) + GitHub stars for the landing page."""
    downloads = None
    stars = None
    try:
        import httpx
        async with httpx.AsyncClient(timeout=5.0) as client:
            pypi_resp, gh_resp = await asyncio.gather(
                client.get("https://pypistats.org/api/packages/agntspace/overall?mirrors=false"),
                client.get(
                    "https://api.github.com/repos/agntspace/agntspace",
                    headers={"Accept": "application/vnd.github.v3+json"},
                ),
                return_exceptions=True,
            )
            if not isinstance(pypi_resp, Exception) and pypi_resp.status_code == 200:
                rows = pypi_resp.json().get("data", [])
                total = sum(
                    int(row.get("downloads", 0))
                    for row in rows
                    if row.get("category") == "without_mirrors"
                )
                downloads = total if total > 0 else None
            if not isinstance(gh_resp, Exception) and gh_resp.status_code == 200:
                stars = gh_resp.json().get("stargazers_count")
    except Exception:
        pass
    return {"downloads": downloads, "stars": stars}


@router.get("/version")
async def version_check(refresh: bool = False) -> dict:
    """Check if a newer version is available on PyPI.

    ``refresh=true`` is "Check for updates now": it asks PyPI again instead
    of answering from the six-hour cache.
    """
    current = _get_version()
    latest = await _check_pypi_latest(force=refresh)
    info = _install()
    # A source checkout installs origin/main, not the PyPI wheel. Advertising
    # the wheel (often a phantom release behind main) makes Update look
    # finished on a version the page will never become.
    source_root = _source_root() if info.kind == SOURCE else None
    commits_behind: int | None = None
    if source_root is not None:
        git_latest = await _check_origin_main_version(source_root)
        if git_latest:
            latest = git_latest
        # A merge changes main without changing the version. The version
        # alone left a server a day behind main with no badge (2026-11-15).
        commits_behind = await _check_commits_behind(source_root)

    update_available = False
    if latest and current != "dev":
        update_available = _parse_version(latest) > _parse_version(current)
    if commits_behind:
        update_available = True

    return {
        "current": current,
        "latest": latest,
        "update_available": update_available,
        "editable": info.kind == SOURCE,
        # What the Update button can do here. A page that offers the button
        # on an install it cannot change sends the user into a failure.
        "install_kind": info.kind,
        "can_self_update": info.can_self_update,
        "update_blocked": info.blocked,
        # Source checkouts only: how far origin/main is ahead, and why the
        # automatic update from main is paused ("" when it is not).
        "commits_behind": commits_behind,
        "auto_update_blocked": auto_apply_blocked() if source_root is not None else "",
        "install_path": str(info.package_dir),
        # pip installs only: the file or URL it was installed from, "" when it
        # came from PyPI. A wheel built from an unreleased commit carries a
        # released version number, so the version alone cannot show it.
        "install_source": installed_from_file() if info.kind == PIP else "",
        # Whether the answer above is a real check. ``check_failed`` means the
        # last attempt to reach PyPI got no answer, so ``latest`` is the last
        # known release (or None), not today's.
        "check_failed": _pypi_check_failed(),
        "checked_at": _pypi_checked_at(),
    }


def _restart_server() -> None:
    """Restart after a self-update — supervision-aware (2026-07-13 fix).

    Delegates to ``infra.self_restart.restart_server``: under a supervisor
    (multiplexer / singleton) it exits with the RESTART sentinel so the
    supervisor respawns a FRESH, still-supervised process; unsupervised runs
    keep the legacy detached-replacement spawn. The old local copy exited 0
    after a detached spawn — which escaped the multiplexer's supervision
    entirely AND collided with the clean-exit-respawn policy.
    """
    from agntspace.infra.self_restart import restart_server

    restart_server(reason="self_update")


def _schedule_restart() -> None:
    """Restart one second from now, after the HTTP response has flushed."""
    asyncio.get_event_loop().call_later(1.0, _restart_server)


def _require_local_self_update(request: Request) -> None:
    """Keep node installation and restart controls on the node itself."""
    # AccessGate writes the principal into the ASGI request scope. Read the
    # scope directly so this cannot be confused with application-lifetime
    # ``app.state`` configuration by the state-name architecture guard.
    principal = request.scope.get("state", {}).get("access_principal")
    if principal is not None:
        local = getattr(principal, "via", "") == "loopback"
    else:
        client = request.client
        local = bool(client and client.host and is_loopback_host(client.host))
    if not local:
        raise HTTPException(status_code=403, detail="Software updates can only be installed from the computer running AgntSpace.")


@router.post("/update")
async def self_update(request: Request) -> dict:
    """Install the latest version from PyPI (or git pull for editable installs) and restart."""
    _require_local_self_update(request)
    current = _get_version()
    info = _install()
    editable = info.kind == SOURCE
    if not info.can_self_update:
        # Nothing was run. Say which install this is, so the answer is not
        # a restart timeout several minutes later.
        return {"status": "failed", "reason": blocked_reason(info), "blocked": info.blocked}

    # The person pressed Update: answer from PyPI as it is now, not from a
    # check made hours before the release they are asking for.
    latest = await _check_pypi_latest(force=True)
    if not editable and (not latest or _parse_version(latest) <= _parse_version(current)):
        if _pypi_check_failed():
            return {
                "status": "failed",
                "reason": "The release server (PyPI) could not be reached, so there is no newer version to install yet. Try again when this computer is online.",
            }
        return {"status": "skipped", "reason": "Already up to date"}

    checked_out = ""
    if editable:
        # Source checkout. Fetch origin/main by name and rebuild <repo>/ui/dist,
        # which is the tree the process serves. parents[4] is server/ (it holds
        # pyproject.toml, so editable detection stays correct) and has no ui/.
        try:
            source_root = _source_root()
            if source_root is None:
                return {"status": "failed", "reason": "This install is not a git checkout of AgntSpace."}
            updated = await asyncio.to_thread(update_editable_checkout, source_root)
            if not updated.ok or updated.repo_root is None:
                log.error("git update failed: %s", updated.reason)
                return {"status": "failed", "reason": updated.reason or "git update failed"}
            rebuilt = await asyncio.to_thread(rebuild_served_ui, updated.repo_root)
            if not rebuilt.ok:
                log.error("UI rebuild failed: %s", rebuilt.reason)
                return {"status": "failed", "reason": rebuilt.reason or "UI rebuild failed"}
            checked_out = read_project_version(updated.repo_root)
        except subprocess.TimeoutExpired:
            return {"status": "failed", "reason": "update timed out"}
    else:
        # PyPI install — run via asyncio.to_thread so the event loop stays
        # responsive. Without this, the UI sits on "Installing update..." for
        # the full pip duration with no liveness signal because /api/health
        # and the dashboard's poll loop are blocked behind subprocess.run.
        # pip writes the interpreter that runs it into the agntspace.exe
        # launcher, and this server is pythonw: console_python keeps every
        # later `agntspace` command (the git hooks too) in a console.
        try:
            result = await asyncio.to_thread(
                subprocess.run,
                [console_python(), "-m", "pip", "install", "--upgrade", "--no-cache-dir", "agntspace"],
                capture_output=True,
                text=True,
                timeout=_PIP_TIMEOUT_S,
                **no_window_kwargs(),
            )
            if result.returncode != 0:
                log.error("pip upgrade failed: %s", result.stderr[-500:] if result.stderr else "unknown")
                return {
                    "status": "failed",
                    "reason": result.stderr.strip().split("\n")[-1] if result.stderr else "pip failed",
                }
        except subprocess.TimeoutExpired:
            return {"status": "failed", "reason": f"pip timed out after {_PIP_TIMEOUT_S}s"}
        # pip exiting 0 is not the update. Ask a fresh interpreter what the
        # restart will load, and restart only when that is newer code in the
        # folder this server runs from.
        loaded = await asyncio.to_thread(probe_loaded_install)
        not_landed = upgrade_landed(loaded, running_dir=info.package_dir, from_version=current)
        if not_landed:
            log.error("pip upgrade did not land: %s", not_landed)
            return {"status": "failed", "reason": not_landed}
        latest = loaded.version if loaded is not None else latest

    _schedule_restart()

    return {
        "status": "restarting",
        "from_version": current,
        "to_version": (checked_out or latest or "latest"),
        "method": "git" if editable else "pip",
    }

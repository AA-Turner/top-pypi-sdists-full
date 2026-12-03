"""Update a source checkout onto origin/main.

The dashboard Update button used ``git pull --ff-only``. That follows the
branch's configured upstream. When that ref is gone, or the fetch spec never
asks for it, git stops with "no such ref was fetched" and the running app
stays on the old build. The page rebuild then looked for ``ui/`` inside
``server/``, so a pull that did succeed still served the previous menu.
"""

from __future__ import annotations

import logging
import re
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from agntspace.infra.process_flags import no_window_kwargs

_MAIN_REF = "+refs/heads/main:refs/remotes/origin/main"
_VERSION_RE = re.compile(r'^version\s*=\s*"([^"]+)"', re.MULTILINE)
_UI_ENTRY_RE = re.compile(r"assets/(index-[A-Za-z0-9_-]+\.js)")

# A shell string, not a list. With shell=True a list runs the first word only
# (`npm`) and treats "run" and "build" as arguments to the shell, so the
# rebuild exits without writing ui/dist. Windows needs the shell so npm.cmd
# resolves; the same string works there.
_NPM_CI = "npm ci"
_NPM_BUILD = "npm run build"
# How often a running owner server looks for origin/main. The wait is
# between checks; a build still runs only when main is actually ahead.
AUTO_APPLY_INTERVAL_S = 90  # arch:deterministic — poll cadence, not content strategy
AUTO_APPLY_FIRST_DELAY_S = 15  # arch:deterministic — let listen win the first seconds of boot

CommandRunner = Callable[[str, Path, int], subprocess.CompletedProcess[str]]
_log = logging.getLogger("agntspace.auto_apply")


@dataclass(frozen=True)
class UpdateResult:
    ok: bool
    reason: str = ""
    repo_root: Path | None = None


def failure_text(result: subprocess.CompletedProcess[str]) -> str:
    """The useful git line, including the missing ref name.

    Git prints that error as two lines. The banner used to keep only the
    last one ("from the remote, but no such ref was fetched").
    """
    text = f"{result.stderr or ''}\n{result.stdout or ''}"
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return "update failed"
    if lines[-1].startswith("from the remote") and len(lines) >= 2:
        return f"{lines[-2]} {lines[-1]}"
    return lines[-1]


def _directory(start: Path) -> Path:
    """Git and npm need a directory. Start passes the cli file; other callers pass a folder."""
    return start.parent if start.is_file() else start


def _timed_out(args: str | list[str], timeout: int) -> subprocess.CompletedProcess[str]:
    """A timeout as an ordinary failed result.

    Raised, it skipped the restart after a pull that had already moved the
    checkout: on 2026-11-15 a busy PC took over 180 s to build the page, the
    loop logged "auto-apply failed", and the server kept running the old code
    on the new files.
    """
    shown = args if isinstance(args, str) else " ".join(args)
    return subprocess.CompletedProcess(args, 124, "", f"{shown} timed out after {timeout} s")


def _run(args: list[str], cwd: Path, timeout: int) -> subprocess.CompletedProcess[str]:
    # git.exe is a console program. The owner server is pythonw, so a bare
    # spawn opens a console window on every 90s update check.
    try:
        return subprocess.run(
            args,
            cwd=str(_directory(cwd)),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            **no_window_kwargs(),
        )
    except subprocess.TimeoutExpired:
        return _timed_out(args, timeout)


def _npm(command: str, cwd: Path, timeout: int) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            command,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            shell=True,
            **no_window_kwargs(),
        )
    except subprocess.TimeoutExpired:
        return _timed_out(command, timeout)


def index_ui_entry(html: str) -> str:
    """The hashed bundle ``ui/dist/index.html`` tells the browser to load."""
    match = _UI_ENTRY_RE.search(html)
    return match.group(1) if match else ""


@dataclass(frozen=True)
class AutoApplyResult:
    """What one check of origin/main decided.

    ``applied`` means the checkout moved. The caller restarts so the new
    code is the process, not only the files. ``rebuilt`` means origin/main
    was already checked out and a stale ``ui/dist`` was rewritten; the
    open page reloads from disk, so the process stays up. ``idle`` means
    nothing changed.
    """

    action: str
    reason: str = ""
    repo_root: Path | None = None


# The last automatic check that could not apply main, for the page banner.
# Before 2026-11-15 a refusal only reached the log: an agent switched the
# served folder to its branch, every check refused, and the owner saw no
# badge while main moved a day ahead.
_last_refusal: dict[str, str] = {"action": "", "reason": ""}


def record_auto_apply(result: AutoApplyResult) -> None:
    """Remember a refused or failed check; forget it once a check succeeds."""
    if result.action in {"refused", "error"}:
        _last_refusal["action"] = result.action
        _last_refusal["reason"] = result.reason
    else:
        _last_refusal["action"] = ""
        _last_refusal["reason"] = ""


def auto_apply_blocked() -> str:
    """Why automatic updates from main are paused, or "" when they are not."""
    return _last_refusal["reason"] if _last_refusal["action"] else ""


def commits_behind_main(start: Path, *, timeout: int = 60) -> int | None:
    """Commits on origin/main that this checkout lacks, or None when git cannot say.

    A merge does not change the version number; only a release does. So a
    source checkout compares commits, not versions, to know it is behind.
    """
    root = _repo_root(start, timeout)
    if root is None:
        return None
    counts = _commit_counts(root, timeout)
    if isinstance(counts, str):
        return None
    return counts[0]


def is_owner_deploy_host(platform: str, owner_flag: str = "") -> bool:
    """The checkout the owner opens is their Windows PC, not a cloud VM.

    A cloud agent also serves ``127.0.0.1:8000``. Restarting that process
    does not change the server the owner uses. ``AGNTSPACE_OWNER_DEPLOY=1``
    marks some other host that really is that server.
    """
    if owner_flag == "1":
        return True
    return platform == "win32"


def auto_apply_enabled(platform: str, owner_flag: str = "", switch: str = "") -> bool:
    """Owner servers apply origin/main on their own. Anywhere else stays put.

    ``switch`` is ``AGNTSPACE_AUTO_UPDATE``. ``0`` / ``false`` / ``off`` /
    ``no`` turns the loop off. An empty switch leaves it on for the owner host.
    """
    if switch.strip().lower() in {"0", "false", "off", "no"}:
        return False
    return is_owner_deploy_host(platform, owner_flag)


def owner_should_auto_apply(
    process_mode: str,
    platform: str,
    owner_flag: str = "",
    switch: str = "",
    *,
    source_checkout: bool,
) -> bool:
    """Only the process that serves the page pulls. Worker and scheduler stay out.

    ``source_checkout`` is whether this process runs from a git checkout of
    AgntSpace (``install_kind.source_checkout_root``). It has no default on
    purpose. Until 2026-11-13 the platform alone decided, so every Windows
    install ran git every 90 seconds on whatever folder held the package:
    nothing for a wheel in a plain site-packages, and a fetch, checkout and
    fast-forward of the user's own repository for a wheel in a virtual
    environment inside it.
    """
    if not source_checkout:
        return False
    if process_mode not in {"", "singleton", "web"}:
        return False
    return auto_apply_enabled(platform, owner_flag, switch)


def read_project_version(repo_root: Path) -> str:
    """Version in ``server/pyproject.toml``, or empty when it cannot be read."""
    try:
        text = (repo_root / "server" / "pyproject.toml").read_text(encoding="utf-8")
    except OSError:
        return ""
    match = _VERSION_RE.search(text)
    return match.group(1) if match else ""


def origin_main_version(start: Path, *, timeout: int = 60) -> str | None:
    """Version of ``origin/main``, fetched by that ref name.

    Editable installs update from git, not from PyPI. The dashboard has to
    advertise this version: a phantom release leaves PyPI behind main, and
    waiting for the PyPI number never reloads the page.
    """
    top = _run(["git", "rev-parse", "--show-toplevel"], start, timeout)
    if top.returncode != 0:
        return None
    root = Path(top.stdout.strip())
    fetched = _run(["git", "fetch", "origin", _MAIN_REF], root, timeout)
    if fetched.returncode != 0:
        return None
    shown = _run(["git", "show", "origin/main:server/pyproject.toml"], root, timeout)
    if shown.returncode != 0:
        return None
    match = _VERSION_RE.search(shown.stdout)
    return match.group(1) if match else None


def rebuild_served_ui(
    repo_root: Path,
    *,
    run: CommandRunner | None = None,
    install_timeout: int = 300,
    # A busy PC (CI runners on the same machine) took over 180 s on 2026-11-15.
    build_timeout: int = 600,
) -> UpdateResult:
    """Write ``<repo>/ui/dist``, the directory the running server serves.

    The server reads ``<repo>/ui/dist`` (``main.py`` walks four parents up
    from the package). A rebuild that looks in ``server/ui``, or that skips
    the build when ``node_modules`` is missing, restarts onto the old page.
    """
    runner = run or _npm
    ui = repo_root / "ui"
    if not (ui / "package.json").is_file():
        return UpdateResult(False, "This checkout has no ui/ to rebuild.", repo_root)
    if not (ui / "node_modules").is_dir():
        installed = runner(_NPM_CI, ui, install_timeout)
        if installed.returncode != 0:
            return UpdateResult(False, failure_text(installed), repo_root)
    built = runner(_NPM_BUILD, ui, build_timeout)
    if built.returncode != 0:
        return UpdateResult(False, failure_text(built), repo_root)
    if not (ui / "dist" / "index.html").is_file():
        return UpdateResult(
            False,
            "npm run build finished without writing ui/dist/index.html.",
            repo_root,
        )
    return UpdateResult(True, "", repo_root)


def _repo_root(start: Path, timeout: int) -> Path | None:
    top = _run(["git", "rev-parse", "--show-toplevel"], start, timeout)
    if top.returncode != 0:
        return None
    text = top.stdout.strip()
    return Path(text) if text else None


def _tracked_paths(status: str) -> list[str]:
    paths: list[str] = []
    for line in status.splitlines():
        if len(line) < 4:
            continue
        path = line[3:].strip()
        if " -> " in path:
            path = path.split(" -> ", 1)[1].strip()
        paths.append(path.strip('"'))
    return paths


def _is_generated(path: str) -> bool:
    """TypeScript's incremental cache. ``tsc -b`` rewrites it, and a dirty
    copy blocks ``git checkout`` even though the next build recreates it."""
    return path.replace("\\", "/").endswith(".tsbuildinfo")


def _split_changes(root: Path, timeout: int) -> tuple[list[str], list[str]] | str:
    dirty = _run(
        ["git", "status", "--porcelain", "--untracked-files=no"],
        root,
        timeout,
    )
    if dirty.returncode != 0:
        return failure_text(dirty)
    generated: list[str] = []
    real: list[str] = []
    for path in _tracked_paths(dirty.stdout):
        if _is_generated(path):
            generated.append(path)
        else:
            real.append(path)
    return generated, real


def _restore_generated(root: Path, paths: list[str], timeout: int) -> str:
    if not paths:
        return ""
    restored = _run(
        ["git", "restore", "--worktree", "--source=HEAD", "--", *paths],
        root,
        timeout,
    )
    if restored.returncode != 0:
        return failure_text(restored)
    return ""


def served_ui_stale(repo_root: Path) -> bool:
    """True when ``ui/dist`` is missing or older than the UI source."""
    ui = repo_root / "ui"
    if not (ui / "package.json").is_file():
        return False
    index = ui / "dist" / "index.html"
    try:
        built = index.stat().st_mtime
    except OSError:
        return True
    roots = [ui / "src", ui / "package.json", ui / "index.html", ui / "vite.config.ts", ui / "tsconfig.json"]
    for entry in roots:
        if not entry.exists():
            continue
        files = entry.rglob("*") if entry.is_dir() else (entry,)
        for path in files:
            if not path.is_file() or path.suffix == ".tsbuildinfo":
                continue
            try:
                if path.stat().st_mtime > built + 1:
                    return True
            except OSError:
                continue
    return False


def ensure_served_ui_current(
    start: Path,
    *,
    run: CommandRunner | None = None,
    timeout: int = 60,
) -> UpdateResult | None:
    """Rebuild ``ui/dist`` when a source checkout's page is older than its source.

    Returns None when ``start`` is not a git checkout. A failed rebuild is
    reported and the caller still boots, so a missing npm does not take the
    server down.
    """
    root = _repo_root(start, timeout)
    if root is None or not served_ui_stale(root):
        return None
    return rebuild_served_ui(root, run=run)


def update_editable_checkout(start: Path, *, timeout: int = 60) -> UpdateResult:
    """Fast-forward the checkout that contains ``start`` onto ``origin/main``.

    ``start`` may be the ``server/`` directory. The git root is the product
    root, which is where ``ui/`` lives. A dirty ``*.tsbuildinfo`` is restored
    first: that file is a build cache, and it is what blocked switching onto
    main on the owner's machine.
    """
    root = _repo_root(start, timeout)
    if root is None:
        top = _run(["git", "rev-parse", "--show-toplevel"], start, timeout)
        return UpdateResult(False, failure_text(top), None)

    fetched = _run(["git", "fetch", "origin", _MAIN_REF], root, timeout)
    if fetched.returncode != 0:
        return UpdateResult(False, failure_text(fetched), root)

    changes = _split_changes(root, timeout)
    if isinstance(changes, str):
        return UpdateResult(False, changes, root)
    generated, real = changes
    restore_error = _restore_generated(root, generated, timeout)
    if restore_error:
        return UpdateResult(False, restore_error, root)
    branch = _run(["git", "rev-parse", "--abbrev-ref", "HEAD"], root, timeout)
    raw_name = (branch.stdout or "").strip()
    detached = raw_name in {"", "HEAD"}
    name = "a detached commit" if detached else raw_name
    if real:
        listed = ", ".join(real[:8])
        return UpdateResult(
            False,
            f"This folder is on {name} and has local changes ({listed}). "
            "Update from main needs a clean checkout.",
            root,
        )
    if detached:
        # A served linked worktree (``.worktrees/served-main``) sits on a
        # detached commit because ``main`` is checked out in the primary
        # checkout, and git refuses to check out one branch in two
        # worktrees. Move the detached HEAD itself, and only forward: a
        # commit that origin/main lacks would become unreachable.
        contained = _run(["git", "merge-base", "--is-ancestor", "HEAD", "origin/main"], root, timeout)
        if contained.returncode != 0:
            return UpdateResult(
                False,
                "This folder is on a detached commit that is not on origin/main. "
                "Update from main would leave that commit behind.",
                root,
            )
        moved = _run(["git", "checkout", "--detach", "origin/main"], root, timeout)
        if moved.returncode != 0:
            return UpdateResult(False, failure_text(moved), root)
        return UpdateResult(True, "", root)
    if name != "main":
        switched = _run(["git", "checkout", "main"], root, timeout)
        if switched.returncode != 0:
            has_main = _run(["git", "rev-parse", "--verify", "--quiet", "refs/heads/main"], root, timeout)
            if has_main.returncode == 0:
                # main exists and still could not be checked out (for
                # example it is in use by another worktree). That is the
                # reason to show; creating main again can only fail with
                # "a branch named 'main' already exists".
                return UpdateResult(False, failure_text(switched), root)
            switched = _run(["git", "checkout", "-b", "main", "origin/main"], root, timeout)
            if switched.returncode != 0:
                return UpdateResult(False, failure_text(switched), root)
            return UpdateResult(True, "", root)

    merged = _run(["git", "merge", "--ff-only", "origin/main"], root, timeout)
    if merged.returncode != 0:
        return UpdateResult(False, failure_text(merged), root)
    return UpdateResult(True, "", root)


def _commit_counts(root: Path, timeout: int) -> tuple[int, int] | str:
    """Commits on origin/main that HEAD lacks, then commits HEAD has that main lacks."""
    fetched = _run(["git", "fetch", "origin", _MAIN_REF], root, timeout)
    if fetched.returncode != 0:
        return failure_text(fetched)
    behind = _run(["git", "rev-list", "--count", "HEAD..origin/main"], root, timeout)
    ahead = _run(["git", "rev-list", "--count", "origin/main..HEAD"], root, timeout)
    if behind.returncode != 0:
        return failure_text(behind)
    if ahead.returncode != 0:
        return failure_text(ahead)
    try:
        return int(behind.stdout.strip() or "0"), int(ahead.stdout.strip() or "0")
    except ValueError:
        return "could not read how far origin/main is"


def apply_pending_main(
    start: Path,
    *,
    run: CommandRunner | None = None,
    timeout: int = 60,
) -> AutoApplyResult:
    """Fast-forward onto origin/main when it is ahead, and rebuild a stale page.

    A checkout that is already there and whose ``ui/dist`` is current
    returns ``idle``. A current checkout with a stale page returns
    ``rebuilt`` and does not need a process restart. Local commits that
    main does not have, and any real dirty tracked file, stop the update.
    A dirty ``*.tsbuildinfo`` does not.
    """
    root = _repo_root(start, timeout)
    if root is None:
        top = _run(["git", "rev-parse", "--show-toplevel"], start, timeout)
        return AutoApplyResult("error", failure_text(top), None)

    counts = _commit_counts(root, timeout)
    if isinstance(counts, str):
        return AutoApplyResult("error", counts, root)
    behind, ahead = counts
    if behind == 0:
        if not served_ui_stale(root):
            return AutoApplyResult("idle", "", root)
        rebuilt = rebuild_served_ui(root, run=run)
        if not rebuilt.ok:
            return AutoApplyResult("error", rebuilt.reason or "UI rebuild failed", root)
        return AutoApplyResult("rebuilt", "", root)

    changes = _split_changes(root, timeout)
    if isinstance(changes, str):
        return AutoApplyResult("error", changes, root)
    generated, real = changes
    if real:
        listed = ", ".join(real[:8])
        return AutoApplyResult(
            "refused",
            f"Local changes ({listed}) are not on origin/main. "
            "The running server was left as it is.",
            root,
        )
    restore_error = _restore_generated(root, generated, timeout)
    if restore_error:
        return AutoApplyResult("error", restore_error, root)
    if ahead > 0:
        return AutoApplyResult(
            "refused",
            "This checkout has commits that are not on origin/main. "
            "The running server was left as it is.",
            root,
        )

    updated = update_editable_checkout(root, timeout=timeout)
    if not updated.ok or updated.repo_root is None:
        return AutoApplyResult("error", updated.reason or "git update failed", root)
    rebuilt = rebuild_served_ui(updated.repo_root, run=run)
    if not rebuilt.ok:
        return AutoApplyResult("applied", rebuilt.reason or "UI rebuild failed", updated.repo_root)
    return AutoApplyResult("applied", "", updated.repo_root)


def auto_apply_forever(
    start: Path,
    *,
    sleep: Callable[[float], None],
    apply: Callable[[Path], AutoApplyResult],
    restart: Callable[[str], None],
    interval: float = AUTO_APPLY_INTERVAL_S,
    first_delay: float | None = None,
) -> None:
    """Keep checking origin/main. Restart only after a check that applied it.

    ``restart`` is ``restart_server``. On success it does not return. If
    the replacement fails to spawn, the loop tries again after ``interval``.
    """
    delay = interval if first_delay is None else first_delay
    announced = ""
    while True:
        sleep(delay)
        delay = interval
        try:
            result = apply(start)
        except Exception as exc:
            text = str(exc) or exc.__class__.__name__
            record_auto_apply(AutoApplyResult("error", text))
            if text != announced:
                _log.warning("auto-apply failed: %s", text)
                announced = text
            continue
        if result.action == "applied":
            if result.reason:
                _log.warning("origin/main is checked out; UI rebuild failed: %s", result.reason)
            else:
                _log.info("origin/main applied; restarting to serve it")
            record_auto_apply(result)
            restart("auto_update")
            continue
        record_auto_apply(result)
        if result.action in {"idle", "rebuilt"}:
            if result.action == "rebuilt":
                _log.info("rebuilt ui/dist; the open page reloads onto it")
            announced = ""
            continue
        if result.reason != announced:
            _log.warning("auto-apply %s: %s", result.action, result.reason)
            announced = result.reason

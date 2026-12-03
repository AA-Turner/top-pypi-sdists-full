"""GitHub Actions runners on a machine, installed and kept alive by the machine agent.

A runner is the official ``actions/runner`` release, unpacked into
``<machine home>/runners/<name>/`` and registered with ``config.sh
--unattended``. It is NOT installed as an OS service (``svc.sh`` needs root on
Linux and differs per OS): the machine agent — itself a per-user service on
all three platforms — starts ``run.sh`` / ``run.cmd`` as its child and starts
it again if it exits. Same code on Linux, WSL, macOS and Windows; no root.

The hub sends the download URL and its sha256; the archive is verified before
anything in it runs. Registration and removal tokens arrive in the job and
reach ``config.sh`` through the environment, never on its command line.
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import json
import logging
import os
import re
import shutil
import sys
import tarfile
import tempfile
import time
import zipfile
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

from agntspace.infra.process_flags import no_window_kwargs
from agntspace.infra.process_tree import kill_tree, terminate_tree

log = logging.getLogger(__name__)

META_FILE = ".agntspace-runner.json"
# The launcher's process id while the supervisor runs the runner, so this
# computer's own AgntSpace (Agent runs, ``agent_runs/ci_source.py``) can tell
# a running runner from a stopped one: the supervisor lives in the machine
# agent's process, not in the server's.
PID_FILE = ".agntspace-runner.pid"
# The runner's console output, appended to by every start.
LOG_FILE = "_agntspace.log"
_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
_RESTART_DELAYS = (5, 15, 60, 300)  # arch:deterministic — crash back-off for a supervised child process

Log = Callable[[str], Awaitable[None]]


class RunnerError(RuntimeError):
    """A runner could not be installed, started or removed; the message says why."""


def check_name(name: str) -> str:
    clean = str(name or "").strip()
    if not _NAME_RE.match(clean):
        raise RunnerError(f"{name!r} is not a usable runner name (letters, digits, '.', '-', '_')")
    return clean


def _is_windows() -> bool:
    return sys.platform.startswith("win")


def _script(folder: Path, stem: str) -> list[str]:
    if _is_windows():
        return ["cmd.exe", "/c", str(folder / f"{stem}.cmd")]
    return [str(folder / f"{stem}.sh")]


def _decode_output(raw: bytes) -> str:
    """One line of the runner scripts' output as text.

    The runner is a .NET program; on Windows, with its output redirected, it
    writes in the console's OEM code page, so its check marks arrive as byte
    0xFB (cp437) and a plain UTF-8 decode turned each into U+FFFD. UTF-8 is
    tried first because the Linux and macOS runners write it."""
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        pass
    if _is_windows():
        try:
            import ctypes  # noqa: PLC0415

            return raw.decode(f"cp{ctypes.windll.kernel32.GetOEMCP()}")
        except (AttributeError, OSError, LookupError, UnicodeDecodeError):
            pass
    return raw.decode("utf-8", "replace")


def _delete_folder(folder: Path, *, attempts: int = 5) -> str:
    """Delete ``folder``; return "" or the reason it is still there.

    Windows releases a dead process's file handles a moment after it exits,
    so a delete right after a stop can fail once and succeed a second later."""
    error = ""
    for attempt in range(attempts):
        try:
            shutil.rmtree(folder)
        except FileNotFoundError:
            return ""
        except OSError as exc:
            error = str(exc)
        if not folder.exists():
            return ""
        if attempt < attempts - 1:
            time.sleep(1)
    return error or "the folder is still there"


def _start_kwargs() -> dict[str, Any]:
    """Its own process group on POSIX, so stop() can signal ``run.sh`` and
    the ``Runner.Listener`` it starts together; no console window on Windows."""
    return no_window_kwargs() if _is_windows() else {"start_new_session": True}


# ── Linux runners in WSL (2026-11-21) ──────────────────────────────────────
# Most CI workflows need Linux. On a Windows machine a runner can live inside a
# WSL distribution: the files under the Linux home of one unprivileged account
# AgntSpace creates there (the runner refuses root, and the default user of a
# distribution is often root), the process started and stopped through
# ``wsl.exe --exec`` with argument lists (never a shell string from Windows:
# wsl.exe re-parses one), and the registration token forwarded through
# ``WSLENV``, never on a command line. The Windows folder keeps only the
# marker and the log.
WSL_USER = "agntspace-runner"  # arch:deterministic — the one account AgntSpace creates in a WSL distribution
_DISTRO_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
# Started under setsid so the runner and everything it starts share one
# process group, whose id the script writes for stop() to signal.
_WSL_RUN = 'echo $$ > .agntspace.pid; exec ./run.sh'
_WSL_SIGNAL = 'p=$(cat .agntspace.pid 2>/dev/null) && [ -n "$p" ] && kill -"$1" -- -"$p"'
# `wsl --exec` as root has no sbin on PATH, where useradd lives (measured on
# Ubuntu 26.04, 2026-11-21); Alpine has only busybox adduser. The name is $1.
_WSL_ADD_USER = (
    'PATH=/usr/local/sbin:/usr/sbin:/sbin:/usr/local/bin:/usr/bin:/bin; '
    # A system account (uid below 1000): uid 1000 is the first person's account
    # on most distributions and the user of many container images, whose
    # processes share the distribution's uid numbering (Supabase's postgrest
    # and auth ran as uid 1000 here, 2026-11-21).
    'if command -v useradd >/dev/null 2>&1; then exec useradd --system --create-home --shell /bin/bash "$1"; fi; '
    'exec adduser -S -D -s /bin/sh "$1"'
)
# Ends only the account's own login sessions (WSL opens one per user it runs a
# command as). Never `pkill -u`: it matches the uid, so it would also hit any
# container process that happens to run under the same uid.
_WSL_END_USER = (
    'PATH=/usr/local/sbin:/usr/sbin:/sbin:/usr/local/bin:/usr/bin:/bin; '
    'command -v loginctl >/dev/null 2>&1 && loginctl terminate-user "$1" 2>/dev/null; exit 0'
)
# -f: userdel refuses while ANY process has the uid, including a container's.
_WSL_DEL_USER = (
    'PATH=/usr/local/sbin:/usr/sbin:/sbin:/usr/local/bin:/usr/bin:/bin; '
    'if command -v userdel >/dev/null 2>&1; then exec userdel -r -f "$1"; fi; '
    'exec deluser --remove-home "$1"'
)


def check_distro(distro: str) -> str:
    clean = str(distro or "").strip()
    if not _DISTRO_RE.match(clean):
        raise RunnerError(f"{distro!r} is not a WSL distribution name")
    return clean


def _wsl_exe() -> str:
    exe = shutil.which("wsl.exe") or shutil.which("wsl")
    if not exe:
        raise RunnerError("WSL is not installed on this computer, so it cannot run a Linux runner")
    return exe


def _wsl_argv(distro: str, *argv: str, user: str = WSL_USER, cwd: str | None = None) -> list[str]:
    out = [_wsl_exe(), "-d", distro, "-u", user]
    if cwd:
        out += ["--cd", cwd]
    return out + ["--exec", *argv]


def _wsl_dir(name: str) -> str:
    return f"/home/{WSL_USER}/runners/{name}"


async def _exec(argv: list[str], *, stdin: bytes | None = None, timeout: float = 600) -> tuple[int, str]:
    """Run one command to completion; its exit code and its output as text."""
    proc = await asyncio.create_subprocess_exec(
        *argv, stdin=asyncio.subprocess.PIPE if stdin is not None else asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT, **no_window_kwargs(),
    )
    try:
        out, _ = await asyncio.wait_for(proc.communicate(stdin), timeout=timeout)
    except TimeoutError:
        await asyncio.to_thread(kill_tree, proc)
        await proc.wait()
        return -1, f"timed out after {int(timeout)} s"
    return proc.returncode or 0, _decode_output(out or b"").replace("\x00", "").strip()


def _safe_extract(archive: Path, dest: Path) -> None:
    """Unpack without letting an entry escape ``dest``."""
    root = dest.resolve()
    if archive.name.endswith(".zip"):
        with zipfile.ZipFile(archive) as zf:
            for member in zf.namelist():
                target = (dest / member).resolve()
                if root != target and root not in target.parents:
                    raise RunnerError(f"the runner archive has an entry outside its folder: {member}")
            zf.extractall(dest)
        return
    with tarfile.open(archive, "r:gz") as tf:
        if sys.version_info >= (3, 12):
            tf.extractall(dest, filter="data")
            return
        for member in tf.getmembers():  # pragma: no cover - Python 3.11
            targets = [(dest / member.name).resolve()]
            if member.issym() or member.islnk():
                targets.append((dest / Path(member.name).parent / member.linkname).resolve())
            for target in targets:
                if root != target and root not in target.parents:
                    raise RunnerError(f"the runner archive has an entry outside its folder: {member.name}")
        tf.extractall(dest)  # noqa: S202 — every member and link target checked above  # pragma: no cover


class RunnerSupervisor:
    """Installed runners and the processes that run them."""

    def __init__(self, base: Path, *, downloader: Callable[[str, Path], Awaitable[None]] | None = None) -> None:
        self.base = base
        self._download = downloader or _download
        self._procs: dict[str, asyncio.subprocess.Process] = {}
        self._restarts: dict[str, int] = {}
        self._next_start: dict[str, float] = {}
        self._last_exit: dict[str, int | None] = {}
        self._stopping: set[str] = set()

    # ── what is installed ───────────────────────────────────────────
    def installed(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        if not self.base.is_dir():
            return out
        for folder in sorted(self.base.iterdir()):
            meta = folder / META_FILE
            if not meta.is_file():
                continue
            try:
                data = json.loads(meta.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            out.append(data | {"name": folder.name})
        return out

    def status(self) -> list[dict[str, Any]]:
        rows = []
        for item in self.installed():
            name = item["name"]
            proc = self._procs.get(name)
            if proc is not None and proc.returncode is None:
                state = "running"
            elif self._restarts.get(name):
                state = "restarting"
            else:
                state = "stopped"
            rows.append({
                "name": name, "repo": item.get("repo", ""), "labels": item.get("labels", []), "state": state,
                "pid": proc.pid if proc is not None and proc.returncode is None else None,
                "restarts": self._restarts.get(name, 0), "last_exit": self._last_exit.get(name),
                "version": item.get("version", ""),
                "where": "wsl" if item.get("where") == "wsl" else "native", "distro": item.get("distro", ""),
            })
        return rows

    def _meta(self, name: str) -> dict[str, Any]:
        try:
            return json.loads((self.base / name / META_FILE).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    # ── install / remove ────────────────────────────────────────────
    async def _fetch(self, asset: dict[str, str], tmp: Path, log_line: Log) -> Path:
        """Download the official runner archive and verify its sha256."""
        url, sha256 = str(asset.get("url") or ""), str(asset.get("sha256") or "").lower()
        archive = tmp / str(asset.get("name") or "runner.tar.gz")
        await log_line(f"Downloading {asset.get('name')} ({asset.get('version')})…")
        await self._download(url, archive)
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        if digest != sha256:
            raise RunnerError(f"the download's sha256 is {digest}, not the {sha256} GitHub published; nothing was installed")
        return archive

    async def install(
        self, *, repo: str, token: str, name: str, labels: list[str], asset: dict[str, str], log_line: Log,
        where: str = "native", distro: str = "",
    ) -> dict[str, Any]:
        """``where="wsl"`` installs a Linux runner inside the WSL ``distro``
        of this Windows machine instead of a runner for the host OS."""
        name = check_name(name)
        url, sha256 = str(asset.get("url") or ""), str(asset.get("sha256") or "").lower()
        if not url.startswith("https://github.com/actions/runner/releases/download/") or not re.fullmatch(r"[0-9a-f]{64}", sha256):
            raise RunnerError("the hub sent no official runner download with a sha256; refusing to install")
        folder = self.base / name
        if (folder / META_FILE).exists():
            raise RunnerError(f"a runner named {name} is already installed on this machine; remove it first")
        if where == "wsl":
            if not _is_windows():
                raise RunnerError("a WSL runner can only be installed on a Windows machine")
            return await self._install_wsl(repo=repo, token=token, name=name, labels=labels, asset=asset,
                                           distro=check_distro(distro), log_line=log_line)
        if where != "native":
            raise RunnerError(f"unknown runner location {where!r}")
        self.base.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=self.base) as tmp:
            archive = await self._fetch(asset, Path(tmp), log_line)
            await log_line("Checksum verified. Unpacking…")
            staging = Path(tmp) / "unpacked"
            staging.mkdir()
            await asyncio.to_thread(_safe_extract, archive, staging)
            if folder.exists():
                shutil.rmtree(folder)
            shutil.move(str(staging), str(folder))
        await log_line(f"Registering {name} with {repo}…")
        argv = _script(folder, "config") + [
            "--unattended", "--url", f"https://github.com/{repo}", "--name", name,
            "--labels", ",".join(labels), "--work", "_work", "--replace",
        ]
        code = await self._run_tool(argv, folder, token, log_line)
        if code != 0:
            shutil.rmtree(folder, ignore_errors=True)
            raise RunnerError(f"the runner's config script failed (exit {code}); nothing was left installed")
        from datetime import UTC, datetime  # noqa: PLC0415

        meta = {"repo": repo, "labels": labels, "version": asset.get("version", ""), "installed_at": datetime.now(UTC).isoformat(timespec="seconds"),
                "where": "native"}
        (folder / META_FILE).write_text(json.dumps(meta, indent=2), encoding="utf-8")
        await self.start(name)
        await log_line(f"{name} is registered and running.")
        return meta | {"name": name}

    async def _install_wsl(self, *, repo: str, token: str, name: str, labels: list[str], asset: dict[str, str], distro: str, log_line: Log) -> dict[str, Any]:
        linux_dir = _wsl_dir(name)
        await self._ensure_wsl_user(distro, log_line)
        folder = self.base / name
        self.base.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=self.base) as tmp:
            archive = await self._fetch(asset, Path(tmp), log_line)
            await log_line(f"Checksum verified. Unpacking into {distro}:{linux_dir}…")
            for argv in (_wsl_argv(distro, "rm", "-rf", linux_dir), _wsl_argv(distro, "mkdir", "-p", linux_dir)):
                code, out = await _exec(argv)
                if code != 0:
                    raise RunnerError(f"could not prepare {linux_dir} in {distro}: {out or f'exit {code}'}")
            code, out = await _exec(_wsl_argv(distro, "tar", "-xzf", "-", cwd=linux_dir), stdin=archive.read_bytes())
            if code != 0:
                await _exec(_wsl_argv(distro, "rm", "-rf", linux_dir))
                raise RunnerError(f"could not unpack the runner in {distro}: {out or f'exit {code}'}")
        await log_line(f"Registering {name} with {repo}…")
        argv = _wsl_argv(distro, "./config.sh", "--unattended", "--url", f"https://github.com/{repo}", "--name", name,
                         "--labels", ",".join(labels), "--work", "_work", "--replace", cwd=linux_dir)
        code = await self._run_tool(argv, None, token, log_line, wsl=True)
        if code != 0:
            await _exec(_wsl_argv(distro, "rm", "-rf", linux_dir))
            raise RunnerError(f"the runner's config script failed in {distro} (exit {code}); nothing was left installed")
        from datetime import UTC, datetime  # noqa: PLC0415

        meta = {"repo": repo, "labels": labels, "version": asset.get("version", ""), "installed_at": datetime.now(UTC).isoformat(timespec="seconds"),
                "where": "wsl", "distro": distro, "wsl_user": WSL_USER, "wsl_dir": linux_dir}
        folder.mkdir(parents=True, exist_ok=True)
        (folder / META_FILE).write_text(json.dumps(meta, indent=2), encoding="utf-8")
        await self.start(name)
        await log_line(f"{name} is registered and running in {distro}.")
        return meta | {"name": name}

    async def _ensure_wsl_user(self, distro: str, log_line: Log) -> None:
        code, _out = await _exec(_wsl_argv(distro, "id", "-u", WSL_USER, user="root"), timeout=120)
        if code == 0:
            return
        await log_line(f"Creating the unprivileged user {WSL_USER} in {distro}: a runner never runs as root…")
        code, out = await _exec(_wsl_argv(distro, "sh", "-c", _WSL_ADD_USER, "adduser", WSL_USER, user="root"), timeout=120)
        if code != 0:
            raise RunnerError(f"could not create the user {WSL_USER} in {distro}: {out or f'exit {code}'}")

    async def _remove_wsl_user(self, distro: str, log_line: Log) -> None:
        """The last runner in ``distro`` is gone: remove the account AgntSpace
        created for it. WSL opens a login session for every user it runs a
        command as (``login -- agntspace-runner``, measured 2026-11-21), which
        outlives the runner, so the sessions end first."""
        await log_line(f"No runner is left in {distro}; removing the user {WSL_USER}…")
        await _exec(_wsl_argv(distro, "sh", "-c", _WSL_END_USER, "end", WSL_USER, user="root"), timeout=120)
        code, out = await _exec(_wsl_argv(distro, "sh", "-c", _WSL_DEL_USER, "deluser", WSL_USER, user="root"), timeout=120)
        if code != 0:
            await log_line(f"The user {WSL_USER} could not be removed from {distro} ({out or f'exit {code}'}); it holds no runner and can be deleted by hand.")

    async def remove(self, *, name: str, token: str, log_line: Log) -> None:
        name = check_name(name)
        folder = self.base / name
        if not (folder / META_FILE).exists():
            raise RunnerError(f"no runner named {name} is installed on this machine")
        meta = self._meta(name)
        wsl = meta.get("where") == "wsl"
        await log_line(f"Stopping {name}…")
        await self.stop(name)
        await log_line(f"Removing {name} from GitHub…")
        if wsl:
            distro, linux_dir = check_distro(meta.get("distro", "")), str(meta.get("wsl_dir") or _wsl_dir(name))
            code = await self._run_tool(_wsl_argv(distro, "./config.sh", "remove", cwd=linux_dir), None, token, log_line, wsl=True)
        else:
            code = await self._run_tool(_script(folder, "config") + ["remove"], folder, token, log_line)
        if code != 0:
            await log_line(f"GitHub did not confirm the removal (exit {code}); the local copy is removed anyway — delete the runner on GitHub if it is still listed.")
        if wsl:
            gone, out = await _exec(_wsl_argv(distro, "rm", "-rf", linux_dir))
            if gone != 0:
                (folder / META_FILE).unlink(missing_ok=True)
                raise RunnerError(f"{name} is no longer registered here, but {distro}:{linux_dir} could not be deleted ({out or f'exit {gone}'}).")
            others = [i for i in self.installed() if i["name"] != name and i.get("where") == "wsl" and i.get("distro") == distro]
            if not others:
                await self._remove_wsl_user(distro, log_line)
        # The marker goes first: a folder that cannot be deleted must not stay
        # "installed", or tick() would start the half-removed runner again.
        (folder / META_FILE).unlink(missing_ok=True)
        self._restarts.pop(name, None)
        self._next_start.pop(name, None)
        reason = await asyncio.to_thread(_delete_folder, folder)
        if reason:
            raise RunnerError(
                f"{name} is no longer registered here, but its folder {folder} could not be deleted ({reason}). "
                "Something is still using it; close it and delete the folder."
            )
        await log_line(f"{name} is removed.")

    async def _run_tool(self, argv: list[str], folder: Path | None, token: str, log_line: Log, *, wsl: bool = False) -> int:
        env = dict(os.environ)
        env["ACTIONS_RUNNER_INPUT_TOKEN"] = token  # config.sh reads --token from here; never on the command line
        env.pop("RUNNER_ALLOW_RUNASROOT", None)
        if wsl:
            # wsl.exe passes a Windows variable into Linux only when WSLENV names it.
            env["WSLENV"] = ":".join(x for x in (env.get("WSLENV", ""), "ACTIONS_RUNNER_INPUT_TOKEN/u") if x)
        proc = await asyncio.create_subprocess_exec(
            *argv, cwd=str(folder) if folder is not None else None, env=env, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT, stdin=asyncio.subprocess.DEVNULL, **no_window_kwargs(),
        )
        assert proc.stdout is not None
        async for raw in proc.stdout:
            line = _decode_output(raw).rstrip()
            if line and token not in line:
                await log_line(line)
        return await proc.wait()

    # ── keep them running ───────────────────────────────────────────
    async def start(self, name: str) -> None:
        folder = self.base / name
        proc = self._procs.get(name)
        if proc is not None and proc.returncode is None:
            return
        meta = self._meta(name)
        if meta.get("where") == "wsl":
            # A previous machine agent's runner may still be running inside the
            # distribution (its wsl.exe died with that agent; Linux did not).
            await self._signal_wsl(meta, name, "TERM")
            argv = _wsl_argv(check_distro(meta.get("distro", "")), "setsid", "-w", "bash", "-c", _WSL_RUN,
                             cwd=str(meta.get("wsl_dir") or _wsl_dir(name)))
        else:
            argv = _script(folder, "run")
        logs = folder / LOG_FILE
        handle = open(logs, "ab")  # noqa: SIM115 — the child owns it for its lifetime
        try:
            self._procs[name] = await asyncio.create_subprocess_exec(
                *argv, cwd=str(folder), stdout=handle, stderr=asyncio.subprocess.STDOUT,
                stdin=asyncio.subprocess.DEVNULL, **_start_kwargs(),
            )
        finally:
            handle.close()
        self._stopping.discard(name)
        try:
            (folder / PID_FILE).write_text(str(self._procs[name].pid), encoding="utf-8")
        except OSError:
            log.warning("runner %s: could not record its process id", name, exc_info=True)

    def _forget_pid(self, name: str) -> None:
        with contextlib.suppress(OSError):
            (self.base / name / PID_FILE).unlink(missing_ok=True)

    async def _signal_wsl(self, meta: dict[str, Any], name: str, signal_name: str) -> None:
        """Signal the runner's process group inside its distribution: ending
        wsl.exe on the Windows side does not end the Linux processes."""
        argv = _wsl_argv(check_distro(meta.get("distro", "")), "bash", "-c", _WSL_SIGNAL, "signal", signal_name,
                         cwd=str(meta.get("wsl_dir") or _wsl_dir(name)))
        await _exec(argv, timeout=60)

    async def stop(self, name: str) -> None:
        self._stopping.add(name)
        proc = self._procs.pop(name, None)
        self._forget_pid(name)
        meta = self._meta(name)
        if meta.get("where") == "wsl":
            await self._signal_wsl(meta, name, "TERM")
            if proc is None or proc.returncode is not None:
                return
            try:
                await asyncio.wait_for(proc.wait(), timeout=30)
                return
            except TimeoutError:
                await self._signal_wsl(meta, name, "KILL")
                await asyncio.to_thread(kill_tree, proc)
                await proc.wait()
                return
        # The child is a launcher (cmd.exe /c run.cmd, or run.sh) and the
        # runner is its grandchild: stopping the launcher alone left
        # Runner.Listener running and holding the folder (measured on Windows
        # 2026-11-21). Stop the whole tree.
        group = not _is_windows()
        await asyncio.to_thread(terminate_tree, proc, group=group)
        try:
            await asyncio.wait_for(proc.wait(), timeout=30)
        except TimeoutError:
            await asyncio.to_thread(kill_tree, proc, group=group)
            await proc.wait()

    async def tick(self) -> None:
        """Start every installed runner that is not running (after its back-off)."""
        now = time.monotonic()
        for item in self.installed():
            name = item["name"]
            if name in self._stopping:
                continue
            proc = self._procs.get(name)
            if proc is not None and proc.returncode is None:
                continue
            if proc is not None:  # it exited on its own
                self._last_exit[name] = proc.returncode
                count = self._restarts.get(name, 0)
                self._restarts[name] = count + 1
                self._next_start[name] = now + _RESTART_DELAYS[min(count, len(_RESTART_DELAYS) - 1)]
                self._procs.pop(name, None)
                self._forget_pid(name)
                log.warning("runner %s exited with %s; restarting", name, proc.returncode)
                continue
            if now < self._next_start.get(name, 0):
                continue
            try:
                await self.start(name)
            except OSError as exc:
                log.warning("runner %s could not start: %s", name, exc)
                self._next_start[name] = now + _RESTART_DELAYS[-1]

    async def stop_all(self) -> None:
        for name in list(self._procs):
            await self.stop(name)


async def _download(url: str, dest: Path) -> None:
    import httpx  # noqa: PLC0415

    async with httpx.AsyncClient(timeout=httpx.Timeout(120.0, connect=20.0), follow_redirects=True) as client:
        async with client.stream("GET", url) as resp:
            if resp.status_code != 200:
                raise RunnerError(f"downloading the runner failed: GitHub answered {resp.status_code}")
            with open(dest, "wb") as fh:
                async for chunk in resp.aiter_bytes():
                    fh.write(chunk)

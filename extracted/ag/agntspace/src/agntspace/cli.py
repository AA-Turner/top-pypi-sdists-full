"""AgntSpace CLI — full command suite.

All commands that need a running server call the REST API over HTTP.
Lifecycle commands (init, start) run directly.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import sys
import tomllib
import uuid
from pathlib import Path
from typing import TYPE_CHECKING, Any

import typer
from rich.console import Console
from rich.table import Table

from agntspace.backup_cli import app as backup_app

if TYPE_CHECKING:
    from agntspace.infra.process_lock import VaultProcessLock

app = typer.Typer(
    name="agntspace",
    help="Personal AI agent that runs your life alongside you.",
    no_args_is_help=True,
)
console = Console()


@app.callback()
def _init_cli() -> None:
    """Runs before every command.

    Applies ``[schedule] timezone`` so the CLI prints on the SAME clock as the
    server. Only ``main.py`` (server boot) and the onboarding route called
    ``configure()``, so the CLI resolved its timezone purely by auto-detect and
    silently ignored a configured zone — meaning ``agntspace focus --history``
    could print a different wall clock than the same rows on /focus.

    Best-effort: before ``agntspace init`` there is no config to read, and a
    broken config must never stop the CLI from running. Auto-detect (the
    resolver's step 2) is the fallback either way.
    """
    # Structural cp1252 guard (3rd occurrence of cli-cp1252-unsafe-output,
    # 2026-07-20): on a Windows legacy-codepage console, Rich crashes in
    # charmap_encode when SERVER DATA carries a glyph the codepage lacks
    # (U+2192 in taxonomy descriptions was the trigger). Literal discipline
    # can't protect data-driven text, and per-command transliteration
    # (`_console_safe`) only protects the commands that remember to call it —
    # so degrade the STREAM itself: unencodable glyphs render as `?` instead
    # of a traceback, for every one of the ~600 print sites at once.
    # `_console_safe` remains the nicer form (ASCII arrows) where wired.
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(errors="replace")
        except Exception:  # noqa: BLE001 — captured/odd streams lack reconfigure
            pass
    try:
        from agntspace.infra.config import get_settings
        from agntspace.infra.timezone import configure as tz_configure

        tz_configure(get_settings().schedule.timezone)
    except Exception:  # noqa: BLE001 — never let config break `--help`
        # Deliberately silent: no config yet is the NORMAL pre-`init` state,
        # and the resolver's auto-detect step already yields the system zone.
        pass


# Banner: 5-line ASCII art with a cosmic top→bottom gradient
# (purple → violet → indigo → blue → cyan). Indigo (#818cf8) is the
# brand accent declared in CLAUDE.md design system; the other four
# bands frame it with a tight cool palette that reads well on both
# dark and light terminals.
#
# Single source of truth — used by both `start` (singleton) and
# `start_all` (multiplexer parent). Children spawned by the multiplexer
# skip the banner via AGNTSPACE_MULTIPLEXED=1 to prevent the
# "3x-distorted-ASCII" problem where each of three children
# independently emits the 5-line art and the multiplexer's
# line-by-line drain interleaves the 15 lines unpredictably.
_BANNER_LINES = (  # arch:deterministic — ASCII art for the startup banner; pure structural infrastructure
    "    _    ____ _   _ _____  ____  ____   _    ____ _____ ",
    "   / \\  / ___| \\ | |_   _|/ ___||  _ \\ / \\  / ___| ____|",
    "  / _ \\| |  _|  \\| | | |  \\___ \\| |_) / _ \\| |   |  _|  ",
    " / ___ | |_| | |\\  | | |   ___) |  __/ ___ | |___| |___ ",
    "/_/   \\_\\____|_| \\_| |_|  |____/|_| /_/   \\_\\____|_____|",
)
_BANNER_COLORS = ("#c084fc", "#a78bfa", "#818cf8", "#60a5fa", "#22d3ee")  # arch:deterministic — gradient hex sequence for banner colorization, structural not strategy


def _in_multiplexed_mode() -> bool:
    """True when running as a child spawned by `agntspace start-all`.

    The multiplexer sets `AGNTSPACE_MULTIPLEXED=1` on every child env at
    spawn time. Children consult this flag to suppress noisy
    duplicate-across-processes output (banner, "Update available",
    server URL, vault path, Ollama hint, boot-step progress) so the
    multiplexer parent prints them ONCE.
    """
    import os as _os
    return _os.environ.get("AGNTSPACE_MULTIPLEXED") == "1"


def _print_banner(ver: str = "") -> None:
    """Print the colorful AgntSpace banner with optional version suffix.

    Top->bottom cosmic gradient (purple -> cyan). Version appended on the
    last line in dim style so it's visible but doesn't compete with the
    logotype. No-op when running multiplexed — the parent prints once.
    """
    if _in_multiplexed_mode():
        return
    console.print()
    for i, (line, color) in enumerate(zip(_BANNER_LINES, _BANNER_COLORS, strict=True)):
        is_last = i == len(_BANNER_LINES) - 1
        suffix = f"  [dim]v{ver}[/]" if is_last and ver else ""
        console.print(f"  [bold {color}]{line}[/]{suffix}")
    console.print()


def _get_base_url() -> str:
    """Where this CLI talks to: AGNTSPACE_URL, else ``[client] url`` in
    config.toml (`agntspace remote set`), else this machine's own server.
    A wildcard bind address is not dialable, so it reads as loopback."""
    import os as _os

    from agntspace.infra.config import get_settings
    env = (_os.environ.get("AGNTSPACE_URL") or "").strip()
    if env:
        return env.rstrip("/")
    s = get_settings()
    if getattr(s, "client_url", ""):
        return str(s.client_url).rstrip("/")
    host = "127.0.0.1" if s.host in ("0.0.0.0", "::", "") else s.host
    return f"http://{host}:{s.port}"


def _auth_headers() -> dict:
    """``Authorization: Bearer`` for a remote node: AGNTSPACE_TOKEN, else the
    encrypted store's ``client:remote`` entry (`agntspace remote set`). Empty
    on a laptop talking to itself — loopback needs no credential."""
    import os as _os

    token = (_os.environ.get("AGNTSPACE_TOKEN") or "").strip()
    if not token:
        try:
            from agntspace.infra.credentials import CredentialStore

            rec = CredentialStore.default().get("client:remote") or {}
            token = str(rec.get("token") or "").strip()
        except Exception:  # noqa: BLE001
            token = ""
    return {"Authorization": f"Bearer {token}"} if token else {}


def _http_ca_path() -> str:
    """The node's CA file this CLI trusts (remote access half 2):
    ``AGNTSPACE_CA_CERT``, else ``[client] ca_cert`` in config.toml
    (`agntspace remote set --ca` / `--fetch-ca`), else "" for the system
    trust store. A path is the node's OWN certificate authority — the
    fingerprint `agntspace tls status` prints on the node is what to compare
    it with."""
    import os as _os

    ca = (_os.environ.get("AGNTSPACE_CA_CERT") or "").strip()
    if not ca:
        try:
            from agntspace.infra.config import get_settings

            ca = str(getattr(get_settings(), "client_ca_cert", "") or "").strip()
        except Exception:  # noqa: BLE001
            ca = ""
    return ca


def _http_verify() -> Any:
    """TLS verification for the node this CLI talks to: a context trusting
    only the node's CA (built by the same helper pairing and machines use, so
    a CA issued before 2026-11-21 verifies on Python 3.13+), else True for
    the system trust store. An unreadable CA file is returned as its path, so
    httpx reports the missing file as it always did."""
    ca = _http_ca_path()
    if not ca:
        return True
    try:
        ca_pem = Path(ca).read_text(encoding="utf-8")
    except OSError:
        return ca
    from agntspace.security.pairing_client import ssl_context_for_ca

    return ssl_context_for_ca(ca_pem)


def _check_server(base_url: str) -> bool:
    import httpx
    try:
        httpx.get(f"{base_url}/api/health", timeout=3, headers=_auth_headers(), verify=_http_verify())
        return True
    except httpx.ConnectError:
        console.print(f"[red]Server not running at {base_url}[/red]")
        console.print("Start it with: [bold]agntspace start[/bold]")
        return False


def _get(path: str, params: dict | None = None, timeout: int = 10, *, headers: dict | None = None) -> dict | list:
    import httpx
    base = _get_base_url()
    resp = httpx.get(f"{base}{path}", params=params, timeout=timeout, headers={**_auth_headers(), **(headers or {})}, verify=_http_verify())
    resp.raise_for_status()
    return resp.json()


def _post(
    path: str,
    data: dict | None = None,
    timeout: int = 30,
    *,
    params: dict | None = None,
    headers: dict | None = None,
) -> dict | list:
    import httpx
    base = _get_base_url()
    resp = httpx.post(f"{base}{path}", json=data, params=params, timeout=timeout, headers={**_auth_headers(), **(headers or {})}, verify=_http_verify())
    resp.raise_for_status()
    return resp.json()


def _put(path: str, data: dict | None = None, timeout: int = 10, *, headers: dict | None = None) -> dict | list:
    import httpx
    base = _get_base_url()
    resp = httpx.put(f"{base}{path}", json=data, timeout=timeout, headers={**_auth_headers(), **(headers or {})}, verify=_http_verify())
    resp.raise_for_status()
    return resp.json()


def _patch(path: str, data: dict | None = None, timeout: int = 10, *, headers: dict | None = None) -> dict | list:
    import httpx
    base = _get_base_url()
    resp = httpx.patch(f"{base}{path}", json=data, timeout=timeout, headers={**_auth_headers(), **(headers or {})}, verify=_http_verify())
    resp.raise_for_status()
    return resp.json()


def _delete(path: str, timeout: int = 10, *, headers: dict | None = None) -> dict | list:
    import httpx
    base = _get_base_url()
    resp = httpx.delete(f"{base}{path}", timeout=timeout, headers={**_auth_headers(), **(headers or {})}, verify=_http_verify())
    resp.raise_for_status()
    return resp.json()


def _print_verbatim(text: str) -> None:
    """Print a value the person COMPARES or COPIES exactly as it is — a
    certificate fingerprint, a code, a token id. Rich's console rewrites
    text on the way out: ``:ab:`` inside ``c2:6a:…:64:ab:cd:…`` became the
    🆎 emoji (2026-09-10 — a flaky pairing test whose random CA happened to
    contain that pair, and a cp1252 console then crashed on the emoji),
    ``[FAIL]`` is a style tag, long words fold at the width, numbers get
    highlighted. None of that may touch a value someone will compare byte
    for byte."""
    console.print(text, emoji=False, markup=False, highlight=False, soft_wrap=True)


def _console_safe(text: str) -> str:
    """Transliterate glyphs a Windows cp1252 console cannot encode.

    Rich crashes in ``codecs.charmap_encode`` when SERVER DATA printed to
    the console carries U+2192 etc. (first hit: finance-categories — the
    taxonomy YAML descriptions use "→"). String literals in this file
    already follow the ASCII-arrow rule; this is the counterpart for
    data-driven text. Em-dash/bullet/ellipsis are cp1252-safe and pass
    through untouched; anything else unencodable degrades to "?" instead
    of a traceback.
    """
    replaced = (
        text.replace("→", "->")
        .replace("←", "<-")
        .replace("✓", "OK")
        .replace("✗", "x")
    )
    enc = getattr(sys.stdout, "encoding", None) or "utf-8"
    try:
        replaced.encode(enc)
        return replaced
    except (UnicodeEncodeError, LookupError):
        return replaced.encode(enc, errors="replace").decode(enc, errors="replace")


# ═══════════════════════════════════════════
# LIFECYCLE
# ═══════════════════════════════════════════


def _should_show_ollama_install_hint(
    *,
    mode: str,
    reachable: bool,
    ollama_on_path: bool,
) -> bool:
    """Pure decision: show the "Ollama not installed" banner hint iff
    local mode is configured AND Ollama isn't reachable AND it isn't on
    PATH (so the lifespan auto-start can't help — the user genuinely
    needs to install it).

    When ``ollama`` IS on PATH but not yet running, the banner stays
    SILENT because the lifespan calls ``ensure_ollama_running()`` which
    spawns the daemon and waits up to 30s. Showing a "not reachable"
    warning here would be a lie that becomes false ~30s later — exactly
    the false-alarm UX the user reported on 2026-05-12.

    Lifted out of ``start()`` for unit-testable shape — the inlined
    socket probe + shutil.which call inside start() now feed the
    booleans into this helper.
    """
    if mode != "local":
        return False
    if reachable:
        return False
    return not ollama_on_path


def _try_reclaim_port(host: str, port: int) -> bool:
    """Refuse to kill any process holding the port.

    Architectural decision (2026-04-25): we no longer probe-then-kill.
    The previous design had three failure modes that compounded into a
    crash loop:

      1. The /api/health probe used to require a substring match on
         "agntspace" in the response body — a string that never appears
         in /api/health. EVERY healthy server failed the check and was
         taskkill'd by the next launch attempt.
      2. Even after the substring bug was fixed to look for HTTP/1.x 200,
         a server busy with the graph build (loop.run_in_executor on
         the default ThreadPoolExecutor) couldn't respond within the
         18s retry budget and was killed mid-build.
      3. The killed server's incomplete graph build never persisted
         build_index.json, so the next boot did another full rebuild
         from scratch — which got killed by the next launch attempt.

    Across one afternoon of debugging this produced 48+ Python PIDs in
    24 hours with ZERO actual crashes in errors.log. Every "death" was
    self-inflicted by the launcher's reclaim logic.

    The right behavior is what every other long-running server does:
    if the port is busy, abort the new launch with a clear message.
    The user decides whether to ``agntspace stop`` the existing one,
    open it, or pick a different port. We never destroy work that
    another process is doing.

    Returns False unconditionally.
    """
    import subprocess
    import sys

    # Identify the port holder so we can show a useful message — but
    # never act on it.
    pid: int | None = None
    try:
        if sys.platform == "win32":
            out = subprocess.check_output(
                ["netstat", "-ano"], text=True, stderr=subprocess.DEVNULL,
            )
            for line in out.splitlines():
                if f":{port}" in line and "LISTENING" in line:
                    try:
                        pid = int(line.strip().split()[-1])
                        break
                    except ValueError:
                        pass
        else:
            out = subprocess.check_output(
                ["lsof", "-ti", f"tcp:{port}", "-sTCP:LISTEN"],
                text=True, stderr=subprocess.DEVNULL,
            ).strip()
            if out:
                try:
                    pid = int(out.splitlines()[0])
                except ValueError:
                    pass
    except Exception:
        pid = None

    pid_str = f" (PID {pid})" if pid is not None else ""
    console.print(
        f"\n  [bold yellow]A server is already running on http://{host}:{port}{pid_str}.[/]\n"
        f"  [dim]This launcher will NOT kill it — running servers are off-limits to\n"
        f"  prevent the crash-loop pattern where two launchers race to take the\n"
        f"  port and each kill the other before the graph build completes.[/]\n\n"
        f"  Open it:    [bold]http://{host}:{port}[/]\n"
        f"  Stop it:    [bold]agntspace stop[/]\n"
        f"  Or pick a different port:    [bold]agntspace start --port 8001[/]\n"
    )
    return False


# arch:deterministic — supervisor crash-loop break thresholds. Tuned
# conservatively: 5 unclean exits in a 5-minute window means something
# is fundamentally broken (config, missing dep, code crash on every
# boot) and respawning would just burn CPU + log spam.
_SUPERVISOR_MAX_CRASHES_IN_WINDOW = 5
_SUPERVISOR_CRASH_WINDOW_SECONDS = 300.0
# Backoff schedule between respawns. Each crash bumps the index;
# crashes > schedule length use the last value. Total time from
# crash 1 to crash 5 = 1+2+5+10+30 = 48s — slow enough to let a
# transient cause clear, fast enough that the user notices a working
# restart on a flaky boot.
_SUPERVISOR_BACKOFF_SCHEDULE = (1, 2, 5, 10, 30)
# Deliberate self-restarts (rc == infra.self_restart.RESTART_EXIT_CODE:
# self-update / setup-complete / vault move) respawn immediately and do NOT
# burn the crash budget — but a restart LOOP is still a bug, so cap it.
_SUPERVISOR_MAX_RESTARTS_IN_WINDOW = 10


def _supervisor_log_path() -> Path:
    """Path to the supervisor's append-only event log.

    Lives in ``app_dir/logs/supervisor.log``. Each respawn / crash /
    clean-exit appends one JSON line so ``agntspace why-down`` (chunk 5)
    can show "the launcher restarted the server N times in the last hour
    because of <reason>". Separate from agntspace.log because that's
    the SERVER's log; this is the LAUNCHER's. They live and die on
    different lifecycles.
    """
    from agntspace.infra.config import get_settings

    return get_settings().log_dir / "supervisor.log"


def _supervisor_record_event(event: dict) -> None:
    """Append a single supervisor event as a JSON line. Never raises."""
    import json as _json
    import time as _time

    try:
        path = _supervisor_log_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        line = _json.dumps({"ts": _time.time(), **event}, default=str) + "\n"
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(line)
    except Exception:  # noqa: BLE001 — logging must never break supervision
        pass


def _restore_process_priority() -> None:
    """Leave the background class Task Scheduler's old task definition put us
    in (BelowNormal CPU, Low I/O, Low memory priority). Children inherit the
    result, so this runs before anything is spawned. Never raises."""
    try:
        from agntspace.infra.process_priority import restore_normal_priority

        result = restore_normal_priority()
        if result.restored:
            _supervisor_record_event({
                "kind": "priority_restored",
                "found": result.found,
                "detail": result.detail,
                "pid": os.getpid(),
            })
    except Exception:  # noqa: BLE001 - priority is never worth a failed start
        pass


def _wait_for_port_release(host: str, port: int, *, timeout: float = 45.0) -> bool:
    """Wait (bounded) for a TCP port to become bindable before starting uvicorn.

    Closes the restart race from the 2026-07-13 incident: after a
    stop/relaunch overlap, the dying previous instance can hold the port for
    a few seconds. uvicorn treats a failed bind as a CLEAN exit (it logs the
    bind error to stderr, tears down the lifespan gracefully, and returns —
    rc=0), so without this wait the child silently "succeeds" at doing
    nothing and, pre-fix, the supervisor never respawned it.

    Probe = bind-then-close (no connection, no TIME_WAIT residue). Returns
    True when the port is free; False when still held at ``timeout`` — the
    caller proceeds anyway and ``_serve_uvicorn_honestly`` turns the failed
    bind into an HONEST rc=3 for the supervisor's respawn budget.
    Never raises.
    """
    import socket as _socket
    import time as _time

    deadline = _time.monotonic() + timeout
    attempt = 0
    while True:
        try:
            with _socket.socket(_socket.AF_INET, _socket.SOCK_STREAM) as s:
                s.bind((host, port))
            if attempt:
                console.print(f"  [dim]Port {port} released — starting server.[/]")
            return True
        except OSError:
            attempt += 1
            if _time.monotonic() >= deadline:
                console.print(
                    f"  [yellow]Port {port} still held after {timeout:.0f}s — "
                    f"proceeding; a failed bind exits rc=3 so the supervisor "
                    f"retries with backoff.[/]"
                )
                _supervisor_record_event({
                    "kind": "port_release_timeout",
                    "port": port,
                    "waited_seconds": timeout,
                })
                return False
            if attempt == 1:
                console.print(
                    f"  [dim]Port {port} is held (previous instance still "
                    f"shutting down?) — waiting up to {timeout:.0f}s...[/]"
                )
            _time.sleep(1.0)


def _boot_shell_wanted() -> bool:
    """The page process answers from its first second. Worker and scheduler
    serve no browser, and ``AGNTSPACE_BOOT_SHELL=0`` is the way back."""
    if os.environ.get("AGNTSPACE_BOOT_SHELL", "").strip().lower() in {"0", "false", "off", "no"}:
        return False
    return os.environ.get("AGNTSPACE_PROCESS_MODE", "").strip().lower() in {"", "singleton", "web"}


def _load_application() -> Any:
    """Import and build the real application. The slow part of a start."""
    from agntspace.main import create_app

    return create_app()


def _open_boot_shell(host: str, port: int) -> Any:
    """Bind the port and start answering "starting" on it. Returns the
    ``(shell, socket)`` pair, or None when the shell is off or the port
    cannot be bound yet (a predecessor still holds it)."""
    if not _boot_shell_wanted():
        return None
    from agntspace.infra.boot_shell import BootShell, open_listening_socket
    from agntspace.infra.install_kind import running_version

    try:
        sock = open_listening_socket(host, port)
    except OSError:
        return None
    mode = os.environ.get("AGNTSPACE_PROCESS_MODE", "").strip().lower() or "singleton"
    shell = BootShell(sock, version=running_version(), process_mode=mode)
    shell.start()
    # The moment a browser first gets an answer, on the record for every start.
    _supervisor_record_event({"kind": "boot_shell_listening", "port": port, "pid": os.getpid()})
    return shell, sock


def _serve_behind_boot_shell(
    uvicorn: Any, host: str, port: int, *, forwarded_allow_ips: str, opened: Any = None,
) -> Any:
    """Serve the application on the socket the boot shell is answering on.

    ``opened`` is the pair ``_open_boot_shell`` returned earlier in the
    start; without it the socket is opened here. Returns the finished
    uvicorn server, or None when there is no shell (it is off, or the port
    could not be bound): the caller then takes the plain path, which
    reports a failed bind the way it always has.
    """
    pair = opened if opened is not None else _open_boot_shell(host, port)
    if pair is None:
        return None
    shell, sock = pair
    from agntspace.infra.boot_shell import StartingApp

    application = StartingApp(_load_application, shell)
    try:
        config = uvicorn.Config(
            application,
            host=host, port=port, log_level="warning", lifespan="on",
            ws="websockets-sansio",
            proxy_headers=True, forwarded_allow_ips=forwarded_allow_ips,
        )
        server = uvicorn.Server(config)
        _prepare_server_exit(server)
        server.run(sockets=[sock])
    finally:
        shell.stop()
        try:
            sock.close()
        except OSError:
            pass
    return server


def _prepare_server_exit(server: Any) -> None:
    """Make a failed start leave a reason and a process that really ends.

    uvicorn reports a failed application startup on its ``uvicorn.error``
    logger, which writes to stderr. Under ``pythonw`` there is no stderr, so
    the reason was lost; ``route_uvicorn_errors_to_files`` writes it to
    agntspace.log and errors.log. The exit watchdog ends a process whose
    teardown hangs after it decided to stop (see ``infra/exit_watchdog.py``).
    The listener guard keeps the port open when a client hangs up before it is
    accepted, and stops a server whose listening socket was closed anyway, so
    the supervisor starts a fresh one instead of leaving a dead port
    (see ``infra/listener_guard.py``).
    """
    from agntspace.infra.exit_watchdog import arm_exit_watchdog
    from agntspace.infra.listener_guard import guard_server_listeners
    from agntspace.infra.logging import route_uvicorn_errors_to_files

    route_uvicorn_errors_to_files()
    guard_server_listeners(server, record_event=_supervisor_record_event)
    arm_exit_watchdog(server, record_event=_supervisor_record_event)


def _serve_uvicorn_honestly(host: str, port: int, *, shell: Any = None) -> None:
    """Run uvicorn and make a never-started server an HONEST failure (rc=3).

    ``uvicorn.run`` exits rc=0 when the port bind fails (the error goes to
    its stderr logger; the lifespan is torn down gracefully) — which reads
    as "the role finished cleanly" to any supervisor. Using the ``Server``
    object keeps the ``started`` flag visible: False after ``run()`` means
    the server NEVER accepted a connection (bind failure or startup abort),
    so we exit 3 and the supervisor's normal crash budget handles the retry.
    """
    import uvicorn

    from agntspace.infra.config import get_settings as _gs

    # Remote access: with [server] trust_proxy the real peer comes from the
    # proxy's X-Forwarded-* from any address (the access gate then exempts no
    # one by address); without it uvicorn's default trusts only a loopback proxy.
    _trust_proxy = bool(getattr(_gs(), "trust_proxy", False))
    _forwarded = "*" if _trust_proxy else "127.0.0.1"
    server = _serve_behind_boot_shell(uvicorn, host, port, forwarded_allow_ips=_forwarded, opened=shell)
    if server is None:
        config = uvicorn.Config(
            "agntspace.main:create_app", factory=True,
            host=host, port=port, log_level="warning",
            ws="websockets-sansio",
            proxy_headers=True, forwarded_allow_ips=_forwarded,
        )
        server = uvicorn.Server(config)
        _prepare_server_exit(server)
        server.run()
    if not getattr(server, "started", True):
        console.print(
            f"\n  [red bold]Server never started[/] — the bind on "
            f"{host}:{port} (or application startup) failed. Exiting rc=3 "
            f"so the supervisor respawns with backoff.\n"
        )
        _supervisor_record_event({
            "kind": "server_never_started",
            "host": host,
            "port": port,
        })
        raise SystemExit(3)


def _acquire_supervisor_lock(vault_dir: Path) -> VaultProcessLock | None:
    """Acquire the per-vault supervisor lock BEFORE spawning a child.

    Closes the race documented 2026-05-23: two ``agntspace start``
    invocations fired within microseconds of each other (autostart +
    manual launch, or any double-fire) BOTH spawned children, both
    paid ~5-7 seconds of import overhead, and only THEN did one child
    lose the singleton lock at lifespan time. The loser's supervisor
    saw an unclean exit and tried to respawn — producing the
    supervisor_crash_loop_break events visible in supervisor.log.

    Gating the SUPERVISOR on a separate ``.lock-supervisor`` file
    closes the race at the cheapest point: the second supervisor
    detects the first within milliseconds, prints a clear message,
    and exits rc=2 (matching the existing "lock-busy = NOT a crash"
    convention). The child's own ``.lock-singleton`` is independent
    and unchanged — both locks coexist by design.

    Returns the lock instance on success. Returns ``None`` when the
    vault dir doesn't exist yet (setup mode — no lock to acquire).
    Calls ``sys.exit(2)`` directly when the lock is held by another
    live supervisor. Never raises.
    """
    import atexit
    import sys as _sys
    import threading as _threading
    import time as _time

    from agntspace.infra.process_lock import (
        HEARTBEAT_INTERVAL,
        VaultProcessLock,
    )

    # Defensive type gate per Coding Rule 22 — when test fixtures stub
    # ``get_settings()`` with a MagicMock, ``settings.vault_dir`` is a
    # Mock whose ``.exists()`` returns a truthy Mock. Without this
    # check, the lock primitive constructs a Path from the Mock repr
    # and the heartbeat thread starts spinning, polluting unrelated
    # tests that count ``time.sleep`` calls.
    if not isinstance(vault_dir, (Path, str)):
        return None
    vault_dir = Path(vault_dir)
    if not vault_dir.exists():
        # Setup mode: no vault yet, no lock to acquire. The child will
        # boot into setup mode and the user will configure a vault.
        return None

    # Per-process-mode supervisor lock. Split-mode deployment runs
    # ``agntspace web`` + ``agntspace worker`` + ``agntspace scheduler``
    # concurrently — each forwards to ``agntspace start`` with
    # AGNTSPACE_PROCESS_MODE set, and each runs through this helper.
    # Using a single bare "supervisor" kind would race the three modes
    # against each other. Per-mode kinds let each supervisor own its
    # own ``.lock-supervisor-{mode}`` file independently while still
    # blocking duplicate supervisors OF THE SAME MODE — which is the
    # actual race we're closing.
    import os as _os
    _mode = (_os.environ.get("AGNTSPACE_PROCESS_MODE") or "singleton").strip()
    if _mode not in {"singleton", "web", "worker", "scheduler", "multiplexed"}:
        _mode = "singleton"
    _kind = f"supervisor-{_mode}"

    try:
        lock = VaultProcessLock(vault_dir, kind=_kind)
    except (ValueError, OSError):
        # Lock primitive unhappy with the path — fall through. The
        # child's own lock will still catch a real collision; the
        # supervisor-side gate is a perf optimization, never a
        # correctness requirement.
        return None

    try:
        result = lock.acquire()
    except OSError:
        return None

    if not result.acquired:
        if result.reason == "busy":
            holder_age = result.holder_heartbeat_age_seconds
            age_str = f" (heartbeat {holder_age:.1f}s ago)" if holder_age else ""
            console.print(
                "\n  [red]Another AgntSpace supervisor is already running on this vault.[/]"
                f"\n  Holder PID: {result.holder_pid}{age_str}"
                f"\n  Host: {result.holder_host or '?'}"
                f"\n  Vault: {vault_dir}\n"
                "\n  Resolve with one of:"
                "\n    [bold]agntspace ps[/]       — show all AgntSpace processes"
                "\n    [bold]agntspace stop[/]     — stop the running server"
                "\n    [bold]agntspace start --port 8001[/]  — run on a different vault\n",
            )
            _supervisor_record_event({
                "kind": "supervisor_lock_busy",
                "holder_pid": result.holder_pid,
                "holder_started_at": result.holder_started_at,
                "holder_heartbeat_age_seconds": holder_age,
            })
            _sys.exit(2)
        # vault_missing or any other non-busy non-success → skip
        # silently. The child's own lock is the safety net.
        return None

    _supervisor_record_event({
        "kind": "supervisor_lock_acquired",
        "reason": result.reason,
        "lock_path": str(lock.lock_path),
    })

    # Release on any exit path. atexit fires before the process dies
    # even on sys.exit() — broken release is logged but never raises.
    def _release_supervisor_lock() -> None:
        try:
            lock.release()
        except Exception:  # noqa: BLE001 — release must never break exit
            pass
    atexit.register(_release_supervisor_lock)

    # Heartbeat thread keeps the lock alive while supervisor runs.
    # If we lose the lock (returned False), another supervisor stole
    # it — but the standing supervisor's child is still holding the
    # singleton lock, so we let the child run and exit ourselves.
    # Daemon thread so it dies cleanly when the main thread exits.
    def _heartbeat_loop() -> None:
        while True:
            try:
                _time.sleep(HEARTBEAT_INTERVAL)
                if not lock.heartbeat():
                    _supervisor_record_event({
                        "kind": "supervisor_lock_stolen",
                        "lock_path": str(lock.lock_path),
                    })
                    return
            except Exception:  # noqa: BLE001 — heartbeat must never crash
                return
    _threading.Thread(target=_heartbeat_loop, daemon=True, name="supervisor-lock-hb").start()

    return lock


def _run_supervised(*, host: str, port: int) -> None:
    """Run the server as a child subprocess, auto-respawn on unclean exit.

    Default path for ``agntspace start``. Closes the "more down than up"
    reliability gap (2026-05-05): in-process diagnostics catch crashes
    that have a Python traceback, but external death (SIGKILL, OOM,
    Task Manager -> End Task, accidental terminal close) leaves the
    server gone with no Python code to log it. The launcher is the
    external supervisor.

    Behaviour:

    * Spawn ``agntspace start --no-supervise`` as a child via
      ``subprocess.Popen``. The child runs the legacy inline path —
      uvicorn + browser thread + lifespan, exactly as before.
    * Wait for the child via ``Popen.wait()``. Service semantics
      (2026-07-13): a clean exit (rc=0) is treated as a FAILURE and
      respawned within the crash budget — uvicorn exits 0 when its port
      bind fails, the silent-missing-process class. A deliberate
      self-restart (rc=RESTART_EXIT_CODE from infra.self_restart)
      respawns immediately without burning the budget.
    * On Ctrl-C in the launcher's terminal, both parent and child get
      SIGINT (POSIX process group / Windows console group). The launcher
      catches KeyboardInterrupt, breaks the loop, and exits 130. The
      child should also have exited from its own SIGINT handling.
    * On unclean exit (rc != 0): record the crash, check the budget,
      sleep backoff, respawn. After ``max_crashes`` unclean exits in
      ``crash_window`` seconds: print a clear "give up" message and
      exit 1 so external supervisors (Task Scheduler, systemd) see
      the failure and decide policy.

    NOT supervised: ``--reload`` mode (uvicorn's own reload would race),
    ``--no-supervise`` mode (legacy/debugging), and the env-var override
    ``AGNTSPACE_NO_SUPERVISE=1`` (for daemon callers that wrap their
    own external supervisor and don't want a nested one).
    """
    import os as _os
    import subprocess as _subprocess
    import sys as _sys
    import time as _time
    from collections import deque

    # Build the child invocation — same args MINUS --supervise so the
    # child runs the inline path. Use the same Python interpreter +
    # the agntspace module entrypoint so we don't depend on the
    # console_scripts shim being on PATH.
    cmd = [
        _sys.executable, "-m", "agntspace", "start",
        "--host", host, "--port", str(port),
        "--no-supervise",
    ]

    crash_times: deque[float] = deque()
    restart_times: deque[float] = deque()  # deliberate rc=RESTART_EXIT_CODE handoffs
    boot_count = 0

    _supervisor_record_event({
        "kind": "supervisor_start",
        "pid": _os.getpid(),
        "host": host,
        "port": port,
        "max_crashes": _SUPERVISOR_MAX_CRASHES_IN_WINDOW,
        "window_seconds": _SUPERVISOR_CRASH_WINDOW_SECONDS,
    })

    # 2026-05-23 — supervisor-side lock gate. Acquires
    # ``<vault>/agntspace/.lock-supervisor`` BEFORE spawning the
    # child. A second supervisor invocation (autostart racing manual
    # launch, double-fire from a daemon installer, retry-storm, etc.)
    # detects the live holder via the lock's heartbeat and exits
    # rc=2 — same convention the child uses when it loses the
    # singleton lock. Closes the multi-supervisor race that wasted
    # ~5-7 seconds of import overhead per losing child and showed up
    # as supervisor_crash_loop_break events in the supervisor log.
    # Setup mode (no vault yet) and vault-missing skip gracefully —
    # the child's own .lock-singleton remains the correctness gate.
    try:
        from agntspace.infra.config import get_settings as _gs
        _vault_dir = _gs().vault_dir
        _acquire_supervisor_lock(_vault_dir)
    except SystemExit:
        # _acquire_supervisor_lock already printed + recorded the
        # busy event. Re-raise so the supervisor exits cleanly.
        raise
    except Exception:  # noqa: BLE001
        # Settings unreadable or lock primitive broken — fall
        # through to the child's own lock as the safety net.
        pass

    while True:
        boot_count += 1
        # Set an env var so the child knows it's a supervised child —
        # tests can inspect this; future code can branch on it.
        env = dict(_os.environ)
        env["AGNTSPACE_SUPERVISED_CHILD"] = "1"
        # Defense-in-depth: even though we pass --no-supervise, the
        # env var stops a bug where flag parsing drops the value.
        env["AGNTSPACE_NO_SUPERVISE"] = "1"

        # 2026-05-13 — supervisor crash-loop fix: when this CLI is itself
        # launched via ``pythonw.exe`` (no console — typical for scheduled
        # tasks + service installers), the parent has no console handles
        # for the child to inherit. Children inheriting stdout/stderr that
        # point at "nothing" silently fail on the first ``print(...,
        # flush=True)`` call, causing rc=1 within ~3 seconds before any
        # logging is configured. The supervisor saw repeated rc=1 crashes
        # and went into crash-loop break after 5 attempts.
        #
        # Fix: when the parent has broken stdio (sys.stdout/err is None,
        # detached, or closed — which is exactly the pythonw case), redirect
        # the child's stdio to the OS null device. The child uses structured
        # logging to ``~/.agntspace/logs/agntspace.log`` for everything that
        # matters; the missing banner / Press-Ctrl+C print is acceptable
        # cost under pythonw-without-console anyway.
        #
        # Detection is intentionally conservative: only redirect when stdio
        # is genuinely broken. In normal terminal launches (the path most
        # users hit), the child keeps inheriting stdout/err and prints the
        # banner as before.
        def _parent_has_broken_stdio() -> bool:
            for stream in (_sys.stdout, _sys.stderr):
                if stream is None:
                    return True
                try:
                    # pythonw streams typically lack a fileno() OR the
                    # fileno is invalid (-1 / negative on Windows).
                    fno = stream.fileno()
                except (AttributeError, OSError, ValueError):
                    return True
                if fno is None or fno < 0:
                    return True
            return False

        popen_kwargs: dict[str, object] = {"env": env}
        if _parent_has_broken_stdio():
            # Send child stdio to OS null so first banner print doesn't
            # raise OSError on the nul-equivalent inherited handle. The
            # child still writes structured logs to disk — full observability
            # preserved.
            popen_kwargs["stdout"] = _subprocess.DEVNULL
            popen_kwargs["stderr"] = _subprocess.DEVNULL
            popen_kwargs["stdin"] = _subprocess.DEVNULL

        try:
            proc = _subprocess.Popen(cmd, **popen_kwargs)
        except Exception as exc:  # noqa: BLE001
            _supervisor_record_event({
                "kind": "spawn_failed",
                "error": str(exc)[:500],
                "boot_count": boot_count,
            })
            console.print(f"[red]Supervisor: failed to spawn child: {exc}[/]")
            _sys.exit(1)

        _supervisor_record_event({
            "kind": "child_spawned",
            "child_pid": proc.pid,
            "boot_count": boot_count,
        })

        try:
            rc = proc.wait()
        except KeyboardInterrupt:
            # Ctrl-C in the launcher's terminal. The child should also
            # have received SIGINT (process group on POSIX, console
            # group on Windows). Wait briefly for it to clean up; then
            # exit cleanly.
            _supervisor_record_event({
                "kind": "supervisor_interrupted",
                "child_pid": proc.pid,
            })
            try:
                proc.wait(timeout=10)
            except _subprocess.TimeoutExpired:
                # Child didn't honor SIGINT — give it SIGTERM, then
                # SIGKILL if still alive.
                try:
                    proc.terminate()
                    proc.wait(timeout=3)
                except _subprocess.TimeoutExpired:
                    proc.kill()
                except Exception:  # noqa: BLE001
                    pass
            console.print("\n  [dim]Supervisor: interrupted by user, exiting.[/]")
            _sys.exit(130)

        # ── Exit-code classification ────────────────────────────────
        # rc == RESTART_EXIT_CODE → deliberate self-restart (self-update /
        #           setup / vault move) — respawn NOW, budget-free
        #           (own generous loop cap).
        # rc == 0 → clean exit of a SERVICE child = a failure, not "done":
        #           uvicorn exits 0 when the port bind fails (the 2026-07-13
        #           silent-missing-process class). Respawn under the budget.
        # rc == 2 → vault-lock-busy / port-in-use (config issue, not
        #           a crash — DON'T respawn into the same wall).
        # rc < 0  → terminated by signal (POSIX). Could be SIGTERM
        #           from an external supervisor — DON'T respawn.
        # rc otherwise → treat as a crash, count + maybe respawn.
        from agntspace.infra.self_restart import RESTART_EXIT_CODE
        if rc == RESTART_EXIT_CODE:
            now = _time.time()
            restart_times.append(now)
            while restart_times and (now - restart_times[0]) > _SUPERVISOR_CRASH_WINDOW_SECONDS:
                restart_times.popleft()
            _supervisor_record_event({
                "kind": "child_restart_requested",
                "child_pid": proc.pid,
                "boot_count": boot_count,
                "restarts_in_window": len(restart_times),
            })
            if len(restart_times) > _SUPERVISOR_MAX_RESTARTS_IN_WINDOW:
                console.print(
                    f"\n  [red bold]Supervisor: restart loop — "
                    f"{len(restart_times)} deliberate restarts in "
                    f"{_SUPERVISOR_CRASH_WINDOW_SECONDS:.0f}s. Giving up.[/]\n"
                )
                _supervisor_record_event({
                    "kind": "supervisor_restart_loop_break",
                    "restarts_in_window": len(restart_times),
                })
                _sys.exit(1)
            console.print(
                "\n  [dim]Supervisor: child requested a restart "
                f"(rc={rc}) — respawning now.[/]\n"
            )
            # Remote-node N2: between boots, with the child dead and its
            # databases closed, apply a staged vault import.
            _apply_pending_import_at_start()
            continue

        if rc == 0:
            console.print(
                "\n  [yellow]Supervisor: child exited cleanly (rc=0). A "
                "service child exiting on its own is a failure (e.g. a "
                "silently failed port bind) — respawning within the crash "
                "budget.[/]\n"
            )
            # Falls through to the budget/backoff/respawn block below, which
            # records the event as child_exited_clean (respawning=True).

        if rc == 2:
            console.print(
                "\n  [yellow]Supervisor: child exited with rc=2 "
                "(config/lock issue) — NOT respawning. Resolve via "
                "'agntspace ps' / 'agntspace stop' and try again.[/]\n"
            )
            _supervisor_record_event({
                "kind": "child_config_error",
                "rc": rc,
                "boot_count": boot_count,
            })
            _sys.exit(rc)

        if rc < 0:
            console.print(
                f"\n  [yellow]Supervisor: child terminated by signal "
                f"({-rc}) — NOT respawning. Likely an external "
                f"supervisor or 'agntspace stop' issued the signal.[/]\n"
            )
            _supervisor_record_event({
                "kind": "child_signaled",
                "rc": rc,
                "boot_count": boot_count,
            })
            _sys.exit(0)

        # Unclean exit. Record + check budget.
        now = _time.time()
        crash_times.append(now)
        # Drop crashes outside the rolling window.
        while crash_times and (now - crash_times[0]) > _SUPERVISOR_CRASH_WINDOW_SECONDS:
            crash_times.popleft()

        _supervisor_record_event({
            # rc==0 is the clean-exit-respawn class (2026-07-13) — same
            # budget, distinct event kind so why-down history stays honest.
            "kind": "child_crashed" if rc != 0 else "child_exited_clean",
            "rc": rc,
            "boot_count": boot_count,
            "crashes_in_window": len(crash_times),
            "max_crashes": _SUPERVISOR_MAX_CRASHES_IN_WINDOW,
            **({"respawning": True} if rc == 0 else {}),
        })

        if len(crash_times) >= _SUPERVISOR_MAX_CRASHES_IN_WINDOW:
            console.print(
                f"\n  [red bold]Supervisor: crash-loop break — "
                f"{len(crash_times)} unclean exits in "
                f"{_SUPERVISOR_CRASH_WINDOW_SECONDS:.0f}s. Giving up to "
                f"avoid burning CPU.[/]\n"
                f"  Inspect the latest crash via [bold]agntspace why-down[/] "
                f"(or check {_supervisor_log_path()}).\n"
            )
            _supervisor_record_event({
                "kind": "supervisor_crash_loop_break",
                "crashes_in_window": len(crash_times),
            })
            _sys.exit(1)

        # Backoff before respawn — exponential-ish from the schedule.
        idx = min(len(crash_times) - 1, len(_SUPERVISOR_BACKOFF_SCHEDULE) - 1)
        backoff = _SUPERVISOR_BACKOFF_SCHEDULE[idx]
        console.print(
            f"\n  [yellow]Supervisor: child exited with rc={rc} "
            f"(crash {len(crash_times)} of "
            f"{_SUPERVISOR_MAX_CRASHES_IN_WINDOW} budget). "
            f"Respawning in {backoff}s...[/]\n"
        )
        try:
            _time.sleep(backoff)
        except KeyboardInterrupt:
            console.print("\n  [dim]Supervisor: interrupted during backoff, exiting.[/]")
            _supervisor_record_event({"kind": "supervisor_interrupted_in_backoff"})
            _sys.exit(130)


@app.command()
def init(
    path: str | None = typer.Argument(None, help="Path to your vault folder (Obsidian vault, Dropbox, or any folder)"),
    minimal: bool = typer.Option(False, help="Non-interactive setup"),
    allow_remote_bind: bool = typer.Option(False, "--allow-remote-bind", help="Write [server] allow_remote_bind = true so `start --host 0.0.0.0` is allowed. The API has NO authentication: only for a private network or behind an authenticating reverse proxy (containers, a NAS)."),
) -> None:
    """Initialize AgntSpace in a vault folder.

    Creates agntspace-inbox/, agntspace-journal/, agntspace-knowledge/,
    agntspace-projects/ and agntspace/ (internals) inside the given folder.

    Example: agntspace init /path/to/my/vault
    """
    from agntspace.infra.logging import setup_logging
    from agntspace.setup.init import run_init
    setup_logging()

    if not path:
        console.print(
            "[red]Please specify a vault folder.[/red]\n"
            "  Usage: [bold]agntspace init /path/to/your/vault[/bold]\n"
            "  This can be an Obsidian vault, Dropbox folder, or any directory.\n"
            "  Your existing files will not be touched."
        )
        raise typer.Exit(1)

    vault_path = Path(path).expanduser().resolve()
    if not vault_path.is_dir():
        vault_path.mkdir(parents=True, exist_ok=True)

    root = run_init(vault_dir=vault_path, minimal=minimal, allow_remote_bind=allow_remote_bind)

    # Save root_dir to config so the server knows where the vault is
    from agntspace.infra.config import app_home

    config_dir = app_home()
    config_dir.mkdir(parents=True, exist_ok=True)
    config_path = config_dir / "config.toml"
    if config_path.exists():
        import tomli_w
        with open(config_path, "rb") as _f:
            _data = tomllib.load(_f)
        _data["root_dir"] = str(vault_path)
        config_path.write_bytes(tomli_w.dumps(_data).encode())
    else:
        import tomli_w
        config_path.write_bytes(tomli_w.dumps({
            "root_dir": str(vault_path),
            "llm": {"mode": "cloud", "cloud_provider": "anthropic", "cloud_model": "balanced"},
            "server": {"host": "127.0.0.1", "port": 8000},
        }).encode())

    console.print(f"\n[green]Initialized at {root}[/green]")
    console.print(f"  Config saved: root_dir = {vault_path}")
    if allow_remote_bind:
        console.print("[yellow]! allow_remote_bind = true written. From the next start every other device must present a credential (pair it from Settings > Security > Remote access, or mint a token); serve TLS so it does not travel in the clear (docs/deployment/docker.md).[/yellow]")
    console.print("Next: [bold]agntspace start[/bold]")


def _resolve_start_host(host: str | None) -> str:
    """The bind host: the flag when given, else `[server] host` from config.toml
    (what Settings → Security → Node → *Listen on the network* writes), else
    loopback. Reads the file directly — this runs before the settings cache
    may exist, and before a pending vault import is applied."""
    if host:
        return host
    try:
        import tomllib

        from agntspace.infra.config import app_home

        with open(app_home() / "config.toml", "rb") as fh:
            configured = str((tomllib.load(fh).get("server") or {}).get("host") or "").strip()
        return configured or "127.0.0.1"
    except Exception:  # noqa: BLE001
        return "127.0.0.1"


def _apply_pending_import_at_start() -> None:
    """Remote-node N2: a vault staged by a move becomes THE vault now, before
    any database opens; the settings cache is dropped so this process boots
    with the new root_dir. Runs in `start` and `start-all` (the one process
    that exists before the children), never in the lifespan."""
    from agntspace.infra.vault_move import apply_between_boots

    applied = apply_between_boots()
    if applied and applied.get("reason") == "error":
        console.print("[red]A staged vault import could not be applied — see the log.[/red]")
        return
    if applied and applied.get("applied"):
        kept = f" (the previous one is kept at {applied['previous']})" if applied.get("previous") else ""
        console.print(f"[green]Vault import applied:[/green] {applied['root_dir']} is the vault now{kept}; {applied.get('credential_services', 0)} credential entries unlocked with the master key.", soft_wrap=True)
    elif applied:
        console.print(f"[yellow]A staged vault import was recorded but its folder is gone ({applied.get('staged')}); the flag was cleared.[/yellow]", soft_wrap=True)


def _guard_bind_host(host: str) -> None:
    """Refuse a non-loopback bind unless config explicitly opts in.

    AgntSpace ships no authentication (threat-model §9.8 accepts that *because*
    the server is loopback-only). Before this guard, the only thing enforcing
    that premise was the default value of this option — one ``--host 0.0.0.0``
    put an unauthenticated vault on the LAN. Every command that binds a socket
    calls this; there is no second copy of the rule.
    """
    # The opt-in read lives in infra.bind so the CLI and the POST /autostart
    # route cannot drift on what counts as "the operator allowed this".
    from agntspace.infra.bind import RemoteBindRefused, check_bind_host, remote_bind_allowed

    allow_remote = remote_bind_allowed()

    try:
        check_bind_host(host, allow_remote=allow_remote)
    except RemoteBindRefused as exc:
        # escape(): the message names the `[server]` config table, and Rich
        # would parse that as a style tag and silently DELETE it — telling the
        # user to set a flag under a section it refuses to name.
        from rich.markup import escape

        console.print(f"\n[red]{escape(str(exc))}[/red]\n")
        raise typer.Exit(1) from exc

    if not host.startswith("127.") and host not in ("localhost", "::1", ""):
        # Opted in. Say so loudly every single boot — an exposure you forgot
        # about is the same as one you never authorized.
        console.print(
            f"[yellow]! Bound to {host} with allow_remote_bind=true — every other device must "
            f"present a credential (pair it, or mint a token); serve TLS so credentials do not travel in the clear.[/yellow]"
        )


@app.command()
def start(
    host: str | None = typer.Option(None, help="Bind address (default: [server] host in config.toml — what Listen on the network writes — else 127.0.0.1)"),
    port: int = typer.Option(8000, help="Port"),
    reload: bool = typer.Option(False, help="Auto-reload on code changes"),
    supervise: bool = typer.Option(
        True,
        "--supervise/--no-supervise",
        help=(
            "Default: supervise. Spawn the server as a subprocess and "
            "auto-respawn on unclean exit (with a crash-loop break — "
            "5 unclean exits in 5 min -> give up). Pass --no-supervise "
            "to run the legacy inline behavior (no respawn, useful for "
            "debugging or when an external supervisor like systemd / "
            "Task Scheduler / NSSM owns lifecycle)."
        ),
    ),
) -> None:
    """Start the AgntSpace server."""
    _restore_process_priority()
    _apply_pending_import_at_start()
    host = _resolve_start_host(host)
    _guard_bind_host(host)
    # Reload mode skips supervision — uvicorn handles reload itself,
    # and supervising on top would race with uvicorn's child-restart
    # logic (the supervisor can't tell a planned reload from a crash).
    if reload:
        supervise = False

    if supervise and not os.environ.get("AGNTSPACE_NO_SUPERVISE"):
        _run_supervised(host=host, port=port)
        return

    import shutil
    import socket
    import threading
    import time
    import webbrowser

    import uvicorn

    from agntspace.infra.config import get_settings
    settings = get_settings()

    # Fatal-signal handler: writes the Python stack trace to a file when the
    # process dies from SIGSEGV / SIGABRT / SIGBUS / SIGILL — the classes of
    # hard-fault that C extensions (fastembed, ONNX Runtime, faster-whisper,
    # pdfplumber native libs, ffmpeg subprocess) cause without producing a
    # normal Python traceback on stderr. pythonw.exe has no console so stderr
    # is lost; a dedicated file handle guarantees the trace survives even
    # when the scheduled task launched us detached from any terminal.
    # Opened with line-buffering so partial frames still flush before exit.
    try:
        import faulthandler

        _fh_path = settings.log_dir / "faulthandler.log"
        _fh_path.parent.mkdir(parents=True, exist_ok=True)
        # Append mode: successive crashes accumulate for post-mortem analysis
        # without a single dump clobbering the previous one.
        _fh_file = open(_fh_path, "a", buffering=1, encoding="utf-8")  # noqa: SIM115 — file stays open for process lifetime
        # ISO-with-offset, not a bare local wall clock: this line is read
        # against other logs during a post-mortem, so the zone must be on it.
        from datetime import UTC as _UTC
        from datetime import datetime as _dt_fh

        from agntspace.infra.timezone import format_iso_local as _fmt_iso_fh
        _fh_file.write(
            f"\n--- faulthandler armed pid={os.getpid()} "
            f"ts={_fmt_iso_fh(_dt_fh.now(_UTC))} ---\n"
        )
        _fh_file.flush()
        faulthandler.enable(file=_fh_file, all_threads=True)
    except Exception:  # noqa: BLE001 — fatal-signal diagnostics are opportunistic; never let setup failure block startup
        pass

    if not settings.home_dir.exists():
        from agntspace.setup.init import run_init
        run_init(vault_dir=settings.root_dir, minimal=True)

    # Check port availability — kill stale AgntSpace process if needed
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex((host, port)) == 0:
            if not _try_reclaim_port(host, port):
                console.print(f"[bold red]Port {port} is in use by another program.[/] Use --port to pick a different one.")
                raise typer.Exit(1)

    # Open the port now. What follows (the version line, the update check,
    # a pull and a page rebuild on a source checkout) then runs with the
    # browser already getting an answer. Reload mode binds for itself.
    _early_shell = None if reload else _open_boot_shell(host, port)

    from agntspace.infra.install_kind import running_version, version_tuple

    ver = running_version()
    # Colorful banner — no-op in multiplexed mode (parent prints once).
    _print_banner(ver)

    # PyPI update check + Server URL + Vault path + Ollama hint: all
    # gated on multiplexed mode. Children spawned by `start-all` see
    # the same machine state, so printing this block three times is
    # pure noise — the multiplexer parent prints what's needed once.
    if not _in_multiplexed_mode():
        # Quick PyPI version check (non-blocking, 3s timeout)
        try:
            import httpx
            resp = httpx.get("https://pypi.org/pypi/agntspace/json", timeout=3.0)
            if resp.status_code == 200:
                latest = resp.json().get("info", {}).get("version", "")
                if latest and ver != "dev" and version_tuple(latest) > version_tuple(ver):
                    console.print(f"  [bold yellow]Update available: v{ver} -> v{latest}[/]")
                    console.print("  [dim]Run:[/] pip install --upgrade agntspace")
                    console.print()
        except Exception:  # noqa: BLE001 — update check is best-effort; never block boot
            pass

        console.print(f"  [dim]Server[/]  http://{host}:{port}")
        console.print(f"  [dim]Vault[/]   {settings.root_dir}")

    # Ollama reachability hint — fires when local mode is configured AND
    # Ollama isn't responding AND Ollama isn't installed on this machine.
    #
    # Two cases:
    # 1. Installed but not running (`shutil.which("ollama")` returns a path)
    #    → SILENT: the lifespan calls `ensure_ollama_running()` which spawns
    #    `ollama serve` and waits up to 30s. Showing the "isn't reachable"
    #    warning here would be a lie that becomes false ~30s later. The
    #    lifespan sanity-check (main.py) handles the genuine "still not
    #    running after auto-start" case with the correct disambiguation.
    # 2. Not installed (`shutil.which("ollama")` is None) → SHOW: the
    #    auto-start can't help; the user needs to install the package
    #    themselves. The install URL + brew/curl one-liners are the
    #    actionable signal.
    #
    # Cheap probe: socket connect to localhost:11434 with a 0.4s timeout +
    # a `shutil.which` lookup that's microseconds.
    if not _in_multiplexed_mode():
        try:
            wants_local = settings.llm.mode == "local"
            if wants_local:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as _ollama_sock:
                    _ollama_sock.settimeout(0.4)
                    reachable = _ollama_sock.connect_ex(("127.0.0.1", 11434)) == 0
                ollama_on_path = shutil.which("ollama") is not None
                if _should_show_ollama_install_hint(
                    mode=settings.llm.mode,
                    reachable=reachable,
                    ollama_on_path=ollama_on_path,
                ):
                    console.print()
                    console.print("  [bold yellow]Local LLM mode is configured but Ollama isn't installed on this machine.[/]")
                    console.print("  [dim]Install:[/] https://ollama.com/download  [dim]·[/]  macOS: [cyan]brew install ollama[/]  [dim]·[/]  Linux: [cyan]curl -fsSL https://ollama.com/install.sh | sh[/]")
                    console.print("  [dim]Then start it ([/][cyan]ollama serve[/][dim]) and pull a model ([/][cyan]ollama pull qwen2.5:7b[/][dim]). Otherwise switch to Cloud or Hybrid mode at /llm.[/]")
        except Exception:  # noqa: BLE001 — startup hint is purely cosmetic; never block boot
            pass

        console.print()

    # Determine which page to open and schedule browser launch in background
    # (uvicorn.run blocks, so we launch a thread that waits for the server)
    url = f"http://{host}:{port}"
    from agntspace.infra.config import app_home

    marker = app_home() / ".browser-opened"

    def _open_browser() -> None:
        """Wait for the server to be ready, then open the right page."""
        for _ in range(30):  # up to 15s
            time.sleep(0.5)
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    if s.connect_ex((host, port)) == 0:
                        break
            except Exception:
                pass
        else:
            return  # server never came up

        try:
            now = time.time()
            recent = marker.exists() and (now - marker.stat().st_mtime) < 86400

            # Detect state: no vault → setup, vault but not onboarded → onboarding, else dashboard
            has_vault = (
                settings.root_explicit
                or settings.root_dir != Path.home()
                or (settings.vault_dir / "system" / "identity" / "SOUL.md").exists()
            )

            if not has_vault:
                # Fresh install — always open setup
                webbrowser.open(f"{url}/setup")
            else:
                # Check onboarding status
                needs_onboarding = True
                try:
                    profile_path = settings.vault_dir / "system" / "identity" / "PROFILE.md"
                    if profile_path.exists():
                        content = profile_path.read_text(encoding="utf-8")
                        needs_onboarding = (
                            "[Your name]" in content or len(content.strip()) <= 200
                        )
                except Exception:
                    pass

                if needs_onboarding:
                    webbrowser.open(f"{url}/onboarding")
                elif not recent:
                    webbrowser.open(f"{url}/dashboard")

            marker.parent.mkdir(parents=True, exist_ok=True)
            marker.write_text(str(now))
        except Exception:
            pass

    # Phase 2 of the process split: worker / scheduler processes don't
    # serve a user-facing UI, so opening a browser is just noise. The
    # web / singleton processes still do.
    _proc_mode_env = os.environ.get("AGNTSPACE_PROCESS_MODE", "").strip().lower()
    _browser_modes = {"", "singleton", "web"}
    # The desktop app shows the UI in its own window and sets
    # AGNTSPACE_NO_BROWSER=1 on its sidecar (desktop/electron/sidecar.ts).
    if _proc_mode_env in _browser_modes and not os.environ.get("AGNTSPACE_NO_BROWSER"):
        threading.Thread(target=_open_browser, daemon=True).start()

    # Dev reload races with the vault singleton lock: when uvicorn
    # restarts the worker on file change, the new worker boots before
    # the dying one's lifespan teardown finishes — the new worker
    # would see a fresh-heartbeat lock and refuse to start. Skip the
    # lock entirely in reload mode; the dev workflow accepts the
    # one-process invariant being relaxed during iteration.
    if reload:
        import os as _os
        _os.environ["AGNTSPACE_SKIP_LOCK"] = "1"
        uvicorn.run(
            "agntspace.main:create_app",
            factory=True,
            host=host,
            port=port,
            reload=True,
            log_level="warning",
            ws="websockets-sansio",
        )
        return

    # The owner's Windows server applies origin/main by itself. A cloud VM
    # does not: restarting it would not be their server, and it must not
    # check out main under an agent that is editing another branch.
    from agntspace.infra.editable_update import (
        AUTO_APPLY_FIRST_DELAY_S,
        apply_pending_main,
        auto_apply_forever,
        ensure_served_ui_current,
        owner_should_auto_apply,
        record_auto_apply,
    )
    from agntspace.infra.install_kind import running_package_dir, source_checkout_root
    from agntspace.infra.self_restart import restart_server

    # git and npm only ever run on a checkout of AgntSpace itself. A wheel
    # in a virtual environment inside the user's own repository is inside
    # a git checkout too, and that one is not ours to pull or rebuild.
    _source_root = source_checkout_root(running_package_dir())
    _auto_apply = owner_should_auto_apply(
        _proc_mode_env,
        sys.platform,
        os.environ.get("AGNTSPACE_OWNER_DEPLOY", ""),
        os.environ.get("AGNTSPACE_AUTO_UPDATE", ""),
        source_checkout=_source_root is not None,
    )
    if _auto_apply:
        try:
            pending = apply_pending_main(Path(__file__).resolve())
        except Exception as exc:
            console.print(f"[yellow]Update from main failed:[/yellow] {exc}")
            console.print("Serving the previous page.")
        else:
            record_auto_apply(pending)
            if pending.action == "applied":
                console.print("Updated from origin/main. Restarting to load it.")
                if pending.reason:
                    console.print(f"[yellow]UI rebuild failed:[/yellow] {pending.reason}")
                # Success does not return (the process exits). A failed
                # spawn returns, and this process keeps serving.
                restart_server(reason="auto_update")
            elif pending.action == "rebuilt":
                console.print("Rebuilt the page from the current checkout.")
            elif pending.reason:
                console.print(f"[yellow]Update from main skipped:[/yellow] {pending.reason}")

    # A source checkout serves ui/dist. If that page is older than the UI
    # source (a pull that did not rebuild, or a tsbuildinfo-only restart),
    # rebuild before listen. Reload mode is a dev loop and skips this.
    if _source_root is not None and _proc_mode_env in _browser_modes:
        try:
            ensured = ensure_served_ui_current(Path(__file__).resolve())
        except Exception as exc:
            # A rebuild problem must not stop the listen. The previous page
            # still answers, which is the failure this hook exists to avoid.
            console.print(f"[yellow]UI rebuild failed:[/yellow] {exc}")
            console.print("Serving the previous page.")
        else:
            if ensured is not None and not ensured.ok:
                console.print(f"[yellow]UI rebuild failed:[/yellow] {ensured.reason}")
                console.print("Serving the previous page.")

    if _auto_apply:
        threading.Thread(
            target=auto_apply_forever,
            kwargs={
                "start": Path(__file__).resolve(),
                "sleep": time.sleep,
                "apply": apply_pending_main,
                "restart": restart_server,
                "first_delay": AUTO_APPLY_FIRST_DELAY_S,
            },
            name="agntspace-auto-apply",
            daemon=True,
        ).start()

    # Service path (2026-07-13 silent-missing-scheduler fix): wait out a
    # briefly-held port from a dying predecessor, then serve with the
    # never-started honesty check — a failed bind exits rc=3 instead of
    # uvicorn's silent rc=0, so the supervisor's crash budget retries it.
    if _early_shell is None:
        _wait_for_port_release(host, port)
    _serve_uvicorn_honestly(host, port, shell=_early_shell)


# ── Process split — Phase 2 CLI entry points ────────────────────────
#
# The three new commands below (``web`` / ``worker`` / ``scheduler``)
# are forwarders: each sets the ``AGNTSPACE_PROCESS_MODE`` env var and
# re-executes ``agntspace start`` as a child. That keeps the start
# command (with its supervisor, fault handler, browser thread, port
# reclaim) as the single canonical lifecycle path — these subcommands
# are just the ergonomic surface for the split.
#
# Default ports diverge so the three processes can coexist on one host
# (the default deployment shape for v1 of the split): web=8000 (the
# user-facing port), worker=8001, scheduler=8002. The user can
# override with --port for any.
#
# In ``singleton`` mode (the default ``agntspace start``) nothing
# changes — these new commands are additive.


def _explicit_child_stdio(stream: object, fallback: int) -> object:
    """Resolve an EXPLICIT std-handle target for a spawned child.

    Returns ``stream`` when it has a real, valid ``fileno()`` (so a child
    inherits a usable handle and the multiplexer's pipe display is
    preserved). Falls back to ``fallback`` (typically ``subprocess.DEVNULL``)
    when the stream is None / lacks a fileno / has an invalid fd — the
    pythonw-no-console case, where letting the child inherit the parent's
    ambiguous OS std handles makes it crash rc=1 on first write before
    logging is configured.
    """
    try:
        if stream is not None and stream.fileno() >= 0:  # type: ignore[attr-defined]
            return stream
    except (AttributeError, OSError, ValueError):
        pass
    return fallback


def _exec_split_start(
    *,
    mode: str,
    host: str,
    port: int,
    reload: bool,
    supervise: bool,
) -> None:
    """Forward to ``agntspace start`` with ``AGNTSPACE_PROCESS_MODE`` set.

    Spawns a subprocess so the env var is captured at the canonical
    boundary — the start command's supervisor + child both inherit
    it through ``dict(os.environ)``. The launcher waits for the child
    and forwards its exit code; Ctrl-C from the user's terminal maps
    to exit 130 the same way ``start --supervise`` already handles it.
    """

    import os as _os
    import subprocess as _subprocess
    import sys as _sys

    env = dict(_os.environ)
    env["AGNTSPACE_PROCESS_MODE"] = mode

    cmd: list[str] = [
        _sys.executable, "-m", "agntspace", "start",
        "--host", host,
        "--port", str(port),
    ]
    if reload:
        cmd.append("--reload")
    cmd.append("--supervise" if supervise else "--no-supervise")

    # 2026-06-06 — multiplexed-daemon headless fix. When this launcher runs
    # under ``pythonw.exe`` (the multiplexed logon daemon — no console), the
    # grandchild ``start`` process must NOT inherit our std handles via the
    # default ``subprocess.call`` path: pythonw has no console, so the OS
    # ``GetStdHandle`` results it would inherit are invalid, and the
    # grandchild crashes rc=1 on its first write — BEFORE logging is
    # configured, so the failure is silent (this exact bug crash-looped the
    # multiplexed daemon). Passing explicit handles forces
    # ``STARTF_USESTDHANDLES`` so the grandchild always gets valid fds.
    # We pass our own stdout/stderr through when they have a real fileno
    # (preserves the multiplexer's [web]/[worker]/[scheduler] pipe display
    # under python.exe), and fall back to the OS null device when they're
    # broken/None (the pythonw case) — the server logs to
    # ``~/.agntspace/logs/`` regardless, so the lost console mirror is free.
    try:
        rc = _relay_child(
            cmd,
            env=env,
            stdin=_subprocess.DEVNULL,
            stdout=_explicit_child_stdio(_sys.stdout, _subprocess.DEVNULL),
            stderr=_explicit_child_stdio(_sys.stderr, _subprocess.DEVNULL),
        )
    except KeyboardInterrupt:
        rc = 130
    raise typer.Exit(code=rc)


def _relay_child(cmd: list[str], *, env: dict | None, stdin: object, stdout: object, stderr: object) -> int:
    """Run the server as this launcher's child and relay its exit code —
    and FORWARD a termination to it. A plain ``subprocess.call`` left the
    server running when the launcher died: the multiplexer stops the
    launcher, and on 2026-09-08 a group restart left two ``pythonw``
    servers holding 8001/8002 through it (every respawn then failed at
    bind time). POSIX: SIGTERM to this launcher becomes SIGTERM to the
    child, which is then waited for. Windows: TerminateProcess cannot be
    caught, so the multiplexer kills the tree instead
    (``automation.multiplexer._terminate_tree``)."""
    import contextlib as _contextlib
    import signal as _signal
    import subprocess as _subprocess

    proc = _subprocess.Popen(cmd, env=env, stdin=stdin, stdout=stdout, stderr=stderr)
    previous = None
    if sys.platform != "win32":
        def _forward(signum, frame):  # noqa: ARG001 — the signal handler shape
            with _contextlib.suppress(Exception):
                proc.terminate()

        previous = _signal.signal(_signal.SIGTERM, _forward)
    try:
        return proc.wait()
    finally:
        if previous is not None:
            with _contextlib.suppress(Exception):
                _signal.signal(_signal.SIGTERM, previous)


@app.command()
def web(
    host: str = typer.Option("127.0.0.1", help="Bind address"),
    port: int = typer.Option(8000, help="Port (default 8000 — user-facing)"),
    reload: bool = typer.Option(False, help="Auto-reload on code changes"),
    supervise: bool = typer.Option(
        True, "--supervise/--no-supervise",
        help="Auto-respawn on unclean exit. Pass --no-supervise for an "
             "external supervisor (systemd, Task Scheduler).",
    ),
) -> None:
    """Start AgntSpace in **web-only** mode (Phase 2 of the process split).

    Serves HTTP + WebSocket only. Skips background work queue dispatch,
    cron scheduler, and file watchers — those run in sibling ``worker``
    and ``scheduler`` processes. Long-running work delegates via the
    shared SQLite work queue at ``<vault>/agntspace/automation.db``.

    Pair with ``agntspace worker`` and ``agntspace scheduler`` for the
    full split deployment, OR run ``agntspace start`` for the singleton
    default.
    """
    _guard_bind_host(host)

    _exec_split_start(
        mode="web",
        host=host,
        port=port,
        reload=reload,
        supervise=supervise,
    )


@app.command()
def worker(
    host: str = typer.Option("127.0.0.1", help="Bind address"),
    port: int = typer.Option(
        8001,
        help="Port (default 8001 — doesn't conflict with web on 8000)",
    ),
    reload: bool = typer.Option(False, help="Auto-reload on code changes"),
    supervise: bool = typer.Option(
        True, "--supervise/--no-supervise",
        help="Auto-respawn on unclean exit.",
    ),
) -> None:
    """Start AgntSpace in **worker-only** mode (Phase 2 of the process split).

    Drains the shared work queue: KB ingest / compile / reflect / lint /
    research / synthesize / memory consolidation / dream phases all
    run here. Skips HTTP user routes (still mounts them — for liveness
    + admin access — but nothing user-facing dispatches here), the
    cron scheduler, and file watchers.

    Pair with ``agntspace web`` and ``agntspace scheduler`` for the
    full split deployment.
    """
    _guard_bind_host(host)

    _exec_split_start(
        mode="worker",
        host=host,
        port=port,
        reload=reload,
        supervise=supervise,
    )


@app.command()
def scheduler(
    host: str = typer.Option("127.0.0.1", help="Bind address"),
    port: int = typer.Option(
        8002,
        help="Port (default 8002 — doesn't conflict with web or worker)",
    ),
    reload: bool = typer.Option(False, help="Auto-reload on code changes"),
    supervise: bool = typer.Option(
        True, "--supervise/--no-supervise",
        help="Auto-respawn on unclean exit.",
    ),
) -> None:
    """Start AgntSpace in **scheduler-only** mode (Phase 2 of the process split).

    Runs cron + heartbeat + daily cycle (briefing / EOD / weekly
    compaction) + file watchers (raw inbox, finance inbox, vault edit)
    + filesystem-event bridge + channel pollers. Enqueues heavy work
    into the shared queue; the ``worker`` process dispatches.

    Pair with ``agntspace web`` and ``agntspace worker`` for the full
    split deployment.
    """
    _guard_bind_host(host)

    _exec_split_start(
        mode="scheduler",
        host=host,
        port=port,
        reload=reload,
        supervise=supervise,
    )


@app.command("start-all")
def start_all(
    host: str | None = typer.Option(None, help="Bind address for all three children (default: [server] host in config.toml, else 127.0.0.1)"),
    web_port: int = typer.Option(8000, help="Port for the web role (default 8000)"),
    worker_port: int = typer.Option(8001, help="Port for the worker role (default 8001)"),
    scheduler_port: int = typer.Option(8002, help="Port for the scheduler role (default 8002)"),
    no_color: bool = typer.Option(
        False, "--no-color",
        help="Disable ANSI color in the multiplexed output (auto-disabled when stdout is not a tty)",
    ),
) -> None:
    """Run web + worker + scheduler as a single supervised group.

    Spawns three children in ONE terminal with [web]/[worker]/[scheduler]
    prefixes (color-coded). Per-child crash-respawn with a 5-in-5-min
    budget. Ctrl-C propagates SIGTERM to all three, waits up to 10s,
    hard-kills any survivor.

    Equivalent runtime model to `agntspace install-daemon --mode split`
    (three independent processes for crash isolation + role separation)
    but ONE entry-point, ONE window, ONE log stream. Recommended for
    interactive use; the daemon installer's `--mode multiplexed` option
    registers ONE OS scheduler entry that runs this command for
    autostart.
    """
    _restore_process_priority()
    _apply_pending_import_at_start()
    host = _resolve_start_host(host)
    _guard_bind_host(host)
    import os as _os

    from agntspace.automation.multiplexer import Multiplexer

    # Per-process-mode supervisor lock. Two `start-all` invocations
    # would race for `.lock-{kind}` files inside the children; the
    # supervisor lock catches the duplicate up front and exits rc=2.
    # AGNTSPACE_PROCESS_MODE=multiplexed selects the right kind.
    _env = _os.environ.copy()
    _env["AGNTSPACE_PROCESS_MODE"] = "multiplexed"
    _os.environ["AGNTSPACE_PROCESS_MODE"] = "multiplexed"
    try:
        from agntspace.infra.config import get_settings as _gs
        _acquire_supervisor_lock(_gs().vault_dir)
    except SystemExit:
        raise
    except Exception:  # noqa: BLE001 — broken lock primitive must not block start
        pass

    # Colorful banner ONCE at the multiplexer level. The three children
    # we spawn below will skip their own banner via AGNTSPACE_MULTIPLEXED=1
    # (set by Multiplexer._spawn_child), so the cosmic gradient appears
    # once cleanly instead of three times interleaved + distorted.
    try:
        from agntspace.infra.install_kind import running_version

        _ver = running_version()
    except Exception:  # noqa: BLE001 — version lookup is cosmetic; never block start
        _ver = ""
    # The banner is purely cosmetic — under Task Scheduler the pythonw
    # PARENT can have a None / broken stdout, where Rich's console.print
    # raises and would take `start-all` down before the multiplexer runs.
    # Swallow any stdout error; the children write structured logs to disk
    # regardless. ASCII arrows (->) instead of "→" (U+2192) so the line
    # survives cp1252 stdout redirection (U+2192 crashes Rich's charmap
    # encoder whenever stdout is not an interactive TTY).
    try:
        _print_banner(_ver)
        console.print(
            f"  [bold]Starting AgntSpace (multiplexed)[/]"
            f"\n  [dim]web       -> http://{host}:{web_port}[/]"
            f"\n  [dim]worker    -> http://{host}:{worker_port}[/]"
            f"\n  [dim]scheduler -> http://{host}:{scheduler_port}[/]"
            f"\n  [dim]Press Ctrl-C to stop all three cleanly.[/]\n"
        )
    except Exception:  # noqa: BLE001 — cosmetic banner must never crash start-all
        pass

    # Reclaim a prior run's bloated vault_search.db WAL BEFORE spawning the
    # three children — the only single-connection moment where TRUNCATE is
    # guaranteed. Once the children are up each holds a read-mark and a TRUNCATE
    # hits SQLITE_BUSY, so a 500+ MB WAL never shrinks and the cold-boot index
    # pass deadlocks racing it (the 2026-07-09 hang). Fail-soft; a supervisor
    # event records the reclaim for `agntspace why-down`.
    try:
        from agntspace.infra.config import get_settings as _gs2
        from agntspace.infra.search_db import truncate_search_wal
        _wal_row = truncate_search_wal(_gs2().search_db_path)
        if _wal_row is not None:
            _supervisor_record_event({"kind": "search_wal_reclaimed", "checkpoint": list(_wal_row)})
    except Exception:  # noqa: BLE001 — WAL maintenance must never block start
        pass

    # Attribute the PREVIOUS tree's death before we overwrite its state.
    # A `taskkill /F` victim can't log its own exit (TerminateProcess runs no
    # atexit), so the only place the death can be recorded is the next boot.
    # See automation/supervisor_state.py for why this can't ride the process
    # lock: `cli stop` unlinks every .lock-* file, destroying the evidence on
    # exactly the path we most need to classify.
    _state = None
    try:
        from agntspace.automation.multiplexer import _MULTIPLEXED_KINDS
        from agntspace.automation.supervisor_state import SupervisorState
        from agntspace.infra.config import get_settings as _gs3
        _state = SupervisorState(_gs3().log_dir)
        _verdict = _state.classify_and_consume_prior()
        _supervisor_record_event(_verdict.to_event())
        if _verdict.is_anomaly:
            # The one case a human should actually look at. Everything else
            # (operator restart, clean exit) stays quiet in the log.
            try:
                from datetime import UTC as _UTC_d
                from datetime import datetime as _dt_d

                from agntspace.infra.timezone import format_local as _fmt_d
                _died = (
                    _fmt_d(
                        _dt_d.fromtimestamp(_verdict.death_ts_estimate, tz=_UTC_d),
                        "%H:%M:%S",
                    )
                    if _verdict.death_ts_estimate
                    else "unknown time"
                )
                console.print(
                    f"\n  [yellow]Previous supervisor tree died unexplained[/]"
                    f"\n  [dim]pid {_verdict.prior_pid} last alive ~{_died} "
                    f"(+/-{_verdict.death_uncertainty_seconds or 0:.0f}s)."
                    f"\n  No intentional stop was recorded -- external kill, OOM, or power loss."
                    f"\n  See supervisor.log: kind=supervisor_prior_exit verdict=unexplained[/]\n"
                )
            except Exception:  # noqa: BLE001 — cosmetic warning must never block start
                pass
        _state.begin(children=list(_MULTIPLEXED_KINDS))
        _state.start_heartbeat()
    except Exception:  # noqa: BLE001 — diagnostics must never block supervision
        _state = None

    mux = Multiplexer(
        host=host,
        web_port=web_port,
        worker_port=worker_port,
        scheduler_port=scheduler_port,
        use_color=False if no_color else None,
        event_recorder=_supervisor_record_event,
    )
    try:
        rc = mux.run()
    except BaseException as exc:
        # Unhandled exception in the supervisor itself: unclean, but fully
        # accounted for. Stamping it means the next boot reports `crashed`
        # (with this traceback) instead of a misleading `unexplained`.
        if _state is not None:
            _state.mark_crashed(f"{type(exc).__name__}: {exc}")
        _supervisor_record_event({
            "kind": "multiplexer_exception",
            "error": f"{type(exc).__name__}: {exc}"[:500],
        })
        raise
    if _state is not None:
        _state.mark_clean(rc=rc)
    raise typer.Exit(code=rc)


@app.command()
def mode(
    new_mode: str = typer.Argument(
        None,
        help=(
            "New mode to persist to config.toml: singleton | web | worker | "
            "scheduler. Omit to show the current state without changing anything."
        ),
    ),
    reset: bool = typer.Option(
        False, "--reset",
        help="Reset config.toml [system].process_mode to singleton (default).",
    ),
    yes: bool = typer.Option(
        False, "--yes", "-y",
        help="Skip the confirmation prompt when changing modes.",
    ),
) -> None:
    """Show or set the process mode (Phase 2 of the process split).

    No args: print the current state (live mode + configured mode +
    where the live value came from). With ``new_mode``: persist a new
    mode to config.toml. The change takes effect on the next restart.

    The CLI routes through the REST API ``/api/settings/process-mode``
    so any contract / activity logging the server has applies
    uniformly to UI-driven and CLI-driven changes.

    Examples:
        agntspace mode                    # show
        agntspace mode worker             # set + persist
        agntspace mode --reset            # reset to singleton
    """

    base = _get_base_url()
    if not _check_server(base):
        return

    # Reset is shorthand for "set to singleton". Disallow both at once.
    if reset and new_mode is not None:
        console.print(
            "[red]Pass either a mode argument OR --reset, not both.[/red]",
        )
        raise typer.Exit(code=2)

    if reset:
        new_mode = "singleton"

    if new_mode is None:
        # Show-only path.
        try:
            state = _get("/api/settings/process-mode")
        except Exception as exc:
            console.print(f"[red]Failed to read process mode: {exc}[/red]")
            raise typer.Exit(code=1) from exc

        current = state.get("current", "?")
        configured = state.get("configured", "?")
        source = state.get("effective_source", "?")
        available = state.get("available_modes", [])
        restart_required = state.get("restart_required", False)

        console.print("\n[bold]Process mode[/bold]")
        console.print(f"  Live (this process):  [cyan]{current}[/cyan] "
                      f"[dim](from {source})[/dim]")
        console.print(f"  Configured (next boot): [cyan]{configured}[/cyan]")
        if restart_required:
            console.print(
                "  [yellow]Restart required[/yellow] — "
                "live and configured differ."
            )
        console.print(f"  Available: {', '.join(available)}\n")
        return

    # Set path.
    normalized = new_mode.strip().lower()
    valid = {"singleton", "web", "worker", "scheduler"}
    if normalized not in valid:
        console.print(
            f"[red]Invalid mode {new_mode!r}.[/red] "
            f"Must be one of: {', '.join(sorted(valid))}.",
        )
        raise typer.Exit(code=2)

    if not yes:
        confirm = typer.confirm(
            f"Persist [system].process_mode = {normalized!r} to config.toml? "
            f"(takes effect on next restart)",
            default=False,
        )
        if not confirm:
            console.print("[yellow]Cancelled.[/yellow]")
            raise typer.Exit(code=1)

    try:
        result = _put("/api/settings/process-mode", {"mode": normalized})
    except Exception as exc:
        # httpx HTTPStatusError carries the response — surface server detail
        # when available so the user sees the validation error rather than
        # a generic "request failed".
        detail = ""
        try:
            import httpx as _httpx
            if isinstance(exc, _httpx.HTTPStatusError):
                detail = exc.response.text[:300]
        except Exception:
            pass
        console.print(
            f"[red]Failed to persist process mode: {exc}[/red]"
            + (f"\n[dim]{detail}[/dim]" if detail else "")
        )
        raise typer.Exit(code=1) from exc

    console.print(
        f"[green]Persisted[/green] [system].process_mode = "
        f"[cyan]{result.get('configured', normalized)}[/cyan]"
    )
    if result.get("restart_required"):
        console.print(
            f"[yellow]Restart required[/yellow] — current process is still "
            f"[cyan]{result.get('current')}[/cyan]. Run "
            f"[cyan]agntspace {result.get('configured', normalized)}[/cyan] "
            f"or restart the server to switch."
        )


@app.command()
def status() -> None:
    """Show server status and key metrics."""
    base = _get_base_url()
    if not _check_server(base):
        return
    health = _get("/api/health")
    vault = _get("/api/vault/status")
    costs = _get("/api/costs/budget")
    agents = _get("/api/orchestrator/agents")
    projects = _get("/api/projects")

    console.print(f"\n[bold green]AgntSpace[/bold green] v{health.get('version', '?')} — {base}")
    console.print(f"  Onboarded: {'Yes' if vault.get('onboarded') else '[yellow]No[/yellow]'}")
    console.print(f"  Agents: {len(agents)}  |  Projects: {len(projects)}  |  Tasks: {vault.get('task_count', 0)}  |  Goals: {vault.get('goal_count', 0)}")
    console.print(f"  Today's cost: ${costs.get('daily_cost', 0):.2f} / ${costs.get('daily_budget', 10):.2f}")
    console.print()


# Lock files a supervised AgntSpace process may hold on a vault.
# Priority-ordered: killing the multiplexed supervisor cascades to ALL
# THREE children (web + worker + scheduler), so try that first. Killing
# the singleton supervisor cascades to its one child. Adding a new
# supervisor mode in the future = one entry here + the corresponding
# signal-handling code in that mode's entry point.
#
# Each lock file is JSON with at least: `pid` (int), `heartbeat_at`
# (ISO 8601 timestamp). VaultProcessLock writes these every 10s while
# the process is alive — a heartbeat older than 30s means the lock
# holder is presumed dead (`STALE_THRESHOLD` mirrors process_lock.py).
_SUPERVISOR_LOCK_PRIORITY: tuple[str, ...] = (
    ".lock-supervisor-multiplexed",
    ".lock-supervisor",
)
_LOCK_STALE_THRESHOLD_SECONDS: float = 30.0  # arch:deterministic — supervisor-lock liveness window; mirrors process_lock.py STALE_THRESHOLD (not strategy)


def _resolve_supervisor_lock(vault_dir: Path) -> tuple[str, int, float] | None:
    """Return (lock_name, pid, heartbeat_age_seconds) for the freshest
    supervisor lock found in `vault_dir`, or None.

    Priority order: multiplexed supervisor first (highest leverage —
    cascades to 3 children), then singleton supervisor. Stale heartbeats
    (> _LOCK_STALE_THRESHOLD_SECONDS) are ignored — process is presumed
    dead, caller falls through to the netstat-based recovery path.

    Never raises. Missing files / malformed JSON / unparseable
    timestamps all return None for that lock and the next priority is
    tried.
    """
    from datetime import UTC, datetime

    for name in _SUPERVISOR_LOCK_PRIORITY:
        path = vault_dir / name
        try:
            raw = path.read_text(encoding="utf-8")
            data = json.loads(raw)
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            continue
        if not isinstance(data, dict):
            continue
        pid = data.get("pid")
        heartbeat_str = data.get("heartbeat_at", "")
        if not isinstance(pid, int) or pid <= 0:
            continue
        if not isinstance(heartbeat_str, str) or not heartbeat_str:
            continue
        try:
            hb = datetime.fromisoformat(heartbeat_str)
        except ValueError:
            continue
        # Defensive: treat naive timestamps as UTC (the writer always
        # uses UTC but be tolerant of legacy entries).
        if hb.tzinfo is None:
            hb = hb.replace(tzinfo=UTC)
        try:
            age = (datetime.now(UTC) - hb).total_seconds()
        except Exception:  # noqa: BLE001 — date math should not block stop
            continue
        if age > _LOCK_STALE_THRESHOLD_SECONDS:
            continue
        return (name, pid, age)
    return None


class _PidOnly:
    """The one attribute ``infra.process_tree`` reads from a process."""

    def __init__(self, pid: int) -> None:
        self.pid = pid

    def kill(self) -> None:
        import signal

        try:
            os.kill(self.pid, getattr(signal, "SIGKILL", signal.SIGTERM))
        except (ProcessLookupError, PermissionError, OSError):
            pass

    terminate = kill


def _pid_alive(pid: int) -> bool:
    from agntspace.infra.pids import pid_alive

    return bool(pid_alive(int(pid)))


def _descendant_pids(root: int) -> set[int]:
    """Every process whose parent chain leads to ``root``. Never raises.

    Windows keeps the parent id of a process whose parent died, so this
    also finds a supervisor's grandchildren (each multiplexer child is a
    launcher whose server is its own child).
    """
    import subprocess
    import sys

    parent_of: dict[int, int] = {}
    try:
        if sys.platform == "win32":
            out = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "Get-CimInstance Win32_Process | ForEach-Object { \"$($_.ProcessId) $($_.ParentProcessId)\" }"],
                capture_output=True, text=True, timeout=20, **_no_window(),
            ).stdout
        else:
            out = subprocess.run(
                ["ps", "-eo", "pid=,ppid="], capture_output=True, text=True, timeout=10,
            ).stdout
    except Exception:  # noqa: BLE001 — the count is informational
        return set()
    for line in out.splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
            parent_of[int(parts[0])] = int(parts[1])
    found: set[int] = set()
    frontier = {root}
    while frontier:
        nxt = {child for child, parent in parent_of.items() if parent in frontier and child not in found and child != root}
        found |= nxt
        frontier = nxt
    return found


def _no_window() -> dict:
    from agntspace.infra.process_flags import no_window_kwargs

    return no_window_kwargs()


def _kill_supervisor_and_children(
    pid: int,
    *,
    lock_name: str,
    vault_dir: Path,
    timeout_seconds: float = 10.0,
) -> bool:
    """Stop the supervisor PID + clean up orphaned children + locks.

    POSIX: send SIGTERM to the supervisor and poll for lock release.
    The supervisor's own signal handler cascades SIGTERM to children,
    which clean up their own lock files on exit. Returns True when the
    supervisor's lock file disappears before timeout.

    Windows: `os.kill(pid, signal.SIGTERM)` maps to TerminateProcess —
    a HARD kill that bypasses the supervisor's cascade. So we stop the
    supervisor's own process tree (``taskkill /T``) and wipe stale lock
    files. Other `agntspace` processes on the machine (another vault's
    stack) are left alone.

    Returns False if no termination signal could be delivered (PID
    already gone, permission denied, etc.). Never raises.
    """
    import signal
    import sys
    import time

    # PID-reuse defense: only kill if the cmdline still looks like
    # an agntspace process. Otherwise we'd hard-kill an unrelated
    # process that happened to inherit the PID after the real
    # supervisor exited uncleanly.
    survivors_before = _list_agntspace_processes()
    pids_alive = {entry["pid"] for entry in survivors_before}
    if pid not in pids_alive:
        # Lock file references a dead PID. Clean up the stale lock so
        # the next start-all isn't blocked on it.
        try:
            (vault_dir / lock_name).unlink()
        except (FileNotFoundError, OSError):
            pass
        return False

    console.print(f"  [dim]Stopping supervisor PID {pid} ([/][cyan]{lock_name}[/][dim])…[/]")
    lock_path = vault_dir / lock_name

    if sys.platform == "win32":
        # Windows SIGTERM = TerminateProcess: no cascade. Stop the
        # supervisor's OWN tree (``taskkill /T`` walks parent ids, so it
        # must run while the supervisor is still alive). Never sweep every
        # agntspace process on the machine: another vault's stack (a dev
        # server beside production, a second vault) runs the same command
        # lines and is not ours to stop (2026-11-18).
        from agntspace.infra.process_tree import kill_tree

        descendants = _descendant_pids(pid)
        kill_tree(_PidOnly(pid))
        time.sleep(0.5)
        if _pid_alive(pid):
            console.print(f"  [yellow]Could not stop PID {pid}.[/]")
            return False
        if descendants:
            console.print(f"  [dim]Stopped {len(descendants)} child process(es) of the supervisor.[/]")
        # Windows hard-kill doesn't run the supervisor's atexit cleanup,
        # so the supervisor's lock file (+ any per-kind locks held by
        # children that died) won't be removed. Wipe known supervisor
        # locks + the per-kind locks the multiplexer's children take.
        _cleanup_supervisor_locks(vault_dir)
        return True

    try:
        os.kill(pid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError, OSError) as e:
        console.print(f"  [yellow]Could not signal PID {pid}: {e}[/]")
        return False

    # POSIX: wait for cooperative cascade to release the lock.
    poll_interval = 0.25
    waited = 0.0
    while waited < timeout_seconds:
        if not lock_path.exists():
            return True
        time.sleep(poll_interval)
        waited += poll_interval
    # Timeout — supervisor didn't release the lock. Cleanup as best
    # effort; the user can re-run stop or use `agntspace ps` to
    # inspect what's still alive.
    _cleanup_supervisor_locks(vault_dir)
    return False


def _cleanup_supervisor_locks(vault_dir: Path) -> None:
    """Best-effort removal of known supervisor + per-kind lock files.

    Called after Windows hard-kill OR after a POSIX shutdown timeout.
    Never raises — missing files and permission errors are silently
    skipped (the next start-all's lock-acquire will report what's
    still wrong).

    Deliberately enumerates known lock names rather than globbing
    `.lock-*` so a future lock file (e.g. a feature-specific one) is
    not nuked here by accident.
    """
    known_locks = (
        ".lock-supervisor-multiplexed",
        ".lock-supervisor",
        ".lock-singleton",
        ".lock-web",
        ".lock-worker",
        ".lock-scheduler",
    )
    for name in known_locks:
        try:
            (vault_dir / name).unlink()
        except (FileNotFoundError, OSError):
            pass


@app.command()
def stop() -> None:
    """Stop the running AgntSpace server (singleton OR multiplexed).

    Tries supervised modes first by reading the vault's supervisor
    lock files: multiplexed supervisor (cascades to all 3 children),
    then singleton supervisor (cascades to its one child). Falls back
    to the legacy netstat path for direct `start --no-supervise`
    invocations (no supervisor lock to read).

    Stale supervisor locks (heartbeat > 30s) are treated as dead — we
    don't try to signal a presumed-dead PID, but we DO clean up the
    stale lock file so the next start-all isn't rejected for it.
    """
    import signal

    import httpx

    from agntspace.infra.config import get_settings
    settings = get_settings()

    # Declare intent BEFORE any kill. On Windows os.kill(SIGTERM) is
    # TerminateProcess — the victim runs no exit code and cannot record that
    # this was deliberate. This breadcrumb is the ONLY thing that lets the
    # next boot classify the death as `operator_restart` instead of
    # `unexplained`. Must precede the kill; a breadcrumb written after would
    # lose the race with a fast shutdown. `cli restart` and
    # scripts/restart-stack.ps1 both route through here.
    try:
        from agntspace.automation.supervisor_state import record_restart_intent
        record_restart_intent(
            settings.log_dir, reason="cli stop", source="cli",
        )
    except Exception:  # noqa: BLE001 — never block a stop on diagnostics
        pass

    # Priority 1: supervised modes (multiplexed first, then singleton).
    # Killing a supervisor cascades to its child(ren) via the
    # supervisor's own signal-handling code path.
    holder = _resolve_supervisor_lock(settings.vault_dir)
    if holder is not None:
        lock_name, pid, _age = holder
        if _kill_supervisor_and_children(
            pid, lock_name=lock_name, vault_dir=settings.vault_dir,
        ):
            console.print("[bold green]Stopped.[/]")
            return
        # Signal couldn't be delivered (stale PID, permission). Fall
        # through to the netstat path in case a different process is
        # actually listening on the configured port.

    # Priority 2: legacy netstat path for `--no-supervise` direct
    # singleton invocations + recovery when the lock file is missing.
    base = _get_base_url()
    try:
        httpx.get(f"{base}/api/health", timeout=2, verify=_http_verify())
    except Exception:  # noqa: BLE001 — health probe failure means "nothing to stop"
        console.print("[yellow]Server not running.[/]")
        return

    port = settings.port
    pid = _pid_holding_port(port)
    if pid is None:
        console.print(f"[yellow]Could not find server process listening on port {port}.[/]")
        return
    try:
        os.kill(pid, signal.SIGTERM)
        console.print("[bold green]Stopped.[/]")
    except (ProcessLookupError, PermissionError, OSError) as e:
        console.print(f"[red]Failed to stop PID {pid}: {e}[/]")


def _probe_health_for_postmortem(timeout: float = 2.0) -> bool | None:
    """Three-state /api/health probe for ``agntspace why-down``.

    Returns:
      * ``True``  — 2xx response: server is definitively running.
      * ``False`` — connection refused: nothing is listening on the port.
      * ``None``  — inconclusive: timeout or any other error. A timeout
        must NOT be read as "down" — the event loop can wedge for
        minutes during graph builds on large vaults (documented
        behavior) while the process is perfectly alive. The analyzer
        falls back to the lock-heartbeat check for ``None``/``False``.

    Probes 127.0.0.1 when the configured bind address is a wildcard
    (0.0.0.0 / ::) — wildcards aren't connectable. Never raises.
    """
    import httpx

    from agntspace.infra.config import get_settings

    try:
        s = get_settings()
        host = "127.0.0.1" if s.host in ("0.0.0.0", "::") else s.host
        resp = httpx.get(f"http://{host}:{s.port}/api/health", timeout=timeout)
        return bool(200 <= resp.status_code < 300)
    except httpx.ConnectError:
        return False
    except Exception:  # noqa: BLE001 — diagnostic probe must never raise
        return None


@app.command(name="why-down")
def why_down(
    json_output: bool = typer.Option(
        False, "--json", help="Print the analysis as JSON instead of human-readable",
    ),
) -> None:
    """Show why the server is down (or how it died last).

    Reads the supervisor.log + agntspace.log + crash.log + lock file
    and synthesizes a one-line verdict + structured details. The
    primary use is post-mortem after a death:

      $ agntspace why-down
      Server is down. Last recorded reason: memory_ceiling_exceeded:3501MB.

        Lock file:     pid=12345 started_at=2026-05-05T08:05:45 heartbeat=2812s ago [STALE]
        Last exit:     memory_ceiling_exceeded:3501MB (at 2026-05-05T08:37:48)
        Supervisor:    1 spawn(s), 0 clean exit(s), 0 crash(es), 0 crash-loop break(s)
        Native crash:  none recorded

        Recent launcher events (newest last):
          08:05:45  supervisor_start
          08:05:45  child_spawned
          08:37:48  child_signaled

    Pass --json to get the raw analysis dict for scripting.

    See ``infra/postmortem.py`` for the analyzer implementation.
    """
    import json as _json

    from agntspace.infra.config import get_settings
    from agntspace.infra.postmortem import analyze_post_mortem, format_human_report

    settings = get_settings()
    log_dir = settings.log_dir

    # Liveness signals (2026-06-10 fix — multiplexed false-positive):
    #  * ``vault_dir=`` lets the analyzer check EVERY known lock name
    #    (.lock-supervisor-multiplexed, per-kind children, legacy .lock)
    #    instead of only the legacy ``.lock`` that singleton mode wrote.
    #  * a live /api/health probe is the strongest "running" signal and
    #    beats any historic supervisor.log event.
    analysis = analyze_post_mortem(
        supervisor_log=log_dir / "supervisor.log",
        agntspace_log=log_dir / "agntspace.log",
        crash_log=log_dir / "crash.log",
        vault_dir=settings.vault_dir,
        health_ok=_probe_health_for_postmortem(),
    )

    if json_output:
        # Plain stdout, not Rich-formatted — for scripts that pipe.
        # Sanitize datetimes / Path objects via default=str.
        print(_json.dumps(analysis, default=str, indent=2))
        return

    report = format_human_report(analysis)
    console.print(report)


def _list_agntspace_processes(*, exclude_self: bool = True) -> list[dict]:
    """Return one dict per running agntspace python process.

    Cross-platform implementation — Windows uses PowerShell's CIM
    interface (wmic is deprecated); POSIX uses ``ps -eo pid,lstart,command``.
    NEVER raises — returns an empty list when the platform tools are
    unavailable. NEVER kills anything; this is a pure diagnostic.

    Each dict has: ``pid: int``, ``started: str``, ``cmdline: str``.
    Filtered to processes whose command line contains either
    ``agntspace.cli`` or ``agntspace`` (the module form when running
    via ``python -m agntspace ...``).

    ``exclude_self`` (default True) filters out our own process so
    the ``ps`` command doesn't list itself as a stale entry.
    """
    import json
    import os
    import subprocess
    import sys

    self_pid = os.getpid() if exclude_self else None
    rows: list[dict] = []
    try:
        if sys.platform == "win32":
            # PowerShell ConvertTo-Json gives us structured output we can
            # parse without playing tab-stop games. -NoProfile keeps it
            # fast even on machines with heavy PS profiles.
            ps_cmd = (
                "Get-CimInstance Win32_Process -Filter \"Name='python.exe' OR Name='pythonw.exe'\" | "
                "Select-Object ProcessId, CommandLine, CreationDate | "
                "ConvertTo-Json -Compress"
            )
            out = subprocess.check_output(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_cmd],
                text=True, stderr=subprocess.DEVNULL, timeout=10,
            )
            if not out.strip():
                return []
            data = json.loads(out)
            # Single result is a dict, multiple is a list — normalize.
            entries = data if isinstance(data, list) else [data]
            for entry in entries:
                cmdline = entry.get("CommandLine") or ""
                if "agntspace" not in cmdline:
                    continue
                pid_val = entry.get("ProcessId")
                if pid_val is not None and self_pid is not None and int(pid_val) == self_pid:
                    continue
                created = entry.get("CreationDate") or ""
                # CIM CreationDate looks like "/Date(1714112883000)/"
                started = ""
                if isinstance(created, str) and "/Date(" in created:
                    try:
                        ts_ms = int(created.split("(")[1].split(")")[0].split("+")[0].rstrip("-"))
                        # Epoch → the user's configured local zone, the same
                        # clock the ghost rows below are rendered in. Naive
                        # fromtimestamp() would pin this column to OS-local
                        # while ghosts printed UTC: one table, two time bases.
                        from datetime import UTC as _UTC_ps
                        from datetime import datetime as _dt

                        from agntspace.infra.timezone import format_local as _fmt_ps
                        started = _fmt_ps(
                            _dt.fromtimestamp(ts_ms / 1000, tz=_UTC_ps),
                            "%Y-%m-%d %H:%M:%S",
                        )
                    except Exception:
                        started = ""
                if pid_val is not None:
                    rows.append({"pid": int(pid_val), "started": started, "cmdline": cmdline})
        else:
            # POSIX — ps with lstart is consistent across mac+linux
            out = subprocess.check_output(
                ["ps", "-eo", "pid,lstart,command"],
                text=True, stderr=subprocess.DEVNULL, timeout=10,
            )
            for line in out.splitlines()[1:]:  # skip header
                if "agntspace" not in line:
                    continue
                # Format: PID Mon DD HH:MM:SS YYYY COMMAND...
                parts = line.strip().split(None, 6)
                if len(parts) < 7:
                    continue
                try:
                    pid_val = int(parts[0])
                except ValueError:
                    continue
                if self_pid is not None and pid_val == self_pid:
                    continue
                started = " ".join(parts[1:6])
                cmdline = parts[6]
                rows.append({"pid": pid_val, "started": started, "cmdline": cmdline})
    except Exception:
        # Diagnostic command must never raise — return what we have.
        pass
    return rows


def _fmt_registry_started(raw: str | None) -> str:
    """Render a ProcessRegistry ``started_at`` for the Started column.

    The registry stores ISO-8601 UTC (``process_lock._process_creation_time``).
    Printing it raw put UTC in the same column where the OS-scan rows print
    local wall clock — one table, two time bases. Never raises: an unparseable
    value falls back to the raw string.
    """
    if not raw:
        return "—"
    try:
        from datetime import datetime as _dt_reg

        from agntspace.infra.timezone import format_local as _fmt_reg
        return _fmt_reg(_dt_reg.fromisoformat(raw), "%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError):
        return raw


def _pid_holding_port(port: int) -> int | None:
    """Return the PID listening on ``port``, or None. Never raises."""
    import subprocess
    import sys

    try:
        if sys.platform == "win32":
            out = subprocess.check_output(
                ["netstat", "-ano"], text=True, stderr=subprocess.DEVNULL, timeout=5,
            )
            for line in out.splitlines():
                if f":{port}" in line and "LISTENING" in line:
                    try:
                        return int(line.strip().split()[-1])
                    except ValueError:
                        continue
        else:
            out = subprocess.check_output(
                ["lsof", "-ti", f"tcp:{port}", "-sTCP:LISTEN"],
                text=True, stderr=subprocess.DEVNULL, timeout=5,
            ).strip()
            if out:
                try:
                    return int(out.splitlines()[0])
                except ValueError:
                    return None
    except Exception:
        return None
    return None


@app.command(name="ps")
def ps_cmd() -> None:
    """List running AgntSpace processes (diagnostic — never kills).

    Shows every python process whose command line references AgntSpace,
    plus which one (if any) is bound to the configured server port.
    Use this to spot orphan processes left over from crashes,
    interrupted upgrades, or `taskkill` that didn't clean up the whole
    process tree. The fix is always manual: ``taskkill /F /PID <id>``
    on Windows or ``kill <id>`` on POSIX.

    Why no auto-kill: the launcher used to do that and produced 48+
    self-inflicted Python deaths in one afternoon. See the docstring
    on ``_try_reclaim_port`` for the post-mortem.

    The table also surfaces ProcessRegistry rows from
    ``<vault>/agntspace/automation.db`` so a process registered there
    but missing from the OS scan (typically: a stale row from an
    abrupt previous death) shows up too. Same the other direction:
    OS-scanned python processes that aren't in the registry are
    flagged ``untracked`` so an external Python with ``agntspace`` in
    its cmdline is distinguishable from one of our own.
    """
    from agntspace.infra.config import get_settings

    settings = get_settings()
    port = settings.port
    procs = _list_agntspace_processes()
    bound_pid = _pid_holding_port(port)
    registry_records = _read_process_registry(settings)

    # Build a lookup by pid from the registry so we can annotate the
    # OS-scan rows + surface registry-only entries (stale rows from
    # abrupt deaths).
    registry_by_pid: dict[int, dict] = {r["pid"]: r for r in registry_records}
    os_pids: set[int] = {p["pid"] for p in procs}

    # Registry-only entries (pid not in OS scan) — ghosts.
    ghost_rows = [r for r in registry_records if r["pid"] not in os_pids]

    if not procs and not ghost_rows:
        console.print("[dim]No AgntSpace processes found.[/]")
        return

    table = Table(title=f"AgntSpace processes (port {port})", show_lines=False)
    table.add_column("PID", justify="right", style="cyan")
    table.add_column("Started", style="dim")
    table.add_column("Status", justify="center")
    table.add_column("Kind", style="dim")
    table.add_column("Heartbeat", style="dim")
    table.add_column("Command", style="white")

    # Sort: port-bound first, then by PID
    procs_sorted = sorted(procs, key=lambda p: (p["pid"] != bound_pid, p["pid"]))

    for proc in procs_sorted:
        on_port = proc["pid"] == bound_pid
        reg = registry_by_pid.get(proc["pid"])
        if on_port:
            marker = "[bold green]LIVE[/]"
        elif reg is not None:
            if reg["alive"]:
                marker = "[green]registered[/]"
            else:
                marker = "[yellow]stale-reg[/]"
        else:
            marker = "[yellow]untracked[/]"
        kind = (reg["kind"] if reg else "—")
        if reg is not None:
            age = reg["heartbeat_age_seconds"]
            if age == float("inf"):
                hb = "—"
            else:
                hb = f"{age:.0f}s"
        else:
            hb = "—"
        # Truncate cmdline so the table stays readable
        cmd = proc["cmdline"]
        if len(cmd) > 60:
            cmd = cmd[:57] + "..."
        table.add_row(
            str(proc["pid"]),
            proc["started"] or "—",
            marker,
            kind,
            hb,
            cmd,
        )

    # Ghost rows (in registry but no live OS process)
    for ghost in ghost_rows:
        age = ghost["heartbeat_age_seconds"]
        if age == float("inf"):
            hb = "—"
        else:
            hb = f"{age:.0f}s"
        marker = "[red]ghost[/]" if not ghost["alive"] else "[yellow]reg-only[/]"
        # No cmdline available for ghosts
        table.add_row(
            str(ghost["pid"]),
            _fmt_registry_started(ghost.get("started_at")),
            marker,
            ghost["kind"],
            hb,
            f"[dim](registered as {ghost['kind']}; no OS process)[/]",
        )

    console.print(table)

    stale_count = sum(1 for p in procs if p["pid"] != bound_pid)
    ghost_count = len(ghost_rows)
    if stale_count > 0 or ghost_count > 0:
        if stale_count > 0:
            console.print(
                f"\n  [yellow]{stale_count} stale process(es) detected[/] — "
                "not bound to the configured port. They may be orphans from\n"
                "  a previous run that didn't clean up. Kill manually if needed:\n"
                "  [bold]taskkill /F /PID <id>[/] (Windows)  |  [bold]kill <id>[/] (POSIX)\n"
            )
            console.print(
                "  [dim]The launcher deliberately doesn't auto-kill — it has been\n"
                "  too dangerous in the past (see cli.py:_try_reclaim_port docstring).[/]"
            )
        if ghost_count > 0:
            console.print(
                f"\n  [yellow]{ghost_count} registry-only entry(s) detected[/] — "
                "rows in process_registry whose PID is no longer running.\n"
                "  These are typically stale rows from abrupt deaths; the next\n"
                "  AgntSpace boot's [bold]sweep_dead[/] purges them automatically."
            )


def _read_process_registry(settings) -> list[dict]:
    """Read every row from process_registry on automation.db.

    Returns a list of plain dicts: pid, kind, started_at, heartbeat_age_seconds,
    alive. Empty list if the DB doesn't exist (e.g. setup mode), if the table
    doesn't exist (pre-Phase-0 vault), or any read error. Best-effort —
    the registry is a discovery surface, not a correctness one.
    """
    automation_path = getattr(settings, "automation_db_path", None)
    if automation_path is None:
        return []
    if not Path(automation_path).exists():
        return []

    async def _do_read() -> list[dict]:
        try:
            from agntspace.infra import process_registry as _pr
            from agntspace.infra.automation_db import get_automation_db
        except Exception:
            return []
        try:
            db = await get_automation_db(Path(automation_path))
        except Exception:
            return []
        try:
            try:
                # Schema may not exist yet on a vault that has never run
                # post-Phase-0. Probe via a cheap SELECT first; if the
                # table is missing, list_all returns [] via its catch.
                records = await _pr.list_all(db)
            except Exception:
                records = []
            return [
                {
                    "pid": r.pid,
                    "kind": r.kind,
                    "started_at": r.started_at,
                    "heartbeat_at": r.heartbeat_at,
                    "heartbeat_age_seconds": r.heartbeat_age_seconds,
                    "alive": r.alive,
                    "process_id": r.process_id,
                    "metadata": r.metadata,
                }
                for r in records
            ]
        finally:
            try:
                await db.close()
            except Exception:
                pass

    try:
        import asyncio as _aio_ps
        return _aio_ps.run(_do_read())
    except Exception:
        return []


# ═══════════════════════════════════════════
# CHAT
# ═══════════════════════════════════════════


@app.command()
def chat(
    message: str | None = typer.Argument(None, help="Single message (non-interactive)"),
    module: str = typer.Option("", "--module", help="Module context, for example finance"),
    project: str = typer.Option("", "--project", help="Selected project in the module"),
    agent: str = typer.Option("", "--agent", "--bot", "-a", "-b",
                              help="Answer as this agent (key from `agntspace agents list`); "
                                   "--bot is kept as an alias; "
                                   "a leading '@Name' in the message does the same"),
) -> None:
    """Chat with the main agent (or one of your agents). Interactive if no message given."""
    import httpx
    context = {"module_context": {"module": module, "path": f"/{module}",
               "selection": {"project": project} if project else {}}} if module else {}
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)

    if message:
        payload: dict = {"message": message, **context}
        if agent.strip():
            payload["agent_key"] = agent.strip()
        try:
            data = _post("/api/chat", payload, timeout=180)
        except httpx.HTTPStatusError as exc:
            detail: object = None
            try:
                detail = exc.response.json().get("detail")
            except ValueError:
                detail = None
            if isinstance(detail, dict) and detail.get("reason") == "unknown_agent":
                console.print(f"[red]No agent with key '{_console_safe(str(detail.get('agent_key')))}' - "
                              "see: agntspace agents list[/red]")
            else:
                console.print(f"[red]{_console_safe(str(detail or exc))}[/red]")
            raise typer.Exit(1) from exc
        who = _console_safe(data.get("agent_name") or (agent.strip() if agent.strip() else "Agent"))
        console.print(f"\n[bold green]{who}:[/bold green] {_console_safe(data.get('message', ''))}\n")
        return

    async def _loop() -> None:
        async with httpx.AsyncClient(base_url=base, timeout=120) as client:
            conv_id: str | None = None
            console.print("[dim]Interactive chat. Type 'exit' to quit.[/dim]\n")
            while True:
                try:
                    user_input = console.input("[bold cyan]You:[/bold cyan] ")
                except (EOFError, KeyboardInterrupt):
                    break
                if user_input.strip().lower() in ("exit", "quit", "/quit"):
                    break
                if not user_input.strip():
                    continue
                try:
                    resp = await client.post("/api/chat", json={"message": user_input, "conversation_id": conv_id,
                                                             "agent_key": agent or None, **context})
                    resp.raise_for_status()
                    data = resp.json()
                    conv_id = data["conversation_id"]
                    console.print(f"\n[bold green]Agent:[/bold green] {data['message']}\n")
                except httpx.HTTPError as e:
                    console.print(f"[red]Error: {e}[/red]")
    asyncio.run(_loop())


# ═══════════════════════════════════════════
# FILE INBOXES
# ═══════════════════════════════════════════


def _review_inbox_undo(client, endpoint: str, version: str) -> None:
    """Review one receipt and keep both its token and the approval proof out of shell history."""
    response = client.get(endpoint, params={"channel": "all", "limit": 1})
    response.raise_for_status()
    queue = response.json()
    safety = queue["safety"]
    if queue["mode"] != "preview" or safety["status"] != "review" or safety["version"] != version:
        raise ValueError
    rows = [r for r in safety["receipts"] if r["state"] == "filed"]
    if not rows:
        raise typer.BadParameter("No filed receipts are available for review.")
    for i, row in enumerate(rows, 1):
        if row["channel"] not in ("personal", "archer", "library", "downloads") or not all(
            isinstance(row[k], str) and row[k] and row[k].isprintable() for k in ("name", "destination")
        ):
            raise ValueError
        typer.echo(f"{i}. {row['name']} in {row['destination']}")
    choice = typer.prompt("Receipt number (0 cancels)", type=int, default=0)
    if choice == 0:
        typer.echo("Review cancelled.")
        return
    if not 1 <= choice <= len(rows):
        raise typer.BadParameter("Choose a listed receipt number.")
    row = rows[choice - 1]
    if not re.fullmatch("[a-f0-9]{64}", row["token"]):
        raise ValueError

    def request(action: str, **fields: Any) -> dict:
        response = client.put(
            endpoint + "/setup",
            json={"action": action, "version": version, "token": row["token"], **fields},
            headers={"X-AgntSpace-Inboxes": "local"},
        )
        response.raise_for_status()
        data = response.json()
        if data["mode"] != "preview" or data["version"] != version:
            raise ValueError
        return data

    review = request("review_undo")["undo_review"]
    if (
        any(review[k] != row[k] for k in ("name", "channel", "destination"))
        or type(review["size"]) is not int or review["size"] < 0
        or not re.fullmatch("[a-f0-9]{64}", review["sha256"])
        or not re.fullmatch("[a-f0-9]{64}", review["proof"])
        or not re.fullmatch("[0-9]+", review["issued_ns"])
        or review["valid_seconds"] != 300
    ):
        raise ValueError
    origin = row["channel"].title() + ("" if row["channel"] == "downloads" else " / !Inbox")
    typer.echo(f"Return {row['name']} from {row['destination']} -> {origin}")
    typer.echo("The system change time differs. Its cause is unknown.")
    typer.echo(f"File ID, modified time, size ({review['size']} bytes) and SHA-256 match.")
    typer.echo(review["sha256"])
    typer.echo("This review lasts five minutes. The scheduler checks the file again before moving it.")
    if not typer.confirm("Queue this reversal?", default=False):
        typer.echo("Review cancelled.")
        return
    request("approve_undo", review={k: review[k] for k in ("proof", "issued_ns")})
    typer.echo("Reversal queued. If still pending after five minutes, cancel it and review again.")


@app.command("file-inboxes")
def file_inboxes_cli(
    channel: str = typer.Option("all", "--channel"),
    view: str = typer.Option("all", "--view", help="all, review or matched"),
    offset: int = typer.Option(0, "--offset", min=0),
    setup: bool = typer.Option(False, "--setup", help="Show local folders, rules and version"),
    action: str = typer.Option("", "--action", help="save, enable, pause, disconnect or review_undo"),
    version: str = typer.Option("", "--version", help="Version from --setup"),
    rules: Path | None = typer.Option(None, "--rules", help="JSON rules map for save"),
) -> None:
    """Review file queues or manage the saved preview on this computer."""
    from urllib.parse import urlsplit

    node = urlsplit(_get_base_url())
    if node.hostname not in ("localhost", "127.0.0.1", "::1") or node.username is not None:
        raise typer.BadParameter("Select the local device before reviewing file inboxes.")
    endpoint = "/api/file-inboxes"
    if action:
        if not version or (action == "save") != bool(rules):
            raise typer.BadParameter("Use --version and supply --rules only for save.")
        if action == "approve_undo":
            raise typer.BadParameter("Start with --action review_undo and confirm the selected receipt.")
        if action == "review_undo":
            import httpx

            if node.scheme not in ("http", "https") or node.path or node.query or node.fragment:
                raise typer.BadParameter("Select the local device before reviewing file inboxes.")
            # Pin the loopback origin for the entire prompt, including approval.
            try:
                with httpx.Client(
                    base_url=node.geturl(), trust_env=False, follow_redirects=False,
                    verify=_http_verify(), timeout=60,
                ) as client:
                    return _review_inbox_undo(client, endpoint, version)
            except (httpx.HTTPError, ValueError, TypeError, KeyError) as exc:
                typer.echo("Could not verify the review. Check the current local receipt before retrying.", err=True)
                raise typer.Exit(1) from exc
        body: dict[str, Any] = {"action": action, "version": version}
        if rules:
            body["rules"] = json.loads(rules.read_text(encoding="utf-8-sig"))
        data = _put(endpoint + "/setup", body, headers={"X-AgntSpace-Inboxes": "local"})
    elif setup:
        data = _get(endpoint + "/setup")
    else:
        data = _get(endpoint, {"channel": channel, "view": view, "offset": offset})
    typer.echo(json.dumps(data, ensure_ascii=False, indent=2))


# ═══════════════════════════════════════════
# TASKS
# ═══════════════════════════════════════════


@app.command()
def tasks(
    status_filter: str | None = typer.Option(None, "--status", "-s", help="Filter by status"),
) -> None:
    """List tasks."""
    base = _get_base_url()
    if not _check_server(base):
        return
    params = {"status": status_filter} if status_filter else {}
    data = _get("/api/tasks", params)
    if not data:
        console.print("[dim]No tasks.[/dim]")
        return
    table = Table(title="Tasks")
    table.add_column("Title")
    table.add_column("Status")
    table.add_column("Priority")
    table.add_column("Due")
    table.add_column("Repeats")
    table.add_column("Mode")
    table.add_column("Domain")
    for t in data:
        table.add_row(
            t["title"], t["status"], t.get("priority", "normal"),
            # The server names the repeat (Rule 8: the CLI reads the API, it
            # does not import the task service).
            t.get("due", ""), t.get("repeats", ""),
            t["mode"], t.get("domain", ""),
        )
    console.print(table)


@app.command()
def decisions(
    actor: str | None = typer.Option(None, "--actor", help="Only this actor (e.g. main, librarian)"),
    action_type: str | None = typer.Option(None, "--action-type", help="Only this action type (e.g. skill_invoke)"),
    correlation_id: str | None = typer.Option(None, "--correlation-id", "-c", help="One causal chain"),
    result_status: str | None = typer.Option(
        None,
        "--result-status",
        "-r",
        help="Outcome: ok | failed | zero_effect | blocked | partial | pending",
    ),
    limit: int = typer.Option(20, "--limit", "-n", help="Rows to show"),
    offset: int = typer.Option(0, "--offset", help="Skip this many rows"),
) -> None:
    """The agent's decision log, newest first (Rule 8 parity for /decisions).

    `--result-status zero_effect` lists every action that ran without error
    and produced nothing - the "claimed success, did nothing" check."""
    from rich.markup import escape

    base = _get_base_url()
    if not _check_server(base):
        return
    params: dict = {
        key: value
        for key, value in {
            "actor": actor,
            "action_type": action_type,
            "correlation_id": correlation_id,
            "result_status": result_status,
        }.items()
        if value
    }
    params.update({"limit": max(1, limit), "offset": max(0, offset)})
    data = _get("/api/decisions", params)
    rows = data.get("items", []) if isinstance(data, dict) else []
    total = data.get("total", len(rows)) if isinstance(data, dict) else len(rows)
    if not rows:
        console.print("[dim]No decisions match.[/dim]")
        return
    # Rule 20: a page is not a total.
    title = f"Decisions (showing {len(rows)} of {total})" if len(rows) < total else f"Decisions ({total})"
    table = Table(title=title)
    for column in ("When", "Actor", "Action", "Target", "Outcome", "Correlation"):
        table.add_column(column)
    for d in rows:
        table.add_row(
            escape(str(d.get("timestamp", ""))[:19]),
            escape(str(d.get("actor", ""))),
            escape(str(d.get("action_type", ""))),
            escape(str(d.get("action_target", ""))[:40]),
            escape(str(d.get("result_status", "") or "-")),
            escape(str(d.get("correlation_id", ""))),
        )
    console.print(table)


@app.command()
def contacts(
    query: str | None = typer.Argument(None, help="Name, email, phone, or company fragment to search for. Omit to list all contacts."),
    category: str | None = typer.Option(None, "--category", help="Only cards filed under this category (e.g. family, work)."),
    others: bool = typer.Option(False, "--others", help="List people the knowledge graph knows who have NO contact card yet."),
) -> None:
    """List or search the contact cards in the contacts collection (Rule 8
    parity for the people-manager surface — same REST the UI uses)."""
    base = _get_base_url()
    if not _check_server(base):
        return
    if others:
        try:
            data = _get("/api/people/others", {"limit": 200})
        except Exception:
            console.print("[dim]Could not read the people list — is the server fully booted?[/dim]")
            return
        rows = data.get("items", []) if isinstance(data, dict) else []
        total = data.get("total", len(rows)) if isinstance(data, dict) else len(rows)
        if not rows:
            console.print("[dim]No uncarded people — everyone the graph knows is already in your contacts.[/dim]")
            return
        shown = len(rows)
        suffix = f" (showing {shown} of {total})" if shown < total else f" ({total})"
        table = Table(title=f"Other people{suffix}")
        table.add_column("Name")
        table.add_column("Mentions", justify="right")
        table.add_column("Facts", justify="right")
        for r in rows:
            table.add_row(str(r.get("name", "")), str(r.get("mentions", 0)), str(r.get("triples", 0)))
        console.print(table)
        console.print("[dim]Add one with the /contacts page, or via chat (\"save <name> to my contacts\").[/dim]")
        return
    try:
        data = _get("/api/collections/contacts/items", {"limit": 200})
    except Exception:
        console.print("[dim]No contacts collection yet — no cards have been saved.[/dim]")
        console.print("Add one via chat (\"save Anna's number ...\") or the /contacts page in the UI.")
        return
    items = data.get("items", []) if isinstance(data, dict) else []
    total = data.get("total", len(items)) if isinstance(data, dict) else len(items)
    if category:
        c = category.strip().lower()
        items = [
            it for it in items
            if str((it.get("values") or {}).get("category") or "").lower() == c
        ]
    if query:
        q = query.strip().lower()
        items = [
            it for it in items
            if q in " ".join(
                [str(it.get("title") or "")]
                + [str(v) for v in (it.get("values") or {}).values()]
            ).lower()
        ]
    if not items:
        console.print(f"[dim]No matching contacts (of {total} cards).[/dim]")
        return
    shown = len(items)
    suffix = f" (showing {shown} of {total})" if shown < total else f" ({total})"
    table = Table(title=f"Contacts{suffix}")
    table.add_column("Name")
    table.add_column("Category")
    table.add_column("Email")
    table.add_column("Phone")
    table.add_column("Company")
    table.add_column("Birthday")
    for it in items:
        v = it.get("values") or {}
        table.add_row(
            it.get("title", ""), str(v.get("category", "")), str(v.get("email", "")),
            str(v.get("phone", "")), str(v.get("company", "")), str(v.get("birthday", "")),
        )
    console.print(table)


@app.command()
def delegate(
    description: str = typer.Argument(..., help="Task description"),
    mode: str = typer.Option("jdi", help="Mode: jdi, review, recommend, watch"),
    due: str = typer.Option("", "--due", help="Due date YYYY-MM-DD"),
    priority: str = typer.Option("normal", "--priority", "-p", help="low, normal, high, urgent"),
    repeat: str = typer.Option(
        "", "--repeat",
        help="daily, weekdays, weekly, monthly, yearly, or an RRULE",
    ),
) -> None:
    """Delegate a task to the agent."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _post("/api/tasks", {
        "title": description[:80], "brief": description, "mode": mode,
        "due": due, "priority": priority, "recurrence": repeat,
    })
    console.print(f"[green]Delegated:[/green] {data.get('path', '?')}")


@app.command()
def task_assign(
    slug: str = typer.Argument(..., help="Task slug (see 'agntspace tasks')"),
    agent: str = typer.Argument(..., help="Agent key that takes the task over (see 'agntspace bots')"),
    reason: str = typer.Option("", "--reason", "-r", help="Why it moves (goes into the task's progress log)"),
    project: str | None = typer.Option(None, "--project", help="The task's CURRENT project, when two projects share the slug"),
) -> None:
    """Hand a task to another agent (bots B5): assigned_agent moves, the log says why."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        data = _put(f"/api/tasks/{slug}/agent" + (f"?project={project}" if project else ""), {"agent_key": agent, "reason": reason})
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not handed over:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    console.print(f"[green]Handed over[/green] {data.get('slug')}: {data.get('previous_agent') or 'nobody'} -> {data.get('assigned_agent')} ({_console_safe(str(data.get('name') or ''))})")


@app.command("thread-participants")
def thread_participants_cli(
    conversation_id: str = typer.Argument(..., help="Conversation id"),
    add: list[str] = typer.Option(None, "--add", help="Agent key to bring into the thread (repeatable)"),
    remove: list[str] = typer.Option(None, "--remove", help="Agent key to take out of the thread (repeatable)"),
) -> None:
    """A group thread's participants (bots B5): list, or add / remove agents."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        for key in add or []:
            _post(f"/api/conversations/{conversation_id}/participants/{key}", {})
        for key in remove or []:
            _delete(f"/api/conversations/{conversation_id}/participants/{key}")
        data = _get(f"/api/conversations/{conversation_id}/participants")
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Refused:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    rows = data.get("participants") or []
    bound = data.get("agent_key") or ""
    if not rows:
        console.print("No participants (an ordinary thread). Bring one in with --add KEY or an @mention.")
        return
    console.print(f"Participants ({data.get('total', len(rows))}):")
    for p in rows:
        mark = "  (default responder)" if p.get("key") == bound else ""
        state = "" if p.get("active") else "  [inactive]"
        console.print(f"  - {p.get('key')}  {_console_safe(str(p.get('name') or ''))}{mark}{state}")


@app.command("thread-compact")
def thread_compact_cli(
    conversation_id: str = typer.Argument(..., help="Conversation id"),
    now: bool = typer.Option(False, "--now", help="Summarise the older messages now (like /compact in the chat)"),
    keep: str = typer.Option(None, "--keep", help="What every summary of this conversation must keep (saved)"),
    clear_keep: bool = typer.Option(False, "--clear-keep", help="Clear what summaries keep"),
    show: bool = typer.Option(False, "--show", help="Print the whole summary"),
) -> None:
    """A conversation's summary of its older messages (ARMS Phase 5): show it,
    set what summaries keep, or compact now."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        if clear_keep or (keep is not None and not now):
            _patch(f"/api/conversations/{conversation_id}/compaction-keep", {"keep": "" if clear_keep else keep})
            console.print("Cleared what summaries keep." if clear_keep else f"Summaries keep: {_console_safe(keep)}")
        if now:
            res = _post(f"/api/conversations/{conversation_id}/compact", {"keep": keep or ""}, timeout=180)
            result = res.get("result") or {}
            if result.get("compacted"):
                console.print(f"Summarised {result.get('covered_now', 0)} older messages; the last {result.get('recent', 0)} stay as they are.")
            else:
                console.print("Nothing to compact yet: the conversation is short.")
        data = _get(f"/api/conversations/{conversation_id}/compaction")
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Refused:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    comp = data.get("compaction")
    keep_now = data.get("keep") or ""
    console.print(f"Keeps: {_console_safe(keep_now)}" if keep_now else "Keeps: nothing set")
    if not comp:
        console.print("No summary yet: the agent sees the conversation's recent messages as they are.")
        return
    state = "STALE (covered messages changed; not given to the agent)" if comp.get("stale") else "in use"
    console.print(
        f"Summary of {comp.get('message_count', 0)} messages up to {str(comp.get('upto_created_at') or '')[:16]} "
        f"({comp.get('source')}, {state})"
    )
    text = str(comp.get("summary") or "")
    if show or len(text) <= 600:
        console.print(_console_safe(text), markup=False, highlight=False)
    else:
        console.print(_console_safe(text[:600]) + " ... (--show for all)", markup=False, highlight=False)


@app.command()
def task_update(
    slug: str = typer.Argument(..., help="Task slug (see 'agntspace tasks')"),
    title: str | None = typer.Option(None, "--title", help="Rename the task"),
    due: str | None = typer.Option(None, "--due", help="Due date YYYY-MM-DD ('' clears)"),
    priority: str | None = typer.Option(None, "--priority", "-p", help="low, normal, high, urgent"),
    mode: str | None = typer.Option(None, "--mode", help="jdi, review, recommend, watch"),
    domain: str | None = typer.Option(None, "--domain", help="Trust-domain label"),
    status: str | None = typer.Option(None, "--status", "-s", help="delegated, in_progress, blocked, review, done, cancelled"),
    repeat: str | None = typer.Option(
        None, "--repeat",
        help="daily, weekdays, weekly, monthly, yearly, an RRULE, or '' to stop",
    ),
    note: str | None = typer.Option(None, "--note", help="Append a progress note"),
    project: str | None = typer.Option(None, "--project", help="Task's project slug"),
    before: str | None = typer.Option(None, "--before", help="Place before this task slug in --status column"),
    before_project: str | None = typer.Option(None, "--before-project", help="Anchor's project (defaults to --project)"),
    last: bool = typer.Option(False, "--last", help="Place at end of --status column"),
) -> None:
    """Update a task: rename, due date, priority, mode, domain, repeat, status, or note."""
    from urllib.parse import quote, urlencode

    if before and last:
        raise typer.BadParameter("Use either --before or --last")
    if (before or last) and (not status or not project):
        raise typer.BadParameter("Board ordering requires --status and --project")
    if before_project and not before:
        raise typer.BadParameter("--before-project requires --before")
    query = "?" + urlencode({"project": project}) if project else ""

    def path(suffix: str = "") -> str:
        return f"/api/tasks/{quote(slug, safe='')}{suffix}{query}"

    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    did_anything = False
    if title:
        data = _post(path("/rename"), {"title": title})
        slug = data.get("slug", slug)
        console.print(f"[green]Renamed[/green] -> {slug}")
        did_anything = True
    fields = {
        k: v
        for k, v in (
            ("due", due), ("priority", priority), ("mode", mode),
            ("domain", domain), ("recurrence", repeat),
        )
        if v is not None
    }
    if fields:
        _put(path(), fields)
        console.print(f"[green]Updated:[/green] {', '.join(sorted(fields))}")
        did_anything = True
    if status:
        payload: dict = {"status": status}
        if before or last:
            payload["before"] = {"slug": before, "project": before_project or project} if before else None
        data = _patch(path("/status"), payload)
        body = data if isinstance(data, dict) else {}
        if body.get("recurred"):
            console.print(f"[green]Completed.[/green] Next due {body.get('due')}.")
        else:
            console.print(f"[green]Status:[/green] {body.get('status', status)}")
        did_anything = True
    if note:
        _post(path("/progress"), {"note": note})
        console.print("[green]Progress note added.[/green]")
        did_anything = True
    if not did_anything:
        console.print("[yellow]Nothing to do — pass --title/--due/--priority/--mode/--domain/--repeat/--status/--note.[/yellow]")


def _fmt_focus_minutes(seconds: int) -> str:
    minutes = int(seconds or 0) // 60
    hours, mins = divmod(minutes, 60)
    return f"{hours}h {mins:02d}m" if hours else f"{mins}m"


def _fmt_session_started(raw: str | None) -> str:
    """Render a focus session's ``started_at`` in the user's local zone.

    The API returns ``datetime.now(UTC).isoformat()``. Slicing ``[:16]`` off
    that dropped the ``+00:00`` and printed UTC as if it were local — wrong
    hour, and wrong date either side of midnight. Never raises.
    """
    if not raw:
        return "—"
    try:
        from datetime import datetime as _dt_s

        from agntspace.infra.timezone import format_local as _fmt_s
        return _fmt_s(_dt_s.fromisoformat(raw), "%Y-%m-%d %H:%M")
    except (ValueError, TypeError):
        return raw[:16].replace("T", " ")


@app.command()
def focus(
    start: int | None = typer.Option(None, "--start", help="Start a session of N minutes"),
    task: str = typer.Option("", "--task", help="Attach the session to a task slug"),
    project: str | None = typer.Option(None, "--project", help="Project owning the task; also filters history"),
    stop: bool = typer.Option(False, "--stop", help="Complete the active session"),
    discard: bool = typer.Option(False, "--discard", help="Abandon the active session (not counted)"),
    pause: bool = typer.Option(False, "--pause", help="Pause the active session"),
    resume: bool = typer.Option(False, "--resume", help="Resume the paused session"),
    history: bool = typer.Option(False, "--history", help="Show recent sessions"),
    goal: int | None = typer.Option(None, "--goal", help="Set the daily focus goal (minutes)"),
) -> None:
    """Focus sessions: start/pause/stop the timer, see today's progress."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)

    if goal is not None:
        data = _put("/api/focus/settings", {"daily_goal_minutes": goal})
        console.print(f"[green]Daily goal:[/green] {data.get('daily_goal_minutes')} minutes")
        return
    if start is not None:
        data = _post("/api/focus/start", {"planned_minutes": start, "task_slug": task, "project": project})
        s = data.get("session", {})
        attached = f" on '{s.get('task_title') or task}'" if task else ""
        if s.get("project"):
            attached += f" ({s['project']})"
        console.print(f"[green]Focus session started:[/green] {start} min{attached} (id {s.get('id')})")
        return

    active = (_get("/api/focus/active") or {}).get("session")
    if stop or discard or pause or resume:
        if not active:
            console.print("[yellow]No active focus session.[/yellow]")
            raise typer.Exit(1)
        sid = active["id"]
        if pause:
            _post(f"/api/focus/{sid}/pause", {})
            console.print("[green]Paused.[/green]")
        elif resume:
            _post(f"/api/focus/{sid}/resume", {})
            console.print("[green]Resumed.[/green]")
        else:
            outcome = "abandoned" if discard else "completed"
            data = _post(f"/api/focus/{sid}/stop", {"outcome": outcome})
            s = data.get("session", {})
            # Session OUTCOME rounds to nearest minute (matches the activity
            # event + progress note); aggregates elsewhere keep floor.
            rounded = round(int(s.get("elapsed_seconds", 0)) / 60) * 60
            console.print(
                f"[green]Session {outcome}:[/green] {_fmt_focus_minutes(rounded)} focused"
            )
        return

    if history:
        params = {"limit": 15}
        if task:
            params["task"] = task
        if project is not None:
            params["project"] = project
        data = _get("/api/focus/history", params)
        items = data.get("items", [])
        total = data.get("total", len(items))
        if not items:
            console.print("[dim]No focus sessions yet.[/dim]")
            return
        table = Table(title=f"Focus sessions (showing {len(items)} of {total})")
        table.add_column("When")
        table.add_column("Focused")
        table.add_column("Planned")
        table.add_column("Task")
        table.add_column("Outcome")
        for s in items:
            # Per-task ordinal ("your 4th session on X"). Absent for untasked
            # and discarded sessions, which never take a number.
            task = s.get("task_title") or s.get("task_slug") or "-"
            if s.get("project"):
                task += f" ({s['project']})"
            seq = s.get("task_sequence")
            if seq:
                task = f"{task} #{seq}"
            table.add_row(
                _fmt_session_started(s.get("started_at")),
                _fmt_focus_minutes(s.get("focus_seconds") or s.get("elapsed_seconds", 0)),
                f"{s.get('planned_minutes', 0)}m",
                task,
                s.get("state", ""),
            )
        console.print(table)
        return

    # Default: status view.
    stats = _get("/api/focus/stats")
    if active:
        remaining = _fmt_focus_minutes(active.get("remaining_seconds", 0))
        state = active.get("state", "running")
        on = f" on '{active['task_title']}'" if active.get("task_title") else ""
        # Provisional — discarding releases the number, so don't state it as
        # earned history.
        seq = active.get("task_sequence")
        on += f" (#{seq} if you finish)" if seq else ""
        console.print(f"[bold]Active session[/bold] ({state}): {remaining} left{on}")
    else:
        console.print("[dim]No active session. Start one: agntspace focus --start 25[/dim]")
    console.print(
        f"Today: {_fmt_focus_minutes(stats.get('today_seconds', 0))}"
        f" / goal {stats.get('daily_goal_minutes', 0)}m"
        f" - streak {stats.get('streak_days', 0)} day(s)"
        f" - {stats.get('sessions_today', 0)} session(s) today"
    )


@app.command()
def blueprints(
    create: str | None = typer.Option(None, "--create", help="Blueprint name to instantiate"),
    values: str | None = typer.Option(None, "--values", help='JSON param values, e.g. {"topics": "AI"}'),
) -> None:
    """List automation blueprints, or create one as a cron job."""
    import json as _json
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    if create:
        vals = {}
        if values:
            try:
                vals = _json.loads(values)
            except _json.JSONDecodeError:
                console.print("[red]--values must be valid JSON[/red]")
                raise typer.Exit(1) from None
        data = _post(f"/api/blueprints/{create}/instantiate", {"values": vals})
        if data.get("ok"):
            console.print(f"[green]Created:[/green] {data.get('job_name')} ({data.get('schedule')})")
        else:
            console.print(f"[red]Failed:[/red] {data}")
        return
    data = _get("/api/blueprints", {})
    items = data.get("items", []) if isinstance(data, dict) else []
    if not items:
        console.print("[dim]No blueprints available.[/dim]")
        return
    table = Table(title=f"Automation blueprints ({len(items)})")
    table.add_column("Name")
    table.add_column("Title")
    table.add_column("Params")
    for b in items:
        params = ", ".join(p.get("key", "") + ("*" if p.get("required") else "") for p in b.get("params", []))
        table.add_row(b.get("name", ""), b.get("title", ""), params)
    console.print(table)
    console.print("[dim]Create one: agntspace blueprints --create <name> --values '{...}'[/dim]")


@app.command()
def delegations(
    status_filter: str | None = typer.Option(None, "--status", "-s", help="Filter by status (pending/running/completed/failed/cancelled/interrupted)"),
    cancel: str | None = typer.Option(None, "--cancel", help="Cancel a running delegation by task id"),
    limit: int = typer.Option(20, "--limit", "-n", help="Max rows to show"),
) -> None:
    """List (or cancel) background subagent delegations."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    if cancel:
        data = _post(f"/api/delegations/{cancel}/cancel", {})
        console.print(f"[green]Cancelled:[/green] {data.get('task_id', cancel)} -> {data.get('status', '?')}")
        return
    params: dict = {"limit": limit}
    if status_filter:
        params["status"] = status_filter
    data = _get("/api/delegations", params)
    items = data.get("items", []) if isinstance(data, dict) else []
    total = data.get("total", len(items)) if isinstance(data, dict) else len(items)
    if not items:
        console.print("[dim]No background delegations.[/dim]")
        return
    table = Table(title=f"Background delegations (showing {len(items)} of {total})")
    table.add_column("Id")
    table.add_column("Agent")
    table.add_column("Status")
    table.add_column("Task")
    table.add_column("Duration")
    for d in items:
        dur = f"{d.get('duration_ms', 0) / 1000:.1f}s" if d.get("duration_ms") else "-"
        table.add_row(d.get("id", ""), d.get("agent_name", ""), d.get("status", ""),
                      (d.get("task", "") or "")[:60], dur)
    console.print(table)
    running = data.get("running_now", 0) if isinstance(data, dict) else 0
    if running:
        console.print(f"[cyan]{running} running now[/cyan]")


@app.command("memory-eval")
def memory_eval(
    top_k: int = typer.Option(5, "--top-k", "-k", help="Top-K candidates to score against"),
    max_cases: int = typer.Option(25, "--max-cases", help="Max eval cases to run"),
    scope: str = typer.Option("all", help="Retrieval scope: all | graph | vault | memory"),
) -> None:
    """Score retrieval quality on your vault (hit-rate / MRR / recall@1)."""
    base = _get_base_url()
    if not _check_server(base):
        return
    data = _get(
        "/api/memory/retrieval-eval",
        {"top_k": top_k, "max_cases": max_cases, "scope": scope},
    )

    def _pct(x: object) -> str:
        return f"{round((x or 0) * 100)}%" if isinstance(x, (int, float)) else "—"

    console.print(f"[bold]Retrieval quality[/bold] — cases: {data.get('case_source', '?')}")
    console.print(
        f"  evaluated {data.get('evaluated', 0)} of {data.get('cases_available', 0)} case(s)"
        f"  (top_k={data.get('top_k')})"
    )
    console.print(
        f"  hit-rate {_pct(data.get('hit_rate'))}   "
        f"MRR {data.get('mrr')}   recall@1 {_pct(data.get('recall_at_1'))}"
    )
    results = data.get("results") or []
    if results:
        table = Table(title="Cases")
        table.add_column("Question")
        table.add_column("Hit")
        table.add_column("Rank")
        table.add_column("Matched")
        for r in results:
            rank = r.get("rank")
            table.add_row(
                str(r.get("question", ""))[:50],
                "[green]OK[/green]" if r.get("hit") else "[red]X[/red]",
                str(rank if rank is not None else "—"),
                str(r.get("matched_expect") or ""),
            )
        console.print(table)


@app.command("export-wiki")
def export_wiki(
    dest: str = typer.Argument(..., help="Destination directory for the exported markdown"),
) -> None:
    """Regenerate the wiki markdown from articles.db — the "you own your data"
    export (SQL-primary storage Phase 3). Writes frontmatter + body for every
    article under DEST, mirroring the in-vault paths; re-ingestable round-trip.
    """
    from pathlib import Path as _Path

    from agntspace.infra.articles_db import export_articles_to_markdown, get_articles_db
    from agntspace.infra.config import load_settings

    settings = load_settings()

    async def _run() -> dict:
        db = await get_articles_db(settings.articles_db_path)
        try:
            return await export_articles_to_markdown(db, _Path(dest))
        finally:
            await db.close()

    rep = asyncio.run(_run())
    console.print(
        f"[green]Exported[/green] {rep['exported']} article(s) "
        f"({rep['skipped']} skipped) -> {dest}"
    )


@app.command("wiki-reconcile")
def wiki_reconcile(
    apply: bool = typer.Option(
        False, "--apply",
        help="Repair divergences (re-mirror file->db, drop stale rows). "
             "Default: dry-run audit only.",
    ),
) -> None:
    """Audit (and optionally repair) markdown<->articles.db consistency.

    Dry-run by default: lists wiki articles that are out of sync between the
    markdown and articles.db (the SQL-primary mirror). A clean run proves the
    incremental dual-write is keeping articles.db == the files — a soak-health
    check. ``--apply`` repairs by re-mirroring on-disk articles into the db
    (file-wins, the pre-retire source of truth) and dropping stale rows.
    """
    from agntspace.infra.articles_db import (
        get_articles_db,
        init_articles_schema,
        reconcile_articles,
    )
    from agntspace.infra.config import load_settings
    from agntspace.kb.taxonomy import classify_article, flatten_taxonomy, load_taxonomy
    from agntspace.vault.paths import VaultPaths
    from agntspace.vault.reader import VaultReader

    settings = load_settings()

    async def _run() -> dict:
        db = await get_articles_db(settings.articles_db_path)
        try:
            await init_articles_schema(db)
            vault = VaultReader(settings.vault_dir, paths=VaultPaths(settings.root_dir))
            flat = flatten_taxonomy(load_taxonomy(settings.skills_dir, settings.root_dir))
            return await reconcile_articles(
                db, vault, apply=apply, flat_nodes=flat, classify_fn=classify_article,
            )
        finally:
            await db.close()

    rep = asyncio.run(_run())
    console.print(
        f"[bold]Reconcile[/bold]: {rep['in_sync']} in sync · "
        f"{len(rep['diverged'])} diverged · {len(rep['file_only'])} file-only · "
        f"{len(rep['db_only'])} db-only"
    )
    for label, key in (("diverged", "diverged"), ("file-only", "file_only"), ("db-only", "db_only")):
        for p in rep[key][:20]:
            console.print(f"  [yellow]{label}[/yellow] {p}")
    if apply:
        console.print(f"[green]Applied[/green] — repaired {rep['applied']} path(s).")
    elif rep["diverged"] or rep["file_only"] or rep["db_only"]:
        console.print("[dim]Run with --apply to repair (re-mirror file->db).[/dim]")
    else:
        console.print("[green]articles.db is in sync with the wiki markdown.[/green]")


def _print_import_finance(fin: dict, *, preview: bool) -> None:
    """Print what an import did to the ledger, or in a preview would do.

    The preview is the server's own apply loop with every write withheld, so
    its counts answer what a row count cannot: does this run add rows,
    replace rows, or only complete the ones already there?
    """
    if not fin or "committed" not in fin:
        return
    if preview:
        console.print(
            f"    {fin.get('committed', 0)} would be added, "
            f"{fin.get('updated', 0)} would be replaced, "
            f"{fin.get('unchanged', 0)} stay as they are")
        if fin.get("updated"):
            console.print(
                "    [yellow]A replaced row loses the category and project set on it.[/yellow] "
                "Put 'source_edits: report' under finance in the profile to keep such rows.")
        new_merchants = fin.get("new_merchants") or []
        if new_merchants:
            names = ", ".join(_console_safe(str(m)) for m in new_merchants[:10])
            more = f" (+{len(new_merchants) - 10} more)" if len(new_merchants) > 10 else ""
            console.print(
                f"    [yellow]{len(new_merchants)} merchant(s) would be created:[/yellow] {names}{more}")
    elif "unchanged" in fin:
        console.print(f"    {fin.get('unchanged', 0)} stayed as they were")
    kept = fin.get("edited_kept", 0)
    if kept:
        sample = fin.get("edited_kept_sample") or []
        ids = ", ".join(_console_safe(str(s)) for s in sample)
        more = f" (first {len(sample)} of {kept})" if kept > len(sample) else ""
        verb = "differ" if preview else "differed"
        console.print(
            f"    [yellow]{kept} source row(s) {verb} from the ledger and were not replaced[/yellow]"
            f" - ids{more}: {ids}")
    fill = fin.get("fill")
    if not isinstance(fill, dict):
        return
    done = "would be completed" if preview else "completed"
    fields = fill.get("fields") or {}
    if fields:
        parts = ", ".join(f"{name} {count}" for name, count in fields.items())
        console.print(f"    {fill.get('rows', 0)} row(s) {done} in place: {parts}")
    else:
        console.print(f"    0 rows {done} in place (nothing was blank)")
    for label, key in (
        ("left alone", "skipped"),
        ("values dropped as out of range", "rejected"),
        ("writes the ledger refused", "failed"),
        ("source projects with no mapping", "unmapped_projects"),
        ("mapped projects that do not exist", "unknown_project_slugs"),
    ):
        counts = fill.get(key) or {}
        if counts:
            parts = ", ".join(f"{_console_safe(str(k))} {v}" for k, v in counts.items())
            console.print(f"    [yellow]{label}:[/yellow] {parts}")


def _import_collection_preview_line(coll: dict) -> str:
    """What a run would do to the collection, for the preview line.

    The measured counts when the server sent them: the import's own loop
    with nothing written. A server older than this client sends only how
    many rows it has seen before, and that is what the line then says.
    """
    measured = coll.get("preview")
    if isinstance(measured, dict):
        parts = [
            f"{measured.get('created', 0)} to create",
            f"{measured.get('updated', 0)} to update",
            f"{measured.get('unchanged', 0)} unchanged",
        ]
        if measured.get("failed", 0):
            parts.append(f"{measured.get('failed')} would not be written")
        return ", ".join(parts)
    return f"{coll.get('new', 0)} new, {coll.get('update', 0)} imported before"


def _print_import_failures(
    part: object, *, one: str, many: str, preview: bool = False, indent: str = "    ",
) -> None:
    """Print the rows a pass did not write: which, why, and what can be done.

    The server groups them by cause and explains each group from the failure
    catalog, the same text the import page shows. A group's count is exact;
    its rows are a sample, and the last line says how many more there are.
    Everything here is server data, so it is printed without markup: an
    error such as ``[Errno 13]`` would otherwise be read as a style tag.
    """
    groups = part.get("failures") if isinstance(part, dict) else None
    for group in groups or []:
        if not isinstance(group, dict):
            continue
        count = int(group.get("count") or 0)
        if count <= 0:
            continue
        noun = one if count == 1 else many
        if preview:
            verb = "would not be written"
        else:
            verb = "was not written" if count == 1 else "were not written"
        console.print(f"{indent}[yellow]{count} {noun} {verb}[/yellow]")
        _print_import_explanation(group, indent=indent + "  ")
        rows = [r for r in group.get("rows") or [] if isinstance(r, dict)]
        for row in rows:
            title = _console_safe(str(row.get("title") or "(no title)"))
            rid = str(row.get("id") or "")
            where = f"  (source row {_console_safe(rid)})" if rid else ""
            _print_verbatim(f"{indent}  - {title}{where}")
            if row.get("note"):
                _print_verbatim(f"{indent}    {_console_safe(str(row['note']))}")
            elif row.get("detail"):
                _print_verbatim(f"{indent}    {_console_safe(str(row['detail']))}")
        if count > len(rows):
            console.print(f"{indent}  and {count - len(rows)} more")


def _print_import_explanation(entry: dict, *, indent: str) -> None:
    """The cause and the options of one failure, as the server explained it.

    With no explanation from the server (an older one, or a catalog that did
    not load) the recorded error is printed instead: never nothing.
    """
    cause = str(entry.get("cause") or "")
    if cause:
        _print_verbatim(f"{indent}{_console_safe(cause)}")
    elif entry.get("error"):
        _print_verbatim(f"{indent}{_console_safe(str(entry['error']))}")
    for remedy in entry.get("remedies") or []:
        if not isinstance(remedy, dict) or not remedy.get("label"):
            continue
        _print_verbatim(f"{indent}> {_console_safe(str(remedy['label']))}")
        if remedy.get("detail"):
            _print_verbatim(f"{indent}  {_console_safe(str(remedy['detail']))}")


@app.command("import")
def import_data(
    source_type: str = typer.Option(..., "--type", help="csv | xlsx | sqlite | access"),
    path: str = typer.Option(..., "--path", help="Path to the source file."),
    table: str = typer.Option("", "--table", help="Restrict to one table (optional)."),
    profile: str = typer.Option(
        "", "--profile", help="Mapping profile YAML file (omit with --auto)."),
    auto: bool = typer.Option(
        False, "--auto", help="Zero-config: build a Collection from the columns."),
    dry_run: bool = typer.Option(
        False, "--dry-run", help="Preview only (no writes). Default applies."),
    scope: str = typer.Option(
        "", "--scope",
        help="Comma-separated scopes to enable (collection,graph,finance,tasks)."),
) -> None:
    """Import structured data (CSV / Excel / SQLite / Access) into the vault.

    Drives the running server's REST API so the write goes through the same
    wiring as the UI wizard. Use ``--auto`` for a flat table -> Collection, or
    ``--profile <file.yaml>`` for a mapping (joins, graph, finance, tasks).
    Idempotent: re-running updates instead of duplicating.
    """
    if not profile and not auto:
        console.print("[red]Provide --profile <file.yaml> or --auto[/red]")
        raise typer.Exit(code=1)

    profile_dict = None
    if profile:
        from agntspace.imports.profile import load_profile_file

        profile_dict = load_profile_file(profile).to_dict()

    scopes = None
    if scope.strip():
        wanted = {s.strip() for s in scope.split(",") if s.strip()}
        scopes = {s: (s in wanted) for s in ("collection", "graph", "finance", "tasks")}

    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(code=1)

    # Whole-database one-click: --auto with no specific table/profile imports
    # every table as its own Collection through /api/imports/auto.
    whole_db = auto and not table and not profile_dict
    if whole_db:
        endpoint = "/api/imports/auto"
        payload: dict = {"source": {"type": source_type, "path": path}, "dry_run": dry_run}
    else:
        endpoint = "/api/imports/plan" if dry_run else "/api/imports/apply"
        payload = {
            "source": {"type": source_type, "path": path, "table": table or None},
            "profile": profile_dict, "auto": auto, "scopes": scopes,
        }
    import httpx

    try:
        rep = _post(endpoint, payload, timeout=900)
    except httpx.HTTPStatusError as exc:
        # Surface the server's structured error (e.g. "pyodbc is not installed")
        # instead of a raw traceback.
        detail: object = {}
        try:
            detail = exc.response.json().get("detail", {})
        except Exception:  # noqa: BLE001
            detail = exc.response.text
        msg = detail.get("message") if isinstance(detail, dict) else str(detail)
        console.print(f"[red]Import failed:[/red] {msg or exc}")
        if msg and "pyodbc" in str(msg):
            console.print("Install the Access reader: [bold]pip install 'agntspace[imports]'[/bold]")
        raise typer.Exit(code=1) from exc

    if whole_db:
        tables = rep.get("tables", [])
        if dry_run:
            console.print(
                f"[bold]Import preview[/bold] — {rep.get('total_tables', 0)} table(s), "
                f"{rep.get('total_rows', 0)} rows (nothing written)")
            for t in tables[:40]:
                console.print(f"  {t.get('table', '?')} -> {t.get('slug', '?')}  {t.get('total', 0)} rows")
            console.print("[dim]Run without --dry-run to import every table.[/dim]")
        else:
            console.print(
                f"[green]Imported {rep.get('total_tables', 0)} table(s)[/green] — "
                f"{rep.get('created', 0)} created, {rep.get('updated', 0)} updated")
            for t in tables[:40]:
                if t.get("table_failed"):
                    console.print(
                        f"  [yellow]{_console_safe(str(t.get('table', '?')))}: not imported[/yellow]")
                    _print_import_explanation(t, indent="      ")
                    continue
                fail = f" ({t.get('failed')} failed)" if t.get("failed", 0) else ""
                console.print(f"  {t.get('slug', '?')}: {t.get('created', 0)} created{fail}")
                _print_import_failures(t, one="row", many="rows")
            # A long table list is cut at 40 lines; a table that failed past
            # that point is still named, never hidden by the cut.
            for t in tables[40:]:
                if t.get("table_failed"):
                    console.print(
                        f"  [yellow]{_console_safe(str(t.get('table', '?')))}: not imported[/yellow]")
                    _print_import_explanation(t, indent="      ")
                elif t.get("failures"):
                    console.print(
                        f"  {t.get('slug', '?')}: {t.get('created', 0)} created "
                        f"({t.get('failed', 0)} failed)")
                    _print_import_failures(t, one="row", many="rows")
        return

    coll = rep.get("collection", {})
    fin = rep.get("finance", {})
    if dry_run:
        console.print("[bold]Import preview[/bold] (nothing written)")
        console.print(
            f"  {coll.get('slug', '?')}: {coll.get('total', 0)} rows "
            f"({_import_collection_preview_line(coll)})")
        _print_import_failures(
            coll.get("preview"), one="item", many="items", preview=True)
        if rep.get("finance", {}).get("enabled"):
            console.print(f"  Finance: {fin.get('total', 0)} transactions")
            _print_import_finance(fin.get("preview") or {}, preview=True)
            _print_import_failures(
                fin.get("preview"), one="ledger row", many="ledger rows", preview=True)
        if rep.get("problems"):
            console.print(f"  [yellow]Problems:[/yellow] {'; '.join(rep['problems'])}")
        console.print("[dim]Run without --dry-run to apply.[/dim]")
    elif not rep.get("ok", True):
        console.print(f"[red]Import rejected:[/red] {'; '.join(rep.get('problems', []))}")
        raise typer.Exit(code=1)
    else:
        console.print("[green]Import applied.[/green]")
        # A server older than this client does not report "unchanged".
        same = f", {coll['unchanged']} unchanged" if "unchanged" in coll else ""
        console.print(
            f"  {coll.get('collection_slug', '?')}: {coll.get('created', 0)} created, "
            f"{coll.get('updated', 0)} updated{same}, {coll.get('failed', 0)} failed")
        _print_import_failures(coll, one="item", many="items")
        if coll.get("graph_triples"):
            console.print(f"  Graph triples: {coll.get('graph_triples', 0)}")
        if fin:
            console.print(
                f"  Finance: {fin.get('committed', 0)} committed, {fin.get('updated', 0)} updated")
            _print_import_finance(fin, preview=False)
            _print_import_failures(fin, one="ledger row", many="ledger rows")
        if rep.get("tasks"):
            console.print(f"  Tasks: {rep['tasks'].get('created', 0)} created")
            _print_import_failures(rep["tasks"], one="task", many="tasks")


@app.command("export-journal")
def export_journal(
    dest: str = typer.Argument(..., help="Destination directory for the exported markdown"),
) -> None:
    """Regenerate the journal + memory markdown from journal.db — the "you own
    your data" export (SQL-primary storage Phase 4). Writes frontmatter + body
    for every journal entry / note / daily memory / summary / pending update under
    DEST in the logical ``journal/…`` + ``memory/…`` layout, mtime-preserving and
    round-trip faithful. (MEMORY.md is a materialized artifact, not exported.)
    """
    from pathlib import Path as _Path

    from agntspace.infra.config import load_settings
    from agntspace.infra.journal_db import export_journal_to_markdown, get_journal_db_read

    settings = load_settings()

    async def _run() -> dict:
        db = await get_journal_db_read(settings.journal_db_path)
        try:
            return await export_journal_to_markdown(db, _Path(dest))
        finally:
            await db.close()

    rep = asyncio.run(_run())
    # ASCII arrow — a Windows console (cp1252) can't encode U+2192 and
    # console.print raises UnicodeEncodeError, masking a successful export.
    console.print(
        f"[green]Exported[/green] {rep['exported']} file(s) "
        f"({rep['skipped']} skipped) -> {dest}"
    )


@app.command("journal-reconcile")
def journal_reconcile(
    apply: bool = typer.Option(
        False, "--apply",
        help="Repair divergences (re-mirror file->db, drop stale rows). "
             "Default: dry-run audit only.",
    ),
) -> None:
    """Audit (and optionally repair) markdown<->journal.db consistency.

    Dry-run by default: lists journal/memory files out of sync between the
    markdown and journal.db (the SQL-primary mirror). A clean run proves the
    incremental dual-write is keeping journal.db == the files — a soak-health
    check. ``--apply`` repairs by re-mirroring on-disk files into the db
    (file-wins, the pre-retire source of truth) and dropping stale rows.
    """
    from agntspace.infra.config import load_settings
    from agntspace.infra.journal_db import (
        get_journal_db,
        init_journal_schema,
        reconcile_journal,
    )
    from agntspace.vault.paths import VaultPaths
    from agntspace.vault.reader import VaultReader

    settings = load_settings()

    async def _run() -> dict:
        db = await get_journal_db(settings.journal_db_path)
        try:
            await init_journal_schema(db)
            vault = VaultReader(settings.vault_dir, paths=VaultPaths(settings.root_dir))
            return await reconcile_journal(db, vault, apply=apply)
        finally:
            await db.close()

    rep = asyncio.run(_run())
    console.print(
        f"[bold]Reconcile[/bold]: {rep['in_sync']} in sync · "
        f"{len(rep['diverged'])} diverged · {len(rep['file_only'])} file-only · "
        f"{len(rep['db_only'])} db-only"
    )
    for label, key in (("diverged", "diverged"), ("file-only", "file_only"), ("db-only", "db_only")):
        for p in rep[key][:20]:
            console.print(f"  [yellow]{label}[/yellow] {p}")
    if apply:
        console.print(f"[green]Applied[/green] — repaired {rep['applied']} path(s).")
    elif rep["diverged"] or rep["file_only"] or rep["db_only"]:
        console.print("[dim]Run with --apply to repair (re-mirror file->db).[/dim]")
    else:
        console.print("[green]journal.db is in sync with the journal/memory markdown.[/green]")


# ═══════════════════════════════════════════
# PROJECTS
# ═══════════════════════════════════════════


@app.command()
def paths() -> None:
    """Show where everything lives: vault root, app home, every database."""
    base = _get_base_url()
    if not _check_server(base):
        return
    data = _get("/api/system/paths")
    if not isinstance(data, dict):
        console.print("[red]Unexpected response from /api/system/paths[/red]")
        return
    console.print("[bold]System paths[/bold]")
    for label, key in [
        ("Vault root", "root_dir"),
        ("Agent data", "vault_dir"),
        ("App home", "app_dir"),
        ("Config", "config_path"),
        ("Credentials", "credentials_path"),
        ("Logs", "log_dir"),
    ]:
        console.print(f"  {label:<12} {data.get(key, '')}")
    dbs = [d for d in data.get("databases", []) if d.get("exists")]
    total_mb = data.get("total_db_bytes", 0) / 1048576
    table = Table(title=f"Databases ({total_mb:.1f} MB total)")
    table.add_column("Store")
    table.add_column("Size", justify="right")
    table.add_column("Path")
    for d in dbs:
        size_mb = (d.get("size_bytes", 0) + d.get("wal_bytes", 0)) / 1048576
        table.add_row(d["name"], f"{size_mb:.1f} MB", d["path"])
    console.print(table)


@app.command()
def projects(
    status_filter: str | None = typer.Option(None, "--status", "-s", help="Filter by status"),
) -> None:
    """List projects."""
    base = _get_base_url()
    if not _check_server(base):
        return
    params = {"status": status_filter} if status_filter else {}
    data = _get("/api/projects", params)
    if not data:
        console.print("[dim]No projects.[/dim]")
        return
    table = Table(title="Projects")
    table.add_column("Title")
    table.add_column("Status")
    table.add_column("Cluster")
    table.add_column("Target")
    table.add_column("Goals")
    table.add_column("Agents")
    for p in data:
        table.add_row(
            p["title"], p["status"], p.get("cluster") or "",
            p.get("target_date", ""),
            ", ".join(p.get("related_goals", [])),
            ", ".join(p.get("assigned_agents", [])),
        )
    console.print(table)


@app.command(name="project-create")
def project_create(
    title: str = typer.Argument(..., help="Project title"),
    description: str = typer.Option("", help="Project description"),
    cluster: str = typer.Option(
        "", "--cluster", "-c",
        help="Cluster slug to place the new project in. Empty leaves it ungrouped.",
    ),
) -> None:
    """Create a new project."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    body: dict[str, str] = {"title": title, "description": description}
    if cluster.strip():
        body["cluster"] = cluster.strip()
    try:
        data = _post("/api/projects", body)
    except httpx.HTTPStatusError as exc:
        # 409 = the name's project already exists (create never overwrites);
        # 400 = a name with no letter or digit. Both carry a message.
        detail: object = {}
        try:
            detail = exc.response.json().get("detail", {})
        except Exception:  # noqa: BLE001
            detail = exc.response.text
        msg = detail.get("message") if isinstance(detail, dict) else str(detail)
        console.print(f"[red]Not created:[/red] {_console_safe(str(msg or exc))}")
        if isinstance(detail, dict) and detail.get("error") == "project_exists":
            console.print(f"Existing project: {detail.get('slug', '')}")
        raise typer.Exit(1) from None
    console.print(f"[green]Created:[/green] {data.get('slug', '?')} ({data.get('path', '?')})")


def _project_http_error(exc: object) -> str:
    """The message on a project/cluster HTTP error, when the body has one."""
    response = getattr(exc, "response", None)
    detail: object = {}
    if response is not None:
        try:
            detail = response.json().get("detail", {})
        except Exception:  # noqa: BLE001
            detail = getattr(response, "text", "")
    if isinstance(detail, dict):
        return str(detail.get("message") or exc)
    return str(detail or exc)


@app.command(name="project-client")
def project_client(
    slug: str = typer.Argument(..., help="Project slug"),
    client: str = typer.Argument("", help="The client's card slug in Contacts; leave out with --clear"),
    clear: bool = typer.Option(False, "--clear", help="Remove the project's client"),
) -> None:
    """Set or clear a project's client. Sub-projects without one use their parent's."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    if not clear and not client.strip():
        console.print("[red]Name a card slug, or pass --clear.[/red]")
        raise typer.Exit(1)
    try:
        _put(f"/api/projects/{slug}", {"client": "" if clear else client.strip()})
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not changed:[/red] {_console_safe(_project_http_error(exc))}")
        raise typer.Exit(1) from None
    if clear:
        console.print(f"[green]Cleared the client of {slug}[/green]")
    else:
        console.print(f"[green]Client of {slug}:[/green] {_console_safe(client.strip())}")


@app.command(name="project-clusters")
def project_clusters() -> None:
    """List project clusters (company, startup, hobbies, …)."""
    base = _get_base_url()
    if not _check_server(base):
        return
    data = _get("/api/projects/clusters")
    if not data:
        console.print("[dim]No clusters. Projects are ungrouped.[/dim]")
        return
    table = Table(title="Project clusters")
    table.add_column("Slug")
    table.add_column("Title")
    table.add_column("Projects", justify="right")
    for row in data:
        table.add_row(row.get("slug", ""), row.get("title", ""), str(row.get("project_count", 0)))
    console.print(table)


@app.command(name="project-cluster-create")
def project_cluster_create(
    title: str = typer.Argument(..., help="Cluster name, e.g. 'Company' or 'Hobbies'"),
    description: str = typer.Option("", help="What this cluster groups"),
) -> None:
    """Create a project cluster. Does not create or move any project."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        data = _post("/api/projects/clusters", {"title": title, "description": description})
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not created:[/red] {_console_safe(_project_http_error(exc))}")
        raise typer.Exit(1) from None
    console.print(f"[green]Created cluster:[/green] {data.get('slug', '?')}")


@app.command(name="project-cluster-update")
def project_cluster_update(
    slug: str = typer.Argument(..., help="Cluster slug"),
    title: str | None = typer.Option(None, "--title", help="New display name"),
    description: str | None = typer.Option(None, "--description", help="New description"),
) -> None:
    """Rename a cluster or change its description. The slug stays."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    if title is None and description is None:
        raise typer.BadParameter("Pass --title and/or --description")
    payload: dict = {}
    if title is not None:
        payload["title"] = title
    if description is not None:
        payload["description"] = description
    import httpx
    try:
        _put(f"/api/projects/clusters/{slug}", payload)
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not updated:[/red] {_console_safe(_project_http_error(exc))}")
        raise typer.Exit(1) from None
    console.print(f"[green]Updated cluster:[/green] {slug}")


@app.command(name="project-cluster-delete")
def project_cluster_delete(
    slug: str = typer.Argument(..., help="Cluster slug"),
) -> None:
    """Delete a cluster. Projects in it stay, and become ungrouped."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        data = _delete(f"/api/projects/clusters/{slug}")
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not deleted:[/red] {_console_safe(_project_http_error(exc))}")
        raise typer.Exit(1) from None
    kept = ", ".join(data.get("projects_unassigned", [])) or "none"
    console.print(f"[green]Deleted cluster:[/green] {slug} (projects kept: {kept})")


@app.command(name="project-cluster-assign")
def project_cluster_assign(
    project: str = typer.Argument(..., help="Project slug"),
    cluster: str = typer.Option("", "--cluster", "-c", help="Cluster slug; empty removes the project from its cluster"),
) -> None:
    """Move a project into a cluster, or out of one."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        data = _put(f"/api/projects/{project}/cluster", {"cluster": cluster})
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not moved:[/red] {_console_safe(_project_http_error(exc))}")
        raise typer.Exit(1) from None
    where = data.get("cluster") or "ungrouped"
    console.print(f"[green]{project}[/green] → {where}")


@app.command(name="project-cluster-order")
def project_cluster_order(
    slugs: list[str] = typer.Argument(..., help="Every cluster slug, in the new display order"),
) -> None:
    """Set the display order of every cluster. Pass every slug once."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        _put("/api/projects/clusters/order", {"slugs": slugs})
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not reordered:[/red] {_console_safe(_project_http_error(exc))}")
        raise typer.Exit(1) from None
    console.print("[green]Order saved.[/green]")


@app.command(name="project-merge")
def project_merge(
    source: str = typer.Argument(..., help="Project slug to fold in. This project is removed."),
    into: str = typer.Argument(..., help="Project slug that survives."),
) -> None:
    """Merge one project into another.

    Tasks, files, wiki pages, focus sessions, kanban boards, and the
    ledger move onto the surviving project: transactions, line items,
    project budgets, and merchant defaults. The source project is removed.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        data = _post("/api/projects/merge", {"source": source, "into": into})
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not merged:[/red] {_console_safe(_project_http_error(exc))}")
        raise typer.Exit(1) from None
    console.print(
        f"[green]Merged[/green] {data.get('source', source)} into {data.get('into', into)} "
        f"({data.get('transactions', 0)} transactions, "
        f"{data.get('line_items', 0)} line items, "
        f"{data.get('budgets', 0)} budgets, "
        f"{data.get('files_moved', 0)} files)"
    )
    conflicts = data.get("budget_conflicts") or []
    if conflicts:
        console.print(
            "[yellow]Some project budgets use different currencies and were "
            "not added together.[/yellow]"
        )


# ═══════════════════════════════════════════
# GOALS
# ═══════════════════════════════════════════


@app.command()
def goals() -> None:
    """List goals."""
    base = _get_base_url()
    if not _check_server(base):
        return
    data = _get("/api/goals")
    if not data:
        console.print("[dim]No goals.[/dim]")
        return
    table = Table(title="Goals")
    table.add_column("Title")
    table.add_column("Status")
    table.add_column("Type")
    table.add_column("Target Date")
    for g in data:
        table.add_row(g["title"], g["status"], g.get("type", ""), g.get("target_date", ""))
    console.print(table)


# ═══════════════════════════════════════════
# JOURNAL
# ═══════════════════════════════════════════


@app.command()
def journal(
    thought: str = typer.Argument(..., help="Quick thought to add"),
    section: str = typer.Option("Thoughts", help="Section: Focus, Thoughts, Decisions, Learnings, Reflections"),
    date: str = typer.Option("", "--date", "-d", help="Day to add it to, YYYY-MM-DD (default: today)"),
) -> None:
    """Add a thought to today's journal, or to another day's with --date."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    _journal_append(thought, section, date)
    console.print(f"[green]Added to {section}{f' on {date}' if date else ''}.[/green]")


def _journal_append(text: str, section: str, date: str) -> None:
    """POST one journal line; a refused day or section prints the server's reason."""
    import httpx

    body = {"text": text, "section": section, "author": "HUMAN"}
    if date:
        body["date"] = date
    try:
        _post("/api/journal/append", body)
    except httpx.HTTPStatusError as exc:
        console.print(f"Not added: {_console_safe(_response_detail(exc.response))}", markup=False, highlight=False)
        raise typer.Exit(1) from None


@app.command()
def jot(
    thought: str = typer.Argument(..., help="Quick thought to capture"),
    section: str = typer.Option("Thoughts", "--section", "-s", help="Section: Focus, Thoughts, Decisions, Learnings, Reflections"),
    tags: str = typer.Option("", "--tags", "-t", help="Comma-separated tags, inlined as #foo #bar"),
    date: str = typer.Option("", "--date", "-d", help="Day to add it to, YYYY-MM-DD (default: today)"),
) -> None:
    """Quick-capture a thought into today's journal (defaults to Thoughts), or another day's with --date."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    text = thought.strip()
    if tags:
        tag_str = " ".join(f"#{t.strip()}" for t in tags.split(",") if t.strip())
        if tag_str:
            text = f"{text} {tag_str}"
    _journal_append(text, section, date)
    console.print(f"[green]Jotted to {section}{f' on {date}' if date else ''}.[/green]")


@app.command(name="journal-today")
def journal_today() -> None:
    """Show today's journal."""
    base = _get_base_url()
    if not _check_server(base):
        return
    data = _get("/api/journal/today")
    if data.get("content"):
        console.print(data["content"])
    else:
        console.print("[dim]No journal entry for today.[/dim]")


# ═══════════════════════════════════════════
# AGENTS
# ═══════════════════════════════════════════

# `agntspace agents` (bare) keeps its original behaviour — the subagent table
# with module memberships + model routing. The roster verbs live under it:
# `agents list` (grouped roster, true counts) and `agents create` (Name + Job).
# `agntspace bots …` stays as a HIDDEN alias of the same group for old
# scripts (owner decision 2026-09-03: the product noun is "agent").
agents_app = typer.Typer(
    help="Agents: the roster of named teammates you hand work to — list them, or create one from a name + job.",
    invoke_without_command=True,
)
app.add_typer(agents_app, name="agents")
app.add_typer(agents_app, name="bots", hidden=True)


@agents_app.callback(invoke_without_command=True)
def agents(ctx: typer.Context) -> None:
    """List subagents: status, module memberships, and model routing."""
    if ctx.invoked_subcommand is not None:
        return
    base = _get_base_url()
    if not _check_server(base):
        return
    data = _get("/api/orchestrator/agents")
    table = Table(title="Subagents")
    table.add_column("Key")
    table.add_column("Name")
    table.add_column("Status")
    table.add_column("Modules")
    table.add_column("Model")
    table.add_column("Resolves to")
    for a in data:
        assigned = a.get("assigned_model") or "auto"
        effective = a.get("effective_model") or "?"
        routed = a.get("routed_to") or ""
        table.add_row(
            a["key"],
            a["name"],
            a["status"],
            ", ".join(a.get("modules", [])),
            assigned,
            f"{effective} ({routed})" if routed else effective,
        )
    console.print(table)
    console.print(
        "[dim]Model = your per-agent choice (auto inherits the tier default). "
        "Change it with: agntspace model-assign agent <key> <model>[/dim]"
    )


@app.command(name="dispatch")
def dispatch_agent(
    agent: str = typer.Argument(..., help="Agent key (e.g. writer, researcher)"),
    task: str = typer.Argument(..., help="Task description"),
) -> None:
    """Dispatch a task to a specific subagent."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _post("/api/orchestrator/dispatch", {"agent_name": agent, "task": task}, timeout=120)
    console.print(f"\n[bold green]{data.get('agent_name', agent)}:[/bold green] {data.get('content', '')}")
    console.print(f"\n[dim]{data.get('input_tokens', 0)} in + {data.get('output_tokens', 0)} out tokens[/dim]")


# ═══════════════════════════════════════════
# TRUST
# ═══════════════════════════════════════════


@app.command()
def trust(
    domain: str | None = typer.Option(None, help="Set level for this domain"),
    level: str | None = typer.Option(None, help="New level: Observer, Advisor, Assistant, Partner"),
) -> None:
    """Show or update trust levels."""
    base = _get_base_url()
    if not _check_server(base):
        return
    if domain and level:
        _put("/api/trust/level", {"domain": domain, "level": level})
        console.print(f"[green]{domain} -> {level}[/green]")
        return
    data = _get("/api/trust")
    table = Table(title="Trust Levels")
    table.add_column("Domain")
    table.add_column("Level")
    table.add_column("Tasks")
    table.add_column("Good")
    table.add_column("Redo")
    for d in data.get("domains", []):
        table.add_row(d["domain"], d["level"], str(d["completed"]), str(d["good"]), str(d["redo"]))
    console.print(table)


# ═══════════════════════════════════════════
# WIKI
# ═══════════════════════════════════════════


# ═══════════════════════════════════════════
# PERSONA — main agent personality switcher (Option A, 2026-05-06)
# ═══════════════════════════════════════════


@app.command()
def persona(
    name: str | None = typer.Argument(
        None, help="Variant name to switch to (omit + no flags shows current state)"
    ),
    list_variants: bool = typer.Option(
        False, "--list", "-l", help="List declared variants in SOUL.md"
    ),
    reset: bool = typer.Option(
        False, "--reset", help="Clear active_personality — fall back to base section"
    ),
) -> None:
    """Switch the main agent's personality variant.

    SOUL.md may declare ``## Personality (<name>)`` sections in addition to
    the base ``## Personality``. ``active_personality:`` in frontmatter
    selects which variant is active. The base section is always the
    fallback. The agent's mtime watcher rebuilds the system prompt on the
    next chat turn — no restart needed.

    Examples:
      agntspace persona              # show current state
      agntspace persona --list       # list declared variants
      agntspace persona focus        # switch to the 'focus' variant
      agntspace persona --reset      # back to base personality
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)

    if reset:
        data = _post("/api/persona/reset")
        console.print("[green]Reverted to base personality[/green]")
        console.print(f"[dim]{data.get('message', '')}[/dim]")
        return

    if name:
        try:
            data = _post("/api/persona/switch", {"name": name})
        except Exception as exc:
            console.print(f"[red]Switch failed:[/red] {exc}")
            raise typer.Exit(1) from exc
        console.print(f"[green]Active personality ->[/green] [bold]{data.get('active', name)}[/bold]")
        console.print(f"[dim]{data.get('message', '')}[/dim]")
        return

    state = _get("/api/persona")
    active = state.get("active") or "(base)"
    available = state.get("available") or []

    if list_variants:
        if not available:
            console.print("[yellow]No variants declared in SOUL.md[/yellow]")
            console.print(
                "[dim]Add a section like ``## Personality (focus)`` to SOUL.md to "
                "declare a variant.[/dim]"
            )
            return
        console.print(f"[bold]Active:[/bold] {active}")
        console.print("[bold]Variants:[/bold]")
        for v in available:
            marker = " [green]<- active[/green]" if v == state.get("active") else ""
            console.print(f"  • {v}{marker}")
        return

    # Default: show current state
    console.print(f"[bold]Active personality:[/bold] {active}")
    if available:
        console.print(f"[dim]{len(available)} variant(s) declared: {', '.join(available)}[/dim]")
        console.print("[dim]Use `agntspace persona --list` for details, `agntspace persona <name>` to switch.[/dim]")
    else:
        console.print("[dim]No variants declared. Add a ``## Personality (<name>)`` section to SOUL.md to create one.[/dim]")


@app.command()
def wiki(
    query: str | None = typer.Argument(None, help="Search query"),
) -> None:
    """Search wiki or show stats."""
    base = _get_base_url()
    if not _check_server(base):
        return
    if query:
        data = _get("/api/wiki/search", {"q": query})
        if not data:
            console.print(f"[dim]No results for '{query}'[/dim]")
            return
        for a in data[:10]:
            console.print(f"  [bold]{a.get('title', a['slug'])}[/bold] — {a.get('snippet', '')[:80]}")
        return
    stats = _get("/api/wiki/stats")
    console.print(f"Wiki: {stats.get('total_articles', 0)} articles, {stats.get('total_kbs', 0)} KBs")


@app.command(name="wiki-job")
def wiki_job(
    kb: str | None = typer.Option(None, help="KB slug (omit for all KBs)"),
) -> None:
    """Run the wiki pipeline (ingest, compile, lint)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    console.print("[dim]Running wiki job...[/dim]")
    if kb:
        data = _post(f"/api/kb/{kb}/job", timeout=300)
    else:
        data = _post("/api/kb/job/all", timeout=300)
    console.print(f"[green]Done.[/green] {json.dumps(data, indent=2)[:500]}")


@app.command(name="taxonomy-migrate")
def taxonomy_migrate(
    apply: bool = typer.Option(False, "--apply", help="Actually rewrite frontmatter (destructive — defaults to dry-run preview)"),
    deterministic_only: bool = typer.Option(
        False, "--deterministic-only",
        help="When applying, restrict to deterministic mappings only — leaves ambiguous/unclassified articles untouched.",
    ),
) -> None:
    """Migrate wiki articles' taxonomy_path from v1 -> v2.

    Default is a read-only dry-run that prints the plan. Pass --apply to
    actually rewrite frontmatter. Idempotent — re-running on a fully-migrated
    vault is a no-op.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)

    if not apply:
        console.print("[dim]Running taxonomy migration preview (read-only)...[/dim]")
        plan = _get("/api/wiki/taxonomy/migration/preview", timeout=60)
        if not isinstance(plan, dict):
            console.print(f"[red]Unexpected response shape: {plan!r}[/red]")
            raise typer.Exit(1)

        total = plan.get("total", 0)
        changed = plan.get("changed", 0)
        by_conf = plan.get("by_confidence", {})
        console.print(
            f"[bold]Total articles:[/bold] {total}  "
            f"[bold]Will change:[/bold] {changed}  "
            f"[dim]({by_conf})[/dim]",
        )
        console.print()
        for old, b in sorted(
            (plan.get("by_old_path") or {}).items(),
            key=lambda x: -(x[1].get("count", 0)),
        ):
            arrow = "->" if b.get("changed") else "=="
            new = b.get("new_path") or "(unclassified)"
            old_disp = old or "(empty)"
            confidence = b.get("confidence", "?")
            console.print(
                f"  {b.get('count', 0):3d}  [{confidence}]  {old_disp}  {arrow}  {new}",
            )
            reason = b.get("reason", "")
            if reason:
                console.print(f"        [dim]reason: {reason}[/dim]")
        console.print()
        console.print("[dim]Re-run with --apply to write the changes.[/dim]")
        return

    body: dict = {"confirm": True}
    if deterministic_only:
        body["confidence_filter"] = ["deterministic"]
    console.print("[yellow]Applying taxonomy migration (destructive)...[/yellow]")
    result = _post("/api/wiki/taxonomy/migration/apply", body, timeout=120)
    if not isinstance(result, dict):
        console.print(f"[red]Unexpected response shape: {result!r}[/red]")
        raise typer.Exit(1)
    console.print(
        f"[green]Migrated:[/green] {result.get('migrated', 0)}  "
        f"[dim]Skipped:[/dim] {result.get('skipped', 0)}  "
        f"[red]Failed:[/red] {result.get('failed', 0)}",
    )
    failures = result.get("failed_items") or []
    if failures:
        console.print()
        console.print("[red]Failures:[/red]")
        for f in failures[:10]:
            console.print(f"  {f.get('slug', '?')}: {f.get('error', '?')}")


@app.command(name="history-prune")
def history_prune(
    apply: bool = typer.Option(
        False, "--apply",
        help="Actually delete (destructive — defaults to a read-only dry-run preview)",
    ),
    cap: int = typer.Option(20, "--cap", help="Keep this many newest versions per article (per kind)"),
) -> None:
    """Reclaim .history version-snapshot bloat.

    The live writer caps new snapshots; this reclaims the pre-cap backlog
    (caps each article's scope/regular versions to the newest N + removes
    nested .history/.history artifacts). Only touches agent-created
    .history files — never user content. Default is a read-only dry-run.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)

    dry_run = not apply
    if dry_run:
        console.print("[dim]Scanning .history (read-only preview)...[/dim]")
    else:
        console.print("[yellow]Pruning .history (destructive)...[/yellow]")
    # The walk can touch millions of files on a bloated vault — give it room.
    result = _post(
        "/api/admin/history-prune",
        {"dry_run": dry_run, "cap": max(1, cap)},
        timeout=900,
    )
    if not isinstance(result, dict):
        console.print(f"[red]Unexpected response shape: {result!r}[/red]")
        raise typer.Exit(1)
    if not result.get("available", False):
        console.print(f"[red]Unavailable: {result.get('reason', 'unknown')}[/red]")
        raise typer.Exit(1)

    mb = result.get("bytes_freed", 0) / (1024 * 1024)
    verb = "[green]Reclaimed[/green]" if apply else "[cyan]Would reclaim[/cyan]"
    console.print(
        f"{verb} {result.get('files_pruned', 0)} file(s) "
        f"([bold]{mb:.1f} MB[/bold])  "
        f"[dim].history dirs: {result.get('history_dirs', 0)} · "
        f"nested removed: {result.get('nested_history_removed', 0)} · "
        f"groups capped: {result.get('groups_capped', 0)} · cap={result.get('cap', cap)}[/dim]",
    )
    if dry_run and result.get("files_pruned", 0):
        console.print("[dim]Re-run with --apply to delete.[/dim]")


@app.command(name="skill-import")
def skill_import(
    source: str = typer.Argument(
        ...,
        help=(
            "Local path, GitHub URL, GitHub shorthand (owner/repo), git URL, or zip URL. "
            "Examples: ./my-skill | github:goose/skill-a | https://github.com/foo/bar | "
            "https://example.com/skill.zip"
        ),
    ),
    category: str = typer.Option(
        "",
        "--category",
        "-c",
        help=(
            "Skill category (private, community, work, creative, core). "
            "Default inferred from source: URLs land in community, local paths in private."
        ),
    ),
    overwrite: bool = typer.Option(
        False, "--overwrite", help="Replace an existing skill with the same name."
    ),
    force: bool = typer.Option(
        False,
        "--force",
        help=(
            "Bypass agentskills.io spec validation. Imports the skill even if "
            "validation fails — emits a high-importance audit event."
        ),
    ),
    no_warnings: bool = typer.Option(
        False, "--no-warnings", help="Hide validation warnings on success."
    ),
) -> None:
    """Import a skill from any agentskills.io-compatible source.

    Examples:

        # Local folder (lands in private/)
        agntspace skill-import ./my-skill

        # GitHub repo (lands in community/)
        agntspace skill-import github:goose/excel-skill

        # Specific subfolder of a repo
        agntspace skill-import https://github.com/agentskills/skills/tree/main/pdf-processing

        # Zip archive
        agntspace skill-import https://example.com/skill-pack.zip

        # Bypass validation (for skills that don't pass spec — adds an audit event)
        agntspace skill-import https://github.com/foo/bar --force
    """
    from pathlib import Path as P

    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)

    # Normalise local paths so the user can use `./` shortcuts; URLs
    # pass through verbatim.
    is_local_path = P(source).exists()
    payload_source = str(P(source).resolve()) if is_local_path else source

    payload = {
        "source": payload_source,
        "overwrite": overwrite,
        "force": force,
    }
    if category:
        payload["category"] = category

    try:
        data = _post("/api/skills/import", payload)
    except Exception as exc:
        console.print(f"[red]Import failed:[/red] {exc}")
        raise typer.Exit(2) from exc

    console.print(f"[green]Imported skill:[/green] {data.get('title', data.get('name'))}")
    console.print(f"  Name:     [bold]{data.get('name')}[/bold]")
    console.print(f"  Category: {data.get('category')}")
    console.print(f"  Source:   [dim]{data.get('canonical', '')}[/dim]")
    console.print(f"  Kind:     {data.get('kind', '')}")
    console.print(f"  Path:     [dim]{data.get('path', '')}[/dim]")
    console.print(f"  Files:    {data.get('files_copied', 0)}")
    if data.get("force_override"):
        console.print(
            "  [yellow]Warning:[/yellow] imported with --force; "
            "validation errors recorded in the audit event."
        )
    elif not no_warnings and data.get("validation_passed"):
        console.print("  Validation: [green]passed[/green]")


@app.command(name="skill-export")
def skill_export(
    name: str = typer.Argument(..., help="Skill name (e.g. kb-ingest, fact-checking)"),
    to: str = typer.Option(
        ".",
        "--to",
        "-o",
        help="Target directory. Skill lands at <to>/<name>/. Default: current directory.",
    ),
    strip_metadata: bool = typer.Option(
        False,
        "--strip-metadata",
        help=(
            "Emit pure-spec form: drop AgntSpace flat extras (title, category, "
            "status, author) and behavioral metadata (triggers, priority, etc.). "
            "Default keeps everything for round-trip via skill-import."
        ),
    ),
    overwrite: bool = typer.Option(
        False,
        "--overwrite",
        help="Replace <to>/<name>/ if it already exists.",
    ),
    tarball: bool = typer.Option(
        False,
        "--tarball",
        help="Write a single <name>.tar.gz instead of an unpacked folder.",
    ),
) -> None:
    """Export a vault skill as an agentskills.io spec-canonical copy.

    Examples:

        # Export a skill into the current directory (round-trip form)
        agntspace skill-export kb-ingest

        # Export to a specific path with pure-spec stripping
        agntspace skill-export fact-checking --to ./shareable --strip-metadata

        # Single tarball ready to upload to a registry
        agntspace skill-export research-scrape --tarball --to ~/Downloads

    The default form keeps every AgntSpace extension under ``metadata:``
    so a future ``skill-import`` reproduces the same Skill object byte-for-byte
    (modulo the export timestamp). ``--strip-metadata`` produces what a
    stranger consuming only agentskills.io would expect — minimal,
    behavioral fields gone, ready for ecosystem distribution.
    """
    from pathlib import Path as P

    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)

    qs = []
    if strip_metadata:
        qs.append("strip_metadata=true")
    query = ("?" + "&".join(qs)) if qs else ""

    # The export endpoint returns binary; we use httpx directly here
    # rather than _post which expects JSON.
    import httpx

    try:
        with httpx.Client(timeout=60.0) as client:
            response = client.post(f"{base}/api/skills/{name}/export{query}")
            if response.status_code == 404:
                console.print(f"[red]Skill not found:[/red] {name}")
                raise typer.Exit(1)
            response.raise_for_status()
            tarball_bytes = response.content
    except httpx.HTTPError as exc:
        console.print(f"[red]Export failed:[/red] {exc}")
        raise typer.Exit(2) from exc

    out_dir = P(to).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    if tarball:
        target_file = out_dir / f"{name}.tar.gz"
        if target_file.exists() and not overwrite:
            console.print(
                f"[red]File exists:[/red] {target_file}. Use --overwrite to replace."
            )
            raise typer.Exit(1)
        target_file.write_bytes(tarball_bytes)
        console.print(f"[green]Exported skill:[/green] {name}")
        console.print(f"  Tarball: [bold]{target_file}[/bold]")
        console.print(f"  Size:    {len(tarball_bytes)} bytes")
        console.print(f"  Mode:    {'pure-spec' if strip_metadata else 'round-trip'}")
        return

    # Unpack the tarball into <to>/<name>/
    import io
    import tarfile

    target_dir = out_dir / name
    if target_dir.exists():
        if not overwrite:
            console.print(
                f"[red]Directory exists:[/red] {target_dir}. Use --overwrite to replace."
            )
            raise typer.Exit(1)
        import shutil

        shutil.rmtree(target_dir)

    try:
        with tarfile.open(fileobj=io.BytesIO(tarball_bytes), mode="r:gz") as tar:
            tar.extractall(out_dir)
    except Exception as exc:
        console.print(f"[red]Unpack failed:[/red] {exc}")
        raise typer.Exit(2) from exc

    # Count files we wrote
    file_count = sum(1 for p in target_dir.rglob("*") if p.is_file()) if target_dir.is_dir() else 0
    console.print(f"[green]Exported skill:[/green] {name}")
    console.print(f"  Path:  [bold]{target_dir}[/bold]")
    console.print(f"  Files: {file_count}")
    console.print(f"  Mode:  {'pure-spec' if strip_metadata else 'round-trip'}")


@app.command(name="skills-status")
def skills_status() -> None:
    """Show skill-sync status — how many skills have shipped upgrades waiting."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _get("/api/skills/sync/status")
    console.print(f"Shipped files tracked: [bold]{data.get('shipped_count', 0)}[/bold]")
    console.print(f"Accepted in vault:     [bold]{data.get('tracked', 0)}[/bold]")
    pending = data.get("pending_count", 0)
    color = "yellow" if pending else "green"
    console.print(f"Pending review:        [bold {color}]{pending}[/bold {color}]")
    for p in data.get("pending_paths", []):
        console.print(f"  - {p}")


@app.command(name="skills-sync")
def skills_sync(
    accept_all: bool = typer.Option(False, "--accept-all", help="Accept every shipped upgrade (destroys local edits)"),
    keep_mine: bool = typer.Option(False, "--keep-mine", help="Keep every local edit (dismisses pending upgrades)"),
) -> None:
    """Run a skill-sync pass. Without flags: shows what would happen.

    With --accept-all or --keep-mine: resolves every pending upgrade in bulk.
    Use the /skills/sync UI for per-file diff review.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)

    if accept_all and keep_mine:
        console.print("[red]--accept-all and --keep-mine are mutually exclusive[/red]")
        raise typer.Exit(2)

    # Always run a sync pass so the pending list reflects the current state.
    report = _post("/api/skills/sync/run", {})
    summary = report.get("summary", {})
    console.print("[bold]Sync pass:[/bold]")
    for k, v in summary.items():
        if v:
            console.print(f"  {k}: {v}")

    if not (accept_all or keep_mine):
        if report.get("pending"):
            console.print(
                f"\n[yellow]{len(report['pending'])} skill(s) need review.[/yellow] "
                f"Open [bold]/skills/sync[/bold] in the UI to diff, or rerun with "
                f"--accept-all / --keep-mine."
            )
        return

    pending_paths = list(report.get("pending", []))
    if not pending_paths:
        console.print("[green]Nothing pending.[/green]")
        return

    endpoint = "/api/skills/sync/accept" if accept_all else "/api/skills/sync/keep-mine"
    label = "accepted" if accept_all else "kept local edit"
    for path in pending_paths:
        try:
            _post(endpoint, {"path": path})
            console.print(f"  [green]{label}:[/green] {path}")
        except Exception as exc:
            console.print(f"  [red]failed:[/red] {path} — {exc}")


@app.command(name="skill-references")
def skill_references(
    name: str = typer.Argument(..., help="Skill name."),
    config: Path | None = typer.Option(None, "--config", help="YAML/JSON file containing references and wildcards. An empty mapping restores legacy inclusion."),
) -> None:
    """Inspect selected reference excerpts, or update their configuration via the API."""
    import copy
    from urllib.parse import quote

    import frontmatter
    import yaml

    from agntspace.skills.references import parse_manifest

    route = f"/api/skills/{quote(name, safe='')}"
    try:
        data = _get(route)
        if config is not None:
            changes = yaml.safe_load(config.read_text(encoding="utf-8"))
            if not isinstance(changes, dict) or set(changes) - {"references", "wildcards"}:
                raise ValueError("Configuration must contain only references and wildcards")
            _, errors = parse_manifest(changes)
            if errors:
                raise ValueError("; ".join(errors))
            meta = copy.deepcopy(data["frontmatter"])
            nested = meta.get("metadata", {})
            if not isinstance(nested, dict):
                raise ValueError("Existing metadata is not a mapping; correct the skill first")
            for key in ("references", "wildcards"):
                meta.pop(key, None)
                nested.pop(key, None)
            nested.update(changes)
            meta["metadata"] = nested
            _put(route, {"content": frontmatter.dumps(frontmatter.Post(data["body"], **meta))})
            data = _get(route)
        console.print_json(data=data["references"])
    except Exception as exc:
        console.print(f"[red]Reference configuration failed:[/red] {exc}")
        raise typer.Exit(1) from exc


@app.command(name="clip-reference")
def clip_reference(
    url: str = typer.Argument(..., help="Source URL."),
    skill: str = typer.Option(..., "--skill", "-s", help="Destination skill name."),
    title: str = typer.Option("", "--title", help="Reference title."),
    snippet: str = typer.Option("", "--snippet", help="Bounded source excerpt."),
    note: str = typer.Option("", "--note", help="Why this source is useful."),
    thumbnail: Path | None = typer.Option(None, "--thumbnail", help="Optional PNG thumbnail."),
) -> None:
    """Save a sourced excerpt into a skill's curated reference library."""
    import base64
    import struct

    payload: dict[str, object] = {
        "url": url,
        "title": title,
        "note": note,
        "selection": snippet,
        "reference_skill": skill,
    }
    if thumbnail is not None:
        data = thumbnail.read_bytes()
        if not data.startswith(b"\x89PNG\r\n\x1a\n") or len(data) < 24:
            console.print("[red]Thumbnail must be a PNG file.[/red]")
            raise typer.Exit(1)
        width, height = struct.unpack(">II", data[16:24])
        payload["screenshot"] = {
            "png_base64": base64.b64encode(data).decode("ascii"),
            "width": width,
            "height": height,
        }
    try:
        result = _post("/api/clip", payload)
    except Exception as exc:
        console.print(f"[red]Reference clip failed:[/red] {exc}")
        raise typer.Exit(1) from exc
    console.print(
        f"[green]Saved reference:[/green] {result.get('skill', skill)} / "
        f"{result.get('path', '')}"
    )


@app.command(name="skill-validate")
def skill_validate(
    target: str = typer.Argument(
        ...,
        help="Path to a SKILL.md / skill folder, or a skills/ directory tree. Pass --by-name to resolve a vault skill via the running server.",
    ),
    by_name: bool = typer.Option(
        False,
        "--by-name",
        help="Treat target as a skill name and fetch it via the running server (requires server up).",
    ),
    show_warnings: bool = typer.Option(
        True,
        "--warnings/--no-warnings",
        help="Print warnings alongside errors. Defaults to on.",
    ),
) -> None:
    """Validate one or more SKILL.md files against the agentskills.io spec.

    Examples:

        # Validate a single shipped default
        agntspace skill-validate defaults/skills/core/kb-ingest

        # Validate every shipped default
        agntspace skill-validate defaults/skills

        # Validate a vault skill by name (server must be running)
        agntspace skill-validate kb-ingest --by-name
    """
    from pathlib import Path as P

    # ── By-name path: hit the running server's API ─────────────────────────
    if by_name:
        base = _get_base_url()
        if not _check_server(base):
            raise typer.Exit(1)
        try:
            data = _get(f"/api/skills/{target}/validate")
        except Exception as exc:
            console.print(f"[red]API request failed:[/red] {exc}")
            raise typer.Exit(2) from exc
        _print_validation_report(data, show_warnings=show_warnings)
        raise typer.Exit(0 if data.get("valid") else 1)

    # ── Local path: validate without the server ────────────────────────────
    from agntspace.skills.spec_validator import (
        summarize_reports,
        validate_skill_directory,
        validate_skill_path,
    )

    p = P(target).resolve()
    if not p.exists():
        console.print(f"[red]Not found:[/red] {p}")
        raise typer.Exit(2)

    # If pointing at a directory that contains SKILL.md, validate that
    # one skill. If it doesn't, walk the tree.
    if p.is_dir() and (p / "SKILL.md").is_file():
        report = validate_skill_path(p)
        _print_validation_report(report.to_dict(), show_warnings=show_warnings)
        raise typer.Exit(0 if report.valid else 1)

    if p.is_dir():
        reports = validate_skill_directory(p)
        if not reports:
            console.print(f"[yellow]No SKILL.md files found under {p}[/yellow]")
            raise typer.Exit(0)
        invalid_paths: list[str] = []
        for r in reports:
            if not r.valid:
                invalid_paths.append(r.path)
                _print_validation_report(r.to_dict(), show_warnings=show_warnings)
        summary = summarize_reports(reports)
        console.print()
        if summary["invalid"] == 0:
            console.print(
                f"[green]OK {summary['valid']}/{summary['total']} skills valid "
                f"({summary['warnings']} warnings)[/green]"
            )
            raise typer.Exit(0)
        console.print(
            f"[red]FAIL {summary['invalid']}/{summary['total']} skills failed[/red] "
            f"({summary['errors']} errors, {summary['warnings']} warnings)"
        )
        raise typer.Exit(1)

    # Single file path
    report = validate_skill_path(p)
    _print_validation_report(report.to_dict(), show_warnings=show_warnings)
    raise typer.Exit(0 if report.valid else 1)


def _print_validation_report(data: dict, *, show_warnings: bool) -> None:
    """Render a ValidationReport dict to the console."""
    path = data.get("path", "?")
    valid = data.get("valid", False)
    errors = data.get("errors", []) or []
    warnings = data.get("warnings", []) or []

    color = "green" if valid else "red"
    mark = "OK" if valid else "FAIL"
    console.print(f"[bold {color}]{mark}[/bold {color}] {path}")

    for e in errors:
        field_str = f" [{e.get('field')}]" if e.get("field") else ""
        console.print(f"  [red]error[/red] {e.get('code')}{field_str}: {e.get('message')}")

    if show_warnings:
        for w in warnings:
            field_str = f" [{w.get('field')}]" if w.get("field") else ""
            console.print(
                f"  [yellow]warn[/yellow] {w.get('code')}{field_str}: {w.get('message')}"
            )


@app.command(name="agents-status")
def agents_status() -> None:
    """Show agent-sync status — how many agent definitions have shipped upgrades waiting."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _get("/api/orchestrator/agents/sync/status")
    console.print(f"Shipped agents tracked: [bold]{data.get('shipped_count', 0)}[/bold]")
    console.print(f"Accepted in vault:      [bold]{data.get('tracked', 0)}[/bold]")
    pending = data.get("pending_count", 0)
    color = "yellow" if pending else "green"
    console.print(f"Pending review:         [bold {color}]{pending}[/bold {color}]")
    for p in data.get("pending_paths", []):
        console.print(f"  - {p}")


@app.command(name="agents-sync")
def agents_sync(
    accept_all: bool = typer.Option(False, "--accept-all", help="Accept every shipped agent upgrade (destroys local edits)"),
    keep_mine: bool = typer.Option(False, "--keep-mine", help="Keep every local edit (dismisses pending upgrades)"),
) -> None:
    """Run an agent-sync pass. Without flags: shows what would happen.

    With --accept-all or --keep-mine: resolves every pending upgrade in bulk.
    Use the /agents/sync UI for per-file diff review.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)

    if accept_all and keep_mine:
        console.print("[red]--accept-all and --keep-mine are mutually exclusive[/red]")
        raise typer.Exit(2)

    report = _post("/api/orchestrator/agents/sync/run", {})
    summary = report.get("summary", {})
    console.print("[bold]Agent sync pass:[/bold]")
    for k, v in summary.items():
        if v:
            console.print(f"  {k}: {v}")

    if not (accept_all or keep_mine):
        if report.get("pending"):
            console.print(
                f"\n[yellow]{len(report['pending'])} agent(s) need review.[/yellow] "
                f"Open [bold]/agents/sync[/bold] in the UI to diff, or rerun with "
                f"--accept-all / --keep-mine."
            )
        return

    pending_paths = list(report.get("pending", []))
    if not pending_paths:
        console.print("[green]Nothing pending.[/green]")
        return

    endpoint = "/api/orchestrator/agents/sync/accept" if accept_all else "/api/orchestrator/agents/sync/keep-mine"
    label = "accepted" if accept_all else "kept local edit"
    for path in pending_paths:
        try:
            _post(endpoint, {"path": path})
            console.print(f"  [green]{label}:[/green] {path}")
        except Exception as exc:
            console.print(f"  [red]failed:[/red] {path} — {exc}")


@app.command(name="kb-create")
def kb_create(
    topic: str = typer.Argument(..., help="Name/topic for the knowledge base"),
    description: str = typer.Option("", help="What this KB is about"),
    questions: list[str] = typer.Option([], "--question", "-q", help="Focus questions (repeat for multiple)"),
    source_types: list[str] = typer.Option([], "--source-type", "-s", help="Expected source types (repeat for multiple)"),
    notes: str = typer.Option("", help="Agent instructions for this domain"),
) -> None:
    """Create a new dedicated knowledge base."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _post("/api/kb", {
        "topic": topic,
        "description": description,
        "focus_questions": questions,
        "source_types": source_types,
        "notes": notes,
    })
    console.print(f"[green]Created KB:[/green] {data.get('topic', topic)}")
    console.print(f"  Slug: [bold]{data.get('slug')}[/bold]")
    console.print(f"  Path: [dim]{data.get('path')}[/dim]")
    slug = data.get('slug', '')
    console.print(f"\n  Drop files into the KB inbox ([bold]agntspace-knowledge/{slug}/inbox/[/bold]) and run [bold]agntspace wiki-job --kb {slug}[/bold]")


@app.command(name="kb-repair-classifications")
def kb_repair_classifications(
    slug: str = typer.Option("", "--slug", help="KB slug; omit to scan every KB"),
    apply: bool = typer.Option(False, "--apply", help="Apply fixes (default is dry-run preview)"),
    no_llm: bool = typer.Option(False, "--no-llm", help="Skip LLM reclassification — only deterministic fixes (empty paths, L1-only, normalizer)"),
    limit: int = typer.Option(0, "--limit", help="Cap LLM-requiring articles per run (0 = no cap)"),
) -> None:
    """Sweep wiki articles to fix classification bugs across 6 classes:
    empty/L1-only/mismatched taxonomy_path, person-default in entities/ for
    non-personal-name titles (LLM reclassify, capable tier), subdir/etype
    mismatch (flagged), junk titles (email, sentence — flagged).

    Default is dry-run — passes ``--apply`` to write through update_article
    (contract-gated, auto-versioned). Idempotent."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    qp = []
    if not apply:
        qp.append("dry_run=true")
    else:
        qp.append("dry_run=false")
    if no_llm:
        qp.append("use_llm=false")
    if limit > 0:
        qp.append(f"limit={limit}")
    qs = "?" + "&".join(qp)
    path = f"/api/kb/{slug}/repair-classifications{qs}" if slug else f"/api/kb/repair-classifications{qs}"
    data = _post(path, {})
    if "error" in data:
        console.print(f"[red]Error:[/red] {data['error']}")
        raise typer.Exit(1)
    console.print(f"[bold]Scanned:[/bold] {data.get('scanned', 0)}")
    if data.get("dry_run"):
        console.print(f"[yellow]Pending fixes:[/yellow] {data.get('fixes_pending', 0)}")
        for f in data.get("pending", [])[:20]:
            old = f"{f['old_entity_type']}/{f['old_taxonomy_path']}"
            new = f"{f['new_entity_type']}/{f['new_taxonomy_path']}"
            llm = " [via LLM]" if f.get("used_llm") else ""
            console.print(f"  - {f['title']:<40} {old:<35} -> {new}{llm}")
        if len(data.get("pending", [])) > 20:
            console.print(f"  ...and {len(data['pending']) - 20} more")
    else:
        console.print(f"[green]Applied fixes:[/green] {data.get('fixes_applied', 0)}")
    flags = data.get("flagged", [])
    if flags:
        console.print(f"\n[yellow]Flagged for manual review:[/yellow] {len(flags)}")
        for f in flags[:20]:
            console.print(f"  - {f['title']:<40} {f['issue']}")
    errors = data.get("error_details", [])
    if errors:
        console.print(f"\n[red]Errors:[/red] {len(errors)}")


@app.command(name="entity-pages-sweep")
def entity_pages_sweep(
    apply: bool = typer.Option(False, "--apply", help="Create the pages (default is dry-run preview)"),
    max_per_run: int = typer.Option(0, "--max", help="Override the per-run cap (0 = use YAML default)"),
) -> None:
    """Create wiki stub pages for graph-known people/organizations.

    Finds knowledge-graph entities backed by YOUR OWN journal/memory/chat
    evidence that have no wiki article and creates deterministic stub
    pages (no LLM). Default is dry-run preview; ``--apply`` writes pages.
    Strategy knobs in _meta/entity-pages/config/pages.yaml."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    qs = "?dry_run=false" if apply else "?dry_run=true"
    if max_per_run > 0:
        qs += f"&max_per_run={max_per_run}"
    data = _post(f"/api/kb/entity-pages/sweep{qs}", {})
    if isinstance(data, dict) and "error" in data:
        console.print(f"[red]Error:[/red] {data['error']}")
        raise typer.Exit(1)
    status = data.get("status", "?")
    total = data.get("candidates_total", 0)
    if status == "disabled":
        console.print("[yellow]Entity pages are disabled[/yellow] (enabled: false in pages.yaml)")
        return
    if status == "dry_run":
        console.print(f"[bold]Candidates:[/bold] {total} (batch this run: {data.get('batch_size', 0)})")
        for c in data.get("candidates", []):
            console.print(
                f"  [cyan]{c['name']}[/cyan] ({c['entity_type']}) - "
                f"{c['facts']} fact(s), {c['mentions']} mention(s)"
            )
        if total:
            console.print("\n[yellow]Dry run - nothing created.[/yellow] Re-run with --apply.")
        else:
            console.print("[green]Nothing to create - every qualifying entity has a page.[/green]")
        return
    created = data.get("created", [])
    console.print(f"[bold]Created:[/bold] {len(created)} of {total} candidate(s)")
    for c in created:
        console.print(f"  [green]+[/green] {c['name']}  ({c['path']})")
    for s in data.get("skipped", []):
        console.print(f"  [yellow]skipped[/yellow] {s['name']}: {s['reason']}")
    for e in data.get("errors", []):
        console.print(f"  [red]error[/red] {e['name']}: {e['error']}")
    retro = data.get("retro_scan", {})
    if retro.get("files"):
        console.print(
            f"[dim]Retro mention scan: {retro['files']} journal file(s), "
            f"{retro.get('mentions_recorded', 0)} new mention(s) indexed.[/dim]"
        )


@app.command(name="identity-scan")
def identity_scan(
    apply: bool = typer.Option(False, "--apply", help="Write merge proposals (default is dry-run preview)"),
    max_llm_pairs: int = typer.Option(-1, "--max-llm", help="Override LLM-verified pair cap (-1 = YAML default)"),
) -> None:
    """Scan the knowledge graph for split-brain entity pairs.

    Finds fold-equal name variants (granng-rden/granngarden) and bare
    first names matching exactly one full name (LLM-verified). Default is
    dry-run preview; ``--apply`` writes merge proposals to /proposals.
    Approval there merges REVERSIBLY (retract from Graph > Recent merges).
    Strategy knobs in _meta/entity-identity/config/identity.yaml."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    body: dict = {"dry_run": not apply}
    if max_llm_pairs >= 0:
        body["max_llm_pairs"] = max_llm_pairs
    data = _post("/api/graph/identity-proposals/scan", body)
    if isinstance(data, dict) and "error" in data:
        console.print(f"[red]Error:[/red] {data['error']}")
        raise typer.Exit(1)
    status = data.get("status", "?")
    if status == "disabled":
        console.print("[yellow]Entity identity is disabled[/yellow] (enabled: false in identity.yaml)")
        return
    console.print(
        f"[bold]Fold pairs:[/bold] {data.get('fold_pairs_fresh', 0)} fresh "
        f"of {data.get('fold_pairs_total', 0)} | "
        f"[bold]First-name pairs:[/bold] {data.get('name_pairs_fresh', 0)} fresh "
        f"of {data.get('name_pairs_total', 0)}"
    )
    for c in data.get("candidates", []):
        llm_tag = " [dim](needs LLM verdict)[/dim]" if c.get("needs_llm") else ""
        console.print(
            f"  [cyan]{c['remove_name']}[/cyan] -> [green]{c['keep_name']}[/green] "
            f"({c.get('entity_type', '?')}, {c.get('rule', '?')}){llm_tag}"
        )
    if status == "dry_run":
        if data.get("candidates"):
            console.print("\n[yellow]Dry run - nothing proposed.[/yellow] Re-run with --apply.")
        else:
            console.print("[green]No split-brain pairs found.[/green]")
        return
    for v in data.get("verdicts", []):
        console.print(f"  [dim]LLM {v['verdict']}:[/dim] {v['pair']} - {v['reason'][:100]}")
    written = data.get("proposals_written", 0)
    if written:
        console.print(
            f"[bold green]{written} merge proposal(s) written.[/bold green] "
            "Review at /proposals (kind: Entity merge)."
        )
    else:
        console.print("[green]No new proposals - graph identity is clean.[/green]")


@app.command(name="graph-sweep")
def graph_sweep(
    apply: bool = typer.Option(False, "--apply", help="Apply the sweep (default is dry-run preview)"),
) -> None:
    """Reversibly clean audit-identified noise from the knowledge graph.

    Retracts malformed entity-range edges (null object), depicts UI-chrome,
    and self-referential references; cleans dirty entity names (Digest:/.md).
    Default is dry-run. ``--apply`` mutates + writes a reversal audit artifact
    (reverse via ``graph-unsweep``). Runs against the live in-memory graph."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    qs = "?dry_run=false" if apply else "?dry_run=true"
    data = _post(f"/api/graph/sweep-junk{qs}", {})
    if isinstance(data, dict) and "error" in data:
        console.print(f"[red]Error:[/red] {data['error']}")
        raise typer.Exit(1)
    bc = data.get("by_class", {})
    console.print(f"[bold]Edges to retract:[/bold] {data.get('edges_retracted', 0)}")
    console.print(f"  null-object:      {bc.get('null_object', 0)}")
    console.print(f"  depicts UI-chrome:{bc.get('depicts_chrome', 0)}")
    console.print(f"  references noise: {bc.get('references_noise', 0)}")
    console.print(f"  pipeline vocab:   {bc.get('pipeline_vocab', 0)}")
    console.print(f"  org merges:       {bc.get('org_merge', 0)}")
    console.print(f"  literal-on-rel:   {bc.get('literal_relationship', 0)}")
    console.print(f"  bad category:     {bc.get('bad_category', 0)}")
    console.print(f"[bold]Entities to rename:[/bold] {data.get('entities_renamed', 0)} "
                  f"(collisions skipped: {data.get('name_collisions_skipped', 0)})")
    if data.get("dry_run"):
        console.print("\n[yellow]Dry run — nothing changed.[/yellow] Re-run with --apply.")
    else:
        console.print(f"\n[green]Applied.[/green] Audit: {data.get('audit_path', '(none)')}")
        console.print("Reverse with: [cyan]agntspace graph-unsweep <audit-path>[/cyan]")


@app.command(name="graph-unsweep")
def graph_unsweep(
    audit_path: str = typer.Argument(..., help="memory/graph/sweep-audit-*.json path from a prior sweep"),
) -> None:
    """Reverse a prior ``graph-sweep --apply`` from its audit artifact."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _post("/api/graph/unsweep-junk", {"audit_path": audit_path})
    if isinstance(data, dict) and data.get("error"):
        console.print(f"[red]Error:[/red] {data['error']}")
        raise typer.Exit(1)
    console.print(f"[green]Restored:[/green] {data.get('restored_edges', 0)} edges, "
                  f"{data.get('restored_entities', 0)} entities")


@app.command(name="entity-retype")
def entity_retype(
    slug: str = typer.Argument(..., help="Entity slug OR name/alias to retype"),
    new_type: str = typer.Argument(..., help="Target type: person, organization, place, event, concept, document, thing, ..."),
    reason: str = typer.Option("", "--reason", help="Why (recorded in the entity's retype_log)"),
) -> None:
    """Correct an entity's type — the fix for the write-once entity_type
    (the pre-2026-05-01 person-default bug froze ~210 entities as 'person').

    Reversible: re-run with the old type to undo. Persists live + broadcasts to
    sibling processes of a multiplexed deploy."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _post(f"/api/graph/entity/{slug}/retype", {"new_type": new_type, "reason": reason})
    if isinstance(data, dict) and data.get("error"):
        console.print(f"[red]Error:[/red] {data['error']}")
        raise typer.Exit(1)
    if data.get("retyped"):
        console.print(f"[green]Retyped[/green] '{data.get('name', slug)}': "
                      f"{data.get('old_type')} -> {data.get('new_type')}")
    else:
        console.print(f"[yellow]No change[/yellow] — '{data.get('name', slug)}' is already "
                      f"'{data.get('new_type', new_type)}'.")


@app.command(name="kb-repair-library-paths")
def kb_repair_library_paths(
    slug: str = typer.Option("", "--slug", help="KB slug; omit to scan every KB"),
    apply: bool = typer.Option(False, "--apply", help="Apply fixes (default is dry-run preview)"),
) -> None:
    """Repair phantom or non-canonical ``library_path`` frontmatter on
    wiki source pages — Problem C from the 2026-04-27 wiki classification
    overhaul.

    Walks every ``wiki/sources/*.md`` and resolves the recorded
    ``library_path`` against the live library/ tree. Phantom paths
    (legacy type-date layout that no longer exists on disk) are
    rewritten to vault-relative absolute form pointing at the actual
    file (matched by filename). Already-canonical entries are skipped
    (idempotent).

    Default is dry-run — passes ``--apply`` to write through
    update_article (contract-gated, auto-versioned)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    qs = f"?dry_run={'false' if apply else 'true'}"
    path = (
        f"/api/kb/{slug}/repair-library-paths{qs}"
        if slug else
        f"/api/kb/repair-library-paths{qs}"
    )
    data = _post(path, {}, timeout=600)
    if "error" in data:
        console.print(f"[red]Error:[/red] {data['error']}")
        raise typer.Exit(1)
    console.print(f"[bold]Scanned:[/bold] {data.get('scanned', 0)}")
    if data.get("dry_run"):
        console.print(f"[yellow]Pending rewrites:[/yellow] {data.get('rewrites_pending', 0)}")
        for f in data.get("pending", [])[:20]:
            console.print(
                f"  - {f['title']:<40} {f['old_library_path']:<60} -> {f['new_library_path']}"
            )
        if len(data.get("pending", [])) > 20:
            console.print(f"  ...and {len(data['pending']) - 20} more")
    else:
        console.print(f"[green]Applied rewrites:[/green] {data.get('rewrites_applied', 0)}")
    unresolved = data.get("unresolved", [])
    if unresolved:
        console.print(
            f"\n[yellow]Unresolved (file no longer in library/):[/yellow] {len(unresolved)}"
        )
        for u in unresolved[:10]:
            console.print(f"  - {u['title']:<40} (searched for: {u['filename_searched']})")
    errors = data.get("error_details", [])
    if errors:
        console.print(f"\n[red]Errors:[/red] {len(errors)}")


@app.command(name="kb-repair-digest-titles")
def kb_repair_digest_titles(
    slug: str = typer.Option("", "--slug", help="KB slug; omit to scan every KB"),
    apply: bool = typer.Option(False, "--apply", help="Apply retitles (default is dry-run preview)"),
) -> None:
    """Recover REAL headlines for digest wiki pages titled "Digest: <filename>".

    Ingest before 2026-07-07 titled digests with their URL-slug filename,
    making them unsearchable + unrecognizable in the wiki. This reads the real
    headline from each digest's library source file and rewrites the wiki
    title. Idempotent (pages already carrying a real title are skipped).

    Default is dry-run — pass --apply to write through update_article
    (contract-gated, auto-versioned)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    qs = f"?dry_run={'false' if apply else 'true'}"
    path = (
        f"/api/kb/{slug}/repair-digest-titles{qs}"
        if slug else
        f"/api/kb/repair-digest-titles{qs}"
    )
    data = _post(path, {}, timeout=600)
    if "error" in data:
        console.print(f"[red]Error:[/red] {data['error']}")
        raise typer.Exit(1)
    console.print(f"[bold]Scanned:[/bold] {data.get('scanned', 0)}")
    if data.get("dry_run"):
        console.print(f"[yellow]Pending retitles:[/yellow] {data.get('retitles_pending', 0)}")
        for f in data.get("pending", [])[:20]:
            console.print(f"  - {f['old_title'][:38]:<38} -> {f['new_title'][:52]}")
        if len(data.get("pending", [])) > 20:
            console.print(f"  ...and {len(data['pending']) - 20} more")
    else:
        console.print(f"[green]Applied retitles:[/green] {data.get('retitles_applied', 0)}")
    errors = data.get("error_details", [])
    if errors:
        console.print(f"\n[red]Errors:[/red] {len(errors)}")


@app.command(name="kb-migrate-wiki-articles")
def kb_migrate_wiki_articles(
    slug: str = typer.Option("", "--slug", help="KB slug; omit to scan every KB"),
    apply: bool = typer.Option(False, "--apply", help="Apply moves (default is dry-run preview)"),
) -> None:
    """Move wiki articles to ``wiki/{taxonomy_path}/{title}.md`` based on
    frontmatter — the scope-2 structure refactor from the 2026-04-27 wiki
    classification overhaul.

    Run AFTER ``kb-repair-classifications --apply`` (taxonomy_path correct),
    ``kb-reorganize --execute`` (library matches), and
    ``kb-repair-library-paths --apply`` (frontmatter library_paths correct).

    Skips synthesis/, decisions/, projects/{slug}/ flat-exception subdirs.
    Backlinks unaffected. Idempotent."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    qs = f"?dry_run={'false' if apply else 'true'}"
    path = (
        f"/api/kb/{slug}/migrate-wiki-articles{qs}"
        if slug else
        f"/api/kb/migrate-wiki-articles{qs}"
    )
    data = _post(path, {}, timeout=600)
    if "error" in data:
        console.print(f"[red]Error:[/red] {data['error']}")
        raise typer.Exit(1)
    console.print(f"[bold]Scanned:[/bold] {data.get('scanned', 0)}")
    if data.get("dry_run"):
        console.print(f"[yellow]Pending moves:[/yellow] {data.get('moves_pending', 0)}")
        for m in data.get("pending", [])[:20]:
            console.print(f"  - {m['title']:<40} {m['old_path']:<60} -> {m['new_path']}")
        if len(data.get("pending", [])) > 20:
            console.print(f"  ...and {len(data['pending']) - 20} more")
    else:
        console.print(f"[green]Applied moves:[/green] {data.get('moves_applied', 0)}")
    skipped = data.get("skipped", [])
    if skipped:
        console.print(f"\n[yellow]Skipped (deliberate or no usable taxonomy):[/yellow] {len(skipped)}")
        for s in skipped[:10]:
            console.print(f"  - {s['title']:<40} reason={s['reason']}")
    collisions = data.get("collisions", [])
    if collisions:
        console.print(f"\n[red]Collisions (target already exists):[/red] {len(collisions)}")
        for c in collisions[:10]:
            console.print(f"  - target {c.get('target', '?')}")
    errors = data.get("error_details", [])
    if errors:
        console.print(f"\n[red]Errors:[/red] {len(errors)}")


@app.command(name="kb-migrate-to-taxonomy")
def kb_migrate_to_taxonomy(
    slug: str = typer.Option("", "--slug", help="KB slug; omit to scan every KB"),
    apply: bool = typer.Option(False, "--apply", help="Apply migration (default is dry-run preview)"),
    no_llm: bool = typer.Option(False, "--no-llm", help="Skip LLM reclassification — only deterministic fixes"),
    limit: int = typer.Option(0, "--limit", help="Cap LLM-requiring articles per run (0 = no cap)"),
    no_follow: bool = typer.Option(False, "--no-follow", help="With --apply: queue the job and return immediately (don't poll)"),
) -> None:
    """Run the full scope-2 taxonomy migration end-to-end.

    Single-command orchestrator that runs all four phases sequentially:

      1. ``repair_classifications`` — Problems A + B (entity_type fixes
         + LLM source-deepening for source_summary at L1).
      2. ``reorganize_library`` — physical move of library/ files to
         ``library/{taxonomy_path}/{filename}``.
      3. ``repair_library_paths`` — Problem C (rewrite phantom
         ``library_path`` frontmatter to vault-relative absolute form).
      4. ``migrate_wiki_articles`` — physical move of wiki articles to
         ``wiki/{taxonomy_path}/{title}.md`` (scope-2 structure).

    Defaults to dry-run — pass ``--apply`` to execute. Idempotent —
    re-running after fixing an issue is safe.

    **--apply runs as a background job.** The CLI fires the job and
    polls the JobRegistry for live progress. Press Ctrl-C to detach
    (the job keeps running). Reattach later with
    ``agntspace job-status <job_id>`` or cancel with
    ``agntspace job-cancel <job_id>``. ``--no-follow`` queues and exits."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    qp = []
    qp.append(f"dry_run={'false' if apply else 'true'}")
    if no_llm:
        qp.append("use_llm=false")
    if limit > 0:
        qp.append(f"limit={limit}")
    qs = "?" + "&".join(qp)
    path = (
        f"/api/kb/{slug}/migrate-to-taxonomy{qs}"
        if slug else
        f"/api/kb/migrate-to-taxonomy{qs}"
    )

    if not apply:
        # Dry-run is synchronous (fast preview). Same shape as before.
        data = _post(path, {}, timeout=300)
        _render_taxonomy_migration_report(data)
        return

    # Apply mode: kick off async job, then poll.
    queued = _post(path, {}, timeout=30)
    if "error" in queued:
        console.print(f"[red]Error:[/red] {queued['error']}")
        raise typer.Exit(1)
    job_id = queued.get("job_id")
    if not job_id:
        console.print(f"[red]Error:[/red] Server did not return a job_id: {queued}")
        raise typer.Exit(1)
    console.print(
        f"[green]Migration queued[/green] "
        f"[cyan]job_id={job_id}[/cyan] kind={queued.get('kind', 'kb_migrate_to_taxonomy')}"
    )
    if no_follow:
        console.print(
            f"[dim]Detached. Reattach with:[/dim] agntspace job-status {job_id}"
        )
        return
    try:
        _follow_job(base, job_id, render_terminal=_render_taxonomy_migration_report)
    except KeyboardInterrupt:
        console.print(
            f"\n[yellow]Detached.[/yellow] "
            f"Reattach: agntspace job-status {job_id}"
        )


def _render_taxonomy_migration_report(data: dict) -> None:
    """Pretty-print the per-phase migration report — same shape whether
    the source is a dry-run dict or the result of a completed background
    job. Tolerates partial results (cancelled / failed)."""
    if data.get("error"):
        console.print(f"[red]Error:[/red] {data['error']}")
    summary = data.get("summary") or {}
    console.print(f"[bold]Scanned:[/bold] {summary.get('scanned', 0)} articles")
    if data.get("dry_run"):
        console.print(
            f"[yellow]Total changes pending across all phases:[/yellow] "
            f"{summary.get('changes_pending', 0)}"
        )
    else:
        console.print(
            f"[green]Total changes applied across all phases:[/green] "
            f"{summary.get('changes_applied', 0)}"
        )
    if summary.get("errors"):
        console.print(f"[red]Errors:[/red] {summary['errors']}")
    if data.get("cancelled"):
        completed = summary.get("phases_completed", len(data.get("phases", [])))
        console.print(f"[yellow]Cancelled after {completed} of 5 phases.[/yellow]")
    console.print()
    for phase in data.get("phases", []):
        name = phase.get("name", "?")
        result = phase.get("result", {})
        if "error" in result:
            console.print(f"  [red]X[/red] {name}: {result['error']}")
            continue
        if name == "rename_source_summary_to_digest":
            console.print(
                f"  [cyan]0.[/cyan] {name}: scanned {result.get('scanned', 0)}, "
                f"{'pending ' + str(result.get('renames_pending', 0)) if data.get('dry_run') else 'applied ' + str(result.get('renames_applied', 0))}"
            )
        elif name == "repair_classifications":
            console.print(
                f"  [cyan]1.[/cyan] {name}: scanned {result.get('scanned', 0)}, "
                f"{'pending ' + str(result.get('fixes_pending', 0)) if data.get('dry_run') else 'applied ' + str(result.get('fixes_applied', 0))}"
            )
        elif name == "reorganize_library":
            if "per_kb" in result:
                total_moves = sum(
                    len(k.get("moves", [])) if data.get("dry_run") else k.get("executed", 0)
                    for k in result["per_kb"]
                )
                console.print(
                    f"  [cyan]2.[/cyan] {name}: {len(result['per_kb'])} KB(s), "
                    f"{'pending ' + str(total_moves) if data.get('dry_run') else 'executed ' + str(total_moves)} file moves"
                )
            else:
                count = len(result.get("moves", [])) if data.get("dry_run") else result.get("executed", 0)
                console.print(
                    f"  [cyan]2.[/cyan] {name}: "
                    f"{'pending ' + str(count) if data.get('dry_run') else 'executed ' + str(count)} file moves"
                )
        elif name == "repair_library_paths":
            console.print(
                f"  [cyan]3.[/cyan] {name}: scanned {result.get('scanned', 0)}, "
                f"{'pending ' + str(result.get('rewrites_pending', 0)) if data.get('dry_run') else 'applied ' + str(result.get('rewrites_applied', 0))}, "
                f"unresolved {result.get('unresolved_count', 0)}"
            )
        elif name == "migrate_wiki_articles":
            console.print(
                f"  [cyan]4.[/cyan] {name}: scanned {result.get('scanned', 0)}, "
                f"{'pending ' + str(result.get('moves_pending', 0)) if data.get('dry_run') else 'applied ' + str(result.get('moves_applied', 0))}, "
                f"collisions {result.get('collisions_count', 0)}"
            )


def _follow_job(base: str, job_id: str, *, render_terminal=None) -> None:
    """Poll /api/jobs/{job_id} and print live progress until terminal.

    ``render_terminal``: optional callable invoked with the result dict
    when the job completes — used to render kind-specific summaries.

    Carriage-return line refresh, no rich progress bar (works inside
    subprocess captures, docker logs, SSH sessions).
    """
    import sys
    import time

    bar_width = 24
    while True:
        data = _get(f"/api/jobs/{job_id}")
        if not data:
            console.print(f"\n[red]Job not found:[/red] {job_id}")
            return
        if isinstance(data, dict) and data.get("detail") and "state" not in data:
            console.print(f"\n[red]{data['detail']}[/red]")
            return
        state = data.get("state", "?")
        phase = data.get("phase", "") or "—"
        processed = data.get("processed", 0)
        total = data.get("total", 0)
        ratio = data.get("progress_ratio", 0.0) or 0.0
        eta = data.get("eta_s")
        eta_s = f"ETA {int(eta)}s" if isinstance(eta, (int, float)) else "ETA —"
        filled = int(bar_width * ratio) if total else 0
        bar = "#" * filled + "-" * (bar_width - filled)
        line = (
            f"[{bar}] {processed}/{total or '?'}  "
            f"{state}  {eta_s}  [{phase[:60]}]"
        )
        sys.stdout.write("\r" + line.ljust(120))
        sys.stdout.flush()

        if state in {"completed", "failed", "cancelled"}:
            sys.stdout.write("\n")
            sys.stdout.flush()
            if state == "completed":
                console.print(f"[bold green]Completed[/bold green]  job_id={job_id}")
            elif state == "cancelled":
                console.print(f"[yellow]Cancelled[/yellow]  job_id={job_id}")
            else:
                console.print(
                    f"[red]Failed[/red]  job_id={job_id}  reason={data.get('error', 'unknown')}"
                )
            if render_terminal is not None:
                result = data.get("result") or {}
                if result:
                    console.print()
                    render_terminal(result)
            return
        time.sleep(1.0)


@app.command(name="job-status")
def job_status_cmd(
    job_id: str = typer.Argument(..., help="Job id returned by an async-job command"),
    follow: bool = typer.Option(True, "--follow/--no-follow", help="Poll until terminal (default) or print snapshot once"),
) -> None:
    """Get the status of a background job — or follow it until done."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    if not follow:
        data = _get(f"/api/jobs/{job_id}")
        if not data or (data.get("detail") and "state" not in data):
            console.print(f"[red]Job not found:[/red] {job_id}")
            raise typer.Exit(1)
        console.print(
            f"[bold]{data.get('kind', '?')}[/bold] {job_id}  "
            f"state={data.get('state', '?')}  "
            f"phase={data.get('phase') or '—'}  "
            f"{data.get('processed', 0)}/{data.get('total', 0)}"
        )
        if data.get("error"):
            console.print(f"[red]Error:[/red] {data['error']}")
        return
    try:
        _follow_job(base, job_id)
    except KeyboardInterrupt:
        console.print("\n[yellow]Detached.[/yellow]")


@app.command(name="job-cancel")
def job_cancel_cmd(
    job_id: str = typer.Argument(..., help="Job id to cancel"),
) -> None:
    """Request cooperative cancellation of a background job. The worker
    exits cleanly at its next checkpoint, leaving the vault in a
    coherent state."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _delete(f"/api/jobs/{job_id}")
    if not data or "error" in data:
        msg = (data or {}).get("error", "no response")
        console.print(f"[red]Error:[/red] {msg}")
        raise typer.Exit(1)
    if data.get("cancelled"):
        console.print(f"[yellow]Cancel requested[/yellow]  job_id={job_id}")
    else:
        console.print(
            f"[dim]Could not cancel[/dim]  job_id={job_id}  "
            f"state={data.get('state', '?')}"
        )


@app.command(name="job-list")
def job_list_cmd(
    kind: str = typer.Option("", "--kind", help="Filter by job kind (e.g. kb_migrate_to_taxonomy)"),
    active: bool = typer.Option(False, "--active", help="Only show running/pending jobs"),
    limit: int = typer.Option(20, "--limit", help="Max jobs to show"),
) -> None:
    """List recent background jobs — newest first."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    if active:
        data = _get("/api/jobs/active")
    else:
        qs = []
        if limit:
            qs.append(f"limit={limit}")
        if kind:
            qs.append(f"kind={kind}")
        path = "/api/jobs" + ("?" + "&".join(qs) if qs else "")
        data = _get(path)
    if not data:
        console.print("[red]Could not reach /api/jobs[/red]")
        raise typer.Exit(1)
    jobs = data.get("jobs", [])
    if not jobs:
        console.print("[dim]No jobs.[/dim]")
        return
    for j in jobs:
        ratio = j.get("progress_ratio", 0.0)
        pct = f"{int(ratio * 100):>3d}%"
        console.print(
            f"  {j.get('job_id', '?'):<12} "
            f"{j.get('kind', '?'):<28} "
            f"{j.get('state', '?'):<10} "
            f"{pct} "
            f"[dim]{j.get('phase') or ''}[/dim]"
        )


@app.command(name="kb-layout")
def kb_layout(
    slug: str = typer.Argument(..., help="KB slug"),
    set_to: str = typer.Option("", "--set", help="New layout: thematic | type-date | flat"),
) -> None:
    """Get or change the library layout for a KB.

    Without ``--set``, prints the current layout. With ``--set`` writes it
    to SCHEMA.md. Does NOT move existing files — run ``agntspace kb-reorganize``
    to apply the new layout to library/.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    if not set_to:
        data = _get(f"/api/kb/{slug}/library/layout")
        console.print(f"Current layout for [cyan]{slug}[/cyan]: [bold]{data.get('layout')}[/bold]")
        return
    data = _put(f"/api/kb/{slug}/library/layout", {"layout": set_to})
    console.print(f"[green]Layout changed:[/green] {data.get('previous')} -> [bold]{data.get('layout')}[/bold]")
    console.print("  Existing files were not moved. Run [bold]agntspace kb-reorganize " + slug + "[/bold] to apply.")


@app.command(name="kb-reorganize")
def kb_reorganize(
    slug: str = typer.Argument(..., help="KB slug"),
    execute: bool = typer.Option(False, "--execute", help="Execute the moves (omit for dry-run preview)"),
) -> None:
    """Reorganize a KB's library/ to match its current layout setting.

    Defaults to dry-run: shows the proposed moves without touching disk.
    Add ``--execute`` to actually move files. Per-file activity events
    are emitted; existing files are never overwritten (collisions become
    errors).
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _post(f"/api/kb/{slug}/library/reorganize", {"dry_run": not execute})
    layout = data.get("layout", "?")
    moves = data.get("moves", [])
    console.print(f"Layout: [bold]{layout}[/bold]")
    if not moves:
        console.print("[green]Already organized — nothing to move.[/green]")
        return
    if not execute:
        console.print(f"\n[yellow]Dry-run:[/yellow] {len(moves)} file(s) would move")
    else:
        executed = data.get("executed", 0)
        errors = data.get("errors", [])
        console.print(f"\n[green]Executed:[/green] {executed} / {len(moves)} move(s)")
        if errors:
            console.print(f"[red]Errors ({len(errors)}):[/red]")
            for err in errors[:10]:
                console.print(f"  - {err.get('file', '?')}: {err.get('reason', '?')}")
    table = Table(title="Moves" if execute else "Proposed moves")
    table.add_column("From", style="dim")
    table.add_column("To", style="cyan")
    table.add_column("Fallback", style="yellow")
    for m in moves[:50]:
        table.add_row(m.get("from", ""), m.get("to", ""), m.get("fallback_reason", "") or "-")
    console.print(table)
    if len(moves) > 50:
        console.print(f"  … and {len(moves) - 50} more")
    if not execute and moves:
        console.print(f"\n  Run [bold]agntspace kb-reorganize {slug} --execute[/bold] to apply.")


@app.command(name="kb-language-drift")
def kb_language_drift(
    slug: str = typer.Option("", help="Restrict to one KB slug (default: all KBs)"),
    reingest: bool = typer.Option(False, "--reingest", help="Actually re-ingest drifted sources (omit for dry-run)"),
) -> None:
    """List (or re-ingest) source pages whose recorded language policy
    no longer matches the current effective policy.

    Spec §19 item 3 — after changing a language policy at any layer (config,
    skill, SCHEMA, or frontmatter), use this to find pages that were written
    under the old policy and optionally re-process them.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)

    if reingest:
        params = f"?slug={slug}" if slug else ""
        data = _post(f"/api/kb/language-drift/reingest{params}", {})
        console.print(f"[green]Drifted sources:[/green] {data.get('drifted_count', 0)}")
        console.print(f"[green]Re-queued:[/green] {data.get('requeued', 0)}")
        kbs = data.get("kbs_ingested", [])
        if kbs:
            console.print(f"[green]Re-ingested KBs:[/green] {', '.join(kbs)}")
        errors = data.get("errors", [])
        if errors:
            console.print(f"[red]Errors ({len(errors)}):[/red]")
            for err in errors[:10]:
                console.print(f"  - {err}")
        return

    # Dry run — just list drifted pages
    params = {"slug": slug} if slug else None
    data = _get("/api/kb/language-drift", params=params)
    drifted = data.get("drifted", [])
    scanned = data.get("scanned", 0)
    if not drifted:
        console.print(f"[green]No drifted sources.[/green] Scanned {scanned} source page(s).")
        return
    table = Table(title=f"Language policy drift ({len(drifted)} / {scanned} scanned)")
    table.add_column("KB", style="cyan")
    table.add_column("Source")
    table.add_column("Recorded", style="dim")
    table.add_column("Current", style="green")
    for entry in drifted:
        rec = entry.get("recorded", {})
        cur = entry.get("current", {})
        table.add_row(
            entry.get("kb", ""),
            entry.get("source", ""),
            f"{rec.get('output_lang', '')}/{rec.get('policy', '')} ({rec.get('source', '')})",
            f"{cur.get('output_lang', '')}/{cur.get('policy', '')} ({cur.get('source', '')})",
        )
    console.print(table)
    console.print("\n  Run [bold]agntspace kb-language-drift --reingest[/bold] to re-process them.")


# ═══════════════════════════════════════════
# MEMORY
# ═══════════════════════════════════════════


@app.command()
def memory(
    generate: bool = typer.Option(False, help="Generate today's memory"),
    compact: bool = typer.Option(False, help="Run temporal compaction"),
    layer: str = typer.Option(
        "",
        help="With --compact, run only the named layer (week/month/quarter/year/longterm). "
             "Empty = compact all layers bottom-up.",
    ),
) -> None:
    """Show permanent memory, or generate/compact.

    ``--compact`` runs full bottom-up compaction (assembles MEMORY.md).
    ``--compact --layer week`` runs ONE layer synchronously — handy for
    debugging or for the curator workflow ("compact just this layer
    after I edited its source data").
    """
    base = _get_base_url()
    if not _check_server(base):
        return
    if generate:
        data = _post("/api/memory/generate", timeout=120)
        console.print(f"[green]Generated:[/green] {data.get('path', '?')}")
        return
    if compact:
        valid = ("week", "month", "quarter", "year", "longterm")
        if layer and layer not in valid:
            console.print(
                f"[red]Invalid layer:[/red] {layer}. Must be one of: {', '.join(valid)}"
            )
            raise typer.Exit(code=2)
        params: dict | None = {"layer": layer} if layer else None
        # Single-layer is fast (~5s); full bottom-up cascade can take 60s+.
        timeout = 60 if layer else 180
        data = _post("/api/memory/compact", params=params, timeout=timeout)
        scope = layer if layer else "all layers"
        console.print(f"[green]Compacted[/green] ({scope}). {data.get('status', '')}")
        return
    data = _get("/api/memory/permanent/read")
    if data.get("content"):
        console.print(data["content"])
    else:
        console.print("[dim]No permanent memory yet.[/dim]")


@app.command(name="memory-archives")
def memory_archives(
    layer: str = typer.Option(
        "week",
        help="Archive layer: week / month / quarter / year (longterm has no archives).",
    ),
    limit: int = typer.Option(20, help="Max archives to show, newest first."),
) -> None:
    """List archived period summaries for a memory layer.

    Memory compaction produces both a rolling summary (the current
    ``summaries/<layer>.md``) AND a dated archive file
    (``summaries/<layer>/<period>.md``). This command lists the
    archives — the permanent record of what each period contained.

    Periods: week=YYYY-Www, month=YYYY-MM, quarter=YYYY-Qn, year=YYYY.
    """
    base = _get_base_url()
    if not _check_server(base):
        return
    valid = ("week", "month", "quarter", "year")
    if layer not in valid:
        console.print(
            f"[red]Invalid layer:[/red] {layer}. Must be one of: {', '.join(valid)}. "
            f"(longterm has no archives.)"
        )
        raise typer.Exit(code=2)
    data = _get(f"/api/memory/archives/{layer}", {"limit": limit})
    items = data.get("items", []) if isinstance(data, dict) else []
    if not items:
        console.print(f"[dim]No archives yet for layer '{layer}'.[/dim]")
        return
    console.print(f"\n[bold]Memory archives — {layer} (newest first)[/bold]")
    for entry in items:
        period = entry.get("period", "?")
        date = entry.get("date", "")
        size = entry.get("size", 0)
        suffix = f" — {date}" if date else ""
        console.print(f"  {period:<14} {size:>6} bytes{suffix}")
    total = data.get("total", len(items)) if isinstance(data, dict) else len(items)
    has_more = data.get("has_more", False) if isinstance(data, dict) else False
    if has_more:
        console.print(
            f"\n[dim]Showing {total} of more. Pass --limit N for more.[/dim]"
        )
    console.print()


@app.command(name="memory-archive-read")
def memory_archive_read(
    layer: str = typer.Argument(..., help="Layer: week / month / quarter / year."),
    period: str = typer.Argument(
        ...,
        help="Period label. week=YYYY-Www (e.g. 2026-W15), month=YYYY-MM, "
             "quarter=YYYY-Qn (e.g. 2026-Q2), year=YYYY.",
    ),
) -> None:
    """Print a specific memory archive file."""
    base = _get_base_url()
    if not _check_server(base):
        return
    valid = ("week", "month", "quarter", "year")
    if layer not in valid:
        console.print(
            f"[red]Invalid layer:[/red] {layer}. Must be one of: {', '.join(valid)}."
        )
        raise typer.Exit(code=2)
    data = _get(f"/api/memory/archives/{layer}/{period}")
    if not data.get("exists"):
        console.print(
            f"[dim]No archive at {layer}/{period}. "
            f"Run `agntspace memory-archives --layer {layer}` to see what's available.[/dim]"
        )
        raise typer.Exit(code=1)
    date = data.get("date", "")
    model = data.get("model", "")
    header = f"\n[bold]{layer} archive — {period}[/bold]"
    if date or model:
        meta = " · ".join(filter(None, [date, f"model: {model}" if model else ""]))
        header += f"\n[dim]{meta}[/dim]"
    console.print(header)
    console.print(data.get("content", ""))
    console.print()


@app.command(name="stale-claims")
def stale_claims(
    threshold_months: int = typer.Option(
        6,
        help="Minimum age in months for 'stale'. Default 6 — the "
             "knowledge-rots window. Set 0 to list every (as of YYYY-MM) "
             "marker regardless of age.",
    ),
    limit: int = typer.Option(
        50,
        help="Max claims to show, oldest first. Set 0 for unlimited.",
    ),
) -> None:
    """List wiki claims with `(as of YYYY-MM)` markers older than N months.

    Wiki articles carry inline recency markers next to date-sensitive
    claims (financials, headcount, product status, etc.). This command
    surfaces the ones that have crossed the staleness threshold so you
    can review what knowledge has gone stale.

    Future iterations will auto-re-research one per day via heartbeat
    (P3.7 in plan-performance-roadmap.md); today the action is yours.
    """
    base = _get_base_url()
    if not _check_server(base):
        return
    if threshold_months < 0:
        console.print("[red]threshold_months must be >= 0[/red]")
        raise typer.Exit(code=2)
    data = _get(
        "/api/research/stale-claims",
        {"threshold_months": threshold_months, "limit": limit},
    )
    if not isinstance(data, dict):
        console.print("[red]Unexpected response shape from /stale-claims.[/red]")
        raise typer.Exit(code=1)
    items = data.get("items", [])
    if not items:
        msg = (
            f"[dim]No stale claims at threshold {threshold_months} months.[/dim]"
            if threshold_months > 0
            else "[dim]No (as of YYYY-MM) markers found in wiki articles.[/dim]"
        )
        console.print(msg)
        return
    scope = "all markers" if threshold_months == 0 else f">= {threshold_months} months old"
    console.print(f"\n[bold]Stale claims ({scope})[/bold]  · {len(items)} shown")
    for claim in items:
        label = claim.get("marker_label", "?")
        age = claim.get("age_months", 0)
        path = claim.get("article_path", "?").replace("\\", "/")
        line_no = claim.get("line_number", 0)
        line = claim.get("line_text", "")
        source = claim.get("marker_source", "")
        source_suffix = f"  [dim]source: {source}[/dim]" if source else ""
        # Truncate long line text for terminal display.
        snippet = line if len(line) <= 100 else line[:97] + "..."
        console.print(
            f"  [yellow]{label}[/yellow] ({age:>2}mo)  "
            f"[dim]{path}:{line_no}[/dim]{source_suffix}"
        )
        console.print(f"    {snippet}")
    if data.get("has_more"):
        console.print(
            f"\n[dim]Showing {len(items)} oldest. Pass --limit N for more.[/dim]"
        )
    console.print()


# ═══════════════════════════════════════════
# COSTS
# ═══════════════════════════════════════════


def _print_prompt_cache_report(rep: dict) -> None:
    """The /costs "Prompt cache" tab as text (ARMS Phase 5)."""
    console.print(f"\n[bold]Prompt cache ({rep.get('days', 30)} days)[/bold]")
    if not rep.get("calls"):
        console.print("  No cloud chat calls in this period, so there is nothing to measure.")
        return

    def verdict(saving: float) -> str:
        return f"would have saved ${saving:.3f}" if saving > 0 else f"would have cost ${-saving:.3f} more"

    console.print(
        f"  {rep['calls']} chat calls in {rep['conversations']} conversations spent "
        f"${rep['actual_usd']:.3f} on the cached part of the prompt."
    )
    console.print(f"  Keeping the cache warm ({rep['pings']} pings) {verdict(rep['keep_warm_saving_usd'])}.")
    if rep.get("extended_applies"):
        console.print(f"  The 1-hour cache {verdict(rep['extended_saving_usd'])}.")
    for life in rep.get("lifetimes") or []:
        hours = life["longest_hit_gap_seconds"] / 3600
        promised = f"{life['guaranteed_seconds'] // 60} min promised" if life.get("guaranteed_seconds") else "no promise"
        console.print(f"  {life['model']}: cache seen to last {hours:.1f} h ({promised})")


artifacts_app = typer.Typer(help="Search, save and print project deliverables.")
app.add_typer(artifacts_app, name="artifacts")


@artifacts_app.command("list")
def artifacts_list(
    q: str = typer.Option("", help="Search titles, filenames and projects"),
    project: str = typer.Option("", help="Project slug"),
    kind: str = typer.Option("", help="File extension, e.g. html or pdf"),
    offset: int = typer.Option(0, min=0),
    limit: int = typer.Option(50, min=1, max=200),
) -> None:
    """Return items and the full matching total as JSON."""
    import json

    typer.echo(json.dumps(_get("/api/artifacts", {"q": q, "project": project, "kind": kind,
                                                "offset": offset, "limit": limit}), ensure_ascii=False, indent=2))


@artifacts_app.command("save")
def artifacts_save(
    project: str = typer.Argument(..., help="Existing project slug"),
    file: Path = typer.Argument(..., exists=True, dir_okay=False, help="Self-contained UTF-8 HTML file"),
    title: str = typer.Option(..., help="Artifact title"),
) -> None:
    """Save HTML as a new project output; never overwrite an existing file."""
    import json

    if file.stat().st_size > 512 * 1024:
        raise typer.BadParameter("HTML must be at most 512 KB")
    typer.echo(json.dumps(_post("/api/artifacts", {"project": project, "title": title,
                                                 "content": file.read_text(encoding="utf-8")}), ensure_ascii=False, indent=2))


@artifacts_app.command("pdf")
def artifacts_pdf(project: str, filename: str) -> None:
    """Print an existing HTML artifact to a new PDF in the same project."""
    import json

    typer.echo(json.dumps(_post("/api/artifacts/pdf", {"project": project, "filename": filename},
                               timeout=60), ensure_ascii=False, indent=2))


@artifacts_app.command("download")
def artifacts_download(project: str, filename: str, destination: Path) -> None:
    """Download an artifact to a new local file; refuse to replace a file."""
    import httpx

    with httpx.stream("GET", f"{_get_base_url()}/api/artifacts/file",
                      params={"project": project, "filename": filename},
                      headers=_auth_headers(), timeout=60, verify=_http_verify()) as response:
        response.raise_for_status()
        with destination.open("xb") as target:
            for chunk in response.iter_bytes():
                target.write(chunk)
    typer.echo(str(destination))


@app.command("skill-costs")
def skill_costs_cmd(
    days: int = typer.Option(30, min=1, max=366, help="Spend window in days"),
    review: bool = typer.Option(False, "--review", help="Create unused-skill retirement proposals; archives nothing"),
    as_json: bool = typer.Option(False, "--json", help="Print the complete report as JSON"),
) -> None:
    """Skill spend, shared calls, unused skills and retirement review."""
    import json

    if not _check_server(_get_base_url()):
        return
    review_result = _post("/api/costs/skills/review", {}) if review else None
    report = _get("/api/costs/skills", {"days": days})
    if review_result is not None:
        report["review"] = review_result
    if as_json:
        typer.echo(json.dumps(report, ensure_ascii=False, indent=2))
        return
    if review_result is not None:
        console.print(json.dumps(review_result, ensure_ascii=False), markup=False)
    table = Table(title=f"Skill spend ({days} days)")
    for label in ("Skill / shared group", "Calls", "USD"):
        table.add_column(label)
    for row in report["items"]:
        table.add_row(" + ".join(row["skills"]), str(row["calls"]), f"{row['cost_usd']:.4f}")
    console.print(table)
    console.print(f"Unattributed: ${report['unattributed_cost_usd']:.4f}. Shared groups are counted once.")
    console.print(f"No recorded uses: {report['unused_total']}; unknown usage: {report['usage_unknown_total']}.")
    for row in report["unused"]:
        console.print(f"  {row['name']}", markup=False)
    console.print("Review retirement proposals: agntspace proposals list --kind stale_skill")


@app.command()
def costs(
    days: int = typer.Option(7, help="Period in days"),
    show_cache: bool = typer.Option(False, "--cache", help="Also show the prompt-cache replay of the last 30 days"),
) -> None:
    """Show cost tracking summary."""
    base = _get_base_url()
    if not _check_server(base):
        return
    data = _get("/api/costs", {"days": days})
    budget = _get("/api/costs/budget")
    console.print(f"\n[bold]Cost Summary ({days} days)[/bold]")
    console.print(f"  Total: ${data.get('total_cost', 0):.2f}  |  Requests: {data.get('total_requests', 0)}")
    console.print(f"  Today: ${budget.get('daily_cost', 0):.2f} / ${budget.get('daily_budget', 10):.2f}")
    console.print(f"  Month: ${budget.get('monthly_cost', 0):.2f} / ${budget.get('monthly_budget', 100):.2f}")
    # The share the sidebar's usage bar shows: cache reads over the whole prompt.
    try:
        cache = _get("/api/costs/cache-stats", {"days": 1})
    except Exception as exc:
        console.print(f"  Cache: could not be read ({exc})")
    else:
        if cache.get("total_input_tokens"):
            console.print(f"  Cache: {cache.get('total_hit_ratio', 0) * 100:.0f}% of the prompt read from the cache (last 24 h)")
    by_model = data.get("by_model", {})
    if by_model:
        console.print("\n  By model:")
        for model, info in by_model.items():
            console.print(f"    {model}: ${info['cost']:.2f} ({info['requests']} calls)")
    if show_cache:
        _print_prompt_cache_report(_get("/api/costs/prompt-cache", {"days": 30}))
    console.print()


@app.command("thread-cache")
def thread_cache_cli(conversation_id: str = typer.Argument(..., help="Conversation id")) -> None:
    """Whether a conversation's cached prompt is warm, and what the next message costs (ARMS Phase 5)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _get(f"/api/conversations/{conversation_id}/cache")
    state = data.get("state")
    if state == "none":
        why = "a local model, nothing is paid" if data.get("reason") == "local_model" else "no cloud call yet"
        console.print(f"No prompt cache to report ({why}).")
        return
    words = {"warm": "warm", "likely_warm": "may still be warm", "cold": "cold"}.get(state, state)
    console.print(f"Cache {words} ({data.get('model')}), last call {data.get('age_seconds', 0) // 60} min ago.")
    if state == "warm":
        console.print(f"  Guaranteed for {data.get('seconds_left', 0) // 60} more min.")
    console.print(
        f"  Next message: about ${data.get('resume_cost_warm_usd', 0):.3f} while cached, "
        f"${data.get('resume_cost_cold_usd', 0):.3f} once cold ({data.get('prefix_tokens', 0):,} tokens)."
    )


@app.command("skill-notes")
def skill_notes_cli(
    skill: str = typer.Argument(..., help="Skill name"),
    add: str = typer.Option(None, "--add", help="Park a fix on the skill's backlog"),
    dismiss: int = typer.Option(None, "--dismiss", help="Dismiss an open note by its id"),
    apply: bool = typer.Option(False, "--apply", help="Draft one revision of the skill from every open note, for review"),
) -> None:
    """A skill's fix backlog (ARMS Phase 5, like /note in the chat): list, add,
    dismiss, or apply all as one revision you review in the proposals inbox."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        if add:
            note = _post(f"/api/skills/{skill}/notes", {"note": add})
            console.print(f"Noted (#{note['id']}): {_console_safe(note['note'])}")
        if dismiss is not None:
            _delete(f"/api/skills/{skill}/notes/{dismiss}")
            console.print(f"Dismissed note #{dismiss}.")
        if apply:
            res = _post(f"/api/skill-revisions/{skill}", {}, timeout=300)
            console.print(
                f"Drafted a revision applying {res.get('notes', 0)} notes. Review it in the proposals inbox: "
                f"agntspace proposals (id {res.get('proposal_id')})."
            )
        data = _get(f"/api/skills/{skill}/notes")
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Refused:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    items = data.get("items") or []
    if not items:
        console.print(f"No notes on {skill}.")
        return
    console.print(f"Notes on {skill} ({data.get('open', 0)} open):")
    for n in items:
        where = "  [in the pending revision]" if n.get("status") == "proposed" else ""
        console.print(f"  #{n['id']}  {_console_safe(n['note'])}{where}", markup=False)
    if data.get("revision"):
        console.print(f"A revision is waiting for review: {data['revision']['proposal_id']}")


@app.command("calibrate")
def calibrate_cli(
    claim: str = typer.Argument(..., help="What the agent got wrong"),
    truth: str = typer.Option("", "--truth", help="What is true instead"),
    skill: str = typer.Option("", "--skill", help="The skill it belongs to (default: the closest by meaning)"),
) -> None:
    """Calibrate (ARMS Phase 5, like /calibrate in the chat): mark a claim not
    true in memory, link the memories that state it, and note a fix on the skill."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        res = _post("/api/memory/calibrations", {"claim": claim, "truth": truth, "skill": skill}, timeout=120)
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Refused:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    console.print(f"Recorded as not true: {_console_safe(res['claim'])}", markup=False)
    if res.get("truth"):
        console.print(f"  True: {_console_safe(res['truth'])}", markup=False)
    links = res.get("linked_memories") or []
    console.print(f"  Linked {len(links)} memories" + (":" if links else " (no stored memory mentions it)."))
    for link in links:
        console.print(f"    {link['path']}", markup=False)
    if res.get("skill"):
        console.print(f"  Fix noted on {res['skill']} (note #{res.get('note_id')}); apply it with: agntspace skill-notes {res['skill']} --apply")
    else:
        console.print("  No skill was close enough to note a fix on; use --skill to choose one.")


@app.command("connector-discover")
def connector_discover_cli(
    app_name: str = typer.Argument(..., help="The app, e.g. Notion"),
    propose: bool = typer.Option(False, "--propose", help="File the options as a proposal in the inbox"),
) -> None:
    """Find how the agent could reach an app (ARMS Phase 6): built in, a CLI,
    an API or an MCP server, lightest first, with each one's cost per turn."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        res = _post("/api/connectors/discover", {"app": app_name, "propose": propose}, timeout=120)
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Refused:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    options = res.get("options") or []
    if not options:
        console.print(f"Nothing found for {_console_safe(res.get('app', app_name))}." if res.get("searched")
                      else "Web search is not available, and nothing is built in for this app.")
    for o in options:
        cost = f"about {o['weight_tokens']:,} tokens per turn" if o.get("weight_tokens") else "nothing in the prompt"
        flag = " (official)" if o.get("official") else ""
        console.print(f"  {o['label']}: {_console_safe(o['title'])}{flag}, {cost}", markup=False)
        if o.get("url"):
            console.print(f"    {o['url']}", markup=False)
    if res.get("search_error"):
        console.print(f"  Part of the search failed: {_console_safe(res['search_error'])}", markup=False)
    if propose:
        if res.get("proposal_id"):
            console.print(f"Filed as proposal {res['proposal_id']}; see it with: agntspace proposals")
        else:
            console.print(f"Not filed: {_console_safe(res.get('proposal_error') or 'no options')}", markup=False)


@app.command("connector-usage")
def connector_usage_cli(
    days: int = typer.Option(30, "--days", help="Window in days"),
) -> None:
    """Token use per outside app (ARMS Phase 6): tools, tokens per prompt,
    tokens over the window, and calls the agent made to each."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    res = _get("/api/connectors/usage", {"days": days}, timeout=60)
    items = res.get("items") or []
    console.print(f"Last {res.get('window_days', days)} days, {res.get('llm_calls', 0):,} LLM calls.", markup=False)
    if not items:
        console.print("No outside apps are set up.")
    for row in items:
        calls = f"{row['calls']:,} calls" if row.get("calls") else "not used"
        total = ("" if row.get("always_loaded") else "up to ") + f"{row['prompt_tokens']:,} tokens"
        state = "" if row.get("connected") else ", not connected"
        console.print(
            f"  {_console_safe(row['label'])} ({row['kind']}{state}): {calls}; {row['tools']} tools, "
            f"about {row['tokens_per_prompt']:,} tokens per prompt, {total} in the window",
            markup=False,
        )
    if res.get("scan_capped"):
        console.print(f"  Only the most recent {res.get('tool_calls_scanned', 0):,} tool calls were read, "
                      "so a call count can be low.", markup=False)


_INTEGRATION_STATE_WORDS = {  # arch:deterministic — display words for the catalog's closed state vocabulary; no judgement
    "connected": "connected",
    "attention": "needs attention",
    "not_connected": "not connected",
    "unavailable": "unavailable",
    "unknown": "state unknown",
}


@app.command("integrations")
def integrations_cli(
    state: str = typer.Option("", "--state", help="Only this state: connected, attention, not_connected, unavailable, unknown"),
) -> None:
    """Every integration you can connect, and its state (the Plugins page list)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    res = _get("/api/integrations/catalog", timeout=60)
    items = [i for i in res.get("items") or [] if not state or i.get("state") == state]
    counts = res.get("counts") or {}
    console.print(
        f"{counts.get('connected', 0)} connected, {counts.get('attention', 0)} need attention, "
        f"{counts.get('not_connected', 0)} not connected.",
        markup=False,
    )
    for item in items:
        words = _INTEGRATION_STATE_WORDS.get(item.get("state", ""), item.get("state", ""))
        reason = f" ({item['reason']})" if item.get("reason") else ""
        accounts = item.get("accounts") or []
        acct = f"; {len(accounts)} account(s)" if accounts else ""
        where = (item.get("connect") or {}).get("href") or ""
        console.print(f"  {item['id']} [{item.get('category', '')}]: {words}{reason}{acct}  {where}", markup=False)
    if state and not items:
        console.print(f"No integration is {_INTEGRATION_STATE_WORDS.get(state, state)}.", markup=False)


# ═══════════════════════════════════════════
# CONTRACT
# ═══════════════════════════════════════════


@app.command()
def contract() -> None:
    """Show contract permissions summary."""
    base = _get_base_url()
    if not _check_server(base):
        return
    data = _get("/api/contract/structured")
    perms = data.get("permissions", {})
    settings = data.get("settings", {})
    console.print("\n[bold]Contract[/bold]")
    console.print(f"  Privacy: {settings.get('privacy_mode', '?')}  |  Proactivity: {settings.get('proactivity', '?')}")
    console.print(f"  Allowed: {len(perms.get('allow', []))}  |  Confirm: {len(perms.get('confirm', []))}  |  Blocked: {len(perms.get('block', []))}")
    console.print(f"  Protected paths: {len(perms.get('gated_dirs', []))}  |  Strictly private paths: {len(perms.get('strictly_private_dirs', []))}")
    if perms.get("block"):
        console.print(f"  Blocked: {', '.join(perms['block'])}")
    console.print()


# ═══════════════════════════════════════════
# SEARCH
# ═══════════════════════════════════════════


@app.command()
def search(
    query: str = typer.Argument(..., help="Search query"),
    limit: int = typer.Option(10, help="Max results"),
) -> None:
    """Search the vault."""
    base = _get_base_url()
    if not _check_server(base):
        return
    data = _get("/api/search", {"q": query, "limit": limit})
    # /api/search returns the Rule-20 shape ``{items, total, has_more}``. The
    # bare-list fallback is for a server older than that change — iterating the
    # dict directly yields its KEYS, which is how this command spent months
    # raising ``'str' object has no attribute 'get'`` on every invocation.
    if isinstance(data, dict):
        results = data.get("items") or []
        total = data.get("total")
        has_more = bool(data.get("has_more"))
    else:
        results, total, has_more = (data or []), None, False
    if not results:
        console.print(f"[dim]No results for '{query}'[/dim]")
        return
    for r in results:
        console.print(f"  [bold]{r.get('title', r.get('path', '?'))}[/bold]")
        if r.get("snippet"):
            console.print(f"    {r['snippet'][:100]}")
    # Rule 20: never print a capped count as if it were the total.
    if total is not None and total > len(results):
        console.print(f"[dim]  (showing {len(results)} of {total})[/dim]")
    elif has_more:
        console.print(f"[dim]  (showing {len(results)}+)[/dim]")


# ═══════════════════════════════════════════
# EMERGENCY
# ═══════════════════════════════════════════


@app.command(name="emergency-stop")
def emergency_stop() -> None:
    """Halt all agent activity immediately."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    _post("/api/emergency-stop")
    console.print("[red bold]AGENT FROZEN — all activity halted.[/red bold]")


@app.command()
def resume() -> None:
    """Resume agent after emergency stop."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    _post("/api/resume")
    console.print("[green]Agent resumed.[/green]")


# ═══════════════════════════════════════════
# UTILITIES
# ═══════════════════════════════════════════


@app.command()
def forget(
    topic: str = typer.Argument(..., help="Topic to purge from search index"),
) -> None:
    """Purge a topic from the search index."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    results = _get("/api/search", {"q": topic, "limit": 20})
    console.print(f"Found {len(results)} matching files.")
    _post("/api/search/reindex", timeout=30)
    console.print("[green]Search index rebuilt.[/green]")


@app.command(name="forget-entity")
def forget_entity_cmd(
    slug: str = typer.Argument(..., help="Registry slug of the entity to forget (find it with the /graph page or /api/graph/registry/search)."),
    yes: bool = typer.Option(False, "--yes", help="Actually delete. Without it, a dry run shows what WOULD be removed."),
) -> None:
    """Right-to-erasure for one knowledge-graph entity: removes the entity
    and every fact referencing it, purges search, and converges the sibling
    processes of a multiplexed deploy. Dry-run by default; permanent with
    --yes (Rule 8 parity for POST /api/privacy/forget/entity/{slug})."""
    base = _get_base_url()
    if not _check_server(base):
        return
    import httpx
    try:
        preview = _post(f"/api/privacy/forget/entity/{slug}", params={"dry_run": "true"})
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 404:
            console.print(f"[red]No entity with slug '{slug}' in the registry.[/red]")
        else:
            console.print(f"[red]Lookup failed: {exc}[/red]")
        raise typer.Exit(1) from exc
    name = preview.get("canonical_name") or slug
    count = int(preview.get("triples_to_delete") or 0)
    console.print(f"Entity: [bold]{name}[/bold] ({slug})")
    console.print(f"Facts that will be removed with it: {count}")
    if not yes:
        console.print("[dim]Dry run — nothing was removed. Re-run with --yes to delete permanently.[/dim]")
        return
    result = _post(f"/api/privacy/forget/entity/{slug}", timeout=120)
    deleted = int(result.get("triples_deleted") or 0)
    console.print(f"[green]Forgot '{name}' — {deleted} fact(s) removed, search purged.[/green]")
    siblings = result.get("siblings") or []
    failed = [s for s in siblings if not s.get("ok")]
    if failed:
        console.print(f"[yellow]{len(failed)} sibling process(es) did not converge — restart the stack to be safe.[/yellow]")


@app.command()
def reindex() -> None:
    """Rebuild the vault search index."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _post("/api/search/reindex", timeout=60)
    console.print(f"[green]Reindexed {data.get('indexed', 0)} files.[/green]")


@app.command()
def export(
    output: str = typer.Option("agntspace-export.tar.gz", help="Output file"),
) -> None:
    """Export all user data as a portable archive."""
    import shutil

    from agntspace.infra.config import get_settings
    settings = get_settings()
    if not settings.home_dir.exists():
        console.print("[red]Nothing to export.[/red]")
        raise typer.Exit(1)
    output_path = Path(output).with_suffix("")
    shutil.make_archive(str(output_path), "gztar", str(settings.home_dir.parent), settings.home_dir.name)
    console.print(f"[green]Exported to {output_path.with_suffix('.tar.gz')}[/green]")


@app.command()
def audit(
    today: bool = typer.Option(False, help="Only today's entries"),
    limit: int = typer.Option(20, help="Max entries"),
) -> None:
    """Show audit log."""
    base = _get_base_url()
    if not _check_server(base):
        return
    endpoint = "/api/audit/today" if today else f"/api/audit?limit={limit}"
    entries = _get(endpoint)
    if not entries:
        console.print("[dim]No audit entries.[/dim]")
        return
    table = Table(title="Audit Trail")
    table.add_column("Time", style="dim")
    table.add_column("Action")
    table.add_column("Target")
    table.add_column("Approved")
    for e in entries:
        table.add_row(e.get("ts", "")[:19], e.get("action", ""), e.get("target", ""), e.get("approved", ""))
    console.print(table)


@app.command()
def autopilot(
    on: bool = typer.Option(False, help="Enable"),
    off: bool = typer.Option(False, help="Disable"),
    until: str = typer.Option(
        "", help="Auto-revert on this date, YYYY-MM-DD (with --on)",
    ),
) -> None:
    """Enable/disable/check autopilot (a temporary autonomy boost)."""
    base = _get_base_url()
    if not _check_server(base):
        return
    if on:
        # Print what the SERVER reports, never what we asked for. The old
        # version printed a green "Autopilot ON" unconditionally — a confident
        # lie for a feature that did nothing at all.
        data = _post("/api/autopilot", {"enabled": True, "until": until or None}) or {}
        if data.get("active"):
            expires = data.get("expires")
            console.print(
                f"[green]Autopilot ON[/green] (acting as {data.get('level') or 'partner'}"
                f"{f', until {expires}' if expires else ', no expiry'})"
            )
        else:
            console.print("[red]Autopilot did not turn on.[/red] Nothing changed.")
    elif off:
        data = _post("/api/autopilot", {"enabled": False}) or {}
        n = data.get("actions_taken", 0)
        if data.get("was_enabled"):
            console.print("[green]Autopilot OFF[/green] — welcome back.")
            console.print(f"{n} autonomous action{'' if n == 1 else 's'} while you were away.")
            for a in (data.get("actions") or [])[:10]:
                console.print(f"  - {a.get('action_type')}: {a.get('action_target')}")
            if n > 10:
                # Rule 20: say the list is cut, never let 10 read as the total.
                console.print(f"  ... and {n - 10} more - see 'agntspace decisions'")
        else:
            console.print("Autopilot was already off. Nothing changed.")
    else:
        data = _get("/api/autopilot")
        if data.get("active"):
            expires = data.get("expires")
            console.print(
                f"Autopilot: [green]ON[/green] (acting as {data.get('level') or 'partner'}"
                f"{f', until {expires}' if expires else ''})"
            )
        else:
            console.print("Autopilot: [red]OFF[/red]")


@app.command(name="obsidian")
def obsidian_cmd(
    path: str = typer.Argument(..., help="Path to Obsidian vault"),
) -> None:
    """Connect to an Obsidian vault (direct mode).

    Prefers the REST endpoint (`POST /api/sync/adopt`) when the server is
    running so the action flows through contract enforcement and emits a
    user-activity event. Falls back to direct VaultSync when the server is
    down (first-run bootstrap).
    """
    obs_path = Path(path).expanduser().resolve()
    if not obs_path.is_dir():
        console.print(f"[red]Path does not exist: {obs_path}[/red]")
        raise typer.Exit(1)

    base = _get_base_url()
    if _check_server(base):
        # Server is up — go through the REST API so middleware logs the action
        result = _post("/api/sync/adopt", {"path": str(obs_path)})
        if isinstance(result, dict) and "error" in result:
            console.print(f"[red]{result['error']}[/red]")
            raise typer.Exit(1)
        console.print(f"[green]Connected to {obs_path} (server will restart)[/green]")
        return

    # Server down — direct mode (first-run bootstrap)
    from agntspace.infra.config import get_settings
    from agntspace.infra.settings_service import SettingsService
    from agntspace.vault.sync import VaultSync

    settings = get_settings()
    sync = VaultSync(vault_dir=settings.vault_dir)
    result = sync.adopt_obsidian_vault(str(obs_path))
    if "error" in result:
        console.print(f"[red]{result['error']}[/red]")
        raise typer.Exit(1)
    svc = SettingsService(settings.config_path)
    svc.update_section("sync", {"mode": "direct", "external_path": str(obs_path)})
    console.print(f"[green]Connected to {obs_path}[/green]")
    console.print("[dim]Start the server with: agntspace start[/dim]")


@app.command(name="mcp-serve")
def mcp_serve_cmd() -> None:
    """Run AgntSpace as an MCP server over stdio.

    Exposes vault memory, knowledge graph, tasks, projects, goals, journal
    and KB query tools to any MCP-compatible client (Claude Desktop,
    Cursor, IDE extensions).

    Not for interactive use. Wire it into your MCP client config, e.g.:

        {
          "mcpServers": {
            "agntspace": {
              "command": "agntspace",
              "args": ["mcp-serve"]
            }
          }
        }
    """
    from agntspace.mcp.__main__ import main as _mcp_main
    _mcp_main()


@app.command(name="install-daemon")
def install_daemon_cmd(
    host: str | None = typer.Option(None, help="Bind address the service pins (default: [server] host in config.toml, else 127.0.0.1)"),
    port: int = typer.Option(
        8000,
        help=(
            "Base port. Singleton mode: AgntSpace serves on this port. "
            "Split mode: web=port, worker=port+1, scheduler=port+2."
        ),
    ),
    mode: str = typer.Option(
        "singleton",
        "--mode",
        help=(
            "Install shape: 'singleton' (one daemon, default) or 'split' "
            "(three daemons — web/worker/scheduler — for Phase 2 process split)."
        ),
    ),
) -> None:
    """Install as per-user autostart service.

    Singleton (default) registers ONE daemon running 'agntspace start'.

    Split registers THREE daemons ('agntspace web/worker/scheduler') for
    the Phase 2 process split. After --mode split, set process_mode = "web"
    under the system block in ~/.agntspace/config.toml so the web daemon
    doesn't try to drain the work queue itself.
    """
    host = _resolve_start_host(host)
    _guard_bind_host(host)
    from agntspace.automation.daemon import install_daemon
    console.print(install_daemon(host=host, port=port, mode=mode))


@app.command(name="uninstall-daemon")
def uninstall_daemon_cmd() -> None:
    """Remove ALL AgntSpace autostart entries (singleton + any split kinds).

    Idempotent. Missing entries report cleanly. The user doesn't need to
    know which mode is currently installed.
    """
    from agntspace.automation.daemon import uninstall_daemon
    console.print(uninstall_daemon())


@app.command(name="daemon-status")
def daemon_status_cmd() -> None:
    """Check daemon status. Reports per-kind state in split mode."""
    from agntspace.automation.daemon import daemon_status
    info = daemon_status()
    mode = info.get("mode", "none")
    console.print(
        f"Mode: {mode}  |  Installed: {'Yes' if info['installed'] else 'No'}"
        f"  |  Running: {'Yes' if info['running'] else 'No'}"
    )
    entries = info.get("entries", [])
    # Show per-kind detail when in split or mixed mode (singleton-only is
    # already covered by the top line).
    if mode in ("split", "mixed"):
        for entry in entries:
            installed = "Yes" if entry["installed"] else "No"
            running = "Yes" if entry["running"] else "No"
            console.print(
                f"  - {entry['kind']:10s} ({entry['name']:25s}): "
                f"installed={installed}  running={running}"
            )


# ═══════════════════════════════════════════
# ADDITIONAL COMMANDS
# ═══════════════════════════════════════════


# arch:deterministic — server-role cmdline matcher for the --force orphan
# sweep. The role token MUST directly follow the `agntspace`/`agntspace.cli`
# module invocation, so the sweep only ever matches real daemon processes
# (`... agntspace.cli start-all`, `... agntspace web`, `... agntspace start`)
# and never an unrelated subcommand that merely contains a role word
# (`agntspace kb-create web-scraping`, `agntspace ps`) — nor `restart`
# itself (the alternatives can't match the 'r' after the whitespace).
_SERVER_ROLE_RE = re.compile(
    r"agntspace(?:\.cli)?\s+(?:start-all|start|web|worker|scheduler)\b"
)


def _wait_ports_free(
    ports: list[int], *, timeout: float = 20.0, interval: float = 1.0,
) -> list[int]:
    """Poll until every port in ``ports`` has no LISTENING holder.

    Returns the ports STILL held after ``timeout`` (empty list == all
    free). PURE WAIT — never kills anything. This is the fix for the old
    restart's blind ``sleep(2)``: relaunching ``start-all`` before the
    previous daemon released its ports is exactly what produced the
    exit-2 port-race in the restart-thrash incidents (see lessons.md +
    ``_try_reclaim_port``).
    """
    import time as _time

    deadline = _time.monotonic() + timeout
    while True:
        still_held = [p for p in ports if _pid_holding_port(p) is not None]
        if not still_held or _time.monotonic() >= deadline:
            return still_held
        _time.sleep(interval)


def _wait_health_ready(
    base_url: str, *, timeout: float = 210.0, interval: float = 3.0,
) -> str:
    """Poll ``{base_url}/api/health`` until ``ready`` is true.

    Returns one of:
      * ``"ready"``   — a 200 with ``ready: true`` was observed.
      * ``"warming"`` — the port bound (200 seen) but ``ready`` never
        flipped true within ``timeout``. On a large vault the boot binds
        the port early with ``ready:false / boot_phase:building_graph``
        (healthy — keep waiting), so a sub-minute no-ready window is NOT
        a failure.
      * ``"down"``    — nothing ever answered on the port.
    Never raises.
    """
    import time as _time

    import httpx

    deadline = _time.monotonic() + timeout
    saw_bind = False
    while _time.monotonic() < deadline:
        try:
            resp = httpx.get(f"{base_url}/api/health", timeout=5)
            if resp.status_code == 200:
                saw_bind = True
                if resp.json().get("ready") is True:
                    return "ready"
        except Exception:  # noqa: BLE001 — a not-yet-bound port is expected during boot
            pass
        _time.sleep(interval)
    return "warming" if saw_bind else "down"


def _sweep_orphan_servers(ports: list[int]) -> list[int]:
    """Force-kill orphan agntspace SERVER processes holding ``ports``.

    Used ONLY by ``restart --force`` when a graceful stop + wait did not
    free the ports — i.e. ``--no-supervise`` children that outlived a
    crashed supervisor and still hold this stack's ports. Three safety
    rails that honor the 2026-04-25 no-implicit-race-kill decision
    (``_try_reclaim_port``):

      * ``exclude_self=True`` — never kills the ``restart`` process
        itself (it is an agntspace python process too).
      * the cmdline must match a server role — never kills an unrelated
        ``agntspace <cmd>`` CLI process that merely shares the name.
      * the process must be listening on one of THIS stack's ports —
        never another vault's server that runs the same command line
        (2026-11-18: a dev server beside production).

    SIGTERM first, then a hard kill for any survivor after a short grace.
    On Windows ``os.kill`` maps to TerminateProcess for both, matching
    the existing ``stop()`` path.
    """
    import os as _os
    import signal as _signal
    import time as _time

    from agntspace.infra.ports import pids_listening_on

    holders: set[int] = set()
    for port in ports:
        holders.update(pids_listening_on(port))
    killed: list[int] = []
    procs = [
        p for p in _list_agntspace_processes(exclude_self=True)
        if _SERVER_ROLE_RE.search(p.get("cmdline", "")) and p["pid"] in holders
    ]
    for p in procs:
        try:
            _os.kill(p["pid"], _signal.SIGTERM)
            killed.append(p["pid"])
        except (ProcessLookupError, PermissionError, OSError):
            pass
    if killed:
        _time.sleep(2)
        hard = getattr(_signal, "SIGKILL", _signal.SIGTERM)
        for pid in killed:
            try:
                _os.kill(pid, hard)
            except (ProcessLookupError, PermissionError, OSError):
                pass
    return killed


@app.command()
def restart(
    host: str = typer.Option("127.0.0.1", help="Bind address"),
    web_port: int = typer.Option(8000, help="Web port (default 8000)"),
    worker_port: int = typer.Option(8001, help="Worker port (default 8001)"),
    scheduler_port: int = typer.Option(8002, help="Scheduler port (default 8002)"),
    force: bool = typer.Option(
        False, "--force",
        help="If ports don't free after graceful stop, sweep orphan server "
             "processes (never the restart proc, never a non-server agntspace proc).",
    ),
    wait: bool = typer.Option(
        True, "--wait/--no-wait",
        help="Poll /api/health until ready:true before returning "
             "(boot takes ~2 min on a large vault).",
    ),
) -> None:
    """Cleanly restart the multiplexed daemon (web + worker + scheduler).

    The robust clean-slate procedure the old restart lacked — it used to
    ``sleep(2)`` then relaunch the legacy single-process ``start``, which
    both raced the still-releasing ports AND dropped the multiplexed
    deployment model. Now:

      1. graceful ``stop()`` — cascades SIGTERM to the supervisor + all
         three children (the blessed shutdown path, NOT a race-kill).
      2. WAIT for the ports to actually free — not a blind sleep.
      3. if a port is still held: abort with a clear message. With
         ``--force``, sweep orphan server processes first (opt-in — a
         running server is never killed implicitly; see
         ``_try_reclaim_port`` for the 48-self-inflicted-deaths reason).
      4. relaunch via ``start-all`` — the multiplexed deployment model.
      5. poll ``/api/health`` until ready:true. The port binds early with
         ``ready:false`` (building the graph) — that's healthy; ``--no-wait``
         returns as soon as the relaunch is spawned.
    """
    _guard_bind_host(host)
    import subprocess
    import sys

    ports = [web_port, worker_port, scheduler_port]

    console.print("[dim]Stopping current daemon…[/dim]")
    stop()

    # (2) Wait for the graceful stop to actually release the ports.
    still_held = _wait_ports_free(ports, timeout=20.0)

    # (3) Ports still busy -> --force orphan sweep, else abort.
    if still_held:
        if force:
            console.print(
                f"[yellow]Ports still held ({', '.join(map(str, still_held))}); "
                f"sweeping orphan server processes…[/yellow]"
            )
            swept = _sweep_orphan_servers(still_held)
            if swept:
                console.print(
                    f"[dim]Swept {len(swept)} orphan process(es): "
                    f"{', '.join(map(str, swept))}[/dim]"
                )
            still_held = _wait_ports_free(ports, timeout=10.0)
        if still_held:
            console.print(
                f"\n  [bold red]Aborting restart — ports still in use: "
                f"{', '.join(map(str, still_held))}.[/]\n"
                f"  [dim]Inspect with [bold]agntspace ps[/], then stop the holder or\n"
                f"  re-run [bold]agntspace restart --force[/] to sweep orphans.[/]\n"
            )
            raise typer.Exit(code=1)

    # (4) Relaunch via the multiplexed start-all (NOT the legacy `start`).
    cmd = [
        sys.executable, "-m", "agntspace.cli", "start-all",
        "--host", host,
        "--web-port", str(web_port),
        "--worker-port", str(worker_port),
        "--scheduler-port", str(scheduler_port),
    ]
    if sys.platform == "win32":
        # New console so the user sees the multiplexed [web]/[worker]/[scheduler] logs.
        subprocess.Popen(cmd, creationflags=subprocess.CREATE_NEW_CONSOLE)  # type: ignore[attr-defined]
        console.print("[green]Relaunching multiplexed daemon in a new window…[/green]")
    else:
        # Detach so the daemon survives after this command returns.
        subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL, start_new_session=True,
        )
        console.print(f"[green]Relaunching multiplexed daemon on http://{host}:{web_port}[/green]")
        console.print("[dim]Detached — logs at ~/.agntspace/logs/agntspace.log[/dim]")

    # (5) Poll to ready:true (unless --no-wait).
    if not wait:
        console.print(
            f"[dim]--no-wait: not polling. Check [bold]agntspace ps[/] / "
            f"http://{host}:{web_port}[/dim]"
        )
        return

    console.print(
        "[dim]Waiting for boot (port binds early with ready:false — normal; "
        "~2 min on a large vault)…[/dim]"
    )
    base = f"http://{host}:{web_port}"
    result = _wait_health_ready(base, timeout=210.0)
    if result == "ready":
        console.print(f"[bold green]Restarted — daemon ready at {base}[/]")
    elif result == "warming":
        console.print(
            f"[yellow]Port bound but not ready after 210s.[/] "
            f"[dim]Likely still building the graph on a large vault — watch "
            f"[bold]agntspace ps[/] / {base}/api/health.[/]"
        )
    else:
        console.print(
            "[red]Daemon did not bind a port within 210s.[/] "
            "[dim]Check [bold]agntspace why-down[/] + ~/.agntspace/logs/agntspace.log.[/]"
        )
        raise typer.Exit(code=1)


@app.command()
def model_assignments() -> None:
    """Show free-model per-task assignments (which model each task uses)."""
    base = _get_base_url()
    if not _check_server(base):
        return
    data = _get("/api/llm/assignments")
    enabled = bool(data.get("enabled")) if isinstance(data, dict) else False
    state = "[green]ENABLED[/green]" if enabled else "[dim]DISABLED (using tier defaults)[/dim]"
    console.print(f"\nPer-task routing: {state}\n")
    slots = data.get("slots", {}) if isinstance(data, dict) else {}
    resolved = data.get("resolved", {}) if isinstance(data, dict) else {}
    reqs = data.get("requirements", {}) if isinstance(data, dict) else {}
    warns = {w.get("key"): w for w in (data.get("warnings", []) or [])} if isinstance(data, dict) else {}
    if not slots:
        console.print("[dim]No slots configured.[/dim]")
        return
    table = Table(title="Task Assignments")
    table.add_column("Task")
    table.add_column("Assigned")
    table.add_column("Resolves to", style="dim")
    table.add_column("Note")
    for slot, value in slots.items():
        note = ""
        w = warns.get(slot)
        if w:
            note = f"[yellow]needs {w.get('capability')} (is {w.get('level')})[/yellow]"
        elif reqs.get(slot):
            note = f"[dim]needs {', '.join(reqs[slot])}[/dim]"
        res = resolved.get(slot)
        table.add_row(slot, str(value), str(res) if res else "auto (tier)", note)
    console.print(table)


@app.command()
def model_catalog() -> None:
    """List assignable models: free local tags (installed or not) and paid cloud models."""
    base = _get_base_url()
    if not _check_server(base):
        return
    data = _get("/api/llm/models")
    if not isinstance(data, dict):
        console.print("[dim]No catalog.[/dim]")
        return
    table = Table(title=f"Available Models ({data.get('count', 0)})")
    table.add_column("Model")
    table.add_column("Billing", style="dim")
    table.add_column("Installed")
    table.add_column("Tools")
    table.add_column("Vision")
    table.add_column("Context", style="dim")
    for m in (data.get("local", []) or []) + (data.get("cloud", []) or []):
        ctx = m.get("ctx_window") or 0
        billing = str(m.get("billing") or m.get("kind") or "")
        if m.get("billing") == "paid":
            installed = "choose to use"
        elif m.get("installed") is False:
            installed = str(m.get("pull") or "not installed")
        else:
            installed = "yes"
        table.add_row(
            m.get("name", "?"), billing, installed,
            str(m.get("tool_calling", "?")), str(m.get("vision", "?")),
            f"{ctx // 1000}k" if ctx else "-",
        )
    auto = data.get("auto_model")
    if auto:
        console.print(f"[dim]Auto uses {auto}. A paid model runs only when you pick one.[/dim]")
    elif data.get("suggest_pull"):
        console.print(
            f"[dim]Auto has no free model installed. {data.get('suggest_pull')} "
            "— or pick a paid model.[/dim]"
        )
    console.print(table)


@app.command()
def model_test(
    provider: str = typer.Argument(
        "", help="Cloud provider to test (anthropic | openai | gemini | xai). Default: the configured provider.",
    ),
) -> None:
    """Fire a one-token test call at a cloud provider to verify its API key works."""
    base = _get_base_url()
    if not _check_server(base):
        return
    body = {"provider": provider} if provider else {}
    console.print("[dim]Testing... (one tiny completion, may take a few seconds)[/dim]")
    data = _post("/api/llm/cloud/test", body, timeout=60)
    if not isinstance(data, dict):
        console.print("[red]Unexpected response from server.[/red]")
        return
    model = data.get("model", "?")
    latency = data.get("latency_ms", 0)
    if data.get("ok"):
        source = {"credential_store": "saved key", "environment": "env-var key", "request": "supplied key"}.get(
            str(data.get("key_source")), "key",
        )
        console.print(f"[green]OK[/green] {model} replied in {latency}ms ({source})")
    else:
        console.print(f"[red]FAILED[/red] {model}: {data.get('error', 'unknown error')}")


_ASSIGN_LAYER_KEYWORDS = {"agent": "agents", "skill": "skills", "workflow": "workflows"}  # arch:deterministic — CLI argument grammar: singular keyword → the assignments API's fixed block name (schema mirror, not tunable policy)


@app.command()
def model_assign(
    target: str = typer.Argument(
        ...,
        help="Task slot (e.g. chat, ingest, vision — see `model-assignments`) "
        "OR a layer keyword: agent | skill | workflow.",
    ),
    model: str = typer.Argument(
        ...,
        help="Model: auto | fast|capable|reasoning | provider/model. "
        "With a layer keyword, this is the agent/skill/workflow KEY instead.",
    ),
    layer_model: str | None = typer.Argument(
        None,
        help="Model, when the first argument is a layer keyword "
        "(e.g. `model-assign agent librarian ollama/qwen3.6:latest`).",
    ),
    enable: bool = typer.Option(False, "--enable", help="Also turn on per-task routing if it's off."),
) -> None:
    """Assign a model to a task slot, agent, skill, or workflow.

    Slot form:  `model-assign chat anthropic/claude-opus-4-8`
    Layer form: `model-assign agent librarian ollama/qwen3.6:latest`
    """
    base = _get_base_url()
    if not _check_server(base):
        return
    block = _ASSIGN_LAYER_KEYWORDS.get(target.strip().lower())
    if block:
        if not layer_model:
            console.print(f"[red]Usage: model-assign {target} <key> <model>[/red]")
            return
        key, value, label = model, layer_model, f"{target} {model}"
        payload: dict = {block: {key: None if value.lower() == "auto" else value}}
    else:
        if layer_model:
            console.print("[red]Third argument only applies with a layer keyword (agent|skill|workflow).[/red]")
            return
        key, value, label = target, model, target
        payload = {"slots": {key: value}}
    if enable:
        payload["enabled"] = True
    data = _put("/api/llm/assignments", payload)
    if not isinstance(data, dict) or not data.get("ok"):
        console.print("[red]Assignment failed.[/red]")
        return
    console.print(f"[green]Assigned[/green] {label} -> {value}")
    res = (data.get("resolved", {}) or {}).get(key) if not block else None
    if res:
        console.print(f"[dim]Resolves to: {res}[/dim]")
    for w in data.get("warnings", []) or []:
        if w.get("key") == key:
            console.print(f"[yellow]Warning: {w.get('message')}[/yellow]")
    if not data.get("enabled"):
        console.print("[dim]Note: per-task routing is OFF. Run `model-routing on` (or pass --enable) to apply it.[/dim]")


def _print_routing_panel() -> None:
    """Render GET /api/llm/routing — the same truth the /llm RoutingPanel shows."""
    data = _get("/api/llm/routing")
    if not isinstance(data, dict) or "tiers" not in data:
        console.print("[red]Could not read routing state.[/red]")
        return
    knobs = data.get("knobs", {})
    console.print(f"Deployment mode: [bold]{data.get('deployment_mode', '?')}[/bold] "
                  f"(mode={data.get('mode', '?')}, profile={data.get('profile', '?')})")
    for name, k in knobs.items():
        src = k.get("source", "?")
        console.print(f"  {name} = {k.get('value')}  [dim]({src})[/dim]")
    table = Table(title="Tier resolution (right now)")
    table.add_column("Tier")
    table.add_column("Model")
    table.add_column("Where")
    table.add_column("Why")
    for tier in ("reasoning", "capable", "fast"):
        info = data.get("tiers", {}).get(tier, {})
        table.add_row(tier, str(info.get("model", "?")), str(info.get("routed_to", "?")), str(info.get("reason", "")))
    console.print(table)
    for c in data.get("tier_collapse", []) or []:
        console.print(
            f"[yellow]Warning:[/yellow] tiers {', '.join(c.get('tiers', []))} all resolve to "
            f"{c.get('model')} — escalation between them has no effect."
        )
    cat = data.get("catalog", {}) or {}
    if cat.get("refreshed"):
        age = cat.get("age_days")
        stale = cat.get("stale")
        mark = " [yellow](STALE)[/yellow]" if stale else ""
        console.print(f"Model catalog last verified {cat['refreshed']}"
                      + (f" ({age} days ago)" if age is not None else "") + mark)


@app.command()
def model_routing(
    state: str = typer.Argument(
        "show",
        help="show | on | off — 'show' prints the routing truth panel; on/off is the per-task assignments master switch.",
    ),
    use_local_for_tiers: str | None = typer.Option(
        None, "--use-local-for-tiers",
        help="Comma-separated tiers routed to local Ollama in cloud mode ('fast,capable', or 'none' to clear).",
    ),
    honor_prefer_local: bool | None = typer.Option(
        None, "--honor-prefer-local/--no-honor-prefer-local",
        help="Whether prefer_local hints may route a call to local Ollama in cloud mode.",
    ),
    cost_routing: bool | None = typer.Option(
        None, "--cost-routing/--no-cost-routing",
        help="Enable/disable cost-aware tier downgrades for trivial calls.",
    ),
) -> None:
    """Show or change model routing — the user decides where each tier runs.

    Knob changes land in the vault-only routing overlay, so they survive a
    restart. `show` (the default) prints where every tier resolves right now
    and why, including fast and capable work routed to local Ollama.
    """
    base = _get_base_url()
    if not _check_server(base):
        return
    norm = (state or "show").strip().lower()

    patch: dict = {}
    if use_local_for_tiers is not None:
        raw = use_local_for_tiers.strip().lower()
        patch["cloud_use_local_for_tiers"] = (
            [] if raw in ("", "none") else [t.strip() for t in raw.split(",") if t.strip()]
        )
    if honor_prefer_local is not None:
        patch["honor_prefer_local"] = honor_prefer_local
    if cost_routing is not None:
        patch["cost_routing_enabled"] = cost_routing
    if patch:
        data = _put("/api/llm/routing", patch)
        if not isinstance(data, dict) or "tiers" not in data:
            console.print("[red]Routing update failed.[/red]")
            return
        console.print("[green]Routing updated.[/green]")

    if norm in ("on", "off"):
        data = _put("/api/llm/assignments", {"enabled": norm == "on"})
        enabled = bool(data.get("enabled")) if isinstance(data, dict) else (norm == "on")
        console.print(f"Per-task routing: {'[green]ENABLED[/green]' if enabled else '[dim]DISABLED[/dim]'}")
        return
    if norm != "show" and not patch:
        console.print("[red]Usage: model-routing show|on|off [--use-local-for-tiers ...] [--honor-prefer-local] [--cost-routing][/red]")
        return
    _print_routing_panel()


@app.command()
def model_health(
    days: int = typer.Option(7, "--days", help="Trailing window in days (1-90)."),
) -> None:
    """Per-model outcome evidence: calls, cost, errors, junk, zero-effect.

    The same numbers the /llm page and the model_status agent tool show
    (one shared aggregator — they can never disagree). The zero-effect
    column is correlation-joined involvement, not an exact per-model count.
    """
    base = _get_base_url()
    if not _check_server(base):
        return
    data = _get(f"/api/llm/models/health?window_days={days}")
    if not isinstance(data, dict) or "models" not in data:
        console.print("[red]Could not read model health.[/red]")
        return
    models = data.get("models") or {}
    if not models:
        console.print(f"[dim]No LLM calls recorded in the last {data.get('window_days', days)} days.[/dim]")
        return
    table = Table(title=f"Model health — last {data.get('window_days', days)} days")
    table.add_column("Model")
    table.add_column("Calls", justify="right")
    table.add_column("Errors", justify="right")
    table.add_column("Junk", justify="right")
    table.add_column("Zero-effect*", justify="right")
    table.add_column("Cost", justify="right")
    for name in sorted(models, key=lambda m: -models[m]["calls"]):
        b = models[name]
        table.add_row(
            name, str(b["calls"]), str(b["errors"]), str(b["junk"]),
            str(b["zero_effect_involvement"]), f"{b['cost']:.4f}",
        )
    console.print(table)
    console.print("[dim]*Zero-effect = correlation-joined involvement, not an exact per-model count.[/dim]")


@app.command()
def version(
    check: bool = typer.Option(False, "--check", help="Ask the running server to check for a newer release now."),
) -> None:
    """Show AgntSpace version, and say so when it runs from a source checkout. With --check, ask the server whether a newer release exists."""
    from agntspace.api.routes.health import _get_version
    if not check:
        console.print(f"AgntSpace v{_get_version()}")
        # The same fact the web UI's banner shows (2026-11-19): a source checkout
        # follows its folder, not PyPI releases.
        from agntspace.infra.install_kind import PIP, SOURCE, detect_install, installed_from_file

        info = detect_install()
        if info.kind == SOURCE:
            console.print(
                f"Runs source code from {info.package_dir}, not a published release.",
                markup=False,
            )
        elif info.kind == PIP and (origin := installed_from_file()):
            console.print(
                f"Installed from {origin}, not from PyPI: this build may not match the published release.",
                markup=False,
            )
        return
    try:
        data = _get("/api/version", params={"refresh": "true"}, timeout=20)
    except Exception as exc:
        console.print(f"AgntSpace v{_get_version()} (this command's install)", markup=False)
        console.print(f"Could not ask the server: {_console_safe(str(exc))}", markup=False)
        raise typer.Exit(1) from exc
    if not isinstance(data, dict):
        console.print("The server gave no version answer.", markup=False)
        raise typer.Exit(1)
    current = str(data.get("current") or "")
    latest = str(data.get("latest") or "")
    console.print(f"The server runs AgntSpace v{current}", markup=False)
    if data.get("check_failed"):
        known = f" The last known release is v{latest}." if latest else ""
        console.print(f"The release server (PyPI) could not be reached, so this is not a fresh check.{known}", markup=False)
        raise typer.Exit(1)
    if data.get("update_available"):
        behind = data.get("commits_behind")
        if behind and latest == current:
            console.print(f"{behind} new changes on main are not on this server yet.", markup=False)
        else:
            console.print(f"Version {latest} is available.", markup=False)
        if data.get("can_self_update") is False:
            console.print("This server cannot install it itself; update it the way it was installed.", markup=False)
        else:
            console.print("Install it with Update in the sidebar on the computer that runs AgntSpace.", markup=False)
        return
    console.print("That is the latest release.", markup=False)


def _print_typed_graph_answer(data: dict) -> None:
    """Print the answer to a typed graph question (GET /api/graph/query)."""
    filters = data.get("filters") or {}
    unknown = [*(filters.get("unknown_predicates") or data.get("unknown_predicates") or []), *(filters.get("unknown_types") or [])]
    if unknown:
        console.print(f"[yellow]Not in the ontology: {_console_safe(', '.join(str(u) for u in unknown))}[/yellow]")
    mode = data.get("mode")
    if data.get("error") == "chain_too_long":
        console.print(f"[red]A chain can have at most {data.get('max_steps', 3)} steps.[/red]")
        return
    if mode == "chain":
        paths = data.get("paths") or []
        if not paths:
            console.print(f"[dim]{_console_safe(str(data.get('message') or 'Nothing is reached by that chain.'))}[/dim]")
            return
        start = (data.get("entity") or {}).get("name", "")
        for path in paths:
            console.print(_console_safe(" -> ".join([start, *[f"{step.get('predicate')}: {step.get('name')}" for step in path]])))
        total = int(data.get("total", len(paths)))
        if total > len(paths):
            console.print(f"[dim](showing {len(paths)} of {total})[/dim]")
        return
    if mode == "facts":
        items = data.get("items") or []
        total = int(data.get("total", len(items)))
        if not items:
            console.print("[dim]No facts match.[/dim]")
            return
        table = Table(title=f"{total} facts" if total <= len(items) else f"Facts (showing {len(items)} of {total})")
        table.add_column("Subject", style="cyan")
        table.add_column("Relationship")
        table.add_column("Object")
        for row in items:
            table.add_row(
                _console_safe(f"{row.get('subject', '')} ({row.get('subject_type', '')})"),
                _console_safe(str(row.get("predicate", ""))),
                _console_safe(f"{row.get('object', '')} ({row.get('object_type', '')})"),
            )
        console.print(table)
        return
    if not data.get("found"):
        console.print(f"[dim]{_console_safe(str(data.get('message') or 'Nothing found.'))}[/dim]")
        return
    ent = data.get("entity") or {}
    console.print(f"\n[bold]{_console_safe(str(ent.get('name', '')))}[/bold] ({ent.get('type', '?')})")
    shown = 0
    for side, arrow in (("facts", "->"), ("referenced_by", "<-")):
        for pred, rows in (data.get(side) or {}).items():
            for row in rows:
                via = f" [dim](stored as {row['via_inverse']})[/dim]" if row.get("via_inverse") else ""
                console.print(f"  {arrow} {pred}: {_console_safe(str(row.get('value', '?')))} [dim]({row.get('type', '?')})[/dim]{via}")
                shown += 1
    if not shown:
        console.print("  [dim]No facts match.[/dim]")
    console.print()


@app.command()
def graph(
    entity: str | None = typer.Argument(None, help="Entity to look up"),
    path_to: str | None = typer.Option(None, "--path-to", help="Find path to another entity"),
    predicate: list[str] = typer.Option(None, "--predicate", "-p", help="Only this relationship (repeatable). Without ENTITY: every such fact in the graph"),  # noqa: B008
    entity_type: list[str] = typer.Option(None, "--type", "-t", help="Only facts whose other end is of this type or group (repeatable)"),  # noqa: B008
    subject_type: list[str] = typer.Option(None, "--subject-type", help="Without ENTITY: only facts whose subject is of this type (repeatable)"),  # noqa: B008
    object_type: list[str] = typer.Option(None, "--object-type", help="Without ENTITY: only facts whose object is of this type (repeatable)"),  # noqa: B008
    chain: str | None = typer.Option(None, "--chain", help="Follow relationships from ENTITY, comma-separated (e.g. works_at,located_in)"),
    no_inverse: bool = typer.Option(False, "--no-inverse", help="Do not read facts stored the other way round"),
    limit: int = typer.Option(50, "--limit", help="Max facts or paths shown"),
) -> None:
    """Query the knowledge graph."""
    base = _get_base_url()
    if not _check_server(base):
        return
    if predicate or entity_type or subject_type or object_type or chain:
        params = {
            "entity": entity or "",
            "predicate": list(predicate or []),
            "entity_type": list(entity_type or []),
            "subject_type": list(subject_type or []),
            "object_type": list(object_type or []),
            "chain": [c.strip() for c in (chain or "").split(",") if c.strip()],
            "include_inverse": "false" if no_inverse else "true",
            "limit": limit,
        }
        data = _get("/api/graph/query", params=params)
        _print_typed_graph_answer(data if isinstance(data, dict) else {})
        return
    if entity and path_to:
        data = _get(f"/api/graph/path/{entity}/{path_to}")
        # The route answers {found, path: [{from, to, relations}, ...]}. This
        # read `paths` (a key that never existed), so it always printed
        # "No path", whatever the graph held.
        hops = data.get("path") or [] if isinstance(data, dict) else []
        if not hops:
            console.print(f"[dim]No path between {entity} and {path_to}[/dim]")
            return
        line = str(hops[0].get("from", entity))
        for hop in hops:
            relations = ", ".join(str(r) for r in (hop.get("relations") or [])) or "connected"
            line += f" -({relations})-> {hop.get('to', '?')}"
        console.print(_console_safe(line))
        return
    if entity:
        data = _get(f"/api/graph/entity/{entity}/triples")
        if not data.get("found"):
            console.print(f"[dim]No data for '{entity}'[/dim]")
            return
        ent = data.get("entity", {})
        console.print(f"\n[bold]{ent.get('name', entity)}[/bold] ({ent.get('type', '?')})")
        for pred, facts in data.get("facts", {}).items():
            for f in facts:
                console.print(f"  {pred}: {f.get('value', '?')}  [dim]({f.get('authority', '?')})[/dim]")
        console.print()
        return
    # No args — show stats
    stats = _get("/api/graph/stats")
    console.print("\n[bold]Knowledge Graph[/bold]")
    console.print(f"  Nodes: {stats.get('total_nodes', 0)}  |  Edges: {stats.get('total_edges', 0)}")
    console.print(f"  Wiki entities: {stats.get('wiki_entities', 0)}  |  Files: {stats.get('files', 0)}")
    console.print(f"  Wikilink edges: {stats.get('wikilink_edges', 0)}  |  SPO edges: {stats.get('spo_edges', 0)}")
    console.print()


workflow_app = typer.Typer(help="Supervisor-driven workflows: the shipped catalog and your own (agntspace/system/workflows).")
app.add_typer(workflow_app, name="workflow")

jobs_app = typer.Typer(help="Background jobs: what the work queue is running, and retrying one that failed.")
app.add_typer(jobs_app, name="jobs")


@jobs_app.command("list")
def jobs_list_cli(
    limit: int = typer.Option(20, help="How many recent finished jobs to show."),
) -> None:
    """Show what is queued now and what finished recently.

    Rule 8 parity for deliverable jobs: a commission started in chat
    ("research X and make a deck") runs as a queue job, and this is how you
    watch or revive it without opening the browser.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    status = _get("/api/work-queue")
    if not isinstance(status, dict):
        console.print("[red]Unexpected response from the work queue.[/]")
        raise typer.Exit(1)

    counts = status.get("counts") or {}
    # Rule 20: the queue's own totals, never the length of a slice.
    console.print(
        f"[bold]Queue[/]  pending {counts.get('pending', 0)}  "
        f"retrying {counts.get('retrying', 0)}  running {counts.get('running', 0)}  "
        f"dead-letter {counts.get('dead_letter', 0)}"
    )
    if not status.get("llm_healthy", True):
        console.print("[yellow]The LLM provider is unhealthy - jobs drain when it recovers.[/]")

    console.print()
    pending = status.get("pending_jobs") or []
    if pending:
        console.print("[bold]In flight[/]")
        for job in pending:
            console.print(
                f"  #{job.get('id')}  {job.get('job_type', '?')}  "
                f"{job.get('status', '?')}  attempts {job.get('attempts', 0)}"
            )
    else:
        console.print("  nothing queued")

    history = _get("/api/work-queue/history", {"limit": limit})
    rows = history.get("items") if isinstance(history, dict) else None
    if rows:
        total = history.get("total") if isinstance(history, dict) else None
        shown = ""
        if isinstance(total, int) and total > len(rows):
            shown = f" (showing {len(rows)} of {total})"
        console.print()
        console.print(f"[bold]Recent[/]{shown}")
        for job in rows:
            console.print(
                f"  #{job.get('id')}  {job.get('job_type', '?')}  {job.get('status', '?')}"
            )


@jobs_app.command("retry")
def jobs_retry_cli(
    job_id: int = typer.Argument(..., help="Job id from `agntspace jobs list`"),
) -> None:
    """Retry one job that failed."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    result = _post(f"/api/work-queue/retry/{job_id}", {})
    if isinstance(result, dict) and result.get("error"):
        console.print(f"[red]{result['error']}[/]")
        raise typer.Exit(1)
    console.print(f"[green]Job #{job_id} queued for another attempt.[/]")


# ── logs: the /logs error rows, addressed by the ID the page shows ──
logs_app = typer.Typer(help="Error log (/logs): list rows by ID, and resolve, acknowledge, or snooze one.")
app.add_typer(logs_app, name="logs")


def _logs_up() -> None:
    if not _check_server(_get_base_url()):
        raise typer.Exit(1)


def _logs_fail(exc: Exception) -> None:
    # typer.Exit is an Exception. A deliberate exit code must not be
    # rewritten into "the request failed".
    if isinstance(exc, typer.Exit):
        raise exc
    import httpx
    if isinstance(exc, httpx.HTTPStatusError):
        console.print(f"[red]{_console_safe(exc.response.text)}[/]")
    else:
        console.print(f"[red]{_console_safe(str(exc))}[/]")
    raise typer.Exit(1)


def _logs_row_line(row: dict) -> str:
    message = _console_safe(str(row.get("message") or "")).replace("\n", " ")
    if len(message) > 80:
        message = message[:77] + "..."
    return (
        f"  #{row.get('id')}  {row.get('state', '?'):<13}  "
        f"x{row.get('occurrence_count') or 1:<4}  {row.get('level', '?'):<8}  "
        f"{_console_safe(str(row.get('source') or ''))}  {message}"
    )


@logs_app.command("list")
def logs_list_cli(
    state: str = typer.Option("", help="active, acknowledged, snoozed, resolved, verified, wontfix. Empty = still open."),
    fingerprint: str = typer.Option("", help="Exact 16-character fingerprint"),
    level: str = typer.Option("", help="CRITICAL, ERROR, or WARNING"),
    source: str = typer.Option("", help="Substring of the logger source"),
    limit: int = typer.Option(20, help="How many rows to show"),
) -> None:
    """List error-log rows. The #id is what `logs show` and `logs resolve` take."""
    _logs_up()
    params: dict = {"limit": limit, "offset": 0}
    if state:
        params["state"] = state
    else:
        params["resolved"] = False
    if fingerprint:
        params["fingerprint"] = fingerprint
    if level:
        params["level"] = level
    if source:
        params["source"] = source
    try:
        data = _get("/api/logs", params)
    except Exception as exc:  # noqa: BLE001 — printed, then a non-zero exit
        _logs_fail(exc)
    if not isinstance(data, dict):
        console.print("[red]Unexpected response from /api/logs.[/]")
        raise typer.Exit(1)
    rows = data.get("errors") or []
    total = data.get("total")
    shown = f"{len(rows)} of {total}" if isinstance(total, int) else str(len(rows))
    console.print(f"[bold]Error log[/]  showing {shown}")
    if not rows:
        console.print("  no rows")
        return
    for row in rows:
        console.print(_logs_row_line(row))


@logs_app.command("show")
def logs_show_cli(error_id: int = typer.Argument(..., help="ID from `agntspace logs list` or the /logs detail")) -> None:
    """Print one error, including the ID, fingerprint, and traceback."""
    _logs_up()
    try:
        row = _get(f"/api/logs/{error_id}")
    except Exception as exc:  # noqa: BLE001
        _logs_fail(exc)
    if not isinstance(row, dict) or "id" not in row:
        console.print("[red]Error not found.[/]")
        raise typer.Exit(1)
    console.print(f"[bold]ID[/] {row.get('id')}    [bold]open[/] /logs?error={row.get('id')}")
    console.print(f"state {row.get('state')}    level {row.get('level')}    occurrences {row.get('occurrence_count') or 1}")
    console.print(f"fingerprint {row.get('fingerprint') or '(none)'}")
    console.print(f"source {_console_safe(str(row.get('source') or ''))}")
    if row.get("error_type"):
        console.print(f"type {_console_safe(str(row.get('error_type')))}")
    console.print()
    console.print(_console_safe(str(row.get("message") or "")))
    tb = str(row.get("traceback") or "").strip()
    if tb:
        console.print()
        console.print(_console_safe(tb))


@logs_app.command("resolve")
def logs_resolve_cli(
    error_id: int | None = typer.Argument(None, help="Error ID. Omit when using --fingerprint."),
    fingerprint: str = typer.Option("", "--fingerprint", help="Resolve every active row with this fingerprint"),
    note: str = typer.Option("", help="Resolution note stored on the row"),
) -> None:
    """Resolve one error, or every active row of one fingerprint."""
    _logs_up()
    try:
        if fingerprint:
            data = _post(
                f"/api/logs/resolve-by-fingerprint/{fingerprint.strip().lower()}",
                {"note": note},
            )
        elif error_id is not None:
            data = _post(f"/api/logs/{error_id}/resolve", {"text": note})
        else:
            console.print("[red]Give an ID, or --fingerprint.[/]")
            raise typer.Exit(2)
    except Exception as exc:  # noqa: BLE001
        _logs_fail(exc)
    if fingerprint:
        count = data.get("count") if isinstance(data, dict) else None
        ids = data.get("ids") if isinstance(data, dict) else None
        console.print(f"[green]Resolved {count} row(s)[/] for fingerprint {fingerprint.strip().lower()}")
        if ids:
            console.print("  " + ", ".join(f"#{i}" for i in ids))
        return
    console.print(f"[green]Resolved #{error_id}.[/]")


@logs_app.command("acknowledge")
def logs_acknowledge_cli(
    error_id: int = typer.Argument(..., help="Error ID"),
    note: str = typer.Option("", help="Note stored on the row"),
) -> None:
    """Acknowledge one error. It stays in the queue."""
    _logs_up()
    try:
        _post(f"/api/logs/{error_id}/acknowledge", {"note": note})
    except Exception as exc:  # noqa: BLE001
        _logs_fail(exc)
    console.print(f"[green]Acknowledged #{error_id}.[/]")


@logs_app.command("snooze")
def logs_snooze_cli(
    error_id: int = typer.Argument(..., help="Error ID"),
    hours: float = typer.Option(24, help="How long to snooze, in hours"),
    note: str = typer.Option("", help="Note stored on the row"),
) -> None:
    """Snooze one error."""
    _logs_up()
    try:
        _post(f"/api/logs/{error_id}/snooze", {"hours": hours, "note": note})
    except Exception as exc:  # noqa: BLE001
        _logs_fail(exc)
    console.print(f"[green]Snoozed #{error_id} for {hours}h.[/]")


@logs_app.command("unsnooze")
def logs_unsnooze_cli(error_id: int = typer.Argument(..., help="Error ID")) -> None:
    """Wake a snoozed error now."""
    _logs_up()
    try:
        _post(f"/api/logs/{error_id}/unsnooze", {})
    except Exception as exc:  # noqa: BLE001
        _logs_fail(exc)
    console.print(f"[green]Unsnoozed #{error_id}.[/]")


@logs_app.command("wontfix")
def logs_wontfix_cli(
    error_id: int = typer.Argument(..., help="Error ID"),
    reason: str = typer.Option(..., "--reason", help="Why this error will not be fixed"),
) -> None:
    """Mark one error as won't-fix. It does not reopen when it happens again."""
    _logs_up()
    try:
        _post(f"/api/logs/{error_id}/wontfix", {"reason": reason})
    except Exception as exc:  # noqa: BLE001
        _logs_fail(exc)
    console.print(f"[green]Marked #{error_id} as won't-fix.[/]")


@logs_app.command("note")
def logs_note_cli(
    error_id: int = typer.Argument(..., help="Error ID"),
    text: str = typer.Option(..., "--text", help="Note text"),
) -> None:
    """Add a note to one error."""
    _logs_up()
    try:
        _post(f"/api/logs/{error_id}/note", {"text": text})
    except Exception as exc:  # noqa: BLE001
        _logs_fail(exc)
    console.print(f"[green]Noted #{error_id}.[/]")


@logs_app.command("stats")
def logs_stats_cli() -> None:
    """Counts by state. For the rows themselves, use `logs list`."""
    _logs_up()
    try:
        data = _get("/api/logs/stats")
    except Exception as exc:  # noqa: BLE001
        _logs_fail(exc)
    if not isinstance(data, dict):
        console.print("[red]Unexpected response from /api/logs/stats.[/]")
        raise typer.Exit(1)
    console.print(
        f"active {data.get('active', 0)}  acknowledged {data.get('acknowledged', 0)}  "
        f"snoozed {data.get('snoozed', 0)}  resolved {data.get('resolved', 0)}  "
        f"verified {data.get('verified', 0)}  wontfix {data.get('wontfix', 0)}"
    )


# Stored workflow runs (WFL1-02). `run` starts one and, unless --detach, follows
# it: one line per step as it changes, until the run ends. Ctrl+C stops the
# printing, not the run.
_RUN_POLL_SECONDS = 2.0
_RUN_ENDED = ("done", "failed", "cancelled", "stopped")  # arch:deterministic — the run states that end following


def _run_inputs(pairs: list[str]) -> dict:
    """``--input key=value`` pairs; a key given twice becomes a list."""
    out: dict = {}
    for pair in pairs:
        key, sep, value = pair.partition("=")
        if not sep or not key.strip():
            console.print(f"[red]--input needs key=value, not {pair!r}[/red]")
            raise typer.Exit(2)
        key = key.strip()
        if key in out:
            out[key] = (out[key] if isinstance(out[key], list) else [out[key]]) + [value]
        else:
            out[key] = value
    return out


def _run_step_line(step: dict) -> str:
    """One step as a line: its state, and why when it failed or was skipped."""
    line = f"  {step.get('state', '?'):<8} {step.get('label') or step.get('id')}"
    if step.get("turn", 1) and int(step.get("turn") or 1) > 1:
        line += f" (turn {step['turn']})"
    why = step.get("detail") or step.get("reason") or ""
    if step.get("state") in ("failed", "skipped") and why:
        line += f" - {' '.join(str(why).split())[:160]}"
    return line


def _print_run(run: dict) -> None:
    counts = run.get("counts") or {}
    console.print(
        f"{run.get('id')}  {run.get('workflow_name') or run.get('workflow_id')}  {run.get('status')}  "
        f"{counts.get('passed', 0)} of {counts.get('total', 0)} steps",
        markup=False,
    )
    for step in run.get("steps") or []:
        if step.get("counted", True):
            console.print(_console_safe(_run_step_line(step)), markup=False)
    if run.get("end_note") and run.get("status") != "done":
        console.print(f"  {_console_safe(str(run['end_note']))[:300]}", markup=False)
    _print_standing(run)


def _print_standing(run: dict) -> None:
    """The run page's standing in text (WFL1-03): each named phase's count,
    the step the run is at and what to do next, the ways back taken. Read from
    the route's ``standing``, so the command and the page cannot disagree."""
    st = run.get("standing") or {}
    labels = {s.get("id"): s.get("label") or s.get("id") for s in st.get("steps") or []}
    phases = [p for p in st.get("phases") or [] if p.get("label")]
    if phases:
        console.print(_console_safe("  " + " | ".join(
            f"{p['label']} {p.get('passed', 0)} of {p.get('total', 0)}" for p in phases)), markup=False)
    nxt = st.get("next")
    if nxt:
        where = f"step {nxt.get('number')} ({nxt.get('label')})" if nxt.get("step") else ""
        if nxt.get("action") == "retry":
            text = f"Next: run it again from {where}: agntspace workflow retry {run.get('id')}"
        elif nxt.get("action") == "deciding":
            text = "Next: the supervisor is choosing the next step" + (f"; {where} is next in order" if where else "")
        else:
            text = f"Now: {where}"
        # soft_wrap: a command the person copies must not be broken across lines.
        console.print(_console_safe(text), markup=False, soft_wrap=True)
    for way in st.get("ways_back") or []:
        if way.get("taken"):
            console.print(_console_safe(
                f"  way back {labels.get(way['from'], way['from'])} -> {labels.get(way['to'], way['to'])}: "
                f"taken {way['taken']} time{'s' if way['taken'] != 1 else ''}"), markup=False)


def _http_problem(exc) -> str:  # noqa: ANN001
    """The route's own words for a refusal, with every problem it named."""
    try:
        detail = exc.response.json().get("detail") or {}
    except Exception:  # noqa: BLE001
        return _console_safe(exc.response.text)
    if not isinstance(detail, dict):
        return _console_safe(str(detail))
    lines = [str(detail.get("message") or detail.get("error") or "")]
    lines += [f"  - {p}" for p in detail.get("problems") or []]
    return _console_safe("\n".join(lines))


@workflow_app.command("run")
def workflow_run_cli(
    workflow_id: str = typer.Argument(..., help="Workflow id (see `agntspace workflow list`)"),
    context: str = typer.Option("", help="Free text for the run: the target, the question, any instruction"),
    inputs: list[str] = typer.Option([], "--input", help="A declared input as key=value; repeat a key for a list"),
    detach: bool = typer.Option(False, "--detach", help="Start the run and return at once"),
) -> None:
    """Start a stored workflow run and follow it. The run goes on without this command."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import time

    import httpx
    try:
        run = _post("/api/workflow-runs", {"workflow_id": workflow_id, "inputs": _run_inputs(inputs), "context": context})
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not started:[/red] {_http_problem(exc)}", markup=True)
        raise typer.Exit(1) from None
    console.print(f"Started {run['id']} ({run.get('workflow_name') or workflow_id}).", markup=False)
    if detach:
        console.print(f"Follow it with: agntspace workflow show {run['id']}", markup=False)
        return
    seen: dict[str, tuple] = {}
    try:
        while True:
            for step in run.get("steps") or []:
                key = (step.get("state"), step.get("turn"))
                if step.get("counted", True) and seen.get(step["id"]) != key and step.get("state") != "todo":
                    seen[step["id"]] = key
                    console.print(_console_safe(_run_step_line(step)), markup=False)
            if run.get("status") in _RUN_ENDED:
                break
            time.sleep(_RUN_POLL_SECONDS)
            run = _get(f"/api/workflow-runs/{run['id']}")
    except KeyboardInterrupt:
        console.print(f"\nStopped following. The run goes on: agntspace workflow show {run['id']}", markup=False)
        return
    counts = run.get("counts") or {}
    status = str(run.get("status"))
    color = "green" if status == "done" else "yellow"
    console.print(f"[{color}]{status}[/{color}] {counts.get('passed', 0)} of {counts.get('total', 0)} steps")
    if status != "done":
        if run.get("end_note"):
            console.print(f"  {_console_safe(str(run['end_note']))[:300]}", markup=False)
        if status in ("failed", "cancelled", "stopped"):
            console.print(f"Run it again from where it ended: agntspace workflow retry {run['id']}", markup=False)
        raise typer.Exit(1)


@workflow_app.command("runs")
def workflow_runs_cli(
    workflow_id: str = typer.Option("", "--workflow", help="Only runs of this workflow"),
    status: str = typer.Option("", "--status", help="queued, running, done, failed, cancelled or stopped"),
    limit: int = typer.Option(20, help="How many to show"),
    offset: int = typer.Option(0, help="How many to skip"),
) -> None:
    """Stored workflow runs, newest first."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    page = _get("/api/workflow-runs", {"workflow_id": workflow_id, "status": status, "limit": limit, "offset": offset})
    items = page.get("items") or []
    for run in items:
        counts = run.get("counts") or {}
        console.print(
            f"{run['id']}  {str(run.get('status')):<9} {counts.get('passed', 0)}/{counts.get('total', 0)}  "
            f"{run.get('workflow_name') or run.get('workflow_id')}  {str(run.get('created_at') or '')[:16]}",
            markup=False,
        )
    total = int(page.get("total") or 0)
    shown = f"showing {offset + 1}-{offset + len(items)} of {total}" if items else f"none of {total}"
    by_status = ", ".join(f"{k} {v}" for k, v in sorted((page.get("counts") or {}).items()))
    console.print(f"{shown}" + (f" ({by_status})" if by_status else ""), markup=False)


@workflow_app.command("show")
def workflow_show_cli(run_id: str = typer.Argument(..., help="The run id (wfr-...)")) -> None:
    """One stored run: every step with its state, and the supervisor's moves."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        run = _get(f"/api/workflow-runs/{run_id}")
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not found:[/red] {_http_problem(exc)}")
        raise typer.Exit(1) from None
    _print_run(run)
    moves = [e for e in run.get("events") or [] if e.get("what") == "move" and e.get("who") == "supervisor"]
    for event in moves[-5:]:
        data = event.get("data") or {}
        console.print(
            _console_safe(f"  supervisor: {data.get('move')} {event.get('step_id') or ''} {event.get('reason') or ''}".rstrip()),
            markup=False,
        )


@workflow_app.command("cancel")
def workflow_cancel_cli(run_id: str = typer.Argument(..., help="The run id (wfr-...)")) -> None:
    """Cancel a stored run; a running step stops within a few seconds."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        run = _post(f"/api/workflow-runs/{run_id}/cancel", {})
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not cancelled:[/red] {_http_problem(exc)}")
        raise typer.Exit(1) from None
    if run.get("cancelling"):
        console.print(f"Cancelling {run_id}: its running step stops within a few seconds.", markup=False)
    else:
        console.print(f"Cancelled {run_id}.", markup=False)


@workflow_app.command("retry")
def workflow_retry_cli(
    run_id: str = typer.Argument(..., help="The run id (wfr-...)"),
    step: str = typer.Option("", "--step", help="The step to run again from (default: the failed or cancelled one)"),
) -> None:
    """Run an ended run again from a step, keeping the results before it."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        run = _post(f"/api/workflow-runs/{run_id}/retry", {"step_id": step})
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not retried:[/red] {_http_problem(exc)}")
        raise typer.Exit(1) from None
    console.print(f"Running {run_id} again from {run.get('retried_from')}. Follow it with: agntspace workflow show {run_id}", markup=False)


@workflow_app.command("list")
def workflow_list_cli(mine: bool = typer.Option(False, "--mine", help="Only your own workflows")) -> None:
    """The catalog — shipped and user-authored — with each workflow's steps."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        data = _get("/api/orchestrator/workflows")
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Failed:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    rows = [w for w in (data.get("items") or []) if not mine or w.get("origin") == "user"]
    if not rows:
        console.print("No workflows." if mine else "The catalog is empty.")
        return
    from rich.table import Table

    table = Table(title=f"Workflows ({len(rows)} of {data.get('total', len(rows))})")
    for col in ("id", "name", "supervisor", "origin", "steps"):
        table.add_column(col)
    for w in rows:
        steps = " -> ".join(f"{s['id']}({s['agent_key']})" for s in w.get("steps") or [])
        table.add_row(str(w.get("id")), _console_safe(str(w.get("name") or "")), str(w.get("supervisor")), str(w.get("origin")), _console_safe(steps))
    console.print(table)
    for w in rows:
        for warning in w.get("warnings") or []:
            console.print(f"[yellow]{w['id']}: {_console_safe(warning)}[/yellow]")
    for sk in data.get("skipped") or []:
        console.print(f"[red]skipped {sk.get('path')}: {'; '.join(sk.get('errors') or [])}[/red]")


@workflow_app.command("create")
def workflow_create_cli(file: str = typer.Argument(..., help="A YAML file with id, name, supervisor, steps (same shape as the shipped catalog)")) -> None:
    """Author a workflow from a YAML file; it lands in agntspace/system/workflows/<id>.yaml and loads at once."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    import yaml

    try:
        doc = yaml.safe_load(Path(file).read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        console.print(f"[red]Cannot read {file}:[/red] {exc}")
        raise typer.Exit(2) from None
    if not isinstance(doc, dict):
        console.print("[red]The file must be a YAML mapping (id, name, supervisor, steps).[/red]")
        raise typer.Exit(2)
    try:
        data = _post("/api/orchestrator/workflows", doc)
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Refused:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    wf = data.get("workflow") or {}
    console.print(f"[green]Created[/green] {wf.get('id')} — {len(wf.get('steps') or [])} step(s), supervisor {wf.get('supervisor')}")
    for warning in wf.get("warnings") or []:
        console.print(f"[yellow]{_console_safe(warning)}[/yellow]")


@workflow_app.command("delete")
def workflow_delete_cli(workflow_id: str = typer.Argument(..., help="A user workflow id")) -> None:
    """Remove one of your workflows (its file goes to the vault trash)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        _delete(f"/api/orchestrator/workflows/{workflow_id}")
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Refused:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    console.print(f"Removed {workflow_id}.")


# ── email (bots B4, 2026-09-06): the CLI twin of the mail tools + Settings → Email ──
email_app = typer.Typer(help="Mail: your connected mailboxes, an inbox, drafts and sends. A send is confirmed at the prompt (contract confirm tier) - the same gate the agent's send_email goes through.")
app.add_typer(email_app, name="email")


def _email_attachment_refs(attach: list[str] | None) -> list[dict]:
    """``project:area/path`` or ``project:path`` → ``{project, path, area}``."""
    refs: list[dict] = []
    for raw in attach or []:
        project, sep, rest = raw.partition(":")
        if not sep or not project.strip() or not rest.strip():
            raise typer.BadParameter(f"--attach expects project:area/path (got {raw!r})")
        head, slash, tail = rest.partition("/")
        if slash and head in ("workspace", "output", "downloads"):
            refs.append({"project": project.strip(), "area": head, "path": tail})
        else:
            refs.append({"project": project.strip(), "area": "workspace", "path": rest})
    return refs


def _email_body_text(body: str, body_file: str) -> str:
    if body_file:
        try:
            return Path(body_file).read_text(encoding="utf-8")
        except OSError as exc:
            raise typer.BadParameter(f"cannot read --body-file: {exc}") from None
    if not body:
        raise typer.BadParameter("give --body or --body-file")
    return body


@email_app.command("accounts")
def email_accounts_cli() -> None:
    """The connected mailboxes and their ids (pass one as --account)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    rows = _get("/api/email/accounts")
    if not rows:
        console.print("No mailbox is connected (Settings -> Email).")
        return
    from rich.table import Table

    table = Table(title=f"Mailboxes ({len(rows)})")
    for col in ("id", "address", "kind", "connected"):
        table.add_column(col)
    for r in rows:
        table.add_row(str(r.get("id")), _console_safe(str(r.get("email") or "")), str(r.get("kind") or "imap"), "yes" if r.get("connected") else "no")
    console.print(table)


@email_app.command("summary")
def email_summary_cli(
    hours: int = typer.Option(24, "--hours", help="Count the messages that arrived in this many hours"),
) -> None:
    """Every mailbox at a glance: unread, new in the last day, the newest few. A mailbox that cannot be read says why."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _get("/api/email/summary", {"hours": hours}, timeout=60)
    rows = data.get("items", []) if isinstance(data, dict) else []
    if not rows:
        console.print("No mailbox is connected (Settings -> Email).", markup=False)
        return
    for r in rows:
        name = r.get("address") or r.get("id")
        if not r.get("readable"):
            console.print(_console_safe(f"{name}: cannot be read - {r.get('message') or r.get('reason')}"), markup=False, highlight=False)
            continue
        received = f"{r.get('received')}+" if r.get("received_capped") else str(r.get("received"))
        console.print(
            _console_safe(f"{name}: {r.get('unread')} unread, {received} in the last {data.get('hours', hours)} h"),
            markup=False,
            highlight=False,
        )
        for m in r.get("latest") or []:
            mark = " " if m.get("is_read") else "*"
            console.print(_console_safe(f"  {mark} {m.get('sender', '')} - {m.get('subject', '')}"), markup=False, highlight=False, soft_wrap=True)


@email_app.command("learning")
def email_learning_cli(
    limit: int = typer.Option(20, "--limit", help="How many of the newest drafts to list"),
) -> None:
    """What the agent learned from your draft edits: each draft it saved, and whether you sent it as written or edited it."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _get("/api/email/learning", {"limit": limit}, timeout=30)
    counts = data.get("counts") or {}
    console.print(
        f"{data.get('total', 0)} draft(s): {counts.get('sent_edited', 0)} edited by you, "
        f"{counts.get('sent_as_is', 0)} sent as written, {counts.get('open', 0)} not sent yet, "
        f"{counts.get('discarded', 0)} never sent.",
        markup=False,
    )
    for r in data.get("items") or []:
        console.print(
            _console_safe(f"  [{r.get('status')}] {r.get('created_at', '')[:16]}  {r.get('to', '')}  {r.get('subject', '')}"),
            markup=False, highlight=False, soft_wrap=True,
        )
    if data.get("has_more"):
        console.print(f"  (showing {len(data.get('items') or [])} of {data.get('total', 0)})", markup=False)
    rules = data.get("rules") or []
    if rules:
        console.print(f"{len(rules)} style rule(s) the agent follows (remove one with: agntspace email rule-remove <id>):", markup=False)
        for r in rules:
            console.print(_console_safe(f"  {r.get('rule_id')}  {r.get('text')}"), markup=False, highlight=False, soft_wrap=True)


@email_app.command("rule-remove")
def email_rule_remove_cli(
    rule_id: str = typer.Argument(..., help="The rule's id, as `agntspace email learning` lists it"),
) -> None:
    """Stop following an approved email style rule. It is not proposed again for the cooldown (60 days by default)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx

    try:
        res = _delete(f"/api/email/learning/rules/{rule_id}", timeout=30)
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 404:
            console.print(f"No active style rule with id {rule_id}. List them with: agntspace email learning", markup=False)
            raise typer.Exit(1) from e
        raise
    console.print(_console_safe(f"Removed: {res.get('text', rule_id)}"), markup=False, highlight=False)


@email_app.command("inbox")
def email_inbox_cli(
    account: str = typer.Option("default", "--account", "-a", help="Mailbox id (see `agntspace email accounts`)"),
    folder: str = typer.Option("INBOX", help="Folder"),
    limit: int = typer.Option(10, help="How many"),
    unread: bool = typer.Option(False, "--unread", help="Unread only"),
    query: str = typer.Option("", help="Server-side search"),
) -> None:
    """List a mailbox folder."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        data = _get("/api/email/inbox", params={"account": account, "folder": folder, "limit": limit, "unread_only": unread, "query": query})
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Failed:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    items = data.get("items") or []
    console.print(f"{data.get('mailbox') or data.get('account')} / {data.get('folder')}: {len(items)} message(s)" + (" (more available)" if data.get("has_more") else ""))
    for e in items:
        flag = " " if e.get("is_read") else "*"
        console.print(f"{flag} {e.get('uid')}  {_console_safe(str(e.get('date') or ''))[:22]}  {_console_safe(str(e.get('sender') or ''))[:32]}  {_console_safe(str(e.get('subject') or ''))[:70]}")


@email_app.command("read")
def email_read_cli(
    uid: str = typer.Argument(..., help="Message uid (from `agntspace email inbox`)"),
    account: str = typer.Option("default", "--account", "-a"),
    folder: str = typer.Option("INBOX"),
) -> None:
    """Read one message (its message_id is what a reply threads on)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        m = _get(f"/api/email/message/{uid}", params={"account": account, "folder": folder})
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Failed:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    for key in ("mailbox", "folder", "date", "sender", "to", "cc", "subject", "message_id"):
        if m.get(key):
            console.print(f"[dim]{key}:[/dim] {_console_safe(str(m[key]))}")
    console.print("")
    console.print(_console_safe(str(m.get("body") or "")))


@email_app.command("draft")
def email_draft_cli(
    to: str = typer.Option(..., "--to"),
    subject: str = typer.Option(..., "--subject"),
    body: str = typer.Option("", "--body"),
    body_file: str = typer.Option("", "--body-file"),
    cc: str = typer.Option("", "--cc"),
    attach: list[str] = typer.Option(None, "--attach", help="project:area/path (area = workspace|output|downloads)"),
    account: str = typer.Option("default", "--account", "-a"),
) -> None:
    """Save a draft in the mailbox's Drafts folder."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    payload = {"to": to, "subject": subject, "body": _email_body_text(body, body_file), "cc": cc, "attachments": _email_attachment_refs(attach)}
    try:
        data = _post("/api/email/draft", payload, params={"account": account})
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not saved:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    console.print(f"[green]Draft saved[/green] in {data.get('mailbox') or data.get('account')}: {_console_safe(subject)}")


@email_app.command("send")
def email_send_cli(
    to: str = typer.Option(..., "--to"),
    subject: str = typer.Option("", "--subject", help="May be empty for a reply (the thread's subject is kept)"),
    body: str = typer.Option("", "--body"),
    body_file: str = typer.Option("", "--body-file"),
    cc: str = typer.Option("", "--cc"),
    bcc: str = typer.Option("", "--bcc"),
    reply_to: str = typer.Option("", "--reply-to", help="uid of the message to reply to (threads the reply)"),
    folder: str = typer.Option("INBOX", help="Folder the --reply-to uid lives in"),
    attach: list[str] = typer.Option(None, "--attach", help="project:area/path (area = workspace|output|downloads)"),
    account: str = typer.Option("default", "--account", "-a", help="Mailbox id (see `agntspace email accounts`)"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Confirm without the prompt"),
) -> None:
    """Send a message from one mailbox. The contract's confirm tier asks before it leaves."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    payload = {
        "to": to, "subject": subject, "body": _email_body_text(body, body_file), "cc": cc, "bcc": bcc,
        "reply_to_uid": reply_to, "folder": folder, "attachments": _email_attachment_refs(attach),
    }
    confirmed = {"X-Contract-Confirmed": "true"}

    def _send(headers: dict | None) -> dict:
        return _post("/api/email/send", payload, params={"account": account}, headers=headers, timeout=120)

    try:
        data = _send(confirmed if yes else None)
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code != 428 or yes:
            console.print(f"[red]Not sent:[/red] {_console_safe(exc.response.text)}")
            raise typer.Exit(1) from None
        # The contract's confirm tier: show the literal message, then ask.
        console.print(f"[bold]From:[/bold] mailbox {account}")
        console.print(f"[bold]To:[/bold] {_console_safe(to)}" + (f"   [bold]Cc:[/bold] {_console_safe(cc)}" if cc else "") + (f"   [bold]Bcc:[/bold] {_console_safe(bcc)}" if bcc else ""))
        console.print(f"[bold]Subject:[/bold] {_console_safe(subject) or '(thread subject)'}")
        if reply_to:
            console.print(f"[bold]In reply to:[/bold] uid {reply_to} in {folder}")
        if payload["attachments"]:
            console.print("[bold]Attachments:[/bold] " + ", ".join(f"projects/{a['project']}/{a['area']}/{a['path']}" for a in payload["attachments"]))
        console.print("")
        console.print(_console_safe(payload["body"]))
        console.print("")
        if not typer.confirm("Send this email?", default=False):
            console.print("Not sent.")
            raise typer.Exit(1) from None
        try:
            data = _send(confirmed)
        except httpx.HTTPStatusError as exc2:
            console.print(f"[red]Not sent:[/red] {_console_safe(exc2.response.text)}")
            raise typer.Exit(1) from None
    line = f"[green]Sent[/green] from {data.get('mailbox') or data.get('account')} to {_console_safe(str(data.get('to')))}: {_console_safe(str(data.get('subject') or ''))}"
    if data.get("in_reply_to"):
        line += " (reply in thread)"
    console.print(line)
    if data.get("message_id"):
        console.print(f"[dim]Message-ID {data['message_id']}[/dim]")
    for name in data.get("attachments") or []:
        console.print(f"[dim]attached {_console_safe(str(name))}[/dim]")


@app.command()
def scrape(
    url: str = typer.Argument(..., help="URL to scrape"),
    kb: str = typer.Option("main", help="Target KB slug (default: main; legacy alias: general)"),
    filename: str | None = typer.Option(None, help="Custom filename"),
) -> None:
    """Scrape a URL into a knowledge base."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    console.print(f"[dim]Scraping {url}...[/dim]")
    payload: dict = {"url": url}
    if filename:
        payload["filename"] = filename
    data = _post(f"/api/kb/{kb}/scrape", payload, timeout=60)
    console.print(f"[green]Saved:[/green] {data.get('path', data.get('filename', '?'))}")


@app.command()
def heartbeat(
    limit: int = typer.Option(20, help="Number of recent pulses"),
) -> None:
    """Show recent heartbeat pulses."""
    base = _get_base_url()
    if not _check_server(base):
        return
    data = _get("/api/heartbeat/history", {"limit": limit})
    pulses = data if isinstance(data, list) else data.get("pulses", [])
    if not pulses:
        console.print("[dim]No heartbeat data.[/dim]")
        return
    table = Table(title="Heartbeat")
    table.add_column("Time", style="dim")
    table.add_column("Type")
    table.add_column("Status")
    table.add_column("Tasks")
    for p in pulses[-limit:]:
        table.add_row(
            p.get("ts", "")[:19],
            p.get("pulse_type", ""),
            p.get("status", ""),
            str(p.get("active_tasks", 0)),
        )
    console.print(table)


@app.command()
def plugins() -> None:
    """List plugins and their status."""
    base = _get_base_url()
    if not _check_server(base):
        return
    data = _get("/api/plugins")
    items = data.get("plugins", []) if isinstance(data, dict) else data
    if not items:
        console.print("[dim]No plugins installed.[/dim]")
        return
    table = Table(title="Plugins")
    table.add_column("Name")
    table.add_column("Version")
    table.add_column("Enabled")
    table.add_column("Tools")
    for p in items:
        tools = p.get("provides", {}).get("tools", [])
        table.add_row(
            p.get("title", p.get("name", "?")),
            p.get("version", "?"),
            "[green]Yes[/green]" if p.get("enabled") else "[red]No[/red]",
            str(len(tools)),
        )
    console.print(table)


@app.command(name="onenote-import")
def onenote_import_cmd(
    target_folder: str = typer.Option("OneNote", help="Vault subfolder for imports."),
    notebook: list[str] = typer.Option(
        None,
        "--notebook",
        "-n",
        help="Restrict to these notebook names (repeatable). Omit for all.",
    ),
    full: bool = typer.Option(
        False,
        "--full",
        help="Force a full re-import (ignore the incremental state file).",
    ),
    follow: bool = typer.Option(
        True,
        "--follow/--no-follow",
        help="Poll /progress and print live counters until the job finishes.",
    ),
) -> None:
    """Import OneNote notebooks (Windows-only) and optionally follow progress.

    Kicks off an async import via the onenote-import plugin's /run endpoint,
    then polls /progress/{job_id} every second. Ctrl-C stops following but
    the import continues in the background — re-attach with
    ``agntspace onenote-progress <job_id>``.
    """

    base = _get_base_url()
    if not _check_server(base):
        return
    payload = {
        "target_folder": target_folder,
        "notebooks": list(notebook) if notebook else None,
        "incremental": not full,
    }
    resp = _post("/api/plugins/onenote-import/run", payload)
    job_id = resp.get("job_id") if isinstance(resp, dict) else None
    if not job_id:
        console.print(f"[red]Failed to start import:[/red] {resp}")
        return
    console.print(
        f"[bold green]Import started[/bold green]  "
        f"[dim]job_id={job_id}  target={target_folder}[/dim]"
    )
    if not follow:
        console.print(
            f"[dim]Poll with:[/dim] agntspace onenote-progress {job_id}"
        )
        return

    try:
        _follow_onenote_job(base, job_id)
    except KeyboardInterrupt:
        console.print(
            f"\n[yellow]Detached.[/yellow] Import continues in the background. "
            f"Reattach: agntspace onenote-progress {job_id}"
        )


@app.command(name="onenote-progress")
def onenote_progress_cmd(
    job_id: str = typer.Argument(..., help="Job id returned by `onenote-import`."),
) -> None:
    """Follow an already-running OneNote import job until it finishes."""
    base = _get_base_url()
    if not _check_server(base):
        return
    try:
        _follow_onenote_job(base, job_id)
    except KeyboardInterrupt:
        console.print("\n[yellow]Detached.[/yellow]")


def _follow_onenote_job(base: str, job_id: str) -> None:
    """Poll the plugin's /progress endpoint and print live counters.

    Uses carriage-return line refresh (no rich progress bar) so it works
    cleanly inside subprocess captures, docker logs, and SSH sessions
    where animated widgets render as garbage.
    """
    import sys
    import time

    last_state = ""
    while True:
        data = _get(f"/api/plugins/onenote-import/progress/{job_id}")
        if isinstance(data, dict) and "detail" in data and "state" not in data:
            console.print(f"[red]{data['detail']}[/red]")
            return
        state = data.get("state", "?")
        imported = data.get("pages_imported", 0)
        skipped = data.get("pages_skipped", 0)
        errs = data.get("errors_count", 0)
        total = data.get("pages_total", 0)
        processed = data.get("pages_processed", 0)
        current = data.get("current_page", "") or "—"
        notebook = data.get("current_notebook", "") or "—"
        eta = data.get("eta_s")
        eta_s = f"ETA {int(eta)}s" if isinstance(eta, (int, float)) else "ETA —"
        bar_width = 24
        ratio = data.get("progress_ratio", 0.0) or 0.0
        filled = int(bar_width * ratio)
        bar = "#" * filled + "-" * (bar_width - filled)
        line = (
            f"[{bar}] {processed}/{total}  "
            f"ok:{imported} skip:{skipped} err:{errs}  "
            f"{eta_s}  [{notebook} / {current[:30]}]"
        )
        sys.stdout.write("\r" + line.ljust(120))
        sys.stdout.flush()

        if state in {"completed", "failed", "cancelled"}:
            sys.stdout.write("\n")
            sys.stdout.flush()
            summary = data.get("summary") or {}
            if state == "completed":
                console.print(
                    f"[bold green]Completed[/bold green]  "
                    f"imported={summary.get('pages_imported', imported)} "
                    f"skipped={summary.get('pages_skipped', skipped)} "
                    f"errors={summary.get('errors_count', errs)}"
                )
            elif state == "cancelled":
                console.print(
                    f"[yellow]Cancelled[/yellow]  "
                    f"imported={imported} skipped={skipped}"
                )
            else:
                console.print(
                    f"[red]Failed[/red]  "
                    f"reason={data.get('error', 'unknown')}"
                )
            return
        if state != last_state:
            last_state = state
        time.sleep(1.0)


@app.command()
def video(
    target: str = typer.Argument(..., help="wiki:slug | kb:slug | project:slug | journal:YYYY-MM-DD | url:https://..."),
    duration: int = typer.Option(60, "--duration", "-d", help="Target duration in seconds (5-300)"),
    voice: str = typer.Option("liam", "--voice", "-v", help="Voice: liam | ava | guy | clara | ryan | sonia"),
    style: str = typer.Option("walkthrough", "--style", "-s", help="Style: walkthrough | tutorial | promo"),
    no_follow: bool = typer.Option(False, "--no-follow", help="Return immediately after queuing; don't poll"),
) -> None:
    """Render a narrated .mp4 video from any vault artifact or URL.

    Kicks off a headless-browser recording, generates voiceover narration
    via piper-tts (fallback to pyttsx3), and composes the final file.
    Requires the [video] extra: pip install 'agntspace[video]'.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        job = _post("/api/video", {
            "target": target,
            "duration_seconds": duration,
            "voice": voice,
            "style": style,
        })
    except Exception as exc:
        console.print(f"[red]Failed to queue render:[/red] {exc}")
        raise typer.Exit(1) from exc
    job_id = job.get("job_id", "")
    console.print(f"[green]Queued[/green] job [bold]{job_id}[/bold] for [cyan]{target}[/cyan]")
    if no_follow:
        console.print(f"Poll: [bold]agntspace video-progress {job_id}[/bold]")
        return
    _follow_video_job(job_id)


@app.command(name="video-progress")
def video_progress(job_id: str = typer.Argument(..., help="Job id returned by 'agntspace video'")) -> None:
    """Reattach to a running video render and stream live progress."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    _follow_video_job(job_id)


@app.command(name="review-list")
def review_list(limit: int = typer.Option(50, "--limit", min=1, max=200)) -> None:
    """List image and video outputs available in the review desk."""
    data = _get(f"/api/review/assets?limit={limit}")
    items = data.get("items", [])
    if not items:
        console.print("[dim]No reviewable outputs.[/dim]")
        return
    for item in items:
        producer = item.get("producing_skill") or "producer unknown"
        console.print(f"[cyan]{item.get('id')}[/cyan]  {item.get('kind')}  {item.get('title')}  [dim]{producer}[/dim]")


@app.command(name="review-comment")
def review_comment(
    asset_id: str = typer.Argument(..., help="Asset id from agntspace review-list"),
    note: str = typer.Argument(..., help="Review feedback"),
    at: float | None = typer.Option(None, "--at", min=0, help="Video timestamp in seconds"),
    x: float | None = typer.Option(None, "--x", min=0, max=1, help="Image pin x ratio"),
    y: float | None = typer.Option(None, "--y", min=0, max=1, help="Image pin y ratio"),
) -> None:
    """Add a durable timestamp or image-coordinate review comment."""
    if (x is None) != (y is None):
        console.print("[red]Image pins require both --x and --y.[/red]")
        raise typer.Exit(2)
    item = _post("/api/review/comments", {
        "asset_id": asset_id, "body": note, "time_seconds": at,
        "x_ratio": x, "y_ratio": y,
    })
    console.print(f"[green]Review pin added.[/green] id={item.get('id')} asset={asset_id}")


@app.command(name="review-teach")
def review_teach(comment_id: int = typer.Argument(..., min=1, help="Review comment id")) -> None:
    """Send one pinned comment to its server-verified producing skill."""
    result = _post(f"/api/review/comments/{comment_id}/teach", {})
    suffix = " (already taught)" if result.get("already_taught") else ""
    console.print(f"[green]Skill note ready.[/green] {result.get('skill', '')} note={result.get('note_id')}{suffix}")


@app.command(name="review-delete")
def review_delete(comment_id: int = typer.Argument(..., min=1, help="Review comment id")) -> None:
    """Delete one pinned review comment."""
    _delete(f"/api/review/comments/{comment_id}")
    console.print(f"[green]Review pin deleted.[/green] id={comment_id}")


def _follow_video_job(job_id: str) -> None:
    """Poll /api/video/jobs/{id} until terminal state; print a one-line live progress bar."""
    import time
    last_phase = ""
    while True:
        try:
            data = _get(f"/api/video/jobs/{job_id}")
        except Exception as exc:
            console.print(f"[red]Poll failed:[/red] {exc}")
            raise typer.Exit(1) from exc
        state = data.get("state", "?")
        phase = data.get("phase", "")
        ratio = float(data.get("progress_ratio", 0.0))
        bar_len = 24
        filled = int(ratio * bar_len)
        bar = "#" * filled + "-" * (bar_len - filled)
        label = phase or state
        print(f"\r[{bar}] {int(ratio*100):>3}%  {label:<14} job={job_id}", end="", flush=True)

        if state == "completed":
            print()
            path = data.get("path", "")
            dur = data.get("duration_actual", 0.0)
            words = data.get("narration_word_count", 0)
            provider = data.get("tts_provider_used", "")
            console.print(f"[green]Done.[/green] {path} ({dur:.1f}s, {words} words, TTS: {provider})")
            return
        if state in ("failed", "cancelled"):
            print()
            console.print(f"[red]{state.capitalize()}:[/red] {data.get('error', 'unknown')}")
            raise typer.Exit(1)
        if phase and phase != last_phase:
            last_phase = phase
        time.sleep(1.5)


@app.command()
def transcribe(
    url: str = typer.Argument(..., help="Video/audio URL — YouTube, TikTok, X, Instagram, Facebook, podcasts, ..."),
    kb: str = typer.Option("", "--kb", help="Target knowledge base slug (empty = automatic)"),
    polish: bool | None = typer.Option(None, "--polish/--no-polish", help="LLM cleanup pass (default: skill config)"),
    keep_media: bool | None = typer.Option(None, "--keep-media/--no-keep-media", help="Keep the audio in the KB library (default: skill config)"),
    on_conflict: str = typer.Option("", "--on-conflict", help="If already transcribed: skip | replace | duplicate (default: ask)"),
    no_follow: bool = typer.Option(False, "--no-follow", help="Return immediately after queuing; don't poll"),
) -> None:
    """Transcribe a video/audio URL into the knowledge base.

    Prefers the platform's human-authored captions; otherwise downloads the
    audio and transcribes it with the local/cloud STT chain. The clean
    transcript lands in the KB inbox and is ingested automatically.
    Requires the [media] extra: pip install 'agntspace[media]'.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    body: dict = {"url": url, "kb": kb}
    if polish is not None:
        body["polish"] = polish
    if keep_media is not None:
        body["keep_media"] = keep_media
    if on_conflict:
        body["on_conflict"] = on_conflict
    try:
        job = _post("/api/media/transcribe", body)
    except Exception as exc:
        # The interactive conflict: 409 carries the standard options.
        if "409" in str(exc):
            console.print("[yellow]Already transcribed.[/yellow] This video has a transcript in the knowledge base.")
            console.print("Choose: [bold]--on-conflict replace[/bold] (delete + redo), [bold]--on-conflict duplicate[/bold] (second copy), or [bold]--on-conflict skip[/bold] (keep existing).")
            raise typer.Exit(1) from exc
        console.print(f"[red]Failed to queue transcription:[/red] {exc}")
        raise typer.Exit(1) from exc
    job_id = job.get("job_id", "")
    console.print(f"[green]Queued[/green] job [bold]{job_id}[/bold] for [cyan]{url}[/cyan]")
    if no_follow:
        console.print(f"Poll: [bold]agntspace transcribe-progress {job_id}[/bold]")
        return
    _follow_media_job(int(job_id))


@app.command(name="transcribe-derive")
def transcribe_derive(
    job_id: int = typer.Argument(..., help="Job id from 'agntspace transcribe' / the /media page"),
    kind: str = typer.Argument(..., help="Derivative kind: summary | quotes | mentions"),
) -> None:
    """Queue an on-demand derivative (summary / key quotes) for a transcript.

    The result is written INTO the transcript document as its own section,
    so search, chat and the wiki all see it.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    if kind not in ("summary", "quotes", "mentions"):
        console.print("[red]Unknown kind.[/red] Use: summary | quotes | mentions")
        raise typer.Exit(1)
    try:
        res = _post(f"/api/media/jobs/{job_id}/derive", {"kind": kind})
    except Exception as exc:
        console.print(f"[red]Could not queue the derivative:[/red] {exc}")
        raise typer.Exit(1) from exc
    console.print(
        f"[green]Queued.[/green] {kind} for job {job_id} "
        f"(derive job {res.get('derive_job_id', '?')}) - the section lands in the "
        "transcript document when done."
    )


@app.command(name="transcript-mentions")
def transcript_mentions(
    query: str = typer.Argument("", help="Text to find (a name, a product, a book). Empty = everything."),
    category: str = typer.Option(
        "", "--category", "-c",
        help="speakers | people | products | books | organizations | ideas | advice | links | numbers",
    ),
    limit: int = typer.Option(30, "--limit", "-n", help="At most this many rows"),
) -> None:
    """Search who and what your transcripts mention (checked against the text)."""
    from rich.markup import escape

    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        data = _get("/api/media/mentions", {"q": query, "category": category, "limit": limit})
    except Exception as exc:
        console.print(f"[red]Could not search transcript mentions:[/red] {exc}")
        raise typer.Exit(1) from exc
    items = data.get("items") or []
    for row in items:
        label = row.get("name") or row.get("text") or row.get("url") or row.get("value") or ""
        times = ", ".join(f"[{t}]" for t in row.get("times") or [])
        console.print(
            f"[bold]{escape(str(label))}[/bold]  {escape(str(row.get('category', '')))}  "
            f"{escape(times)}  — {escape(str(row.get('title', '')))}"
        )
    total = int(data.get("total") or 0)
    shown = f"{len(items)} of {total}" if total > len(items) else str(total)
    console.print(f"{shown} mention(s).")
    without = int(data.get("transcripts_without") or 0)
    if without:
        console.print(
            f"{without} transcript(s) have no Mentions yet and were not searched. "
            "Run: agntspace transcript-mentions-backfill"
        )


@app.command(name="transcript-mentions-backfill")
def transcript_mentions_backfill(
    yes: bool = typer.Option(False, "--yes", "-y", help="Queue without asking"),
) -> None:
    """Run Mentions for every transcript that has none (shows the cost first)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        plan = _get("/api/media/mentions/backfill")
    except Exception as exc:
        console.print(f"[red]Could not read the backfill plan:[/red] {exc}")
        raise typer.Exit(1) from exc
    missing = int(plan.get("missing") or 0)
    if not missing:
        console.print(f"All {plan.get('transcripts', 0)} transcripts already have Mentions.")
        return
    console.print(
        f"{missing} of {plan.get('transcripts', 0)} transcripts have no Mentions. "
        f"Estimated: about {int(plan.get('estimated_input_tokens') or 0):,} input and "
        f"{int(plan.get('estimated_output_tokens') or 0):,} output tokens (an estimate)."
    )
    if not yes and not typer.confirm("Queue them?"):
        console.print("Nothing queued.")
        return
    try:
        res = _post("/api/media/mentions/backfill", {})
    except Exception as exc:
        console.print(f"[red]Could not queue the backfill:[/red] {exc}")
        raise typer.Exit(1) from exc
    console.print(f"[green]Queued {res.get('queued', 0)} Mentions runs.[/green] Each updates its wiki page when done.")


@app.command(name="transcript-name-fix")
def transcript_name_fix(
    heard: str = typer.Argument("", help="The spelling the transcript has, e.g. Thropic"),
    name: str = typer.Argument("", help="The right name, e.g. Anthropic. Omit with --not-a-name."),
    not_a_name: bool = typer.Option(False, "--not-a-name", help="This spelling is not a name; leave it out"),
    remove: bool = typer.Option(False, "--remove", help="Forget the correction for HEARD"),
    list_all: bool = typer.Option(False, "--list", help="List your corrections"),
) -> None:
    """Correct a misheard name; every later Mentions run applies it."""
    from urllib.parse import quote as _quote

    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        if list_all:
            rows = (_get("/api/media/name-corrections") or {}).get("items") or []
            for r in rows:
                target = r.get("name") or "(not a name)"
                console.print(f"{r.get('heard')} -> {target}", markup=False)
            console.print(f"{len(rows)} correction(s).")
            return
        if not heard:
            console.print("[red]Say which spelling to correct.[/red]")
            raise typer.Exit(1)
        if remove:
            _delete(f"/api/media/name-corrections/{_quote(heard, safe='')}")
            console.print(f"Removed the correction for {heard}.", markup=False)
            return
        if not name and not not_a_name:
            console.print("[red]Give the right name, or pass --not-a-name.[/red]")
            raise typer.Exit(1)
        _post("/api/media/name-corrections", {"heard": heard, "name": "" if not_a_name else name})
    except typer.Exit:
        raise
    except Exception as exc:
        console.print(f"[red]Could not save the correction:[/red] {exc}")
        raise typer.Exit(1) from exc
    console.print(
        f"Saved: {heard} -> {name or '(not a name)'}. Later Mentions runs apply it; "
        "re-run Mentions on a transcript to update it now.",
        markup=False,
    )


@app.command(name="transcribe-progress")
def transcribe_progress(job_id: int = typer.Argument(..., help="Job id returned by 'agntspace transcribe'")) -> None:
    """Reattach to a running transcription and stream live progress."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    _follow_media_job(job_id)


def _follow_media_job(job_id: int) -> None:
    """Poll /api/media/jobs until the job reaches a terminal state.

    'failed' is NOT terminal — the work queue retries with backoff, so the
    poll keeps going (showing the attempt count) until completed/dead_letter.
    """
    import time
    while True:
        try:
            data = _get("/api/media/jobs?limit=50")
        except Exception as exc:
            console.print(f"[red]Poll failed:[/red] {exc}")
            raise typer.Exit(1) from exc
        row = next((r for r in data.get("items", []) if r.get("id") == job_id), None)
        if row is None:
            console.print(f"[red]Job {job_id} not found on /api/media/jobs[/red]")
            raise typer.Exit(1)
        status = row.get("status", "?")
        phase = row.get("phase", "") or status
        ratio = float(row.get("progress_ratio", 0.0) or 0.0)
        bar_len = 24
        filled = int(ratio * bar_len)
        bar = "#" * filled + "-" * (bar_len - filled)
        attempts = int(row.get("attempts", 0) or 0)
        print(f"\r[{bar}] {int(ratio*100):>3}%  {phase:<14} attempt={attempts} job={job_id}", end="", flush=True)

        if status == "completed":
            print()
            if row.get("result_status") == "filed":
                # current_path = where ingest moved it (library); the filed
                # inbox path goes stale minutes after completion.
                console.print(
                    f"[green]Done.[/green] Filed to "
                    f"{row.get('current_path') or row.get('path', '')}"
                )
                return
            reason = row.get("reason_code", "")
            detail = row.get("cause") or row.get("message") or "no detail"
            console.print(f"[yellow]Skipped[/yellow] ({reason}): {detail}")
            raise typer.Exit(1)
        if status == "dead_letter":
            print()
            detail = row.get("cause") or row.get("error") or "unknown"
            console.print(f"[red]Gave up after {attempts} attempts:[/red] {detail}")
            raise typer.Exit(1)
        time.sleep(2.0)


# ═══════════════════════════════════════════
# FINANCE — Phase 1 (receipts → drafts → ledger)
# ═══════════════════════════════════════════


def _fmt_payment(row: dict) -> str:
    """Render settlement state for a table cell.

    An empty payment_status renders as an em-dash meaning NOT RECORDED — never
    as "unpaid". We never asked about those rows, and printing a demand for
    money nobody said was owed is the fabrication Rule 16 forbids.
    """
    status = (row.get("payment_status") or "").strip()
    if not status:
        return "[dim]—[/dim]"
    if row.get("overdue"):
        return "[red]overdue[/red]"
    colour = {
        "paid": "green",
        "unpaid": "yellow",
        "partially_paid": "yellow",
        "refunded": "cyan",
    }.get(status, "white")
    label = status.replace("_", " ")
    if status == "partially_paid":
        rest = (row.get("outstanding_amount") or "").strip()
        if rest and rest != "0.00":
            label = f"partly ({rest} left)"
    return f"[{colour}]{label}[/{colour}]"


@app.command(name="finance-list")
def finance_list(
    status: str = typer.Option("", "--status", help="draft | verified | rejected | archived (default: visible only)"),
    since: str = typer.Option("", "--since", help="ISO YYYY-MM-DD lower bound"),
    until: str = typer.Option("", "--until", help="ISO YYYY-MM-DD upper bound"),
    merchant: str = typer.Option("", "--merchant", help="Merchant slug filter"),
    project: str = typer.Option("", "--project", help="Project slug filter (a parent project includes its sub-projects)"),
    only_project: bool = typer.Option(False, "--only-project", help="With --project: leave out its sub-projects"),
    unpaid: bool = typer.Option(False, "--unpaid", help="Only what is still owed (unpaid or partly paid)"),
    overdue: bool = typer.Option(False, "--overdue", help="Only past their due date and still owed"),
    limit: int = typer.Option(50, "--limit"),
) -> None:
    """List ledger transactions, newest-first."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    params = {"limit": limit}
    if status:
        params["status"] = status
    if since:
        params["since"] = since
    if until:
        params["until"] = until
    if merchant:
        params["merchant_slug"] = merchant
    if project:
        params["project_slug"] = project
        if only_project:
            params["include_sub_projects"] = "false"
    if unpaid:
        # The server's sentinel for "unpaid OR partly paid" — one stored value
        # cannot express the question people actually ask.
        params["payment_status"] = "__unsettled__"
    if overdue:
        params["overdue"] = "true"
    data = _get("/api/finance/transactions", params=params)
    rows = data.get("transactions", []) if isinstance(data, dict) else []
    if not rows:
        console.print("[dim]No transactions match.[/dim]")
        return
    total = data.get("total")
    shown = len(rows)
    title = (
        f"Transactions ({shown} of {total})"
        if isinstance(total, int) and total > shown
        else f"Transactions ({total if isinstance(total, int) else shown})"
    )
    table = Table(title=title)
    table.add_column("ID")
    table.add_column("Date")
    table.add_column("Merchant")
    table.add_column("Total", justify="right")
    table.add_column("Status")
    table.add_column("Paid")
    table.add_column("Project")
    for r in rows:
        status_color = {
            "verified": "green",
            "draft": "yellow",
            "rejected": "red",
            "archived": "dim",
            "superseded": "dim",
        }.get(r.get("status", ""), "white")
        table.add_row(
            r.get("txn_id", "")[:10],
            r.get("txn_date", ""),
            r.get("merchant_slug", "") or "[dim](unresolved)[/dim]",
            f"{r.get('total', '')} {r.get('currency', '')}",
            f"[{status_color}]{r.get('status', '')}[/{status_color}]",
            _fmt_payment(r),
            r.get("project_slug", "") or "[dim]—[/dim]",
        )
    console.print(table)


# ── Investor (Rule 8 parity with /investor and the agent tools) ──────
#
# Every command below hits the SAME REST API the page and the agent tool use,
# so contract enforcement, activity logging and the shared aggregation helper
# all apply identically. A console-only user gets the whole subsystem.
#
# ASCII only in these literals — a Windows cp1252 console cannot encode an
# arrow, and server-supplied text goes through _console_safe().


def _investor_today() -> str:
    """Today in the user's configured zone — a portfolio date is wall-clock."""
    from agntspace.infra.timezone import local_today

    return local_today()


@app.command(name="investor-demo")
def investor_demo(
    reset: bool = typer.Option(
        False, "--reset", help="REMOVE the example data instead of reporting it"
    ),
    restore: bool = typer.Option(
        False, "--restore", help="Put the example data back after a --reset"
    ),
) -> None:
    """Report or remove the seeded example book.

    A fresh vault seeds one automatically on first boot so /investor shows
    something worth looking at. Every seeded row is MARKED, so this can remove
    exactly those rows and nothing else — your own entries are never touched.
    """
    base_url = _get_base_url()
    if not _check_server(base_url):
        raise typer.Exit(1)

    if reset and restore:
        console.print("[red]--reset and --restore are mutually exclusive.[/red]")
        raise typer.Exit(1)

    if restore:
        result = _post("/api/investor/demo", {})
        if isinstance(result, dict) and result.get("seeded") is False:
            console.print(
                f"[dim]Nothing to do - {result.get('reason', 'already present')}.[/dim]"
            )
            return
        console.print("[green]Example portfolio restored.[/green]")
        return

    if reset:
        result = _delete("/api/investor/demo")
        if not isinstance(result, dict) or not result.get("removed"):
            console.print("[dim]No example data found — nothing to remove.[/dim]")
            return
        console.print(
            f"[green]Removed[/green] {result.get('transactions', 0)} transaction(s) "
            f"and {result.get('theses', 0)} thesis/theses of example data."
        )
        console.print("[dim]Your own entries were not touched.[/dim]")
        return

    status = _get("/api/investor/demo")
    if isinstance(status, dict) and status.get("present"):
        console.print("[yellow]This book contains EXAMPLE DATA.[/yellow]")
        console.print(_console_safe(str(status.get("note", ""))))
        console.print("[dim]Remove it with: agntspace investor-demo --reset[/dim]")
        console.print("[dim]Bring it back later with: agntspace investor-demo --restore[/dim]")
    else:
        console.print("[dim]No example data in this book.[/dim]")


@app.command(name="investor-summary")
def investor_summary(
    as_of: str = typer.Option("", "--as-of", help="Valuation date YYYY-MM-DD (default: today)"),
    base: str = typer.Option("", "--base", help="Roll everything up into this currency, e.g. SEK"),
    account: str = typer.Option("", "--account", help="Restrict to one account id"),
    top: int = typer.Option(5, "--top", help="How many holdings to list"),
) -> None:
    """Portfolio value, holdings and what could not be valued."""
    base_url = _get_base_url()
    if not _check_server(base_url):
        raise typer.Exit(1)
    params = {"as_of": as_of or _investor_today(), "top_n": top}
    if base:
        params["base_currency"] = base
    if account:
        params["account_id"] = account
    data = _get("/api/investor/summary", params=params)
    if not isinstance(data, dict):
        console.print("[red]Unexpected response from the server.[/red]")
        raise typer.Exit(1)

    value = data.get("value") or {}
    amount = value.get("amount")
    if amount:
        console.print(
            f"\n[bold]{amount} {value.get('currency', '')}[/bold]  "
            f"[dim]as of {value.get('as_of') or data.get('as_of')}[/dim]"
        )
    else:
        # A refusal printed as a refusal. "Could not be computed" and "0.00"
        # are different facts and must never be printed the same way.
        console.print(
            "\n[yellow]Portfolio value could not be computed for "
            f"{data.get('as_of')}.[/yellow]"
        )

    for row in data.get("by_currency") or []:
        console.print(f"  [dim]{row.get('value')} {row.get('currency')}[/dim]")

    unpriced = data.get("unpriced_positions") or []
    if unpriced:
        note = value.get("note") or f"{len(unpriced)} position(s) have no usable price"
        console.print(f"\n[yellow]INCOMPLETE:[/yellow] {_console_safe(str(note))}")
        for pos in unpriced:
            console.print(
                f"  [yellow]-[/yellow] {pos.get('instrument') or pos.get('instrument_id')} "
                f"{pos.get('quantity')} [dim]({_console_safe(str(pos.get('reason') or pos.get('status')))})[/dim]"
            )

    holdings = data.get("top_positions") or []
    if holdings:
        table = Table(title=f"Holdings (top {len(holdings)})")
        table.add_column("Instrument")
        table.add_column("Quantity", justify="right")
        table.add_column("Price", justify="right")
        table.add_column("Value", justify="right")
        table.add_column("Weight", justify="right")
        table.add_column("Price date")
        for pos in holdings:
            weight = pos.get("weight")
            try:
                weight_txt = f"{float(weight) * 100:.1f}%" if weight else "-"
            except (TypeError, ValueError):
                weight_txt = "-"
            table.add_row(
                str(pos.get("instrument") or pos.get("instrument_id", "")),
                str(pos.get("quantity", "")),
                str(pos.get("price") or "-"),
                f"{pos.get('value', '')} {pos.get('currency', '')}",
                weight_txt,
                str(pos.get("as_of") or "-"),
            )
        console.print(table)

    coverage = data.get("coverage") or {}
    if coverage.get("txn_count"):
        span = ""
        if coverage.get("oldest_txn"):
            span = f", {coverage['oldest_txn']} -> {coverage.get('newest_txn', '')}"
        console.print(
            f"[dim]{coverage['txn_count']} transaction(s) across "
            f"{coverage.get('instrument_count', 0)} instrument(s){span}[/dim]"
        )

    review = data.get("review") or {}
    if review.get("unknown_basis_lots"):
        console.print(
            f"[yellow]{review['unknown_basis_lots']} lot(s) have an unknown cost "
            f"basis - any gain touching them cannot be computed.[/yellow]"
        )


@app.command(name="investor-positions")
def investor_positions(
    account: str = typer.Option("", "--account", help="Restrict to one account id"),
    as_of: str = typer.Option("", "--as-of", help="Positions as they stood on YYYY-MM-DD"),
    include_zero: bool = typer.Option(False, "--include-closed", help="Include fully-closed positions"),
) -> None:
    """Open positions - quantities held, derived from the ledger."""
    base_url = _get_base_url()
    if not _check_server(base_url):
        raise typer.Exit(1)
    params: dict = {}
    if account:
        params["account_id"] = account
    if as_of:
        params["as_of"] = as_of
    if include_zero:
        params["include_zero"] = "true"
    data = _get("/api/investor/positions", params=params)
    rows = data.get("items", []) if isinstance(data, dict) else []
    if not rows:
        console.print("[dim]No open positions.[/dim]")
        return
    table = Table(title=f"Positions ({data.get('total', len(rows))})")
    table.add_column("Instrument")
    table.add_column("Account")
    table.add_column("Quantity", justify="right")
    table.add_column("Ccy")
    table.add_column("First trade")
    table.add_column("Last trade")
    for row in rows:
        table.add_row(
            str(row.get("instrument_id", "")),
            str(row.get("account_id", ""))[:10],
            str(row.get("quantity", "")),
            str(row.get("currency", "")),
            str(row.get("first_trade_date", "")),
            str(row.get("last_trade_date", "")),
        )
    console.print(table)


@app.command(name="investor-trades")
def investor_trades(
    account: str = typer.Option("", "--account", help="Restrict to one account id"),
    instrument: str = typer.Option("", "--instrument", help="Restrict to one instrument id"),
    txn_type: str = typer.Option("", "--type", help="buy | sell | dividend | fee | split | ..."),
    since: str = typer.Option("", "--since", help="Inclusive start YYYY-MM-DD"),
    until: str = typer.Option("", "--until", help="Inclusive end YYYY-MM-DD"),
    limit: int = typer.Option(50, "--limit"),
) -> None:
    """Investment transactions, newest-first."""
    base_url = _get_base_url()
    if not _check_server(base_url):
        raise typer.Exit(1)
    params: dict = {"limit": limit}
    for key, val in (
        ("account_id", account), ("instrument_id", instrument),
        ("txn_type", txn_type), ("since", since), ("until", until),
    ):
        if val:
            params[key] = val
    data = _get("/api/investor/transactions", params=params)
    rows = data.get("items", []) if isinstance(data, dict) else []
    if not rows:
        console.print("[dim]No transactions match.[/dim]")
        return
    total = data.get("total")
    shown = len(rows)
    # The TRUE total, and an explicit "showing N of M" when the page is capped
    # (Rule 20 - a page length printed as a count is the silent-cap bug).
    title = (
        f"Transactions (showing {shown} of {total})"
        if isinstance(total, int) and total > shown
        else f"Transactions ({total if isinstance(total, int) else shown})"
    )
    table = Table(title=title)
    table.add_column("ID")
    table.add_column("Date")
    table.add_column("Type")
    table.add_column("Instrument")
    table.add_column("Quantity", justify="right")
    table.add_column("Price", justify="right")
    table.add_column("Amount", justify="right")
    for row in rows:
        colour = {"buy": "green", "sell": "red"}.get(row.get("txn_type", ""), "white")
        table.add_row(
            str(row.get("txn_id", ""))[:10],
            str(row.get("trade_date", "")),
            f"[{colour}]{row.get('txn_type', '')}[/{colour}]",
            str(row.get("instrument_id", "")) or "[dim]-[/dim]",
            str(row.get("quantity", "")),
            str(row.get("unit_price") or "-"),
            f"{row.get('gross_amount') or '-'} {row.get('currency', '')}",
        )
    console.print(table)


@app.command(name="investor-record")
def investor_record(
    account: str = typer.Argument(..., help="Account id (from `investor-accounts`)"),
    txn_type: str = typer.Argument(..., help="buy | sell | dividend | fee | deposit | split | ..."),
    trade_date: str = typer.Argument(..., help="YYYY-MM-DD"),
    instrument: str = typer.Option("", "--instrument", help="Instrument id (omit for pure cash movements)"),
    quantity: str = typer.Option("0", "--quantity", help="Units. Magnitude only - the sign comes from the type"),
    price: str = typer.Option("", "--price", help="Unit price"),
    fees: str = typer.Option("0", "--fees"),
    currency: str = typer.Option("", "--currency", help="ISO code of the trade currency"),
    note: str = typer.Option("", "--note"),
) -> None:
    """Record a trade that has ALREADY happened. This never places an order."""
    base_url = _get_base_url()
    if not _check_server(base_url):
        raise typer.Exit(1)
    body = {
        "account_id": account, "txn_type": txn_type, "trade_date": trade_date,
        "instrument_id": instrument, "quantity": quantity, "unit_price": price,
        "fees": fees, "currency": currency, "note": note,
    }
    data = _post("/api/investor/transactions", body)
    if not isinstance(data, dict):
        console.print("[red]Unexpected response from the server.[/red]")
        raise typer.Exit(1)
    console.print(f"[green]Recorded[/green] {data.get('txn_id', '')}")
    replay = data.get("replay") or {}
    # Report the discrepancies rather than a bare success - an oversell or a
    # P&L gap is the user's to review, not something to swallow.
    if replay.get("is_clean"):
        console.print(
            f"[dim]Lots rebuilt: {replay.get('lots_opened', 0)} opened, "
            f"{replay.get('lots_closed', 0)} closed.[/dim]"
        )
    else:
        console.print(
            f"[yellow]Rebuild found {replay.get('oversells', 0)} oversell(s), "
            f"{replay.get('pnl_gaps', 0)} P&L gap(s), "
            f"{replay.get('split_residuals', 0)} split residual(s) - review these.[/yellow]"
        )


@app.command(name="investor-mark")
def investor_mark(
    instrument: str = typer.Argument(..., help="Instrument id"),
    price: str = typer.Argument(..., help="The price, e.g. 195.00"),
    price_date: str = typer.Option("", "--date", help="YYYY-MM-DD the price is good for (default: today)"),
    currency: str = typer.Option("", "--currency", help="Defaults to the instrument's own currency"),
    source: str = typer.Option("manual", "--source", help="Where the number came from"),
) -> None:
    """Record a price so a position can be valued."""
    base_url = _get_base_url()
    if not _check_server(base_url):
        raise typer.Exit(1)
    _post("/api/investor/prices", {
        "instrument_id": instrument,
        "price_date": price_date or _investor_today(),
        "close": price, "currency": currency, "source": source,
    })
    console.print(
        f"[green]Recorded[/green] {price} for {instrument} "
        f"on {price_date or _investor_today()}"
    )


@app.command(name="investor-fx")
def investor_fx(
    pair: str = typer.Argument(..., help="Currency pair, e.g. USD/SEK"),
    rate: str = typer.Argument(..., help="The rate, e.g. 10.50"),
    rate_date: str = typer.Option("", "--date", help="YYYY-MM-DD (default: today)"),
    source: str = typer.Option("manual", "--source"),
) -> None:
    """Record an FX rate so cross-currency holdings can roll up."""
    base_url = _get_base_url()
    if not _check_server(base_url):
        raise typer.Exit(1)
    if "/" not in pair:
        console.print("[red]Pair must look like USD/SEK.[/red]")
        raise typer.Exit(1)
    base_ccy, quote_ccy = pair.split("/", 1)
    data = _post("/api/investor/fx-rates", {
        "base": base_ccy.strip(), "quote": quote_ccy.strip(),
        "rate_date": rate_date or _investor_today(),
        "rate": rate, "source": source,
    })
    got = data.get("pair", pair) if isinstance(data, dict) else pair
    console.print(f"[green]Recorded[/green] {got} = {rate} on {rate_date or _investor_today()}")


@app.command(name="investor-sources")
def investor_sources(
    probe: bool = typer.Option(
        False, "--probe", help="Contact each provider to check it is reachable"
    ),
) -> None:
    """Show which market-data providers are connected, and the gaps."""
    base_url = _get_base_url()
    if not _check_server(base_url):
        raise typer.Exit(1)
    data = (
        _post("/api/investor/market/probe", {})
        if probe
        else _get("/api/investor/data-sources")
    )
    if not isinstance(data, dict):
        console.print("[red]Unexpected response.[/red]")
        raise typer.Exit(1)
    if not data.get("configured"):
        # Not a fault. Said plainly so a user does not read it as breakage.
        console.print(
            "[yellow]No market-data provider is connected[/yellow] - every price "
            "in this book was entered by hand."
        )
        for warning in data.get("warnings") or []:
            console.print(f"  [dim]{warning}[/dim]")
        return
    for provider in data.get("providers") or []:
        health = (data.get("health") or {}).get(provider.get("name", ""))
        mark = ""
        if isinstance(health, dict):
            mark = " [green]ok[/green]" if health.get("ok") else f" [red]{health.get('error', 'unreachable')}[/red]"
        console.print(
            f"  {provider.get('name', '?')}{mark} - "
            f"{', '.join(provider.get('capabilities') or []) or 'nothing declared'}"
        )
    gaps = data.get("gaps") or []
    if gaps:
        console.print(f"  [dim]Nothing answers: {', '.join(gaps)}[/dim]")
    for warning in data.get("warnings") or []:
        console.print(f"  [yellow]{warning}[/yellow]")


@app.command(name="investor-connect")
def investor_connect(
    provider: str = typer.Argument(..., help="Provider name (from `investor-sources`)"),
    key: str = typer.Option("", "--key", help="API key to store, encrypted"),
    clear_key: bool = typer.Option(False, "--clear-key", help="Delete the stored key"),
    enable: bool = typer.Option(False, "--enable", help="Switch the provider on"),
    disable: bool = typer.Option(False, "--disable", help="Switch the provider off"),
) -> None:
    """Connect a market-data provider: store its key, then enable it."""
    base_url = _get_base_url()
    if not _check_server(base_url):
        raise typer.Exit(1)
    if enable and disable:
        console.print("[red]--enable and --disable are mutually exclusive.[/red]")
        raise typer.Exit(1)
    if not any((key, clear_key, enable, disable)):
        console.print(
            "[yellow]Nothing to do.[/yellow] Pass --key, --clear-key, --enable "
            "or --disable."
        )
        raise typer.Exit(1)

    if key or clear_key:
        _post(
            f"/api/investor/market/providers/{provider}/credential",
            {"api_key": "" if clear_key else key},
        )
        # The key itself is never echoed back, here or by the server.
        console.print(
            f"[green]{'Removed' if clear_key else 'Stored'}[/green] the key for {provider}"
        )
    if enable or disable:
        data = _post(
            f"/api/investor/market/providers/{provider}/enable",
            {"enabled": bool(enable)},
        )
        state = "enabled" if enable else "disabled"
        changed = data.get("changed") if isinstance(data, dict) else None
        console.print(
            f"[green]{provider} {state}[/green]"
            + ("" if changed is not False else " (already was)")
        )


@app.command(name="investor-schedule")
def investor_schedule(
    on: bool = typer.Option(False, "--on", help="Refresh automatically on the configured cadence"),
    off: bool = typer.Option(False, "--off", help="Stop refreshing automatically"),
) -> None:
    """Turn the unattended market refresh on or off."""
    base_url = _get_base_url()
    if not _check_server(base_url):
        raise typer.Exit(1)
    if on == off:
        # Includes both-set and neither-set: a schedule switch with no
        # direction is a no-op that would print something reassuring.
        console.print("[red]Pass exactly one of --on or --off.[/red]")
        raise typer.Exit(1)

    data = _post("/api/investor/market/schedule", {"enabled": on})
    if not isinstance(data, dict):
        console.print("[red]Unexpected response.[/red]")
        raise typer.Exit(1)
    if data.get("scheduled"):
        console.print(
            f"[green]Automatic refresh on[/green] - {data.get('schedule', '?')}\n"
            "It still asks the contract for `fetch_market_data` on every run, "
            "and reports the refusal if it is not granted."
        )
    else:
        console.print("[yellow]Automatic refresh off[/yellow]")


@app.command(name="investor-refresh")
def investor_refresh(
    pairs: str = typer.Option(
        "", "--pairs", help="Comma-separated pairs, e.g. USD/SEK,EUR/SEK (default: what the book needs)"
    ),
    instruments: str = typer.Option(
        "", "--instruments", help="Comma-separated instrument ids (default: every open position)"
    ),
) -> None:
    """Fetch current prices and rates from the connected providers."""
    base_url = _get_base_url()
    if not _check_server(base_url):
        raise typer.Exit(1)
    body: dict = {}
    if pairs:
        body["pairs"] = [p.strip() for p in pairs.split(",") if p.strip()]
    if instruments:
        body["instrument_ids"] = [i.strip() for i in instruments.split(",") if i.strip()]
    data = _post("/api/investor/market/refresh", body)
    if not isinstance(data, dict):
        console.print("[red]Unexpected response.[/red]")
        raise typer.Exit(1)
    if not data.get("ran"):
        # "Nothing connected" must never print as a successful refresh of zero.
        console.print(f"[yellow]Did not run[/yellow] - {data.get('reason', '')}")
        return
    for leg_name in ("fx", "prices"):
        leg = data.get(leg_name)
        if not isinstance(leg, dict):
            continue
        line = (
            f"  {leg_name}: {leg.get('written', 0)}/{leg.get('requested', 0)} stored"
        )
        if leg.get("skipped_present"):
            line += f", {leg['skipped_present']} already held"
        # A capped run reports what it did NOT reach (Rule 20).
        if leg.get("capped"):
            line += f", {leg.get('capped_out', 0)} NOT reached (run capped)"
        console.print(line)
        for failure in leg.get("failures") or []:
            label = failure.get("pair") or failure.get("instrument_id") or "?"
            cause = failure.get("cause") or failure.get("error", "")
            console.print(f"    [red]{label}[/red]: {cause}")
        for stale in leg.get("stale") or []:
            label = stale.get("pair") or stale.get("instrument_id") or "?"
            console.print(
                f"    [yellow]{label}[/yellow]: published {stale.get('as_of', '?')} "
                f"({stale.get('days', '?')}d old)"
            )


@app.command(name="investor-accounts")
def investor_accounts(
    add: bool = typer.Option(False, "--add", help="Create an account instead of listing"),
    name: str = typer.Option("", "--name", help="--add: display name"),
    institution: str = typer.Option("", "--institution", help="--add: broker or bank"),
    base_currency: str = typer.Option("", "--base-currency", help="--add: required, e.g. SEK"),
    basis: str = typer.Option("fifo", "--basis", help="--add: fifo | lifo | hifo | average"),
) -> None:
    """List investment accounts, or create one with --add."""
    base_url = _get_base_url()
    if not _check_server(base_url):
        raise typer.Exit(1)
    if add:
        if not base_currency:
            console.print("[red]--base-currency is required when adding an account.[/red]")
            raise typer.Exit(1)
        data = _post("/api/investor/accounts", {
            "display_name": name, "institution": institution,
            "base_currency": base_currency, "basis_method": basis,
        })
        account_id = data.get("account_id", "") if isinstance(data, dict) else ""
        console.print(f"[green]Created[/green] {account_id}")
        return
    data = _get("/api/investor/accounts")
    rows = data.get("items", []) if isinstance(data, dict) else []
    if not rows:
        console.print("[dim]No investment accounts. Add one with --add.[/dim]")
        return
    table = Table(title=f"Accounts ({data.get('total', len(rows))})")
    table.add_column("ID")
    table.add_column("Name")
    table.add_column("Institution")
    table.add_column("Base")
    table.add_column("Basis")
    for row in rows:
        table.add_row(
            str(row.get("account_id", "")),
            str(row.get("display_name") or row.get("slug", "")),
            str(row.get("institution", "")),
            str(row.get("base_currency", "")),
            str(row.get("basis_method", "")),
        )
    console.print(table)


@app.command(name="investor-instruments")
def investor_instruments(
    add: bool = typer.Option(False, "--add", help="Add an instrument instead of listing"),
    symbol: str = typer.Option("", "--symbol"),
    isin: str = typer.Option("", "--isin"),
    name: str = typer.Option("", "--name"),
    kind: str = typer.Option("equity", "--kind", help="equity | etf | fund | bond | cash | crypto | option | future | other"),
    currency: str = typer.Option("", "--currency"),
    limit: int = typer.Option(100, "--limit"),
) -> None:
    """List the security master, or add an instrument with --add."""
    base_url = _get_base_url()
    if not _check_server(base_url):
        raise typer.Exit(1)
    if add:
        if not (symbol or isin or name):
            console.print("[red]Give at least one of --symbol, --isin, --name.[/red]")
            raise typer.Exit(1)
        data = _post("/api/investor/instruments", {
            "symbol": symbol, "isin": isin, "name": name,
            "kind": kind, "currency": currency,
        })
        instrument_id = data.get("instrument_id", "") if isinstance(data, dict) else ""
        console.print(f"[green]Added[/green] {instrument_id}")
        return
    data = _get("/api/investor/instruments", params={"limit": limit})
    rows = data.get("items", []) if isinstance(data, dict) else []
    if not rows:
        console.print("[dim]No instruments yet. Add one with --add.[/dim]")
        return
    total = data.get("total")
    shown = len(rows)
    title = (
        f"Instruments (showing {shown} of {total})"
        if isinstance(total, int) and total > shown
        else f"Instruments ({total if isinstance(total, int) else shown})"
    )
    table = Table(title=title)
    table.add_column("ID")
    table.add_column("Symbol")
    table.add_column("ISIN")
    table.add_column("Name")
    table.add_column("Kind")
    table.add_column("Ccy")
    for row in rows:
        table.add_row(
            str(row.get("instrument_id", "")),
            str(row.get("symbol", "")),
            str(row.get("isin", "")),
            _console_safe(str(row.get("name", ""))),
            str(row.get("kind", "")),
            str(row.get("currency", "")),
        )
    console.print(table)


@app.command(name="investor-replay")
def investor_replay(
    account: str = typer.Argument(..., help="Account id to rebuild"),
) -> None:
    """Rebuild an account's tax lots from its full transaction history.

    Replay is TOTAL, never incremental: a backdated trade re-parents every
    later match, and there is no correct partial repair.
    """
    base_url = _get_base_url()
    if not _check_server(base_url):
        raise typer.Exit(1)
    data = _post(f"/api/investor/accounts/{account}/replay")
    if not isinstance(data, dict):
        console.print("[red]Unexpected response from the server.[/red]")
        raise typer.Exit(1)
    console.print(
        f"Replayed {data.get('txns_replayed', 0)} transaction(s): "
        f"{data.get('lots_opened', 0)} lot(s) opened, "
        f"{data.get('lots_closed', 0)} closed."
    )
    if data.get("is_clean"):
        console.print("[green]No discrepancies.[/green]")
    else:
        console.print(
            f"[yellow]{data.get('oversells', 0)} oversell(s), "
            f"{data.get('pnl_gaps', 0)} P&L gap(s), "
            f"{data.get('split_residuals', 0)} split residual(s), "
            f"{data.get('unknown_basis_lots', 0)} lot(s) with unknown basis.[/yellow]"
        )


@app.command(name="investor-journal")
def investor_journal(
    instrument: str = typer.Option("", "--instrument", help="Restrict to one instrument id"),
    entries: bool = typer.Option(False, "--entries", help="Show each thesis's immutable journal"),
) -> None:
    """The decision journal - why you hold what you hold, and what would change it."""
    base_url = _get_base_url()
    if not _check_server(base_url):
        raise typer.Exit(1)
    params = {"limit": 100}
    if instrument:
        params["instrument_id"] = instrument
    data = _get("/api/investor/theses", params=params)
    rows = data.get("items", []) if isinstance(data, dict) else []

    queue = _get("/api/investor/attention")
    if isinstance(queue, dict) and (queue.get("tripped_count") or queue.get("reviews_due_count")):
        console.print("\n[yellow]Waiting on you:[/yellow]")
        for row in queue.get("tripped_falsifiers") or []:
            console.print(
                f"  [yellow]TRIPPED[/yellow] {row.get('instrument_id')}: "
                f"{_console_safe(str(row.get('statement', '')))}"
            )
        for row in queue.get("reviews_due") or []:
            console.print(
                f"  [dim]review due[/dim] {row.get('instrument_id')}: "
                f"{_console_safe(str(row.get('statement', '')))}"
            )
        console.print(
            "[dim]A tripped falsifier records that a stated reason no longer "
            "holds. It is not a signal to sell.[/dim]"
        )

    if not rows:
        console.print("[dim]No theses yet. Write one with `investor-thesis`.[/dim]")
        return
    for thesis in rows:
        console.print(
            f"\n[bold]{_console_safe(str(thesis.get('title') or thesis.get('instrument_id')))}"
            f"[/bold] [{thesis.get('status')}] [dim]{thesis.get('opened_date')}[/dim]"
        )
        if thesis.get("body_md"):
            console.print(_console_safe(str(thesis["body_md"])))
        for f in thesis.get("falsifiers") or []:
            colour = "yellow" if f.get("status") == "tripped" else "dim"
            console.print(
                f"  [{colour}][{f.get('status')}][/{colour}] "
                f"{_console_safe(str(f.get('statement', '')))}  [dim]({f.get('falsifier_id')})[/dim]"
            )
        if entries:
            journal = _get(f"/api/investor/theses/{thesis['thesis_id']}/entries")
            for e in (journal.get("items") if isinstance(journal, dict) else []) or []:
                console.print(
                    f"    [dim]{e.get('entry_date')} {e.get('kind')}"
                    f"{' ' + e['verdict'] if e.get('verdict') else ''}[/dim] "
                    f"{_console_safe(str(e.get('rationale', '')))}"
                )


@app.command(name="investor-thesis")
def investor_thesis(
    instrument: str = typer.Argument(..., help="Instrument id the thesis is about"),
    rationale: str = typer.Option(..., "--why", help="REQUIRED: why you hold it, in your own words"),
    title: str = typer.Option("", "--title"),
    body: str = typer.Option("", "--case", help="The case, free text"),
) -> None:
    """Open a thesis. `--why` is required and the server refuses a blank one."""
    base_url = _get_base_url()
    if not _check_server(base_url):
        raise typer.Exit(1)
    data = _post("/api/investor/theses", {
        "instrument_id": instrument, "rationale": rationale,
        "title": title, "body_md": body,
    })
    thesis_id = data.get("thesis_id", "") if isinstance(data, dict) else ""
    console.print(f"[green]Recorded[/green] {thesis_id}")


@app.command(name="investor-falsifier")
def investor_falsifier(
    thesis: str = typer.Argument(..., help="Thesis id"),
    statement: str = typer.Argument(..., help="What would prove this thesis WRONG"),
    cadence: int = typer.Option(90, "--cadence", help="Days between re-checks"),
) -> None:
    """Add a falsifier - written at buy time, shown at review time."""
    base_url = _get_base_url()
    if not _check_server(base_url):
        raise typer.Exit(1)
    data = _post("/api/investor/theses/falsifiers", {
        "thesis_id": thesis, "statement": statement, "cadence_days": cadence,
    })
    fid = data.get("falsifier_id", "") if isinstance(data, dict) else ""
    console.print(f"[green]Added[/green] {fid}")


@app.command(name="investor-trip")
def investor_trip(
    falsifier: str = typer.Argument(..., help="Falsifier id (from `investor-journal`)"),
    rationale: str = typer.Option(..., "--why", help="REQUIRED: what happened"),
) -> None:
    """Mark a falsifier tripped. Records a fact; recommends nothing."""
    base_url = _get_base_url()
    if not _check_server(base_url):
        raise typer.Exit(1)
    data = _post(f"/api/investor/theses/falsifiers/{falsifier}/mark", {
        "status": "tripped", "rationale": rationale,
    })
    console.print("[yellow]Recorded.[/yellow]")
    if isinstance(data, dict) and data.get("note"):
        console.print(f"[dim]{_console_safe(str(data['note']))}[/dim]")


@app.command(name="investor-review")
def investor_review(
    thesis: str = typer.Argument(..., help="Thesis id"),
    verdict: str = typer.Argument(..., help="still_holds | revise | falsified"),
    rationale: str = typer.Option(..., "--why", help="REQUIRED: your reasoning"),
) -> None:
    """Review a thesis. Three exits, no dismiss - holding anyway is still_holds."""
    base_url = _get_base_url()
    if not _check_server(base_url):
        raise typer.Exit(1)
    _post("/api/investor/theses/review", {
        "thesis_id": thesis, "verdict": verdict, "rationale": rationale,
    })
    console.print(f"[green]Recorded[/green] {verdict}")


@app.command(name="investor-policy")
def investor_policy() -> None:
    """The investment policy you wrote. Blank sections are UNDECIDED."""
    base_url = _get_base_url()
    if not _check_server(base_url):
        raise typer.Exit(1)
    data = _get("/api/investor/policy")
    if not isinstance(data, dict):
        console.print("[red]Unexpected response from the server.[/red]")
        raise typer.Exit(1)
    if data.get("is_empty"):
        console.print("[dim]No investment policy written yet.[/dim]")
        console.print(f"[dim]{_console_safe(str(data.get('silence_note', '')))}[/dim]")
        return
    for name, value in (data.get("sections") or {}).items():
        if not value:
            continue
        console.print(f"\n[bold]{name}[/bold]")
        console.print(_console_safe(str(value)))
    silent = data.get("silent_sections") or []
    if silent:
        console.print(f"\n[yellow]Not decided:[/yellow] {', '.join(silent)}")
        console.print("[dim]Silent means undecided, not unconstrained.[/dim]")


@app.command(name="finance-marks")
def finance_marks(
    txn_id: str = typer.Argument(..., help="Draft id (from `finance-list --status draft`)"),
) -> None:
    """Show hand-made marks on a draft's rows that need your decision.

    A receipt is paper — a pen line through a row usually means the item came
    back. The extractor records the mark; only you know what it meant, so the
    draft can't be approved until you say.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _get(f"/api/finance/transactions/{txn_id}/annotations")
    questions = data.get("questions", []) if isinstance(data, dict) else []
    if not questions:
        console.print("[dim]No hand-made marks need a decision on this receipt.[/dim]")
        return
    for q in questions:
        console.print()
        console.print(
            f"[bold]{q.get('description') or '(unnamed row)'}[/bold]  "
            f"{q.get('amount', '')} {q.get('currency', '')}",
        )
        console.print(f"[yellow]On the paper:[/yellow] {q.get('annotation', '')}")
        if q.get("annotation_note"):
            console.print(f"[dim]Handwriting:[/dim] {q['annotation_note']}")
        if q.get("question"):
            console.print(q["question"])
        # The receipt's own arithmetic — usually what decides the answer.
        if q.get("evidence"):
            console.print(f"[cyan]{q['evidence']}[/cyan]")
        table = Table(title="Options", show_lines=True)
        table.add_column("Option id")
        table.add_column("What it does")
        for o in q.get("options", []):
            table.add_row(
                o.get("id", ""),
                f"[bold]{o.get('label', '')}[/bold]\n[dim]{o.get('description', '')}[/dim]",
            )
        console.print(table)
        console.print(
            f"[dim]Answer with: agntspace finance-resolve-mark {txn_id} "
            f"{q.get('item_id', '')} <option id>[/dim]",
        )


@app.command(name="finance-resolve-mark")
def finance_resolve_mark(
    txn_id: str = typer.Argument(..., help="Draft id"),
    item_id: str = typer.Argument(..., help="Line-item id (from `finance-marks`)"),
    option_id: str = typer.Argument(..., help="Option id (from `finance-marks`)"),
) -> None:
    """Say what a hand-made mark on a row means, and apply it.

    Your word is authoritative — this never re-reads the receipt image.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _post(
        f"/api/finance/transactions/{txn_id}/annotations/{item_id}/resolve",
        {"option_id": option_id},
    )
    if not isinstance(data, dict) or not data.get("ok"):
        console.print(f"[red]Failed:[/red] {data}")
        raise typer.Exit(1)
    # Report the resulting numbers, not just "ok" — this may have moved money.
    console.print(
        f"[green]Recorded.[/green] {data.get('merchant_raw', '')} now "
        f"{data.get('total', '')} {data.get('currency', '')} "
        f"({data.get('item_count', 0)} items).",
    )
    flags = data.get("audit_flags") or []
    if flags:
        console.print(f"[yellow]Audit flags:[/yellow] {', '.join(flags)}")


@app.command(name="finance-quarantine")
def finance_quarantine(
    restore: str = typer.Option("", "--restore", help="Filename to restore back to finance/inbox/ for retry"),
    delete: str = typer.Option("", "--delete", help="Filename to permanently delete from quarantine"),
) -> None:
    """List receipts parked after repeated extraction failures, or restore/delete one.

    Restore moves the file back to finance/inbox/ so the watcher retries it
    (the fail counter was cleared on quarantine, so it starts fresh). This is
    the CLI half of the /finance quarantine surface (Rule 8 parity).
    """
    from urllib.parse import quote

    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)

    if restore:
        res = _post(f"/api/finance/quarantine/{quote(restore)}/restore")
        if isinstance(res, dict) and res.get("ok"):
            console.print(f"Restored {restore} -> finance/inbox/ (watcher will retry)")
        else:
            console.print(f"[red]Restore failed: {res}[/red]")
            raise typer.Exit(1)
        return

    if delete:
        res = _delete(f"/api/finance/quarantine/{quote(delete)}")
        if isinstance(res, dict) and res.get("ok"):
            console.print(f"Deleted {delete} from quarantine")
        else:
            console.print(f"[red]Delete failed: {res}[/red]")
            raise typer.Exit(1)
        return

    data = _get("/api/finance/quarantine")
    items = data.get("items", []) if isinstance(data, dict) else []
    total = data.get("total", len(items)) if isinstance(data, dict) else len(items)
    if not items:
        console.print("[dim]No quarantined receipts. Nothing needs attention.[/dim]")
        return
    table = Table(title=f"Quarantined receipts ({total}) — need attention")
    table.add_column("Filename")
    table.add_column("Failure")
    table.add_column("Reason")
    table.add_column("Quarantined")
    for it in items:
        table.add_row(
            it.get("filename", ""),
            it.get("failure_kind", "") or "[dim]-[/dim]",
            (it.get("reason", "") or "")[:50],
            (it.get("quarantined_at", "") or "")[:19],
        )
    console.print(table)
    console.print("[dim]Restore: agntspace finance-quarantine --restore <filename>[/dim]")


@app.command(name="finance-backfill-vat")
def finance_backfill_vat(
    apply: bool = typer.Option(False, "--apply", help="Apply the changes (default: dry-run, no writes)"),
    limit: int = typer.Option(0, "--limit", help="Cap the number of receipts (0 = all)"),
    model: str = typer.Option("", "--model", help="Vision model override for the re-read"),
) -> None:
    """Re-read receipts still on disk and NON-DESTRUCTIVELY fill missing
    VAT/MOMS on existing transactions.

    Dry-run by default (shows what WOULD change, writes nothing); pass --apply
    to commit. Only fills empty VAT fields, only when the re-read total matches
    the stored record, and never touches verified totals/merchants.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    payload: dict = {"commit": apply}
    if limit > 0:
        payload["limit"] = limit
    if model:
        payload["model"] = model
    console.print(
        f"[dim]{'Applying' if apply else 'Dry-run'} VAT backfill — re-reading receipts, this may take a minute…[/dim]",
    )
    res = _post("/api/finance/backfill-vat", payload, timeout=590)
    if not isinstance(res, dict):
        console.print(f"[red]Unexpected response: {res}[/red]")
        raise typer.Exit(1)
    counts = res.get("counts", {})
    console.print(
        f"[bold]{'APPLIED' if apply else 'DRY-RUN'}[/bold]: {res.get('total', 0)} receipts on disk | "
        + ", ".join(f"{k}={v}" for k, v in sorted(counts.items())),
    )
    fills = [r for r in res.get("results", []) if r.get("fills")]
    if fills:
        table = Table(title=f"{'Filled' if apply else 'Would fill'} ({len(fills)})")
        table.add_column("Merchant")
        table.add_column("Total", justify="right")
        table.add_column("VAT fields")
        for r in fills:
            table.add_row(
                r.get("merchant", "") or r.get("txn_id", "")[:10],
                f"{r.get('total', '')} {r.get('currency', '')}",
                "; ".join(r.get("fills", {}).keys()),
            )
        console.print(table)
        if not apply:
            console.print("[dim]Re-run with --apply to write these changes.[/dim]")
    else:
        console.print("[dim]No receipts need VAT backfill.[/dim]")


@app.command(name="finance-split")
def finance_split(
    txn_id: str = typer.Argument(..., help="Draft ID whose photo holds several receipts"),
) -> None:
    """Split one photo holding SEVERAL receipts into one draft per receipt.

    Re-runs multi-receipt detection on the draft's image (forced — you asked),
    ingests each crop as its own draft, and marks the merged draft rejected
    with an audit copy. The merged draft is untouched if the split cannot
    happen.
    """
    import httpx
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        out = _post(f"/api/finance/transactions/{txn_id}/split", timeout=600)
    except httpx.HTTPStatusError as exc:
        try:
            detail = exc.response.json().get("detail")
        except ValueError:
            detail = None
        msg = detail.get("message") if isinstance(detail, dict) else detail
        console.print(f"[red]{_console_safe(str(msg or exc))}[/red]")
        raise typer.Exit(1) from exc
    if not isinstance(out, dict) or not out.get("ok"):
        console.print(f"[red]Split refused: {_console_safe(str(out))}[/red]")
        raise typer.Exit(1)
    console.print(
        f"[green]Split into {out.get('count')} receipts[/green] "
        f"(merged draft {out.get('parent_id')} rejected)"
    )
    table = Table(show_header=True)
    table.add_column("Draft", style="cyan", no_wrap=True)
    table.add_column("Merchant")
    table.add_column("Total", justify="right")
    for d in out.get("drafts", []):
        table.add_row(
            str(d.get("draft_id", "")), _console_safe(str(d.get("merchant_raw", ""))),
            f"{d.get('total', '')} {d.get('currency', '')}".strip(),
        )
    console.print(table)


@app.command(name="finance-duplicates")
def finance_duplicates(
    verdict: str = typer.Option("", "--verdict", help="Filter: confirmed_duplicate | likely_duplicate | needs_review | likely_legit"),
    include_suppressed: bool = typer.Option(False, "--include-suppressed", help="Also show groups already marked 'not a duplicate'"),
    limit: int = typer.Option(50, "--limit", help="Groups per page"),
) -> None:
    """Review the duplicate-transaction audit over the verified ledger.

    Lists every duplicate group with its verdict and evidence. Resolve one
    with `finance-duplicates-resolve`, or mark it legitimate with
    `finance-duplicates-suppress` (remembered, never re-asked).
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    params = {"limit": limit, "include_suppressed": include_suppressed}
    if verdict:
        params["verdict"] = verdict
    out = _get("/api/finance/duplicates", params=params)
    groups = out.get("groups", [])
    total = out.get("total", 0)
    surplus = out.get("surplus_total", "0")
    console.print(
        f"[bold]{total} group(s)[/bold] "
        f"(showing {len(groups)} of {total}) - up to {surplus} over-counted "
        "if every finding is a true duplicate"
    )
    empty_dates = (out.get("empty_date") or {}).get("total", 0)
    if empty_dates:
        console.print(f"[yellow]{empty_dates} imported row(s) have no usable date (excluded)[/yellow]")
    table = Table(show_header=True)
    table.add_column("Group", style="cyan", no_wrap=True)
    table.add_column("Verdict")
    table.add_column("Merchant")
    table.add_column("Total", justify="right")
    table.add_column("Dates")
    table.add_column("Images")
    table.add_column("Keep", style="cyan")
    table.add_column("Why")
    for g in groups:
        dates = sorted({m.get("txn_date", "") for m in g.get("members", [])})
        table.add_row(
            str(g.get("group_id", "")),
            str(g.get("verdict", "")).replace("_", " "),
            _console_safe(str(g.get("merchant_slug", ""))),
            f"{g.get('total', '')} {g.get('currency', '')}".strip(),
            ", ".join(dates),
            str(g.get("images") or "-").replace("_", " "),
            str(g.get("suggested_keep", "")),
            _console_safe(str(g.get("cause", ""))[:70]),
        )
    console.print(table)
    if out.get("has_more"):
        console.print(f"[dim]More groups exist - raise --limit (showing {len(groups)} of {total}).[/dim]")


@app.command(name="finance-duplicates-resolve")
def finance_duplicates_resolve(
    group_id: str = typer.Argument(..., help="Group id from `finance-duplicates`"),
    keep: str = typer.Option("", "--keep", help="txn_id to keep (default: the group's suggested keeper)"),
) -> None:
    """Keep one member of a duplicate group and archive the rest (reversible)."""
    import httpx
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    if not keep:
        out = _get("/api/finance/duplicates", params={"limit": 500, "include_suppressed": True})
        match = next((g for g in out.get("groups", []) if g.get("group_id") == group_id), None)
        if match is None:
            console.print(f"[red]Group not found: {_console_safe(group_id)}[/red]")
            raise typer.Exit(1)
        keep = str(match.get("suggested_keep", ""))
    try:
        result = _post(f"/api/finance/duplicates/{group_id}/resolve", data={"keep_txn_id": keep})
    except httpx.HTTPStatusError as exc:
        try:
            detail = exc.response.json().get("detail")
        except ValueError:
            detail = None
        msg = detail.get("message") if isinstance(detail, dict) else detail
        console.print(f"[red]{_console_safe(str(msg or exc))}[/red]")
        raise typer.Exit(1) from exc
    archived = result.get("archived", [])
    console.print(
        f"[green]Kept {result.get('kept')}[/green], archived {len(archived)}: "
        f"{_console_safe(', '.join(archived))}"
    )


@app.command(name="finance-duplicates-suppress")
def finance_duplicates_suppress(
    group_id: str = typer.Argument(..., help="Group id from `finance-duplicates`"),
    note: str = typer.Option("", "--note", help="Optional reason, kept with the verdict"),
    undo: bool = typer.Option(False, "--undo", help="Reverse a previous 'not a duplicate' verdict"),
) -> None:
    """Mark a group 'not a duplicate' (remembered, never re-asked) - or undo it."""
    import httpx
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        if undo:
            _delete(f"/api/finance/duplicates/{group_id}/suppress")
            console.print(f"[green]Reopened {_console_safe(group_id)} for review[/green]")
        else:
            _post(f"/api/finance/duplicates/{group_id}/suppress", data={"note": note})
            console.print(
                f"[green]Marked {_console_safe(group_id)} as not a duplicate[/green] - it will never be re-asked"
            )
    except httpx.HTTPStatusError as exc:
        try:
            detail = exc.response.json().get("detail")
        except ValueError:
            detail = None
        console.print(f"[red]{_console_safe(str(detail or exc))}[/red]")
        raise typer.Exit(1) from exc


@app.command(name="finance-duplicates-read-images")
def finance_duplicates_read_images(
    group_id: str = typer.Argument(..., help="Group id from `finance-duplicates`"),
    force: bool = typer.Option(False, "--force", help="Read again images already read"),
) -> None:
    """Compare a group's receipt images: queue an optical read of each one.

    Each read looks for what names one purchase (barcode, card reference,
    printed time). The verdict updates once the reads finish; list the group
    again with `finance-duplicates`.
    """
    import httpx
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        result = _post(f"/api/finance/duplicates/{group_id}/read-images", data={"force": force})
    except httpx.HTTPStatusError as exc:
        try:
            detail = exc.response.json().get("detail")
        except ValueError:
            detail = None
        console.print(f"[red]{_console_safe(str(detail or exc))}[/red]")
        raise typer.Exit(1) from exc
    queued = result.get("queued", [])
    already = result.get("already_read", [])
    console.print(
        f"[green]Queued {len(queued)} image read(s)[/green]"
        + (f", {len(already)} already read (use --force to read again)" if already else "")
    )


@app.command(name="finance-unsplit")
def finance_unsplit(
    parent_id: str = typer.Argument(..., help="The merged draft the receipts were split from (it is rejected after a split)"),
) -> None:
    """Undo a multi-receipt split: restore the merged draft, retire its children.

    Refused if any split receipt was already approved — reopen it first.
    """
    import httpx
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        out = _post(f"/api/finance/transactions/{parent_id}/unsplit", timeout=120)
    except httpx.HTTPStatusError as exc:
        try:
            detail = exc.response.json().get("detail")
        except ValueError:
            detail = None
        msg = detail.get("message") if isinstance(detail, dict) else detail
        console.print(f"[red]{_console_safe(str(msg or exc))}[/red]")
        raise typer.Exit(1) from exc
    if not isinstance(out, dict) or not out.get("ok"):
        console.print(f"[red]Undo refused: {_console_safe(str(out))}[/red]")
        raise typer.Exit(1)
    console.print(f"[green]Split undone[/green] - merged draft {out.get('restored')} is a draft again")


@app.command(name="finance-show")
def finance_show(
    txn_id: str = typer.Argument(..., help="Transaction or draft ID"),
) -> None:
    """Show one transaction with all line items."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    txn = _get(f"/api/finance/transactions/{txn_id}")
    if not isinstance(txn, dict):
        console.print(f"[red]Unexpected response: {txn}[/red]")
        raise typer.Exit(1)
    console.print(f"\n[bold]{txn.get('merchant_slug') or '(unresolved merchant)'}[/bold]  "
                  f"— [bold]{txn.get('total')} {txn.get('currency')}[/bold]  "
                  f"on [cyan]{txn.get('txn_date')}[/cyan]")
    console.print(f"  Status: [bold]{txn.get('status')}[/bold]   "
                  f"Project: {txn.get('project_slug') or '[dim]unassigned[/dim]'}   "
                  f"Tax: {txn.get('tax')}")
    if txn.get("extraction_model"):
        console.print(f"  Processed by: [cyan]{txn['extraction_model']}[/cyan]")
    if txn.get("payment_method"):
        console.print(f"  Payment: [dim]{txn['payment_method']}[/dim]")
    items = txn.get("items", [])
    if items:
        items_table = Table(title="Line items", show_header=True)
        items_table.add_column("Description")
        items_table.add_column("Amount", justify="right")
        items_table.add_column("Category")
        items_table.add_column("Project")
        items_table.add_column("Deductible")
        for item in items:
            items_table.add_row(
                item.get("description", ""),
                item.get("amount", ""),
                item.get("category_slug", "") or "[dim]—[/dim]",
                item.get("project_slug", "") or "[dim]—[/dim]",
                "[green]OK[/green]" if item.get("tax_deductible") else "[dim]—[/dim]",
            )
        console.print(items_table)


@app.command(name="finance-pending")
def finance_pending(limit: int = typer.Option(50, "--limit")) -> None:
    """List drafts awaiting approval."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _get("/api/finance/pending", params={"limit": limit})
    rows = data.get("drafts", []) if isinstance(data, dict) else []
    if not rows:
        console.print("[green]No pending drafts.[/green]")
        return
    table = Table(title=f"Pending drafts ({data.get('count', len(rows))})")
    table.add_column("ID")
    table.add_column("Date")
    table.add_column("Merchant")
    table.add_column("Total", justify="right")
    table.add_column("Items", justify="right")
    for r in rows:
        table.add_row(
            r.get("txn_id", "")[:10],
            r.get("txn_date", ""),
            r.get("merchant_slug", "") or "[dim](unresolved)[/dim]",
            f"{r.get('total', '')} {r.get('currency', '')}",
            str(r.get("item_count", 0)),
        )
    console.print(table)
    console.print("\n[dim]Approve with[/dim] [bold]agntspace finance-approve <id>[/bold]   "
                  "[dim]or reject with[/dim] [bold]agntspace finance-reject <id> --reason '...'[/bold]")


@app.command(name="finance-ingest")
def finance_ingest(
    path: str = typer.Argument(..., help="Path to a receipt file (logical or physical)"),
) -> None:
    """Ingest a receipt and produce a draft transaction (no commit)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _post("/api/finance/ingest", {"path": path})
    if not isinstance(data, dict) or not data.get("ok", False):
        err = data.get("error", "unknown") if isinstance(data, dict) else "unknown"
        console.print(f"[red]Ingest failed:[/red] {err}")
        raise typer.Exit(1)
    if data.get("deduplicated"):
        console.print(f"[yellow]Already ingested:[/yellow] draft id [bold]{data.get('draft_id')}[/bold]")
        return
    console.print(f"[green]Drafted:[/green] [bold]{data.get('draft_id')}[/bold]")
    console.print(f"  Merchant: {data.get('merchant_raw') or '[dim](unreadable)[/dim]'}  "
                  f"({data.get('merchant_slug') or '[dim]unresolved[/dim]'})")
    console.print(f"  Total: [bold]{data.get('total')} {data.get('currency')}[/bold]")
    console.print(f"  Items: {data.get('item_count')}")
    flags = data.get("audit_flags") or []
    if flags:
        console.print(f"  [yellow]Audit flags:[/yellow] {', '.join(flags)}")
    console.print(f"\n[dim]Review with[/dim] [bold]agntspace finance-show {data.get('draft_id')}[/bold]")


# ── Calendar (H4 view surface, 2026-07-24; v2 2026-07-27) ────────────

# Friendly shorthands for the common recurrences. The stored format is always
# an RFC-5545 rule; a raw rule passes through untouched so the full spec stays
# reachable from the CLI without us reimplementing a rule parser here.
_RECURRENCE_SHORTHAND = {  # arch:deterministic — RFC-5545 rule strings, not tunable strategy
    "daily": "FREQ=DAILY",
    "weekly": "FREQ=WEEKLY",
    "monthly": "FREQ=MONTHLY",
    "yearly": "FREQ=YEARLY",
    "annually": "FREQ=YEARLY",
}


@app.command(name="calendar")
def calendar_list(
    days: int = typer.Option(7, "--days", "-d", help="Window length in days (default 7, max 62)"),
) -> None:
    """Show upcoming calendar events, grouped by day."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    days = max(1, min(days, 62))
    data = _get("/api/calendar/upcoming", params={"days": days})
    if not isinstance(data, dict) or not data.get("available"):
        console.print("[dim]No calendar events (or calendar store unavailable).[/dim]")
        return
    day_list = data.get("days", [])
    if not day_list:
        console.print(f"[green]Nothing scheduled in the next {days} days.[/green]")
        return
    shown_count = 0
    for day in day_list:
        console.print(f"\n[bold]{day.get('date', '')}[/bold]")
        for ev in day.get("events", []):
            shown_count += 1
            when = "all day" if ev.get("all_day") else (ev.get("start", "")[11:16] or "all day")
            src = "[dim](local)[/dim]" if ev.get("source") in ("agent", "user") else "[dim](google)[/dim]"
            loc = f"  @ {ev.get('location')}" if ev.get("location") else ""
            # v2: mark recurring occurrences so a repeated title doesn't read
            # as duplicate rows. ASCII only — the console may be cp1252.
            rep = " [dim](repeats)[/dim]" if ev.get("rrule") else ""
            console.print(
                f"  [cyan]{when}[/cyan]  {ev.get('summary', '')}{loc}{rep}  {src}  "
                f"[dim]{ev.get('event_id', '')}[/dim]"
            )
    total = data.get("total", 0)
    # Rule 20: say "showing X of Y" whenever the render was capped, so the
    # printed number can never read as the whole truth when it isn't.
    shown = f" (showing {shown_count} of {total})" if total > shown_count else f" ({total})"
    console.print(f"\n[dim]{total} event(s) in the next {days} days{shown}.[/dim]")


@app.command(name="calendar-import")
def calendar_import(
    path: str = typer.Argument(..., help="Path to an .ics file"),
    calendar: str = typer.Option(
        "", "--calendar", "-c", help="Label for the imported calendar (default: the file name)"
    ),
) -> None:
    """Import an ICS calendar file (P4)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    source = Path(path)
    if not source.is_file():
        console.print(f"[red]No such file:[/red] {path}")
        raise typer.Exit(1)
    raw = source.read_bytes()
    label = calendar or source.stem

    import httpx

    try:
        resp = httpx.post(
            f"{base}/api/calendar/import.ics",
            params={"calendar": label},
            content=raw,
            headers={
                "Content-Type": "text/calendar",
                # The route is confirm-tier (`create_event`); the CLI user IS
                # the one confirming by running the command.
                "X-Contract-Confirmation": "yes",
            },
            timeout=120.0,
        )
    except httpx.HTTPError as exc:
        console.print(f"[red]Import failed:[/red] {exc}")
        raise typer.Exit(1) from exc
    if resp.status_code != 200:
        detail = ""
        try:
            detail = resp.json().get("detail", "")
        except Exception:  # noqa: BLE001 — a non-JSON error body is still worth showing
            detail = resp.text[:200]
        console.print(f"[red]Import failed ({resp.status_code}):[/red] {detail}")
        raise typer.Exit(1)

    data = resp.json()
    console.print(
        f"[green]Imported {data.get('imported', 0)} event(s)[/green] into "
        f"'{data.get('calendar', '')}' "
        f"({data.get('created', 0)} new, {data.get('updated', 0)} updated)"
    )
    # Rule 20: a partial import must never read as a complete one.
    skipped = data.get("skipped") or []
    if skipped:
        console.print(f"[yellow]{len(skipped)} event(s) skipped:[/yellow]")
        for item in skipped[:10]:
            console.print(f"  - {item.get('summary', '')}  [dim]({item.get('reason', '')})[/dim]")
        if len(skipped) > 10:
            console.print(f"  [dim]... and {len(skipped) - 10} more[/dim]")
    if data.get("failed"):
        console.print(f"[red]{data['failed']} event(s) could not be stored.[/red]")
    if data.get("truncated"):
        console.print("[yellow]The file was larger than the import cap; not all events were read.[/yellow]")


@app.command(name="calendar-free")
def calendar_free(
    days: int = typer.Option(7, "--days", "-d", help="How many days ahead to search"),
    duration: int = typer.Option(
        0, "--duration", "-m", help="Meeting length in minutes (default: your configured default)"
    ),
    start: str = typer.Option("", "--start", "-s", help="Search from this ISO date (default today)"),
    with_person: str = typer.Option(
        "", "--with", "-w", help="Person the meeting is with (adds last-met context)"
    ),
    limit: int = typer.Option(0, "--limit", "-l", help="Max slots to show"),
) -> None:
    """Find times you are free for a meeting (P5)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    params = {"days": max(1, days), "duration_minutes": max(0, duration), "limit": max(0, limit)}
    if start:
        params["start"] = start
    if with_person:
        params["with_person"] = with_person
    data = _get("/api/calendar/free-slots", params=params)
    if not isinstance(data, dict):
        console.print("[dim]Calendar service unavailable.[/dim]")
        return

    items = data.get("items", [])
    if not items:
        why = {
            "no_working_hours": "no working hours fall in that window (weekend?)",
            "fully_booked": "everything in your working hours is booked",
        }.get(str(data.get("reason") or ""), "nothing free in that window")
        console.print(f"[yellow]No free slots -- {why}.[/yellow]")
        console.print("[dim]Working hours live in skills/core/calendar-policy/config/scheduling.yaml[/dim]")
        return

    length = data.get("duration_minutes", duration or 60)
    console.print(f"\n[bold]Free slots for a {length}-minute meeting[/bold]")
    current_day = ""
    for slot in items:
        if slot.get("date") != current_day:
            current_day = slot.get("date", "")
            console.print(f"\n[bold]{current_day} ({slot.get('weekday', '')})[/bold]")
        console.print(f"  [cyan]{slot.get('start_time','')}-{slot.get('end_time','')}[/cyan]")

    total = data.get("total", len(items))
    # Rule 20: never let the rendered count stand in for the real one.
    tail = f" (showing {len(items)} of {total})" if total > len(items) else f" ({total})"
    console.print(f"\n[dim]{total} slot(s) found{tail}.[/dim]")

    context = data.get("with_person")
    if isinstance(context, dict):
        _print_last_met(context)


def _print_last_met(context: dict) -> None:
    """Render a last-met block. Shared by `calendar-free --with` and `calendar-last-met`."""
    person = context.get("person", "")
    last = context.get("last_met")
    if not last:
        console.print(f"[dim]No record of meeting {person}.[/dim]")
    else:
        days_since = context.get("days_since")
        ago = f" ({days_since}d ago)" if isinstance(days_since, int) else ""
        # Say HOW we know: a linked event is a fact, a title-text match is a
        # guess, and presenting them identically is what Rule 16 warns about.
        how = {"link": "linked", "attendee": "on the invite", "summary": "matched by title"}.get(
            str(last.get("match") or ""), ""
        )
        console.print(
            f"[dim]Last met {person}: {last.get('start','')[:16]} -- "
            f"{last.get('summary','')}{ago} [{how}][/dim]"
        )
    nxt = context.get("next_meeting")
    if nxt:
        console.print(f"[dim]Next with {person}: {nxt.get('start','')[:16]} -- {nxt.get('summary','')}[/dim]")


@app.command(name="calendar-last-met")
def calendar_last_met(
    person: str = typer.Argument(..., help="Person's name"),
    lookback: int = typer.Option(0, "--lookback", "-b", help="How many days back to look"),
) -> None:
    """When you last met someone, and what is next on the books with them."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _get(
        "/api/calendar/last-met",
        params={"person": person, "lookback_days": max(0, lookback)},
    )
    if not isinstance(data, dict):
        console.print("[dim]Calendar service unavailable.[/dim]")
        return
    _print_last_met(data)
    console.print(
        f"[dim]{data.get('meetings_found', 0)} meeting(s) found in the last "
        f"{data.get('lookback_days', 0)} days.[/dim]"
    )


@app.command(name="calendar-add")
def calendar_add(
    summary: str = typer.Argument(..., help="Event title"),
    start: str = typer.Option(..., "--start", "-s", help="ISO date (YYYY-MM-DD) or datetime (YYYY-MM-DDTHH:MM)"),
    end: str = typer.Option("", "--end", "-e", help="Optional ISO end date/datetime"),
    location: str = typer.Option("", "--location", "-l", help="Optional location"),
    description: str = typer.Option("", "--description", help="Optional details"),
    repeat: str = typer.Option(
        "",
        "--repeat",
        "-r",
        help="Recurrence: daily | weekly | monthly | yearly, or a raw RFC-5545 rule",
    ),
    category: str = typer.Option("", "--category", "-c", help="birthday | meeting | deadline | ..."),
    remind: list[int] = typer.Option(  # noqa: B006 — typer builds the list per invocation
        None, "--remind", help="Minutes before to remind (repeatable, e.g. --remind 15 --remind 1440)",
    ),
) -> None:
    """Create a LOCAL calendar event (not written to Google Calendar)."""
    import httpx

    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    payload: dict = {"summary": summary, "start": start}
    if end:
        payload["end"] = end
    if location:
        payload["location"] = location
    if description:
        payload["description"] = description
    if repeat:
        payload["rrule"] = _RECURRENCE_SHORTHAND.get(repeat.strip().lower(), repeat.strip())
    if category:
        payload["category"] = category.strip()
    if remind:
        payload["reminder_minutes_before"] = [abs(int(m)) for m in remind]
    try:
        data = _post("/api/calendar/events", payload)
    except httpx.HTTPStatusError as exc:
        detail: object = ""
        try:
            detail = exc.response.json().get("detail", "")
        except Exception:  # noqa: BLE001
            detail = exc.response.text
        console.print(f"[red]Create failed:[/red] {detail or exc}")
        raise typer.Exit(1) from exc
    if not isinstance(data, dict) or not data.get("created"):
        console.print("[red]Create failed:[/red] unexpected response")
        raise typer.Exit(1)
    ev = data.get("event", {}) if isinstance(data.get("event"), dict) else {}
    console.print(f"[green]Created:[/green] [bold]{ev.get('summary', '')}[/bold] @ {ev.get('start', '')}")
    console.print(f"  id: [dim]{ev.get('event_id', '')}[/dim]")
    if data.get("note"):
        console.print(f"[dim]{data['note']}[/dim]")


@app.command(name="calendar-cancel")
def calendar_cancel(
    event_id: str = typer.Argument(..., help="Event id (see the 'agntspace calendar' list)"),
) -> None:
    """Cancel a local calendar event by id."""
    import httpx

    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        data = _delete(f"/api/calendar/events/{event_id}")
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 404:
            console.print(f"[red]Not found:[/red] no event with id {event_id}")
        else:
            console.print(f"[red]Cancel failed:[/red] {exc}")
        raise typer.Exit(1) from exc
    if isinstance(data, dict) and data.get("cancelled"):
        console.print(f"[green]Cancelled:[/green] {event_id}")
    else:
        reason = data.get("reason", "") if isinstance(data, dict) else ""
        console.print(f"[yellow]Not cancelled:[/yellow] {reason or 'unknown'}")


@app.command(name="calendar-edit")
def calendar_edit(
    event_id: str = typer.Argument(..., help="Event id (see the 'agntspace calendar' list)"),
    summary: str = typer.Option("", "--summary", help="New title"),
    start: str = typer.Option("", "--start", "-s", help="New ISO date/datetime"),
    end: str = typer.Option("", "--end", "-e", help="New ISO end date/datetime"),
    location: str = typer.Option("", "--location", "-l", help="New location"),
    description: str = typer.Option("", "--description", help="New details"),
    repeat: str = typer.Option(
        "",
        "--repeat",
        "-r",
        help="daily | weekly | monthly | yearly | a raw rule | 'none' to stop repeating",
    ),
    category: str = typer.Option("", "--category", "-c", help="New category"),
    occurrence: str = typer.Option(
        "",
        "--occurrence",
        help=(
            "For a recurring event: change only the occurrence starting at this "
            "date/time (as 'agntspace calendar' lists it), not the whole series"
        ),
    ),
    all_events: bool = typer.Option(
        False,
        "--all",
        help="With --occurrence: change the whole series, shifting every occurrence by the same amount",
    ),
) -> None:
    """Change a LOCAL calendar event. Synced (Google/Outlook) events are
    read-only here — edit those in the calendar they came from.

    A recurring event's single occurrence needs --occurrence; without it the
    change applies to the series, and a new --start moves the series' start."""
    import httpx

    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    patch: dict = {}
    if summary:
        patch["summary"] = summary
    if start:
        patch["start"] = start
    if end:
        patch["end"] = end
    if location:
        patch["location"] = location
    if description:
        patch["description"] = description
    if category:
        patch["category"] = category.strip()
    if repeat:
        cleaned = repeat.strip().lower()
        # "none" is how the CLI expresses "stop repeating" — an empty --repeat
        # can't, because an empty option is indistinguishable from unset.
        patch["rrule"] = (
            "" if cleaned in ("none", "never", "off")
            else _RECURRENCE_SHORTHAND.get(cleaned, repeat.strip())
        )
    if not patch:
        console.print("[yellow]Nothing to change[/yellow] - pass at least one option.")
        raise typer.Exit(1)
    if all_events and not occurrence:
        console.print("[yellow]--all needs --occurrence[/yellow] (the occurrence the change is measured from).")
        raise typer.Exit(1)
    try:
        if occurrence:
            data = _patch(
                f"/api/calendar/events/{event_id}/occurrence",
                {**patch, "occurrence_start": occurrence.strip(), "scope": "all" if all_events else "this"},
            )
        else:
            data = _patch(f"/api/calendar/events/{event_id}", patch)
    except httpx.HTTPStatusError as exc:
        detail: object = ""
        try:
            detail = exc.response.json().get("detail", "")
        except Exception:  # noqa: BLE001
            detail = exc.response.text
        if exc.response.status_code == 404:
            console.print(f"[red]Not found:[/red] no event with id {event_id}")
        else:
            console.print(f"[red]Update failed:[/red] {detail or exc}")
        raise typer.Exit(1) from exc
    ev = data.get("event", {}) if isinstance(data, dict) else {}
    console.print(f"[green]Updated:[/green] [bold]{ev.get('summary', '')}[/bold] @ {ev.get('start', '')}")
    if ev.get("rrule"):
        console.print(f"  repeats: [dim]{ev['rrule']}[/dim]")


@app.command(name="calendar-birthday")
def calendar_birthday(
    person: str = typer.Argument(..., help="The person's name, e.g. 'Aurelijus Slezas'"),
    date: str = typer.Option(..., "--date", "-d", help="ISO date (YYYY-MM-DD)"),
    kind: str = typer.Option("birthday", "--kind", "-k", help="birthday | anniversary"),
    note: str = typer.Option("", "--note", help="Optional context"),
) -> None:
    """Record a recurring personal date.

    Writes BOTH a fact about the person in the knowledge graph (so the agent
    can answer "whose birthday is coming up?") and a yearly calendar event
    with reminders.
    """
    import httpx

    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    payload = {"person": person, "date": date, "kind": kind}
    if note:
        payload["note"] = note
    try:
        data = _post("/api/calendar/person-dates", payload)
    except httpx.HTTPStatusError as exc:
        detail: object = ""
        try:
            detail = exc.response.json().get("detail", "")
        except Exception:  # noqa: BLE001
            detail = exc.response.text
        console.print(f"[red]Failed:[/red] {detail or exc}")
        raise typer.Exit(1) from exc
    if not isinstance(data, dict) or not data.get("recorded"):
        console.print("[red]Failed:[/red] unexpected response")
        raise typer.Exit(1)
    verb = "Recorded" if data.get("created") else "Updated"
    console.print(
        f"[green]{verb}:[/green] [bold]{data.get('person', '')}[/bold]'s "
        f"{data.get('kind', '')} on {data.get('date', '')}"
    )
    console.print(f"  repeats yearly - next: [cyan]{data.get('next_occurrence', '')}[/cyan]")
    if data.get("reminders_set"):
        console.print(f"  reminders set: [dim]{data['reminders_set']}[/dim]")


@app.command(name="calendar-reminders")
def calendar_reminders(
    snooze: str = typer.Option("", "--snooze", help="Reminder id to snooze"),
    dismiss: str = typer.Option("", "--dismiss", help="Reminder id to dismiss"),
    minutes: int = typer.Option(10, "--minutes", "-m", help="Snooze length (default 10)"),
) -> None:
    """List pending reminders, or snooze/dismiss one by id."""
    import httpx

    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)

    target = (snooze or dismiss).strip()
    if target:
        verb = "snooze" if snooze else "dismiss"
        payload = {"minutes": max(1, min(minutes, 1440))} if snooze else {}
        try:
            _post(f"/api/calendar/reminders/{target}/{verb}", payload)
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 404:
                console.print(f"[red]Not found:[/red] no reminder with id {target}")
            else:
                console.print(f"[red]Failed:[/red] {exc}")
            raise typer.Exit(1) from exc
        if snooze:
            console.print(f"[green]Snoozed[/green] {target} for {payload['minutes']} minutes")
        else:
            console.print(f"[green]Dismissed[/green] {target}")
        return

    data = _get("/api/calendar/reminders", params={"status": "pending"})
    items = data.get("items", []) if isinstance(data, dict) else []
    if not items:
        console.print("[dim]No pending reminders.[/dim]")
        return
    for item in items:
        off = item.get("offset_minutes")
        when = f"{abs(int(off))}m before" if off is not None else (item.get("at_utc") or "?")
        console.print(
            f"  [cyan]{when}[/cyan]  event={item.get('event_id', '')}  "
            f"[dim]{item.get('reminder_id', '')}[/dim]"
        )
    total = data.get("total", len(items)) if isinstance(data, dict) else len(items)
    shown = f" (showing {len(items)} of {total})" if total > len(items) else f" ({total})"
    console.print(f"\n[dim]Pending reminders{shown}.[/dim]")


@app.command(name="calendar-birthdays")
def calendar_birthdays(
    days: int = typer.Option(60, "--days", "-d", help="Look-ahead window in days"),
) -> None:
    """List upcoming birthdays and anniversaries."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _get("/api/calendar/person-dates", params={"days": max(1, min(days, 366))})
    items = data.get("items", []) if isinstance(data, dict) else []
    if not items:
        console.print(f"[dim]No birthdays or anniversaries in the next {days} days.[/dim]")
        return
    for item in items:
        console.print(
            f"  [cyan]{item.get('date', '')}[/cyan]  {item.get('summary', '')}  "
            f"[dim]({item.get('category', '')})[/dim]"
        )
    total = data.get("total", len(items)) if isinstance(data, dict) else len(items)
    shown = f" (showing {len(items)} of {total})" if total > len(items) else f" ({total})"
    console.print(f"\n[dim]Next {days} days{shown}.[/dim]")


@app.command(name="finance-record")
def finance_record(
    merchant: str = typer.Argument(..., help="Who was paid (person, shop, company)"),
    total: str = typer.Argument(..., help="Amount, e.g. 500.00"),
    currency: str = typer.Option("", "--currency", help="ISO 4217, e.g. SEK"),
    date: str = typer.Option("", "--date", help="ISO YYYY-MM-DD (default: today)"),
    method: str = typer.Option("cash", "--method", help="cash | transfer | swish | card"),
    note: str = typer.Option("", "--note", help="What it was for"),
    category: str = typer.Option("", "--category", help="Category slug"),
    project: str = typer.Option("", "--project", help="Project slug"),
    status: str = typer.Option("paid", "--status", help="paid | unpaid | partially_paid | '' (not recorded)"),
    paid_date: str = typer.Option("", "--paid-date", help="ISO YYYY-MM-DD"),
    due: str = typer.Option("", "--due", help="ISO YYYY-MM-DD, for an unpaid bill"),
    reimbursable: bool = typer.Option(False, "--reimbursable", help="Someone owes you this back"),
    tag: list[str] = typer.Option([], "--tag", help="Repeatable"),
) -> None:
    """Record spending with NO receipt — cash to a person, a transfer.

    Lands verified straight away: you typed it, so there is nothing to approve.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    body = {
        "merchant": merchant,
        "total": total,
        "currency": currency,
        "txn_date": date,
        "payment_method": method,
        "notes": note,
        "category_slug": category,
        "project_slug": project,
        "payment_status": status,
        "paid_date": paid_date,
        "due_date": due,
        "reimbursable": reimbursable,
        "tags": list(tag),
    }
    data = _post("/api/finance/transactions", body)
    if isinstance(data, dict) and data.get("ok"):
        txn = data.get("transaction") or {}
        console.print(
            f"[green]Recorded:[/green] {txn.get('total')} {txn.get('currency')} "
            f"to [bold]{txn.get('merchant_slug')}[/bold] "
            f"({_fmt_payment(txn)}) - id {data.get('txn_id')}"
        )
    else:
        console.print(f"[red]Could not record it:[/red] {data}")
        raise typer.Exit(1)


@app.command(name="finance-pay")
def finance_pay(
    txn_id: str = typer.Argument(..., help="Transaction ID (from finance-list)"),
    status: str = typer.Option("paid", "--status", help="paid | unpaid | partially_paid | refunded | '' (clear)"),
    date: str = typer.Option("", "--date", help="ISO YYYY-MM-DD the money moved"),
    amount: str = typer.Option("", "--amount", help="Amount settled so far (partial payments)"),
    reconciled: bool = typer.Option(False, "--reconciled", help="Matched against your bank statement"),
    reimbursed: bool = typer.Option(False, "--reimbursed", help="The money owed back has arrived"),
) -> None:
    """Record whether a transaction has actually been PAID.

    Separate from approve/reject: those say the RECORD is trustworthy, this
    says the MONEY moved.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    body: dict = {"payment_status": status}
    if date:
        body["paid_date"] = date
    if amount:
        body["paid_amount"] = amount
    if reconciled:
        body["reconciled"] = True
    if reimbursed:
        body["reimbursed"] = True
    data = _post(f"/api/finance/transactions/{txn_id}/payment", body)
    if isinstance(data, dict) and data.get("ok"):
        txn = data.get("transaction") or {}
        console.print(
            f"[green]Updated:[/green] {txn_id} -> {_fmt_payment(txn)}"
        )
    else:
        console.print(f"[red]Could not update payment state:[/red] {data}")
        raise typer.Exit(1)


@app.command(name="finance-owed")
def finance_owed() -> None:
    """What you still owe, from the same aggregate the UI and agent use."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _get("/api/finance/summary", params={"period": "all"})
    out = (data or {}).get("outstanding") or {}
    owed = out.get("owed") or []
    if not owed:
        console.print("[dim]Nothing recorded as owed.[/dim]")
    else:
        amounts = ", ".join(f"{r.get('total')} {r.get('currency')}" for r in owed)
        bills = int(out.get("unpaid_count", 0)) + int(out.get("partially_paid_count", 0))
        console.print(f"[bold]Still owed:[/bold] {amounts} across {bills} transaction(s)")
        overdue_n = int(out.get("overdue_count", 0))
        if overdue_n:
            console.print(f"[red]{overdue_n} of them are overdue.[/red]")
    # Always state the unrecorded population. Without it the owed figure reads
    # as complete, and on a vault with thousands of unasked rows that is badly
    # misleading (Rule 16).
    unrecorded = int(out.get("unrecorded_count", 0))
    if unrecorded:
        console.print(
            f"[dim]{unrecorded} transaction(s) have no recorded payment state - "
            f"they are NOT counted above.[/dim]"
        )


@app.command(name="finance-retype")
def finance_retype(
    txn_type: str = typer.Argument(
        ..., help="Target type: expense | income | transfer | loan_payment",
    ),
    category: str = typer.Option("", "--category", help="Filter: line-item category slug"),
    merchant: str = typer.Option("", "--merchant", help="Filter: merchant slug"),
    project: str = typer.Option("", "--project", help="Filter: project slug"),
    search: str = typer.Option("", "--search", help="Filter: merchant/item substring"),
    apply: bool = typer.Option(False, "--apply", help="Actually write (default: dry run)"),
) -> None:
    """Bulk-reclassify matching transactions' money-flow type.

    Dry run by default - shows what WOULD change. At least one filter is
    required; a blanket retype of the whole ledger is refused server-side.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _post("/api/finance/transactions/retype", {
        "txn_type": txn_type,
        "category_slug": category,
        "merchant_slug": merchant,
        "project_slug": project,
        "search": search,
        "dry_run": not apply,
    })
    if not isinstance(data, dict) or not data.get("ok"):
        console.print(f"[red]Retype failed:[/red] {data}")
        raise typer.Exit(1)
    if data.get("dry_run"):
        console.print(
            f"[bold]Dry run:[/bold] {data.get('would_change', 0)} transaction(s) "
            f"would become [bold]{txn_type}[/bold] "
            f"({data.get('already_typed', 0)} already are)."
        )
        sample = data.get("sample_txn_ids") or []
        if sample:
            console.print(f"[dim]Sample: {', '.join(sample)}[/dim]")
        console.print("[dim]Re-run with --apply to write.[/dim]")
    else:
        console.print(
            f"[green]Reclassified {data.get('changed', 0)} transaction(s) as "
            f"{txn_type}.[/green] Spend and cash-flow figures update immediately."
        )


@app.command(name="finance-project")
def finance_project(
    slug: str = typer.Argument(..., help="Project slug"),
    months: int = typer.Option(12, "--months", help="How many months of history to print (1–24)"),
    limit: int = typer.Option(30, "--limit", help="How many documents to list (1–500)"),
) -> None:
    """Project costs: totals, spend over time, and the receipts and invoices."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    from urllib.parse import quote

    import httpx

    name = slug.strip()
    try:
        data = _get(
            f"/api/finance/projects/{quote(name, safe='')}/detail",
            params={"months_back": months, "txn_limit": limit},
        )
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 404:
            console.print(
                f"No receipts, invoices, or budgets are filed to {name}."
            )
            return
        console.print(f"[red]Could not load project costs:[/red] {exc}")
        raise typer.Exit(1) from exc
    if not isinstance(data, dict):
        console.print("[red]Project costs came back in an unexpected shape.[/red]")
        raise typer.Exit(1)

    summary = data.get("summary") or {}
    spend = summary.get("spend") or []
    amounts = ", ".join(f"{row.get('total')} {row.get('currency')}" for row in spend) or "—"
    console.print(f"[bold]Project costs — {data.get('project_slug') or name}[/bold]")
    console.print(
        f"Total spend: {amounts} "
        f"({summary.get('txn_count', 0)} verified)"
    )
    earliest = summary.get("earliest_date") or ""
    latest = summary.get("latest_date") or ""
    if earliest or latest:
        console.print(f"Dates: {earliest or '—'} – {latest or '—'}")

    kinds = data.get("by_document_type") or []
    if kinds:
        parts = [f"{row.get('count')} {row.get('kind')}" for row in kinds]
        console.print("Documents: " + ", ".join(parts))
    pending_total = int(data.get("pending_total") or 0)
    console.print(f"Pending approval: {pending_total}")

    console.print("Costs over time:")
    for bucket in data.get("by_month") or []:
        month_spend = bucket.get("spend") or []
        if month_spend:
            month_amounts = ", ".join(
                f"{row.get('total')} {row.get('currency')}" for row in month_spend
            )
        else:
            month_amounts = "—"
        console.print(f"  {bucket.get('month')}: {month_amounts}")

    categories = data.get("top_categories") or []
    if categories:
        console.print("Top categories:")
        for row in categories:
            console.print(f"  {row.get('slug')}: {row.get('total')} ({row.get('txn_count')})")
    merchants = data.get("top_merchants") or []
    if merchants:
        console.print("Top merchants:")
        for row in merchants:
            console.print(f"  {row.get('slug')}: {row.get('total')} ({row.get('txn_count')})")

    documents = list(data.get("transactions") or [])
    total_documents = int(data.get("total_transactions") or len(documents))
    title = "Receipts and invoices"
    if len(documents) < total_documents:
        title += f" (showing {len(documents)} of {total_documents})"
    table = Table(title=title)
    table.add_column("Date")
    table.add_column("Type")
    table.add_column("Merchant")
    table.add_column("Number")
    table.add_column("Total")
    table.add_column("Payment")
    for row in documents:
        payment = row.get("payment_status") or row.get("status") or ""
        table.add_row(
            str(row.get("txn_date") or ""),
            str(row.get("document_type") or ""),
            str(row.get("merchant_slug") or ""),
            str(row.get("receipt_number") or ""),
            f"{row.get('total') or ''} {row.get('currency') or ''}".strip(),
            str(payment),
        )
    console.print(table)
    if pending_total:
        pending_rows = list(data.get("pending") or [])
        pending_title = "Pending approval"
        if len(pending_rows) < pending_total:
            pending_title += f" (showing {len(pending_rows)} of {pending_total})"
        pending = Table(title=pending_title)
        for column in ("Date", "Type", "Merchant", "Number", "Total", "Payment"):
            pending.add_column(column)
        for row in pending_rows:
            pending.add_row(
                str(row.get("txn_date") or ""),
                str(row.get("document_type") or ""),
                str(row.get("merchant_slug") or ""),
                str(row.get("receipt_number") or ""),
                f"{row.get('total') or ''} {row.get('currency') or ''}".strip(),
                str(row.get("payment_status") or row.get("status") or ""),
            )
        console.print(pending)


@app.command(name="finance-analytics")
def finance_analytics(
    year: int = typer.Option(0, "--year", help="Focus year (0 = current)"),
) -> None:
    """Year-over-year spend, trend, and forecast — same numbers as /finance."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _get("/api/finance/analytics", params={"year": year} if year else None)
    if not isinstance(data, dict):
        console.print("[red]Analytics unavailable.[/red]")
        raise typer.Exit(1)

    primary = data.get("primary_currency") or ""
    focus_year = data.get("year")
    prior_year = data.get("prior_year")
    console.print(f"[bold]Spend analytics - {focus_year}[/bold] (vs {prior_year})")

    year_row = next(
        (y for y in data.get("years", []) if y.get("currency") == primary), None,
    )
    if year_row is None:
        console.print("[dim]No dated verified transactions yet.[/dim]")
        undated = int(data.get("undated_count", 0))
        if undated:
            console.print(
                f"[dim]{undated} undated transaction(s) exist but cannot be "
                f"placed in a year.[/dim]"
            )
        return

    ytd = year_row.get("ytd") or {}
    pct = ytd.get("delta_pct")
    pct_label = f" ({pct:+.1f}% vs same window {prior_year})" if pct is not None else ""
    console.print(
        f"  Through {ytd.get('through')}: [bold]{ytd.get('this')} {primary}[/bold]"
        f"{pct_label}"
    )
    console.print(
        f"  {prior_year} same window: {ytd.get('prior')} {primary} - "
        f"full year: {year_row.get('prior_year', {}).get('total')} {primary}"
    )

    fc = data.get("forecast") or {}
    if fc.get("available"):
        row = next(
            (r for r in fc.get("per_currency", []) if r.get("currency") == primary),
            None,
        )
        if row:
            ye = row.get("year_end") or {}
            month = row.get("month") or {}
            console.print(
                f"  This month: {month.get('actual')} {primary} so far, "
                f"projected {month.get('projected')} ({month.get('basis')})"
            )
            vs = ye.get("vs_prior_year_pct")
            vs_label = f" ({vs:+.1f}% vs {prior_year})" if vs is not None else ""
            console.print(
                f"  Year-end projection: [bold]{ye.get('projected_total')} "
                f"{primary}[/bold]{vs_label} - basis: {ye.get('basis')}"
            )
    else:
        console.print(f"  [dim]No forecast: {fc.get('reason', 'unavailable')}[/dim]")

    movers = data.get("by_category_yoy") or []
    if movers:
        total_cats = int(data.get("total_categories", len(movers)))
        shown = len(movers)
        label = f"top {shown} of {total_cats}" if total_cats > shown else f"{total_cats}"
        console.print(f"  Categories ({label}, YTD vs same window {prior_year}):")
        for r in movers:
            d_pct = r.get("delta_pct")
            delta = f" ({d_pct:+.1f}%)" if d_pct is not None else " (new)"
            console.print(
                f"    {r.get('slug')}: {r.get('this_ytd')} {r.get('currency')}"
                f"{delta}"
            )

    for ins in data.get("insights", []):
        console.print(f"  [cyan]-[/cyan] {ins.get('headline')}")

    undated = int(data.get("undated_count", 0))
    if undated:
        console.print(
            f"[dim]{undated} undated transaction(s) excluded from year math.[/dim]"
        )


@app.command(name="finance-approve")
def finance_approve(
    txn_id: str = typer.Argument(..., help="Draft ID to approve"),
) -> None:
    """Approve a draft -> promote to verified ledger entry."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _post(f"/api/finance/transactions/{txn_id}/approve", {})
    if isinstance(data, dict) and data.get("ok"):
        console.print(f"[green]Approved:[/green] {data.get('txn_id')} -> status [bold]{data.get('status')}[/bold]")
    else:
        console.print(f"[red]Approve failed:[/red] {data}")
        raise typer.Exit(1)


@app.command(name="finance-reject")
def finance_reject(
    txn_id: str = typer.Argument(..., help="Draft ID to reject"),
    reason: str = typer.Option("", "--reason", help="Why you're rejecting (saved for audit)"),
) -> None:
    """Reject a draft -> archive without committing."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _post(f"/api/finance/transactions/{txn_id}/reject", {"reason": reason})
    if isinstance(data, dict) and data.get("ok"):
        console.print(f"[yellow]Rejected:[/yellow] {data.get('txn_id')} -> status [bold]{data.get('status')}[/bold]")
    else:
        console.print(f"[red]Reject failed:[/red] {data}")
        raise typer.Exit(1)


@app.command(name="finance-merchants")
def finance_merchants(limit: int = typer.Option(100, "--limit")) -> None:
    """List canonical merchants in the registry."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _get("/api/finance/merchants", params={"limit": limit})
    rows = data.get("merchants", []) if isinstance(data, dict) else []
    if not rows:
        console.print("[dim]No merchants registered yet.[/dim]")
        return
    table = Table(title=f"Merchants ({data.get('count', len(rows))})")
    table.add_column("Slug")
    table.add_column("Canonical name")
    table.add_column("Aliases", justify="right")
    table.add_column("Country")
    table.add_column("Default category")
    table.add_column("Last seen")
    for m in rows:
        table.add_row(
            m.get("merchant_slug", ""),
            m.get("canonical_name", ""),
            str(len(m.get("aliases") or [])),
            m.get("country", "") or "[dim]—[/dim]",
            m.get("default_category", "") or "[dim]—[/dim]",
            m.get("last_seen", "") or "[dim]—[/dim]",
        )
    console.print(table)


@app.command(name="finance-unassigned")
def finance_unassigned(limit: int = typer.Option(30, "--limit")) -> None:
    """List what still needs a merchant, grouped by description.

    Grouped because the DECISION is per description, not per row: on this
    vault 720 merchant-less transactions span only 389 distinct descriptions,
    and 54 of them read "Apple.com iCloud prenumeration".

    It used to list rows one by one on the premise that the description IS the
    merchant name. Measured, that holds for a small minority — most say what
    was BOUGHT ("Makadam 8-16 1 lass"), and the import's own source names no
    seller for them either. The `kind` column is the honest version of that:
    only ``recoverable`` rows have something to look up.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _get("/api/finance/merchant-cleanup", params={"limit": limit})
    if not isinstance(data, dict):
        console.print("[red]Could not read the merchant cleanup view.[/red]")
        raise typer.Exit(1)
    groups = [g for g in (data.get("items") or []) if g.get("needs_merchant")]
    totals = data.get("totals") or {}
    if not groups:
        console.print("[dim]Nothing is waiting on a merchant.[/dim]")
        return

    table = Table(title=f"Waiting on a merchant ({totals.get('needs_merchant', 0)} rows)")
    table.add_column("Rows", justify="right")
    table.add_column("Kind")
    table.add_column("Description (what was bought)")
    table.add_column("Names a merchant you have")
    for g in groups:
        sug = g.get("suggestion") or {}
        table.add_row(
            str(g.get("needs_merchant", 0)),
            g.get("kind", ""),
            (g.get("description") or "")[:58],
            sug.get("merchant_slug", "") or "[dim]—[/dim]",
        )
    console.print(table)

    # Rule 20: the table is groups; these are the row counts behind them, and
    # the excluded pile is NAMED rather than silently dropped.
    console.print(
        f"[dim]{totals.get('recoverable', 0)} rows name a merchant you already "
        f"have; {totals.get('product_only', 0)} describe only what was bought. "
        f"{totals.get('counterparty', 0)} more are income/loans/transfers and "
        f"are not counted — a merchant is the wrong concept there.[/dim]",
    )
    # Rule 20: count against the groups that are WORK. `total` also counts
    # settled and income-only groups, which this table never lists.
    open_groups = int(totals.get("open_groups", len(groups)) or 0)
    if open_groups > len(groups):
        console.print(
            f"[dim]Showing {len(groups)} of {open_groups} groups "
            f"(--limit to see more).[/dim]",
        )
    console.print(
        "[dim]Assign a whole group: finance-assign-merchant <txn> <slug>. "
        "No seller to record: finance-no-merchant <txn> [<txn> ...][/dim]",
    )


@app.command(name="finance-no-merchant")
def finance_no_merchant(
    txn_ids: list[str] = typer.Argument(..., help="Transaction ids"),
    undo: bool = typer.Option(
        False, "--undo", help="Reopen the question instead of settling it",
    ),
) -> None:
    """Record that these transactions have NO merchant to recover.

    The counterpart to ``finance-assign-merchant`` for the long tail: rows
    whose description says only what was bought and whose import source names
    no seller either. They keep their placeholder slug — the merchant really
    is unspecified — but the blank becomes an ANSWER, so cleanup surfaces stop
    counting it. Without this the only way to clear the banner is to invent a
    merchant, which is exactly what must not happen.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _post(
        "/api/finance/transactions/no-merchant",
        {"txn_ids": list(txn_ids), "settled": not undo},
    )
    if not isinstance(data, dict) or not data.get("ok"):
        console.print("[red]Could not record that.[/red]")
        raise typer.Exit(1)
    verb = "reopened" if undo else "settled"
    console.print(
        f"[green]{data.get('updated', 0)} {verb}.[/green]"
        + (
            f" [dim]{data.get('skipped', 0)} skipped (unknown, or they carry a "
            f"real merchant provenance this must not overwrite).[/dim]"
            if data.get("skipped")
            else ""
        ),
    )


@app.command(name="finance-attribute-lines")
def finance_attribute_lines(
    item_ids: list[str] = typer.Argument(..., help="Line-item ids"),
    project: str = typer.Option(
        "", "--project", "-p",
        help="Project slug to attribute these lines to. Omit to record that "
             "they belong to NO project.",
    ),
) -> None:
    """Attribute individual LINE ITEMS to a project.

    The line-level counterpart to the per-receipt sweep, and it reaches rows
    that one structurally cannot: a receipt with two lines on a project and one
    left blank is not an unattributed RECEIPT, so it is skipped, while the
    blank line stays invisible to every project view.

    Omitting ``--project`` records "no project" as an ANSWER rather than an
    absence, so those lines stop being re-proposed.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _post(
        "/api/finance/line-items/assign-project",
        {"item_ids": list(item_ids), "project_slug": project.strip()},
    )
    if not isinstance(data, dict) or not data.get("ok"):
        console.print("[red]Could not attribute those lines.[/red]")
        raise typer.Exit(1)
    moved = int(data.get("assigned", 0)) + int(data.get("cleared", 0))
    where = f"to {data.get('project_slug')}" if project.strip() else "as having no project"
    # Rule 20: report what MOVED, and name every row that did not, rather than
    # echoing the size of the request.
    console.print(f"[green]{moved} line(s) attributed {where}.[/green]")
    tail = []
    if data.get("unchanged"):
        tail.append(f"{data['unchanged']} already there")
    if data.get("missing"):
        tail.append(f"{data['missing']} not found")
    if data.get("corrections"):
        tail.append(f"{data['corrections']} replaced an earlier answer")
    if tail:
        console.print(f"[dim]{' - '.join(tail)}.[/dim]")


@app.command(name="finance-assign-merchant")
def finance_assign_merchant(
    txn_id: str = typer.Argument(..., help="Transaction id"),
    merchant_slug: str = typer.Argument(..., help="Merchant slug to assign"),
    create_as: str = typer.Option(
        "", "--create-as",
        help="Create the merchant with this canonical name if it doesn't exist",
    ),
) -> None:
    """Assign a merchant to ONE transaction.

    Moves only this row — unlike ``finance-merchant-merge``, which moves every
    transaction of one merchant onto another.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    if create_as:
        try:
            _put(f"/api/finance/merchants/{merchant_slug}",
                 {"canonical_name": create_as, "aliases": []})
        except Exception as exc:  # noqa: BLE001 — surface the server's reason
            console.print(f"[red]Could not create merchant:[/red] {exc}")
            raise typer.Exit(1) from exc
    try:
        out = _put(f"/api/finance/transactions/{txn_id}/merchant",
                   {"merchant_slug": merchant_slug})
    except Exception as exc:  # noqa: BLE001
        console.print(f"[red]Assign failed:[/red] {exc}")
        raise typer.Exit(1) from exc
    moved = isinstance(out, dict) and out.get("changed")
    was = out.get("from") if isinstance(out, dict) else ""
    console.print(
        f"[green]Assigned[/green] {txn_id} -> {merchant_slug}"
        + (f" (was {was or 'unspecified'})" if moved else " (already there)"),
    )


@app.command(name="finance-merchant-merge")
def finance_merchant_merge(
    source: str = typer.Argument(..., help="Merchant slug to fold away"),
    target: str = typer.Argument(..., help="Merchant slug to keep"),
    no_alias: bool = typer.Option(
        False,
        "--no-alias",
        help="Do NOT remember SOURCE's name as a spelling of TARGET. Use when "
             "the name was invented rather than misread.",
    ),
) -> None:
    """Fold one merchant into another (de-duplicate).

    Moves every transaction to TARGET, teaches TARGET the SOURCE spelling as
    an alias so the duplicate cannot come back, then removes SOURCE.

    With --no-alias the rows still move but SOURCE's name (and its tax id and
    country) are forgotten — the right call when SOURCE was a hallucinated
    name belonging to a real, different business.

    To move ONE transaction rather than all of them, use
    'finance-txn-merchant' instead.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        data = _post(
            "/api/finance/merchants/merge",
            {"source": source, "target": target, "keep_alias": not no_alias},
        )
    except Exception as exc:  # noqa: BLE001 — surface the server's reason
        console.print(f"[red]Merge failed:[/red] {exc}")
        raise typer.Exit(1) from exc
    retagged = data.get("retagged", {}) if isinstance(data, dict) else {}
    # Rule 20 — report the TRUE count of what moved, from the server.
    console.print(
        f"[green]Merged[/green] {source} -> {target} "
        f"({retagged.get('transactions', 0)} transaction(s) moved, "
        f"{data.get('aliases_moved', 0)} alias(es) carried over)",
    )
    if no_alias:
        console.print(
            f"[dim]'{source}' was not kept as a spelling of {target} — a future "
            f"receipt naming it starts a fresh merchant.[/dim]",
        )


@app.command(name="finance-merchant-rename")
def finance_merchant_rename(
    slug: str = typer.Argument(..., help="Merchant slug to correct"),
    name: str = typer.Option("", "--name", help="New display name"),
    tax_id: str = typer.Option(
        None, "--tax-id", help="New tax/org number; pass '' to clear a wrong one",
    ),
    remove_alias: list[str] = typer.Option(
        None,
        "--remove-alias",
        help="Stop this spelling resolving to the merchant. Repeatable. This "
             "is the only way to undo a name a merge folded in.",
    ),
) -> None:
    """Correct a merchant's name, tax id, or the spellings that resolve to it.

    The slug never changes — it is what links this merchant's transactions and
    budgets together. Renaming re-labels every transaction from this merchant,
    past and future, and stops the OLD name resolving here.
    """
    if not name and tax_id is None and not remove_alias:
        console.print(
            "[red]Nothing to do:[/red] pass --name, --tax-id and/or --remove-alias",
        )
        raise typer.Exit(1)
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    payload: dict = {}
    if name:
        payload["canonical_name"] = name
    if tax_id is not None:
        payload["tax_id"] = tax_id
    if remove_alias:
        # The route REPLACES the alias list, so removal means sending what
        # should survive. Read the current list first — computing it here from
        # the live record keeps the CLI and the UI doing the same thing.
        try:
            current = _get(f"/api/finance/merchants/{slug}")
        except Exception as exc:  # noqa: BLE001 — surface the server's reason
            console.print(f"[red]Could not read {slug}:[/red] {exc}")
            raise typer.Exit(1) from exc
        existing = list(current.get("aliases", [])) if isinstance(current, dict) else []
        doomed = {a.strip().casefold() for a in remove_alias}
        survivors = [a for a in existing if a.strip().casefold() not in doomed]
        missing = doomed - {a.strip().casefold() for a in existing}
        if missing:
            console.print(
                f"[yellow]Not an alias of {slug}:[/yellow] {', '.join(sorted(missing))}",
            )
        payload["aliases"] = survivors
    try:
        data = _put(f"/api/finance/merchants/{slug}/identity", payload)
    except Exception as exc:  # noqa: BLE001 — surface the server's reason
        console.print(f"[red]Could not update {slug}:[/red] {exc}")
        raise typer.Exit(1) from exc
    if not isinstance(data, dict):
        data = {}
    aliases = data.get("aliases", [])
    console.print(
        f"[green]Updated[/green] {slug} -> name='{data.get('canonical_name', '')}' "
        f"tax_id='{data.get('tax_id', '') or '(none)'}' "
        f"aliases={aliases if aliases else '(none)'}",
    )


@app.command(name="finance-txn-merchant")
def finance_txn_merchant(
    txn_id: str = typer.Argument(..., help="Transaction id to re-point"),
    merchant_slug: str = typer.Argument(..., help="Merchant it actually belongs to"),
) -> None:
    """Move ONE transaction to a different merchant.

    For a single misattributed receipt. Every other transaction from the old
    merchant stays where it is — that is the difference from
    'finance-merchant-merge', which moves all of them.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        data = _put(
            f"/api/finance/transactions/{txn_id}/merchant",
            {"merchant_slug": merchant_slug},
        )
    except Exception as exc:  # noqa: BLE001 — surface the server's reason
        console.print(f"[red]Could not move {txn_id}:[/red] {exc}")
        raise typer.Exit(1) from exc
    if not isinstance(data, dict):
        data = {}
    if not data.get("changed", True):
        console.print(
            f"[yellow]No change:[/yellow] {txn_id} was already on {merchant_slug}",
        )
        return
    console.print(
        f"[green]Moved[/green] {txn_id}: "
        f"{data.get('from') or '(unresolved)'} -> {data.get('to', merchant_slug)}",
    )


@app.command(name="finance-merchant-delete")
def finance_merchant_delete(
    slug: str = typer.Argument(..., help="Merchant slug to delete"),
) -> None:
    """Delete a merchant that nothing references.

    Refuses when transactions or budgets still point at it — merge instead,
    which moves the rows. Deleting a referenced merchant would orphan them.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        _delete(f"/api/finance/merchants/{slug}")
    except Exception as exc:  # noqa: BLE001 — the 409 body explains why
        console.print(f"[red]Delete failed:[/red] {exc}")
        console.print(
            "[dim]If it still has transactions, use "
            "'finance-merchant-merge <slug> <keep>' instead.[/dim]",
        )
        raise typer.Exit(1) from exc
    console.print(f"[green]Deleted[/green] merchant {slug}")


@app.command(name="finance-learning")
def finance_learning() -> None:
    """Show what receipt-extraction has learned (trust + counts)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _get("/api/finance/learning/summary")
    if not isinstance(data, dict):
        console.print("[red]Could not read learning summary.[/red]")
        raise typer.Exit(1)
    trust = data.get("trust") or None
    console.print("\n[bold]Receipt-extraction learning[/bold]")
    if trust:
        pct = round(float(trust.get("effective_score") or trust.get("score") or 0) * 100)
        console.print(
            f"  Trust: [bold]{trust.get('level', '?')}[/bold] "
            f"({pct}% , evidence {round(float(trust.get('evidence') or 0))})",
        )
    else:
        console.print("  Trust: [dim](no data yet)[/dim]")
    console.print(f"  Corrections recorded: [bold]{data.get('corrections_total', 0)}[/bold]")
    console.print(f"  Lessons applied: [bold]{data.get('exemplars_approved_total', 0)}[/bold]")
    console.print(f"  Awaiting review: [bold]{data.get('proposals_pending_total', 0)}[/bold]")
    console.print(f"  Merchants taught: [bold]{data.get('merchants_with_learning_total', 0)}[/bold]")
    console.print(
        "\n[dim]Patterns:[/dim] [bold]agntspace finance-learning-patterns[/bold]   "
        "[dim]Lessons:[/dim] [bold]agntspace finance-exemplars[/bold]",
    )


@app.command(name="finance-learning-patterns")
def finance_learning_patterns(limit: int = typer.Option(20, "--limit")) -> None:
    """List the top recurring correction patterns."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _get("/api/finance/learning/patterns", params={"limit": limit})
    rows = data.get("items", []) if isinstance(data, dict) else []
    total = data.get("total", len(rows)) if isinstance(data, dict) else len(rows)
    if not rows:
        console.print("[dim]No correction patterns yet.[/dim]")
        return
    shown = f" (showing {len(rows)} of {total})" if total > len(rows) else f" ({total})"
    table = Table(title=f"Top correction patterns{shown}")
    table.add_column("Count", justify="right")
    table.add_column("Kind")
    table.add_column("Pattern")
    for r in rows:
        table.add_row(
            f"{r.get('count', 0)}x",
            r.get("kind", ""),
            r.get("label", ""),
        )
    console.print(table)


@app.command(name="finance-exemplars")
def finance_exemplars(
    merchant: str = typer.Option("", "--merchant", help="Filter by misread merchant slug"),
    limit: int = typer.Option(50, "--limit"),
) -> None:
    """List approved buyer-vs-seller lessons applied to future receipts."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    params: dict = {"limit": limit}
    if merchant:
        params["merchant_slug"] = merchant
    data = _get("/api/finance/learning/exemplars", params=params)
    rows = data.get("items", []) if isinstance(data, dict) else []
    total = data.get("total", len(rows)) if isinstance(data, dict) else len(rows)
    if not rows:
        console.print("[dim]No lessons learned yet.[/dim]")
        return
    shown = f" (showing {len(rows)} of {total})" if total > len(rows) else f" ({total})"
    table = Table(title=f"Applied lessons{shown}")
    table.add_column("ID")
    table.add_column("Misread name")
    table.add_column("Evidence", justify="right")
    table.add_column("Lesson")
    for r in rows:
        lesson = r.get("lesson", "")
        table.add_row(
            r.get("exemplar_id", "")[:12],
            r.get("wrong_name", ""),
            str(r.get("evidence_count", 0)),
            lesson[:80] + ("..." if len(lesson) > 80 else ""),
        )
    console.print(table)
    console.print(
        "\n[dim]Stop applying one with[/dim] "
        "[bold]agntspace finance-exemplar-prune <id>[/bold]",
    )


@app.command(name="finance-exemplar-prune")
def finance_exemplar_prune(
    exemplar_id: str = typer.Argument(..., help="Exemplar ID to stop applying"),
) -> None:
    """Remove a learned lesson so it is no longer injected (reversible)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _delete(f"/api/finance/learning/exemplars/{exemplar_id}")
    if isinstance(data, dict) and data.get("pruned"):
        console.print(f"[green]Removed:[/green] {exemplar_id} (merchant [bold]{data.get('key_slug')}[/bold])")
    else:
        console.print(f"[red]Could not remove:[/red] {data}")
        raise typer.Exit(1)


@app.command(name="finance-categories")
def finance_categories() -> None:
    """List the expense-category taxonomy with true ledger usage counts."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _get("/api/finance/categories", params={"include_usage": "true"})
    if not isinstance(data, dict):
        console.print("[red]Could not read categories.[/red]")
        raise typer.Exit(1)
    cats = data.get("categories", [])
    usage = data.get("usage", {}) or {}
    if data.get("fallback"):
        console.print("[yellow]Taxonomy YAML unreadable - showing built-in fallback (editing disabled).[/yellow]")
    table = Table(title=f"Finance categories ({len(cats)})")
    table.add_column("Slug")
    table.add_column("Description", max_width=60)
    table.add_column("Line items", justify="right")
    table.add_column("Merchants", justify="right")
    table.add_column("Budgets", justify="right")
    for c in cats:
        u = usage.get(c.get("slug", ""), {})
        table.add_row(
            _console_safe(c.get("slug", "")),
            _console_safe(c.get("description", "")) or "[dim]—[/dim]",
            str(u.get("line_items", 0)),
            str(u.get("merchants", 0)),
            str(u.get("budgets", 0)),
        )
    console.print(table)
    orphans = data.get("orphans", [])
    if orphans:
        console.print(
            f"[yellow]{len(orphans)} slug(s) in the ledger have no taxonomy entry:[/yellow] "
            + _console_safe(", ".join(orphans)),
        )
    skip = data.get("dont_autoclassify", [])
    if skip:
        console.print(f"[dim]Don't autoclassify:[/dim] {_console_safe(', '.join(skip))}")


def _suggest_category_description(
    slug: str, *, hint: str = "", merchants: list[str] | None = None,
) -> dict:
    """Ask the server to draft a description. Prints the reason and exits on
    failure instead of surfacing an httpx traceback - the route's detail
    already names what to do about it (Rule 26)."""
    import httpx
    try:
        data = _post("/api/finance/categories/suggest-description", {
            "slug": slug, "hint": hint, "typical_merchants": list(merchants or []),
        }, timeout=90)
    except httpx.HTTPStatusError as exc:
        detail = ""
        try:
            detail = exc.response.json().get("detail", "")
        except Exception:
            detail = exc.response.text
        console.print(f"[red]Could not draft a description:[/red] {_console_safe(str(detail))}")
        raise typer.Exit(1) from exc
    if not isinstance(data, dict) or not data.get("description"):
        console.print("[red]The draft came back empty.[/red]")
        raise typer.Exit(1)
    return data


@app.command(name="finance-category-suggest")
def finance_category_suggest(
    slug: str = typer.Argument(..., help="Kebab-case slug to describe, e.g. pet-care"),
    hint: str = typer.Option("", "--hint", help="Free-text note about what belongs here"),
    merchant: list[str] = typer.Option([], "--merchant", "-m", help="Merchants you already know belong here (repeatable)"),
) -> None:
    """Draft a category description with the agent (prints it, saves nothing).

    Grounded in your existing taxonomy, so it comes back in the language and
    style your other descriptions are written in. Pipe it into
    finance-category-add, or use `finance-category-add --suggest` to do both
    in one step.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _suggest_category_description(slug, hint=hint, merchants=list(merchant))
    console.print(f"[bold]{_console_safe(data.get('slug', slug))}[/bold]")
    console.print(_console_safe(data["description"]))
    merchants = data.get("typical_merchants") or []
    if merchants:
        console.print(f"[dim]Typical merchants:[/dim] {_console_safe(', '.join(merchants))}")
    grounded = data.get("grounded_in", 0)
    console.print(
        f"[dim]Drafted by {_console_safe(data.get('model', 'the model'))} from "
        f"{grounded} of your existing description(s). Read it before saving.[/dim]",
    )


@app.command(name="finance-categories-draft-missing")
def finance_categories_draft_missing(
    apply: bool = typer.Option(False, "--apply", help="Save the drafts (default: print only)"),
    limit: int = typer.Option(0, "--limit", help="Draft at most N categories (0 = all)"),
) -> None:
    """Draft a real description for every category that still has a stand-in.

    A category adopted from an orphaned ledger slug is created with generated
    text that asks to be refined. The classifier reads the description on
    every receipt line, so each stand-in is active noise until someone
    replaces it.

    Prints the drafts and changes NOTHING unless --apply is passed - these
    are your definitions and one model call is not a good enough reason to
    rewrite them unseen.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _get("/api/finance/categories")
    if not isinstance(data, dict):
        console.print("[red]Could not read categories.[/red]")
        raise typer.Exit(1)
    if data.get("fallback"):
        console.print("[yellow]Taxonomy YAML unreadable - refusing to draft against a fallback list.[/yellow]")
        raise typer.Exit(1)
    todo = [c for c in data.get("categories", []) if c.get("placeholder_description")]
    if not todo:
        console.print("[green]Every category already has a real description.[/green]")
        return
    if limit > 0:
        todo = todo[:limit]
    console.print(
        f"[bold]{len(todo)}[/bold] categor{'y' if len(todo)==1 else 'ies'} still carry a stand-in"
        + ("" if apply else " [dim](printing only - pass --apply to save)[/dim]"),
    )
    saved = failed = 0
    for cat in todo:
        slug = cat.get("slug", "")
        try:
            drafted = _suggest_category_description(
                slug, merchants=cat.get("typical_merchants") or [],
            )
        except typer.Exit:
            failed += 1
            continue
        console.print(f"\n[bold]{_console_safe(slug)}[/bold]")
        console.print(_console_safe(drafted["description"]))
        if not apply:
            continue
        body: dict = {"description": drafted["description"]}
        if drafted.get("typical_merchants") and not cat.get("typical_merchants"):
            body["typical_merchants"] = drafted["typical_merchants"]
        out = _put(f"/api/finance/categories/{slug}", body)
        if isinstance(out, dict) and out.get("ok"):
            saved += 1
            console.print("[green]saved[/green]")
        else:
            failed += 1
            console.print(f"[red]could not save:[/red] {out}")
    console.print()
    if apply:
        console.print(f"[green]Saved {saved}[/green]" + (f", [red]{failed} failed[/red]" if failed else ""))
    else:
        console.print("[dim]Nothing was saved. Re-run with --apply to keep these.[/dim]")


@app.command(name="finance-category-add")
def finance_category_add(
    slug: str = typer.Argument(..., help="Kebab-case slug, e.g. pet-care"),
    description: str = typer.Option("", "--description", "-d", help="What belongs here (the classifier reads this)"),
    suggest: bool = typer.Option(False, "--suggest", "-s", help="Draft the description with the agent when none is given"),
    merchant: list[str] = typer.Option([], "--merchant", "-m", help="Typical merchant (repeatable)"),
) -> None:
    """Add a category to the taxonomy (live immediately, no restart)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    merchants = list(merchant)
    if not description.strip():
        if not suggest:
            console.print(
                "[yellow]A category needs a description - the classifier reads it on "
                "every receipt line.[/yellow] Pass --description, or --suggest to have "
                "the agent draft one.",
            )
            raise typer.Exit(1)
        drafted = _suggest_category_description(slug, merchants=merchants)
        description = drafted["description"]
        if not merchants:
            merchants = drafted.get("typical_merchants") or []
        console.print(f"[dim]Drafted:[/dim] {_console_safe(description)}")
        if merchants:
            console.print(f"[dim]Merchants:[/dim] {_console_safe(', '.join(merchants))}")
    data = _post("/api/finance/categories", {
        "slug": slug, "description": description, "typical_merchants": merchants,
    })
    if isinstance(data, dict) and data.get("ok"):
        console.print(f"[green]Added:[/green] {data.get('slug')}")
    else:
        console.print(f"[red]Could not add:[/red] {data}")
        raise typer.Exit(1)


@app.command(name="finance-category-edit")
def finance_category_edit(
    slug: str = typer.Argument(..., help="Category slug to edit"),
    description: str = typer.Option(None, "--description", "-d", help="New description"),
    merchant: list[str] = typer.Option(None, "--merchant", "-m", help="Replace typical merchants (repeatable)"),
    new_slug: str = typer.Option(None, "--new-slug", help="Rename - retags ledger line items, merchant defaults and budgets"),
) -> None:
    """Edit a category's description/merchants, or rename its slug."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    body: dict = {}
    if description is not None:
        body["description"] = description
    if merchant:
        body["typical_merchants"] = list(merchant)
    if new_slug is not None:
        body["new_slug"] = new_slug
    if not body:
        console.print("[yellow]Nothing to change - pass --description, --merchant and/or --new-slug.[/yellow]")
        raise typer.Exit(1)
    data = _put(f"/api/finance/categories/{slug}", body)
    if isinstance(data, dict) and data.get("ok"):
        retagged = data.get("retagged")
        if retagged:
            console.print(
                f"[green]Renamed:[/green] {slug} -> {data.get('slug')} "
                f"({retagged.get('line_items', 0)} line items, "
                f"{retagged.get('merchants', 0)} merchant defaults, "
                f"{retagged.get('budgets', 0)} budgets retagged)",
            )
        else:
            console.print(f"[green]Updated:[/green] {data.get('slug')}")
    else:
        console.print(f"[red]Could not update:[/red] {data}")
        raise typer.Exit(1)


@app.command(name="finance-category-merge")
def finance_category_merge(
    target: str = typer.Argument(..., help="The surviving category slug"),
    source: list[str] = typer.Option(..., "--from", "-f", help="Category to fold in (repeatable)"),
) -> None:
    """Fold one or more categories into another (de-duplicate the taxonomy).

    Retags every ledger reference, keeps the sources' typical merchants, and
    follows into the knowledge graph. The sources stop existing.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _post("/api/finance/categories/merge", {
        "sources": list(source), "target": target,
    })
    if not (isinstance(data, dict) and data.get("ok")):
        console.print(f"[red]Could not merge:[/red] {data}")
        raise typer.Exit(1)
    r = data.get("retagged", {})
    console.print(
        f"[green]Merged[/green] {_console_safe(', '.join(data.get('sources', [])))} "
        f"-> [bold]{_console_safe(data.get('target', ''))}[/bold]",
    )
    console.print(
        f"  {r.get('line_items', 0)} line items, {r.get('merchants', 0)} merchant "
        f"defaults, {r.get('budgets', 0)} budgets retagged",
    )
    added = data.get("merchants_added") or []
    if added:
        console.print(f"  [dim]merchant hints kept:[/dim] {_console_safe(', '.join(added))}")
    budgets = data.get("budgets") or {}
    for c in budgets.get("collapsed") or []:
        console.print(
            f"  [yellow]budgets combined[/yellow] for {c['period']}: "
            f"{c['merged_rows']} caps -> {c['amount']} {c['currency']}",
        )
    for c in budgets.get("conflicts") or []:
        console.print(
            f"  [yellow]budget conflict[/yellow] for {c['period']}: "
            f"{c['count']} caps in {', '.join(c['currencies'])} - left as-is, review them",
        )
    console.print(
        "[dim]Check the survivor's description still describes what is now in it "
        "(finance-category-suggest " + target + ").[/dim]",
    )


@app.command(name="finance-category-delete")
def finance_category_delete(
    slug: str = typer.Argument(..., help="Category slug to delete"),
    reassign_to: str = typer.Option("other", "--reassign-to", help="Category that receives this one's ledger usage"),
) -> None:
    """Delete a category, moving its ledger usage to --reassign-to (default: other)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _delete(f"/api/finance/categories/{slug}?reassign_to={reassign_to}")
    if isinstance(data, dict) and data.get("ok"):
        retagged = data.get("retagged", {})
        console.print(
            f"[green]Deleted:[/green] {slug} "
            f"({retagged.get('line_items', 0)} line items moved to [bold]{reassign_to}[/bold])",
        )
    else:
        console.print(f"[red]Could not delete:[/red] {data}")
        raise typer.Exit(1)


@app.command()
def channels() -> None:
    """List messaging channels and connection status."""
    base = _get_base_url()
    if not _check_server(base):
        return
    data = _get("/api/channels")
    ch_list = data if isinstance(data, list) else data.get("channels", [])
    if not ch_list:
        console.print("[dim]No channels configured.[/dim]")
        return
    table = Table(title="Channels")
    table.add_column("Channel")
    table.add_column("Status")
    for ch in ch_list:
        name = ch.get("name", "?")
        connected = ch.get("connected", False)
        status_str = "[green]Connected[/green]" if connected else "[dim]Disconnected[/dim]"
        table.add_row(name, status_str)
    console.print(table)


@app.command()
def doctor() -> None:
    """Run a comprehensive health audit of the AgntSpace installation.

    Checks config, credentials, LLM connectivity, skills, agents, contract,
    channels, work queue, database, and vault integrity. Works both with
    a running server (via REST API) and offline (direct file checks).
    """
    from rich.panel import Panel

    base_url = _get_base_url()
    server_up = False
    try:
        import httpx
        httpx.get(f"{base_url}/api/health", timeout=3)
        server_up = True
    except Exception:
        pass

    console.print(Panel("[bold]AgntSpace Doctor[/bold]", subtitle="Health Audit"))
    checks: list[tuple[str, str, str]] = []  # (name, status, detail)

    def ok(name: str, detail: str = "") -> None:
        checks.append((name, "[green]OK[/green]", detail))

    def warn(name: str, detail: str) -> None:
        checks.append((name, "[yellow]WARN[/yellow]", detail))

    def fail(name: str, detail: str) -> None:
        checks.append((name, "[red]FAIL[/red]", detail))

    # ── 1. Config ──
    from agntspace.infra.config import get_settings
    try:
        settings = get_settings()
        config_path = Path(settings.app_dir) / "config.toml"
        if config_path.exists():
            ok("Config", str(config_path))
        else:
            warn("Config", f"config.toml not found at {config_path}")
    except Exception as exc:
        fail("Config", str(exc))
        settings = None

    # ── 2. Vault ──
    vault_dir = None
    if settings:
        vault_dir = Path(settings.root_dir) if getattr(settings, "root_dir", None) else None
    if vault_dir and vault_dir.is_dir():
        ok("Vault root", str(vault_dir))
        # Check identity files
        identity_dir = vault_dir / "agntspace" / "system" / "identity"
        for fname in ("SOUL.md", "CONTRACT.md", "USER.md"):
            fpath = identity_dir / fname
            if fpath.exists():
                size = fpath.stat().st_size
                if size > 200:
                    ok(f"  {fname}", f"{size} bytes")
                else:
                    warn(f"  {fname}", f"only {size} bytes — likely placeholder")
            else:
                fail(f"  {fname}", "missing")
    elif vault_dir:
        fail("Vault root", f"{vault_dir} does not exist")
    else:
        warn("Vault root", "not configured (setup mode)")

    # ── 3. Database ──
    if settings:
        # Per-vault DB (canonical, since 2026-04-13). The legacy shared
        # location at app_dir is checked as a one-time migration source,
        # not the source of truth.
        db_path = settings.db_path
        if db_path.exists():
            size_mb = db_path.stat().st_size / (1024 * 1024)
            ok("Database", f"{db_path.name} at {db_path.parent} ({size_mb:.1f} MB)")
        else:
            # Surface the legacy fallback if it's still present so the
            # user sees the migration is pending.
            shared = settings.shared_db_path
            if shared.exists():
                warn(
                    "Database",
                    f"per-vault DB missing — legacy shared DB still at {shared} "
                    "(will migrate on next server boot)",
                )
            else:
                warn("Database", "agntspace.db not found in vault (will be created on first boot)")

    # ── 4. Credentials ──
    if settings:
        cred_path = Path(settings.app_dir) / "credentials.json"
        if cred_path.exists():
            try:
                cred_data = json.loads(cred_path.read_text(encoding="utf-8"))
                key_count = len(cred_data) if isinstance(cred_data, dict) else 0
                ok("Credentials", f"{key_count} stored key(s)")
            except Exception:
                warn("Credentials", "file exists but unreadable")
        else:
            warn("Credentials", "no credentials.json — LLM keys may be missing")

    # ── Server-dependent checks (REST API) ──
    if server_up:
        console.print(f"\n[dim]Server running at {base_url}[/dim]\n")

        # ── 5. LLM Health ──
        try:
            llm = _get("/api/llm/status")
            if isinstance(llm, dict):
                healthy = llm.get("healthy", False)
                model = llm.get("model", "?")
                if healthy:
                    ok("LLM", f"{model} — healthy")
                else:
                    error = llm.get("last_error", "unknown")
                    fail("LLM", f"{model} — {error}")
        except Exception:
            warn("LLM", "could not check (endpoint unavailable)")

        # ── 6. Skills ──
        try:
            skills = _get("/api/skills")
            if isinstance(skills, list):
                total = len(skills)
                quarantined = [s for s in skills if s.get("status") == "quarantined"]
                if quarantined:
                    warn("Skills", f"{total} loaded, {len(quarantined)} quarantined: {', '.join(s.get('name', '?') for s in quarantined)}")
                else:
                    ok("Skills", f"{total} loaded")
        except Exception:
            warn("Skills", "could not check")

        # ── 7. Agents ──
        try:
            agents = _get("/api/orchestrator/agents")
            if isinstance(agents, list):
                total = len(agents)
                with_issues = [a for a in agents if a.get("known_issues")]
                if with_issues:
                    issue_count = sum(len(a["known_issues"]) for a in with_issues)
                    warn("Agents", f"{total} loaded, {issue_count} known issue(s) across {len(with_issues)} agent(s)")
                else:
                    ok("Agents", f"{total} loaded, no issues")
        except Exception:
            warn("Agents", "could not check")

        # ── 8. Contract ──
        try:
            contract = _get("/api/contract")
            if isinstance(contract, dict):
                actions = contract.get("actions", {})
                blocked = [k for k, v in actions.items() if v == "block"]
                ok("Contract", f"{len(actions)} actions ({len(blocked)} blocked)")
        except Exception:
            warn("Contract", "could not read")

        # ── 9. Channels ──
        try:
            channels = _get("/api/channels")
            ch_list = channels if isinstance(channels, list) else channels.get("channels", []) if isinstance(channels, dict) else []
            connected = [c for c in ch_list if c.get("connected")]
            if ch_list:
                ok("Channels", f"{len(connected)}/{len(ch_list)} connected")
            else:
                ok("Channels", "none configured")
        except Exception:
            warn("Channels", "could not check")

        # ── 10. Work Queue ──
        try:
            wq = _get("/api/work-queue")
            if isinstance(wq, dict):
                pending = wq.get("pending", 0)
                dead = wq.get("dead_letter", 0)
                if dead:
                    warn("Work Queue", f"{pending} pending, {dead} dead-letter")
                elif pending:
                    ok("Work Queue", f"{pending} pending, draining")
                else:
                    ok("Work Queue", "empty — all caught up")
        except Exception:
            warn("Work Queue", "could not check")

        # ── 11. Knowledge Bases ──
        try:
            kbs = _get("/api/kb")
            if isinstance(kbs, list):
                total_articles = sum(k.get("articles", 0) for k in kbs)
                total_sources = sum(k.get("sources", 0) for k in kbs)
                ok("Knowledge", f"{len(kbs)} KB(s), {total_articles} articles, {total_sources} sources")
        except Exception:
            warn("Knowledge", "could not check")

        # ── 12. Memory Graph ──
        try:
            graph = _get("/api/graph/stats")
            if isinstance(graph, dict):
                nodes = graph.get("total_nodes", 0)
                edges = graph.get("total_edges", 0)
                ok("Graph", f"{nodes} nodes, {edges} edges")
        except Exception:
            warn("Graph", "could not check")

    else:
        console.print("\n[dim]Server not running — skipping API checks[/dim]\n")
        warn("Server", f"not reachable at {base_url}")

    # ── Print results ──
    console.print()
    table = Table(title="Health Report", show_header=True)
    table.add_column("Check", style="bold", min_width=15)
    table.add_column("Status", min_width=8)
    table.add_column("Details")

    for name, status, detail in checks:
        table.add_row(name, status, detail)

    console.print(table)

    # Summary
    ok_count = sum(1 for _, s, _ in checks if "green" in s)
    warn_count = sum(1 for _, s, _ in checks if "yellow" in s)
    fail_count = sum(1 for _, s, _ in checks if "red" in s)
    total = len(checks)

    if fail_count:
        console.print(f"\n[red bold]{fail_count} FAILED[/red bold], {warn_count} warnings, {ok_count}/{total} healthy")
    elif warn_count:
        console.print(f"\n[yellow]{warn_count} warning(s)[/yellow], {ok_count}/{total} healthy")
    else:
        console.print(f"\n[green bold]All {total} checks passed![/green bold]")



@app.command(name="investor-import")
def investor_import(
    path: str = typer.Argument(..., help="Broker CSV to read"),
    account: str = typer.Option(..., "--account", "-a", help="Account id to import into"),
    commit: bool = typer.Option(
        False, "--commit", help="Actually write. Without this it is a dry run.",
    ),
) -> None:
    """Import trades from a broker CSV. DRY RUN unless --commit is passed.

    The default is deliberately the harmless one. An import that writes on the
    first invocation gives you no chance to notice that a third of the file was
    refused, or that every date was read the wrong way round.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    source = Path(path)
    if not source.exists():
        console.print(f"[red]No such file: {path}[/red]")
        raise typer.Exit(1)
    content = source.read_text(encoding="utf-8-sig", errors="replace")

    body = {"account_id": account, "content": content, "source": source.name}
    endpoint = "/api/investor/import/commit" if commit else "/api/investor/import/preview"
    data = _post(endpoint, body)
    if not isinstance(data, dict):
        console.print("[red]Unexpected response from the server.[/red]")
        raise typer.Exit(1)

    preview = data.get("preview") if commit else data
    preview = preview if isinstance(preview, dict) else {}
    if preview.get("fatal"):
        console.print(f"[red]{preview['fatal']}[/red]")
        raise typer.Exit(1)

    total = int(preview.get("total_rows", 0))
    refused = [r for r in (preview.get("rows") or []) if not r.get("ok")]

    if refused:
        table = Table(title=f"Rows that will NOT be imported ({len(refused)} of {total})")
        table.add_column("Line", style="cyan", no_wrap=True)
        table.add_column("Reason")
        table.add_column("Detail")
        for row in refused[:40]:
            table.add_row(str(row.get("line")), str(row.get("reason")),
                          str(row.get("detail"))[:90])
        console.print(table)
        # Rule 20: a truncated list says so rather than reading as the whole set.
        if len(refused) > 40:
            console.print(f"[dim]{len(refused) - 40} more refused rows not shown.[/dim]")

    if commit:
        console.print(
            f"[green]Imported {data.get('written', 0)} of {total} rows.[/green] "
            f"{data.get('refused', 0)} refused, "
            f"{data.get('skipped_duplicate', 0)} already in the ledger."
        )
        for failure in data.get("failed") or []:
            console.print(f"  [red]line {failure.get('line')}: {failure.get('error')}[/red]")
    else:
        console.print(
            f"[bold]Dry run.[/bold] {preview.get('importable', 0)} of {total} rows "
            f"would be imported; {preview.get('refused', 0)} refused, "
            f"{preview.get('already_imported', 0)} already in the ledger."
        )
        console.print("[dim]Nothing was written. Re-run with --commit to import.[/dim]")


@app.command(name="investor-tax-report")
def investor_tax_report(
    year: str = typer.Option("", "--year", "-y", help="Tax year, e.g. 2026"),
    since: str = typer.Option("", "--since", help="Start date (with --until)"),
    until: str = typer.Option("", "--until", help="End date (with --since)"),
    account: str = typer.Option("", "--account", "-a", help="Limit to one account"),
    out: str = typer.Option("", "--out", "-o", help="Write CSV here instead of printing"),
) -> None:
    """Realised disposals for a tax year — what you hand an accountant.

    Reports what the ledger recorded. Disposals whose cost basis this book does
    not know are listed with an EMPTY cost and excluded from the totals: they
    are not zero-cost disposals, and reporting them as such would declare the
    whole proceeds as gain.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    params = {"year": year, "since": since, "until": until, "account_id": account}
    params = {k: v for k, v in params.items() if v}

    if out:
        text = _get("/api/investor/tax-report", {**params, "fmt": "csv"})
        Path(out).write_text(
            text if isinstance(text, str) else str(text), encoding="utf-8",
        )
        console.print(f"[green]Written to {out}[/green]")
        return

    data = _get("/api/investor/tax-report", params)
    if not isinstance(data, dict):
        console.print("[red]Unexpected response.[/red]")
        raise typer.Exit(1)
    rows = data.get("rows") or []
    if not rows:
        console.print("[dim]No disposals in that period.[/dim]")
        return

    table = Table(title=f"Realised disposals {data.get('year', '')}")
    for col in ("Closed", "Instrument", "Qty", "Proceeds", "Cost", "Gain", "Held"):
        table.add_column(col)
    for r in rows:
        days = r.get("days_held")
        table.add_row(
            str(r.get("close_date", "")), str(r.get("instrument", "")),
            str(r.get("quantity", "")), str(r.get("proceeds", "")),
            # An unknown cost prints as a dash, never as 0 — the CLI has the
            # same obligation as the CSV not to invent a basis.
            str(r.get("cost")) if r.get("cost") is not None else "[dim]unknown[/dim]",
            str(r.get("gain")) if r.get("gain") is not None else "[dim]-[/dim]",
            f"{days}d" if days is not None else "[dim]-[/dim]",
        )
    console.print(table)
    for ccy, vals in (data.get("totals_by_currency") or {}).items():
        console.print(
            f"  [bold]{ccy}[/bold]: proceeds {vals.get('proceeds')}, "
            f"cost {vals.get('cost')}, gain {vals.get('gain')}"
        )
    if data.get("unknown_basis"):
        console.print(
            f"[yellow]{data['unknown_basis']} disposal(s) have no known cost "
            f"basis and are EXCLUDED from those totals.[/yellow]"
        )
    console.print(f"[dim]{data.get('note', '')}[/dim]")



# ── Proposals (Rule 8 CLI parity for the Rule 21 inbox) ──────────────
#
# ONE command set for EVERY proposal kind, and that is a design decision
# rather than a convenience: the action URLs and the button wording come from
# the server row (`approve_url` / `reject_url` / `semantics`), never from a
# per-kind table here. A second copy of "what does approving this do" is
# exactly what drifted three ways in the UI before it was deleted, and a CLI
# that hard-coded kinds would be stale the day a 22nd detector ships.

proposals_app = typer.Typer(help="Review the capability-gap inbox (all kinds).")
app.add_typer(proposals_app, name="proposals")


def _fetch_proposal_rows() -> list[dict]:
    data = _get("/api/proposals")
    if isinstance(data, dict):
        return list(data.get("items") or data.get("proposals") or [])
    return list(data or [])


def _resolve_proposal(rows: list[dict], ident: str) -> dict | None:
    """Exact id, else a UNIQUE prefix match.

    An ambiguous prefix returns None rather than picking the first hit: these
    commands mutate, and guessing which of two proposals the user meant is the
    one behaviour that must never be convenient.
    """
    for row in rows:
        if str(row.get("id")) == ident:
            return row
    hits = [r for r in rows if str(r.get("id", "")).startswith(ident)]
    if len(hits) == 1:
        return hits[0]
    if len(hits) > 1:
        console.print(
            f"[yellow]'{ident}' matches {len(hits)} proposals - "
            f"use the full id:[/yellow]"
        )
        for r in hits:
            console.print(f"  {r.get('id')}  {str(r.get('title', ''))[:60]}")
    return None


def _proposal_semantics(row: dict, verb: str) -> tuple[str, str]:
    """(label, effect) for approve/reject, from the SERVER's semantics.

    Falls back to the bare verb rather than inventing a description. For
    acknowledge-only kinds the server's label is literally "Acknowledge", and
    printing "Approved!" there would overstate what the route did (Rule 16).
    """
    sem = (row.get("semantics") or {}).get(verb) or {}
    return str(sem.get("verb") or verb.title()), str(sem.get("effect") or "")


@proposals_app.command("list")
def proposals_list(
    kind: str = typer.Option("", "--kind", "-k", help="Filter by kind, e.g. market_data_gap"),
    limit: int = typer.Option(20, "--limit", "-n", help="Rows to print"),
) -> None:
    """List everything awaiting your review."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    rows = _fetch_proposal_rows()
    if kind:
        rows = [r for r in rows if str(r.get("kind")) == kind]
    total = len(rows)
    if not total:
        console.print(
            "[dim]Nothing awaiting review.[/dim]" if not kind
            else f"[dim]Nothing awaiting review for kind '{kind}'.[/dim]"
        )
        return

    shown = rows[:limit]
    # Rule 20: the heading states the TRUE total, never the printed count.
    suffix = f" (showing {len(shown)} of {total})" if len(shown) < total else ""
    table = Table(title=f"Proposals awaiting review{suffix}")
    table.add_column("ID", style="cyan", no_wrap=True)
    table.add_column("Kind")
    table.add_column("Title")
    for row in shown:
        table.add_row(
            str(row.get("id", ""))[:34],
            str(row.get("kind", "")),
            str(row.get("title", ""))[:72],
        )
    console.print(table)
    if len(shown) < total:
        console.print(
            f"[dim]{total - len(shown)} more - raise --limit to see them.[/dim]"
        )


@proposals_app.command("show")
def proposals_show(
    proposal_id: str = typer.Argument(..., help="Id or unique prefix"),
) -> None:
    """Full detail for one proposal, including what each button really does."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    row = _resolve_proposal(_fetch_proposal_rows(), proposal_id)
    if row is None:
        console.print(f"[red]No proposal matching '{proposal_id}'.[/red]")
        raise typer.Exit(1)

    console.print(f"\n[bold]{row.get('title', '')}[/bold]")
    console.print(
        f"[dim]{row.get('id')} - {row.get('kind')} - "
        f"{row.get('created_at', '')}[/dim]\n"
    )
    if row.get("description"):
        console.print(str(row["description"]))
    if row.get("rationale"):
        console.print(f"\n[dim]{row['rationale']}[/dim]")

    # `alternate` sits between the two it modifies, and prints only for the
    # kinds that have one - the empty-effect guard is what keeps it invisible
    # everywhere else.
    for verb in ("approve", "alternate", "reject"):
        label, effect = _proposal_semantics(row, verb)
        if effect:
            console.print(f"\n[bold]{label}[/bold]: {effect}")

    remedies = (row.get("semantics") or {}).get("remedies") or []
    if remedies:
        console.print("\n[bold]What can be done[/bold]")
        for r in remedies:
            who = {"manual": "you", "code": "development work",
                   "auto": "the system"}.get(str(r.get("kind")), str(r.get("kind")))
            console.print(f"  - ({who}) {r.get('label', '')}")
            # Where the step is done. An in-app address is printed against
            # the server's own base URL so it can be opened from here.
            href = str(r.get("href") or "")
            if href:
                target = href if href.startswith("https://") else f"{_get_base_url()}{href}"
                console.print(f"      {r.get('href_label') or 'Open'}: {target}", markup=False, highlight=False)


def _act_on_proposal(proposal_id: str, verb: str, yes: bool) -> None:
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    rows = _fetch_proposal_rows()
    row = _resolve_proposal(rows, proposal_id)
    if row is None:
        console.print(f"[red]No proposal matching '{proposal_id}'.[/red]")
        raise typer.Exit(1)

    url = str(row.get(f"{verb}_url") or "")
    label, effect = _proposal_semantics(row, verb)
    if not url:
        # `alternate` is optional by design - most kinds encode no guess for
        # the user to reverse - so say THAT rather than implying the proposal
        # is reviewed elsewhere, which is what the generic wording means.
        console.print(
            f"[yellow]'{row.get('kind', '')}' proposals have no alternate "
            f"action - approve or reject is the whole choice.[/yellow]"
            if verb == "alternate" else
            f"[yellow]This proposal has no {verb} action - "
            f"it is reviewed somewhere else.[/yellow]"
        )
        raise typer.Exit(1)

    console.print(f"[bold]{row.get('title', '')}[/bold]")
    if effect:
        console.print(f"[dim]{label}: {effect}[/dim]")
    # Confirm by default: several kinds mutate real state on approve, and the
    # effect above is the thing the user needs to have read before saying yes.
    if not yes and not typer.confirm(f"{label}?", default=False):
        console.print("[dim]Nothing done.[/dim]")
        return

    # A route that needs a body declares it on the row (`approve_body` /
    # `reject_body`). Posting `{}` is a 422 for those kinds — skill upgrades
    # require `{path}` — and the CLI used to drop the body every time.
    body_key = {"approve": "approve_body", "reject": "reject_body",
                "alternate": "alternate_body"}.get(verb, "")
    raw = row.get(body_key) if body_key else None
    result = _post(url, raw if isinstance(raw, dict) else {})
    # Echo what the SERVER said happened, not a success banner of our own.
    # `market-data-gap` approve, for one, legitimately reports that nothing
    # answered and keeps the proposal open - printing "Approved!" over that
    # would be the fabricated-repair failure the whole inbox exists to avoid.
    msg = ""
    if isinstance(result, dict):
        msg = str(result.get("message") or "")
        if result.get("closed") is False:
            console.print(f"[yellow]{msg or 'Not closed.'}[/yellow]")
            return
    console.print(f"[green]{label} - done.[/green]" + (f" {msg}" if msg else ""))


@proposals_app.command("approve")
def proposals_approve(
    proposal_id: str = typer.Argument(..., help="Id or unique prefix"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip the confirmation"),
) -> None:
    """Take the proposal's primary action (its wording varies by kind)."""
    _act_on_proposal(proposal_id, "approve", yes)


@proposals_app.command("alternate")
def proposals_alternate(
    proposal_id: str = typer.Argument(..., help="Id or unique prefix"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip the confirmation"),
) -> None:
    """Take the kind's alternate action, where it has one.

    Some proposals encode a CHOICE the detector had to guess - which of two
    near-identical entity names survives a merge, for one. This is the same
    action with the guess reversed; without it, disagreeing with the guess
    means rejecting a finding that was correct.
    """
    _act_on_proposal(proposal_id, "alternate", yes)


@proposals_app.command("reject")
def proposals_reject(
    proposal_id: str = typer.Argument(..., help="Id or unique prefix"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip the confirmation"),
) -> None:
    """Dismiss the proposal. Most kinds re-file while the gap is still real."""
    _act_on_proposal(proposal_id, "reject", yes)


# ── Ontology (Rule 8 — CLI parity with the /ontology page) ─────────────────
#
# Same /api/ontology surface the page uses, which renders the SAME shared
# overview the update_ontology agent tool reads (Rule 25) — one aggregation,
# three surfaces, no drift.

ontology_app = typer.Typer(help="Browse and edit the knowledge graph's ontology.")
app.add_typer(ontology_app, name="ontology")


def _ontology_error(exc) -> None:
    """Print the server's structured refusal (Rule 26), never a bare status."""
    detail: object = None
    try:
        detail = exc.response.json().get("detail")
    except Exception:
        detail = None
    if isinstance(detail, dict) and detail.get("message"):
        console.print(f"[red]{detail['message']}[/red]")
    elif isinstance(detail, str) and detail:
        console.print(f"[red]{detail}[/red]")
    else:
        console.print(f"[red]Request failed ({exc.response.status_code})[/red]")


def _ontology_overview() -> dict:
    data = _get("/api/ontology/overview")
    return data if isinstance(data, dict) else {}


def _ontology_mutate(fn) -> dict:
    """Run one mutating call; on HTTP error print the reason and exit 1."""
    import httpx

    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        result = fn()
    except httpx.HTTPStatusError as exc:
        _ontology_error(exc)
        raise typer.Exit(1) from exc
    return result if isinstance(result, dict) else {}


@ontology_app.command("list")
def ontology_list(
    query: str = typer.Option("", "--query", "-q", help="Filter by name, alias, or description"),
    limit: int = typer.Option(50, "--limit", "-n", help="Rows to print"),
) -> None:
    """List predicates with true usage counts and stub flags."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    overview = _ontology_overview()
    rows = list(overview.get("predicates") or [])
    ql = query.strip().lower()
    if ql:
        rows = [
            r for r in rows
            if ql in str(r.get("name", "")).lower()
            or ql in str(r.get("description", "")).lower()
            or any(ql in str(a).lower() for a in (r.get("aliases") or []))
        ]
    total = len(rows)
    if not total:
        console.print("[dim]No predicates match.[/dim]")
        return
    shown = rows[:limit]
    usage_ok = bool(overview.get("usage_available"))
    # Rule 20: the heading states the TRUE total, never the printed count.
    suffix = f" (showing {len(shown)} of {total})" if len(shown) < total else f" ({total})"
    table = Table(title=f"Ontology predicates{suffix}")
    table.add_column("Name", style="cyan", no_wrap=True)
    table.add_column("Domain -> Range")
    table.add_column("Usage", justify="right")
    table.add_column("Flags")
    table.add_column("Description")
    for r in shown:
        flags = []
        if r.get("is_stub"):
            flags.append("stub")
        if r.get("cardinality") == "one":
            flags.append("1:1")
        if r.get("temporal"):
            flags.append("temporal")
        if r.get("inverse"):
            flags.append(f"inv:{r['inverse']}")
        table.add_row(
            str(r.get("name", "")),
            f"{'|'.join(r.get('domain') or [])} -> {'|'.join(r.get('range') or [])}",
            str(r.get("usage", 0)) if usage_ok else "?",
            ", ".join(flags),
            _console_safe(str(r.get("description", "")))[:60],
        )
    console.print(table)
    if not usage_ok:
        console.print("[dim]Usage unknown - the knowledge graph is still loading.[/dim]")


@ontology_app.command("types")
def ontology_types() -> None:
    """List entity types (the type set itself is engine-bound)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    overview = _ontology_overview()
    rows = list(overview.get("entity_types") or [])
    usage_ok = bool(overview.get("usage_available"))
    table = Table(title=f"Entity types ({len(rows)})")
    table.add_column("Id", style="cyan", no_wrap=True)
    table.add_column("Group")
    table.add_column("Entities", justify="right")
    table.add_column("Aliases")
    table.add_column("Description")
    for r in rows:
        table.add_row(
            str(r.get("id", "")),
            str(r.get("group", "")),
            str(r.get("usage", 0)) if usage_ok else "?",
            ", ".join(r.get("aliases") or []),
            _console_safe(str(r.get("description", "")))[:60],
        )
    console.print(table)


@ontology_app.command("rules")
def ontology_rules() -> None:
    """List inference rules."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    overview = _ontology_overview()
    rows = list(overview.get("inference_rules") or [])
    if not rows:
        console.print("[dim]No inference rules.[/dim]")
        return
    table = Table(title=f"Inference rules ({len(rows)})")
    table.add_column("Name", style="cyan")
    table.add_column("If")
    table.add_column("Then")
    table.add_column("Swapped")
    for r in rows:
        table.add_row(
            _console_safe(str(r.get("name", ""))),
            str(r.get("if_predicate", "")),
            str(r.get("then_predicate", "")),
            "yes" if r.get("swap") else "",
        )
    console.print(table)


def _print_signal_groups() -> None:
    data = _get("/api/ontology/signals/groups")
    data = data if isinstance(data, dict) else {}
    groups = [g for g in (data.get("groups") or []) if isinstance(g, dict)]
    counts = data.get("counts") or {}
    if not groups:
        console.print("[dim]No pending signals - the ontology expresses everything the extractor produces.[/dim]")
        return
    table = Table(
        title=f"Ontology gap signals: {counts.get('signals', 0)} wordings in {counts.get('groups', len(groups))} groups",
    )
    table.add_column("Group", style="cyan")
    table.add_column("Count", justify="right")
    table.add_column("Stored facts", justify="right")
    table.add_column("Also written as")
    table.add_column("Looks like")
    for g in groups:
        key = str(g.get("key", ""))
        others = [str(m.get("predicate", "")) for m in (g.get("members") or []) if m.get("predicate") != key]
        alias = g.get("alias_of") or {}
        looks = str(alias.get("predicate") or "")
        if looks and alias.get("method") == "meaning" and alias.get("similarity") is not None:
            looks = f"{looks} ({float(alias['similarity']):.2f})"
        elif looks:
            looks = f"{looks} (same words)"
        table.add_row(
            _console_safe(key),
            str(g.get("count", 0)),
            str(g.get("stored_facts", "")) if g.get("stored_facts") is not None else "",
            _console_safe(", ".join(others)),
            _console_safe(looks),
        )
    console.print(table)
    embeddings = data.get("embeddings") or {}
    if not data.get("enabled"):
        console.print("[dim]Each wording is counted on its own: grouping is switched off in the gap detector's settings.[/dim]")
    elif data.get("by") == "meaning":
        console.print(f"[dim]Wordings that mean the same thing are counted together (compared with {_console_safe(str(embeddings.get('model', '')))}).[/dim]")
    else:
        console.print(
            "[yellow]Compared by spelling only: the embedding model could not be used "
            f"({_console_safe(str(embeddings.get('reason') or 'no reason given'))}).[/yellow]"
        )
    console.print("[dim]Another name for an existing predicate: agntspace ontology add-alias <predicate> <name> ...[/dim]")
    console.print("[dim]A predicate of its own: agntspace ontology add-predicate <name> --aliases <other,names>[/dim]")


@ontology_app.command("signals")
def ontology_signals(
    groups: bool = typer.Option(False, "--groups", help="Group the wordings that mean the same thing"),
) -> None:
    """Predicates the extractor produced that the ontology couldn't express."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    if groups:
        _print_signal_groups()
        return
    overview = _ontology_overview()
    rows = list(overview.get("signals") or [])
    if not rows:
        console.print("[dim]No pending signals - the ontology expresses everything the extractor produces.[/dim]")
        return
    # `counts.signals` is every pending signal; the list holds the most frequent.
    total = int((overview.get("counts") or {}).get("signals", len(rows)))
    title = f"Ontology gap signals ({total})" if total <= len(rows) else f"Ontology gap signals (showing {len(rows)} of {total})"
    table = Table(title=title)
    table.add_column("Predicate", style="cyan")
    table.add_column("Count", justify="right")
    table.add_column("Last seen")
    for r in rows:
        table.add_row(
            str(r.get("predicate", "")),
            str(r.get("count", 0)),
            str(r.get("last_seen", ""))[:10],
        )
    console.print(table)
    console.print("[dim]Define one with: agntspace ontology add-predicate <name> ...[/dim]")
    console.print("[dim]Dismiss noise with: agntspace ontology dismiss-signal <name>[/dim]")


@ontology_app.command("usage")
def ontology_usage(
    predicate: str | None = typer.Option(None, "--predicate", "-p", help="Only this predicate"),
    entity_type: str | None = typer.Option(None, "--type", "-t", help="Only shapes with this type as subject or object"),
    off_schema: bool = typer.Option(False, "--off-schema", help="Only shapes the ontology does not allow"),
    limit: int = typer.Option(40, "--limit", "-n", help="Rows to print (0 = all)"),
) -> None:
    """How the graph actually uses the ontology: subject type, predicate, object type, with true counts."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _get("/api/ontology/usage")
    data = data if isinstance(data, dict) else {}
    if not data.get("available"):
        console.print("[yellow]The knowledge graph is not ready, so usage is unknown (not zero). Try again shortly.[/yellow]")
        raise typer.Exit(1)
    rows = list(data.get("patterns") or [])
    if predicate:
        rows = [r for r in rows if r.get("predicate") == predicate]
    if entity_type:
        rows = [r for r in rows if entity_type in (r.get("subject_type"), r.get("object_type"))]
    if off_schema:
        rows = [r for r in rows if not r.get("conforms", True)]
    matched = len(rows)
    shown = rows if limit <= 0 else rows[:limit]
    title = f"Ontology in use ({matched} shapes)" if len(shown) == matched else f"Ontology in use (showing {len(shown)} of {matched} shapes)"
    table = Table(title=title)
    table.add_column("Subject type", style="cyan")
    table.add_column("Predicate")
    table.add_column("Object type", style="cyan")
    table.add_column("Facts", justify="right")
    table.add_column("Note")
    for r in shown:
        note = ""
        if not r.get("defined", True):
            note = "not defined in the ontology"
        elif not r.get("conforms", True):
            note = "off schema"
        table.add_row(
            str(r.get("subject_type", "")),
            str(r.get("predicate", "")),
            str(r.get("object_type", "")),
            str(r.get("count", 0)),
            note,
        )
    console.print(table)
    console.print(
        f"[dim]{data.get('triples_total', 0)} facts in {data.get('patterns_total', 0)} shapes; "
        f"{data.get('off_schema_total', 0)} facts are off schema.[/dim]"
    )


@ontology_app.command("status")
def ontology_status() -> None:
    """Live status of each stage the ontology passes through."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _get("/api/ontology/pipeline")
    data = data if isinstance(data, dict) else {}
    engine = data.get("engine") or {}
    graph = data.get("graph") or {}
    signals = data.get("signals") or {}
    detector = data.get("detector") or {}
    proposals = data.get("proposals") or {}
    unknown = "unknown (not ready)"
    table = Table(title="Ontology status")
    table.add_column("Stage", style="cyan")
    table.add_column("Now")
    table.add_row("Loaded from", _console_safe(str(engine.get("loaded_from") or "built-in defaults")))
    table.add_row(
        "Loaded",
        f"{engine.get('entity_types', 0)} entity types, {engine.get('predicates', 0)} predicates "
        f"({engine.get('aliases', 0)} other names), {engine.get('inference_rules', 0)} inference rules",
    )
    table.add_row(
        "Knowledge graph",
        f"{graph.get('triples', 0)} facts, {graph.get('entities', 0)} entities; "
        f"{graph.get('predicates_in_use', 0)} predicates in use; {graph.get('catch_all', 0)} facts stored as related_to"
        if graph.get("available") else unknown,
    )
    table.add_row(
        "Write gate (this process)",
        f"{graph.get('rejected_wrong_type', 0)} refused for a wrong type, {graph.get('dropped_unknown', 0)} unknown dropped"
        if graph.get("available") else unknown,
    )
    table.add_row(
        "Gap signals",
        f"{signals.get('pending', 0)} pending, {signals.get('at_threshold', 0)} seen often enough to propose"
        if signals.get("available") else unknown,
    )
    if not detector.get("available"):
        detector_line = unknown
    elif not detector.get("enabled"):
        detector_line = "switched off"
    else:
        detector_line = (
            f"every {detector.get('cadence_hours', 0):g} h, from {detector.get('min_count', 0)} sightings, "
            f"at most {detector.get('max_proposals_per_cycle', 0)} per run"
        )
    table.add_row("Gap detector", detector_line)
    table.add_row(
        "Proposals",
        f"{proposals.get('pending', 0)} awaiting your decision" if proposals.get("available") else unknown,
    )
    console.print(table)


def _percent(value) -> str:
    return f"{float(value) * 100:.1f}%" if isinstance(value, int | float) and not isinstance(value, bool) else "not measurable"


@ontology_app.command("health")
def ontology_health() -> None:
    """How much of the graph the ontology describes, and what it can answer."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _get("/api/ontology/health")
    data = data if isinstance(data, dict) else {}
    if not data.get("available"):
        console.print("[yellow]The knowledge graph is not ready, so nothing can be measured yet.[/yellow]")
        return
    facts = data.get("facts") or {}
    entities = data.get("entities") or {}
    predicates = data.get("predicates") or {}
    numbers = data.get("numbers") or {}
    made_of = {
        "catch_all_rate": f"{facts.get('catch_all', 0)} of {facts.get('total', 0)} facts stored as related_to",
        "typed_entity_share": f"{entities.get('typed', 0)} of {entities.get('total', 0)} entities have a known type",
        "relation_coverage": f"{entities.get('in_relation', 0)} of {entities.get('total', 0)} entities are in a relationship fact",
    }
    labels = {
        "catch_all_rate": "Catch-all rate",
        "typed_entity_share": "Typed entities",
        "relation_coverage": "Relation coverage",
    }
    table = Table(title="Ontology health")
    table.add_column("Number", style="cyan")
    table.add_column("Now", justify="right")
    table.add_column("Target", justify="right")
    table.add_column("", justify="left")
    table.add_column("Made of")
    for key, label in labels.items():
        row = numbers.get(key) or {}
        target = row.get("target")
        sign = "at most" if row.get("target_kind") == "max" else "at least"
        verdict = {True: "[green]met[/green]", False: "[yellow]not met[/yellow]"}.get(row.get("met"), "")
        table.add_row(
            label,
            _percent(row.get("value")),
            f"{sign} {_percent(target)}" if target is not None else "none set",
            verdict,
            made_of[key],
        )
    console.print(table)
    console.print(
        f"[dim]Facts: {facts.get('relationship', 0)} relationship, {facts.get('filing', 0)} filing "
        f"(mentioned or filed), {facts.get('catch_all', 0)} catch-all. "
        f"Predicates: {predicates.get('in_use', 0)} of {predicates.get('defined', 0)} in use.[/dim]"
    )
    questions = [q for q in (data.get("questions") or []) if isinstance(q, dict)]
    if not questions:
        if not data.get("configured"):
            console.print("[yellow]No health config was found, so there are no targets or questions.[/yellow]")
        return
    qtable = Table(
        title=f"Competency questions: {data.get('questions_answerable', 0)} of {data.get('questions_total', len(questions))} answerable",
    )
    qtable.add_column("Question", style="cyan")
    qtable.add_column("Facts", justify="right")
    qtable.add_column("Status")
    status_text = {
        "answerable": "[green]answerable[/green]",
        "no_facts": "[yellow]no facts yet[/yellow]",
        "no_predicate": "[red]no predicate defined[/red]",
    }
    for q in questions:
        need = int(q.get("min_facts") or 1)
        qtable.add_row(
            _console_safe(str(q.get("question") or q.get("id") or "")),
            f"{q.get('facts', 0)}" + (f" (needs {need})" if q.get("status") != "answerable" and need > 1 else ""),
            status_text.get(str(q.get("status")), _console_safe(str(q.get("status")))),
        )
    console.print(qtable)


@ontology_app.command("dismiss-signal")
def ontology_dismiss_signal(
    predicate: str = typer.Argument(..., help="Signal to dismiss"),
) -> None:
    """Dismiss a gap signal (reversible - it re-surfaces if seen again)."""
    result = _ontology_mutate(
        lambda: _delete(f"/api/ontology/signals/{predicate}")
    )
    console.print(f"[green]{_console_safe(str(result.get('message', 'Dismissed.')))}[/green]")


def _predicate_body(
    domain: str | None,
    range_: str | None,
    inverse: str | None,
    cardinality: str | None,
    knowledge_type: str | None,
    temporal: bool | None,
    aliases: str | None,
    description: str | None,
) -> dict:
    """Only the options the user actually passed - an omitted option must not
    clear an existing field on edit."""
    body: dict = {}
    if domain is not None:
        body["domain"] = domain
    if range_ is not None:
        body["range"] = range_
    if inverse is not None:
        body["inverse"] = inverse
    if cardinality is not None:
        body["cardinality"] = cardinality
    if knowledge_type is not None:
        body["knowledge_type"] = knowledge_type
    if temporal is not None:
        body["temporal"] = temporal
    if aliases is not None:
        body["aliases"] = aliases
    if description is not None:
        body["description"] = description
    return body


@ontology_app.command("add-predicate")
def ontology_add_predicate(
    name: str = typer.Argument(..., help="Predicate name, e.g. suitable_for"),
    domain: str = typer.Option(None, "--domain", help="Comma-separated types/groups, e.g. 'person' or 'agent,artifact'"),
    range_: str = typer.Option(None, "--range", help="Comma-separated types/groups; omit for a literal value"),
    inverse: str = typer.Option(None, "--inverse", help="Inverse predicate (must exist)"),
    cardinality: str = typer.Option(None, "--cardinality", help="'one' or 'many'"),
    knowledge_type: str = typer.Option(None, "--knowledge-type", help="declarative|episodic|procedural|normative|intentional"),
    temporal: bool = typer.Option(False, "--temporal", help="Point-in-time fact"),
    aliases: str = typer.Option(None, "--aliases", help="Comma-separated synonyms"),
    description: str = typer.Option(None, "--description", "-d", help="What future extractions match against"),
) -> None:
    """Define a new predicate (also adopts a pending gap signal)."""
    body = _predicate_body(
        domain, range_, inverse, cardinality, knowledge_type,
        temporal or None, aliases, description,
    )
    body["name"] = name
    result = _ontology_mutate(lambda: _post("/api/ontology/predicates", body))
    console.print(f"[green]{_console_safe(str(result.get('message', 'Added.')))}[/green]")


@ontology_app.command("edit-predicate")
def ontology_edit_predicate(
    name: str = typer.Argument(..., help="Predicate to edit (name is immutable)"),
    domain: str = typer.Option(None, "--domain", help="Comma-separated types/groups; '' clears"),
    range_: str = typer.Option(None, "--range", help="Comma-separated types/groups; '' = literal"),
    inverse: str = typer.Option(None, "--inverse", help="Inverse predicate; '' clears"),
    cardinality: str = typer.Option(None, "--cardinality", help="'one' or 'many'"),
    knowledge_type: str = typer.Option(None, "--knowledge-type", help="Knowledge type"),
    temporal: bool = typer.Option(None, "--temporal/--no-temporal", help="Point-in-time fact"),
    aliases: str = typer.Option(None, "--aliases", help="Comma-separated synonyms; '' clears"),
    description: str = typer.Option(None, "--description", "-d", help="New description"),
) -> None:
    """Update fields on an existing predicate (e.g. refine an adopted stub)."""
    body = _predicate_body(
        domain, range_, inverse, cardinality, knowledge_type,
        temporal, aliases, description,
    )
    if not body:
        console.print("[yellow]Nothing to change - pass at least one option.[/yellow]")
        raise typer.Exit(1)
    result = _ontology_mutate(
        lambda: _put(f"/api/ontology/predicates/{name}", body)
    )
    console.print(f"[green]{_console_safe(str(result.get('message', 'Updated.')))}[/green]")


@ontology_app.command("add-alias")
def ontology_add_alias(
    name: str = typer.Argument(..., help="The existing predicate that gets another name"),
    aliases: list[str] = typer.Argument(..., help="One or more other names to add"),
) -> None:
    """Make a wording another name of an existing predicate (keeps its other names)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    current = next(
        (p for p in (_ontology_overview().get("predicates") or []) if p.get("name") == name), None,
    )
    if current is None:
        console.print(f"[red]Predicate '{_console_safe(name)}' is not defined.[/red]")
        raise typer.Exit(1)
    merged = list(dict.fromkeys([*(current.get("aliases") or []), *[a.strip().lower() for a in aliases if a.strip()]]))
    result = _ontology_mutate(
        lambda: _put(f"/api/ontology/predicates/{name}", {"aliases": ", ".join(merged)})
    )
    console.print(f"[green]{_console_safe(str(result.get('message', 'Updated.')))}[/green]")


@ontology_app.command("delete-predicate")
def ontology_delete_predicate(
    name: str = typer.Argument(..., help="Predicate to delete"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip the confirmation"),
) -> None:
    """Delete an unused predicate (refuses while triples or rules depend on it)."""
    if not yes and not typer.confirm(f"Delete predicate '{name}' from the ontology?"):
        raise typer.Exit(0)
    result = _ontology_mutate(lambda: _delete(f"/api/ontology/predicates/{name}"))
    console.print(f"[green]{_console_safe(str(result.get('message', 'Deleted.')))}[/green]")


@ontology_app.command("edit-type")
def ontology_edit_type(
    type_id: str = typer.Argument(..., help="Entity type id, e.g. organization"),
    description: str = typer.Option(None, "--description", "-d", help="New description"),
    aliases: str = typer.Option(None, "--aliases", help="Comma-separated aliases; '' clears"),
) -> None:
    """Edit an entity type's description/aliases (the type set is engine-bound)."""
    body: dict = {}
    if description is not None:
        body["description"] = description
    if aliases is not None:
        body["aliases"] = [a.strip() for a in aliases.split(",") if a.strip()]
    if not body:
        console.print("[yellow]Nothing to change - pass at least one option.[/yellow]")
        raise typer.Exit(1)
    result = _ontology_mutate(
        lambda: _put(f"/api/ontology/entity-types/{type_id}", body)
    )
    console.print(f"[green]{_console_safe(str(result.get('message', 'Updated.')))}[/green]")


@ontology_app.command("add-rule")
def ontology_add_rule(
    name: str = typer.Argument(..., help="Rule name"),
    if_predicate: str = typer.Option(..., "--if", help="Triggering predicate"),
    then_predicate: str = typer.Option(..., "--then", help="Predicate to derive"),
    swap: bool = typer.Option(False, "--swap", help="Swap subject and object (inverse rule)"),
) -> None:
    """Add an inference rule over two defined predicates."""
    result = _ontology_mutate(lambda: _post("/api/ontology/inference-rules", {
        "name": name,
        "if_predicate": if_predicate,
        "then_predicate": then_predicate,
        "swap": swap,
    }))
    console.print(f"[green]{_console_safe(str(result.get('message', 'Added.')))}[/green]")


@ontology_app.command("delete-rule")
def ontology_delete_rule(
    name: str = typer.Argument(..., help="Rule name"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip the confirmation"),
) -> None:
    """Delete inference rule(s) by name."""
    if not yes and not typer.confirm(f"Delete inference rule '{name}'?"):
        raise typer.Exit(0)
    result = _ontology_mutate(
        lambda: _delete(f"/api/ontology/inference-rules/{name}")
    )
    console.print(f"[green]{_console_safe(str(result.get('message', 'Deleted.')))}[/green]")


# ── Outlook add-in (Rule 8 — CLI parity with the /extension page) ──────────

addin_app = typer.Typer(help="Install and inspect the Outlook add-in.")
app.add_typer(addin_app, name="addin")


@addin_app.command("status")
def addin_status() -> None:
    """Show the local certificate state and the manifest URL to sideload.

    Reports an UNKNOWN trust state as unknown rather than guessing: shown as
    "not trusted" it sends people to re-run a command that already worked, and
    shown as "trusted" it hides the reason their add-in will not load.
    """
    from agntspace.infra.config import get_settings
    from agntspace.infra.tls import (
        DEFAULT_HTTPS_PORT,
        describe_trust_step,
        is_trusted,
        tls_paths,
    )

    settings = get_settings()
    paths = tls_paths()
    port = int(getattr(settings, "addin_https_port", DEFAULT_HTTPS_PORT))
    enabled = bool(getattr(settings, "addin_https_enabled", True))

    console.print("\n[bold]Outlook add-in[/bold]\n")
    console.print(f"  HTTPS listener : {'enabled' if enabled else '[yellow]disabled[/yellow]'}")
    console.print(f"  Address        : https://localhost:{port}")
    console.print(f"  Certificate    : {paths.cert if paths.cert.is_file() else '[dim]not generated yet[/dim]'}")

    trusted = is_trusted()
    if trusted is True:
        console.print("  Trust store    : [green]trusted[/green]")
    elif trusted is False:
        console.print("  Trust store    : [yellow]not trusted[/yellow] - run: agntspace addin trust")
    else:
        console.print("  Trust store    : [dim]unknown on this platform[/dim]")
        console.print(f"                   verify by hand: {describe_trust_step()}")

    console.print(
        f"\n  Sideload this manifest:\n"
        f"    https://localhost:{port}/api/extension/outlook-addin/manifest.xml\n",
    )
    if not enabled:
        console.print(
            "  [yellow]The HTTPS listener is disabled, so that URL will not load.[/yellow]\n"
            "  Set addin_https_enabled = true in ~/.agntspace/config.toml.\n",
        )


@addin_app.command("trust")
def addin_trust(
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip the confirmation"),
) -> None:
    """Trust AgntSpace's local certificate authority for your user account.

    Prints the exact command BEFORE running it. Adding a CA is the most
    security-relevant thing this feature does, so it does not happen behind a
    progress bar.
    """
    from agntspace.infra.tls import describe_trust_step, ensure_certificate, install_trust

    paths = ensure_certificate()
    console.print("\n[bold]Trust AgntSpace's local certificate authority[/bold]\n")
    console.print(f"  Certificate : {paths.ca_cert}")
    console.print("  Scope       : your user account only (no admin elevation)")
    console.print("  Why         : Outlook refuses to load an add-in served over plain HTTP\n")
    console.print(f"  Command     : {describe_trust_step()}\n")

    if not yes and not typer.confirm("Install it now?", default=False):
        console.print("[yellow]Nothing changed.[/yellow]")
        return

    ok, message = install_trust()
    if ok:
        console.print(f"\n[green]{message}[/green]\n")
    else:
        console.print(f"\n[red]Could not install the certificate.[/red]\n{message}\n")
        raise typer.Exit(1)


@addin_app.command("manifest")
def addin_manifest(
    out: str = typer.Option("", "--out", "-o", help="Write to this file instead of stdout"),
) -> None:
    """Fetch the manifest with this server's address already substituted.

    Goes through the running server rather than reading the template off disk,
    because the substituted base URL has to be the address the server is
    actually reachable on - which only the server knows.
    """
    from agntspace.infra.config import get_settings
    from agntspace.infra.tls import DEFAULT_HTTPS_PORT

    settings = get_settings()
    port = int(getattr(settings, "addin_https_port", DEFAULT_HTTPS_PORT))
    url = f"https://localhost:{port}/api/extension/outlook-addin/manifest.xml"

    try:
        import httpx

        # verify=False on purpose: this is OUR self-signed cert on loopback, and
        # the point of the command is to work BEFORE the CA is trusted.
        with httpx.Client(verify=False, timeout=15.0) as client:  # noqa: S501
            response = client.get(url)
        response.raise_for_status()
        content = response.text
    except Exception as exc:
        console.print(f"[red]Could not fetch the manifest from {url}[/red]")
        console.print(f"  {exc}\n")
        console.print("  Is AgntSpace running? Start it with: agntspace start")
        raise typer.Exit(1) from exc

    if out:
        Path(out).write_text(content, encoding="utf-8")
        console.print(f"[green]Wrote {out}[/green]")
        console.print("  Sideload it: Outlook > Get Add-ins > My add-ins > Add a custom add-in")
    else:
        print(content)


# ── files: vault file management (2026-08-15) ─────────────────────────────
# CLI parity (Rule 8) for the /files browser's management surface. Same
# routes as the UI, so the same contract classification + Rule-13 events.
# Delete = move to the vault trash (restorable); `files purge` is the only
# permanent removal and asks first.

files_app = typer.Typer(help="Browse and manage vault files (rename, move, trash, restore, upload).")
app.add_typer(files_app, name="files")


def _files_error(exc: Exception) -> None:
    """Print the server's own reason ({code, message}) — not a bare status."""
    import httpx
    if isinstance(exc, httpx.HTTPStatusError):
        try:
            detail = exc.response.json().get("detail")
        except ValueError:
            detail = None
        if isinstance(detail, dict) and detail.get("message"):
            console.print(f"[red]{_console_safe(str(detail['message']))}[/red]")
            return
        if isinstance(detail, str):
            console.print(f"[red]{_console_safe(detail)}[/red]")
            return
    console.print(f"[red]{_console_safe(str(exc))}[/red]")


@files_app.command("ls")
def files_ls(path: str = typer.Argument("", help="Folder, relative to the vault root")) -> None:
    """List a folder (folders first)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    listing = _get("/api/vault/browse", params={"path": path})
    entries = listing.get("entries", []) if isinstance(listing, dict) else []
    table = Table(title=f"/{path}" if path else "/ (vault root)")
    table.add_column("Type", style="dim", no_wrap=True)
    table.add_column("Name")
    table.add_column("Size", justify="right")
    for e in entries:
        if e.get("is_hidden"):
            continue
        is_dir = e.get("kind") == "dir"
        table.add_row("dir" if is_dir else "file", str(e.get("name", "")), "" if is_dir else str(e.get("size", "")))
    console.print(table)


@files_app.command("mkdir")
def files_mkdir(
    parent: str = typer.Argument(..., help="Folder to create in (relative to the vault root; '' = root)"),
    name: str = typer.Argument(..., help="New folder name"),
) -> None:
    """Create a folder."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        out = _post("/api/vault/browse/mkdir", {"parent": parent, "name": name})
    except Exception as exc:
        _files_error(exc)
        raise typer.Exit(1) from exc
    console.print(f"[green]Created[/green] {out.get('path')}")


@files_app.command("rename")
def files_rename(
    path: str = typer.Argument(..., help="File or folder to rename"),
    new_name: str = typer.Argument(..., help="New name (same folder)"),
) -> None:
    """Rename a file or folder in place."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        out = _post("/api/vault/browse/rename", {"path": path, "new_name": new_name})
    except Exception as exc:
        _files_error(exc)
        raise typer.Exit(1) from exc
    console.print(f"[green]Renamed[/green] {path} -> {out.get('path')}")


@files_app.command("mv")
def files_mv(
    path: str = typer.Argument(..., help="File or folder to move"),
    destination: str = typer.Argument(..., help="Destination folder ('' = root)"),
) -> None:
    """Move a file or folder into another folder."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        out = _post("/api/vault/browse/move", {"path": path, "destination": destination})
    except Exception as exc:
        _files_error(exc)
        raise typer.Exit(1) from exc
    console.print(f"[green]Moved[/green] {path} -> {out.get('path')}")


@files_app.command("trash")
def files_trash(path: str = typer.Argument(..., help="File or folder to move to the trash")) -> None:
    """Move to the vault trash (restorable with `files restore`)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        out = _post("/api/vault/browse/trash", {"path": path})
    except Exception as exc:
        _files_error(exc)
        raise typer.Exit(1) from exc
    console.print(f"[green]Moved to trash[/green] {path}  (id {out.get('trash_id')})")


@files_app.command("trash-list")
def files_trash_list() -> None:
    """Show what is in the trash."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    out = _get("/api/vault/browse/trash")
    entries = out.get("entries", []) if isinstance(out, dict) else []
    if not entries:
        console.print("[dim]The trash is empty.[/dim]")
        return
    table = Table(title=f"Trash ({out.get('total', len(entries))})")
    table.add_column("ID", style="cyan", no_wrap=True)
    table.add_column("Name")
    table.add_column("From")
    table.add_column("Trashed", style="dim")
    for e in entries:
        table.add_row(str(e.get("trash_id", "")), str(e.get("name", "")), str(e.get("original_path", "")), str(e.get("trashed_at", ""))[:19])
    console.print(table)


@files_app.command("restore")
def files_restore(trash_id: str = typer.Argument(..., help="ID from `files trash-list`")) -> None:
    """Put a trashed file or folder back where it came from."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        out = _post("/api/vault/browse/trash/restore", {"trash_id": trash_id})
    except Exception as exc:
        _files_error(exc)
        raise typer.Exit(1) from exc
    console.print(f"[green]Restored[/green] {out.get('path')}")


@files_app.command("purge")
def files_purge(
    trash_id: str = typer.Argument(..., help="ID from `files trash-list`"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip the confirmation"),
) -> None:
    """PERMANENTLY delete a trashed entry. Cannot be undone."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    if not yes and not typer.confirm(f"Permanently delete {trash_id}? This cannot be undone."):
        raise typer.Exit(0)
    try:
        out = _delete(f"/api/vault/browse/trash/{trash_id}")
    except Exception as exc:
        _files_error(exc)
        raise typer.Exit(1) from exc
    console.print(f"[green]Deleted permanently[/green] {out.get('deleted')}")


@files_app.command("upload")
def files_upload(
    local_file: Path = typer.Argument(..., help="Local file to upload", exists=True, dir_okay=False),
    destination: str = typer.Argument("", help="Vault folder to put it in ('' = root)"),
) -> None:
    """Upload a local file into a vault folder."""
    import httpx
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        with local_file.open("rb") as fh:
            resp = httpx.post(
                f"{base}/api/vault/browse/upload",
                params={"destination": destination},
                files={"file": (local_file.name, fh)},
                timeout=120,
            )
        resp.raise_for_status()
        out = resp.json()
    except Exception as exc:
        _files_error(exc)
        raise typer.Exit(1) from exc
    console.print(f"[green]Uploaded[/green] {out.get('path')} ({out.get('size')} bytes)")


# ─── career (Rule 8 CLI parity, 2026-08-16) ───────────────────────────────

career_app = typer.Typer(help="Job listings: import a posting from a link 1:1, screen listings with the career coach.")
app.add_typer(career_app, name="career")


def _career_error(exc: Exception) -> None:
    """Print the server's own reason — for a failed scrape that is the Rule-26
    cause + the concrete options, never a bare status code."""
    import httpx
    if isinstance(exc, httpx.HTTPStatusError):
        try:
            detail = exc.response.json().get("detail")
        except ValueError:
            detail = None
        if isinstance(detail, dict):
            msg = detail.get("cause") or detail.get("message") or detail.get("error")
            if msg:
                console.print(f"[red]{_console_safe(str(msg))}[/red]")
            for r in detail.get("remedies") or []:
                if isinstance(r, dict) and r.get("label"):
                    console.print(f"  - {_console_safe(str(r['label']))}")
            if detail.get("scraper_error"):
                console.print(f"[dim]  ({_console_safe(str(detail['scraper_error']))})[/dim]")
            if msg:
                return
        if isinstance(detail, str):
            console.print(f"[red]{_console_safe(detail)}[/red]")
            return
    console.print(f"[red]{_console_safe(str(exc))}[/red]")


@career_app.command("listings")
def career_listings(
    status: str = typer.Option("", "--status", help="Pipeline status filter (saved, applied, ...)"),
    verdict: str = typer.Option("", "--verdict", help="Screening verdict filter: strong | possible | weak"),
    unscreened: bool = typer.Option(False, "--unscreened", help="Only listings the coach has not screened"),
    limit: int = typer.Option(50, "--limit"),
) -> None:
    """List tracked job listings with the career coach's verdicts."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    params: dict = {"limit": limit}
    if status:
        params["status"] = status
    if verdict:
        params["verdict"] = verdict
    if unscreened:
        params["screened"] = "false"
    try:
        page = _get("/api/career/listings", params=params)
    except Exception as exc:
        _career_error(exc)
        raise typer.Exit(1) from exc
    items = page.get("items", []) if isinstance(page, dict) else []
    total = page.get("total", len(items)) if isinstance(page, dict) else len(items)
    table = Table(title=f"Job listings (showing {len(items)} of {total})")
    table.add_column("Slug", style="dim", no_wrap=True)
    table.add_column("Company")
    table.add_column("Role")
    table.add_column("Status", no_wrap=True)
    table.add_column("Verdict", no_wrap=True)
    table.add_column("Fit", justify="right")
    for it in items:
        v = it.get("verdict") or ("pending" if it.get("screen_status") == "pending" else "-")
        score = it.get("screen_score")
        table.add_row(
            str(it.get("slug", "")), _console_safe(str(it.get("company", ""))),
            _console_safe(str(it.get("role", ""))), str(it.get("status", "")),
            str(v) + (" (yours)" if it.get("screen_verdict_source") == "user_override" else ""),
            "" if score is None else str(score),
        )
    console.print(table)


@career_app.command("note")
def career_note(
    slug: str = typer.Argument(..., help="Listing slug (see `career listings`)"),
    text: str = typer.Argument("", help="Note to ADD. Omit to list the notes."),
    delete: str = typer.Option("", "--delete", help="Delete the note with this id (the timestamp shown by the listing)"),
) -> None:
    """Add, list, or delete your notes on a job listing.

    Notes are dated entries, newest first. No TEXT lists them with their
    ids; TEXT adds a new one; --delete ID removes one. Visible to the
    agent and on the listing page.
    """
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    if delete and text:
        console.print("[red]Give TEXT or --delete, not both.[/red]")
        raise typer.Exit(1)
    try:
        if delete:
            out = _delete(f"/api/career/listings/{slug}/notes/{delete}")
            console.print(f"Note deleted ({out.get('notes_count', '?')} left).")
            return
        if text:
            out = _post(f"/api/career/listings/{slug}/notes", {"text": text})
            console.print(f"Note added ({out.get('notes_count', '?')} total).")
            return
        detail = _get(f"/api/career/listings/{slug}")
        meta = detail.get("metadata", {}) if isinstance(detail, dict) else {}
        entries = meta.get("notes", []) if isinstance(meta.get("notes"), list) else []
        if not entries:
            console.print(
                "[dim]No notes on this listing yet. "
                f'Add one: agntspace career note {slug} "..."[/dim]'
            )
            return
        table = Table(title=f"Notes on {slug} ({len(entries)})")
        table.add_column("When", style="dim", no_wrap=True)
        table.add_column("Note")
        table.add_column("Id (for --delete)", style="dim", no_wrap=True)
        for e in entries:
            at = str(e.get("at", "") or "")
            table.add_row(
                at[:16].replace("T", " ") if at else "undated",
                _console_safe(str(e.get("text", ""))),
                at or "(legacy)",
            )
        console.print(table)
    except Exception as exc:
        _career_error(exc)
        raise typer.Exit(1) from exc


@career_app.command("facts")
def career_facts(
    category: str = typer.Option("", "--category", help="Only this category (e.g. work-experience, skills)"),
    search: str = typer.Option("", "--search", help="Title substring filter"),
    limit: int = typer.Option(50, "--limit"),
) -> None:
    """Your career facts — counts by category (from the shared summary) and the rows."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        summary = _get("/api/career/summary")
        params: dict = {"limit": limit}
        if category:
            params["category"] = category
        if search:
            params["search"] = search
        page = _get("/api/career/items", params=params)
    except Exception as exc:
        _career_error(exc)
        raise typer.Exit(1) from exc
    total = int(summary.get("items_total") or 0) if isinstance(summary, dict) else 0
    by_cat = summary.get("items_by_category") or {} if isinstance(summary, dict) else {}
    console.print(f"[bold]{total} fact{'s' if total != 1 else ''}[/bold] across {len(by_cat)} categories"
                  + (f"  (newest update {summary.get('facts_newest_update', '')[:10]})" if summary.get("facts_newest_update") else ""))
    pending = int(summary.get("legacy_facts_pending_import") or 0) if isinstance(summary, dict) else 0
    if pending:
        console.print(f"[yellow]{pending} older facts file(s) hold text not yet imported - see /career/facts[/yellow]")
    rows = page.get("items", []) if isinstance(page, dict) else []
    shown_total = page.get("total", len(rows)) if isinstance(page, dict) else len(rows)
    table = Table(title=f"Facts (showing {len(rows)} of {shown_total})")
    table.add_column("Category", style="dim", no_wrap=True)
    table.add_column("Title")
    table.add_column("Organization")
    table.add_column("Dates", no_wrap=True)
    table.add_column("Tags")
    for r in rows:
        dates = " - ".join(x for x in (str(r.get("start_date") or ""), "now" if r.get("current") else str(r.get("end_date") or "")) if x)
        table.add_row(str(r.get("category", "")), _console_safe(str(r.get("title", ""))),
                      _console_safe(str(r.get("organization") or "")), dates,
                      _console_safe(", ".join(map(str, r.get("tags") or []))[:60]))
    console.print(table)


@career_app.command("import-legacy-facts")
def career_import_legacy_facts(
    confirm: bool = typer.Option(False, "--confirm", help="Actually create the facts (default: preview only)"),
    force: bool = typer.Option(False, "--force", help="Re-import files already marked as imported"),
) -> None:
    """Import a pre-2026-08-16 vault's older six-file facts into your facts (preview by default)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        out = _post("/api/career/items/migrate-from-facts", {"confirm": confirm, "force": force}, timeout=60)
    except Exception as exc:
        _career_error(exc)
        raise typer.Exit(1) from exc
    plan = out.get("plan") or {}
    if not plan and not out.get("skipped_already_migrated"):
        console.print("Nothing to import - no older facts files with content on disk.")
        return
    for cat, p in plan.items():
        console.print(f"  {cat} -> {p.get('target_category')}: {p.get('count', 0)} fact(s)")
    if out.get("skipped_already_migrated"):
        console.print(f"  already imported (skipped): {', '.join(out['skipped_already_migrated'])}")
    if confirm:
        console.print(f"[green]Imported[/green] {out.get('created_total', 0)} fact(s); stamped: {', '.join(out.get('stamped') or []) or '-'}")
    else:
        console.print("[dim]Preview only - re-run with --confirm to import.[/dim]")


@career_app.command("scrape")
def career_scrape(
    url: str = typer.Argument(..., help="The posting URL"),
    status: str = typer.Option("saved", "--status", help="Initial pipeline status"),
    no_enrich: bool = typer.Option(False, "--no-enrich", help="Skip the background field enrichment"),
) -> None:
    """Import a job posting from a link, 1:1 — the page text becomes the JD verbatim."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        out = _post(
            "/api/career/listings/scrape",
            {"url": url, "status": status, "enrich": not no_enrich},
            timeout=120,
        )
    except Exception as exc:
        _career_error(exc)
        raise typer.Exit(1) from exc
    scrape = out.get("scrape") or {}
    console.print(
        f"[green]Imported[/green] {_console_safe(str(out.get('company', '')))} - "
        f"{_console_safe(str(out.get('role', '')))}  [dim]({out.get('slug')})[/dim]"
    )
    console.print(
        f"  JD: {scrape.get('chars', 0)} chars verbatim via {scrape.get('backend', '?')}; "
        f"enrichment: {out.get('enrichment_status', '?')}"
    )


@career_app.command("refetch")
def career_refetch(
    slug: str = typer.Argument(..., help="Listing slug"),
    no_enrich: bool = typer.Option(False, "--no-enrich", help="Skip the background field enrichment + re-screen"),
) -> None:
    """Re-fetch a listing's job description from its source link, 1:1 (keeps your fields)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        out = _post(f"/api/career/listings/{slug}/refetch", {"enrich": not no_enrich}, timeout=120)
    except Exception as exc:
        _career_error(exc)
        raise typer.Exit(1) from exc
    scrape = out.get("scrape") or {}
    console.print(
        f"[green]Re-fetched[/green] {out.get('chars', 0)} chars via {scrape.get('extraction', '?')} "
        f"(was {out.get('previous_chars', 0)}); filled: {', '.join(out.get('filled_fields') or []) or '-'}; "
        f"enrichment: {out.get('enrichment_status', '?')}"
    )


@career_app.command("screen")
def career_screen(
    slug: str = typer.Argument("", help="Listing slug to screen now (omit with --all)"),
    all_unscreened: bool = typer.Option(False, "--all", help="Queue every unscreened listing instead"),
    limit: int = typer.Option(20, "--limit", help="Cap for --all"),
) -> None:
    """Ask the career coach to screen a listing (now) or every unscreened one (queued)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    if all_unscreened:
        try:
            out = _post("/api/career/listings/screen", {"limit": limit}, timeout=60)
        except Exception as exc:
            _career_error(exc)
            raise typer.Exit(1) from exc
        console.print(
            f"[green]Queued[/green] {out.get('queued', 0)} of {out.get('total_unscreened', 0)} "
            f"unscreened listing(s)" + (" (capped)" if out.get("capped") else "")
        )
        return
    if not slug:
        console.print("[red]Give a listing slug, or --all.[/red]")
        raise typer.Exit(2)
    try:
        out = _post(f"/api/career/listings/{slug}/screen", {}, timeout=300)
    except Exception as exc:
        _career_error(exc)
        raise typer.Exit(1) from exc
    if not out.get("ok"):
        console.print(f"[red]Screen failed:[/red] {_console_safe(str(out.get('reason', '?')))}")
        raise typer.Exit(1)
    s = out.get("screen") or {}
    console.print(
        f"[green]{str(s.get('screen_verdict', '')).upper()}[/green] "
        f"({s.get('screen_score')}/100) - {_console_safe(str(s.get('screen_summary', '')))}"
    )
    if s.get("screen_strengths"):
        console.print("  Matches: " + _console_safe(", ".join(map(str, s["screen_strengths"]))))
    if s.get("screen_gaps"):
        console.print("  Gaps:    " + _console_safe(", ".join(map(str, s["screen_gaps"]))))


@career_app.command("verdict")
def career_verdict(
    slug: str = typer.Argument(..., help="Listing slug"),
    verdict: str = typer.Argument(..., help="strong | possible | weak, or 'clear'"),
    note: str = typer.Option("", "--note", help="Why - fed back to the coach as calibration"),
) -> None:
    """Record YOUR verdict on a listing (overrides the coach; teaches the next screen)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    body = {"verdict": "" if verdict.strip().lower() == "clear" else verdict.strip().lower(), "note": note}
    try:
        out = _patch(f"/api/career/listings/{slug}/screen-verdict", body)
    except Exception as exc:
        _career_error(exc)
        raise typer.Exit(1) from exc
    console.print(
        f"[green]Effective verdict:[/green] {out.get('effective_verdict') or '(none)'} "
        f"[dim](coach: {out.get('agent_verdict') or 'none'}, source: {out.get('screen_verdict_source')})[/dim]"
    )


# ═══════════════════════════════════════════
# Agents roster verbs — `agents list` / `agents create` (Rule 8 twin of the
# /agents roster). Registered on `agents_app` (see the AGENTS section above);
# `agntspace bots …` is a hidden alias of the same group.
# ═══════════════════════════════════════════

_BOT_GROUP_TITLES = {  # arch:deterministic — CLI section headings for the API's fixed roster_group vocabulary
    "user": "Your agents",
    "teammate": "Built-in teammates",
    "system": "System agents",
}


@agents_app.command("list")
def agents_list() -> None:
    """List every agent, grouped the way the /agents roster groups them (true counts)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _get("/api/orchestrator/agents")
    if not isinstance(data, list):
        console.print("[red]Unexpected roster response.[/red]")
        raise typer.Exit(1)
    groups: dict[str, list[dict]] = {"user": [], "teammate": [], "system": []}
    for a in data:
        groups.setdefault(a.get("roster_group") or "teammate", []).append(a)
    for group, title in _BOT_GROUP_TITLES.items():
        rows = groups.get(group, [])
        table = Table(title=f"{title} ({len(rows)})")
        table.add_column("Key")
        table.add_column("Name")
        table.add_column("Job")
        table.add_column("Status")
        table.add_column("Access")
        for a in rows:
            table.add_row(
                a["key"], _console_safe(a.get("name", "")), _console_safe(a.get("role", "")),
                a.get("status", ""), a.get("access", ""),
            )
        console.print(table)
    if not groups["user"]:
        console.print(
            "[dim]No agents of your own yet - create one: "
            "agntspace agents create Scout --job \"Competitive research\"[/dim]"
        )


@agents_app.command("create")
def agents_create(
    name: str = typer.Argument(..., help="Short name, e.g. Scout"),
    job: str = typer.Option(..., "--job", "-j", help="ONE responsibility, e.g. 'Competitive research'"),
    how: str = typer.Option("", "--how", help="How it should work: tone, sources, limits, output format"),
) -> None:
    """Create an agent from a name + job (+ optional 'how it should work')."""
    import httpx

    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        out = _post("/api/orchestrator/agents", {"name": name, "role": job, "personality": how})
    except httpx.HTTPStatusError as exc:
        detail: object = None
        try:
            detail = exc.response.json().get("detail")
        except ValueError:
            detail = None
        if isinstance(detail, dict):
            console.print(
                f"[red]Not created:[/red] "
                f"{_console_safe(str(detail.get('message') or detail.get('reason') or ''))}"
            )
        else:
            console.print(f"[red]Not created:[/red] {_console_safe(str(detail or exc))}")
        raise typer.Exit(1) from exc
    if not isinstance(out, dict) or not out.get("ok"):
        console.print(f"[red]Not created:[/red] {_console_safe(str(out))}")
        raise typer.Exit(1)
    console.print(
        f"[green]Created[/green] {_console_safe(out.get('name', name))} "
        f"[dim](key {out.get('key')}, access {out.get('access')})[/dim] - it is on /agents now."
    )


def _subscription_backend(value: str) -> str:
    """Map CLI names to fixed account routes; never interpolate user paths."""
    normalized = value.strip().lower().replace("-", "_")
    if normalized not in {"codex", "claude_code"}:
        raise typer.BadParameter("Choose codex or claude-code")
    return "codex" if normalized == "codex" else "claude-code"


@agents_app.command("accounts")
def agent_execution_accounts(as_json: bool = typer.Option(False, "--json")) -> None:
    """Show account, inference and Windows-isolation readiness separately."""
    if not _check_server(_get_base_url()):
        raise typer.Exit(1)
    data = _get("/api/agent-runtimes/accounts")
    if as_json:
        typer.echo(json.dumps(data, ensure_ascii=True))
        return
    table = Table(title="Subscription agent accounts")
    for column in ("Backend", "Status", "Inference", "Read isolation", "Edit isolation", "Model", "Reason"):
        table.add_column(column)
    for account in data.get("accounts", []):
        table.add_row(*(
            _console_safe(str(value)) for value in (
                account.get("backend") or "",
                account.get("status") or "unknown",
                "verified" if account.get("inference_verified") else "unverified",
                "qualified" if account.get("isolation_qualified") else "unqualified",
                "qualified" if account.get("edit_isolation_qualified") else "unqualified",
                account.get("model") or "—",
                account.get("reason_code") or "—",
            )
        ))
    console.print(table)
    feature = data.get("feature") or {}
    console.print(f"Subscription agents: {'enabled' if feature.get('enabled') else 'disabled'}")


@agents_app.command("connect")
def agent_execution_connect(backend: str = typer.Argument("codex")) -> None:
    """Start the Codex system-browser sign-in; no credentials enter the CLI."""
    target = _subscription_backend(backend)
    if target != "codex":
        console.print("Sign in with [bold]claude auth login[/bold], then run [bold]agntspace agents refresh claude-code[/bold].")
        return
    if not _check_server(_get_base_url()):
        raise typer.Exit(1)
    result = _post("/api/agent-runtimes/codex/oauth/start", {})
    console.print(_console_safe(str(result.get("message") or "Continue in the system browser.")), markup=False)
    if not result.get("browser_opened"):
        console.print("The browser did not open automatically; use My Models in the app to continue.")
    console.print("After sign-in, run: agntspace agents refresh codex")


@agents_app.command("refresh")
def agent_execution_refresh(backend: str = typer.Argument(...)) -> None:
    """Recheck a direct vendor login without reading its credentials."""
    target = _subscription_backend(backend)
    if not _check_server(_get_base_url()):
        raise typer.Exit(1)
    _post(f"/api/agent-runtimes/{target}/refresh", {})
    console.print(f"Refreshed {_console_safe(target)}; inspect readiness with agntspace agents accounts.")


@agents_app.command("verify")
def agent_execution_verify(
    backend: str = typer.Argument(...),
    model: str = typer.Option("", "--model", help="Codex model ID from My Models"),
) -> None:
    """Explicitly test subscription inference; this uses provider capacity."""
    target = _subscription_backend(backend)
    if target == "codex" and not model.strip():
        raise typer.BadParameter("Codex verification requires --model from My Models")
    if target == "claude-code" and model:
        raise typer.BadParameter("Claude Code verification uses its configured model")
    if not _check_server(_get_base_url()):
        raise typer.Exit(1)
    body = {"model": model.strip()} if target == "codex" else {}
    _post(f"/api/agent-runtimes/{target}/verify", body, timeout=180)
    console.print(f"Verified {_console_safe(target)} inference. Qualify isolation before launching an agent.")


@agents_app.command("qualify-isolation")
def agent_execution_qualify_isolation(
    backend: str = typer.Argument(...),
    edit: bool = typer.Option(False, "--edit", help="Qualify Codex staged editing separately"),
) -> None:
    """Run the server's token-free containment checks for this host."""
    target = _subscription_backend(backend)
    if edit and target != "codex":
        raise typer.BadParameter("Staged editing is currently qualified only for Codex")
    if not _check_server(_get_base_url()):
        raise typer.Exit(1)
    path = f"/api/agent-runtimes/{target}/qualify-{'edit-' if edit else ''}isolation"
    result = _post(path, {}, timeout=180)
    if not result.get("accepted"):
        raise typer.Exit(1)
    console.print(f"Qualified {_console_safe(target)} {'edit' if edit else 'read-only'} isolation on this host.")


@agents_app.command("disconnect")
def agent_execution_disconnect(
    backend: str = typer.Argument(...),
    yes: bool = typer.Option(False, "--yes", help="Confirm local sign-out and attempted remote revocation"),
) -> None:
    """Disconnect an idle Codex account through the guarded server route."""
    target = _subscription_backend(backend)
    if target != "codex":
        raise typer.BadParameter("Claude Code sign-out uses the vendor CLI: claude auth logout")
    if not yes:
        raise typer.BadParameter("Pass --yes to confirm Codex disconnect")
    if not _check_server(_get_base_url()):
        raise typer.Exit(1)
    result = _post("/api/agent-runtimes/codex/disconnect", {})
    console.print(_console_safe(str(result.get("message") or "Disconnected locally.")), markup=False)


@agents_app.command("runs")
def agent_execution_runs() -> None:
    """List subscription, API and local-model agent executions with attribution."""
    if not _check_server(_get_base_url()):
        raise typer.Exit(1)
    data = _get("/api/agent-executions", {"limit": 100})
    items = data.get("items", [])
    table = Table(title=f"Agent executions ({data.get('total', len(items))})")
    for column in ("Attempt", "Status", "Runtime", "Model", "Billing", "Location", "Project", "Updated"):
        table.add_column(column)
    for item in items:
        metadata = item.get("metadata") or {}
        table.add_row(
            item.get("attempt_id", ""),
            item.get("status", ""),
            item.get("backend_id", "") or "native",
            str(metadata.get("actual_model") or metadata.get("requested_model") or "—"),
            str(metadata.get("billing") or "unknown"),
            str(metadata.get("execution_location") or "unknown"),
            item.get("project_id", ""),
            item.get("updated_at", ""),
        )
    console.print(table)


@agents_app.command("inspect")
def agent_execution_inspect(
    attempt_id: str = typer.Argument(..., help="Attempt ID from agents runs"),
    as_json: bool = typer.Option(False, "--json", help="Include events, effects and delivery receipts as JSON"),
) -> None:
    """Inspect one governed attempt, its answer and its model attribution."""
    from urllib.parse import quote

    if not _check_server(_get_base_url()):
        raise typer.Exit(1)
    detail = _get(f"/api/agent-executions/{quote(attempt_id, safe='')}")
    if as_json:
        typer.echo(json.dumps(detail, ensure_ascii=True))
        return
    execution = detail["execution"]
    metadata = execution.get("metadata") or {}
    result = detail.get("result") or {}
    provenance = result.get("provenance") or {}
    model = provenance.get("model") or metadata.get("requested_model")
    source = provenance.get("model_source") if provenance.get("model") else "requested"
    label = {"requested": "Requested model", "provider_reported": "Provider-reported model"}.get(source, "Model")
    fields = [
        ("Attempt", execution["attempt_id"]),
        ("Status", execution["status"]),
        ("Runtime", execution.get("backend_id")),
        (label, model),
        ("Billing", provenance.get("billing") or metadata.get("billing")),
        ("Inference location", metadata.get("execution_location")),
    ]
    if execution.get("quota_wait"):
        fields.append(("Quota wait", execution["quota_wait"]))
    if result:
        fields.extend([
            ("Provider tokens", (result.get("usage") or {}).get("total_tokens")),
            ("Provider cost", result.get("provider_cost")),
            ("Verification", result.get("verification")),
        ])
    for name, value in fields:
        console.print(_console_safe(f"{name}: {value if value is not None else 'unreported'}"), markup=False)
    for receipt in detail.get("deliveries", []):
        console.print(_console_safe(f"{receipt['destination_kind']} delivery: {receipt['state']}"), markup=False)
    if result.get("output_text"):
        console.print(_console_safe(result["output_text"]), markup=False)


def _agent_execution_start_or_continue(
    *,
    target_id: str,
    instruction: str,
    request_id: str,
    project_id: str = "",
    attempt_id: str = "",
    mode: str = "",
    use_jev: bool = False,
    share_chat_memory: bool = False,
    share_project_memory: bool = False,
    allow_project_recall: bool = False,
    conversation_id: str = "",
    label: str = "",
) -> None:
    if not _check_server(_get_base_url()):
        raise typer.Exit(1)
    body: dict[str, object] = {
        "target_id": target_id,
        "instruction": instruction,
        "request_id": request_id or str(uuid.uuid4()),
        "conversation_id": conversation_id,
        "label": label,
    }
    if share_chat_memory:
        if not conversation_id:
            raise typer.BadParameter("--share-chat-memory requires --conversation")
        body["share_chat_memory"] = True
    if share_project_memory:
        body["share_project_memory"] = True
    if allow_project_recall:
        body["allow_project_recall"] = True
    if attempt_id:
        body["mode"] = mode
        path = f"/api/agent-executions/{attempt_id}/continue"
    else:
        if use_jev:
            body["selection_mode"] = "jev"
        body["project_id"] = project_id
        path = "/api/agent-executions"
    result = _post(path, body)
    execution = result.get("execution") or {}
    created = bool(result.get("created"))
    verb = "Started" if not attempt_id else ("Resumed" if mode == "resume" else "Switched")
    if not created:
        verb = "Already running"
    console.print(
        f"[green]{verb}[/green] {_console_safe(str(execution.get('attempt_id') or ''))} "
        f"[dim]({_console_safe(str(execution.get('backend_id') or ''))})[/dim]"
    )


@agents_app.command("start")
def agent_execution_start(
    target_id: str = typer.Argument(..., help="Ready runtime target ID from My models"),
    project_id: str = typer.Argument(..., help="Project scope for the attempt"),
    instruction: str = typer.Argument(..., help="Instruction sent to this runtime"),
    request_id: str = typer.Option("", "--request-id", help="Stable retry key; generated when omitted"),
    conversation_id: str = typer.Option("", "--conversation", help="Conversation receiving the result"),
    use_jev: bool = typer.Option(False, "--jev", help="Let Jev select an eligible agent using the given target as fallback"),
    share_chat_memory: bool = typer.Option(False, "--share-chat-memory", help="Include recent messages from --conversation"),
    share_project_memory: bool = typer.Option(False, "--share-project-memory", help="Include relevant project excerpts"),
    allow_project_recall: bool = typer.Option(False, "--allow-project-recall", help="Allow contract-checked searches in this project"),
    label: str = typer.Option("", "--label", help="Short label shown in Agent Runs"),
) -> None:
    """Start a qualified subscription agent with optional scoped context."""
    _agent_execution_start_or_continue(
        target_id=target_id,
        project_id=project_id,
        use_jev=use_jev,
        instruction=instruction,
        request_id=request_id,
        conversation_id=conversation_id,
        label=label,
        share_chat_memory=share_chat_memory,
        share_project_memory=share_project_memory,
        allow_project_recall=allow_project_recall,
    )


@agents_app.command("resume")
def agent_execution_resume(
    attempt_id: str = typer.Argument(..., help="Terminal attempt with a same-runtime checkpoint"),
    target_id: str = typer.Argument(..., help="The same ready runtime target ID"),
    instruction: str = typer.Argument(..., help="Fresh continuation instruction"),
    request_id: str = typer.Option("", "--request-id"),
    conversation_id: str = typer.Option("", "--conversation"),
    share_chat_memory: bool = typer.Option(False, "--share-chat-memory", help="Include recent messages from --conversation"),
    share_project_memory: bool = typer.Option(False, "--share-project-memory", help="Include relevant project excerpts"),
    allow_project_recall: bool = typer.Option(False, "--allow-project-recall", help="Allow contract-checked searches in this project"),
    label: str = typer.Option("", "--label"),
) -> None:
    """Resume as a newly authorized child attempt; never revive the old one."""
    _agent_execution_start_or_continue(
        target_id=target_id,
        attempt_id=attempt_id,
        mode="resume",
        instruction=instruction,
        request_id=request_id,
        conversation_id=conversation_id,
        label=label,
        share_chat_memory=share_chat_memory,
        share_project_memory=share_project_memory,
        allow_project_recall=allow_project_recall,
    )


@agents_app.command("switch")
def agent_execution_switch(
    attempt_id: str = typer.Argument(..., help="Terminal parent attempt"),
    target_id: str = typer.Argument(..., help="Different ready runtime target ID"),
    instruction: str = typer.Argument(..., help="Fresh canonical continuation instruction"),
    request_id: str = typer.Option("", "--request-id"),
    conversation_id: str = typer.Option("", "--conversation"),
    share_chat_memory: bool = typer.Option(False, "--share-chat-memory", help="Include recent messages from --conversation"),
    share_project_memory: bool = typer.Option(False, "--share-project-memory", help="Include relevant project excerpts"),
    allow_project_recall: bool = typer.Option(False, "--allow-project-recall", help="Allow contract-checked searches in this project"),
    label: str = typer.Option("", "--label"),
) -> None:
    """Switch provider in a child attempt without transferring vendor state."""
    _agent_execution_start_or_continue(
        target_id=target_id,
        attempt_id=attempt_id,
        mode="switch",
        instruction=instruction,
        request_id=request_id,
        conversation_id=conversation_id,
        label=label,
        share_chat_memory=share_chat_memory,
        share_project_memory=share_project_memory,
        allow_project_recall=allow_project_recall,
    )


@agents_app.command("wait")
def agent_execution_wait(
    attempt_id: str = typer.Argument(..., help="Quota-limited attempt ID from agents runs"),
    cancel: bool = typer.Option(False, "--cancel", help="Cancel a previously recorded wait"),
) -> None:
    """Keep a quota-limited attempt stopped until you explicitly continue."""
    from urllib.parse import quote

    if not _check_server(_get_base_url()):
        raise typer.Exit(1)
    path = f"/api/agent-executions/{quote(attempt_id, safe='')}/quota-wait"
    result = _delete(path) if cancel else _put(path)
    console.print(_console_safe(f"Quota wait: {result['quota_wait']}"), markup=False)


@agents_app.command("cancel")
def agent_execution_cancel(attempt_id: str = typer.Argument(..., help="Attempt ID from `agents runs`")) -> None:
    """Stop one owned active external-agent attempt."""
    if not _check_server(_get_base_url()):
        raise typer.Exit(1)
    _post(f"/api/agent-executions/{attempt_id}/cancel", {})
    console.print(f"[green]Stopped[/green] {attempt_id}")


@agents_app.command("patch")
def agent_execution_patch(
    attempt_id: str = typer.Argument(..., help="Attempt with a staged patch proposal"),
    diff: bool = typer.Option(False, "--diff", help="Print the bounded exact text diff"),
) -> None:
    """Inspect one hash-bound patch proposal without applying it."""
    if not _check_server(_get_base_url()):
        raise typer.Exit(1)
    proposal = _get(
        f"/api/agent-executions/{attempt_id}/patch-proposal"
    ).get("proposal") or {}
    console.print(
        f"[bold]{_console_safe(str(proposal.get('attempt_id') or attempt_id))}[/bold]  "
        f"{_console_safe(str(proposal.get('state') or 'unknown'))}"
    )
    console.print_json(data={
        "manifest_sha256": proposal.get("manifest_sha256", ""),
        "verification": proposal.get("verification") or {},
        "files": proposal.get("files") or [],
    })
    if not diff:
        return
    preview = _get(
        f"/api/agent-executions/{attempt_id}/patch-proposal/preview"
    ).get("preview") or {}
    for item in preview.get("files") or []:
        console.print(
            f"[bold]{_console_safe(str(item.get('path') or 'unknown'))}[/bold]  "
            f"[dim]{_console_safe(str(item.get('kind') or 'unavailable'))}[/dim]"
        )
        content = str(item.get("diff") or "")
        if content:
            console.print(content, markup=False, highlight=False, soft_wrap=False)
        else:
            console.print(
                f"[dim]{_console_safe(str(item.get('reason_code') or 'no textual changes'))}[/dim]"
            )
    if preview.get("truncated"):
        console.print("[yellow]Diff truncated at the safe preview limit.[/yellow]")


@agents_app.command("review-patch")
def agent_execution_review_patch(
    attempt_id: str = typer.Argument(..., help="Attempt with a proposed staged patch"),
) -> None:
    """Request owner review; use `agents approve|deny` for the exact decision."""
    if not _check_server(_get_base_url()):
        raise typer.Exit(1)
    result = _post(
        f"/api/agent-executions/{attempt_id}/patch-proposal/request-review",
        {},
    )
    proposal = result.get("proposal") or {}
    approval_id = str(proposal.get("approval_id") or "")
    console.print(
        f"[green]Review ready[/green] {_console_safe(attempt_id)} "
        f"[dim]({_console_safe(approval_id)})[/dim]"
    )
    if approval_id:
        console.print(
            f"[dim]Inspect: agntspace agents patch {attempt_id}  |  "
            f"Approve: agntspace agents approve {approval_id}  |  "
            f"Deny: agntspace agents deny {approval_id}[/dim]"
        )


@agents_app.command("apply-patch")
def agent_execution_apply_patch(
    attempt_id: str = typer.Argument(..., help="Attempt with an approved staged patch"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip the interactive confirmation"),
) -> None:
    """Apply one exact owner-approved patch through the fenced host writer."""
    if not _check_server(_get_base_url()):
        raise typer.Exit(1)
    if not yes and not typer.confirm(
        "Apply the exact approved files? Owner edits or stale isolation will stop safely."
    ):
        console.print("[yellow]Apply cancelled.[/yellow]")
        return
    result = _post(
        f"/api/agent-executions/{attempt_id}/patch-proposal/apply",
        {},
    )
    proposal = result.get("proposal") or {}
    state = str(proposal.get("state") or "unknown")
    if state != "applied":
        console.print(f"[red]Patch was not applied:[/red] {_console_safe(state)}")
        raise typer.Exit(1)
    console.print(
        f"[green]Applied[/green] {_console_safe(attempt_id)}  "
        f"[dim]{_console_safe(str(proposal.get('manifest_sha256') or ''))}[/dim]"
    )


def _agent_execution_approval(approval_id: str) -> dict:
    data = _get("/api/agent-executions/approvals/pending")
    matches = [item for item in data.get("items", []) if item.get("approval_id") == approval_id]
    if len(matches) != 1:
        console.print(f"[red]Pending approval not found:[/red] {_console_safe(approval_id)}")
        raise typer.Exit(1)
    return matches[0]


@agents_app.command("approvals")
def agent_execution_approvals() -> None:
    """Show exact actions waiting for the owner's approval or denial."""
    if not _check_server(_get_base_url()):
        raise typer.Exit(1)
    items = _get("/api/agent-executions/approvals/pending").get("items", [])
    if not items:
        console.print("[dim]No agent actions need approval.[/dim]")
        return
    for item in items:
        console.print(f"[bold]{_console_safe(item['approval_id'])}[/bold]  {_console_safe(item['operation'])}")
        console.print_json(data=item.get("payload") or {})
        console.print(
            f"[dim]Approve: agntspace agents approve {item['approval_id']}  |  "
            f"Deny: agntspace agents deny {item['approval_id']}[/dim]"
        )


def _agent_execution_decide(approval_id: str, *, approved: bool) -> None:
    if not _check_server(_get_base_url()):
        raise typer.Exit(1)
    item = _agent_execution_approval(approval_id)
    _post(
        f"/api/agent-executions/approval-decisions/{approval_id}",
        {
            "attempt_id": item["attempt_id"],
            "operation": item["operation"],
            "payload": item.get("payload") or {},
            "policy_revision": item["policy_revision"],
            "approved": approved,
        },
    )
    console.print(f"[green]{'Approved' if approved else 'Denied'}[/green] {approval_id}")


@agents_app.command("approve")
def agent_execution_approve(approval_id: str = typer.Argument(...)) -> None:
    """Approve exactly one currently pending action by ID."""
    _agent_execution_decide(approval_id, approved=True)


@agents_app.command("deny")
def agent_execution_deny(approval_id: str = typer.Argument(...)) -> None:
    """Deny exactly one currently pending action by ID."""
    _agent_execution_decide(approval_id, approved=False)




# ═══════════════════════════════════════════
# Routines — recurring tasks an agent carries out (Rule 8 twin of /routines, bots A3)
# ═══════════════════════════════════════════

routines_app = typer.Typer(help="Routines: recurring tasks an agent carries out on a schedule.")
app.add_typer(routines_app, name="routines")


@routines_app.command("list")
def routines_list(
    by_cost: bool = typer.Option(False, "--by-cost", help="Most expensive first (LLM spend over the last 7 days)"),
) -> None:
    """List every routine (true total), with its LLM spend over the last 7 days and its weekly cap."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _get("/api/routines", {"sort": "cost"} if by_cost else None)
    items = data.get("items", []) if isinstance(data, dict) else []
    table = Table(title=f"Routines ({data.get('total', len(items)) if isinstance(data, dict) else len(items)})")
    for col in ("Name", "Label", "Agent", "Runtime", "Schedule", "Posts", "7 days", "Cap", "Enabled", "Next run", "Last result"):
        table.add_column(col)
    for r in items:
        week = r.get("week")
        spend = f"${week['cost_usd']:.2f} ({week['calls']} calls)" if isinstance(week, dict) else "unknown"
        cap = f"${r['cap_week_usd']:.2f}" if r.get("cap_week_usd") else "-"
        table.add_row(
            r.get("name", ""), _console_safe(r.get("label", "")), _console_safe(r.get("agent_name", "")),
            ("Jev → subscription" if r.get("execution_mode") == "subscription" and r.get("selection_mode") == "jev" else "subscription" if r.get("execution_mode") == "subscription" else "native"),
            r.get("schedule", ""), "findings" if r.get("notify") == "on_finding" else "always",
            spend, cap,
            "yes" if r.get("enabled") else "no",
            (r.get("next_run") or "-")[:16], r.get("last_result") or "-",
        )
    console.print(table)
    if not items:
        console.print("[dim]No routines yet - create one: agntspace routines create --agent researcher "
                      "--task \"Top 3 competitor changes\" --schedule \"0 8 * * 1\"[/dim]")


@routines_app.command("drafts")
def routines_drafts() -> None:
    """Routine drafts waiting for your decision (an agent's proposal or a recording)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _get("/api/routines/drafts")
    rows = data.get("items", []) if isinstance(data, dict) else []
    if not rows:
        console.print("No drafts waiting.")
        return
    from rich.table import Table

    table = Table(title=f"Routine drafts ({data.get('total', len(rows))})")
    for col in ("id", "agent", "name", "schedule", "steps", "from"):
        table.add_column(col)
    for d in rows:
        table.add_row(str(d.get("id")), str(d.get("agent_key")), _console_safe(str(d.get("name") or d.get("task") or "")[:60]), str(d.get("schedule") or "-"), str(len(d.get("steps") or [])), str(d.get("proposed_by") or "agent"))
    console.print(table)
    console.print("[dim]`agntspace routines try <id>` runs one once (a recorded draft is replayed as a dry run); set a schedule in the app to save it.[/dim]")


@routines_app.command("try")
def routines_try(draft_id: str = typer.Argument(..., help="A draft id from `routines drafts`")) -> None:
    """Run a draft once now. A recorded draft is REPLAYED on the agent's screen as a dry run - it stops before any form is sent or a secret is needed."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    path = f"/api/routines/drafts/{draft_id}/try"
    try:
        data = _post(path, {}, timeout=180)
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 428:
            console.print(f"[yellow]The contract asks for your confirmation:[/yellow] {_console_safe(exc.response.text)}")
            if not typer.confirm("Replay the recorded steps on the agent's screen now?", default=False):
                console.print("Not run.")
                raise typer.Exit(0) from None
            try:
                data = _post(path, {}, timeout=180, headers={"X-Contract-Confirmed": "true"})
            except httpx.HTTPStatusError as exc2:
                console.print(f"[red]Not run:[/red] {_console_safe(exc2.response.text)}")
                raise typer.Exit(1) from None
        else:
            console.print(f"[red]Not run:[/red] {_console_safe(exc.response.text)}")
            raise typer.Exit(1) from None
    if not isinstance(data, dict):
        console.print(_console_safe(str(data)), markup=False, highlight=False)
        return
    if data.get("mode") == "replay":
        console.print(f"Dry run on screen {data.get('screen_id')}: {data.get('done')}/{data.get('total')} step(s) done" + (" - completed" if data.get("completed") else " - stopped"))
        for r in data.get("steps") or []:
            mark = "ok" if r.get("status") == "done" else str(r.get("status"))
            console.print(f"  {int(r.get('index', 0)) + 1:>3}. [{mark}] {_console_safe(str(r.get('step')))}" + (f"  - {_console_safe(str(r.get('detail')))}" if r.get("detail") else ""), markup=False, highlight=False)
        return
    console.print(f"Ran once: {data.get('cron_status') or data.get('status') or 'ok'}")


@routines_app.command("create")
def routines_create(
    agent: str = typer.Option(..., "--agent", "--bot", help="Agent key, e.g. researcher (--bot is kept as an alias)"),
    task: str = typer.Option(..., "--task", help="What the agent should do each time"),
    schedule: str = typer.Option("0 8 * * 1-5", "--schedule", help="Cron expression or 'every 2h'"),
    label: str = typer.Option("", "--label", help="Short name"),
    deliver: str = typer.Option("observations", "--deliver", help="'observations' or 'channel:' / 'channel:telegram'"),
    notify: str = typer.Option("", "--notify", help="'always' (default) or 'on_finding': post only when a run finds something"),
    cap: float | None = typer.Option(None, "--cap", help="Most it may spend on LLM calls in 7 days, in dollars"),
    runtime: str = typer.Option("native", "--runtime", help="native or subscription"),
    target: str = typer.Option("", "--target", help="Verified runtime: target (required for subscription)"),
    selection: str = typer.Option("manual", "--selection", help="manual or jev"),
    project: str = typer.Option("general", "--project", help="Project scope for subscription work"),
    share_project_memory: bool = typer.Option(False, "--share-project-memory"),
    share_chat_memory: bool = typer.Option(False, "--share-chat-memory"),
    allow_project_recall: bool = typer.Option(False, "--allow-project-recall"),
) -> None:
    """Create a routine for an agent (confirm-tier create_automation)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        data = _post("/api/routines", {
            "agent_key": agent, "task": task, "schedule": schedule, "label": label, "deliver_to": deliver, "notify": notify,
            "cap_week_usd": cap,
            "execution_mode": runtime, "target_id": target, "selection_mode": selection,
            "project_id": project, "share_project_memory": share_project_memory,
            "share_chat_memory": share_chat_memory, "allow_project_recall": allow_project_recall,
        })
    except httpx.HTTPStatusError as exc:
        detail = exc.response.json().get("detail", exc.response.text) if exc.response.headers.get("content-type", "").startswith("application/json") else exc.response.text
        console.print(f"[red]Not created:[/red] {_console_safe(str(detail))}")
        raise typer.Exit(1) from None
    console.print(f"[green]Created:[/green] {data.get('job_name')} ({data.get('schedule')}) - thread {data.get('conversation_id')}")


@routines_app.command("edit")
def routines_edit(
    name: str = typer.Argument(..., help="Routine name (from `agntspace routines list`)"),
    task: str | None = typer.Option(None, "--task", help="New task text"),
    schedule: str | None = typer.Option(None, "--schedule", help="Cron expression or 'every 2h'"),
    label: str | None = typer.Option(None, "--label", help="New short name"),
    deliver: str | None = typer.Option(None, "--deliver", help="'observations' or 'channel:' / 'channel:telegram'"),
    notify: str | None = typer.Option(None, "--notify", help="'always' or 'on_finding' (post only when a run finds something)"),
    cap: float | None = typer.Option(None, "--cap", help="Most it may spend on LLM calls in 7 days, in dollars; 0 removes the cap"),
    runtime: str | None = typer.Option(None, "--runtime", help="native or subscription"),
    target: str | None = typer.Option(None, "--target", help="Verified runtime: target"),
    selection: str | None = typer.Option(None, "--selection", help="manual or jev"),
    project: str | None = typer.Option(None, "--project", help="Project scope"),
    share_project_memory: bool | None = typer.Option(None, "--share-project-memory/--no-share-project-memory"),
    share_chat_memory: bool | None = typer.Option(None, "--share-chat-memory/--no-share-chat-memory"),
    allow_project_recall: bool | None = typer.Option(None, "--allow-project-recall/--no-project-recall"),
) -> None:
    """Change a saved routine. Each changed field is a correction the agent's next run reads back."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    body = {k: v for k, v in {
        "task": task, "schedule": schedule, "label": label, "deliver_to": deliver, "notify": notify, "cap_week_usd": cap,
        "execution_mode": runtime, "target_id": target, "selection_mode": selection,
        "project_id": project, "share_project_memory": share_project_memory,
        "share_chat_memory": share_chat_memory, "allow_project_recall": allow_project_recall,
    }.items() if v is not None}
    if not body:
        console.print("[yellow]Nothing to change:[/yellow] pass a content, schedule, delivery, cap or runtime option.")
        raise typer.Exit(1)
    import httpx
    try:
        data = _patch(f"/api/routines/{name}", body)
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not changed:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    posts = "only when a run finds something" if data.get("notify") == "on_finding" else "every run"
    console.print(f"[green]Changed:[/green] {data.get('name')} ({data.get('schedule')}) - posts {posts}")


def _routine_verb(name: str, verb: str) -> None:
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        data = _delete(f"/api/routines/{name}") if verb == "delete" else _post(f"/api/routines/{name}/{verb}")
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Failed:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    console.print(f"[green]{verb}:[/green] {data}")


@routines_app.command("run")
def routines_run(name: str = typer.Argument(..., help="Routine name (rt-...)")) -> None:
    """Run a routine now (next_run is not advanced)."""
    _routine_verb(name, "run")


@routines_app.command("enable")
def routines_enable(name: str = typer.Argument(...)) -> None:
    """Enable a routine."""
    _routine_verb(name, "enable")


@routines_app.command("disable")
def routines_disable(name: str = typer.Argument(...)) -> None:
    """Pause a routine."""
    _routine_verb(name, "disable")


@routines_app.command("delete")
def routines_delete(name: str = typer.Argument(...)) -> None:
    """Delete a routine (its thread and history stay)."""
    _routine_verb(name, "delete")


@routines_app.command("history")
def routines_history(name: str = typer.Argument(...), limit: int = typer.Option(20, "--limit")) -> None:
    """Run history for a routine (true total)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _get(f"/api/routines/{name}/history", {"limit": limit})
    items = data.get("items", []) if isinstance(data, dict) else []
    total = data.get("total", len(items)) if isinstance(data, dict) else len(items)
    table = Table(title=f"{name} - runs (showing {len(items)} of {total})")
    for col in ("Started", "Status", "Result"):
        table.add_column(col)
    for h in items:
        table.add_row((h.get("started_at") or "")[:19], h.get("status", ""), _console_safe((h.get("result") or "")[:120]))
    console.print(table)


@routines_app.command("today")
def routines_today() -> None:
    """Today's runs of every scheduled job (your routines and the system's own) and what runs next."""
    from datetime import datetime
    from zoneinfo import ZoneInfo

    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _get("/api/routines/today")
    try:
        zone = ZoneInfo(str(data.get("timezone") or "UTC"))
    except Exception:  # noqa: BLE001 — an unknown zone name reads as UTC rather than failing the listing
        zone = ZoneInfo("UTC")

    def _local(iso: str | None, with_day: bool = False) -> str:
        if not iso:
            return ""
        moment = datetime.fromisoformat(str(iso).replace("Z", "+00:00")).astimezone(zone)
        return moment.strftime("%Y-%m-%d %H:%M" if with_day else "%H:%M")

    counts = data.get("counts") or {}
    done = ", ".join(f"{counts[k]} {k.replace('_', ' ')}" for k in ("done", "failed", "needs_you", "running", "missed") if counts.get(k))
    head = f"Today, {data.get('day')} ({data.get('timezone')}): {done or 'nothing has run yet'}."
    nxt = data.get("next")
    if nxt:
        also = f" and {nxt['also']} more" if nxt.get("also") else ""
        head += f" Next: {nxt['label']}{also}, {_local(nxt['at'], with_day=True)}."
    console.print(_console_safe(head), markup=False, soft_wrap=True)
    for item in data.get("items", []):
        who = item.get("agent_name") or ("system" if item.get("kind") == "job" else "")
        runs = ", ".join(f"{_local(r['at'])} {r['status'].replace('_', ' ')}" for r in item.get("runs", []))
        if item.get("queued"):
            when = "due now"
        elif item.get("next_run"):
            more = f" (+{item['more_today']} more today)" if item.get("more_today") else ""
            when = f"next {_local(item['next_run'], with_day=not item.get('next_today'))}{more}"
        else:
            when = "removed" if item.get("removed") else "paused"
        line = f"[{item.get('state', '').replace('_', ' ')}] {item.get('label')} ({who})"
        line += f" - today: {runs}" if runs else ""
        console.print(_console_safe(f"{line} - {when}"), markup=False, soft_wrap=True)
    console.print(f"{data.get('today', 0)} of {data.get('total', 0)} scheduled jobs have something today.", markup=False)


# ═══════════════════════════════════════════
# Workspace + run — an agent's working directory and the agent shell's human twin (bots B1, Rule 8)
# ═══════════════════════════════════════════

# ── computer (bots B2, 2026-09-03) — the agent's browser from the console ─
# Same routes Settings → Computer and the dock use; same ONE status
# aggregation the computer_status tool reads (Rule 8 + Rule 25 shared path).

access_app = typer.Typer(help="Access tokens: the credential another machine presents to this AgntSpace (remote access). Loopback needs none.")
app.add_typer(access_app, name="access-token")


@access_app.command("create")
def access_token_create_cli(
    name: str = typer.Option("", "--name", "-n", help="A label: which machine or person holds it"),
    scope: str = typer.Option("full", "--scope", help="full | read_only (read-only cannot change anything or open live streams)"),
) -> None:
    """Mint an access token on THIS node. The value is shown once; paste it on the other machine (`agntspace remote set` there, or the sign-in page)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        data = _post("/api/access/tokens", {"name": name, "scope": scope})
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not minted:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    console.print(f"Access token ({data.get('scope')}) for {_console_safe(str(data.get('name') or 'unnamed'))} - id {data.get('id')}")
    console.print("Save it now; it is not retrievable later:")
    console.print(f"  {data.get('raw_token')}", markup=False, highlight=False)
    https_url = ""
    try:
        tls = _get("/api/access/tls")
        https_url = str(tls.get("https_url") or "") if isinstance(tls, dict) and tls.get("enabled") else ""
    except Exception:  # noqa: BLE001 — the hint is best-effort
        https_url = ""
    if https_url:
        console.print(f"On the other machine: agntspace remote set {https_url} --token <the value> --fetch-ca")
    else:
        console.print("On the other machine: agntspace remote set https://<this-host>:8443 --token <the value> --fetch-ca")
        console.print("  (this node does not serve TLS to remote peers yet: agntspace tls issue --san <its name or IP>)")


@access_app.command("list")
def access_token_list_cli() -> None:
    """The node's access tokens (never the secrets) and the live remote sessions."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _get("/api/access/tokens")
    rows = data.get("tokens", []) if isinstance(data, dict) else []
    from rich.table import Table

    table = Table(title=f"Access tokens ({data.get('total', len(rows))})")
    for col in ("id", "name", "scope", "created", "last used", "state"):
        table.add_column(col)
    for r in rows:
        table.add_row(str(r.get("id")), _console_safe(str(r.get("name") or "")), str(r.get("scope")), str(r.get("created_at") or "")[:19], str(r.get("last_used_at") or "never")[:19], "revoked" if r.get("revoked") else "live")
    console.print(table)
    sessions = _get("/api/access/sessions")
    srows = sessions.get("sessions", []) if isinstance(sessions, dict) else []
    console.print(f"Live remote sessions: {sessions.get('total', len(srows)) if isinstance(sessions, dict) else len(srows)}")
    for s in srows:
        console.print(f"  {s.get('id')}  token {s.get('token_id')}  {s.get('scope')}  last seen {str(s.get('last_seen_at') or '')[:19]}  {_console_safe(str(s.get('user_agent') or ''))[:60]}")


@access_app.command("revoke")
def access_token_revoke_cli(token_id: str = typer.Argument(..., help="The token id from `access-token list`")) -> None:
    """Revoke a token; every session it opened ends with it."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        data = _delete(f"/api/access/tokens/{token_id}")
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not revoked:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    console.print(f"Token {token_id}: {'revoked' if data.get('revoked') else 'was already revoked'}; {data.get('sessions_closed', 0)} session(s) ended.")


tls_app = typer.Typer(help="This node's HTTPS for remote access without a proxy: the names on its certificate, its address, its CA and fingerprint (Settings → Security → Remote access from the console).")
app.add_typer(tls_app, name="tls")


def _print_tls_status(data: dict) -> None:
    cert = data.get("certificate") or {}
    listener = data.get("listener") or {}
    enabled = bool(data.get("enabled"))
    console.print(f"Serving TLS to remote peers: {'yes' if enabled else 'no (loopback names only)'}")
    console.print(f"  Names      : {', '.join(data.get('names') or []) or '-'}")
    console.print(f"  Address    : {data.get('https_url') or '-'}")
    if listener:
        console.print(f"  Listener   : {'running' if listener.get('running') else 'NOT running'} on {listener.get('host')}:{listener.get('port')}")
    else:
        console.print("  Listener   : not reported (headless process or not started)")
    console.print(f"  Expires    : {cert.get('not_valid_after') or '-'}")
    _print_verbatim(f"  CA SHA-256 : {cert.get('ca_fingerprint_sha256') or '-'}")
    console.print(f"  CA file    : {cert.get('ca_path') or '-'}")
    console.print("  Others trust the CA first: download it from <address>/api/access/ca.crt or `agntspace tls ca`, compare the fingerprint, then sign in.")


@tls_app.command("status")
def tls_status_cli() -> None:
    """Does this node serve HTTPS to remote peers, under which names, with which CA?"""
    import httpx
    try:
        data = _get("/api/access/tls")
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]{exc.response.status_code}:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    except httpx.ConnectError:
        console.print(f"[red]Cannot reach {_get_base_url()}[/red]")
        raise typer.Exit(1) from None
    if isinstance(data, dict):
        _print_tls_status(data)


@tls_app.command("issue")
def tls_issue_cli(
    san: str = typer.Option("", "--san", help="Comma-separated hostnames / IPs this node is reached by, e.g. nas.local,192.168.1.10"),
    clear: bool = typer.Option(False, "--clear", help="Loopback names only again: stop serving TLS to remote peers"),
) -> None:
    """Issue the certificate for the names this node is reached by, and serve it at once (no restart)."""
    import httpx
    if not san.strip() and not clear:
        console.print("[red]Give --san <names> or --clear.[/red]")
        raise typer.Exit(2)
    names = [] if clear else [n.strip() for n in san.split(",") if n.strip()]
    try:
        data = _put("/api/access/tls", {"names": names})
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not issued:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    except httpx.ConnectError:
        console.print(f"[red]Cannot reach {_get_base_url()}[/red]")
        raise typer.Exit(1) from None
    if not isinstance(data, dict):
        return
    _print_tls_status(data)
    if data.get("enabled"):
        console.print(f"\nGive people: {data.get('https_url')}")
        console.print(f"On another machine's CLI: agntspace remote set {data.get('https_url')} --token <a token from `agntspace access-token create`> --fetch-ca")
        if data.get("restarted") is False:
            console.print("[yellow]The listener was not restarted in this process; the new certificate is served after the next start.[/yellow]")


@tls_app.command("ca")
def tls_ca_cli(
    out: str = typer.Option("agntspace-ca.crt", "--out", "-o", help="Where to write the CA (PEM)"),
) -> None:
    """Save this node's certificate authority to a file, with its fingerprint."""
    import httpx

    from agntspace.infra.tls import fingerprint_sha256
    base = _get_base_url()
    try:
        resp = httpx.get(f"{base}/api/access/ca.crt", timeout=10, headers=_auth_headers(), verify=_http_verify())
        resp.raise_for_status()
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]{exc.response.status_code}:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    except httpx.ConnectError:
        console.print(f"[red]Cannot reach {base}[/red]")
        raise typer.Exit(1) from None
    target = Path(out).expanduser()
    target.write_bytes(resp.content)
    console.print(f"CA written to {target}")
    _print_verbatim(f"  SHA-256 {fingerprint_sha256(resp.content)}")


remote_app = typer.Typer(help="The node this CLI talks to. By default: this machine (loopback, no credential). `remote pair <link>` joins another AgntSpace with the code it shows; `remote set` does the same with an access token minted THERE.")
app.add_typer(remote_app, name="remote")


@remote_app.command("set")
def remote_set_cli(
    url: str = typer.Argument(..., help="The node's URL, e.g. https://nas.local:8443 (its own HTTPS listener) or through its reverse proxy"),
    token: str = typer.Option("", "--token", "-t", help="An access token minted on that node (prompted, hidden, when omitted)"),
    ca: str = typer.Option("", "--ca", help="PEM file of the node's certificate authority (its fingerprint: `agntspace tls status` on the node)"),
    fetch_ca: bool = typer.Option(False, "--fetch-ca", help="Download the node's CA over an UNVERIFIED connection (trust on first use) and print its fingerprint for you to compare"),
) -> None:
    """Point this CLI at a remote node. The token goes to the encrypted credential store, never to config.toml; the CA path goes to [client] ca_cert. Simpler: `agntspace remote pair <link>` with the code the node shows."""
    if ca and fetch_ca:
        console.print("[red]Give --ca <file> or --fetch-ca, not both.[/red]")
        raise typer.Exit(2)
    value = token.strip() or typer.prompt("Access token", hide_input=True).strip()
    if not value:
        console.print("[red]A token is required.[/red]")
        raise typer.Exit(2)
    clean = url.strip().rstrip("/")
    if "://" not in clean:
        clean = "http://" + clean

    ca_path = ""
    if fetch_ca:
        import httpx
        try:
            # verify=False on purpose: this is the ONE unverified request, and its
            # whole point is to obtain the CA that verifies every later one. The
            # fingerprint is printed so the person can compare it with the node.
            with httpx.Client(verify=False, timeout=15.0) as client:  # noqa: S501
                resp = client.get(f"{clean}/api/access/ca.crt")
            resp.raise_for_status()
        except Exception as exc:  # noqa: BLE001
            console.print(f"[red]Could not download the CA from {clean}/api/access/ca.crt:[/red] {_console_safe(str(exc))}")
            console.print("  Does the node serve TLS? On the node: agntspace tls status")
            raise typer.Exit(1) from None
        target = _remote_ca_target()
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(resp.content)
        ca_path = str(target)
    elif ca:
        ca_path = str(Path(ca).expanduser().resolve())
        if not Path(ca_path).is_file():
            console.print(f"[red]No such file:[/red] {ca_path}")
            raise typer.Exit(2)
    if ca_path:
        from agntspace.infra.tls import fingerprint_sha256
        try:
            fp = fingerprint_sha256(Path(ca_path).read_bytes())
        except Exception as exc:  # noqa: BLE001
            console.print(f"[red]{ca_path} is not a PEM certificate:[/red] {_console_safe(str(exc))}")
            raise typer.Exit(2) from None
        console.print(f"CA trusted for this node: {ca_path}")
        _print_verbatim(f"  SHA-256 {fp}")
        console.print("  Compare it with `agntspace tls status` on the node before relying on it (trust on first use).")

    _adopt_remote_node(clean, value, ca_path)


def _remote_ca_target() -> Path:
    """Where a fetched remote CA lives: ONE file per app home — this CLI talks
    to one node at a time, and `remote clear` forgets it."""
    from agntspace.infra.config import app_home

    return app_home() / "remote-ca.crt"


def _adopt_remote_node(clean: str, token: str, ca_path: str) -> None:
    """Point every later `agntspace` command at ``clean``: the CA path (when
    there is one) and the URL to ``[client]`` in config.toml, the token to the
    encrypted store (never config.toml — Rule 7), then one probe with the
    values just written. Shared by `remote set` and `remote pair`."""
    import os as _os

    from agntspace.infra.config import get_settings
    from agntspace.infra.credentials import CredentialStore
    from agntspace.infra.settings_service import SettingsService

    svc = SettingsService(get_settings().config_path)
    if ca_path:
        svc.set_value("client", "ca_cert", ca_path)
    svc.set_value("client", "url", clean)
    CredentialStore.default().set("client:remote", {"token": token, "url": clean})
    console.print(f"Remote node set: {clean} (token stored encrypted). Every `agntspace` command now talks to it; `agntspace remote clear` returns to this machine.")
    if not clean.startswith("https://"):
        console.print("[yellow]! Plain http: the token travels unencrypted on that network, and a node that serves TLS itself refuses it. Use its https:// address (agntspace tls status on the node), its reverse proxy, or a VPN.[/yellow]")

    # Probe with the values just written (get_settings() may be cached in this process).
    _os.environ["AGNTSPACE_URL"] = clean
    _os.environ["AGNTSPACE_TOKEN"] = token
    if ca_path:
        _os.environ["AGNTSPACE_CA_CERT"] = ca_path
    import httpx
    try:
        data = _get("/api/access/session")
        if isinstance(data, dict):
            console.print(f"  Node answered: authenticated={data.get('authenticated')} scope={data.get('scope') or '-'}")
    except httpx.HTTPStatusError as exc:
        console.print(f"[yellow]{exc.response.status_code}:[/yellow] {_console_safe(exc.response.text)}")
    except httpx.ConnectError as exc:
        msg = str(exc)
        if "CERTIFICATE_VERIFY_FAILED" in msg or "certificate" in msg.lower():
            console.print("[red]The node's certificate is not trusted here.[/red] Re-run with --fetch-ca (then compare the fingerprint with `agntspace tls status` on the node) or --ca <its ca.crt>.")
        else:
            console.print(f"[yellow]Could not reach {clean} right now:[/yellow] {_console_safe(msg)}")


def _response_detail(resp: object) -> str:
    """The server's ``detail`` sentence from an error response, else its text."""
    try:
        body = resp.json()  # type: ignore[attr-defined]
        if isinstance(body, dict) and body.get("detail"):
            return str(body["detail"])
    except Exception:  # noqa: BLE001
        pass
    return str(getattr(resp, "text", "") or "")[:400]


@remote_app.command("pair")
def remote_pair_cli(
    link_or_code: str = typer.Argument(..., help="The pairing link from the QR / the modal on the node (https://nas.local:8443/pair#CODE&fp=...), or the code alone (XXXX-XXXX) with --node"),
    node: str = typer.Option("", "--node", help="The node's address when giving a bare code, e.g. https://nas.local:8443 — the address shown beside the code"),
    fingerprint: str = typer.Option("", "--fingerprint", help="The node CA's SHA-256 (or a prefix of it) as shown beside the code; a link carries it itself. Without one, a typed code over https trusts the certificate the node presents."),
    label: str = typer.Option("", "--label", "-l", help="What the node calls this device in its token list (default: this machine's name)"),
) -> None:
    """Pair this CLI with a node using the code it shows (Settings → Security → Remote access → Pair a device). One command: the node's certificate authority is fetched and checked against the fingerprint the link carries, the code is redeemed over that verified connection, and the token and CA are stored — every later `agntspace` command talks to that node."""
    import asyncio
    import socket

    from agntspace.security.pairing_client import PairRefused, pair_with_node
    from agntspace.security.pairing_devices import format_code, normalize_code

    device_label = label.strip() or (socket.gethostname() or "").strip() or "cli"
    try:
        outcome = asyncio.run(pair_with_node(link_or_code, node=node.strip() or None, fingerprint=fingerprint.strip() or None, label=device_label, device_kind="cli"))
    except PairRefused as exc:
        if exc.code == "needs_node":
            console.print("[red]A bare code needs --node <address>[/red] — the address shown beside the code on the node (or give the whole link).")
            raise typer.Exit(2) from None
        if exc.code == "bad_link":
            console.print(f"[red]{_console_safe(str(exc))}[/red]")
            raise typer.Exit(2) from None
        if exc.code == "refused":
            console.print(f"[red]Pairing refused ({exc.detail.get('status')}):[/red] {_console_safe(str(exc))}", soft_wrap=True)
        else:
            console.print(f"[red]{_console_safe(str(exc))}[/red]", soft_wrap=True)
            if exc.detail.get("presented"):
                _print_verbatim(f"  Presented: {exc.detail['presented']}")
        raise typer.Exit(1) from None
    ca_path = ""
    if outcome.ca_pem:
        if outcome.trusted_on_first_use:
            console.print(f"[yellow]! No fingerprint to check against (a typed code). Trusting the certificate {outcome.url} presented. Compare its fingerprint with the one shown beside the code on the node; --fingerprint <it> makes this command check for you.[/yellow]", soft_wrap=True)
            _print_verbatim(f"  SHA-256 {outcome.ca_fingerprint}")
        target = _remote_ca_target()
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(outcome.ca_pem.encode("utf-8"))
        ca_path = str(target)
    console.print(f"Paired as '{outcome.label}' ({outcome.scope}) with {outcome.url} — code {format_code(normalize_code(link_or_code.split('#', 1)[1].split('&', 1)[0] if '#' in link_or_code else link_or_code))} is now used up.", soft_wrap=True)
    _adopt_remote_node(outcome.url, outcome.token, ca_path)


@remote_app.command("status")
def remote_status_cli() -> None:
    """Where this CLI is pointed, and whether that node accepts its credential."""
    base = _get_base_url()
    has_token = bool(_auth_headers())
    verify = _http_verify()
    console.print(f"Node: {base}  credential: {'yes' if has_token else 'none (loopback needs none)'}  CA: {verify if isinstance(verify, str) else 'system trust store'}")
    if isinstance(verify, str):
        try:
            from agntspace.infra.tls import fingerprint_sha256

            _print_verbatim(f"  CA SHA-256 {fingerprint_sha256(Path(verify).read_bytes())}")
        except Exception as exc:  # noqa: BLE001
            console.print(f"  [yellow]CA file unreadable:[/yellow] {_console_safe(str(exc))}")
    import httpx
    try:
        data = _get("/api/access/session")
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]{exc.response.status_code}:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    except httpx.ConnectError:
        console.print(f"[red]Cannot reach {base}[/red]")
        raise typer.Exit(1) from None
    if isinstance(data, dict):
        console.print(f"  required: {data.get('required')}  authenticated: {data.get('authenticated')}  via: {data.get('via') or '-'}  scope: {data.get('scope') or '-'}")


@remote_app.command("clear")
def remote_clear_cli() -> None:
    """Forget the remote node; talk to this machine again."""
    from agntspace.infra.config import get_settings
    from agntspace.infra.credentials import CredentialStore
    from agntspace.infra.settings_service import SettingsService

    svc = SettingsService(get_settings().config_path)
    svc.set_value("client", "url", "")
    svc.set_value("client", "ca_cert", "")
    CredentialStore.default().delete("client:remote")
    console.print("Remote node cleared; commands talk to this machine.")


computer_app = typer.Typer(help="The agent's computer: its browser runtime, screens and signed-in sites (Settings → Computer from the console).")
app.add_typer(computer_app, name="computer")


node_app = typer.Typer(help="This machine as the node other devices connect to (remote-node program): a measured preflight, and the switch that makes the next start listen on the network.")
app.add_typer(node_app, name="node")
node_app.add_typer(backup_app, name="backup")


@node_app.command("preflight")
def node_preflight_cli() -> None:
    """Can this machine be my node? Measured — memory, disk, GPU, local model, listening, TLS, names, keep-awake — with a verdict in words. Exit 1 when it cannot yet."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx

    try:
        data = _get("/api/node/preflight", timeout=30)
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not available:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    verdict = data.get("verdict") or {}
    ready = bool(verdict.get("ready"))
    console.print(f"[{'green' if ready else 'yellow'}]{_console_safe(str(verdict.get('summary') or ''))}[/{'green' if ready else 'yellow'}]", soft_wrap=True)
    if verdict.get("llm"):
        console.print(f"  {_console_safe(str(verdict['llm']))}", soft_wrap=True)
    glyph = {"ok": "[ OK ]", "warn": "[WARN]", "fail": "[FAIL]", "info": "[info]"}
    for c in data.get("checks") or []:
        # markup=False: Rich reads [FAIL] / [WARN] / [info] as style tags and deletes them.
        console.print(f"{glyph.get(c.get('status'), '[ ?? ]')} {_console_safe(str(c.get('title') or ''))}", soft_wrap=True, markup=False)
        if c.get("detail"):
            console.print(f"       {_console_safe(str(c['detail']))}", soft_wrap=True, markup=False)
        remedy = c.get("remedy") or {}
        if remedy.get("kind") == "auto" and remedy.get("action") == "listen_on_network":
            console.print("       -> agntspace node listen", soft_wrap=True, markup=False)
        elif remedy.get("label"):
            console.print(f"       -> {_console_safe(str(remedy['label']))}" + (f" ({remedy['href']})" if remedy.get('href') else ""), soft_wrap=True, markup=False)
        if c.get("after"):
            console.print(f"       {_console_safe(str(c['after']))}", soft_wrap=True, markup=False)
    if not ready:
        raise typer.Exit(1)


@node_app.command("listen")
def node_listen_cli() -> None:
    """Make the next start listen on the network (every other device then pairs or presents a token). Writes [server] host + allow_remote_bind through the same writer as `init --allow-remote-bind`."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx

    try:
        data = _post("/api/node/listen")
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Refused:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    console.print(f"Listening on the network from the next start: host {data.get('host')} (allow_remote_bind = {str(data.get('allow_remote_bind')).lower()}).")
    if data.get("note"):
        console.print(f"[yellow]{_console_safe(str(data['note']))}[/yellow]", soft_wrap=True)


@node_app.command("move")
def node_move_cli(
    link_or_code: str = typer.Argument(..., help="The node's pairing link (Settings → Security → Remote access → Pair a device there), or the bare code with --node"),
    node: str = typer.Option("", "--node", help="The node's address, for a bare code"),
    fingerprint: str = typer.Option("", "--fingerprint", help="The node CA's fingerprint (or a prefix), for a bare code over https"),
    label: str = typer.Option("", "--label", "-l", help="What the node should call this machine"),
    replace: bool = typer.Option(False, "--replace", help="Replace the node's vault even though it holds a person's data (kept aside there, never deleted)"),
) -> None:
    """Move this vault to a node: pair, look at what the node holds, export (consistent database snapshots, credentials re-keyed under a fresh master key), upload, and park this AgntSpace. Roll back with `agntspace node rollback`."""
    import time as _time

    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx

    try:
        status = _post("/api/node/move/inspect", {"link_or_code": link_or_code, "node": node, "fingerprint": fingerprint, "label": label})
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Could not pair with the node:[/red] {_console_safe(exc.response.text)}", soft_wrap=True)
        raise typer.Exit(1) from None
    remote = (status.get("remote") or {}).get("vault") or {}
    plus = "+" if remote.get("capped") else ""
    console.print(f"Paired with {status.get('node', {}).get('url')}; its vault holds {remote.get('user_files', '?')}{plus} files, {remote.get('journal_days', '?')} journal days, {remote.get('knowledge_bases', '?')} knowledge bases ({'fresh' if remote.get('fresh') else 'lived in'}).", soft_wrap=True)
    if not remote.get("fresh", True) and not replace:
        console.print("[yellow]The node's vault holds a person's data. Re-run with --replace to replace it (it is kept aside there, never deleted).[/yellow]", soft_wrap=True)
        raise typer.Exit(2)
    try:
        _post("/api/node/move", {"replace": replace})
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Could not start the move:[/red] {_console_safe(exc.response.text)}", soft_wrap=True)
        raise typer.Exit(1) from None
    last = ""
    while True:
        job = _get("/api/node/move/status")
        state = str(job.get("state") or "")
        prog = job.get("progress") or {}
        line = f"{state}: {job.get('step') or ''} {prog.get('done', 0)}/{prog.get('total', 0)} {prog.get('unit', '')}"
        if line != last:
            console.print(f"  {line}", soft_wrap=True, markup=False)
            last = line
        if state in ("done", "failed"):
            break
        _time.sleep(1.0)
    if state == "failed":
        console.print(f"[red]The move failed:[/red] {_console_safe(str(job.get('error') or ''))}", soft_wrap=True)
        raise typer.Exit(1)
    console.print(f"[green]Moved.[/green] {job.get('archive_bytes', 0)} bytes went to {job.get('node', {}).get('url')}; it is staged there and becomes the node's vault at ITS next start.", soft_wrap=True)
    console.print(f"Master key (shown once; the node holds it too — keep a copy somewhere safe): {job.get('master_key')}", soft_wrap=True, markup=False)
    console.print("[yellow]This AgntSpace is now parked (no channels, routines or watchers). Restart it here; restart the node; then use it there. Changed your mind: agntspace node rollback.[/yellow]", soft_wrap=True)


@node_app.command("restart")
def node_restart_cli(
    reason: str = typer.Option("cli", "--reason", help="Why (recorded as the restart's intent)"),
) -> None:
    """Ask the running AgntSpace to restart itself, under its supervisor: a staged vault (a move) is applied by the restart, and a new [server] host takes effect. Every process of the stack restarts."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx

    try:
        data = _post("/api/node/restart", {"reason": reason})
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Refused:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    console.print(_console_safe(str(data.get("note") or "Restarting.")), soft_wrap=True, markup=False)


@node_app.command("move-status")
def node_move_status_cli() -> None:
    """Where a move stands (and whether this AgntSpace is parked)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    job = _get("/api/node/move/status")
    console.print(_console_safe(json.dumps({k: v for k, v in job.items() if k != "master_key"}, indent=2, default=str)), markup=False, soft_wrap=True)


@node_app.command("rollback")
def node_rollback_cli() -> None:
    """Un-park this AgntSpace: it owns its vault again at the next start. Stop AgntSpace on the node first."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx

    try:
        data = _post("/api/node/move/rollback")
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Refused:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    console.print(f"Rolled back (was moved to {data.get('moved_to') or '-'}).")
    if data.get("note"):
        console.print(f"[yellow]{_console_safe(str(data['note']))}[/yellow]", soft_wrap=True)


@node_app.command("export")
def node_export_cli(
    out: Path = typer.Argument(..., help="Where to write the move archive (.tar.gz)"),
) -> None:
    """Offline move, step 1: write this vault as a move archive (consistent database snapshots; credentials re-keyed under a fresh master key that is PRINTED ONCE and never stored in the archive). Carry it to the node and run `agntspace node import` there."""
    from agntspace.infra.config import app_home, get_settings
    from agntspace.infra.vault_move import build_export_archive, generate_master_key

    s = get_settings()
    key = generate_master_key()
    last = {"line": ""}

    def report(step: str, done: int, total: int) -> None:
        line = f"  {step} {done}/{total}"
        if line != last["line"]:
            console.print(line, markup=False)
            last["line"] = line

    manifest = build_export_archive(root_dir=Path(s.root_dir), app_home=app_home(), master_key=key, out_path=Path(out).expanduser().resolve(), progress=report)
    console.print(f"[green]Written[/green] {out} — {manifest['files']} files, {len(manifest['databases'])} database snapshots, {manifest['credential_services']} credential entries, {manifest['bytes']} bytes.", soft_wrap=True)
    console.print(f"Master key (shown once — the archive does not contain it): {key}", markup=False, soft_wrap=True)
    console.print("On the node: agntspace node import <the file> --master-key <the key>", markup=False)


@node_app.command("import")
def node_import_cli(
    archive: Path = typer.Argument(..., help="A move archive from `agntspace node export`"),
    master_key: str = typer.Option(..., "--master-key", help="The key `node export` printed"),
    replace: bool = typer.Option(False, "--replace", help="Replace this vault even though it holds a person's data (kept aside, never deleted)"),
) -> None:
    """Offline move, step 2: stage the archive beside this vault; with the server stopped it is applied at once, otherwise at the next start."""
    from agntspace.infra.config import app_home, get_settings
    from agntspace.infra.vault_move import ImportRefused, apply_pending_import, stage_import

    s = get_settings()
    try:
        staged = stage_import(Path(archive).expanduser().resolve(), root_dir=Path(s.root_dir), app_home=app_home(), config_path=Path(s.config_path), master_key=master_key, replace=replace)
    except ImportRefused as exc:
        console.print(f"[yellow]{_console_safe(str(exc))}[/yellow] Re-run with --replace.", soft_wrap=True)
        raise typer.Exit(2) from None
    except ValueError as exc:
        console.print(f"[red]{_console_safe(str(exc))}[/red]", soft_wrap=True)
        raise typer.Exit(1) from None
    console.print(f"Staged at {staged['staged']} ({staged['files']} files).")
    if _check_server(_get_base_url()):
        console.print("[yellow]AgntSpace is running here: the staged vault becomes the vault at the next start — restart it.[/yellow]", soft_wrap=True)
        return
    applied = apply_pending_import(Path(s.config_path), app_home=app_home())
    if applied and applied.get("applied"):
        console.print(f"[green]Applied:[/green] {applied['root_dir']} is the vault now (previous kept at {applied.get('previous') or '-'}); {applied.get('credential_services', 0)} credential entries. Start AgntSpace.", soft_wrap=True)


@computer_app.command("status")
def computer_status_cli() -> None:
    """Browser runtime, owner process, open screens, signed-in sites, sign-in windows."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        data = _get("/api/browser/status")
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not available:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    chromium = data.get("chromium") or {}
    if chromium.get("ok"):
        console.print(f"[green]Chromium ready[/green] {chromium.get('version') or ''}  {_console_safe(str(chromium.get('executable') or ''))}")
    else:
        console.print(f"[red]Browser runtime not ready[/red] ({chromium.get('reason')})")
        if chromium.get("cause"):
            console.print(f"  {_console_safe(str(chromium['cause']))}")
        for r in chromium.get("remedies") or []:
            console.print(f"  - {_console_safe(str(r.get('label', '')))}" + (f": {_console_safe(str(r.get('detail')))}" if r.get("detail") else ""))
    console.print(f"Owner: {'this process' if data.get('owner') else 'the web process'} ({data.get('process_mode') or '?'}); runtime {'running' if data.get('runtime_running') else 'not started'}")
    inst = data.get("install") or {}
    if inst.get("state") not in (None, "idle"):
        console.print(f"Install: {inst.get('state')} {_console_safe(str(inst.get('detail') or ''))}")
    screens = data.get("screens") or []
    console.print(f"Screens: {data.get('screens_total', len(screens))} of {data.get('max_screens') or '?'}")
    for s in screens:
        console.print(f"  {s.get('id')}  {s.get('agent_key')}  {s.get('status')}  {_console_safe(str(s.get('url') or ''))}")
    sites = data.get("sites") or []
    console.print(f"Signed-in sites: {data.get('sites_total', len(sites))}")
    for site in sites:
        flag = "  (needs re-login)" if site.get("needs_relogin") else ""
        console.print(f"  {site.get('host')}  cookies={site.get('cookie_count')}  agents={','.join(site.get('agents') or []) or '-'}  policy={site.get('policy')}  screenshots={site.get('vision')}{flag}")
    for si in data.get("sign_ins") or []:
        console.print(f"Sign-in window open: {si.get('host')} ({si.get('status')})")


@computer_app.command("sites")
def computer_sites_cli() -> None:
    """List signed-in sites with their policy and agents."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        data = _get("/api/browser/sites")
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not listed:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    sites = data.get("sites", []) if isinstance(data, dict) else []
    table = Table(title=f"Signed-in sites ({data.get('total', len(sites))})")
    for col in ("Site", "Since", "Cookies", "Agents", "Policy", "Screenshots", "Re-login"):
        table.add_column(col)
    for site in sites:
        table.add_row(site.get("host", ""), (site.get("signed_in_at") or "")[:10], str(site.get("cookie_count", 0)),
                      ", ".join(site.get("agents") or []) or "-", site.get("policy", ""), site.get("vision", ""), "yes" if site.get("needs_relogin") else "")
    console.print(table)
    if not sites:
        console.print("[dim]No sites signed in. `agntspace computer sign-in <host>` opens a window you drive yourself.[/dim]")


@computer_app.command("catalog")
def computer_catalog_cli() -> None:
    """The sign-in site catalog — the cards Settings → Computer shows; `computer sign-in --site <key>` uses one."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        data = _get("/api/browser/site-catalog")
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Failed:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    rows = data.get("sites") or []
    if not rows:
        console.print("The catalog is empty; `agntspace computer sign-in <host>` works for any site.")
        return
    from rich.table import Table

    table = Table(title=f"Sign-in sites ({data.get('total', len(rows))})")
    for col in ("key", "site", "host", "category", "login page"):
        table.add_column(col)
    for r in rows:
        table.add_row(str(r.get("key")), _console_safe(str(r.get("name") or "")), str(r.get("host")), str(r.get("category")), _console_safe(str(r.get("login_url") or "")))
    console.print(table)
    console.print("[dim]Any other site: `agntspace computer sign-in <host> --url <login page>`.[/dim]")


@computer_app.command("sign-in")
def computer_sign_in_cli(
    host: str = typer.Argument("", help="Site to sign in to, e.g. linkedin.com (or use --site)"),
    site: str = typer.Option("", "--site", "-s", help="A catalog key from `computer catalog` (google, github, …)"),
    agent: list[str] = typer.Option(None, "--agent", "-a", help="Agent key that may use this session (repeat; * = all; default from YAML)"),
    url: str = typer.Option("", "--url", help="Page to open the window on (the site's login page); must be on that host"),
) -> None:
    """Open a HEADED sign-in window on this computer. You sign in; the agent cannot see the window."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    if not host and not site:
        console.print("[red]Give a host or --site <catalog key> (see `agntspace computer catalog`).[/red]")
        raise typer.Exit(2)
    try:
        data = _post("/api/browser/sites/sign-in", {"host": host, "site": site, "agents": list(agent) if agent else None, "start_url": url})
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not opened:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    rec = data.get("sign_in", {}) if isinstance(data, dict) else {}
    console.print(f"Sign-in window opened for {rec.get('host', host)} (id {rec.get('id')}). Sign in there, then close the window.")


@computer_app.command("cancel-sign-in")
def computer_cancel_sign_in_cli(sign_in_id: str = typer.Argument(..., help="The sign-in id printed by `computer sign-in`")) -> None:
    """Close an in-flight sign-in window; nothing is kept."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        data = _delete(f"/api/browser/sites/sign-in/{sign_in_id}")
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not cancelled:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    console.print(f"Sign-in {sign_in_id}: {data.get('status')} (cancelled={data.get('cancelled')})")


@computer_app.command("record")
def computer_record_cli(
    host: str = typer.Argument(..., help="Site the routine works on, e.g. example.com"),
    name: str = typer.Option(..., "--name", "-n", help="Name of the routine draft this recording becomes"),
    agent: str = typer.Option("main", "--agent", "-a", help="Agent the routine will run as (the window opens with that agent's sessions)"),
    task: str = typer.Option("", "--task", help="What the routine is for (defaults to the name)"),
    url: str = typer.Option("", "--url", help="Page to open the window on; must be on that host"),
    wait: bool = typer.Option(True, "--wait/--no-wait", help="Wait for the window to close, then turn the steps into a draft"),
) -> None:
    """Teach by watching: a HEADED window opens on this computer; do the task once, then close the window. What you did becomes a routine DRAFT for the agent. A secret you type is never recorded."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        data = _post("/api/browser/record", {"host": host, "agent_key": agent, "name": name, "task": task, "start_url": url})
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not started:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    rec = data.get("recording", {}) if isinstance(data, dict) else {}
    rid = str(rec.get("id") or "")
    console.print(f"Recording {rid} opened on {rec.get('host', host)} for agent {rec.get('agent_key', agent)}. Do the task in that window, then close it.")
    if not wait:
        console.print(f"Finish with: agntspace computer record-stop {rid}")
        return
    import time as _time
    while True:
        _time.sleep(2)
        try:
            cur = _get(f"/api/browser/record/{rid}")
        except httpx.HTTPStatusError:
            break
        status = str((cur.get("recording") or {}).get("status") or "") if isinstance(cur, dict) else ""
        if status not in ("starting", "recording"):
            break
    _finish_recording(rid)


def _finish_recording(rid: str) -> None:
    import httpx
    try:
        data = _post(f"/api/browser/record/{rid}/stop", {})
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not stopped:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    rec = data.get("recording", {}) if isinstance(data, dict) else {}
    steps = list(rec.get("steps") or [])
    console.print(f"Recording {rid}: {rec.get('status')}, {len(steps)} step(s)" + (" (truncated)" if rec.get("truncated") else "") + (f" - {_console_safe(str(rec.get('error')))}" if rec.get("error") else ""))
    for i, s in enumerate(steps, 1):
        console.print(f"  {i:>3}. {_console_safe(str(s))}", markup=False, highlight=False)
    draft = data.get("draft") if isinstance(data, dict) else None
    if draft:
        console.print(f"Draft {draft.get('id')} created for agent {draft.get('agent_key')}: review it with `agntspace routines drafts`, dry-run it with `agntspace routines try {draft.get('id')}`, then set a schedule and save.")
    else:
        console.print("[yellow]No steps were recorded, so no draft was created.[/yellow]")


@computer_app.command("record-stop")
def computer_record_stop_cli(recording_id: str = typer.Argument(..., help="The id printed by `computer record`")) -> None:
    """End a recording and turn its steps into a routine draft."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    _finish_recording(recording_id)


@computer_app.command("recordings")
def computer_recordings_cli() -> None:
    """The recordings this server process knows about."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    data = _get("/api/browser/recordings")
    rows = data.get("recordings", []) if isinstance(data, dict) else []
    if not rows:
        console.print("No recordings. Start one with `agntspace computer record <host> --name <name>`.")
        return
    from rich.table import Table

    table = Table(title=f"Recordings ({data.get('total', len(rows))})")
    for col in ("id", "name", "host", "agent", "status", "steps", "draft"):
        table.add_column(col)
    for r in rows:
        table.add_row(str(r.get("id")), _console_safe(str(r.get("name") or "")), str(r.get("host")), str(r.get("agent_key")), str(r.get("status")), str(r.get("step_count")), str(r.get("draft_id") or "-"))
    console.print(table)


@computer_app.command("cancel-record")
def computer_cancel_record_cli(recording_id: str = typer.Argument(..., help="The id printed by `computer record`")) -> None:
    """Close a recording window and keep nothing."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        data = _delete(f"/api/browser/record/{recording_id}")
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not cancelled:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    rec = data.get("recording", {}) if isinstance(data, dict) else {}
    console.print(f"Recording {recording_id}: {rec.get('status', 'cancelled')} - nothing kept.")


@computer_app.command("keep-awake")
def computer_keep_awake_cli(state: str = typer.Argument("", help="on | off (omit to show the current state)")) -> None:
    """Keep this computer from dozing off while an agent is working. It cannot keep a closed lid awake - that is the operating system's decision."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    want = state.strip().lower()
    if want and want not in ("on", "off"):
        console.print("[red]Say on or off (or nothing to show the state).[/red]")
        raise typer.Exit(2)
    if want:
        try:
            _put("/api/settings/keep-awake", {"enabled": want == "on"})
        except httpx.HTTPStatusError as exc:
            console.print(f"[red]Not changed:[/red] {_console_safe(exc.response.text)}")
            raise typer.Exit(1) from None
    data = _get("/api/browser/status")
    ka = (data.get("keep_awake") or {}) if isinstance(data, dict) else {}
    holding = ", ".join(f"{v} {k}" for k, v in (ka.get("sources") or {}).items() if v) or "nothing running"
    console.print(f"Keep awake: {'on' if ka.get('enabled') else 'off'} - backend {ka.get('backend')}" + (f" ({_console_safe(str(ka.get('backend_reason')))})" if ka.get('backend') == 'none' and ka.get('backend_reason') else ""))
    console.print(f"  {'Holding now' if ka.get('active') else 'Idle'}: {holding}")
    console.print("  While an agent is working this computer does not doze off; a closed lid is still the operating system's call.")


@computer_app.command("sign-out")
def computer_sign_out_cli(host: str = typer.Argument(..., help="Site to sign out of")) -> None:
    """Forget a site's session in the agent browser (cookies + storage removed, screens on it closed)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        data = _delete(f"/api/browser/sites/{host}")
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not signed out:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    console.print(f"Signed out of {data.get('host', host)}: {data.get('cookies', 0)} cookies, {data.get('origins', 0)} origins removed; screens closed: {len(data.get('screens_closed') or [])}")


@computer_app.command("policy")
def computer_policy_cli(
    host: str = typer.Argument(..., help="Site"),
    policy: str = typer.Option(None, "--policy", help="allow | never"),
    vision: str = typer.Option(None, "--vision", help="cloud | local | text_only"),
    agent: list[str] = typer.Option(None, "--agent", "-a", help="Agent key that may use this session (repeat; * = all)"),
) -> None:
    """Set a site's policy, screenshot policy and agent allowlist."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    body: dict = {}
    if policy is not None:
        body["policy"] = policy
    if vision is not None:
        body["vision"] = vision
    if agent:
        body["agents"] = list(agent)
    if not body:
        console.print("[yellow]Nothing to change — pass --policy, --vision or --agent.[/yellow]")
        raise typer.Exit(1)
    try:
        data = _put(f"/api/browser/sites/{host}/policy", body)
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not saved:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    site = data.get("site", {}) if isinstance(data, dict) else {}
    console.print(f"{site.get('host', host)}: policy={site.get('policy')} screenshots={site.get('vision')} agents={','.join(site.get('agents') or []) or '-'}")


@computer_app.command("screens")
def computer_screens_cli() -> None:
    """List the agent's open browser screens."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        data = _get("/api/browser/screens")
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not listed:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    screens = data.get("screens", []) if isinstance(data, dict) else []
    table = Table(title=f"Screens ({data.get('total', len(screens))})")
    for col in ("Id", "Agent", "Status", "URL", "Idle s", "Blocked"):
        table.add_column(col)
    for s in screens:
        table.add_row(s.get("id", ""), s.get("agent_key", ""), s.get("status", ""), _console_safe(str(s.get("url") or ""))[:80], str(s.get("idle_seconds", "")), str(s.get("blocked_requests", 0)))
    console.print(table)


@computer_app.command("read")
def computer_read_cli(
    url: str = typer.Argument(..., help="Page to open in the agent browser"),
    agent: str = typer.Option("main", "--agent", "-a", help="Acting agent (decides which sessions the screen holds)"),
    screenshot: bool = typer.Option(False, "--screenshot", help="Also describe a screenshot under the site's vision policy"),
    raw: bool = typer.Option(False, "--raw", help="Print the whole JSON result"),
) -> None:
    """Open a page in the agent's browser and print what it read (the human twin of browser_read)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import json as _json

    import httpx
    try:
        data = _post("/api/browser/read", {"url": url, "agent_key": agent, "screenshot": screenshot}, timeout=120)
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not read:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    if raw:
        console.print(_console_safe(_json.dumps(data, indent=2, ensure_ascii=False)), markup=False, highlight=False)
        raise typer.Exit(0)
    console.print(f"[bold]{_console_safe(str(data.get('title') or ''))}[/bold]  {_console_safe(str(data.get('url') or ''))}  (screen {data.get('screen_id')}, agent {data.get('agent_key')})")
    if data.get("login_wall"):
        console.print("[yellow]This page shows a sign-in form — sign in yourself with `agntspace computer sign-in <host>`.[/yellow]")
    console.print(_console_safe(str(data.get("text") or "")), markup=False, highlight=False)
    shot = data.get("screenshot")
    if isinstance(shot, dict):
        if shot.get("ok"):
            console.print(f"\n[bold]Screenshot ({shot.get('model')}):[/bold]\n" + _console_safe(str(shot.get("description") or "")), markup=False, highlight=False)
        else:
            console.print(f"\n[dim]No screenshot description: {shot.get('reason')} — {_console_safe(str(shot.get('message') or ''))}[/dim]")



# ── Bots B3 (2026-09-05): act, submit, handoffs ───────────────────────────


@computer_app.command("act")
def computer_act_cli(
    screen: str = typer.Argument(..., help="Screen id (from `agntspace computer screens`)"),
    kind: str = typer.Argument(..., help="click | hover | type | select | press | scroll"),
    ref: str = typer.Option("", "--ref", "-r", help="Target ref_N (required for click / hover / type / select)"),
    label: str = typer.Option("", "--label", "-l", help="The target's visible text, as you saw it (checked against the element)"),
    text: str = typer.Option("", "--text", help="For type: the text to put in the field"),
    value: str = typer.Option("", "--value", help="For select: the option value or label"),
    key: str = typer.Option("", "--key", help="For press: Enter, Tab, Escape, ArrowDown, …"),
    dy: float = typer.Option(0.0, "--dy", help="For scroll: pixels down (negative = up)"),
    agent: str = typer.Option("main", "--agent", "-a", help="Acting agent"),
) -> None:
    """One act on an agent screen (the human twin of browser_act — you are the approver)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        data = _post("/api/browser/act", {"screen_id": screen, "kind": kind, "ref": ref, "label": label, "text": text,
                                          "value": value, "key": key, "dy": dy, "agent_key": agent, "actor": "user"}, timeout=60)
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not done:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    console.print(f"[green]{kind}[/green] {_console_safe(str(data.get('target') or ref))}  ->  {_console_safe(str(data.get('title') or ''))}  {_console_safe(str(data.get('url') or ''))}")
    if data.get("held_submits"):
        console.print("[yellow]That act tried to send a form; it was held. Use `agntspace computer submit` so the payload is shown first.[/yellow]")
    if data.get("handoff"):
        ho = data["handoff"]
        console.print(f"[yellow]The screen is now yours: {ho.get('kind')} on {ho.get('host')} — finish it in the dock and press Done "
                      f"(or `agntspace computer handoff-done {ho.get('id')}`).[/yellow]")


@computer_app.command("submit")
def computer_submit_cli(
    screen: str = typer.Argument(..., help="Screen id"),
    ref: str = typer.Argument(..., help="A ref_N inside the form (its submit button or a field)"),
    agent: str = typer.Option("main", "--agent", "-a", help="Acting agent"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Send without the interactive payload check"),
) -> None:
    """Preview a form's literal payload, then send it under the request-hold (the human twin of browser_submit)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        prev = _post("/api/browser/submit/preview", {"screen_id": screen, "ref": ref, "agent_key": agent}, timeout=60)
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Cannot preview:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    console.print(_console_safe(str(prev.get("text") or "")), markup=False, highlight=False)
    if not yes and not typer.confirm("Send this form?", default=False):
        console.print("Not sent.")
        raise typer.Exit(0)
    try:
        data = _post("/api/browser/submit", {"screen_id": screen, "ref": ref, "agent_key": agent, "actor": "user"}, timeout=90)
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not sent:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    if data.get("sent"):
        console.print(f"[green]Sent[/green] {data.get('method')} {_console_safe(str(data.get('url') or ''))}  ->  {_console_safe(str(data.get('title') or ''))}")
    else:
        console.print(f"[red]Not sent:[/red] {data.get('reason')} — {_console_safe(str(data.get('message') or ''))}")
    for r in data.get("unexpected") or []:
        console.print(f"[yellow]Blocked:[/yellow] {r.get('method')} {_console_safe(str(r.get('url') or ''))} (not covered by the approval)")
    if data.get("handoff"):
        ho = data["handoff"]
        console.print(f"[yellow]The screen is now yours: {ho.get('kind')} on {ho.get('host')} — finish it in the dock and press Done.[/yellow]")


@computer_app.command("handoffs")
def computer_handoffs_cli(
    pending: bool = typer.Option(False, "--pending", help="Only the ones waiting for you"),
) -> None:
    """Browser steps handed to you (sign-in, CAPTCHA, code, payment, passkey) and how each ended."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        data = _get(f"/api/browser/handoffs?pending={'true' if pending else 'false'}")
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Failed:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    rows = data.get("handoffs") or []
    if not rows:
        console.print("No handoffs." if not pending else "Nothing is waiting for you.")
        return
    from rich.table import Table

    table = Table(title=f"Handoffs ({data.get('pending', 0)} pending of {data.get('total', len(rows))})")
    for col in ("id", "status", "kind", "host", "agent", "screen", "created"):
        table.add_column(col)
    for h in rows:
        table.add_row(str(h.get("id")), str(h.get("status")), str(h.get("kind")), _console_safe(str(h.get("host") or "")),
                      str(h.get("agent_key")), str(h.get("screen_id")), str(h.get("created_at") or "")[:19])
    console.print(table)


@computer_app.command("handoff-done")
def computer_handoff_done_cli(handoff_id: str = typer.Argument(..., help="Handoff id (from `agntspace computer handoffs`)")) -> None:
    """You finished the step: give the screen back to the agent (it learns only that you did)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        data = _post(f"/api/browser/handoffs/{handoff_id}/done", {})
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Failed:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    console.print(f"[green]Done[/green] — screen {data.get('screen', {}).get('id')} is back with the agent.")


@computer_app.command("handoff-cancel")
def computer_handoff_cancel_cli(handoff_id: str = typer.Argument(..., help="Handoff id")) -> None:
    """Give the screen back without finishing the step."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        data = _post(f"/api/browser/handoffs/{handoff_id}/cancel", {})
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Failed:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    console.print(f"Cancelled — screen {data.get('screen', {}).get('id')} is back with the agent.")


workspace_app = typer.Typer(help="Project workspaces: the durable working directory an agent uses (workspace/, downloads/, output/).")
app.add_typer(workspace_app, name="workspace")


def _workspace_browse_path(project: str, area: str, rel: str) -> str:
    rel = rel.replace("\\", "/").strip("/")
    base = f"agntspace-projects/{project}/{area}"
    return f"{base}/{rel}" if rel else base


@workspace_app.command("ls")
def workspace_ls(
    project: str = typer.Argument(..., help="Project slug"),
    path: str = typer.Argument("", help="Sub-path inside the area"),
    area: str = typer.Option("workspace", "--area", help="workspace | downloads | output"),
) -> None:
    """List a project's workspace (same tree the /files browser shows)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        data = _get("/api/vault/browse", {"path": _workspace_browse_path(project, area, path)})
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not listed:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    entries = data.get("entries", []) if isinstance(data, dict) else []
    table = Table(title=f"{data.get('path', '')}  ({len(entries)} entries)")
    for col in ("Name", "Kind", "Size", "Modified"):
        table.add_column(col)
    for e in entries:
        table.add_row(_console_safe(e.get("name", "")), e.get("kind", ""), str(e.get("size", 0)), (e.get("modified") or "")[:19])
    console.print(table)
    if not entries:
        console.print("[dim]Empty. An agent fills it with run_command / workspace_write; you can drop files there from /files.[/dim]")


@workspace_app.command("cat")
def workspace_cat(
    project: str = typer.Argument(..., help="Project slug"),
    path: str = typer.Argument(..., help="File path inside the area"),
    area: str = typer.Option("workspace", "--area", help="workspace | downloads | output"),
) -> None:
    """Print a text file from a project's workspace."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        data = _get("/api/vault/browse/read", {"path": _workspace_browse_path(project, area, path)})
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not read:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    if isinstance(data, dict) and isinstance(data.get("content"), str):
        console.print(_console_safe(data["content"]), markup=False, highlight=False)
        if data.get("truncated"):
            console.print(f"[dim]…truncated (file is {data.get('size', '?')} bytes)[/dim]")
    else:
        console.print(_console_safe(str(data)), markup=False)


@app.command("rea")
def rea_cli(
    action: str = typer.Argument("status", help="status, check, launch, inspect, folder, open, units or decompile"),
    file: str = typer.Option("", help="Filename in the REA Inputs folder for open"),
    index: int = typer.Option(0, help="First unit to list"),
    unit: str = typer.Option("", help="JEB code unit path"),
    item: str = typer.Option("", help="Address or name to decompile"),
    kind: str = typer.Option("method", help="method or type"),
    confirm: bool = typer.Option(False, "--confirm", help="Approve this one local action"),
) -> None:
    """Inspect or operate the local REA installation through the owner-only API."""
    import json
    from urllib.parse import urlsplit

    import httpx

    base = urlsplit(_get_base_url())
    if (base.scheme not in ("http", "https") or base.hostname not in ("localhost", "127.0.0.1", "::1")
            or base.username is not None or base.path or base.query or base.fragment):
        raise typer.BadParameter("Use the local AgntSpace server.")
    # This direct-owner API must never route through a proxy or use a saved remote token.
    host = "[::1]" if base.hostname == "::1" else base.hostname
    origin = f"{base.scheme}://{host}" + (f":{base.port}" if base.port else "")
    try:
        if action == "status":
            response = httpx.get(f"{origin}/api/rea/status", trust_env=False, timeout=10)
        else:
            if not confirm:
                raise typer.BadParameter("Review the action and add --confirm to run it.")
            payload: dict = {"action": action}
            if action == "open":
                payload["file"] = file
            elif action == "units":
                payload["index"] = index
            elif action == "decompile":
                payload.update(item=item, unit=unit, kind=kind)
            response = httpx.post(f"{origin}/api/rea/action", json=payload, timeout=70,
                                  trust_env=False, headers={"X-Contract-Confirmed": "true"})
        response.raise_for_status()
        data = response.json()
    except httpx.HTTPError as exc:
        status = exc.response.status_code if isinstance(exc, httpx.HTTPStatusError) else "offline"
        typer.echo(f"REA request failed ({status}). Check the server and open /rea for details.", err=True)
        raise typer.Exit(1) from None
    typer.echo(json.dumps(data, indent=2))


@app.command("run")
def run_command_cli(
    argv: list[str] = typer.Argument(..., help="Program and arguments, e.g. agntspace run --project boat -- npm test"),
    project: str = typer.Option("", "--project", "-p", help="Project whose workspace/ is the working directory (default: scratch)"),
    timeout: int | None = typer.Option(None, "--timeout", help="Seconds (capped by config)"),
) -> None:
    """Run ONE command in a project workspace through the same confined engine the agent uses (contract: run_command)."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx
    try:
        data = _post("/api/run-command", {"argv": list(argv), "project": project, "timeout_seconds": timeout}, timeout=660)
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]Not run:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    if isinstance(data, dict):
        console.print(f"[dim]$ {_console_safe(data.get('command', ''))}   (in {data.get('cwd', '')})[/dim]")
        if data.get("stdout"):
            console.print(_console_safe(data["stdout"]), markup=False, highlight=False)
        if data.get("stderr"):
            console.print(_console_safe(data["stderr"]), markup=False, highlight=False, style="red")
        status = "timed out" if data.get("timed_out") else f"exit {data.get('exit_code')}"
        console.print(f"[{'green' if data.get('ok') else 'red'}]{status}[/] in {data.get('duration_ms', 0)} ms"
                      + ("  [dim](output truncated)[/dim]" if data.get("truncated") else ""))
        raise typer.Exit(0 if data.get("ok") else 1)


# ── Typed decisions: the TypeSafe (Jev) key (2026-09-21) ──────────────────
# CLI parity (Rule 8) for Settings → LLM → Typed decisions: the same three
# routes, so a console-only user can save, check and test the key.

typesafe_app = typer.Typer(help="The typed-decision provider key (TypeSafe Jev): save it encrypted, see whether one is saved, and test it.")
app.add_typer(typesafe_app, name="typesafe")


def _typesafe_call(fn, *args, **kwargs) -> dict:
    import httpx
    try:
        data = fn(*args, **kwargs)
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]{exc.response.status_code}:[/red] {_console_safe(exc.response.text)}")
        raise typer.Exit(1) from None
    except httpx.ConnectError:
        console.print(f"[red]Cannot reach {_get_base_url()}[/red] — is AgntSpace running?")
        raise typer.Exit(1) from None
    return data if isinstance(data, dict) else {}


@typesafe_app.command("status")
def typesafe_status_cli(
    days: int = typer.Option(7, "--days", help="Window for the per-site call and failure counts."),
) -> None:
    """Is a TypeSafe key saved, what may typed decisions send, and which
    sites are asking? (Shows a key preview, never the key.)"""
    data = _typesafe_call(_get, f"/api/settings/typesafe?window_days={int(days)}")
    if data.get("configured"):
        console.print(f"TypeSafe key saved: {data.get('key_preview')}  (model {data.get('model')})")
    else:
        console.print("No TypeSafe key saved. Save one with: agntspace typesafe set-key")
    tiers = {t.get("id"): t for t in (data.get("tiers") or [])}
    tier = data.get("data_tier")
    if tier:
        label = (tiers.get(tier) or {}).get("label") or tier
        console.print(f"Data tier: {tier} - {label}", markup=False)
        console.print("  Change with: agntspace typesafe set-tier <" + "|".join(tiers) + ">", markup=False)
    sites = data.get("sites") or []
    if not sites:
        console.print("No typed-decision sites are declared (is the typed-decisions policy present?).")
        return
    console.print(f"\nSites (calls / failures over {data.get('window_days', days)} days):")
    for s in sites:
        state = "active" if s.get("active") else f"not asked ({s.get('blocked_by')})"
        console.print(
            f"  {s.get('site'):<26} {s.get('data_class'):<9} {s.get('mode'):<8} "
            f"{s.get('calls', 0):>5} / {s.get('failures', 0):<5} {state} "
            f"(allowed: {s.get('data_tier', tier)})",
            markup=False,
        )
        last = s.get("last_failure")
        if last and last.get("cause"):
            console.print(f"      last failure {last.get('at', '')}: {_console_safe(str(last['cause']))}", markup=False)
    console.print("  Switch one with: agntspace typesafe sites --enable <site> / --disable <site>", markup=False)


@typesafe_app.command("set-tier")
def typesafe_set_tier_cli(
    tier: str = typer.Argument(..., help="public | excerpts | private - what typed decisions may send."),
) -> None:
    """Choose which class of content typed decisions may send to the provider."""
    data = _typesafe_call(_put, "/api/settings/typesafe", {"data_tier": tier.strip().lower()})
    console.print(f"Data tier is now: {data.get('data_tier')}", markup=False)
    refused = [s.get("site") for s in (data.get("sites") or []) if str(s.get("blocked_by", "")).startswith("tier_refused")]
    if refused:
        console.print("  Still refused by this tier: " + ", ".join(refused), markup=False)


@typesafe_app.command("sites")
def typesafe_sites_cli(
    enable: list[str] = typer.Option([], "--enable", help="Site to switch on (repeatable)."),
    disable: list[str] = typer.Option([], "--disable", help="Site to switch off (repeatable)."),
) -> None:
    """Switch individual typed-decision sites on or off."""
    if not enable and not disable:
        console.print("Nothing to change. Pass --enable <site> and/or --disable <site>; see: agntspace typesafe status")
        raise typer.Exit(1)
    data = _typesafe_call(_put, "/api/settings/typesafe", {"enable_sites": list(enable), "disable_sites": list(disable)})
    disabled = data.get("disabled_sites") or []
    console.print("Disabled sites: " + (", ".join(disabled) if disabled else "none"), markup=False)


@typesafe_app.command("configure-site")
def typesafe_configure_site_cli(
    site: str = typer.Argument(..., help="Declared typed-decision site, e.g. model_route."),
    mode: str | None = typer.Option(None, help="primary | shadow | off | inherit"),
    data_tier: str | None = typer.Option(None, help="public | excerpts | private | inherit; only this site."),
) -> None:
    """Choose how one site runs and what it may send; other sites stay unchanged."""
    body: dict = {}
    for key, value in (("site_modes", mode), ("site_data_tiers", data_tier)):
        if value is not None:
            body[key] = {site: None if value == "inherit" else value}
    if not body:
        console.print("Choose --mode and/or --data-tier.")
        raise typer.Exit(1)
    data = _typesafe_call(_put, "/api/settings/typesafe", body)
    row = next(s for s in data["sites"] if s["site"] == site)
    console.print(f"{site}: mode={row['mode']}, data tier={row['data_tier']}, "
                  f"{row['blocked_by'] or 'active'}", markup=False)


@typesafe_app.command("set-key")
def typesafe_set_key_cli(
    clear: bool = typer.Option(False, "--clear", help="Remove the saved key instead."),
) -> None:
    """Save the TypeSafe key into the encrypted store (prompted, never echoed)."""
    if clear:
        data = _typesafe_call(_put, "/api/settings/typesafe", {"api_key": ""})
        console.print("TypeSafe key removed." if not data.get("configured") else "[red]The key is still saved.[/red]")
        return
    # Prompted rather than an argument: a key typed as an argument lands in
    # the shell history in plaintext (Rule 7).
    key = typer.prompt("TypeSafe API key", hide_input=True).strip()
    if not key:
        console.print("[red]No key entered — nothing saved.[/red]")
        raise typer.Exit(1)
    data = _typesafe_call(_put, "/api/settings/typesafe", {"api_key": key})
    console.print(f"Saved: {data.get('key_preview')}. Test it with: agntspace typesafe test")


@typesafe_app.command("test")
def typesafe_test_cli() -> None:
    """Ask Jev two questions about a fixed sentence with the saved key."""
    data = _typesafe_call(_post, "/api/settings/typesafe/test", {}, timeout=60)
    if not data.get("ok"):
        console.print(f"[red]Test failed ({data.get('reason')}):[/red] {_console_safe(str(data.get('error', '')))}")
        if data.get("detail"):
            console.print(f"  {_console_safe(str(data['detail']))}", markup=False)
        raise typer.Exit(1)
    answers = data.get("answers") or {}
    is_true = (answers.get("is_true") or {}).get("probability")
    topic = answers.get("topic") or {}
    console.print(f"The key works - {data.get('model')} answered in {data.get('latency_ms')} ms")
    console.print(f"  Sentence : {data.get('state')}", markup=False)
    console.print(f"  True?    : {is_true}", markup=False)
    console.print(f"  Topic    : {topic.get('choice')} (confidence {topic.get('confidence')})", markup=False)


# ═══════════════════════════════════════════
# TIME REPORTING
# ═══════════════════════════════════════════

time_app = typer.Typer(
    help="Timesheet: hours on projects, sub-projects, tasks, and time codes.",
    invoke_without_command=True,
)
app.add_typer(time_app, name="time")


def _time_ready() -> bool:
    return _check_server(_get_base_url())


def _time_call(method: str, path: str, data: dict | None = None, params: dict | None = None):
    """Call a timesheet route and print its error code instead of a traceback."""
    import httpx

    try:
        if method == "get":
            return _get(path, params)
        if method == "post":
            return _post(path, data)
        if method == "put":
            return _put(path, data)
        return _delete(path)
    except httpx.HTTPStatusError as exc:
        detail: object = ""
        try:
            body = exc.response.json()
            detail = body.get("detail", body)
        except Exception:  # noqa: BLE001
            detail = exc.response.text
        if isinstance(detail, dict):
            console.print(
                f"[red]{detail.get('error', exc.response.status_code)}[/red] "
                f"{detail.get('message', '')}"
            )
        else:
            console.print(f"[red]{exc.response.status_code}[/red] {detail}", markup=False)
        raise typer.Exit(1) from exc


def _print_time_warnings(payload: dict) -> None:
    for warning in payload.get("warnings") or []:
        console.print(f"[yellow]{warning.get('code')}:[/yellow] {warning.get('message')}")


def _print_week(data: dict) -> None:
    title = f"Week {data.get('week_start')} – {data.get('week_end')}"
    if data.get("locked"):
        title += " (submitted)"
    table = Table(title=title)
    table.add_column("Project")
    table.add_column("Sub-project")
    table.add_column("Task")
    table.add_column("Time code")
    table.add_column("Hours", justify="right")
    rows = data.get("rows") or []
    if not rows:
        console.print(f"[dim]No time in {title}.[/dim]")
    else:
        for row in rows:
            table.add_row(
                row.get("project_title") or row.get("project_slug") or "—",
                row.get("subproject_title") or row.get("subproject_slug") or "—",
                row.get("task_title") or row.get("task_slug") or "—",
                row.get("time_code_name") or row.get("time_code") or "",
                str(round(int(row.get("minutes") or 0) / 60, 2)),
            )
        console.print(table)
    totals = data.get("totals") or {}
    bills = totals.get("bill_amount_by_currency") or {}
    if bills:
        rendered = ", ".join(f"{amount} {currency}" for currency, amount in bills.items())
        console.print(f"Bill: {rendered}")
    timer = data.get("timer")
    if timer:
        console.print(f"[green]Timer running[/green] since {timer.get('started_at')} ({timer.get('time_code')})")


@time_app.callback(invoke_without_command=True)
def time_cmd(
    ctx: typer.Context,
    date: str = typer.Option("", "--date", help="Any day in the week to show"),
) -> None:
    """Show one timesheet week."""
    if ctx.invoked_subcommand is not None:
        return
    if not _time_ready():
        raise typer.Exit(1)
    params = {"date": date} if date else None
    _print_week(_time_call("get", "/api/time/week", params=params))


@time_app.command("log")
def time_log_cmd(
    hours: str = typer.Option(..., "--hours", help="1.5, 1:30, 1h30, or 90m"),
    code: str = typer.Option(..., "--code", help="Time code slug or name"),
    project: str = typer.Option("", "--project", help="Project slug or unique title"),
    subproject: str = typer.Option("", "--subproject", help="Sub-project slug or unique title"),
    task: str = typer.Option("", "--task", help="Task slug or unique title"),
    date: str = typer.Option("", "--date", help="YYYY-MM-DD (default today)"),
    note: str = typer.Option("", "--note"),
    billable: str = typer.Option("", "--billable", help="yes, no, or omit for the time code default"),
) -> None:
    """Log hours on a project, sub-project, task, and time code."""
    if not _time_ready():
        raise typer.Exit(1)
    body: dict = {
        "hours": hours,
        "time_code": code,
        "project_slug": project,
        "subproject_slug": subproject,
        "task_slug": task,
        "note": note,
    }
    if date:
        body["work_date"] = date
    if billable.lower() in ("yes", "true", "1"):
        body["billable"] = True
    elif billable.lower() in ("no", "false", "0"):
        body["billable"] = False
    elif billable:
        console.print("[red]time_billable_invalid[/red] --billable must be yes or no.")
        raise typer.Exit(1)
    data = _time_call("post", "/api/time/entries", data=body)
    entry = data.get("entry") or {}
    console.print(
        f"[green]Logged[/green] {entry.get('hours')}h {entry.get('time_code')} "
        f"on {entry.get('work_date')} (id {entry.get('id')})"
    )
    _print_time_warnings(data)


@time_app.command("submit")
def time_submit_cmd(
    date: str = typer.Option("", "--date", help="Any day in the week to submit"),
) -> None:
    """Submit a week. Submitted days stay locked until reopen."""
    if not _time_ready():
        raise typer.Exit(1)
    data = _time_call("post", "/api/time/weeks/submit", data={"date": date or None})
    console.print(f"[green]Submitted[/green] {data.get('week_start')} – {data.get('week_end')}")


@time_app.command("reopen")
def time_reopen_cmd(
    date: str = typer.Option("", "--date", help="Any day in the week to reopen"),
    reason: str = typer.Option("", "--reason", help="Why it is reopened (required for an approved week)"),
) -> None:
    """Reopen every submitted or approved week that covers this day."""
    if not _time_ready():
        raise typer.Exit(1)
    data = _time_call("post", "/api/time/weeks/reopen", data={"date": date or None, "reason": reason})
    console.print(f"[green]Reopened[/green] the week of {data.get('week_start')}")


@time_app.command("approve")
def time_approve_cmd(
    date: str = typer.Option("", "--date", help="Any day in the submitted week"),
    comment: str = typer.Option("", "--comment", help="Optional note"),
) -> None:
    """Approve a submitted week. Its hours lock and may go into a client report."""
    if not _time_ready():
        raise typer.Exit(1)
    data = _time_call("post", "/api/time/weeks/approve", data={"date": date or None, "comment": comment})
    console.print(f"[green]Approved[/green] {data.get('week_start')} – {data.get('week_end')}")


@time_app.command("reject")
def time_reject_cmd(
    comment: str = typer.Option(..., "--comment", help="What needs to change"),
    date: str = typer.Option("", "--date", help="Any day in the submitted week"),
) -> None:
    """Send a submitted week back with a comment. Its hours open for editing."""
    if not _time_ready():
        raise typer.Exit(1)
    data = _time_call("post", "/api/time/weeks/reject", data={"date": date or None, "comment": comment})
    console.print(f"[yellow]Rejected[/yellow] {data.get('week_start')} – {data.get('week_end')}")


@time_app.command("weeks")
def time_weeks_cmd(
    status: str = typer.Option("", "--status", help="submitted, approved, rejected (comma-separated)"),
    limit: int = typer.Option(50, "--limit", help="How many weeks"),
) -> None:
    """Weeks in review, newest first."""
    if not _time_ready():
        raise typer.Exit(1)
    data = _time_call("get", "/api/time/weeks", params={"status": status, "limit": limit})
    items = data.get("items", [])
    total = int(data.get("total", len(items)))
    for item in items:
        line = f"{item['week_start']} – {item['week_end']}  {item['status']:<9}  {item['hours']} h"
        if item.get("comment"):
            line += f"  {item['comment']}"
        console.print(line, markup=False)
    shown = f"{len(items)} of {total}" if total > len(items) else str(total)
    console.print(f"{shown} week(s)", markup=False)


@time_app.command("client-report")
def time_client_report_cmd(
    client: str = typer.Argument(..., help="Slug of the client's card in Contacts"),
    start: str = typer.Option(..., "--from", help="First day, YYYY-MM-DD"),
    end: str = typer.Option(..., "--to", help="Last day, YYYY-MM-DD"),
    amounts: bool = typer.Option(False, "--amounts", help="Show bill amounts"),
    include_reported: bool = typer.Option(False, "--include-reported", help="Include hours already sent"),
    language: str = typer.Option("en", "--language", help="Document language, e.g. en, sv, de"),
) -> None:
    """Prepare a client's time report (approved hours) as PDF and CSV."""
    if not _time_ready():
        raise typer.Exit(1)
    data = _time_call("post", "/api/time/client-reports", data={
        "client": client, "start": start, "end": end, "include_amounts": amounts,
        "include_reported": include_reported, "language": language,
    })
    report = data.get("report", {})
    console.print(
        f"[green]Prepared[/green] {report.get('id')}: {report.get('client_title')}, "
        f"{report.get('start')} – {report.get('end')}, {report.get('hours')} h"
    )
    folder = f"projects/{report.get('file_project')}/output"
    console.print(f"  {folder}/{report.get('pdf_file')}", markup=False)
    console.print(f"  {folder}/{report.get('csv_file')}", markup=False)
    excluded = data.get("excluded", {})
    if excluded.get("not_approved_minutes"):
        console.print(f"  Not included: {excluded.get('not_approved_hours')} h not approved yet", markup=False)
    if excluded.get("reported_minutes"):
        console.print(f"  Not included: {excluded.get('reported_hours')} h already sent", markup=False)


@time_app.command("client-reports")
def time_client_reports_cmd(
    client: str = typer.Option("", "--client", help="Only this client's reports"),
    limit: int = typer.Option(50, "--limit", help="How many reports"),
) -> None:
    """Client reports, newest first."""
    if not _time_ready():
        raise typer.Exit(1)
    data = _time_call("get", "/api/time/client-reports", params={"client": client, "limit": limit})
    items = data.get("items", [])
    total = int(data.get("total", len(items)))
    for item in items:
        sent = f"sent {item['sent_at'][:10]} to {item['sent_to']}" if item.get("sent_at") else "not sent"
        console.print(
            f"{item['id']}  {item['client_title']}  {item['start']} – {item['end']}  {item['hours']} h  {sent}",
            markup=False,
        )
    shown = f"{len(items)} of {total}" if total > len(items) else str(total)
    console.print(f"{shown} report(s)", markup=False)


@time_app.command("client-report-send")
def time_client_report_send_cmd(
    report_id: str = typer.Argument(..., help="Report id from `time client-reports`"),
    to: str = typer.Option(..., "--to", help="Recipient address"),
    subject: str = typer.Option(..., "--subject", help="Subject line"),
    body: str = typer.Option(..., "--body", help="Message text"),
    cc: str = typer.Option("", "--cc", help="Copy to"),
    account: str = typer.Option("default", "--account", help="Mailbox id from `email accounts`"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Confirm without the prompt"),
) -> None:
    """Email a client report's PDF and CSV, then mark its hours as reported."""
    import httpx

    if not _time_ready():
        raise typer.Exit(1)
    payload = {"account": account, "to": to, "cc": cc, "subject": subject, "body": body}
    path = f"/api/time/client-reports/{report_id}/send"
    confirmed = {"X-Contract-Confirmed": "true"}
    try:
        data = _post(path, payload, headers=confirmed if yes else None, timeout=120)
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code != 428 or yes:
            console.print(f"[red]Not sent:[/red] {_console_safe(exc.response.text)}")
            raise typer.Exit(1) from None
        report = _time_call("get", f"/api/time/client-reports/{report_id}")
        console.print(f"[bold]From:[/bold] mailbox {account}")
        console.print(f"[bold]To:[/bold] {_console_safe(to)}" + (f"   [bold]Cc:[/bold] {_console_safe(cc)}" if cc else ""))
        console.print(f"[bold]Subject:[/bold] {_console_safe(subject)}")
        folder = f"projects/{report.get('file_project')}/output"
        console.print(f"[bold]Attachments:[/bold] {folder}/{report.get('pdf_file')}, {folder}/{report.get('csv_file')}")
        console.print("")
        console.print(_console_safe(body))
        console.print("")
        if not typer.confirm("Send this report?", default=False):
            console.print("Not sent.")
            raise typer.Exit(1) from None
        try:
            data = _post(path, payload, headers=confirmed, timeout=120)
        except httpx.HTTPStatusError as exc2:
            console.print(f"[red]Not sent:[/red] {_console_safe(exc2.response.text)}")
            raise typer.Exit(1) from None
    report = data.get("report", {})
    console.print(
        f"[green]Sent[/green] {report.get('client_title')} {report.get('start')} – {report.get('end')} "
        f"to {_console_safe(str(report.get('sent_to')))}; {report.get('entry_count')} entries marked reported"
    )



@time_app.command("days")
def time_days_cmd(
    period: str = typer.Option("week", "--period", help="day, week, month, or custom"),
    date: str = typer.Option("", "--date", help="A day in the period. Blank is today."),
    start: str = typer.Option("", "--from", help="Custom period start, YYYY-MM-DD"),
    end: str = typer.Option("", "--to", help="Custom period end, YYYY-MM-DD"),
) -> None:
    """Each day in the period, with each project's start, stop, and time."""
    if not _time_ready():
        raise typer.Exit(1)
    data = _time_call("get", "/api/time/day-cards", params={
        "period": period, "date": date, "from": start, "to": end,
    })
    console.print(f"{data.get('start')} – {data.get('end')}", markup=False)
    for day in data.get("days") or []:
        console.print(f"{day.get('date')}  {day.get('hours')}", markup=False)
        for project in day.get("projects") or []:
            label = " · ".join(
                part for part in (
                    project.get("project_title"),
                    project.get("subproject_title"),
                    project.get("task_title"),
                ) if part
            ) or "—"
            console.print(f"  {label}  {project.get('hours')}", markup=False)
            for span in project.get("spans") or []:
                started = span.get("started_at") or "—"
                if span.get("open"):
                    stopped = "still running"
                else:
                    stopped = span.get("ended_at") or "—"
                console.print(
                    f"    {started}  {stopped}  {span.get('hours')}  {span.get('time_code_name') or ''}",
                    markup=False,
                )


def _time_filter_params(
    *, client: list[str] | None = None,
    project: list[str] | None, subproject: list[str] | None, task: list[str] | None,
    code: list[str] | None, kind: list[str] | None, status: list[str] | None,
    source: list[str] | None, billable: bool | None, search: str,
) -> dict:
    """The report filters as query parameters, the same ones the page sends."""
    params: dict = {}
    for name, values in (
        ("client", client), ("project", project), ("subproject", subproject), ("task", task), ("code", code),
        ("kind", kind), ("status", status), ("source", source),
    ):
        if values:
            params[name] = list(values)
    if billable is not None:
        params["billable"] = "true" if billable else "false"
    if search:
        params["q"] = search
    return params


_FILTER_HELP = {  # arch:deterministic — CLI option help text, not a content rule
    "client": "Only this client, as its Contacts card slug (repeatable; _none = no client)",
    "project": "Only this project slug (repeat for more; _none = no project)",
    "subproject": "Only this sub-project, as project/subproject (repeatable)",
    "task": "Only this task, as project/subproject/task (repeatable)",
    "code": "Only this time-code slug (repeatable)",
    "kind": "Only this code kind: work, overtime, absence (repeatable)",
    "status": "Only this status: draft, submitted (repeatable)",
    "source": "Only this source: manual, timer, calendar (repeatable)",
    "billable": "--billable for billable entries only, --non-billable for the rest",
    "search": "Only entries whose note, project, task or code name contains this text",
}


def _report_label(row: dict) -> str:
    label = str(row.get("label") or "")
    if not label:
        label = "(none)" if row.get("key") == "_none" else str(row.get("key") or "—")
    context = str(row.get("context") or "")
    return f"{label} ({context})" if context else label


@time_app.command("report")
def time_report_cmd(
    start: str = typer.Option(..., "--from", help="YYYY-MM-DD"),
    end: str = typer.Option(..., "--to", help="YYYY-MM-DD"),
    group_by: str = typer.Option(
        "project", "--group",
        help="project, subproject, task, code, kind, status, billable, source, day, week, or month",
    ),
    then_by: str = typer.Option("", "--then", help="A second level under each group (same choices as --group)"),
    client: list[str] = typer.Option(None, "--client", help=_FILTER_HELP["client"]),
    project: list[str] = typer.Option(None, "--project", help=_FILTER_HELP["project"]),
    subproject: list[str] = typer.Option(None, "--subproject", help=_FILTER_HELP["subproject"]),
    task: list[str] = typer.Option(None, "--task", help=_FILTER_HELP["task"]),
    code: list[str] = typer.Option(None, "--code", help=_FILTER_HELP["code"]),
    kind: list[str] = typer.Option(None, "--kind", help=_FILTER_HELP["kind"]),
    status: list[str] = typer.Option(None, "--status", help=_FILTER_HELP["status"]),
    source: list[str] = typer.Option(None, "--source", help=_FILTER_HELP["source"]),
    billable: bool | None = typer.Option(None, "--billable/--non-billable", help=_FILTER_HELP["billable"]),
    search: str = typer.Option("", "--search", help=_FILTER_HELP["search"]),
) -> None:
    """Hours for a date range: filtered, grouped (two levels), amounts kept per currency."""
    if not _time_ready():
        raise typer.Exit(1)
    params = {"from": start, "to": end, "group_by": group_by}
    if then_by:
        params["then_by"] = then_by
    params.update(_time_filter_params(
        client=client, project=project, subproject=subproject, task=task, code=code, kind=kind,
        status=status, source=source, billable=billable, search=search,
    ))
    data = _time_call("get", "/api/time/report", params=params)
    title = f"Time {start} – {end} by {group_by}"
    if data.get("then_by"):
        title += f", then {data['then_by']}"
    table = Table(title=title)
    table.add_column("Group")
    table.add_column("Hours", justify="right")
    table.add_column("Share", justify="right")
    table.add_column("Bill")
    for row in data.get("groups") or []:
        bills = row.get("bill_amount_by_currency") or {}
        table.add_row(
            _report_label(row),
            str(row.get("hours") or ""),
            f"{round(float(row.get('share') or 0) * 100)}%",
            ", ".join(f"{amount} {currency}" for currency, amount in bills.items()),
        )
        for child in row.get("children") or []:
            child_bills = child.get("bill_amount_by_currency") or {}
            table.add_row(
                "  " + _report_label(child),
                str(child.get("hours") or ""),
                f"{round(float(child.get('share') or 0) * 100)}%",
                ", ".join(f"{amount} {currency}" for currency, amount in child_bills.items()),
            )
    console.print(table)
    totals = data.get("totals") or {}
    minutes = int(totals.get("minutes") or 0)
    console.print(
        f"{data.get('entry_count', 0)} entries · {minutes // 60}:{minutes % 60:02d} hours",
        markup=False,
    )


@time_app.command("codes")
def time_codes_cmd() -> None:
    """List time codes and the current setup."""
    if not _time_ready():
        raise typer.Exit(1)
    data = _time_call("get", "/api/time/catalog")
    settings = data.get("settings") or {}
    console.print(
        f"Currency {settings.get('currency')} · week starts {settings.get('week_starts_on')} · "
        f"bill {settings.get('default_bill_rate') or '—'} · cost {settings.get('default_cost_rate') or '—'}"
    )
    table = Table(title="Time codes")
    table.add_column("Slug")
    table.add_column("Name")
    table.add_column("Kind")
    table.add_column("Multiplier")
    table.add_column("Billable")
    table.add_column("Active")
    table.add_column("Limit")
    for code in data.get("codes") or []:
        limit = "—"
        if code.get("budget_hours") and code.get("budget_period"):
            limit = f"{code.get('budget_hours')} / {code.get('budget_period')}"
        table.add_row(
            code.get("slug", ""),
            code.get("name", ""),
            code.get("kind", ""),
            str(code.get("multiplier", "")),
            "yes" if code.get("billable") else "no",
            "yes" if code.get("active") else "no",
            limit,
        )
    console.print(table)


@time_app.command("setup")
def time_setup_cmd(
    currency: str = typer.Option("", "--currency", help="ISO code, for example SEK"),
    week_start: str = typer.Option("", "--week-start", help="monday or sunday"),
    bill: str | None = typer.Option(None, "--bill", help="Default hourly bill rate"),
    cost: str | None = typer.Option(None, "--cost", help="Default hourly cost rate"),
    focus: int | None = typer.Option(None, "--focus", help="Timer round: minutes of work, such as 25"),
    rest: int | None = typer.Option(None, "--break", help="Timer round: minutes of break, such as 5"),
    clock: bool | None = typer.Option(
        None, "--clock/--no-clock",
        help="Start timer rounds at the same minutes every hour (:00 and :30 for 25 + 5)",
    ),
) -> None:
    """Set currency, week start, the default hourly rates, and the timer round."""
    if not _time_ready():
        raise typer.Exit(1)
    body: dict = {}
    if currency:
        body["currency"] = currency
    if week_start:
        body["week_starts_on"] = week_start
    if bill is not None:
        body["default_bill_rate"] = bill
    if cost is not None:
        body["default_cost_rate"] = cost
    if focus is not None:
        body["timer_focus_minutes"] = focus
    if rest is not None:
        body["timer_break_minutes"] = rest
    if clock is not None:
        body["timer_align_clock"] = clock
    if not body:
        console.print(
            "[red]time_setup_empty[/red] Pass --currency, --week-start, --bill, --cost, "
            "--focus, --break, or --clock."
        )
        raise typer.Exit(1)
    saved = _time_call("put", "/api/time/settings", data=body)
    console.print(
        f"[green]Saved[/green] {saved.get('currency')}, week starts {saved.get('week_starts_on')}, "
        f"bill {saved.get('default_bill_rate') or '—'}, cost {saved.get('default_cost_rate') or '—'}"
    )
    clock_text = ", on the clock" if saved.get("timer_align_clock") else ""
    console.print(
        f"Timer rounds {saved.get('timer_focus_minutes')} + {saved.get('timer_break_minutes')} min{clock_text}",
        markup=False,
    )


@time_app.command("code")
def time_code_cmd(
    name: str = typer.Option("", "--name"),
    slug: str = typer.Option("", "--slug"),
    kind: str = typer.Option("work", "--kind", help="work, overtime, or absence"),
    multiplier: str = typer.Option("1", "--multiplier"),
    billable: bool = typer.Option(True, "--billable/--not-billable"),
    requires_project: bool = typer.Option(True, "--requires-project/--no-project"),
    color: str = typer.Option("", "--color", help="#RRGGBB or empty"),
    inactive: bool = typer.Option(False, "--inactive"),
    budget_hours: str | None = typer.Option(
        None, "--budget-hours",
        help="Hour limit for this code. An empty value clears the limit.",
    ),
    budget_period: str = typer.Option(
        "", "--budget-period", help="year, quarter, month, or week",
    ),
    update: bool = typer.Option(False, "--update", help="Update --slug instead of creating"),
    delete: str = typer.Option("", "--delete", help="Slug to delete"),
) -> None:
    """Create, update, or delete a time code."""
    if not _time_ready():
        raise typer.Exit(1)
    if delete:
        _time_call("delete", f"/api/time/codes/{delete}")
        console.print(f"[green]Deleted[/green] {delete}")
        return
    if update and not slug:
        console.print("[red]time_code_slug_invalid[/red] --update needs --slug.")
        raise typer.Exit(1)
    if not name:
        console.print("[red]time_code_name_invalid[/red] --name is required.")
        raise typer.Exit(1)
    body = {
        "name": name,
        "slug": slug,
        "kind": kind,
        "multiplier": multiplier,
        "billable": billable,
        "requires_project": requires_project,
        "color": color,
        "active": not inactive,
        "name_is_custom": True,
    }
    if budget_hours is not None:
        body["budget_hours"] = budget_hours
        body["budget_period"] = budget_period or "year"
    if update:
        saved = _time_call("put", f"/api/time/codes/{slug}", data=body)
    else:
        saved = _time_call("post", "/api/time/codes", data=body)
    console.print(f"[green]Saved[/green] {saved.get('slug')} ({saved.get('name')})")


@time_app.command("rate")
def time_rate_cmd(
    scope: str = typer.Option("project", "--scope", help="default, project, or task"),
    project: str = typer.Option("", "--project"),
    task: str = typer.Option("", "--task"),
    bill: str = typer.Option("", "--bill"),
    cost: str = typer.Option("", "--cost"),
    currency: str = typer.Option("", "--currency", help="Blank inherits the next rate"),
    delete: int = typer.Option(0, "--delete", help="Rate id to remove"),
) -> None:
    """Set or remove an hourly bill and cost rate."""
    if not _time_ready():
        raise typer.Exit(1)
    if delete:
        _time_call("delete", f"/api/time/rates/{delete}")
        console.print(f"[green]Removed rate[/green] {delete}")
        return
    saved = _time_call("put", "/api/time/rates", data={
        "scope": scope,
        "project_slug": project,
        "task_slug": task,
        "bill_rate": bill,
        "cost_rate": cost,
        "currency": currency,
    })
    console.print(
        f"[green]Saved rate[/green] {saved.get('id')} {saved.get('scope')} "
        f"bill {saved.get('bill_rate') or '—'} cost {saved.get('cost_rate') or '—'}"
    )


def _print_timer(timer: dict) -> None:
    where = " · ".join(
        part for part in (
            timer.get("project_title") or timer.get("project_slug"),
            timer.get("subproject_title") or timer.get("subproject_slug"),
            timer.get("task_title") or timer.get("task_slug"),
        )
        if part
    )
    code = timer.get("time_code_name") or timer.get("time_code") or ""
    place = where or "no project"
    console.print(f"Running · {place} · {code}")
    console.print(f"Started {timer.get('started_at')}")
    planned = timer.get("planned_end_at")
    console.print(f"Planned end {planned}" if planned else "Planned end —")
    stop_at = timer.get("stop_at")
    if stop_at:
        console.print(f"Stops at {stop_at}")
    elif timer.get("period_end_at"):
        console.print(f"Period ends {timer.get('period_end_at')}")
    console.print(f"Elapsed {timer.get('elapsed_seconds')}s")


@time_app.command("timer")
def time_timer_cmd(
    action: str = typer.Argument(..., help="start, stop, stop-later, status, or plan"),
    code: str = typer.Option("", "--code"),
    project: str = typer.Option("", "--project"),
    subproject: str = typer.Option("", "--subproject"),
    task: str = typer.Option("", "--task"),
    note: str = typer.Option("", "--note"),
    end: str = typer.Option("", "--end", help="Planned end as a clock time, HH:MM."),
    duration: str = typer.Option("", "--duration", help="Planned length: 1.5, 1:30, or 90m."),
    clear: bool = typer.Option(False, "--clear", help="Remove the planned end."),
    cancel: bool = typer.Option(
        False, "--cancel", help="With stop-later: keep the timer running.",
    ),
    start: str = typer.Option(
        "", "--start",
        help="Actual start as a clock time, HH:MM. Blank uses the current time.",
    ),
) -> None:
    """Start or stop the one running timer. Stopping writes one entry."""
    if not _time_ready():
        raise typer.Exit(1)
    if action == "start":
        if not code:
            console.print("[red]time_code_unknown[/red] --code is required to start.")
            raise typer.Exit(1)
        data = _time_call("post", "/api/time/timer/start", data={
            "time_code": code,
            "project_slug": project,
            "subproject_slug": subproject,
            "task_slug": task,
            "note": note,
            "planned_clock": end,
            "planned_duration": duration,
            "started_clock": start,
        })
        timer = (data or {}).get("timer") or {}
        console.print("[green]Timer started[/green]")
        _print_timer(timer)
        return
    if action == "plan":
        data = _time_call("put", "/api/time/timer", data={
            "planned_clock": end,
            "planned_duration": duration,
            "clear": clear,
            "started_clock": start,
        })
        timer = (data or {}).get("timer") or {}
        if start and not end and not duration and not clear:
            console.print("[green]Start time updated[/green]")
        else:
            console.print("[green]Planned end updated[/green]")
        _print_timer(timer)
        return
    if action == "stop":
        data = _time_call("post", "/api/time/timer/stop", data={})
        entry = data.get("entry") or {}
        console.print(
            f"[green]Timer stopped[/green] {entry.get('hours')}h on {entry.get('work_date')} "
            f"(id {entry.get('id')})"
        )
        _print_time_warnings(data)
        return
    if action == "stop-later":
        if cancel:
            data = _time_call("delete", "/api/time/timer/stop-later")
            console.print("[green]Scheduled stop cancelled[/green]")
        else:
            data = _time_call("post", "/api/time/timer/stop-later", data={})
            console.print("[green]The timer stops when the current period ends[/green]")
        timer = (data or {}).get("timer") or {}
        if timer:
            _print_timer(timer)
        return
    if action == "status":
        data = _time_call("get", "/api/time/timer")
        timer = data.get("timer")
        if not timer:
            console.print("[dim]No timer is running.[/dim]")
            return
        _print_timer(timer)
        return
    console.print(
        "[red]time_timer_action[/red] action must be start, stop, stop-later, status, or plan."
    )
    raise typer.Exit(1)


@time_app.command("export")
def time_export_cmd(
    start: str = typer.Option(..., "--from"),
    end: str = typer.Option(..., "--to"),
    client: list[str] = typer.Option(None, "--client", help=_FILTER_HELP["client"]),
    project: list[str] = typer.Option(None, "--project", help=_FILTER_HELP["project"]),
    subproject: list[str] = typer.Option(None, "--subproject", help=_FILTER_HELP["subproject"]),
    task: list[str] = typer.Option(None, "--task", help=_FILTER_HELP["task"]),
    code: list[str] = typer.Option(None, "--code", help=_FILTER_HELP["code"]),
    kind: list[str] = typer.Option(None, "--kind", help=_FILTER_HELP["kind"]),
    status: list[str] = typer.Option(None, "--status", help=_FILTER_HELP["status"]),
    source: list[str] = typer.Option(None, "--source", help=_FILTER_HELP["source"]),
    billable: bool | None = typer.Option(None, "--billable/--non-billable", help=_FILTER_HELP["billable"]),
    search: str = typer.Option("", "--search", help=_FILTER_HELP["search"]),
) -> None:
    """Print the timesheet CSV for a date range, with the same filters as the report."""
    import httpx

    if not _time_ready():
        raise typer.Exit(1)
    base = _get_base_url()
    params = {"from": start, "to": end}
    params.update(_time_filter_params(
        client=client, project=project, subproject=subproject, task=task, code=code, kind=kind,
        status=status, source=source, billable=billable, search=search,
    ))
    try:
        resp = httpx.get(
            f"{base}/api/time/export.csv",
            params=params,
            timeout=30,
            headers=_auth_headers(),
            verify=_http_verify(),
        )
        resp.raise_for_status()
    except httpx.HTTPStatusError as exc:
        console.print(f"[red]{exc.response.status_code}[/red] {exc.response.text}", markup=False)
        raise typer.Exit(1) from exc
    console.print(resp.text, markup=False)


def _print_budgets(data: dict) -> None:
    kinds = ", ".join(data.get("counts_kinds") or [])
    table = Table(title=f"Time budgets ({data.get('total', 0)})")
    table.add_column("Period")
    table.add_column("Project")
    table.add_column("Budget", justify="right")
    table.add_column("Spent", justify="right")
    table.add_column("Remaining", justify="right")
    for item in data.get("items") or []:
        who = item.get("project_title") or item.get("project_slug") or "All work"
        table.add_row(
            f"{item.get('period')} {item.get('period_start')}–{item.get('period_end')}",
            str(who),
            str(item.get("hours") or ""),
            str(item.get("spent_hours") or ""),
            str(item.get("remaining_hours") or ""),
        )
    console.print(table)
    if kinds:
        console.print(f"Counted: {kinds}")


@time_app.command("budget")
def time_budget_cmd(
    hours: str = typer.Option("", "--hours", help="Hours to spend. Omit to list."),
    period: str = typer.Option("year", "--period", help="year, quarter, month, week, or custom"),
    date: str = typer.Option("", "--date", help="Any day inside the period. Default today."),
    start: str = typer.Option("", "--from", help="Custom start, or list window start."),
    end: str = typer.Option("", "--to", help="Custom end, or list window end."),
    project: str = typer.Option("", "--project", help="Project slug or title. Omit for all work."),
    note: str = typer.Option("", "--note"),
    delete_id: int = typer.Option(0, "--delete", help="Remove the budget with this id."),
) -> None:
    """List time budgets, set one, or delete one by id."""
    if not _time_ready():
        raise typer.Exit(1)
    if delete_id and hours:
        console.print(
            "[red]time_budget_both[/red] Pass --hours to set a budget, or --delete to remove one."
        )
        raise typer.Exit(1)
    if delete_id:
        data = _time_call("delete", f"/api/time/budgets/{delete_id}")
        console.print(f"[green]Removed[/green] budget {data.get('id')}")
        return
    if hours:
        data = _time_call("put", "/api/time/budgets", data={
            "period": period,
            "date": date or None,
            "start": start or None,
            "end": end or None,
            "project_slug": project,
            "hours": hours,
            "note": note,
        })
        budget = data.get("budget") or {}
        who = budget.get("project_title") or budget.get("project_slug") or "all work"
        console.print(
            f"[green]Saved[/green] {budget.get('period')} {budget.get('hours')}h "
            f"for {who} ({budget.get('period_start')}–{budget.get('period_end')})"
        )
        _print_time_warnings(data)
        return
    params = {}
    if start:
        params["from"] = start
    if end:
        params["to"] = end
    _print_budgets(_time_call("get", "/api/time/budgets", params=params or None))


@time_app.command("year")
def time_year_cmd(
    year: int = typer.Option(0, "--year", help="Calendar year. Default the current year."),
) -> None:
    """Show whether a year's hour limits and logged days cover the schedule."""
    if not _time_ready():
        raise typer.Exit(1)
    params = {"year": year} if year else None
    data = _time_call("get", "/api/time/year-balance", params=params)
    console.print(
        f"{data.get('year')}: {data.get('scheduled_days')} days, "
        f"{data.get('holiday_days')} holidays, {data.get('days_off_holidays', 0)} on a day off, "
        f"{data.get('scheduled_hours')}h scheduled, "
        f"{data.get('planned_hours')}h planned, gap {data.get('plan_gap_hours')}h"
    )
    console.print(
        f"Covered days {data.get('covered_days')}, still open {data.get('uncovered_days')}. "
        f"Flex {data.get('flex_hours', '0')}h. Balanced: {data.get('balanced')}"
    )
    uncovered = data.get("uncovered") or {}
    items = uncovered.get("items") or []
    shown = items[:8]
    if uncovered.get("total"):
        console.print(f"Open days: showing {len(shown)} of {uncovered.get('total')}")
        for item in shown:
            label = item.get("holiday") or item.get("weekday") or ""
            console.print(
                f"  {item.get('date')} {label} short {item.get('short_hours')}h",
                markup=False,
            )


@time_app.command("holiday")
def time_holiday_cmd(
    date: str = typer.Option("", "--date", help="Holiday date, YYYY-MM-DD."),
    name: str = typer.Option("", "--name", help="Holiday name. Required when saving."),
    delete: bool = typer.Option(False, "--delete", help="Remove the holiday on --date."),
    year: int = typer.Option(0, "--year", help="Year to list. Default the current year."),
) -> None:
    """List holidays, save one date, or remove one date."""
    if not _time_ready():
        raise typer.Exit(1)
    if delete and name:
        console.print("[red]time_holiday_both[/red] Pass --name to save a holiday, or --delete to remove one.")
        raise typer.Exit(1)
    if delete:
        if not date:
            console.print("[red]time_holiday_date[/red] --delete needs --date.")
            raise typer.Exit(1)
        data = _time_call("delete", f"/api/time/holidays/{date}")
        console.print(f"[green]Removed[/green] holiday {data.get('date')}")
        return
    if date or name:
        if not date or not name:
            console.print("[red]time_holiday_name[/red] Saving a holiday needs both --date and --name.")
            raise typer.Exit(1)
        data = _time_call("post", "/api/time/holidays", data={"date": date, "name": name})
        console.print(f"[green]Saved[/green] {data.get('date')} {data.get('name')}", markup=False)
        return
    params = {"year": year} if year else None
    listed = _time_call("get", "/api/time/holidays", params=params)
    items = listed.get("items") or []
    console.print(f"Holidays in {listed.get('year')}: {listed.get('total', 0)}")
    for item in items:
        marker = "" if item.get("on_working_day", True) else " (day off)"
        console.print(f"  {item.get('date')} {item.get('name')}{marker}", markup=False)


def _print_time_fill(data: dict) -> None:
    failed = data.get("failed") or {}
    console.print(
        f"Created {data.get('created', 0)}, skipped {data.get('skipped', 0)}, "
        f"locked {data.get('locked', 0)}, unscheduled {data.get('unscheduled', 0)}, "
        f"failed {failed.get('total', 0)}"
    )
    for item in failed.get("items") or []:
        console.print(f"  {item.get('date')} {item.get('error')}: {item.get('message')}", markup=False)
    if failed.get("total"):
        raise typer.Exit(1)


def _time_day_option(spec: str) -> tuple[str, str]:
    weekday, separator, hours = spec.partition("=")
    if not separator:
        raise typer.BadParameter("Use weekday=hours, for example friday=6. friday= clears that day.")
    return weekday.strip().lower(), hours.strip()


def _print_schedule_days(data: dict) -> None:
    for item in data.get("days") or []:
        console.print(f"  {item.get('weekday')}: {item.get('hours')}h", markup=False)


@time_app.command("schedule")
def time_schedule_cmd(
    project: str = typer.Option("", "--project", help="Project for the normal day."),
    code: str = typer.Option("", "--code", help="Time code. Empty clears the schedule."),
    hours: str = typer.Option("", "--hours", help="Hours. Blank uses the hours-per-day setting."),
    clear: bool = typer.Option(False, "--clear", help="Remove the normal day."),
    day: list[str] = typer.Option(
        [], "--day",
        help="One weekday's length, as friday=6. friday= uses hours per day again. Other weekdays stay.",
    ),
) -> None:
    """Show or save the normal working day used by time fill."""
    if not _time_ready():
        raise typer.Exit(1)
    parsed = [_time_day_option(spec) for spec in day]
    if clear or code or project or hours or parsed:
        current = _time_call("get", "/api/time/schedule") if parsed else {}
        lengths = {item.get("weekday"): item.get("hours") or "" for item in (current.get("days") or [])}
        for weekday, day_hours in parsed:
            if day_hours:
                lengths[weekday] = day_hours
            else:
                lengths.pop(weekday, None)
        payload: dict = {
            "project_slug": "" if clear else (project or current.get("project_slug") or ""),
            "subproject_slug": "" if clear else (current.get("subproject_slug") or ""),
            "task_slug": "" if clear else (current.get("task_slug") or ""),
            "time_code": "" if clear else (code or current.get("time_code") or ""),
            "hours": "" if clear else (hours or current.get("hours") or None),
        }
        if parsed:
            payload["days"] = [{"weekday": weekday, "hours": day_hours} for weekday, day_hours in lengths.items()]
        data = _time_call("put", "/api/time/schedule", data=payload)
        if not data.get("time_code"):
            console.print("[green]Cleared[/green] the normal day")
            _print_schedule_days(data)
            return
        console.print(
            f"[green]Saved[/green] {data.get('hours') or 'the day length'}h "
            f"{data.get('time_code')} on {data.get('project_title') or data.get('project_slug') or 'no project'}",
            markup=False,
        )
        _print_schedule_days(data)
        return
    data = _time_call("get", "/api/time/schedule")
    if not data.get("time_code") and not data.get("days"):
        console.print("No normal day is set.")
        return
    if data.get("time_code"):
        who = data.get("project_title") or data.get("project_slug") or "no project"
        hours_label = data.get("hours") or "the day length"
        console.print(f"{hours_label}h {data.get('time_code')} on {who}", markup=False)
    _print_schedule_days(data)


@time_app.command("fill")
def time_fill_cmd(
    start: str = typer.Option("", "--from", help="First day, YYYY-MM-DD."),
    end: str = typer.Option("", "--to", help="Last day, YYYY-MM-DD."),
    year: int = typer.Option(0, "--year", help="Fill one calendar year."),
) -> None:
    """Log the normal day on open working days. Holidays use the holiday time code."""
    if not _time_ready():
        raise typer.Exit(1)
    body: dict = {}
    if year:
        body["year"] = year
    if start:
        body["start"] = start
    if end:
        body["end"] = end
    _print_time_fill(_time_call("post", "/api/time/fill", data=body))


@time_app.command("row")
def time_row_cmd(
    action: str = typer.Argument(..., help="add or remove"),
    project: str = typer.Option("", "--project"),
    subproject: str = typer.Option("", "--subproject"),
    task: str = typer.Option("", "--task"),
    code: str = typer.Option("regular", "--code"),
    date: str = typer.Option("", "--date", help="Any day in the week. Blank is today."),
) -> None:
    """Keep a project on a week before any hours are logged."""
    if not _time_ready():
        raise typer.Exit(1)
    body = {
        "date": date,
        "project_slug": project,
        "subproject_slug": subproject,
        "task_slug": task,
        "time_code": code,
    }
    if action == "add":
        _time_call("post", "/api/time/week/lines", data=body)
        console.print("[green]Added to this week[/green]")
        return
    if action == "remove":
        from urllib.parse import urlencode

        _time_call("delete", "/api/time/week/lines?" + urlencode(body))
        console.print("[green]Removed from this week[/green]")
        return
    console.print("[red]time_row_action[/red] action must be add or remove.")
    raise typer.Exit(1)


@time_app.command("copy-week")
def time_copy_week_cmd(
    date: str = typer.Option(..., "--date", help="Any day in the week to copy into."),
) -> None:
    """Copy the previous week's entries into this week. Locked and holiday days stay."""
    if not _time_ready():
        raise typer.Exit(1)
    _print_time_fill(_time_call("post", "/api/time/weeks/copy", data={"date": date}))


@time_app.command("drafts")
def time_drafts_cmd(
    start: str = typer.Option("", "--from", help="First day, YYYY-MM-DD. Blank is this week."),
    end: str = typer.Option("", "--to", help="Last day, YYYY-MM-DD."),
) -> None:
    """List calendar meetings that can be logged. Nothing is written."""
    if not _time_ready():
        raise typer.Exit(1)
    data = _time_call("get", "/api/time/calendar-drafts", params={"start": start, "end": end})
    if not data.get("calendar"):
        console.print("No calendar is connected.")
        return
    items = data.get("items") or []
    if not items:
        console.print("No calendar items to log.")
    for item in items:
        console.print(
            f"{item.get('date')}  {item.get('hours')}h  {item.get('title') or '(no title)'}  {item.get('key')}",
            markup=False,
        )
    if data.get("has_more"):
        console.print("More meetings in this window were not loaded.")


@time_app.command("draft-log")
def time_draft_log_cmd(
    key: str = typer.Option(..., "--key", help="The key printed by time drafts."),
    date: str = typer.Option(..., "--date", help="The meeting's day, YYYY-MM-DD."),
    project: str = typer.Option("", "--project", help="Project. Blank keeps the suggestion."),
    code: str = typer.Option("", "--code", help="Time code. Blank keeps the suggestion."),
    hours: str = typer.Option("", "--hours", help="Hours. Blank keeps the meeting length."),
) -> None:
    """Log one calendar meeting. Skip hides that occurrence only."""
    if not _time_ready():
        raise typer.Exit(1)
    body: dict = {"key": key, "date": date}
    if project:
        body["project_slug"] = project
    if code:
        body["time_code"] = code
    if hours:
        body["hours"] = hours
    data = _time_call("post", "/api/time/calendar-drafts/accept", data=body)
    entry = data.get("entry") or {}
    console.print(
        f"[green]Logged[/green] {entry.get('hours')}h on {entry.get('work_date')}",
        markup=False,
    )


@time_app.command("draft-skip")
def time_draft_skip_cmd(
    key: str = typer.Option(..., "--key", help="The key printed by time drafts."),
    date: str = typer.Option(..., "--date", help="The meeting's day, YYYY-MM-DD."),
) -> None:
    """Hide one calendar occurrence. Later ones with the same name stay listed."""
    if not _time_ready():
        raise typer.Exit(1)
    data = _time_call("post", "/api/time/calendar-drafts/drop", data={"key": key, "date": date})
    console.print(f"[green]Skipped[/green] {data.get('date')}", markup=False)


@time_app.command("recalculate")
def time_recalculate_cmd(
    start: str = typer.Option("", "--from"),
    end: str = typer.Option("", "--to"),
) -> None:
    """Reprice draft entries from current rates. Submitted weeks stay as submitted."""
    if not _time_ready():
        raise typer.Exit(1)
    data = _time_call("post", "/api/time/recalculate", data={"start": start or None, "end": end or None})
    console.print(f"[green]Recalculated[/green] {data.get('updated', 0)} draft(s), skipped {data.get('skipped', 0)}")


def _system_map_detail(ring: str, block: dict) -> str:
    """One line per ring for `agntspace system-map` (same numbers as the UI)."""
    items = block.get("items") or []
    if ring == "core":
        present = [i for i in items if i.get("exists")]
        latest = max(present, key=lambda i: i.get("updated_at") or "", default=None)
        tail = f"; last edited {latest['id']} {(latest.get('updated_at') or '')[:10]}" if latest else ""
        return f"{len(present)} of {len(items)} present{tail}"
    if ring == "agents":
        supervisors = sum(1 for i in items if i.get("type") == "supervisor")
        return f"{supervisors} supervisors, {len(items) - supervisors} specialists"
    if ring == "skills":
        counts: dict[str, int] = {}
        for i in items:
            counts[i.get("category") or "uncategorised"] = counts.get(i.get("category") or "uncategorised", 0) + 1
        ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
        shown = ", ".join(f"{name} {n}" for name, n in ranked[:5])
        return shown + (f" and {len(ranked) - 5} more categories" if len(ranked) > 5 else "")
    if ring == "routines":
        routines = sum(1 for i in items if i.get("kind") == "routine")
        attention = sum(1 for i in items if i.get("last_result") not in (None, "", "success"))
        disabled = sum(1 for i in items if not i.get("enabled"))
        jobs = len(items) - routines
        return (
            f"{routines} routine{'' if routines == 1 else 's'}, {jobs} system job{'' if jobs == 1 else 's'}; "
            f"{attention} need attention, {disabled} off"
        )
    if ring == "connections":
        connected = [i.get("label", "") for i in items if i.get("connected")]
        return f"{len(connected)} of {len(items)} connected" + (f": {', '.join(connected)}" if connected else "")
    layers = {i.get("id"): i.get("count", 0) for i in block.get("layers") or []}
    graph = block.get("graph") or {}
    return (
        f"episodic {layers.get('hippocampal', 0)}, semantic {layers.get('neocortical', 0)}, "
        f"rejected {layers.get('counterfactual', 0)} facts; {len(block.get('summaries') or [])} summaries; "
        f"graph {graph.get('nodes', '?')} nodes / {graph.get('edges', '?')} edges"
    )


def _system_map_timeline(days: int, as_json: bool) -> None:
    """`system-map --timeline`: each layer's true totals over the window, and its busiest day."""
    from rich.markup import escape

    data = _get("/api/system-map/timeline", params={"days": days}, timeout=120)
    if not isinstance(data, dict):
        raise typer.Exit(1)
    if as_json:
        _print_verbatim(json.dumps(data, indent=2, ensure_ascii=True))
        return
    table = Table(title=f"System timeline, {data.get('from')} to {data.get('to')} ({data.get('timezone')})")
    table.add_column("Row", overflow="fold")
    for col in ("Changed in window", "Older", "Undated", "Busiest day"):
        table.add_column(col)
    for row in data.get("rows") or []:
        per_day: dict[str, int] = {}
        for item in row.get("items") or []:
            day = item.get("date")
            if day and day >= str(data.get("from")):
                per_day[day] = per_day.get(day, 0) + 1
        busiest = max(per_day.items(), key=lambda kv: (kv[1], kv[0]), default=None)
        table.add_row(
            escape(_console_safe(str(row.get("department") or row.get("kind") or row.get("id")))),
            str(row.get("in_window", 0)), str(row.get("older", 0)), str(row.get("undated", 0)),
            f"{busiest[0]} ({busiest[1]})" if busiest else "-",
        )
    for missing in data.get("unavailable") or []:
        table.add_row(escape(_console_safe(str(missing.get("id")))), "-", "-", "-", escape(_console_safe(f"unavailable: {missing.get('error')}")))
    console.print(table)


@app.command("system-map")
def system_map_cmd(
    as_json: bool = typer.Option(False, "--json", help="Print the whole response as JSON."),
    timeline: bool = typer.Option(False, "--timeline", help="What each layer last changed, by day, instead of the layers."),
    days: int = typer.Option(60, "--days", min=1, max=366, help="With --timeline: how many days back."),
) -> None:
    """The agent system by layer - identity, agents, skills, routines, memory, apps - as /graph's System map draws it."""
    from rich.markup import escape

    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    if timeline:
        _system_map_timeline(days, as_json)
        return
    data = _get("/api/system-map", timeout=60)
    if not isinstance(data, dict):
        raise typer.Exit(1)
    if as_json:
        _print_verbatim(json.dumps(data, indent=2, ensure_ascii=True))
        return
    table = Table(title="System map")
    for col in ("Ring", "Count", "Detail"):
        table.add_column(col)
    rings = (
        ("core", "Identity"), ("agents", "Agents"), ("skills", "Skills"),
        ("routines", "Routines"), ("memory", "Memory"), ("connections", "Apps"),
    )
    for ring, label in rings:
        block = data.get(ring) or {}
        if not block.get("available"):
            table.add_row(label, "-", escape(_console_safe(f"unavailable: {block.get('error') or 'no data'}")))
            continue
        if ring == "memory":
            count = sum(int(layer.get("count") or 0) for layer in block.get("layers") or [])
        else:
            count = int(block.get("total") or 0)
        table.add_row(label, str(count), escape(_console_safe(_system_map_detail(ring, block))))
    console.print(table)


@app.command(name="skill-run")
def skill_run_cmd(
    name: str = typer.Argument(..., help="The skill to run, e.g. tone-check."),
    agent: str = typer.Option("", "--agent", help="Which agent runs it. Default: the first active agent that lists the skill."),
    model: str = typer.Option("", "--model", help="fast | capable | reasoning, or an exact provider/model. Default: the skill's tier."),
    effort: str = typer.Option("", "--effort", help="low | medium | high | max (when supported). Default: the model's configured effort."),
    instruction: str = typer.Option("", "--instruction", "-i", help="What to do this time."),
    wait: int = typer.Option(600, "--wait", min=1, help="Seconds to wait for the run to finish."),
) -> None:
    """Run a skill now, through its agent, and print the answer."""
    import time

    import httpx

    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        started = _post(f"/api/skills/run/{name}", data={"agent": agent, "model": model, "instruction": instruction, "effort": effort})
    except httpx.HTTPStatusError as exc:
        try:
            detail = exc.response.json().get("detail") or {}
        except ValueError:
            detail = {}
        message = detail.get("message") if isinstance(detail, dict) else str(detail)
        console.print(f"Could not run {name}: {message or exc.response.status_code}", markup=False)
        raise typer.Exit(1) from exc
    if not isinstance(started, dict):
        raise typer.Exit(1)
    console.print(f"Running {name} with {started.get('agent')} on {started.get('model') or 'its default model'}...", markup=False)
    deadline = time.monotonic() + wait
    snapshot: dict = {}
    while time.monotonic() < deadline:
        try:
            got = _get(f"/api/jobs/{started['job_id']}", timeout=30)
        except httpx.TimeoutException:
            continue  # the server is busy with the run; ask again
        snapshot = got if isinstance(got, dict) else {}
        if snapshot.get("state") in ("completed", "failed", "cancelled"):
            break
        time.sleep(1.0)
    else:
        console.print(f"Still running after {wait}s. Follow it at /api/jobs/{started['job_id']}.", markup=False)
        raise typer.Exit(1)
    result = snapshot.get("result") or {}
    if snapshot.get("state") != "completed":
        console.print(f"The run {snapshot.get('state')}: {snapshot.get('error') or 'no reason given'}", markup=False)
        raise typer.Exit(1)
    if result.get("zero_effect"):
        console.print(result.get("message") or "The run changed nothing.", markup=False)
    _print_verbatim(_console_safe(str(result.get("content") or "(no answer)")))
    changed = {k: v for k, v in (result.get("mutations") or {}).items() if v}
    if changed:
        console.print("Changed: " + ", ".join(f"{k} {v}" for k, v in changed.items()), markup=False)


@app.command(name="skill-deck")
def skill_deck_cmd(
    search: str = typer.Option("", "--search", "-s", help="Show only skills whose name or title contains this."),
) -> None:
    """The skills deck: each skill an agent can run, with its agent, model, effort and use."""
    import httpx

    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        deck = _get("/api/skills/deck", timeout=60)
    except httpx.HTTPError as exc:
        console.print(f"Could not read the skills deck: {exc}", markup=False)
        raise typer.Exit(1) from exc
    if not isinstance(deck, dict):
        raise typer.Exit(1)
    items = list(deck.get("items") or [])
    needle = search.strip().lower()
    shown = [
        i for i in items
        if not needle or needle in str(i.get("name", "")).lower() or needle in str(i.get("title", "")).lower()
    ]
    for i in shown:
        last = str(i.get("last_used_at") or "")[:10] or "never"
        console.print(
            f"{i.get('name')}  agent={i.get('agent') or '-'}  model={i.get('model') or '-'}  "
            f"effort={i.get('effort') or 'default'}  used={i.get('use_count', 0)} (last {last})",
            markup=False,
            soft_wrap=True,  # one skill per line; the terminal wraps, Rich does not split a row
        )
    console.print(
        f"{len(shown)} of {deck.get('total', len(items))} runnable skills shown. "
        f"{deck.get('not_runnable', 0)} more are configuration or guidance.",
        markup=False,
    )


# ── Kanban boards (Rule 8: the board page is not UI-only) ──
#
# The same REST API the board page uses. The worker loop's routes (claim,
# heartbeat, complete, fail) are left out: an agent calls them, not a person.

kanban_app = typer.Typer(help="Kanban boards and their tasks: the same API the board page uses.")
app.add_typer(kanban_app, name="kanban")


def _kanban_call(fn, *args, **kwargs):
    """Run one kanban request; on a refusal, print the server's reason and exit 1."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    import httpx

    try:
        return fn(*args, **kwargs)
    except httpx.HTTPStatusError as exc:
        reason = _project_http_error(exc)
        console.print(f"Refused ({exc.response.status_code}): {_console_safe(reason)}", markup=False, highlight=False)
        raise typer.Exit(1) from None


def _kanban_say(text: str) -> None:
    """Board and task text is the user's: brackets in a title are not markup."""
    console.print(_console_safe(text), markup=False, highlight=False, soft_wrap=True)


def _kanban_board_path(slug: str, suffix: str = "") -> str:
    from urllib.parse import quote

    return f"/api/kanban/boards/{quote(slug, safe='')}{suffix}"


def _kanban_columns(raw: str) -> list[str]:
    """``"Backlog, Doing ,Done"`` -> ``["Backlog", "Doing", "Done"]``."""
    return [c.strip() for c in raw.split(",") if c.strip()]


def _kanban_task_line(t: dict) -> str:
    bits = [f"#{t.get('id')}", str(t.get("title", ""))]
    if t.get("priority"):
        bits.append(f"priority {t['priority']}")
    if t.get("attempts"):
        bits.append(f"attempt {t['attempts']} of {t.get('max_retries')}")
    reason = t.get("blocked_reason") or t.get("error")
    if reason:
        bits.append(f"- {str(reason)[:120]}")
    return "  ".join(bits)


def _kanban_count(n: int, noun: str) -> str:
    return f"{n} {noun}" if n == 1 else f"{n} {noun}s"


@kanban_app.command("boards")
def kanban_boards(include_archived: bool = typer.Option(False, "--archived", help="Include archived boards")) -> None:
    """List boards (true total)."""
    data = _kanban_call(_get, "/api/kanban/boards", {"include_archived": "true"} if include_archived else None)
    items = data.get("items", []) if isinstance(data, dict) else []
    total = data.get("total", len(items)) if isinstance(data, dict) else len(items)
    if not items:
        _kanban_say('No boards yet. Create one: agntspace kanban create "Launch"')
        return
    for b in items:
        line = f"{b.get('slug')}  {b.get('title')}  columns: {', '.join(b.get('columns') or [])}"
        if b.get("project_slug"):
            line += f"  project: {b['project_slug']}"
        if b.get("archived"):
            line += "  (archived)"
        _kanban_say(line)
    _kanban_say(f"{_kanban_count(total, 'board')}.")


@kanban_app.command("show")
def kanban_show(slug: str = typer.Argument(..., help="Board slug, from `agntspace kanban boards`")) -> None:
    """A board's columns, in order, with the tasks in each."""
    view = _kanban_call(_get, _kanban_board_path(slug))
    board = view.get("board", {}) if isinstance(view, dict) else {}
    header = f"{board.get('title')} ({board.get('slug')})"
    if board.get("project_slug"):
        header += f"  project: {board['project_slug']}"
    if board.get("archived"):
        header += "  - archived, read-only"
    _kanban_say(header)
    if board.get("description"):
        _kanban_say(str(board["description"]))
    for column, tasks in (view.get("tasks_by_column") or {}).items():
        if column == "(unknown)":
            # The board page does not draw these; say so here.
            _kanban_say(f"In no listed column ({len(tasks)}) - move them to one of the board's columns:")
        else:
            _kanban_say(f"{column} ({len(tasks)})")
        for t in tasks:
            _kanban_say(f"  {_kanban_task_line(t)}  [{t.get('column_name')}]" if column == "(unknown)" else f"  {_kanban_task_line(t)}")
    _kanban_say(f"{_kanban_count(int(view.get('task_count', 0)), 'task')}.")


@kanban_app.command("create")
def kanban_create(
    title: str = typer.Argument(..., help="The board's title"),
    description: str = typer.Option("", "--description", "-d"),
    project: str = typer.Option("", "--project", help="Slug of a project to link"),
    columns: str = typer.Option("", "--columns", help="Comma-separated, in order (default: Backlog, Ready, Running, Review, Done, Blocked)"),
    slug: str = typer.Option("", "--slug", help="A slug of your own instead of one made from the title"),
) -> None:
    """Create a board."""
    body: dict = {"title": title, "description": description, "project_slug": project, "slug_override": slug}
    if columns.strip():
        body["columns"] = _kanban_columns(columns)
    board = _kanban_call(_post, "/api/kanban/boards", body)
    _kanban_say(f"Created board {board.get('slug')}: {', '.join(board.get('columns') or [])}")


@kanban_app.command("settings")
def kanban_settings(
    slug: str = typer.Argument(..., help="Board slug"),
    title: str | None = typer.Option(None, "--title"),
    description: str | None = typer.Option(None, "--description", "-d"),
    project: str | None = typer.Option(None, "--project", help='Slug of a project to link; "" to unlink'),
    columns: str | None = typer.Option(
        None,
        "--columns",
        help="The whole column list, comma-separated, in order: add, reorder or remove. A column that holds tasks cannot be removed, and columns are never renamed.",
    ),
) -> None:
    """Change a board's title, description, project or columns (the board page's Settings)."""
    body: dict = {
        k: v
        for k, v in {"title": title, "description": description, "project_slug": project}.items()
        if v is not None
    }
    if columns is not None:
        body["columns"] = _kanban_columns(columns)
    if not body:
        _kanban_say("Nothing to change: pass --title, --description, --project or --columns.")
        raise typer.Exit(1)
    board = _kanban_call(_patch, _kanban_board_path(slug), body)
    _kanban_say(f"Saved {board.get('slug')}: {board.get('title')}  columns: {', '.join(board.get('columns') or [])}")


def _kanban_set_archived(slug: str, archived: bool) -> None:
    board = _kanban_call(_post, _kanban_board_path(slug, "/archive"), {"archived": archived})
    if archived:
        _kanban_say(f"Archived {board.get('slug')}. Restore it with: agntspace kanban restore {board.get('slug')}")
    else:
        _kanban_say(f"Restored {board.get('slug')}.")


@kanban_app.command("archive")
def kanban_archive(slug: str = typer.Argument(..., help="Board slug")) -> None:
    """Archive a board: hidden from the list and read-only, its tasks kept."""
    _kanban_set_archived(slug, True)


@kanban_app.command("restore")
def kanban_restore(slug: str = typer.Argument(..., help="Board slug")) -> None:
    """Bring an archived board back."""
    _kanban_set_archived(slug, False)


@kanban_app.command("tasks")
def kanban_tasks(
    slug: str = typer.Argument(..., help="Board slug"),
    column: str = typer.Option("", "--column", help="Only this column"),
) -> None:
    """List a board's tasks (true total), each with its column."""
    data = _kanban_call(_get, _kanban_board_path(slug, "/tasks"), {"column": column} if column else None)
    items = data.get("items", []) if isinstance(data, dict) else []
    total = data.get("total", len(items)) if isinstance(data, dict) else len(items)
    for t in items:
        _kanban_say(f"{t.get('column_name')}: {_kanban_task_line(t)}")
    where = f" in {column}" if column else ""
    _kanban_say(f"{_kanban_count(total, 'task')}{where}.")


@kanban_app.command("add")
def kanban_add(
    slug: str = typer.Argument(..., help="Board slug"),
    title: str = typer.Argument(..., help="The task's title"),
    description: str = typer.Option("", "--description", "-d"),
    column: str = typer.Option("", "--column", help="Column to add it to (default: Backlog)"),
    priority: int = typer.Option(0, "--priority", help="Higher runs first"),
    max_retries: int = typer.Option(3, "--max-retries", min=0, help="Attempts the task runner makes before it moves the task to Blocked"),
) -> None:
    """Add a task to a board."""
    body: dict = {"title": title, "description": description, "priority": priority, "max_retries": max_retries}
    if column.strip():
        body["column_name"] = column.strip()
    task = _kanban_call(_post, _kanban_board_path(slug, "/tasks"), body)
    _kanban_say(f"Added #{task.get('id')} to {slug} / {task.get('column_name')}: {task.get('title')}")


@kanban_app.command("task")
def kanban_task(task_id: int = typer.Argument(..., help="Task id, the number after #")) -> None:
    """One task, every field a person reads."""
    t = _kanban_call(_get, f"/api/kanban/tasks/{task_id}")
    _kanban_say(f"#{t.get('id')} {t.get('title')}")
    _kanban_say(f"  column: {t.get('column_name')}  priority: {t.get('priority')}  attempts: {t.get('attempts')} of {t.get('max_retries')}")
    for label, key in (
        ("description", "description"),
        ("worker", "assigned_worker_id"),
        ("result", "result"),
        ("error", "error"),
        ("blocked", "blocked_reason"),
        ("created", "created_at"),
        ("updated", "updated_at"),
        ("started", "started_at"),
        ("completed", "completed_at"),
    ):
        if t.get(key):
            _kanban_say(f"  {label}: {t[key]}")


@kanban_app.command("edit")
def kanban_edit(
    task_id: int = typer.Argument(..., help="Task id"),
    title: str | None = typer.Option(None, "--title"),
    description: str | None = typer.Option(None, "--description", "-d"),
    priority: int | None = typer.Option(None, "--priority"),
    max_retries: int | None = typer.Option(None, "--max-retries", min=0),
) -> None:
    """Change a task's title, description, priority or retry budget. Use `move` to change its column."""
    body = {
        k: v
        for k, v in {"title": title, "description": description, "priority": priority, "max_retries": max_retries}.items()
        if v is not None
    }
    if not body:
        _kanban_say("Nothing to change: pass --title, --description, --priority or --max-retries.")
        raise typer.Exit(1)
    t = _kanban_call(_patch, f"/api/kanban/tasks/{task_id}", body)
    _kanban_say(f"Saved #{t.get('id')}: {t.get('title')}")


@kanban_app.command("move")
def kanban_move(
    task_id: int = typer.Argument(..., help="Task id"),
    column: str = typer.Argument(..., help="One of the board's columns"),
    position: int | None = typer.Option(None, "--position", help="Place in the column, from 0 (default: last)"),
) -> None:
    """Move a task to another column."""
    body: dict = {"column_name": column}
    if position is not None:
        body["position"] = position
    t = _kanban_call(_post, f"/api/kanban/tasks/{task_id}/move", body)
    _kanban_say(f"Moved #{t.get('id')} to {t.get('column_name')}.")


@kanban_app.command("retry")
def kanban_retry(task_id: int = typer.Argument(..., help="Task id of a task in Blocked")) -> None:
    """Send a blocked task back to Ready with a fresh retry budget."""
    t = _kanban_call(_post, f"/api/kanban/tasks/{task_id}/retry")
    _kanban_say(f"#{t.get('id')} is back in {t.get('column_name')}.")


@kanban_app.command("delete")
def kanban_delete(
    task_id: int = typer.Argument(..., help="Task id"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Do not ask first"),
) -> None:
    """Delete a task. This cannot be undone."""
    if not yes and not typer.confirm(f"Delete task #{task_id}? This cannot be undone.", default=False):
        _kanban_say("Not deleted.")
        return
    data = _kanban_call(_delete, f"/api/kanban/tasks/{task_id}")
    if isinstance(data, dict) and data.get("deleted"):
        _kanban_say(f"Deleted #{task_id}.")
    else:
        _kanban_say(f"#{task_id} was already gone.")


@kanban_app.command("reclaim")
def kanban_reclaim() -> None:
    """Check now for running tasks whose worker stopped answering (this also runs on its own)."""
    counts = _kanban_call(_post, "/api/kanban/reclaim")
    counts = counts if isinstance(counts, dict) else {}
    _kanban_say(
        f"Checked {counts.get('scanned', 0)} running: {counts.get('reclaimed', 0)} back to Ready, "
        f"{counts.get('dead_lettered', 0)} moved to Blocked."
    )


# ═══════════════════════════════════════════
# AGENT RUNS — coding-agent observability
# ═══════════════════════════════════════════

runs_app = typer.Typer(
    help="Coding-agent runs: list, inspect, tail logs, cancel, and report events from a harness.",
    no_args_is_help=True,
)
app.add_typer(runs_app, name="runs")

_RUN_STATUS_STYLE = {  # arch:deterministic — terminal colour per status vocabulary value
    "waiting": "blue", "running": "yellow", "passed": "green", "failed": "red",
    "cancelled": "dim", "skipped": "dim", "idle": "green", "busy": "yellow", "offline": "red",
}


def _runs_call(fn, path: str, *args, **kwargs):  # noqa: ANN001, ANN002, ANN003, ANN202
    """Call an agent-runs route; print the stable error code instead of a traceback."""
    import httpx

    try:
        return fn(path, *args, **kwargs)
    except httpx.HTTPStatusError as exc:
        try:
            detail = exc.response.json().get("detail")
        except Exception:  # noqa: BLE001
            detail = exc.response.text
        if isinstance(detail, dict):
            console.print(f"[red]{detail.get('code', exc.response.status_code)}[/red] {detail.get('message', '')}")
        else:
            console.print(f"{exc.response.status_code} {detail}", markup=False)
        raise typer.Exit(1) from exc
    except httpx.TimeoutException as exc:
        typer.echo(f"Agent runs request timed out ({type(exc).__name__}).", err=True)
        raise typer.Exit(1) from exc
    except httpx.ConnectError as exc:
        console.print(f"[red]Server not running at {_get_base_url()}[/red]")
        raise typer.Exit(1) from exc


def _fmt_duration(seconds: float | None) -> str:
    if seconds is None:
        return "—"
    s = int(seconds)
    if s < 60:
        return f"{s}s"
    if s < 3600:
        return f"{s // 60}m {s % 60:02d}s"
    return f"{s // 3600}h {(s % 3600) // 60:02d}m"


def _status_text(status: str) -> str:
    return f"[{_RUN_STATUS_STYLE.get(status, 'white')}]{status}[/]"


def _reporter():  # noqa: ANN202
    import os as _os

    from agntspace.agent_runs.reporter import AgentRunReporter

    return AgentRunReporter(
        _get_base_url(),
        worker_id=(_os.environ.get("AGNTSPACE_WORKER_ID") or "").strip(),
        headers=_auth_headers(),
        verify=_http_verify(),
    )


def _report(fn):  # noqa: ANN001, ANN202
    from agntspace.agent_runs.reporter import ReportError

    try:
        return fn()
    except ReportError as exc:
        console.print(f"[red]{exc.code}[/red] {exc}")
        raise typer.Exit(1) from exc


@runs_app.command("list")
def runs_list(
    active: bool = typer.Option(False, "--active", help="Only waiting and running runs"),
    finished: bool = typer.Option(False, "--finished", help="Only finished runs, most recent first"),
    status: str = typer.Option("", "--status", help="waiting, running, passed, failed or cancelled"),
    limit: int = typer.Option(20, "--limit", "-n"),
    offset: int = typer.Option(0, "--offset"),
    as_json: bool = typer.Option(False, "--json"),
) -> None:
    """List agent runs, newest first."""
    params: dict = {"limit": limit, "offset": offset}
    if active and not finished:
        params["active"] = "true"
    elif finished and not active:
        params["active"] = "false"
    if status:
        params["status"] = status
    data = _runs_call(_get, "/api/agent-runs", params)
    if as_json:
        console.print_json(data=data)
        return
    items = data.get("items") or []
    if not items:
        console.print("[dim]No agent runs.[/dim]")
        return
    table = Table(title=f"Agent runs ({len(items)} of {data.get('total', len(items))})")
    for col in ("Status", "Run", "Task", "Repo / branch", "Worker", "Started by", "Duration"):
        table.add_column(col)
    for run in items:
        where = " · ".join(x for x in (run.get("repo"), run.get("branch")) if x) or "—"
        table.add_row(
            _status_text(run["status"]), run["id"], run.get("title") or "", where,
            run.get("worker_id") or "—", run.get("started_by") or "—", _fmt_duration(run.get("duration_s")),
        )
    console.print(table)
    if data.get("has_more"):
        console.print(f"[dim]More: --offset {offset + len(items)}[/dim]")


@runs_app.command("show")
def runs_show(run_id: str = typer.Argument(..., help="Run id"), as_json: bool = typer.Option(False, "--json")) -> None:
    """One run with its steps."""
    run = _runs_call(_get, f"/api/agent-runs/{run_id}")["run"]
    if as_json:
        console.print_json(data=run)
        return
    console.print(f"{_status_text(run['status'])}  [bold]{run.get('title')}[/bold]  ({run['id']})")
    meta = [
        ("Repo", run.get("repo")), ("Branch", run.get("branch")), ("Agent", run.get("agent")),
        ("Worker", run.get("worker_id")), ("Started by", run.get("started_by")),
        ("Duration", _fmt_duration(run.get("duration_s"))), ("Link", run.get("url")),
    ]
    for label, value in meta:
        if value:
            console.print(f"  {label}: {value}", markup=False)
    if run.get("cancel_requested") and run["status"] in ("waiting", "running"):
        console.print("  [yellow]Cancel requested — waiting for the agent to stop.[/yellow]")
    if run.get("summary"):
        console.print(f"  Summary: {run['summary']}", markup=False)
    if run.get("logs_dropped"):
        console.print(f"  [yellow]{run['logs_dropped']} log lines over the per-run limit were not stored.[/yellow]")
    steps = run.get("steps") or []
    if steps:
        table = Table(title="Steps")
        for col in ("#", "Status", "Step", "Duration"):
            table.add_column(col)
        for step in steps:
            table.add_row(str(step["seq"]), _status_text(step["status"]), step.get("name") or step["step_id"],
                          _fmt_duration(step.get("duration_s")))
        console.print(table)


@runs_app.command("logs")
def runs_logs(
    run_id: str = typer.Argument(..., help="Run id"),
    step: str = typer.Option("", "--step", help="Only this step's lines"),
    follow: bool = typer.Option(False, "--follow", "-f", help="Keep printing new lines until the run ends"),
) -> None:
    """Print a run's log lines."""
    import time as _time

    after = 0
    while True:
        params: dict = {"after_id": after, "limit": 1000}
        if step:
            params["step_id"] = step
        data = _runs_call(_get, f"/api/agent-runs/{run_id}/logs", params)
        for line in data.get("items") or []:
            console.print(line["line"], markup=False, highlight=False)
        after = data.get("next_after_id", after)
        if data.get("has_more"):
            continue
        if not follow:
            return
        run = _runs_call(_get, f"/api/agent-runs/{run_id}")["run"]
        if run["status"] not in ("waiting", "running"):
            console.print(f"[dim]Run {run['status']}.[/dim]")
            return
        _time.sleep(2)


@runs_app.command("workers")
def runs_workers(as_json: bool = typer.Option(False, "--json")) -> None:
    """Machines and slots that report runs: state, load, GPUs and current job."""
    items = _runs_call(_get, "/api/agent-runs/workers").get("items") or []
    if as_json:
        console.print_json(data=items)
        return
    if not items:
        console.print("[dim]No workers have reported yet. Start one with: agntspace runs worker --id <name>[/dim]")
        return
    table = Table(title="Workers")
    for col in ("State", "Worker", "Host", "CPU", "Memory", "Running"):
        table.add_column(col)
    for w in items:
        cpu = f"{w['cpu_percent']:.0f}%" if w.get("cpu_percent") is not None else "—"
        mem = "—"
        if w.get("memory_used_mb") is not None and w.get("memory_total_mb"):
            mem = f"{w['memory_used_mb'] / 1024:.1f} / {w['memory_total_mb'] / 1024:.1f} GB"
        table.add_row(_status_text(w["state"]), w.get("label") or w["id"], w.get("host") or "—", cpu, mem,
                      w.get("current_run_title") or w.get("current_run_id") or "—")
    console.print(table)
    for w in items:
        for line in _gpu_lines(w.get("gpus")):
            console.print(f"{w.get('label') or w['id']}: {line}", soft_wrap=True, markup=False)


@runs_app.command("cancel")
def runs_cancel(run_id: str = typer.Argument(..., help="Run id")) -> None:
    """Ask a run's agent to stop (a waiting run is cancelled at once)."""
    run = _runs_call(_post, f"/api/agent-runs/{run_id}/cancel")["run"]
    if run["status"] == "cancelled":
        console.print(f"Cancelled {run_id}.", markup=False)
    elif run.get("cancel_requested"):
        console.print(f"Asked the agent running {run_id} to stop.", markup=False)
    else:
        console.print(f"{run_id} is already {run['status']}.", markup=False)


@runs_app.command("start")
def runs_start(
    title: str = typer.Option(..., "--title", help="The task the agent works on"),
    run_id: str = typer.Option("", "--run-id", help="Your own id (default: the server makes one)"),
    repo: str = typer.Option("", "--repo"),
    branch: str = typer.Option("", "--branch"),
    agent: str = typer.Option("", "--agent", help="e.g. claude-code, cursor"),
    started_by: str = typer.Option("", "--started-by"),
    url: str = typer.Option("", "--url", help="Link to the agent's own session or PR"),
    queued: bool = typer.Option(False, "--queued", help="Record it as waiting for a worker"),
) -> None:
    """Report a run starting (or queued). Prints the run id. Worker: AGNTSPACE_WORKER_ID."""
    rep = _reporter()
    meta = {k: v for k, v in {"repo": repo, "branch": branch, "agent": agent, "started_by": started_by, "url": url}.items() if v}
    if queued:
        new_id = _report(lambda: rep.queue_run(title=title, run_id=run_id, **meta))
    else:
        new_id = _report(lambda: rep.start_run(title=title, run_id=run_id, **meta))
        for item in getattr(rep, "guidance", []) or []:
            typer.echo(f"Repository guidance [{item['category']}]: {item['rule']}", err=True)
    console.print(new_id, markup=False)


@runs_app.command("step")
def runs_step(
    run_id: str = typer.Argument(...),
    step_id: str = typer.Argument(...),
    name: str = typer.Option("", "--name", help="Shown name (default: the step id)"),
    status: str = typer.Option("", "--status", help="Finish the step: passed, failed, cancelled or skipped"),
    summary: str = typer.Option("", "--summary"),
) -> None:
    """Report a step starting, or finishing with --status (exit 3 when cancel was asked)."""
    rep = _reporter()
    if status:
        _report(lambda: rep.finish_step(run_id, step_id, status, summary))
    else:
        _report(lambda: rep.start_step(run_id, step_id, name))
    if rep.should_cancel(run_id):
        console.print("[yellow]cancel requested[/yellow]")
        raise typer.Exit(3)


@runs_app.command("log")
def runs_log(
    run_id: str = typer.Argument(...),
    text: str = typer.Argument("", help="Lines to add; omit to read standard input"),
    step: str = typer.Option("", "--step"),
    level: str = typer.Option("info", "--level", help="debug, info, warning or error"),
) -> None:
    """Add log lines to a run (exit 3 when a person asked to cancel it)."""
    import sys as _sys

    body = text if text else _sys.stdin.read()
    lines = body.splitlines()
    if not lines:
        return
    rep = _reporter()
    for start in range(0, len(lines), 500):
        chunk = lines[start:start + 500]
        _report(lambda chunk=chunk: rep.log(run_id, chunk, step_id=step, level=level))
    if rep.should_cancel(run_id):
        console.print("[yellow]cancel requested[/yellow]")
        raise typer.Exit(3)


@runs_app.command("finish")
def runs_finish(
    run_id: str = typer.Argument(...),
    status: str = typer.Argument(..., help="passed, failed or cancelled"),
    summary: str = typer.Option("", "--summary"),
) -> None:
    """Report a run's end. Open steps close with it."""
    rep = _reporter()
    _report(lambda: rep.finish_run(run_id, status, summary))
    console.print(f"{run_id} {status}", markup=False)


@runs_app.command("check")
def runs_check(
    name: str = typer.Argument(..., help="The check that ran, e.g. ruff, tsc, pytest"),
    repo: str = typer.Option(..., "--repo", help="owner/name of the repository the check ran in"),
    error: str = typer.Option("", "--error", help="Why it failed: the first error line (a test id, a rule and file)"),
    group: str = typer.Option("pre-push", "--group", help="What ran the check: pre-push, pre-commit, an agent's name"),
    branch: str = typer.Option("", "--branch"),
    passed: bool = typer.Option(False, "--passed", help="Report a check that passed (the default reports a failure)"),
    quiet: bool = typer.Option(False, "--quiet", help="Print nothing and exit 0 even when AgntSpace is unreachable (for git hooks)"),
    show_lesson: bool = typer.Option(False, "--show-lesson", help="After reporting a failure, print the repository's lesson that names this error, if one does"),
) -> None:
    """Report a check that ran on this machine (a hook's lint, type check or tests), so a failure caught
    before GitHub is counted with CI's in Agent runs -> Repeat mistakes."""
    from agntspace.agent_runs.reporter import ReportError
    from agntspace.agent_runs.service import LOCAL_CHECK_AGENT

    status = "passed" if passed else "failed"
    step = {"type": "step.finished", "step_id": "check", "status": status, "summary": error}
    events = [
        {"type": "run.started", "run_id": "", "title": group, "agent": LOCAL_CHECK_AGENT, "repo": repo, "branch": branch},
        {"type": "step.started", "step_id": "check", "name": name},
        step,
        {"type": "run.finished", "status": status, "summary": error},
    ]
    rep = _reporter()
    try:
        run_id = rep.send(events[:1])["results"][0]["run_id"]
        rep.send([{**event, "run_id": run_id} for event in events[1:]])
    except ReportError as exc:
        if quiet:
            return
        console.print(f"[red]{exc.code}[/red] {exc}")
        raise typer.Exit(1) from exc
    if not quiet:
        console.print(f"Reported: {group} / {name} {status} in {repo} ({run_id})", markup=False)
    if show_lesson and not passed and error.strip():
        # The lesson that applies, at the moment it applies. Printed even with --quiet: it is the
        # one line a hook wants shown. Unreachable or no match prints nothing.
        try:
            found = _get("/api/agent-runs/ci/lessons/match", params={"repo": repo, "error": error})
        except Exception:  # noqa: BLE001 — a hook must never fail because the lesson could not be asked
            return
        lesson = (found or {}).get("lesson") if isinstance(found, dict) else None
        if lesson:
            _print_verbatim(f"Lesson ({lesson.get('date')}): {lesson.get('title')}")
            if lesson.get("rule"):
                _print_verbatim(f"  Rule: {lesson.get('rule')}")
            _print_verbatim(f"  In {lesson.get('path')}")


@runs_app.command("worker")
def runs_worker(
    worker_id: str = typer.Option(..., "--id", help="This machine or slot's name, e.g. laptop-slot-1"),
    label: str = typer.Option("", "--label", help="Shown name"),
    interval: int = typer.Option(15, "--interval", help="Seconds between heartbeats"),
    once: bool = typer.Option(False, "--once", help="Send one heartbeat and exit"),
) -> None:
    """Heartbeat this machine's CPU and memory so it shows as an online worker."""
    import time as _time

    from agntspace.agent_runs.machine import MachineProbe
    from agntspace.agent_runs.reporter import AgentRunReporter, ReportError

    probe = MachineProbe()
    probe.cpu_percent()  # prime the delta so the first heartbeat carries a figure
    rep = AgentRunReporter(_get_base_url(), worker_id=worker_id, headers=_auth_headers(), verify=_http_verify())
    interval = max(5, interval)
    _time.sleep(1)
    while True:
        sample = probe.sample()
        if label:
            sample["label"] = label
        try:
            rep.heartbeat(**sample)
            if once:
                console.print(f"Heartbeat sent for {worker_id}.", markup=False)
                return
        except ReportError as exc:
            console.print(f"[red]{exc.code}[/red] {exc}")
            if once:
                raise typer.Exit(1) from exc
        _time.sleep(interval)


@runs_app.command("ci")
def runs_ci(
    repo: str = typer.Option("", "--repo", help="Only this owner/name"),
    as_json: bool = typer.Option(False, "--json"),
) -> None:
    """GitHub Actions now: runs and jobs in progress, the queue, today's totals and this PC's runner slots."""
    snap = _runs_call(_get, "/api/agent-runs/ci")
    if as_json:
        console.print_json(data=snap)
        return
    console.print(f"Auth: {snap.get('auth')}  ·  GitHub calls so far: {snap.get('api_calls')}  ·  left this hour: {(snap.get('rate') or {}).get('remaining', '?')}", markup=False)
    slots = (snap.get("local") or {}).get("slots")
    # None while this PC's runners are not read, or an older server does not name them.
    here = {s["name"] for s in slots} if slots is not None and all(s.get("name") for s in slots) else None
    for st in snap.get("repos") or []:
        if repo and st.get("repo") != repo:
            continue
        console.print(f"\n[bold]{st.get('repo')}[/bold]")
        for key, err in (st.get("errors") or {}).items():
            console.print(f"  [red]{err.get('code')}[/red] ({key}) {err.get('message')}")
        today = st.get("today") or {}
        if today:
            rate = today.get("success_rate")
            loc = today.get("locations") or {}
            elsewhere = (loc.get('machine') or {}).get('minutes', 0)
            console.print(
                f"  Today: {today.get('runs')} runs, {today.get('passed')} passed, {today.get('failed')} failed"
                f"{f', {round(rate * 100)}% pass rate' if rate is not None else ''}; job time "
                f"This PC {loc.get('pc', {}).get('minutes', 0)}m, "
                f"{f'your other machines {elsewhere}m, ' if elsewhere else ''}"
                f"GitHub cloud {loc.get('cloud', {}).get('minutes', 0)}m",
                markup=False,
            )
        table = Table(title="In progress")
        for col in ("Run id", "Run", "Job", "Status", "Where", "Runner"):
            table.add_column(col)
        rows = 0
        for run in st.get("live") or []:
            for job in run.get("jobs") or []:
                where = {"pc": "This PC", "cloud": "GitHub cloud"}.get(job.get("location"), "-")
                # Every self-hosted job is filed under "pc"; one whose runner is not among this PC's is elsewhere.
                if where == "This PC" and job.get("runner") and here is not None and job["runner"] not in here:
                    where = "Another machine"
                table.add_row(str(run.get("id")), f"{run.get('name')} #{','.join(str(p) for p in run.get('prs') or []) or '-'}",
                              str(job.get("name")), str(job.get("conclusion") or job.get("status")), where,
                              str(job.get("runner") or "-"))
                rows += 1
        if rows:
            console.print(table)
            console.print(f"  [dim]Pause one: agntspace runs ci-pause --repo {st.get('repo')} RUN_ID[/dim]")
        else:
            console.print("  [dim]No run in progress.[/dim]")
    paused = [p for p in snap.get("paused") or [] if not repo or p.get("repo") == repo]
    if paused:
        console.print("\nPaused (agntspace runs ci-resume --repo REPO RUN_ID):", markup=False)
        for p in paused:
            prs = ",".join(str(n) for n in p.get("prs") or []) or "-"
            console.print(f"  {p.get('repo')} {p.get('id')}  {p.get('title') or p.get('name')}  PR {prs}  paused {p.get('paused_at', '')[:16]}", markup=False)
    local = snap.get("local") or {}
    if local:
        console.print(f"\nRunner slots in {local.get('distro')} ({local.get('state')}):", markup=False)
        for s in local.get("slots") or []:
            cur = (s.get("current") or {}).get("job")
            console.print(f"  Slot {s.get('slot')}: {s.get('active')}{f' - running {cur}' if cur else ' - idle'}", markup=False)
    elif snap.get("local_error"):
        console.print(f"[yellow]{snap.get('local_error')}[/yellow]")


@runs_app.command("ci-code")
def runs_ci_code(
    job: str = typer.Argument(..., help="GitHub job id, or the name of the runner the job is on"),
    repo: str = typer.Option("", "--repo", help="Only this owner/name"),
    lines: int = typer.Option(40, "--lines", min=1, max=200, help="Last lines of the runner's log to print"),
    as_json: bool = typer.Option(False, "--json"),
) -> None:
    """What a running GitHub Actions job executes now: its step, that step's code and its runner's log."""
    from urllib.parse import quote

    data = _runs_call(_get, f"/api/agent-runs/ci/jobs/{quote(job, safe='')}/code", {"repo": repo})
    if as_json:
        console.print_json(data=data)
        return
    step = data.get("step") or {}
    _print_verbatim(f"{data.get('repo')}  {data.get('job')}  on {data.get('runner') or '-'}  ({data.get('status')})")
    _print_verbatim(f"Step {step.get('number')} of {len(data.get('steps') or [])}: {step.get('name')}" if step else "No step in progress.")
    code = data.get("code")
    if code:
        _print_verbatim(f"\n{code.get('path')} line {code.get('line')}:\n{code.get('text')}")
    else:
        missing = data.get("code_missing") or {}
        _print_verbatim(f"\nCode not shown: {missing.get('cause') or missing.get('reason')}")
    log = data.get("log")
    if not log:
        missing = data.get("log_missing") or {}
        _print_verbatim(f"\nRunner's log not shown: {missing.get('cause') or missing.get('reason')}")
        return
    shown = (log.get("lines") or [])[-lines:]
    before = int(log.get("more") or 0) + len(log.get("lines") or []) - len(shown)
    _print_verbatim(f"\nRunner's log, last written {log.get('written')}" + (f" ({before} earlier lines not shown)" if before else ""))
    for line in [*(f"$ {row}" for row in (log.get("code") or "").splitlines()), *shown]:
        _print_verbatim(line)


@runs_app.command("lessons")
def runs_lessons(
    repo: str = typer.Option(..., "--repo", help="owner/name of a followed repository"),
    match: str = typer.Option("", "--match", help="A failure's error text: print the one lesson that names it"),
    limit: int = typer.Option(0, "--limit", help="At most this many live lessons (default 8)"),
    max_chars: int = typer.Option(0, "--max-chars", help="Size budget of the live list in characters (default 1200)"),
    served: bool = typer.Option(False, "--served", help="How often lessons were served, and whether their class was recorded again"),
    days: int = typer.Option(30, "--days", help="Days back for --served, today included"),
    as_json: bool = typer.Option(False, "--json"),
) -> None:
    """A repository's lessons for an agent: the mistake classes that keep coming back now, one prevention
    rule each, in a fixed size. With --match, the one lesson that names a failure."""
    if served:
        data = _runs_call(_get, "/api/agent-runs/ci/lessons/served", {"repo": repo, "days": days})
        if as_json:
            console.print_json(data=data)
            return
        if not data.get("ok"):
            console.print(str(data.get("message") or data.get("reason")), markup=False)
            raise typer.Exit(1)
        console.print(
            f"{data.get('repo')}  {data.get('from')} to {data.get('to')}: {data.get('asked')} failures asked about, "
            f"{data.get('matched')} answered by a lesson; {data.get('live_shown')} showings in the live list.",
            markup=False,
        )
        for it in data.get("items") or []:
            again = it.get("recorded_again")
            tail = "no class, cannot be followed" if again is None else f"class recorded again {again} time{'s' if again != 1 else ''} since"
            _print_verbatim(f"- {it.get('served')}x (last {it.get('last_served')}) {it.get('title')}: {tail}")
        if data.get("has_more"):
            console.print(f"Showing {len(data.get('items') or [])} of {data.get('total')} served lessons.", markup=False)
        return
    if match:
        data = _runs_call(_get, "/api/agent-runs/ci/lessons/match", {"repo": repo, "error": match})
    else:
        params: dict = {"repo": repo}
        if limit:
            params["limit"] = limit
        if max_chars:
            params["max_chars"] = max_chars
        data = _runs_call(_get, "/api/agent-runs/ci/lessons/live", params)
    if as_json:
        console.print_json(data=data)
        return
    if not data.get("ok"):
        console.print(str(data.get("message") or data.get("reason")), markup=False)
        raise typer.Exit(1)
    if match:
        lesson = data.get("lesson")
        if not lesson:
            console.print(f"No lesson of {data.get('repo')} names this failure ({data.get('lessons_read')} lessons read).", markup=False)
            return
        _print_verbatim(f"Lesson ({lesson.get('date')}): {lesson.get('title')}")
        _print_verbatim(f"  Rule: {lesson.get('rule') or '(this lesson states no rule)'}")
        _print_verbatim(f"  In {lesson.get('path')}")
        return
    items = data.get("items") or []
    if not items:
        console.print(
            f"No lesson class of {data.get('repo')} came back in the last {data.get('window_days')} days "
            f"({data.get('lessons_read')} lessons read).", markup=False,
        )
    for it in items:
        mark = "guard did not hold" if it.get("guard_failed") else f"{it.get('lessons')} lessons"
        _print_verbatim(f"- {it.get('class')} ({mark}, last {it.get('date')}): {it.get('rule')}")
    left = []
    if data.get("left_out"):
        left.append(f"{data.get('left_out')} more did not fit the size budget")
    if data.get("without_rule"):
        left.append(f"{data.get('without_rule')} have no rule written in their newest lesson")
    if items or left:
        console.print(
            f"{len(items)} of {data.get('live_classes')} live classes shown" + (": " + "; ".join(left) if left else "") + ".",
            markup=False,
        )


@runs_app.command("kpis")
def runs_kpis(
    repo: str = typer.Option("", "--repo", help="Only this owner/name (default: every followed repository)"),
    days: int = typer.Option(30, "--days", help="Days back, today included"),
    as_json: bool = typer.Option(False, "--json"),
) -> None:
    """The CI KPIs kept per day: first-try pass rate, infrastructure failures, flake rate, red hours, repeats."""
    params: dict = {"days": days}
    if repo:
        params["repo"] = repo
    data = _runs_call(_get, "/api/agent-runs/ci/kpi-history", params)
    if as_json:
        console.print_json(data=data)
        return

    def pct(rate: float | None) -> str:
        return "-" if rate is None else f"{round(rate * 100)}%"

    def num(value: object) -> str:
        return "-" if value is None else str(value)

    for series in data.get("repos") or []:
        items = series.get("items") or []
        win = series.get("window") or {}
        console.print(f"\n{series.get('repo')}  {data.get('from')} to {data.get('to')}", markup=False)
        if not items:
            console.print("  No day is kept in this period yet.", markup=False)
            continue
        table = Table()
        for col in ("Day", "First-try pass rate", "Gating jobs", "Infrastructure failures", "Flake rate", "Red hours", "Repeats with no lesson"):
            table.add_column(col)
        for row in items:
            table.add_row(
                str(row.get("day")), pct(row.get("first_try_rate")),
                f"{row.get('first_passed')} of {row.get('first_decided')}", str(row.get("infrastructure")),
                pct(row.get("flake_rate")), f"{row.get('red_hours')}", num(row.get("repeats_without_lesson")),
            )
        console.print(table)
        in_all = f"; {series.get('total')} days kept in all, the first {series.get('first_day')}" if series.get("has_more") else ""
        console.print(
            f"  Whole period ({win.get('days_recorded')} days kept): first-try pass rate {pct(win.get('first_try_rate'))} "
            f"({win.get('first_passed')} of {win.get('first_decided')} gating jobs), "
            f"{win.get('infrastructure')} infrastructure failures, flake rate {pct(win.get('flake_rate'))}, "
            f"{win.get('red_hours')} red hours, {num(win.get('repeats_without_lesson'))} repeats with no lesson now{in_all}",
            markup=False,
        )


@runs_app.command("learning")
def runs_learning(
    repo: str = typer.Argument(..., help="owner/name"),
    review: Path | None = typer.Option(None, "--review", exists=True, dir_okay=False, help="Reviewed lesson JSON"),
) -> None:
    """List evidence and effectiveness, or submit a reviewed rule against a specific revision."""
    if review:
        fields = json.loads(review.read_text(encoding="utf-8"))
        data = _runs_call(_put, "/api/agent-runs/ci/learning", {**fields, "repo": repo})
    else:
        data = _runs_call(_get, "/api/agent-runs/ci/learning", {"repo": repo})
    console.print_json(data=data)


@runs_app.command("learning-hook")
def runs_learning_hook(agent: str = typer.Argument(...)) -> None:
    """Codex / Claude Code UserPromptSubmit adapter. Never block a prompt."""
    import sys

    from agntspace.agent_runs import learning_agents

    try:
        event = json.load(sys.stdin)
        body = learning_agents.request(agent, event)
        result = learning_agents.context(_post("/api/agent-runs/ci/learning/check", body, timeout=4))
    except Exception:
        result = {}
    typer.echo(json.dumps(result))


@runs_app.command("learning-hooks")
def runs_learning_hooks(agent: str = typer.Argument(...), install: bool = typer.Option(False, "--install")) -> None:
    """Preview a prompt adapter or install it in this monitored GitHub checkout."""
    from agntspace.agent_runs import learning_agents
    from agntspace.agent_runs.learning_checks import git

    if agent not in learning_agents.FILES:
        raise typer.BadParameter("Choose codex or claude.")
    if not install:
        typer.echo(json.dumps(learning_agents.adapter_config(agent), indent=2))
        return
    root = Path(git("rev-parse", "--show-toplevel").decode().strip())
    remote = learning_agents.origin(root)
    repo = learning_agents.canonical_origin(root)
    _runs_call(_get, "/api/agent-runs/ci/learning", {"repo": repo})
    if remote.casefold() != repo.casefold():
        git("config", "--local", "agntspace.learningOrigin", f"{remote} {repo}")
    learning_agents.install(root, agent)
    typer.echo(f"Added {agent} prompt hook for {repo}. Review the configuration before trusting it.")


@runs_app.command("remedy")
def runs_remedy(case: str = typer.Argument(...), output: Path = typer.Argument(...)) -> None:
    """Prepare a draft and local patches in a new directory. No apply, push or PR."""
    from agntspace.agent_runs import learning_agents, learning_remedy

    repo = learning_agents.origin(Path.cwd())
    bundle = _runs_call(_get, "/api/agent-runs/ci/learning", {"repo": repo, "remedy": case})
    checks = learning_remedy.export(output, bundle)
    typer.echo(json.dumps({"checks": checks, "warning": bundle.get("warning")}))


@runs_app.command("import-lessons")
def runs_import_lessons(
    directory: Path = typer.Argument(..., exists=True, file_okay=False),
    vault: Path | None = typer.Option(None, "--vault", exists=True, file_okay=False),
) -> None:
    """Seed the central registry from a trusted private export without overwriting edits."""
    from agntspace.agent_runs.lesson_registry import LessonRegistry
    from agntspace.infra.config import get_settings

    registry = LessonRegistry(vault or get_settings().root_dir)
    files = sorted(directory.glob("*/catalog.json"))
    if not files:
        raise typer.BadParameter("Expected per-repository folders containing catalog.json and assessment.json")
    for path in files:
        report = registry.import_catalog(json.loads(path.read_text(encoding="utf-8")),
                                         json.loads(path.with_name("assessment.json").read_text(encoding="utf-8")))
        typer.echo(json.dumps(report))


@runs_app.command("lesson-pr")
def runs_lesson_pr(
    repo: str = typer.Argument(..., help="One monitored GitHub owner/name"),
    review: str = typer.Option("", "--review", help="Reviewed plan ID. Still requires terminal confirmation."),
    document: str = typer.Option("", "--document", help="Separate document review ID from the same preview."),
    issue: int = typer.Option(0, "--issue", help="Open website issue number."),
    build_sha256: str = typer.Option("", "--build-sha256", help="SHA-256 of the passing website build log."),
    test_sha256: str = typer.Option("", "--test-sha256", help="SHA-256 of the passing website test log."),
) -> None:
    """Preview a mirror diff or explicitly approve a single draft pull request."""
    import asyncio
    import subprocess
    import sys

    from agntspace.agent_runs.ci_source import CiSource
    from agntspace.agent_runs.lesson_publication import GitHubCLI, prepare, publish
    from agntspace.agent_runs.lesson_registry import LessonRegistry, key
    from agntspace.infra.config import get_settings
    from agntspace.infra.settings_service import SettingsService

    settings = get_settings()
    registry = LessonRegistry(settings.root_dir)

    def enabled(name):
        src = CiSource(settings_service=SettingsService(settings.config_path))
        return name in {key(r) for r in src.configured_repos()} and src.enabled(name, "lessons")

    evidence = (issue, build_sha256, test_sha256)

    def show_diff(patch):
        for line in patch.splitlines():
            typer.echo("".join(c if c.isprintable() else ascii(c)[1:-1] for c in line))

    def confirm(actor, plan, phrase):
        if not sys.stdin.isatty() or not sys.stdout.isatty():
            return ""
        typer.echo(f"GitHub account {actor}. Publish {plan.count} lessons to {plan.visibility} {plan.repo}.")
        typer.echo(f"Create {plan.branch} and a draft PR targeting {ascii(plan.base)} at {plan.head}.")
        if plan.document:
            if phrase.startswith("approve document "):
                typer.echo("Review the additional document and draft PR text. This step alone publishes nothing.")
                show_diff(plan.document["patch"])
                show_diff(plan.body)
                if issue:
                    typer.echo(f"Confirm #{issue} covers this mirror and both log hashes are from passing checks for this change.")
            else:
                typer.echo(f"Publish the mirror together with {plan.document['path']}.")
        typer.echo("Publication shares these changes with repository readers and may trigger CI.")
        return input(f"Type {phrase} to approve, or press Enter to cancel: ")

    try:
        if not enabled(key(repo)):
            raise ValueError("Choose a monitored repository with lessons enabled.")
        client = GitHubCLI()
        if document and not review:
            raise ValueError("A document ID alone cannot authorize publication.")
        if review:
            if not sys.stdin.isatty() or not sys.stdout.isatty():
                raise ValueError("Approval requires an interactive terminal.")
            url = asyncio.run(publish(
                registry, repo, review, confirm, client, enabled,
                document_id=document, evidence=evidence,
            ))
            typer.echo(url)
        else:
            plan = asyncio.run(prepare(registry, repo, client.request, evidence=evidence))
            preview = plan.review()
            if sys.stdout.isatty():
                patch = preview.pop("patch")
                if preview["document"]:
                    preview["document"].pop("patch")
                typer.echo(json.dumps(preview, indent=2))
                show_diff(patch)
                if plan.document:
                    show_diff(plan.document["patch"])
                if plan.document and plan.document["missing"]:
                    typer.echo(plan.document["missing"])
                elif plan.governance["blocked"] and not plan.document_id:
                    typer.echo("Publication stopped. Review the repository requirements separately.")
                elif patch:
                    command = f"agntspace runs lesson-pr {plan.repo} --review {plan.fingerprint}"
                    if plan.document_id:
                        command += f" --document {plan.document_id}"
                    if issue:
                        command += f" --issue {issue} --build-sha256 {build_sha256} --test-sha256 {test_sha256}"
                    typer.echo("Review with " + command)
                else:
                    typer.echo("No changes to publish.")
            else:
                typer.echo(json.dumps(preview, indent=2))
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as exc:
        raise typer.BadParameter(str(exc)) from exc


@runs_app.command("sync-lessons")
def runs_sync_lessons(
    repo: str = typer.Argument(..., help="GitHub owner/name of this checkout"),
    vault: Path | None = typer.Option(None, "--vault", exists=True, file_okay=False),
    apply: bool = typer.Option(False, "--apply", help="Update the registry and local mirror. No Git writes."),
    resolve: list[str] | None = typer.Option(None, "--resolve", help="Conflict token=central or token=repository."),
) -> None:
    """Preview or apply two-way lesson synchronization from a local checkout."""
    from agntspace.agent_runs.lesson_registry import LessonRegistry
    from agntspace.agent_runs.lesson_sync import sync

    choices = {}
    for arg in resolve or []:
        token, _, side = arg.partition("=")
        if side not in ("central", "repository"):
            raise typer.BadParameter("Expected token=central or token=repository")
        choices[token] = side
    from agntspace.infra.config import get_settings

    registry = LessonRegistry(vault or get_settings().root_dir)
    try:
        result = sync(registry, repo, apply=apply, resolutions=choices)
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc
    typer.echo(json.dumps(result, indent=2))
    if result["conflicts"]:
        raise typer.Exit(2)


@runs_app.command("semantic-review")
def runs_semantic_review(
    catalog: Path = typer.Argument(..., exists=True, dir_okay=False),
    pinned: bool = typer.Option(False, "--pinned"),
) -> None:
    """Compare local lessons using BGE-M3 on the loopback Ollama service."""
    from agntspace.agent_runs.prevention_semantic import semantic_review

    report = semantic_review(json.loads(catalog.read_text(encoding="utf-8")), pinned=pinned)
    typer.echo(json.dumps(report, indent=2))


@runs_app.command("relevance")
def runs_relevance(
    catalog: Path = typer.Argument(..., exists=True, dir_okay=False),
    pinned: bool = typer.Option(False, "--pinned", help="Assess the source revision instead of the staged tree."),
    search: str = typer.Option("", "--search", help="Filter the inventory, including retired lessons."),
) -> None:
    """Assess lesson relevance and show canonical guidance for repeated mistakes."""
    from agntspace.agent_runs.prevention_runtime import relevance

    report = relevance(json.loads(catalog.read_text(encoding="utf-8")), pinned=pinned, search=search)
    typer.echo(json.dumps(report, indent=2))


@runs_app.command("prevention")
def runs_prevention(
    catalog: Path = typer.Argument(..., exists=True, dir_okay=False),
    task: str = typer.Option("", "--task"),
    audit: bool = typer.Option(False, "--audit"),
    execute: bool = typer.Option(False, "--execute", help="Run referenced pytest files in a trusted staged tree."),
    receipts: Path | None = typer.Option(None, "--receipts", exists=True, dir_okay=False),
    require_review: bool = typer.Option(False, "--require-review"),
) -> None:
    """Check a private prevention catalog offline against this repository's staged tree."""
    from agntspace.agent_runs.prevention_runtime import scan

    report = scan(
        json.loads(catalog.read_text(encoding="utf-8")), task=task, audit=audit, execute=execute,
        receipts=json.loads(receipts.read_text(encoding="utf-8")) if receipts else {},
    )
    typer.echo(json.dumps(report, indent=2))
    if report["blocked"] or (require_review and report["review"]):
        raise typer.Exit(2)


@runs_app.command("protect")
def runs_protect(
    repo: str = typer.Argument(..., help="owner/name"),
    task: str = typer.Option("", "--task"),
    staged: bool = typer.Option(False, "--staged", help="Check staged paths. Exit 2 if a companion is missing."),
    hook: bool = typer.Option(False, "--hook", help="Use exit 42 for a confirmed block in a Git hook."),
    execute: bool = typer.Option(False, "--execute", help="Allow fixed checks to run trusted staged project code."),
    adoption: str = typer.Option("", "--adoption", help="One-use reference from a Codex or Claude prompt brief."),
) -> None:
    """Get preventive guidance before work, or run the approved path checks before committing."""
    import subprocess
    import time

    from agntspace.agent_runs.learning_checks import execute as run_profiles
    from agntspace.agent_runs.learning_checks import git, index_snapshot

    endpoint = "/api/agent-runs/ci/learning/check"
    if staged or hook:
        try:
            tree, paths = index_snapshot()
            body = {"repo": repo, "task": task, "paths": paths, "tree": tree}
            if isinstance(adoption, str) and adoption:
                body["adoption"] = adoption
            plan = _runs_call(_post, endpoint, body, timeout=15 if hook else 30)
            profiles = set()
            for item in plan["items"]:
                typer.echo(f"Review [{item['category']}] {item['rule']}", err=True)
                if item["result"] == "pending":
                    profiles.add(item["profile"])
            started = time.monotonic()
            results = run_profiles(profiles, tree) if execute else {}
            body["seconds"] = round(time.monotonic() - started, 3)
            if git("write-tree").decode().strip() != tree:
                raise ValueError("The Git index changed. Run again.")
            try:
                data = _runs_call(_post, endpoint, {**body, "receipt": plan["receipt"], "results": results},
                                  timeout=15 if hook else 30)
            except typer.Exit as exc:
                if hook and plan["items"]:
                    raise typer.Exit(42) from exc
                raise
        except (ValueError, KeyError, OSError, subprocess.SubprocessError) as exc:
            typer.echo(f"Cannot verify staged checks: {exc}", err=True)
            raise typer.Exit(42 if hook else 2) from exc
    else:
        data = _runs_call(_post, endpoint, {"repo": repo, "task": task})
    for item in data["items"]:
        typer.echo(f"{item['result']} [{item['category']}] {item['rule']}")
        if item["result"] == "unavailable":
            typer.echo("Verification incomplete. In a trusted checkout use --staged --execute with test dependencies installed.", err=True)
        if item.get("required"):
            typer.echo(f"  {item['trigger']} requires {item['required']}")
        if item.get("avoid"):
            typer.echo(f"  Previously unsuccessful: {item['avoid']}")
    if data["blocked"]:
        raise typer.Exit(42 if hook else 2)


@runs_app.command("github-app")
def runs_github_app(
    app_id: str = typer.Option("", "--app-id"),
    installation: list[str] = typer.Option([], "--installation", help="Repeat for each installation ID"),
    key_file: Path | None = typer.Option(None, "--key-file", exists=True, dir_okay=False, readable=True),
    disconnect: bool = typer.Option(False, "--disconnect"),
) -> None:
    """Show GitHub App access, connect with a PEM file, refresh or disconnect."""
    path = "/api/agent-runs/ci/github-app"
    if disconnect:
        if app_id or installation or key_file:
            raise typer.BadParameter("Use --disconnect on its own.")
        result = _runs_call(_delete, path)
    elif app_id or installation or key_file:
        if not app_id or not installation:
            raise typer.BadParameter("Supply --app-id and at least one --installation.")
        if key_file and key_file.stat().st_size > 16384:
            raise typer.BadParameter("Choose a GitHub App PEM key under 16 KB.")
        result = _runs_call(_put, path, {
            "app_id": app_id, "installations": installation,
            "private_key": key_file.read_text(encoding="utf-8") if key_file else "",
        }, timeout=120)
    else:
        result = _runs_call(_get, path)
    console.print_json(data=result)


@runs_app.command("ci-controls")
def runs_ci_controls(
    repo: str = typer.Argument(..., help="owner/name"),
    investigate: bool | None = typer.Option(None, "--inspect/--no-inspect"),
    lessons: bool | None = typer.Option(None, "--lessons/--no-lessons"),
    actions: bool | None = typer.Option(None, "--actions/--no-actions"),
) -> None:
    """Show or change log inspection, draft proposals and manual pause/resume."""
    from agntspace.agent_runs.ci_source import valid_repo

    if not valid_repo(repo):
        raise typer.BadParameter("Use owner/name.")
    status = _runs_call(_get, "/api/agent-runs/ci/github-app")
    disabled = status["disabled"]
    updates = {"investigate": investigate, "lessons": lessons, "actions": actions}
    if any(v is not None for v in updates.values()):
        for feature, enabled in updates.items():
            if enabled is None:
                continue
            rows = set(disabled[feature])
            if enabled:
                rows.discard(repo.lower())
            else:
                rows.add(repo.lower())
            disabled[feature] = sorted(rows)
        _runs_call(_put, "/api/agent-runs/ci/settings", {
            "repos": status["chosen"], "wsl_distro": status["wsl_distro"], "disabled": disabled,
        })
    console.print_json(data={feature: repo.lower() not in rows for feature, rows in disabled.items()})


@runs_app.command("ci-sources")
def runs_ci_sources(
    repo: list[str] = typer.Option(..., "--repo", help="owner/name to watch; repeat for several (up to 8)"),
    wsl_distro: str = typer.Option(
        "auto",
        "--wsl-distro",
        help="WSL distribution holding the runner slots: 'auto' finds them, '' for none",
    ),
) -> None:
    """Choose the GitHub repositories (and the runner distribution) Agent runs watches."""
    saved = _runs_call(_put, "/api/agent-runs/ci/settings", {"repos": repo, "wsl_distro": wsl_distro})
    console.print(f"Watching {', '.join(saved.get('repos') or []) or 'nothing'}; runner slots: {saved.get('wsl_distro') or 'none'}", markup=False)
    console.print("[dim]Token: save one on the page (Sources) or rely on `gh auth login` on this PC.[/dim]")


def _runs_ci_control(verb: str, repo: str, run_id: int) -> None:
    done = _runs_call(_post, f"/api/agent-runs/ci/runs/{run_id}/{verb}", {"repo": repo})
    run = done.get("run") or {}
    title = run.get("title") or run.get("name") or f"run {run_id}"
    said = {"pause": "Paused (cancelled on GitHub; resume with `agntspace runs ci-resume`)",
            "resume": "Resumed (GitHub runs again the jobs that did not finish)",
            "dismiss": "Dismissed (it stays cancelled on GitHub)"}[verb]
    console.print(f"{said}: {title} in {repo}", markup=False)


@runs_app.command("ci-pause")
def runs_ci_pause(
    run_id: int = typer.Argument(..., help="The GitHub Actions run id (`agntspace runs ci` lists them)"),
    repo: str = typer.Option(..., "--repo", help="owner/name of the repository"),
) -> None:
    """Pause a queued or running GitHub Actions run: it is cancelled on GitHub and kept in the paused list."""
    _runs_ci_control("pause", repo, run_id)


@runs_app.command("ci-resume")
def runs_ci_resume(
    run_id: int = typer.Argument(..., help="A paused run's id (`agntspace runs ci` lists them)"),
    repo: str = typer.Option(..., "--repo", help="owner/name of the repository"),
) -> None:
    """Resume a paused run: GitHub runs again the jobs that failed or were cancelled."""
    _runs_ci_control("resume", repo, run_id)


@runs_app.command("ci-dismiss")
def runs_ci_dismiss(
    run_id: int = typer.Argument(..., help="A paused run's id"),
    repo: str = typer.Option(..., "--repo", help="owner/name of the repository"),
) -> None:
    """Drop a paused run from the list without running it again."""
    _runs_ci_control("dismiss", repo, run_id)


# Entry point LAST: every @app.command / add_typer above must be registered before
# `python -m agntspace.cli` runs the app (B1's workspace/run and B2's computer
# groups were appended below the old location and never registered under -m).

# ── Machines (2026-11-13): this computer as a machine, and the hub's view ──────
# `agntspace machine …` runs ON the machine (join a hub, run the agent);
# `agntspace machines …` runs on (or against) the HUB that owns the vault.
# tasks/plan-machines.md.

machine_app = typer.Typer(help="This computer as a MACHINE joined to another AgntSpace (the hub): join it with the code it shows, then it runs commands and GitHub runners the hub sends. It never reads the hub's vault.")
app.add_typer(machine_app, name="machine")


def _machine_version() -> str:
    try:
        from importlib.metadata import version

        return version("agntspace")
    except Exception:  # noqa: BLE001
        return ""


@machine_app.command("join")
def machine_join_cli(
    link_or_code: str = typer.Argument(..., help="The join link the hub shows (Agent runs → Machines → Add machine), or the code alone with --node"),
    node: str = typer.Option("", "--node", help="The hub's address when giving a bare code, e.g. https://pc.local:8443"),
    fingerprint: str = typer.Option("", "--fingerprint", help="The hub CA's SHA-256 (or a prefix); a link carries it itself"),
    name: str = typer.Option("", "--name", "-n", help="What the hub calls this machine (default: this computer's name)"),
    no_service: bool = typer.Option(False, "--no-service", help="Do not install the autostart entry; run `agntspace machine run` yourself"),
) -> None:
    """Join a hub as a machine, in one command: the code is checked and used up, the token is stored encrypted, the machine says hello, and the agent is installed to start with this computer."""
    import asyncio

    from agntspace.machines import local
    from agntspace.machines.agent import InsecureHub
    from agntspace.machines.joining import JoinRefused, join_hub

    machine_name = name.strip() or local.default_name()
    try:
        joined = asyncio.run(join_hub(link_or_code, name=machine_name, version=_machine_version(), node=node, fingerprint=fingerprint))
    except InsecureHub as exc:
        # Before the code is used: a machine takes jobs from a hub on another
        # computer over HTTPS only (machines/agent.py check_hub_transport).
        console.print(f"[red]Not joined:[/red] {_console_safe(str(exc))} The code is still unused.", soft_wrap=True)
        raise typer.Exit(1) from None
    except JoinRefused as exc:
        console.print(f"[red]Could not join:[/red] {_console_safe(str(exc))}", soft_wrap=True)
        if exc.detail.get("presented"):
            _print_verbatim(f"  Presented: {exc.detail['presented']}")
        raise typer.Exit(1) from None
    if joined.hello_error:
        console.print(f"[yellow]Joined, but the hello failed: {_console_safe(joined.hello_error)}[/yellow] The agent will retry when it runs.", soft_wrap=True)
    console.print(f"Joined {joined.hub_url} as machine '{joined.machine.get('name') or machine_name}'.", soft_wrap=True)
    if no_service:
        console.print("Start it with: agntspace machine run")
        return
    from agntspace.automation.daemon import install_machine_service

    console.print(install_machine_service(), soft_wrap=True, markup=False)


@machine_app.command("offer")
def machine_offer_cli(
    name: str = typer.Option("", "--name", "-n", help="What nearby hubs see (default: this computer's name)"),
    minutes: int = typer.Option(10, "--minutes", min=1, max=30, help="How long this computer can be found"),
    no_service: bool = typer.Option(False, "--no-service", help="Do not install the autostart entry after joining"),
) -> None:
    """Let an AgntSpace on this network join this computer as a machine, with one click there and Allow here.

    Both computers show the same 6-digit code; allow only when they match. Nothing is shared until you allow.
    """
    import asyncio

    from agntspace.machines import local
    from agntspace.machines.joining import JoinRefused, join_hub
    from agntspace.machines.nearby import MachineOffer, PairingError, format_code

    machine_name = name.strip() or local.default_name()

    async def decide(pending) -> bool:  # noqa: ANN001
        _notify_offer(f"{pending.hub_name} wants to use this computer. Code {format_code(pending.code)}")
        console.print(
            f"\n[bold]{_console_safe(pending.hub_name)}[/bold] ({pending.hub_address}) wants to use this computer to run jobs.\n"
            f"  Code: [bold]{format_code(pending.code)}[/bold]\n"
            "  Allow only if the other computer shows the same code.",
            soft_wrap=True,
        )
        answer = await asyncio.to_thread(typer.confirm, "Allow?", default=False)
        return bool(answer)

    async def join(link: str) -> dict:
        try:
            joined = await join_hub(link, name=machine_name, version=_machine_version())
        except JoinRefused as exc:
            raise PairingError(exc.code, str(exc)) from None
        return {"name": joined.machine.get("name") or machine_name, "machine_id": joined.machine.get("id") or "", "hub": joined.hub_url}

    async def run() -> dict | None:
        async def join_channel(payload: dict, _hub_address: str) -> dict:
            from agntspace.machines.joining import join_hub_channel

            try:
                return await asyncio.to_thread(join_hub_channel, payload, name=machine_name, install=offer.install)
            except JoinRefused as exc:
                raise PairingError(exc.code, str(exc)) from None

        offer = MachineOffer(name=machine_name, decide=decide, join=join, seconds=minutes * 60, join_channel=join_channel)
        try:
            await offer.start()
        except OSError as exc:
            console.print(f"[red]Cannot offer this computer:[/red] {_console_safe(str(exc))}. Is another offer already running?", soft_wrap=True)
            raise typer.Exit(1) from None
        console.print(
            f"'{_console_safe(machine_name)}' can be found for {minutes} minutes. On the other computer open "
            "Agent runs → Machines and click Join under Nearby. Ctrl+C stops.",
            soft_wrap=True,
        )
        result = await offer.serve()
        if result is None and offer.paused:
            console.print("[yellow]Stopped offering after repeated refused requests.[/yellow]")
        return result

    try:
        result = asyncio.run(run())
    except KeyboardInterrupt:
        console.print("Stopped offering.")
        raise typer.Exit(0) from None
    if not result:
        console.print("Not joined.")
        raise typer.Exit(1)
    console.print(f"Joined {result.get('hub')} as machine '{result.get('name')}'.", soft_wrap=True)
    if no_service:
        console.print("Start it with: agntspace machine run")
        return
    from agntspace.automation.daemon import install_machine_service

    console.print(install_machine_service(), soft_wrap=True, markup=False)


def _notify_offer(text: str) -> None:
    """A desktop notification so the request is seen even when the terminal is behind other windows."""
    import subprocess
    import sys as _sys

    try:
        if _sys.platform == "darwin":
            subprocess.run(["osascript", "-e", f"display notification {json.dumps(text)} with title \"AgntSpace\""], timeout=5, check=False)
    except Exception:  # noqa: BLE001
        pass


def _machine_run_headless_output() -> bool:
    """Under pythonw (the Windows autostart) there is no stdout or stderr, so
    any print or log line would raise. Send both, and the log, to
    ``<app home>/logs/machine.log`` (rotated) instead. Returns True when it did."""
    import logging
    import logging.handlers

    if sys.stdout is not None and sys.stderr is not None:
        return False
    from agntspace.infra.config import app_home

    log_dir = app_home() / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    handler = logging.handlers.RotatingFileHandler(log_dir / "machine.log", maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)
    logging.getLogger("httpx").setLevel(logging.WARNING)  # one line per poll would fill the log
    stream = open(log_dir / "machine.console.log", "a", encoding="utf-8", buffering=1)  # noqa: SIM115 — lives as long as the process
    sys.stdout = stream
    sys.stderr = stream
    return True


@machine_app.command("run")
def machine_run_cli(
    home: str = typer.Option("", "--home", help="App home this machine joined from (the autostart entry passes it when it is not ~/.agntspace)"),
) -> None:
    """Run the machine agent in the foreground (the autostart entry runs exactly this)."""
    import asyncio
    import logging

    if home:
        os.environ["AGNTSPACE_HOME"] = home
    headless = _machine_run_headless_output()

    from agntspace.machines import local
    from agntspace.machines.agent import HubRefused, MachineAgent

    state, token = local.load_state(), local.load_token()
    if state is None or not token:
        console.print("[red]This computer has not joined a hub.[/red] Run: agntspace machine join <link from the hub>")
        raise typer.Exit(1)
    if not headless:
        logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if state.transport == "channel":
        from agntspace.machines.channel import run_machine_over_channel

        console.print(f"Waiting for {_console_safe(state.hub_url or 'the hub')} to connect on port {state.channel_port}.", soft_wrap=True)
        runner = run_machine_over_channel(state, token, info=local.machine_info(state.name, _machine_version()),
                                          still_joined=lambda: local.load_state() is not None)
    else:
        agent = MachineAgent(hub_url=state.hub_url, token=token, info=local.machine_info(state.name, _machine_version()), work_dir=local.work_dir(), runners_dir=local.runners_dir(), ca_pem=state.ca_pem,
                             still_joined=lambda: local.load_state() is not None)
        runner = agent.run_forever()
    try:
        asyncio.run(runner)
    except HubRefused as exc:
        console.print(f"[red]The hub refused this machine:[/red] {_console_safe(str(exc))} — it was removed there or its token revoked. Join again with a new code.", soft_wrap=True)
        raise typer.Exit(3) from None
    except KeyboardInterrupt:
        pass


@machine_app.command("status")
def machine_status_cli() -> None:
    """Which hub this computer joined, whether the agent runs, and its runners."""
    from agntspace.automation.daemon import machine_service_status
    from agntspace.machines import local
    from agntspace.machines.runners import RunnerSupervisor

    state = local.load_state()
    if state is None:
        console.print("This computer has not joined a hub (agntspace machine join <link>).")
        return
    svc = machine_service_status()
    console.print(f"Hub: {state.hub_url}   name: {state.name}   joined: {state.joined_at}", soft_wrap=True, markup=False)
    console.print(f"Agent autostart: {'installed' if svc.get('installed') else 'not installed'}, {'running' if svc.get('running') else 'not running'}", markup=False)
    runners = RunnerSupervisor(local.runners_dir()).installed()
    console.print(f"Runners installed here: {', '.join(r['name'] + ' (' + r.get('repo', '') + ')' for r in runners) or 'none'}", soft_wrap=True, markup=False)


@machine_app.command("leave")
def machine_leave_cli(yes: bool = typer.Option(False, "--yes", "-y", help="Do not ask")) -> None:
    """Stop being a machine: remove the autostart entry and forget the hub and the token. Runners installed here stay registered on GitHub until removed there or from the hub first."""
    from agntspace.automation.daemon import uninstall_machine_service
    from agntspace.machines import local
    from agntspace.machines.runners import RunnerSupervisor

    state = local.load_state()
    if state is None:
        console.print("This computer has not joined a hub.")
        return
    runners = RunnerSupervisor(local.runners_dir()).installed()
    if not yes and not typer.confirm(f"Leave {state.hub_url}?" + (f" {len(runners)} runner(s) stay installed: remove them from the hub first to unregister them on GitHub." if runners else "")):
        raise typer.Exit(1)
    console.print(uninstall_machine_service(), markup=False)
    local.clear_token()
    local.clear_state()
    console.print("Left the hub. Remove this machine on the hub too (Agent runs → Machines) to revoke its token there.")


@machine_app.command("install-service")
def machine_install_service_cli() -> None:
    """Start the machine agent with this computer (per-user: launchd, systemd --user or a Task Scheduler logon task)."""
    from agntspace.automation.daemon import install_machine_service

    console.print(install_machine_service(), soft_wrap=True, markup=False)


@machine_app.command("uninstall-service")
def machine_uninstall_service_cli() -> None:
    """Remove the machine agent's autostart entry (the join stays)."""
    from agntspace.automation.daemon import uninstall_machine_service

    console.print(uninstall_machine_service(), markup=False)


machines_app = typer.Typer(help="The machines joined to this AgntSpace (the hub): add one, run a command on it, give it a GitHub runner, switch a repository between your machines and GitHub.")
app.add_typer(machines_app, name="machines")


def _machine_by_ref(ref: str) -> dict:
    data = _get("/api/machines")
    machines = data.get("machines", []) if isinstance(data, dict) else []
    wanted = ref.strip().lower()
    for m in machines:
        if m["id"] == ref or m["name"].lower() == wanted:
            return m
    names = ", ".join(m["name"] for m in machines) or "none"
    console.print(f"[red]No machine named {ref!r}.[/red] Machines: {names}", soft_wrap=True)
    raise typer.Exit(1)


def _gb(value: object) -> str:
    try:
        return f"{int(value) / 1024**3:.1f} GB"  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return "?"


def _gpu_lines(gpus: object) -> list[str]:
    """One line per GPU: use, memory, temperature, power, then the processes
    holding the most GPU memory. A value the machine cannot measure is left
    out, never shown as 0."""
    lines: list[str] = []
    for g in gpus if isinstance(gpus, list) else []:
        if not isinstance(g, dict):
            continue
        parts = []
        if g.get("utilization_percent") is not None:
            parts.append(f"{g['utilization_percent']:.0f}%")
        used, total = g.get("memory_used_mb"), g.get("memory_total_mb")
        if used is not None and total:
            parts.append(f"{used / 1024:.1f} of {total / 1024:.1f} GB")
        elif used is not None:
            parts.append(f"{used / 1024:.1f} GB (shared with the CPU)" if g.get("unified_memory") else f"{used / 1024:.1f} GB")
        if g.get("temperature_c") is not None:
            parts.append(f"{g['temperature_c']:.0f}°C")
        if g.get("power_w") is not None:
            parts.append(f"{g['power_w']:.0f} W")
        procs = ", ".join(
            f"{p.get('name') or 'pid ' + str(p.get('pid'))} {p['memory_mb'] / 1024:.1f} GB"
            for p in g.get("processes") or [] if isinstance(p, dict) and p.get("memory_mb") is not None
        )
        line = f"GPU {g.get('name')}: {' / '.join(parts) or 'no readings'}"
        lines.append(f"{line}  (using it: {procs})" if procs else line)
    return lines


@machines_app.command("list")
def machines_list_cli() -> None:
    """Every joined machine: online, OS, CPU, memory, GPUs, runners."""
    data = _get("/api/machines")
    machines = data.get("machines", []) if isinstance(data, dict) else []
    if not machines:
        console.print("No machines yet. Add one: agntspace machines add")
        return
    console.print(f"{data.get('online', 0)} of {data.get('total', len(machines))} machines online", markup=False)
    for m in machines:
        cpu = f"{m['cpu_percent']:.0f}%" if isinstance(m.get("cpu_percent"), (int, float)) else "?"
        runners = ", ".join(f"{r.get('name')} ({r.get('state')})" for r in m.get("runners", [])) or "no runners"
        console.print(f"  {'●' if m['online'] else '○'} {m['name']:<20} {m['platform']}/{m['arch']:<8} {m.get('form') or '':<7} CPU {cpu:<5} RAM {_gb(m.get('memory_used'))} of {_gb(m.get('memory_total'))}  {runners}", soft_wrap=True, markup=False)
        for line in _gpu_lines(m.get("gpus")):
            console.print(f"      {line}", soft_wrap=True, markup=False)


@machines_app.command("add")
def machines_add_cli(label: str = typer.Option("", "--name", "-n", help="What to call the machine")) -> None:
    """A one-time code another computer joins with. Prints the command to run there."""
    data = _post("/api/machines/join-codes", {"label": label})
    console.print("On the other computer (with AgntSpace installed), run:")
    _print_verbatim(f"  {data['command']}")
    console.print(f"Code {data['code']}, valid until {data['expires_at']}. It works once.", markup=False)
    if data.get("local_only"):
        console.print("[yellow]This AgntSpace listens only on this computer, so no other computer can reach that link yet. To use this computer: agntspace machines add-this. To add another computer, turn on Settings → Security → Node → Listen on the network first.[/yellow]", soft_wrap=True)
    elif not data.get("secure"):
        console.print("[yellow]This AgntSpace serves no HTTPS yet, so only a machine on THIS computer can join (a machine takes jobs over the network over HTTPS only). Set up HTTPS for other devices first: Settings → Security → Remote access.[/yellow]", soft_wrap=True)
    elif data.get("address_guessed"):
        console.print("[yellow]The hub's address was guessed; if the other computer cannot reach it, turn on Settings → Node → Listen on the network here and use this computer's LAN address.[/yellow]", soft_wrap=True)


@machines_app.command("add-this")
def machines_add_this_cli(label: str = typer.Option("", "--name", "-n", help="What to call this computer")) -> None:
    """Make the computer running AgntSpace one of its own machines: no code to copy, starts with this computer."""
    data = _post("/api/this-machine/join-own-hub", {"name": label})
    joined = data.get("joined") or {}
    console.print(f"This computer is now the machine '{joined.get('name', label)}'. Give it runners with: agntspace machines runner-add", markup=False)
    agent = (data.get("last") or {}).get("agent")
    if agent:
        console.print(str(agent), markup=False, soft_wrap=True)


# The command's own flags (`uname -a`, `ls -la`) are its arguments, not this
# CLI's options: unknown options pass through untouched.
@machines_app.command("run", context_settings={"ignore_unknown_options": True, "allow_interspersed_args": False})
def machines_run_cli(
    machine: str = typer.Argument(..., help="The machine's name"),
    command: list[str] = typer.Argument(..., help="The command and its arguments (no shell: quote as one argument per word)"),
    no_wait: bool = typer.Option(False, "--no-wait", help="Queue it and return"),
) -> None:
    """Run one command on a machine and print its output as it arrives."""
    import time

    m = _machine_by_ref(machine)
    job = _post("/api/machines/commands", {"machine_id": m["id"], "argv": command})["job"]
    if not m["online"]:
        console.print(f"[yellow]{m['name']} is offline; the command runs when it comes back.[/yellow]")
    if no_wait:
        console.print(f"Queued job {job['id']}.", markup=False)
        return
    shown = 0
    while True:
        job = _get(f"/api/machines/jobs/{job['id']}")["job"]
        out = job.get("output") or ""
        if len(out) > shown:
            sys.stdout.write(out[shown:])
            sys.stdout.flush()
            shown = len(out)
        if job["status"] in ("succeeded", "failed", "cancelled"):
            break
        time.sleep(1)
    if job["status"] != "succeeded":
        console.print(f"[red]{job['status']}[/red]" + (f" (exit {job['exit_code']})" if job.get("exit_code") is not None else "") + (f": {job['error']}" if job.get("error") else ""), soft_wrap=True)
        raise typer.Exit(1)


@machines_app.command("jobs")
def machines_jobs_cli(machine: str = typer.Argument(..., help="The machine's name")) -> None:
    """The latest jobs sent to a machine."""
    m = _machine_by_ref(machine)
    data = _get(f"/api/machines/{m['id']}/jobs")
    for j in data.get("jobs", []):
        console.print(f"  {j['created_at']}  {j['status']:<10} {j['summary']}", soft_wrap=True, markup=False)
    if data.get("has_more"):
        console.print(f"  (showing {len(data.get('jobs', []))} of {data.get('total')})", markup=False)


@machines_app.command("remove")
def machines_remove_cli(machine: str = typer.Argument(...), yes: bool = typer.Option(False, "--yes", "-y")) -> None:
    """Forget a machine and revoke its token."""
    m = _machine_by_ref(machine)
    if not yes and not typer.confirm(f"Remove {m['name']}? Its token stops working."):
        raise typer.Exit(1)
    data = _delete(f"/api/machines/{m['id']}")
    left = data.get("runners_left") or []
    console.print(f"Removed {m['name']}." + (f" Its runners ({', '.join(left)}) are still registered on GitHub; delete them there." if left else ""), soft_wrap=True, markup=False)


@machines_app.command("runner-add")
def machines_runner_add_cli(
    machine: str = typer.Argument(...),
    repo: str = typer.Argument(..., help="owner/name"),
    label: list[str] = typer.Option([], "--label", "-l", help="An extra label (repeatable)"),
    name: str = typer.Option("", "--name", help="The runner's name (default: <machine>-<repo>)"),
    wsl: bool = typer.Option(False, "--wsl", help="On a Windows machine: a Linux runner inside a WSL distribution"),
    distro: str = typer.Option("", "--distro", help="The WSL distribution (default: the machine's default one)"),
) -> None:
    """Give a machine a GitHub Actions runner for a repository (the hub gets the token from GitHub; the machine installs and keeps it running)."""
    m = _machine_by_ref(machine)
    body = {"machine_id": m["id"], "repo": repo, "labels": label, "name": name, "where": "wsl" if wsl or distro else "native", "distro": distro}
    data = _post("/api/machines/runners", body, timeout=60)
    where = f" in WSL {data['distro']}" if data.get("distro") else ""
    console.print(f"Installing {data['name']} (runner {data['version']}, labels {', '.join(data['labels'])}) on {m['name']}{where} — follow it with: agntspace machines jobs {m['name']}", soft_wrap=True, markup=False)


@machines_app.command("runner-remove")
def machines_runner_remove_cli(machine: str = typer.Argument(...), name: str = typer.Argument(...)) -> None:
    """Unregister and delete a runner on a machine."""
    m = _machine_by_ref(machine)
    _post("/api/machines/runners/remove", {"machine_id": m["id"], "name": name}, timeout=60)
    console.print(f"Removing {name} from {m['name']}.", markup=False)


@machines_app.command("repos")
def machines_repos_cli() -> None:
    """Repositories, the variable each one reads to pick a runner, and where it runs now."""
    data = _get("/api/machines/repos", timeout=60)
    for r in data.get("repos", []):
        variables = ", ".join(f"{v['name']}={v['value'] if v['value'] is not None else '(unset → GitHub)'}" for v in r.get("variables", [])) or "no runner variable in its workflows"
        console.print(f"  {r['repo']}: {variables}; runners: {', '.join(x['name'] for x in r.get('runners', [])) or 'none'}" + (f" [{r['error']}]" if r.get("error") else ""), soft_wrap=True, markup=False)


@machines_app.command("route")
def machines_route_cli(
    repo: str = typer.Argument(..., help="owner/name"),
    use: str = typer.Option(..., "--use", help="machines | github"),
    variable: str = typer.Option("", "--variable", help="The repository variable (default: the one its workflows read)"),
) -> None:
    """Switch a repository's CI between your machines and GitHub's."""
    if use not in ("machines", "github"):
        console.print("[red]--use is machines or github[/red]")
        raise typer.Exit(2)
    var = variable.strip()
    if not var:
        rows = [r for r in _get("/api/machines/repos", timeout=60).get("repos", []) if r["repo"].lower() == repo.lower()]
        names = [v["name"] for v in (rows[0]["variables"] if rows else [])]
        if len(names) != 1:
            console.print(f"[red]Name the variable with --variable[/red] ({'its workflows read: ' + ', '.join(names) if names else 'none found in its workflows'}).", soft_wrap=True)
            raise typer.Exit(2)
        var = names[0]
    data = _put("/api/machines/routing", {"repo": repo, "variable": var, "use": use})
    console.print(f"{repo} now runs on {'your machines' if use == 'machines' else 'GitHub'} ({var}={data.get('value') or 'unset'}).", soft_wrap=True, markup=False)

# ── Video editor (VID1-01, 2026-11-15) ─────────────────────────────────────────
# `agntspace ffmpeg status` and `agntspace video-edit …` call the same routes as
# /videos (Rule 8). The import streams the file; it never sends a server path.

ffmpeg_app = typer.Typer(help="FFmpeg, which every video step needs: where it was found, its version, the hardware encoder, or why it cannot be used.")
app.add_typer(ffmpeg_app, name="ffmpeg")


def _print_failure(body: dict) -> None:
    if body.get("cause"):
        console.print(str(body["cause"]), markup=False, soft_wrap=True)
    for r in body.get("remedies") or []:
        line = f"  - {r.get('label') or ''}"
        if r.get("detail"):
            line += f": {r['detail']}"
        console.print(line, markup=False, soft_wrap=True)


@ffmpeg_app.command("status")
def ffmpeg_status_cmd(recheck: bool = typer.Option(False, "--recheck", help="Look again instead of using the cached answer")) -> None:
    """Is FFmpeg usable for video editing on the machine the server runs on?"""
    body = _post("/api/video/ffmpeg/recheck", timeout=60) if recheck else _get("/api/video/ffmpeg", timeout=60)
    if body.get("ok"):
        console.print(f"FFmpeg {body.get('version')} ({body.get('found_in')}): {body.get('ffmpeg')}", markup=False, soft_wrap=True)
        console.print(f"Hardware encoder: {body.get('hardware_encoder') or 'none'}", markup=False)
        return
    console.print(f"FFmpeg is not usable: {body.get('reason')}", markup=False)
    _print_failure(body)
    raise typer.Exit(1)


video_edit_app = typer.Typer(help="Edit your own recordings: create a project, import the screen and camera files (or one combined file), prepare them and read the word-level transcript.")
app.add_typer(video_edit_app, name="video-edit")


def _vid_print_project(p: dict) -> None:
    dur = p.get("duration")
    dur_s = f"{dur:.1f} s" if isinstance(dur, (int, float)) else "-"
    job = p.get("job") or {}
    job_s = f"{job.get('status')} {job.get('phase') or ''} {int(float(job.get('progress') or 0) * 100)}%" if job else "no job"
    console.print(f"{p['id']}  {p.get('status'):<16} {dur_s:>9}  words={p.get('word_count') or 0:<6} {job_s}  {p.get('title')}",
                  markup=False, soft_wrap=True)


@video_edit_app.command("new")
def video_edit_new(
    layout: str = typer.Option("two_files", "--layout", help="two_files (screen + camera) or one_file"),
    title: str = typer.Option("", "--title"),
    project: str = typer.Option("personal", "--project", help="The AgntSpace project it belongs to"),
) -> None:
    """Create a video edit project."""
    p = _post("/api/video/projects", {"title": title, "project": project, "layout": layout})
    console.print(f"Created {p['id']} ({p['layout']}); import: {', '.join(p.get('roles') or [])}", markup=False)


@video_edit_app.command("list")
def video_edit_list(limit: int = typer.Option(50, "--limit"), offset: int = typer.Option(0, "--offset")) -> None:
    """List video edit projects, newest first."""
    page = _get("/api/video/projects", {"limit": limit, "offset": offset})
    for p in page.get("items", []):
        _vid_print_project(p)
    shown = len(page.get("items", []))
    console.print(f"{page.get('total', shown)} project(s)" + (f" (showing {shown} from {offset + 1})" if page.get("has_more") or offset else ""), markup=False)


@video_edit_app.command("show")
def video_edit_show(project_id: str) -> None:
    """One project: sources, probe, latest job, transcript."""
    d = _get(f"/api/video/projects/{project_id}")
    console.print(f"{d['id']}  {d['title']}  [{d['layout']}]  {d['status']}", markup=False)
    for s in d.get("sources") or []:
        pr = s.get("probe") or {}
        extra = f"{pr.get('duration') or 0:.1f} s {pr.get('width')}x{pr.get('height')}" + (" variable frame rate, conformed" if pr.get("vfr") else "") if pr else "not probed yet"
        console.print(f"  {s['role']:<9} {s['original_name']}  {s['size_bytes']} bytes  {extra}", markup=False, soft_wrap=True)
    if d.get("missing_roles"):
        console.print(f"  missing: {', '.join(d['missing_roles'])}", markup=False)
    if d.get("layout") == "two_files" and d.get("sync_source"):
        console.print(f"  sync offset: {d.get('sync_offset_ms')} ms ({d.get('sync_source')})", markup=False)
    if d.get("camera_box"):
        console.print(f"  camera box: {d['camera_box']} ({d.get('camera_box_source')})", markup=False)
    job = d.get("job")
    if job:
        console.print(f"  job {job['id']}: {job['status']} {job.get('phase') or ''} {int(float(job.get('progress') or 0) * 100)}%", markup=False)
        if job.get("status") == "failed":
            _print_failure(job)
    t = d.get("transcript")
    if t:
        console.print(f"  transcript: {t['word_count']} words, {t['language']}, {t['backend']} {t['model']}", markup=False)


@video_edit_app.command("rename")
def video_edit_rename(project_id: str, title: str) -> None:
    """Rename a video edit project."""
    p = _patch(f"/api/video/projects/{project_id}", {"title": title})
    console.print(f"Renamed to {p['title']}", markup=False)


@video_edit_app.command("delete")
def video_edit_delete(project_id: str, yes: bool = typer.Option(False, "--yes", help="Do not ask")) -> None:
    """Delete a project; its recordings go to the vault trash (restorable)."""
    if not yes and not typer.confirm(f"Delete {project_id}? Its recordings move to the vault trash."):
        raise typer.Exit(1)
    r = _delete(f"/api/video/projects/{project_id}", timeout=60)
    console.print(f"Deleted; {r.get('trashed', 0)} recording(s) moved to the trash.", markup=False)


@video_edit_app.command("import")
def video_edit_import(
    project_id: str,
    file: Path = typer.Argument(..., exists=True, dir_okay=False, readable=True),
    role: str = typer.Option("", "--role", help="screen, camera or combined (default: the one still missing)"),
    replace: bool = typer.Option(False, "--replace", help="Swap an existing recording (the old one goes to the trash)"),
) -> None:
    """Stream a recording into the project, with a progress line."""
    import httpx

    d = _get(f"/api/video/projects/{project_id}")
    role = role or ((d.get("missing_roles") or [None])[0] or "")
    if not role:
        console.print("Every role already has a recording; pass --role and --replace to swap one.", markup=False)
        raise typer.Exit(2)
    total = file.stat().st_size
    sent = {"n": 0, "last": -1}

    def chunks():  # noqa: ANN202
        with open(file, "rb") as fh:
            while True:
                block = fh.read(1024 * 1024)
                if not block:
                    break
                sent["n"] += len(block)
                pct = int(sent["n"] * 100 / total) if total else 100
                if pct != sent["last"]:
                    sent["last"] = pct
                    print(f"\rUploading {file.name}: {pct}%", end="", flush=True)
                yield block

    resp = httpx.put(
        f"{_get_base_url()}/api/video/projects/{project_id}/sources/{role}",
        params={"filename": file.name, "replace": "true" if replace else "false"},
        content=chunks(), timeout=None, verify=_http_verify(),
        headers={**_auth_headers(), "Content-Type": "application/octet-stream", "Content-Length": str(total)},
    )
    print()
    if resp.status_code >= 400:
        body = resp.json().get("detail") if resp.headers.get("content-type", "").startswith("application/json") else resp.text
        if isinstance(body, dict):
            console.print(f"Refused ({body.get('reason')}): {body.get('detail')}", markup=False, soft_wrap=True)
            _print_failure(body)
        else:
            console.print(f"Refused: {body}", markup=False, soft_wrap=True)
        raise typer.Exit(1)
    out = resp.json()
    console.print(f"Imported {role}: {out['source']['original_name']} ({out['source']['size_bytes']} bytes)", markup=False)
    if out.get("job"):
        console.print(f"Preparing started: job {out['job']['id']} (follow with: agntspace video-edit status {project_id})", markup=False)
    elif out.get("ingest_note"):
        _print_failure(out["ingest_note"])
        console.print(f"Start it when ready: agntspace video-edit ingest {project_id}", markup=False)
    elif out.get("missing_roles"):
        console.print(f"Still needed: {', '.join(out['missing_roles'])}", markup=False)


@video_edit_app.command("ingest")
def video_edit_ingest(project_id: str) -> None:
    """Start (or continue) preparing the recording."""
    r = _post(f"/api/video/projects/{project_id}/ingest")
    console.print(f"Preparing started: job {r['job']['id']}", markup=False)


@video_edit_app.command("status")
def video_edit_status(project_id: str, job_id: str = typer.Argument("", help="Default: the latest job")) -> None:
    """The preparing job: phase, progress, or why it failed."""
    if not job_id:
        job = (_get(f"/api/video/projects/{project_id}").get("job")) or {}
        if not job:
            console.print("No preparing job yet.", markup=False)
            return
    else:
        job = _get(f"/api/video/projects/{project_id}/jobs/{job_id}")
    console.print(f"{job['id']}: {job['status']} {job.get('phase') or ''} {int(float(job.get('progress') or 0) * 100)}%", markup=False)
    if job.get("status") == "failed":
        _print_failure(job)


@video_edit_app.command("cancel")
def video_edit_cancel(project_id: str, job_id: str = typer.Argument("", help="Default: the latest job")) -> None:
    """Stop preparing; FFmpeg and transcription stop within seconds."""
    if not job_id:
        job_id = ((_get(f"/api/video/projects/{project_id}").get("job")) or {}).get("id") or ""
    if not job_id:
        console.print("Nothing to stop.", markup=False)
        return
    r = _post(f"/api/video/projects/{project_id}/jobs/{job_id}/cancel")
    console.print(f"{job_id}: {(r.get('job') or {}).get('status')}" + (" (stopping)" if (r.get("job") or {}).get("status") == "running" else ""), markup=False)


@video_edit_app.command("transcript")
def video_edit_transcript(
    project_id: str,
    start_ms: int = typer.Option(None, "--from-ms"),
    end_ms: int = typer.Option(None, "--to-ms"),
    limit: int = typer.Option(500, "--limit"),
    offset: int = typer.Option(0, "--offset"),
) -> None:
    """Words with their timing (milliseconds)."""
    params = {"limit": limit, "offset": offset}
    if start_ms is not None:
        params["start_ms"] = start_ms
    if end_ms is not None:
        params["end_ms"] = end_ms
    page = _get(f"/api/video/projects/{project_id}/transcript", params)
    for w in page.get("items", []):
        console.print(f"{w['start_ms']:>9} {w['end_ms']:>9}  {w['text']}", markup=False)
    shown = len(page.get("items", []))
    console.print(f"{page.get('total', shown)} word(s)" + (f" (showing {shown} from {offset + 1})" if page.get("has_more") or offset else ""), markup=False)


@video_edit_app.command("camera-box")
def video_edit_camera_box(project_id: str, x: float, y: float, w: float, h: float) -> None:
    """Place the camera box (0..1 ratios of the frame). One file: mark where
    the presenter is in the picture. Two files: move the camera over the
    screen, as a new revision of the edit that undo can take back."""
    project = _vid_call("GET", f"/api/video/projects/{project_id}")
    box = {"x": x, "y": y, "w": w, "h": h}
    if project.get("layout") == "two_files":
        e = _vid_call("POST", f"/api/video/projects/{project_id}/edit/ops", {
            "base_revision": _vid_head(project_id), "ops": [{"op": "set_camera_box", "box": box}]})
        console.print(f"Camera box: {(e.get('document') or {}).get('camera_box')} (revision {e.get('head_revision')})",
                      markup=False)
        return
    p = _put(f"/api/video/projects/{project_id}/camera-box", box)
    console.print(f"Camera box: {p.get('camera_box')}", markup=False)


@video_edit_app.command("sync")
def video_edit_sync(project_id: str, offset_ms: int) -> None:
    """Set the camera-minus-screen offset of a two-file recording."""
    p = _put(f"/api/video/projects/{project_id}/sync-offset", {"offset_ms": offset_ms})
    console.print(f"Sync offset: {p.get('sync_offset_ms')} ms", markup=False)


# ── Video editor: the cut (VID1-02) ───────────────────────────────────────────
# Every write sends the head it was based on; a 409 means the edit changed
# meanwhile (the agent's draft, or the page) and nothing was applied.


def _vid_call(method: str, path: str, body: dict | None = None, *, timeout: int = 60) -> dict:
    import httpx

    resp = httpx.request(method, f"{_get_base_url()}{path}", json=body, timeout=timeout, verify=_http_verify(),
                         headers=_auth_headers())
    if resp.status_code >= 400:
        detail = resp.json().get("detail") if resp.headers.get("content-type", "").startswith("application/json") else resp.text
        if isinstance(detail, dict):
            console.print(f"Refused ({detail.get('reason')}): {detail.get('detail')}", markup=False, soft_wrap=True)
            _print_failure(detail)
        else:
            console.print(f"Refused: {detail}", markup=False, soft_wrap=True)
        raise typer.Exit(1)
    return resp.json()


def _vid_ms(ms: object) -> str:
    if not isinstance(ms, (int, float)):
        return "-"
    s = int(ms) // 1000
    return f"{s // 60}:{s % 60:02d}.{int(ms) % 1000 // 100}"


def _vid_print_edit(e: dict) -> None:
    counts = ", ".join(f"{k} {v}" for k, v in sorted((e.get("counts") or {}).items())) or "no cuts"
    console.print(f"Revision {e.get('head_revision') or '-'}: {_vid_ms(e.get('original_ms'))} -> "
                  f"{_vid_ms(e.get('edited_ms'))} ({counts})", markup=False, soft_wrap=True)
    for c in e.get("cuts") or []:
        mark = "cut     " if c["status"] == "applied" else "restored"
        reasons = "+".join(c.get("reasons") or [c["reason"]])
        words = c.get("words") or "(silence)"
        console.print(f"  {c['id']}  {mark}  {reasons:<18} {_vid_ms(c.get('start_ms'))}  words {c['after_word'] + 1}-"
                      f"{c['before_word'] - 1}: {words[:80]}", markup=False, soft_wrap=True)
        if c.get("detail"):
            console.print(f"      {c['detail']}", markup=False, soft_wrap=True)


def _vid_head(project_id: str) -> int | None:
    return _vid_call("GET", f"/api/video/projects/{project_id}/edit").get("head_revision")


@video_edit_app.command("cuts")
def video_edit_cuts(project_id: str) -> None:
    """The edit: original and edited length, and every cut with its reason."""
    _vid_print_edit(_vid_call("GET", f"/api/video/projects/{project_id}/edit"))


@video_edit_app.command("history")
def video_edit_history(project_id: str, limit: int = typer.Option(20, "--limit"),
                       offset: int = typer.Option(0, "--offset")) -> None:
    """The edit's revisions, newest first."""
    page = _vid_call("GET", f"/api/video/projects/{project_id}/edit/revisions?limit={limit}&offset={offset}")
    for r in page.get("items", []):
        console.print(f"{r['revision']:>4}  {r['author']:<6} {r['created_at']}  {r['summary']}", markup=False, soft_wrap=True)
    shown = len(page.get("items", []))
    console.print(f"{page.get('total', shown)} revision(s)" + (f" (showing {shown})" if page.get("has_more") else ""), markup=False)


@video_edit_app.command("cut")
def video_edit_cut(
    project_id: str,
    after_word: int = typer.Option(..., "--after", help="The last kept word before the cut (-1 = from the start)"),
    before_word: int = typer.Option(..., "--before", help="The first kept word after the cut (word count = to the end)"),
) -> None:
    """Cut the words between two kept words (as your own cut)."""
    e = _vid_call("POST", f"/api/video/projects/{project_id}/edit/ops", {
        "base_revision": _vid_head(project_id),
        "ops": [{"op": "cut", "after_word": after_word, "before_word": before_word, "reason": "user"}]})
    _vid_print_edit(e)


@video_edit_app.command("restore")
def video_edit_restore(project_id: str, cut_id: str) -> None:
    """Bring a cut's words back."""
    _vid_print_edit(_vid_call("POST", f"/api/video/projects/{project_id}/edit/ops", {
        "base_revision": _vid_head(project_id), "ops": [{"op": "restore", "cut_id": cut_id}]}))


@video_edit_app.command("adjust-cut")
def video_edit_adjust_cut(
    project_id: str,
    cut_id: str,
    after_word: int = typer.Option(None, "--after", help="New last kept word before the cut"),
    before_word: int = typer.Option(None, "--before", help="New first kept word after the cut"),
) -> None:
    """Move one or both edges of a cut (words given back or cut further)."""
    op: dict = {"op": "adjust_cut", "cut_id": cut_id}
    if after_word is not None:
        op["after_word"] = after_word
    if before_word is not None:
        op["before_word"] = before_word
    if len(op) == 2:
        console.print("Give --after, --before or both.", markup=False)
        raise typer.Exit(1)
    _vid_print_edit(_vid_call("POST", f"/api/video/projects/{project_id}/edit/ops", {
        "base_revision": _vid_head(project_id), "ops": [op]}))


@video_edit_app.command("move-passage")
def video_edit_move_passage(
    project_id: str,
    start_word: int = typer.Option(..., "--start", help="The passage's first word"),
    end_word: int = typer.Option(..., "--end", help="The passage's last word"),
    before_word: int = typer.Option(None, "--before", help="Play it just before this word (default: at the end)"),
) -> None:
    """Move words so they play at another place in the video."""
    edit = _vid_call("GET", f"/api/video/projects/{project_id}/edit")
    place = int(edit.get("word_count") or 0) if before_word is None else before_word
    e = _vid_call("POST", f"/api/video/projects/{project_id}/edit/ops", {
        "base_revision": edit.get("head_revision"),
        "ops": [{"op": "move_passage", "start_word": start_word, "end_word": end_word, "before_word": place}]})
    _vid_print_edit(e)
    _vid_print_passages(e)


@video_edit_app.command("reset-order")
def video_edit_reset_order(project_id: str) -> None:
    """Play every word in the recording's own order again."""
    e = _vid_call("POST", f"/api/video/projects/{project_id}/edit/ops", {
        "base_revision": _vid_head(project_id), "ops": [{"op": "reset_order"}]})
    _vid_print_edit(e)


@video_edit_app.command("passages")
def video_edit_passages(project_id: str) -> None:
    """The order the words play in, when passages were moved."""
    _vid_print_passages(_vid_call("GET", f"/api/video/projects/{project_id}/edit"))


def _vid_print_passages(e: dict) -> None:
    rows = e.get("passages") or []
    if not rows:
        console.print("The words play in the recording's order.", markup=False)
        return
    for r in rows:
        mark = "jump " if r.get("jump") else "     "
        console.print(f"  {r['index'] + 1:>3}. {mark} words {r['start_word']}-{r['end_word']}: {r.get('words', '')[:70]}",
                      markup=False, soft_wrap=True)


@video_edit_app.command("recut")
def video_edit_recut(project_id: str, cut_id: str) -> None:
    """Cut a restored cut again."""
    _vid_print_edit(_vid_call("POST", f"/api/video/projects/{project_id}/edit/ops", {
        "base_revision": _vid_head(project_id), "ops": [{"op": "recut", "cut_id": cut_id}]}))


@video_edit_app.command("undo")
def video_edit_undo(project_id: str) -> None:
    """Step the edit back one revision."""
    _vid_print_edit(_vid_call("POST", f"/api/video/projects/{project_id}/edit/undo",
                              {"base_revision": _vid_head(project_id)}))


@video_edit_app.command("redo")
def video_edit_redo(project_id: str) -> None:
    """Step forward again after an undo."""
    _vid_print_edit(_vid_call("POST", f"/api/video/projects/{project_id}/edit/redo",
                              {"base_revision": _vid_head(project_id)}))


@video_edit_app.command("revision")
def video_edit_revision(project_id: str, revision: int) -> None:
    """One revision of the edit's history with its cuts."""
    r = _vid_call("GET", f"/api/video/projects/{project_id}/edit/revisions/{revision}")
    console.print(f"Revision {r['revision']} by {r['author']} at {r['created_at']}: {r['summary']}"
                  + ("  (current)" if r.get("is_head") else ""), markup=False, soft_wrap=True)
    _vid_print_edit({**r, "head_revision": r["revision"]})


@video_edit_app.command("restore-version")
def video_edit_restore_version(project_id: str, revision: int) -> None:
    """Make an earlier version of the edit the current one (a new revision you can undo)."""
    _vid_print_edit(_vid_call("POST", f"/api/video/projects/{project_id}/edit/restore-revision",
                              {"base_revision": _vid_head(project_id), "revision": revision}))


@video_edit_app.command("draft")
def video_edit_draft(project_id: str) -> None:
    """Draft the first cut again (dead air, then the agent); your own cuts and restores stay."""
    job = _vid_call("POST", f"/api/video/projects/{project_id}/cut-draft").get("job") or {}
    console.print(f"Drafting started: job {job.get('id')} (follow with: agntspace video-edit cuts {project_id})", markup=False)


@video_edit_app.command("render")
def video_edit_render(project_id: str,
                      revision: int = typer.Option(None, "--revision", help="An edit revision (default: the current one)"),
                      aspect: str = typer.Option("16:9", "--aspect", help="16:9 (as recorded) or 9:16 (vertical)"),
                      package: bool = typer.Option(False, "--package", help="Also export an OTIO/FCPXML timeline package")) -> None:
    """Render the edited video (MP4 with captions) into the project's output/videos."""
    body: dict = {"aspect": aspect, "package": package}
    if revision is not None:
        body["revision"] = revision
    out = _vid_call("POST", f"/api/video/renders/{project_id}", body)
    console.print(f"Render {out['render']['id']} of revision {out['render']['revision']} started "
                  f"(follow with: agntspace video-edit renders {project_id})", markup=False)


@video_edit_app.command("download-package")
def video_edit_download_package(project_id: str, render_id: str,
                                out: Path = typer.Argument(..., help="Where to save the zip")) -> None:
    """Save a render's timeline package (OTIO, FCPXML, overlays, chapters) as a zip."""
    import httpx

    resp = httpx.get(f"{_get_base_url()}/api/video/renders/{project_id}/{render_id}/package.zip", timeout=300,
                     verify=_http_verify(), headers=_auth_headers())
    if resp.status_code >= 400:
        console.print(f"Refused: {resp.text[:300]}", markup=False, soft_wrap=True)
        raise typer.Exit(1)
    out.write_bytes(resp.content)
    console.print(f"Saved the timeline package to {out}", markup=False)


@video_edit_app.command("renders")
def video_edit_renders(project_id: str, limit: int = typer.Option(20, "--limit"),
                       offset: int = typer.Option(0, "--offset")) -> None:
    """The renders with their status and verification."""
    page = _vid_call("GET", f"/api/video/renders/{project_id}?limit={limit}&offset={offset}")
    for r in page.get("items", []):
        job = r.get("job") or {}
        line = f"{r['id']}  rev {r['revision']:<3} {r['status']:<10} {_vid_ms(r.get('duration_ms'))}"
        if r["status"] == "rendering":
            line += f"  {job.get('phase') or 'queued'} {round(float(job.get('progress') or 0) * 100)}%"
        console.print(line + f"  {r.get('logical_path') or ''}", markup=False, soft_wrap=True)
        for check in (r.get("verification") or {}).get("checks") or []:
            if not check.get("ok"):
                console.print(f"      failed {check['check']}: {check.get('detail')}", markup=False, soft_wrap=True)
                _print_failure(check)
        if r["status"] == "failed" and not (r.get("verification") or {}).get("checks") and job.get("error_reason"):
            console.print(f"      {job.get('error_reason')}: {job.get('error_detail') or ''}", markup=False, soft_wrap=True)
            _print_failure(job)
    shown = len(page.get("items", []))
    console.print(f"{page.get('total', shown)} render(s)" + (f" (showing {shown})" if page.get("has_more") else ""), markup=False)


def _vid_save(path: str, dest: str) -> None:
    import httpx

    with httpx.stream("GET", f"{_get_base_url()}{path}", timeout=600, verify=_http_verify(), headers=_auth_headers()) as resp:
        if resp.status_code >= 400:
            resp.read()
            console.print(f"Refused ({resp.status_code}): {resp.text[:300]}", markup=False, soft_wrap=True)
            raise typer.Exit(1)
        size = 0
        with open(dest, "wb") as fh:
            for chunk in resp.iter_bytes():
                fh.write(chunk)
                size += len(chunk)
    console.print(f"Saved {dest} ({size} bytes)", markup=False)


@video_edit_app.command("download")
def video_edit_download(project_id: str, render_id: str,
                        out: str = typer.Option(None, "--out", help="Where to save it (default: the render's name here)")) -> None:
    """Save a render's MP4."""
    _vid_save(f"/api/video/renders/{project_id}/{render_id}/file", out or f"{render_id}.mp4")


@video_edit_app.command("captions")
def video_edit_captions(project_id: str, render_id: str,
                        fmt: str = typer.Option("srt", "--format", help="srt or vtt"),
                        out: str = typer.Option(None, "--out")) -> None:
    """Save a render's captions (SRT or WebVTT)."""
    _vid_save(f"/api/video/renders/{project_id}/{render_id}/captions.{fmt}", out or f"{render_id}.{fmt}")


@video_edit_app.command("delete-render")
def video_edit_delete_render(project_id: str, render_id: str) -> None:
    """Move a render (and its captions) to the vault trash."""
    out = _vid_call("DELETE", f"/api/video/renders/{project_id}/{render_id}")
    console.print(f"Moved to the trash: {', '.join(out.get('trashed') or []) or 'no files'}", markup=False)

# ── visuals (VID1-03): overlays, templates, the visuals draft, the brand kit ──
# Same routes as the Visuals tab and the Look panel.

video_overlay_app = typer.Typer(help="Add, change, remove or restore one visual (overlay) on a recording.")
video_edit_app.add_typer(video_overlay_app, name="overlay")


# ── Video editor: directing with pinned comments (VID1-04) ─────────────────────
video_review_app = typer.Typer(help="Pin comments on a video edit and send them to the editor, who answers each one.")
video_edit_app.add_typer(video_review_app, name="review")


def _vid_print_review(page: dict) -> None:
    for c in page.get("items") or []:
        spot = "" if c.get("x") is None else f" at {round(c['x'] * 100)}%,{round(c['y'] * 100)}%"
        console.print(f"{c['id']}  {_vid_ms(c.get('time_ms'))}{spot}  [{c['status']}] about {c['target_kind']}"
                      f" {c.get('target_label') or ''}: {c['body'][:80]}", markup=False, soft_wrap=True)
        if c.get("result"):
            console.print(f"      result: {c['result']}", markup=False, soft_wrap=True)
        alts = ", ".join(f"{a['kind']}:{a['id'] or '-'}" for a in c.get("alternatives") or [])
        if alts and c["status"] == "open":
            console.print(f"      could also be about: {alts}", markup=False, soft_wrap=True)
    shown = len(page.get("items") or [])
    console.print(f"{page.get('total', shown)} comment(s)" + (f" (showing {shown})" if page.get("has_more") else ""),
                  markup=False)
    req = page.get("request")
    if req:
        job = req.get("job") or {}
        console.print(f"Last request {req['id']}: {req['status']} (job {job.get('status', '-')})"
                      + (f", revision {req['result_revision']}" if req.get("result_revision") else ""), markup=False)


@video_edit_app.command("voice")
def video_edit_voice(project_id: str, level: str = typer.Argument("", help="off, light, strong (empty: show the current one)")) -> None:
    """Show or set the voice cleanup level (noise and echo reduction)."""
    edit = _vid_call("GET", f"/api/video/projects/{project_id}/edit")
    current = ((edit.get("document") or {}).get("audio") or {}).get("cleanup") or "off"
    levels = (edit.get("hand_edits") or {}).get("voice_levels") or ["off"]
    if not level:
        console.print(f"Voice cleanup: {current} (levels: {', '.join(levels)})", markup=False)
        return
    e = _vid_call("POST", f"/api/video/projects/{project_id}/edit/ops", {
        "base_revision": edit.get("head_revision"), "ops": [{"op": "set_audio", "cleanup": level}]})
    console.print(f"Voice cleanup: {((e.get('document') or {}).get('audio') or {}).get('cleanup')} "
                  f"(revision {e.get('head_revision')})", markup=False)


@video_edit_app.command("voice-preview")
def video_edit_voice_preview(
    project_id: str,
    out: Path = typer.Argument(..., help="Where to save the clip (.m4a)"),
    level: str = typer.Option("light", "--level"),
    at_ms: int = typer.Option(0, "--at-ms", help="Where the clip starts, in the recording's milliseconds"),
    original: bool = typer.Option(False, "--original", help="The speech as recorded, to compare"),
) -> None:
    """Save a short clip of the speech with a cleanup level, or as recorded."""
    import httpx

    variant = "original" if original else "cleaned"
    resp = httpx.get(f"{_get_base_url()}/api/video/projects/{project_id}/voice-preview",
                     params={"level": level, "at_ms": at_ms, "variant": variant}, timeout=120,
                     verify=_http_verify(), headers=_auth_headers())
    if resp.status_code >= 400:
        detail = resp.json().get("detail") if resp.headers.get("content-type", "").startswith("application/json") else resp.text
        console.print(f"Refused: {detail}", markup=False, soft_wrap=True)
        raise typer.Exit(1)
    out.write_bytes(resp.content)
    console.print(f"Saved {variant} clip to {out}", markup=False)


video_asset_app = typer.Typer(help="Images a video shows, with where they came from and their terms.")
video_edit_app.add_typer(video_asset_app, name="assets")


@video_asset_app.command("list")
def video_asset_list(project_id: str) -> None:
    """The project's images, their origin and terms; unknown terms are flagged."""
    page = _vid_call("GET", f"/api/video/projects/{project_id}/assets")
    for a in page.get("items") or []:
        flag = "" if a.get("terms_known") else "  [terms unknown]"
        console.print(f"{a['id']}  {a['kind']:<10} {a['name']}  terms: {a['terms']}{flag}", markup=False, soft_wrap=True)
        console.print(f"      from: {a['origin']}", markup=False, soft_wrap=True)
    shown = len(page.get("items") or [])
    console.print(f"{page.get('total', shown)} image(s)" + (f" (showing {shown})" if page.get("has_more") else "")
                  + f", {page.get('unknown_terms', 0)} with unknown terms", markup=False)


@video_asset_app.command("candidates")
def video_asset_candidates(project_id: str, query: str = typer.Argument("", help="Words the path must contain")) -> None:
    """Images in your knowledge bases you can add."""
    page = _vid_call("GET", f"/api/video/projects/{project_id}/assets/candidates?q={query}")
    for c in page.get("items") or []:
        console.print(c["logical_path"], markup=False, soft_wrap=True)
    shown = len(page.get("items") or [])
    console.print(f"{page.get('total', shown)} image(s)" + (f" (showing {shown})" if page.get("has_more") else ""),
                  markup=False)


@video_asset_app.command("add")
def video_asset_add(
    project_id: str,
    source: str = typer.Argument(..., help="A file to upload, or a knowledge/... path to reference"),
    kind: str = typer.Option("image", "--kind", help="image, icon, logo, screenshot, chart, music"),
    terms: str = typer.Option("unknown", "--terms", help="The terms you may use it under, e.g. 'own work' or 'CC BY 4.0'"),
    origin: str = typer.Option("", "--origin", help="Where an uploaded file came from"),
    attribution: str = typer.Option("", "--attribution"),
) -> None:
    """Add an image: upload a file, or reference one in a knowledge base."""
    import httpx

    if source.startswith("knowledge/"):
        a = _vid_call("POST", f"/api/video/projects/{project_id}/assets/from-vault",
                      {"logical_path": source, "kind": kind, "terms": terms, "attribution": attribution})
    else:
        path = Path(source)
        resp = httpx.post(f"{_get_base_url()}/api/video/projects/{project_id}/assets",
                          params={"filename": path.name, "kind": kind, "origin": origin or "local file",
                                  "terms": terms, "attribution": attribution},
                          content=path.read_bytes(), timeout=120, verify=_http_verify(), headers=_auth_headers())
        if resp.status_code >= 400:
            detail = resp.json().get("detail") if resp.headers.get("content-type", "").startswith("application/json") else resp.text
            console.print(f"Refused: {detail}", markup=False, soft_wrap=True)
            raise typer.Exit(1)
        a = resp.json()
    console.print(f"Added {a['id']} ({a['name']}), terms: {a['terms']}", markup=False)


@video_asset_app.command("terms")
def video_asset_terms(project_id: str, asset_id: str, terms: str,
                      attribution: str = typer.Option(None, "--attribution")) -> None:
    """Set the terms an image may be used under ('unknown' flags it)."""
    a = _vid_call("PATCH", f"/api/video/projects/{project_id}/assets/{asset_id}",
                  {"terms": terms, "attribution": attribution})
    console.print(f"{a['id']}: terms {a['terms']}", markup=False)


@video_asset_app.command("remove")
def video_asset_remove(project_id: str, asset_id: str) -> None:
    """Forget an image; an uploaded file goes to the vault trash."""
    _vid_call("DELETE", f"/api/video/projects/{project_id}/assets/{asset_id}")
    console.print(f"Removed {asset_id}", markup=False)


@video_review_app.command("teach")
def video_review_teach(project_id: str, comment_id: str,
                       note: str = typer.Option(None, "--note", help="The lesson in your words (default: the comment)")) -> None:
    """Teach a comment's lesson to the skill that produced what it is about."""
    out = _vid_call("POST", f"/api/video/projects/{project_id}/review/comments/{comment_id}/teach", {"note": note})
    console.print(f"Taught to {out['skill']} as note {out['note_id']}; it changes the skill once you approve a "
                  f"revision (agntspace skill-notes {out['skill']} --apply).", markup=False, soft_wrap=True)


video_approved_app = typer.Typer(help="Visuals and effects you kept through a verified render, shown to later drafts.")
video_edit_app.add_typer(video_approved_app, name="approved")


@video_approved_app.command("list")
def video_approved_list(project: str = typer.Option(None, "--project", help="Only this video project")) -> None:
    """Saved examples, newest first."""
    q = f"?project={project}" if project else ""
    page = _vid_call("GET", f"/api/video/approved-work{q}")
    for a in page.get("items") or []:
        mark = "  [adopted wild card]" if a.get("reference_path") else ""
        console.print(f"{a['id']}  {a['kind']:<7} {a['name']:<14} {a['accepted']:<5} {a['words'][:60]}{mark}",
                      markup=False, soft_wrap=True)
    shown = len(page.get("items") or [])
    console.print(f"{page.get('total', shown)} example(s)" + (f" (showing {shown})" if page.get("has_more") else ""),
                  markup=False)


@video_approved_app.command("remove")
def video_approved_remove(approved_id: str) -> None:
    """Forget a saved example; later drafts no longer see it."""
    _vid_call("DELETE", f"/api/video/approved-work/{approved_id}")
    console.print(f"Forgot {approved_id}", markup=False)


video_style_app = typer.Typer(help="Video style rules you made the default (approved from /proposals).")
video_edit_app.add_typer(video_style_app, name="style")


@video_style_app.command("list")
def video_style_list() -> None:
    """The active style rules."""
    page = _vid_call("GET", "/api/video/style-rules")
    for r in page.get("items") or []:
        console.print(f"{r['id']}  {r.get('text', '')}", markup=False, soft_wrap=True)
    console.print(f"{page.get('total', 0)} rule(s)", markup=False)


@video_style_app.command("remove")
def video_style_remove(rule_id: str) -> None:
    """Remove a style rule; drafts stop following it."""
    _vid_call("DELETE", f"/api/video/style-rules/{rule_id}")
    console.print(f"Removed {rule_id}", markup=False)


_VID_Q = (("first_draft_acceptance", "First-draft acceptance", True), ("repeated_corrections", "Repeated corrections", False),
          ("gate_catch_rate", "Gate catch rate", True), ("unrequested_changes", "Unrequested changes", False))


def _vid_q(value: object, pct: bool) -> str:
    if value is None:
        return "-"
    return f"{round(float(value) * 100)}%" if pct else str(value)


@video_edit_app.command("progress")
def video_edit_progress(project_id: str = typer.Argument("", help="A project id; empty for every project in order")) -> None:
    """How the editor is doing: the four numbers, for one video or over time."""
    if project_id:
        n = _vid_call("GET", f"/api/video/projects/{project_id}/progress")
        for key, label, pct in _VID_Q:
            item = n.get(key) or {}
            console.print(f"{label:<24} {_vid_q(item.get('value'), pct):>6}  {item.get('why_none') or item.get('how') or ''}",
                          markup=False, soft_wrap=True)
        return
    page = _vid_call("GET", "/api/video/progress")
    for r in page.get("items") or []:
        cells = "  ".join(f"{_vid_q(r.get(k), pct):>6}" for k, _l, pct in _VID_Q)
        console.print(f"{r['title'][:30]:<30} {cells}", markup=False)
    shown = len(page.get("items") or [])
    console.print(f"{page.get('total', shown)} video(s)" + (f" (showing {shown})" if page.get("has_more") else "")
                  + "  columns: acceptance, repeated, gate catch, unrequested", markup=False)


video_golden_app = typer.Typer(help="The golden set: videos compared blind with their baseline after a skill changes.")
video_edit_app.add_typer(video_golden_app, name="golden")


@video_golden_app.command("list")
def video_golden_list() -> None:
    g = _vid_call("GET", "/api/video/golden")
    for b in g.get("items") or []:
        console.print(f"{b['id']}  {b.get('title') or b['project']}  baseline {b['baseline_render']}", markup=False)
    for s in g.get("by_skill_revision") or []:
        console.print(f"skills {s['skills']}: new better {s['new']}, baseline better {s['old']}, same {s['same']}",
                      markup=False)
    console.print(f"{len(g.get('items') or [])} brief(s); current skills {g.get('current_skills')}", markup=False)


@video_golden_app.command("add")
def video_golden_add(project_id: str, note: str = typer.Option("", "--note")) -> None:
    """Add a video to the golden set; its latest verified render is the baseline."""
    out = _vid_call("POST", "/api/video/golden", {"project": project_id, "note": note})
    console.print(f"Added {out['id']} (baseline {out['baseline_render']})", markup=False)


@video_golden_app.command("remove")
def video_golden_remove(brief_id: str) -> None:
    _vid_call("DELETE", f"/api/video/golden/{brief_id}")
    console.print(f"Removed {brief_id}", markup=False)


@video_golden_app.command("compare")
def video_golden_compare(brief_id: str) -> None:
    """Start a blind comparison; open both files, then decide with `golden decide`."""
    out = _vid_call("POST", f"/api/video/golden/{brief_id}/compare")
    console.print(f"Comparison {out['id']}", markup=False)
    console.print(f"  A: {_get_base_url()}{out['left']}", markup=False)
    console.print(f"  B: {_get_base_url()}{out['right']}", markup=False)


@video_golden_app.command("decide")
def video_golden_decide(comparison_id: str, choice: str = typer.Argument(..., help="a, b or same")) -> None:
    side = {"a": "left", "b": "right", "same": "same"}.get(choice.lower(), choice)
    out = _vid_call("POST", f"/api/video/golden/comparisons/{comparison_id}/decide", {"choice": side})
    console.print(f"You picked {out['picked']} (the new render was {'A' if out['new_side'] == 'left' else 'B'}).",
                  markup=False)


@video_edit_app.command("style-study")
def video_edit_style_study(project_id: str, status: bool = typer.Option(False, "--status", help="Only show the last study")) -> None:
    """Study the style of a video you like; the notes come to /proposals for review."""
    if status:
        job = _vid_call("GET", f"/api/video/projects/{project_id}/style-study").get("job")
        console.print(f"Last study: {job['status'] if job else 'none'}"
                      + (f" ({job.get('error_reason')})" if job and job.get("error_reason") else ""), markup=False)
        return
    job = _vid_call("POST", f"/api/video/projects/{project_id}/style-study")["job"]
    console.print(f"Study {job['id']} is {job['status']}; review the notes with: agntspace proposals list", markup=False)


video_script_app = typer.Typer(help="The script of a video: drafted from your notes, edited by you, aligned to the recording.")
video_edit_app.add_typer(video_script_app, name="script")


@video_script_app.command("show")
def video_script_show(project_id: str) -> None:
    """The latest script, which beats were said, and the chapters it gives."""
    v = _vid_call("GET", f"/api/video/projects/{project_id}/script")
    s = v.get("script")
    if not s:
        console.print("No script yet; draft one with: agntspace video-edit script draft", markup=False)
        return
    console.print(f"{s['title']} (version {s['version']} of {v.get('versions')}, by {s['author']})", markup=False)
    aligned = v.get("aligned") or []
    for i, b in enumerate(s["beats"]):
        said = ""
        if aligned:
            said = f" [said at {_vid_ms(aligned[i].get('start_ms'))}]" if aligned[i]["said"] else " [not said]"
        console.print(f"{i + 1}. ({b['section']}) {b['narration']}{said}", markup=False, soft_wrap=True)
        if b.get("visual"):
            console.print(f"     visual: {b['visual']}", markup=False, soft_wrap=True)
    for c in (v.get("metadata") or {}).get("chapters") or []:
        console.print(f"chapter {_vid_ms(c['at_ms'])} {c['title']}", markup=False)


@video_script_app.command("draft")
def video_script_draft(
    project_id: str,
    note: list[str] = typer.Option([], "--note", help="A vault path to a note (repeatable)"),
    brief: str = typer.Option("", "--brief", help="What the video is about"),
    seconds: int = typer.Option(120, "--seconds"),
) -> None:
    """Ask the agent for a script from your notes."""
    job = _vid_call("POST", f"/api/video/projects/{project_id}/script-draft",
                    {"sources": list(note), "brief": brief, "target_seconds": seconds})["job"]
    console.print(f"Draft {job['id']} is {job['status']}; read it with: agntspace video-edit script show {project_id}",
                  markup=False)


@video_script_app.command("save")
def video_script_save(project_id: str, file: Path = typer.Argument(..., help="A JSON file with title, description, outline, beats")) -> None:
    """Save your version of the script from a JSON file."""
    import json as _json

    data = _json.loads(file.read_text(encoding="utf-8"))
    out = _vid_call("PUT", f"/api/video/projects/{project_id}/script", data)
    console.print(f"Saved version {out['version']}", markup=False)


@video_edit_app.command("narrate")
def video_edit_narrate(project_id: str) -> None:
    """Make a video without a camera: the script is narrated over a background and prepared like a recording."""
    job = _vid_call("POST", f"/api/video/projects/{project_id}/narrate")["job"]
    console.print(f"Narration {job['id']} is {job['status']}; then ask for visuals as for any recording.", markup=False)


@video_edit_app.command("music")
def video_edit_music(project_id: str, asset: str = typer.Argument("", help="A music asset id; 'none' removes the music; empty shows it"),
                     gain: float = typer.Option(-18.0, "--gain", help="Level in dB")) -> None:
    """Show, set or remove the music under the voice (add a file with `video-edit assets add FILE --kind music`)."""
    edit = _vid_call("GET", f"/api/video/projects/{project_id}/edit")
    audio = (edit.get("document") or {}).get("audio") or {}
    if not asset:
        m = audio.get("music")
        console.print(f"Music: {m['asset']} at {m['gain_db']} dB" if m else "No music", markup=False)
        for s in audio.get("sfx") or []:
            console.print(f"  effect {s['id']}: {s['sound']} at word {s['word']}", markup=False)
        return
    op = {"op": "set_music", "asset": None if asset.lower() == "none" else asset, "gain_db": gain}
    e = _vid_call("POST", f"/api/video/projects/{project_id}/edit/ops", {"base_revision": edit.get("head_revision"), "ops": [op]})
    console.print(f"Music set (revision {e.get('head_revision')})", markup=False)


@video_edit_app.command("sfx")
def video_edit_sfx(project_id: str, sound: str = typer.Argument(..., help="A sound effect name, or the id of one to remove"),
                   word: int = typer.Option(None, "--word", help="The word it plays on (add)"),
                   remove: bool = typer.Option(False, "--remove", help="Remove the effect with this id")) -> None:
    """Add a sound effect on a word, or remove one."""
    edit = _vid_call("GET", f"/api/video/projects/{project_id}/edit")
    if remove:
        op = {"op": "remove_sfx", "sfx_id": sound}
    else:
        if word is None:
            names = ", ".join((edit.get("hand_edits") or {}).get("sound_effects") or [])
            console.print(f"Give --word. Effects: {names}", markup=False)
            raise typer.Exit(1)
        op = {"op": "add_sfx", "sound": sound, "word": word}
    e = _vid_call("POST", f"/api/video/projects/{project_id}/edit/ops", {"base_revision": edit.get("head_revision"), "ops": [op]})
    console.print(f"Done (revision {e.get('head_revision')})", markup=False)


@video_edit_app.command("generate")
def video_edit_generate(
    project_id: str,
    prompt: str = typer.Argument("", help="What to generate; empty lists the providers"),
    provider: str = typer.Option("", "--provider"),
    yes: bool = typer.Option(False, "--yes", help="Confirm the cost without asking"),
) -> None:
    """Generate an image for a video with a provider you set up (asks first, shows the estimated cost)."""
    items = _vid_call("GET", "/api/video/generation/providers").get("items") or []
    if not prompt:
        for p in items:
            state = "ready" if p["available"] else ("add a key in Settings" if p["why"] == "no_key" else "not supported")
            console.print(f"{p['id']}  {p['kind']}  {p['model']}  ~${p['cost_per_item_usd']}  ({state})", markup=False)
        return
    usable = [p for p in items if p["available"] and (not provider or p["id"] == provider)]
    if not usable:
        console.print("No provider is set up; add a key in Settings (see: agntspace video-edit generate PROJECT).", markup=False)
        raise typer.Exit(1)
    p = usable[0]
    if not yes and not typer.confirm(f"Send the description to {p['title']} ({p['model']}), about ${p['cost_per_item_usd']}?"):
        raise typer.Exit(0)
    import httpx

    resp = httpx.post(f"{_get_base_url()}/api/video/projects/{project_id}/generate",
                      json={"provider": p["id"], "prompt": prompt, "kind": "image"}, timeout=180, verify=_http_verify(),
                      headers={**_auth_headers(), "X-Contract-Confirmed": "true"})
    if resp.status_code >= 400:
        console.print(f"Refused: {resp.text[:400]}", markup=False, soft_wrap=True)
        raise typer.Exit(1)
    a = resp.json()
    console.print(f"Added {a['id']} ({a['name']}), labelled as generated", markup=False)


@video_review_app.command("list")
def video_review_list(project_id: str) -> None:
    """The comments on the edit, their targets, results and the last request."""
    _vid_print_review(_vid_call("GET", f"/api/video/projects/{project_id}/review"))


@video_review_app.command("add")
def video_review_add(
    project_id: str,
    text: str,
    at_ms: int = typer.Option(..., "--at-ms", help="The moment, in the recording's milliseconds"),
    x: float = typer.Option(None, "--x", help="Spot across the picture, 0..1"),
    y: float = typer.Option(None, "--y", help="Spot down the picture, 0..1"),
) -> None:
    """Pin a comment at a moment (and optionally a spot)."""
    c = _vid_call("POST", f"/api/video/projects/{project_id}/review/comments",
                  {"time_ms": at_ms, "x": x, "y": y, "body": text})
    console.print(f"{c['id']}: about {c['target_kind']} {c.get('target_label') or ''}", markup=False)


@video_review_app.command("target")
def video_review_target(project_id: str, comment_id: str, kind: str,
                        target_id: str = typer.Argument("", help="The item id; empty for captions or footage")) -> None:
    """Say what a comment is really about (one of the candidates `list` shows)."""
    c = _vid_call("PATCH", f"/api/video/projects/{project_id}/review/comments/{comment_id}",
                  {"target_kind": kind, "target_id": target_id or None})
    console.print(f"{c['id']}: about {c['target_kind']} {c.get('target_id') or ''}", markup=False)


@video_review_app.command("delete")
def video_review_delete(project_id: str, comment_id: str) -> None:
    """Delete a comment that has not been sent."""
    _vid_call("DELETE", f"/api/video/projects/{project_id}/review/comments/{comment_id}")
    console.print(f"Deleted {comment_id}.", markup=False)


@video_review_app.command("send")
def video_review_send(project_id: str) -> None:
    """Send the open comments to the editor as one request."""
    out = _vid_call("POST", f"/api/video/projects/{project_id}/review/send")
    left = f"; {out['left_open']} left open (over the per-request limit)" if out.get("left_open") else ""
    console.print(f"Sent {out['sent']} comment(s) to the editor{left}. Follow it with: "
                  f"agntspace video-edit review list {project_id}", markup=False)
video_brand_app = typer.Typer(help="Read or change the brand kit every visual uses (colours, fonts, motion, tone).")
video_edit_app.add_typer(video_brand_app, name="brand")


def _vid_print_overlays(e: dict) -> None:
    rows = e.get("overlays") or []
    counts = ", ".join(f"{k} {v}" for k, v in sorted((e.get("overlay_counts") or {}).items())) or "no visuals"
    console.print(f"Revision {e.get('head_revision') or '-'}: {counts}", markup=False, soft_wrap=True)
    for o in rows:
        text = " / ".join(str(v) if not isinstance(v, list) else ", ".join(map(str, v))
                          for v in (o.get("params") or {}).values() if not isinstance(v, dict))
        wild = " wild card" if o.get("wild_card") else ""
        console.print(f"  {o['id']}  {o['state']:<11} {o['template']:<12} {_vid_ms(o.get('start_ms'))}-"
                      f"{_vid_ms(o.get('end_ms'))}  words {o['start_word']}-{o['end_word']} ({o.get('words') or ''})"
                      f"  by {o['author']}{wild}", markup=False, soft_wrap=True)
        if text:
            console.print(f"      {text[:120]}", markup=False, soft_wrap=True)
        if o.get("why"):
            console.print(f"      why: {o['why']}", markup=False, soft_wrap=True)
        for problem in o.get("lint") or []:
            console.print(f"      not drawn: {problem.get('detail')}", markup=False, soft_wrap=True)


def _vid_params(template: str, pairs: list[str]) -> dict:
    """``name=value`` pairs typed as the template says: a repeated name is a
    list, a number param a number, a region ``x,y,w,h`` (fractions of the frame)."""
    templates = {t["id"]: t for t in _vid_call("GET", "/api/video/templates").get("items", [])}
    if template not in templates:
        console.print(f"No template {template!r}. Known: {', '.join(sorted(templates))}", markup=False)
        raise typer.Exit(1)
    types = {name: (rule or {}).get("type", "text") for name, rule in (templates[template].get("params") or {}).items()}
    out: dict = {}
    for pair in pairs:
        if "=" not in pair:
            console.print(f"Expected name=value, got {pair!r}", markup=False)
            raise typer.Exit(1)
        name, value = pair.split("=", 1)
        kind = types.get(name, "text")
        if kind == "list":
            out.setdefault(name, []).append(value)
        elif kind == "number":
            try:
                out[name] = float(value) if "." in value else int(value)
            except ValueError:
                console.print(f"{name} must be a number", markup=False)
                raise typer.Exit(1) from None
        elif kind == "region":
            parts = value.split(",")
            if len(parts) != 4:
                console.print(f"{name} must be x,y,w,h as fractions of the frame", markup=False)
                raise typer.Exit(1)
            out[name] = dict(zip(("x", "y", "w", "h"), (float(p) for p in parts), strict=True))
        else:
            out[name] = value
    return out


@video_edit_app.command("overlays")
def video_edit_overlays(project_id: str) -> None:
    """The visuals on a recording, in time order, with their words and state."""
    _vid_print_overlays(_vid_call("GET", f"/api/video/projects/{project_id}/edit"))


@video_edit_app.command("templates")
def video_edit_templates() -> None:
    """The visual templates you can use, with their parameters."""
    page = _vid_call("GET", "/api/video/templates")
    for t in page.get("items", []):
        params = ", ".join(f"{name} ({(rule or {}).get('type', 'text')})" for name, rule in (t.get("params") or {}).items())
        console.print(f"{t['id']:<12} {t.get('kind', ''):<10} {t.get('title', '')}  [{t.get('origin', '')}]",
                      markup=False, soft_wrap=True)
        console.print(f"    params: {params}", markup=False, soft_wrap=True)
        if t.get("use_when"):
            console.print(f"    use when: {t['use_when']}", markup=False, soft_wrap=True)
    console.print(f"{page.get('total', 0)} template(s)", markup=False)


@video_edit_app.command("suggest-visuals")
def video_edit_suggest_visuals(project_id: str) -> None:
    """Ask the agent to suggest visuals; your own visuals and removals stay."""
    job = _vid_call("POST", f"/api/video/projects/{project_id}/visuals-draft").get("job") or {}
    console.print(f"Suggesting visuals: job {job.get('id')} (follow with: agntspace video-edit overlays {project_id})",
                  markup=False)


@video_overlay_app.command("add")
def video_overlay_add(
    project_id: str,
    template: str = typer.Option(..., "--template", help="A template id (see: agntspace video-edit templates)"),
    start_word: int = typer.Option(..., "--start", help="The first word the visual belongs to"),
    end_word: int = typer.Option(..., "--end", help="The last word the visual belongs to"),
    param: list[str] = typer.Option([], "--param", help="name=value; repeat a list param once per item"),
    lead_ms: int = typer.Option(0, "--lead-ms", help="Appear this long before the first word"),
    hold_ms: int = typer.Option(0, "--hold-ms", help="Stay this long after the last word"),
) -> None:
    """Add a visual on a range of words."""
    op = {"op": "add_overlay", "template": template, "params": _vid_params(template, param),
          "start_word": start_word, "end_word": end_word, "lead_ms": lead_ms, "hold_ms": hold_ms}
    _vid_print_overlays(_vid_call("POST", f"/api/video/projects/{project_id}/edit/ops",
                                  {"base_revision": _vid_head(project_id), "ops": [op]}))


@video_overlay_app.command("set")
def video_overlay_set(
    project_id: str,
    overlay_id: str,
    template: str = typer.Option(None, "--template", help="Change the template"),
    start_word: int = typer.Option(None, "--start", help="Move: the first word"),
    end_word: int = typer.Option(None, "--end", help="Move: the last word"),
    param: list[str] = typer.Option([], "--param", help="name=value; replaces all params when given"),
    lead_ms: int = typer.Option(None, "--lead-ms"),
    hold_ms: int = typer.Option(None, "--hold-ms"),
    x: float = typer.Option(None, "--x", help="Move sideways, as a share of the picture (-0.45..0.45)"),
    y: float = typer.Option(None, "--y", help="Move up or down, as a share of the picture (-0.45..0.45)"),
    scale: float = typer.Option(None, "--scale", help="Size as a multiple of the template's (e.g. 0.8)"),
    reset_position: bool = typer.Option(False, "--reset-position", help="Back to the template's own place and size"),
) -> None:
    """Change a visual's template, text, words, timing, place or size."""
    edit = _vid_call("GET", f"/api/video/projects/{project_id}/edit")
    current = next((o for o in edit.get("overlays") or [] if o["id"] == overlay_id), None)
    if current is None:
        console.print(f"No visual {overlay_id!r} in this edit (see: agntspace video-edit overlays {project_id})", markup=False)
        raise typer.Exit(1)
    op: dict = {"op": "update_overlay", "overlay_id": overlay_id}
    if template:
        op["template"] = template
    if param:
        op["params"] = _vid_params(template or current["template"], param)
    for key, value in (("start_word", start_word), ("end_word", end_word), ("lead_ms", lead_ms), ("hold_ms", hold_ms)):
        if value is not None:
            op[key] = value
    if reset_position:
        op["transform"] = None
    elif x is not None or y is not None or scale is not None:
        have = current.get("transform") or {"x": 0.0, "y": 0.0, "scale": 1.0}
        op["transform"] = {"x": have["x"] if x is None else x, "y": have["y"] if y is None else y,
                           "scale": have["scale"] if scale is None else scale}
    _vid_print_overlays(_vid_call("POST", f"/api/video/projects/{project_id}/edit/ops",
                                  {"base_revision": edit.get("head_revision"), "ops": [op]}))


@video_overlay_app.command("remove")
def video_overlay_remove(project_id: str, overlay_id: str) -> None:
    """Remove a visual (it is kept in the edit and can be restored)."""
    _vid_print_overlays(_vid_call("POST", f"/api/video/projects/{project_id}/edit/ops", {
        "base_revision": _vid_head(project_id), "ops": [{"op": "remove_overlay", "overlay_id": overlay_id}]}))


@video_overlay_app.command("restore")
def video_overlay_restore(project_id: str, overlay_id: str) -> None:
    """Bring a removed visual back."""
    _vid_print_overlays(_vid_call("POST", f"/api/video/projects/{project_id}/edit/ops", {
        "base_revision": _vid_head(project_id), "ops": [{"op": "restore_overlay", "overlay_id": overlay_id}]}))


def _vid_print_brand(view: dict) -> None:
    kit = view.get("kit") or {}
    for section in ("colors", "fonts", "motion", "safe_area", "captions"):
        values = kit.get(section) or {}
        console.print(f"{section}:", markup=False)
        for key, value in values.items():
            console.print(f"  {key}: {value}", markup=False, soft_wrap=True)
    console.print(f"tone: {kit.get('tone') or ''}", markup=False, soft_wrap=True)


@video_brand_app.command("show")
def video_brand_show() -> None:
    """The brand kit: colours, fonts, motion, safe area and tone."""
    _vid_print_brand(_vid_call("GET", "/api/video/brand-kit"))


@video_brand_app.command("set")
def video_brand_set(
    accent: str = typer.Option(None, "--accent", help="Accent colour, like #f97316"),
    text: str = typer.Option(None, "--text-color", help="Text colour"),
    panel: str = typer.Option(None, "--panel", help="Panel colour, like rgba(17, 24, 39, 0.92)"),
    display_font: str = typer.Option(None, "--display-font", help="Font stack for titles"),
    body_font: str = typer.Option(None, "--body-font", help="Font stack for body text"),
    enter_ms: int = typer.Option(None, "--enter-ms", help="How long a visual takes to appear"),
    exit_ms: int = typer.Option(None, "--exit-ms", help="How long a visual takes to leave"),
    tone: str = typer.Option(None, "--tone", help="How the visuals should feel, in your words"),
) -> None:
    """Change parts of the brand kit; the rest stays."""
    changes: dict = {}
    colors = {k: v for k, v in (("accent", accent), ("text", text), ("panel", panel)) if v is not None}
    fonts = {k: v for k, v in (("display", display_font), ("body", body_font)) if v is not None}
    motion = {k: v for k, v in (("enter_ms", enter_ms), ("exit_ms", exit_ms)) if v is not None}
    for key, value in (("colors", colors), ("fonts", fonts), ("motion", motion)):
        if value:
            changes[key] = value
    if tone is not None:
        changes["tone"] = tone
    if not changes:
        console.print("Nothing to change: pass at least one option (see --help).", markup=False)
        raise typer.Exit(1)
    _vid_print_brand(_vid_call("PUT", "/api/video/brand-kit", changes))

# ── effects, layouts and the privacy review (VID1-16) ────────────────────────
# Same routes as the Visuals tab and the Renders tab's privacy card.

video_effect_app = typer.Typer(help="Add, change, remove or restore one footage effect (zoom, magnify, spotlight, blur).")
video_edit_app.add_typer(video_effect_app, name="effect")
video_layout_app = typer.Typer(help="Show a passage as the camera full frame, or back to screen and camera.")
video_edit_app.add_typer(video_layout_app, name="layout")
video_privacy_app = typer.Typer(help="Read the screen for private text before export, and decide per finding.")
video_edit_app.add_typer(video_privacy_app, name="privacy")


def _vid_region(value: str) -> dict:
    parts = value.split(",")
    if len(parts) != 4:
        console.print("The region is x,y,w,h as fractions of the screen picture, like 0.1,0.1,0.4,0.3", markup=False)
        raise typer.Exit(1)
    try:
        return dict(zip(("x", "y", "w", "h"), (float(p) for p in parts), strict=True))
    except ValueError:
        console.print("The region's four values must be numbers.", markup=False)
        raise typer.Exit(1) from None


def _vid_effect_params(pairs: list[str]) -> dict:
    out: dict = {}
    for pair in pairs:
        if "=" not in pair:
            console.print(f"Expected name=value, got {pair!r}", markup=False)
            raise typer.Exit(1)
        name, value = pair.split("=", 1)
        try:
            out[name] = float(value) if "." in value else int(value)
        except ValueError:
            out[name] = value
    return out


def _vid_print_effects(e: dict) -> None:
    counts = ", ".join(f"{k} {v}" for k, v in sorted((e.get("effect_counts") or {}).items())) or "no effects"
    console.print(f"Revision {e.get('head_revision') or '-'}: {counts}", markup=False, soft_wrap=True)
    for x in e.get("effects") or []:
        r = x.get("region") or {}
        console.print(f"  {x['id']}  {x['state']:<16} {x['type']:<9} {_vid_ms(x.get('start_ms'))}-{_vid_ms(x.get('end_ms'))}"
                      f"  words {x['start_word']}-{x['end_word']} ({x.get('words') or ''})  region "
                      f"{r.get('x', 0):.2f},{r.get('y', 0):.2f},{r.get('w', 0):.2f},{r.get('h', 0):.2f}  by {x['author']}",
                      markup=False, soft_wrap=True)
        if x.get("why"):
            console.print(f"      why: {x['why']}", markup=False, soft_wrap=True)
    for lay in e.get("layouts") or []:
        console.print(f"  {lay['id']}  {lay['state']:<16} camera full  {_vid_ms(lay.get('start_ms'))}-{_vid_ms(lay.get('end_ms'))}"
                      f"  words {lay['start_word']}-{lay['end_word']} ({lay.get('words') or ''})  by {lay['author']}",
                      markup=False, soft_wrap=True)


@video_edit_app.command("effects")
def video_edit_effects(project_id: str) -> None:
    """The footage effects and camera-full passages, with their words and state."""
    _vid_print_effects(_vid_call("GET", f"/api/video/projects/{project_id}/edit"))


def _vid_ops(project_id: str, ops: list[dict]) -> dict:
    return _vid_call("POST", f"/api/video/projects/{project_id}/edit/ops",
                     {"base_revision": _vid_head(project_id), "ops": ops})


@video_effect_app.command("types")
def video_effect_types() -> None:
    """The footage effects you can use, with their settings and limits."""
    page = _vid_call("GET", "/api/video/effects")
    for item in page.get("items", []):
        params = ", ".join(f"{name} ({rule.get('min', '')}-{rule.get('max', '')})" if rule.get("type") == "number"
                           else f"{name} ({'/'.join(map(str, rule.get('options') or []))})"
                           for name, rule in (item.get("params") or {}).items())
        console.print(f"{item['type']:<10} {params}", markup=False, soft_wrap=True)


@video_effect_app.command("add")
def video_effect_add(
    project_id: str,
    kind: str = typer.Option(..., "--type", help="zoom, magnify, spotlight or blur"),
    region: str = typer.Option(..., "--region", help="x,y,w,h as fractions of the screen picture"),
    start_word: int = typer.Option(..., "--start", help="The first word the effect belongs to"),
    end_word: int = typer.Option(..., "--end", help="The last word the effect belongs to"),
    param: list[str] = typer.Option([], "--param", help="name=value, e.g. scale=2 or strength=30"),
) -> None:
    """Add a footage effect on a region of the screen for a range of words."""
    _vid_print_effects(_vid_ops(project_id, [{"op": "add_effect", "type": kind, "region": _vid_region(region),
                                              "params": _vid_effect_params(param), "start_word": start_word,
                                              "end_word": end_word}]))


@video_effect_app.command("set")
def video_effect_set(
    project_id: str,
    effect_id: str,
    kind: str = typer.Option(None, "--type"),
    region: str = typer.Option(None, "--region"),
    start_word: int = typer.Option(None, "--start"),
    end_word: int = typer.Option(None, "--end"),
    param: list[str] = typer.Option([], "--param", help="name=value; replaces the settings when given"),
) -> None:
    """Change an effect's type, region, settings or words."""
    op: dict = {"op": "update_effect", "effect_id": effect_id}
    if kind:
        op["type"] = kind
    if region:
        op["region"] = _vid_region(region)
    if param:
        op["params"] = _vid_effect_params(param)
    for key, value in (("start_word", start_word), ("end_word", end_word)):
        if value is not None:
            op[key] = value
    _vid_print_effects(_vid_ops(project_id, [op]))


@video_effect_app.command("remove")
def video_effect_remove(project_id: str, effect_id: str) -> None:
    """Remove an effect (kept in the edit; it can be restored)."""
    _vid_print_effects(_vid_ops(project_id, [{"op": "remove_effect", "effect_id": effect_id}]))


@video_effect_app.command("restore")
def video_effect_restore(project_id: str, effect_id: str) -> None:
    """Bring a removed effect back."""
    _vid_print_effects(_vid_ops(project_id, [{"op": "restore_effect", "effect_id": effect_id}]))


@video_layout_app.command("camera")
def video_layout_camera(project_id: str, start_word: int = typer.Option(..., "--start"),
                        end_word: int = typer.Option(..., "--end")) -> None:
    """Show these words as the camera full frame."""
    _vid_print_effects(_vid_ops(project_id, [{"op": "set_layout", "mode": "camera_full", "start_word": start_word,
                                              "end_word": end_word}]))


@video_layout_app.command("screen")
def video_layout_screen(project_id: str, layout_id: str) -> None:
    """End a camera-full passage: back to screen and camera."""
    _vid_print_effects(_vid_ops(project_id, [{"op": "remove_layout", "layout_id": layout_id}]))


def _vid_print_privacy(view: dict) -> None:
    counts = view.get("counts") or {}
    console.print(f"Privacy review: {view.get('state')} ({counts.get('open', 0)} open, {counts.get('blurred', 0)} blurred, "
                  f"{counts.get('kept', 0)} kept)", markup=False)
    job = view.get("job") or {}
    if view.get("state") == "failed" and job.get("cause"):
        console.print(f"  {job['cause']}", markup=False, soft_wrap=True)
        _print_failure(job)
    for f in view.get("findings") or []:
        console.print(f"  {f['id']}  {f['state']:<8} {f['kind']:<10} {_vid_ms(f.get('start_ms'))}-{_vid_ms(f.get('end_ms'))}"
                      f"  {f.get('masked')}", markup=False, soft_wrap=True)


@video_privacy_app.command("run")
def video_privacy_run(project_id: str) -> None:
    """Read the text on the screen in the kept parts and list what may be private."""
    job = _vid_call("POST", f"/api/video/projects/{project_id}/privacy-review").get("job") or {}
    console.print(f"Privacy review started: job {job.get('id')} (follow with: agntspace video-edit privacy show {project_id})",
                  markup=False)


@video_privacy_app.command("show")
def video_privacy_show(project_id: str) -> None:
    """The review's state and every finding, the text masked."""
    _vid_print_privacy(_vid_call("GET", f"/api/video/projects/{project_id}/privacy-review"))


@video_privacy_app.command("blur")
def video_privacy_blur(project_id: str, finding_id: str) -> None:
    """Blur a finding: a blur effect over it for its words."""
    out = _vid_call("POST", f"/api/video/projects/{project_id}/privacy-review/findings/{finding_id}/decide", {"action": "blur"})
    console.print(f"Blurred (effect {out.get('effect_id')}).", markup=False)
    _vid_print_privacy(out.get("review") or {})


@video_privacy_app.command("keep")
def video_privacy_keep(project_id: str, finding_id: str) -> None:
    """Keep a finding: this text may be shown; it is not asked again in this project."""
    out = _vid_call("POST", f"/api/video/projects/{project_id}/privacy-review/findings/{finding_id}/decide", {"action": "keep"})
    _vid_print_privacy(out.get("review") or {})


video_quality_app = typer.Typer(help="The quality gate: check a draft before you watch it, read what was measured, dismiss a finding.")
video_edit_app.add_typer(video_quality_app, name="quality")


def _vid_print_quality(view: dict) -> None:
    counts = view.get("counts") or {}
    run = view.get("run") or {}
    console.print(f"Quality gate: {view.get('state')} ({counts.get('fail', 0)} to fix, {counts.get('warn', 0)} to look at, "
                  f"{counts.get('dismissed', 0)} dismissed)"
                  + (f", checked revision {run.get('revision')}" if run else ""), markup=False)
    job = view.get("job") or {}
    if view.get("state") == "failed" and job.get("cause"):
        console.print(f"  {job['cause']}", markup=False, soft_wrap=True)
        _print_failure(job)
    for f in view.get("findings") or []:
        mark = "dismissed" if f.get("dismissed") else f.get("severity")
        console.print(f"  {f['id']}  {mark:<9} {f['rule']:<16} {_vid_ms(f.get('at_ms'))}  {f.get('item_id') or '-':<12} "
                      f"{f.get('detail')}", markup=False, soft_wrap=True)
    statement = run.get("statement") or {}
    for key, label in (("measured", "Measured"), ("looked_at", "Only looked at"), ("not_checked", "Not checked")):
        rows = statement.get(key) or []
        if rows:
            names = ", ".join(r["rule"] + (f" ({r['why']})" if r.get("why") else "") for r in rows)
            console.print(f"  {label}: {names}", markup=False, soft_wrap=True)


@video_quality_app.command("run")
def video_quality_run(project_id: str) -> None:
    """Check the current draft (keyframes, contrast on the footage, facts with an origin)."""
    job = _vid_call("POST", f"/api/video/projects/{project_id}/quality").get("job") or {}
    console.print(f"Quality check started: job {job.get('id')} (follow with: agntspace video-edit quality show {project_id})",
                  markup=False)


@video_quality_app.command("show")
def video_quality_show(project_id: str) -> None:
    """The gate's state, every finding, and what was measured, looked at, or not checked."""
    _vid_print_quality(_vid_call("GET", f"/api/video/projects/{project_id}/quality"))


@video_quality_app.command("dismiss")
def video_quality_dismiss(project_id: str, finding_id: str,
                          reason: str = typer.Option("", "--reason", help="Why it is wrong or does not matter here.")) -> None:
    """Dismiss a finding; the same rule is not raised again on the same, unchanged item."""
    out = _vid_call("POST", f"/api/video/projects/{project_id}/quality/findings/{finding_id}/dismiss", {"reason": reason})
    _vid_print_quality(out.get("quality") or {})


@video_quality_app.command("restore")
def video_quality_restore(project_id: str, finding_id: str) -> None:
    """Bring a dismissed finding back."""
    out = _vid_call("POST", f"/api/video/projects/{project_id}/quality/findings/{finding_id}/restore")
    _vid_print_quality(out.get("quality") or {})


@video_quality_app.command("rules")
def video_quality_rules() -> None:
    """The craft rulebook: each rule, how it is checked, and where it comes from."""
    page = _vid_call("GET", "/api/video/quality/rules")
    for r in page.get("items") or []:
        console.print(f"  {r['id']:<16} {r['check']:<7} {r['severity']:<5} {r['title']}  [{r['source']}]",
                      markup=False, soft_wrap=True)
    console.print(f"{page.get('total', 0)} rules", markup=False)


# ─── wiki attachments and files (Rule 8 CLI parity, 2026-11-22) ────────────
# Same routes as the wiki page's attachment strip and Files tab.


def _wiki_files_error(exc: Exception) -> None:
    """Print the server's own reason when it gave one."""
    import httpx
    if isinstance(exc, httpx.HTTPStatusError):
        try:
            detail = exc.response.json().get("detail")
            message = detail.get("message") if isinstance(detail, dict) else detail
            if message:
                console.print(f"[red]{message}[/red]", markup=True)
                return
        except Exception:
            pass
    console.print(f"[red]{exc}[/red]")


@app.command("wiki-attach")
def wiki_attach(
    slug: str = typer.Argument(..., help="Wiki article slug"),
    local_file: Path = typer.Argument(..., help="Local file to attach", exists=True, dir_okay=False),
    no_ingest: bool = typer.Option(False, "--no-ingest", help="Store with the article only; do not read it into the wiki"),
) -> None:
    """Attach a file to a wiki article; readable types are also queued for ingest."""
    import httpx
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        with local_file.open("rb") as fh:
            resp = httpx.post(
                f"{base}/api/wiki/article/{slug}/attachments",
                files={"file": (local_file.name, fh)},
                data={"ingest": "false" if no_ingest else "true"},
                headers=_auth_headers(),
                verify=_http_verify(),
                timeout=120,
            )
        resp.raise_for_status()
        out = resp.json()
    except Exception as exc:
        _wiki_files_error(exc)
        raise typer.Exit(1) from exc
    console.print(f"Attached {out.get('path')} ({out.get('size')} bytes)", markup=False)
    reason = (out.get("ingest") or {}).get("reason")
    if reason == "queued":
        console.print("Queued for ingest: the agent will read it into the wiki.", markup=False)
    elif reason == "unsupported_type":
        console.print("Stored only: this file type can't be read into the wiki.", markup=False)
    else:
        console.print("Stored only (--no-ingest).", markup=False)


@app.command("wiki-detach")
def wiki_detach(
    slug: str = typer.Argument(..., help="Wiki article slug"),
    path: str = typer.Argument(..., help="The attachment's path, as wiki-files prints it"),
) -> None:
    """Move a file attached to a wiki article to the vault trash (restorable)."""
    from urllib.parse import quote
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    try:
        out = _delete(f"/api/wiki/article/{slug}/attachments?path={quote(path)}")
    except Exception as exc:
        _wiki_files_error(exc)
        raise typer.Exit(1) from exc
    console.print(f"Moved to the trash ({out.get('trash_id')}); restore it with `agntspace files restore`.", markup=False)


@app.command("wiki-files")
def wiki_files(
    kb: list[str] = typer.Option(None, "--kb", help="Base slug (repeatable); none = every base"),
    tax: str = typer.Option("", "--tax", help="Taxonomy folder path, e.g. entities/places"),
    kind: str = typer.Option("", "--kind", help="image, pdf, document or other"),
    limit: int = typer.Option(50, "--limit", help="How many to print"),
) -> None:
    """List the files of a wiki scope: library sources and article attachments."""
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    params: dict = {"limit": limit}
    if kb:
        params["kb"] = kb
    if tax:
        params["tax"] = tax
    if kind:
        params["kind"] = kind
    try:
        out = _get("/api/wiki/files", params=params, timeout=60)
    except Exception as exc:
        _wiki_files_error(exc)
        raise typer.Exit(1) from exc
    items = out.get("items") or []
    total = int(out.get("total") or 0)
    for f in items:
        where = f"attached to {f['article_slug']}" if f.get("article_slug") else "library"
        console.print(f"{f['kind']:<9} {f['path']}  ({where})", markup=False)
    shown = f" (showing {len(items)} of {total})" if total > len(items) else ""
    counts = out.get("counts") or {}
    summary = ", ".join(f"{k} {v}" for k, v in counts.items() if v)
    console.print(f"{total} files{shown}" + (f"  ·  {summary}" if summary else ""), markup=False)


# ── Coding-agent prompt + developer tools (Rule 8 parity, 2026-12-12) ───────
#
# The same POST /api/coding-prompt the "Copy prompt for coding agent" button
# calls, and the same [developer] switch Settings → Developer tools writes.


def _coding_prompt_error(exc) -> None:
    import httpx

    if isinstance(exc, httpx.HTTPStatusError):
        try:
            detail = exc.response.json().get("detail")
        except Exception:  # noqa: BLE001
            detail = None
        message = detail.get("message") if isinstance(detail, dict) else detail
        console.print(f"Could not build the prompt: {message or exc.response.status_code}", markup=False)
    else:
        console.print(f"Could not reach AgntSpace: {exc}", markup=False)
    raise typer.Exit(1)


@app.command("coding-prompt")
def coding_prompt_cmd(
    proposal: str = typer.Option("", "--proposal", "-p", help="Proposal id or unique prefix"),
    rule: str = typer.Option("", "--rule", "-r", help="Failure-catalog rule id"),
    signal: str = typer.Option("", "--signal", help="The failure's reason code (with --rule)"),
    evidence_file: Path | None = typer.Option(None, "--evidence-file", help="File holding the error text (with --rule)"),
    output: Path | None = typer.Option(None, "--output", "-o", help="Write the prompt to this file"),
) -> None:
    """Print the coding-agent prompt for a code remedy.

    Same text as the "Copy prompt for coding agent" button. Give a proposal
    (--proposal) or a failure-catalog rule (--rule). It changes nothing in
    AgntSpace.
    """
    import httpx

    if bool(proposal) == bool(rule):
        console.print("Give exactly one of --proposal or --rule.", markup=False)
        raise typer.Exit(2)
    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)

    if proposal:
        row = _resolve_proposal(_fetch_proposal_rows(), proposal)
        if row is None:
            console.print(f"No pending proposal matching '{proposal}'.", markup=False)
            raise typer.Exit(1)
        refs = [
            r.get("prompt_ref") for r in (row.get("semantics") or {}).get("remedies") or []
            if r.get("kind") == "code" and r.get("prompt_ref")
        ]
        if not refs:
            console.print(
                f"'{row.get('kind', '')}' proposals list no code change, so there is no prompt to build.",
                markup=False,
            )
            raise typer.Exit(1)
        body: dict = {"ref": refs[0], "page": "cli"}
    else:
        evidence = ""
        if evidence_file is not None:
            evidence = evidence_file.read_text(encoding="utf-8", errors="replace")
        body = {"ref": {"source": "remediation", "id": rule, "signal": signal}, "evidence": evidence, "page": "cli"}

    try:
        out = _post("/api/coding-prompt", body)
    except (httpx.HTTPError, ValueError) as exc:
        _coding_prompt_error(exc)
        return
    prompt = str(out.get("prompt") or "") if isinstance(out, dict) else ""
    if output is not None:
        output.write_text(prompt, encoding="utf-8", newline="\n")
        console.print(f"Wrote the prompt to {output}", markup=False)
        return
    _print_verbatim(prompt)


@app.command("developer-tools")
def developer_tools_cmd(
    state: str = typer.Argument("", help="on, off, or leave empty to show the current setting"),
) -> None:
    """Show or hide the developer controls (Copy prompt for coding agent)."""
    import httpx

    base = _get_base_url()
    if not _check_server(base):
        raise typer.Exit(1)
    choice = state.strip().lower()
    try:
        if choice in ("on", "off"):
            out = _put("/api/settings/developer-tools", {"enabled": choice == "on"})
        elif not choice:
            out = _get("/api/settings/developer-tools")
        else:
            console.print("Use on, off, or no argument.", markup=False)
            raise typer.Exit(2)
    except httpx.HTTPError as exc:
        console.print(f"Could not reach AgntSpace: {exc}", markup=False)
        raise typer.Exit(1) from exc
    enabled = bool(out.get("enabled")) if isinstance(out, dict) else False
    console.print(f"Developer tools: {'on' if enabled else 'off'}", markup=False)

if __name__ == "__main__":
    app()

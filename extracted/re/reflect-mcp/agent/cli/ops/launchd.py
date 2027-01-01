"""macOS LaunchAgent helpers for the reflect dispatch tick.

On macOS, cron runs outside the user's login session and cannot read the
Claude login stored in the Keychain (the credential `claude auth status`
shows). LaunchAgents run inside the user's GUI session and can read the
Keychain, so the CLI-path and subscription-path credential schemes work.

API-key setups are unaffected: the key is a file, not a Keychain entry.

Public surface:
  launchagent_label(project_root) -> str
  launchagent_plist_path(label)   -> Path
  is_launchagent_loaded(label)    -> bool
  generate_plist(...)             -> str
  cmd_launchd_install(args)       -> None   (typer command body)
  cmd_launchd_uninstall(args)     -> None   (typer command body)
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path
from types import SimpleNamespace


# ── Helpers ───────────────────────────────────────────────────────────────────


def launchagent_label(project_root: Path) -> str:
    """Return a per-project LaunchAgent label.

    Label form: ``com.reflect.dispatch.<slug>``
    where ``<slug>`` is the project root directory name, lowercased
    and sanitised so it is safe in a plist label (alphanum + hyphen only).
    """
    raw = project_root.resolve().name
    slug = re.sub(r"[^a-z0-9]+", "-", raw.lower()).strip("-") or "default"
    return f"com.reflect.dispatch.{slug}"


def launchagent_plist_path(label: str) -> Path:
    """Return ``~/Library/LaunchAgents/<label>.plist``."""
    return Path.home() / "Library" / "LaunchAgents" / f"{label}.plist"


def _gui_domain() -> str:
    """Return the launchctl GUI domain for the current user (``gui/<uid>``)."""
    return f"gui/{os.getuid()}"


def is_launchagent_loaded(label: str) -> bool:
    """Return True if the LaunchAgent with *label* is loaded in launchd.

    Uses ``launchctl print gui/<uid>/<label>`` and treats exit-0 as loaded.
    Returns False on any error or when not running on macOS.
    """
    if sys.platform != "darwin":
        return False
    try:
        result = subprocess.run(
            ["launchctl", "print", f"{_gui_domain()}/{label}"],
            capture_output=True,
            timeout=10,
        )
        return result.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def _find_dispatch_binary() -> str:
    """Return the absolute path to reflect-dispatch, or raise RuntimeError."""
    path = shutil.which("reflect-dispatch")
    if path:
        return path
    # Fallback: common uv-tool location.
    uv_bin = Path.home() / ".local" / "bin" / "reflect-dispatch"
    if uv_bin.exists():
        return str(uv_bin)
    raise RuntimeError(
        "reflect-dispatch not found on PATH. "
        "Run `uv tool install reflect-mcp` or `pip install reflect-mcp` first."
    )


def generate_plist(
    label: str,
    dispatch_bin: str,
    working_dir: str,
    home: str,
    log_path: str = "/tmp/reflect-dispatch.log",
) -> str:
    """Generate a LaunchAgent plist that fires reflect-dispatch every 10 min.

    The 10-minute cadence (minutes 0, 10, 20, 30, 40, 50) matches the
    configuration validated by the originator. For minute-level ticking,
    replace ``StartCalendarInterval`` with ``StartInterval`` of 60.
    """
    minutes = [0, 10, 20, 30, 40, 50]
    interval_entries = "\n".join(
        f"        <dict><key>Minute</key><integer>{m}</integer></dict>"
        for m in minutes
    )
    path_env = f"{home}/.local/bin:/usr/local/bin:/usr/bin:/bin"
    return textwrap.dedent(f"""\
        <?xml version="1.0" encoding="UTF-8"?>
        <!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
          "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
        <plist version="1.0">
        <dict>
            <key>Label</key>
            <string>{label}</string>
            <key>ProgramArguments</key>
            <array>
                <string>{dispatch_bin}</string>
            </array>
            <key>WorkingDirectory</key>
            <string>{working_dir}</string>
            <key>EnvironmentVariables</key>
            <dict>
                <key>PATH</key>
                <string>{path_env}</string>
                <key>HOME</key>
                <string>{home}</string>
            </dict>
            <key>StartCalendarInterval</key>
            <array>
        {interval_entries}
            </array>
            <key>StandardOutPath</key>
            <string>{log_path}</string>
            <key>StandardErrorPath</key>
            <string>{log_path}</string>
            <key>ProcessType</key>
            <string>Background</string>
        </dict>
        </plist>
        """)


# ── Command bodies ────────────────────────────────────────────────────────────


def cmd_launchd_install(args: SimpleNamespace) -> None:
    """Write and load the per-project LaunchAgent.

    args fields (all optional with defaults):
      project_root (Path | None) — project root; defaults to CWD
      log_path     (str)         — StandardOutPath / StandardErrorPath
      dry_run      (bool)        — print plist; do not write or load
    """
    from agent.lib.root import resolve_project_root

    if sys.platform != "darwin":
        print(
            "reflect launchd install: this command is macOS-only.\n"
            "On Linux, install the crontab line instead:\n"
            "  * * * * * cd /path/to/project && reflect-dispatch "
            ">> /tmp/reflect-dispatch.log 2>&1"
        )
        raise SystemExit(1)

    project_root = getattr(args, "project_root", None) or resolve_project_root()
    log_path: str = getattr(args, "log_path", "/tmp/reflect-dispatch.log")
    dry_run: bool = getattr(args, "dry_run", False)

    try:
        dispatch_bin = _find_dispatch_binary()
    except RuntimeError as exc:
        print(f"error: {exc}")
        raise SystemExit(1)

    label = launchagent_label(project_root)
    plist_path = launchagent_plist_path(label)
    home = str(Path.home())
    plist_content = generate_plist(
        label=label,
        dispatch_bin=dispatch_bin,
        working_dir=str(project_root),
        home=home,
        log_path=log_path,
    )

    if dry_run:
        print(f"# dry-run: would write {plist_path}")
        print(plist_content)
        return

    # Write plist
    plist_path.parent.mkdir(parents=True, exist_ok=True)
    plist_path.write_text(plist_content)
    print(f"wrote  {plist_path}")

    # Load via launchctl bootstrap
    domain = _gui_domain()
    result = subprocess.run(
        ["launchctl", "bootstrap", domain, str(plist_path)],
        capture_output=True,
        text=True,
    )
    if result.returncode == 0:
        print(f"loaded {label}")
    else:
        # If already loaded, unload first (e.g. re-install after edit)
        if "already" in result.stderr.lower() or result.returncode == 36:
            subprocess.run(
                ["launchctl", "bootout", domain, str(plist_path)],
                capture_output=True,
            )
            result2 = subprocess.run(
                ["launchctl", "bootstrap", domain, str(plist_path)],
                capture_output=True,
                text=True,
            )
            if result2.returncode == 0:
                print(f"reloaded {label}")
                return
        print(
            f"error: launchctl bootstrap failed (exit {result.returncode}):\n"
            f"  {result.stderr.strip()}\n\n"
            "You can load it manually:\n"
            f"  launchctl bootstrap {domain} {plist_path}"
        )
        raise SystemExit(1)


def cmd_launchd_uninstall(args: SimpleNamespace) -> None:
    """Unload and remove the per-project LaunchAgent.

    args fields:
      project_root (Path | None) — project root; defaults to CWD
    """
    from agent.lib.root import resolve_project_root

    if sys.platform != "darwin":
        print("reflect launchd uninstall: this command is macOS-only.")
        raise SystemExit(1)

    project_root = getattr(args, "project_root", None) or resolve_project_root()
    label = launchagent_label(project_root)
    plist_path = launchagent_plist_path(label)
    domain = _gui_domain()

    unloaded = False
    if is_launchagent_loaded(label):
        result = subprocess.run(
            ["launchctl", "bootout", domain, str(plist_path)],
            capture_output=True,
            text=True,
        )
        if result.returncode == 0:
            print(f"unloaded {label}")
            unloaded = True
        else:
            print(
                f"warning: launchctl bootout failed (exit {result.returncode}):\n"
                f"  {result.stderr.strip()}"
            )
    else:
        print(f"{label}: not currently loaded")

    if plist_path.exists():
        plist_path.unlink()
        print(f"removed  {plist_path}")
    else:
        print(f"{plist_path}: not found (already removed?)")

    if not unloaded and not plist_path.exists():
        print("nothing to uninstall")

"""Shell selection for the commands the model writes."""

import os
import shutil
import sys
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Literal

if sys.platform != "win32":
    import pwd

COMMAND_SHELL_ENV = "MISTRALAI_SANDBOX_COMMAND_SHELL"
"""Set by a host to the shell its sandbox definition configures."""

COMMAND_MARKER_ENV = "MISTRALAI_SANDBOX_COMMAND"
"""Set to ``1`` in the environment of every command the helper starts for a tool, and so of the
processes those start: a host that must free a sandbox stops them, and never the sandbox's own."""

type WindowsCommandShell = Literal["git_bash", "powershell"]
"""The shells that run model commands on Windows, named as the command environments."""

_LOGIN_SHELL_NAMES = frozenset({"bash", "zsh"})
_FALLBACK_SHELLS = ("bash", "zsh", "sh")
_WINDOWS_POWERSHELLS = ("pwsh.exe", "powershell.exe")
# PowerShell 5.1 otherwise writes and reads the console's OEM code page,
# while callers decode UTF-8; switch both directions before the command.
_POWERSHELL_UTF8_PRELUDE = (
    "[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false); "
    "$OutputEncoding = [Console]::OutputEncoding; "
)


def resolve_command_shell(*, env: Mapping[str, str] | None = None) -> str:
    """Return the shell that runs a model command in this sandbox.

    In order: the shell the host configured (`COMMAND_SHELL_ENV`), the user's login
    shell when it is bash or zsh, then bash, zsh and `/bin/sh`. The login shell is
    what the Vibe CLI and Codex use; bash comes before zsh because models write bash
    (`PIPESTATUS`, arrays, `[[`, `&>`), which zsh and dash run differently. An `sh`
    login shell is no preference: `useradd` gives it to non-root users on Debian and
    Ubuntu even when bash is installed. A configured shell that is not installed
    falls through to the rest. When `env` is given, lookup uses its `PATH` (or
    `os.defpath` if unset) while `COMMAND_SHELL_ENV` is still read from `os.environ`.
    Windows uses `windows_command_args` instead.
    """
    configured = os.environ.get(COMMAND_SHELL_ENV)
    if configured and (found := _which(configured, env)):
        return found
    login = _login_shell()
    if (
        login is not None
        and os.path.basename(login) in _LOGIN_SHELL_NAMES
        and (found := _which(login, env))
    ):
        return found
    for candidate in _FALLBACK_SHELLS:
        if found := _which(candidate, env):
            return found
    return "/bin/sh"


def windows_command_args(
    command: str,
    shell: WindowsCommandShell | None = None,
    *,
    env: Mapping[str, str] | None = None,
) -> list[str]:
    """Return the arguments that run a model command on Windows.

    `shell` is the Session's command environment when it names a Windows shell: the
    one Core describes to the model. That shell runs the command, as it runs the
    Session's background processes, and one that is not installed raises instead of
    falling back. Without it, Git Bash when it is installed, else PowerShell: found
    the same way, and the order in which Vibe picks its Windows command environment.
    The host's configured shell (`COMMAND_SHELL_ENV`) is not read: its sandbox
    definitions offer only `bash` and `sh`. When `env` is given, shell lookup reads
    environment variables from `env` instead of `os.environ`.
    """
    if shell is not None:
        return windows_shell_args(shell, command, env=env)
    shells: tuple[WindowsCommandShell, ...] = ("git_bash", "powershell")
    for shell in shells:
        try:
            return windows_shell_args(shell, command, env=env)
        except FileNotFoundError:
            continue
    raise FileNotFoundError(
        "no Git Bash or PowerShell executable found; install Git for Windows to get Git Bash"
    )


def windows_shell_args(
    shell: WindowsCommandShell,
    command: str,
    *,
    env: Mapping[str, str] | None = None,
    interactive: bool = False,
) -> list[str]:
    """Return the arguments that run `command` in `shell` on Windows.

    `interactive` omits `-NonInteractive` so a prompt can be answered through the
    process's stdin pipe, as `process.write` does for background processes. The
    foreground `bash` operation keeps the default: its stdin is closed, so a prompt
    must fail fast instead of hanging to timeout.

    Raises `FileNotFoundError` when `shell` is not installed.
    """
    if shell == "powershell":
        executable = windows_powershell_path() if env is None else windows_powershell_path(env=env)
        if executable is None:
            raise FileNotFoundError("no PowerShell executable found")
        wrapped_command = (
            ". {\n"
            f"    {_POWERSHELL_UTF8_PRELUDE}\n"
            "    $LASTEXITCODE = $null\n"
            f"{command}\n"
            "    $mistralCommandSucceeded = $?\n"
            "    $mistralNativeExitCode = $LASTEXITCODE\n"
            "    if ($null -ne $mistralNativeExitCode) { exit $mistralNativeExitCode }\n"
            "    if (-not $mistralCommandSucceeded) { exit 1 }\n"
            "}"
        )
        # PowerShell bypasses the execution policy so `.ps1` command shims such as
        # `npm.ps1` run. A foreground command also runs non-interactive, so a prompt
        # fails fast instead of waiting for input that never comes; an interactive
        # spawn (a background process) can be answered through its stdin pipe.
        prompt_flags = [] if interactive else ["-NonInteractive"]
        return [
            executable,
            "-NoLogo",
            "-NoProfile",
            *prompt_flags,
            "-ExecutionPolicy",
            "Bypass",
            "-Command",
            wrapped_command,
        ]
    executable = windows_bash_path() if env is None else windows_bash_path(env=env)
    if executable is None:
        raise FileNotFoundError("no Git Bash executable found")
    return [executable, "-c", command]


def windows_process_tree_kill_args(process_id: int) -> list[str]:
    """Return the `taskkill` arguments that end `process_id` and every process it started.

    Windows has no process group to signal. `taskkill` comes from the system folder, not
    from `PATH`, which the agent's commands can change.
    """
    system_root = os.environ.get("SYSTEMROOT") or "C:\\Windows"
    taskkill = str(Path(system_root) / "System32" / "taskkill.exe")
    return [taskkill, "/T", "/F", "/PID", str(process_id)]


def windows_powershell_path(*, env: Mapping[str, str] | None = None) -> str | None:
    for name in _WINDOWS_POWERSHELLS:
        if (path := next(_installed_executables(name, env=env), None)) is not None:
            return path
    system_root = _windows_env_get(env, "SYSTEMROOT")
    if system_root:
        candidate = Path(system_root) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        if candidate.is_file():
            return str(candidate)
    return None


def windows_bash_path(*, env: Mapping[str, str] | None = None) -> str | None:
    for candidate in _installed_executables("bash", env=env):
        if not _is_wsl_launcher(candidate):
            return candidate

    if (git := next(_installed_executables("git", env=env), None)) is not None:
        git_root = Path(git).resolve().parent.parent
        for relative_path in ("bin/bash.exe", "usr/bin/bash.exe"):
            candidate = git_root / relative_path
            if candidate.is_file():
                return str(candidate)

    for base in (
        _windows_env_get(env, "PROGRAMFILES"),
        _windows_env_get(env, "PROGRAMFILES(X86)"),
        _windows_env_get(env, "LOCALAPPDATA"),
    ):
        if not base:
            continue
        for relative_path in ("Git/bin/bash.exe", "Programs/Git/bin/bash.exe"):
            candidate = Path(base) / relative_path
            if candidate.is_file():
                return str(candidate)
    return None


def _installed_executables(
    name: str,
    *,
    env: Mapping[str, str] | None = None,
) -> Iterator[str]:
    """Yield each `name` the `PATH` directories hold, in order, as absolute paths.

    Not `shutil.which`: on Windows it searches the current directory, the workspace,
    before every `path` it is given, so a workspace `bash.exe` would hide the
    installed one. A name without an extension takes each `PATHEXT` extension.
    """
    extensions = (
        [""]
        if os.path.splitext(name)[1]
        else [
            ext
            for ext in (_windows_env_get(env, "PATHEXT") or ".COM;.EXE;.BAT;.CMD").split(";")
            if ext
        ]
    )
    if env is None:
        directories = os.get_exec_path()
    else:
        path_value = _windows_env_get(env, "PATH")
        directories = path_value.split(os.pathsep) if path_value else []
    for directory in directories:
        if not os.path.isabs(directory):
            continue
        for extension in extensions:
            candidate = os.path.join(directory, name + extension)
            if os.path.isfile(candidate):
                yield candidate


def _which(command: str, env: Mapping[str, str] | None) -> str | None:
    if env is None:
        return shutil.which(command)
    raw_path = env.get("PATH", os.defpath)
    safe_path = os.pathsep.join(d for d in raw_path.split(os.pathsep) if os.path.isabs(d))
    return shutil.which(command, path=safe_path)


def _windows_env_get(env: Mapping[str, str] | None, name: str) -> str | None:
    if env is None:
        return os.environ.get(name)
    target = name.upper()
    match: str | None = None
    for key, value in env.items():
        if key.upper() == target:
            match = value
    return match


def _is_wsl_launcher(path: str) -> bool:
    normalized = path.replace("\\", "/").lower()
    return (
        normalized.endswith("/system32/bash.exe")
        or normalized.endswith("/system32/bash")
        or normalized.endswith("/microsoft/windowsapps/bash.exe")
        or normalized.endswith("/microsoft/windowsapps/bash")
    )


def _login_shell() -> str | None:
    if sys.platform == "win32":
        return None
    try:
        login = pwd.getpwuid(os.getuid()).pw_shell
    except KeyError:
        return None
    return login or None


def with_command_shell(env: dict[str, str], shell: str | None) -> dict[str, str]:
    """`env` for a helper run, with the shell the sandbox definition configures.

    The host's value wins over one in `env`, so a request cannot change the shell
    its sandbox is configured with.
    """
    if shell is None:
        return env
    return {**env, COMMAND_SHELL_ENV: shell}

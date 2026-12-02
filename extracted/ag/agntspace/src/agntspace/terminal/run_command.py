"""Agent shell access — ONE non-interactive command in a confined cwd (bots B1, 2026-09-03).

This is the engine behind the ``run_command`` agent tool, ``POST
/api/run-command`` and ``agntspace run``. It is deliberately dumb: given an
argv, a working directory and the ``_meta/run-command`` config, it runs EXACTLY
that argv and reports what happened. Everything that decides whether the
command may run lives elsewhere and must stay there:

- the contract's ``confirm:`` tier — every call asks the user first, and the
  card shows the LITERAL argv (``Agent._literal_payload``), never a summary;
- the trust engine's ``never_trust_lifted`` list — Partner trust, autopilot and
  "Always allow" cannot make it unattended (plan-dock §4.2);
- the caller's decision + activity row per command (§4.4).

**Architectural commitments** (the first three are the cron script handler's,
inherited on purpose; the rest are what an AGENT-driven shell adds):

1. ``argv`` is a list, never a string. ``shell=False`` always.
2. ``no_window_kwargs()`` on the spawn — a console flashing on Windows every
   time a bot runs a command is the defect Ubuntu/macOS CI cannot see.
3. Hard timeout + output cap, from YAML, with engine ceilings.
4. **cwd is CONFINED**: the caller passes a logical vault path (a project's
   ``workspace/`` or ``agntspace/.scratch/``) and the engine resolves it through
   ``VaultPaths.resolve`` → ``confine()``. Unlike ``cron_script_handler`` there
   is no absolute-path escape: a bot never chooses a directory outside the
   vault. (The command itself can still reach anything the user can — sandbox
   level 0 — and the result says so.)
5. **Environment scrub**: the child inherits ONLY ``env_passthrough`` names.
   The server process holds API keys in memory and ``AGNTSPACE_*`` settings in
   its environment; a command approved as ``python script.py`` must not walk
   away with them.
6. **The executable is resolved, and the resolution is REPORTED.** ``npm``,
   ``npx``, ``pip`` on Windows are ``.cmd`` shims; ``shutil.which`` finds them
   (and PATHEXT). The argv the user approved is what runs — ``argv[0]`` is
   replaced by its resolved path only at spawn, and ``resolved_executable`` is
   carried on the result so the audit row can show both.
7. Never raises for a command that ran: a non-zero exit is a RESULT
   (``ok=False``, ``exit_code``), not an exception. ``RunCommandError`` is
   reserved for refusals (bad argv, escaped cwd, missing executable).
"""

from __future__ import annotations

import asyncio
import logging
import os
import shlex
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from agntspace.infra.path_security import PathEscape
from agntspace.infra.process_flags import no_window_kwargs

log = logging.getLogger(__name__)

SKILL_NAME = "run-command"
CONFIG_FILE = "run_command.yaml"

# Engine ceilings — the YAML can move the defaults, never past these.
_HARD_MAX_OUTPUT_BYTES = 1_048_576  # arch:deterministic — 1 MiB ceiling regardless of YAML
_HARD_MAX_TIMEOUT_SECONDS = 3600  # arch:deterministic — 1 hour ceiling regardless of YAML
_GRACE_SECONDS = 5  # arch:deterministic — outer wait_for grace over the subprocess timeout

# Logical cwd the engine falls back to when no project is named.
SCRATCH_LOGICAL = "agntspace/.scratch"

# The one sandbox level the engine can currently DETECT. Reported, never
# assumed: a future container runtime changes this function, not the callers.
SANDBOX_LEVEL = "0"


class RunCommandError(Exception):
    """A REFUSAL (the command never started). ``code`` is stable for Rule 26."""

    def __init__(self, code: str, detail: str):
        super().__init__(detail)
        self.code = code
        self.detail = detail


@dataclass(frozen=True)
class RunCommandConfig:
    timeout_seconds: int = 120
    max_timeout_seconds: int = 600
    max_output_bytes: int = 16384
    max_argv_items: int = 64
    max_arg_chars: int = 4096
    env_passthrough: frozenset[str] = frozenset()
    env_set: dict[str, str] = field(default_factory=dict)
    sandbox_levels: dict[str, dict[str, str]] = field(default_factory=dict)

    @classmethod
    def from_yaml(cls, raw: object) -> RunCommandConfig:
        """Build from the skill's YAML (missing/odd keys fall back to the
        defaults, ceilings always applied). A tuple of lists in YAML is a
        list here; names are compared case-insensitively on Windows because
        its environment is."""
        data = raw if isinstance(raw, dict) else {}

        def _int(key: str, default: int, ceiling: int) -> int:
            val = data.get(key, default)
            try:
                val = int(val)
            except (TypeError, ValueError):
                val = default
            if val <= 0:
                val = default
            return min(val, ceiling)

        max_timeout = _int("max_timeout_seconds", 600, _HARD_MAX_TIMEOUT_SECONDS)
        hard_out = _int("hard_max_output_bytes", _HARD_MAX_OUTPUT_BYTES, _HARD_MAX_OUTPUT_BYTES)
        names = data.get("env_passthrough") or []
        passthrough = frozenset(str(n).strip() for n in names if str(n).strip()) if isinstance(names, list) else frozenset()
        env_set_raw = data.get("env_set") or {}
        env_set = {str(k): str(v) for k, v in env_set_raw.items()} if isinstance(env_set_raw, dict) else {}
        levels_raw = (data.get("sandbox") or {}).get("levels") if isinstance(data.get("sandbox"), dict) else None
        levels: dict[str, dict[str, str]] = {}
        if isinstance(levels_raw, dict):
            for key, val in levels_raw.items():
                if isinstance(val, dict):
                    levels[str(key)] = {str(k): str(v) for k, v in val.items()}
        return cls(
            timeout_seconds=min(_int("timeout_seconds", 120, max_timeout), max_timeout),
            max_timeout_seconds=max_timeout,
            max_output_bytes=_int("max_output_bytes", 16384, hard_out),
            max_argv_items=_int("max_argv_items", 64, 4096),
            max_arg_chars=_int("max_arg_chars", 4096, 1_000_000),
            env_passthrough=passthrough,
            env_set=env_set,
            sandbox_levels=levels,
        )


@dataclass(frozen=True)
class CommandResult:
    ok: bool
    exit_code: int | None
    argv: list[str]
    cwd: str  # logical vault path
    cwd_absolute: str
    resolved_executable: str
    stdout: str
    stderr: str
    truncated: bool
    timed_out: bool
    duration_ms: int
    sandbox_level: str
    sandbox: dict[str, str]

    def as_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "exit_code": self.exit_code,
            "argv": list(self.argv),
            "command": render_argv(self.argv),
            "cwd": self.cwd,
            "cwd_absolute": self.cwd_absolute,
            "resolved_executable": self.resolved_executable,
            "stdout": self.stdout,
            "stderr": self.stderr,
            "truncated": self.truncated,
            "timed_out": self.timed_out,
            "duration_ms": self.duration_ms,
            "sandbox_level": self.sandbox_level,
            "sandbox": dict(self.sandbox),
        }


def render_argv(argv: list[str]) -> str:
    """The LITERAL command line for a confirmation card: every element
    quoted the way a shell would need it, nothing elided. ``shlex.join`` is
    POSIX quoting, which reads correctly on every platform for a human."""
    return shlex.join(str(a) for a in argv)


def validate_argv(argv: object, cfg: RunCommandConfig) -> list[str]:
    """Reject anything that is not a bounded list of strings.

    A string is refused rather than split: splitting is what turns
    ``curl x | sh`` into a pipeline the user never saw in a list."""
    if isinstance(argv, str):
        raise RunCommandError(
            "argv_not_list",
            "argv must be a list of strings, one element per argument — a single string would be shell-interpreted.",
        )
    if not isinstance(argv, (list, tuple)) or not argv:
        raise RunCommandError("argv_empty", "argv must be a non-empty list of strings.")
    if len(argv) > cfg.max_argv_items:
        raise RunCommandError("argv_too_long", f"argv has {len(argv)} items; the limit is {cfg.max_argv_items}.")
    out: list[str] = []
    for item in argv:
        if not isinstance(item, str):
            raise RunCommandError("argv_not_strings", f"argv items must be strings, got {type(item).__name__}.")
        if "\x00" in item:
            raise RunCommandError("argv_nul", "argv items cannot contain NUL bytes.")
        if len(item) > cfg.max_arg_chars:
            raise RunCommandError("arg_too_long", f"an argument is {len(item)} chars; the limit is {cfg.max_arg_chars}.")
        out.append(item)
    if not out[0].strip():
        raise RunCommandError("argv_empty", "the executable (argv[0]) is empty.")
    return out


def resolve_executable(name: str, cwd: Path) -> str:
    """Find the program the user approved. Relative paths with a separator
    resolve against cwd (``./run.sh``); bare names go through PATH with
    PATHEXT (so ``npm`` finds ``npm.cmd`` on Windows). A missing program is a
    refusal with the name in it, not a cross-platform FileNotFoundError."""
    candidate = Path(name)
    if candidate.is_absolute():
        if candidate.exists():
            return str(candidate)
        raise RunCommandError("executable_not_found", f"{name!r} does not exist.")
    if os.sep in name or (os.altsep and os.altsep in name):
        local = (cwd / candidate).resolve()
        if local.exists():
            return str(local)
        found = shutil.which(str(local))
        if found:
            return found
        raise RunCommandError("executable_not_found", f"{name!r} does not exist in {cwd}.")
    found = shutil.which(name)
    if not found:
        raise RunCommandError(
            "executable_not_found",
            f"{name!r} was not found on PATH. Use an absolute path, or install it and try again.",
        )
    return found


def build_env(cfg: RunCommandConfig, parent: dict[str, str] | None = None) -> dict[str, str]:
    """The child's environment: passthrough names only, then ``env_set``.
    Case-insensitive on Windows (the OS is), exact elsewhere."""
    source = dict(os.environ if parent is None else parent)
    if sys.platform == "win32":
        wanted = {n.upper() for n in cfg.env_passthrough}
        env = {k: v for k, v in source.items() if k.upper() in wanted}
    else:
        env = {k: v for k, v in source.items() if k in cfg.env_passthrough}
    env.update(cfg.env_set)
    return env


def _truncate(text: str, max_bytes: int) -> tuple[str, bool]:
    encoded = text.encode("utf-8", errors="replace")
    if len(encoded) <= max_bytes:
        return text, False
    trimmed = encoded[:max_bytes].decode("utf-8", errors="replace")
    return f"{trimmed}\n…[truncated after {max_bytes} bytes]", True


# B6 (2026-09-07): commands running in THIS process right now. Module-level
# because engines are constructed per call; the keep-awake hold reads it.
_IN_FLIGHT = 0


def commands_in_flight() -> int:
    return _IN_FLIGHT


class RunCommandEngine:
    """Runs one approved argv in a confined cwd. Stateless apart from config."""

    def __init__(self, paths: Any, config: RunCommandConfig | None = None) -> None:
        self._paths = paths
        self._cfg = config or RunCommandConfig()

    @property
    def config(self) -> RunCommandConfig:
        return self._cfg

    def sandbox_info(self) -> dict[str, str]:
        level = self._cfg.sandbox_levels.get(SANDBOX_LEVEL) or {}
        return {
            "level": SANDBOX_LEVEL,
            "name": level.get("name", "User privileges"),
            "description": level.get("description", "The command runs with your own privileges."),
            "remedy_kind": level.get("remedy_kind", "code"),
            # Rule 26: a limit explains itself even when the YAML is missing.
            "remedy": level.get("remedy") or (
                "A stronger level (a container or OS sandbox per command) is not wired yet; "
                "until it is, approve only commands you would type yourself."
            ),
        }

    def resolve_cwd(self, logical: str) -> Path:
        """Confine the working directory to the vault via the ONE resolver.
        Creates it when missing — a project's workspace exists from the
        project's creation, but an older project or the scratch dir may not
        have it yet, and refusing the first command for that reason would
        be a dead end."""
        logical = (logical or "").replace("\\", "/").strip("/") or SCRATCH_LOGICAL
        try:
            from agntspace.projects.workspace import resolve_logical
            physical = resolve_logical(self._paths, logical)
        except PathEscape as exc:
            raise RunCommandError("cwd_escape", f"working directory {logical!r} is outside the vault.") from exc
        except Exception as exc:
            raise RunCommandError("cwd_invalid", f"working directory {logical!r} could not be resolved: {exc}") from exc
        if physical.exists() and not physical.is_dir():
            raise RunCommandError("cwd_not_dir", f"{logical!r} is a file, not a directory.")
        physical.mkdir(parents=True, exist_ok=True)
        return physical

    async def run(
        self,
        argv: object,
        cwd_logical: str,
        *,
        timeout_seconds: int | float | None = None,
    ) -> CommandResult:
        cfg = self._cfg
        validated = validate_argv(argv, cfg)
        cwd = self.resolve_cwd(cwd_logical)
        cwd_logical_clean = (cwd_logical or "").replace("\\", "/").strip("/") or SCRATCH_LOGICAL
        executable = resolve_executable(validated[0], cwd)
        spawn_argv = [executable, *validated[1:]]
        env = build_env(cfg)

        timeout = cfg.timeout_seconds
        if timeout_seconds is not None:
            try:
                requested = float(timeout_seconds)
            except (TypeError, ValueError):
                requested = float(cfg.timeout_seconds)
            if requested > 0:
                timeout = min(int(requested), cfg.max_timeout_seconds)

        def _spawn() -> subprocess.CompletedProcess[bytes]:
            global _IN_FLIGHT
            _IN_FLIGHT += 1  # B6: the keep-awake source — the child's real lifetime
            try:
                return subprocess.run(  # noqa: S603 — list-form, shell=False, argv validated above
                    spawn_argv,
                    capture_output=True,
                    cwd=str(cwd),
                    env=env,
                    timeout=timeout,
                    check=False,
                    shell=False,
                    stdin=subprocess.DEVNULL,
                    **no_window_kwargs(),
                )
            finally:
                _IN_FLIGHT = max(0, _IN_FLIGHT - 1)

        started = time.monotonic()
        timed_out = False
        exit_code: int | None = None
        out_b = b""
        err_b = b""
        try:
            completed = await asyncio.wait_for(asyncio.to_thread(_spawn), timeout=timeout + _GRACE_SECONDS)
            exit_code = completed.returncode
            out_b = completed.stdout or b""
            err_b = completed.stderr or b""
        except subprocess.TimeoutExpired as exc:
            timed_out = True
            out_b = exc.stdout or b"" if isinstance(exc.stdout, bytes) else b""
            err_b = exc.stderr or b"" if isinstance(exc.stderr, bytes) else b""
        except TimeoutError:
            timed_out = True
        except FileNotFoundError as exc:
            raise RunCommandError("executable_not_found", f"{validated[0]!r} vanished before spawn: {exc}") from exc
        except PermissionError as exc:
            raise RunCommandError("executable_not_runnable", f"{validated[0]!r} is not executable: {exc}") from exc
        duration_ms = int((time.monotonic() - started) * 1000)

        stdout, t1 = _truncate(out_b.decode("utf-8", errors="replace"), cfg.max_output_bytes)
        stderr, t2 = _truncate(err_b.decode("utf-8", errors="replace"), cfg.max_output_bytes)
        return CommandResult(
            ok=(exit_code == 0) and not timed_out,
            exit_code=exit_code,
            argv=validated,
            cwd=cwd_logical_clean,
            cwd_absolute=str(cwd),
            resolved_executable=executable,
            stdout=stdout,
            stderr=stderr,
            truncated=t1 or t2,
            timed_out=timed_out,
            duration_ms=duration_ms,
            sandbox_level=SANDBOX_LEVEL,
            sandbox=self.sandbox_info(),
        )


def load_engine(paths: Any, skill_loader: Any) -> RunCommandEngine:
    """Build the engine from the ``_meta/run-command`` skill config. A
    missing or unreadable YAML falls back to the engine defaults (which are
    the shipped values) — the gate is elsewhere, so a missing knob file can
    only make the caps STRICTER-or-equal, never open anything."""
    raw: object = None
    if skill_loader is not None:
        try:
            raw = skill_loader.load_skill_config_file(SKILL_NAME, CONFIG_FILE)
        except Exception:
            log.debug("run-command config unavailable; using engine defaults", exc_info=True)
    return RunCommandEngine(paths, RunCommandConfig.from_yaml(raw))

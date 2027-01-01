"""Best-effort live Docker preparation activity, without persisting queue states."""

import re
import shlex
from itertools import groupby, takewhile
from pathlib import Path

from cosmosforge.server import store


_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z_0-9]*=")
_SYSTEM_PACKAGES = {"apt-get", "apt", "apk", "dnf", "yum"}
_LANGUAGE_PACKAGES = {"pip", "pip3", "npm", "conda", "mamba", "micromamba"}
_DOCKER_OPTIONS = {"--project-name", "-p", "--project-directory", "-f", "--file", "--profile",
                   "--env-file", "--context", "--host", "-H", "--config", "--builder",
                   "--progress", "--log-level"}
_EXEC_OPTIONS = {"-e", "--env", "-u", "--user", "-w", "--workdir", "--env-file"}


def _shell_installs(source: str, depth: int) -> bool:
    lexer = shlex.shlex(source, posix=True, punctuation_chars=";&|()<>\n")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    try:
        tokens = list(lexer)
    except ValueError:
        return False
    if any(token.startswith("<<") for token in tokens):
        return False  # Here-document contents require a full shell parser.
    segments = groupby(tokens, key=lambda token: token and all(c in ";&|()\n" for c in token))
    return any(_install_command(list(segment), depth) for separator, segment in segments if not separator)


def _install_command(command: list[str], depth: int = 0) -> bool:
    """Inspect executable positions, leaving prompts and other arguments opaque."""
    if depth > 8:
        return False
    start = len(list(takewhile(_ASSIGNMENT.match, command)))
    if start == len(command):
        return False
    executable, arguments = Path(command[start]).name, command[start + 1:]
    if executable in {"sh", "bash"}:
        for index, option in enumerate(takewhile(lambda arg: arg.startswith("-"), arguments)):
            if "c" in option and not option.startswith("--"):
                return index + 1 < len(arguments) and _shell_installs(arguments[index + 1], depth + 1)
        return False
    if executable == "env":
        return _install_command(arguments, depth + 1)
    if executable in {"curl", "wget"}:
        return bool(arguments)
    if executable in {"python", "python3"} and arguments[:2] == ["-m", "pip"]:
        executable, arguments = "pip", arguments[2:]
    if executable == "uv" and arguments[:1] == ["pip"]:
        executable, arguments = "pip", arguments[1:]
    if executable in _SYSTEM_PACKAGES:
        return any(arg in {"install", "update", "add"} for arg in arguments)
    return executable in _LANGUAGE_PACKAGES and "install" in arguments


def _after_options(arguments, start, options, commands=()):
    while start < len(arguments):
        arg = arguments[start]
        if arg in options:
            start += 2
        elif arg.startswith("-") or arg in commands:
            start += 1
        else:
            break
    return start


def _preparing(arguments: list[str]) -> bool:
    if not arguments or Path(arguments[0]).name not in {"docker", "docker-compose", "docker-buildx"}:
        return False
    # Inspect Docker's command position instead of arbitrary arguments passed to exec.
    index = _after_options(arguments, 1, _DOCKER_OPTIONS, {"compose", "buildx", "image", "container"})
    if index >= len(arguments):
        return False
    command = arguments[index]
    if command in {"build", "pull"}:
        return True
    if command == "exec":
        container = _after_options(arguments, index + 1, _EXEC_OPTIONS)
        return _install_command(arguments[container + 1:])
    return False


def downloading_tasks(run_id: str, tasks: list[dict], proc_root: Path = Path('/proc')) -> set[str]:
    """Match live build/install commands to the current attempt, never historical logs.

    Only command lines are read; credentials or prompts are never returned or logged.
    Hosts without readable local process information report no detected downloads.
    """
    roots = {task['task_id']: str(store.harbor_dir(
        run_id, task['task_id'], task.get('attempt_id') or None).resolve()) + '/' for task in tasks}
    if not roots:
        return set()
    found = set()
    try:
        entries = list(proc_root.iterdir())
    except OSError:
        return found
    for entry in entries:
        if not entry.name.isdigit():
            continue
        try:
            raw = (entry / 'cmdline').read_bytes()
            arguments = raw.decode(errors='replace').rstrip('\0').split('\0')
            if not _preparing(arguments):
                continue
            # Standalone pulls have no task path; their Harbor parent does.
            owner_arguments = list(arguments)
            parent = entry
            for _ in range(8):
                try:
                    status = (parent / 'stat').read_text().rsplit(')', 1)[1].split()
                    parent_id = status[1]
                    if parent_id in {'0', '1'}:
                        break
                    parent = proc_root / parent_id
                    owner_arguments.extend((parent / 'cmdline').read_bytes().decode(
                        errors='replace').rstrip('\0').split('\0'))
                except (OSError, IndexError):
                    break
            # Compose paths and Buildx contexts identify their owning attempt.
            for task_id, root in roots.items():
                if any(arg.startswith(root) or arg == root.rstrip('/') for arg in owner_arguments):
                    found.add(task_id)
        except (OSError, IndexError):
            continue
    return found

# <!-- @scry.entry
# id: code.doctor-roots-checks~20b2792a
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:code-instance-split", "code-instance-split", "topic:doctor", "doctor", "scope:substrate", "substrate"]
# summary: >
#   The `reflect doctor` rows about the two folders of the code split:
#   import-root, system-python-import (a bare `python3 -c "import agent"`,
#   PYTHONPATH removed, imports the code checkout; a FAIL prints the
#   commands that write reflect-code.pth), hook-paths, code-tree-state and
#   doc-ids-two-roots. Also: doctor_roots.py, check_roots, user site path
#   file, CS1, CS18.
# rationale: >
#   A shadowed or missing agent package and a dead hook path break every
#   wake without saying why.
# applies: >
#   reading a reflect doctor row about the code root or instance root,
#   debugging ModuleNotFoundError for agent in a shell after the cutover,
#   adding a two-roots check
# seeded_questions:
#   - "What does reflect doctor check with two roots?"
#   - "system-python-import FAIL reflect-code.pth"
# @scry.entry.end -->
"""`reflect doctor` checks on the code root and the instance root.

Three things go wrong once reflect's code and records live in two
folders (design.reflect-code-instance-split~f307097c, sections 4, 6.3
and 12): another `agent` directory shadows the package, a hook path in
`.claude/settings.json` points at a file that is gone (python3 then
exits 2 and every tool call is refused), or something writes state into
the code tree.
"""
from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

from agent.lib.roots import code_root

# Under <code root>/agent: what only an instance may hold.
_STATE_PATHS = (
    "runtime/tracks", "runtime/state", "runtime/events", "runtime/wakes",
    "runtime/wakes.tsv", "runtime/events.jsonl", "runtime/state.db",
    "secrets",
)
_SCRIPT_SUFFIXES = (".py", ".sh")


def _row(check: str, status: str, message: str) -> dict:
    return {"check": check, "status": status, "message": message}


def check_import_root(instance: Path, code: Path | None = None) -> dict:
    """A fresh interpreter started in the instance imports `agent` from the code root."""
    code = code or code_root()
    try:
        out = subprocess.run(
            [sys.executable, "-B", "-c", "import agent; print(agent.__file__ or '')"],
            cwd=str(instance), capture_output=True, text=True, timeout=30,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return _row("import-root", "WARN", f"could not test `import agent`: {exc}")
    found = out.stdout.strip().splitlines()[-1] if out.stdout.strip() else ""
    if not found:
        return _row(
            "import-root", "FAIL",
            f"`import agent` started in {instance} finds no agent package "
            f"(a directory without __init__.py, or an import error)",
        )
    package_root = Path(found).resolve().parents[1]
    if package_root != code.resolve():
        return _row(
            "import-root", "FAIL",
            f"`import agent` started in {instance} resolves into {package_root}, "
            f"not the code root {code}; remove that agent/__init__.py",
        )
    return _row("import-root", "PASS", f"`import agent` resolves into the code root {code}")


def system_python(environ) -> str | None:
    """The first ``python3`` on PATH that is not a virtual environment's.

    ``reflect doctor`` often runs inside one (uv), and a venv does not read
    the user site, where the cutover's path file lives.
    """
    for folder in environ.get("PATH", os.defpath).split(os.pathsep):
        candidate = Path(folder) / "python3"
        if (folder and candidate.is_file() and os.access(candidate, os.X_OK)
                and not (Path(folder).parent / "pyvenv.cfg").is_file()):
            return str(candidate)
    return None


def check_system_python_import(instance: Path, code: Path | None = None) -> dict | None:
    """A shell's bare ``python3``, started in the instance, imports the code root.

    Only for a code root that is a git checkout apart from the instance;
    otherwise there is no row (None).
    """
    code = (code or code_root()).resolve()
    if code == instance.resolve() or not (code / ".git").exists():
        return None
    check = "system-python-import"
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    python = system_python(env)
    if python is None:
        return _row(check, "WARN", "no python3 outside a virtual environment on PATH")
    try:
        out = subprocess.run(
            [python, "-B", "-c", "import agent; print(agent.__file__ or '')"],
            cwd=str(instance), env=env, capture_output=True, text=True, timeout=30,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return _row(check, "WARN", f"could not test `import agent`: {exc}")
    lines = out.stdout.strip().splitlines()
    found = Path(lines[-1]).resolve().parents[1] if lines else None
    if found == code:
        return _row(check, "PASS", f"`python3 -c 'import agent'` imports {code}")
    got = f"imports {found}" if found else "cannot import the agent package"
    return _row(
        check, "FAIL",
        f"`{python} -c 'import agent'` started in {instance} {got}, not the code "
        f"root {code}. Write the path file: "
        'd="$(python3 -m site --user-site)" && mkdir -p "$d" && '
        f'echo {shlex.quote(str(code))} > "$d/reflect-code.pth"',
    )


def _hook_scripts(settings: dict, instance: Path) -> list[Path]:
    paths: list[Path] = []
    for groups in (settings.get("hooks") or {}).values():
        for group in groups or []:
            for hook in group.get("hooks") or []:
                command = hook.get("command") or ""
                command = command.replace("${CLAUDE_PROJECT_DIR}", str(instance))
                command = command.replace("$CLAUDE_PROJECT_DIR", str(instance))
                try:
                    tokens = shlex.split(command)
                except ValueError:
                    tokens = command.split()
                for token in tokens:
                    if "/" in token and token.endswith(_SCRIPT_SUFFIXES):
                        path = Path(os.path.expanduser(token))
                        paths.append(path if path.is_absolute() else instance / path)
    return paths


def check_hook_paths(instance: Path) -> dict:
    """Every script a hook in the instance's .claude/settings.json runs exists."""
    path = instance / ".claude" / "settings.json"
    if not path.is_file():
        return _row("hook-paths", "PASS", "no .claude/settings.json in the instance")
    try:
        scripts = _hook_scripts(json.loads(path.read_text(encoding="utf-8")), instance)
    except (OSError, ValueError, AttributeError, TypeError) as exc:
        return _row("hook-paths", "WARN", f"could not read {path}: {exc}")
    missing = sorted({str(s) for s in scripts if not s.is_file()})
    if missing:
        return _row(
            "hook-paths", "FAIL",
            f"{path} runs hook scripts that do not exist: {', '.join(missing)}",
        )
    return _row("hook-paths", "PASS", f"all {len(scripts)} hook script paths exist")


def check_code_tree_state(instance: Path, code: Path | None = None) -> dict:
    """Once the two roots differ, the code root holds no state."""
    code = (code or code_root()).resolve()
    if code == instance.resolve():
        return _row("code-tree-state", "PASS", "code and instance are one folder")
    found = [f"agent/{p}" for p in _STATE_PATHS if (code / "agent" / p).exists()]
    if (code / ".git").exists():
        try:
            out = subprocess.run(
                ["git", "-C", str(code), "status", "--porcelain", "--", "agent/runtime"],
                capture_output=True, text=True, timeout=30,
            )
            changed = out.stdout.splitlines()
        except (OSError, subprocess.SubprocessError):
            changed = []
        if changed:
            found.append(f"{len(changed)} uncommitted paths under agent/runtime")
    if found:
        return _row(
            "code-tree-state", "FAIL",
            f"the code root {code} holds state: {', '.join(found)}",
        )
    return _row("code-tree-state", "PASS", f"no state in the code root {code}")


def check_duplicate_ids(instance: Path, code: Path | None = None) -> dict:
    """No scry id is carried by a doc in both roots (a move left a copy)."""
    from agent.lib.doc_home import duplicate_ids

    twice = duplicate_ids(code or code_root(), instance)
    if twice:
        shown = "; ".join(f"{i}: {' and '.join(p)}" for i, p in list(twice.items())[:5])
        return _row(
            "doc-ids-two-roots", "FAIL",
            f"{len(twice)} scry ids are in both roots: {shown}",
        )
    return _row("doc-ids-two-roots", "PASS", "no scry id is in both roots")


def check_roots(instance: Path) -> list[dict]:
    system = check_system_python_import(instance)
    return ([system] if system else []) + [
        check_import_root(instance),
        check_hook_paths(instance),
        check_code_tree_state(instance),
        check_duplicate_ids(instance),
    ]

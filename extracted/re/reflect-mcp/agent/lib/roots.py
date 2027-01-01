# <!-- @scry.entry
# id: code.code-and-instance-roots~d42e18c1
# kind: code
# status: active
# weight: 0.85
# tags:
#   - "topic:code-instance-split"
#   - "code-instance-split"
#   - "topic:project-root"
#   - "project-root"
#   - "scope:substrate"
#   - "substrate"
# summary: >
#   The one module that says where reflect's code is and where its
#   instance (the records it reads and writes) is. code_root() is the tree
#   the agent package was imported from. instance_root() is
#   REFLECT_PROJECT (or its alias REFLECT_ROOT), then a walk up from the
#   working directory to a folder whose agent/runtime/tracks is not empty,
#   then the pointer file ~/.config/reflect/instance, and otherwise
#   raises NoInstanceRoot. There is no fallback to the code's own folder.
#   A test run and its subprocesses skip the box's pointer file
#   (PYTEST_REFLECT_DENY_POINTER). shell_instance_env() gives the shells
#   of a wake or dashboard session the instance and, with two roots, the
#   code root's bin at the end of PATH.
#   Also: roots.py, instance_root, code_root, NoInstanceRoot, pointer
#   file, resolve_project_root, project root resolution, site-packages,
#   CS1, CS18, shell_instance_env, wake PATH, code split stage one.
# rationale: >
#   When code and records live in two folders, a silent fallback to the
#   code's parent folder would make a process write records into the code
#   repo.
# applies: >
#   finding the project or instance folder from code, writing a module
#   that reads or writes agent/runtime, finding a file that ships with the
#   code, debugging NoInstanceRoot, running reflect from cron or systemd
# seeded_questions:
#   - "How does reflect find its instance root?"
#   - "code_root instance_root difference"
#   - "NoInstanceRoot REFLECT_PROJECT error"
#   - "~/.config/reflect/instance pointer file"
# @scry.entry.end -->
"""Where reflect's code is, and where its instance is.

The *code root* is the tree the ``agent`` package was imported from. The
*instance root* is the folder that holds one install's records
(``agent/runtime/tracks`` and the rest). They are one folder today and
two after the code split (design.reflect-code-instance-split~f307097c,
sections 6 and 8).

Use ``code_root()`` for a file that ships with the code. Use
``instance_root()`` (or its older name, ``resolve_project_root()``) for
anything reflect reads or writes about this install.
"""
from __future__ import annotations

import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)

POINTER_DENY_ENV = "PYTEST_REFLECT_DENY_POINTER"

_CODE_ROOT = Path(__file__).resolve().parents[2]

# Set by the environment, in the order they are read. REFLECT_ROOT is the
# dashboard's older name for the same thing.
_ENV_NAMES = ("REFLECT_PROJECT", "REFLECT_ROOT")


class NoInstanceRoot(RuntimeError):
    """No step of the resolution order named an instance folder."""


def code_root() -> Path:
    """The tree this package was imported from (site-packages in a wheel)."""
    return _CODE_ROOT


def pointer_file() -> Path:
    """The file whose one line names the instance folder."""
    return Path.home() / ".config" / "reflect" / "instance"


def _from_env() -> tuple[Path, str] | None:
    for name in _ENV_NAMES:
        value = os.environ.get(name, "").strip()
        if value:
            path = Path(value).resolve()
            if path.is_dir():
                return path, f"{name} env"
    return None


def _from_pointer() -> tuple[Path, str] | None:
    try:
        pointer = pointer_file()
        # A test run never reads the box's own pointer file.  The root
        # conftest names it here; the name is not REFLECT_*, so it reaches
        # the subprocesses of tests that drop those.
        if str(pointer) == os.environ.get(POINTER_DENY_ENV):
            return None
        lines = pointer.read_text(encoding="utf-8").splitlines()
    except (OSError, RuntimeError, UnicodeDecodeError):
        # RuntimeError: Path.home() with no HOME and no passwd entry.
        return None
    value = lines[0].strip() if lines else ""
    if not value:
        return None
    path = Path(value).expanduser()
    if not path.is_absolute() or not path.is_dir():
        return None
    return path.resolve(), f"pointer file {pointer_file()}"


def _from_cwd() -> tuple[Path, str] | None:
    try:
        cwd = Path.cwd().resolve()
    except (OSError, FileNotFoundError):
        return None
    for ancestor in (cwd, *cwd.parents):
        if is_instance(ancestor):
            return ancestor, "cwd walk-up"
    return None


def is_instance(folder: Path) -> bool:
    """True when ``folder`` holds a reflect instance's track records."""
    # Non-empty: a bare agent/runtime/tracks (the global ~/.acp has one)
    # is not a reflect instance.
    tracks = folder / "agent" / "runtime" / "tracks"
    try:
        return tracks.is_dir() and next(tracks.iterdir(), None) is not None
    except OSError:
        return False


def _from_test_instance() -> tuple[Path, str] | None:
    """The scratch instance a test run made for a checkout with none.

    Read last, so it never wins over a folder a test names or walks up to.
    Only the root conftest sets it, and the processes its tests start
    inherit it.
    """
    value = os.environ.get("REFLECT_TEST_INSTANCE", "").strip()
    if value and Path(value).is_dir():
        return Path(value).resolve(), "REFLECT_TEST_INSTANCE env"
    return None


def instance_root_and_step() -> tuple[Path, str]:
    """The instance folder and which step of the order named it."""
    found = (_from_env() or _from_cwd() or _from_pointer()
             or _from_test_instance())
    if found is None:
        raise NoInstanceRoot(
            "no reflect instance found: set REFLECT_PROJECT to the folder "
            "that holds agent/runtime/tracks, run from inside it, or write "
            f"its path to {pointer_file()}"
        )
    return found


def instance_root() -> Path:
    """The folder that holds this install's records."""
    return instance_root_and_step()[0]


def shell_instance_env(instance: Path, environ) -> dict[str, str]:
    """The instance for the shells of a wake or a dashboard session.

    Those shells often run `reflect` from a product repo, where no walk up
    finds the instance, so REFLECT_PROJECT is set unless the environment
    already names one.  The second variable marks the value as inherited,
    so the root conftest drops it and a test run still resolves by its own
    folder.  It is set too when cron or a unit file already named this
    instance: unmarked, a test run in a wake would use the live records.
    With two roots REFLECT_INSTANCE_ROOT is set as well, also when
    cron or a unit file already named the project: the bin scripts read
    only that variable, and without it write records into the code repo.
    With two roots PATH ends with the code root's bin, so instance texts
    name `reflect-worktree` and the rest without a folder.
    """
    env = {}
    named = environ.get("REFLECT_PROJECT", "").strip()
    if not named:
        env = {"REFLECT_PROJECT": str(instance),
               "REFLECT_PROJECT_FOR_SHELL": "1"}
    elif Path(named).resolve() == Path(instance).resolve():
        env = {"REFLECT_PROJECT_FOR_SHELL": "1"}
    two_roots = Path(instance).resolve() != code_root()
    if two_roots and not environ.get("REFLECT_INSTANCE_ROOT", "").strip():
        env["REFLECT_INSTANCE_ROOT"] = str(instance)
    scripts = code_root() / "bin"
    if two_roots and scripts.is_dir():
        path = environ.get("PATH") or os.defpath
        if str(scripts) not in path.split(os.pathsep):
            env["PATH"] = f"{path}{os.pathsep}{scripts}"
    return env


_logged_policies: set[tuple[str, Path]] = set()


def policy_file(name: str, root: str | Path | None = None) -> Path:
    """``agent/runtime/<name>``: the instance's copy, else the packaged one.

    For the live policy files that also ship a default (spend-caps.yaml,
    model-ladder.yaml, symptom-catalog.yaml, verifier-registry.yaml).
    Logs which copy it chose, once per process.
    """
    own = Path(root) if root is not None else instance_root()
    path = own / "agent" / "runtime" / name
    which = "instance"
    if not path.is_file():
        path = code_root() / "agent" / "runtime" / name
        which = "packaged"
    if (name, path) not in _logged_policies:
        _logged_policies.add((name, path))
        logger.info("policy file %s: %s copy %s", name, which, path)
    return path

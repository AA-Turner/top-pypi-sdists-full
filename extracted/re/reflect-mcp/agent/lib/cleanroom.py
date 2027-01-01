# <!-- @scry.entry
# id: code.cleanroom-runner~3201a74d
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:testing", "testing", "topic:code-instance-split", "code-instance-split", "scope:substrate", "substrate"]
# summary: >
#   How bin/reflect-cleanroom builds its room and runs the suite in it:
#   export, git init, uv sync, UI build, one pytest process per file, Chrome
#   files on two workers of their own, results.tsv and failed.txt. Also:
#   cleanroom.py, room_env, denied_roots, uses_chrome, CS4,
#   PYTHONNOUSERSITE.
# rationale: >
#   The code repo of the split must run its own tests with no records.
# applies: >
#   changing the clean room run, reading why a room process has no REFLECT variables, resuming a half-finished run
# seeded_questions:
#   - "How does the clean room run the tests?"
#   - "reflect-cleanroom results.tsv"
# @scry.entry.end -->
"""The clean room: the code repo's files alone, and the suite run on them.

``bin/reflect-cleanroom`` copies the files of agent/lib/code_allocation.py
into an empty folder, makes a git repository of it, builds its Python
environment and dashboard bundle, and runs each test file there in its
own pytest process.  A test that reads a file the code repo will not get
fails, which is the point: the split's code repo must pass its own tests
with no instance beside it.

The room's processes get no REFLECT_* variable, a HOME of their own (so
no pointer file names an instance) and ``REFLECT_CLEANROOM_DENY``, the
checkouts the root conftest refuses to open.
"""
from __future__ import annotations

import concurrent.futures
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

from agent.lib import code_allocation

FILE_LIMIT = 1800
SETUP_LIMIT = 1800
NO_STATE_TEST = "tests/test_no_state_in_code_tree.py"
TEST_DIRS = (
    "tests", "agent/tests", "agent/runtime/tests", "agent/runtime/benchmark",
    "agent/lib",
)


def say(text: str) -> None:
    print(f"[cleanroom] {text}", flush=True)


def export(source: Path, room: Path) -> dict[str, int]:
    """Copy the code files and stage-one docs of *source* into *room*."""
    code = code_allocation.code_files(source)
    docs = code_allocation.doc_files(source)
    pairs = [(p, p) for p in code] + docs
    for old, new in pairs:
        target = room / new
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / old, target, follow_symlinks=False)
    return {"code": len(code), "docs": len(docs)}


def denied_roots(source: Path) -> list[Path]:
    """*source* and the main checkout it is a worktree of."""
    roots = [source.resolve()]
    out = subprocess.run(
        ["git", "-C", str(source), "rev-parse", "--path-format=absolute",
         "--git-common-dir"], capture_output=True, text=True, timeout=60)
    if out.returncode == 0:
        main = Path(out.stdout.strip()).parent.resolve()
        if main not in roots:
            roots.append(main)
    return roots


def room_env(home: Path, deny: list[Path]) -> dict[str, str]:
    """The caller's environment without its instance or its wake."""
    real = Path.home()
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("REFLECT_", "CLAUDE", "PYTEST_", "UV_", "GIT_"))
           and k not in ("VIRTUAL_ENV", "PYTHONPATH")}
    env["HOME"] = str(home)
    # Downloads stay in the real caches, so a run fetches nothing twice.
    env.setdefault("XDG_CACHE_HOME", str(real / ".cache"))
    env.setdefault("XDG_DATA_HOME", str(real / ".local" / "share"))
    env.setdefault("PLAYWRIGHT_BROWSERS_PATH",
                   str(real / ".cache" / "ms-playwright"))
    # A wake's PATH starts with the instance's agent/bin and its .venv.
    path = [p for p in env.get("PATH", "").split(os.pathsep)
            if p and not any(Path(p).resolve().is_relative_to(d) for d in deny)]
    env["PATH"] = os.pathsep.join([str(real / ".local" / "bin"), *path])
    env["REFLECT_CLEANROOM"] = "1"
    # The box's reflect-code.pth must not let the room import this checkout.
    env["PYTHONNOUSERSITE"] = "1"
    env["REFLECT_CLEANROOM_DENY"] = os.pathsep.join(str(p) for p in deny)
    return env


def _run(cmd: list[str], cwd: Path, env: dict, log: Path, limit: int) -> int:
    with open(log, "wb") as out:
        proc = subprocess.Popen(
            cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=out,
            stderr=subprocess.STDOUT, start_new_session=True)
        try:
            return proc.wait(timeout=limit)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, 9)
            proc.wait()
            return 124


def prepare(source: Path, work: Path) -> tuple[Path, dict]:
    """Make ``<work>/room`` ready to run tests.  Returns (room, env)."""
    room, home = work / "room", work / "home"
    room.mkdir(parents=True)
    home.mkdir()
    (home / ".gitconfig").write_text(
        "[user]\n\tname = cleanroom\n\temail = cleanroom@reflect.invalid\n"
        "[init]\n\tdefaultBranch = main\n", encoding="utf-8")
    counts = export(source, room)
    say(f"exported {counts['code']} code files and {counts['docs']} docs "
        f"to {room}")
    env = room_env(home, denied_roots(source))
    steps = [("git-init", ["git", "init", "-q"]),
             ("git-add", ["git", "add", "-A", "-f", "."]),
             ("git-commit", ["git", "commit", "-qm", "clean room export"]),
             ("uv-sync", ["uv", "sync", "--frozen"])]
    if (room / "bin" / "reflect-ui-build").is_file():
        steps.append(("ui-build", [str(room / "bin" / "reflect-ui-build"),
                                   "--no-carry"]))
    for name, cmd in steps:
        log = work / f"{name}.log"
        if _run(cmd, room, env, log, SETUP_LIMIT) != 0:
            tail = log.read_text(errors="replace")[-3000:]
            raise RuntimeError(f"{name} failed ({log}):\n{tail}")
    return room, env


def test_files(room: Path) -> list[str]:
    return sorted(str(p.relative_to(room)) for folder in TEST_DIRS
                  for p in (room / folder).glob("test_*.py"))


# Playwright by name, the browser marker, or one of the React harness's
# names that opens a page; also through a test module imported from.
_CHROME = re.compile(
    r"playwright|chromium|mark\.browser|\bopen_page\b|\bbundle_built\b")
_OPENS = re.compile(r"^from tests\.(test_\w+) import", re.M)


def uses_chrome(path: Path) -> bool:
    text = path.read_text(encoding="utf-8", errors="replace")
    if _CHROME.search(text):
        return True
    return any(_CHROME.search((path.parent / f"{name}.py").read_text(
        encoding="utf-8", errors="replace"))
        for name in _OPENS.findall(text)
        if (path.parent / f"{name}.py").is_file())


def run_tests(room: Path, env: dict, work: Path, files: list[str],
              jobs: int) -> list[str]:
    """Run each file in its own process; returns the files that failed."""
    logs = work / "output"
    logs.mkdir(exist_ok=True)
    failed: list[str] = []
    done = 0
    lock = threading.Lock()

    def one(path: str) -> None:
        nonlocal done
        started = time.monotonic()
        rc = _run(["nice", "-n", "10", "uv", "run", "--frozen", "pytest", path,
                   "-q", "-rfEs", "-p", "no:cacheprovider"],
                  room, env, logs / (path.replace("/", "__") + ".log"),
                  FILE_LIMIT)
        with lock:
            done += 1
            with open(work / "results.tsv", "a", encoding="utf-8") as out:
                out.write(f"{path}\t{rc}\t{time.monotonic() - started:.0f}\n")
            # 5: every test of the file was deselected, or it holds none.
            if rc not in (0, 5):
                failed.append(path)
                say(f"FAIL {path} (exit {rc}, "
                    f"{time.monotonic() - started:.0f} s)")
            if done % 50 == 0 or done == len(files):
                say(f"{done}/{len(files)} files, {len(failed)} failed")

    # Chrome files wait for one of the box's two slots, so they get two
    # workers of their own instead of holding every worker.
    # The check that the export holds no state runs alone and first, before
    # any test has had the chance to write into the room.
    first = [f for f in files if f == NO_STATE_TEST]
    for f in first:
        one(f)
    files_left = [f for f in files if f not in set(first)]
    chrome = [f for f in files_left if uses_chrome(room / f)]
    rest = [f for f in files_left if f not in set(chrome)]
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool, \
            concurrent.futures.ThreadPoolExecutor(max_workers=2) as browsers:
        waiting = [browsers.submit(one, f) for f in chrome]
        waiting += [pool.submit(one, f) for f in rest]
        for future in waiting:
            future.result()
    return sorted(failed)


def writes_into_room(room: Path) -> list[str]:
    """Paths the tests left in the code checkout (git does not ignore them)."""
    out = subprocess.run(["git", "-C", str(room), "status", "--porcelain"],
                         capture_output=True, text=True, timeout=120)
    # The state folders are ignored by git, so they are looked for by name.
    state = [f"state folder agent/runtime/{n}" for n in
             ("tracks", "state", "events", "wakes")
             if (room / "agent" / "runtime" / n).is_dir()]
    return state + out.stdout.splitlines()


def run(source: Path, work: Path, only: list[str], jobs: int,
        export_only: bool) -> int:
    if export_only:
        counts = export(source, work / "room")
        say(f"exported {counts} to {work / 'room'}")
        return 0
    try:
        room, env = prepare(source, work)
    except RuntimeError as exc:
        print(f"[cleanroom] {exc}", file=sys.stderr)
        return 2
    files = only or test_files(room)
    missing = [f for f in files if not (room / f).is_file()]
    if missing:
        say(f"not in the room: {', '.join(missing)}")
        return 2
    say(f"running {len(files)} test files, {jobs} at a time; "
        f"output in {work / 'output'}")
    failed = run_tests(room, env, work, files, jobs)
    for line in writes_into_room(room)[:20]:
        say(f"left in the checkout: {line}")
    (work / "failed.txt").write_text("".join(f + "\n" for f in failed))
    say(f"{len(files) - len(failed)} files passed, {len(failed)} failed")
    return 1 if failed else 0

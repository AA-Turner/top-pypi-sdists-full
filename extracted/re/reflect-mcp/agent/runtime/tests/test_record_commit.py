# @scry.entry
# id: code.test-record-commit~c2ac300e
# kind: code
# status: active
# weight: 0.8
# tags: ["topic:tests", "tests", "topic:record-commit", "record-commit",
#        "topic:git", "git", "scope:runtime", "runtime", "privacy-guard",
#        "shared-index", "index-lock", "dispatch"]
# summary: >
#   Tests for the record commit step (agent/runtime/record_commit.py),
#   each in a temporary git repository. One test or more for each
#   acceptance line of build unit RC1: only record-list paths are
#   committed, paths are always named, another process's staged files
#   stay staged, the four left-out reasons (ignored, binary, large,
#   guard), no hook skipping or working-tree commands, record files are
#   not changed, the step's lock, the dispatcher start and its timing,
#   git's index lock, the message to the originator after three stuck
#   rounds, no push, no agent/projects links, the log-only round, the
#   commit message, and added, changed and deleted paths. Also:
#   test_record_commit, RC1 acceptance, record list test, temp git repo.
# rationale: >
#   The step commits to main in the shared checkout every hour with no
#   wake watching. Each rule in design.record-commit~c3d6a066 section 5
#   needs a test that fails when the rule is broken.
# applies: >
#   changing agent/runtime/record_commit.py, adding a class to the record
#   list, changing when the dispatcher starts a round
# seeded_questions:
#   - "Which test covers the record commit step's left-out rules?"
#   - "Is there a test that the record commit step leaves staged files alone?"
#   - "record commit index.lock test"
# @scry.entry.end
"""Tests for the record commit step, each in a temporary git repository."""
from __future__ import annotations

import fcntl
import json
import os
import re
import subprocess
import time
from pathlib import Path

import pytest

from agent.runtime import record_commit as rc

GIT = os.environ.get("REFLECT_REAL_GIT") or "/usr/bin/git"
T = "agent/runtime/tracks"
NEEDLE = "Someone@Example.org"
GUARD_HOOK = '''\
def needles():
    return {"someone@example.org": "the originator's email address"}
'''


def g(root: Path, *args: str) -> str:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("GIT_", "REFLECT_"))}
    return subprocess.run([GIT, "-C", str(root), *args], check=True,
                          capture_output=True, text=True, env=env).stdout


def w(root: Path, rel: str, data: str | bytes = "text\n") -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, bytes):
        path.write_bytes(data)
    else:
        path.write_text(data)
    return path


def head(root: Path) -> str:
    return g(root, "rev-parse", "HEAD").strip()


def in_head(root: Path) -> set[str]:
    return set(g(root, "ls-tree", "-r", "--name-only", "-z", "HEAD")
               .split("\0")) - {""}


def staged(root: Path) -> set[str]:
    return set(g(root, "diff", "--cached", "--name-only", "-z")
               .split("\0")) - {""}


def log_lines(root: Path) -> list[dict]:
    path = root / rc.LOG_REL
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text().splitlines()]


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "proj"
    root.mkdir()
    g(root, "init", "-q", "-b", "main")
    g(root, "config", "user.email", "test@test.invalid")
    g(root, "config", "user.name", "Test")
    g(root, "config", "commit.gpgsign", "false")
    w(root, "README.md", "a project\n")
    w(root, ".gitignore", f"{T}/*/inbox/*.secret\n")
    g(root, "add", "README.md", ".gitignore")
    g(root, "commit", "-q", "-m", "init")
    return root


def install_guard(root: Path) -> None:
    w(root, ".git/hooks/reflect_privacy_guard.py", GUARD_HOOK)


RECORD_FILES = [
    f"{T}/a/inbox/2026-01-01T00-00-00Z-m.md",
    f"{T}/a/inbox/.consumed/2026-01-01T00-00-00Z-old.md",
    f"{T}/a/.instances/3/inbox/.consumed/2026-01-01T00-00-00Z-n.md",
    f"{T}/a/followup/2026-01-01T00-00-00Z-f.md",
    f"{T}/a/.instances/3/followup/.completed/2026-01-01T00-00-00Z-f.md",
    f"{T}/a/reports/2026-01-01T00-00-00Z-wake.md",
    f"{T}/a/.instances/.routing-log.jsonl",
    f"{T}/a/.instances/.sent-log.jsonl",
    f"{T}/a/interrupt.log",
    f"{T}/a/.instances/3/interrupt.log",
    f"{T}/a/state/decisions.yaml",
    f"{T}/a/state/decisions.jsonl",
    f"{T}/a/.instances/3/state/decisions.yaml",
    f"{T}/a/.instances/3/state/decisions.jsonl",
    "agent/channels/live/a/posts.jsonl",
    "agent/channels/topics/deep/er/posts.jsonl",
]
OTHER_FILES = [
    f"{T}/a/wake.md",
    f"{T}/a/state/other.json",
    f"{T}/a/.instances/3/status.txt",
    f"{T}/a/.instances/.routing-log.jsonl.bak",
    f"{T}/a/screenshots/shot.txt",
    "agent/channels/live/a/meta.json",
    "agent/runtime/state/other.jsonl",
    "agent/projects/p/agent/runtime/tracks/a/inbox/m.md",
    "src/code.py",
    "notes.md",
]


# ---- the record list ------------------------------------------------------

@pytest.mark.parametrize("path", RECORD_FILES + [rc.LOG_REL])
def test_record_list_matches(path):
    assert rc.classify(path) is not None


@pytest.mark.parametrize("path", OTHER_FILES + [
    f"{T}/a/inbox", f"x/{T}/a/inbox/m.md", f"{T}/a/b/inbox/m.md"])
def test_record_list_does_not_match(path):
    assert rc.classify(path) is None


# ---- line 1: only record-list paths ---------------------------------------

def test_round_commits_only_paths_on_the_record_list(repo):
    for rel in RECORD_FILES + OTHER_FILES:
        w(repo, rel)
    before = head(repo)

    rec = rc.run_round(repo)

    assert rec["outcome"] == "committed", rec
    assert head(repo) != before
    assert in_head(repo) == set(RECORD_FILES) | {"README.md", ".gitignore"}
    assert staged(repo) == set()
    untracked = set(g(repo, "status", "--porcelain", "-uall", "-z")
                    .split("\0")) - {""}
    assert untracked == {f"?? {p}" for p in OTHER_FILES} | {f"?? {rc.LOG_REL}"}
    assert rec["files"] == len(RECORD_FILES) and rec["added"] == rec["files"]
    assert rec["commit"] == head(repo)


# ---- lines 2, 5 and 11: the git commands the step runs --------------------

def _record_git_calls(monkeypatch) -> list[tuple[list[str], bytes | None]]:
    calls: list[tuple[list[str], bytes | None]] = []
    real_run = subprocess.run

    def run(argv, *a, **kw):
        calls.append((list(argv), kw.get("input")))
        return real_run(argv, *a, **kw)

    monkeypatch.setattr(rc.subprocess, "run", run)
    return calls


def _sub(argv: list[str]) -> str:
    """The git subcommand of a call the step made."""
    args = [a for a in argv[1:]
            if a not in ("--literal-pathspecs", "--no-optional-locks")]
    return args[0]


def test_step_names_every_path_and_runs_no_forbidden_command(
        repo, monkeypatch):
    """Over a round that commits, a round that fails in the commit hook
    and the round after it: every `git add`, `git commit` and index
    reset takes its paths from a list the step wrote, and the step runs
    none of the commands it must never run."""
    calls = _record_git_calls(monkeypatch)
    w(repo, f"{T}/a/inbox/m1.md")
    w(repo, "src/code.py")
    assert rc.run_round(repo)["outcome"] == "committed"

    hook = w(repo, ".git/hooks/pre-commit", "#!/bin/sh\necho no >&2\nexit 1\n")
    hook.chmod(0o755)
    w(repo, f"{T}/a/inbox/m2.md")
    assert rc.run_round(repo)["outcome"] == "failed"
    hook.unlink()
    assert rc.run_round(repo)["outcome"] == "committed"

    subs = {_sub(argv) for argv, _ in calls}
    assert {"add", "commit", "reset", "status"} <= subs
    assert subs <= {"status", "add", "commit", "reset", "diff", "diff-tree",
                    "rev-parse"}
    for argv, stdin in calls:
        sub = _sub(argv)
        assert "--no-verify" not in argv and "-n" not in argv
        assert "--hard" not in argv
        assert "-A" not in argv and "--all" not in argv
        assert "-a" not in argv and "." not in argv and "-u" not in argv
        if sub in ("add", "commit", "reset"):
            assert "--pathspec-from-file=-" in argv, argv
            assert "--pathspec-file-nul" in argv, argv
            assert "--literal-pathspecs" in argv, argv
            names = [p for p in (stdin or b"").split(b"\0") if p]
            assert names, f"{sub} ran without a path list: {argv}"
            assert all(rc.classify(os.fsdecode(p)) for p in names), names
        if sub == "commit":
            assert "--only" in argv


def test_step_source_holds_no_forbidden_git_command():
    source = Path(rc.__file__).read_text()
    code = "\n".join(line.split("#", 1)[0] for line in source.splitlines())
    for word in ('"push"', '"stash"', '"clean"', '"checkout"', '"restore"',
                 "--no-verify", "--hard", '"-A"', '"--all"', '"-a"'):
        assert word not in code, word


def test_step_does_not_push(repo, tmp_path):
    """The round commits and the remote does not move."""
    remote = tmp_path / "remote.git"
    g(tmp_path, "init", "-q", "--bare", str(remote))
    g(repo, "remote", "add", "origin", str(remote))
    g(repo, "push", "-q", "-u", "origin", "main")
    at_remote = g(remote, "rev-parse", "main").strip()
    w(repo, f"{T}/a/inbox/m.md")

    assert rc.run_round(repo)["outcome"] == "committed"

    assert g(remote, "rev-parse", "main").strip() == at_remote
    assert g(repo, "rev-parse", "origin/main").strip() == at_remote
    assert head(repo) != at_remote


# ---- line 3: what another process staged ----------------------------------

def test_files_another_process_staged_stay_staged_and_uncommitted(repo):
    w(repo, "src/code.py", "v1\n")
    g(repo, "add", "src/code.py")
    g(repo, "commit", "-q", "-m", "code", "--", "src/code.py")
    w(repo, "src/code.py", "v2 staged by a wake\n")
    w(repo, "src/new.py", "new, staged by a wake\n")
    report = f"{T}/a/reports/2026-01-01T00-00-00Z-wake-own.md"
    w(repo, report, "a wake staged its own report\n")
    g(repo, "add", "src/code.py", "src/new.py", report)
    index_before = g(repo, "ls-files", "-s", "--", "src", report)
    w(repo, f"{T}/a/inbox/m.md")

    rec = rc.run_round(repo)

    assert rec["outcome"] == "committed", rec
    assert in_head(repo) >= {f"{T}/a/inbox/m.md"}
    assert staged(repo) == {"src/code.py", "src/new.py", report}
    assert g(repo, "ls-files", "-s", "--", "src", report) == index_before
    assert "src/new.py" not in in_head(repo) and report not in in_head(repo)
    assert g(repo, "show", "HEAD:src/code.py") == "v1\n"
    assert rec["skipped"] == {"staged by another process": 1}


# ---- line 4: files left out -----------------------------------------------

def _left_out_case(repo, rel: str, data, reason: str):
    target = w(repo, rel, data)
    content = target.read_bytes()
    other = f"{T}/a/followup/keep.md"
    w(repo, other)

    rec = rc.run_round(repo)

    assert rec["outcome"] == "committed", rec
    assert other in in_head(repo)
    assert rel not in in_head(repo)
    assert staged(repo) == set()
    assert target.read_bytes() == content
    assert rec["left_out"][reason] == 1, rec["left_out"]
    assert sum(rec["left_out"].values()) == 1
    assert rec["files"] == 1
    plan = rc.scan(repo)
    assert [(p, r) for p, _c, r, _d in plan.left_out] == [(rel, reason)]
    assert rel in rc.format_plan(plan) and reason in rc.format_plan(plan)
    return rec


def test_left_out_ignored(repo):
    _left_out_case(repo, f"{T}/a/inbox/token.secret", "x\n", "ignored")


def test_left_out_binary(repo):
    _left_out_case(repo, f"{T}/a/reports/shot.png",
                   b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR", "binary")


def test_left_out_large(repo):
    _left_out_case(repo, f"{T}/a/reports/big.md",
                   "a" * (rc.LARGE_BYTES + 1), "large")


def test_file_of_exactly_one_mebibyte_is_committed(repo):
    rel = f"{T}/a/reports/edge.md"
    w(repo, rel, "a" * rc.LARGE_BYTES)
    assert rc.run_round(repo)["outcome"] == "committed"
    assert rel in in_head(repo)


def test_left_out_guard(repo):
    install_guard(repo)
    rec = _left_out_case(repo, f"{T}/a/inbox/reply.md",
                         f"From: {NEEDLE}\nhello\n", "guard")
    assert rec["guard_labels"] == {"the originator's email address": 1}
    assert rec["guard"] == "used"
    # The step's own printing names the file and the kind of thing it
    # holds, never the thing.
    assert NEEDLE.lower() not in rc.format_plan(rc.scan(repo)).lower()


def test_guard_tests_the_added_lines_of_a_changed_file(repo):
    """The hook refuses added lines.  A tracked file whose old line
    holds the address is committed when its new lines do not, and left
    out when a new line does."""
    old, new = f"{T}/a/.instances/.routing-log.jsonl", f"{T}/a/.instances/.sent-log.jsonl"
    w(repo, old, f"from {NEEDLE}\n")
    w(repo, new, "clean\n")
    assert rc.run_round(repo)["outcome"] == "committed"     # no hook yet
    install_guard(repo)
    with open(repo / old, "a") as fh:
        fh.write("a clean line\n")
    with open(repo / new, "a") as fh:
        fh.write(f"to {NEEDLE.upper()}\n")

    rec = rc.run_round(repo)

    assert rec["outcome"] == "committed", rec
    assert "a clean line" in g(repo, "show", f"HEAD:{old}")
    assert g(repo, "show", f"HEAD:{new}") == "clean\n"
    assert rec["left_out"]["guard"] == 1
    assert rec["changed"] == 1 and rec["added"] == 1     # added: the log


def test_project_without_the_guard_hook_leaves_nothing_out_for_it(repo):
    rel = f"{T}/a/inbox/reply.md"
    w(repo, rel, f"From: {NEEDLE}\n")
    rec = rc.run_round(repo)
    assert rec["outcome"] == "committed" and rel in in_head(repo)
    assert rec["guard"] == "none" and rec["left_out"]["guard"] == 0


def test_guard_hook_without_a_needles_list_is_reported_unusable(repo):
    w(repo, ".git/hooks/reflect_privacy_guard.py", "x = 1\n")
    w(repo, f"{T}/a/inbox/m.md")
    rec = rc.run_round(repo)
    assert rec["outcome"] == "committed" and rec["guard"] == "unusable"


# ---- line 6: record files are only read -----------------------------------

def _snapshot(root: Path) -> dict[str, tuple[bytes, int]]:
    out = {}
    for path in (root / "agent").rglob("*"):
        rel = str(path.relative_to(root))
        if path.is_file() and rel != rc.LOG_REL:
            out[rel] = (path.read_bytes(), path.stat().st_mtime_ns)
    return out


def test_round_changes_and_deletes_no_record_file(repo):
    install_guard(repo)
    for rel in RECORD_FILES:
        w(repo, rel)
    w(repo, f"{T}/a/inbox/reply.md", f"From: {NEEDLE}\n")
    w(repo, f"{T}/a/reports/shot.png", b"\0\0\0")
    w(repo, f"{T}/a/inbox/token.secret")
    before = _snapshot(repo)

    assert rc.run_round(repo)["outcome"] == "committed"

    assert _snapshot(repo) == before


# ---- line 7: the step's lock ----------------------------------------------

def test_round_that_finds_the_lock_held_does_nothing(repo):
    w(repo, f"{T}/a/inbox/m.md")
    before = head(repo)
    with open(repo / ".git" / "reflect-record-commit.lock", "a") as holder:
        fcntl.flock(holder.fileno(), fcntl.LOCK_EX)

        rec = rc.run_round(repo)

    assert rec["outcome"] == "locked"
    assert head(repo) == before and staged(repo) == set()
    assert log_lines(repo) == []
    assert rc.run_round(repo)["outcome"] == "committed"    # lock released


# ---- lines 8 and 13: the dispatcher start ---------------------------------

def _log_round(root: Path, outcome: str, began_ago: float,
               ended_ago: float | None = None, **more) -> None:
    now = time.time()
    rec = {"outcome": outcome, "began": rc._iso(now - began_ago),
           "ended": rc._iso(now - (began_ago if ended_ago is None
                                   else ended_ago)), **more}
    w(root, rc.LOG_REL, "".join(json.dumps(r) + "\n"
                                 for r in log_lines(root) + [rec]))


def test_no_round_is_due_until_the_log_holds_a_round_that_committed(repo):
    assert rc.due(repo) is False                          # no log
    _log_round(repo, "nothing", 7200)
    _log_round(repo, "failed", 7000, had_work=True)
    assert rc.due(repo) is False


def test_round_is_due_60_minutes_after_one_that_committed_or_found_nothing(
        repo):
    _log_round(repo, "committed", 59 * 60)
    assert rc.due(repo) is False
    (repo / rc.LOG_REL).unlink()
    _log_round(repo, "committed", 60 * 60 + 1)
    assert rc.due(repo) is True
    _log_round(repo, "nothing", 30 * 60)
    assert rc.due(repo) is False


def test_round_is_due_10_minutes_after_one_that_failed(repo):
    _log_round(repo, "committed", 3 * 3600)
    _log_round(repo, "failed", 11 * 60, ended_ago=9 * 60)
    assert rc.due(repo) is False
    (repo / rc.LOG_REL).unlink()
    _log_round(repo, "committed", 3 * 3600)
    _log_round(repo, "failed", 11 * 60, ended_ago=10 * 60 + 1)
    assert rc.due(repo) is True


def test_start_runs_nothing_before_the_first_hand_run_round(
        repo, monkeypatch):
    w(repo, f"{T}/a/inbox/m.md")
    started = []
    monkeypatch.setattr(rc.subprocess, "Popen",
                        lambda *a, **kw: started.append(a))
    assert rc.start_if_due(repo) is False
    assert started == [] and log_lines(repo) == []


def test_dispatcher_does_not_wait_for_the_round(repo, monkeypatch, tmp_path):
    """The start hands the round to a detached process and returns
    while that process is still running."""
    _log_round(repo, "committed", 2 * 3600)
    monkeypatch.setattr(rc, "DISPATCH_LOG", str(tmp_path / "step.log"))
    real_popen = subprocess.Popen
    seen: dict = {}

    def slow_popen(argv, **kw):
        seen.update(argv=argv, kw=kw)
        seen["proc"] = real_popen(["sleep", "30"], **kw)
        return seen["proc"]

    monkeypatch.setattr(rc.subprocess, "Popen", slow_popen)
    from agent.runtime import dispatch

    t0 = time.monotonic()
    assert dispatch._start_record_commit(repo) is True
    elapsed = time.monotonic() - t0

    try:
        assert elapsed < 5, elapsed
        assert seen["proc"].poll() is None, "the round was waited for"
        assert seen["argv"][1:3] == ["-m", "agent.runtime.record_commit"]
        assert seen["kw"]["start_new_session"] is True
        assert seen["kw"]["cwd"] == str(repo)
    finally:
        seen["proc"].kill()


def test_failure_in_the_step_does_not_stop_the_dispatcher_tick(
        repo, monkeypatch, capsys):
    from agent.runtime import dispatch
    _log_round(repo, "committed", 2 * 3600)

    def broken(*a, **kw):
        raise OSError("cannot start")

    monkeypatch.setattr(rc.subprocess, "Popen", broken)
    assert dispatch._start_record_commit(repo) is False     # Popen fails

    monkeypatch.setattr(rc, "start_if_due", broken)
    assert dispatch._start_record_commit(repo) is False     # the step fails
    assert "record-commit launch error" in capsys.readouterr().err

    w(repo, rc.LOG_REL, "not json\n{\"outcome\": 3}\n")
    monkeypatch.undo()
    assert rc.start_if_due(repo) is False                   # a broken log


def test_dispatcher_start_runs_a_round_in_the_given_root(
        repo, monkeypatch, tmp_path):
    """End to end: a due start runs `python -m agent.runtime.record_commit`
    detached, and the round commits in the root it was given."""
    monkeypatch.setattr(rc, "DISPATCH_LOG", str(tmp_path / "step.log"))
    w(repo, f"{T}/a/inbox/m0.md")
    assert rc.run_round(repo)["outcome"] == "committed"     # the hand-run round
    _log_round(repo, "committed", 2 * 3600)
    w(repo, f"{T}/a/inbox/m1.md")

    assert rc.start_if_due(repo) is True

    end = time.monotonic() + 60
    while time.monotonic() < end and len(log_lines(repo)) < 3:
        time.sleep(0.2)
    lines = log_lines(repo)
    assert len(lines) == 3, (tmp_path / "step.log").read_text()
    assert lines[-1]["outcome"] == "committed"
    assert lines[-1]["trigger"] == "dispatch"
    assert f"{T}/a/inbox/m1.md" in in_head(repo)


# ---- line 9: git's index is locked ----------------------------------------

def _fake_clock(monkeypatch, on_sleep=None) -> list[float]:
    """Replace the step's sleep with one that moves a fake clock."""
    sleeps: list[float] = []
    clock = [1000.0]

    def sleep(seconds):
        sleeps.append(seconds)
        clock[0] += seconds
        if on_sleep:
            on_sleep(len(sleeps))

    monkeypatch.setattr(rc.time, "sleep", sleep)
    monkeypatch.setattr(rc.time, "monotonic", lambda: clock[0])
    return sleeps


def test_locked_index_is_retried_for_one_minute_then_the_round_fails(
        repo, monkeypatch):
    rel = f"{T}/a/inbox/m.md"
    w(repo, rel)
    before = head(repo)
    lock = w(repo, ".git/index.lock", "")
    sleeps = _fake_clock(monkeypatch)

    rec = rc.run_round(repo)

    assert rec["outcome"] == "failed" and rec["had_work"] is True
    assert "index" in rec["error"] and "60 seconds" in rec["error"]
    assert sum(sleeps) == rc.INDEX_LOCK_WAIT_SECONDS == 60
    assert len(sleeps) >= 2
    assert head(repo) == before
    lock.unlink()
    assert staged(repo) == set() and rel not in in_head(repo)
    assert log_lines(repo)[-1]["outcome"] == "failed"


def test_index_lock_released_within_the_minute_lets_the_round_commit(
        repo, monkeypatch):
    rel = f"{T}/a/inbox/m.md"
    w(repo, rel)
    lock = w(repo, ".git/index.lock", "")
    sleeps = _fake_clock(
        monkeypatch, on_sleep=lambda n: lock.unlink() if n == 3 else None)

    rec = rc.run_round(repo)

    assert rec["outcome"] == "committed", rec
    assert len(sleeps) == 3 and rel in in_head(repo)


# ---- line 10: the message after three stuck rounds ------------------------

def _alerts(root: Path) -> list[Path]:
    return sorted((root / T / "originator" / "inbox").glob(
        "*-record-commit-failing.md"))


def _refusing_hook(root: Path) -> Path:
    hook = w(root, ".git/hooks/pre-commit",
             "#!/bin/sh\necho 'refused by the test hook' >&2\nexit 1\n")
    hook.chmod(0o755)
    return hook


def test_three_stuck_rounds_write_one_message_to_the_originator(repo):
    hook = _refusing_hook(repo)
    w(repo, f"{T}/a/inbox/m.md")

    first, second = rc.run_round(repo), rc.run_round(repo)
    assert first["outcome"] == second["outcome"] == "failed"
    assert _alerts(repo) == [] and staged(repo) == set()

    third = rc.run_round(repo)
    assert third["outcome"] == "failed" and third["alerted"] is True
    (message,) = _alerts(repo)
    text = message.read_text()
    assert text.startswith("---\nfrom: substrate\nto: originator\n")
    assert "refused by the test hook" in text

    fourth = rc.run_round(repo)
    assert fourth["outcome"] == "failed" and fourth["alerted"] is False
    assert len(_alerts(repo)) == 1, "a second message before any commit"

    hook.unlink()
    assert rc.run_round(repo)["outcome"] == "committed"
    _refusing_hook(repo)
    w(repo, f"{T}/a/inbox/m2.md")
    time.sleep(1.1)                 # the message's name holds the second
    for _ in range(3):
        assert rc.run_round(repo)["outcome"] == "failed"
    assert len(_alerts(repo)) == 2, "no message for the row after a commit"


def test_round_with_nothing_to_commit_ends_the_row():
    stuck = {"outcome": "failed", "had_work": True}
    nothing = {"outcome": "nothing", "had_work": False}
    assert rc._alert_due([stuck, stuck], dict(stuck)) is True
    assert rc._alert_due([stuck, nothing, stuck], dict(stuck)) is False
    assert rc._alert_due([stuck, stuck, {**stuck, "alerted": True}],
                         dict(stuck)) is False
    committed = {"outcome": "committed", "had_work": True}
    assert rc._alert_due([{**stuck, "alerted": True}, committed, stuck, stuck],
                         dict(stuck)) is True


# ---- line 12: the project root, and no agent/projects links ---------------

def test_round_does_not_follow_links_into_another_repository(repo, tmp_path):
    other = tmp_path / "other"
    other.mkdir()
    g(other, "init", "-q", "-b", "main")
    g(other, "config", "user.email", "o@test.invalid")
    g(other, "config", "user.name", "Other")
    w(other, "README.md")
    g(other, "add", "README.md")
    g(other, "commit", "-q", "-m", "init")
    w(other, f"{T}/b/inbox/theirs.md")
    other_head = head(other)
    (repo / "agent/projects").mkdir(parents=True)
    (repo / "agent/projects/other").symlink_to(other)
    (repo / T).mkdir(parents=True)
    (repo / T / "b").symlink_to(other / T / "b")
    w(repo, f"{T}/a/inbox/mine.md")

    rec = rc.run_round(repo)

    assert rec["outcome"] == "committed" and rec["files"] == 1
    assert in_head(repo) == {"README.md", ".gitignore", f"{T}/a/inbox/mine.md"}
    assert head(other) == other_head
    assert f"?? {T}/b/inbox/theirs.md" in g(other, "status", "--porcelain", "-uall")


# ---- line 14: the log-only round ------------------------------------------

def test_round_whose_only_uncommitted_record_path_is_the_log_commits_nothing(
        repo):
    w(repo, f"{T}/a/inbox/m.md")
    assert rc.run_round(repo)["outcome"] == "committed"
    after_first = head(repo)
    assert rc.LOG_REL not in in_head(repo)

    second = rc.run_round(repo)

    assert second["outcome"] == "nothing" and second["had_work"] is False
    assert head(repo) == after_first and staged(repo) == set()
    assert len(log_lines(repo)) == 2

    w(repo, f"{T}/a/inbox/m2.md")
    assert rc.run_round(repo)["outcome"] == "committed"
    assert rc.LOG_REL in in_head(repo)
    assert len(g(repo, "show", f"HEAD:{rc.LOG_REL}").splitlines()) == 2


# ---- line 15: the commit message ------------------------------------------

def test_commit_message_gives_time_counts_and_no_left_out_name(
        repo, monkeypatch):
    monkeypatch.setenv("GIT_AUTHOR_NAME", "some-track")
    monkeypatch.setenv("GIT_COMMITTER_NAME", "some-track")
    monkeypatch.setenv("REFLECT_TRACK", "some-track")
    w(repo, f"{T}/a/inbox/m1.md")
    w(repo, f"{T}/a/inbox/m2.md")
    w(repo, f"{T}/a/reports/r.md")
    w(repo, f"{T}/a/reports/secret-shot.png", b"\0\0")

    assert rc.run_round(repo)["outcome"] == "committed"

    message = g(repo, "log", "-1", "--format=%B")
    subject, _, body = message.partition("\n")
    import re
    assert re.fullmatch(
        r"record: \d{4}-\d\d-\d\dT\d\d:\d\dZ, 3 files", subject), subject
    assert re.search(r"^Inbox mail +2 +0 +0$", body, re.M), body
    assert re.search(r"^Wake reports +1 +0 +0$", body, re.M), body
    assert re.search(r"^Total +3 +0 +0$", body, re.M), body
    assert "Left out, by reason: ignored 0, binary 1, large 0, guard 0." in body
    assert "secret-shot" not in message
    assert g(repo, "log", "-1", "--format=%an|%cn").strip() == "substrate|substrate"


# ---- line 16: added, changed and deleted ----------------------------------

def test_added_changed_and_deleted_paths_are_all_committed(repo):
    mail = f"{T}/a/inbox/2026-01-01T00-00-00Z-m.md"
    consumed = f"{T}/a/inbox/.consumed/2026-01-01T00-00-00Z-m.md"
    routing = f"{T}/a/.instances/.routing-log.jsonl"
    w(repo, mail, "a message\n")
    w(repo, routing, "{\"n\": 1}\n")
    assert rc.run_round(repo)["outcome"] == "committed"

    (repo / consumed).parent.mkdir()
    (repo / mail).rename(repo / consumed)           # the wake read its mail
    with open(repo / routing, "a") as fh:
        fh.write("{\"n\": 2}\n")
    rec = rc.run_round(repo)

    assert rec["outcome"] == "committed", rec
    assert mail not in in_head(repo) and consumed in in_head(repo)
    assert g(repo, "show", f"HEAD:{routing}").count("\n") == 2
    assert rec["by_class"]["inbox"] == {"added": 1, "changed": 0, "deleted": 1}
    assert rec["by_class"]["routing-log"]["changed"] == 1
    left = g(repo, "status", "--porcelain", "-uall").splitlines()
    assert left == [f"?? {rc.LOG_REL}"] or left == [f" M {rc.LOG_REL}"]


# ---- the round's own staging ----------------------------------------------

def test_file_removed_after_the_listing_does_not_fail_the_round(
        repo, monkeypatch):
    gone, kept = f"{T}/a/inbox/gone.md", f"{T}/a/inbox/kept.md"
    w(repo, gone)
    w(repo, kept)
    real_scan = rc.scan

    def scan_then_remove(root):
        plan = real_scan(root)
        (repo / gone).unlink()
        return plan

    monkeypatch.setattr(rc, "scan", scan_then_remove)
    rec = rc.run_round(repo)
    assert rec["outcome"] == "committed" and rec["files"] == 1
    assert kept in in_head(repo) and gone not in in_head(repo)


def _remove_before(monkeypatch, repo, rel: str, when) -> None:
    """Remove rel from the working tree right before the first git call
    of the step for which when(args) is true."""
    real_git = rc._git
    done = []

    def git(root, *args, **kw):
        if not done and when(args):
            done.append(1)
            (repo / rel).unlink()
        return real_git(root, *args, **kw)

    monkeypatch.setattr(rc, "_git", git)


def test_file_removed_after_staging_is_not_counted(repo, monkeypatch):
    """A message consumed between the step's `git add` and its commit
    is not in the commit and not in the subject's count."""
    gone, kept = f"{T}/a/inbox/gone.md", f"{T}/a/inbox/kept.md"
    w(repo, gone)
    w(repo, kept)
    _remove_before(monkeypatch, repo, gone,
                   lambda args: args[:2] == ("diff", "--cached"))

    rec = rc.run_round(repo)

    assert rec["outcome"] == "committed" and rec["files"] == 1
    assert g(repo, "log", "-1", "--format=%s").strip().endswith(", 1 file")
    assert kept in in_head(repo) and gone not in in_head(repo)
    assert staged(repo) == set() and "subject_files" not in rec


def test_log_gives_what_the_commit_holds(repo, monkeypatch):
    """A file removed in the moment before git reads the paths again:
    the subject was already written with the higher count, and the log
    line gives the commit's own count and keeps the subject's."""
    gone, kept = f"{T}/a/inbox/gone.md", f"{T}/a/inbox/kept.md"
    w(repo, gone)
    w(repo, kept)
    _remove_before(monkeypatch, repo, gone,
                   lambda args: args[:1] == ("commit",))

    rec = rc.run_round(repo)

    assert rec["outcome"] == "committed"
    assert rec["files"] == 1 and rec["added"] == 1
    assert rec["subject_files"] == 2
    assert rec["by_class"]["inbox"] == {"added": 1, "changed": 0, "deleted": 0}
    assert rec["commit"] == head(repo)
    assert kept in in_head(repo) and gone not in in_head(repo)
    assert staged(repo) == set()


def test_commit_hash_is_the_steps_own_commit(repo, monkeypatch):
    """Another process commits right after the step's commit: the log
    still names the step's commit, not HEAD."""
    w(repo, f"{T}/a/inbox/m.md")
    w(repo, "src/code.py")
    real_git = rc._git

    def git(root, *args, **kw):
        proc = real_git(root, *args, **kw)
        if args[:1] == ("commit",):
            g(repo, "add", "src/code.py")
            g(repo, "commit", "-q", "-m", "a wake's commit", "--", "src/code.py")
        return proc

    monkeypatch.setattr(rc, "_git", git)
    rec = rc.run_round(repo)

    assert rec["outcome"] == "committed" and rec["files"] == 1
    assert rec["commit"] == g(repo, "rev-parse", "HEAD~1").strip()
    assert g(repo, "log", "-1", "--format=%s", rec["commit"]).startswith("record: ")


def test_paths_left_staged_by_a_killed_round_are_committed_by_the_next(repo):
    rel = f"{T}/a/inbox/m.md"
    w(repo, rel)
    g(repo, "add", rel)                             # the killed round's add
    (repo / ".git" / "reflect-record-commit.staged").write_bytes(
        rel.encode() + b"\0")

    rec = rc.run_round(repo)

    assert rec["outcome"] == "committed" and rel in in_head(repo)
    assert not (repo / ".git" / "reflect-record-commit.staged").exists()


def test_failed_round_leaves_nothing_staged(repo):
    _refusing_hook(repo)
    rel = f"{T}/a/inbox/m.md"
    w(repo, rel, "kept\n")
    rec = rc.run_round(repo)
    assert rec["outcome"] == "failed" and "refused by the test hook" in rec["error"]
    assert staged(repo) == set() and (repo / rel).read_text() == "kept\n"
    assert g(repo, "status", "--porcelain", "-uall", "--", rel) == f"?? {rel}\n"


# ---- line 14 of section 5: a path that is gone when the step stages it ----

# The message of the first round the dispatcher started (11:26:02Z on
# 2026-12-17), as the step's log has it after "git add failed: ".
HELD = (f"{T}/reflect-worker/inbox/.routing-hold/"
        "2026-12-17T13-35-00Z-go-search-aria-combobox.md")
LOG_MESSAGE = (f"fatal: unable to stat '{HELD}': "
               "No such file or directory\n").encode()


def _failing_add(monkeypatch, message: bytes, *, times: int = 1,
                 before=None) -> list[list[str]]:
    """Make the step's first `times` runs of `git add` fail with message
    and stage nothing, as git does when a named file is gone.  before(n)
    runs first, n counting from 1.  Returns the path list of every
    `git add` the step ran."""
    real_git = rc._git
    adds: list[list[str]] = []

    def git(root, *args, **kw):
        if args[:1] != ("add",):
            return real_git(root, *args, **kw)
        adds.append([os.fsdecode(p)
                     for p in (kw.get("stdin") or b"").split(b"\0") if p])
        if len(adds) > times:
            return real_git(root, *args, **kw)
        if before:
            before(len(adds))
        return subprocess.CompletedProcess(args, 128, b"", message)

    monkeypatch.setattr(rc, "_git", git)
    return adds


def _in_commit(root: Path, sha: str) -> dict[str, str]:
    """path -> A, M or D for the files commit sha holds."""
    out = g(root, "show", "--format=", "--name-status", "--no-renames",
            "-z", sha).split("\0")
    return dict(zip(out[1::2], out[0::2]))


def _untracked_file_gone_at_staging(repo, monkeypatch, message: bytes):
    kept, routing = f"{T}/a/inbox/kept.md", f"{T}/a/.instances/.routing-log.jsonl"
    w(repo, routing, "{\"n\": 1}\n")
    assert rc.run_round(repo)["outcome"] == "committed"
    w(repo, HELD, "a held message\n")
    w(repo, kept)
    with open(repo / routing, "a") as fh:
        fh.write("{\"n\": 2}\n")
    adds = _failing_add(monkeypatch, message,
                        before=lambda n: (repo / HELD).unlink())

    rec = rc.run_round(repo)

    assert rec["outcome"] == "committed", rec
    held = _in_commit(repo, rec["commit"])
    assert held == {kept: "A", routing: "M", rc.LOG_REL: "A"}
    assert HELD not in in_head(repo) and not (repo / HELD).exists()
    assert (rec["files"], rec["added"], rec["changed"], rec["deleted"]) \
        == (3, 2, 1, 0)
    assert rec["by_class"]["inbox"] == {"added": 1, "changed": 0, "deleted": 0}
    assert rec["by_class"]["routing-log"]["changed"] == 1
    assert g(repo, "log", "-1", "--format=%s").strip().endswith(", 3 files")
    assert "subject_files" not in rec
    assert len(adds) == 2 and HELD in adds[0] and HELD not in adds[1]
    assert rec["staging"] == {"git_add_runs": 2, "gone_left_out": 1,
                              "gone_deleted": 0}
    assert staged(repo) == set()
    assert log_lines(repo)[-1]["outcome"] == "committed"


def test_untracked_file_gone_at_staging_with_the_message_from_the_log(
        repo, monkeypatch):
    """The first dispatcher round's failure, word for word: the round
    commits the other paths and leaves the gone one out."""
    _untracked_file_gone_at_staging(repo, monkeypatch, LOG_MESSAGE)


def test_untracked_file_gone_at_staging_with_a_message_the_step_has_no_pattern_for(
        repo, monkeypatch):
    """The step decides from what is on disk, not from git's wording."""
    message = b"fatal: git has never printed this sentence about a file\n"
    assert not re.search(rb"stat|pathspec|index file|No such", message)
    _untracked_file_gone_at_staging(repo, monkeypatch, message)


@pytest.mark.parametrize("message", [
    f"fatal: pathspec '{HELD}' did not match any files\n".encode(),
    (f"error: open(\"{HELD}\"): No such file or directory\n"
     f"error: unable to index file '{HELD}'\n"
     "fatal: adding files failed\n").encode(),
], ids=["pathspec-did-not-match", "open-failed"])
def test_untracked_file_gone_at_staging_with_gits_other_messages(
        repo, monkeypatch, message):
    _untracked_file_gone_at_staging(repo, monkeypatch, message)


def test_several_files_gone_after_the_listing_cost_one_more_git_add(
        repo, monkeypatch):
    """Real git, no made-up message: five listed files are removed
    before `git add` runs.  All five are dropped after one failure."""
    kept = f"{T}/a/inbox/kept.md"
    gone = [f"{T}/a/inbox/gone{i}.md" for i in range(5)]
    w(repo, kept)
    for rel in gone:
        w(repo, rel)
    real_scan = rc.scan

    def scan_then_remove(root):
        plan = real_scan(root)
        for rel in gone:
            (repo / rel).unlink()
        return plan

    monkeypatch.setattr(rc, "scan", scan_then_remove)
    adds = _failing_add(monkeypatch, b"", times=0)

    rec = rc.run_round(repo)

    assert rec["outcome"] == "committed" and rec["files"] == 1
    assert _in_commit(repo, rec["commit"]) == {kept: "A"}
    assert len(adds) == 2 and adds[1] == [kept]
    assert rec["staging"] == {"git_add_runs": 2, "gone_left_out": 5,
                              "gone_deleted": 0}


def test_file_removed_while_the_listing_reads_it_does_not_fail_the_round(
        repo, monkeypatch):
    """A message consumed after the step read its size and before the
    step opened it: it is left out, and the round commits the rest."""
    gone, kept = f"{T}/a/inbox/gone.md", f"{T}/a/inbox/kept.md"
    w(repo, gone)
    w(repo, kept)
    real_lstat = os.lstat

    def lstat(path, *a, **kw):
        st = real_lstat(path, *a, **kw)
        if str(path) == str(repo / gone):
            os.unlink(path)
        return st

    monkeypatch.setattr(rc.os, "lstat", lstat)
    rec = rc.run_round(repo)

    assert rec["outcome"] == "committed", rec
    assert _in_commit(repo, rec["commit"]) == {kept: "A"}
    assert rec["files"] == 1 and "staging" not in rec


def _tracked_changed_file(repo) -> tuple[str, str]:
    """A committed record file with an uncommitted change, and a new
    file beside it."""
    tracked, kept = f"{T}/a/inbox/tracked.md", f"{T}/a/inbox/kept.md"
    w(repo, tracked, "first\n")
    assert rc.run_round(repo)["outcome"] == "committed"
    w(repo, tracked, "first\nsecond\n")
    w(repo, kept)
    assert tracked in in_head(repo)
    return tracked, kept


def test_tracked_file_gone_at_staging_is_committed_as_a_deletion(
        repo, monkeypatch):
    tracked, kept = _tracked_changed_file(repo)
    message = (f"fatal: unable to stat '{tracked}': "
               "No such file or directory\n").encode()
    adds = _failing_add(monkeypatch, message,
                        before=lambda n: (repo / tracked).unlink())

    rec = rc.run_round(repo)

    assert rec["outcome"] == "committed", rec
    assert _in_commit(repo, rec["commit"]) == {
        tracked: "D", kept: "A", rc.LOG_REL: "A"}
    assert tracked not in in_head(repo) and kept in in_head(repo)
    assert (rec["files"], rec["added"], rec["changed"], rec["deleted"]) \
        == (3, 2, 0, 1)
    assert rec["by_class"]["inbox"] == {"added": 1, "changed": 0, "deleted": 1}
    assert len(adds) == 2 and tracked in adds[1]    # it stays on the list
    assert rec["staging"] == {"git_add_runs": 2, "gone_left_out": 0,
                              "gone_deleted": 1}
    assert staged(repo) == set()


def test_tracked_file_removed_right_before_git_add_is_committed_as_a_deletion(
        repo, monkeypatch):
    """Real git: a tracked file that is gone before git looks at it is
    no error; `git add` stages its deletion."""
    tracked, kept = _tracked_changed_file(repo)
    _remove_before(monkeypatch, repo, tracked,
                   lambda args: args[:1] == ("add",))

    rec = rc.run_round(repo)

    assert rec["outcome"] == "committed", rec
    held = _in_commit(repo, rec["commit"])
    assert held[tracked] == "D" and held[kept] == "A"
    assert rec["deleted"] == 1 and "staging" not in rec


def test_git_add_that_fails_with_no_path_gone_fails_the_round(
        repo, monkeypatch):
    """A real failure is not hidden: the round fails with git's message.
    A deletion the round already lists is not taken for a path that
    went missing."""
    tracked, kept = _tracked_changed_file(repo)
    old = f"{T}/a/inbox/old.md"
    w(repo, old)
    assert rc.run_round(repo)["outcome"] == "committed"
    (repo / old).unlink()                           # a listed deletion
    w(repo, tracked, "first\nthird\n")
    before = head(repo)
    message = b"error: insufficient permission for adding an object to " \
              b"repository database .git/objects\nfatal: adding files failed\n"
    sleeps = _fake_clock(monkeypatch)
    adds = _failing_add(monkeypatch, message, times=10 ** 6)

    rec = rc.run_round(repo)

    assert rec["outcome"] == "failed" and rec["had_work"] is True
    assert rec["error"] == "git add failed: " + message.decode().strip()
    assert len(adds) == 1 + rc.STAGE_SAME_AGAIN_TRIES == 3
    assert adds[0] == adds[1] == adds[2] and old in adds[0]
    assert sleeps == [rc.STAGE_SAME_AGAIN_PAUSE_SECONDS] * 2
    assert rec["staging"] == {"git_add_runs": 3, "gone_left_out": 0,
                              "gone_deleted": 0}
    assert head(repo) == before and staged(repo) == set()
    assert (repo / kept).exists() and (repo / tracked).exists()
    assert log_lines(repo)[-1]["outcome"] == "failed"


def test_file_away_for_a_moment_and_back_is_committed(repo, monkeypatch):
    """The routing pass renames a held message away and back within a
    moment.  `git add` fails on it; when the step looks, the file is
    there again.  The same `git add` is run again and the round
    commits, the held message included."""
    kept = f"{T}/a/inbox/kept.md"
    w(repo, HELD, "a held message\n")
    w(repo, kept)
    sleeps = _fake_clock(monkeypatch)
    adds = _failing_add(monkeypatch, LOG_MESSAGE)

    rec = rc.run_round(repo)

    assert rec["outcome"] == "committed", rec
    assert _in_commit(repo, rec["commit"]) == {HELD: "A", kept: "A"}
    assert len(adds) == 2 and adds[0] == adds[1]
    assert sleeps == [rc.STAGE_SAME_AGAIN_PAUSE_SECONDS]
    assert rec["staging"] == {"git_add_runs": 2, "gone_left_out": 0,
                              "gone_deleted": 0}


def test_step_gives_up_after_50_runs_of_git_add(repo, monkeypatch):
    """Files keep going away, one per `git add`: the round fails after
    STAGE_TRIES runs and leaves nothing staged."""
    files = [f"{T}/a/inbox/m{i:02d}.md" for i in range(60)]
    for rel in files:
        w(repo, rel)
    before = head(repo)
    message = b"fatal: unable to stat 'somewhere': No such file or directory\n"
    adds = _failing_add(monkeypatch, message, times=10 ** 6,
                        before=lambda n: (repo / files[n - 1]).unlink())

    rec = rc.run_round(repo)

    assert rc.STAGE_TRIES == 50 and len(adds) == 50
    assert [len(a) for a in adds] == list(range(60, 10, -1))
    assert rec["outcome"] == "failed"
    assert "50 times" in rec["error"] and "unable to stat" in rec["error"]
    assert rec["staging"]["git_add_runs"] == 50
    assert rec["staging"]["gone_left_out"] == 49
    assert head(repo) == before and staged(repo) == set()


# ---- the commands ---------------------------------------------------------

def test_dry_run_and_status_change_nothing(repo, capsys):
    from agent.cli.record import cmd_record_commit, cmd_record_status
    w(repo, f"{T}/a/inbox/m.md")
    w(repo, f"{T}/a/reports/shot.png", b"\0")
    before = head(repo)

    assert cmd_record_commit(root=str(repo), dry_run=True, paths=True) == 0
    dry = capsys.readouterr().out
    assert cmd_record_status(root=str(repo)) == 0
    status = capsys.readouterr().out

    assert "would commit 1 file(s)" in dry and "would commit 1 file(s)" in status
    assert f"added   {T}/a/inbox/m.md" in dry
    assert f"binary  {T}/a/reports/shot.png" in status
    assert head(repo) == before and staged(repo) == set()
    assert not (repo / rc.LOG_REL).exists()
    assert not (repo / ".git" / "reflect-record-commit.lock").exists()

    assert cmd_record_commit(root=str(repo)) == 0
    assert "record commit" in capsys.readouterr().out
    assert f"{T}/a/inbox/m.md" in in_head(repo)

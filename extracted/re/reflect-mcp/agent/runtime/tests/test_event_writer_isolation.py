# @scry.entry
# id: code.test-event-writer-isolation~32423745
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "topic:testing"
#   - "testing"
#   - "topic:test-isolation"
#   - "test-isolation"
#   - "topic:event-log"
#   - "event-log"
#   - "topic:conftest"
#   - "conftest"
#   - "scope:reflect-worker"
#   - "reflect-worker"
# summary: >
#   Tests that the root conftest.py keeps every test run out of the
#   event log of the checkout it runs in. (1) emit_event() with no
#   runtime_root= writes its line to a temporary event log (the
#   event_log_root fixture) and not to the checkout's
#   agent/runtime/events/. (2) A root set to the checkout by
#   set_runtime_root(), as agent/cli/ops/track.py does, is replaced by
#   the temporary root; a root under tmp is kept. (3) The audit hook
#   refuses open-for-write, mkdir, symlink, rename and remove on the
#   checkout's event log and on an agent/runtime/events outside tmp,
#   and records each for the fixture that fails the test. (4) A child
#   process inherits REFLECT_EVENTS_ROOT and writes there; with the
#   variable unset the writer's default root is the folder events.py is
#   in, as before. (5) The fixture is set up for every test in the
#   three test folders. Also: test events in live log, fake events,
#   pytest writes events.jsonl, event_log_root, REFLECT_EVENTS_ROOT,
#   refused_event_log_writes, _runtime_root, set_runtime_root, temporary
#   event folder, track named target, test-track events.
# rationale: >
#   Before 2026-12-17 a test that reached emit_event() appended to the
#   event log of the checkout it ran in; the live log holds events of
#   tracks named target, T and test-track that no wake wrote. These
#   tests fail when the fixture, the hook or the variable is taken out.
# applies: >
#   changing the event log guard in the root conftest, changing
#   _runtime_root in agent/runtime/events.py, writing a test that reads
#   the events its code emitted, reading a test failure that says a
#   test tried to write an event log outside tmp
# seeded_questions:
#   - "Where are the tests for the event log guard?"
#   - "How does a test read the events its code emitted?"
#   - "Do tests write to agent/runtime/events?"
#   - "test_event_writer_isolation"
#   - "REFLECT_EVENTS_ROOT test"
#   - "event_log_root fixture"
# implements: ["lesson.event-log-holds-events-written-by-test-runs~a19c09f6"]
# @scry.entry.end
"""No test run writes the event log of the checkout it runs in.

A test's events go to a temporary event log; the checkout's
agent/runtime/events/ folder and agent/runtime/events.jsonl symlink are
never written by a pytest run.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from agent.runtime import events
from agent.runtime.events import emit_event, set_runtime_root

REPO = Path(__file__).resolve().parents[3]
CHECKOUT_RUNTIME = REPO / "agent" / "runtime"
CHECKOUT_EVENTS = CHECKOUT_RUNTIME / "events"
CHECKOUT_LINK = CHECKOUT_RUNTIME / "events.jsonl"
TEMP_ROOT = Path(os.path.realpath(tempfile.gettempdir()))
TRACK = "event-writer-isolation-test"


def _events_in(runtime_root: Path) -> list[dict]:
    """Every event in the event log of one runtime root."""
    out = []
    for day in sorted((runtime_root / "events").glob("*.jsonl")):
        out += [json.loads(line) for line in day.read_text().splitlines()]
    return out


def _checkout_log_sizes() -> dict[str, int]:
    """The size of each day file of the checkout's log.  In a fresh
    worktree there is none.  The live checkout's log is gigabytes, so a
    test reads only what was added to it while the test ran."""
    if not CHECKOUT_EVENTS.is_dir():
        return {}
    return {p.name: p.stat().st_size for p in CHECKOUT_EVENTS.glob("*.jsonl")}


def _checkout_log_added(before: dict[str, int]) -> str:
    """The text added to the checkout's log since `before` was taken.
    In the live checkout real wakes add to it while the tests run; what
    they add is read too, and is small."""
    added = []
    for name, size in _checkout_log_sizes().items():
        start = before.get(name, 0)
        if size > start:
            with open(CHECKOUT_EVENTS / name, "rb") as fh:
                fh.seek(start)
                added.append(fh.read().decode("utf-8", "replace"))
    return "".join(added)


def _checkout_state() -> tuple[bool, bool]:
    return CHECKOUT_EVENTS.exists(), CHECKOUT_LINK.is_symlink()


def _is_checkout_log_path(path: str) -> bool:
    return (path in (str(CHECKOUT_EVENTS), str(CHECKOUT_LINK))
            or Path(path).parent == CHECKOUT_EVENTS)


def _require_the_guard(refused: list) -> None:
    """Stop the test unless the guard refuses writes to the checkout's log.

    The guard's own tests try writes that would change the checkout's log
    if the guard let them through: in a checkout that holds a log (the
    live one) a test with the guard taken out would add a day file or an
    event to it.  So first try a write that changes nothing either way,
    the removal of a file that does not exist, and fail here if the
    guard did not refuse it."""
    probe = CHECKOUT_EVENTS / "no-such-day-file.jsonl"
    try:
        os.remove(probe)
    except PermissionError:
        pass
    except FileNotFoundError:
        pytest.fail("the event log guard is not installed: os.remove of "
                    f"{probe} was not refused; the writes this test would "
                    "try next would change the checkout's log")
    assert refused and refused[-1][0] == str(probe)
    refused.pop()


# ── the temporary root ───────────────────────────────────────────────

def test_emit_event_without_a_root_writes_under_tmp(event_log_root):
    """The architect's case: emit_event() with no runtime_root=."""
    before = _checkout_state()
    sizes = _checkout_log_sizes()
    event_id = emit_event("test.isolation", track=TRACK, wake_id="w",
                          payload={"n": 1})

    assert TEMP_ROOT in event_log_root.resolve().parents
    written = _events_in(event_log_root)
    assert [e["id"] for e in written] == [event_id]
    assert written[0]["track"] == TRACK
    assert (event_log_root / "events.jsonl").is_symlink()
    assert event_id not in _checkout_log_added(sizes)
    assert _checkout_state() == before


def test_each_test_gets_a_root_with_no_events(event_log_root):
    """The root is this test's own: the event of the test above is not
    in it, and the folder is not made until an event is written."""
    assert not event_log_root.exists()


def test_a_root_set_to_the_checkout_is_replaced(event_log_root):
    """agent/cli/ops/track.py sets the root to <project root>/agent/runtime
    before it emits.  Under pytest the project root is this checkout
    unless the test named another."""
    before = _checkout_state()
    sizes = _checkout_log_sizes()
    set_runtime_root(CHECKOUT_RUNTIME)
    event_id = emit_event("test.isolation", track=TRACK, wake_id="w",
                          payload={})
    assert [e["id"] for e in _events_in(event_log_root)] == [event_id]
    assert event_id not in _checkout_log_added(sizes)
    assert _checkout_state() == before


def test_a_root_cleared_by_a_test_is_replaced(event_log_root):
    """A test that ends with set_runtime_root(None) leaves the writer on
    its default; that default is not the checkout either."""
    sizes = _checkout_log_sizes()
    set_runtime_root(None)  # type: ignore[arg-type]
    event_id = emit_event("test.isolation", track=TRACK, wake_id="w",
                          payload={})
    assert event_id not in _checkout_log_added(sizes)
    assert TEMP_ROOT in events._runtime_root().resolve().parents


def test_a_root_set_under_tmp_is_kept(tmp_path, event_log_root):
    set_runtime_root(tmp_path)
    event_id = emit_event("test.isolation", track=TRACK, wake_id="w",
                          payload={})
    assert [e["id"] for e in _events_in(tmp_path)] == [event_id]
    assert not event_log_root.exists()


def test_a_runtime_root_argument_under_tmp_is_kept(tmp_path, event_log_root):
    event_id = emit_event("test.isolation", track=TRACK, wake_id="w",
                          payload={}, runtime_root=tmp_path)
    assert [e["id"] for e in _events_in(tmp_path)] == [event_id]
    assert not event_log_root.exists()


# ── the guard ────────────────────────────────────────────────────────

def test_guard_refuses_writes_to_the_checkout_log(tmp_path,
                                                 refused_event_log_writes):
    _require_the_guard(refused_event_log_writes)
    before = _checkout_state()
    sizes = _checkout_log_sizes()
    day = CHECKOUT_EVENTS / "2099-01-01.jsonl"
    with pytest.raises(PermissionError, match="event log"):
        os.mkdir(CHECKOUT_EVENTS)
    if CHECKOUT_EVENTS.is_dir():
        # Path.mkdir(exist_ok=True) swallows the refusal when the folder
        # is there (the live checkout); the hook still records it.
        CHECKOUT_EVENTS.mkdir(parents=True, exist_ok=True)
    else:
        with pytest.raises(PermissionError):
            CHECKOUT_EVENTS.mkdir(parents=True, exist_ok=True)
    with pytest.raises(PermissionError):
        open(day, "a")
    with pytest.raises(PermissionError):
        day.touch()
    with pytest.raises(PermissionError):
        os.symlink(Path("events") / day.name, CHECKOUT_LINK)
    source = tmp_path / "day.jsonl"
    source.write_text("{}\n")
    with pytest.raises(PermissionError):
        os.replace(source, day)
    with pytest.raises(PermissionError):
        os.remove(day)

    assert not day.exists() and source.exists()
    assert _checkout_state() == before
    assert "{}\n" not in _checkout_log_added(sizes).splitlines(True)
    assert [path for path, _stack in refused_event_log_writes] == [
        str(CHECKOUT_EVENTS), str(CHECKOUT_EVENTS), str(day), str(day),
        str(CHECKOUT_LINK), str(day), str(day)]
    assert ("test_guard_refuses_writes_to_the_checkout_log"
            in refused_event_log_writes[0][1])
    refused_event_log_writes.clear()    # reported here, so the test passes


def test_guard_stops_emit_event_given_the_checkout_root(
        capsys, refused_event_log_writes):
    """A runtime_root= argument is not replaced by the fixture.  The
    hook refuses the write, emit_event() reports it and does not raise,
    and the fixture would fail this test for it.

    Where the folder is missing (a fresh worktree) the writer stops at
    its mkdir.  Where it is there (the live checkout) Path.mkdir swallows
    the refusal and the writer goes on to the day file and the symlink,
    which are refused too; which of them it reaches depends on what the
    log holds, so the test checks only the first and that every one is
    in the checkout's log."""
    _require_the_guard(refused_event_log_writes)
    before = _checkout_state()
    sizes = _checkout_log_sizes()
    event_id = emit_event("test.isolation", track=TRACK, wake_id="w",
                          payload={}, runtime_root=CHECKOUT_RUNTIME)
    assert event_id not in _checkout_log_added(sizes)
    assert _checkout_state() == before
    refused = [path for path, _stack in refused_event_log_writes]
    assert refused[:1] == [str(CHECKOUT_EVENTS)]
    assert all(_is_checkout_log_path(path) for path in refused), refused
    if not before[0]:
        assert refused == [str(CHECKOUT_EVENTS)]
    assert "tried to write the event log" in capsys.readouterr().err
    refused_event_log_writes.clear()


def test_guard_refuses_another_runtime_folder_outside_tmp(
        refused_event_log_writes):
    """Another project root, for example the live one named by
    REFLECT_PROJECT, is as wrong a place as this checkout."""
    target = "/no-such-root/agent/runtime/events/2099-01-01.jsonl"
    with pytest.raises(PermissionError):
        open(target, "a")
    assert [path for path, _stack in refused_event_log_writes] == [target]
    refused_event_log_writes.clear()


def test_guard_allows_tmp_reads_and_other_names(tmp_path,
                                                refused_event_log_writes):
    runtime = tmp_path / "agent" / "runtime"
    (runtime / "events").mkdir(parents=True)                # a fixture root
    with open(runtime / "events" / "2099-01-01.jsonl", "a") as fh:
        fh.write("{}\n")
    os.symlink(Path("events") / "2099-01-01.jsonl", runtime / "events.jsonl")
    with pytest.raises(FileNotFoundError):                  # a read is not a write
        open(CHECKOUT_EVENTS / "2099-01-01.jsonl")
    with pytest.raises(FileNotFoundError):                  # not the event log
        open("/no-such-root/agent/runtime/events.py", "a")
    with pytest.raises(FileNotFoundError):                  # not agent/runtime
        open("/no-such-root/tracks/events/2099-01-01.jsonl", "a")
    assert refused_event_log_writes == []


# ── a process a test starts ──────────────────────────────────────────

_CHILD = (
    "from agent.runtime.events import emit_event, _runtime_root\n"
    "print(_runtime_root())\n"
    "print(emit_event('test.isolation', track='%s', wake_id='child',"
    " payload={}))\n" % TRACK
)


def test_child_process_writes_under_the_variable_not_the_checkout():
    """The fixture and the hook do not reach a child process.  The
    variable the root conftest sets does: the child's default root is
    the folder it names."""
    named = os.environ["REFLECT_EVENTS_ROOT"]
    assert TEMP_ROOT in Path(named).resolve().parents
    before = _checkout_state()
    sizes = _checkout_log_sizes()

    out = subprocess.run([sys.executable, "-c", _CHILD], cwd=str(REPO),
                         capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr
    root, event_id = out.stdout.split()

    assert root == named
    assert event_id in [e["id"] for e in _events_in(Path(named))]
    assert event_id not in _checkout_log_added(sizes)
    assert _checkout_state() == before


def test_default_root_is_the_instance_with_the_variable_unset(tmp_path):
    """Outside pytest nothing sets the variable, and the writer's
    default root is the instance's agent/runtime.  The child only prints
    the root; it writes no event."""
    env = {k: v for k, v in os.environ.items() if k != "REFLECT_EVENTS_ROOT"}
    env["REFLECT_PROJECT"] = str(tmp_path)
    out = subprocess.run(
        [sys.executable, "-c",
         "from agent.runtime.events import _runtime_root\n"
         "print(_runtime_root())\n"],
        cwd=str(REPO), env=env, capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr
    assert Path(out.stdout.strip()) == tmp_path.resolve() / "agent" / "runtime"


def test_set_runtime_root_wins_over_the_variable(tmp_path):
    """A wake and `reflect track send` name their root; the variable
    does not move them."""
    out = subprocess.run(
        [sys.executable, "-c",
         "import sys\n"
         "from pathlib import Path\n"
         "from agent.runtime.events import _runtime_root, set_runtime_root\n"
         "set_runtime_root(Path(sys.argv[1]))\n"
         "print(_runtime_root())\n", str(tmp_path)],
        cwd=str(REPO), capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr
    assert Path(out.stdout.strip()) == tmp_path


# ── every test folder ────────────────────────────────────────────────

@pytest.mark.parametrize("test_file", [
    "agent/runtime/tests/test_event_writer_isolation.py",
    "agent/tests/test_track_reply_mapping.py",
    "tests/test_inbox_consume.py",
])
def test_fixture_is_set_up_for_every_test_directory(test_file):
    """--setup-plan lists the fixtures of each test without running it.
    Every test in each of the three test folders must list both event
    log fixtures."""
    out = subprocess.run(
        [sys.executable, "-m", "pytest", test_file, "--setup-plan", "-q",
         "-p", "no:cacheprovider"],
        cwd=str(REPO), capture_output=True, text=True, timeout=300,
    )
    assert out.returncode == 0, out.stdout + out.stderr
    # A test's line holds its node id ("file.py::test_name"); the SETUP
    # and TEARDOWN lines of fixtures do not.
    test_lines = [line for line in out.stdout.splitlines()
                  if "::" in line and "(fixtures used:" in line]
    assert test_lines, out.stdout
    missing = [line.strip() for line in test_lines
               if "event_log_root" not in line
               or "_no_event_log_writes_outside_tmp" not in line]
    assert missing == []

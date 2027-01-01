"""The run store under concurrency, crashes and tampering.

Each test uses separate RunStore instances (or separate processes) for the pipeline and
the reviewers, as the CLI, the UI and a GPU retry would, and orders their steps with
barriers, never with sleeps.
"""

from __future__ import annotations

import json
import multiprocessing
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from lazaret_ml import decisions
from lazaret_ml.config import ApprovalsConfig
from lazaret_ml.runs import (
    DECISIONS_FILE,
    HEAD_FILE,
    MAC_FILE,
    Approval,
    Check,
    Mode,
    Rejection,
    RunState,
    RunStateError,
    RunStore,
    StaleRunError,
    Status,
    StepId,
    new_run,
)
from test_runs import REF, passed_run

KEY = "k" * 40
REVIEWERS = ApprovalsConfig(required=1, approvers=["alice", "bob", "carol", "dave"])


def warned_run() -> RunState:
    """A run whose only open items are two warnings, on two steps."""
    run = passed_run()
    pairs: tuple[tuple[StepId, str], ...] = (("scan", "modelaudit"), ("template", "template"))
    for step_id, name in pairs:
        step = run.step(step_id)
        step.checks.append(Check(name=name, status=Status.WARNING, detail=f"{name} finding"))
        step.finish()
    return run


def saved(root: Path) -> RunState:
    run = warned_run()
    RunStore(root, KEY).save(run)
    return run


def test_a_rejection_survives_a_stale_worker_save(tmp_path: Path) -> None:
    run = saved(tmp_path)
    worker = RunStore(tmp_path, KEY).load(run.run_id, require_mac=True)
    decisions.reject(RunStore(tmp_path, KEY), REVIEWERS, run.run_id, "alice", "not this one")
    worker.step("gpu-test").checks.append(Check(name="load", status=Status.PASSED))
    RunStore(tmp_path, KEY).save(worker)  # the worker's own results are kept
    again = RunStore(tmp_path, KEY).load(run.run_id, require_mac=True)
    assert again.rejected is not None and again.rejected.by == "alice"
    assert any(c.name == "load" for c in again.step("gpu-test").checks)
    assert worker.rejected is not None  # the save refreshed the worker's copy too


def test_a_stale_pipeline_save_is_refused(tmp_path: Path) -> None:
    run = saved(tmp_path)
    first = RunStore(tmp_path, KEY).load(run.run_id, require_mac=True)
    second = RunStore(tmp_path, KEY).load(run.run_id, require_mac=True)
    first.step("gpu-test").checks.append(Check(name="load", status=Status.PASSED))
    RunStore(tmp_path, KEY).save(first)
    second.step("gpu-test").checks.append(Check(name="load", status=Status.FAILED))
    with pytest.raises(StaleRunError, match="saved by another process"):
        RunStore(tmp_path, KEY).save(second)
    kept = RunStore(tmp_path, KEY).load(run.run_id, require_mac=True)
    assert [c.status for c in kept.step("gpu-test").checks if c.name == "load"] == [Status.PASSED]


def test_two_reviewers_deciding_at_once_both_count(tmp_path: Path) -> None:
    run = saved(tmp_path)
    alice, bob = RunStore(tmp_path, KEY), RunStore(tmp_path, KEY)
    # Both read the run before either decides.
    assert decisions.load_for_decision(alice, run.run_id).approvals == []
    assert decisions.load_for_decision(bob, run.run_id).approvals == []
    decisions.approve(alice, REVIEWERS, run.run_id, "alice", "fine", ["scan/modelaudit"])
    decisions.approve(bob, REVIEWERS, run.run_id, "bob", "fine", ["template/template"])
    final = RunStore(tmp_path, KEY).load(run.run_id, require_mac=True)
    assert sorted(a.by for a in final.approvals) == ["alice", "bob"]
    assert final.promotion_blockers(1, REVIEWERS.approvers) == []


def test_a_rejection_during_publication_is_refused(tmp_path: Path) -> None:
    run = saved(tmp_path)
    for who, check in (("alice", "scan/modelaudit"), ("bob", "template/template")):
        decisions.approve(RunStore(tmp_path, KEY), REVIEWERS, run.run_id, who, "ok", [check])
    publisher = RunStore(tmp_path, KEY).load(run.run_id, require_mac=True)
    reservation, blockers = RunStore(tmp_path, KEY).reserve_publication(
        publisher, 1, REVIEWERS.approvers
    )
    assert reservation is not None and blockers == []
    with pytest.raises(decisions.DecisionError, match="publication of this run started"):
        decisions.reject(RunStore(tmp_path, KEY), REVIEWERS, run.run_id, "carol", "stop")
    assert RunStore(tmp_path, KEY).load(run.run_id, require_mac=True).rejected is None


def test_a_rejection_before_the_reservation_wins(tmp_path: Path) -> None:
    run = saved(tmp_path)
    for who, check in (("alice", "scan/modelaudit"), ("bob", "template/template")):
        decisions.approve(RunStore(tmp_path, KEY), REVIEWERS, run.run_id, who, "ok", [check])
    publisher = RunStore(tmp_path, KEY).load(run.run_id, require_mac=True)
    assert publisher.promotion_blockers(1, REVIEWERS.approvers) == []  # its copy looks fine
    decisions.reject(RunStore(tmp_path, KEY), REVIEWERS, run.run_id, "carol", "stop")
    reservation, blockers = RunStore(tmp_path, KEY).reserve_publication(
        publisher, 1, REVIEWERS.approvers
    )
    assert reservation is None
    assert any("rejected by carol" in b for b in blockers)


def test_a_reservation_from_a_crashed_attempt_is_reused(tmp_path: Path) -> None:
    run = passed_run()
    RunStore(tmp_path, KEY).save(run)
    first, _ = RunStore(tmp_path, KEY).reserve_publication(
        RunStore(tmp_path, KEY).load(run.run_id, require_mac=True), 1, []
    )
    # A new process, after a crash: the same reservation, not a second one.
    again, _ = RunStore(tmp_path, KEY).reserve_publication(
        RunStore(tmp_path, KEY).load(run.run_id, require_mac=True), 1, []
    )
    assert first is not None and again is not None and again.id == first.id


def test_a_released_reservation_lets_reviewers_decide_again(tmp_path: Path) -> None:
    run = saved(tmp_path)
    for who, check in (("alice", "scan/modelaudit"), ("bob", "template/template")):
        decisions.approve(RunStore(tmp_path, KEY), REVIEWERS, run.run_id, who, "ok", [check])
    publisher = RunStore(tmp_path, KEY).load(run.run_id, require_mac=True)
    store = RunStore(tmp_path, KEY)
    store.reserve_publication(publisher, 1, REVIEWERS.approvers)
    store.release_publication(publisher, "nothing was uploaded")
    decisions.reject(RunStore(tmp_path, KEY), REVIEWERS, run.run_id, "carol", "on reflection")
    assert RunStore(tmp_path, KEY).load(run.run_id, require_mac=True).rejected is not None


def test_reserving_needs_the_current_revision(tmp_path: Path) -> None:
    run = passed_run()
    RunStore(tmp_path, KEY).save(run)
    stale = RunStore(tmp_path, KEY).load(run.run_id, require_mac=True)
    fresh = RunStore(tmp_path, KEY).load(run.run_id, require_mac=True)
    fresh.step("gpu-test").checks.append(Check(name="load", status=Status.FAILED))
    fresh.step("gpu-test").finish()
    RunStore(tmp_path, KEY).save(fresh)
    with pytest.raises(StaleRunError):
        RunStore(tmp_path, KEY).reserve_publication(stale, 1, [])


def test_head_more_than_one_decision_behind_is_refused(tmp_path: Path) -> None:
    run = saved(tmp_path)
    store = RunStore(tmp_path, KEY)
    path = tmp_path / run.run_id / HEAD_FILE
    decisions.approve(store, REVIEWERS, run.run_id, "alice", "ok", ["scan/modelaudit"])
    old_head = path.read_bytes()
    decisions.approve(store, REVIEWERS, run.run_id, "bob", "ok", ["scan/modelaudit"])
    decisions.reject(store, REVIEWERS, run.run_id, "carol", "no")
    path.write_bytes(old_head)
    with pytest.raises(RunStateError, match="more than one entry behind"):
        store.load(run.run_id, require_mac=True)


def test_a_crash_between_a_decision_and_its_head_is_recovered(tmp_path: Path) -> None:
    run = saved(tmp_path)
    folder = tmp_path / run.run_id
    decisions.approve(
        RunStore(tmp_path, KEY), REVIEWERS, run.run_id, "alice", "ok", ["scan/modelaudit"]
    )
    head = (folder / HEAD_FILE).read_bytes()
    decisions.approve(
        RunStore(tmp_path, KEY), REVIEWERS, run.run_id, "bob", "ok", ["scan/modelaudit"]
    )
    (folder / HEAD_FILE).write_bytes(head)  # the crash came before the head moved
    loaded = RunStore(tmp_path, KEY).load(run.run_id, require_mac=True)
    assert sorted(a.by for a in loaded.approvals) == ["alice", "bob"]
    # A line cut short by a crash is dropped, and the next decision repairs the log.
    with (folder / DECISIONS_FILE).open("ab") as handle:
        handle.write(b'{"seq": 3, "pre')
    decisions.reject(RunStore(tmp_path, KEY), REVIEWERS, run.run_id, "carol", "no")
    final = RunStore(tmp_path, KEY).load(run.run_id, require_mac=True)
    assert final.rejected is not None and len(final.approvals) == 2


def test_a_crash_while_saving_state_keeps_the_last_good_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    run = saved(tmp_path)
    worker = RunStore(tmp_path, KEY).load(run.run_id, require_mac=True)
    worker.step("gpu-test").checks.append(Check(name="load", status=Status.PASSED))

    def crash(src: str, dst: str) -> None:
        raise OSError("power cut")

    monkeypatch.setattr(os, "replace", crash)
    with pytest.raises(OSError, match="power cut"):
        RunStore(tmp_path, KEY).save(worker)
    monkeypatch.undo()
    loaded = RunStore(tmp_path, KEY).load(run.run_id, require_mac=True)  # MAC still matches
    assert loaded.revision == 1
    assert not any(c.name == "load" for c in loaded.step("gpu-test").checks)
    assert [p.name for p in (tmp_path / run.run_id).iterdir() if p.suffix == ".tmp"] == []


def test_a_dropped_or_changed_decision_is_detected(tmp_path: Path) -> None:
    run = saved(tmp_path)
    decisions.reject(RunStore(tmp_path, KEY), REVIEWERS, run.run_id, "alice", "no")
    log = tmp_path / run.run_id / DECISIONS_FILE
    original = log.read_bytes()
    log.write_bytes(b"")  # someone deletes the rejection
    with pytest.raises(RunStateError, match="lost entries"):
        RunStore(tmp_path, KEY).load(run.run_id, require_mac=True)
    log.write_bytes(original.replace(b"alice", b"mallo"))
    with pytest.raises(RunStateError, match="changed"):
        RunStore(tmp_path, KEY).load(run.run_id, require_mac=True)


def test_state_saved_before_revisions_migrates(tmp_path: Path) -> None:
    import hashlib
    import hmac

    run = warned_run()
    run.approvals.append(
        Approval(by="alice", at=datetime(2026, 12, 1, tzinfo=UTC), reason="old", covers=["x"])
    )
    run.rejected = Rejection(by="bob", at=datetime(2026, 12, 2, tzinfo=UTC), reason="old no")
    folder = tmp_path / run.run_id
    folder.mkdir()
    data = (run.model_dump_json(indent=2) + "\n").encode()
    (folder / "run.json").write_bytes(data)
    (folder / MAC_FILE).write_text(
        hmac.new(KEY.encode(), data, hashlib.sha256).hexdigest() + "\n", encoding="utf-8"
    )
    loaded = RunStore(tmp_path, KEY).load(run.run_id, require_mac=True)
    with pytest.raises(decisions.DecisionError, match="rejected by bob"):
        decisions.reject(RunStore(tmp_path, KEY), REVIEWERS, run.run_id, "alice", "replace")
    assert loaded.revision == 0
    assert [a.by for a in loaded.approvals] == ["alice"] and loaded.rejected is not None
    RunStore(tmp_path, KEY).save(loaded)  # moves the decisions into the log
    assert not (folder / MAC_FILE).exists()
    state = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    # Decisions live only in the log now, never in the state a pipeline save rewrites.
    assert state["revision"] == 1 and "approvals" not in state and "rejected" not in state
    again = RunStore(tmp_path, KEY).load(run.run_id, require_mac=True)
    assert [a.by for a in again.approvals] == ["alice"]
    assert again.rejected is not None and again.rejected.by == "bob"


def test_an_approval_made_in_memory_is_logged_on_save(tmp_path: Path) -> None:
    run = saved(tmp_path)
    copy = RunStore(tmp_path, KEY).load(run.run_id, require_mac=True)
    copy.sign_off("alice", "all fine")
    RunStore(tmp_path, KEY).save(copy)
    RunStore(tmp_path, KEY).save(copy)  # saving again does not log it twice
    loaded = RunStore(tmp_path, KEY).load(run.run_id, require_mac=True)
    assert [a.by for a in loaded.approvals] == ["alice"]


def test_new_runs_have_no_decision_files(tmp_path: Path) -> None:
    run = new_run(REF, Mode.NORMAL)
    RunStore(tmp_path, KEY).save(run)
    assert not (tmp_path / run.run_id / DECISIONS_FILE).exists()


# Separate processes: a worker holding the run through a long job, and reviewers.


def _worker(root: str, run_id: str, read: Any, decided: Any, out: Any) -> None:
    store = RunStore(Path(root), KEY)
    run = store.load(run_id, require_mac=True)
    read.wait()  # the run is read before anyone decides
    decided.wait()  # ... and saved after every decision
    run.step("gpu-test").checks.append(Check(name="load", status=Status.PASSED))
    store.save(run)
    out.put("saved")


def _reviewer(
    root: str, run_id: str, who: str, kind: str, read: Any, decided: Any, out: Any
) -> None:
    store = RunStore(Path(root), KEY)
    read.wait()
    try:
        if kind == "reject":
            decisions.reject(store, REVIEWERS, run_id, who, "stop")
        else:
            decisions.approve(store, REVIEWERS, run_id, who, "ok", ["scan/modelaudit"])
        out.put(f"{who}:ok")
    except decisions.DecisionError as exc:
        out.put(f"{who}:{exc}")
    decided.wait()


def test_decisions_from_other_processes_survive_a_worker(tmp_path: Path) -> None:
    run = saved(tmp_path)
    ctx = multiprocessing.get_context("spawn")
    people = [("alice", "approve"), ("bob", "approve"), ("carol", "reject")]
    read = ctx.Barrier(len(people) + 1)
    decided = ctx.Barrier(len(people) + 1)
    out = ctx.Queue()
    procs = [ctx.Process(target=_worker, args=(str(tmp_path), run.run_id, read, decided, out))]
    procs += [
        ctx.Process(
            target=_reviewer,
            args=(str(tmp_path), run.run_id, who, kind, read, decided, out),
        )
        for who, kind in people
    ]
    for proc in procs:
        proc.start()
    for proc in procs:
        proc.join(60)
        assert proc.exitcode == 0
    results = sorted(out.get(timeout=5) for _ in procs)
    assert "saved" in results
    final = RunStore(tmp_path, KEY).load(run.run_id, require_mac=True)
    assert final.rejected is not None and final.rejected.by == "carol"
    assert any(c.name == "load" for c in final.step("gpu-test").checks)
    # Approvals that came before the rejection in the log are kept; any after it refused.
    accepted = {r.split(":", 1)[0] for r in results if r.endswith(":ok")}
    assert {a.by for a in final.approvals} == accepted - {"carol"}


# The publication reservation, through the promote step.


@pytest.fixture
def signing_key(tmp_path: Path) -> Path:
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec

    path = tmp_path / "keys" / "signing.pem"
    path.parent.mkdir()
    path.write_bytes(
        ec.generate_private_key(ec.SECP256R1()).private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    return path


def promote_with_store(
    tmp_path: Path, signing_key: Path, bucket_factory: Any = None
) -> tuple[RunState, RunStore]:
    from lazaret_ml.config import Secrets
    from lazaret_ml.steps.promote import run_promote
    from test_promote import config_for
    from test_promote import passed_run as promotable

    runs = tmp_path / "runs"
    run = promotable(tmp_path)
    RunStore(runs, KEY).save(run)
    store = RunStore(runs, KEY)
    copy = store.load(run.run_id, require_mac=True)
    extra = {"bucket_factory": bucket_factory} if bucket_factory else {}
    run_promote(
        copy,
        config_for(tmp_path, signing_key),
        Secrets(),
        tmp_path / "quarantine",
        tmp_path / "stage",
        store=store,
        **extra,
    )
    store.save(copy)
    return copy, store


def test_promotion_takes_the_reservation_and_logs_publication(
    tmp_path: Path, signing_key: Path
) -> None:
    run, store = promote_with_store(tmp_path, signing_key)
    assert run.promoted is not None, run.step("promote").checks
    log = (store.root / run.run_id / DECISIONS_FILE).read_text(encoding="utf-8").splitlines()
    assert [json.loads(line)["kind"] for line in log] == ["reserve", "published"]
    with pytest.raises(decisions.DecisionError, match="already promoted"):
        decisions.reject(store, REVIEWERS, run.run_id, "alice", "too late")


def test_a_promotion_that_writes_nothing_gives_the_reservation_back(
    tmp_path: Path, signing_key: Path
) -> None:
    from lazaret_ml.trust.bucket import BucketError

    def broken(*_: object) -> Any:
        raise BucketError("bucket unreachable")

    run, store = promote_with_store(tmp_path, signing_key, broken)
    assert run.promoted is None
    kinds = [
        json.loads(line)["kind"]
        for line in (store.root / run.run_id / DECISIONS_FILE)
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    assert kinds == ["reserve", "release"]
    decisions.reject(store, REVIEWERS, run.run_id, "alice", "after the failed attempt")


def test_a_rejected_run_takes_no_reservation(tmp_path: Path, signing_key: Path) -> None:
    from lazaret_ml.config import Secrets
    from lazaret_ml.steps.promote import run_promote
    from test_promote import config_for
    from test_promote import passed_run as promotable

    runs = tmp_path / "runs"
    run = promotable(tmp_path)
    RunStore(runs, KEY).save(run)
    publisher = RunStore(runs, KEY).load(run.run_id, require_mac=True)  # read before the no
    decisions.reject(
        RunStore(runs, KEY), ApprovalsConfig(approvers=["alice"]), run.run_id, "alice", "no"
    )
    run_promote(
        publisher,
        config_for(tmp_path, signing_key),
        Secrets(),
        tmp_path / "quarantine",
        tmp_path / "stage",
        store=RunStore(runs, KEY),
    )
    gate = next(c for c in publisher.step("promote").checks if c.name == "gate")
    assert gate.status is Status.FAILED and "rejected by alice" in gate.detail
    assert publisher.promoted is None


# A writer paused between the decision log and its head. Threads with their own stores
# stand for separate processes: each opens the lock file on its own, so they exclude
# each other the same way.


def _pause_head_writes(monkeypatch: pytest.MonkeyPatch) -> tuple[Any, Any]:
    import threading

    from lazaret_ml import runs

    paused, go = threading.Event(), threading.Event()
    real = runs._write_atomic

    def write(path: Path, data: bytes) -> None:
        if path.name == runs.HEAD_FILE and not go.is_set():
            paused.set()
            assert go.wait(30), "the test never let the writer go on"
        real(path, data)

    monkeypatch.setattr(runs, "_write_atomic", write)
    return paused, go


@pytest.mark.parametrize("first", [True, False], ids=["first-decision", "later-decision"])
def test_a_rejection_waits_for_a_half_written_approval(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, first: bool
) -> None:
    import threading

    run = saved(tmp_path)
    if not first:
        decisions.approve(
            RunStore(tmp_path, KEY), REVIEWERS, run.run_id, "dave", "ok", ["scan/modelaudit"]
        )
    paused, go = _pause_head_writes(monkeypatch)
    results: dict[str, str] = {}

    def decide(who: str, kind: str) -> None:
        store = RunStore(tmp_path, KEY)
        try:
            if kind == "reject":
                decisions.reject(store, REVIEWERS, run.run_id, who, "stop")
            else:
                decisions.approve(store, REVIEWERS, run.run_id, who, "ok", ["scan/modelaudit"])
            results[who] = "ok"
        except decisions.DecisionError as exc:
            results[who] = str(exc)

    alice = threading.Thread(target=decide, args=("alice", "approve"))
    alice.start()
    assert paused.wait(10)  # alice's entry is in the log; its head is not written yet
    carol = threading.Thread(target=decide, args=("carol", "reject"))
    carol.start()
    carol.join(0.5)
    still_waiting = carol.is_alive()  # carol must wait for alice's decision to finish
    go.set()
    alice.join(30)
    carol.join(30)
    assert results == {"alice": "ok", "carol": "ok"}
    assert still_waiting
    final = RunStore(tmp_path, KEY).load(run.run_id, require_mac=True)
    assert final.rejected is not None and final.rejected.by == "carol"
    assert {a.by for a in final.approvals} == ({"alice"} if first else {"alice", "dave"})


def test_a_reader_never_sees_a_half_written_decision(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A plain load (status, the UI) during a decision waits for it, and sees it whole."""
    import threading

    run = saved(tmp_path)
    paused, go = _pause_head_writes(monkeypatch)
    loaded: list[Any] = []

    def read() -> None:
        try:
            loaded.append(RunStore(tmp_path, KEY).load(run.run_id, require_mac=True))
        except RunStateError as exc:
            loaded.append(exc)

    writer = threading.Thread(
        target=decisions.reject,
        args=(RunStore(tmp_path, KEY), REVIEWERS, run.run_id, "carol", "stop"),
    )
    writer.start()
    assert paused.wait(10)
    reader = threading.Thread(target=read)
    reader.start()
    reader.join(0.5)
    assert reader.is_alive()
    go.set()
    writer.join(30)
    reader.join(30)
    [result] = loaded
    assert isinstance(result, RunState), result
    assert result.rejected is not None and result.rejected.by == "carol"


def test_a_crash_during_the_first_decision_is_recovered(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The head goes down at 0 before the first entry, so a crash before the head moves
    reads as the decision made, and a removed head is still caught."""
    from lazaret_ml import runs

    run = saved(tmp_path)
    folder = tmp_path / run.run_id
    real = runs._write_atomic

    def crash_on_the_head_move(path: Path, data: bytes) -> None:
        if path.name == runs.HEAD_FILE and json.loads(data)["seq"] > 0:
            raise OSError("power cut")
        real(path, data)

    monkeypatch.setattr(runs, "_write_atomic", crash_on_the_head_move)
    with pytest.raises(OSError, match="power cut"):
        decisions.reject(RunStore(tmp_path, KEY), REVIEWERS, run.run_id, "carol", "stop")
    monkeypatch.undo()
    assert json.loads((folder / HEAD_FILE).read_bytes())["seq"] == 0
    # A new process after the restart: the rejection is there, and stays final.
    restarted = RunStore(tmp_path, KEY).load(run.run_id, require_mac=True)
    assert restarted.rejected is not None and restarted.rejected.by == "carol"
    with pytest.raises(decisions.DecisionError, match="rejected by carol"):
        decisions.approve(
            RunStore(tmp_path, KEY), REVIEWERS, run.run_id, "alice", "ok", ["scan/modelaudit"]
        )
    (folder / HEAD_FILE).unlink()  # removing the head does not hide the log
    with pytest.raises(RunStateError, match="has no head"):
        RunStore(tmp_path, KEY).load(run.run_id, require_mac=True)


def test_a_crash_before_the_first_entry_leaves_no_decision(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    run = saved(tmp_path)
    folder = tmp_path / run.run_id
    real_open = Path.open

    def no_log(self: Path, *args: Any, **kwargs: Any) -> Any:
        if self.name == DECISIONS_FILE and args and "a" in str(args[0]):
            raise OSError("power cut")
        return real_open(self, *args, **kwargs)

    monkeypatch.setattr(Path, "open", no_log)
    with pytest.raises(OSError, match="power cut"):
        decisions.reject(RunStore(tmp_path, KEY), REVIEWERS, run.run_id, "carol", "stop")
    monkeypatch.undo()
    assert (folder / HEAD_FILE).exists()
    loaded = RunStore(tmp_path, KEY).load(run.run_id, require_mac=True)
    assert loaded.rejected is None
    decisions.reject(RunStore(tmp_path, KEY), REVIEWERS, run.run_id, "carol", "stop")
    assert RunStore(tmp_path, KEY).load(run.run_id, require_mac=True).rejected is not None


def test_taking_the_lock_twice_is_refused_at_once(tmp_path: Path) -> None:
    """Not a 30 second wait on itself: code under the lock must use the locked readers."""
    run = saved(tmp_path)
    store = RunStore(tmp_path, KEY)
    with store.lock(run.run_id), pytest.raises(RunStateError, match="already held"):
        store.load(run.run_id)
    assert store.load(run.run_id).run_id == run.run_id  # released after the error


def test_a_decision_is_built_from_the_state_it_is_written_against(tmp_path: Path) -> None:
    """A worker save that lands between a reviewer's first look and the decision is what
    the approval is checked against: the warning it names is gone, so it is refused."""
    run = saved(tmp_path)
    store = RunStore(tmp_path, KEY)
    worker = store.load(run.run_id, require_mac=True)
    scan = worker.step("scan")
    scan.checks = [c for c in scan.checks if c.name != "modelaudit"]
    scan.finish()
    store.save(worker)
    with pytest.raises(decisions.DecisionError, match="not a current warning"):
        decisions.approve(store, REVIEWERS, run.run_id, "alice", "ok", ["scan/modelaudit"])

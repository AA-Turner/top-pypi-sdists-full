import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from lazaret_ml.hub.source import parse_model_ref
from lazaret_ml.runs import (
    MAC_FILE,
    STEP_IDS,
    Approval,
    Check,
    Mode,
    RunState,
    RunStateError,
    RunStore,
    Status,
    StepId,
    new_run,
)

REF = parse_model_ref("org/model")
COMMIT = "0123456789abcdef0123456789abcdef01234567"


def passed_run(mode: Mode = Mode.NORMAL) -> RunState:
    run = new_run(REF, mode)
    run.source.commit = COMMIT
    for step in run.steps:
        if step.id != "promote":
            step.status = Status.PASSED
            step.checks.append(Check(name="example", status=Status.PASSED))
    return run


def test_new_run_has_every_step_pending() -> None:
    run = new_run(REF, now=datetime(2026, 12, 12, 10, 30, 0, tzinfo=UTC))
    assert run.run_id.startswith("20261212T103000Z-")
    assert [s.id for s in run.steps] == list(STEP_IDS)
    assert all(s.status is Status.PENDING for s in run.steps)
    assert run.mode is Mode.NORMAL
    assert run.source.repo_id == "org/model"
    assert run.source.commit is None


def test_run_ids_are_unique() -> None:
    assert len({new_run(REF).run_id for _ in range(50)}) == 50


def test_skip_needs_testing_mode() -> None:
    with pytest.raises(RunStateError, match="testing mode"):
        new_run(REF, Mode.NORMAL, skip=["gpu-test"])


@pytest.mark.parametrize("step", ["resolve", "promote"])
def test_some_steps_cannot_be_skipped(step: str) -> None:
    with pytest.raises(RunStateError, match="cannot be skipped"):
        new_run(REF, Mode.TESTING, skip=[step])  # type: ignore[list-item]


def test_skipped_steps_recorded() -> None:
    run = new_run(REF, Mode.TESTING, skip=["gpu-test", "weight-diff", "gpu-test"])
    assert run.skipped == ["gpu-test", "weight-diff"]
    assert run.step("gpu-test").status is Status.SKIPPED
    assert run.step("weight-diff").status is Status.SKIPPED
    assert run.step("scan").status is Status.PENDING


def test_fully_passed_normal_run_has_no_blockers() -> None:
    assert passed_run().promotion_blockers() == []


def test_testing_mode_always_blocks() -> None:
    blockers = passed_run(Mode.TESTING).promotion_blockers()
    assert blockers == ["run is in testing mode"]


def test_skipped_step_blocks() -> None:
    run = passed_run()
    run.step("gpu-test").status = Status.SKIPPED
    assert "step gpu-test is skipped" in run.promotion_blockers()


def test_skipped_check_blocks() -> None:
    run = passed_run()
    run.step("scan").checks.append(Check(name="modelscan", status=Status.SKIPPED))
    assert "check scan/modelscan is skipped" in run.promotion_blockers()


def test_failed_check_blocks_even_if_step_passed() -> None:
    run = passed_run()
    run.step("scan").checks.append(Check(name="code-review", status=Status.FAILED))
    assert "check scan/code-review is failed" in run.promotion_blockers()


def test_unpinned_commit_blocks() -> None:
    run = passed_run()
    run.source.commit = None
    assert "no pinned commit" in run.promotion_blockers()


def test_new_run_is_blocked() -> None:
    blockers = new_run(REF).promotion_blockers()
    assert "no pinned commit" in blockers
    assert "step resolve is pending" in blockers


def test_save_and_load_round_trip(tmp_path: Path) -> None:
    store = RunStore(tmp_path)
    run = new_run(REF, Mode.TESTING, skip=["gpu-test"])
    path = store.save(run)
    assert path == tmp_path / run.run_id / "run.json"
    loaded = store.load(run.run_id)
    assert loaded == run
    assert store.list_ids() == [run.run_id]
    # No temp files left behind: only the state and the run's lock file.
    assert sorted(p.name for p in path.parent.iterdir()) == [".lock", "run.json"]


def test_saved_json_records_mode_and_skips(tmp_path: Path) -> None:
    run = new_run(REF, Mode.TESTING, skip=["gpu-test"])
    data = json.loads(RunStore(tmp_path).save(run).read_text(encoding="utf-8"))
    assert data["mode"] == "testing"
    assert data["skipped"] == ["gpu-test"]
    assert data["schema_version"] == 1


@pytest.mark.parametrize("run_id", ["../etc", "x", "20261212T103000Z-ABCDEF12", "", "a/b"])
def test_invalid_run_ids_rejected(tmp_path: Path, run_id: str) -> None:
    with pytest.raises(RunStateError, match="not a valid run id"):
        RunStore(tmp_path).load(run_id)


def test_missing_run(tmp_path: Path) -> None:
    with pytest.raises(RunStateError, match="no run"):
        RunStore(tmp_path).load("20261212T103000Z-0123abcd")


def test_corrupt_run_state(tmp_path: Path) -> None:
    store = RunStore(tmp_path)
    run = new_run(REF)
    path = store.save(run)
    path.write_text('{"run_id": 1}', encoding="utf-8")
    with pytest.raises(RunStateError, match="invalid"):
        store.load(run.run_id)


def test_run_state_from_another_folder_rejected(tmp_path: Path) -> None:
    store = RunStore(tmp_path)
    run = new_run(REF)
    other = new_run(REF)
    store.save(other)
    (tmp_path / run.run_id).mkdir()
    (tmp_path / other.run_id / "run.json").replace(tmp_path / run.run_id / "run.json")
    with pytest.raises(RunStateError, match="belongs to"):
        store.load(run.run_id)


def test_list_ids_ignores_other_folders(tmp_path: Path) -> None:
    store = RunStore(tmp_path)
    (tmp_path / "not-a-run").mkdir()
    assert store.list_ids() == []
    assert RunStore(tmp_path / "missing").list_ids() == []


APPROVERS = ["you@example.com", "ana@example.com"]
AT = datetime(2026, 12, 12, tzinfo=UTC)


def warned_run(detail: str = "new account") -> RunState:
    run = passed_run()
    run.step("resolve").checks.append(Check(name="author", status=Status.WARNING, detail=detail))
    run.step("resolve").finish()
    return run


def test_warning_needs_sign_off() -> None:
    assert warned_run().promotion_blockers(1, APPROVERS) == [
        "1 warning(s) need sign-off: resolve/author (0/1)"
    ]


def test_warning_cleared_by_approval() -> None:
    run = warned_run()
    run.sign_off("you@example.com", "checked", AT)
    assert run.promotion_blockers(1, APPROVERS) == []


def test_warning_needs_enough_approvals() -> None:
    run = warned_run()
    run.sign_off("you@example.com", "checked", AT)
    assert run.promotion_blockers(2, APPROVERS) == [
        "1 warning(s) need sign-off: resolve/author (1/2)"
    ]


def test_the_same_person_counts_once() -> None:
    run = warned_run()
    run.sign_off("you@example.com", "checked", AT)
    run.sign_off(" You@Example.com ", "checked again", AT)
    assert run.counted_approvers(APPROVERS) == ["you@example.com"]
    assert run.promotion_blockers(2, APPROVERS) == [
        "1 warning(s) need sign-off: resolve/author (1/2)"
    ]
    run.sign_off("ana@example.com", "agreed", AT)
    assert run.promotion_blockers(2, APPROVERS) == []


def test_only_listed_approvers_count() -> None:
    run = warned_run()
    run.sign_off("mallory@example.com", "looks fine", AT)
    assert run.counted_approvers(APPROVERS) == []
    assert run.promotion_blockers(1, APPROVERS) != []


def test_no_approvers_configured_means_no_sign_off() -> None:
    run = warned_run()
    run.sign_off("you@example.com", "checked", AT)
    blockers = run.promotion_blockers(1, [])
    assert blockers[0].endswith("; no approvers are configured")


def test_approval_is_void_when_the_warnings_change() -> None:
    run = warned_run()
    run.sign_off("you@example.com", "checked", AT)
    run.step("scan").checks.append(Check(name="modelaudit", status=Status.WARNING, detail="new"))
    assert run.counted_approvers(APPROVERS) == []
    changed = warned_run("a different finding")
    changed.approvals = list(run.approvals)
    assert changed.counted_approvers(APPROVERS) == []


def two_warnings() -> RunState:
    run = warned_run()
    run.step("weight-diff").checks.append(
        Check(name="base", status=Status.WARNING, detail="not applicable: x", routine=True)
    )
    return run


def test_each_warning_needs_its_own_sign_off() -> None:
    run = two_warnings()
    author: tuple[StepId, Check] = ("resolve", run.step("resolve").checks[-1])
    run.sign_off("you@example.com", "checked the author", AT, warnings=[author])
    assert run.promotion_blockers(1, APPROVERS) == [
        "1 warning(s) need sign-off: weight-diff/base (0/1)"
    ]
    assert run.counted_approvers(APPROVERS) == []
    assert run.approvals[0].checks == ["resolve/author"]
    base: tuple[StepId, Check] = ("weight-diff", run.step("weight-diff").checks[-1])
    run.sign_off("you@example.com", "no base", AT, warnings=[base])
    assert run.promotion_blockers(1, APPROVERS) == []
    assert run.counted_approvers(APPROVERS) == ["you@example.com"]


def test_a_changed_warning_needs_a_new_sign_off() -> None:
    run = two_warnings()
    run.sign_off("you@example.com", "checked", AT)
    assert run.promotion_blockers(1, APPROVERS) == []
    run.step("weight-diff").checks[-1].items = ["one more line"]
    assert run.promotion_blockers(1, APPROVERS) == [
        "1 warning(s) need sign-off: weight-diff/base (0/1)"
    ]


def test_legacy_approval_covers_every_warning_while_the_digest_matches() -> None:
    run = two_warnings()
    digest = run.warnings_digest()
    run.approvals.append(
        Approval(by="you@example.com", at=AT, reason="old", warnings_digest=digest)
    )
    assert run.promotion_blockers(1, APPROVERS) == []
    run.step("resolve").checks[-1].detail = "changed"
    assert len(run.unsigned(1, APPROVERS)) == 2


def test_approval_without_a_digest_does_not_count() -> None:
    run = warned_run()
    run.approvals.append(Approval(by="you@example.com", at=AT, reason="old format"))
    assert run.counted_approvers(APPROVERS) == []


def test_approval_does_not_clear_failures_or_testing_mode() -> None:
    run = passed_run(Mode.TESTING)
    run.step("scan").checks.append(Check(name="modelscan", status=Status.FAILED))
    run.sign_off("you@example.com", "checked", AT)
    blockers = run.promotion_blockers(1, APPROVERS)
    assert "run is in testing mode" in blockers
    assert "check scan/modelscan is failed" in blockers


def test_stopped_run_blocks() -> None:
    run = passed_run()
    run.stopped = "unsupported format"
    assert run.promotion_blockers() == ["run stopped: unsupported format"]


@pytest.mark.parametrize(
    ("statuses", "expected"),
    [
        ([], Status.PASSED),
        ([Status.PASSED, Status.PASSED], Status.PASSED),
        ([Status.PASSED, Status.WARNING], Status.WARNING),
        ([Status.WARNING, Status.SKIPPED], Status.SKIPPED),
        ([Status.SKIPPED, Status.FAILED, Status.WARNING], Status.FAILED),
        ([Status.PASSED, Status.PENDING], Status.RUNNING),
    ],
)
def test_step_finish(statuses: list[Status], expected: Status) -> None:
    run = new_run(REF)
    step = run.step("resolve")
    step.checks = [Check(name=f"c{i}", status=s) for i, s in enumerate(statuses)]
    assert step.finish() is expected
    assert step.status is expected


# -- run state MAC ----------------------------------------------------------------------------

KEY = "k" * 40


def test_saved_state_carries_a_mac_that_load_checks(tmp_path: Path) -> None:
    store = RunStore(tmp_path, KEY)
    run = passed_run()
    path = store.save(run)
    # The MAC is written in the same file as the state, so the two can never disagree.
    data = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(data["mac"], str) and data["revision"] == 1
    assert not (path.parent / MAC_FILE).exists()
    assert store.load(run.run_id, require_mac=True).run_id == run.run_id


def test_changed_state_is_refused(tmp_path: Path) -> None:
    store = RunStore(tmp_path, KEY)
    run = passed_run(Mode.TESTING)
    path = store.save(run)
    path.write_text(path.read_text().replace('"testing"', '"normal"'))
    with pytest.raises(RunStateError, match="changed outside Lazaret"):
        store.load(run.run_id)


def test_a_different_key_is_refused(tmp_path: Path) -> None:
    run = passed_run()
    RunStore(tmp_path, KEY).save(run)
    with pytest.raises(RunStateError, match="changed outside Lazaret"):
        RunStore(tmp_path, "z" * 40).load(run.run_id)


def test_require_mac_needs_a_key_and_a_mac(tmp_path: Path) -> None:
    run = passed_run()
    RunStore(tmp_path).save(run)
    with pytest.raises(RunStateError, match="setup: LAZARET_STATE_KEY is not set"):
        RunStore(tmp_path).load(run.run_id, require_mac=True)
    with pytest.raises(RunStateError, match="has no MAC"):
        RunStore(tmp_path, KEY).load(run.run_id, require_mac=True)
    assert RunStore(tmp_path, KEY).load(run.run_id).run_id == run.run_id  # status still works


def test_saving_without_a_key_drops_a_stale_mac(tmp_path: Path) -> None:
    run = passed_run()
    path = RunStore(tmp_path, KEY).save(run)
    RunStore(tmp_path).save(run)
    assert not (path.parent / MAC_FILE).exists()


def test_an_outcome_keeps_every_line_when_shortened_or_a_warning() -> None:
    from lazaret_ml.steps.download import _Outcome, listed

    lines = [f"line {n}" for n in range(7)]
    shortened = _Outcome(Status.FAILED, listed(lines), items=lines, routine=True).check("x")
    assert shortened.detail.endswith("line 4 (+2 more)")
    assert shortened.items == lines and shortened.routine is True
    whole = _Outcome(Status.FAILED, listed(lines[:3]), items=lines[:3]).check("x")
    assert whole.items == [] and whole.routine is False
    cut = _Outcome(Status.FAILED, "a very long line"[:6], items=["a very long line"]).check("x")
    assert cut.items == ["a very long line"]
    # Each line of a warning is a finding with its own identity, so a warning keeps them all.
    warned = _Outcome(Status.WARNING, listed(lines[:3]), items=lines[:3]).check("x")
    assert warned.items == lines[:3]


def finding_run(*ids: str, detail: str = "odd") -> RunState:
    """A run whose one scan warning has the finding identities ``ids``."""
    run = passed_run()
    run.step("scan").checks.append(
        Check(name="modelaudit", status=Status.WARNING, detail=detail, findings=list(ids))
    )
    run.step("scan").finish()
    return run


def approved_then(before: RunState, after: RunState) -> list[str]:
    """Who counts for the warning of ``after`` with the approvals given on ``before``."""
    before.sign_off("you@example.com", "checked", AT)
    after.approvals = list(before.approvals)
    return after.counted_approvers(APPROVERS)


@pytest.mark.parametrize(
    ("approved", "now"),
    [
        (["a"], ["b"]),  # same warning text, another finding identity
        (["a"], ["a", "c"]),  # one more finding under an approved check
        (["a", "b"], ["a"]),  # a finding removed
        (["a", "b"], ["a", "c"]),  # a finding replaced
    ],
)
def test_an_approval_covers_only_the_findings_it_saw(approved: list[str], now: list[str]) -> None:
    assert approved_then(finding_run(*approved), finding_run(*now)) == []


def test_the_order_of_findings_does_not_matter() -> None:
    assert approved_then(finding_run("a", "b"), finding_run("b", "a")) == ["you@example.com"]
    assert approved_then(finding_run("a", "b"), finding_run("a", "b", "a")) == ["you@example.com"]


def test_a_new_scanner_version_or_policy_voids_the_approval() -> None:
    from lazaret_ml.findings import finding_ids

    def ids(tool: str, policy: str) -> list[str]:
        check = Check(name="modelaudit", status=Status.WARNING, detail="x.bin: odd")
        return finding_ids("scan", check, {}, tool, policy)

    old = finding_run(*ids("modelaudit 1.0", "p1"))
    assert approved_then(finding_run(*ids("modelaudit 1.0", "p1")), old) == ["you@example.com"]
    newer = finding_run(*ids("modelaudit 1.1", "p1"))
    assert approved_then(finding_run(*ids("modelaudit 1.0", "p1")), newer) == []
    other = finding_run(*ids("modelaudit 1.0", "p2"))
    assert approved_then(finding_run(*ids("modelaudit 1.0", "p1")), other) == []


def test_approvals_of_warnings_without_identities_still_count() -> None:
    # Runs from before finding identities: their warnings have none, so their keys and
    # their warnings digest are unchanged and earlier approvals keep counting.
    run = finding_run()
    key = run.step("scan").checks[-1].key("scan")
    run.approvals.append(Approval(by="you@example.com", at=AT, reason="old", covers=[key]))
    digest_only = finding_run()
    digest_only.approvals.append(
        Approval(by="you@example.com", at=AT, reason="older", warnings_digest=run.warnings_digest())
    )
    assert run.counted_approvers(APPROVERS) == ["you@example.com"]
    assert digest_only.counted_approvers(APPROVERS) == ["you@example.com"]


def test_a_warnings_digest_approval_does_not_cover_changed_findings() -> None:
    run = finding_run("a")
    run.approvals.append(
        Approval(by="you@example.com", at=AT, reason="old", warnings_digest=run.warnings_digest())
    )
    changed = finding_run("b")
    changed.approvals = list(run.approvals)
    assert changed.counted_approvers(APPROVERS) == []


def test_the_manifest_lists_only_findings_an_approval_saw(tmp_path: Path) -> None:
    from lazaret_ml.trust import manifest

    run = finding_run("a")
    run.sign_off("you@example.com", "checked", AT)
    # The warning changes after the approval: the approval no longer covers it, so the
    # manifest must not say it covered the new finding.
    run.step("scan").checks[-1].findings = ["a", "z"]
    bom = manifest.build(run, [], AT)
    props = {p["name"]: p["value"] for p in bom["properties"]}
    assert "lazaret:approval:1:findings" not in props
    run.step("scan").checks[-1].findings = ["a"]
    props = {p["name"]: p["value"] for p in manifest.build(run, [], AT)["properties"]}
    assert props["lazaret:approval:1:findings"] == "a"
    assert props["lazaret:approval:1:findings"].split() == run.approvals[0].findings

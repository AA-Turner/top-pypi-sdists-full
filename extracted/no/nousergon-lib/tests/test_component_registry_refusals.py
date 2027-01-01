"""Each test is named for the refusal it keeps working: a relaxed check makes one of them fail."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from nousergon_lib.component_registry import RegistryError, check, load, main

ROW: dict[str, object] = {
    "component_id": "example_deploy",
    "owning_repo": "example-ops",
    "substrate": "shared-box",
    "origin": "systemd:example-deploy.timer",
    "lifecycle": "in-service",
    "cadence_minutes": 5,
}


def write(folder: Path, name: str = "example_deploy", **changes: object) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    row = {key: value for key, value in {**ROW, "component_id": name, **changes}.items() if value is not None}
    _ = (folder / f"{name}.yaml").write_text(yaml.safe_dump(row, sort_keys=False), encoding="utf-8")
    return folder


def write_raw(folder: Path, name: str, text: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    _ = path.write_text(text, encoding="utf-8")
    return path


def test_an_empty_folder_beside_a_full_one_is_a_fault(tmp_path: Path) -> None:
    """Dropping `not files` would let a folder that lost all its component files pass silently."""
    full = write(tmp_path / "full")
    empty = tmp_path / "empty"
    empty.mkdir()
    for problems in (check([full, empty]), check([full], beside=[empty])):
        assert any(str(empty) in problem and "no component files" in problem for problem in problems), problems
    with pytest.raises(RegistryError, match="no component files"):
        _ = load(full, empty)


def test_a_file_that_does_not_end_in_yaml_is_a_fault(tmp_path: Path) -> None:
    """Dropping the suffix check would read a stray file as a component and lose the refusal."""
    folder = write(tmp_path / "rows")
    stray = write_raw(folder, "notes.txt", yaml.safe_dump({**ROW, "component_id": "notes"}, sort_keys=False))
    problems = check([folder])
    assert any(str(stray) in problem and "not a component file" in problem for problem in problems), problems
    with pytest.raises(RegistryError):
        _ = load(folder)


def test_a_row_with_an_empty_or_numeric_component_id_is_a_fault_that_names_its_file(tmp_path: Path) -> None:
    """Dropping either half of the id check would let a row answer to '' or to a number."""
    cases = {
        "empty": yaml.safe_dump({**ROW, "component_id": ""}, sort_keys=False),
        "number": yaml.safe_dump({**ROW, "component_id": 12345}, sort_keys=False),
    }
    for label, text in cases.items():
        folder = tmp_path / label
        path = write_raw(folder, "row.yaml", text)
        problems = check([folder])
        assert len(problems) == 1, (label, problems)
        assert str(path) in problems[0] and "not a mapping with a component_id" in problems[0], (label, problems)
        assert "12345" not in problems[0], problems
        with pytest.raises(RegistryError, match="component_id"):
            _ = load(folder)


def test_alarms_alone_is_valid_and_refuses_state_from_or_metrics(tmp_path: Path) -> None:
    """Dropping either reason in `_one_source_of_state`, or making alarms always required, flips a result."""
    alarms_only = write(tmp_path / "alarms", alarms=["cpu_high"])
    assert check([alarms_only]) == []
    state_only = write(tmp_path / "state", state_from="other_check")
    assert check([state_only]) == []
    metrics_only = write(tmp_path / "metrics", metrics=[{"name": "rows", "block": "did", "unit": "count"}])
    assert check([metrics_only]) == []
    with_state = write(tmp_path / "bad_state", alarms=["cpu_high"], state_from="other_check")
    problems = check([with_state])
    assert len(problems) == 1 and "alarms replace" in problems[0], problems
    with_metrics = write(
        tmp_path / "bad_metrics",
        alarms=["cpu_high"],
        metrics=[{"name": "rows", "block": "did", "unit": "count"}],
    )
    problems = check([with_metrics])
    assert len(problems) == 1 and "alarms replace" in problems[0], problems


def test_two_metrics_with_the_same_name_are_refused(tmp_path: Path) -> None:
    """Dropping the duplicate-metric check would keep one of two figures for the same name."""
    metric = {"name": "rows", "block": "did", "unit": "count"}
    folder = write(tmp_path / "rows", metrics=[metric, metric])
    problems = check([folder])
    assert len(problems) == 1 and "two entries of metrics" in problems[0], problems


def test_a_wait_that_also_gives_goes_to_or_action_is_refused(tmp_path: Path) -> None:
    """Dropping either field from the wait check would file the alert instead of reporting the wait."""
    base = {"wait_until": "2027-01-10", "reason": "the vendor fixes it on the 10th"}
    for index, extra in enumerate(({"goes_to": "person"}, {"action": "Call the vendor."})):
        folder = write(tmp_path / f"bad{index}", alerts=[{**base, **extra}])
        problems = check([folder])
        assert len(problems) == 1 and "without goes_to or action" in problems[0], (extra, problems)


def test_an_alert_that_must_always_reach_a_person_may_be_paged(tmp_path: Path) -> None:
    """Making `send != stored` always false would refuse every paging alert on a trading component."""
    for index, send in enumerate(("page", "silent")):
        entry = {"name": "trader_unit_failed", "goes_to": "incident", "action": "Read the journal.", "send": send}
        folder = write(tmp_path / f"good{index}", alerts=[entry])
        assert check([folder]) == [], send


def test_a_github_actions_row_owns_its_workflow(tmp_path: Path) -> None:
    """Making the origin check always true would refuse a workflow under its own repository."""
    good = write(
        tmp_path / "good",
        substrate="github-actions",
        origin="example-ops/.github/workflows/build.yml",
    )
    assert check([good]) == []
    bad = write(
        tmp_path / "bad",
        substrate="github-actions",
        origin="other-ops/.github/workflows/build.yml",
    )
    problems = check([bad])
    assert len(problems) == 1 and "starts with owning_repo" in problems[0], problems


def test_a_send_index_refuses_a_bad_or_repeated_muted_topic(tmp_path: Path) -> None:
    """Dropping `not topic` or `topic in muted` would write an index with an empty or overwritten route."""
    folder = write(tmp_path / "rows")
    out = tmp_path / "index.json"
    repeated = [str(folder), "--send-index", str(out), "--muted-topic"]
    assert main([*repeated, "alerts=one", "--muted-topic", "alerts=two"]) == 1
    assert not out.exists()
    assert main([*repeated, "=one"]) == 1
    assert not out.exists()
    assert main([*repeated, "alerts=one", "--muted-topic", "other=two"]) == 0
    assert json.loads(out.read_text(encoding="utf-8"))["muted_topics"] == {"alerts": "one", "other": "two"}


def test_an_alert_entry_without_send_is_left_out_of_the_index(tmp_path: Path) -> None:
    """Dropping the `send is None` skip would route a class the row said nothing about."""
    entry = {"name": "mismatch", "goes_to": "person", "action": "Compare both ledgers."}
    folder = write(tmp_path / "rows", alerts=[entry])
    assert check([folder]) == []
    out = tmp_path / "index.json"
    assert main([str(folder), "--send-index", str(out)]) == 0
    assert json.loads(out.read_text(encoding="utf-8"))["kinds"] == {}

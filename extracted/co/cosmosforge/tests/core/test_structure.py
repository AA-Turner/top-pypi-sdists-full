from pathlib import Path

from cosmosforge.core.structure import check_structure


def make_valid_task(tmp_path: Path) -> Path:
    d = tmp_path / "t1"
    for rel in ["task.toml", "instruction.md", "environment/Dockerfile",
                "solution/solve.sh", "tests/test.sh"]:
        p = d / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("")
    return d


def test_valid_task_passes(tmp_path):
    assert check_structure(make_valid_task(tmp_path)) == []


def test_missing_files_detected(tmp_path):
    d = tmp_path / "t2"
    d.mkdir()
    assert check_structure(d) == ["missing required file: task.toml"]
    (d / "task.toml").write_text("")
    assert check_structure(d) == ["missing required file: instruction.md",
                                   "missing environment directory or environment.docker_image"]


def test_prebuilt_image_without_solution_is_accepted(tmp_path):
    d = tmp_path / "prebuilt"
    d.mkdir()
    (d / "task.toml").write_text('[environment]\ndocker_image = "python:3.13-slim"\n')
    (d / "instruction.md").write_text("Solve")
    assert check_structure(d) == []


def test_not_a_directory(tmp_path):
    assert check_structure(tmp_path / "nope") == ["not a directory: " + str(tmp_path / "nope")]

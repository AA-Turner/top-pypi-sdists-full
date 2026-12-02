"""The release-artifact check finds package data the built wheel left out."""

from __future__ import annotations

import importlib.util
import zipfile
from pathlib import Path

_MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "check_release_artifacts.py"
_spec = importlib.util.spec_from_file_location("check_release_artifacts", _MODULE_PATH)
assert _spec and _spec.loader
cra = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cra)


def make_tree(root: Path, names: list[str]) -> None:
    for name in names:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x")


def make_wheel(path: Path, names: list[str]) -> Path:
    with zipfile.ZipFile(path, "w") as archive:
        for name in names:
            archive.writestr(name, "x")
    return path


def test_names_a_bundle_file_the_wheel_lacks(tmp_path: Path):
    make_tree(tmp_path, ["cmpnd/skill_bundle/SKILL.md", "cmpnd/skill_bundle/references/setup.md"])
    wheel = make_wheel(tmp_path / "w.whl", ["cmpnd/skill_bundle/SKILL.md"])
    assert cra.missing_package_data(wheel, tmp_path) == ["cmpnd/skill_bundle/references/setup.md"]


def test_passes_when_the_wheel_holds_everything(tmp_path: Path):
    names = ["cmpnd/skill_bundle/SKILL.md", "cmpnd/cli/skill/_vendor/drskill/harnesses.toml"]
    make_tree(tmp_path, [*names, "cmpnd/skill_bundle/__pycache__/x.cpython-313.pyc"])
    wheel = make_wheel(tmp_path / "w.whl", names)
    assert cra.missing_package_data(wheel, tmp_path) == []

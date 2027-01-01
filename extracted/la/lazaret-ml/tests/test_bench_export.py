import json
from pathlib import Path
from typing import Any

import pytest
import yaml

from lazaret_ml.bench import export, matrix


def test_export_only_writes_public_columns(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def sample(split: str) -> dict[str, Any]:
        return {
            "suite": "headers-v1",
            "lazaret": "1.0",
            "rows": [
                dict(
                    id="a",
                    split=split,
                    family="x",
                    expected="reject",
                    observed="reject",
                    logs="private message",
                    files={"private path": "hash"},
                )
            ],
            "summary": {split: {"overall": {"error": 0}}},
        }

    monkeypatch.setattr(matrix, "run", sample)
    target = tmp_path / "public"
    counts = export.export(target)
    assert counts["quant-v1-development"] == 20
    assert counts["formats-v1-development"] == 68
    card = yaml.safe_load((target / "README.md").read_text(encoding="utf-8").split("---")[1])
    names = {file["path"] for config in card["configs"] for file in config["data_files"]}
    assert {p.name for p in target.iterdir()} == names | {"README.md", "summary.json"}
    for name in names:
        for line in (target / name).read_text(encoding="utf-8").splitlines():
            assert "private" not in line
            assert set(json.loads(line)) <= {
                "id",
                "family",
                "expected",
                "observed",
                "scope",
                "header_accepted",
            }
    with pytest.raises(FileExistsError):
        export.export(target)


def test_export_fails_before_writing_on_io_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def failure(split: str) -> dict[str, Any]:
        return {
            "suite": "headers-v1",
            "rows": [{"split": split}],
            "summary": {split: {"overall": {"error": 1}}},
        }

    monkeypatch.setattr(matrix, "run", failure)
    with pytest.raises(ValueError, match="input errors"):
        export.export(tmp_path / "new")
    assert not (tmp_path / "new").exists()

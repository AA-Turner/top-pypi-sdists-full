from pathlib import Path
from typing import Any

import pytest

from lazaret_ml.bench import matrix
from test_bench_holdout import FROZEN_V1

SPLITS = {
    "development": (512, "ed53db931b9a7eb4030283908cdafa8a1ee55114b01dde72e5a5a632e454dd23"),
    "test": (500, FROZEN_V1),
    "challenge": (64, "3fec263a63517c690c4174e3a51f61adbbf57af160972abadbf34064d381e7df"),
}


def test_no_file_set_or_recipe_crosses_splits() -> None:
    ids = set()
    contents = set()
    families: set[str] = set()
    for split, (size, digest) in SPLITS.items():
        manifest = matrix.run(split, manifest_only=True)
        assert manifest["manifest_sha256"] == digest
        assert len(manifest["rows"]) == size
        group = {row["family"] for row in manifest["rows"]}
        assert not families.intersection(group)
        families.update(group)
        for row in manifest["rows"]:
            key = tuple(sorted(row["files"].items()))
            assert row["id"] not in ids and key not in contents
            contents.add(key)
            ids.add(row["id"])
            assert "observed" not in row
    with pytest.raises(ValueError):
        matrix.run("unknown")


@pytest.mark.parametrize("split", matrix.SPLITS)
def test_all_generated_cases_are_scored(split: str) -> None:
    run = matrix.run(split)
    size, digest = SPLITS[split]
    assert run["manifest_sha256"] == digest
    assert set(run["summary"]) == {split}
    stats = run["summary"][split]["overall"]
    assert stats["scored"] == size
    assert stats["tp"] == stats["tn"] == size // 2


def test_unreadable_input_never_gets_credit(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def unreadable(*args: Any) -> dict[str, Any]:
        return {"ok": False, "files": [{"errors": ["cannot read: denied"]}], "index_errors": []}

    monkeypatch.setattr(matrix, "validate", unreadable)
    assert matrix._observe(tmp_path, {"file.safetensors": b""}) == "error"


def test_unreadable_index_is_an_error(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    def denied(path: Path) -> bytes:
        raise PermissionError(13, "denied")

    monkeypatch.setattr(Path, "read_bytes", denied)
    assert matrix._observe(tmp_path, {"model.safetensors.index.json": b"{}"}) == "error"
